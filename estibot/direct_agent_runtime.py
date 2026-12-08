"""Direct reply pipeline, native answer-agent loop wiring, and outbound delivery."""
from __future__ import annotations
from typing import Any


def _has_intervening_group_message(rt: Any, group_id: int | None, event: dict[str, Any]) -> bool:
    if group_id is None:
        return False
    req_id = rt.message_id_from_event(event)
    if not req_id:
        return False
    seen_newer = False
    for item in reversed(list(rt.recent_messages_for_group(group_id))):
        if not isinstance(item, dict) or rt.context_store.is_pending_bot_context_item(item):
            continue
        item_id = str(item.get("message_id") or "")
        if item_id == req_id:
            return seen_newer
        seen_newer = True
    return False


async def wait_direct_ocr_task(rt: Any, queued_intent: dict[str, Any], *, wait_ms: int) -> dict[str, Any]:
    task = queued_intent.get("ocr_task")
    if not isinstance(task, rt.asyncio.Task):
        return {
            "media_context": str(queued_intent.get("media_context") or "（当前消息没有图片识别结果）"),
            "included": False,
            "status": "not_scheduled",
            "wait_ms": 0,
        }
    start = rt.runtime_now()
    status = "completed"
    media_data: object = None
    try:
        if task.done():
            media_data = task.result()
        else:
            try:
                media_data = await rt.asyncio.wait_for(rt.asyncio.shield(task), timeout=max(0, wait_ms) / 1000.0)
            except rt.asyncio.TimeoutError:
                status = "timeout"
                media_data = None
        media_context = str((media_data or {}).get("media_context") or queued_intent.get("media_context") or "（当前消息没有图片识别结果）")
    except Exception as exc:
        status = type(exc).__name__
        media_context = str(queued_intent.get("media_context") or "（当前消息没有图片识别结果）")
    included = status == "completed" and media_context != "（当前消息没有图片识别结果）"
    actual_wait_ms = rt.runtime_elapsed_ms(start)
    rt.emit_perf_stat(
        "ocr_direct_prompt_wait",
        group_id=rt.group_id_from_event(queued_intent.get("event") or {}),
        wait_ms=actual_wait_ms,
        timeout_ms=max(0, wait_ms),
        included=included,
        status=rt.runtime_stats.normalize_label(status),
        pending=not task.done(),
    )
    return {"media_context": media_context, "included": included, "status": status, "wait_ms": actual_wait_ms}

async def generate_direct_agent_reply(rt: Any, 
    prompt: str, group_id: int, event: dict[str, Any], queued_intent: dict[str, Any],
    question: str, *, strong: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    config = rt.direct_text_http_config_for_group(group_id, strong=strong)
    if config is None:
        return rt._failed_direct_generation(group_id, "http_config_missing"), {}
    turn = rt.search_v2_contracts.SearchTurn(question, "direct", rt.datetime.now(rt.ZoneInfo("Asia/Shanghai")))
    memory_enabled = rt.direct_memory_tools_enabled(group_id)
    images_enabled = (rt.OCR_INCLUDE_IN_PROMPT and rt.ocr_enabled_for_route("direct")
                      and event.get("message_type") != "private" and rt.group_id_from_event(event) == group_id
                      and (rt.direct_reply_actions_active(event) or rt.deep_vision_provider() is not None))
    shared_image_keys: set[tuple] = set()
    shared_accounts = rt.account_roster_for_event(event)
    initial_snapshot = queued_intent.get("_reply_context_snapshot")
    understanding_epoch = rt._reply_trace_epochs.get(group_id, 0)
    opt_out_active = rt.speech_opt_out_active(event)
    opt_out_started_at = rt.time.time() if opt_out_active else None
    arrival_records = list(initial_snapshot.messages) if type(initial_snapshot) is rt.reply_actions.ContextSnapshot else list(rt.recent_messages_for_group(group_id))
    history_notes = rt.transcript_prompt.history_context_notes(arrival_records, bot_id=shared_accounts.self_id,
                                                              current_mid=rt.reply_actions.message_id(event))
    arrival_reader = rt.chat_arrivals.Reader(group_id, shared_accounts, arrival_records, rt.reply_actions.message_id(event))
    targets = None
    if rt.direct_reply_actions_active(event):
        snapshot = queued_intent.get("_reply_context_snapshot")
        if snapshot is not None and (type(snapshot) is not rt.reply_actions.ContextSnapshot or not snapshot.targets.matches(event)):
            return rt._failed_direct_generation(group_id, "direct_context_changed"), {}
        targets = queued_intent.get("_reply_action_targets")
        if targets is not None and (type(targets) is not rt.reply_actions.Targets or not targets.matches(event)):
            return rt._failed_direct_generation(group_id, "direct_target_changed"), {}
        if targets is None:
            targets = rt.reply_action_targets_for_event(event, question)
        queued_intent["_reply_action_targets"] = targets
    image_event = {**event, "_reply_context_snapshot": queued_intent["_reply_context_snapshot"]} if queued_intent.get("_reply_context_snapshot") else event
    context_messages = rt.reply_context_messages(image_event)
    image_directory = rt.reply_images.build(event,
        rt.media_refs_for_event(event, max_refs=rt.OCR_MAX_IMAGES_PER_MESSAGE, include_reply_media=True),
        context_messages) if images_enabled else ()
    refs = [item.ref for item in image_directory]
    shared_policy = rt.ocr_recognition_policy_key(rt.build_ocr_provider()) if images_enabled else ""
    def shared_mention_text(segment: dict) -> str:
        data = segment.get("data") or {}
        uid = str(data.get("qq") or "")
        if uid == "all":
            return "@全体成员（转发中的提及）"
        if uid and uid == shared_accounts.self_id:
            return "@Esti（转发记录中标注的机器人自己，非当前点名）"
        name = data.get("name") or data.get("card") or data.get("nickname") or shared_accounts.names.get(uid)
        if name:
            return "@" + str(name) + "〔转发标注：" + shared_accounts.label(uid) + "〕"
        return "@未取得显示名（转发标注账号：" + uid + "）"
    def shared_author_text(node: dict) -> str:
        value = node.get("data") if node.get("type") == "node" else node
        value = value if isinstance(value, dict) else {}
        sender = value.get("sender") or {}
        sender = sender if isinstance(sender, dict) else {}
        uid = str(sender.get("user_id") or sender.get("uin") or value.get("user_id") or value.get("uin") or "")
        name = rt.message_content.node_info(node)[0]
        if uid and uid == shared_accounts.self_id:
            return name + "（转发记录标注为机器人自己）"
        if name == "作者未标注" and uid in shared_accounts.names:
            name = shared_accounts.names[uid] + "（本群同号显示名，转发身份未核验）"
        if uid:
            return name + "〔转发标注：" + shared_accounts.label(uid) + "〕"
        return name
    def shared_image_text(segment: dict) -> str:
        candidates = rt.media.extract_media_refs([segment], max_refs=1, include_stickers=True)
        if not candidates or not images_enabled:
            return rt.onebot.message_to_text([segment]) + "（转发内图片，尚未识别）"
        ref = candidates[0]
        key = rt.media_ref_identity(ref)
        index = next((i for i, existing in enumerate(refs) if rt.media_ref_identity(existing) == key), None)
        if index is None:
            if len(refs) >= rt.reply_images.MAX_DIRECTORY_IMAGES + rt.OCR_MAX_IMAGES_PER_MESSAGE:
                return "[转发内图片，本轮图片读取数量已达上限]"
            index = len(refs)
            refs.append(rt.reindex_media_ref(ref, index))
            shared_image_keys.add(key)
        cached = rt.cached_ocr_reference_result(ref, policy_key=shared_policy, route="direct")
        description = ("已有机器识别（可能有误）：" + cached.text[:2500]
                       if isinstance(cached, rt.media.MediaRecognition) and cached.status == "ok" and cached.text
                       else "尚未识别")
        summary = rt.message_content.expression_text(segment) if segment.get("type") == "mface" else ""
        return summary + f"[转发内图片，open_images 编号 {index+1}；{description}]"
    def shared_available(mid: str) -> bool:
        return rt.recent_message_by_id(group_id, mid) is not None

    async def keep_shared_read(record, text: str, complete: bool, expanded: dict) -> None:
        mid = record.archive_id or record.parent_id
        if not mid:
            return
        item = rt.recent_message_by_id(group_id, mid)
        if item is not None and expanded:
            item["shared_message"] = expanded
            item["text"] = rt.text_utils.clip_context_text(
                "[分享资料；本条账号是分享者，内部作者为转发标注，不是分享者的新发言]\n" + text,
                rt.CONTEXT_MAX_CHARS_PER_MESSAGE)
            if rt.CONTEXT_PERSIST_ENABLED:
                await rt.save_context_cache_async()
        if rt.CHAT_ARCHIVE_CONFIG.enabled and all(shared_available(mid) for mid in record.required_ids):
            await rt.asyncio.to_thread(rt.CHAT_ARCHIVE_SERVICE.enrich_shared, group_id, mid, text, complete,
                                   message=expanded.get("message") if expanded else None)
    card_urls = list(rt.message_content.extract_public_urls(event.get("message")))
    quoted_ids = set()
    for segment in rt.onebot.reply_segments(event):
        data = segment.get("data")
        if isinstance(data, dict):
            quoted_ids.add(rt.onebot.reply_segment_message_id(data))
            snapshot = rt.message_content.normalize_snapshot(data.get("shared_message"), group_id)
            card_urls.extend(rt.message_content.extract_public_urls(snapshot.get("message")))
    quoted_ids.discard("")
    for item in context_messages:
        if (str(item.get("message_id") or "") in quoted_ids and item.get("group_id", group_id) == group_id
                and item.get("message_type") != "private"):
            snapshot = rt.message_content.normalize_snapshot(item.get("shared_message"), group_id)
            card_urls.extend(rt.message_content.extract_public_urls(snapshot.get("message") or item.get("message") or item.get("text")))
    research = rt.answer_tools.PublicResearch(question, turn, search_runtime=rt.WEB_SEARCH_RUNTIME,
        group_id=group_id, previous_records=getattr(prompt, "public_records", ()), extra_urls=card_urls)
    file_records = rt.group_file_reader.records_for_event(event, context_messages, group_id)
    file_owner = rt.group_file_reader.GroupFileReader(file_records, group_id=group_id,
        resolve_file_url=rt.resolve_group_file_url, fetch_message=rt.quote_fetcher_for_group(group_id),
        available=lambda mid: rt.recent_message_by_id(group_id, mid) is not None)
    shared_records = rt.shared_messages.records_for_event(event, context_messages, group_id)
    shared_owner = rt.shared_messages.SharedMessages(shared_records, group_id=group_id,
        fetch_forward=rt.fetch_forward_message, fetch_message=rt.quote_fetcher_for_group(group_id), image_text=shared_image_text,
        mention_text=shared_mention_text, author_text=shared_author_text, on_read=keep_shared_read,
        available=shared_available)
    await shared_owner.prepare_inline()
    action_entry = not queued_intent.get("_speech_opportunity") or bool(queued_intent.get("_atmosphere_entry"))
    voice_active = rt.speak_tool_active(event) and action_entry
    user_text = rt.onebot.message_to_text(event.get('message'), bot_qq=rt.bot_id_for_event(event), include_rich=False)
    notes_enabled = bool(rt.is_allowed_group(event) and rt.group_id_from_event(event, default=None) == group_id
                         and action_entry and not event.get("_speak_command"))
    reminders_enabled = bool(notes_enabled and getattr(rt, "SCHEDULED_SPEECH_ENABLED", False)
                             and getattr(rt, "_scheduled_speech", None) is not None)
    web_enabled = bool(rt.WEB_SEARCH_CONFIG.enabled and rt.admin_routes.group_feature_enabled(rt, group_id, "web_search"))
    draw_enabled = bool(rt.DRAW_ENABLED and rt.admin_routes.group_feature_enabled(rt, group_id, "draw"))
    ocr_group_ok = bool(rt.admin_routes.group_feature_enabled(rt, group_id, "ocr"))
    tools = rt.answer_tools.enabled_tools(web=web_enabled,
                                      page_fetch=bool(web_enabled or (rt.WEB_SEARCH_CONFIG.page_fetch_enabled and rt.admin_routes.group_feature_enabled(rt, group_id, "web_search"))),
                                      memory=memory_enabled,
                                      images=ocr_group_ok and (bool(refs) or bool(images_enabled and shared_records)), shared=bool(shared_records),
                                      image_memory=bool(ocr_group_ok and rt.IMAGE_MEMORY_ENABLED and rt.group_access_enabled(group_id)),
                                      notes=notes_enabled, reminders=reminders_enabled, files=bool(file_records),
                                      saved_evidence=bool(research.previous),
                                      draw=draw_enabled and rt.is_allowed_group(event)
                                      and rt.group_id_from_event(event, default=None) == group_id
                                      and action_entry and not event.get("_speak_command"),
                                      speak=voice_active and (rt.voice_output.explicit_voice_request(user_text) or
                                          rt.time.monotonic() - rt._voice_last_spontaneous_at.get(group_id, -1e9) >= rt.SPONTANEOUS_VOICE_COOLDOWN_SECONDS),
                                      speak_chinese_only=event.get("_atmosphere_entry") == "ambient")
    action_outputs = None
    meme_items = []
    if targets is not None and rt.is_allowed_group(event) and action_entry and not event.get("_speak_command"):
        action_outputs = rt.action_tools.Outputs()
        queued_intent["_action_outputs"] = action_outputs
        enabled_actions = {"stat", "jrrp", "show_context"}
        if voice_active:
            enabled_actions.add('sing_song')
        if (rt.MEME_STICKERS_ENABLED and not rt.telegram_adapter.is_telegram_private(group_id)
                and (rt.time.monotonic() - rt._meme_last_sent_at.get(group_id, -1e9) >= rt.MEME_COOLDOWN_SECONDS
                     or rt.meme_stickers.cooldown_bypass(event.get('message')))):
            try:
                meme_items = await rt.asyncio.to_thread(rt.meme_store(group_id).list_catalog)
            except (OSError, ValueError, rt.meme_stickers.sqlite3.Error):
                rt.log({'type': 'meme_catalog_unavailable'})
        if rt.fun_group_enabled("wordcloud", group_id):
            enabled_actions.add("wordcloud")
        if draw_enabled:
            enabled_actions.add("resend_draw")
        if rt.fun_group_enabled("daily", group_id):
            enabled_actions.add("daily_report")
        if rt.fun_group_enabled("sticker", group_id):
            enabled_actions.update(("sticker_catalog", "make_sticker"))
        if rt.bot_admin(event):
            enabled_actions.update(("moderate_user", "set_proactive_threshold"))
        tools.extend(t for t in rt.action_tools.TOOLS if t["function"]["name"] in enabled_actions)
    owner = None
    async def hydrate_images(indices):
        recovered_messages = {}
        for index in indices:
            if not 1 <= index <= len(image_directory):
                continue
            slot = image_directory[index - 1]
            if slot.needs_lookup and rt.reply_images.identity(refs[index - 1]) == rt.reply_images.identity(slot.ref):
                try:
                    if slot.message_id not in recovered_messages:
                        recovered_messages[slot.message_id] = await rt.quote_fetcher_for_group(group_id)(slot.message_id)
                    recovered = rt.reply_images.restore(slot, recovered_messages[slot.message_id], group_id)
                except Exception:
                    return False
                if recovered is None:
                    return False
                refs[index - 1] = recovered
        return True

    async def execute(name: str, args: dict, timeout: float) -> str:
        nonlocal owner
        if name == "read_group_file":
            if queued_intent.get("_trigger_recalled") or rt._reply_trace_epochs.get(group_id, 0) != understanding_epoch:
                return '{"status":"unavailable"}'
            return await file_owner.execute(args, timeout)
        if name in {"set_reminder", "list_reminders", "cancel_reminder"}:
            if (not reminders_enabled or queued_intent.get("_trigger_recalled") or not rt.sender_access_permitted(event)
                    or not rt.is_allowed_group(event) or rt._reply_trace_epochs.get(group_id, 0) != understanding_epoch):
                return '{"status":"unavailable"}'
            spec = next(spec for spec in rt.answer_agent.TOOLS if spec["function"]["name"] == name)
            if not rt.answer_agent.valid_arguments(args, spec):
                return '{"status":"invalid_arguments"}'
            scheduler = rt._scheduled_speech
            if scheduler is None:
                return '{"status":"unavailable"}'
            if name == "set_reminder":
                result = await rt.asyncio.to_thread(scheduler.create_reminder, group_id, creator_id=event.get("user_id"),
                    creator_name=rt._sender_name(event), message=args["message"], run_at=args.get("run_at", ""), daily_time=args.get("daily_time", ""))
                if result.get("status") == "created" and args.get("daily_time"):
                    new_id = (result.get("reminder") or {}).get("id")
                    creator_str = str(event.get("user_id") or "").strip()
                    existing = await rt.asyncio.to_thread(scheduler.list_reminders, group_id)
                    same_slot = [
                        r for r in existing
                        if r.get("id") != new_id
                        and r.get("kind") == "daily"
                        and r.get("daily_time") == args.get("daily_time")
                        and str(r.get("creator_id") or "") == creator_str
                    ]
                    if same_slot:
                        result = {
                            **result,
                            "same_slot_existing": same_slot,
                            "hint": "同一创建人在该每日时间已有另一条生效提醒；若本次是在修改或替换刚才的提醒，请立即调用 cancel_reminder 取消旧提醒编号。",
                        }
            elif name == "list_reminders":
                result = {"status": "ok", "reminders": await rt.asyncio.to_thread(scheduler.list_reminders, group_id)}
            else:
                result = await rt.asyncio.to_thread(scheduler.cancel_reminder, group_id, args["reminder_id"], requester_id=event.get("user_id"), is_admin=rt.bot_admin(event))
            return rt.json.dumps(result, ensure_ascii=False)
        if name in {"draw", "speak"} | rt.action_tools.NAMES:
            if (action_outputs is None or queued_intent.get("_trigger_recalled")
                    or not rt.sender_access_permitted(event) or not rt.is_allowed_group(event)
                    or rt.group_id_from_event(event, default=None) != group_id
                    or rt._reply_trace_epochs.get(group_id, 0) != understanding_epoch):
                return '{"status":"unavailable"}'
            if name in rt.action_tools.NAMES:
                return await rt.execute_group_action_tool(event, name, args, targets=targets,
                    outputs=action_outputs, epoch=understanding_epoch,
                    **({'accept_meme_text': accept} if name == 'sing_song' else {}))
            submit = rt.submit_draw_tool if name == "draw" else rt.submit_speak_tool
            if name == "draw" and rt.answer_agent.valid_arguments(args, rt.answer_agent.DRAW_TOOL) and "reference_images" in args:
                if not await hydrate_images(args["reference_images"]) or queued_intent.get("_trigger_recalled"):
                    return '{"status":"unavailable"}'
                submit = lambda ev, arguments, *, epoch: rt.submit_draw_tool(ev, arguments, epoch=epoch, image_refs=tuple(refs))
            return await rt.action_tools.submit_media(event, args, name=name, epoch=understanding_epoch,
                outputs=action_outputs, submit=submit,
                send_notice=rt.send_action_tool_result)
        if name in {"save_memory_note", "delete_memory_note"}:
            if (not notes_enabled or queued_intent.get("_trigger_recalled")
                    or not rt.sender_access_permitted(event) or not rt.is_allowed_group(event)
                    or rt.group_id_from_event(event, default=None) != group_id
                    or rt._reply_trace_epochs.get(group_id, 0) != understanding_epoch):
                return '{"status":"unavailable"}'
            if name == "save_memory_note":
                return await rt.asyncio.to_thread(
                    rt.admin_memory.save_group_note,
                    group_id,
                    args.get("note"),
                    group_config_dir=rt.GROUP_CONFIG_DIR,
                )
            return await rt.asyncio.to_thread(
                rt.admin_memory.delete_group_note,
                group_id,
                args.get("note_id"),
                group_config_dir=rt.GROUP_CONFIG_DIR,
            )
        if name == "calculate" and controller_state is not None:
            from estibot import calculator
            return calculator.calculate(args.get("expression"))
        if name in {"web_search", "read_url", "read_evidence"}:
            return await research.execute(name, args, timeout)
        if name == "read_shared_message":
            return await shared_owner.execute(args, timeout)
        if name == "recall_memory":
            if not rt.group_access_enabled(group_id):
                return "本群记忆读取未启用。"
            q = str(args.get("query") or "").strip()
            store = rt.memory_graph.MemoryGraphStore(rt.GROUP_CONFIG_DIR, group_id)
            recalled = await rt.asyncio.to_thread(store.hybrid_recall, q, limit=6)
            return rt.json.dumps({"tool": "recall_memory", "query": q, **recalled}, ensure_ascii=False)
        if name in {"search_history", "query_history", "search_images"}:
            if name == "search_images":
                if not (rt.IMAGE_MEMORY_ENABLED and rt.group_access_enabled(group_id)):
                    return "本群图片记忆读取未启用。"
            elif not rt.direct_memory_tools_enabled(group_id):
                return "本群记忆读取未启用。"
            if owner is None:
                owner = rt.build_memory_tools_for_group(group_id)
            return await rt.asyncio.to_thread(owner.execute, {"action": name, **args})
        if name == "open_images":
            image_start = rt.time.monotonic()
            parsed = rt.vision.parse_open_images_args(args, len(refs))
            if not parsed or not images_enabled:
                return "图片编号或问题无效。"
            ids, focus = parsed
            if not await hydrate_images(ids):
                return "本次未取得所选图片。"
            selected = [refs[i - 1] for i in ids]
            sources = rt.image_memory_sources(image_event, selected)
            if rt.IMAGE_MEMORY_ENABLED:
                try:
                    for i in ids:
                        if i <= len(image_directory) and image_directory[i - 1].message_id:
                            sources[i - 1] = rt.memory_opaque_key(group_id, "turn", image_directory[i - 1].message_id)
                except Exception:
                    pass
            # Reuse any initial/cache result already available; no duplicate basic OCR.
            primary_policy = rt.ocr_recognition_policy_key(rt.build_ocr_provider())
            initial = [rt.cached_ocr_reference_result(ref, policy_key=primary_policy, route="direct") for ref in selected]
            initial = [r for r in initial if isinstance(r, rt.media.MediaRecognition) and r.status == "ok"]
            detail = await rt.inspect_selected_images(group_id, selected, focus, timeout)
            if detail:
                if len(sources) == len(selected) and not any(rt.media_ref_identity(ref) in shared_image_keys for ref in selected):
                    await rt.persist_image_results(group_id, sources,
                        [rt.media.MediaRecognition(selected[0].index, "image", "ok", text=detail)], kind="deep", question=focus)
                return "本轮图片编号：" + ','.join(map(str, ids)) + "\n深度识图（可能有误）：\n" + detail
            if not initial and rt.direct_reply_actions_active(event):
                remaining = timeout - (rt.time.monotonic() - image_start)
                if remaining > .1:
                    # Defer the existing primary/local path until selected by
                    # the answering model; still usable without deep vision.
                    try:
                        primary = await rt.asyncio.wait_for(rt.asyncio.gather(*[
                            rt.fetch_and_recognize_one_media_cached(ref, rt.build_ocr_provider(), route="direct")
                            for ref in selected]), remaining)
                        initial = [r for r in primary if isinstance(r, rt.media.MediaRecognition) and r.status == "ok"]
                        if not any(rt.media_ref_identity(ref) in shared_image_keys for ref in selected):
                            await rt.persist_image_results(group_id, sources, initial)
                    except Exception:
                        pass
            basic = rt.media.format_media_context(initial, max_chars=10000, include_failures=False) if initial else ""
            return basic + "\n深度看图未取得结果；不能声称相关细节已核实。"
        return "工具不可用。"

    ledger = None
    delegation = None
    empty_output_offered_for_repair = False
    answer_model_phase = "primary"
    fallback_session_index = 0
    native_round = 0
    all_routes = [(config, "primary")] + rt.text_fallback_routes(config)
    async def complete(session, schemas, allow_tools, remaining, tokens_left, *, purpose="direct_reply_agent"):
        nonlocal empty_output_offered_for_repair, native_round, answer_model_phase, fallback_session_index
        if purpose == "direct_reply_agent":
            native_round += 1
        started = rt.time.monotonic()
        routes = all_routes[fallback_session_index:]
        spent_tokens = 0
        turn_result = rt.native_chat.Turn(False, reason="http_config_missing")
        for route_index, (route, route_name) in enumerate(routes, start=fallback_session_index):
            phase = "primary" if route_index == 0 else "fallback"
            budget = remaining - (rt.time.monotonic() - started)
            if budget <= .1 or tokens_left - spent_tokens < 64:
                break
            if delegation is not None and not delegation.valid():
                turn_result = rt.native_chat.Turn(False, reason="subagent_source_changed")
                break
            gate = rt.primary_chat_gate(route, purpose)
            lease, skip = gate.acquire() if gate is not None else (None, "")
            if skip:
                rt.runtime_stat("model_route_skip", purpose=purpose, reason=skip)
                # No HTTP request, token reservation or provider attempt was spent.
                turn_result = rt.native_chat.Turn(False, reason="primary_congested",
                                              diagnostics={"usage_reported": True})
                fallback_session_index = route_index + 1
                continue
            view = (rt.glm_group_reply.snapshot(session, route["model"], controller_system, controller_state)
                    if rt.GLM_RESOLVED_REPLY_ENABLED and purpose == "direct_reply_agent" and not speak_request else None)
            ticket = None
            maximum = min(rt.DIRECT_MAX_OUTPUT_TOKENS, tokens_left - spent_tokens, 16384)
            if ledger is not None and view is None:
                ticket = ledger.reserve(maximum, child=purpose == "subagent")
                if ticket is None:
                    if gate is not None and lease is not None:
                        gate.finish(lease, failed=None)
                    turn_result = rt.native_chat.Turn(False, reason="attempt_budget")
                    break
                maximum = ticket.tokens
                budget = min(budget, ledger.deadline - rt.time.monotonic() - (25 if purpose == "subagent" else 0))
            call_timeout = min(budget, rt.direct_primary_timeout_seconds(route, group_id)
                               if route_name == "primary" or route_index == 0 else rt.direct_model_timeout_seconds())
            if view:
                call_timeout = min(budget, rt.glm_group_reply.round_timeout(rt.direct_model_timeout_seconds()))
            call_start = rt.time.monotonic()
            rt.trace_reply_event(event, "model_attempt_start", phase=phase, model=route["model"],
                              timeout=call_timeout, tokens_left=tokens_left - spent_tokens)
            attempt_result = None
            try:
                cfg = rt.model_client.OpenAICompatibleTextConfig(
                    base_url=route["base_url"], model=route["model"], api_key_env=route["api_key_env"],
                    timeout=call_timeout, max_reply_chars=rt.direct_max_output_chars(),
                    max_output_tokens=maximum, reasoning_effort=rt.DIRECT_REASONING_EFFORT,
                    usage_purpose=purpose, usage_phase=phase)
                if view:
                    turn_result = await rt.glm_group_reply.complete(session, schemas, view=view, config=cfg,
                        allow_tools=allow_tools, provider=rt.native_chat.complete, ledger=ledger,
                        available=lambda: controller_state.available() and (delegation is None or delegation.valid()))
                    if ledger is not None:
                        spent_tokens += turn_result.output_tokens
                else:
                    request_session = (rt.transcript_prompt.for_reply_model(session, route["model"], controller_system,
                                                                            history_notes=history_notes)
                                       if purpose == "direct_reply_agent" else session)
                    turn_result = await rt.native_chat.complete(request_session, schemas, config=cfg,
                        allow_tools=allow_tools, json_output=False)
                attempt_result = turn_result
            finally:
                if gate is not None and lease is not None:
                    failed = None
                    if attempt_result is not None and attempt_result.reason not in {
                            "attempt_budget", "missing_api_key", "http_config_missing"}:
                        failed = rt.model_congestion.congested(
                            attempt_result.reason, attempt_result.diagnostics.get("http_status"))
                    gate.finish(lease, failed=failed)
                if ticket is not None:
                    spent_tokens += ledger.settle(ticket, attempt_result)
                if attempt_result is None:
                    rt.increment_runtime_counter("model_calls")
                    rt.increment_runtime_counter("model_errors")
                    rt.runtime_stat("model_call", purpose=purpose, interaction_id=rt.runtime_interaction_id(event),
                        duration_ms=rt.runtime_stats.duration_ms(call_start), ok=False,
                        error="interrupted", transport="http", phase=phase)
            if ledger is None:
                spent_tokens += turn_result.output_tokens or (max(512, len(rt.json.dumps(turn_result.message, ensure_ascii=False))) if turn_result.message else 0)
            rt.trace_reply_event(event, "model_attempt_result", phase=phase, model=route["model"],
                ok=turn_result.ok, reason=turn_result.reason,
                **({"message": turn_result.message} if purpose == "direct_reply_agent" else {}),
                diagnostics=turn_result.diagnostics, duration_ms=rt.runtime_stats.duration_ms(call_start))
            rt.increment_runtime_counter("model_calls")
            if not turn_result.ok:
                rt.increment_runtime_counter("model_errors")
            http_status = turn_result.diagnostics.get("http_status")
            rt.runtime_stat("model_call", purpose=purpose, group_id=group_id,
                         interaction_id=rt.runtime_interaction_id(event),
                         http_status=http_status if type(http_status) is int and 100 <= http_status <= 599 else None,
                         duration_ms=rt.runtime_stats.duration_ms(call_start), ok=turn_result.ok,
                         error=turn_result.reason, input_chars=sum(len(str(m.get("content") or "")) for m in session),
                         output_len=len(str(turn_result.message.get("content") or "")), transport="http", phase=phase)
            if turn_result.ok:
                if purpose != "subagent":
                    answer_model_phase = route_name
                break
            if not rt._model_failure_allows_fallback(http_status, turn_result.reason, direct=True):
                break
            if (purpose == "direct_reply_agent" and turn_result.reason == "empty_answer" and not empty_output_offered_for_repair
                    and native_round < max(2, min(12, rt.DIRECT_AGENT_MAX_ROUNDS))):
                # Repair the prompt once before sending the unchanged failed
                # request to the fallback. The agent owns the bounded retry.
                empty_output_offered_for_repair = True
                break
            # All eligible failures advance this request's route, including
            # broad failure policy. Tool continuations must not retry a failed
            # primary or first backup; a new user request starts afresh.
            if route_index + 1 < len(all_routes):
                fallback_session_index = route_index + 1
        return rt.replace(turn_result, output_tokens=spent_tokens)

    context = rt.naturalness_context_from_prompt(prompt, expected_route="direct") if rt.NATURALNESS_GUARD_ENABLED else None
    last_reason = rt.model_output.NaturalnessReason.EMPTY
    def accept(raw: str) -> bool:
        nonlocal last_reason
        clean = rt.review_generated_reply(raw)
        if not clean or rt._direct_output_is_failure_notice(clean):
            last_reason = (rt.model_output.NaturalnessReason.SILENCE_CONTRACT
                           if not clean and raw.strip() else rt.model_output.NaturalnessReason.EMPTY)
            rt.trace_reply_event(event, "guard", accepted=False, reason="empty_or_failure_notice")
            return False
        if context is None:
            accepted = rt.model_output.output_safe_when_guard_unavailable(clean)
            rt.trace_reply_event(event, "guard", accepted=accepted, reason="fallback_output_guard")
            return accepted
        assessment = rt._direct_naturalness_assessment(clean, context)
        if assessment is None:
            accepted = rt.model_output.output_safe_when_guard_unavailable(clean)
            rt.trace_reply_event(event, "guard", accepted=accepted, reason="fallback_output_guard")
            return accepted
        last_reason = assessment.reason
        rt.record_naturalness_guard(assessment, stage="first")
        accepted = assessment.acceptable or (assessment.safe_to_finalize and bool(rt._finalized_candidate_safe_to_send(clean, context)))
        rt.trace_reply_event(event, "guard", accepted=accepted, reason=assessment.reason.value,
                          safe_to_finalize=assessment.safe_to_finalize)
        return accepted

    messages = rt.model_client.safe_chat_messages(getattr(prompt, "messages", ()))
    voice_context = getattr(prompt, "voice_context", None)
    custom_role = bool(voice_context and voice_context.custom_role)
    if not messages:
        messages = [{"role": "user", "content": str(prompt)}]
        if custom_role:
            messages.insert(0, {"role": "system", "content": rt.persona_prompt.MERGE_POLICY + "\n" +
                rt.conversation_voice.CUSTOM_RULES + "\n" + rt.persona_prompt.bundle(
                    voice_context.persona, voice_context.group_preferences)})
    cached_images = []
    # Format changes must not cause the existing observation deduplicator to
    # re-inject OCR/image memory merely because new wrappers escape newlines.
    visible_prompt = getattr(prompt, "source_text", None)
    if visible_prompt is None:
        visible_prompt = str(prompt)
    for ref in refs:
        cached = rt.cached_ocr_reference_result(ref, policy_key=shared_policy, route="direct")
        if isinstance(cached, rt.media.MediaRecognition) and cached.status == "ok":
            bound = rt.replace(cached, index=ref.index)
            rendered = rt.media.format_media_context([bound], max_chars=0, include_failures=False)
            # Deduplicate the numbered observation, never just its words: two
            # different images may contain identical text.
            if rt.prompt_service.neutralize_untrusted_prompt_text(rendered) not in visible_prompt:
                cached_images.append(bound)
    image_catalog = [{"image": i + 1, "author": item.name + "〔" + shared_accounts.label(item.user_id) + "〕",
                      "relation": item.relation,
                      "message": next((m[0] for m in targets.messages if m[1] == item.message_id), "") if targets else ""}
                     for i, item in enumerate(image_directory)]
    image_catalog.extend({"image": i + 1, "relation": "shared", "source": "转发目录中的内部图片"}
                         for i in range(len(image_directory), len(refs)))
    recent_observations = ""
    if image_directory and rt.IMAGE_MEMORY_ENABLED:
        image_keys: dict[str, list[int]] = {}
        try:
            for i, item in enumerate(image_directory):
                if item.message_id:
                    image_keys.setdefault(rt.memory_opaque_key(group_id, "turn", item.message_id), []).append(i + 1)
        except Exception:
            image_keys = {}
        store = rt.image_memory_store(group_id)
        if store is not None and image_keys:
            try:
                observations = await rt.asyncio.to_thread(store.candidates, eligible=image_keys, limit=8)
                rows = ["图片" + ",".join(str(i) for k in keys for i in image_keys[k])
                    + ("所属消息的深度观察（核对问题：" + focus + "）" if kind == "deep" else "所属消息的机器观察")
                    + "：" + body for keys, kind, focus, body in observations[:8]]
                recent_observations = "\n".join(row for row in rows
                    if rt.prompt_service.neutralize_untrusted_prompt_text(row) not in visible_prompt)[:10000]
            except Exception:
                pass
    # The current message stays last; empty tool directories are absent.
    observation_blocks = tuple(v for v in (recent_observations,
        rt.media.format_media_context(cached_images, max_chars=10000, include_failures=False) if cached_images else "") if v)
    support = rt.answer_tools.turn_context(
        current_time=turn.current_time.isoformat() + "（" + turn.timezone_name + "）",
        images=image_catalog, observations=observation_blocks, memes=rt.meme_stickers.format_prompt_catalog(meme_items),
        links=rt.json.loads(research.available_links()), shared=shared_owner.catalog(), files=file_owner.catalog())
    messages.insert(max(0, len(messages) - 1), {"role": "user", "content": support})
    speak_request = event.get("_speak_command") is True
    if speak_request:
        messages.insert(0, {"role": "system", "content": rt.speak_command.POLICY})
    own_opt_out_until: float | None = None
    def commit_opt_out(minutes: int) -> None:
        nonlocal own_opt_out_until
        if not rt.speech_opt_out_active(event) or rt._reply_trace_epochs.get(group_id, 0) != understanding_epoch:
            return
        own_opt_out_until = rt.SPEECH_EXIT_STATE.set(rt.speech_group_hash(group_id), minutes,
            now=rt.time.time(), since=opt_out_started_at)
        if own_opt_out_until is not None:
            rt.record_speech_opt_out(group_id, "set")
    understanding_state = controller_state = None
    candidate_stage = ""
    turn_state_eligible = (targets is not None and event.get("message_type") != "private"
                           and not event.get("_speak_command") and rt.group_id_from_event(event) == group_id)
    if turn_state_eligible and rt.conversation_controller_active(event) and (view_refs := getattr(prompt, "view_refs", ())):
        # Capture the enrolled request. A later switch/scope change cancels it;
        # it must never fall through to a second legacy answer loop.
        candidate_stage = rt.CONVERSATION_CANDIDATE_STAGE
        view_sources = getattr(prompt, "view_sources", ())
        controller_state = rt.conversation_candidate.build(candidate_stage, targets,
            name_entry=rt.is_name_mention(event) or queued_intent.get("_atmosphere_entry") == "ambient",
            view_refs=view_refs,
            view_sources=view_sources,
            opt_out_enabled=rt.speech_opt_out_active(event),
            send_time_remaining=lambda: None,
            available=lambda: (rt.conversation_controller_active(event)
                and rt.CONVERSATION_CANDIDATE_STAGE == candidate_stage
                and rt.group_id_from_event(event, default=None) == group_id
                and targets.matches(event) and rt.is_allowed_group(event)
                and (not view_sources or view_sources[0].ref.scope.source_epoch == understanding_epoch)
                and rt._reply_trace_epochs.get(group_id, 0) == understanding_epoch
                and not queued_intent.get("_trigger_recalled")
                and (not queued_intent.get("_speech_opportunity") or rt.reply_opportunity_active(event, queued_intent))))
        tools = [*tools, rt.answer_agent.CALCULATE_TOOL]
    elif turn_state_eligible and rt.DIRECT_TURN_UNDERSTANDING_ENABLED:
        understanding_state = rt.turn_understanding.Understanding(targets, image_count=lambda: len(refs),
            available=lambda: (rt._reply_trace_epochs.get(group_id, 0) == understanding_epoch
                and (not queued_intent.get("_speech_opportunity") or rt.reply_opportunity_active(event, queued_intent))))
    if (rt.DIRECT_SAME_NAME_MODEL and controller_state is not None and rt.is_at_me(event)
            and rt.conversation_view.same_name_authors_visible(controller_state.view_sources, targets)):
        preferred = next((entry for entry in all_routes[1:] if entry[0]["model"] == rt.DIRECT_SAME_NAME_MODEL
                          and rt.text_http_config_status(entry[0])["ready"]), None)
        if preferred:
            all_routes.remove(preferred)
            all_routes.insert(0, preferred)
            rt.runtime_stat("same_name_model_selected", model=preferred[0]["model"])
    def observe_answer(stage, data):
        if stage == "controller_context_budget":
            rt.log({"type": stage, **data})
        if stage == "controller_protocol":
            rt.runtime_stat(stage, interaction_id=rt.runtime_interaction_id(event), **data)
        if stage == "tool_result":
            name = data.get("tool")
            rt.runtime_stat("answer_tool", interaction_id=rt.runtime_interaction_id(event),
                tool=name if name in {t["function"]["name"] for t in tools} | rt.text_sending.NAMES else "unknown",
                round=data.get("round"), duration_ms=data.get("duration_ms"),
                returned=data.get("returned") is True)
        rt.trace_reply_event(event, stage, **data)
    answer_deadline = rt.time.monotonic() + max(1, min(240, rt.DIRECT_AGENT_TIMEOUT_SECONDS))
    context_budget = (rt.CONVERSATION_CONTROLLER_CONTEXT_BUDGET_CHARS if controller_state is not None
                      else rt.answer_agent.DEFAULT_CONTEXT_BUDGET)
    if rt.subagent_active(event):
        ledger = rt.answer_budget.Budget(answer_deadline)
        read_shared_ids: set[str] = set()

        def worker_available():
            return (rt.subagent_active(event) and rt.group_id_from_event(event, default=None) == group_id
                and rt._reply_trace_epochs.get(group_id, 0) == understanding_epoch
                and not queued_intent.get("_trigger_recalled")
                and all(shared_available(mid) for mid in read_shared_ids)
                and (controller_state is None or controller_state.available()))

        def worker_permitted(name):
            if not worker_available():
                return False
            if name in {"web_search", "read_url", "read_evidence"}:
                return rt.WEB_SEARCH_CONFIG.enabled
            if name == "read_shared_message":
                return bool(shared_records)
            if name == "search_images":
                return bool(rt.IMAGE_MEMORY_ENABLED and rt.group_access_enabled(group_id))
            return rt.direct_memory_tools_enabled(group_id)

        def worker_memory():
            return rt.build_memory_tools_for_group(group_id)

        async def keep_worker_shared_read(record, text: str, complete: bool, expanded: dict) -> None:
            read_shared_ids.update(record.required_ids)
            await keep_shared_read(record, text, complete, expanded)

        def worker_shared():
            # Text-only: do not mutate the parent's image directory or account roster.
            return rt.shared_messages.SharedMessages(shared_records, group_id=group_id,
                fetch_forward=rt.fetch_forward_message, fetch_message=rt.quote_fetcher_for_group(group_id),
                on_read=keep_worker_shared_read,
                available=lambda mid: worker_available() and shared_available(mid))

        def worker_factory(task, names):
            leases = []
            initial_image_memory = bool(rt.IMAGE_MEMORY_ENABLED and rt.group_access_enabled(group_id))
            if memory_enabled or initial_image_memory:
                if memory_enabled:
                    leases.append(lambda: rt.direct_memory_tools_enabled(group_id))
                if initial_image_memory:
                    leases.append(lambda: bool(rt.IMAGE_MEMORY_ENABLED and rt.group_access_enabled(group_id)))
                for db_path in rt.build_memory_tools_for_group(group_id).database_paths:
                    leases.append(rt.source_lifetime.watch(db_path))
            return rt.subagent_tools.session(task=task, names=names, turn=turn, group_id=group_id,
                search_runtime=rt.WEB_SEARCH_RUNTIME, memory_factory=worker_memory,
                shared_factory=worker_shared, permitted=worker_permitted, context_leases=leases)

        async def worker_complete(session, schemas, allowed, remaining, tokens):
            return await complete(session, schemas, allowed, remaining, tokens, purpose="subagent")

        selected_materials = rt.subagent_context.materials(messages, getattr(prompt, "view_refs", ()))
        if not getattr(prompt, "messages", ()):
            selected_materials = {"current": rt.subagent_context.encode({"kind": "current_input", "content": question,
                "outer_sender": shared_accounts.label(event.get("user_id")), "real_at": rt.is_at_me(event),
                "quoted_roles": "retain_original_speakers"})}
        delegation = rt.subagent.Delegation(budget=ledger, schemas=tools, materials=selected_materials,
            factory=worker_factory, complete=worker_complete, available=worker_available,
            observe=lambda data: rt.log({"type": "subagent_task", **data}))
        tools = [*tools, *rt.subagent.TOOLS]
    rt.runtime_stat("answer_owner", interaction_id=rt.runtime_interaction_id(event),
        owner="controller" if controller_state is not None else "legacy_understanding" if understanding_state is not None else "native",
        candidate_stage=candidate_stage if controller_state is not None else "",
        understanding=understanding_state is not None)
    async def package_answer(result):
        nonlocal last_reason
        search_result = research.outcome()
        # A separately generated spoken script becomes the actual candidate body.
        # It passes the same guard and finalization as any reply.
        if result.delivery is not None and result.delivery.output_mode == "voice":
            spoken = rt.voice_output.script_text(result.delivery.voice_script)
            written_reason = last_reason
            if (rt.voice_output_active(event) and not result.delivery.reply_id and not result.delivery.mention_ids
                    and not result.truncated and spoken
                    and not rt.text_utils.contains_authentication_secret(spoken) and accept(spoken)):
                result = rt.replace(result, text=spoken)
            else:
                last_reason = written_reason
                result = rt.replace(result, delivery=rt.replace(result.delivery, output_mode="text", voice_script=(), voice_translation=""))
        return {"ok": True, "generation_failed": False, "reply": rt.finalize_direct_reply(rt.review_generated_reply(result.text)),
                "guard_reason": last_reason.value, "guard_action": "accept", "delivery": result.delivery,
                "_answer_model_phase": answer_model_phase,
                **({"_conversation_candidate_stage": candidate_stage} if candidate_stage else {}),
                **({"_speech_opt_out_until": own_opt_out_until} if own_opt_out_until is not None else {}),
                **({"_conversation_controller_available": controller_state.available} if controller_state is not None else {}),
                **({"_subagent_available": delegation.valid} if delegation is not None else {})}, search_result

    text_turn = queued_intent.get("_text_turn")
    if isinstance(text_turn, rt.text_sending.TextTurn) and action_outputs is not None:
        # The outer delivery owner exists even when view projection falls back
        # and this generation has no controller/send_text tool.
        text_turn.external = action_outputs.external
    if not isinstance(text_turn, rt.text_sending.TextTurn) or controller_state is None:
        text_turn = None
    if text_turn is not None:
        text_turn.deadline = answer_deadline
        if ledger is None:
            ledger = rt.answer_budget.Budget(answer_deadline)

    meme_id_set = frozenset(item['meme_id'] for item in meme_items)
    meme_store_ref = rt.meme_store(group_id) if meme_id_set else None

    async def prepare_meme_candidate(meme_id: str):
        if not rt.MEME_STICKERS_ENABLED or meme_store_ref is None or meme_id not in meme_id_set:
            return None
        return await rt.asyncio.to_thread(meme_store_ref.load_for_send, meme_id)

    async def send_text_candidate(candidate, timeout):
        if not rt.TEXT_SEND_TOOL_ENABLED:
            return text_turn.receipt('not_sent', reason='unavailable')
        generated, evidence = await package_answer(candidate)
        receipt = await text_turn.send(generated, evidence, timeout)
        if receipt.get("status") == "sent":
            arrival_reader.acknowledge_sent(receipt.get("message_id", ""))
            if own_opt_out_until is not None:
                text_turn.closed = True
        rt.runtime_stat("text_send", interaction_id=rt.runtime_interaction_id(event),
                        status=receipt["status"], count=text_turn.sent_count)
        return receipt

    async def send_meme_candidate(payload, timeout):
        if not rt.MEME_STICKERS_ENABLED or meme_store_ref is None:
            return {'status': 'not_sent', 'reason': 'unavailable'}
        meme_id, reply_id, loaded = payload
        raw, meta = loaded
        label = f"[表情包：{meta['name']}]"
        interaction_id = rt.runtime_interaction_id(event)

        async def deliver_one():
            segments = ([{'type': 'reply', 'data': {'id': reply_id}}] if reply_id else [])
            segments.append({'type': 'image', 'data': {
                'file': 'base64://' + rt.base64.b64encode(raw).decode('ascii'),
                'sub_type': 1, 'summary': '[动画表情]',
            }})
            followup = bool(rt.CONVERSATION_CANDIDATE_STAGE == 'context' and text_turn.has_output and rt.MIN_SECONDS_BETWEEN_REPLIES > 0)
            text_turn.dispatching = True
            rt.trace_reply_event(event, "send_start", message=segments, failure_notice=False)
            send_start = rt.runtime_now()
            scope_token = rt._outbound_dedupe_scope.set(interaction_id)
            try:
                data, suppressed = await rt.send_group_msg_rate_limited(
                    group_id, segments, once=True,
                    scope=f"meme-{meme_id}:{interaction_id}",
                    before_send=lambda: '' if (rt.MEME_STICKERS_ENABLED and text_turn.available() and not text_turn.closed) else 'text_source_changed',
                    text_followup=followup,
                )
                if reply_id and not suppressed and rt.outbound.definitely_rejected(data):
                    segments = segments[1:]
                    data, suppressed = await rt.send_group_msg_rate_limited(
                        group_id, segments, once=True,
                        scope=f"meme-{meme_id}-plain:{interaction_id}",
                        before_send=lambda: '' if (rt.MEME_STICKERS_ENABLED and text_turn.available() and not text_turn.closed) else 'text_source_changed',
                        text_followup=followup,
                    )
            finally:
                rt._outbound_dedupe_scope.reset(scope_token)
            rt.trace_reply_event(event, "send_result", response=data, suppressed=suppressed,
                                 duration_ms=rt.runtime_elapsed_ms(send_start))
            receipt_id = rt.chat_archive.outbound_message_id(data)
            if suppressed or not rt.send_group_msg_succeeded(data) or not receipt_id:
                if not suppressed and not rt.outbound.definitely_rejected(data):
                    return {'status': 'delivery_unknown'}
                return {'status': 'not_sent', 'reason': (data or {}).get('suppressed_reason') or 'not_delivered'}
            if text_turn.available():
                rt.remember_bot_reply(group_id, label, event.get('self_id'))
                rt.recent_messages_for_group(group_id)[-1]['message_id'] = receipt_id
                if rt.CONTEXT_PERSIST_ENABLED:
                    await rt.save_context_cache_async()
                rt.mark_user_replied(group_id, event.get('user_id'))
            rt._meme_last_sent_at[group_id] = rt.time.monotonic()
            await rt.asyncio.to_thread(meme_store_ref.record_bot_use, meme_id)
            return {'status': 'sent', 'message_id': receipt_id, 'meme_id': meme_id, 'label': label}

        receipt = await text_turn.send_meme(deliver_one, timeout)
        if receipt.get("status") == "sent":
            arrival_reader.acknowledge_sent(receipt.get("message_id", ""))
            if own_opt_out_until is not None:
                text_turn.closed = True
        rt.runtime_stat("meme_send", interaction_id=rt.runtime_interaction_id(event),
                        status=receipt["status"], count=len(text_turn.meme_receipts))
        return receipt

    def live_arrivals(limit: int) -> str:
        queued_ids = (rt.reply_queue.queued_direct_message_ids(group_id, queues=rt._reply_queue_by_group)
                      if candidate_stage == "context" else set())
        records = [m for m in rt.recent_messages_for_group(group_id)
                   if not queued_ids or rt.reply_actions.message_id(m) not in queued_ids]
        return arrival_reader.collect(records, limit,
            **({"report_omitted": True} if candidate_stage == "continuity" else {}))

    if (ledger is None and rt.GLM_RESOLVED_REPLY_ENABLED and controller_state is not None
            and any(route["model"].casefold() == rt.glm_group_reply.MODEL for route, _ in all_routes)):
        ledger = rt.answer_budget.Budget(answer_deadline)
    controller_system = (rt.transcript_prompt.concise_controller_system(messages[0]["content"])
                         if controller_state is not None and messages and messages[0]["role"] == "system" else "")
    if initial_snapshot is not None and controller_state is not None:
        used_chars = sum(len(rt.json.dumps(message, ensure_ascii=False)) for message in messages)
        initial_delta = live_arrivals(min(8000, max(0, context_budget - 4000 - used_chars)))
        if initial_delta.strip():
            messages.insert(len(messages) - 1, {"role": "user", "content": rt.json.dumps({
                "ref": "a0", "kind": "message_delta", "coverage": "new_visible_messages_only",
                "content": initial_delta}, ensure_ascii=False)})
            controller_state.observations.add("a0")
    result = await rt.answer_agent.run(messages, tools=tools, complete=complete, execute=execute,
        draw_in_progress=lambda: rt.DRAW_FLIGHT.in_progress(group_id, event.get("user_id"), understanding_epoch),
        accept=accept, repair=lambda _: rt.model_output.naturalness_retry_instruction(last_reason),
        timeout=rt.DIRECT_AGENT_TIMEOUT_SECONDS, max_rounds=rt.DIRECT_AGENT_MAX_ROUNDS, targets=targets,
        context_budget=context_budget,
        visible_history=getattr(prompt, "visible_history", ()),
        reply_required=rt.is_at_me(event) or speak_request,
        participation_required=targets is not None and not speak_request,
        opportunity=queued_intent.get("_speech_opportunity") is True,
        understanding=understanding_state,
        controller=controller_state,
        opt_out_enabled=opt_out_active,
        **({"voice_enabled": True} if rt.voice_output_active(event) else {}),
        commit_opt_out=commit_opt_out if opt_out_active or (controller_state is not None and controller_state.opt_out_enabled) else None,
        custom_role=custom_role,
        arrivals=live_arrivals,
        observe=observe_answer,
        **({"text_turn": text_turn, "send_text": send_text_candidate} if text_turn is not None else {}),
        **({"meme_ids": meme_id_set, "prepare_meme": prepare_meme_candidate, "send_meme": send_meme_candidate}
           if text_turn is not None and meme_id_set else {}),
        **({"action_outputs": action_outputs} if action_outputs is not None else {}),
        **({"budget": ledger} if ledger is not None else {}),
        **({"delegation": delegation} if delegation is not None else {}))
    if ledger is not None:
        result = rt.replace(result, output_tokens=ledger.used, tool_calls=ledger.tool_calls)
    if delegation is not None and not delegation.valid():
        return {"ok": False, "generation_failed": True, "reply": "", "action": "undecided",
                "reason": "subagent_source_changed"}, research.outcome()
    if text_turn is not None and (text_turn.uncertain or (text_turn.has_output and (result.completed or not result.text))):
        return {"ok": not text_turn.uncertain, "generation_failed": False, "reply": "",
                "action": "sent", "delivery": rt.reply_actions.Delivery("speak"),
                "reason": result.reason}, research.outcome()
    if action_outputs is not None and (action_outputs.has_output or action_outputs.speak_queued) and (result.completed or not result.text):
        return {"ok": True, "generation_failed": False, "reply": "", "action": "sent",
                "delivery": rt.reply_actions.Delivery("speak"), "reason": result.reason}, research.outcome()
    silent = result.delivery is not None and result.delivery.action == "silence"
    rt.log({"type": "direct_answer_agent", "ok": bool(result.text) or silent, "reason": result.reason,
         "action": "silence" if silent else "speak" if result.text else "failed",
         "rounds": result.rounds, "tool_calls": result.tool_calls, "output_tokens": result.output_tokens,
         "truncated": result.truncated})
    search_result = research.outcome()
    if (result.reason in {"participation_decision_missing", "understanding_source_changed", "controller_source_changed"}
            or (targets is not None and not targets.reply_required and result.delivery is None and not result.text)):
        return {"ok": False, "generation_failed": True, "reply": "", "action": "undecided",
                "reason": result.reason}, search_result
    if silent:
        return {"ok": True, "generation_failed": False, "reply": "", "action": "silence", "delivery": result.delivery}, search_result
    if not result.text:
        return rt._failed_direct_generation(group_id, result.reason or "direct_model_empty"), search_result
    return await package_answer(result)

async def process_direct_reply_intent(rt: Any, group_id: int, queued_intent: dict[str, Any]) -> dict[str, Any]:
    if not rt.sender_access_permitted(queued_intent.get("event") or {}):
        return {"ok": True, "replied": False, "ignored": "blocked_user"}
    pending_id = rt.uuid.uuid4().hex
    owners = rt._direct_reply_inflight_groups.setdefault(group_id, set())
    owners.add(pending_id)
    try:
        return await rt._process_direct_reply_intent(group_id, queued_intent, pending_id=pending_id)
    finally:
        queued_intent.pop("_text_turn", None)
        queued_intent.pop("_action_outputs", None)
        try:
            rt.drop_last_bot_pending_reply(group_id, pending_id=pending_id)
        finally:
            owners.discard(pending_id)
            if not owners and rt._direct_reply_inflight_groups.get(group_id) is owners:
                rt._direct_reply_inflight_groups.pop(group_id, None)

async def _process_direct_reply_intent(rt: Any, group_id: int, queued_intent: dict[str, Any], *, pending_id: str) -> dict[str, Any]:
    event = queued_intent.get("event") or {}
    opportunity = queued_intent.get("_speech_opportunity") is True
    opportunity_epoch = rt._reply_trace_epochs.get(group_id, 0)
    # A1's source lifetime must not depend on the disabled F5 intent/guard.
    # Capture enrollment now so disabling a switch mid-request cannot release
    # an already revoked view. The ordinary-group path is unchanged.
    view_source_guard = rt.conversation_view_active(event) and rt.group_id_from_event(event) == group_id
    controller_source_guard = rt.conversation_controller_active(event) and rt.group_id_from_event(event) == group_id
    if opportunity and (not rt.reply_opportunity_active(event, queued_intent) or rt.group_id_from_event(event) != group_id):
        return {"ok": True, "replied": False, "ignored": "speech_opportunity_disabled"}
    if (opportunity or queued_intent.get("_atmosphere_entry")) and rt.speech_opt_out_blocks(event):
        return {"ok": True, "replied": False, "ignored": "speech_opt_out"}
    # An older queued task may have committed after the @ arrived. Resume again
    # when its own required turn starts, before accepting any new decision.
    if rt.group_id_from_event(event) == group_id:
        rt.resume_speech_on_at(event)
    model_actions = rt.direct_reply_actions_active(event) and rt.group_id_from_event(event) == group_id
    user_text = str(queued_intent.get("user_text") or "")
    prompt_user_text = rt.reply_queue.coalesced_user_text_for_prompt(queued_intent, default=user_text)
    search_user_text = rt.reply_queue.coalesced_user_text_for_search(queued_intent, default=user_text)
    media_context = str(queued_intent.get("media_context") or "（当前消息没有图片识别结果）")
    ocr_prompt_wait: dict[str, Any] = {"included": False, "status": "not_scheduled", "wait_ms": 0}
    trigger = queued_intent.get("trigger") or "at"
    start = rt.runtime_now()
    interaction_id = str(queued_intent.get("_perf_interaction_id") or rt.runtime_interaction_id(event))
    queue_wait_ms = int(queued_intent.get("_perf_queue_wait_ms") or rt.runtime_elapsed_ms(queued_intent.get("_perf_enqueued_at")))
    rt.trace_reply_event(event, "dequeued", queue_wait_ms=queue_wait_ms,
        coalesced_count=rt.reply_queue.coalesced_count(queued_intent), question=prompt_user_text)
    event_received_at = queued_intent.get("_perf_event_received_at")
    prompt_build_ms = 0
    generation_ms = 0
    search_ms = 0
    conversation_frame = rt.build_runtime_conversation_frame(
        queued_intent,
        route=rt.dialogue_frame.DialogueRoute.DIRECT,
        trigger=trigger,
        current_user_text=user_text,
        prompt_user_text=prompt_user_text,
        search_user_text=search_user_text,
        base_context_text=queued_intent.get("base_context_text") or user_text,
        initial_media_context=media_context,
        media_pending=queued_intent.get("ocr_task") is not None,
    )
    perf: dict[str, Any] = {
        "interaction_id": interaction_id,
        "queue_wait_ms": queue_wait_ms,
        "event_received_at": event_received_at,
        "coalesced_count": rt.reply_queue.coalesced_count(queued_intent),
        "coalesce_window_ms": int(queued_intent.get("_coalesced_window_ms") or 0),
        "trace_queue_status": "ok",
        "trace_context_status": "not_reached",
        "trace_retrieval_status": "not_reached",
        "trace_planning_status": "not_reached",
        "trace_generation_status": "not_reached",
        "trace_validation_status": "not_reached",
        "trace_send_status": "not_reached",
        "trace_context_ms": 0,
        "trace_validation_ms": 0,
        "trace_send_ms": 0,
    }
    trace_current_stage = "context"
    search_result: dict[str, Any] = {}
    if queued_intent.get("_trigger_recalled"):
        result = {"ok": True, "replied": False, "ignored": "direct_message_recalled", "trigger": trigger}
        rt.record_direct_reply_runtime_result(group_id, event, trigger=trigger, result=result, output_len=0, duration_start=start, perf=perf)
        return result
    text_turn = None
    last_attached_capsule: dict[str, Any] = {}
    def record_delivery_result(*args, **kwargs):
        if text_turn is None:
            rt.record_direct_reply_runtime_result(*args, **kwargs)
        else:
            outcome = kwargs.get("result", {})
            rt.trace_reply_event(event, "text_delivery", replied=bool(outcome.get("replied")),
                ignored=outcome.get("ignored", ""), sequence=text_turn.sent_count + 1)

    async def deliver_generated(generated, search_result):
        nonlocal last_attached_capsule
        if generated.get("reply") and not generated.get("generation_failed"):
            rt.trace_reply_event(event, "editor", enabled=False, outcome="disabled", duration_ms=0)
        perf["prompt_build_ms"] = prompt_build_ms
        perf["generation_ms"] = generation_ms
        perf["search_ms"] = search_ms
        perf["e2e_ms"] = rt.interaction_e2e_ms(interaction_id, event_received_at)
        perf["guard_action"] = str(generated.get("guard_action") or "none")
        perf["guard_reason"] = str(generated.get("guard_reason") or "none")
        if opportunity and (not rt.reply_opportunity_active(event, queued_intent) or generated.get("generation_failed")):
            return {"ok": True, "replied": False, "ignored": "speech_opportunity_unavailable"}
        if model_actions and generated.get("action") == "undecided":
            # A malformed candidate decision is a local failure, not an invitation
            # to post either its unsolicited draft or a failure notice to the group.
            perf["trace_generation_status"] = "failed"
            perf["trace_validation_status"] = "failed"
            perf["trace_send_status"] = "skipped"
            result = {"ok": False, "replied": False, "generation_failed": True,
                      "ignored": "direct_participation_undecided", "reason": generated.get("reason"),
                      "trigger": trigger, "queue_remaining": rt.reply_queue_size(group_id)}
            record_delivery_result(group_id, event, trigger=trigger, result=result, output_len=0, duration_start=start, perf=perf)
            return result
        if model_actions and generated.get("action") == "silence" and not generated.get("generation_failed"):
            perf["trace_validation_status"] = "ok"
            perf["trace_send_status"] = "skipped"
            result = {"ok": True, "replied": False,
                      "ignored": "direct_model_silent",
                      "trigger": trigger, "queue_remaining": rt.reply_queue_size(group_id)}
            rt.log({"type": "direct_reply_action", "action": "silence"})
            record_delivery_result(group_id, event, trigger=trigger, result=result, output_len=0, duration_start=start, perf=perf)
            return result
        delivery = generated.get("delivery")
        reply = str(generated.get("reply") or "")
        reason = str(generated.get("reason") or "")
        generation_failed = bool(generated.get("generation_failed"))
        rt.trace_reply_event(event, "validation", failed=generation_failed, reason=reason, text=reply,
                          guard_reason=generated.get("guard_reason"), guard_action=generated.get("guard_action"))
        if not reply:
            reply = rt.pick_template("model_error", str(group_id or ""))
            reason = reason or "direct_model_empty"
            generation_failed = True
        if generation_failed:
            if reason == "direct_naturalness_failed":
                if perf["trace_generation_status"] == "ok":
                    perf["trace_validation_status"] = "failed"
            elif perf["trace_generation_status"] == "ok":
                perf["trace_generation_status"] = "failed"
        else:
            perf["trace_validation_status"] = "ok"
        if generation_failed:
            reason = rt.reply_processing.generation_failure_reason(reason)
            reply = rt.direct_failure_notice_for_event(event, reason)
        elif reply:
            search_backed = rt.search_result_has_usable_evidence(search_result)
            visible_prefix, visible_reply_segment, visible_body_budget = rt.search_reply_visible_envelope(
                event,
                route="direct",
                total_max_chars=rt.direct_max_output_chars(),
            )
            if model_actions and type(delivery) is rt.reply_actions.Delivery:
                visible_reply_segment = ""
                cap = rt.direct_max_output_chars()
                visible_body_budget = max(1, cap - len(visible_prefix) - len(rt.reply_actions.render(delivery, ""))) if cap else 0
            reply = rt.naturalize_search_backed_reply(
                reply,
                user_text=search_user_text,
                search_result=search_result,
                route="direct",
                max_chars=visible_body_budget,
            )
        else:
            search_backed = False
            visible_prefix = ""
            visible_reply_segment = ""
        # Format only the completed body: stripped code fences must not expose code
        # to a second prose-cleanup pass. Send and successful history share this text.
        reply = rt.plain_text_reply(reply)
        if not reply.strip():
            reason = rt.reply_processing.generation_failure_reason(reason or "direct_model_empty")
            reply = rt.direct_failure_notice_for_event(event, reason)
            generation_failed = True
        if generation_failed:
            outbound_reply = reply
        elif model_actions and type(delivery) is rt.reply_actions.Delivery:
            if (not opportunity and not delivery.reply_id and delivery.output_mode != "voice"
                    and not (text_turn is not None and text_turn.sent_count > 0)
                    and _has_intervening_group_message(rt, group_id, event)):
                req_id = rt.message_id_from_event(event)
                if req_id:
                    delivery = rt.replace(delivery, reply_id=req_id)
            if rt.REPLY_PREFIX:
                reply = rt.REPLY_PREFIX + reply
            outbound_reply = rt.reply_actions.segments(delivery, reply)
        elif search_backed:
            outbound_reply = f"{visible_reply_segment}{visible_prefix}{reply}"
        else:
            if rt.REPLY_PREFIX:
                reply = rt.REPLY_PREFIX + reply
            outbound_reply = rt.reply_message_for_event(event, reply)
        voice_requested = bool(not generation_failed and model_actions
            and type(delivery) is rt.reply_actions.Delivery and delivery.output_mode == "voice")
        voice_audio = None
        text_outbound_reply = outbound_reply
        if voice_requested:
            voice_start = rt.runtime_now()
            if not rt.voice_output_active(event):
                voice_status = "disabled"
            elif delivery.reply_id or delivery.mention_ids:
                voice_status = "text_delivery"
            elif rt.voice_output.script_text(delivery.voice_script) != reply:
                # Later editing/consistency repair owns the final body. Never read
                # the stale script if that body changed; send the accepted text.
                voice_status = "script_changed"
            else:
                audio = await rt.VOICE_OUTPUT_CLIENT.synthesize(delivery.voice_script)
                voice_status = audio.status
                if audio.status == "ok":
                    voice_audio = audio
                    outbound_reply = audio.segments()
            rt.increment_runtime_counter("voice_output_" + voice_status)
            rt.emit_perf_stat("voice_synthesis", group_id=group_id, duration_ms=rt.runtime_elapsed_ms(voice_start),
                           output_len=len(reply), reason=voice_status, ok=voice_audio is not None)
        def speech_send_check() -> str:
            if text_turn is not None and (not text_turn.available() or text_turn.closed):
                return "text_source_changed"
            if not rt.sender_access_permitted(event):
                return "blocked_user"
            if voice_requested and (not rt.voice_output_active(event)
                    or rt._reply_trace_epochs.get(group_id, 0) != opportunity_epoch
                    or queued_intent.get("_trigger_recalled")):
                return "voice_source_changed"
            if view_source_guard and (rt._reply_trace_epochs.get(group_id, 0) != opportunity_epoch
                                      or queued_intent.get("_trigger_recalled")):
                return "conversation_view_source_changed"
            if controller_source_guard and (not rt.conversation_controller_active(event)
                                            or not rt.is_allowed_group(event)):
                return "controller_source_changed"
            worker_available = generated.get("_subagent_available")
            if worker_available is not None and not worker_available():
                return "subagent_source_changed"
            controller_available = generated.get("_conversation_controller_available")
            if controller_available is not None and not controller_available():
                return "controller_source_changed"
            if opportunity:
                if generation_failed:
                    return "speech_opportunity_unavailable"
                if not rt.reply_opportunity_active(event, queued_intent):
                    return "speech_opportunity_disabled"
            if (opportunity or queued_intent.get("_atmosphere_entry")) and rt.speech_opt_out_blocks(event, own_until=generated.get("_speech_opt_out_until")):
                return "speech_opt_out"
            if opportunity and (rt._reply_trace_epochs.get(group_id, 0) != opportunity_epoch or queued_intent.get("_trigger_recalled")):
                return "speech_opportunity_source_changed"
            return ""
        send_options = {"before_send": speech_send_check} if text_turn is not None or voice_requested or view_source_guard or opportunity or rt.speech_opt_out_active(event) else {}
        if text_turn is not None:
            if text_turn.duplicate(reply):
                return {"ok": True, "replied": False, "ignored": "duplicate_text"}
            if rt.CONVERSATION_CANDIDATE_STAGE == 'context' and text_turn.has_output and rt.MIN_SECONDS_BETWEEN_REPLIES > 0:
                send_options['text_followup'] = True
            text_turn.dispatching = True
        send_start = rt.runtime_now()
        def present_text(message):
            if generation_failed:
                return message
            return rt.outbound.forward_long_reply(message, text=reply,
                self_id=rt.bot_id_for_event(event))

        outbound_reply = present_text(outbound_reply)
        rt.trace_reply_event(event, "send_start", message=outbound_reply, failure_notice=generation_failed)
        voice_token = rt.voice_output.ARCHIVE_TRANSCRIPT.set((group_id, reply) if voice_audio else None)
        scope_token = rt._outbound_dedupe_scope.set(interaction_id)
        try:
            data, suppressed = await rt.send_group_msg_rate_limited(
                group_id,
                outbound_reply,
                once=not generation_failed,
                **send_options,
                **({"scope": interaction_id} if model_actions else {}),
            )
            if voice_audio and not suppressed and rt.outbound.definitely_rejected(data):
                rt.voice_output.ARCHIVE_TRANSCRIPT.set(None)
                voice_audio = None
                outbound_reply = present_text(text_outbound_reply)
                rt.increment_runtime_counter("voice_output_send_rejected")
                data, suppressed = await rt.send_group_msg_rate_limited(
                    group_id, outbound_reply, once=True, scope=interaction_id, **send_options)
            elif (not voice_audio and model_actions and not generation_failed and type(delivery) is rt.reply_actions.Delivery
                    and delivery.reply_id and not suppressed and rt.outbound.definitely_rejected(data)):
                rt.trace_reply_event(event, "send_result", response=data, suppressed=False,
                                  duration_ms=rt.runtime_elapsed_ms(send_start), phase="quoted_rejected")
                delivery = rt.replace(delivery, reply_id="", mention_ids=())
                outbound_reply = present_text(rt.reply_actions.segments(delivery, reply))
                rt.trace_reply_event(event, "delivery_fallback", reason="platform_rejected_quote", message=outbound_reply)
                data, suppressed = await rt.send_group_msg_rate_limited(group_id, outbound_reply, once=True, scope=interaction_id, **send_options)
        except Exception as exc:
            rt.trace_reply_event(event, "completed", status="failed", reason="send_exception", error_type=type(exc).__name__)
            try:
                perf["trace_send_ms"] = rt.runtime_elapsed_ms(send_start)
                perf["e2e_ms"] = rt.interaction_e2e_ms(interaction_id, event_received_at)
            except Exception:
                pass
            perf["trace_send_status"] = "failed"
            result = rt.reply_processing.direct_reply_send_failed_result(
                trigger=trigger, response={"ok": False, "error": "send_exception"})
            record_delivery_result(group_id, event, trigger=trigger,
                result=result, output_len=0, duration_start=start, perf=perf)
            raise
        finally:
            rt._outbound_dedupe_scope.reset(scope_token)
            rt.voice_output.ARCHIVE_TRANSCRIPT.reset(voice_token)
        perf["trace_send_ms"] = rt.runtime_elapsed_ms(send_start)
        rt.trace_reply_event(event, "send_result", response=data, suppressed=suppressed, duration_ms=perf["trace_send_ms"])
        perf["e2e_ms"] = rt.interaction_e2e_ms(interaction_id, event_received_at)
        if suppressed and data.get("suppressed_reason"):
            perf["trace_send_status"] = "skipped"
            result = {"ok": True, "replied": False, "ignored": data["suppressed_reason"], "trigger": trigger}
            record_delivery_result(group_id, event, trigger=trigger, result=result, output_len=0, duration_start=start, perf=perf)
            return result
        if suppressed:
            perf["trace_send_status"] = "suppressed"
            rt.drop_last_bot_pending_reply(group_id, pending_id=pending_id)
            result = rt.reply_processing.direct_reply_duplicate_result(
                trigger=trigger,
                queue_remaining=rt.reply_queue_size(group_id),
            )
            record_delivery_result(group_id, event, trigger=trigger, result=result, output_len=len(reply), duration_start=start, perf=perf)
            return result
        if data.get("error") == "forward_receipt_missing" and rt.is_at_me(event):
            notice, skipped = await rt.send_group_msg_rate_limited(
                group_id, "刚才那张聊天记录没收到 QQ 的送达确认。", once=True,
                scope=str(rt.message_id_from_event(event)), before_send=speech_send_check)
            rt.trace_reply_event(event, "forward_delivery_notice", suppressed=skipped,
                              confirmed=bool(not skipped and rt.send_group_msg_succeeded(notice)
                                             and rt.chat_archive.outbound_message_id(notice)))
        if text_turn is not None and not rt.outbound.definitely_rejected(data) and (
                not rt.send_group_msg_succeeded(data) or not rt.chat_archive.outbound_message_id(data)):
            return {"ok": False, "replied": False, "_delivery_unknown": True}
        if not rt.send_group_msg_succeeded(data):
            perf["trace_send_status"] = "failed"
            rt.drop_last_bot_pending_reply(group_id, pending_id=pending_id)
            rt.log({
                "type": "direct_reply_send_failed",
                "group_id": group_id,
                "user_id": event.get("user_id"),
                "generation_failed": generation_failed,
                "error": data.get("error") if isinstance(data, dict) else "",
                "status_code": data.get("status_code") if isinstance(data, dict) else None,
                "onebot_status": str(data.get("status") or "")[:40] if isinstance(data, dict) else "",
            })
            if generation_failed:
                result = rt.reply_processing.direct_reply_generation_failed_result(
                    trigger=trigger,
                    reason=reason or "direct_model_empty",
                    queue_remaining=rt.reply_queue_size(group_id),
                    failure_notice_sent=False,
                    response=data,
                )
                record_delivery_result(group_id, event, trigger=trigger, result=result, output_len=len(reply), duration_start=start, perf=perf)
                return result
            result = rt.reply_processing.direct_reply_send_failed_result(
                trigger=trigger,
                response=data,
            )
            record_delivery_result(group_id, event, trigger=trigger, result=result, output_len=len(reply), duration_start=start, perf=perf)
            return result
        perf["trace_send_status"] = "ok"
        if text_turn is not None and not text_turn.available():
            # Delivery already happened; retain its receipt but do not resurrect
            # cleared context/feedback after invalidation during transport.
            text_turn.closed = True
            result = rt.reply_processing.direct_reply_success_result(
                trigger=trigger, queue_remaining=rt.reply_queue_size(group_id))
            result["_text_receipt"] = {"message_id": rt.chat_archive.outbound_message_id(data), "text": reply}
            record_delivery_result(group_id, event, trigger=trigger, result=result,
                output_len=len(reply), duration_start=start, perf=perf)
            return result
        if generation_failed:
            rt.drop_last_bot_pending_reply(group_id, pending_id=pending_id)
            rt.remember_bot_reply(group_id, rt.message_to_text(reply, include_at=False), event.get("self_id"))
            failure_item = rt.recent_messages_for_group(group_id)[-1]
            failure_item["annotation"] = "平台错误提示：本轮回答生成失败（" + reason + "），没有生成有效正文；不是正常回答或主动撤回。"
            sent_id = rt.chat_archive.outbound_message_id(data)
            if sent_id:
                failure_item["message_id"] = sent_id
            if rt.CONTEXT_PERSIST_ENABLED:
                await rt.save_context_cache_async()
            rt.log({"type": "direct_generation_failed_notice_sent", "group_id": group_id, "user_id": event.get("user_id"), "reason": reason})
            result = rt.reply_processing.direct_reply_generation_failed_result(
                trigger=trigger,
                reason=reason or "direct_model_empty",
                queue_remaining=rt.reply_queue_size(group_id),
                failure_notice_sent=True,
                response=data,
            )
            record_delivery_result(group_id, event, trigger=trigger, result=result, output_len=len(reply), duration_start=start, perf=perf)
            return result
        web_research_status = rt.search_provenance.from_outcome(search_result)
        capsule = rt.evidence_capsule.normalize(search_result.get("public_evidence")) if search_result.get("model_owned") is True else {}
        if capsule and capsule == last_attached_capsule:
            capsule = {}
        elif capsule:
            last_attached_capsule = capsule
        if model_actions:
            rt.remember_bot_reply(group_id, reply, event.get("self_id"), web_research_status=web_research_status, public_evidence=capsule)
            item = rt.recent_messages_for_group(group_id)[-1]
            sent_message_id = rt.chat_archive.outbound_message_id(data)
            if sent_message_id:
                item["message_id"] = sent_message_id
            item["delivery"] = rt.reply_actions.history_delivery(delivery)
            item["annotation"] = rt.reply_actions.history_note(delivery, queued_intent["_reply_action_targets"])
            if voice_audio:
                item["annotation"] += "；实际发送语音，所记正文为语音合成输入文本"
            if rt.CONTEXT_PERSIST_ENABLED:
                await rt.save_context_cache_async()
        elif capsule:
            rt.replace_last_bot_pending_reply(group_id, reply, event.get("self_id"), pending_id=pending_id, web_research_status=web_research_status, public_evidence=capsule)
        elif web_research_status:
            rt.replace_last_bot_pending_reply(group_id, reply, event.get("self_id"), pending_id=pending_id, web_research_status=web_research_status)
        else:
            rt.replace_last_bot_pending_reply(group_id, reply, event.get("self_id"), pending_id=pending_id)
        rt.mark_user_replied(group_id, event.get("user_id"))
        result = rt.reply_processing.direct_reply_success_result(
            trigger=trigger,
            queue_remaining=rt.reply_queue_size(group_id),
        )
        record_delivery_result(group_id, event, trigger=trigger, result=result, output_len=len(reply), duration_start=start, perf=perf)
        if text_turn is not None:
            result["_text_receipt"] = {"message_id": rt.chat_archive.outbound_message_id(data),
                                      "text": reply}
        return result

    meme_turn_candidate = bool(rt.MEME_STICKERS_ENABLED and not rt.telegram_adapter.is_telegram_private(group_id))
    initial_text_enabled = bool(rt.TEXT_SEND_TOOL_ENABLED)
    if ((initial_text_enabled or meme_turn_candidate) and model_actions
            and rt.DIRECT_ANSWER_AGENT_ENABLED and controller_source_guard
            and (not opportunity or bool(queued_intent.get("_atmosphere_entry")))
            and not event.get("_speak_command")):
        text_turn = rt.text_sending.TextTurn(deliver_generated, available=lambda: (
            (rt.TEXT_SEND_TOOL_ENABLED if initial_text_enabled else rt.MEME_STICKERS_ENABLED)
            and rt.conversation_controller_active(event) and rt.direct_reply_actions_active(event)
            and rt.is_allowed_group(event) and rt.sender_access_permitted(event)
            and rt.group_id_from_event(event, default=None) == group_id
            and rt._reply_trace_epochs.get(group_id, 0) == opportunity_epoch
            and not queued_intent.get("_trigger_recalled")
            and (not opportunity or rt.reply_opportunity_active(event, queued_intent))),
            limit=3 if rt.CONVERSATION_CANDIDATE_STAGE == 'context' else 2,
            allow_send_text=initial_text_enabled)
        queued_intent["_text_turn"] = text_turn
    try:
        if not model_actions:
            rt.remember_bot_pending_reply(group_id, user_text, event.get("self_id"), pending_id=pending_id)
        prompt_start = rt.runtime_now()
        if rt.OCR_INCLUDE_IN_PROMPT:
            ocr_prompt_wait = await rt.wait_direct_ocr_task(queued_intent, wait_ms=rt.OCR_DIRECT_PROMPT_WAIT_MS)
            media_context = str(ocr_prompt_wait.get("media_context") or media_context)
            prompt_media_context = media_context
            perf["trace_context_ms"] = ocr_prompt_wait.get("wait_ms", 0)
            context_wait_status = str(ocr_prompt_wait.get("status") or "unknown")
            perf["trace_context_status"] = (
                "ok"
                if ocr_prompt_wait.get("included")
                else "skipped"
                if context_wait_status in {"completed", "timeout", "not_scheduled"}
                else "failed"
            )
        else:
            prompt_media_context = "（当前消息没有图片识别结果）"
            perf["trace_context_status"] = "skipped"
        trace_current_stage = "retrieval"
        use_answer_agent = rt.DIRECT_ANSWER_AGENT_ENABLED and event.get("message_type") != "private" and rt.group_id_from_event(event) == group_id
        full_search_question = search_user_text
        search_user_text, inherited_search_subject = rt.WEB_SEARCH_RUNTIME.resolve_subject(
            group_id, event.get("user_id"), search_user_text,
        )
        if use_answer_agent and not inherited_search_subject:
            search_user_text = full_search_question
        search_result: dict[str, Any] = {}
        subject_message_ids = tuple(dict.fromkeys(mid for mid in (
            rt.message_id_from_event(event),
            *(str(item.get("message_id") or "").strip()
              for item in queued_intent.get("_coalesced_items") or () if isinstance(item, dict)),
        ) if mid))
        if not inherited_search_subject and not model_actions:
            rt.WEB_SEARCH_RUNTIME.remember_subject(group_id, event.get("user_id"), search_user_text,
                message_ids=subject_message_ids)
        search_ms = 0
        perf["trace_retrieval_status"] = "skipped"
        trace_current_stage = "planning"
        prompt_event = dict(event)
        if queued_intent.get("_reply_context_snapshot") is not None:
            prompt_event["_reply_context_snapshot"] = queued_intent["_reply_context_snapshot"]
        if type(conversation_frame) is rt.dialogue_frame.ConversationFrame:
            prompt_event["_conversation_frame"] = conversation_frame
        prompt_event["_conversation_fact_mode"] = rt.search_fact_mode_for_result(search_result)
        prompt_group_allowed = rt.is_allowed_group(event)
        prompt = await rt.build_prompt_async(
            prompt_event,
            prompt_user_text,
            prompt_media_context,
            external_search_context=("本轮尚未联网或查档，可由回答模型按需调用工具。" if use_answer_agent else ""),
        )
        # Off-loop retrieval can finish after deletion/revocation. Do not pass
        # that material to a provider, even if the renderer read a newer epoch.
        if (rt._reply_trace_epochs.get(group_id, 0) != opportunity_epoch
                or queued_intent.get("_trigger_recalled")
                or rt.is_allowed_group(event) != prompt_group_allowed):
            return {"ok": True, "replied": False, "ignored": "direct_context_changed"}
        rt.trace_reply_event(event, "context", messages=rt.model_client.safe_chat_messages(getattr(prompt, "messages", ())),
                          prompt=str(prompt), media_context=prompt_media_context)
        # Keep search latency separately observable instead of double-counting it
        # inside prompt construction (OCR wait remains part of prompt_build_ms).
        prompt_build_ms = max(0, rt.runtime_elapsed_ms(prompt_start) - search_ms)
        perf["trace_planning_status"] = "ok"
        direct_model_profile = rt.direct_profile_for_intent(queued_intent, media_context=media_context)
        direct_model_strong = direct_model_profile == "strong" and bool(rt.DIRECT_STRONG_MODEL_ALIAS)
        perf["direct_model_profile"] = direct_model_profile
        perf["direct_model_override"] = direct_model_strong
        trace_current_stage = "generation"
        generation_start = rt.runtime_now()
        if use_answer_agent:
            generated, search_result = await rt.generate_direct_agent_reply(
                prompt, group_id, event, queued_intent, search_user_text, strong=direct_model_strong)
            search_ms = int(search_result.get("duration_ms") or 0)
            perf["trace_retrieval_status"] = "ok" if rt.search_result_has_usable_evidence(search_result) else "skipped"
        else:
            generated = await rt.asyncio.to_thread(rt.generate_direct_reply, prompt, group_id, strong=direct_model_strong)
        if (model_actions and not generated.get("generation_failed")
                and type(generated.get("delivery")) is not rt.reply_actions.Delivery):
            generated = rt._failed_direct_generation(group_id, "direct_delivery_missing")
        if model_actions and generated.get("reply") and not generated.get("generation_failed") and not inherited_search_subject:
            rt.WEB_SEARCH_RUNTIME.remember_subject(group_id, event.get("user_id"), search_user_text,
                message_ids=subject_message_ids)
        generation_ms = rt.runtime_elapsed_ms(generation_start)
        perf["trace_generation_status"] = "ok"
    except Exception as exc:
        perf[f"trace_{trace_current_stage}_status"] = "failed"
        rt.trace_reply_event(event, "pipeline_error", stage_failed=trace_current_stage, error_type=type(exc).__name__)
        rt.log({"type": "direct_reply_error", "group_id": group_id, "user_id": event.get("user_id"), "error": type(exc).__name__})
        generated = {
            "ok": False,
            "generation_failed": True,
            "reason": ("context_timeout" if isinstance(exc, rt.blocking_work.TimedOut)
                       else "context_busy" if isinstance(exc, rt.blocking_work.Busy)
                       else "direct_reply_failed"),
            "reply": rt.pick_template("model_error", str(group_id or "")),
        }
        if model_actions and not rt.is_at_me(event):
            # A pipeline exception is not a participation decision either.
            generated.update(action="undecided", reply="")
    outputs = queued_intent.get("_action_outputs")
    if isinstance(outputs, rt.action_tools.Outputs) and outputs.speak_queued and not generated.get("reply") and (
            text_turn is None or (not text_turn.has_output and not text_turn.uncertain)):
        result = rt.reply_processing.direct_reply_success_result(trigger=trigger, queue_remaining=rt.reply_queue_size(group_id))
        if not outputs.has_output:
            result["queued"] = True
        perf["generation_ms"] = generation_ms
        perf["e2e_ms"] = rt.interaction_e2e_ms(interaction_id, event_received_at)
        rt.record_direct_reply_runtime_result(group_id, event, trigger=trigger, result=result,
            output_len=0, duration_start=start, perf=perf)
        return result
    if text_turn is not None:
        if text_turn.uncertain or text_turn.closed or (text_turn.has_output and
                (generated.get("generation_failed") or not generated.get("reply") or generated.get("action") in {"silence", "undecided"})):
            result = text_turn.outcome(trigger, rt.reply_queue_size(group_id))
        else:
            await text_turn.send(generated, search_result,
                max(.001, text_turn.deadline - rt.time.monotonic()) if text_turn.deadline else None)
            result = (text_turn.outcome(trigger, rt.reply_queue_size(group_id))
                      if text_turn.has_output or text_turn.uncertain else text_turn.last_result
                      or {"ok": False, "replied": False, "reason": "text_not_delivered", "trigger": trigger})
        perf["generation_ms"] = generation_ms
        perf["e2e_ms"] = rt.interaction_e2e_ms(interaction_id, event_received_at)
        rt.record_direct_reply_runtime_result(group_id, event, trigger=trigger, result=result,
            output_len=sum(len(r["text"]) for r in text_turn.receipts + text_turn.meme_receipts), duration_start=start, perf=perf)
        return result
    if isinstance(outputs, rt.action_tools.Outputs) and outputs.has_output and (
            generated.get("generation_failed") or not generated.get("reply")
            or generated.get("action") in {"silence", "undecided", "sent"}):
        result = rt.reply_processing.direct_reply_success_result(trigger=trigger, queue_remaining=rt.reply_queue_size(group_id))
        rt.record_direct_reply_runtime_result(group_id, event, trigger=trigger, result=result,
            output_len=0, duration_start=start, perf=perf)
        return result
    return await deliver_generated(generated, search_result)


READONLY_REMINDER_TOOLS = frozenset({
    "recall_memory",
    "search_history",
    "query_history",
    "web_search",
    "read_url",
    "read_evidence",
})


async def run_scheduled_reminder_agent(
    rt: Any,
    reminder: Any,
    slot: str,
    available: Any,
    *,
    max_rounds: int = 8,
    timeout_s: float = 65.0,
) -> dict[str, Any]:
    """Execute a scheduled user reminder with strictly read-only lookup tools."""
    group_id = reminder.group_id
    config = rt.direct_text_http_config_for_group(group_id)
    if config is None:
        prompt = rt.scheduled_speech.reminder_prompt(reminder, slot, rt.persona_bundle_for_prompt(group_id))
        res = await rt.asyncio.to_thread(
            rt.generate_direct_text_result, prompt, group_id, use_context=False, purpose="user_reminder"
        )
        return {**(res if isinstance(res, dict) else {}), "used_tools": False}

    web_enabled = bool(
        rt.WEB_SEARCH_CONFIG.enabled and rt.admin_routes.group_feature_enabled(rt, group_id, "web_search")
    )
    page_fetch_enabled = bool(
        web_enabled
        or (rt.WEB_SEARCH_CONFIG.page_fetch_enabled and rt.admin_routes.group_feature_enabled(rt, group_id, "web_search"))
    )
    memory_enabled = bool(rt.direct_memory_tools_enabled(group_id))
    tools = [
        t for t in rt.answer_tools.enabled_tools(
            web=web_enabled,
            page_fetch=page_fetch_enabled,
            memory=memory_enabled,
            images=False,
        )
        if t["function"]["name"] in READONLY_REMINDER_TOOLS
    ]
    tool_specs = {t["function"]["name"]: t for t in tools}

    now_dt = rt.datetime.now(rt.ZoneInfo("Asia/Shanghai"))
    notes = rt.group_notes_for_prompt(group_id) if memory_enabled else ""
    prompt = rt.scheduled_speech.reminder_prompt(
        reminder,
        slot,
        rt.persona_bundle_for_prompt(group_id),
        group_notes=notes,
        tools_enabled=bool(tools),
        current_time=now_dt.isoformat(),
    )
    session: list[dict[str, Any]] = [{"role": m.role, "content": m.content} for m in prompt.messages]

    turn = rt.search_v2_contracts.SearchTurn(reminder.message, "direct", now_dt)
    research = rt.answer_tools.PublicResearch(
        reminder.message, turn, search_runtime=rt.WEB_SEARCH_RUNTIME, group_id=group_id
    )
    memory_owner = None
    secrets = tuple(rt.text_utils.collect_env_secrets(rt.os.environ))

    async def execute_readonly(name: str, args: object, step_timeout: float) -> str:
        nonlocal memory_owner
        spec = tool_specs.get(name)
        if spec is None or type(args) is not dict or not rt.answer_agent.valid_arguments(args, spec):
            return '{"status":"invalid_arguments"}'
        if rt.text_utils.contains_authentication_secret(
            rt.json.dumps(args, ensure_ascii=False), extra_secrets=secrets
        ):
            return '{"status":"invalid_arguments"}'
        if not available():
            return '{"status":"unavailable"}'
        if name in {"web_search", "read_url", "read_evidence"}:
            return await research.execute(name, args, step_timeout)
        if name == "recall_memory":
            q = str(args.get("query") or "").strip()
            store = rt.memory_graph.MemoryGraphStore(rt.GROUP_CONFIG_DIR, group_id)
            recalled = await rt.asyncio.to_thread(store.hybrid_recall, q, limit=8)
            return rt.json.dumps({"tool": "recall_memory", "query": q, **recalled}, ensure_ascii=False)
        if name in {"search_history", "query_history"}:
            if memory_owner is None:
                memory_owner = rt.build_memory_tools_for_group(group_id)
            return await rt.asyncio.to_thread(memory_owner.execute, {"action": name, **args})
        return '{"status":"unavailable"}'

    all_routes = [(config, "primary")] + list(rt.text_fallback_routes(config))
    route_cursor = 0
    used_tools = False
    repaired_once = False
    deadline = rt.time.monotonic() + max(5.0, float(timeout_s))

    for round_idx in range(max(1, max_rounds)):
        if not available() or rt.time.monotonic() >= deadline - 0.2:
            break
        allow_tools = bool(tools) and (round_idx < max_rounds - 1)
        turn_result = rt.native_chat.Turn(False, reason="http_config_missing")
        for idx in range(route_cursor, len(all_routes)):
            route, _ = all_routes[idx]
            remaining = deadline - rt.time.monotonic()
            if remaining <= 0.2:
                break
            phase = "primary" if idx == 0 else "fallback"
            call_timeout = min(remaining, 22.0 if idx == 0 else 18.0)
            cfg = rt.model_client.OpenAICompatibleTextConfig(
                base_url=route["base_url"],
                model=route["model"],
                api_key_env=route["api_key_env"],
                timeout=call_timeout,
                max_reply_chars=max(1200, rt.direct_max_output_chars()),
                max_output_tokens=min(2048, rt.DIRECT_MAX_OUTPUT_TOKENS),
                reasoning_effort=rt.DIRECT_REASONING_EFFORT,
                usage_purpose="user_reminder",
                usage_phase=phase,
            )
            call_start = rt.time.monotonic()
            turn_result = await rt.native_chat.complete(
                session,
                tools,
                config=cfg,
                allow_tools=allow_tools,
                json_output=False,
            )
            rt.increment_runtime_counter("model_calls")
            if not turn_result.ok:
                rt.increment_runtime_counter("model_errors")
            http_status = turn_result.diagnostics.get("http_status")
            rt.runtime_stat(
                "model_call",
                purpose="user_reminder",
                group_id=group_id,
                http_status=http_status if type(http_status) is int and 100 <= http_status <= 599 else None,
                duration_ms=rt.runtime_stats.duration_ms(call_start),
                ok=turn_result.ok,
                error=turn_result.reason,
                input_chars=sum(len(str(m.get("content") or "")) for m in session),
                output_len=len(str(turn_result.message.get("content") or "")),
                transport="http",
                phase=phase,
            )
            if turn_result.ok:
                route_cursor = idx
                break
            if (
                turn_result.reason == "invalid_tool_calls"
                or rt._model_failure_allows_fallback(http_status, turn_result.reason, direct=True)
            ) and idx + 1 < len(all_routes):
                route_cursor = idx + 1
                continue
            break

        if not turn_result.ok:
            if turn_result.reason == "invalid_tool_calls" and not repaired_once and round_idx < max_rounds - 1:
                repaired_once = True
                session.append({
                    "role": "user",
                    "content": "请使用原生 tool_calls 调用只读查询工具，或直接给出自然简短的中文提醒正文；严禁在回复正文中输出工具名、URL命令或 JSON 参数。",
                })
                continue
            return {"ok": False, "reason": turn_result.reason or "generation_failed", "used_tools": used_tools}

        calls = (turn_result.message.get("tool_calls") or []) if allow_tools else []
        if calls:
            session.append(turn_result.message)
            used_tools = True
            for call in calls[:4]:
                fn = call.get("function") or {}
                name = str(fn.get("name") or "")
                try:
                    parsed_args = rt.json.loads(fn.get("arguments") or "{}")
                except Exception:
                    parsed_args = None
                step_timeout = max(1.0, min(15.0, deadline - rt.time.monotonic() - 1.5))
                try:
                    obs = await execute_readonly(name, parsed_args, step_timeout)
                except Exception:
                    obs = '{"status":"failed"}'
                obs_str = str(obs or "")
                if rt.text_utils.contains_authentication_secret(obs_str, extra_secrets=secrets):
                    obs_str = '{"status":"redacted"}'
                else:
                    obs_str = rt.text_utils.clip_context_text(obs_str, 8000)
                session.append({"role": "tool", "tool_call_id": call["id"], "content": obs_str})
            for extra in calls[4:]:
                session.append({
                    "role": "tool",
                    "tool_call_id": extra["id"],
                    "content": '{"status":"skipped","message":"单轮查询数量已达上限，请基于已有结果继续或直接作答。"}',
                })
            continue

        raw_text = str(turn_result.message.get("content") or "")
        clean = rt.review_generated_reply(raw_text)
        if clean.strip():
            return {"ok": True, "text": clean, "used_tools": used_tools}
        if not repaired_once and round_idx < max_rounds - 1:
            repaired_once = True
            session.append(turn_result.message)
            session.append({
                "role": "user",
                "content": "请根据已有信息直接写出自然简短的中文提醒或播报正文，不要留空，也不要输出工具名或控制标记。",
            })
            continue
        return {"ok": False, "reason": "empty_answer", "used_tools": used_tools}

    return {"ok": False, "reason": "max_rounds_exceeded", "used_tools": used_tools}

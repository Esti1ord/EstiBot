from __future__ import annotations

import asyncio
from typing import Any


def enqueue_reply_intent(rt: Any, group_id: int, intent: dict[str, Any]) -> dict[str, Any]:
    now = rt.runtime_now()
    intent.setdefault("_perf_enqueued_at", now)
    intent.setdefault("_perf_kind", intent.get("kind") or "unknown")
    event = intent.get("event") if isinstance(intent.get("event"), dict) else {}
    if event.get("_atmosphere_entry"):
        intent["_atmosphere_entry"] = event["_atmosphere_entry"]
        if event["_atmosphere_entry"] == "ambient":
            intent["_speech_opportunity"] = True
            intent["trigger"] = "atmosphere"
    if rt.direct_reply_actions_active(event) and str(intent.get("kind") or "direct") == "direct":
        intent["_reply_action_targets"] = rt.reply_action_targets_for_event(event, str(intent.get("user_text") or ""))
        intent["_reply_context_snapshot"] = rt.reply_actions.ContextSnapshot.capture(
            intent["_reply_action_targets"], list(rt.recent_messages_for_group(group_id)), rt.format_context_summaries(group_id))
    if event:
        interaction_id = intent.setdefault("_perf_interaction_id", rt.runtime_interaction_id(event))
        intent.setdefault("_perf_event_received_at", rt._interaction_started_at.get(interaction_id, now))
    else:
        interaction_id = str(intent.get("_perf_interaction_id") or "")
    previous = rt._reply_queue_by_group.get((group_id, "direct"))
    previous_event = dict(previous[-1].get("event") or {}) if previous else {}
    queued = rt.reply_queue.enqueue(
        group_id,
        intent,
        queues=rt._reply_queue_by_group,
        max_pending_replies=rt.MAX_PENDING_REPLIES,
        max_pending_direct_replies=rt.MAX_PENDING_DIRECT_REPLIES,
        direct_coalesce_window_ms=rt.DIRECT_COALESCE_WINDOW_MS,
        now=now,
    )
    rt.trace_reply_event(event, "queue", result=queued, queue_size=rt.reply_queue_size(group_id))
    if queued.get("coalesced") and previous_event:
        rt.trace_reply_event(previous_event, "completed", status="coalesced", merged_into=interaction_id)
    elif not queued.get("queued"):
        rt.trace_reply_event(event, "completed", status="queue_rejected", reason=queued.get("reason"))
    rt.log({
        "type": "reply_coalesced" if queued.get("coalesced") else ("reply_queued" if queued.get("queued") else "reply_queue_rejected"),
        "group_id": group_id,
        "kind": queued.get("kind") or intent.get("kind"),
        "queued": queued.get("queued"),
        "coalesced": bool(queued.get("coalesced")),
        "queue_size": queued.get("queue_size"),
        "queue_limit": queued.get("queue_limit"),
        "reason": queued.get("reason"),
        "merged_count": queued.get("merged_count"),
        "coalesced_count": queued.get("coalesced_count"),
        "coalesce_window_ms": queued.get("coalesce_window_ms"),
    })
    if queued.get("coalesced"):
        rt.increment_runtime_counter("direct_coalesced")
    else:
        rt.increment_runtime_counter("reply_enqueued" if queued.get("queued") else "queue_full")
    rt.emit_perf_stat(
        "queue_event",
        group_id=group_id,
        interaction_id=interaction_id,
        kind=queued.get("kind") or intent.get("kind"),
        queued=bool(queued.get("queued")),
        coalesced=bool(queued.get("coalesced")),
        queue_size=queued.get("queue_size"),
        queue_limit=queued.get("queue_limit"),
        reason=queued.get("reason") or "",
        status=queued.get("status") or ("coalesced" if queued.get("coalesced") else ("queued" if queued.get("queued") else "rejected")),
        merged_count=queued.get("merged_count") or 0,
        coalesced_count=queued.get("coalesced_count") or (1 if queued.get("queued") else 0),
        coalesce_window_ms=queued.get("coalesce_window_ms") or rt.DIRECT_COALESCE_WINDOW_MS,
        event_to_enqueue_ms=rt.runtime_elapsed_ms(intent.get("_perf_event_received_at")),
        direct_queue_size=rt.reply_queue_size_by_kind(group_id, "direct"),
        worker_running=not rt.reply_worker_idle(group_id),
    )
    return queued


def dequeue_reply_intent(rt: Any, group_id: int) -> dict[str, Any] | None:
    return rt.reply_queue.dequeue(
        group_id,
        queues=rt._reply_queue_by_group,
        max_pending_replies=rt.MAX_PENDING_REPLIES,
        max_pending_direct_replies=rt.MAX_PENDING_DIRECT_REPLIES,
    )


def reply_queue_size_by_kind(rt: Any, group_id: int, kind: str = "direct") -> int:
    return rt.reply_queue.size_by_kind(
        group_id,
        kind,
        queues=rt._reply_queue_by_group,
        max_pending_replies=rt.MAX_PENDING_REPLIES,
        max_pending_direct_replies=rt.MAX_PENDING_DIRECT_REPLIES,
    )


def reply_queue_size(rt: Any, group_id: int) -> int:
    return rt.reply_queue.size(
        group_id,
        queues=rt._reply_queue_by_group,
        max_pending_replies=rt.MAX_PENDING_REPLIES,
        max_pending_direct_replies=rt.MAX_PENDING_DIRECT_REPLIES,
    )


async def wait_direct_coalesce_window(rt: Any, group_id: int) -> None:
    window_ms = max(0, int(rt.DIRECT_COALESCE_WINDOW_MS or 0))
    if window_ms <= 0:
        return
    if rt.reply_queue_size_by_kind(group_id, "direct") <= 0:
        return
    await rt.asyncio.sleep(window_ms / 1000.0)


async def process_one_reply_intent(rt: Any, group_id: int) -> dict[str, Any]:
    async with rt.reply_lock_for_group(group_id):
        await rt.wait_direct_coalesce_window(group_id)
        queued_intent = rt.dequeue_reply_intent(group_id)
        if queued_intent is None:
            return {"ok": True, "ignored": "reply_queue_empty"}

        kind = str(queued_intent.get("kind") or "")
        interaction_id = str(queued_intent.get("_perf_interaction_id") or "")
        queue_wait_ms = rt.runtime_elapsed_ms(queued_intent.get("_perf_enqueued_at"))
        queued_intent["_reply_started"] = True
        queued_intent["_direct_reply_started"] = kind == "direct"
        queued_intent["_perf_queue_wait_ms"] = queue_wait_ms
        rt.emit_perf_stat(
            "reply_intent_dequeued",
            group_id=group_id,
            interaction_id=interaction_id,
            kind=kind,
            coalesced_count=rt.reply_queue.coalesced_count(queued_intent),
            coalesce_window_ms=int(queued_intent.get("_coalesced_window_ms") or 0),
            queue_wait_ms=queue_wait_ms,
            direct_queue_size=rt.reply_queue_size_by_kind(group_id, "direct"),
        )
        if kind == "direct":
            return await rt.process_direct_reply_intent(group_id, queued_intent)

        return {"ok": True, "ignored": "unknown_reply_intent", "kind": kind}


async def process_reply_intent(rt: Any, group_id: int, intent: dict[str, Any]) -> dict[str, Any]:
    """Compatibility wrapper: process one queued reply intent immediately."""
    return await rt.process_one_reply_intent(group_id)


def reply_worker_idle(rt: Any, group_id: int) -> bool:
    task = rt._reply_workers_by_group.get(group_id)
    return task is None or task.done()


async def drain_reply_queue(rt: Any, group_id: int) -> None:
    cancelled = False
    worker_start = rt.runtime_now()
    processed_count = 0
    error_count = 0
    rt.log({"type": "reply_worker_started", "group_id": group_id})
    rt.emit_perf_stat("reply_worker_started", group_id=group_id, direct_queue_size=rt.reply_queue_size_by_kind(group_id, "direct"))
    try:
        while True:
            result = await rt.process_one_reply_intent(group_id)
            rt.log({
                "type": "reply_worker_processed",
                "group_id": group_id,
                "ok": bool(result.get("ok")),
                "ignored": result.get("ignored") or "",
                "error": result.get("error") or "",
                "generation_failed": bool(result.get("generation_failed")),
                "failure_notice_sent": bool(result.get("failure_notice_sent")),
                "queue_remaining": result.get("queue_remaining"),
            })
            if result.get("ignored") == "reply_queue_empty":
                break
            processed_count += 1
            if not result.get("ok", True):
                error_count += 1
    except rt.asyncio.CancelledError:
        cancelled = True
        raise
    except Exception as exc:
        error_count += 1
        rt.log({"type": "reply_worker_error", "group_id": group_id, "error": type(exc).__name__})
    finally:
        current = rt.asyncio.current_task()
        if rt._reply_workers_by_group.get(group_id) is current:
            rt._reply_workers_by_group.pop(group_id, None)
        queue_remaining = rt.reply_queue_size(group_id)
        rt.log({"type": "reply_worker_drained", "group_id": group_id, "queue_remaining": queue_remaining})
        rt.emit_perf_stat(
            "reply_worker_drained",
            group_id=group_id,
            duration_ms=rt.runtime_elapsed_ms(worker_start),
            processed_count=processed_count,
            error_count=error_count,
            queue_remaining=queue_remaining,
            direct_queue_size=rt.reply_queue_size_by_kind(group_id, "direct"),
        )
        if not cancelled and not rt._shutting_down and queue_remaining > 0 and rt.reply_worker_idle(group_id):
            rt.ensure_reply_worker(group_id)


def ensure_reply_worker(rt: Any, group_id: int) -> dict[str, Any]:
    task = rt._reply_workers_by_group.get(group_id)
    if task is not None and not task.done():
        return {
            "ok": True,
            "queued": True,
            "group_id": group_id,
            "queue_size": rt.reply_queue_size(group_id),
            "worker": "already_running",
        }
    task = rt.asyncio.create_task(rt.drain_reply_queue(group_id))
    rt._reply_workers_by_group[group_id] = task
    rt.log({"type": "reply_worker_scheduled", "group_id": group_id, "queue_size": rt.reply_queue_size(group_id)})
    return {
        "ok": True,
        "queued": True,
        "group_id": group_id,
        "queue_size": rt.reply_queue_size(group_id),
        "worker": "scheduled",
    }


def select_direct_route_action(
    rt: Any,
    event: dict[str, Any],
    user_text: str,
    media_context: str = "",
    *,
    group_id: int | None = None,
    ocr_task: asyncio.Task | None = None,
    base_context_text: str = "",
    message_identity: dict[str, str] | None = None,
) -> dict[str, Any]:
    route_group_id = group_id if group_id is not None else rt.group_id_from_event(event)
    if rt.is_at_me(event) and rt.matches_event_text(event, user_text):
        user_text = rt.speaker_identity.prompt_message_text(event["message"], rt.account_roster_for_event(event), omit_self_at=True)
    return rt.handlers.direct_action_for_event(
        event,
        user_text=user_text,
        skip_unclear_mentions=rt.SKIP_UNCLEAR_MENTIONS and not event.get("_atmosphere_entry"),
        should_skip_unclear_mention_fn=lambda text: rt.should_skip_unclear_mention(
            rt.message_to_text(event.get("message"), bot_qq=rt.bot_id_for_event(event), include_at=False)
            if isinstance(event.get("message"), list) else text
        ),
        should_rate_limit_fn=rt.should_rate_limit_direct_enqueue,
        group_id_fn=lambda _event: route_group_id,
        is_reply_to_me_fn=rt.is_reply_to_me,
        is_at_me_fn=rt.is_at_me,
        is_name_mention_fn=rt.is_name_mention,
        enqueue_reply_intent_fn=rt.enqueue_reply_intent,
        log_fn=rt.log,
        media_context=media_context,
        ocr_task=ocr_task,
        base_context_text=base_context_text,
        message_identity=message_identity,
    )


async def execute_route_action(rt: Any, action: dict[str, Any]) -> dict[str, Any]:
    if action.get("kind") == "process_reply_intent":
        return rt.ensure_reply_worker(action["group_id"])
    return action


def _qq_segments_have_tgfile(rt: Any, message: Any) -> bool:
    if not isinstance(message, (list, str)):
        return False
    for seg in rt.message_content.segments(message):
        if seg.get('type') == 'text':
            continue
        data = seg.get('data')
        if isinstance(data, dict):
            if any(isinstance(v, str) and v.startswith('tgfile:') for v in data.values()):
                return True
            if rt._qq_segments_have_tgfile(data.get('message')):
                return True
    return False


async def process_qq_event(rt: Any, event):
    if isinstance(event, dict):
        if rt.telegram_adapter.is_telegram_group(event.get('group_id')):
            return {'ok': True, 'ignored': 'other_group'}
        uploaded = event.get('file')
        if (rt._qq_segments_have_tgfile(event.get('message'))
                or (isinstance(uploaded, dict) and any(isinstance(v, str) and v.startswith('tgfile:') for v in uploaded.values()))):
            return {'ok': True, 'ignored': 'invalid_media'}
    return await rt.process_onebot_event(event)


def _screen_recalled_event(rt: Any, group_id, event):
    recalled = rt._recent_recalls.get(group_id)
    if not recalled:
        return True
    if rt.message_id_from_event(event) in recalled:
        return False
    for segment in rt.onebot.reply_segments(event):
        data = segment.get('data')
        target = rt.onebot.reply_segment_message_id(data) if isinstance(data, dict) else ''
        if target in recalled:
            rt.reply_resolution.scrub_quote(event, target)
    return True


def invalidate_group_transient_sources(rt: Any, group_id: int, message_id: str) -> None:
    rt.WEB_SEARCH_RUNTIME.invalidate_subject(group_id, message_id)
    rt._reply_trace_epochs[group_id] = rt._reply_trace_epochs.get(group_id, 0) + 1
    if rt._atmosphere_observer is not None:
        rt._atmosphere_observer.invalidate(group_id)
    rt.SPEAK_QUEUE.invalidate(group_id)
    rt.DRAW_FLIGHT.invalidate(group_id)
    rt.FUN_JOBS.invalidate(group_id)
    try:
        rt.REPLY_TRACE_STORE.clear(group_id)
    except Exception:
        rt.REPLY_TRACE_STORE.errors += 1


async def revoke_group_message_source(rt: Any, group_id: int, recalled_id: str) -> None:
    rt._recent_recalls.setdefault(group_id, rt.deque(maxlen=256)).append(recalled_id)
    if rt.ATMOSPHERE_SETTINGS.enabled and rt.ATMOSPHERE_SETTINGS.send_enabled:
        rt.SPEECH_EXIT_STATE.clear(rt.speech_group_hash(group_id))
    rt._voice_last_spontaneous_at.pop(group_id, None)
    rt.invalidate_group_transient_sources(group_id, recalled_id)
    for intent in rt._reply_queue_by_group.get((group_id, 'direct'), ()):
        for member in rt.reply_queue.members(intent):
            rt.reply_resolution.scrub_quote(member.get('event') or {}, recalled_id)
            snapshot = member.get('_reply_context_snapshot')
            if isinstance(snapshot, rt.reply_actions.ContextSnapshot):
                snapshot = snapshot.without(recalled_id)
                member['_reply_context_snapshot'] = snapshot
                member['_reply_action_targets'] = snapshot.targets
        rt.reply_queue.remove_member(intent, recalled_id)
    rt.context_runtime.forget_message(rt, group_id, recalled_id)
    try:
        async with rt._meme_write_lock:
            await rt.asyncio.to_thread(rt.meme_store(group_id).revoke_message, recalled_id)
    except (OSError, ValueError, rt.meme_stickers.sqlite3.Error):
        rt.log({'type': 'meme_revoke_failed'})
    if rt.CHAT_ARCHIVE_CONFIG.enabled:
        if await rt.asyncio.to_thread(rt.CHAT_ARCHIVE_SERVICE.revoke_shared, group_id, recalled_id) == 'error':
            rt.log({'type': 'archive_revoke_failed', 'group_id': group_id})
    if rt.CONTEXT_PERSIST_ENABLED:
        await rt.save_context_cache_async()


async def apply_edited_group_message(rt: Any, event: dict[str, Any]) -> None:
    if not rt.is_allowed_group(event):
        return
    gid = event['group_id']
    mid = str(event['message_id'])
    if not rt._screen_recalled_event(gid, event):
        return
    rt.invalidate_group_transient_sources(gid, mid)
    raw_text = rt.message_to_text(event['message'], include_at=False, bot_qq=rt.bot_id_for_event(event))
    clipped = rt.text_utils.clip_context_text(raw_text or '（非文本消息）', rt.CONTEXT_MAX_CHARS_PER_MESSAGE)
    mentions = list(rt.onebot.mentioned_account_ids(event['message']))
    real_at_bot = rt.is_at_me(event)
    attachments = {
        'shared_message': rt.message_content.snapshot(event['message'], gid),
        'group_files': rt.group_file_reader.extract_file_descriptors(event['message']),
        'media_refs': rt.media.extract_media_refs(event['message'], max_refs=rt.OCR_MAX_IMAGES_PER_MESSAGE),
    }

    def is_source(record):
        return mid in rt.message_identity_from_event(record).values()

    def edit_record(record):
        if is_source(record):
            record.update(text=clipped, mentions=mentions, real_at_bot=real_at_bot)
            if 'text_without_ocr' in record:
                record['text_without_ocr'] = clipped
            for key, value in attachments.items():
                if value:
                    record[key] = value
                else:
                    record.pop(key, None)
            return True
        if str(record.get('reply_to') or '') == mid:
            record['quote_preview'] = {**(record.get('quote_preview') or {}), 'text': clipped}
            return True
        return False

    recent_changed = found_recent = found_pending = False
    for record in rt.recent_messages_for_group(gid):
        if edit_record(record):
            recent_changed = True
            found_recent = found_recent or is_source(record)
    for batch in rt._context_compaction_pending_by_group.get(gid, ()):
        for record in batch:
            edit_record(record)
            found_pending = found_pending or is_source(record)
    if recent_changed:
        rt._sync_legacy_recent_messages(gid)
    discard_summaries = not found_recent or found_pending
    summaries_changed = False
    if discard_summaries:
        summaries = rt.context_summaries_for_group(gid)
        summaries_changed = bool(summaries)
        summaries.clear()
    for intent in rt._reply_queue_by_group.get((gid, 'direct'), ()):
        remove_mid = False
        for member in rt.reply_queue.members(intent):
            current = member.get('event') or {}
            snapshot = member.get('_reply_context_snapshot')
            targets = member.get('_reply_action_targets')
            segments = rt.message_content.segments(current.get('message'))
            for segment in segments:
                if segment.get('type') != 'reply':
                    continue
                data = segment.get('data')
                if isinstance(data, dict) and rt.onebot.reply_segment_message_id(data) == mid:
                    if isinstance(current.get('message'), str):
                        current['message'] = segments
                    data['text'] = clipped
                    for key in ('message', 'content', 'shared_message'):
                        data.pop(key, None)
                    if attachments['shared_message']:
                        data['shared_message'] = attachments['shared_message']
                    current.pop('raw_message', None)
            if rt.message_id_from_event(current) == mid:
                current = {**current, 'message': event['message']}
                current.pop('raw_message', None)
                member.update(event=current, user_text=rt.message_to_text(current['message'], bot_qq=rt.bot_id_for_event(current)), base_context_text=raw_text)
                if not rt.should_trigger_direct_reply(current) and not intent.get('_speech_opportunity'):
                    remove_mid = True
                    continue
                targets = rt.reply_action_targets_for_event(current, raw_text)
                member['_reply_action_targets'] = targets
                if not intent.get('_speech_opportunity'):
                    member['trigger'] = 'at' if rt.is_at_me(current) else 'reply_to_bot' if rt.is_reply_to_me(current) else 'name'
            elif isinstance(snapshot, rt.reply_actions.ContextSnapshot):
                targets = rt.replace(snapshot.targets, messages=tuple((handle, msg_id, author, clipped[:240] if msg_id == mid else preview, relation)
                    for handle, msg_id, author, preview, relation in snapshot.targets.messages))
            if isinstance(snapshot, rt.reply_actions.ContextSnapshot):
                records = []
                for record in snapshot.messages:
                    if is_source(record) or str(record.get('reply_to') or '') == mid:
                        record = dict(record)
                        edit_record(record)
                    records.append(record)
                member['_reply_context_snapshot'] = rt.replace(snapshot, targets=targets, messages=tuple(records),
                    summaries='' if discard_summaries else snapshot.summaries)
                member['_reply_action_targets'] = targets
        if remove_mid:
            rt.reply_queue.remove_member(intent, mid)
        else:
            rt.reply_queue.refresh(intent)
    if (recent_changed or summaries_changed) and rt.CONTEXT_PERSIST_ENABLED:
        await rt.save_context_cache_async()


async def process_moderation_command(rt: Any, event: dict[str, Any], command: tuple) -> dict[str, Any]:
    action, target = command
    group = event["group_id"]
    if not rt.mark_event_seen(event):
        return {"ok": True, "ignored": "duplicate_event"}
    if not rt.bot_admin(event):
        message = "只有机器人管理员可以使用这个命令。"
    elif target is None:
        message = "请使用 /屏蔽 @用户 或 /取消屏蔽 @用户，每次指定一位群友。"
    elif target in (rt.TELEGRAM_ADMIN_IDS if rt.telegram_adapter.is_telegram_group(group) else rt.BOT_ADMIN_IDS) or target == rt.group_moderation.account(event.get("self_id")):
        message = "不能屏蔽机器人或机器人管理员。"
    else:
        try:
            changed = await rt.GROUP_MODERATION.change(group, target, blocked=action == "block")
            message = (("已在本群屏蔽该用户。" if changed else "该用户已被本群屏蔽。") if action == "block"
                       else ("已取消本群对该用户的屏蔽。" if changed else "该用户未被本群屏蔽。"))
        except rt.group_moderation.Unavailable:
            message = "屏蔽设置暂时无法保存，请稍后再试。"
    data, suppressed = await rt.send_group_msg_rate_limited(group,
        [{"type": "reply", "data": {"id": rt.message_id_from_event(event)}},
         {"type": "text", "data": {"text": message}}], once=True,
        scope="moderation:" + rt.runtime_interaction_id(event),
        before_send=lambda: "blocked_user" if not rt.sender_access_permitted(event) else "")
    return {"ok": not suppressed and rt.send_group_msg_succeeded(data), "command": action,
            "replied": not suppressed and rt.send_group_msg_succeeded(data)}


async def process_onebot_event(rt: Any, event: dict[str, Any]) -> dict[str, Any]:
    if type(event) is not dict:
        raise rt.HTTPException(status_code=400, detail="invalid event")
    with rt.telegram_adapter.event_topic(event):
        return await rt._process_group_event(event)


async def _process_group_event(rt: Any, event):
    if event.get("message_type") == "private":
        return {"ok": True, "ignored": "not_group_message"}
    if (event.get("post_type") == "message" and event.get("message_type") == "group"
            and rt.group_access_enabled(event.get("group_id"))):
        try:
            await rt.GROUP_MODERATION.ready()
        except rt.group_moderation.Unavailable:
            return {"ok": False, "ignored": "moderation_unavailable"}
        event["_user_access_revision"] = rt.GROUP_MODERATION.revision(event["group_id"], event.get("user_id"))
        if not rt.sender_access_permitted(event):
            return {"ok": True, "ignored": "blocked_user"}
        management = rt.group_moderation.command(event)
        if management is not None:
            return await rt.process_moderation_command(event, management)
    await rt.initialize_discovered_group(event)
    request_start = rt.runtime_now()
    if event.get("post_type") == "notice" and event.get("notice_type") == "group_upload":
        uploaded = event.get("file")
        if (rt.is_allowed_group({**event, "message_type": "group"}) and isinstance(uploaded, dict)
                and (uploaded.get("name") or uploaded.get("fileName"))
                and any(uploaded.get(key) for key in ("id", "file_id", "fileId", "url"))):
            rt.remember_message({**event, "post_type": "message", "message_type": "group",
                              "message": [{"type": "file", "data": dict(uploaded)}]})
            return {"ok": True, "ignored": "group_upload_recorded"}
    if event.get("post_type") == "notice" and event.get("notice_type") in {"group_recall", "message_recall"}:
        recalled_group = event.get('group_id')
        recalled_id = str(event.get("message_id") or "")
        if type(recalled_group) is not int or not (recalled_group > 0 or rt.telegram_adapter.is_telegram_group(recalled_group)):
            return {'ok': True, 'ignored': 'invalid_group_id'}
        if recalled_id:
            await rt.revoke_group_message_source(recalled_group, recalled_id)
    interaction_id = rt.runtime_interaction_id(event)
    rt.remember_interaction_start(interaction_id, request_start)
    log_record = rt.handlers.event_log_record(event)
    event_record = rt.runtime_event_record({**event, "post_type": log_record["post_type"],
                                        "message_type": log_record["message_type"]})
    rt.emit_perf_stat("interaction_received", interaction_id=interaction_id, duration_ms=rt.runtime_elapsed_ms(request_start), **event_record)
    rt.increment_runtime_counter("events_total")
    if event.get("post_type") == "message" and event.get("message_type") == "group" and rt.is_allowed_group(event):
        rt.increment_runtime_counter("allowed_group_messages")
    rt.runtime_stat("inbound_event", interaction_id=interaction_id, **event_record)
    rt.log(log_record)
    if event.get("post_type") == "message" and event.get("message_type") == "group" and not rt.mark_event_seen(event):
        rt.increment_runtime_counter("duplicate_events")
        rt.increment_runtime_counter("ignored_total")
        rt.runtime_route_decision("ignored", interaction_id=interaction_id, group_id=event.get("group_id"), user_hash=rt.runtime_user_hash(event.get("user_id")), reason="duplicate_event", duration_ms=rt.runtime_elapsed_ms(request_start))
        rt.maybe_log_runtime_summary()
        rt.log({"type": "ignored", "reason": "duplicate_event", "group_id": event.get("group_id"), "message_id": event.get("message_id")})
        return {"ok": True, "ignored": "duplicate_event"}
    precheck = rt.handlers.precheck_group_message(event, is_allowed_group_fn=rt.is_allowed_group)
    if precheck is not None:
        missing_group_id = event.get("post_type") == "message" and event.get("message_type") == "group" and rt.required_group_id_from_event(event) is None
        if missing_group_id:
            rt.increment_runtime_counter("ignored_total")
            rt.runtime_route_decision("ignored", interaction_id=interaction_id, group_id=None, user_hash=rt.runtime_user_hash(event.get("user_id")), reason="missing_group_id", duration_ms=rt.runtime_elapsed_ms(request_start))
            rt.maybe_log_runtime_summary()
            return {"ok": True, "ignored": "missing_group_id"}
        rt.increment_runtime_counter("ignored_total")
        rt.runtime_route_decision("ignored", interaction_id=interaction_id, group_id=event.get("group_id"), user_hash=rt.runtime_user_hash(event.get("user_id")), reason=precheck.get("ignored", "precheck"), duration_ms=rt.runtime_elapsed_ms(request_start))
        rt.maybe_log_runtime_summary()
        return precheck

    group_id = rt.required_group_id_from_event(event)
    if group_id is None:
        rt.increment_runtime_counter("ignored_total")
        rt.runtime_route_decision("ignored", interaction_id=interaction_id, group_id=None, user_hash=rt.runtime_user_hash(event.get("user_id")), reason="missing_group_id", duration_ms=rt.runtime_elapsed_ms(request_start))
        rt.maybe_log_runtime_summary()
        return {"ok": True, "ignored": "missing_group_id"}
    if not rt._screen_recalled_event(group_id, event):
        return {'ok': True, 'ignored': 'message_recalled'}
    archive_status = rt.archive_inbound_event(event)
    # Clear at arrival, before commands, queue waits or model work. Older
    # in-flight controls cannot reinstate a withdrawal after this wake-up.
    rt.resume_speech_on_at(event)
    event["_reply_trace_epoch"] = rt._reply_trace_epochs.get(group_id, 0)
    rt.trace_reply_event(event, "received", message_id=rt.message_id_from_event(event),
        user_id=event.get("user_id"), self_id=event.get("self_id"),
        text=rt.message_to_text(event.get("message"), bot_qq=rt.bot_id_for_event(event)), segments=event.get("message"))
    user_text = rt.onebot.message_to_text(event.get("message"), bot_qq=rt.bot_id_for_event(event), include_rich=False)
    if rt.telegram_adapter.is_telegram_group(group_id):
        command = event.get('_telegram_command')
        if command in {'/draw', '/speak', '/wordcloud', '/daily'}:
            rt.remember_message(event)
            if command == '/draw':
                return await rt.submit_draw_command(event)
            if command == '/speak':
                return await rt.enqueue_speak_command(event)
            return await rt.submit_fun_command(event)
        if command in {'/jrrp', '/stat'} and not event.get('_telegram_args'):
            user_text = command[1:]
    # Explicit command exceptions coexist with their model-owned tools.
    if rt.is_jrrp_command(user_text) or rt.stat_command.is_stat_command(user_text):
        command = "jrrp" if rt.is_jrrp_command(user_text) else "stat"
        reply, first_draw = rt.build_jrrp_reply(event.get("user_id"), rt._sender_name(event)) if command == "jrrp" else ("", False)
        rt.remember_message_and_schedule_context_ocr(event)
        command_action = {"command": command, "reply": reply, "trigger": command, "log_type": command,
                          "remember_context": False, "extra": {"first_draw": first_draw} if command == "jrrp" else {},
                          "interaction_id": interaction_id}
        rt.runtime_route_decision("command", interaction_id=interaction_id, group_id=group_id,
                               command=command, trigger=command, duration_ms=rt.runtime_elapsed_ms(request_start))
        result = await rt.execute_command_action(group_id, event, command_action)
        rt.trace_reply_event(event, "completed", status="command", result=result)
        rt.maybe_log_runtime_summary()
        return result

    quote_status = await rt.reply_resolution.hydrate_quotes(
        event, cached=rt.recent_message_by_id, fetch=rt.quote_fetcher_for_group(group_id),
    )
    if not rt._screen_recalled_event(group_id, event):
        return {'ok': True, 'ignored': 'message_recalled'}
    if quote_status != "skipped":
        rt.log({"type": "quote_resolution", "status": quote_status})
    direct_trigger = rt.should_trigger_direct_reply(event)
    rt.trace_reply_event(event, "input_prepared", quote_status=quote_status,
                      direct_candidate=direct_trigger, text=rt.message_to_text(event.get("message"), bot_qq=rt.bot_id_for_event(event)))
    if (rt.ATMOSPHERE_SETTINGS.enabled and rt.ATMOSPHERE_SETTINGS.send_enabled
            and rt.conversation_controller_active(event)
            and not rt.telegram_adapter.is_telegram_private(group_id)):
        if str(event.get("user_id") or "") == rt.bot_id_for_event(event):
            rt.remember_message_and_schedule_context_ocr(event)
            return {"ok": True, "ignored": "atmosphere_self"}
        if direct_trigger:
            rt.remember_message(event)
        else:
            rt.remember_message_and_schedule_context_ocr(event)
        trigger = ("at" if rt.is_at_me(event) else "name" if rt.is_name_mention(event)
                   else "reply_to_bot" if rt.is_reply_to_me(event) else "")
        result = rt.atmosphere_runtime().notify(group_id, event, trigger=trigger)
        rt.maybe_log_runtime_summary()
        return result
    if not direct_trigger:
        rt.remember_message_and_schedule_context_ocr(event)
        rt.increment_runtime_counter("ignored_total")
        rt.runtime_route_decision("ignored", interaction_id=interaction_id, group_id=group_id, user_hash=rt.runtime_user_hash(event.get("user_id")), reason="not_at_me", duration_ms=rt.runtime_elapsed_ms(request_start))
        rt.maybe_log_runtime_summary()
        return {"ok": True, "ignored": "not_at_me"}

    user_text = rt.message_to_text(event.get("message"), bot_qq=rt.bot_id_for_event(event))
    base_context_text = rt.message_to_text(event.get("message"), bot_qq=rt.bot_id_for_event(event), include_at=False) or "（非文本消息）"
    message_identity = rt.message_identity_from_event(event)
    rt.remember_message(event, base_context_text)
    # Native participation must decide before new image work. Images remain
    # selectable by open_images; existing cached observations are still reusable.
    ocr_task = (None if rt.direct_reply_actions_active(event)
                else rt.schedule_direct_ocr_for_event(event, base_text=base_context_text, identity=message_identity))
    action = rt.select_direct_route_action(
        event,
        user_text,
        "（当前消息没有图片识别结果）",
        group_id=group_id,
        ocr_task=ocr_task,
        base_context_text=base_context_text,
        message_identity=message_identity,
    )
    if action.get("kind") != "process_reply_intent" and ocr_task is not None and not ocr_task.done():
        ocr_task.cancel()
    if action.get("kind") == "process_reply_intent":
        rt.increment_runtime_counter("direct_requests")
        rt.runtime_route_decision("direct", interaction_id=interaction_id, group_id=group_id, user_hash=rt.runtime_user_hash(event.get("user_id")), trigger=(action.get("intent") or {}).get("trigger", "at"), queued=True, duration_ms=rt.runtime_elapsed_ms(request_start))
        result = await rt.execute_route_action(action)
        rt.maybe_log_runtime_summary()
        return result
    rt.increment_runtime_counter("ignored_total")
    rt.runtime_route_decision("ignored", interaction_id=interaction_id, group_id=group_id, user_hash=rt.runtime_user_hash(event.get("user_id")), reason=action.get("ignored", "direct_not_queued"), duration_ms=rt.runtime_elapsed_ms(request_start))
    rt.maybe_log_runtime_summary()
    return action

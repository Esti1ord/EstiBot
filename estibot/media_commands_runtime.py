"""Fun commands, drawing, speech synthesis queues, and group action tool execution."""
from __future__ import annotations
import re
from typing import Any
from io import BytesIO
from PIL import Image, ImageOps
from . import action_tools, blocking_work, draw_command, fun_commands, speak_command

_stat_fallback_work = blocking_work.BoundedWork(capacity=1)

def fun_status(rt: Any) -> dict:
    return {"enabled_groups": sorted(rt.FUN_GROUPS), "all_groups": rt.FUN_ALL_GROUPS, "active_jobs": len(rt.FUN_JOBS.active),
            "wordcloud_enabled": rt.WORDCLOUD_ENABLED,
            "commands": [], "tools": ["daily_report", "sticker_catalog", "make_sticker"] + (["wordcloud"] if rt.WORDCLOUD_ENABLED else []), "daily_model_enabled": rt.FUN_DAILY_MODEL_ENABLED,
            "sticker_enabled_groups": sorted(rt.STICKER_GROUPS), "sticker_all_groups": rt.STICKER_ALL_GROUPS,
            "sticker_templates": len(rt.pjsk_stickers.catalog()),
            "daily_scheduled": False}

def fun_group_enabled(rt: Any, kind: str, group_id: int) -> bool:
    if not rt.admin_routes.group_feature_enabled(rt, group_id, "fun"):
        return False
    if kind == "wordcloud":
        return rt.WORDCLOUD_ENABLED
    if kind == "sticker":
        return rt.STICKER_ALL_GROUPS or group_id in rt.STICKER_GROUPS
    if kind == "daily":
        return rt.FUN_ALL_GROUPS or group_id in rt.FUN_GROUPS
    return False

def fun_request_available(rt: Any, job: fun_commands.Job) -> bool:
    return bool(rt.fun_group_enabled(job.kind, job.group_id) and rt.is_allowed_group(job.event)
                and rt._reply_trace_epochs.get(job.group_id, 0) == job.epoch and job.sources_available())

async def fun_notice(rt: Any, event, text, *, epoch, stage="notice"):
    group = rt.group_id_from_event(event, default=None)
    mid = rt.message_id_from_event(event)
    message = ([{"type": "reply", "data": {"id": mid}}] if mid else [])
    message.append({"type": "text", "data": {"text": text}})
    data, suppressed = await rt.send_group_msg_rate_limited(group, message, once=True,
        scope="fun-" + stage + ":" + rt.runtime_interaction_id(event),
        before_send=lambda: "fun_source_changed" if not rt.is_allowed_group(event)
        or rt._reply_trace_epochs.get(group, 0) != epoch else "")
    rt.record_text_tool_external_output(event, data, suppressed, text)
    return {"ok": not suppressed and rt.send_group_msg_succeeded(data), "trigger": "fun"}

async def fun_failed(rt: Any, job, reason):
    rt.emit_perf_stat("fun_command", group_id=job.group_id, ok=False, reason=reason)
    if rt.fun_request_available(job):
        await rt.fun_notice(job.event, "这次制作没完成，请稍后再试。", epoch=job.epoch, stage="failed")

def prepare_daily_report(rt: Any, job, day, cutoff):
    owner = rt.history_query.HistoryTools(rt.CHAT_ARCHIVE_SERVICE, job.group_id,
        keyer=rt.memory_opaque_key, bot_id=rt.bot_id_for_group(job.group_id),
        source_observer=lambda path: job.guards.append(rt.source_lifetime.file_watch(path)))
    return owner.daily_snapshot(day, cutoff=cutoff)

def prepare_wordcloud(rt: Any, job, cutoff, blocked):
    owner = rt.history_query.HistoryTools(rt.CHAT_ARCHIVE_SERVICE, job.group_id,
        keyer=rt.memory_opaque_key, bot_id=rt.bot_id_for_group(job.group_id),
        source_observer=lambda path: job.guards.append(rt.source_lifetime.file_watch(path)))
    since, until, label = rt.group_wordcloud.period_bounds(job.content, cutoff)
    snapshot = owner.wordcloud_snapshot(since, until, blocked=blocked,
                                       request_id=rt.message_id_from_event(job.event))
    return {**snapshot, "label": label,
            "cutoff": rt.datetime.fromtimestamp(until, rt.group_wordcloud.ZONE).strftime("%Y-%m-%d %H:%M")}

def generate_daily_report(rt: Any, job, snapshot):
    persona = rt.persona_bundle_for_prompt(job.group_id)
    config = rt.auxiliary_text_http_config_for_group(job.group_id)
    if not rt.FUN_DAILY_MODEL_ENABLED:
        report = rt.daily_report.normalize("", snapshot, persona=persona)
        report["comment"] = "当前启用本地统计版，趣事与金句整理尚未开启。"
        return report
    if not config or not rt.fun_request_available(job):
        return rt.daily_report.normalize("", snapshot, persona=persona)
    result = rt.run_text_http_result(rt.daily_report.prompt(snapshot, persona=persona), config=config, group_id=job.group_id,
        purpose="group_daily_report", timeout_s=65, max_reply_chars=6000,
        max_output_tokens=2400, json_output=True)
    return rt.daily_report.normalize(result.get("text", "") if result.get("ok") else "", snapshot, persona=persona)

async def process_fun_request(rt: Any, job):
    if not rt.fun_request_available(job):
        return
    key = (job.group_id, job.kind)
    try:
        if job.kind == "sticker":
            request = rt.pjsk_stickers.parse(job.content)
            image = await rt.FUN_JOBS.work.run(key, lambda: rt.pjsk_stickers.render_request(request), timeout=15)
            label = rt.pjsk_stickers.reply_label(request)
        elif job.kind == "wordcloud":
            cutoff = rt.time.time()
            await rt.GROUP_MODERATION.ready()
            blocked = frozenset(rt.GROUP_MODERATION.groups.get(job.group_id, ()))
            job.guards.append(lambda: blocked == frozenset(rt.GROUP_MODERATION.groups.get(job.group_id, ())))
            try:
                await rt.asyncio.wait_for(rt.fun_notice(job.event, "正在整理本群词云。", epoch=job.epoch, stage="ack"), 5)
            except TimeoutError:
                pass
            snapshot = await rt.FUN_JOBS.work.run(key, lambda: rt.prepare_wordcloud(job, cutoff, blocked), timeout=20)
            if not rt.fun_request_available(job):
                return
            image = await rt.FUN_JOBS.work.run(key, lambda: rt.group_wordcloud.render(snapshot), timeout=15)
            if image is None:
                await rt.fun_notice(job.event, "这段时间的本群存档中暂无足够的有效词语生成词云。", epoch=job.epoch, stage="empty")
                return
            label = snapshot["label"]
        else:
            day = rt.daily_report.report_day(job.content)
            cutoff = rt.time.time()
            try:
                await rt.asyncio.wait_for(rt.fun_notice(job.event, "正在整理这一天的群聊小报。", epoch=job.epoch, stage="ack"), 5)
            except TimeoutError:
                pass
            snapshot = await rt.FUN_JOBS.work.run(key, lambda: rt.prepare_daily_report(job, day, cutoff), timeout=20)
            if not snapshot["count"]:
                rt.FUN_JOBS.last.pop(key, None)
                await rt.fun_notice(job.event, "这一天暂无可用于日报的本群记录；不代表当天没有聊天。", epoch=job.epoch, stage="empty")
                return
            if not rt.fun_request_available(job):
                return
            report = await rt.FUN_JOBS.work.run(key, lambda: rt.generate_daily_report(job, snapshot), timeout=72)
            persona = rt.persona_bundle_for_prompt(job.group_id)
            image = await rt.FUN_JOBS.work.run(key, lambda: rt.daily_report.render(snapshot, report, persona=persona), timeout=10)
            label = snapshot["day"] + " 群聊小报"
            if report["fallback"]:
                label += "（趣事整理暂不可用，附聊天统计）" if rt.FUN_DAILY_MODEL_ENABLED else "（本地统计版）"
    except rt.fun_commands.InputError as error:
        # Only local fixed user-facing validation errors pass here; provider bodies never do.
        if rt.fun_request_available(job):
            await rt.fun_notice(job.event, str(error), epoch=job.epoch, stage="input")
        return
    if not rt.fun_request_available(job):
        return
    mid = rt.message_id_from_event(job.event)
    message = ([{"type": "reply", "data": {"id": mid}}] if mid else [])
    message += [{"type": "image", "data": {"file": "base64://" + rt.base64.b64encode(image).decode("ascii")}},
                {"type": "text", "data": {"text": label}}]
    job.send_started = True
    data, suppressed = await rt.send_group_msg_rate_limited(job.group_id, message, once=True,
        scope="fun-" + job.kind + ":" + rt.runtime_interaction_id(job.event),
        before_send=lambda: "fun_source_changed" if not rt.fun_request_available(job) else "")
    rt.record_text_tool_external_output(job.event, data, suppressed, label)
    ok = not suppressed and rt.send_group_msg_succeeded(data) and bool(rt.chat_archive.outbound_message_id(data))
    rt.emit_perf_stat("fun_command", group_id=job.group_id, ok=ok, output_len=len(image))
    if not ok and not suppressed and rt.fun_request_available(job):
        await rt.fun_notice(job.event, "图片已做好，但没有确认送达。请先看看是否收到，避免重复制作。", epoch=job.epoch, stage="receipt")

async def submit_fun_command(rt: Any, event):
    parsed = rt.fun_commands.parse_event(event)
    if event.get('_telegram_command') == '/wordcloud':
        parsed = ('wordcloud', event.get('_telegram_args') or 'today')
    if not parsed or not rt.is_allowed_group(event):
        return {"ok": True, "ignored": "not_fun_command"}
    group = event["group_id"]
    epoch = rt._reply_trace_epochs.get(group, 0)
    kind, content = parsed
    if not rt.fun_group_enabled(kind, group):
        return await rt.fun_notice(event, "本群尚未开启这个功能。", epoch=epoch)
    if kind == "sticker" and not content:
        return await rt.fun_notice(event, rt.pjsk_stickers.help_text(), epoch=epoch)
    if kind == "daily" and content in {"帮助", "help", "列表"}:
        return await rt.fun_notice(event, rt.daily_report.HELP, epoch=epoch)
    try:
        if kind == "sticker":
            rt.pjsk_stickers.parse(content)
        elif kind == 'wordcloud':
            if content not in {'today', 'yesterday', 'last_7_days'}:
                raise rt.fun_commands.InputError('可选时段：today、yesterday、last_7_days。')
        else:
            rt.daily_report.report_day(content)
    except rt.fun_commands.InputError as error:
        return await rt.fun_notice(event, str(error), epoch=epoch)
    status = rt.FUN_JOBS.submit(event, kind, content, epoch, rt.process_fun_request, rt.fun_failed)
    rt.increment_runtime_counter("commands_total")
    if status in {"busy", "unavailable", "cooldown"}:
        notice = ("每人制作贴纸需间隔5秒，请稍后再试。" if status == "cooldown" and kind == "sticker"
                  else "日报每两分钟可制作一次，请稍后再试。" if status == "cooldown"
                  else "正在制作中，请稍后再试。")
        return await rt.fun_notice(event, notice, epoch=epoch)
    return {"ok": True, "trigger": kind, "status": status}

def draw_status(rt: Any) -> dict[str, Any]:
    return {"enabled": rt.DRAW_ENABLED, **rt.DRAW_FLIGHT.status(),
            "preparation_timeout_seconds": rt.draw_context.PREPARATION_SECONDS,
            "prompt_model": rt.admin_view.safe_model_provider_details(rt.DRAW_CLIENT.rewrite.model, "")["model"]}

def draw_request_available(rt: Any, job: draw_command.Request) -> bool:
    return bool(rt.DRAW_ENABLED and not job.cancelled and rt.is_allowed_group(job.event)
                and rt._reply_trace_epochs.get(job.group_id, 0) == job.epoch)

def record_text_tool_external_output(rt: Any, event: dict, data: dict, suppressed: bool, text: str) -> None:
    marker = event.get("_text_output_receipt")
    if (type(marker) is rt.text_sending.ExternalReceipt and not suppressed
            and rt.send_group_msg_succeeded(data) and rt.chat_archive.outbound_message_id(data)):
        marker.message_id = rt.chat_archive.outbound_message_id(data)
        marker.text = text

async def draw_notice(rt: Any, event: dict[str, Any], text: str, *, epoch: int) -> dict[str, Any]:
    group_id = rt.group_id_from_event(event, default=None)
    mid = rt.message_id_from_event(event)
    message = ([{"type": "reply", "data": {"id": mid}}] if mid else [])
    message.append({"type": "text", "data": {"text": text}})
    data, suppressed = await rt.send_group_msg_rate_limited(group_id, message, once=True,
        scope="draw-notice:" + rt.runtime_interaction_id(event),
        before_send=lambda: "draw_source_changed" if (
            not rt.is_allowed_group(event) or rt._reply_trace_epochs.get(group_id, 0) != epoch) else "")
    rt.record_text_tool_external_output(event, data, suppressed, text)
    return {"ok": not suppressed and rt.send_group_msg_succeeded(data),
            "replied": not suppressed and rt.send_group_msg_succeeded(data), "trigger": "draw"}

async def draw_request_failed(rt: Any, job: draw_command.Request, reason: str, *, stage: str = "") -> None:
    rt.emit_perf_stat("draw_command", group_id=job.group_id, reason=reason, error_stage=stage, ok=False)
    if rt.draw_request_available(job):
        await rt.draw_notice(job.event, {"content_blocked": "生图服务拒绝了这次请求，本次不计入绘图次数。",
            "reference_unavailable": "没能读取到要修改的参考图片，请重新发图后再试。本次不计入绘图次数。",
            "prompt_unavailable": "这次没能准备好绘图提示词，请稍后再试。本次不计入绘图次数。"}.get(reason, "这张没画成，请稍后再试。"), epoch=job.epoch)

async def prepare_draw_reference_pngs(rt: Any, job: draw_command.Request) -> list[bytes]:
    def decode(content):
        with Image.open(BytesIO(content)) as source:
            if source.width * source.height > rt.image_generation.MAX_PIXELS:
                raise ValueError("oversized")
            image = ImageOps.exif_transpose(source).convert("RGB")
            image.thumbnail((1536, 1536))
            buffer = BytesIO()
            image.save(buffer, format="PNG")
            if buffer.tell() > 8 * 1024 * 1024:
                raise ValueError("oversized")
            return buffer.getvalue()

    images = []
    for ref in job.reference_refs:
        result = await rt.fetch_group_image(ref)
        if result.status != "ok" or not result.content:
            raise rt.image_generation.GenerationError("reference_unavailable", stage="reference_fetch")
        try:
            images.append(await rt.asyncio.to_thread(decode, result.content))
        except (ValueError, OSError, SyntaxError, Image.DecompressionBombError):
            raise rt.image_generation.GenerationError("reference_unavailable", stage="reference_decode") from None
    return images

async def prepare_draw_prompt(rt: Any, job: draw_command.Request, content: str) -> str:
    # One shared deadline includes quote lookup, local context, tools and both
    # model turns. No stage starts a fresh preparation budget.
    deadline = rt.time.monotonic() + rt.draw_context.PREPARATION_SECONDS
    async with rt.asyncio.timeout(rt.draw_context.PREPARATION_SECONDS):
        status = await rt.reply_resolution.hydrate_quotes(job.event, cached=rt.recent_message_by_id,
                                                      fetch=rt.quote_fetcher_for_group(job.group_id), timeout=1)
        items = list(rt.recent_messages_for_group(job.group_id))[-20:]
        def snapshot():
            graph_text = ""
            if hasattr(rt, "memory_graph") and hasattr(rt, "GROUP_CONFIG_DIR"):
                try:
                    recent_texts = [str(it.get("text") or "") for it in items[-6:] if isinstance(it, dict)]
                    mentioned_qqs = rt.onebot.mentioned_account_ids(job.event.get("message"))
                    store = rt.memory_graph.MemoryGraphStore(rt.GROUP_CONFIG_DIR, job.group_id)
                    graph_text = store.render_prompt_context(
                        content or "",
                        sender_qq=job.event.get("user_id") or "",
                        mentioned_qqs=mentioned_qqs,
                        recent_texts=recent_texts,
                        max_chars=1200,
                    )
                except Exception:
                    graph_text = ""
            return rt.draw_context.render(job.event, items, rt.account_roster_for_event(job.event),
                quote=status == "resolved", current_time=rt.datetime.now(rt.ZoneInfo("Asia/Shanghai")).isoformat(),
                memory_graph_text=graph_text)
        work = rt.DRAW_FLIGHT.for_group(job.group_id).context_work
        context = await work.run("draw", snapshot, timeout=max(.001, deadline - rt.time.monotonic()))
        if not rt.draw_request_available(job):
            raise rt.image_generation.GenerationError("source_changed")
        memory_enabled = rt.direct_memory_tools_enabled(job.group_id)
        async def lookup(name: str, args: dict, remaining: float) -> str:
            if not rt.draw_request_available(job):
                raise rt.image_generation.GenerationError("source_changed")
            def read():
                if name == "recall_memory" and hasattr(rt, "memory_graph"):
                    store = rt.memory_graph.MemoryGraphStore(rt.GROUP_CONFIG_DIR, job.group_id)
                    recalled = store.hybrid_recall(str(args.get("query") or ""), limit=6)
                    if not recalled.get("entities") and not recalled.get("episodes"):
                        return "本群长期记忆图谱中暂未检索到相关人物、黑话或情景记录。"
                    return rt.json.dumps(recalled, ensure_ascii=False)
                owner = rt.build_memory_tools_for_group(job.group_id)
                return owner.execute({**args, "action": name})
            try:
                return await work.run("draw", read, timeout=remaining)
            except rt.blocking_work.Busy:
                return "本次本地资料读取忙碌，未完成查询。"
        return await rt.DRAW_CLIENT.refine(content, context=context,
            **({"edit": True} if job.reference_refs else {}),
            execute=lookup if memory_enabled else None, available=lambda: rt.draw_request_available(job),
            timeout=max(.001, deadline - rt.time.monotonic()))

async def process_draw_request(rt: Any, job: draw_command.Request) -> None:
    if not rt.draw_request_available(job):
        return
    resend = job.resend or (job.description is None and rt.draw_command.event_content(job.event) == "重发")
    if not resend and not rt.bot_admin(job.event):
        try:
            job.quota = await rt.DRAW_QUOTA.reserve(job.event.get("user_id"))
        except rt.draw_quota.Unavailable:
            await rt.draw_notice(job.event, "绘图次数暂时读取失败，请稍后再试。", epoch=job.epoch)
            return
        if job.quota is None:
            account = rt.DRAW_QUOTA.account(job.event.get("user_id"))
            pending = any(r.account == account and r.day == rt.draw_quota.period(rt.DRAW_QUOTA.now())
                          for r in rt.DRAW_QUOTA.pending)
            message = ("今日剩余绘图次数已被进行中的任务占用，请等完成后再试。" if pending
                       else rt.draw_quota.EXHAUSTED)
            await rt.draw_notice(job.event, message, epoch=job.epoch)
            return
    try:
        await rt.execute_draw_request(job)
    finally:
        if job.quota is not None:
            rt.DRAW_QUOTA.release(job.quota)

async def execute_draw_request(rt: Any, job: draw_command.Request) -> None:
    if not rt.draw_request_available(job):
        return
    started = rt.runtime_now()
    flight = rt.DRAW_FLIGHT.for_group(job.group_id)
    content = job.description if job.description is not None else rt.draw_command.event_content(job.event)
    if job.resend or (job.description is None and content == "重发"):
        png = flight.retained_image(job)
        if png is None:
            await rt.draw_notice(job.event, "没有可以重发的图片了，告诉我想画什么，我再画一张。", epoch=job.epoch)
            return
    else:
        # Admission is already reserved. A notice failure must not lose the job.
        try:
            await rt.asyncio.wait_for(rt.draw_notice(job.event, "任务收到，生成中。", epoch=job.epoch), 5)
        except TimeoutError:
            rt.emit_perf_stat("draw_command", group_id=job.group_id, ok=False, reason="ack_timeout")
        if not rt.draw_request_available(job):
            return
        if rt.text_utils.contains_authentication_secret(content or ""):
            await rt.draw_notice(job.event, "描述里似乎含有密钥，请去掉后再试。", epoch=job.epoch)
            return
        try:
            prompt = await rt.prepare_draw_prompt(job, content)
        except rt.image_generation.GenerationError as error:
            await rt.draw_request_failed(job, str(error), stage=error.stage)
            return
        except TimeoutError:
            await rt.draw_request_failed(job, "prompt_unavailable", stage="prompt_prepare")
            return
        if not rt.draw_request_available(job):
            return
        if rt.text_utils.contains_authentication_secret(prompt):
            await rt.draw_request_failed(job, "unsafe_prompt")
            return
        job.image_prompt = prompt
        try:
            ref_pngs = await rt.prepare_draw_reference_pngs(job) if job.reference_refs else []
            if not rt.draw_request_available(job):
                return
            png = await rt.DRAW_CLIENT.generate(prompt, images=ref_pngs) if ref_pngs else await rt.DRAW_CLIENT.generate(prompt)
        except rt.image_generation.GenerationError as error:
            await rt.draw_request_failed(job, str(error), stage=error.stage)
            return
        if not rt.draw_request_available(job):
            return
        if job.quota is not None:
            job.quota_day = job.quota.day
            try:
                job.quota_used = await rt.DRAW_QUOTA.complete(job.quota)
            except rt.draw_quota.Unavailable:
                job.quota_used = job.quota.used
                rt.emit_perf_stat("draw_command", group_id=job.group_id, ok=False, reason="quota_storage")
    if not rt.draw_request_available(job):
        return
    # Retried sends reuse the image and charge, even when today's quota is full.
    count = job.quota_used
    label = ""
    if job.quota_day and job.quota_day != rt.draw_quota.period(rt.DRAW_QUOTA.now()):
        label = "本图计入上一周期 "
    suffix = " (管理员，不限次数)" if rt.bot_admin(job.event) else f" {label}({count}/{rt.draw_quota.LIMIT})"
    # Keep only one decoded result in memory for ten minutes, never on disk.
    flight.retain(job, png)
    job.send_started = True
    token = rt.draw_command.ARCHIVE_REQUEST.set(job)
    try:
        data, suppressed = await rt.send_group_msg_rate_limited(job.group_id,
            rt.image_generation.segments(png, job.event["user_id"])
            + [{"type": "text", "data": {"text": suffix}}], once=True,
            scope="draw:" + rt.runtime_interaction_id(job.event),
            before_send=lambda: "draw_source_changed" if not rt.draw_request_available(job) else "")
    finally:
        rt.draw_command.ARCHIVE_REQUEST.reset(token)
    if not rt.draw_request_available(job):
        flight.clear_retained()
        return
    if not suppressed and rt.send_group_msg_succeeded(data) and rt.chat_archive.outbound_message_id(data):
        flight.clear_retained()
        rt.record_text_tool_external_output(job.event, data, suppressed, "图片已发送。")
        rt.remember_bot_reply(job.group_id, "[生成图片内容说明（绘图提示词）] " + job.image_prompt,
                           job.event.get("self_id"))
        item = rt.recent_messages_for_group(job.group_id)[-1]
        item["message_id"] = rt.chat_archive.outbound_message_id(data)
        item["annotation"] = "已发送的生成图片；内容说明来自绘图提示词，不是实际像素识别或人物事实。"
        if rt.CONTEXT_PERSIST_ENABLED:
            await rt.save_context_cache_async()
        rt.emit_perf_stat("draw_command", group_id=job.group_id, ok=True,
                       duration_ms=rt.runtime_elapsed_ms(started), output_len=len(png))
    elif not suppressed:
        # No automatic resend on uncertain delivery. Explicit model-selected resend only.
        text = ("图片画好了，但发送失败。十分钟内可以叫我重发。" if rt.outbound.definitely_rejected(data)
                else "图片画好了，但没确认是否送达。如果没收到，十分钟内可以叫我重发。")
        await rt.draw_notice(job.event, text, epoch=job.epoch)
        rt.emit_perf_stat("draw_command", group_id=job.group_id, ok=False, reason="send_failed")

def submit_draw_tool(rt: Any, event: dict[str, Any], args: dict, *, epoch: int, image_refs=()) -> str:
    """Admission only: image work owns its lifetime outside the answer deadline."""
    if not rt.answer_agent.valid_arguments(args, rt.answer_agent.DRAW_TOOL):
        return '{"status":"invalid_arguments"}'
    group_id = rt.group_id_from_event(event, default=None)
    if (not rt.DRAW_ENABLED or not rt.is_allowed_group(event) or group_id is None
            or rt._reply_trace_epochs.get(group_id, 0) != epoch):
        return '{"status":"unavailable"}'
    indices = dict.fromkeys(args.get("reference_images", ()))
    if any(not 1 <= index <= len(image_refs) for index in indices):
        return '{"status":"invalid_arguments","message":"参考图编号不在本轮图片目录中。"}'
    status = rt.DRAW_FLIGHT.submit(event, epoch, rt.process_draw_request, rt.draw_request_failed,
                               description=args["description"], reference_refs=tuple(image_refs[index-1] for index in indices))
    notes = {"accepted": "请求已提交，系统将检查每日额度，生成完成后自动发图。",
             "queued": "本群前一张还在生成，已加入排队（最多排队2张），系统将检查额度并在完成后自动发图。",
             "busy": "本群上一张还在画，本次未接单；请稍后再提。",
             "duplicate": "本条消息已处理，不会重复生成。", "unavailable": "生图当前不可用。"}
    return rt.json.dumps({"status": status, "message": notes[status]}, ensure_ascii=False)

async def submit_draw_command(rt: Any, event: dict[str, Any]) -> dict[str, Any]:
    if not rt.is_allowed_group(event):
        return {"ok": True, "ignored": "not_group_message"}
    epoch = rt._reply_trace_epochs.get(event["group_id"], 0)
    content = rt.draw_command.event_content(event)
    if not rt.DRAW_ENABLED:
        return await rt.draw_notice(event, "生图暂未启用。", epoch=epoch)
    if content is None:
        return {"ok": True, "ignored": "not_draw_command"}
    if len(content) > 12000:
        return await rt.draw_notice(event, "描述太长了，请缩短到 12000 字以内。", epoch=epoch)
    refs = rt.media_refs_for_event(event, max_refs=rt.OCR_MAX_IMAGES_PER_MESSAGE, include_reply_media=True
                                  ) if event.get('_telegram_command') == '/draw' else ()
    status = rt.DRAW_FLIGHT.submit(event, epoch, rt.process_draw_request, rt.draw_request_failed, reference_refs=tuple(refs))
    rt.increment_runtime_counter("commands_total")
    if status == "queued":
        await rt.draw_notice(event, "上一张还在画，已帮你排上队（排到时核对今日额度），画完就发。", epoch=epoch)
    if status == "no_image":
        await rt.draw_notice(event, "没有可以重发的图片了，告诉我想画什么，我再画一张。", epoch=epoch)
    if status in {"busy", "unavailable"}:
        return await rt.draw_notice(event, "上一张还在画，等画完再叫我吧。", epoch=epoch)
    return {"ok": True, "trigger": "draw", "status": status}

async def speak_notice(rt: Any, event: dict[str, Any], text: str, *, epoch: int) -> dict[str, Any]:
    group_id = rt.group_id_from_event(event, default=None)
    mid = rt.message_id_from_event(event)
    message = ([{"type": "reply", "data": {"id": mid}}] if mid else [])
    message.append({"type": "text", "data": {"text": text}})
    data, suppressed = await rt.send_group_msg_rate_limited(group_id, message, once=True,
        scope="speak-notice:" + rt.runtime_interaction_id(event),
        before_send=lambda: "speak_source_changed" if (
            not rt.is_allowed_group(event) or not rt.group_access_enabled(group_id)
            or rt._reply_trace_epochs.get(group_id, 0) != epoch) else "")
    rt.record_text_tool_external_output(event, data, suppressed, text)
    return {"ok": not suppressed and rt.send_group_msg_succeeded(data), "replied": not suppressed
            and rt.send_group_msg_succeeded(data), "trigger": "speak"}

def speak_request_available(rt: Any, job: speak_command.Request) -> bool:
    return bool(not job.cancelled
                and (rt.speak_tool_active(job.event) if job.script is not None else rt.voice_output_active(job.event))
                and rt.is_allowed_group(job.event)
                and rt._reply_trace_epochs.get(job.group_id, 0) == job.epoch)

async def speak_request_failed(rt: Any, job: speak_command.Request, reason: str) -> None:
    rt.increment_runtime_counter("voice_output_" + reason)
    if rt.speak_request_available(job):
        await rt.speak_notice(job.event, "这次语音没能完成，请稍后再试。", epoch=job.epoch)

async def process_speak_request(rt: Any, job: speak_command.Request) -> None:
    start = rt.runtime_now()
    event, group_id = job.event, job.group_id
    if not rt.speak_request_available(job):
        return
    search_result = None
    if job.script is not None:
        targets = rt.reply_action_targets_for_event(event, "")
        delivery = rt.replace(targets.default_delivery(), output_mode="voice",
                           voice_script=job.script, voice_translation=job.translation)
    else:
        await rt.asyncio.wait_for(rt.reply_resolution.hydrate_quotes(
            event, cached=rt.recent_message_by_id, fetch=rt.quote_fetcher_for_group(job.group_id)), 10)
        content = rt.speak_command.command_content(rt.onebot.message_to_text(
            event.get("message"), bot_qq=rt.bot_id_for_event(event), include_rich=False))
        if event.get('_telegram_command') == '/speak':
            content = event.get('_telegram_args', '')
        if content is None:
            await rt.speak_request_failed(job, "invalid_command")
            return
        question = content or "/speak"
        targets = rt.replace(rt.reply_action_targets_for_event(event, question), reply_required=True)
        intent = {"kind": "direct", "event": event, "trigger": "speak",
                  "_reply_action_targets": targets}
        prompt = await rt.build_prompt_async(event, question, "",
            external_search_context="本轮是独立语音命令，未指定语言默认中文，明确要求日文时用日文。优先回应命令附带的当前内容；未附带内容时结合当前引用和本群近期对话决定口播内容；尚未调用联网工具。")
        if not rt.speak_request_available(job):
            return
        generated, search_result = await rt.generate_direct_agent_reply(prompt, group_id, event, intent, question)
        if not rt.speak_request_available(job):
            return
        delivery = generated.get("delivery")
        if (generated.get("generation_failed") or type(delivery) is not rt.reply_actions.Delivery
                or delivery.output_mode != "voice" or delivery.addressee_id != targets.initiator_id
                or delivery.reply_id or delivery.mention_ids):
            await rt.speak_request_failed(job, "generation_failed")
            return
    script = delivery.voice_script
    spoken = rt.voice_output.script_text(script)
    if (not rt.voice_output.parse_script(rt.voice_output.script_payload(script))
            or not spoken or (job.script is None and generated.get("reply") != spoken)
            or rt.text_utils.contains_authentication_secret(spoken)):
        await rt.speak_request_failed(job, "script_changed")
        return
    translation = (rt.voice_output.parse_translation(delivery.voice_translation)
                   if rt.voice_output.needs_translation(script) else "")
    if (rt.voice_output.needs_translation(script) and (not translation
            or rt.text_utils.contains_authentication_secret(translation)
            or not rt.model_output.output_safe_when_guard_unavailable(translation))):
        await rt.speak_request_failed(job, "translation_invalid")
        return
    synthesis_start = rt.runtime_now()
    audio = await rt.VOICE_OUTPUT_CLIENT.synthesize(script, available=lambda: rt.speak_request_available(job))
    rt.emit_perf_stat("voice_synthesis", group_id=group_id, duration_ms=rt.runtime_elapsed_ms(synthesis_start),
                   output_len=len(spoken), reason=audio.status, ok=audio.status == "ok")
    if not rt.speak_request_available(job):
        return
    if audio.status != "ok":
        await rt.speak_request_failed(job, audio.status)
        return
    token = rt.voice_output.ARCHIVE_TRANSCRIPT.set((group_id, spoken))
    try:
        # Once dispatch starts, timeout/transport uncertainty must not resend.
        job.send_started = True
        data, suppressed = await rt.send_group_msg_rate_limited(group_id, audio.segments(), once=True,
            scope="speak:" + rt.runtime_interaction_id(event),
            before_send=lambda: "speak_source_changed" if not rt.speak_request_available(job) else "")
    finally:
        rt.voice_output.ARCHIVE_TRANSCRIPT.reset(token)
    if suppressed:
        return
    if rt.outbound.definitely_rejected(data):
        await rt.speak_request_failed(job, "send_rejected")
        return
    mid = rt.chat_archive.outbound_message_id(data)
    if not rt.send_group_msg_succeeded(data) or not mid:
        rt.increment_runtime_counter("voice_output_send_uncertain")
        return
    rt.record_text_tool_external_output(event, data, suppressed, spoken)
    # A recall during dispatch cannot retract confirmed delivery, but must not
    # repopulate deleted context. The central owner retains the actual receipt.
    if rt.speak_request_available(job):
        rt.remember_bot_reply(group_id, spoken, event.get("self_id"),
            web_research_status=rt.search_provenance.from_outcome(search_result))
        item = rt.recent_messages_for_group(group_id)[-1]
        item["message_id"] = mid
        item["delivery"] = rt.reply_actions.history_delivery(delivery)
        item["annotation"] = rt.reply_actions.history_note(delivery, targets) + "；实际发送语音，所记正文为语音合成输入文本"
        if rt.CONTEXT_PERSIST_ENABLED:
            await rt.save_context_cache_async()
    rt.increment_runtime_counter("voice_output_sent")
    if translation and rt.speak_request_available(job):
        translated, suppressed = await rt.send_group_msg_rate_limited(group_id, [
            {"type": "reply", "data": {"id": mid}},
            {"type": "text", "data": {"text": translation}}], once=True,
            scope="speak_translation:" + rt.runtime_interaction_id(event),
            before_send=lambda: "speak_source_changed" if not rt.speak_request_available(job) else "")
        translated_mid = rt.chat_archive.outbound_message_id(translated)
        if not suppressed and rt.send_group_msg_succeeded(translated) and translated_mid:
            rt.increment_runtime_counter("voice_translation_sent")
            if rt.speak_request_available(job):
                rt.remember_bot_reply(group_id, translation, event.get("self_id"),
                    web_research_status=rt.search_provenance.from_outcome(search_result))
                item = rt.recent_messages_for_group(group_id)[-1]
                item["message_id"] = translated_mid
                item["delivery"] = rt.reply_actions.history_delivery(rt.replace(
                    delivery, reply_id=mid, mention_ids=(), output_mode="text"))
                item["annotation"] = "对应上一条日文语音的中文译文"
                if rt.CONTEXT_PERSIST_ENABLED:
                    await rt.save_context_cache_async()
        elif not suppressed:
            rt.increment_runtime_counter("voice_translation_send_failed")
    rt.emit_perf_stat("speak_command", group_id=group_id, trigger="speak", ok=True,
                   duration_ms=rt.runtime_elapsed_ms(start), output_len=len(spoken),
                   queue_wait_ms=max(0, int((rt.time.monotonic() - job.queued_at) * 1000) - rt.runtime_elapsed_ms(start)))

def submit_speak_tool(rt: Any, event: dict[str, Any], args: dict, *, epoch: int) -> str:
    """Admit prepared speech without holding the main answer open for TTS."""
    spec = rt.answer_agent.speak_tool(chinese_only=event.get("_atmosphere_entry") == "ambient")
    if not rt.answer_agent.valid_arguments(args, spec):
        return '{"status":"invalid_arguments"}'
    script = rt.voice_output.parse_script([{"language": args.get("language", "zh"), "text": args["text"]}])
    translation = (rt.voice_output.parse_translation(args.get("translation"))
                   if rt.voice_output.needs_translation(script) else "")
    if (not script or (rt.voice_output.needs_translation(script) and not translation)
            or any(rt.text_utils.contains_authentication_secret(value)
                   or not rt.model_output.output_safe_when_guard_unavailable(value)
                   for value in (args["text"], translation) if value)):
        return '{"status":"invalid_arguments","message":"需要中文或日文口播；日文需完整中文译文。"}'
    group_id = rt.group_id_from_event(event, default=None)
    if not rt.speak_tool_active(event) or rt._reply_trace_epochs.get(group_id, 0) != epoch:
        return '{"status":"unavailable"}'
    status = rt.SPEAK_QUEUE.submit(event, epoch, rt.process_speak_request, rt.speak_request_failed,
                                script=script, translation=translation)
    if status == 'queued' and not rt.voice_output.explicit_voice_request(rt.onebot.message_to_text(
            event.get('message'), bot_qq=rt.bot_id_for_event(event), include_rich=False)):
        rt._voice_last_spontaneous_at[group_id] = rt.time.monotonic()
    notes = {"queued": "语音已入队并将自动发送，无需再发任何接单或等待提示。",
             "busy": "本群上一条语音正在处理，本次未接单；请稍后再提。",
             "duplicate": "本条消息已处理，不会重复合成发送。", "unavailable": "语音当前不可用。"}
    return rt.json.dumps({"status": status, "message": notes[status]}, ensure_ascii=False)

async def enqueue_speak_command(rt: Any, event: dict[str, Any]) -> dict[str, Any]:
    event = {**event, "_speak_command": True}
    group_id = rt.group_id_from_event(event, default=None)
    epoch = rt._reply_trace_epochs.get(group_id, 0)
    if not rt.voice_output_active(event):
        return await rt.speak_notice(event, "本群暂未启用语音。", epoch=epoch)
    status = rt.SPEAK_QUEUE.submit(event, epoch, rt.process_speak_request, rt.speak_request_failed)
    rt.increment_runtime_counter("commands_total")
    if status in {"busy", "unavailable"}:
        return await rt.speak_notice(event, "本群上一条语音正在处理，请稍后再试。", epoch=epoch)
    return {"ok": True, "queued": status == "queued", "trigger": "speak", "status": status}

async def send_action_tool_result(rt: Any, event: dict, text: str, *, epoch: int, tool: str) -> dict:
    """Send a deterministic result through the existing guarded group transport."""
    group = rt.group_id_from_event(event, default=None)
    def available():
        return rt.is_allowed_group(event) and rt.sender_access_permitted(event) and rt._reply_trace_epochs.get(group, 0) == epoch
    if not available():
        return {"status": "unavailable"}
    mid = rt.message_id_from_event(event)
    message = ([{"type": "reply", "data": {"id": mid}}] if mid else [])
    message.append({"type": "text", "data": {"text": text}})
    token = rt.text_sending.ARCHIVE_AVAILABLE.set(available)
    try:
        data, suppressed = await rt.send_group_msg_rate_limited(group, message, once=True,
            scope="action-" + tool + ":" + rt.runtime_interaction_id(event),
            before_send=lambda: "action_source_changed" if not available() else "")
    finally:
        rt.text_sending.ARCHIVE_AVAILABLE.reset(token)
    rt.record_text_tool_external_output(event, data, suppressed, text)
    receipt = rt.chat_archive.outbound_message_id(data)
    if not suppressed and rt.send_group_msg_succeeded(data) and receipt:
        if available():
            rt.remember_bot_reply(group, text, event.get("self_id"))
            rt.recent_messages_for_group(group)[-1]["message_id"] = receipt
            if rt.CONTEXT_PERSIST_ENABLED:
                await rt.save_context_cache_async()
        return {"status": "sent", "message_id": receipt, "text": text}
    return {"status": "not_sent" if suppressed or rt.outbound.definitely_rejected(data) else "delivery_unknown"}


def _format_song_caption(query: str) -> str:
    cleaned = ' '.join((query or '').split())
    if not cleaned:
        return ''
    match = re.search(r'[《「『]([^》」』]+)[》」』]', cleaned)
    if not match:
        return cleaned
    title = match.group(1).strip()
    if not title:
        return cleaned
    artist = f'{cleaned[:match.start()]} {cleaned[match.end():]}'
    artist = re.sub(r'^[\s\-—–/:：·]+|[\s\-—–/:：·]+$', '', artist)
    artist = ' '.join(artist.split())
    return f'《{title}》 - {artist}' if artist else f'《{title}》'


async def sing_song_action(rt, event, group, args, targets, epoch, marker, accept_text):
    query = args['query'].strip()
    if not 1 <= len(query) <= 100 or rt.text_utils.contains_authentication_secret(query):
        return {'status': 'invalid_arguments'}

    def available():
        return (rt._reply_trace_epochs.get(group, 0) == epoch and rt.speak_tool_active(event)
                and rt.sender_access_permitted(event))

    if not available():
        return {'status': 'unavailable'}
    reply = []
    if 'reply_to' in args:
        delivery = targets.resolve_control({'reply_to': args['reply_to']})
        if delivery is None:
            return {'status': 'invalid_target'}
        if delivery.reply_id:
            reply.append({'type': 'reply', 'data': {'id': delivery.reply_id}})
    caption_reply = list(reply)
    if not caption_reply:
        request_msg_id = rt.message_id_from_event(event)
        if request_msg_id:
            caption_reply.append({'type': 'reply', 'data': {'id': request_msg_id}})

    async def send(message, label, kind, *, text_followup=False):
        data, suppressed = await rt.send_group_msg_rate_limited(group, message, once=True,
            scope=f"action-sing_song-{kind}:{rt.runtime_interaction_id(event)}",
            before_send=lambda: '' if available() else 'action_source_changed',
            text_followup=text_followup)
        receipt = rt.chat_archive.outbound_message_id(data)
        if suppressed or not rt.send_group_msg_succeeded(data) or not receipt:
            return 'not_sent' if suppressed or rt.outbound.definitely_rejected(data) else 'delivery_unknown'
        marker.message_id, marker.text = receipt, label
        if available():
            rt.remember_bot_reply(group, label, event.get('self_id'))
            rt.recent_messages_for_group(group)[-1]['message_id'] = receipt
            if rt.CONTEXT_PERSIST_ENABLED:
                await rt.save_context_cache_async()
        return 'sent'

    token = rt.text_sending.ARCHIVE_AVAILABLE.set(available)
    try:
        text = args.get('text', '').strip()
        if text:
            if rt.text_utils.contains_authentication_secret(text) or not accept_text or not accept_text(text):
                return {'status': 'invalid_text'}
            text = rt.finalize_direct_reply(rt.review_generated_reply(text))
            if not text:
                return {'status': 'invalid_text'}
        intro = text and not rt.VOICE_OUTPUT_CLIENT.busy
        if intro:
            status = await send(reply + [{'type': 'text', 'data': {'text': text}}], text, 'intro')
            if status != 'sent':
                return {'status': status}
        audio = await rt.VOICE_OUTPUT_CLIENT.sing(query, available=available)
        if audio.status != 'ok':
            if intro and audio.status == 'not_found' and available():
                note = '没找到这首歌的可用音源，换一首试试吧。'
                status = await send([{'type': 'text', 'data': {'text': note}}], note, 'notice')
                return {'status': 'not_found', 'end_turn': True} if status == 'sent' else {'status': status}
            return {'status': audio.status}
        label = f'[唱歌：{query}]'
        transcript = rt.voice_output.ARCHIVE_TRANSCRIPT.set((group, label))
        try:
            status = await send(audio.segments(), label, 'audio')
        finally:
            rt.voice_output.ARCHIVE_TRANSCRIPT.reset(transcript)
        if status != 'sent':
            return {'status': status}
        caption = _format_song_caption(query)
        if caption and available():
            await send(caption_reply + [{'type': 'text', 'data': {'text': caption}}], caption, 'caption',
                       text_followup=True)
    finally:
        rt.text_sending.ARCHIVE_AVAILABLE.reset(token)
    rt.increment_runtime_counter('voice_sing_sent')
    return {'status': 'sent', 'query': query, 'end_turn': args.get('end_turn', True) is not False}


async def execute_group_action_tool(rt: Any, event: dict, name: str, args: dict, *, targets,
                                    outputs: action_tools.Outputs, epoch: int, accept_meme_text=None) -> str:
    group = rt.group_id_from_event(event, default=None)
    def result(**fields):
        return rt.json.dumps(fields, ensure_ascii=False)
    spec = next((t for t in rt.action_tools.TOOLS if t["function"]["name"] == name), None)
    if spec is None or not rt.answer_agent.valid_arguments(args, spec):
        return result(status="invalid_arguments")
    if (not rt.is_allowed_group(event) or not rt.sender_access_permitted(event)
            or rt._reply_trace_epochs.get(group, 0) != epoch or not targets.matches(event)):
        return result(status="unavailable")
    if name in {"sticker_catalog", "make_sticker"} and not rt.fun_group_enabled("sticker", group):
        return result(status="unavailable")
    if name == "daily_report" and not rt.fun_group_enabled("daily", group):
        return result(status="unavailable")
    if name == "wordcloud" and not rt.fun_group_enabled("wordcloud", group):
        return result(status="unavailable")
    if name == "resend_draw" and not rt.DRAW_ENABLED:
        return result(status="unavailable")
    if name == "moderate_user" and not rt.bot_admin(event):
        return result(status="forbidden", message="只有机器人管理员可以设置屏蔽。")
    if name == "set_proactive_threshold" and not rt.bot_admin(event):
        return result(status="forbidden", message="只有机器人管理员可以调整主动发言阈值。")
    if name == "sticker_catalog":
        characters = rt.pjsk_stickers.characters()
        selected = args.get("character")
        if selected is not None:
            items = characters.get(selected)
            return result(status="ok", character=selected, actions=[
                {"action": item["action_id"], "name": item["name"]} for item in items]) if items else result(status="invalid_arguments")
        return result(status="ok", characters=[{"character": key, "name": items[0]["character_name"],
            "actions": len(items)} for key, items in characters.items()])
    key = name + ":" + rt.json.dumps(args, sort_keys=True, ensure_ascii=False)
    if key in outputs.results:
        return outputs.results[key]
    # Reserve before awaiting a send/storage write: retrying the tool cannot
    # repeat an operation whose result was lost or cancelled.
    outputs.results[key] = result(status="unconfirmed", message="本轮已经尝试该操作，不能确认结果；不要重复执行。")
    marker = rt.text_sending.ExternalReceipt()
    action_event = {**event, "_text_output_receipt": marker}
    outputs.external.append(marker)
    try:
        if name == 'sing_song':
            outputs.results[key] = result(**await rt.sing_song_action(event, group, args, targets, epoch, marker, accept_meme_text))
            return outputs.results[key]
        if name == "stat":
            text = await rt.build_stat_command_reply(group, event)
        elif name == "jrrp":
            text, _ = rt.build_jrrp_reply(event.get("user_id"), rt._sender_name(event))
        elif name == "show_context":
            text = rt.build_context_command_reply(group)
        elif name == "set_proactive_threshold":
            try:
                await rt.asyncio.to_thread(rt.atmosphere_observer.save_group_threshold,
                                        rt.GROUP_CONFIG_DIR, group, args["threshold"])
                text = f'本群主动发言阈值已设为 {args["threshold"]}/100。'
            except OSError:
                text = "主动发言阈值未能保存，本次未修改，请稍后再试。"
        elif name == "moderate_user":
            people = {person[0]: rt.group_moderation.account(person[1]) for person in targets.people}
            target = people.get(args["person"])
            if target is None or target in rt.BOT_ADMIN_IDS or target == rt.group_moderation.account(event.get("self_id")):
                return result(status="invalid_target", message="目标须是本轮目录中的群友，不能屏蔽机器人或管理员。")
            try:
                changed = await rt.GROUP_MODERATION.change(group, target, blocked=args["action"] == "block")
                text = (("已在本群屏蔽该用户。" if changed else "该用户已被本群屏蔽。") if args["action"] == "block"
                        else ("已取消本群对该用户的屏蔽。" if changed else "该用户未被本群屏蔽。"))
            except rt.group_moderation.Unavailable:
                text = "屏蔽设置暂时无法保存，请稍后再试。"
        elif name == "resend_draw":
            status = rt.DRAW_FLIGHT.submit(action_event, epoch, rt.process_draw_request, rt.draw_request_failed, resend=True)
            notes = {"accepted": "已提交重发任务，尚未确认送达。", "no_image": "没有可重发的图片。若用户要求重新生成，调用 draw。",
                     "busy": "本群有绘图任务进行中，本次没有重发。"}
            outputs.results[key] = result(status=status, message=notes.get(status, "本次未提交重发。"))
            return outputs.results[key]
        else:
            if name == "daily_report":
                content = args.get("day", "")
                rt.daily_report.report_day(content)
                kind = "daily"
            elif name == "wordcloud":
                kind, content = "wordcloud", args.get("period", "today")
            else:
                if args.get("text") and "action" not in args:
                    return result(status="invalid_arguments", message="字幕需要指定动作；可先查看动作目录。")
                content = str(args["character"])
                if "action" in args:
                    content += " " + str(args["action"]) + " " + args.get("text", "")
                rt.pjsk_stickers.parse(content)
                kind = "sticker"
            status = rt.FUN_JOBS.submit(action_event, kind, content, epoch, rt.process_fun_request, rt.fun_failed)
            outputs.results[key] = result(status=status, message="后台任务已提交，完成后自动发送。" if status == "accepted"
                                          else "本次未新建任务，请根据忙碌、冷却或重复状态回应。")
            return outputs.results[key]
        outputs.results[key] = rt.json.dumps(await rt.send_action_tool_result(action_event, text, epoch=epoch, tool=name), ensure_ascii=False)
    except rt.fun_commands.InputError as error:
        outputs.results[key] = result(status="invalid_arguments", message=str(error))
    return outputs.results[key]

def _stat_busy_items(rt: Any, group_id: int) -> list[str]:
    items = []
    if group_id in rt._direct_reply_inflight_groups:
        items.append('生成中')
    if (queued := rt.reply_queue_size(group_id)) > 0:
        items.append(f'排队{queued}条')
    speech = rt.SPEAK_QUEUE.groups.get(group_id)
    if speech and any(job and not job.cancelled for job in (speech.active, *speech.waiting)):
        items.append('语音中')
    elif getattr(rt.VOICE_OUTPUT_CLIENT, 'busy', False):
        items.append('语音合成中')
    draw = rt.DRAW_FLIGHT.groups.get(group_id)
    if draw and ((draw.active and not draw.active.cancelled) or draw.waiting):
        items.append('生图中')
    if any(gid == group_id and not job.cancelled for (gid, _), (job, _) in rt.FUN_JOBS.active.items()):
        items.append('制图中')
    return items


def _stat_search_state(rt: Any) -> str:
    search = rt.WEB_SEARCH_RUNTIME
    if rt.WEB_SEARCH_CONFIG.enabled and getattr(search, 'search_ready', True):
        try:
            status = search.admin_status()
            if all(status.get(role, {}).get('circuit', {}).get('state') == 'open' for role in ('primary', 'fallback')):
                return '熔断'
        except Exception:
            pass
        return '开'
    if getattr(search, 'page_fetch_ready', False):
        return '仅读网页'
    return '未就绪' if rt.WEB_SEARCH_CONFIG.enabled else '关'


def _stat_disk_details(rt: Any, group_id: int) -> tuple[dict | None, dict]:
    counts = {}
    try:
        memory = rt.admin_memory.memory_summary(group_id, group_config_dir=rt.GROUP_CONFIG_DIR)
        counts['memories'] = None if 'error' in memory else memory['active']
    except Exception:
        counts['memories'] = None
    if getattr(rt, 'SCHEDULED_SPEECH_ENABLED', False) and getattr(rt, '_scheduled_speech', None) is not None:
        try:
            counts['reminders'] = len(rt._scheduled_speech.list_reminders(group_id))
        except Exception:
            counts['reminders'] = None
    if rt.MEME_STICKERS_ENABLED and not rt.telegram_adapter.is_telegram_private(group_id):
        try:
            counts['memes'] = len(rt.meme_store(group_id).list_catalog())
        except Exception:
            counts['memes'] = None
    try:
        usage = rt.stat_command.recent_chat_fallbacks(rt.RUNTIME_STATS_FILE)
    except Exception:
        usage = None
    return usage, counts


async def build_stat_command_reply(rt: Any, group_id: int, event: dict[str, Any]) -> str:
    routes = rt.admin_api_routes(group_id)
    deadline = rt.time.monotonic() + 2.0
    fallback_usage = None
    disk_counts = {}
    try:
        snapshot = await rt._stat_read_work.run("stat", lambda: rt.model_usage.last_successful_models(routes),
                                                timeout=2.0)
    except Exception:
        snapshot = {"models": {}, "ledger_unavailable": True}
    else:
        remaining = deadline - rt.time.monotonic()
        if remaining > 0:
            try:
                fallback_usage, disk_counts = await getattr(rt, "_stat_fallback_work", _stat_fallback_work).run(
                    "stat", lambda: _stat_disk_details(rt, group_id), timeout=remaining)
            except Exception:
                fallback_usage = None
    now = rt.time.time()
    event = {**event, 'group_id': group_id}
    counts = {**disk_counts, 'context': len(rt.recent_messages_for_group(group_id)),
              'summaries': len(rt.visible_context_summaries(group_id)),
              'blocked': len(rt.GROUP_MODERATION.groups.get(group_id, ()))}
    draw_ready = any(route.get('role') == 'image_generation' and route.get('ready') for route in routes)
    return rt.stat_command.render(snapshot, fallback_usage=fallback_usage, now=now,
        uptime_seconds=max(0, int(now - getattr(rt, '_runtime_started_at', now))),
        busy_items=_stat_busy_items(rt, group_id), group_counts=counts,
        opt_out_minutes=(rt.SPEECH_EXIT_STATE.remaining_minutes(rt.speech_group_hash(group_id), now=now)
                         if rt.speech_opt_out_active(event) else 0),
        search_state=_stat_search_state(rt),
        image_state=('关' if not rt.OCR_ENABLED else '开' if rt.build_ocr_provider() is not None else '未就绪'),
        draw_state=('关' if not rt.DRAW_ENABLED else '开' if draw_ready else '未就绪'),
        extensions=[label for key, label in [('daily', '日报'), ('wordcloud', '词云'), ('sticker', '贴纸')]
                    if rt.fun_group_enabled(key, group_id)],
        voice_enabled=rt.voice_output_active({**event, "_speak_command": True}),
        proactive_enabled=rt.ATMOSPHERE_SETTINGS.enabled and rt.ATMOSPHERE_SETTINGS.send_enabled
                          and rt.conversation_controller_active(event),
        proactive_threshold=rt.atmosphere_threshold(group_id))

async def execute_command_action(rt: Any, group_id: int | None, event: dict[str, Any], command_action: dict[str, Any]) -> dict[str, Any]:
    epoch = rt._reply_trace_epochs.get(group_id, 0)
    if command_action.get("command") in {"daily", "sticker"}:
        return await rt.submit_fun_command(event)
    if command_action.get("command") == "draw":
        return await rt.submit_draw_command(event)
    if command_action.get("command") == "speak":
        return await rt.enqueue_speak_command(event)
    start = rt.runtime_now()
    interaction_id = str(command_action.get("interaction_id") or rt.runtime_interaction_id(event))
    reply = (await rt.build_stat_command_reply(group_id, event) if command_action.get("command") == "stat"
             else command_action["reply"])
    rt.trace_reply_event(event, "command", command=command_action.get("command"), reply=reply)
    command = str(command_action.get("command") or command_action.get("trigger") or "")
    extra = dict(command_action.get("extra", {}))
    if command in {"stat", "jrrp"}:
        extra["_command_epoch"] = epoch
    result = await rt.send_immediate_reply(
        group_id, reply, event, command_action["trigger"], command_action["log_type"],
        remember_context=bool(command_action.get("remember_context")), **extra,
    )
    rt.increment_runtime_counter("commands_total")
    if result.get("ok"):
        rt.increment_runtime_counter("command_success")
    else:
        rt.increment_runtime_counter("command_errors")
    rt.emit_perf_stat(
        "command_result",
        interaction_id=interaction_id,
        group_id=group_id,
        user_hash=rt.runtime_user_hash(event.get("user_id")),
        command=command,
        trigger=command_action.get("trigger"),
        threaded=False,
        ok=bool(result.get("ok")),
        output_len=len(reply or ""),
        duration_ms=rt.runtime_stats.duration_ms(start),
        e2e_ms=rt.interaction_e2e_ms(interaction_id, rt._interaction_started_at.get(interaction_id)),
    )
    return result

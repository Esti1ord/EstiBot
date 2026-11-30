from __future__ import annotations

from typing import Any, Callable


def _passive_send_status(rt: Any, value):
    return value if isinstance(value, str) and value in ('ok', 'async', 'failed', 'http_error', 'timeout', 'network_error') else 'unknown'


async def send_group_msg(rt: Any, group_id: int, message: str | list[dict]) -> dict[str, Any]:
    start = rt.time.monotonic()
    requested_forward = rt.outbound.is_forward_reply(message)
    forwarded = requested_forward
    if requested_forward:
        if start < rt._forward_retry_after.get(group_id, 0):
            message = message[0]["data"]["content"]
            forwarded = False
        else:
            rt._forward_retry_after.pop(group_id, None)
    data: dict[str, Any] = {"ok": False, "error": "send_not_attempted"}
    try:
        if rt.telegram_adapter.is_telegram_group(group_id):
            data = await rt.TELEGRAM_RUNTIME.send_group_msg(group_id, message)
        elif rt.ONEBOT_REVERSE_WS_ENABLED:
            action, params = rt.outbound.group_send_request(group_id, message)
            data = await rt.ONEBOT_REVERSE_WS.call(
                action, params,
            )
        else:
            data = await rt.outbound.send_group_msg(
                group_id,
                message,
                onebot_http_url=rt.ONEBOT_HTTP_URL,
                access_token=rt.ONEBOT_ACCESS_TOKEN,
            )
        transcript = rt.voice_output.ARCHIVE_TRANSCRIPT.get()
        if (transcript and transcript[0] == group_id and rt.send_group_msg_succeeded(data)
                and not rt.chat_archive.outbound_message_id(data)):
            data = {"error": "voice_receipt_missing"}
        draw = rt.draw_command.ARCHIVE_REQUEST.get()
        if (draw and draw.group_id == group_id and rt.send_group_msg_succeeded(data)
                and not rt.chat_archive.outbound_message_id(data)):
            data = {"error": "draw_receipt_missing"}
        if forwarded and data.get("status") == "failed" and "发送转发消息（res_id：" in str(data.get("message") or data.get("wording")):
            # NapCat uploaded the resource but could not confirm its group message.
            data = {**data, "error": "forward_receipt_missing"}
        if requested_forward and rt.send_group_msg_succeeded(data) and not rt.chat_archive.outbound_message_id(data):
            data = {"error": "forward_receipt_missing"}
        if forwarded and data.get("error") == "forward_receipt_missing":
            rt._forward_retry_after[group_id] = rt.time.monotonic() + 300
        archive_available = rt.text_sending.ARCHIVE_AVAILABLE.get()
        if rt.send_group_msg_succeeded(data) and (archive_available is None or archive_available()):
            rt.archive_outbound_message(group_id, message[0]["data"]["content"] if forwarded else message, data)
        status_code = data.get("status_code") if isinstance(data, dict) else None
        rt.log({
            "type": "send_group_msg",
            "status_code": status_code if type(status_code) is int else None,
            "ok": rt.send_group_msg_succeeded(data) if isinstance(data, dict) else False,
            "onebot_status": rt._passive_send_status(data.get('status')),
            "retcode": data.get('retcode') if type(data.get('retcode')) is int else None,
            "response_len": len(str(data)) if isinstance(data, dict) else 0,
        })
        return data
    except Exception as exc:
        data = {"error": type(exc).__name__}
        reason = ('timeout' if isinstance(exc, (TimeoutError, rt.httpx.TimeoutException)) else
                  'http_error' if isinstance(exc, rt.httpx.HTTPStatusError) else
                  'network_error' if isinstance(exc, (ConnectionError, rt.httpx.TransportError)) else 'unknown')
        rt.log({"type": "send_group_msg_error", "error": reason})
        return data
    finally:
        ok = rt.send_group_msg_succeeded(data)
        rt.increment_runtime_counter("send_attempts")
        if not ok:
            rt.increment_runtime_counter("send_errors")
        rt.runtime_stat(
            "send_group_msg",
            group_id=group_id,
            duration_ms=rt.runtime_stats.duration_ms(start),
            ok=ok,
            status_code=data.get('status_code') if isinstance(data, dict) and type(data.get('status_code')) is int else None,
            onebot_status=rt._passive_send_status(data.get('status') if isinstance(data, dict) else None),
            output_len=rt.outbound.message_length(message),
            suppressed_duplicate=False,
        )


def send_group_msg_succeeded(rt: Any, data: dict[str, Any]) -> bool:
    return rt.outbound.send_group_msg_succeeded(data)


def _outbound_key(rt: Any, message: str | list[dict], *, scope: str = "") -> str:
    return rt.outbound.outbound_key(message, scope=scope)


def is_recent_duplicate_outbound(rt: Any, group_id: int, message: str | list[dict], now: float | None = None, window: float = 30.0, *, scope: str = "") -> bool:
    return rt.outbound.is_recent_duplicate_outbound(
        group_id,
        message,
        recent_by_group=rt._recent_outbound_by_group,
        now=now,
        window=window,
        scope=scope,
    )


def remember_successful_outbound(rt: Any, group_id: int, message: str | list[dict], now: float | None = None, window: float = 30.0, *, scope: str = "") -> None:
    rt.outbound.remember_successful_outbound(
        group_id,
        message,
        recent_by_group=rt._recent_outbound_by_group,
        now=now,
        window=window,
        scope=scope,
    )


async def reserve_outbound_attempt(rt: Any, group_id: int, message: str | list[dict], duplicate_window: float = 30.0, *, scope: str = "") -> tuple[str, bool]:
    key = rt._outbound_key(message, scope=scope)
    async with rt._outbound_lock:
        if rt.is_recent_duplicate_outbound(group_id, message, window=duplicate_window, scope=scope):
            return key, True
        inflight = rt._outbound_inflight_by_group.setdefault(group_id, set())
        if key in inflight:
            return key, True
        inflight.add(key)
        return key, False


async def finish_outbound_attempt(rt: Any, group_id: int, message: str | list[dict], key: str, succeeded: bool, duplicate_window: float = 30.0, *, scope: str = "") -> None:
    async with rt._outbound_lock:
        inflight = rt._outbound_inflight_by_group.setdefault(group_id, set())
        inflight.discard(key)
        if succeeded:
            rt.remember_successful_outbound(group_id, message, window=duplicate_window, scope=scope)


async def send_group_msg_once(rt: Any, group_id: int, message: str | list[dict], duplicate_window: float = 30.0, *, scope: str = "") -> tuple[dict[str, Any], bool]:
    effective_scope = scope or rt._outbound_dedupe_scope.get()
    key, suppressed = await rt.reserve_outbound_attempt(group_id, message, duplicate_window, scope=effective_scope)
    if suppressed:
        rt.log({"type": "duplicate_outbound_suppressed", "group_id": group_id, "message_len": rt.outbound.message_length(message)})
        rt.increment_runtime_counter("duplicate_outbound_suppressed")
        rt.runtime_stat(
            "send_group_msg",
            group_id=group_id,
            duration_ms=0,
            ok=True,
            output_len=rt.outbound.message_length(message),
            suppressed_duplicate=True,
        )
        return {"ok": True, "suppressed": "duplicate_outbound"}, True
    data: dict[str, Any] = {"ok": False, "error": "send_not_attempted"}
    try:
        data = await rt.send_group_msg(group_id, message)
        return data, False
    finally:
        await rt.finish_outbound_attempt(
            group_id,
            message,
            key,
            rt.send_group_msg_succeeded(data),
            duplicate_window=duplicate_window,
            scope=effective_scope,
        )


async def send_group_msg_rate_limited(rt: Any, group_id: int, message: str | list[dict], *, once: bool = False, duplicate_window: float = 30.0, scope: str = "",
                                      before_send: Callable[[], str] | None = None, text_followup: bool = False) -> tuple[dict[str, Any], bool]:
    start = rt.runtime_now()
    waited_ms = 0
    data: dict[str, Any] = {"ok": False, "error": "send_not_attempted"}
    suppressed = False
    async with rt.send_lock_for_group(group_id):
        last_reply_at = rt._last_reply_at_by_group.get(group_id, 0.0)
        interval = min(.6, rt.MIN_SECONDS_BETWEEN_REPLIES) if text_followup else rt.MIN_SECONDS_BETWEEN_REPLIES
        wait = interval - (rt.time.time() - last_reply_at)
        if wait > 0:
            wait_start = rt.runtime_now()
            await rt.asyncio.sleep(wait)
            waited_ms = rt.runtime_elapsed_ms(wait_start)
        suppression_reason = before_send() if before_send is not None else ""
        if suppression_reason:
            data, suppressed = {"ok": True, "suppressed_reason": suppression_reason}, True
        elif once:
            data, suppressed = await rt.send_group_msg_once(group_id, message, duplicate_window=duplicate_window, scope=scope)
        else:
            data = await rt.send_group_msg(group_id, message)
            suppressed = False
        if not suppression_reason and rt.send_group_msg_succeeded(data):
            sent_at = rt.time.time()
            rt._last_reply_at_by_group[group_id] = sent_at
            rt._last_reply_at = sent_at
    rt.emit_perf_stat(
        "send_group_msg_rate_limited",
        group_id=group_id,
        duration_ms=rt.runtime_elapsed_ms(start),
        rate_limit_wait_ms=waited_ms,
        ok=not suppressed and rt.send_group_msg_succeeded(data),
        output_len=rt.outbound.message_length(message),
        suppressed_duplicate=suppressed and not suppression_reason,
        suppressed_before_send=bool(suppression_reason),
    )
    return data, suppressed


async def send_immediate_reply(rt: Any, group_id: int, reply: str, event: dict[str, Any], trigger: str, log_type: str, remember_context: bool = False, **extra: Any) -> dict[str, Any]:
    """发送不进普通回复队列的命令回复，统一限速、失败判断和用户冷却标记。"""
    command_epoch = extra.pop("_command_epoch", None)
    def _check_immediate_send() -> str:
        if command_epoch is not None and rt._reply_trace_epochs.get(group_id, 0) != command_epoch:
            return "command_source_changed"
        return "blocked_user" if not rt.sender_access_permitted(event) else ""
    if rt.REPLY_PREFIX:
        reply = rt.REPLY_PREFIX + reply
    data, _suppressed = await rt.send_group_msg_rate_limited(group_id, reply, before_send=_check_immediate_send)
    if _suppressed:
        return {"ok": True, "replied": False, "ignored": data.get("suppressed_reason", "blocked_user"), "trigger": trigger}
    if not rt.send_group_msg_succeeded(data):
        rt.log({
            "type": f"{log_type}_send_failed",
            "group_id": group_id,
            "user_id": event.get("user_id"),
            "error": rt._passive_send_status(data.get('error') if isinstance(data, dict) else None),
            "status_code": data.get('status_code') if isinstance(data, dict) and type(data.get('status_code')) is int else None,
            "onebot_status": rt._passive_send_status(data.get('status') if isinstance(data, dict) else None),
        })
        return {"ok": False, "replied": False, "trigger": trigger, "error": "send_failed", "response": data}
    if remember_context:
        rt.remember_bot_reply(group_id, reply, event.get("self_id"))
    rt.mark_user_replied(group_id, event.get("user_id"))
    rt.log({"type": f"{log_type}_reply_sent", "group_id": group_id, "user_id": event.get("user_id"), **extra})
    return {"ok": True, "replied": True, "trigger": trigger, **extra}


def record_direct_reply_runtime_result(rt: Any, group_id: int, event: dict[str, Any], *, trigger: str, result: dict[str, Any], output_len: int, duration_start: float, perf: dict[str, Any] | None = None) -> None:
    perf = perf or {}
    rt.trace_reply_event(event, "completed", result=result, timings=perf,
        status=("failed" if result.get("generation_failed") or result.get("error") else
                "sent" if result.get("replied") else result.get("ignored") or "completed"))
    interaction_id = str(perf.get("interaction_id") or "")
    if result.get("replied"):
        rt.increment_runtime_counter("direct_replies_sent")
    if result.get("generation_failed"):
        rt.increment_runtime_counter("direct_generation_failures")
    if result.get("error") == "send_failed":
        rt.increment_runtime_counter("direct_send_errors")
    rt.emit_perf_stat(
        "direct_reply_result",
        interaction_id=interaction_id,
        group_id=group_id,
        user_hash=rt.runtime_user_hash(event.get("user_id")),
        trigger=trigger,
        ok=bool(result.get("ok")),
        replied=bool(result.get("replied")),
        generation_failed=bool(result.get("generation_failed")),
        send_failed=result.get("error") == "send_failed",
        failure_notice_sent=bool(result.get("failure_notice_sent")),
        ignored=result.get("ignored") or "",
        suppressed_duplicate=result.get("ignored") == "duplicate_outbound",
        output_len=output_len,
        queue_remaining=result.get("queue_remaining", rt.reply_queue_size(group_id)),
        direct_model_profile=rt.runtime_stats.normalize_label(perf.get("direct_model_profile") or "standard", default="standard", max_len=16),
        direct_model_override=bool(perf.get("direct_model_override")),
        coalesced_count=perf.get("coalesced_count", 1),
        coalesce_window_ms=perf.get("coalesce_window_ms", 0),
        queue_wait_ms=perf.get("queue_wait_ms", 0),
        prompt_build_ms=perf.get("prompt_build_ms", 0),
        search_ms=perf.get("search_ms", 0),
        generation_ms=perf.get("generation_ms", 0),
        e2e_ms=perf.get("e2e_ms", 0),
        duration_ms=rt.runtime_stats.duration_ms(duration_start),
    )

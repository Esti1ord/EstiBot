"""Read-only quote hydration; retrieved material stays on the current event."""
from __future__ import annotations

from .text_utils import clip_context_text

import asyncio
from typing import Any, Awaitable, Callable

from . import message_content, onebot


def scrub_quote(record: dict, recalled_id: str) -> None:
    matched = str(record.get('reply_to') or '') == recalled_id
    message = record.get('message')
    parts = message_content.segments(message)
    for segment in parts:
        if segment.get('type') != 'reply':
            continue
        data = segment.get('data')
        if isinstance(data, dict) and onebot.reply_segment_message_id(data) == recalled_id:
            segment['data'] = {'id': recalled_id}
            if isinstance(message, str):
                record['message'] = parts
            matched = True
    if matched:
        record.pop('raw_message', None)
        record.pop('quote_preview', None)
        record.pop('shared_message', None)


async def hydrate_quotes(
    event: dict[str, Any], *,
    cached: Callable[[int, str], dict[str, Any] | None],
    fetch: Callable[[str], Awaitable[dict[str, Any]]],
    timeout: float = 3.0,
) -> str:
    group = onebot.group_id_from_event(event, default=None)
    if group is None or event.get("message_type") == "private":
        return "skipped"
    segments = onebot.reply_segments(event)
    if not segments:
        return "skipped"
    if isinstance(event.get("message"), (str, dict)):
        event["message"] = message_content.segments(event["message"])
        segments = onebot.reply_segments(event)
    # OneBot normally supplies one quote. One deadline covers the entire lookup.
    try:
        async with asyncio.timeout(timeout):
            for segment in segments[:1]:
                data = segment.get("data")
                if not isinstance(data, dict):
                    continue
                mid = onebot.reply_segment_message_id(data)
                if not mid:
                    continue
                item = cached(group, mid)
                if item:
                    text = str(item.get("text") or "")
                    sender = str(item.get("user_id") or "")
                    name = str(item.get("name") or sender or "引用对象")
                    shared = message_content.normalize_snapshot(item.get("shared_message"), group)
                elif ((data.get("text") or data.get("message") or data.get("content"))
                      and str(data.get('qq') or data.get('user_id') or '').strip()):
                    continue
                else:
                    result = await fetch(mid)
                    if isinstance(result, dict) and 'scope_mismatch' in (result.get('status'), result.get('error')):
                        scrub_quote(event, mid)
                        return 'scope_mismatch'
                    if not isinstance(result, dict) or result.get("status") != "ok" or result.get("retcode") not in (0, "0"):
                        return "unavailable"
                    message = result.get("data")
                    if not isinstance(message, dict):
                        return "unavailable"
                    # An ID alone must not import a private or another group's message.
                    if (str(message.get("group_id") or "") != str(group)
                            or message.get("message_type") == "private"
                            or str(message.get("message_id") or "") != mid):
                        scrub_quote(event, mid)
                        return "scope_mismatch"
                    body = message.get('message') or data.get('text') or data.get('message') or data.get('content') or ''
                    text = onebot.message_to_text(body, bot_qq=str(event.get("self_id") or ""))
                    sender_data = message.get("sender") or {}
                    sender = str(message.get("user_id") or sender_data.get("user_id") or "")
                    name = onebot.sender_name(message)
                    shared = message_content.snapshot(message.get("message"), group)
                if not text:
                    return "unavailable"
                data["text"] = clip_context_text(f"{name}：{text}", 12000)
                data["name"] = name
                if shared:
                    data["shared_message"] = shared
                if sender:
                    data["qq"] = sender
                return "resolved"
    except TimeoutError:
        return "timeout"
    except Exception:
        return "unavailable"
    return "embedded"

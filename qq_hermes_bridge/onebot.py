"""OneBot v11 event/message parsing helpers.

This module is intentionally stateless. Bridge-specific configuration such as
allowed group IDs, target fallback group, bot QQ, and display-name resolution is
passed in by callers so these helpers can be reused by other OneBot adapters.
"""
from __future__ import annotations

import re
from typing import Any, Callable

from . import message_content


def message_to_text(
    message: Any,
    include_at: bool = True,
    *,
    display_name_by_qq_fn: Callable[[str], str] | None = None,
    bot_qq: str = "",
    include_rich: bool = True,
) -> str:
    """Convert OneBot string or message segment array to readable plain text."""
    display_name_by_qq_fn = display_name_by_qq_fn or (lambda qq: qq)
    if isinstance(message, dict) or (isinstance(message, str) and message_content.has_rich_content(message)):
        message = message_content.segments(message)
    if include_rich and message_content.has_rich_content(message):
        return message_content.render_inline(message, leaf_text=lambda s: message_to_text(
            [s], include_at=include_at, display_name_by_qq_fn=display_name_by_qq_fn,
            bot_qq=bot_qq, include_rich=False))[0]
    if isinstance(message, str):
        def repl_at(match: re.Match[str]) -> str:
            if not include_at:
                return ""
            qq = match.group(1)
            if bot_qq and qq == str(bot_qq):
                return "@我"
            return f"@{display_name_by_qq_fn(qq)}"
        return re.sub(r"\[CQ:at,qq=(\d+)\]", repl_at, message).strip()
    if isinstance(message, list):
        parts: list[str] = []
        for seg in message:
            if not isinstance(seg, dict):
                continue
            typ = seg.get("type")
            data = seg.get("data") or {}
            if not isinstance(data, dict):
                data = {}
            if typ == "text":
                parts.append(str(data.get("text", "")))
            elif typ == "at":
                if not include_at:
                    continue
                qq = str(data.get("qq") or "")
                if qq == "all":
                    parts.append("@全体成员")
                elif qq:
                    if bot_qq and qq == str(bot_qq):
                        parts.append("@我")
                    else:
                        name = str(data.get("name") or data.get("card") or data.get("nickname") or display_name_by_qq_fn(qq))
                        parts.append(f"@{name}")
            elif typ == "image":
                parts.append("[图片]")
            elif typ in {"face", "mface", "file", "onlinefile", "dice", "rps"}:
                parts.append(message_content.expression_text(seg) if include_rich else f"[{typ}]")
            elif typ == "reply":
                parts.append("[回复]")
            elif typ in message_content.RICH_TYPES and include_rich:
                parts.append(message_content.rich_segment_text(seg))
            else:
                parts.append(f"[{typ}]")
        return "".join(parts).strip()
    return str(message or "").strip()


def mentioned_account_ids(message: Any) -> tuple[str, ...]:
    """Platform mention targets only; handwritten @text is not an account ID."""
    # Share the segment parser with rendering: CQ mentions may carry display
    # fields or a different parameter order. Never walk nested shared records.
    ids = [str(seg["data"].get("qq") or "") for seg in message_content.segments(message)
           if seg.get("type") == "at" and isinstance(seg.get("data"), dict)]
    return tuple(dict.fromkeys(uid for uid in ids if uid == "all" or uid.isdecimal()))


def sender_name(event: dict[str, Any]) -> str:
    sender = event.get("sender") or {}
    return str(sender.get("card") or sender.get("nickname") or event.get("user_id") or "群成员")


def group_id_from_event(event: dict[str, Any], default: int | None) -> int | None:
    raw = event.get("group_id")
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except (TypeError, ValueError):
        return default


def is_allowed_group(event: dict[str, Any], *, allowed_group_ids: set[int]) -> bool:
    group_id = event.get("group_id")
    return event.get("message_type") == "group" and type(group_id) is int and 0 < group_id < 10**32


def reply_segments(event: dict[str, Any]) -> list[dict[str, Any]]:
    message = event.get("message")
    if isinstance(message, (str, dict)):
        message = message_content.segments(message)
    if not isinstance(message, list):
        return []
    return [seg for seg in message if isinstance(seg, dict) and seg.get("type") == "reply"]


def reply_segment_sender_qq(data: dict[str, Any]) -> str:
    for key in ("qq", "sender_id", "user_id", "sender", "from_uin"):
        val = data.get(key)
        if isinstance(val, dict):
            val = val.get("user_id") or val.get("qq") or val.get("uin")
        if val not in (None, ""):
            return str(val)
    return ""


def reply_segment_message_id(data: dict[str, Any]) -> str:
    for key in ("message_id", "id", "msg_id", "seq", "message_seq", "real_id"):
        val = data.get(key)
        if val not in (None, ""):
            return str(val)
    return ""


def is_at_me(event: dict[str, Any], *, bot_qq: str = "") -> bool:
    self_id = str(event.get("self_id") or bot_qq or "")
    return bool(self_id and self_id in mentioned_account_ids(event.get("message")))


def is_reply_to_me(event: dict[str, Any], *, bot_qq: str = "") -> bool:
    self_id = str(event.get("self_id") or bot_qq or "")
    if not self_id:
        return False
    for seg in reply_segments(event):
        qq = reply_segment_sender_qq(seg.get("data") or {})
        if qq == self_id:
            return True
    return False


def reaction_counts(event: object) -> tuple[tuple[str, int], ...]:
    """Parse NapCat group_msg_emoji_like reported totals, not vote increments.

    Unrecognized event versions/shapes stay unobserved. No fetching or guessing.
    Group/message binding belongs to the caller's local sent-message registry.
    """
    if (type(event) is not dict or event.get("post_type") != "notice"
            or event.get("notice_type") != "group_msg_emoji_like"):
        return ()
    likes = event.get("likes")
    if type(likes) is not list or not 1 <= len(likes) <= 32:
        return ()
    counts = []
    for item in likes:
        if type(item) is not dict:
            return ()
        emoji, count = item.get("emoji_id"), item.get("count")
        if type(emoji) not in (str, int) or type(count) is not int or not 0 <= count <= 1_000_000:
            return ()
        emoji = str(emoji)
        if not 1 <= len(emoji) <= 20 or not emoji.isascii() or not emoji.isdigit():
            return ()
        counts.append((emoji, count))
    return tuple(counts)

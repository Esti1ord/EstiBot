"""Outbound message helpers for the QQ bot bridge."""
from __future__ import annotations

import hashlib
import re
import time
from collections import deque
from typing import Any

import httpx

from .message_content import FACE_NAMES


LONG_REPLY_FORWARD_CHARS = 200
_FACE_IDS = {name: ident for ident, name in FACE_NAMES.items()}
_FACE_LABEL = re.compile(r"\[表情[：:]([^\[\]\n]+)\]")


def text_segments(text: str) -> list[dict]:
    """Render known QQ face labels; all other body content stays literal."""
    result = []
    start = 0
    for match in _FACE_LABEL.finditer(text):
        face_id = _FACE_IDS.get(match[1].strip())
        if face_id is None:
            continue
        if match.start() > start:
            result.append({"type": "text", "data": {"text": text[start:match.start()]}})
        result.append({"type": "face", "data": {"id": face_id}})
        start = match.end()
    if start < len(text) or not result:
        result.append({"type": "text", "data": {"text": text[start:]}})
    return result


def forward_long_reply(message: str | list[dict], *, text: str, self_id: str,
                       nickname: str = "Esti") -> str | list[dict]:
    """Present accepted long model text as one self-authored forward node."""
    if len(text) <= LONG_REPLY_FORWARD_CHARS or not self_id:
        return message
    if isinstance(message, list) and any(s.get("type") not in {"text", "reply", "at", "face"} for s in message):
        return message
    return [{"type": "node", "data": {
        "user_id": self_id, "nickname": nickname, "content": message}}]


def is_forward_reply(message: str | list[dict]) -> bool:
    return isinstance(message, list) and len(message) == 1 and message[0].get("type") == "node"


def group_send_request(group_id: int, message: str | list[dict]) -> tuple[str, dict]:
    if is_forward_reply(message):
        # NapCat otherwise copies the complete node text into the outer QQ card.
        return "send_group_forward_msg", {"group_id": group_id, "messages": message,
                                          "news": [{"text": "查看完整回复"}]}
    return "send_group_msg", {"group_id": group_id, "message": message}


def cq_escape_param(value: Any) -> str:
    """Escape a value for use inside a OneBot CQ-code parameter."""
    text = str(value or "")
    return text.replace("&", "&amp;").replace("[", "&#91;").replace("]", "&#93;").replace(",", "&#44;")


def cq_reply_segment(message_id: Any) -> str:
    if message_id in (None, ""):
        return ""
    return f"[CQ:reply,id={cq_escape_param(message_id)}]"


def reply_to_message(message: str, message_id: Any) -> str:
    prefix = cq_reply_segment(message_id)
    if not prefix:
        return message
    return f"{prefix}{message or ''}"


async def send_group_msg(
    group_id: int,
    message: str | list[dict],
    *,
    onebot_http_url: str,
    access_token: str = "",
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, Any]:
    headers = {}
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"
    action, payload = group_send_request(group_id, message)
    async with httpx.AsyncClient(timeout=30, trust_env=False, transport=transport) as client:
        r = await client.post(f"{onebot_http_url}/{action}", json=payload, headers=headers)
        try:
            data = r.json()
        except ValueError:
            data = None
        if not isinstance(data, dict):
            return {"status_code": r.status_code, "text": r.text}
        if r.status_code >= 400:
            data["status_code"] = r.status_code
        return data


def send_group_msg_succeeded(data: dict[str, Any]) -> bool:
    if not isinstance(data, dict):
        return False
    if "status_code" in data:
        code = data["status_code"]
        if type(code) is not int or not 200 <= code <= 299:
            return False
    if data.get("error"):
        return False
    status = str(data.get("status") or "").lower()
    if status and status != "ok":
        return False
    retcode = data.get("retcode")
    if retcode not in (None, 0, "0"):
        return False
    return data.get("ok") is True or status == "ok" or retcode in (0, "0") or isinstance(data.get("data"), dict)


def message_key_text(message: str | list[dict]) -> str:
    if type(message) is str:
        return message
    parts = []
    for segment in message:
        data = segment.get("data") or {}
        if segment.get("type") == "reply":
            parts.append(cq_reply_segment(data.get("id")))
        elif segment.get("type") == "at":
            parts.append("[CQ:at,qq=" + cq_escape_param(data.get("qq")) + "]")
        elif segment.get("type") == "face":
            parts.append("[CQ:face,id=" + cq_escape_param(data.get("id")) + "]")
        elif segment.get("type") in {"record", "image"}:
            value = str(data.get("file") or "")
            parts.append("[" + segment["type"] + ":" + hashlib.sha256(value.encode()).hexdigest() + "]")
        elif segment.get("type") == "text":
            text = str(data.get("text") or "")
            parts.append(text.replace("&", "&amp;").replace("[", "&#91;").replace("]", "&#93;"))
        elif segment.get("type") == "node":
            parts.append(message_key_text(data["content"]))
    return "".join(parts)


def message_length(message: str | list[dict]) -> int:
    return len(message_key_text(message))


def definitely_rejected(data: object) -> bool:
    """An explicit OneBot refusal is different from uncertain transport delivery."""
    if type(data) is not dict or data.get("error"):
        return False
    status_code = data.get("status_code")
    if type(status_code) is int and status_code >= 500:
        return False
    code = data.get("retcode")
    return data.get("status") == "failed" or (type(code) in {str, int} and code not in ("", 0, "0"))


def outbound_key(message: str | list[dict], *, scope: str = "") -> str:
    clean = re.sub(r"\s+", "", message_key_text(message))
    if scope:
        clean = scope + "\0" + clean
    return hashlib.sha1(clean.encode("utf-8")).hexdigest()


def prune_recent_outbound(bucket: deque[dict[str, Any]], *, now: float, window: float) -> None:
    cutoff = now - window
    while bucket and float(bucket[0].get("ts") or 0.0) < cutoff:
        bucket.popleft()


def is_recent_duplicate_outbound(
    group_id: int,
    message: str | list[dict],
    *,
    recent_by_group: dict[int, deque[dict[str, Any]]],
    now: float | None = None,
    window: float = 30.0,
    maxlen: int = 20,
    scope: str = "",
) -> bool:
    now = time.time() if now is None else now
    bucket = recent_by_group.setdefault(group_id, deque(maxlen=maxlen))
    prune_recent_outbound(bucket, now=now, window=window)
    key = outbound_key(message, scope=scope)
    return any(item.get("key") == key for item in bucket)


def remember_successful_outbound(
    group_id: int,
    message: str | list[dict],
    *,
    recent_by_group: dict[int, deque[dict[str, Any]]],
    now: float | None = None,
    window: float = 30.0,
    maxlen: int = 20,
    scope: str = "",
) -> None:
    now = time.time() if now is None else now
    bucket = recent_by_group.setdefault(group_id, deque(maxlen=maxlen))
    prune_recent_outbound(bucket, now=now, window=window)
    bucket.append({"key": outbound_key(message, scope=scope), "ts": now})

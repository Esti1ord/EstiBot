"""Selectable current, quoted and recent images from one group conversation."""
from __future__ import annotations

from dataclasses import dataclass, replace

from . import media, onebot


MAX_DIRECTORY_IMAGES = 32


def identity(ref: media.MediaRef) -> tuple:
    return (ref.type, ref.file_id, ref.url, ref.summary, ref.sub_type)


@dataclass(frozen=True, repr=False)
class Image:
    ref: media.MediaRef
    message_id: str
    user_id: str
    name: str
    relation: str
    needs_lookup: bool = False
    source_index: int = 0


def build(event: dict, explicit: list[media.MediaRef], recent: list[dict]) -> tuple[Image, ...]:
    group = onebot.group_id_from_event(event, default=None)
    if not group or event.get("message_type") == "private":
        return ()
    records = [item for item in recent[-100:] if type(item) is dict
               and str(item.get("group_id") or group) == str(group)
               and item.get("message_type") != "private"]
    # The existing context cache drops expiring URLs on restart. Keep these
    # messages selectable and recover their originals through NapCat on demand.
    records = [dict(item) for item in records]
    for item in records:
        mid = str(item.get("message_id") or item.get("id") or "")
        if (not item.get("media_refs") and mid and not item.get("role")
                and str(item.get("user_id") or "") != str(event.get("self_id") or "")):
            count = min(MAX_DIRECTORY_IMAGES, str(item.get("text") or "").count("[图片]"))
            item["media_refs"] = [media.MediaRef(i, "image", file_id=f"message:{mid}:{i}") for i in range(count)]
    own = {identity(ref) for ref in media.extract_media_refs(event.get("message"))}
    quoted = {onebot.reply_segment_message_id(seg.get("data") or {})
              for seg in onebot.reply_segments(event)}
    selected: list[Image] = []
    seen = set()

    def add(ref, item, relation):
        if type(ref) is not media.MediaRef or identity(ref) in seen or len(selected) >= MAX_DIRECTORY_IMAGES:
            return
        seen.add(identity(ref))
        selected.append(Image(replace(ref, index=len(selected)),
            str(item.get("message_id") or item.get("id") or ""),
            str(item.get("user_id") or ""),
            str(item.get("name") or onebot.sender_name(item) or "未取得显示名"), relation,
            ref.file_id.startswith("message:"), ref.index))

    for ref in explicit:
        if identity(ref) in own:
            add(ref, {**event, "name": onebot.sender_name(event)}, "current")
        else:
            owner = next((item for item in reversed(records) if any(
                type(candidate) is media.MediaRef and identity(candidate) == identity(ref)
                for candidate in item.get("media_refs", []))), {})
            if not owner:
                for segment in onebot.reply_segments(event):
                    data = segment.get("data") or {}
                    candidates = [r for key in ("message", "content", "text", "raw_message")
                                  for r in media.extract_media_refs(data.get(key))]
                    if any(identity(r) == identity(ref) for r in candidates):
                        owner = {"message_id": onebot.reply_segment_message_id(data),
                                 "user_id": onebot.reply_segment_sender_qq(data), "name": data.get("name") or ""}
                        break
            add(ref, owner, "quoted")
    # Retain the newest available records, presenting them in chronological order.
    remaining = []
    if len(selected) >= MAX_DIRECTORY_IMAGES:
        return tuple(selected)
    for item in reversed(records):
        for ref in reversed(item.get("media_refs") or []):
            if type(ref) is media.MediaRef and identity(ref) not in seen:
                seen.add(identity(ref))
                remaining.append((ref, item))
                if len(selected) + len(remaining) >= MAX_DIRECTORY_IMAGES:
                    break
        if len(selected) + len(remaining) >= MAX_DIRECTORY_IMAGES:
            break
    for ref, item in reversed(remaining):
        seen.discard(identity(ref))
        mid = str(item.get("message_id") or item.get("id") or "")
        add(ref, item, "quoted" if mid in quoted else "recent")
    return tuple(selected)


def restore(image: Image, response: dict, group_id: int) -> media.MediaRef | None:
    if type(response) is not dict or response.get("status") != "ok" or response.get("retcode") not in (0, "0"):
        return None
    data = response.get("data") or {}
    if (type(data) is not dict or str(data.get("group_id") or "") != str(group_id)
            or str(data.get("message_id") or "") != image.message_id
            or data.get("message_type") == "private"):
        return None
    sender = data.get("sender") or {}
    uid = str(data.get("user_id") or sender.get("user_id") or "")
    if image.user_id and uid != image.user_id:
        return None
    refs = media.extract_media_refs(data.get("message"))
    return replace(refs[image.source_index], index=image.ref.index) if image.source_index < len(refs) else None

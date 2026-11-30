"""Private, append-only daily group-chat archive."""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import stat
import threading
import time
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from typing import Callable, Literal

from . import message_content


MAX_GROUP_ID = 10**32
MAX_IDENTIFIER_CHARS = 64
MAX_NAME_CHARS = 128
MAX_SEGMENTS = 32
MAX_SEGMENT_TYPE_CHARS = 24
MAX_CONFIG_TEXT_CHARS = 12_000
MAX_APPEND_BYTES = 40_000
MAX_READ_SCAN_BYTES = 64 * 1024 * 1024
MAX_READ_FILES = 4096
MAX_SHARED_BYTES = 1_300_000
MAX_DETAIL_CHARS = 1_000_000
MAX_DETAIL_BYTES = 8_000_000
_PATH_TYPE = type(Path())
_GROUP_LOCKS = {}
_GROUP_LOCKS_GUARD = threading.Lock()
_SEGMENT_TYPE_RE = re.compile(r"^[A-Za-z0-9_:-]{1,24}$")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_CQ_RE = re.compile(r"\[CQ:([A-Za-z0-9_:-]{1,24})(?:,[^\]]*)?\]")
_PLACEHOLDERS = {
    "at": "[提及]",
    "image": "[图片]",
    "face": "[表情]",
    "reply": "[回复]",
    "video": "[视频]",
    "file": "[文件]",
    "record": "[语音]",
}
ArchiveStatus = Literal["stored", "disabled", "skipped", "invalid", "error"]


@dataclass(frozen=True)
class ArchiveConfig:
    enabled: bool = False
    formats: tuple[str, ...] = ()
    root: Path | None = None
    max_text_chars: int = MAX_CONFIG_TEXT_CHARS


@dataclass(frozen=True)
class ArchiveRecord:
    ts: str
    month: str
    day: str
    direction: Literal["inbound", "outbound"]
    group_id: int
    user_id: int | None
    message_id: str
    name: str
    text: str
    segment_types: tuple[str, ...]


@dataclass(frozen=True, repr=False)
class ArchiveReadEntry:
    record: ArchiveRecord
    checkpoint: str


@dataclass(frozen=True)
class ArchiveReadBatch:
    status: str
    entries: tuple[ArchiveReadEntry, ...] = field(default=(), repr=False)
    checkpoint: str = ""
    complete: bool = False
    bytes_read: int = 0
    files_visited: int = 0


@dataclass(frozen=True)
class AppendState:
    existed: bool
    size: int
    device: int
    inode: int


def group_archive_lock(directory: Path):
    with _GROUP_LOCKS_GUARD:
        return _GROUP_LOCKS.setdefault(directory.absolute(), threading.Lock())


def config_from_values(enabled: object, archive_format: object, root: object, max_text_chars: object) -> ArchiveConfig:
    if type(enabled) is not str or enabled.strip().casefold() not in {"1", "true", "yes"}:
        return ArchiveConfig()
    if type(archive_format) is not str:
        return ArchiveConfig()
    value = archive_format.strip().casefold()
    formats = {"jsonl": ("jsonl",), "txt": ("txt",), "both": ("jsonl", "txt")}.get(value)
    if formats is None or type(root) is not str or not root.strip():
        return ArchiveConfig()
    if type(max_text_chars) is not str:
        return ArchiveConfig()
    raw_limit = max_text_chars.strip()
    if not raw_limit.isdigit() or len(raw_limit) > 6:
        return ArchiveConfig()
    try:
        path = Path(root.strip()).expanduser()
        limit = int(raw_limit)
    except (KeyError, OSError, RuntimeError, ValueError, OverflowError):
        return ArchiveConfig()
    if not path.is_absolute():
        return ArchiveConfig()
    if not 1 <= limit <= MAX_CONFIG_TEXT_CHARS:
        return ArchiveConfig()
    return ArchiveConfig(True, formats, path, limit)


def _bounded_text(value: object, limit: int, *, one_line: bool = False) -> str:
    if type(value) is not str:
        return ""
    text = value.replace("\r\n", "\n").replace("\r", "\n")
    text = _CONTROL_RE.sub(" ", text)
    if one_line:
        text = re.sub(r"\s+", " ", text).strip()
    else:
        text = text.strip()
    return text[:limit]


def _safe_numeric_id(value: object) -> int | None:
    if type(value) is int and 0 < value < MAX_GROUP_ID:
        return value
    if type(value) is str and value.isdigit() and len(value) <= 32:
        parsed = int(value)
        return parsed if 0 < parsed < MAX_GROUP_ID else None
    return None


def _safe_message_id(value: object) -> str:
    if type(value) is int and -MAX_GROUP_ID < value < MAX_GROUP_ID:
        return str(value)
    if type(value) is str:
        return _bounded_text(value, MAX_IDENTIFIER_CHARS, one_line=True)
    return ""


def _placeholder(segment_type: str) -> str:
    return _PLACEHOLDERS.get(segment_type, f"[{segment_type}]")


def _normalize_string_message(message: str, max_chars: int) -> tuple[str, tuple[str, ...]]:
    types: list[str] = []

    def replace(match: re.Match[str]) -> str:
        segment_type = match.group(1)
        if len(types) < MAX_SEGMENTS:
            types.append(segment_type)
        return _placeholder(segment_type)

    text = _CQ_RE.sub(replace, message)
    if text and (not types or _CQ_RE.sub("", message).strip()):
        types.insert(0, "text")
    return _bounded_text(text, max_chars), tuple(types[:MAX_SEGMENTS])


def normalize_message(message: object, max_chars: int) -> tuple[str, tuple[str, ...]]:
    if type(max_chars) is not int or not 1 <= max_chars <= MAX_CONFIG_TEXT_CHARS:
        return "", ()
    if type(message) not in {str, list, dict}:
        return "", ()
    safe_message = [s for s in message if type(s) is dict] if type(message) is list else message
    if message_content.has_rich_content(safe_message):
        parts = message_content.segments(safe_message)
        text, _ = message_content.render_inline(parts, max_chars=max_chars)
        return _bounded_text(text, max_chars), tuple(str(s.get("type")) for s in parts[:MAX_SEGMENTS])
    if type(message) is str:
        return _normalize_string_message(message, max_chars)
    if type(message) is not list:
        return "", ()
    parts: list[str] = []
    types: list[str] = []
    for segment in message[:MAX_SEGMENTS]:
        if type(segment) is not dict:
            continue
        segment_type = segment.get("type")
        if type(segment_type) is not str or not _SEGMENT_TYPE_RE.fullmatch(segment_type):
            continue
        if len(types) < MAX_SEGMENTS:
            types.append(segment_type)
        data = segment.get("data")
        if segment_type == "text" and type(data) is dict:
            value = data.get("text")
            if type(value) is str:
                clean, embedded_types = _normalize_string_message(value, max_chars)
                parts.append(clean)
                for embedded in embedded_types:
                    if embedded != "text" and len(types) < MAX_SEGMENTS:
                        types.append(embedded)
        else:
            parts.append(_placeholder(segment_type))
    return _bounded_text("".join(parts), max_chars), tuple(types[:MAX_SEGMENTS])


def _timestamp(value: object, now_fn: Callable[[], datetime]) -> tuple[str, str, str] | None:
    try:
        if type(value) in {int, float} and math.isfinite(value) and 0 <= float(value) <= 4_102_444_800:
            dt = datetime.fromtimestamp(float(value)).astimezone()
        else:
            dt = now_fn()
        if type(dt) is not datetime:
            return None
        dt = dt.astimezone()
        return dt.isoformat(timespec="seconds"), dt.strftime("%Y-%m"), dt.strftime("%Y-%m-%d")
    except Exception:
        return None


def _sender_name(event: dict) -> str:
    sender = event.get("sender")
    if type(sender) is dict:
        for key in ("card", "nickname"):
            value = _bounded_text(sender.get(key), MAX_NAME_CHARS, one_line=True)
            if value:
                return value
    return "群成员"


def inbound_record(event: object, *, bot_id: object = None, max_text_chars: int, now_fn: Callable[[], datetime]) -> ArchiveRecord | None:
    if type(event) is not dict:
        return None
    group_id = _safe_numeric_id(event.get("group_id"))
    user_id = _safe_numeric_id(event.get("user_id"))
    event_self_id = _safe_numeric_id(event.get("self_id"))
    configured_bot_id = _safe_numeric_id(bot_id)
    bot_ids = {value for value in (event_self_id, configured_bot_id) if value is not None}
    if group_id is None or user_id in bot_ids:
        return None
    timestamp = _timestamp(event.get("time"), now_fn)
    if timestamp is None:
        return None
    text, segment_types = normalize_message(event.get("message"), max_text_chars)
    if not text:
        text = "[非文本消息]"
    ts, month, day = timestamp
    message_id = ""
    for key in ("message_id", "id", "message_seq", "real_id"):
        message_id = _safe_message_id(event.get(key))
        if message_id:
            break
    return ArchiveRecord(ts, month, day, "inbound", group_id, user_id, message_id, _sender_name(event), text, segment_types)


def outbound_message_id(response: object) -> str:
    if type(response) is not dict:
        return ""
    for container in (response, response.get("data")):
        if type(container) is not dict:
            continue
        for key in ("message_id", "id", "message_seq", "real_id"):
            value = _safe_message_id(container.get(key))
            if value:
                return value
    return ""


def outbound_record(group_id: object, user_id: object, message: object, response: object, *, max_text_chars: int, now_fn: Callable[[], datetime]) -> ArchiveRecord | None:
    safe_group = _safe_numeric_id(group_id)
    if safe_group is None:
        return None
    timestamp = _timestamp(None, now_fn)
    if timestamp is None:
        return None
    text, segment_types = normalize_message(message, max_text_chars)
    if not text:
        return None
    ts, month, day = timestamp
    return ArchiveRecord(ts, month, day, "outbound", safe_group, _safe_numeric_id(user_id), outbound_message_id(response), "Esti", text, segment_types)


def _valid_record(record: object) -> bool:
    if not (
        type(record) is ArchiveRecord
        and type(record.ts) is str
        and len(record.ts) <= 40
        and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}", record.ts)
        and type(record.month) is str
        and re.fullmatch(r"\d{4}-\d{2}", record.month)
        and type(record.day) is str
        and re.fullmatch(r"\d{4}-\d{2}-\d{2}", record.day)
        and record.direction in {"inbound", "outbound"}
        and _safe_numeric_id(record.group_id) == record.group_id
        and (record.user_id is None or _safe_numeric_id(record.user_id) == record.user_id)
        and type(record.message_id) is str
        and len(record.message_id) <= MAX_IDENTIFIER_CHARS
        and type(record.name) is str
        and 0 < len(record.name) <= MAX_NAME_CHARS
        and type(record.text) is str
        and 0 < len(record.text) <= MAX_CONFIG_TEXT_CHARS
        and type(record.segment_types) is tuple
        and len(record.segment_types) <= MAX_SEGMENTS
        and all(type(value) is str and _SEGMENT_TYPE_RE.fullmatch(value) for value in record.segment_types)
    ):
        return False
    try:
        parsed = datetime.fromisoformat(record.ts)
        if parsed.tzinfo is None:
            return False
        local = parsed.astimezone()
        return record.month == local.strftime("%Y-%m") and record.day == local.strftime("%Y-%m-%d")
    except (TypeError, ValueError, OverflowError):
        return False


def render_jsonl(record: ArchiveRecord) -> bytes:
    if not _valid_record(record):
        raise ValueError("invalid archive record")
    value = {
        "ts": record.ts,
        "direction": record.direction,
        "group_id": record.group_id,
        "user_id": record.user_id,
        "message_id": record.message_id,
        "name": record.name,
        "text": record.text,
        "segment_types": list(record.segment_types),
    }
    raw = (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
    if len(raw) > MAX_APPEND_BYTES:
        raise ValueError("archive record too large")
    return raw


def source_fingerprint(value: dict) -> str:
    """Bind an enrichment to the unchanged original archive row."""
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def message_details(record: ArchiveRecord, message: object) -> dict:
    """Versioned supplement: original row/digest stays byte compatible.

    Persist received visible bodies and identity/relationship metadata, never
    raw RPC wrappers or binary payloads. Rendering bounds are storage fuses,
    unrelated to how much of a body the model reads on any one page.
    """
    mentions, replies, nodes, types = [], [], [], []
    segments = []
    for part in message_content.segments(message):
        data = part.get("data")
        if part.get("type") == "text" and type(data) is dict and type(data.get("text")) is str:
            segments.extend(message_content.segments(data["text"]))
        else:
            segments.append(part)
    plain_parts = []
    parts_complete = True
    for segment in segments:
        typ = segment.get("type")
        if type(typ) is not str:
            continue
        if typ not in types:
            types.append(typ)
        data = segment.get("data")
        data = data if type(data) is dict else {}
        if typ == "at":
            uid = _safe_numeric_id(data.get("qq"))
            if uid is not None and str(uid) not in mentions:
                mentions.append(str(uid))
        elif typ == "reply":
            mid = _safe_message_id(data.get("id"))
            if mid:
                replies.append(mid)
        if typ == "text" and type(data.get("text")) is str:
            plain_parts.append(_CONTROL_RE.sub(" ", _CQ_RE.sub(lambda m: _placeholder(m[1]), data["text"])))
        elif typ in {"at", "reply", "image", "record", "video"}:
            plain_parts.append(_placeholder(typ))
        else:
            part, full = message_content.render_inline([segment], max_chars=message_content.MAX_RENDER_CHARS)
            parts_complete = parts_complete and full
            plain_parts.append(part)
    text = "".join(plain_parts).strip() or record.text
    complete = parts_complete and len(text) <= MAX_DETAIL_CHARS
    text = text[:MAX_DETAIL_CHARS]

    def walk(body, depth=0):
        nonlocal complete
        if depth > message_content.MAX_FORWARD_DEPTH:
            complete = False
            return
        for segment in message_content.segments(body):
            if segment.get("type") == "node":
                if len(nodes) >= message_content.MAX_RENDER_NODES:
                    complete = False
                    return
                value = segment.get("data")
                value = value if type(value) is dict else {}
                sender = value.get("sender")
                sender = sender if type(sender) is dict else {}
                name, stamp, content = message_content.node_info(segment)
                # A nested record belongs to its own author, not to the author
                # who embedded/shared it. Full chronological text is separate.
                own_parts = [p if p.get("type") != "node" and not message_content.forward_id(p)
                             else {"type":"text","data":{"text":"[嵌套转发；作者另见节点]"}}
                             for p in message_content.segments(content)]
                rendered, full = message_content.render_inline(own_parts, max_chars=message_content.MAX_RENDER_CHARS)
                uid = _safe_numeric_id(sender.get("user_id") or sender.get("uin") or value.get("user_id") or value.get("uin"))
                nodes.append({"name": name, "user_id": str(uid) if uid else "", "ts": stamp,
                              "text": rendered, "complete": full, "depth": depth})
                complete = complete and full
                walk(content, depth+1)
            elif segment.get("type") == "forward":
                content = message_content.inline_forward(segment)
                if content is not None:
                    # Some NapCat inline nodes do not have a type wrapper.
                    walk([n if n.get("type") == "node" else {"type": "node", "data": n}
                          for n in content if type(n) is dict], depth+1)
                else:
                    complete = False
    walk(message)
    return {"version": 1, "parent": source_fingerprint(json.loads(render_jsonl(record))),
            "message_id": record.message_id, "text": text if text != record.text else "", "complete": complete,
            "mentions": mentions, "reply_to": replies[0] if replies else "",
            "segment_types": types, "nodes": nodes}


def _private_rows(path: Path, *, budget: list[int], line_bytes: int = MAX_SHARED_BYTES):
    for parent in (path.parent, path.parent.parent):
        _validate_parent(parent)
    before = _safe_file(path)
    if before is None:
        return
    if before.st_size > budget[0]:
        raise OSError("shared archive scan capacity")
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(descriptor, "rb") as handle:
        opened = os.fstat(handle.fileno())
        if not _same_identity(opened, before.st_dev, before.st_ino):
            raise OSError("shared archive changed")
        while raw := handle.readline(line_bytes + 1):
            budget[0] -= len(raw)
            if len(raw) > line_bytes or budget[0] < 0 or not raw.endswith(b"\n"):
                raise OSError("shared archive scan capacity")
            value = json.loads(raw, object_pairs_hook=_archive_object)
            if type(value) is not dict:
                raise ValueError("invalid shared row")
            yield value


class _DuplicateArchiveKey(ValueError):
    pass


def _archive_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if type(key) is not str or key in result:
            raise _DuplicateArchiveKey("duplicate archive key")
        result[key] = value
    return result


def parse_jsonl_record(raw: object) -> ArchiveRecord | None:
    """Parse one exact archive JSONL row without invoking coercion hooks."""

    if type(raw) is not bytes or not 1 <= len(raw) <= MAX_APPEND_BYTES:
        return None
    try:
        value = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_archive_object,
        )
    except (UnicodeDecodeError, ValueError, _DuplicateArchiveKey):
        return None
    if type(value) is not dict or set(value) != {
        "ts",
        "direction",
        "group_id",
        "user_id",
        "message_id",
        "name",
        "text",
        "segment_types",
    }:
        return None
    if type(value.get("segment_types")) is not list:
        return None
    try:
        parsed = datetime.fromisoformat(value["ts"])
        if parsed.tzinfo is None:
            return None
        local = parsed.astimezone()
        record = ArchiveRecord(
            ts=value["ts"],
            month=local.strftime("%Y-%m"),
            day=local.strftime("%Y-%m-%d"),
            direction=value["direction"],
            group_id=value["group_id"],
            user_id=value["user_id"],
            message_id=value["message_id"],
            name=value["name"],
            text=value["text"],
            segment_types=tuple(value["segment_types"]),
        )
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    return record if _valid_record(record) else None


_READ_CHECKPOINT_VERSION = "archive-jsonl-v1"
_READ_DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_READ_MONTH_RE = re.compile(r"^\d{4}-\d{2}$")


def _encode_read_checkpoint(
    day: str,
    offset: int,
    device: int,
    inode: int,
    tail_digest: str,
) -> str:
    return (
        f"{_READ_CHECKPOINT_VERSION}|{day}|{offset}|{device}|{inode}|"
        f"{tail_digest}"
    )


def _decode_read_checkpoint(
    value: object,
) -> tuple[str, int, int, int, str] | None:
    if type(value) is not str or len(value) > 160:
        return None
    parts = value.split("|")
    if (
        len(parts) != 6
        or parts[0] != _READ_CHECKPOINT_VERSION
        or _READ_DAY_RE.fullmatch(parts[1]) is None
        or any(not item.isascii() or not item.isdigit() for item in parts[2:5])
        or re.fullmatch(r"[0-9a-f]{16}", parts[5]) is None
    ):
        return None
    offset, device, inode = (int(item) for item in parts[2:5])
    if offset < 0 or device < 0 or inode <= 0:
        return None
    return parts[1], offset, device, inode, parts[5]


def _safe_read_directory(path: Path) -> bool:
    try:
        metadata = path.lstat()
    except OSError:
        return False
    return bool(
        not path.is_symlink()
        and stat.S_ISDIR(metadata.st_mode)
        and metadata.st_uid == os.geteuid()
        and not metadata.st_mode & 0o022
    )


def _group_jsonl_files(
    config: ArchiveConfig,
    group_id: int,
) -> tuple[str, tuple[Path, ...]]:
    root = config.root
    if (
        not config.enabled
        or "jsonl" not in config.formats
        or type(root) is not _PATH_TYPE
        or not root.is_absolute()
    ):
        return "unavailable", ()
    group_directory = root / str(group_id)
    try:
        root.lstat()
    except FileNotFoundError:
        return "empty", ()
    except OSError:
        return "unsafe", ()
    if not _safe_read_directory(root):
        return "unsafe", ()
    try:
        group_directory.lstat()
    except FileNotFoundError:
        return "empty", ()
    except OSError:
        return "unsafe", ()
    if not _safe_read_directory(group_directory):
        return "unsafe", ()
    files: list[Path] = []
    try:
        for month_directory in sorted(
            group_directory.iterdir(),
            key=lambda item: item.name,
        ):
            if _READ_MONTH_RE.fullmatch(month_directory.name) is None:
                continue
            if not _safe_read_directory(month_directory):
                return "unsafe", ()
            for candidate in sorted(
                month_directory.iterdir(),
                key=lambda item: item.name,
            ):
                # The completed monthly-to-daily migration retains this exact
                # recovery copy. Read only the canonical daily files, not both.
                if candidate.name == "messages.pre-daily.jsonl":
                    continue
                if not candidate.name.endswith(".jsonl"):
                    continue
                day = candidate.name[:-6]
                if (
                    _READ_DAY_RE.fullmatch(day) is None
                    or day[:7] != month_directory.name
                ):
                    return "unsafe", ()
                files.append(candidate)
                if len(files) > MAX_READ_FILES:
                    return "capacity", ()
    except OSError:
        return "unsafe", ()
    return "ok", tuple(files)


def read_group_jsonl_batch(
    config: ArchiveConfig,
    group_id: object,
    checkpoint: object = "",
    *,
    max_records: int = 128,
    max_bytes: int = 1024 * 1024,
    max_files: int = 8,
) -> ArchiveReadBatch:
    """Read a bounded batch of complete, strictly validated private archive rows."""

    if (
        type(config) is not ArchiveConfig
        or type(group_id) is not int
        or not 0 < group_id < MAX_GROUP_ID
        or type(max_records) is not int
        or not 1 <= max_records <= 1024
        or type(max_bytes) is not int
        or not MAX_APPEND_BYTES <= max_bytes <= MAX_READ_SCAN_BYTES
        or type(max_files) is not int
        or not 1 <= max_files <= 64
    ):
        return ArchiveReadBatch("invalid")
    inventory_status, files = _group_jsonl_files(config, group_id)
    if inventory_status != "ok":
        return ArchiveReadBatch(
            inventory_status,
            complete=inventory_status == "empty",
        )
    if not files:
        return ArchiveReadBatch("empty", complete=True)

    decoded = _decode_read_checkpoint(checkpoint)
    start_index = 0
    start_offset = 0
    start_tail_digest = "0" * 16
    if decoded is not None:
        day, offset, device, inode, tail_digest = decoded
        for index, candidate in enumerate(files):
            if candidate.name == f"{day}.jsonl":
                start_index = index
                try:
                    metadata = candidate.lstat()
                except OSError:
                    return ArchiveReadBatch("unsafe")
                if (
                    not candidate.is_symlink()
                    and stat.S_ISREG(metadata.st_mode)
                    and metadata.st_nlink == 1
                    and metadata.st_uid == os.geteuid()
                    and not metadata.st_mode & 0o022
                    and metadata.st_dev == device
                    and metadata.st_ino == inode
                    and metadata.st_size >= offset
                ):
                    start_offset = offset
                    start_tail_digest = tail_digest
                break

    entries: list[ArchiveReadEntry] = []
    bytes_read = 0
    files_visited = 0
    last_checkpoint = checkpoint if decoded is not None else ""
    for index in range(start_index, len(files)):
        if files_visited >= max_files:
            return ArchiveReadBatch(
                "ok",
                tuple(entries),
                last_checkpoint,
                False,
                bytes_read,
                files_visited,
            )
        path = files[index]
        offset = start_offset if index == start_index else 0
        tail_digest = start_tail_digest if index == start_index else "0" * 16
        try:
            before = path.lstat()
            if (
                path.is_symlink()
                or not stat.S_ISREG(before.st_mode)
                or before.st_nlink != 1
                or before.st_uid != os.geteuid()
                or before.st_mode & 0o022
                or before.st_size > MAX_READ_SCAN_BYTES
            ):
                return ArchiveReadBatch("unsafe")
            descriptor = os.open(
                path,
                os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
            )
            with os.fdopen(descriptor, "rb") as handle:
                opened = os.fstat(handle.fileno())
                if (
                    not stat.S_ISREG(opened.st_mode)
                    or opened.st_dev != before.st_dev
                    or opened.st_ino != before.st_ino
                    or opened.st_nlink != 1
                    or opened.st_uid != os.geteuid()
                    or opened.st_mode & 0o022
                ):
                    return ArchiveReadBatch("unsafe")
                if offset:
                    tail_start = max(0, offset - MAX_APPEND_BYTES)
                    handle.seek(tail_start)
                    tail = handle.read(offset - tail_start)
                    lines = tail.splitlines(keepends=True)
                    if (
                        not tail.endswith(b"\n")
                        or not lines
                        or hashlib.sha256(lines[-1]).hexdigest()[:16]
                        != tail_digest
                    ):
                        offset = 0
                        tail_digest = "0" * 16
                handle.seek(offset)
                files_visited += 1
                while True:
                    line_start = handle.tell()
                    raw = handle.readline(MAX_APPEND_BYTES + 1)
                    if not raw:
                        break
                    if len(raw) > MAX_APPEND_BYTES:
                        return ArchiveReadBatch("capacity")
                    if bytes_read + len(raw) > max_bytes and entries:
                        return ArchiveReadBatch(
                            "ok",
                            tuple(entries),
                            last_checkpoint,
                            False,
                            bytes_read,
                            files_visited,
                        )
                    if not raw.endswith(b"\n"):
                        return ArchiveReadBatch(
                            "partial",
                            tuple(entries),
                            last_checkpoint,
                            False,
                            bytes_read,
                            files_visited,
                        )
                    record = parse_jsonl_record(raw)
                    if record is None or record.group_id != group_id:
                        return ArchiveReadBatch("malformed")
                    bytes_read += len(raw)
                    next_offset = line_start + len(raw)
                    last_checkpoint = _encode_read_checkpoint(
                        record.day,
                        next_offset,
                        opened.st_dev,
                        opened.st_ino,
                        hashlib.sha256(raw).hexdigest()[:16],
                    )
                    tail_digest = hashlib.sha256(raw).hexdigest()[:16]
                    entries.append(ArchiveReadEntry(record, last_checkpoint))
                    if len(entries) >= max_records:
                        return ArchiveReadBatch(
                            "ok",
                            tuple(entries),
                            last_checkpoint,
                            False,
                            bytes_read,
                            files_visited,
                        )
                after = path.lstat()
                if (
                    path.is_symlink()
                    or after.st_dev != opened.st_dev
                    or after.st_ino != opened.st_ino
                    or after.st_nlink != 1
                    or after.st_uid != os.geteuid()
                    or after.st_mode & 0o022
                    or after.st_size < handle.tell()
                ):
                    return ArchiveReadBatch("unsafe")
                last_checkpoint = _encode_read_checkpoint(
                    path.name[:-6],
                    handle.tell(),
                    opened.st_dev,
                    opened.st_ino,
                    tail_digest,
                )
        except OSError:
            return ArchiveReadBatch("unsafe")
    return ArchiveReadBatch(
        "ok" if entries else "empty",
        tuple(entries),
        last_checkpoint,
        True,
        bytes_read,
        files_visited,
    )


def _txt_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\n", "\\n").replace("\t", "\\t").replace("|", "\\|")


def render_txt(record: ArchiveRecord) -> bytes:
    if not _valid_record(record):
        raise ValueError("invalid archive record")
    stamp = record.ts[:19].replace("T", " ")
    direction = "收到" if record.direction == "inbound" else "发出"
    user = "" if record.user_id is None else str(record.user_id)
    line = f"[{stamp}] [{direction}] [群:{record.group_id}] {_txt_escape(record.name)}({user}): {_txt_escape(record.text)}\n"
    raw = line.encode("utf-8")
    if len(raw) > MAX_APPEND_BYTES:
        raise ValueError("archive record too large")
    return raw


def _validate_parent(path: Path) -> None:
    metadata = path.lstat()
    if path.is_symlink() or not stat.S_ISDIR(metadata.st_mode):
        raise OSError("unsafe archive parent")
    if metadata.st_uid not in {0, os.geteuid()} or (metadata.st_mode & 0o022 and not (metadata.st_uid == 0 and metadata.st_mode & stat.S_ISVTX)):
        raise OSError("unsafe archive parent")


def _ensure_private_dir(path: Path, parent: Path) -> None:
    _validate_parent(parent)
    if not path.exists() and not path.is_symlink():
        os.mkdir(path, 0o700)
    metadata = path.lstat()
    if path.is_symlink() or not stat.S_ISDIR(metadata.st_mode) or metadata.st_uid != os.geteuid() or metadata.st_mode & 0o022:
        raise OSError("unsafe archive directory")
    os.chmod(path, 0o700)


def _safe_file(path: Path) -> os.stat_result | None:
    if not path.exists() and not path.is_symlink():
        return None
    metadata = path.lstat()
    if path.is_symlink() or not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1 or metadata.st_uid != os.geteuid() or metadata.st_mode & 0o022:
        raise OSError("unsafe archive file")
    return metadata


def _same_identity(metadata: os.stat_result, device: int, inode: int) -> bool:
    return bool(
        stat.S_ISREG(metadata.st_mode)
        and metadata.st_nlink == 1
        and metadata.st_uid == os.geteuid()
        and not metadata.st_mode & 0o022
        and metadata.st_dev == device
        and metadata.st_ino == inode
    )


def _path_identity_matches(path: Path, state: AppendState) -> bool:
    try:
        metadata = path.lstat()
        return not path.is_symlink() and _same_identity(metadata, state.device, state.inode)
    except OSError:
        return False


def _append_one(path: Path, raw: bytes) -> AppendState:
    before = _safe_file(path)
    existed = before is not None
    original_size = before.st_size if before is not None else 0
    flags = os.O_WRONLY | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0)
    flags |= 0 if existed else os.O_CREAT | os.O_EXCL
    descriptor = os.open(path, flags, 0o600)
    state: AppendState | None = None
    validated = False
    failed = False
    try:
        metadata = os.fstat(descriptor)
        if not _same_identity(metadata, metadata.st_dev, metadata.st_ino):
            raise OSError("unsafe archive file")
        if before is not None and (metadata.st_dev != before.st_dev or metadata.st_ino != before.st_ino):
            raise OSError("archive file changed")
        state = AppendState(existed, original_size, metadata.st_dev, metadata.st_ino)
        validated = True
        os.fchmod(descriptor, 0o600)
        view = memoryview(raw)
        while view:
            written = os.write(descriptor, view)
            if written <= 0:
                raise OSError("short archive append")
            view = view[written:]
        os.fsync(descriptor)
        return state
    except Exception:
        failed = True
        if validated:
            try:
                os.ftruncate(descriptor, original_size)
                os.fsync(descriptor)
            except Exception:
                pass
        raise
    finally:
        os.close(descriptor)
        if failed and state is not None and not existed and _path_identity_matches(path, state):
            try:
                path.unlink(missing_ok=True)
            except Exception:
                pass


def _rollback(path: Path, state: AppendState) -> None:
    try:
        if not _path_identity_matches(path, state):
            return
        if not state.existed:
            path.unlink(missing_ok=True)
            return
        descriptor = os.open(path, os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0))
        try:
            metadata = os.fstat(descriptor)
            if not _same_identity(metadata, state.device, state.inode):
                return
            os.ftruncate(descriptor, state.size)
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    except Exception:
        pass


class ChatArchive:
    def __init__(self, config: ArchiveConfig, *, now_fn: Callable[[], datetime] | None = None) -> None:
        valid = bool(
            type(config) is ArchiveConfig
            and type(config.enabled) is bool
            and type(config.formats) is tuple
            and all(type(value) is str for value in config.formats)
            and config.formats in {("jsonl",), ("txt",), ("jsonl", "txt")}
            and type(config.root) is _PATH_TYPE
            and config.root.is_absolute()
            and type(config.max_text_chars) is int
            and 1 <= config.max_text_chars <= MAX_CONFIG_TEXT_CHARS
        )
        self.config = config if valid else ArchiveConfig()
        self._now = now_fn or (lambda: datetime.now().astimezone())
        self._lock = threading.Lock()
        self._shared_written: dict[tuple[int, str], str] = {}
        self._message_inventory: dict[Path, tuple[tuple, set[tuple[str, str]]]] = {}
        self.detail_errors = 0

    def archive_inbound(self, event: object, *, bot_id: object = None) -> ArchiveStatus:
        if not self.config.enabled:
            return "disabled"
        record = inbound_record(event, bot_id=bot_id, max_text_chars=self.config.max_text_chars, now_fn=self._now)
        if record is None:
            return "skipped"
        status = self._store(record)
        if status == "stored":
            self.store_details(record, event.get("message"))
        if status == "stored" and message_content.has_rich_content(event.get("message")):
            text, complete = message_content.render_inline(event["message"], max_chars=message_content.MAX_RENDER_CHARS)
            self.store_shared(record, text, complete)
        return status

    def archive_history(self, event: object, *, bot_id: object) -> ArchiveStatus:
        """Persist authenticated history without replaying message handlers.

        History must carry its original timestamp and stable message ID. Own
        messages are actual historical outbound messages, not new send attempts.
        """
        if not self.config.enabled:
            return "disabled"
        if (type(event) is not dict or event.get("message_type") != "group"
                or _safe_numeric_id(event.get("user_id")) is None
                or _safe_numeric_id(bot_id) is None
                or type(event.get("time")) not in {int, float}
                or not math.isfinite(event["time"]) or not 0 <= event["time"] <= 4_102_444_800):
            return "invalid"
        record = inbound_record({**event, "self_id": None}, max_text_chars=self.config.max_text_chars, now_fn=self._now)
        if record is None or not record.message_id:
            return "invalid"
        if record.user_id == _safe_numeric_id(bot_id):
            record = replace(record, direction="outbound", name="Esti")
        status = self._store(record)
        if status == "stored":
            self.store_details(record, event.get("message"))
            if record.direction == "inbound" and message_content.has_rich_content(event.get("message")):
                text, complete = message_content.render_inline(event["message"], max_chars=message_content.MAX_RENDER_CHARS)
                self.store_shared(record, text, complete)
        return status

    def store_details(self, record: ArchiveRecord, message: object, *, canonical_text: bool = False, preserve_outer: bool = False) -> ArchiveStatus:
        if not self.config.enabled or "jsonl" not in self.config.formats:
            return "disabled"
        try:
            value = message_details(record, message)
            if canonical_text:
                # Keep mention/segment metadata without masking the annotated row.
                value["text"] = ""
            directory = self.config.root / str(record.group_id) / record.month
            with self._lock, group_archive_lock(directory.parent):
                for path in (self.config.root, directory.parent, directory):
                    _validate_parent(path)
                path = directory / (record.day + ".details")
                if preserve_outer:
                    for prior in _private_rows(path, budget=[MAX_READ_SCAN_BYTES], line_bytes=MAX_DETAIL_BYTES):
                        if prior.get('parent') == value['parent']:
                            value['reply_to'] = prior['reply_to'] or value['reply_to']
                            value['mentions'] = list(dict.fromkeys(prior['mentions'] + value['mentions']))
                raw = (json.dumps(value, ensure_ascii=False, separators=(",", ":"))+"\n").encode()
                if len(raw) > MAX_DETAIL_BYTES:
                    self.detail_errors += 1
                    return "invalid"
                _append_one(path, raw)
            return "stored"
        except Exception:
            self.detail_errors += 1
            return "error"

    def store_shared(self, parent: ArchiveRecord, text: str, complete: bool) -> ArchiveStatus:
        if not self.config.enabled or "jsonl" not in self.config.formats:
            return "disabled"
        if not _valid_record(parent) or parent.direction != "inbound" or not parent.message_id:
            return "invalid"
        if type(text) is not str or not text or type(complete) is not bool:
            return "invalid"
        if len(text) > message_content.MAX_RENDER_CHARS + 200:
            return "invalid"
        # Persist received text only, never machine image descriptions or live
        # tool numbering. Those are transient prompt annotations.
        value = {"version": 1, "group_id": parent.group_id, "message_id": parent.message_id,
                 "parent": source_fingerprint(json.loads(render_jsonl(parent))),
                 "text": text, "complete": complete}
        raw = (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
        if len(raw) > MAX_SHARED_BYTES:
            return "invalid"
        signature = hashlib.sha256(raw).hexdigest()
        key = parent.group_id, parent.message_id
        try:
            directory = self.config.root / str(parent.group_id) / parent.month
            with self._lock, group_archive_lock(directory.parent):
                if self._shared_written.get(key) == signature:
                    return "skipped"
                for path in (self.config.root, directory.parent, directory):
                    _validate_parent(path)
                _append_one(directory / (parent.day + ".shared"), raw)
                if len(self._shared_written) >= 2000:
                    self._shared_written.clear()
                self._shared_written[key] = signature
            return "stored"
        except Exception:
            return "error"

    def enrich_shared(self, group_id: int, message_id: str, text: str, complete: bool, *, message=None) -> ArchiveStatus:
        """Find the original source, including legacy format-only archive rows."""
        status, files = _group_jsonl_files(self.config, group_id)
        if status != "ok":
            return "disabled"
        budget = [MAX_READ_SCAN_BYTES]
        deadline = time.monotonic() + 2
        try:
            for path in reversed(files):
                parent = None
                for value in _private_rows(path, budget=budget, line_bytes=MAX_APPEND_BYTES):
                    if time.monotonic() >= deadline:
                        return "skipped"
                    if value.get("message_id") == message_id and value.get("direction") == "inbound":
                        candidate = parse_jsonl_record((json.dumps(value, ensure_ascii=False)+"\n").encode())
                        if candidate is not None and candidate.group_id == group_id:
                            if parent is not None:
                                return "invalid"
                            parent = candidate
                if parent is not None:
                    status = self.store_shared(parent, text, complete)
                    if status in {"stored", "skipped"} and message is not None:
                        self.store_details(parent, message, preserve_outer=True)
                    return status
            return "skipped"
        except Exception:
            return "error"

    def revoke_shared(self, group_id: int, message_id: str) -> ArchiveStatus:
        if not self.config.enabled or "jsonl" not in self.config.formats:
            return "disabled"
        if _safe_numeric_id(group_id) != group_id or type(message_id) is not str or not _safe_message_id(message_id):
            return "invalid"
        try:
            directory = self.config.root / str(group_id)
            with self._lock, group_archive_lock(directory):
                _validate_parent(directory)
                _append_one(directory / "shared-recalled.jsonl", (json.dumps({"message_id": message_id})+"\n").encode())
            return "stored"
        except Exception:
            return "error"

    def shared_texts(self, group_id: int, parents: dict) -> tuple[dict, bool]:
        """Overlay only verified, currently eligible originals; never cache recalls."""
        if not self.config.enabled or "jsonl" not in self.config.formats or not parents:
            return {}, False
        if type(group_id) is not int or _safe_numeric_id(group_id) != group_id:
            return {}, True
        budget, result = [MAX_READ_SCAN_BYTES], {}
        deadline = time.monotonic() + 2
        revocations_verified = False
        try:
            group_dir = self.config.root / str(group_id)
            _validate_parent(self.config.root)
            _validate_parent(group_dir)
            revoked = {v.get("message_id") for v in _private_rows(group_dir / "shared-recalled.jsonl", budget=budget)}
            revocations_verified = True
            result.update({key: {"revoked": True} for key, value in parents.items() if value.get("message_id") in revoked})
            days = {}
            for key, value in parents.items():
                if not value.get("archive_fingerprint") or value.get("message_id") in revoked:
                    continue
                day = datetime.fromtimestamp(value["observed_at"]).astimezone().strftime("%Y-%m/%Y-%m-%d")
                days.setdefault(day, {})[value["message_id"]] = key
            for day, keys in days.items():
                if time.monotonic() >= deadline:
                    return result, True
                path = group_dir / (day + ".shared")
                for row in _private_rows(path, budget=budget):
                    if time.monotonic() >= deadline:
                        return result, True
                    key = keys.get(row.get("message_id"))
                    if (key is not None and row.get("version") == 1 and row.get("group_id") == group_id
                            and row.get("parent") == parents[key]["archive_fingerprint"]
                            and type(row.get("text")) is str and 0 < len(row["text"]) <= message_content.MAX_RENDER_CHARS + 200
                            and type(row.get("complete")) is bool):
                        if key not in result or row["complete"] or not result[key]["complete"]:
                            result[key] = {"text": row["text"], "complete": row["complete"]}
            return result, False
        except Exception:
            # Never return an unverified or partially read revocation list.
            if not revocations_verified:
                return {key: {"revoked": True} for key in parents}, True
            return {key: value for key, value in result.items() if value.get("revoked")}, True

    def archive_outbound(self, group_id: object, user_id: object, message: object, response: object, *, synthesis_text: str = "", image_prompt: str = "") -> ArchiveStatus:
        if not self.config.enabled:
            return "disabled"
        record = outbound_record(group_id, user_id, message, response, max_text_chars=self.config.max_text_chars, now_fn=self._now)
        if record is None:
            return "skipped"
        if synthesis_text and type(synthesis_text) is str and record.segment_types == ("record",) and record.message_id:
            text, _ = normalize_message("[语音合成文本] " + synthesis_text, self.config.max_text_chars)
            record = replace(record, text=text)
            # The canonical row is the trusted synthesis annotation. Do not let
            # a placeholder-only wire supplement mask it during history reads.
            return self._store(record)
        annotated_image = bool(type(image_prompt) is str and image_prompt
                               and "image" in record.segment_types and record.message_id)
        if annotated_image:
            text, _ = normalize_message(record.text + "\n[生成图片内容说明（绘图提示词）] " + image_prompt,
                                        self.config.max_text_chars)
            record = replace(record, text=text)
        status = self._store(record)
        if status == "stored":
            self.store_details(record, message, canonical_text=annotated_image)
        return status

    def _store(self, record: ArchiveRecord) -> ArchiveStatus:
        root = self.config.root
        if root is None:
            return "invalid"
        try:
            outputs = []
            if "jsonl" in self.config.formats:
                outputs.append((f"{record.day}.jsonl", render_jsonl(record)))
            if "txt" in self.config.formats:
                outputs.append((f"{record.day}.txt", render_txt(record)))
            if not outputs:
                return "invalid"
            with self._lock, group_archive_lock(root / str(record.group_id)):
                _ensure_private_dir(root, root.parent)
                group_dir = root / str(record.group_id)
                _ensure_private_dir(group_dir, root)
                month_dir = group_dir / record.month
                _ensure_private_dir(month_dir, group_dir)
                daily = month_dir / (record.day + ".jsonl")
                inventory = None
                if "jsonl" in self.config.formats and record.message_id:
                    metadata = _safe_file(daily)
                    signature = (metadata.st_dev, metadata.st_ino, metadata.st_size, metadata.st_mtime_ns) if metadata else None
                    cached = self._message_inventory.get(daily)
                    if cached is not None and cached[0] == signature:
                        inventory = cached[1]
                    else:
                        inventory = set()
                        if metadata:
                            for row in _private_rows(daily, budget=[MAX_READ_SCAN_BYTES], line_bytes=MAX_APPEND_BYTES):
                                if row.get("message_id"):
                                    inventory.add((row.get("direction"), row["message_id"]))
                    if (record.direction, record.message_id) in inventory:
                        return "skipped"
                completed: list[tuple[Path, AppendState]] = []
                try:
                    for name, raw in outputs:
                        path = month_dir / name
                        state = _append_one(path, raw)
                        completed.append((path, state))
                except Exception:
                    for path, state in reversed(completed):
                        _rollback(path, state)
                    raise
                if inventory is not None:
                    inventory.add((record.direction, record.message_id))
                    metadata = _safe_file(daily)
                    if len(self._message_inventory) >= 128:
                        self._message_inventory.clear()
                    self._message_inventory[daily] = ((metadata.st_dev, metadata.st_ino, metadata.st_size, metadata.st_mtime_ns), inventory)
            return "stored"
        except Exception:
            return "error"

"""Private, append-only daily group-chat archive."""
from __future__ import annotations

import json
import math
import os
import re
import stat
import threading
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Literal


MAX_GROUP_ID = 10**32
MAX_IDENTIFIER_CHARS = 64
MAX_NAME_CHARS = 128
MAX_SEGMENTS = 32
MAX_SEGMENT_TYPE_CHARS = 24
MAX_CONFIG_TEXT_CHARS = 12_000
MAX_APPEND_BYTES = 40_000
_PATH_TYPE = type(Path())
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


@dataclass(frozen=True)
class AppendState:
    existed: bool
    size: int
    device: int
    inode: int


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
    if type(value) is int and 0 <= value < MAX_GROUP_ID:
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

    def archive_inbound(self, event: object, *, bot_id: object = None) -> ArchiveStatus:
        if not self.config.enabled:
            return "disabled"
        record = inbound_record(event, bot_id=bot_id, max_text_chars=self.config.max_text_chars, now_fn=self._now)
        if record is None:
            return "skipped"
        return self._store(record)

    def archive_outbound(self, group_id: object, user_id: object, message: object, response: object) -> ArchiveStatus:
        if not self.config.enabled:
            return "disabled"
        record = outbound_record(group_id, user_id, message, response, max_text_chars=self.config.max_text_chars, now_fn=self._now)
        if record is None:
            return "skipped"
        return self._store(record)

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
            with self._lock:
                _ensure_private_dir(root, root.parent)
                group_dir = root / str(record.group_id)
                _ensure_private_dir(group_dir, root)
                month_dir = group_dir / record.month
                _ensure_private_dir(month_dir, group_dir)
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
            return "stored"
        except Exception:
            return "error"

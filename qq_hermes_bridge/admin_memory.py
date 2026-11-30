"""Admin-only manual group memory management helpers.

Validates mutation inputs, persists per-group manual entries atomically, keeps
serialized admin data short and content-safe, and avoids exposing runtime chat.
"""
from __future__ import annotations

from datetime import datetime
from functools import wraps
import hashlib
import json
import math
import os
import re
import time
import threading
from pathlib import Path
from typing import Any

from . import admin_view
from .text_utils import contains_authentication_secret

MANUAL_MEMORY_FILENAME = "manual_memory.json"
_STORE_LOCKS = {}
_STORE_LOCKS_GUARD = threading.Lock()
ENTRY_TYPES = {"prompt_guidance", "memory"}
ENTRY_TYPE_ALIASES = {
    "guidance": "prompt_guidance",
    "prompt": "prompt_guidance",
    "prompt-guidance": "prompt_guidance",
    "prompt_guidance": "prompt_guidance",
    "memory": "memory",
    "note": "memory",
    "fact": "memory",
}
DEFAULT_TEXT_MAX_CHARS = 600
MAX_GROUP_MEMORY_NOTES = 50
PREVIEW_MAX_CHARS = 90
_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9:_-]{1,96}$")
_CQ_CODE_RE = re.compile(r"\[CQ:[^\]]+\]", re.IGNORECASE)
_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_RAW_IDENTIFIER_RE = re.compile(r"\b\d{6,}\b")
_SENSITIVE_TEXT_MARKERS = (
    "authorization",
    "bearer ",
    "cookie",
    "token",
    "secret",
    "passwd",
    "password",
    "api key",
    "api_key",
    "apikey",
    "密钥",
    "令牌",
    "密码",
)


class AdminMemoryError(ValueError):
    """Input or storage error safe to show as a short admin API detail."""


class AdminMemoryNotFound(KeyError):
    """Raised when a selected memory entry no longer exists."""


def group_id_or_default(group_id: Any, *, target_group_id: int) -> int:
    value = target_group_id if group_id in (None, "") else group_id
    try:
        gid = int(value)
    except (TypeError, ValueError) as exc:
        raise AdminMemoryError("invalid group_id") from exc
    if gid <= 0:
        raise AdminMemoryError("invalid group_id")
    return gid


def normalize_entry_type(value: Any) -> str:
    text = str(value or "").strip().lower()
    entry_type = ENTRY_TYPE_ALIASES.get(text, text)
    if entry_type not in ENTRY_TYPES:
        raise AdminMemoryError("invalid entry_type")
    return entry_type


def normalize_mode(value: Any) -> str:
    mode = str(value or "disable").strip().lower()
    if mode not in {"disable", "delete"}:
        raise AdminMemoryError("invalid mode")
    return mode


def normalize_strength_amount(value: Any) -> int:
    try:
        amount = int(value if value not in (None, "") else 1)
    except (TypeError, ValueError) as exc:
        raise AdminMemoryError("invalid amount") from exc
    if amount < 1 or amount > 20:
        raise AdminMemoryError("invalid amount")
    return amount


def normalize_weight(value: Any) -> float:
    try:
        weight = float(value if value not in (None, "") else 1.0)
    except (TypeError, ValueError) as exc:
        raise AdminMemoryError("invalid weight") from exc
    if not math.isfinite(weight) or weight < 0.1 or weight > 20.0:
        raise AdminMemoryError("invalid weight")
    return round(weight, 3)


def _compact_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def validate_manual_text(value: Any, *, max_chars: int = DEFAULT_TEXT_MAX_CHARS) -> str:
    text = _compact_text(value)
    if len(text) < 2:
        raise AdminMemoryError("text too short")
    if len(text) > max_chars:
        raise AdminMemoryError("text too long")
    lowered = text.lower()
    if _CQ_CODE_RE.search(text):
        raise AdminMemoryError("text contains CQ code")
    if _URL_RE.search(text):
        raise AdminMemoryError("text contains URL")
    if _RAW_IDENTIFIER_RE.search(text):
        raise AdminMemoryError("text contains raw identifier")
    if any(marker in lowered for marker in _SENSITIVE_TEXT_MARKERS):
        raise AdminMemoryError("text contains sensitive marker")
    if contains_authentication_secret(text) or admin_view.safe_display_value(text, max_chars=max_chars + 1) == admin_view.REDACTED:
        raise AdminMemoryError("text contains sensitive value")
    return text


def _safe_id(value: Any) -> str:
    text = str(value or "").strip()
    if _SAFE_ID_RE.fullmatch(text):
        return text
    return ""


def _entry_id(prefix: str, index: int, item: dict[str, Any]) -> str:
    stored = _safe_id(item.get("id"))
    if stored and stored.startswith(f"{prefix}:"):
        return stored
    raw = "\0".join([
        prefix,
        str(index),
        str(item.get("ts") or ""),
        str(item.get("text") or ""),
    ])
    digest = hashlib.sha256(raw.encode("utf-8", errors="ignore")).hexdigest()[:16]
    return f"{prefix}:{digest}"


def _new_manual_id(group_id: int, text: str, now: float) -> str:
    raw = f"manual\0{group_id}\0{now:.6f}\0{text}"
    digest = hashlib.sha256(raw.encode("utf-8", errors="ignore")).hexdigest()[:18]
    return f"manual:{digest}"


def _is_disabled(item: dict[str, Any]) -> bool:
    status = str(item.get("status") or "").strip().lower()
    return bool(item.get("disabled") or item.get("enabled") is False or status == "disabled")


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _iso_timestamp(value: Any) -> str:
    try:
        ts = float(value)
    except (TypeError, ValueError):
        return ""
    if ts <= 0:
        return ""
    try:
        return datetime.fromtimestamp(ts).isoformat(timespec="seconds")
    except (OverflowError, OSError, ValueError):
        return ""


def safe_entry_preview(value: Any, *, max_chars: int = PREVIEW_MAX_CHARS) -> dict[str, Any]:
    text = _compact_text(_URL_RE.sub("", _CQ_CODE_RE.sub("", str(value or ""))))
    safe = admin_view.safe_display_value(text, max_chars=max_chars)
    if text and _RAW_IDENTIFIER_RE.search(text):
        safe = admin_view.REDACTED
    redacted = bool(text and safe == admin_view.REDACTED)
    return {
        "preview": safe if safe else "（空）",
        "preview_chars": len(safe or ""),
        "raw_char_count": len(str(value or "")),
        "redacted": redacted,
    }


def _serialize_entry(*, group_id: int, index: int, item: dict[str, Any]) -> dict[str, Any]:
    entry_id = _entry_id("manual", index, item)
    raw_type = str(item.get("entry_type") or item.get("type") or "memory").strip().lower()
    entry_type = ENTRY_TYPE_ALIASES.get(raw_type, raw_type)
    if entry_type not in ENTRY_TYPES:
        entry_type = "memory"
    status = "disabled" if _is_disabled(item) else "active"
    reinforcement = max(0, _safe_int(item.get("reinforcement"), 0))
    weight = max(0.0, _safe_float(item.get("weight"), 1.0))
    preview = safe_entry_preview(item.get("text"))
    return {
        "id": entry_id,
        "group_id": group_id,
        "type": entry_type,
        "source": "manual",
        "storage": "manual_entries",
        "status": status,
        "preview": preview["preview"],
        "preview_chars": preview["preview_chars"],
        "char_count": preview["raw_char_count"],
        "redacted": preview["redacted"],
        "created_at": _iso_timestamp(item.get("ts")),
        "weight": round(weight, 3),
        "reinforcement": reinforcement,
        "counters": {
            "weight": round(weight, 3),
            "reinforcement": reinforcement,
        },
        "operations": {
            "disable": status != "disabled",
            "delete": True,
            "strengthen": status != "disabled",
        },
    }


def _store_path(group_id: int, *, group_config_dir: Path) -> Path:
    return group_config_dir / str(group_id) / MANUAL_MEMORY_FILENAME


def _store_mutation(function):
    @wraps(function)
    def locked(group_id, *args, group_config_dir, **kwargs):
        path = _store_path(group_id, group_config_dir=group_config_dir).resolve(strict=False)
        with _STORE_LOCKS_GUARD:
            lock = _STORE_LOCKS.setdefault(path, threading.Lock())
        with lock:
            return function(group_id, *args, group_config_dir=group_config_dir, **kwargs)
    return locked


def _load(group_id: int, *, group_config_dir: Path) -> dict[str, Any]:
    path = _store_path(group_id, group_config_dir=group_config_dir)
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"version": 1, "manual_entries": []}
    except (ValueError, OSError) as exc:
        raise OSError("could not read manual memory store") from exc
    entries = loaded.get("manual_entries") if isinstance(loaded, dict) else None
    if not isinstance(entries, list) or not all(isinstance(item, dict) for item in entries):
        raise OSError("invalid manual memory store")
    return {"version": 1, "manual_entries": entries}


def _save(group_id: int, data: dict[str, Any], *, group_config_dir: Path, now: float | None = None) -> None:
    path = _store_path(group_id, group_config_dir=group_config_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": 1,
        "updated_at": time.time() if now is None else now,
        "manual_entries": data.get("manual_entries") if isinstance(data.get("manual_entries"), list) else [],
    }
    tmp = path.with_name(f".{path.name}.{os.urandom(6).hex()}.tmp")
    raw = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    tmp.write_text(raw, encoding="utf-8")
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def _all_entries(group_id: int, data: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    items = data.get("manual_entries") or []
    if isinstance(items, list):
        for index, item in enumerate(items):
            if isinstance(item, dict):
                rows.append(_serialize_entry(group_id=group_id, index=index, item=item))
    rows.sort(key=lambda item: (item.get("status") != "active", item.get("created_at") or ""))
    return rows


def summarize_entries(entries: list[dict[str, Any]]) -> dict[str, int]:
    active = sum(1 for item in entries if item.get("status") == "active")
    disabled = sum(1 for item in entries if item.get("status") == "disabled")
    manual = sum(1 for item in entries if item.get("source") == "manual")
    strengthened = sum(1 for item in entries if _safe_int(item.get("reinforcement"), 0) > 0)
    return {
        "total": len(entries),
        "active": active,
        "disabled": disabled,
        "manual": manual,
        "strengthened": strengthened,
    }


def list_memory_entries(group_id: int, *, group_config_dir: Path) -> dict[str, Any]:
    data = _load(group_id, group_config_dir=group_config_dir)
    entries = _all_entries(group_id, data)
    return {
        "ok": True,
        "group_id": group_id,
        "entries": entries,
        "summary": summarize_entries(entries),
        "limits": {
            "max_text_chars": DEFAULT_TEXT_MAX_CHARS,
            "preview_max_chars": PREVIEW_MAX_CHARS,
            "supported_entry_types": sorted(ENTRY_TYPES),
            "supported_delete_modes": ["disable", "delete"],
        },
        "safety": {
            "previews_are_short": True,
            "raw_user_ids_hidden": True,
            "provider_urls_hidden": True,
            "tokens_hidden": True,
            "unrelated_chat_hidden": True,
        },
    }


def memory_summary(group_id: int, *, group_config_dir: Path) -> dict[str, Any]:
    state = list_memory_entries(group_id, group_config_dir=group_config_dir)
    return {
        "group_id": group_id,
        **state["summary"],
        "content_hidden": True,
        "previews_hidden_in_state": True,
    }


def _find_entry(data: dict[str, Any], entry_id: str) -> tuple[int, dict[str, Any]]:
    wanted = _safe_id(entry_id)
    if not wanted:
        raise AdminMemoryError("invalid entry_id")
    items = data.get("manual_entries") or []
    if isinstance(items, list):
        for index, item in enumerate(items):
            if isinstance(item, dict) and _entry_id("manual", index, item) == wanted:
                return index, item
    raise AdminMemoryNotFound("entry not found")


@_store_mutation
def add_manual_entry(
    group_id: int,
    *,
    entry_type: str,
    text: str,
    weight: float,
    group_config_dir: Path,
    now: float | None = None,
) -> dict[str, Any]:
    clean_text = validate_manual_text(text)
    normalized_type = normalize_entry_type(entry_type)
    data = _load(group_id, group_config_dir=group_config_dir)
    return _append_manual_entry(group_id, data, clean_text, normalized_type, weight, group_config_dir, now)


def _append_manual_entry(group_id, data, clean_text, normalized_type, weight, group_config_dir, now):
    current = time.time() if now is None else now
    entries = data.get("manual_entries")
    if not isinstance(entries, list):
        entries = []
    entry = {
        "id": _new_manual_id(group_id, clean_text, current),
        "ts": current,
        "text": clean_text,
        "entry_type": normalized_type,
        "source": "admin",
        "enabled": True,
        "weight": normalize_weight(weight),
        "reinforcement": 0,
    }
    entries.append(entry)
    data["manual_entries"] = entries
    _save(group_id, data, group_config_dir=group_config_dir, now=current)
    saved = _load(group_id, group_config_dir=group_config_dir)
    index, item = _find_entry(saved, entry["id"])
    serialized = _serialize_entry(group_id=group_id, index=index, item=item)
    return {"ok": True, "action": "added", "entry": serialized, "summary": summarize_entries(_all_entries(group_id, saved))}


@_store_mutation
def delete_or_disable_entry(
    group_id: int,
    *,
    entry_id: str,
    mode: str,
    group_config_dir: Path,
) -> dict[str, Any]:
    normalized_mode = normalize_mode(mode)
    data = _load(group_id, group_config_dir=group_config_dir)
    index, item = _find_entry(data, entry_id)
    return _apply_entry_mode(group_id, data, index, item, entry_id, normalized_mode, group_config_dir)


def _apply_entry_mode(group_id, data, index, item, entry_id, normalized_mode, group_config_dir):
    before = _serialize_entry(group_id=group_id, index=index, item=item)
    items = data.get("manual_entries")
    if not isinstance(items, list):
        raise AdminMemoryNotFound("entry not found")
    if normalized_mode == "delete":
        for idx, entry_item in enumerate(items):
            if isinstance(entry_item, dict) and not _safe_id(entry_item.get("id")):
                entry_item["id"] = _entry_id("manual", idx, entry_item)
        items.pop(index)
        data["manual_entries"] = items
        _save(group_id, data, group_config_dir=group_config_dir)
        saved = _load(group_id, group_config_dir=group_config_dir)
        return {"ok": True, "action": "deleted", "entry": before, "summary": summarize_entries(_all_entries(group_id, saved))}
    if not _safe_id(item.get("id")):
        item["id"] = before["id"]
    item["enabled"] = False
    item["disabled"] = True
    item["status"] = "disabled"
    items[index] = item
    data["manual_entries"] = items
    _save(group_id, data, group_config_dir=group_config_dir)
    saved = _load(group_id, group_config_dir=group_config_dir)
    index2, item2 = _find_entry(saved, entry_id)
    return {
        "ok": True,
        "action": "disabled",
        "entry": _serialize_entry(group_id=group_id, index=index2, item=item2),
        "summary": summarize_entries(_all_entries(group_id, saved)),
    }


@_store_mutation
def strengthen_entry(
    group_id: int,
    *,
    entry_id: str,
    amount: int,
    group_config_dir: Path,
) -> dict[str, Any]:
    normalized_amount = normalize_strength_amount(amount)
    data = _load(group_id, group_config_dir=group_config_dir)
    index, item = _find_entry(data, entry_id)
    if _is_disabled(item):
        raise AdminMemoryError("entry disabled")
    before = _serialize_entry(group_id=group_id, index=index, item=item)
    if not _safe_id(item.get("id")):
        item["id"] = before["id"]
    preview = safe_entry_preview(item.get("text"))
    if preview.get("redacted"):
        raise AdminMemoryError("entry contains sensitive value")
    current_reinforcement = max(0, _safe_int(item.get("reinforcement"), 0))
    current_weight = max(0.0, _safe_float(item.get("weight"), 1.0))
    item["reinforcement"] = min(999, current_reinforcement + normalized_amount)
    item["weight"] = round(min(100.0, max(1.0, current_weight) + normalized_amount), 3)
    items = data.get("manual_entries")
    if not isinstance(items, list):
        raise AdminMemoryNotFound("entry not found")
    items[index] = item
    data["manual_entries"] = items
    _save(group_id, data, group_config_dir=group_config_dir)
    saved = _load(group_id, group_config_dir=group_config_dir)
    index2, item2 = _find_entry(saved, entry_id)
    return {
        "ok": True,
        "action": "strengthened",
        "entry": _serialize_entry(group_id=group_id, index=index2, item=item2),
        "summary": summarize_entries(_all_entries(group_id, saved)),
    }


def render_group_notes_for_prompt(
    group_id: int,
    *,
    group_config_dir: Path,
    max_chars: int = 2000,
) -> str:
    if type(group_id) is not int or group_id <= 0 or max_chars <= 0:
        return ""
    data = _load(group_id, group_config_dir=group_config_dir)
    items = data.get("manual_entries")
    if not isinstance(items, list) or not items:
        return ""
    active_rows: list[tuple[float, int, str]] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict) or _is_disabled(item):
            continue
        raw_text = _compact_text(item.get("text"))
        if not raw_text:
            continue
        if contains_authentication_secret(raw_text) or safe_entry_preview(raw_text)["redacted"]:
            continue
        entry_id = _entry_id("manual", index, item)
        raw_type = str(item.get("entry_type") or item.get("type") or "memory").strip().lower()
        entry_type = ENTRY_TYPE_ALIASES.get(raw_type, raw_type)
        weight = max(0.0, _safe_float(item.get("weight"), 1.0))
        line = f"- (指导) {raw_text}" if entry_type == "prompt_guidance" else f"- [{entry_id}] (备忘) {raw_text}"
        active_rows.append((-weight, index, line))
    if not active_rows:
        return ""
    active_rows.sort()
    lines: list[str] = []
    used = 0
    for _, _, line in active_rows:
        extra = len(line) + (1 if lines else 0)
        if used + extra > max_chars:
            break
        lines.append(line)
        used += extra
    return "\n".join(lines)


@_store_mutation
def save_group_note(
    group_id: int,
    note: object,
    *,
    group_config_dir: Path,
    now: float | None = None,
) -> str:
    if type(group_id) is not int or group_id <= 0 or type(note) is not str:
        return json.dumps({"status": "rejected", "reason": "invalid_input"}, ensure_ascii=False)
    try:
        cleaned = validate_manual_text(note)
        normalized = cleaned.casefold()
        data = _load(group_id, group_config_dir=group_config_dir)
        count = 0
        for index, item in enumerate(data["manual_entries"]):
            if not isinstance(item, dict) or _is_disabled(item):
                continue
            kind = str(item.get("entry_type") or item.get("type") or "memory").strip().lower()
            if ENTRY_TYPE_ALIASES.get(kind) != "memory":
                continue
            count += 1
            existing_text = item.get("text")
            if isinstance(existing_text, str) and _compact_text(existing_text).casefold() == normalized:
                return json.dumps({"status": "saved", "note_id": _entry_id("manual", index, item),
                                   "deduplicated": True, "note": existing_text}, ensure_ascii=False)
        if count >= MAX_GROUP_MEMORY_NOTES:
            return json.dumps({"status": "limit_reached", "message":
                               f"本群持久笔记已达上限（{MAX_GROUP_MEMORY_NOTES}条），请先删除不再需要的旧笔记。"}, ensure_ascii=False)
        result = _append_manual_entry(group_id, data, cleaned, "memory", 1.0, group_config_dir, now)
    except AdminMemoryError as exc:
        return json.dumps({"status": "rejected", "reason": str(exc)}, ensure_ascii=False)
    except Exception:
        return json.dumps({"status": "error", "reason": "storage_failed"}, ensure_ascii=False)
    entry = result["entry"]
    return json.dumps(
        {"status": "saved", "note_id": entry["id"], "preview": entry["preview"]},
        ensure_ascii=False,
    )


@_store_mutation
def delete_group_note(
    group_id: int,
    note_id: object,
    *,
    group_config_dir: Path,
) -> str:
    if type(group_id) is not int or group_id <= 0 or type(note_id) is not str:
        return json.dumps({"status": "rejected", "reason": "invalid_input"}, ensure_ascii=False)
    try:
        data = _load(group_id, group_config_dir=group_config_dir)
        index, item = _find_entry(data, note_id)
        kind = str(item.get("entry_type") or item.get("type") or "memory").strip().lower()
        if ENTRY_TYPE_ALIASES.get(kind) != "memory":
            return json.dumps({"status": "forbidden", "reason": "guidance_protected"}, ensure_ascii=False)
        result = _apply_entry_mode(group_id, data, index, item, note_id, "delete", group_config_dir)
    except AdminMemoryNotFound:
        return json.dumps({"status": "not_found", "reason": "entry not found"}, ensure_ascii=False)
    except AdminMemoryError as exc:
        return json.dumps({"status": "rejected", "reason": str(exc)}, ensure_ascii=False)
    except Exception:
        return json.dumps({"status": "error", "reason": "storage_failed"}, ensure_ascii=False)
    return json.dumps(
        {"status": "deleted", "note_id": result["entry"]["id"]},
        ensure_ascii=False,
    )

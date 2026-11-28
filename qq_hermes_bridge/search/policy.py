"""Query sanitization, timezone normalization, and model-owned subject memory."""
from __future__ import annotations

import re
import threading
import time
from datetime import date, datetime, timedelta
from typing import Callable
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


RAW_TURN_SCAN_CHARS = 16_000
OUTBOUND_SUBJECT_CHARS = 200
MEMORY_SUBJECT_CHARS = 160
DEFAULT_TIMEZONE_NAME = "Asia/Shanghai"

_CQ_CODE_RE = re.compile(r"\[CQ:[^\]]*\]", re.IGNORECASE)
_LABELED_ID_RE = re.compile(r"(?i)(?:qq|群号|群聊|group(?:\s*id)?)[：:=\s#-]*\d{5,12}")
_LONG_ID_RE = re.compile(r"(?<!\d)\d{5,12}(?!\d)")
_MENTION_RE = re.compile(r"(?<![\w.+-])[@＠][^\s，。！？,.!?;；:：]{1,32}")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]+")
_SPACE_RE = re.compile(r"\s+")

RELATIVE_DATE_OFFSETS = (
    ("大后天", 3),
    ("day after tomorrow", 2),
    ("后天", 2),
    ("tomorrow", 1),
    ("明天", 1),
    ("today", 0),
    ("今天", 0),
    ("今日", 0),
    ("day before yesterday", -2),
    ("yesterday", -1),
    ("昨天", -1),
    ("前天", -2),
)
_ELLIPTICAL_FOLLOWUP_RE = re.compile(
    r"(?i)^\s*(?:那|那么|所以)?\s*(?:今天|今日|明天|后天|昨天|现在|目前|最新|当晚|晚上|下午|上午)"
    r"\s*(?:的|那场|比赛|赛程|对阵)?\s*(?:呢|呐|啊|呀|怎么样|是什么|谁打谁|有吗)?[？?。！!\s]*$"
)
_MODEL_OWNED_RECHECK_RE = re.compile(
    r"(?i)^(?:(?:你|esti)[^a-z0-9]{0,10})?"
    r"(?:再查查|再搜搜|重新查|重新搜|好好看看|能查到|能搜到|核实一下)"
    r"(?:有没有上|了吗|一下|呢|吗|吧)?[?？]?$"
)
_EXPLICIT_SOURCE_RE = re.compile(
    r"(?:出处|原文|官方原文|原始(?:出处|页面|链接)|(?:消息|信息|资料|说法|结论|数据)来源|"
    r"来源(?:是(?:什么)?|在哪|呢|吗|链接)|(?:给|发|看|查|注明|标明).{0,5}(?:来源|出处)|"
    r"官网链接|来源链接|给我链接|发(?:下|一下)?链接|哪(?:里|儿)看到|从哪(?:里|儿)?(?:查|看|找)到|"
    r"有(?:没有)?链接|证据(?:呢|在哪|是什么)|source|original\s+(?:source|link)|link\s+please)",
    re.IGNORECASE,
)


def _remove_probable_private_id(match: re.Match[str]) -> str:
    value = match.group(0)
    if len(value) == 6 and 1900 <= int(value[:4]) <= 2100 and 1 <= int(value[4:]) <= 12:
        return value
    if len(value) == 8:
        try:
            year, month, day = int(value[:4]), int(value[4:6]), int(value[6:])
        except ValueError:
            pass
        else:
            if 1900 <= year <= 2100 and 1 <= month <= 12 and 1 <= day <= 31:
                return value
    return " "


def _bounded_chars(value: object, *, default: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError, OverflowError):
        parsed = default
    return max(1, min(RAW_TURN_SCAN_CHARS, parsed))


def normalize_model_query(value: object) -> str:
    """Keep the model's authorized query, removing only wire/control syntax."""
    if type(value) is not str:
        return ""
    text = _CQ_CODE_RE.sub(" ", value)
    return _SPACE_RE.sub(" ", _CONTROL_RE.sub(" ", text)).strip()


def sanitize_search_query(value: object, *, max_chars: int = OUTBOUND_SUBJECT_CHARS) -> str:
    """Remove private chat syntax before applying the outbound character cap."""
    if not isinstance(value, str):
        return ""
    text = value[:RAW_TURN_SCAN_CHARS]
    text = _CQ_CODE_RE.sub(" ", text)
    text = _LABELED_ID_RE.sub(" ", text)
    text = _LONG_ID_RE.sub(_remove_probable_private_id, text)
    text = _MENTION_RE.sub(" ", text)
    text = _CONTROL_RE.sub(" ", text)
    text = _SPACE_RE.sub(" ", text).strip(" ，。！？,.!?;；:：-")
    return text[:_bounded_chars(max_chars, default=OUTBOUND_SUBJECT_CHARS)].rstrip()


def explicit_source_requested(value: object) -> bool:
    public_text = sanitize_search_query(value, max_chars=RAW_TURN_SCAN_CHARS)
    return bool(public_text and _EXPLICIT_SOURCE_RE.search(public_text))


def normalize_timezone_name(value: object) -> str:
    name = str(value or "").strip()[:64] or DEFAULT_TIMEZONE_NAME
    try:
        ZoneInfo(name)
    except (ValueError, ZoneInfoNotFoundError):
        return DEFAULT_TIMEZONE_NAME
    return name


def is_elliptical_search_followup(value: object) -> bool:
    query = sanitize_search_query(value, max_chars=80)
    return bool(query and len(query) <= 24 and _ELLIPTICAL_FOLLOWUP_RE.fullmatch(query))


def is_model_owned_search_followup(value: object) -> bool:
    """Resolve an omitted public subject; this never chooses whether to search."""
    query = sanitize_search_query(value, max_chars=80)
    return bool(query and len(query) <= 60 and (
        is_elliptical_search_followup(query) or _MODEL_OWNED_RECHECK_RE.fullmatch(query)
    ))


class SearchSubjectMemory:
    """Short-lived sanitized subject memory isolated by scalar group/user keys."""

    def __init__(
        self,
        *,
        ttl_seconds: float = 300.0,
        max_entries: int = 512,
        now_fn: Callable[[], float] = time.monotonic,
        today_fn: Callable[[], date] | None = None,
        timezone_name: object = DEFAULT_TIMEZONE_NAME,
    ) -> None:
        self._ttl_seconds = max(1.0, min(1800.0, float(ttl_seconds)))
        self._max_entries = max(1, min(4096, int(max_entries)))
        self._now_fn = now_fn
        self._timezone_name = normalize_timezone_name(timezone_name)
        self._today_fn = today_fn or (
            lambda: datetime.now(ZoneInfo(self._timezone_name)).date()
        )
        self._items: dict[tuple[object, object], tuple[float, str]] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _key(group_key: object, user_key: object) -> tuple[object, object] | None:
        if group_key in (None, "") or user_key in (None, ""):
            return None
        if not isinstance(group_key, (int, str)) or not isinstance(user_key, (int, str)):
            return None
        return group_key, user_key

    def _prune_locked(self, now: float) -> None:
        expired = [key for key, (stored_at, _) in self._items.items() if now - stored_at > self._ttl_seconds]
        for key in expired:
            self._items.pop(key, None)

    def resolve(self, group_key: object, user_key: object, text: object, *, model_owned: bool = True) -> tuple[str, bool]:
        current = sanitize_search_query(text)
        key = self._key(group_key, user_key)
        is_followup = is_model_owned_search_followup if model_owned else is_elliptical_search_followup
        if key is None or not current or not is_followup(current):
            return current, False
        now = float(self._now_fn())
        with self._lock:
            self._prune_locked(now)
            stored = self._items.get(key)
            if stored is None:
                return current, False
            _, subject = stored
        suffix = "最新"
        try:
            current_date = self._today_fn()
        except Exception:
            current_date = None
        folded = current.casefold()
        for marker, offset_days in RELATIVE_DATE_OFFSETS:
            if (marker in current) if not marker.isascii() else bool(re.search(rf"\b{re.escape(marker)}\b", folded)):
                if isinstance(current_date, date):
                    suffix = (current_date + timedelta(days=offset_days)).isoformat()
                break
        time_of_day = next((marker for marker in ("当晚", "晚上", "下午", "上午") if marker in current), "")
        if time_of_day:
            suffix = sanitize_search_query(f"{suffix} {time_of_day}", max_chars=40)
        resolved = sanitize_search_query(f"{subject} {suffix}")
        return (resolved, True) if resolved else (current, False)

    def remember(self, group_key: object, user_key: object, text: object, *, model_owned: bool = True) -> bool:
        key = self._key(group_key, user_key)
        if key is None:
            return False
        subject = sanitize_search_query(text, max_chars=MEMORY_SUBJECT_CHARS)
        now = float(self._now_fn())
        with self._lock:
            self._prune_locked(now)
            if not subject or is_model_owned_search_followup(subject):
                if not subject:
                    self._items.pop(key, None)
                return False
            if key not in self._items and len(self._items) >= self._max_entries:
                oldest_key = min(self._items, key=lambda item: self._items[item][0])
                self._items.pop(oldest_key, None)
            self._items[key] = (now, subject)
        return True

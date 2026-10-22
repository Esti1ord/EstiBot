"""Pure deterministic search intent, privacy, and subject-memory policy.

This module owns the user-authored-text boundary for Search Runtime v2.  It has
no dependency on bridge runtime globals, provider transports, planning,
ranking, assessment, prompts, or bridge runtime state.
"""
from __future__ import annotations

import re
import threading
import time
from datetime import date, datetime, timedelta
from typing import Callable
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .contracts import SearchIntent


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

EXPLICIT_SEARCH_MARKERS = (
    "搜一下", "搜索一下", "查一下", "查查", "帮我搜", "帮我查", "联网", "上网查",
    "look up", "search for",
)
_EXPLICIT_SEARCH_PREFIX_RE = re.compile(
    r"(?i)^\s*(?:(?:请|麻烦你?)\s*)?(?:帮我\s*)?"
    r"(?:搜(?:索)?(?:一下)?|查(?:一下|查)?|联网(?:查(?:一下)?)?|上网查(?:一下)?|look\s+up|search\s+for)"
    r"[\s，,:：-]*"
)
CURRENT_MARKERS = (
    "最新", "现在", "目前", "今天", "今日", "刚刚", "实时", "最近", "current", "latest",
    "today", "right now",
)
VOLATILE_MARKERS = (
    "天气", "气温", "股价", "价格", "汇率", "比分", "赛果", "新闻", "政策", "法规", "版本",
    "航班", "库存", "票房", "选举", "发布会",
)
EXTERNAL_FACT_MARKERS = (
    "官宣", "官网", "官方消息", "有没有报道", "新闻报道", "资料来源", "出处", "是真的吗",
    "事实核查", "谁发布的", "哪家公司",
)
HIGH_RISK_METRIC_MARKERS = (
    "流水", "营收", "收入", "市值", "增长率", "排名", "规模", "用户数", "销量", "市场份额",
    "观看量", "下载量", "revenue", "market cap", "growth rate",
)
AMBIGUOUS_ENTITY_MARKERS = (
    "同名", "到底是哪个", "具体是哪个", "是哪家公司", "哪个版本", "全称", "是指哪个",
)
LOCAL_OR_TRANSFORM_MARKERS = (
    "刚才群里", "群聊里", "这段话", "上文", "根据上下文", "这张图", "总结", "改写", "润色",
    "翻译", "续写", "解释我发的",
)
SUBJECTIVE_MARKERS = ("你觉得", "你怎么看", "吐槽", "评价一下", "主观", "推荐个", "聊聊")
STABLE_MARKERS = (
    "怎么算", "证明", "定义", "什么是递归", "解释概念", "写代码", "函数", "语法", "1+1",
    "为什么天空",
)
EVENT_SCHEDULE_MARKERS = (
    "赛程", "对阵", "谁打谁", "决赛", "半决赛", "总决赛", "比赛时间", "开赛时间",
    "matchup", "schedule", "fixture", "final", "semifinal",
)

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
IMPRECISE_RELATIVE_DATES = (
    "上周", "下周", "上个月", "下个月", "去年", "明年", "last year", "next week",
)
EXPLICIT_DAY_DATE_RE = re.compile(
    r"(?<!\d)((?:19|20|21)\d{2})[-/.年](0?[1-9]|1[0-2])[-/.月](0?[1-9]|[12]\d|3[01])日?(?!\d)"
)
COMPACT_DAY_DATE_RE = re.compile(
    r"(?<!\d)((?:19|20|21)\d{2})(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])(?!\d)"
)
MONTH_DAY_RE = re.compile(
    r"(?<!\d)(?:(0?[1-9]|1[0-2])月(0?[1-9]|[12]\d|3[01])日?|(0?[1-9]|1[0-2])-(0?[1-9]|[12]\d|3[01]))(?!\d)"
)
_DATE_RANGE_SEPARATOR_RE = re.compile(r"(?:至|到|~|～|—|–|\bto\b)", re.IGNORECASE)
_ELLIPTICAL_FOLLOWUP_RE = re.compile(
    r"(?i)^\s*(?:那|那么|所以)?\s*(?:今天|今日|明天|后天|昨天|现在|目前|最新|当晚|晚上|下午|上午)"
    r"\s*(?:的|那场|比赛|赛程|对阵)?\s*(?:呢|呐|啊|呀|怎么样|是什么|谁打谁|有吗)?[？?。！!\s]*$"
)
_EXPLICIT_SOURCE_RE = re.compile(
    r"(?:出处|原文|官方原文|原始(?:出处|页面|链接)|(?:消息|信息|资料|说法|结论|数据)来源|"
    r"来源(?:是(?:什么)?|在哪|呢|吗|链接)|(?:给|发|看|查|注明|标明).{0,5}(?:来源|出处)|"
    r"官网链接|来源链接|给我链接|发(?:下|一下)?链接|哪(?:里|儿)看到|从哪(?:里|儿)?(?:查|看|找)到|"
    r"有(?:没有)?链接|证据(?:呢|在哪|是什么)|source|original\s+(?:source|link)|link\s+please)",
    re.IGNORECASE,
)


def contains_any(text: str, markers: tuple[str, ...]) -> bool:
    lowered = text.casefold()
    return any(marker.casefold() in lowered for marker in markers)


def _remove_probable_private_id(match: re.Match[str]) -> str:
    value = match.group(0)
    # YYYYMM is a public calendar period, including season-table URL paths.
    if len(value) == 6 and 1900 <= int(value[:4]) <= 2100 and 1 <= int(value[4:]) <= 12:
        return value
    if len(value) == 8:
        try:
            year = int(value[:4])
            month = int(value[4:6])
            day = int(value[6:])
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
    """Remove private chat syntax before applying the outbound character cap.

    The raw scan and outbound bounds are deliberately separate: a long CQ/ID
    prefix inside the bounded inbound turn cannot consume all 200 public-query
    characters before it is removed.
    """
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


def _explicit_search_subject(query: str) -> str:
    match = _EXPLICIT_SEARCH_PREFIX_RE.match(query)
    return query if match is None else sanitize_search_query(query[match.end():])


def _decision_fields(text: object) -> tuple[str, str, str]:
    if not isinstance(text, str):
        return "clarify", "invalid_input", ""
    raw = text[:RAW_TURN_SCAN_CHARS].strip()
    query = sanitize_search_query(raw)
    if not raw:
        return "clarify", "empty_input", ""
    if contains_any(raw, LOCAL_OR_TRANSFORM_MARKERS):
        return "answer", "local_or_transform", ""
    if contains_any(raw, EXPLICIT_SEARCH_MARKERS):
        subject = _explicit_search_subject(query) if query else ""
        if subject and contains_any(subject, HIGH_RISK_METRIC_MARKERS):
            return "search", "high_risk_metric", subject
        return (
            "search" if subject else "clarify",
            "event_schedule" if contains_any(subject, EVENT_SCHEDULE_MARKERS) else "explicit_search",
            subject,
        )
    if contains_any(raw, SUBJECTIVE_MARKERS):
        return "answer", "subjective", ""
    if contains_any(raw, HIGH_RISK_METRIC_MARKERS):
        return "search", "high_risk_metric", query
    if contains_any(raw, EVENT_SCHEDULE_MARKERS):
        return "search", "event_schedule", query
    if contains_any(raw, CURRENT_MARKERS):
        return "search", "current", query
    if contains_any(raw, VOLATILE_MARKERS):
        return "search", "volatile", query
    if contains_any(raw, EXTERNAL_FACT_MARKERS):
        return "search", "external_fact", query
    if contains_any(raw, STABLE_MARKERS):
        return "answer", "stable_knowledge", ""
    return "answer", "no_search_signal", ""


def _intent_classes(reason: str, subject: str, *, source_requested: bool) -> tuple[str, str, str]:
    folded = subject.casefold()
    if source_requested:
        answer_slot = "source"
    elif reason == "event_schedule":
        answer_slot = "event_matchup"
    elif reason == "high_risk_metric":
        answer_slot = "metric"
    elif any(marker in folded for marker in ("版本", "version", "release")):
        answer_slot = "version"
    elif any(marker in folded for marker in ("官宣", "公告", "announcement")):
        answer_slot = "announcement"
    else:
        answer_slot = "general"
    if reason == "event_schedule":
        return "live", "external_fact", answer_slot
    if reason == "high_risk_metric":
        return "current", "high_risk_metric", answer_slot
    if reason in {"current", "volatile", "explicit_search"}:
        return "current", "external_fact", answer_slot
    if reason == "external_fact":
        return "stable", "external_fact", answer_slot
    return "stable", "ordinary", answer_slot


def _calendar_dates(text: str, *, operational_date: date | None) -> tuple[tuple[int, int, date], ...]:
    found: list[tuple[int, int, date]] = []
    occupied: list[tuple[int, int]] = []
    for pattern in (EXPLICIT_DAY_DATE_RE, COMPACT_DAY_DATE_RE):
        for match in pattern.finditer(text):
            try:
                parsed = date(*(int(part) for part in match.groups()))
            except ValueError:
                continue
            found.append((match.start(), match.end(), parsed))
            occupied.append(match.span())
    if operational_date is not None:
        years = {int(item) for item in re.findall(r"(?<!\d)((?:19|20|21)\d{2})(?!\d)", text)}
        year = next(iter(years)) if len(years) == 1 else operational_date.year
        if len(years) > 1:
            return tuple(sorted(found, key=lambda item: item[0]))
        month_day_matches = tuple(MONTH_DAY_RE.finditer(text))
        for match in month_day_matches:
            if any(start <= match.start() < end for start, end in occupied):
                continue
            if match.group(3) and not _hyphen_month_day_is_date(text, match, month_day_matches):
                continue
            try:
                parsed = date(
                    year,
                    int(match.group(1) or match.group(3)),
                    int(match.group(2) or match.group(4)),
                )
            except ValueError:
                continue
            found.append((match.start(), match.end(), parsed))
    return tuple(sorted(found, key=lambda item: item[0]))


def _hyphen_month_day_is_date(
    text: str,
    match: re.Match[str],
    matches: tuple[re.Match[str], ...],
) -> bool:
    """Disambiguate compact month-days from versions, scores, and ranges.

    A Chinese month/day is intrinsically date-shaped.  ``7-12`` is not: the
    same token commonly appears in version, score, price, percentage, and
    metric ranges.  Preserve the documented compact month-day form unless the
    surrounding turn identifies a numeric/version/score context; event/date
    context and clearly delimited two-date ranges are accepted directly.
    """
    before = text[max(0, match.start() - 16):match.start()].casefold()
    after = text[match.end():match.end() + 16].casefold()
    if before.endswith(("v", "ver", "version")):
        return False
    if after.startswith(("%", "％", "元", "块", "倍")):
        return False
    for other in matches:
        if other is match or not other.group(3):
            continue
        left, right = sorted((match, other), key=lambda item: item.start())
        if _DATE_RANGE_SEPARATOR_RE.search(text[left.end():right.start()]):
            return True
    date_context = (
        *EVENT_SCHEDULE_MARKERS,
        "日期", "几号", "哪天", "当天", "当日", "发布会", "开售", "上映", "上线",
    )
    if contains_any(text, date_context):
        return True
    numeric_context = (
        "版本", "version", "比分", "比例", "增长", "价格", "区间", "范围", "折扣",
        *HIGH_RISK_METRIC_MARKERS,
    )
    return not contains_any(text, numeric_context)


def resolve_safe_dates(
    value: object,
    *,
    operational_date: date | None,
) -> tuple[date | None, tuple[date, date] | None]:
    """Resolve only explicit calendar days, exact relative days, or a clear range."""
    if not isinstance(value, str):
        return None, None
    # ``datetime`` is a ``date`` subclass but carries an unresolved timezone
    # and clock.  Callers must inject the already-resolved operational day.
    current_date = operational_date if type(operational_date) is date else None
    text = value[:RAW_TURN_SCAN_CHARS]
    if _has_invalid_explicit_date(text, operational_date=current_date):
        return None, None
    dates = _calendar_dates(text, operational_date=current_date)
    if len(dates) >= 2:
        first, second = dates[0], dates[1]
        if _DATE_RANGE_SEPARATOR_RE.search(text[first[1]:second[0]]):
            start, end = sorted((first[2], second[2]))
            return None, (start, end)
    if dates:
        return dates[0][2], None
    if current_date is None or contains_any(text, IMPRECISE_RELATIVE_DATES):
        return None, None
    folded = text.casefold()
    for marker, offset_days in RELATIVE_DATE_OFFSETS:
        if (marker in text) if not marker.isascii() else bool(re.search(rf"\b{re.escape(marker)}\b", folded)):
            return current_date + timedelta(days=offset_days), None
    return None, None


def _has_invalid_explicit_date(text: str, *, operational_date: date | None) -> bool:
    """Fail closed when an explicit calendar-shaped token is impossible."""
    for pattern in (EXPLICIT_DAY_DATE_RE, COMPACT_DAY_DATE_RE):
        for match in pattern.finditer(text):
            try:
                date(*(int(part) for part in match.groups()))
            except ValueError:
                return True
    if operational_date is None:
        return False
    years = {int(item) for item in re.findall(r"(?<!\d)((?:19|20|21)\d{2})(?!\d)", text)}
    if len(years) > 1:
        return False
    year = next(iter(years)) if len(years) == 1 else operational_date.year
    matches = tuple(MONTH_DAY_RE.finditer(text))
    for match in matches:
        if match.group(3) and not _hyphen_month_day_is_date(text, match, matches):
            continue
        try:
            date(
                year,
                int(match.group(1) or match.group(3)),
                int(match.group(2) or match.group(4)),
            )
        except ValueError:
            return True
    return False


def _build_intent(
    action: object,
    reason: object,
    subject: object,
    *,
    raw_text: object = "",
    operational_date: date | None = None,
    timezone_name: object = DEFAULT_TIMEZONE_NAME,
    source_requested: bool | None = None,
) -> SearchIntent:
    """Build canonical typed semantics from classified decision fields."""
    normalized_action = str(action or "answer").strip().lower()
    normalized_reason = str(reason or "unknown").strip().lower()
    clean_subject = sanitize_search_query(subject)
    wants_source = explicit_source_requested(raw_text) if source_requested is None else bool(source_requested)
    volatility, risk, answer_slot = _intent_classes(
        normalized_reason,
        clean_subject,
        source_requested=wants_source,
    )
    target_date, date_range = resolve_safe_dates(
        raw_text if isinstance(raw_text, str) and raw_text else clean_subject,
        operational_date=operational_date,
    )
    planning_text = (
        raw_text[:RAW_TURN_SCAN_CHARS]
        if isinstance(raw_text, str) and raw_text
        else clean_subject
    )
    event_schedule = normalized_reason == "event_schedule" or contains_any(
        planning_text, EVENT_SCHEDULE_MARKERS
    )
    facets: set[str] = set()
    if event_schedule:
        facets.add("event_schedule")
    if event_schedule or contains_any(planning_text, CURRENT_MARKERS) or contains_any(
        planning_text, VOLATILE_MARKERS
    ):
        facets.add("current_signal")
    if normalized_reason in {"external_fact", "high_risk_metric"} or contains_any(
        planning_text, ("官方", "官网", "官宣", "出处", "谁发布的")
    ):
        facets.add("official_source")
    if contains_any(planning_text, AMBIGUOUS_ENTITY_MARKERS):
        facets.add("ambiguous_entity")
    if contains_any(planning_text, ("新闻", "报道", "官宣", "发布会", "news")):
        facets.add("news_category")
    if contains_any(planning_text, IMPRECISE_RELATIVE_DATES):
        facets.add("imprecise_date")
    if target_date is not None and (
        EXPLICIT_DAY_DATE_RE.search(clean_subject)
        or COMPACT_DAY_DATE_RE.search(clean_subject)
        or any(
            match.group(1) or match.group(2)
            for match in MONTH_DAY_RE.finditer(clean_subject)
        )
    ):
        facets.add("exact_date_literal")
    return SearchIntent(
        action=normalized_action,
        reason=normalized_reason,
        subject=clean_subject,
        volatility=volatility,
        risk=risk,
        answer_slot=answer_slot,
        target_date=target_date,
        date_range=date_range,
        source_requested=wants_source,
        timezone_name=normalize_timezone_name(timezone_name),
        planning_facets=frozenset(facets),
    )


def classify_search_intent(
    text: object,
    *,
    operational_date: date | None = None,
    timezone_name: object = DEFAULT_TIMEZONE_NAME,
) -> SearchIntent:
    """Classify one bounded raw user turn into the canonical frozen intent."""
    action, reason, subject = _decision_fields(text)
    return _build_intent(
        action,
        reason,
        subject,
        raw_text=text,
        operational_date=operational_date,
        timezone_name=timezone_name,
    )


def is_elliptical_search_followup(value: object) -> bool:
    query = sanitize_search_query(value, max_chars=80)
    return bool(query and len(query) <= 24 and _ELLIPTICAL_FOLLOWUP_RE.fullmatch(query))


_MODEL_OWNED_RECHECK_RE = re.compile(
    r"(?i)^(?:(?:你|esti)[^a-z0-9]{0,10})?"
    r"(?:再查查|再搜搜|重新查|重新搜|好好看看|能查到|能搜到|核实一下)"
    r"(?:有没有上|了吗|一下|呢|吗|吧)?[?？]?$"
)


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

    def resolve(self, group_key: object, user_key: object, text: object, *, model_owned: bool = False) -> tuple[str, bool]:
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

    def remember(self, group_key: object, user_key: object, text: object, *, model_owned: bool = False) -> bool:
        key = self._key(group_key, user_key)
        if key is None:
            return False
        intent = None if model_owned else classify_search_intent(
            text, operational_date=None, timezone_name=self._timezone_name,
        )
        subject = sanitize_search_query(
            text if model_owned else intent.subject, max_chars=MEMORY_SUBJECT_CHARS,
        )
        now = float(self._now_fn())
        with self._lock:
            self._prune_locked(now)
            if model_owned and is_model_owned_search_followup(subject):
                return False
            if not subject or (intent is not None and intent.action != "search") or (
                not model_owned and is_elliptical_search_followup(subject)
            ):
                self._items.pop(key, None)
                return False
            if key not in self._items and len(self._items) >= self._max_entries:
                oldest_key = min(self._items, key=lambda item: self._items[item][0])
                self._items.pop(oldest_key, None)
            self._items[key] = (now, subject)
        return True

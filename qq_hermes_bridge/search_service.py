"""Provider-neutral web-search contracts, policy, privacy, and caching."""
from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass, replace
from typing import Literal, Protocol


SearchAction = Literal["answer", "search", "clarify"]


@dataclass(frozen=True)
class SearchRequest:
    query: str
    max_results: int = 5
    category: str = "general"


@dataclass(frozen=True)
class SearchEvidence:
    title: str
    url: str
    snippet: str
    source: str = ""
    published_at: str = ""


@dataclass(frozen=True)
class SearchResponse:
    ok: bool
    results: tuple[SearchEvidence, ...] = ()
    error_type: str = ""
    cached: bool = False


@dataclass(frozen=True)
class SearchDecision:
    action: SearchAction
    reason: str
    query: str = ""


class SearchProvider(Protocol):
    def search(self, request: SearchRequest) -> SearchResponse: ...


@dataclass
class _InFlightSearch:
    event: threading.Event
    waiters: int = 0
    response: SearchResponse | None = None


_CQ_CODE_RE = re.compile(r"\[CQ:[^\]]*\]", re.IGNORECASE)
_LABELED_ID_RE = re.compile(r"(?i)(?:qq|群号|群聊|group(?:\s*id)?)[：:=\s#-]*\d{5,12}")
_LONG_ID_RE = re.compile(r"(?<!\d)\d{5,12}(?!\d)")
_MENTION_RE = re.compile(r"(?<![\w.+-])[@＠][^\s，。！？,.!?;；:：]{1,32}")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]+")
_SPACE_RE = re.compile(r"\s+")
_SAFE_CATEGORIES = frozenset({"general", "news"})


def _remove_probable_private_id(match: re.Match[str]) -> str:
    value = match.group(0)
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


def sanitize_search_query(value: object, *, max_chars: int = 200) -> str:
    if not isinstance(value, str):
        return ""
    text = value
    text = _CQ_CODE_RE.sub(" ", text)
    text = _LABELED_ID_RE.sub(" ", text)
    text = _LONG_ID_RE.sub(_remove_probable_private_id, text)
    text = _MENTION_RE.sub(" ", text)
    text = _CONTROL_RE.sub(" ", text)
    text = _SPACE_RE.sub(" ", text).strip(" ，。！？,.!?;；:：-")
    return text[: max(1, int(max_chars))].rstrip()


def normalize_search_category(value: object) -> str:
    category = str(value or "general").strip().lower()
    return category if category in _SAFE_CATEGORIES else "general"


_EXPLICIT_SEARCH = ("搜一下", "搜索一下", "查一下", "查查", "帮我搜", "帮我查", "联网", "上网查", "look up", "search for")
_CURRENT = ("最新", "现在", "目前", "今天", "今日", "刚刚", "实时", "最近", "current", "latest", "today", "right now")
_VOLATILE = ("天气", "气温", "股价", "价格", "汇率", "比分", "赛果", "新闻", "政策", "法规", "版本", "航班", "库存", "票房", "选举", "发布会")
_EXTERNAL_FACT = ("官宣", "官网", "官方消息", "有没有报道", "新闻报道", "资料来源", "出处", "是真的吗", "事实核查", "谁发布的", "哪家公司")
_HIGH_RISK_METRIC = ("流水", "营收", "收入", "市值", "增长率", "排名", "规模", "用户数", "销量", "市场份额", "观看量", "下载量", "revenue", "market cap", "growth rate")
_LOCAL_OR_TRANSFORM = ("刚才群里", "群聊里", "这段话", "上文", "根据上下文", "这张图", "总结", "改写", "润色", "翻译", "续写", "解释我发的")
_SUBJECTIVE = ("你觉得", "你怎么看", "吐槽", "评价一下", "主观", "推荐个", "聊聊")
_STABLE = ("怎么算", "证明", "定义", "什么是递归", "解释概念", "写代码", "函数", "语法", "1+1", "为什么天空")


def _contains_any(text: str, markers: tuple[str, ...]) -> bool:
    lowered = text.casefold()
    return any(marker.casefold() in lowered for marker in markers)


def decide_search(text: object) -> SearchDecision:
    raw = str(text or "").strip()
    query = sanitize_search_query(raw)
    if not raw:
        return SearchDecision(action="clarify", reason="empty_input")
    if _contains_any(raw, _EXPLICIT_SEARCH):
        return SearchDecision(action="search" if query else "clarify", reason="explicit_search", query=query)
    if _contains_any(raw, _LOCAL_OR_TRANSFORM):
        return SearchDecision(action="answer", reason="local_or_transform")
    if _contains_any(raw, _SUBJECTIVE):
        return SearchDecision(action="answer", reason="subjective")
    if _contains_any(raw, _CURRENT):
        return SearchDecision(action="search", reason="current", query=query)
    if _contains_any(raw, _VOLATILE):
        return SearchDecision(action="search", reason="volatile", query=query)
    if _contains_any(raw, _HIGH_RISK_METRIC):
        return SearchDecision(action="search", reason="high_risk_metric", query=query)
    if _contains_any(raw, _EXTERNAL_FACT):
        return SearchDecision(action="search", reason="external_fact", query=query)
    if _contains_any(raw, _STABLE):
        return SearchDecision(action="answer", reason="stable_knowledge")
    return SearchDecision(action="answer", reason="no_search_signal")


class SearchService:
    """Sanitize queries and cache successful provider responses in memory."""

    def __init__(
        self,
        provider: SearchProvider,
        *,
        cache_ttl_seconds: float = 600.0,
        max_cache_entries: int = 128,
        now_fn=time.monotonic,
    ) -> None:
        self._provider = provider
        self._cache_ttl_seconds = max(0.0, float(cache_ttl_seconds))
        self._max_cache_entries = max(1, int(max_cache_entries))
        self._now_fn = now_fn
        self._cache: dict[tuple[str, int, str], tuple[float, SearchResponse]] = {}
        self._lock = threading.Lock()
        self._inflight: dict[tuple[str, int, str], _InFlightSearch] = {}

    def search(self, request: SearchRequest) -> SearchResponse:
        clean_query = sanitize_search_query(request.query)
        if not clean_query:
            return SearchResponse(ok=False, error_type="empty_sanitized_query")
        clean_request = SearchRequest(
            query=clean_query,
            max_results=max(1, min(10, int(request.max_results or 1))),
            category=normalize_search_category(request.category),
        )
        key = (clean_request.query.casefold(), clean_request.max_results, clean_request.category)
        now = float(self._now_fn())
        with self._lock:
            cached = self._cache.get(key)
            if cached is not None:
                expires_at, response = cached
                if now < expires_at:
                    return replace(response, cached=True)
                self._cache.pop(key, None)
            flight = self._inflight.get(key)
            if flight is None:
                flight = _InFlightSearch(event=threading.Event())
                self._inflight[key] = flight
                owner = True
            else:
                flight.waiters += 1
                owner = False

        if not owner:
            flight.event.wait()
            with self._lock:
                response = flight.response or SearchResponse(ok=False, error_type="internal_error")
                flight.waiters -= 1
                if flight.waiters == 0 and self._inflight.get(key) is flight:
                    self._inflight.pop(key, None)
            return replace(response, cached=response.ok)

        try:
            response = self._provider.search(clean_request)
        except Exception:
            response = SearchResponse(ok=False, error_type="internal_error")
        if not isinstance(response, SearchResponse):
            response = SearchResponse(ok=False, error_type="internal_error")
        elif response.ok and not response.results:
            response = SearchResponse(ok=False, error_type="empty_results")
        with self._lock:
            if response.ok and self._cache_ttl_seconds > 0:
                if len(self._cache) >= self._max_cache_entries:
                    oldest_key = min(self._cache, key=lambda item: self._cache[item][0])
                    self._cache.pop(oldest_key, None)
                completed_at = float(self._now_fn())
                self._cache[key] = (
                    completed_at + self._cache_ttl_seconds,
                    replace(response, cached=False),
                )
            flight.response = response
            flight.event.set()
            if flight.waiters == 0 and self._inflight.get(key) is flight:
                self._inflight.pop(key, None)
        return response

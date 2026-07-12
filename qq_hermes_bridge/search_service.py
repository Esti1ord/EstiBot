"""Provider-neutral web-search contracts, policy, privacy, and caching."""
from __future__ import annotations

import math
import re
import threading
import time
from collections import Counter
from concurrent.futures import Future, ThreadPoolExecutor, wait
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Callable, Iterable, Literal, Protocol, Sequence
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


SearchAction = Literal["answer", "search", "clarify"]
SearchStageOutcome = Literal["skipped", "ok", "failed", "timeout", "cache_hit"]
SearchStopReason = Literal[
    "sufficient", "qualified", "insufficient", "conflicting", "failed",
    "disabled", "no_search", "budget_exhausted",
]

SAFE_SEARCH_ERROR_TYPES = frozenset({
    "authentication_required",
    "disabled",
    "empty_results",
    "empty_sanitized_query",
    "http_error",
    "http_status",
    "internal_error",
    "invalid_api_key_env",
    "invalid_endpoint",
    "invalid_json",
    "invalid_response",
    "missing_api_key",
    "missing_endpoint",
    "quota_exceeded",
    "rate_limited",
    "rpc_error",
    "search_failed",
    "timeout",
    "tool_error",
    "unsupported_provider",
})


def safe_search_error_type(value: object, *, default: str = "internal_error") -> str:
    normalized = str(value or "").strip().lower()
    return normalized if normalized in SAFE_SEARCH_ERROR_TYPES else default


@dataclass(frozen=True)
class SearchRequest:
    query: str
    max_results: int = 5
    category: str = "general"
    timeout_seconds: float | None = None


@dataclass(frozen=True)
class SearchEvidence:
    title: str
    url: str
    snippet: str
    source: str = ""
    published_at: str = ""
    # Retrieval provenance is intentionally internal-only. It is excluded from
    # repr/equality so diagnostics and ordinary response formatting cannot leak
    # provider topology or ranking machinery by accident.
    provider_ids: tuple[str, ...] = field(default=(), repr=False, compare=False)
    provider_rank: int = field(default=0, repr=False, compare=False)
    page_excerpt: str = field(default="", repr=False, compare=False)
    page_fetched: bool = field(default=False, repr=False, compare=False)
    # Set only by SearchPlan execution when this candidate was returned by a
    # query pinned to the target event date. Provider-supplied values are
    # overwritten before assessment.
    date_pinned_retrieval: bool = field(default=False, repr=False, compare=False)
    # Computed by the bridge after ranking from URL/query structure. Providers
    # cannot promote themselves by supplying a display ``source`` label (or by
    # constructing an evidence object with this flag set): every ranking pass
    # overwrites it.
    original_source: bool = field(default=False, repr=False, compare=False)


@dataclass(frozen=True)
class SearchResponse:
    ok: bool
    results: tuple[SearchEvidence, ...] = ()
    error_type: str = ""
    cached: bool = False
    stage_summary: "SearchStageSummary" = field(
        default_factory=lambda: SearchStageSummary(), repr=False, compare=False,
    )


@dataclass(frozen=True, repr=False)
class SearchStageSummary:
    """Content-free v1 execution counters; never render this into prompts/replies."""

    primary_attempts: int = 0
    primary_outcome: SearchStageOutcome = "skipped"
    assist_attempts: int = 0
    assist_outcome: SearchStageOutcome = "skipped"
    fallback_attempts: int = 0
    fallback_outcome: SearchStageOutcome = "skipped"
    page_fetch_attempts: int = 0
    page_fetch_outcome: SearchStageOutcome = "skipped"
    followup_attempts: int = 0
    followup_outcome: SearchStageOutcome = "skipped"
    tavily_basic_credit_equivalent_attempts: int = 0
    stop_reason: SearchStopReason = "failed"


def _stage_outcome(response: SearchResponse | None) -> SearchStageOutcome:
    if response is None:
        return "timeout"
    if response.cached:
        return "cache_hit"
    if response.ok and response.results:
        return "ok"
    if response.error_type == "timeout":
        return "timeout"
    return "failed"


def _combined_outcome(
    outcomes: Iterable[SearchStageOutcome],
    *,
    attempts: int,
) -> SearchStageOutcome:
    values = tuple(outcomes)
    if attempts <= 0:
        return "cache_hit" if "cache_hit" in values else "skipped"
    if "ok" in values:
        return "ok"
    if "timeout" in values:
        return "timeout"
    return "failed"


def merge_stage_summaries(summaries: Iterable[SearchStageSummary]) -> SearchStageSummary:
    values = tuple(summary for summary in summaries if isinstance(summary, SearchStageSummary))
    if not values:
        return SearchStageSummary()
    counts = {
        "primary": sum(item.primary_attempts for item in values),
        "assist": sum(item.assist_attempts for item in values),
        "fallback": sum(item.fallback_attempts for item in values),
        "page_fetch": sum(item.page_fetch_attempts for item in values),
        "followup": sum(item.followup_attempts for item in values),
    }
    return SearchStageSummary(
        primary_attempts=counts["primary"],
        primary_outcome=_combined_outcome((item.primary_outcome for item in values), attempts=counts["primary"]),
        assist_attempts=counts["assist"],
        assist_outcome=_combined_outcome((item.assist_outcome for item in values), attempts=counts["assist"]),
        fallback_attempts=counts["fallback"],
        fallback_outcome=_combined_outcome((item.fallback_outcome for item in values), attempts=counts["fallback"]),
        page_fetch_attempts=counts["page_fetch"],
        page_fetch_outcome=_combined_outcome((item.page_fetch_outcome for item in values), attempts=counts["page_fetch"]),
        followup_attempts=counts["followup"],
        followup_outcome=_combined_outcome((item.followup_outcome for item in values), attempts=counts["followup"]),
        tavily_basic_credit_equivalent_attempts=sum(
            item.tavily_basic_credit_equivalent_attempts for item in values
        ),
        stop_reason=values[-1].stop_reason,
    )


def _cached_stage_summary(summary: SearchStageSummary) -> SearchStageSummary:
    return SearchStageSummary(
        primary_outcome="cache_hit" if summary.primary_attempts else "skipped",
        assist_outcome="cache_hit" if summary.assist_attempts else "skipped",
        fallback_outcome="cache_hit" if summary.fallback_attempts else "skipped",
        stop_reason=summary.stop_reason,
    )


@dataclass(frozen=True)
class SearchDecision:
    action: SearchAction
    reason: str
    query: str = ""


@dataclass(frozen=True)
class SearchPlan:
    """A bounded, provider-neutral plan derived only from user-authored text."""

    decision: SearchDecision
    queries: tuple[str, ...] = ()
    max_results: int = 5
    candidate_results: int = 20
    category: str = "general"
    total_budget_seconds: float = 8.0


@dataclass(frozen=True)
class SearchPlanResult:
    response: SearchResponse
    planned_query_count: int
    completed_query_count: int
    successful_query_count: int
    timed_out: bool = False
    assessment: "EvidenceAssessment | None" = None
    followup_attempted: bool = False
    stage_summary: SearchStageSummary = field(
        default_factory=SearchStageSummary, repr=False, compare=False,
    )


EvidenceStatus = Literal["sufficient", "qualified", "insufficient", "conflicting"]


@dataclass(frozen=True)
class EvidenceAssessment:
    """Low-cardinality evidence gate; it never stores claims or page text."""

    status: EvidenceStatus
    reason: str
    independent_source_count: int = 0
    recent_source_count: int = 0
    original_source_count: int = 0


class SearchProvider(Protocol):
    name: str

    def search(self, request: SearchRequest) -> SearchResponse: ...


class EnsembleSearchProvider:
    """Fan out one sanitized request across configured providers.

    Providers share one request deadline. Results are intentionally left
    unranked here: all query/provider candidates are ranked together after the
    complete SearchPlan has returned.
    """

    name = "ensemble"

    def __init__(self, providers: Sequence[SearchProvider]) -> None:
        unique: list[SearchProvider] = []
        seen_identities: set[object] = set()
        for provider in providers:
            if provider is None:
                continue
            identity = getattr(provider, "identity", None)
            try:
                duplicate = identity is not None and identity in seen_identities
            except TypeError:
                duplicate = False
                identity = None
            if duplicate:
                continue
            if identity is not None:
                seen_identities.add(identity)
            unique.append(provider)
        self._providers = tuple(unique)

    @property
    def provider_count(self) -> int:
        return len(self._providers)

    def runtime_health_for_route(self, route: object) -> str:
        for provider in self._providers:
            if getattr(provider, "route_config", None) == route:
                health = str(getattr(provider, "runtime_health", "unknown") or "unknown")
                return health if health in {
                    "unknown", "available", "unavailable", "authentication_required",
                } else "unknown"
        return "unknown"

    def search(self, request: SearchRequest) -> SearchResponse:
        if not self._providers:
            return SearchResponse(ok=False, error_type="unsupported_provider")
        budget = _bounded_request_timeout(request.timeout_seconds)
        deadline = time.monotonic() + budget

        def call_provider(provider: SearchProvider) -> SearchResponse:
            remaining = max(0.001, deadline - time.monotonic())
            bounded_request = replace(request, timeout_seconds=remaining)
            try:
                response = provider.search(bounded_request)
            except Exception:
                return SearchResponse(ok=False, error_type="internal_error")
            if not isinstance(response, SearchResponse):
                return SearchResponse(ok=False, error_type="internal_error")
            if response.ok and not response.results:
                return SearchResponse(ok=False, error_type="empty_results")
            return response

        futures: list[Future[SearchResponse]] = []
        with ThreadPoolExecutor(
            max_workers=len(self._providers),
            thread_name_prefix="web-search-provider",
        ) as executor:
            futures = [executor.submit(call_provider, provider) for provider in self._providers]
            done, not_done = wait(futures, timeout=budget)
            for future in not_done:
                future.cancel()

        responses: list[SearchResponse | None] = []
        for future in futures:
            if future not in done or future.cancelled():
                responses.append(None)
                continue
            try:
                responses.append(future.result())
            except Exception:
                responses.append(SearchResponse(ok=False, error_type="internal_error"))

        merged: list[SearchEvidence] = []
        all_cached = True
        candidate_limit = min(50, max(1, int(request.max_results or 1)) * len(self._providers))
        for provider, response in zip(self._providers, responses):
            if response is None or not response.ok:
                continue
            all_cached = all_cached and response.cached
            provider_id = _safe_provider_id(getattr(provider, "name", "unknown"))
            for rank, item in enumerate(response.results, start=1):
                if not isinstance(item, SearchEvidence):
                    continue
                provenance = tuple(dict.fromkeys((*item.provider_ids, provider_id)))
                merged.append(replace(
                    item,
                    provider_ids=provenance,
                    provider_rank=item.provider_rank or rank,
                ))
                if len(merged) >= candidate_limit:
                    break
            if len(merged) >= candidate_limit:
                break
        if merged:
            return SearchResponse(ok=True, results=tuple(merged), cached=all_cached)
        timed_out = any(response is None or response.error_type == "timeout" for response in responses)
        error_type = "timeout" if timed_out else next(
            (response.error_type for response in responses if response is not None and response.error_type),
            "empty_results",
        )
        return SearchResponse(ok=False, error_type=error_type)


class TieredSearchProvider:
    """Run primary and assist together, reserving fallback for total misses."""

    name = "tiered"

    def __init__(
        self,
        primary: SearchProvider | None,
        assist: SearchProvider | None = None,
        fallback: SearchProvider | None = None,
        *,
        assist_max_results: int = 8,
    ) -> None:
        seen: set[object] = set()

        def unique(provider: SearchProvider | None) -> SearchProvider | None:
            if provider is None:
                return None
            identity = getattr(provider, "identity", None)
            try:
                if identity is not None and identity in seen:
                    return None
                if identity is not None:
                    seen.add(identity)
            except TypeError:
                pass
            return provider

        self._primary = unique(primary)
        self._assist = unique(assist)
        self._fallback = unique(fallback)
        self._assist_max_results = max(1, min(20, int(assist_max_results or 1)))

    @property
    def provider_count(self) -> int:
        return sum(provider is not None for provider in (
            self._primary, self._assist, self._fallback,
        ))

    def runtime_health_for_route(self, route: object) -> str:
        for provider in (self._primary, self._assist, self._fallback):
            if provider is not None and getattr(provider, "route_config", None) == route:
                health = str(getattr(provider, "runtime_health", "unknown") or "unknown")
                return health if health in {
                    "unknown", "available", "unavailable", "authentication_required",
                } else "unknown"
        return "unknown"

    @staticmethod
    def _call(
        provider: SearchProvider,
        request: SearchRequest,
        deadline: float,
        max_results: int,
    ) -> SearchResponse:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return SearchResponse(ok=False, error_type="timeout")
        bounded = replace(
            request,
            timeout_seconds=max(0.001, remaining),
            max_results=max(1, max_results),
        )
        try:
            response = provider.search(bounded)
        except Exception:
            return SearchResponse(ok=False, error_type="internal_error")
        if not isinstance(response, SearchResponse):
            return SearchResponse(ok=False, error_type="internal_error")
        if response.ok and not response.results:
            return SearchResponse(ok=False, error_type="empty_results")
        return response

    @staticmethod
    def _merge(
        calls: Sequence[tuple[SearchProvider, SearchResponse]],
    ) -> SearchResponse | None:
        merged: list[SearchEvidence] = []
        all_cached = True
        for provider, response in calls:
            if not response.ok:
                continue
            all_cached = all_cached and response.cached
            provider_id = _safe_provider_id(getattr(provider, "name", "unknown"))
            for rank, item in enumerate(response.results, start=1):
                if not isinstance(item, SearchEvidence):
                    continue
                merged.append(replace(
                    item,
                    provider_ids=tuple(dict.fromkeys((*item.provider_ids, provider_id))),
                    provider_rank=item.provider_rank or rank,
                ))
        if not merged:
            return None
        return SearchResponse(ok=True, results=tuple(merged), cached=all_cached)

    def search(self, request: SearchRequest) -> SearchResponse:
        active = tuple(provider for provider in (self._primary, self._assist) if provider is not None)
        if not active and self._fallback is None:
            return SearchResponse(ok=False, error_type="unsupported_provider")
        budget = _bounded_request_timeout(request.timeout_seconds)
        deadline = time.monotonic() + budget
        calls: list[tuple[SearchProvider, SearchResponse]] = []
        if active:
            with ThreadPoolExecutor(
                max_workers=len(active), thread_name_prefix="web-search-tier",
            ) as executor:
                futures: list[tuple[SearchProvider, Future[SearchResponse]]] = []
                for provider in active:
                    max_results = (
                        self._assist_max_results
                        if provider is self._assist
                        else max(1, int(request.max_results or 1))
                    )
                    futures.append((
                        provider,
                        executor.submit(self._call, provider, request, deadline, max_results),
                    ))
                remaining = max(0.0, deadline - time.monotonic())
                done, not_done = wait([future for _, future in futures], timeout=remaining)
                for future in not_done:
                    future.cancel()
            for provider, future in futures:
                if future not in done or future.cancelled():
                    late_summary = SearchStageSummary()
                    if future.done() and not future.cancelled():
                        try:
                            late_response = future.result()
                        except Exception:
                            late_response = None
                        if isinstance(late_response, SearchResponse):
                            late_summary = late_response.stage_summary
                    calls.append((provider, SearchResponse(
                        ok=False,
                        error_type="timeout",
                        stage_summary=late_summary,
                    )))
                else:
                    try:
                        calls.append((provider, future.result()))
                    except Exception:
                        calls.append((provider, SearchResponse(ok=False, error_type="internal_error")))
        primary_response = next((response for provider, response in calls if provider is self._primary), None)
        assist_response = next((response for provider, response in calls if provider is self._assist), None)
        primary_attempts = 1 if self._primary is not None else 0
        assist_attempts = 1 if self._assist is not None else 0
        stage_summary = SearchStageSummary(
            primary_attempts=primary_attempts,
            primary_outcome=_stage_outcome(primary_response) if primary_attempts else "skipped",
            assist_attempts=assist_attempts,
            assist_outcome=_stage_outcome(assist_response) if assist_attempts else "skipped",
            tavily_basic_credit_equivalent_attempts=sum(
                response.stage_summary.tavily_basic_credit_equivalent_attempts
                for _, response in calls
            ),
        )
        merged = self._merge(calls)
        if merged is not None:
            return replace(merged, stage_summary=stage_summary)
        if self._fallback is not None and deadline > time.monotonic():
            fallback_response = self._call(
                self._fallback,
                request,
                deadline,
                max(1, int(request.max_results or 1)),
            )
            stage_summary = replace(
                stage_summary,
                fallback_attempts=1,
                fallback_outcome=_stage_outcome(fallback_response),
                tavily_basic_credit_equivalent_attempts=(
                    stage_summary.tavily_basic_credit_equivalent_attempts
                    + fallback_response.stage_summary.tavily_basic_credit_equivalent_attempts
                ),
            )
            merged = self._merge(((self._fallback, fallback_response),))
            if merged is not None:
                return replace(merged, stage_summary=stage_summary)
            calls.append((self._fallback, fallback_response))
        timed_out = deadline <= time.monotonic() or any(
            response.error_type == "timeout" for _, response in calls
        )
        error_type = "timeout" if timed_out else next(
            (response.error_type for _, response in calls if response.error_type),
            "empty_results",
        )
        return SearchResponse(ok=False, error_type=error_type, stage_summary=stage_summary)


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
_PUBLIC_DATE_RE = re.compile(r"(?<!\d)(?:19|20|21)\d{2}(?:[-/.年]\d{1,2}(?:[-/.月]\d{1,2}日?)?)?(?!\d)")
_LATIN_ENTITY_RE = re.compile(
    r"(?<![@A-Za-z0-9_])([A-Za-z][A-Za-z0-9.+_-]{1,31})(?![@A-Za-z0-9_])"
)
_LATIN_ENTITY_STOPWORDS = frozenset({
    "and", "for", "from", "latest", "look", "news", "official", "search", "the", "today", "up",
})
_TRACKING_QUERY_KEYS = frozenset({
    "dclid",
    "fbclid",
    "gclid",
    "igshid",
    "mc_cid",
    "mc_eid",
    "msclkid",
    "ref",
    "ref_src",
    "spm",
    "vero_id",
    "yclid",
})
_RELATIVE_DATE_OFFSETS = (
    ("大后天", 3),
    ("后天", 2),
    ("明天", 1),
    ("今天", 0),
    ("今日", 0),
    ("昨天", -1),
    ("前天", -2),
)
_IMPRECISE_RELATIVE_DATES = (
    "上周",
    "下周",
    "上个月",
    "下个月",
    "去年",
    "明年",
)
_WORD_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+_-]{1,31}")
_CJK_RUN_RE = re.compile(r"[\u3400-\u9fff]{2,}")
_DATE_PREFIX_RE = re.compile(r"(?<!\d)((?:19|20|21)\d{2})[-/.年](\d{1,2})(?:[-/.月](\d{1,2}))?")
_EXPLICIT_DAY_DATE_RE = re.compile(
    r"(?<!\d)((?:19|20|21)\d{2})[-/.年](0?[1-9]|1[0-2])[-/.月](0?[1-9]|[12]\d|3[01])日?(?!\d)"
)
_COMPACT_DAY_DATE_RE = re.compile(
    r"(?<!\d)((?:19|20|21)\d{2})(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])(?!\d)"
)
_MONTH_DAY_RE = re.compile(
    r"(?<!\d)(?:(0?[1-9]|1[0-2])月(0?[1-9]|[12]\d|3[01])日?|(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01]))(?!\d)"
)
_ORIGINAL_PATH_MARKERS = (
    "/announcement", "/blog/", "/docs/", "/news/", "/press/", "/release", "/report", "/statistics",
)
_AGGREGATION_MARKERS = (
    "aggregator", "/amp/", "/search", "/tag/", "/topic/", "转载", "汇总", "聚合",
)
_PROVIDER_ID_RE = re.compile(r"^[a-z][a-z0-9_-]{0,31}$")


def _safe_provider_id(value: object) -> str:
    normalized = str(value or "unknown").strip().lower()
    return normalized if _PROVIDER_ID_RE.fullmatch(normalized) else "unknown"


def _bounded_request_timeout(value: object) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        parsed = 8.0
    if not math.isfinite(parsed):
        parsed = 8.0
    return max(0.001, min(60.0, parsed))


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
_EXPLICIT_SEARCH_PREFIX_RE = re.compile(
    r"(?i)^\s*(?:(?:请|麻烦你?)\s*)?(?:帮我\s*)?"
    r"(?:搜(?:索)?(?:一下)?|查(?:一下|查)?|联网(?:查(?:一下)?)?|上网查(?:一下)?|look\s+up|search\s+for)"
    r"[\s，,:：-]*"
)
_CURRENT = ("最新", "现在", "目前", "今天", "今日", "刚刚", "实时", "最近", "current", "latest", "today", "right now")
_VOLATILE = ("天气", "气温", "股价", "价格", "汇率", "比分", "赛果", "新闻", "政策", "法规", "版本", "航班", "库存", "票房", "选举", "发布会")
_EXTERNAL_FACT = ("官宣", "官网", "官方消息", "有没有报道", "新闻报道", "资料来源", "出处", "是真的吗", "事实核查", "谁发布的", "哪家公司")
_HIGH_RISK_METRIC = ("流水", "营收", "收入", "市值", "增长率", "排名", "规模", "用户数", "销量", "市场份额", "观看量", "下载量", "revenue", "market cap", "growth rate")
_AMBIGUOUS_ENTITY = ("同名", "到底是哪个", "具体是哪个", "是哪家公司", "哪个版本", "全称", "是指哪个")
_LOCAL_OR_TRANSFORM = ("刚才群里", "群聊里", "这段话", "上文", "根据上下文", "这张图", "总结", "改写", "润色", "翻译", "续写", "解释我发的")
_SUBJECTIVE = ("你觉得", "你怎么看", "吐槽", "评价一下", "主观", "推荐个", "聊聊")
_STABLE = ("怎么算", "证明", "定义", "什么是递归", "解释概念", "写代码", "函数", "语法", "1+1", "为什么天空")
_EVENT_SCHEDULE = (
    "赛程", "对阵", "谁打谁", "决赛", "半决赛", "总决赛", "比赛时间", "开赛时间",
    "matchup", "schedule", "fixture", "final", "semifinal",
)
_ELLIPTICAL_FOLLOWUP_RE = re.compile(
    r"(?i)^\s*(?:那|那么|所以)?\s*(?:今天|今日|明天|后天|昨天|现在|目前|最新|当晚|晚上|下午|上午)"
    r"\s*(?:的|那场|比赛|赛程|对阵)?\s*(?:呢|呐|啊|呀|怎么样|是什么|谁打谁|有吗)?[？?。！!\s]*$"
)


def _contains_any(text: str, markers: tuple[str, ...]) -> bool:
    lowered = text.casefold()
    return any(marker.casefold() in lowered for marker in markers)


def _explicit_search_subject(query: str) -> str:
    match = _EXPLICIT_SEARCH_PREFIX_RE.match(query)
    if match is None:
        return query
    return sanitize_search_query(query[match.end():])


def decide_search(text: object) -> SearchDecision:
    if not isinstance(text, str):
        return SearchDecision(action="clarify", reason="invalid_input")
    raw = text.strip()
    query = sanitize_search_query(raw)
    if not raw:
        return SearchDecision(action="clarify", reason="empty_input")
    if _contains_any(raw, _LOCAL_OR_TRANSFORM):
        return SearchDecision(action="answer", reason="local_or_transform")
    if _contains_any(raw, _EXPLICIT_SEARCH):
        subject = _explicit_search_subject(query) if query else ""
        if subject and _contains_any(subject, _HIGH_RISK_METRIC):
            return SearchDecision(action="search", reason="high_risk_metric", query=subject)
        return SearchDecision(
            action="search" if subject else "clarify",
            reason="event_schedule" if _contains_any(subject, _EVENT_SCHEDULE) else "explicit_search",
            query=subject,
        )
    if _contains_any(raw, _SUBJECTIVE):
        return SearchDecision(action="answer", reason="subjective")
    # Exact changing metrics need the stricter corroboration gate even when
    # the same question also says "latest" or "current".
    if _contains_any(raw, _HIGH_RISK_METRIC):
        return SearchDecision(action="search", reason="high_risk_metric", query=query)
    if _contains_any(raw, _EVENT_SCHEDULE):
        return SearchDecision(action="search", reason="event_schedule", query=query)
    if _contains_any(raw, _CURRENT):
        return SearchDecision(action="search", reason="current", query=query)
    if _contains_any(raw, _VOLATILE):
        return SearchDecision(action="search", reason="volatile", query=query)
    if _contains_any(raw, _EXTERNAL_FACT):
        return SearchDecision(action="search", reason="external_fact", query=query)
    if _contains_any(raw, _STABLE):
        return SearchDecision(action="answer", reason="stable_knowledge")
    return SearchDecision(action="answer", reason="no_search_signal")


def _append_complementary_query(queries: list[str], value: object, *, max_queries: int) -> None:
    query = sanitize_search_query(value)
    if not query:
        return
    folded = query.casefold()
    if any(existing.casefold() == folded for existing in queries):
        return
    if len(queries) < max_queries:
        queries.append(query)


def _expanded_query(base: str, suffix: str) -> str:
    clean_suffix = sanitize_search_query(suffix, max_chars=80)
    if not clean_suffix:
        return sanitize_search_query(base)
    base_budget = max(1, 200 - len(clean_suffix) - 1)
    return sanitize_search_query(f"{sanitize_search_query(base, max_chars=base_budget)} {clean_suffix}")


def _bounded_plan_results(value: object) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = 5
    return max(1, min(10, parsed))


def _bounded_candidate_results(value: object) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = 20
    return max(10, min(50, parsed))


def is_elliptical_search_followup(value: object) -> bool:
    query = sanitize_search_query(value, max_chars=80)
    return bool(query and len(query) <= 24 and _ELLIPTICAL_FOLLOWUP_RE.fullmatch(query))


class SearchSubjectMemory:
    """Short-lived, process-local sanitized subject memory scoped by caller key."""

    def __init__(
        self,
        *,
        ttl_seconds: float = 300.0,
        max_entries: int = 512,
        now_fn=time.monotonic,
        today_fn=date.today,
    ) -> None:
        self._ttl_seconds = max(1.0, min(1800.0, float(ttl_seconds)))
        self._max_entries = max(1, min(4096, int(max_entries)))
        self._now_fn = now_fn
        self._today_fn = today_fn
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

    def resolve(self, group_key: object, user_key: object, text: object) -> tuple[str, bool]:
        current = sanitize_search_query(text)
        key = self._key(group_key, user_key)
        if key is None:
            return current, False
        if not current or not is_elliptical_search_followup(current):
            return current, False
        now = float(self._now_fn())
        with self._lock:
            self._prune_locked(now)
            stored = self._items.get(key)
            if stored is None:
                return current, False
            stored_at, subject = stored
        suffix = "最新"
        current_date = self._today_fn()
        for marker, offset_days in _RELATIVE_DATE_OFFSETS:
            if marker in current:
                suffix = (current_date + timedelta(days=offset_days)).isoformat()
                break
        time_of_day = next((marker for marker in ("当晚", "晚上", "下午", "上午") if marker in current), "")
        if time_of_day:
            suffix = sanitize_search_query(f"{suffix} {time_of_day}", max_chars=40)
        resolved = sanitize_search_query(f"{subject} {suffix}")
        return (resolved, True) if resolved else (current, False)

    def remember(self, group_key: object, user_key: object, text: object) -> bool:
        key = self._key(group_key, user_key)
        if key is None:
            return False
        decision = decide_search(text)
        subject = sanitize_search_query(decision.query, max_chars=160)
        now = float(self._now_fn())
        with self._lock:
            self._prune_locked(now)
            # A non-search turn breaks conversational continuity, preventing a
            # later short phrase from inheriting a stale, unrelated subject.
            if decision.action != "search" or not subject or is_elliptical_search_followup(subject):
                self._items.pop(key, None)
                return False
            if key not in self._items and len(self._items) >= self._max_entries:
                oldest_key = min(self._items, key=lambda item: self._items[item][0])
                self._items.pop(oldest_key, None)
            self._items[key] = (now, subject)
        return True


def _bounded_plan_budget(value: object) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        parsed = 8.0
    if not math.isfinite(parsed):
        parsed = 8.0
    return max(0.1, min(60.0, parsed))


def _latin_public_entity(query: str) -> str:
    if "@" in query:
        return ""
    for match in _LATIN_ENTITY_RE.finditer(query):
        candidate = match.group(1)
        if candidate.casefold() not in _LATIN_ENTITY_STOPWORDS:
            return candidate
    return ""


def _query_target_date_text(raw: str, base: str, *, current_date: date) -> str:
    explicit = _EXPLICIT_DAY_DATE_RE.search(base) or _COMPACT_DAY_DATE_RE.search(base)
    if explicit is not None:
        try:
            return date(*(int(part) for part in explicit.groups())).isoformat()
        except ValueError:
            return ""
    month_day = _MONTH_DAY_RE.search(base)
    if month_day is not None:
        years = {int(value) for value in re.findall(r"(?<!\d)((?:19|20|21)\d{2})(?!\d)", base)}
        year = next(iter(years)) if len(years) == 1 else current_date.year
        try:
            month = int(month_day.group(1) or month_day.group(3))
            day = int(month_day.group(2) or month_day.group(4))
            return date(year, month, day).isoformat()
        except ValueError:
            return ""
    for marker, offset_days in _RELATIVE_DATE_OFFSETS:
        if marker in raw:
            return (current_date + timedelta(days=offset_days)).isoformat()
    if _contains_any(raw, _IMPRECISE_RELATIVE_DATES):
        return ""
    return current_date.isoformat()


def _current_query_suffix(raw: str, base: str, *, current_date: date) -> str:
    if _EXPLICIT_DAY_DATE_RE.search(base) or _COMPACT_DAY_DATE_RE.search(base) or _MONTH_DAY_RE.search(base):
        return "最新"
    target_date = _query_target_date_text(raw, base, current_date=current_date)
    return f"{target_date} 最新" if target_date else ""


_ENGLISH_MONTH_NAMES = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)


def _english_event_date_text(value: object) -> str:
    try:
        parsed = date.fromisoformat(str(value or ""))
    except ValueError:
        return ""
    return f"{_ENGLISH_MONTH_NAMES[parsed.month - 1]} {parsed.day} {parsed.year}"


def build_search_plan(
    text: object,
    *,
    max_results: int = 5,
    candidate_results: int = 20,
    total_budget_seconds: float = 8.0,
    today: date | None = None,
) -> SearchPlan:
    """Build one to four conservative recall queries without chat context.

    Query expansion is intentionally deterministic. It never invents an entity or
    forwards a prompt/context object, and every derived query passes through the
    same privacy sanitizer as a direct provider request.
    """
    decision = decide_search(text)
    bounded_results = _bounded_plan_results(max_results)
    bounded_candidates = _bounded_candidate_results(candidate_results)
    budget = _bounded_plan_budget(total_budget_seconds)
    if decision.action != "search" or not decision.query:
        return SearchPlan(
            decision=decision,
            max_results=bounded_results,
            candidate_results=bounded_candidates,
            total_budget_seconds=budget,
        )

    base = sanitize_search_query(decision.query)
    queries: list[str] = []
    _append_complementary_query(queries, base, max_queries=4)
    raw = str(text or "")
    event_schedule = decision.reason == "event_schedule" or _contains_any(raw, _EVENT_SCHEDULE)
    has_current_signal = _contains_any(raw, _CURRENT) or _contains_any(raw, _VOLATILE) or event_schedule
    wants_official = decision.reason in {"external_fact", "high_risk_metric"} or _contains_any(
        raw, ("官方", "官网", "官宣", "出处", "谁发布的")
    )
    if event_schedule:
        current_date = today or date.today()
        current_suffix = _current_query_suffix(raw, base, current_date=current_date)
        if current_suffix:
            _append_complementary_query(queries, _expanded_query(base, current_suffix), max_queries=4)
        _append_complementary_query(queries, _expanded_query(base, "官方 赛程 对阵"), max_queries=4)
    elif wants_official:
        _append_complementary_query(queries, _expanded_query(base, "官方 原始来源"), max_queries=4)
    if _contains_any(raw, _AMBIGUOUS_ENTITY):
        _append_complementary_query(queries, _expanded_query(base, "全称 官方"), max_queries=4)
    if has_current_signal and not event_schedule:
        current_date = today or date.today()
        current_suffix = _current_query_suffix(raw, base, current_date=current_date)
        if current_suffix:
            _append_complementary_query(queries, _expanded_query(base, current_suffix), max_queries=4)
    if decision.reason == "high_risk_metric":
        _append_complementary_query(queries, _expanded_query(base, "官方数据 统计口径"), max_queries=4)

    latin_entity = _latin_public_entity(base)
    if latin_entity and (has_current_signal or wants_official or decision.reason == "high_risk_metric"):
        year = (today or date.today()).year
        if event_schedule:
            english_terms = "final matchup schedule official"
        else:
            english_terms = "official data methodology" if decision.reason == "high_risk_metric" else "official latest news"
        if event_schedule:
            target_date = _query_target_date_text(raw, base, current_date=today or date.today())
            english_time = _english_event_date_text(target_date) or str(year)
        else:
            english_time = str(year)
        _append_complementary_query(queries, f"{latin_entity} {english_terms} {english_time}", max_queries=4)

    category = "news" if _contains_any(raw, ("新闻", "报道", "官宣", "发布会", "news")) else "general"
    return SearchPlan(
        decision=replace(decision, query=base),
        queries=tuple(queries[:4]),
        max_results=bounded_results,
        candidate_results=bounded_candidates,
        category=category,
        total_budget_seconds=budget,
    )


def _evidence_dedupe_key(item: SearchEvidence) -> tuple[str, ...]:
    try:
        parsed = urlsplit(str(item.url or "").strip())
        hostname = (parsed.hostname or "").casefold()
        if parsed.scheme.casefold() in {"http", "https"} and hostname:
            port = parsed.port
            netloc = hostname
            if port and not ((parsed.scheme.casefold() == "http" and port == 80) or (parsed.scheme.casefold() == "https" and port == 443)):
                netloc = f"{hostname}:{port}"
            path = parsed.path.rstrip("/") or "/"
            query = urlencode(sorted(
                (key, value)
                for key, value in parse_qsl(parsed.query, keep_blank_values=True)
                if key.casefold() not in _TRACKING_QUERY_KEYS and not key.casefold().startswith("utm_")
            ))
            normalized = urlunsplit((parsed.scheme.casefold(), netloc, path, query, ""))
            return ("url", normalized)
    except (TypeError, ValueError):
        pass
    return (
        "content",
        " ".join(str(item.title or "").split()).casefold(),
        " ".join(str(item.snippet or "").split()).casefold(),
    )


def _site_key(value: object) -> str:
    try:
        host = (urlsplit(str(value or "")).hostname or "").rstrip(".").casefold()
    except ValueError:
        return ""
    if host.startswith("www."):
        host = host[4:]
    labels = [label for label in host.split(".") if label]
    if len(labels) <= 2:
        return host
    common_second_level = {"ac", "co", "com", "edu", "gov", "net", "org"}
    if len(labels[-1]) == 2 and labels[-2] in common_second_level and len(labels) >= 3:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def _search_terms(value: object) -> set[str]:
    text = str(value or "").casefold()
    terms = {match.group(0) for match in _WORD_RE.finditer(text)}
    for run in _CJK_RUN_RE.findall(text):
        terms.update(run[index:index + 2] for index in range(len(run) - 1))
    return {term for term in terms if term not in {"一下", "帮我", "搜索", "最新", "官方", "新闻"}}


def _parse_published_date(value: object) -> date | None:
    raw = str(value or "").strip()[:80]
    if not raw:
        return None
    normalized = raw.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(normalized).date()
    except ValueError:
        pass
    try:
        parsed = parsedate_to_datetime(raw)
    except (TypeError, ValueError, OverflowError):
        parsed = None
    if parsed is not None:
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.date()
    match = _DATE_PREFIX_RE.search(raw)
    if match is None:
        return None
    try:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3) or 1))
    except ValueError:
        return None


def _query_year_for_month_day(plan: SearchPlan | None, today: date) -> int | None:
    if plan is None:
        return None
    years = {int(value) for value in re.findall(r"(?<!\d)((?:19|20|21)\d{2})(?!\d)", plan.decision.query)}
    if len(years) == 1:
        year = next(iter(years))
        return year if abs(year - today.year) <= 1 else None
    return today.year


def _evidence_published_date(
    item: SearchEvidence,
    *,
    plan: SearchPlan | None = None,
    today: date | None = None,
) -> date | None:
    explicit = _parse_published_date(item.published_at)
    if explicit is not None:
        return explicit
    # AnySearch Markdown commonly has no dedicated date field. Accept only a
    # complete calendar date from bounded evidence, never a bare year/version.
    text = " ".join(
        str(value or "") for value in (item.title, item.snippet, item.page_excerpt)
    )[:6000]
    match = _EXPLICIT_DAY_DATE_RE.search(text) or _COMPACT_DAY_DATE_RE.search(text)
    if match is None:
        current_date = today or date.today()
        year = _query_year_for_month_day(plan, current_date)
        month_day = _MONTH_DAY_RE.search(text)
        if month_day is None or year is None:
            return None
        try:
            month = month_day.group(1) or month_day.group(3)
            day = month_day.group(2) or month_day.group(4)
            inferred = date(year, int(month), int(day))
        except ValueError:
            return None
        # Without an explicit query year, accept only a date close enough to the
        # current question to avoid turning an archive month/day into fresh news.
        if not re.search(r"(?<!\d)(?:19|20|21)\d{2}(?!\d)", plan.decision.query if plan else ""):
            distance = (current_date - inferred).days
            if not -2 <= distance <= 45:
                return None
        return inferred
    try:
        return date(*(int(part) for part in match.groups()))
    except ValueError:
        return None


def _relevance_score(
    item: SearchEvidence,
    primary_terms: set[str],
    expansion_terms: set[str],
) -> float:
    if not primary_terms and not expansion_terms:
        return 0.5
    title_terms = _search_terms(item.title)
    snippet_terms = _search_terms(f"{item.snippet} {item.page_excerpt}")
    source_terms = _search_terms(_site_key(item.url).replace(".", " "))
    primary = primary_terms or expansion_terms
    expansion_only = expansion_terms - primary
    title_overlap = len(primary & title_terms) / len(primary)
    snippet_overlap = len(primary & snippet_terms) / len(primary)
    source_overlap = len(primary & source_terms) / len(primary)
    expansion_bonus = 0.0
    if expansion_only:
        combined_terms = title_terms | snippet_terms | source_terms
        expansion_bonus = 0.08 * len(expansion_only & combined_terms) / len(expansion_only)
    return min(
        1.0,
        0.65 * title_overlap + 0.25 * snippet_overlap + 0.10 * source_overlap + expansion_bonus,
    )


def _freshness_score(item: SearchEvidence, *, time_sensitive: bool, today: date, plan: SearchPlan | None = None) -> float:
    published = _evidence_published_date(item, plan=plan, today=today)
    if published is None:
        if plan is not None and plan.decision.reason == "event_schedule" and item.date_pinned_retrieval:
            text = " ".join(str(value or "") for value in (item.title, item.snippet, item.page_excerpt))[:3000]
            if _contains_any(text, _EVENT_SCHEDULE) and _MATCHUP_RE.search(text):
                return 0.9
        return 0.18 if time_sensitive else 0.55
    age_days = (today - published).days
    if age_days < -2:
        return 0.0
    age_days = max(0, age_days)
    if time_sensitive:
        if age_days <= 1:
            return 1.0
        if age_days <= 3:
            return 0.9
        if age_days <= 7:
            return 0.75
        if age_days <= 30:
            return 0.45
        if age_days <= 365:
            return 0.15
        return 0.05
    if age_days <= 30:
        return 1.0
    if age_days <= 365:
        return 0.85
    if age_days <= 365 * 5:
        return 0.65
    return 0.4


def _authority_score(item: SearchEvidence, query_terms: set[str]) -> float:
    try:
        parsed = urlsplit(item.url)
    except ValueError:
        return 0.0
    host = (parsed.hostname or "").casefold()
    if not host:
        return 0.0
    site = _site_key(item.url)
    score = 0.35
    if parsed.scheme.casefold() == "https":
        score += 0.08
    path = (parsed.path or "/").casefold()
    if any(marker in path for marker in _ORIGINAL_PATH_MARKERS):
        score += 0.20
    # Only the registrable site identity may match an entity. A hostname such as
    # openai.attacker.example must not gain authority from a spoofed subdomain.
    domain_terms = _search_terms(site.replace(".", " ").replace("-", " "))
    public_entity_terms = {term for term in query_terms if re.search(r"[a-z0-9]", term)}
    if public_entity_terms and domain_terms & public_entity_terms:
        score += 0.27
    combined = f"{host}{path} {item.title}".casefold()
    if any(marker in combined for marker in _AGGREGATION_MARKERS):
        score -= 0.22
    # Reserved institutional suffixes are a modest signal, never a shortcut
    # that can overcome poor relevance or stale evidence.
    if site.endswith(".gov") or site.endswith(".gov.cn") or site.endswith(".edu") or site.endswith(".edu.cn"):
        score += 0.10
    return max(0.0, min(1.0, score))


def _completeness_score(item: SearchEvidence) -> float:
    score = 0.0
    title = str(item.title or "").strip()
    snippet = f"{item.snippet or ''} {item.page_excerpt or ''}".strip()
    title_terms = _search_terms(title)
    snippet_terms = _search_terms(snippet)
    if title:
        score += 0.10
    if len(title_terms) >= 2:
        score += 0.15
    if snippet:
        score += 0.08
    # Reward distinct factual content, not raw character count. Repeated filler
    # therefore cannot look complete merely by being long.
    if len(snippet_terms) >= 5:
        score += 0.16
    if len(snippet_terms) >= 12:
        score += 0.16
    if _evidence_published_date(item) is not None:
        score += 0.20
    if _site_key(item.url):
        score += 0.15
    return min(1.0, score)


def _prefer_duplicate(left: SearchEvidence, right: SearchEvidence) -> SearchEvidence:
    left_quality = (_completeness_score(left), -max(0, left.provider_rank))
    right_quality = (_completeness_score(right), -max(0, right.provider_rank))
    if right_quality != left_quality:
        winner = right if right_quality > left_quality else left
    else:
        winner = min(
            (left, right),
            key=lambda item: (
                item.title.casefold(),
                item.snippet.casefold(),
                item.url.casefold(),
            ),
        )
    providers = tuple(dict.fromkeys((*left.provider_ids, *right.provider_ids)))
    ranks = [rank for rank in (left.provider_rank, right.provider_rank) if rank > 0]
    return replace(
        winner,
        provider_ids=providers,
        provider_rank=min(ranks) if ranks else 0,
        date_pinned_retrieval=left.date_pinned_retrieval or right.date_pinned_retrieval,
    )


def rank_search_evidence(
    evidence: Iterable[SearchEvidence],
    plan: SearchPlan,
    *,
    today: date | None = None,
) -> tuple[SearchEvidence, ...]:
    """Deduplicate and rank all plan candidates with stable domain diversity."""
    deduplicated: dict[tuple[str, ...], SearchEvidence] = {}
    first_seen: dict[tuple[str, ...], int] = {}
    for index, item in enumerate(evidence):
        if not isinstance(item, SearchEvidence):
            continue
        key = _evidence_dedupe_key(item)
        if key in deduplicated:
            deduplicated[key] = _prefer_duplicate(deduplicated[key], item)
        else:
            deduplicated[key] = item
            first_seen[key] = index
    items = list(deduplicated.items())
    if not items:
        return ()
    primary_terms = _search_terms(plan.decision.query)
    expansion_terms: set[str] = set()
    for query in plan.queries:
        expansion_terms.update(_search_terms(query))
    sites = [_site_key(item.url) for _, item in items]
    site_counts = Counter(site for site in sites if site)
    time_sensitive = _is_time_sensitive(plan)
    current_date = today or date.today()

    scored: list[tuple[float, str, int, SearchEvidence]] = []
    for key, item in items:
        site = _site_key(item.url)
        independence = 1.0 if site_counts.get(site, 1) <= 1 else 0.75
        score = (
            0.36 * _relevance_score(item, primary_terms, expansion_terms)
            + 0.22 * _freshness_score(item, time_sensitive=time_sensitive, today=current_date, plan=plan)
            + 0.20 * _authority_score(item, primary_terms)
            + 0.12 * independence
            + 0.10 * _completeness_score(item)
        )
        scored.append((score, str(key), first_seen[key], item))
    scored.sort(key=lambda row: (-row[0], row[1], row[2]))

    # A small deterministic diversity penalty prevents one prolific domain from
    # occupying every prompt slot while still allowing a clearly superior second
    # page from the same original source.
    selected: list[SearchEvidence] = []
    remaining = list(scored)
    selected_sites: Counter[str] = Counter()
    while remaining:
        best_index = min(
            range(len(remaining)),
            key=lambda index: (
                -(remaining[index][0] - 0.04 * selected_sites[_site_key(remaining[index][3].url)]),
                remaining[index][1],
                remaining[index][2],
            ),
        )
        _, _, _, item = remaining.pop(best_index)
        selected.append(item)
        selected_sites[_site_key(item.url)] += 1
    return tuple(
        replace(item, original_source=_is_original_evidence(item, plan))
        for item in selected
    )


_NUMBER_WITH_UNIT_RE = re.compile(
    r"(?<![\w.])(-?\d{1,3}(?:,\d{3})*(?:\.\d+)?|-?\d+(?:\.\d+)?)\s*"
    r"(%|％|万美元|亿元|万元|人民币|美元|万|亿|元|人|户|次|台|套|家|名|位|倍)(?!\w)",
    re.IGNORECASE,
)
_NUMERIC_CONTEXT_STOPWORDS = frozenset({"最新", "官方", "数据", "显示", "目前", "现在", "大约", "约为"})
_NUMERIC_SCOPE_RE = re.compile(
    r"\b(?:19|20|21)\d{2}\b|\bq[1-4]\b|(?:版本|version|v)\s*\d+(?:\.\d+){1,3}",
    re.IGNORECASE,
)
_MATCHUP_RE = re.compile(
    r"(?i)([A-Za-z0-9][A-Za-z0-9._-]{1,20})\s*(?:vs\.?|v\.?|对阵|迎战|打)\s*"
    r"([A-Za-z0-9][A-Za-z0-9._-]{1,20})"
)


def _is_time_sensitive(plan: SearchPlan) -> bool:
    return plan.category == "news" or plan.decision.reason in {"current", "volatile", "event_schedule"}


def _is_original_evidence(item: SearchEvidence, plan: SearchPlan) -> bool:
    try:
        parsed = urlsplit(item.url)
    except ValueError:
        return False
    site = _site_key(item.url)
    path = (parsed.path or "/").casefold()
    query_terms = _search_terms(plan.decision.query)
    site_terms = _search_terms(site.replace(".", " ").replace("-", " "))
    entity_terms = {term for term in query_terms if re.search(r"[a-z0-9]", term)}
    institutional = site.endswith((".gov", ".gov.cn", ".edu", ".edu.cn"))
    original_path = any(marker in path for marker in _ORIGINAL_PATH_MARKERS)
    entity_domain = bool(entity_terms and entity_terms & site_terms)
    # A generic `/report` path alone is not proof of first-party ownership.
    # Require either an institutional domain or an entity-matching domain with
    # an original-content path; false negatives are safer for exact metrics.
    return bool(site and (institutional or (entity_domain and original_path)))


def _recent_evidence_count(evidence: Sequence[SearchEvidence], plan: SearchPlan, today: date) -> int:
    max_age_days = 7 if plan.decision.reason == "volatile" or plan.category == "news" else 30
    count = 0
    for item in evidence:
        published = _evidence_published_date(item, plan=plan, today=today)
        if published is None:
            continue
        age = (today - published).days
        if 0 <= age <= max_age_days:
            count += 1
    return count


def _dates_in_text(text: object, plan: SearchPlan, today: date) -> tuple[date, ...]:
    raw = str(text or "")[:6000]
    found: list[tuple[int, date]] = []
    occupied: list[tuple[int, int]] = []
    for pattern in (_EXPLICIT_DAY_DATE_RE, _COMPACT_DAY_DATE_RE):
        for match in pattern.finditer(raw):
            try:
                parsed = date(*(int(part) for part in match.groups()))
            except ValueError:
                continue
            found.append((match.start(), parsed))
            occupied.append(match.span())
    year = _query_year_for_month_day(plan, today)
    if year is not None:
        for match in _MONTH_DAY_RE.finditer(raw):
            if any(start <= match.start() < end for start, end in occupied):
                continue
            try:
                month = int(match.group(1) or match.group(3))
                day = int(match.group(2) or match.group(4))
                parsed = date(year, month, day)
            except ValueError:
                continue
            found.append((match.start(), parsed))
    return tuple(value for _, value in sorted(found, key=lambda item: item[0]))


def _event_target_date(plan: SearchPlan, today: date) -> date:
    query_dates = _dates_in_text(plan.decision.query, plan, today)
    if query_dates:
        return query_dates[0]
    raw = plan.decision.query
    for marker, offset_days in _RELATIVE_DATE_OFFSETS:
        if marker in raw:
            return today + timedelta(days=offset_days)
    return today


def _event_evidence_matches_target(item: SearchEvidence, plan: SearchPlan, today: date) -> bool:
    target = _event_target_date(plan, today)
    claim_fields = tuple(str(value or "") for value in (item.title, item.snippet, item.page_excerpt))
    text = " ".join(claim_fields)
    matchup_claims = tuple(
        (field_text, match)
        for field_text in claim_fields
        for match in _MATCHUP_RE.finditer(field_text)
    )
    if matchup_claims:
        local_dates = tuple(
            claim_date
            for field_text, match in matchup_claims
            for claim_date in _dates_in_text(
                field_text[max(0, match.start() - 80):match.end() + 80],
                plan,
                today,
            )
        )
        if local_dates:
            return target in local_dates
        published = _parse_published_date(item.published_at)
        if published is not None:
            return published == target
        return bool(item.date_pinned_retrieval and _contains_any(text, _EVENT_SCHEDULE))
    content_dates = _dates_in_text(text, plan, today)
    if content_dates:
        return target in content_dates
    published = _parse_published_date(item.published_at)
    if published is not None:
        return published == target
    if not item.date_pinned_retrieval:
        return False
    text = " ".join(str(value or "") for value in (item.title, item.snippet, item.page_excerpt))[:3000]
    return bool(_contains_any(text, _EVENT_SCHEDULE) and _MATCHUP_RE.search(text))


def _numeric_mentions(item: SearchEvidence) -> list[tuple[float, str, set[str], frozenset[str]]]:
    text = " ".join(str(value or "") for value in (item.title, item.snippet, item.page_excerpt))[:6000]
    mentions: list[tuple[float, str, set[str], frozenset[str]]] = []
    for match in _NUMBER_WITH_UNIT_RE.finditer(text):
        before = text[max(0, match.start() - 3):match.start()]
        after = text[match.end():min(len(text), match.end() + 16)]
        # A bounded range is not one asserted point value. Ignore either
        # endpoint so ranges do not conflict with unrelated point estimates.
        if re.search(r"(?:[-~～—–至到]\s*)$", before) or re.match(
            r"\s*(?:[-~～—–至到])\s*-?\d", after,
        ):
            continue
        try:
            value = float(match.group(1).replace(",", ""))
        except ValueError:
            continue
        unit = match.group(2).replace("％", "%").casefold()
        start = max(0, match.start() - 60)
        end = min(len(text), match.end() + 60)
        context = _search_terms(text[start:end]) - _NUMERIC_CONTEXT_STOPWORDS
        scope = frozenset(match.group(0).casefold() for match in _NUMERIC_SCOPE_RE.finditer(text[start:end]))
        # Require enough shared semantic context later; bare price lists and
        # unrelated figures must not produce a conflict state.
        if len(context) >= 2:
            mentions.append((value, unit, context, scope))
    return mentions[:20]


def _has_conservative_numeric_conflict(evidence: Sequence[SearchEvidence]) -> bool:
    by_site: list[tuple[str, list[tuple[float, str, set[str], frozenset[str]]]]] = []
    for item in evidence[:8]:
        site = _site_key(item.url)
        mentions = _numeric_mentions(item)
        if site and mentions:
            by_site.append((site, mentions))
    for left_index, (left_site, left_mentions) in enumerate(by_site):
        for right_site, right_mentions in by_site[left_index + 1:]:
            if left_site == right_site:
                continue
            for left_value, left_unit, left_context, left_scope in left_mentions:
                for right_value, right_unit, right_context, right_scope in right_mentions:
                    if left_unit != right_unit or math.isclose(left_value, right_value, rel_tol=0.005, abs_tol=0.01):
                        continue
                    if left_scope != right_scope:
                        continue
                    shared = left_context & right_context
                    similarity = len(shared) / max(1, len(left_context | right_context))
                    if len(shared) >= 3 and similarity >= 0.65:
                        return True
    return False


def _has_conservative_matchup_conflict(
    evidence: Sequence[SearchEvidence],
    plan: SearchPlan,
    today: date,
) -> bool:
    if plan.decision.reason != "event_schedule":
        return False
    target = _event_target_date(plan, today)
    pairs_by_site: dict[str, tuple[str, str]] = {}
    for item in evidence[:8]:
        site = _site_key(item.url)
        if not site:
            continue
        text = " ".join(str(value or "") for value in (item.title, item.snippet, item.page_excerpt))[:3000]
        if not _contains_any(text, _EVENT_SCHEDULE):
            continue
        for match in _MATCHUP_RE.finditer(text):
            local_dates = _dates_in_text(text[max(0, match.start() - 80):match.end() + 80], plan, today)
            if local_dates and target not in local_dates:
                continue
            if not local_dates and not _event_evidence_matches_target(item, plan, today):
                continue
            pair = tuple(sorted((match.group(1).casefold(), match.group(2).casefold())))
            pairs_by_site.setdefault(site, pair)
            break
    return len(set(pairs_by_site.values())) >= 2


def _is_strong_event_evidence(
    item: SearchEvidence,
    plan: SearchPlan,
    today: date,
    primary_terms: set[str],
) -> bool:
    if _relevance_score(item, primary_terms, primary_terms) >= 0.28:
        return True
    if not _event_evidence_matches_target(item, plan, today):
        return False
    text = " ".join(str(value or "") for value in (item.title, item.snippet, item.page_excerpt))[:3000]
    if _MATCHUP_RE.search(text) is None:
        return False
    # The collection-level relevance filter has already admitted this item. A
    # bridge-computed exact-date retrieval plus an explicit matchup is therefore
    # a strong structural signal even when a terse result omits the event name.
    # Provider-supplied values are overwritten during SearchPlan execution.
    if item.date_pinned_retrieval:
        return True
    query_entities = {
        match.group(1).casefold()
        for match in _LATIN_ENTITY_RE.finditer(plan.decision.query)
        if match.group(1).casefold() not in _LATIN_ENTITY_STOPWORDS
        and any(character.isalpha() for character in match.group(1))
    }
    evidence_entities = {
        match.group(1).casefold()
        for match in _LATIN_ENTITY_RE.finditer(text)
        if any(character.isalpha() for character in match.group(1))
    }
    if query_entities:
        return bool(query_entities & evidence_entities)
    query_cjk = {term for term in primary_terms if re.search(r"[\u3400-\u9fff]", term)}
    evidence_cjk = {term for term in _search_terms(text) if re.search(r"[\u3400-\u9fff]", term)}
    return len(query_cjk & evidence_cjk) >= 2


def assess_search_evidence(
    evidence: Iterable[SearchEvidence],
    plan: SearchPlan,
    *,
    today: date | None = None,
) -> EvidenceAssessment:
    """Apply conservative, provider-neutral sufficiency rules."""
    items = tuple(item for item in evidence if isinstance(item, SearchEvidence))
    primary_terms = _search_terms(plan.decision.query)
    relevant_items = tuple(
        item for item in items
        if _relevance_score(item, primary_terms, primary_terms) >= 0.12
    )
    current_date = today or date.today()
    event_items = tuple(
        item for item in relevant_items
        if _event_evidence_matches_target(item, plan, current_date)
    ) if plan.decision.reason == "event_schedule" else relevant_items
    assessment_items = event_items if plan.decision.reason == "event_schedule" else relevant_items
    assessment_sites = {_site_key(item.url) for item in assessment_items if _site_key(item.url)}
    originals = sum(1 for item in assessment_items if _is_original_evidence(item, plan))
    recent = (
        len(event_items)
        if plan.decision.reason == "event_schedule"
        else _recent_evidence_count(assessment_items, plan, current_date)
    )
    strong_relevant = sum(
        1 for item in assessment_items
        if (
            _is_strong_event_evidence(item, plan, current_date, primary_terms)
            if plan.decision.reason == "event_schedule"
            else _relevance_score(item, primary_terms, primary_terms) >= 0.28
        )
    )
    common = {
        "independent_source_count": len(assessment_sites),
        "recent_source_count": recent,
        "original_source_count": originals,
    }
    if not items:
        return EvidenceAssessment("insufficient", "no_evidence", **common)
    if _has_conservative_numeric_conflict(items):
        return EvidenceAssessment("conflicting", "numeric_conflict", **common)
    if _has_conservative_matchup_conflict(relevant_items, plan, current_date):
        return EvidenceAssessment("conflicting", "event_matchup_conflict", **common)
    if plan.decision.reason == "high_risk_metric" and originals < 1 and len(assessment_sites) < 2:
        return EvidenceAssessment("insufficient", "high_risk_needs_corroboration", **common)
    if plan.decision.reason == "event_schedule" and not event_items:
        return EvidenceAssessment("insufficient", "current_event_needs_target_date", **common)
    if plan.decision.reason == "event_schedule" and strong_relevant < 1:
        return EvidenceAssessment("insufficient", "current_event_needs_strong_match", **common)
    if _is_time_sensitive(plan) and recent < 1:
        return EvidenceAssessment("insufficient", "current_needs_recent_evidence", **common)
    if plan.decision.reason == "event_schedule" and strong_relevant >= 1 and originals < 1 and len(assessment_sites) < 2:
        return EvidenceAssessment("qualified", "current_event_single_source", **common)
    return EvidenceAssessment("sufficient", "adequate_evidence", **common)


def build_targeted_followup_query(
    plan: SearchPlan,
    assessment: EvidenceAssessment,
    *,
    today: date | None = None,
) -> str:
    base = sanitize_search_query(plan.decision.query)
    if not base or assessment.status in {"sufficient", "qualified"}:
        return ""
    if assessment.status == "conflicting":
        suffix = "官方 原始来源 核实 统计口径"
    elif plan.decision.reason == "high_risk_metric":
        suffix = "官方数据 原始来源 统计口径"
    elif _is_time_sensitive(plan):
        suffix = f"{(today or date.today()).isoformat()} 官方 最新"
    else:
        suffix = "官方 原始来源"
    query = sanitize_search_query(_expanded_query(base, suffix))
    existing = {item.casefold() for item in plan.queries}
    return "" if not query or query.casefold() in existing else query


EvidenceEnricher = Callable[[tuple[SearchEvidence, ...], object, float], tuple[SearchEvidence, ...]]


def execute_verified_search_plan(
    search_fn: Callable[[SearchRequest], SearchResponse],
    plan: SearchPlan,
    *,
    enrich_fn: EvidenceEnricher | None = None,
    now_fn: Callable[[], float] = time.monotonic,
    today: date | None = None,
) -> SearchPlanResult:
    """Search, optionally fetch pages, assess, and perform one follow-up.

    All phases share the original plan budget. The initial recall deliberately
    leaves a bounded reserve for page evidence and one non-recursive follow-up.
    """
    started = now_fn()
    overall_deadline = started + _bounded_plan_budget(plan.total_budget_seconds)
    initial_deadline = min(overall_deadline, started + max(0.1, plan.total_budget_seconds * 0.65))
    initial = execute_search_plan(search_fn, plan, deadline=initial_deadline, now_fn=now_fn)
    response = initial.response
    stage_summary = initial.stage_summary
    all_search_evidence_cached = bool(response.ok and response.cached)
    evidence = response.results if response.ok else ()
    if evidence and enrich_fn is not None and now_fn() < overall_deadline:
        page_fetch_attempts = 1 if any(not item.page_fetched for item in evidence) else 0
        fetch_deadline = min(overall_deadline, now_fn() + max(0.05, (overall_deadline - now_fn()) * 0.45))
        try:
            evidence = enrich_fn(tuple(evidence), plan.decision.query, fetch_deadline)
        except Exception:
            evidence = tuple(evidence)
        stage_summary = replace(
            stage_summary,
            page_fetch_attempts=page_fetch_attempts,
            page_fetch_outcome=(
                "ok" if any(item.page_fetched for item in evidence)
                else "failed" if page_fetch_attempts else "skipped"
            ),
        )
    assessment = assess_search_evidence(evidence, plan, today=today)
    followup_query = build_targeted_followup_query(plan, assessment, today=today)
    followup_attempted = False
    completed = initial.completed_query_count
    successful = initial.successful_query_count
    timed_out = initial.timed_out

    if followup_query and now_fn() < overall_deadline - 0.02:
        followup_attempted = True
        remaining = overall_deadline - now_fn()
        followup_search_deadline = min(overall_deadline, now_fn() + max(0.01, remaining * 0.65))
        followup_plan = SearchPlan(
            decision=plan.decision,
            queries=(followup_query,),
            max_results=plan.max_results,
            candidate_results=plan.candidate_results,
            category=plan.category,
            total_budget_seconds=max(0.1, remaining),
        )
        followup = execute_search_plan(
            search_fn,
            followup_plan,
            deadline=followup_search_deadline,
            now_fn=now_fn,
        )
        stage_summary = merge_stage_summaries((
            stage_summary,
            replace(
                followup.stage_summary,
                followup_attempts=1,
                followup_outcome=_stage_outcome(followup.response),
            ),
        ))
        completed += followup.completed_query_count
        successful += followup.successful_query_count
        timed_out = timed_out or followup.timed_out
        merged_candidates = [*evidence]
        if followup.response.ok:
            merged_candidates.extend(followup.response.results)
            all_search_evidence_cached = (
                followup.response.cached
                if not evidence
                else all_search_evidence_cached and followup.response.cached
            )
        evidence = rank_search_evidence(
            merged_candidates,
            plan,
            today=today,
        )[:_bounded_plan_results(plan.max_results)]
        if evidence and enrich_fn is not None and now_fn() < overall_deadline:
            fetched_before = sum(1 for item in evidence if item.page_fetched)
            extra_attempts = 1 if any(not item.page_fetched for item in evidence) else 0
            try:
                evidence = enrich_fn(tuple(evidence), plan.decision.query, overall_deadline)
            except Exception:
                evidence = tuple(evidence)
            stage_summary = replace(
                stage_summary,
                page_fetch_attempts=stage_summary.page_fetch_attempts + extra_attempts,
                page_fetch_outcome=(
                    "ok" if sum(1 for item in evidence if item.page_fetched) > fetched_before
                    or stage_summary.page_fetch_outcome == "ok"
                    else "failed" if stage_summary.page_fetch_attempts + extra_attempts
                    else "skipped"
                ),
            )
        assessment = assess_search_evidence(evidence, plan, today=today)

    if evidence:
        response = SearchResponse(
            ok=True,
            results=tuple(evidence),
            cached=all_search_evidence_cached,
            stage_summary=stage_summary,
        )
    stop_reason: SearchStopReason = assessment.status
    if (timed_out or now_fn() >= overall_deadline) and assessment.status == "insufficient":
        stop_reason = "budget_exhausted"
    elif not response.ok and assessment.status == "insufficient":
        stop_reason = "failed"
    stage_summary = replace(stage_summary, stop_reason=stop_reason)
    response = replace(response, stage_summary=stage_summary)
    return SearchPlanResult(
        response=response,
        planned_query_count=initial.planned_query_count + (1 if followup_attempted else 0),
        completed_query_count=completed,
        successful_query_count=successful,
        timed_out=timed_out or now_fn() >= overall_deadline,
        assessment=assessment,
        followup_attempted=followup_attempted,
        stage_summary=stage_summary,
    )


def execute_search_plan(
    search_fn: Callable[[SearchRequest], SearchResponse],
    plan: SearchPlan,
    *,
    deadline: float | None = None,
    now_fn: Callable[[], float] = time.monotonic,
) -> SearchPlanResult:
    """Execute plan queries concurrently under one wall-clock budget."""
    clean_queries: list[str] = []
    for query in tuple(plan.queries)[:4]:
        _append_complementary_query(clean_queries, query, max_queries=4)
    planned_count = len(clean_queries)
    if plan.decision.action != "search" or not clean_queries:
        summary = SearchStageSummary(stop_reason="no_search")
        return SearchPlanResult(
            response=SearchResponse(
                ok=False,
                error_type="empty_sanitized_query",
                stage_summary=summary,
            ),
            planned_query_count=planned_count,
            completed_query_count=0,
            successful_query_count=0,
            stage_summary=summary,
        )

    budget = _bounded_plan_budget(plan.total_budget_seconds)
    deadline = deadline if deadline is not None else now_fn() + budget
    budget = max(0.001, min(budget, deadline - now_fn()))

    def run_query(query: str) -> SearchResponse:
        remaining = max(0.001, deadline - now_fn())
        request = SearchRequest(
            query=query,
            max_results=_bounded_candidate_results(plan.candidate_results),
            category=normalize_search_category(plan.category),
            timeout_seconds=remaining,
        )
        return search_fn(request)

    workers = min(4, planned_count)
    futures: list[Future[SearchResponse]] = []
    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="web-search-plan") as executor:
        for query in clean_queries:
            futures.append(executor.submit(run_query, query))
        done, not_done = wait(futures, timeout=budget)
        for future in not_done:
            future.cancel()

    responses: list[SearchResponse | None] = []
    telemetry_summaries: list[SearchStageSummary] = []
    completed_count = 0
    successful_count = 0
    for future in futures:
        if future not in done or future.cancelled():
            responses.append(None)
            # ThreadPoolExecutor waits for already-running work on context exit.
            # Preserve its content-free dispatch counters without allowing a
            # late result to change the established timeout/search behavior.
            if future.done() and not future.cancelled():
                try:
                    late_response = future.result()
                except Exception:
                    late_response = None
                if isinstance(late_response, SearchResponse):
                    telemetry_summaries.append(late_response.stage_summary)
            continue
        completed_count += 1
        try:
            response = future.result()
        except Exception:
            response = SearchResponse(ok=False, error_type="internal_error")
        if not isinstance(response, SearchResponse):
            response = SearchResponse(ok=False, error_type="internal_error")
        elif response.ok and not response.results:
            response = SearchResponse(ok=False, error_type="empty_results")
        if response.ok:
            successful_count += 1
        responses.append(response)
        telemetry_summaries.append(response.stage_summary)

    candidates: list[SearchEvidence] = []
    successful_responses = [response for response in responses if response is not None and response.ok]
    target_date = _event_target_date(plan, date.today()) if plan.decision.reason == "event_schedule" else None
    for query, response in zip(clean_queries, responses):
        if response is None or not response.ok:
            continue
        query_date_pinned = bool(
            target_date is not None and (
                target_date in _dates_in_text(query, plan, target_date)
                or _english_event_date_text(target_date.isoformat()).casefold() in query.casefold()
            )
        )
        for item in response.results:
            if not isinstance(item, SearchEvidence):
                continue
            candidates.append(replace(item, date_pinned_retrieval=query_date_pinned))
    ranked = rank_search_evidence(candidates, plan)
    merged = ranked[:_bounded_plan_results(plan.max_results)]

    timed_out = any(
        response is None or response.error_type == "timeout"
        for response in responses
    )
    if merged:
        aggregate = SearchResponse(
            ok=True,
            results=tuple(merged),
            cached=bool(successful_responses) and all(response.cached for response in successful_responses),
            stage_summary=merge_stage_summaries(telemetry_summaries),
        )
    else:
        error_type = "timeout" if timed_out else next(
            (response.error_type for response in responses if response is not None and response.error_type),
            "empty_results",
        )
        aggregate = SearchResponse(
            ok=False,
            error_type=error_type,
            stage_summary=merge_stage_summaries(telemetry_summaries),
        )
    summary = merge_stage_summaries(telemetry_summaries)
    return SearchPlanResult(
        response=aggregate,
        planned_query_count=planned_count,
        completed_query_count=completed_count,
        successful_query_count=successful_count,
        timed_out=timed_out,
        stage_summary=summary,
    )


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
            max_results=max(1, min(50, int(request.max_results or 1))),
            category=normalize_search_category(request.category),
            timeout_seconds=request.timeout_seconds,
        )
        key = (clean_request.query.casefold(), clean_request.max_results, clean_request.category)
        now = float(self._now_fn())
        with self._lock:
            cached = self._cache.get(key)
            if cached is not None:
                expires_at, response = cached
                if now < expires_at:
                    return replace(
                        response,
                        cached=True,
                        stage_summary=_cached_stage_summary(response.stage_summary),
                    )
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
            timeout = clean_request.timeout_seconds
            if timeout is not None:
                try:
                    parsed_timeout = float(timeout)
                except (TypeError, ValueError):
                    timeout = None
                else:
                    timeout = max(0.001, parsed_timeout) if math.isfinite(parsed_timeout) else None
            completed = flight.event.wait(timeout=timeout)
            with self._lock:
                flight.waiters -= 1
                response = flight.response or SearchResponse(ok=False, error_type="internal_error")
                if completed and flight.waiters == 0 and self._inflight.get(key) is flight:
                    self._inflight.pop(key, None)
            if not completed:
                return SearchResponse(ok=False, error_type="timeout")
            return replace(
                response,
                cached=response.ok,
                stage_summary=(
                    _cached_stage_summary(response.stage_summary)
                    if response.ok else response.stage_summary
                ),
            )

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

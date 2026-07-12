"""Pure, immutable contracts for Search Runtime v2.

This module deliberately has no dependency on bridge runtime globals, provider
transports, or the legacy search implementation.  Content-bearing and routing
objects suppress ``repr`` so a debugging statement cannot expose queries, URLs,
evidence, provenance, opaque plan identifiers, or scalar caller keys.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
import ipaddress
import re
from typing import Literal


SearchAction = Literal["answer", "search", "clarify"]
Volatility = Literal["stable", "current", "live"]
RiskClass = Literal["ordinary", "external_fact", "high_risk_metric"]
AnswerSlot = Literal[
    "general", "event_matchup", "metric", "announcement", "version", "source",
]
PlanningFacet = Literal[
    "ambiguous_entity", "current_signal", "event_schedule", "exact_date_literal",
    "imprecise_date", "news_category", "official_source",
]
QueryPurpose = Literal[
    "primary", "date", "official", "corroboration", "conflict_resolution",
]
CachePolicyClass = Literal["stable", "current", "live", "high_risk"]
ProviderRole = Literal["primary", "assist", "fallback"]
EvidenceStatus = Literal["sufficient", "qualified", "insufficient", "conflicting"]
MissingDimension = Literal[
    "answer_slot", "target_date", "original_source", "independent_source",
    "freshness", "claim_alignment",
]
NextAction = Literal[
    "stop", "assist", "fallback", "fetch", "targeted_followup", "reply_uncertain",
]
VerificationStatus = Literal[
    "not_attempted", "verified", "failed", "timeout", "rejected",
]
SearchOutcomeStatus = Literal["not_required", "disabled", "ok", "failed"]


_ACTIONS = frozenset({"answer", "search", "clarify"})
_INTENT_REASONS = frozenset({
    "current", "empty_input", "event_schedule", "explicit_search",
    "external_fact", "high_risk_metric", "invalid_input", "local_or_transform",
    "local_subjective", "no_search_signal", "not_required", "stable_knowledge",
    "subjective", "volatile", "unknown",
})
_VOLATILITY = frozenset({"stable", "current", "live"})
_RISK = frozenset({"ordinary", "external_fact", "high_risk_metric"})
_ANSWER_SLOTS = frozenset({"general", "event_matchup", "metric", "announcement", "version", "source"})
_PLANNING_FACETS = frozenset({
    "ambiguous_entity", "current_signal", "event_schedule", "exact_date_literal",
    "imprecise_date", "news_category", "official_source",
})
_PURPOSES = frozenset({"primary", "date", "official", "corroboration", "conflict_resolution"})
_CACHE_POLICIES = frozenset({"stable", "current", "live", "high_risk"})
_ROLES = frozenset({"primary", "assist", "fallback"})
_ASSESSMENTS = frozenset({"sufficient", "qualified", "insufficient", "conflicting"})
_ASSESSMENT_REASONS = frozenset({
    "adequate_evidence", "answer_slot_mismatch", "current_event_single_source",
    "current_event_needs_strong_match", "current_event_needs_target_date",
    "current_needs_recent_evidence", "event_matchup_conflict",
    "high_risk_needs_corroboration", "no_evidence", "numeric_conflict",
    "source_needs_original", "unknown",
})
_MISSING = frozenset({"answer_slot", "target_date", "original_source", "independent_source", "freshness", "claim_alignment"})
_NEXT_ACTIONS = frozenset({"stop", "assist", "fallback", "fetch", "targeted_followup", "reply_uncertain"})
_VERIFICATION = frozenset({"not_attempted", "verified", "failed", "timeout", "rejected"})
_OUTCOME_STATUS = frozenset({"not_required", "disabled", "ok", "failed"})
_STAGE_OUTCOMES = frozenset({"skipped", "ok", "failed", "timeout", "cache_hit"})
_STOP_REASONS = frozenset({
    "sufficient", "qualified", "insufficient", "conflicting", "failed",
    "disabled", "no_search", "budget_exhausted",
})


def _text(value: object, maximum: int) -> str:
    try:
        return str(value or "")[:maximum]
    except Exception:
        return ""


def _choice(value: object, allowed: frozenset[str], default: str) -> str:
    normalized = _text(value, 128).strip().lower()
    return normalized if normalized in allowed else default


def _integer(value: object, *, default: int, minimum: int, maximum: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError, OverflowError):
        parsed = default
    return max(minimum, min(maximum, parsed))


def _number(value: object, *, default: float, minimum: float, maximum: float) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        parsed = default
    if parsed != parsed or parsed in {float("inf"), float("-inf")}:
        parsed = default
    return max(minimum, min(maximum, parsed))


_DOMAIN_RE = re.compile(
    r"(?=.{1,253}\Z)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+"
    r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z"
)
_NON_PUBLIC_DOMAIN_SUFFIXES = (
    ".example", ".home", ".home.arpa", ".internal", ".invalid", ".lan",
    ".local", ".localhost", ".test",
)
_PLAN_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}\Z")


def _domain(value: object) -> str:
    raw = _text(value, 1200).strip().rstrip(".")
    if not raw or any(marker in raw for marker in ("://", "/", "@", "?", "#")):
        return ""
    try:
        normalized = raw.encode("idna").decode("ascii").casefold()
    except (UnicodeError, ValueError):
        return ""
    try:
        ipaddress.ip_address(normalized)
    except ValueError:
        pass
    else:
        return ""
    if all(label.isdigit() for label in normalized.split(".")):
        return ""
    if normalized.endswith(_NON_PUBLIC_DOMAIN_SUFFIXES):
        return ""
    return normalized if _DOMAIN_RE.fullmatch(normalized) else ""


def _planning_facets(value: object) -> frozenset[str]:
    if not isinstance(value, (tuple, list, set, frozenset)):
        return frozenset()
    return frozenset(
        facet for item in value
        if (facet := _text(item, 64).strip().lower()) in _PLANNING_FACETS
    )


def _missing_dimensions(value: object) -> frozenset[str]:
    if not isinstance(value, (tuple, list, set, frozenset)):
        return frozenset()
    try:
        return frozenset(item for item in value if item in _MISSING)
    except Exception:
        return frozenset()


def _plan_id(value: object) -> str:
    normalized = _text(value, 96)
    return normalized if _PLAN_ID_RE.fullmatch(normalized) else ""


@dataclass(frozen=True, repr=False)
class SearchIntent:
    action: SearchAction
    reason: str
    subject: str
    volatility: Volatility = "stable"
    risk: RiskClass = "ordinary"
    answer_slot: AnswerSlot = "general"
    target_date: date | None = None
    date_range: tuple[date, date] | None = None
    source_requested: bool = False
    timezone_name: str = "Asia/Shanghai"
    planning_facets: frozenset[PlanningFacet] = frozenset()

    def __post_init__(self) -> None:
        object.__setattr__(self, "action", _choice(self.action, _ACTIONS, "answer"))
        object.__setattr__(self, "reason", _choice(self.reason, _INTENT_REASONS, "unknown"))
        object.__setattr__(self, "subject", _text(self.subject, 200))
        object.__setattr__(self, "volatility", _choice(self.volatility, _VOLATILITY, "stable"))
        object.__setattr__(self, "risk", _choice(self.risk, _RISK, "ordinary"))
        object.__setattr__(self, "answer_slot", _choice(self.answer_slot, _ANSWER_SLOTS, "general"))
        object.__setattr__(self, "timezone_name", _text(self.timezone_name, 64) or "Asia/Shanghai")
        object.__setattr__(self, "planning_facets", _planning_facets(self.planning_facets))
        if not isinstance(self.target_date, date):
            object.__setattr__(self, "target_date", None)
        normalized_range: tuple[date, date] | None = None
        if isinstance(self.date_range, (tuple, list)) and len(self.date_range) == 2:
            start, end = self.date_range
            if isinstance(start, date) and isinstance(end, date):
                normalized_range = (start, end) if start <= end else (end, start)
        object.__setattr__(self, "date_range", normalized_range)


@dataclass(frozen=True, repr=False)
class QueryVariant:
    variant_id: str
    text: str
    purpose: QueryPurpose
    language: str = "zh"
    target_date: date | None = None
    preferred_domains: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "variant_id", _text(self.variant_id, 64))
        object.__setattr__(self, "text", _text(self.text, 200))
        object.__setattr__(self, "purpose", _choice(self.purpose, _PURPOSES, "primary"))
        object.__setattr__(self, "language", _text(self.language, 16) or "und")
        if not isinstance(self.target_date, date):
            object.__setattr__(self, "target_date", None)
        domains: list[str] = []
        raw_domains = self.preferred_domains if isinstance(self.preferred_domains, (tuple, list)) else ()
        for item in raw_domains:
            normalized = _domain(item)
            if normalized and normalized not in domains:
                domains.append(normalized)
            if len(domains) >= 8:
                break
        object.__setattr__(self, "preferred_domains", tuple(domains))


@dataclass(frozen=True)
class RetrievalBudget:
    total_seconds: float = 8.0
    tavily_basic_request_limit: int = 2
    anysearch_call_limit: int = 1
    searxng_call_limit: int = 1
    page_fetch_limit: int = 2
    max_candidates: int = 50
    max_prompt_evidence: int = 5

    def __post_init__(self) -> None:
        object.__setattr__(self, "total_seconds", _number(self.total_seconds, default=8.0, minimum=0.1, maximum=60.0))
        object.__setattr__(self, "tavily_basic_request_limit", _integer(self.tavily_basic_request_limit, default=2, minimum=0, maximum=4))
        object.__setattr__(self, "anysearch_call_limit", _integer(self.anysearch_call_limit, default=1, minimum=0, maximum=4))
        object.__setattr__(self, "searxng_call_limit", _integer(self.searxng_call_limit, default=1, minimum=0, maximum=2))
        object.__setattr__(self, "page_fetch_limit", _integer(self.page_fetch_limit, default=2, minimum=0, maximum=4))
        object.__setattr__(self, "max_candidates", _integer(self.max_candidates, default=50, minimum=1, maximum=200))
        object.__setattr__(self, "max_prompt_evidence", _integer(self.max_prompt_evidence, default=5, minimum=1, maximum=10))


@dataclass(frozen=True, repr=False)
class RetrievalPlan:
    plan_id: str
    intent: SearchIntent
    variants: tuple[QueryVariant, ...]
    budget: RetrievalBudget = field(default_factory=RetrievalBudget)
    max_followups: int = 1
    category: str = "general"

    def __post_init__(self) -> None:
        object.__setattr__(self, "plan_id", _plan_id(self.plan_id))
        if not isinstance(self.intent, SearchIntent):
            object.__setattr__(self, "intent", SearchIntent("clarify", "invalid_input", ""))
        if not isinstance(self.budget, RetrievalBudget):
            object.__setattr__(self, "budget", RetrievalBudget())
        unique_variants: list[QueryVariant] = []
        seen_text: set[str] = set()
        raw_variants = self.variants if isinstance(self.variants, (tuple, list)) else ()
        for item in raw_variants:
            if not isinstance(item, QueryVariant) or not item.text:
                continue
            folded = item.text.casefold()
            if folded in seen_text:
                continue
            seen_text.add(folded)
            unique_variants.append(item)
            if len(unique_variants) >= 4:
                break
        object.__setattr__(self, "variants", tuple(unique_variants))
        object.__setattr__(self, "max_followups", _integer(self.max_followups, default=1, minimum=0, maximum=1))
        object.__setattr__(self, "category", _choice(self.category, frozenset({"general", "news"}), "general"))


@dataclass(frozen=True, repr=False)
class EvidenceProvenance:
    provider_key: str
    role: ProviderRole
    query_variant_id: str
    query_purpose: QueryPurpose
    provider_rank: int
    provider_score: float | None
    retrieved_at: datetime
    date_constraint_applied: bool = False
    domain_constraint_applied: bool = False
    cached: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "provider_key", _text(self.provider_key, 64) or "unknown")
        object.__setattr__(self, "role", _choice(self.role, _ROLES, "primary"))
        object.__setattr__(self, "query_variant_id", _text(self.query_variant_id, 64))
        object.__setattr__(self, "query_purpose", _choice(self.query_purpose, _PURPOSES, "primary"))
        object.__setattr__(self, "provider_rank", _integer(self.provider_rank, default=0, minimum=0, maximum=10_000))
        if self.provider_score is not None:
            object.__setattr__(self, "provider_score", _number(self.provider_score, default=0.0, minimum=-1_000_000.0, maximum=1_000_000.0))
        if not isinstance(self.retrieved_at, datetime):
            object.__setattr__(self, "retrieved_at", datetime(1970, 1, 1))


@dataclass(frozen=True, repr=False)
class PageVerification:
    status: VerificationStatus = "not_attempted"
    excerpt: str = ""
    published_at: str = ""
    error_type: str = ""
    verified_at: datetime | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "status", _choice(self.status, _VERIFICATION, "not_attempted"))
        object.__setattr__(self, "excerpt", _text(self.excerpt, 2400))
        object.__setattr__(self, "published_at", _text(self.published_at, 80))
        object.__setattr__(self, "error_type", _text(self.error_type, 64))
        if not isinstance(self.verified_at, datetime):
            object.__setattr__(self, "verified_at", None)


@dataclass(frozen=True, repr=False)
class Evidence:
    title: str
    url: str
    snippet: str
    source: str = ""
    published_at: str = ""
    provenance: tuple[EvidenceProvenance, ...] = ()
    page_verification: PageVerification = field(default_factory=PageVerification)
    original_source: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "title", _text(self.title, 300))
        object.__setattr__(self, "url", _text(self.url, 1200))
        object.__setattr__(self, "snippet", _text(self.snippet, 2000))
        object.__setattr__(self, "source", _text(self.source, 300))
        object.__setattr__(self, "published_at", _text(self.published_at, 80))
        unique: list[EvidenceProvenance] = []
        seen: set[EvidenceProvenance] = set()
        raw_provenance = self.provenance if isinstance(self.provenance, (tuple, list)) else ()
        try:
            candidates = tuple(raw_provenance)[:32]
        except Exception:
            candidates = ()
        for item in candidates:
            if isinstance(item, EvidenceProvenance) and item not in seen:
                seen.add(item)
                unique.append(item)
        object.__setattr__(self, "provenance", tuple(unique))
        if not isinstance(self.page_verification, PageVerification):
            object.__setattr__(self, "page_verification", PageVerification())


@dataclass(frozen=True)
class EvidenceAssessment:
    status: EvidenceStatus
    reason: str
    missing: frozenset[MissingDimension] = frozenset()
    next_action: NextAction = "stop"
    independent_source_count: int = 0
    recent_source_count: int = 0
    original_source_count: int = 0

    def __post_init__(self) -> None:
        object.__setattr__(self, "status", _choice(self.status, _ASSESSMENTS, "insufficient"))
        object.__setattr__(self, "reason", _choice(self.reason, _ASSESSMENT_REASONS, "unknown"))
        object.__setattr__(self, "missing", _missing_dimensions(self.missing))
        object.__setattr__(self, "next_action", _choice(self.next_action, _NEXT_ACTIONS, "reply_uncertain"))
        for name in ("independent_source_count", "recent_source_count", "original_source_count"):
            object.__setattr__(self, name, _integer(getattr(self, name), default=0, minimum=0, maximum=64))


@dataclass(frozen=True, repr=False)
class SearchRequest:
    query: str
    max_results: int = 5
    category: str = "general"
    timeout_seconds: float | None = None
    query_variant_id: str = ""
    query_purpose: QueryPurpose = "primary"
    cache_policy: CachePolicyClass = "stable"

    def __post_init__(self) -> None:
        # Provider adapters must remove CQ codes, mentions, and identifiers
        # before applying the 200-character outbound limit.  Retain a bounded
        # raw request here so a long private prefix cannot consume the entire
        # public query before the provider's privacy sanitizer sees it.
        object.__setattr__(self, "query", _text(self.query, 10_000))
        object.__setattr__(self, "max_results", _integer(self.max_results, default=5, minimum=1, maximum=50))
        object.__setattr__(self, "category", _text(self.category, 32) or "general")
        if self.timeout_seconds is not None:
            try:
                timeout_seconds = float(self.timeout_seconds)
            except (TypeError, ValueError):
                timeout_seconds = None
            if timeout_seconds is None or timeout_seconds != timeout_seconds or timeout_seconds in {float("inf"), float("-inf")}:
                # ``None`` means "use the configured provider timeout". This
                # preserves the v1 behavior for malformed/non-finite overrides
                # instead of silently replacing a longer configured timeout
                # with the generic v2 numeric default.
                object.__setattr__(self, "timeout_seconds", None)
            else:
                object.__setattr__(self, "timeout_seconds", max(0.001, min(60.0, timeout_seconds)))
        object.__setattr__(self, "query_variant_id", _text(self.query_variant_id, 64))
        object.__setattr__(self, "query_purpose", _choice(self.query_purpose, _PURPOSES, "primary"))
        object.__setattr__(self, "cache_policy", _choice(self.cache_policy, _CACHE_POLICIES, "stable"))


@dataclass(frozen=True, repr=False)
class SearchResponse:
    ok: bool
    results: tuple[Evidence, ...] = ()
    error_type: str = ""
    cached: bool = False
    execution_summary: "SearchExecutionSummary" = field(default_factory=lambda: SearchExecutionSummary())

    def __post_init__(self) -> None:
        object.__setattr__(self, "results", tuple(item for item in self.results if isinstance(item, Evidence))[:200])
        object.__setattr__(self, "error_type", _text(self.error_type, 64))


@dataclass(frozen=True, repr=False)
class SearchTurn:
    user_text: str
    route: Literal["direct", "proactive"]
    current_time: datetime
    timezone_name: str = "Asia/Shanghai"
    group_key: int | str | None = None
    user_key: int | str | None = None

    def __post_init__(self) -> None:
        # V1 scans the raw turn for policy signals before bounding the outbound
        # query to 200 characters. Clipping here would change whether a long
        # message searches at all, so retain the complete bounded inbound turn.
        object.__setattr__(self, "user_text", _text(self.user_text, 10_000))
        object.__setattr__(self, "route", "proactive" if self.route == "proactive" else "direct")
        object.__setattr__(self, "timezone_name", _text(self.timezone_name, 64) or "Asia/Shanghai")


@dataclass(frozen=True)
class SearchExecutionSummary:
    primary_attempts: int = 0
    primary_outcome: str = "skipped"
    assist_attempts: int = 0
    assist_outcome: str = "skipped"
    fallback_attempts: int = 0
    fallback_outcome: str = "skipped"
    page_fetch_attempts: int = 0
    page_fetch_outcome: str = "skipped"
    followup_attempts: int = 0
    followup_outcome: str = "skipped"
    tavily_basic_credit_equivalent_attempts: int = 0
    stop_reason: str = "failed"

    def __post_init__(self) -> None:
        for name in (
            "primary_attempts", "assist_attempts", "fallback_attempts",
            "page_fetch_attempts", "followup_attempts",
            "tavily_basic_credit_equivalent_attempts",
        ):
            object.__setattr__(self, name, _integer(getattr(self, name), default=0, minimum=0, maximum=64))
        for name in (
            "primary_outcome", "assist_outcome", "fallback_outcome",
            "page_fetch_outcome", "followup_outcome",
        ):
            object.__setattr__(self, name, _choice(getattr(self, name), _STAGE_OUTCOMES, "skipped"))
        object.__setattr__(self, "stop_reason", _choice(self.stop_reason, _STOP_REASONS, "failed"))


@dataclass(frozen=True, repr=False)
class SearchOutcome:
    status: SearchOutcomeStatus
    intent: SearchIntent
    response: SearchResponse | None
    assessment: EvidenceAssessment | None
    rendered_context: str
    duration_ms: int = 0
    followup_attempted: bool = False
    execution_summary: SearchExecutionSummary = field(default_factory=SearchExecutionSummary)

    def __post_init__(self) -> None:
        object.__setattr__(self, "status", _choice(self.status, _OUTCOME_STATUS, "failed"))
        object.__setattr__(self, "rendered_context", _text(self.rendered_context, 10_000))
        object.__setattr__(self, "duration_ms", _integer(self.duration_ms, default=0, minimum=0, maximum=3_600_000))

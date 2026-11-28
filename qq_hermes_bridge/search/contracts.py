"""Pure, immutable contracts for native web search and page reading.

This module deliberately has no dependency on bridge runtime globals, provider
transports, or bridge runtime state. Content-bearing and routing objects
suppress ``repr`` so a debugging statement cannot expose queries, URLs,
evidence, provenance, or scalar caller keys.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal


SearchAction = Literal["answer", "search", "clarify"]
QueryPurpose = Literal[
    "primary", "date", "official", "corroboration", "conflict_resolution",
]
CachePolicyClass = Literal["stable", "current", "live", "high_risk"]
ProviderRole = Literal["primary", "assist", "fallback"]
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
_PURPOSES = frozenset({"primary", "date", "official", "corroboration", "conflict_resolution"})
_CACHE_POLICIES = frozenset({"stable", "current", "live", "high_risk"})
_ROLES = frozenset({"primary", "assist", "fallback"})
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


@dataclass(frozen=True, repr=False)
class SearchIntent:
    action: SearchAction
    reason: str
    subject: str
    timezone_name: str = "Asia/Shanghai"

    def __post_init__(self) -> None:
        object.__setattr__(self, "action", _choice(self.action, _ACTIONS, "answer"))
        object.__setattr__(self, "reason", _choice(self.reason, _INTENT_REASONS, "unknown"))
        object.__setattr__(self, "subject", _text(self.subject, 200))
        object.__setattr__(self, "timezone_name", _text(self.timezone_name, 64) or "Asia/Shanghai")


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
        object.__setattr__(self, "excerpt", _text(self.excerpt, 12000))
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
        object.__setattr__(self, "query", _text(self.query, 10_000))
        object.__setattr__(self, "max_results", _integer(self.max_results, default=5, minimum=1, maximum=50))
        object.__setattr__(self, "category", _text(self.category, 32) or "general")
        if self.timeout_seconds is not None:
            try:
                timeout_seconds = float(self.timeout_seconds)
            except (TypeError, ValueError):
                timeout_seconds = None
            if timeout_seconds is None or timeout_seconds != timeout_seconds or timeout_seconds in {float("inf"), float("-inf")}:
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
        object.__setattr__(self, "user_text", _text(self.user_text, 16_000))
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
    tavily_basic_credit_equivalent_attempts: int = 0
    stop_reason: str = "failed"
    deepseek_attempts: int = 0
    deepseek_outcome: str = "skipped"

    def __post_init__(self) -> None:
        for name in (
            "primary_attempts", "assist_attempts", "fallback_attempts", "deepseek_attempts",
            "tavily_basic_credit_equivalent_attempts",
        ):
            object.__setattr__(self, name, _integer(getattr(self, name), default=0, minimum=0, maximum=64))
        for name in (
            "primary_outcome", "assist_outcome", "fallback_outcome", "deepseek_outcome",
        ):
            object.__setattr__(self, name, _choice(getattr(self, name), _STAGE_OUTCOMES, "skipped"))
        object.__setattr__(self, "stop_reason", _choice(self.stop_reason, _STOP_REASONS, "failed"))


@dataclass(frozen=True, repr=False)
class SearchOutcome:
    status: SearchOutcomeStatus
    intent: SearchIntent
    response: SearchResponse | None
    rendered_context: str = ""
    duration_ms: int = 0
    followup_attempted: bool = False
    execution_summary: SearchExecutionSummary = field(default_factory=SearchExecutionSummary)

    def __post_init__(self) -> None:
        object.__setattr__(self, "status", _choice(self.status, _OUTCOME_STATUS, "failed"))
        object.__setattr__(self, "rendered_context", _text(self.rendered_context, 10_000))
        object.__setattr__(self, "duration_ms", _integer(self.duration_ms, default=0, minimum=0, maximum=3_600_000))

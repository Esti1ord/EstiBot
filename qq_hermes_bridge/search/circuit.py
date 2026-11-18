"""Content-free per-route circuit breaker for Search Runtime v2.

The wrapper owns no route identity, configuration source, credential, cache, or
orchestration policy.  It classifies only the fixed bridge-owned provider error
matrix below and performs no retries or sleeps.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import math
from numbers import Real
import threading
import time
from typing import Callable, Literal

from .contracts import (
    Evidence,
    EvidenceProvenance,
    PageVerification,
    SearchExecutionSummary,
    SearchRequest,
    SearchResponse,
)
from .providers.base import SearchProvider


CircuitState = Literal["closed", "open", "half_open"]
FailureClass = Literal["authentication", "rate_limit", "quota", "transport"]

_AUTHENTICATION_ERRORS = frozenset({"missing_api_key", "authentication_required"})
_RATE_LIMIT_ERRORS = frozenset({"rate_limited", "rate_limit"})
_QUOTA_ERRORS = frozenset({"quota_exceeded"})
_TRANSPORT_ERRORS = frozenset({
    "timeout", "network_error", "transport_error", "http_error", "http_status",
    "internal_error",
})
_MAX_FAILURE_COUNT = 32


@dataclass(frozen=True)
class BackoffRange:
    minimum_seconds: float
    maximum_seconds: float

    def __post_init__(self) -> None:
        minimum = _bounded_number(self.minimum_seconds, 1.0, 0.001, 86_400.0)
        maximum = _bounded_number(self.maximum_seconds, minimum, minimum, 86_400.0)
        object.__setattr__(self, "minimum_seconds", minimum)
        object.__setattr__(self, "maximum_seconds", maximum)


@dataclass(frozen=True)
class CircuitPolicy:
    """Fixed class-specific cooldown policy with hard global bounds."""

    transport: BackoffRange = field(default_factory=lambda: BackoffRange(2.0, 30.0))
    rate_limit: BackoffRange = field(default_factory=lambda: BackoffRange(30.0, 300.0))
    quota: BackoffRange = field(default_factory=lambda: BackoffRange(300.0, 3600.0))
    authentication: BackoffRange = field(default_factory=lambda: BackoffRange(60.0, 900.0))
    jitter_ratio: float = 0.20

    def __post_init__(self) -> None:
        for name, hard_limit in (
            ("transport", BackoffRange(2.0, 30.0)),
            ("rate_limit", BackoffRange(30.0, 300.0)),
            ("quota", BackoffRange(300.0, 3600.0)),
            ("authentication", BackoffRange(60.0, 900.0)),
        ):
            value = getattr(self, name)
            if type(value) is not BackoffRange:
                value = hard_limit
            minimum = max(hard_limit.minimum_seconds, value.minimum_seconds)
            maximum = min(hard_limit.maximum_seconds, value.maximum_seconds)
            if maximum < minimum:
                minimum = hard_limit.minimum_seconds
                maximum = hard_limit.maximum_seconds
            object.__setattr__(self, name, BackoffRange(minimum, maximum))
        object.__setattr__(self, "jitter_ratio", _bounded_number(self.jitter_ratio, 0.20, 0.0, 0.50))

    def range_for(self, failure_class: FailureClass) -> BackoffRange:
        return {
            "authentication": self.authentication,
            "rate_limit": self.rate_limit,
            "quota": self.quota,
            "transport": self.transport,
        }[failure_class]


@dataclass(frozen=True)
class CircuitStatus:
    """Safe immutable projection; deliberately excludes route and timestamps."""

    state: CircuitState
    failure_class: str = "none"
    failure_count: int = 0
    probe_in_flight: bool = False
    cooldown_remaining_seconds: int = 0


def classify_provider_error(error_type: object) -> FailureClass | None:
    """Return the fixed failure class; protocol/content failures stay unclassified."""
    if type(error_type) is not str:
        return None
    if error_type in _AUTHENTICATION_ERRORS:
        return "authentication"
    if error_type in _RATE_LIMIT_ERRORS:
        return "rate_limit"
    if error_type in _QUOTA_ERRORS:
        return "quota"
    if error_type in _TRANSPORT_ERRORS:
        return "transport"
    return None


def circuit_rejection() -> SearchResponse:
    """Fixed zero-attempt, zero-cost rejection owned by the bridge."""
    return SearchResponse(False, error_type="circuit_open", execution_summary=SearchExecutionSummary())


def _bounded_number(value: object, default: float, minimum: float, maximum: float) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError, OverflowError):
        parsed = default
    if not math.isfinite(parsed):
        parsed = default
    return max(minimum, min(maximum, parsed))


def _clock_value(source: Callable[[], float]) -> float | None:
    try:
        value = source()
    except BaseException:
        return None
    if not isinstance(value, Real) or isinstance(value, bool):
        return None
    parsed = float(value)
    return parsed if math.isfinite(parsed) else None


def _safe_summary(value: object) -> SearchExecutionSummary | None:
    if type(value) is not SearchExecutionSummary:
        return None
    try:
        if not all(type(getattr(value, name)) is int for name in (
            "primary_attempts", "assist_attempts", "fallback_attempts", "deepseek_attempts",
            "page_fetch_attempts", "followup_attempts",
            "tavily_basic_credit_equivalent_attempts",
        )) or not all(type(getattr(value, name)) is str for name in (
            "primary_outcome", "assist_outcome", "fallback_outcome", "deepseek_outcome",
            "page_fetch_outcome", "followup_outcome", "stop_reason",
        )):
            return None
        safe = SearchExecutionSummary(
            primary_attempts=value.primary_attempts,
            primary_outcome=value.primary_outcome,
            assist_attempts=value.assist_attempts,
            assist_outcome=value.assist_outcome,
            fallback_attempts=value.fallback_attempts,
            fallback_outcome=value.fallback_outcome,
            deepseek_attempts=value.deepseek_attempts,
            deepseek_outcome=value.deepseek_outcome,
            page_fetch_attempts=value.page_fetch_attempts,
            page_fetch_outcome=value.page_fetch_outcome,
            followup_attempts=value.followup_attempts,
            followup_outcome=value.followup_outcome,
            tavily_basic_credit_equivalent_attempts=value.tavily_basic_credit_equivalent_attempts,
            stop_reason=value.stop_reason,
        )
        return safe if safe == value else None
    except BaseException:
        return None


def _safe_provenance(value: object) -> EvidenceProvenance | None:
    if type(value) is not EvidenceProvenance:
        return None
    try:
        if not all(type(getattr(value, name)) is str for name in (
            "provider_key", "role", "query_variant_id", "query_purpose",
        )):
            return None
        if type(value.provider_rank) is not int:
            return None
        if value.provider_score is not None and type(value.provider_score) is not float:
            return None
        if type(value.retrieved_at) is not datetime:
            return None
        if not all(type(getattr(value, name)) is bool for name in (
            "date_constraint_applied", "domain_constraint_applied", "cached",
        )):
            return None
        safe = EvidenceProvenance(
            provider_key=value.provider_key,
            role=value.role,
            query_variant_id=value.query_variant_id,
            query_purpose=value.query_purpose,
            provider_rank=value.provider_rank,
            provider_score=value.provider_score,
            retrieved_at=value.retrieved_at,
            date_constraint_applied=value.date_constraint_applied,
            domain_constraint_applied=value.domain_constraint_applied,
            cached=value.cached,
        )
        return safe if safe == value else None
    except BaseException:
        return None


def _safe_verification(value: object) -> PageVerification | None:
    if type(value) is not PageVerification:
        return None
    try:
        if not all(type(getattr(value, name)) is str for name in (
            "status", "excerpt", "published_at", "error_type",
        )):
            return None
        if value.verified_at is not None and type(value.verified_at) is not datetime:
            return None
        safe = PageVerification(
            status=value.status,
            excerpt=value.excerpt,
            published_at=value.published_at,
            error_type=value.error_type,
            verified_at=value.verified_at,
        )
        return safe if safe == value else None
    except BaseException:
        return None


def _safe_evidence(value: object) -> Evidence | None:
    if type(value) is not Evidence:
        return None
    try:
        if not all(type(getattr(value, name)) is str for name in (
            "title", "url", "snippet", "source", "published_at",
        )) or type(value.original_source) is not bool:
            return None
        if type(value.provenance) is not tuple:
            return None
        provenance = tuple(_safe_provenance(item) for item in value.provenance)
        if any(item is None for item in provenance):
            return None
        verification = _safe_verification(value.page_verification)
        if verification is None:
            return None
        safe = Evidence(
            title=value.title,
            url=value.url,
            snippet=value.snippet,
            source=value.source,
            published_at=value.published_at,
            provenance=tuple(item for item in provenance if item is not None),
            page_verification=verification,
            original_source=value.original_source,
        )
        return safe if safe == value else None
    except BaseException:
        return None


def _safe_response(value: object) -> SearchResponse:
    """Rebuild the exact public contract and reject subclasses/hostile containers."""
    if type(value) is not SearchResponse:
        return SearchResponse(False, error_type="internal_error")
    try:
        if (
            type(value.ok) is not bool
            or type(value.results) is not tuple
            or type(value.error_type) is not str
            or type(value.cached) is not bool
        ):
            return SearchResponse(False, error_type="internal_error")
        summary = _safe_summary(value.execution_summary)
        if summary is None or value.cached:
            return SearchResponse(False, error_type="internal_error")
        evidence = tuple(_safe_evidence(item) for item in value.results)
        if any(item is None for item in evidence):
            return SearchResponse(False, error_type="internal_error")
        safe = SearchResponse(
            value.ok,
            tuple(item for item in evidence if item is not None),
            error_type=value.error_type,
            cached=False,
            execution_summary=summary,
        )
        if safe.ok and not safe.results:
            return SearchResponse(False, error_type="empty_results", execution_summary=summary)
        return safe
    except BaseException:
        return SearchResponse(False, error_type="internal_error")


def _failure_with_summary(response: SearchResponse, error_type: str) -> SearchResponse:
    return SearchResponse(
        False,
        error_type=error_type,
        execution_summary=response.execution_summary,
    )


def _safe_policy(value: object) -> CircuitPolicy:
    if type(value) is not CircuitPolicy:
        return CircuitPolicy()
    try:
        return CircuitPolicy(
            transport=BackoffRange(
                value.transport.minimum_seconds, value.transport.maximum_seconds,
            ),
            rate_limit=BackoffRange(
                value.rate_limit.minimum_seconds, value.rate_limit.maximum_seconds,
            ),
            quota=BackoffRange(value.quota.minimum_seconds, value.quota.maximum_seconds),
            authentication=BackoffRange(
                value.authentication.minimum_seconds, value.authentication.maximum_seconds,
            ),
            jitter_ratio=value.jitter_ratio,
        )
    except BaseException:
        return CircuitPolicy()


class CircuitSearchProvider:
    """Wrap exactly one provider route with a bounded route-wide circuit."""

    def __init__(
        self,
        provider: SearchProvider,
        *,
        policy: CircuitPolicy | None = None,
        monotonic: Callable[[], float] = time.monotonic,
        jitter: Callable[[], float] = lambda: 0.0,
    ) -> None:
        self._provider = provider
        self._policy = _safe_policy(policy)
        self._monotonic = monotonic
        self._jitter = jitter
        self._lock = threading.RLock()
        self._local = threading.local()
        self._state: CircuitState = "closed"
        self._failure_class: FailureClass | None = None
        self._failure_count = 0
        self._next_probe_at = 0.0
        self._probe_in_flight = False
        self._last_clock: float | None = None
        self._epoch = 0

    @property
    def name(self) -> str:
        try:
            value = getattr(self._provider, "name", "circuit-provider")
            return value if type(value) is str else "circuit-provider"
        except BaseException:
            return "circuit-provider"

    def __copy__(self) -> None:
        raise TypeError("circuit providers cannot be copied")

    def __deepcopy__(self, _memo: object) -> None:
        raise TypeError("circuit providers cannot be copied")

    def __reduce__(self) -> None:
        raise TypeError("circuit providers cannot be pickled")

    def _read_clock_locked(self) -> float | None:
        epoch_before_callback = self._epoch
        now = self._read_clock_source()
        if (
            now is None
            or epoch_before_callback != self._epoch
            or (self._last_clock is not None and now < self._last_clock)
        ):
            self._fail_closed_locked(now)
            return None
        self._last_clock = now
        return now

    def _read_clock_source(self) -> float | None:
        if getattr(self._local, "callback_active", False):
            return None
        self._local.callback_active = True
        try:
            return _clock_value(self._monotonic)
        finally:
            self._local.callback_active = False

    def _fail_closed_locked(self, observed_clock: float | None = None) -> None:
        base = (
            observed_clock
            if observed_clock is not None
            else self._last_clock if self._last_clock is not None else 0.0
        )
        self._last_clock = base
        self._state = "open"
        self._failure_class = "transport"
        self._failure_count = max(1, min(_MAX_FAILURE_COUNT, self._failure_count or 1))
        self._next_probe_at = base + self._policy.transport.maximum_seconds
        self._probe_in_flight = False
        self._epoch += 1

    def _jitter_sample(self) -> float:
        if getattr(self._local, "callback_active", False):
            return 0.0
        self._local.callback_active = True
        try:
            try:
                sample = self._jitter()
            except BaseException:
                sample = 0.0
        finally:
            self._local.callback_active = False
        return _bounded_number(sample, 0.0, 0.0, 1.0)

    def _delay_locked(self, failure_class: FailureClass, count: int, sample: float) -> float:
        limits = self._policy.range_for(failure_class)
        exponent = min(_MAX_FAILURE_COUNT - 1, max(0, count - 1))
        base = min(limits.maximum_seconds, limits.minimum_seconds * (2.0 ** exponent))
        jitter = base * self._policy.jitter_ratio * sample
        return max(limits.minimum_seconds, min(limits.maximum_seconds, base + jitter))

    def _record_failure_locked(
        self,
        failure_class: FailureClass,
        now: float,
        jitter_sample: float,
    ) -> None:
        count = self._failure_count + 1 if self._failure_class == failure_class else 1
        self._failure_class = failure_class
        self._failure_count = min(_MAX_FAILURE_COUNT, count)
        self._state = "open"
        self._probe_in_flight = False
        self._next_probe_at = now + self._delay_locked(
            failure_class, self._failure_count, jitter_sample,
        )
        self._epoch += 1

    def _reopen_unclassified_probe_locked(self, now: float, jitter_sample: float) -> None:
        failure_class = self._failure_class or "transport"
        self._record_failure_locked(failure_class, now, jitter_sample)

    def _close_locked(self) -> None:
        self._state = "closed"
        self._failure_class = None
        self._failure_count = 0
        self._next_probe_at = 0.0
        self._probe_in_flight = False
        self._epoch += 1

    @property
    def status(self) -> CircuitStatus:
        with self._lock:
            now = self._read_clock_locked()
            remaining = 0
            if (
                now is not None
                and self._last_clock is not None
                and now >= self._last_clock
                and self._state != "closed"
            ):
                remaining = int(math.ceil(max(0.0, self._next_probe_at - now)))
            return CircuitStatus(
                self._state,
                self._failure_class or "none",
                max(0, min(_MAX_FAILURE_COUNT, self._failure_count)),
                self._probe_in_flight,
                max(0, min(86_400, remaining)),
            )

    def search(self, request: SearchRequest) -> SearchResponse:
        if getattr(self._local, "active", False) or getattr(self._local, "callback_active", False):
            return SearchResponse(False, error_type="internal_error")
        probe = False
        admission_epoch = 0
        with self._lock:
            now = self._read_clock_locked()
            if now is None:
                return circuit_rejection()
            if self._state == "open":
                if now < self._next_probe_at or self._probe_in_flight:
                    return circuit_rejection()
                self._state = "half_open"
                self._probe_in_flight = True
                self._epoch += 1
                probe = True
            elif self._state == "half_open":
                return circuit_rejection()
            admission_epoch = self._epoch

        self._local.active = True
        try:
            try:
                raw = self._provider.search(request)
            except BaseException:
                raw = SearchResponse(False, error_type="internal_error")
            response = _safe_response(raw)
        finally:
            self._local.active = False

        failure_class = classify_provider_error(response.error_type) if not response.ok else None
        jitter_sample = self._jitter_sample() if failure_class is not None or probe else 0.0
        with self._lock:
            finished = self._read_clock_locked()
            if finished is None:
                return _failure_with_summary(response, "internal_error")
            if admission_epoch != self._epoch:
                return response
            if response.ok and response.results:
                self._close_locked()
            elif failure_class is not None:
                self._record_failure_locked(failure_class, finished, jitter_sample)
            elif probe:
                # A content/protocol failure does not become a transport
                # failure, but it also cannot prove the failed route recovered.
                self._reopen_unclassified_probe_locked(finished, jitter_sample)
            return response


__all__ = (
    "BackoffRange",
    "CircuitPolicy",
    "CircuitSearchProvider",
    "CircuitState",
    "CircuitStatus",
    "FailureClass",
    "circuit_rejection",
    "classify_provider_error",
)

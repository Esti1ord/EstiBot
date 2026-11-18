"""Private per-route success cache and deadline-aware single-flight boundary.

The wrapper owns no runtime/configuration state and knows nothing about concrete
provider transports.  A caller injects the exact request normalizer used by the
wrapped route so cache identity matches what that route actually dispatches.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field
import math
from numbers import Real
import threading
import time
from typing import Callable
import weakref

from .circuit import CircuitPolicy, CircuitSearchProvider, CircuitStatus
from .contracts import (
    Evidence,
    SearchExecutionSummary,
    SearchRequest,
    SearchResponse,
)
from .providers.base import SearchProvider


CACHE_POLICY_VERSION = 1
_TRUST_TOKEN = object()
_TRUSTED_RESPONSES: weakref.WeakValueDictionary[int, _TrustedSearchResponse]
_TRUST_LOCK = threading.Lock()


@dataclass(frozen=True)
class SearchCachePolicy:
    """Deterministic bounded TTL policy for one cache wrapper."""

    version: int = CACHE_POLICY_VERSION
    stable_ttl_seconds: float = 2700.0
    current_ttl_seconds: float = 240.0
    live_ttl_seconds: float = 60.0
    high_risk_ttl_seconds: float = 600.0
    max_entries: int = 128

    def __post_init__(self) -> None:
        version = self.version if type(self.version) is int and self.version > 0 else CACHE_POLICY_VERSION
        object.__setattr__(self, "version", min(version, 1_000_000))
        bounds = {
            "stable_ttl_seconds": (2700.0, 1800.0, 3600.0),
            "current_ttl_seconds": (240.0, 180.0, 300.0),
            "live_ttl_seconds": (60.0, 30.0, 90.0),
            "high_risk_ttl_seconds": (600.0, 300.0, 900.0),
        }
        for name, (default, minimum, maximum) in bounds.items():
            value = _finite_number(getattr(self, name), default)
            bounded = 0.0 if value == 0.0 else max(minimum, min(maximum, value))
            object.__setattr__(self, name, bounded)
        maximum = self.max_entries if type(self.max_entries) is int else 128
        object.__setattr__(self, "max_entries", max(1, min(4096, maximum)))

    def ttl_for(self, policy_class: str) -> float:
        return {
            "stable": self.stable_ttl_seconds,
            "current": self.current_ttl_seconds,
            "live": self.live_ttl_seconds,
            "high_risk": self.high_risk_ttl_seconds,
        }.get(policy_class, 0.0)


@dataclass(frozen=True, repr=False)
class _CacheKey:
    route_identity: tuple[str, ...] = field(repr=False)
    policy_version: int
    policy_class: str
    query: str = field(repr=False)
    max_results: int
    category: str
    query_purpose: str


@dataclass(frozen=True, repr=False)
class _TrustedSearchResponse(SearchResponse):
    _trust_token: object = field(default=None, repr=False, compare=False)
    _hit_kind: str = field(default="cache", repr=False, compare=False)


@dataclass(repr=False)
class _CacheEntry:
    expires_at: float
    response: SearchResponse = field(repr=False)


@dataclass(repr=False)
class _Flight:
    event: threading.Event = field(default_factory=threading.Event, repr=False)
    response: SearchResponse | None = field(default=None, repr=False)
    waiters: int = 0
    owner_thread_id: int = field(default=0, repr=False)


_TRUSTED_RESPONSES = weakref.WeakValueDictionary()


def _finite_number(value: object, default: float) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return parsed if math.isfinite(parsed) else default


def _route_identity(value: object) -> tuple[str, ...]:
    if type(value) is str:
        text = value.strip()[:256]
        return (text,) if text else ("private-route",)
    if type(value) is tuple:
        parts = tuple(item.strip()[:256] for item in value[:8] if type(item) is str and item.strip())
        if parts:
            return parts
    return ("private-route",)


def _zero_summary() -> SearchExecutionSummary:
    return SearchExecutionSummary(stop_reason="failed")


def _trusted_hit(response: SearchResponse, *, kind: str) -> SearchResponse:
    safe, cacheable = _safe_owner_response(response)
    if not cacheable:
        return SearchResponse(False, error_type="internal_error")
    trusted = _TrustedSearchResponse(
        ok=True,
        results=safe.results,
        error_type="",
        cached=True,
        execution_summary=_zero_summary(),
        _trust_token=_TRUST_TOKEN,
        _hit_kind=kind,
    )
    with _TRUST_LOCK:
        _TRUSTED_RESPONSES[id(trusted)] = trusted
    return trusted


def is_trusted_cache_response(value: object) -> bool:
    """Return true only for a response minted by this process-local boundary."""
    try:
        if type(value) is not _TrustedSearchResponse or value._trust_token is not _TRUST_TOKEN:
            return False
        with _TRUST_LOCK:
            return _TRUSTED_RESPONSES.get(id(value)) is value
    except Exception:
        return False


def _safe_request(value: object) -> SearchRequest | None:
    if type(value) is not SearchRequest:
        return None
    try:
        if not all(type(item) is str for item in (
            value.query, value.category, value.query_variant_id,
            value.query_purpose, value.cache_policy,
        )):
            return None
        if type(value.max_results) is not int:
            return None
        if value.timeout_seconds is not None and type(value.timeout_seconds) is not float:
            return None
        safe = SearchRequest(
            value.query,
            max_results=value.max_results,
            category=value.category,
            timeout_seconds=value.timeout_seconds,
            query_variant_id=value.query_variant_id,
            query_purpose=value.query_purpose,
            cache_policy=value.cache_policy,
        )
        return safe if safe == value else None
    except Exception:
        return None


def _safe_evidence(value: object) -> Evidence | None:
    if type(value) is not Evidence:
        return None
    try:
        if not all(type(item) is str for item in (
            value.title, value.url, value.snippet, value.source, value.published_at,
        )):
            return None
        if type(value.provenance) is not tuple or type(value.original_source) is not bool:
            return None
        safe = Evidence(
            value.title,
            value.url,
            value.snippet,
            source=value.source,
            published_at=value.published_at,
            provenance=value.provenance,
            page_verification=value.page_verification,
            original_source=value.original_source,
        )
        return safe if safe == value else None
    except Exception:
        return None


def _safe_summary(value: object) -> SearchExecutionSummary | None:
    if type(value) is not SearchExecutionSummary:
        return None
    try:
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
    except Exception:
        return None


def _safe_owner_response(value: object) -> tuple[SearchResponse, bool]:
    """Preserve exact raw accounting while stripping forged cache state."""
    if type(value) is not SearchResponse:
        return SearchResponse(False, error_type="internal_error"), False
    try:
        if (
            type(value.ok) is not bool
            or type(value.results) is not tuple
            or type(value.error_type) is not str
            or type(value.cached) is not bool
            or type(value.execution_summary) is not SearchExecutionSummary
        ):
            return SearchResponse(False, error_type="internal_error"), False
        summary = _safe_summary(value.execution_summary)
        if summary is None:
            return SearchResponse(False, error_type="internal_error"), False
        evidence = tuple(_safe_evidence(item) for item in value.results)
        if any(item is None for item in evidence):
            return SearchResponse(False, error_type="internal_error"), False
        safe = SearchResponse(
            value.ok,
            tuple(item for item in evidence if item is not None),
            error_type=value.error_type,
            cached=False,
            execution_summary=summary,
        )
        if not safe.ok or not safe.results:
            failed = safe if not safe.ok else SearchResponse(False, error_type="empty_results", execution_summary=summary)
            return failed, False
        return safe, value.cached is False
    except Exception:
        return SearchResponse(False, error_type="internal_error"), False


class CachedSearchProvider:
    """Wrap exactly one provider route with a bounded cache and single-flight."""

    def __init__(
        self,
        provider: SearchProvider,
        *,
        provider_identity: object,
        request_normalizer: Callable[[SearchRequest], SearchRequest],
        policy: SearchCachePolicy | None = None,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self._provider = provider
        self._provider_identity = _route_identity(provider_identity)
        self._request_normalizer = request_normalizer
        self._policy = policy if type(policy) is SearchCachePolicy else SearchCachePolicy()
        self._monotonic = monotonic
        self._lock = threading.Lock()
        self._cache: OrderedDict[_CacheKey, _CacheEntry] = OrderedDict()
        self._inflight: dict[_CacheKey, _Flight] = {}
        self._last_clock: float | None = None

    @property
    def name(self) -> str:
        try:
            value = getattr(self._provider, "name", "cached-provider")
            return value if type(value) is str else "cached-provider"
        except Exception:
            return "cached-provider"

    def _read_clock_locked(self) -> float | None:
        try:
            value = self._monotonic()
        except BaseException:
            self._cache.clear()
            return None
        if not isinstance(value, Real) or isinstance(value, bool):
            self._cache.clear()
            return None
        parsed = float(value)
        if not math.isfinite(parsed) or (self._last_clock is not None and parsed < self._last_clock):
            self._cache.clear()
            return None
        self._last_clock = parsed
        return parsed

    def _key(self, request: SearchRequest) -> _CacheKey:
        return _CacheKey(
            self._provider_identity,
            self._policy.version,
            request.cache_policy,
            request.query,
            request.max_results,
            request.category,
            request.query_purpose,
        )

    def _normalize(self, request: object) -> SearchRequest | None:
        safe = _safe_request(request)
        if safe is None or not callable(self._request_normalizer):
            return None
        try:
            normalized = _safe_request(self._request_normalizer(safe))
            if normalized is None:
                return None
            # Timeout and caller metadata are not part of the fingerprint, but
            # the actual owner/waiter call still receives the caller's values.
            return SearchRequest(
                normalized.query,
                max_results=normalized.max_results,
                category=normalized.category,
                timeout_seconds=safe.timeout_seconds,
                query_variant_id=safe.query_variant_id,
                query_purpose=normalized.query_purpose,
                cache_policy=safe.cache_policy,
            )
        except BaseException:
            return None

    def search(self, request: SearchRequest) -> SearchResponse:
        call_started = time.monotonic()
        normalized = self._normalize(request)
        if normalized is None or not normalized.query:
            return SearchResponse(False, error_type="invalid_request")
        normalized = self._with_remaining_timeout(normalized, call_started)
        if normalized is None:
            return SearchResponse(False, error_type="timeout")
        key = self._key(normalized)
        with self._lock:
            now = self._read_clock_locked()
            if now is not None:
                entry = self._cache.get(key)
                if entry is not None:
                    if now < entry.expires_at:
                        self._cache.move_to_end(key)
                        return _trusted_hit(entry.response, kind="cache")
                    self._cache.pop(key, None)
            flight = self._inflight.get(key)
            if flight is None:
                if len(self._inflight) >= self._policy.max_entries:
                    return SearchResponse(False, error_type="busy")
                flight = _Flight(owner_thread_id=threading.get_ident())
                self._inflight[key] = flight
                owner = True
            else:
                if flight.owner_thread_id == threading.get_ident():
                    return SearchResponse(False, error_type="internal_error")
                flight.waiters += 1
                owner = False

        if not owner:
            remaining = self._with_remaining_timeout(normalized, call_started)
            if remaining is None:
                with self._lock:
                    flight.waiters = max(0, flight.waiters - 1)
                return SearchResponse(False, error_type="timeout")
            timeout = remaining.timeout_seconds
            completed = flight.event.wait(timeout=timeout)
            with self._lock:
                flight.waiters = max(0, flight.waiters - 1)
                response = flight.response or SearchResponse(False, error_type="internal_error")
            if not completed:
                return SearchResponse(False, error_type="timeout")
            if response.ok:
                return _trusted_hit(response, kind="coalesced")
            waiter_response, _ = _safe_owner_response(response)
            return waiter_response

        try:
            try:
                dispatched = self._with_remaining_timeout(normalized, call_started)
                if dispatched is None:
                    raw_response = SearchResponse(False, error_type="timeout")
                else:
                    raw_response = self._provider.search(dispatched)
            except BaseException:
                raw_response = SearchResponse(False, error_type="internal_error")
            response, cacheable = _safe_owner_response(raw_response)
            shared_response, _ = _safe_owner_response(response)
            with self._lock:
                completed_at = self._read_clock_locked()
                ttl = self._policy.ttl_for(normalized.cache_policy)
                if cacheable and response.ok and completed_at is not None and ttl > 0.0:
                    self._cache.pop(key, None)
                    self._cache[key] = _CacheEntry(completed_at + ttl, shared_response)
                    while len(self._cache) > self._policy.max_entries:
                        self._cache.popitem(last=False)
                flight.response = shared_response
                flight.event.set()
                # Existing waiters retain the flight object directly.  Remove
                # it at publication so a request arriving after completion can
                # never reuse a failure or an uncacheable success.
                if self._inflight.get(key) is flight:
                    self._inflight.pop(key, None)
            return response
        finally:
            # Defensive cleanup if an unforeseen interpreter-level failure
            # occurs between owner election and publication.
            with self._lock:
                if not flight.event.is_set():
                    flight.response = SearchResponse(False, error_type="internal_error")
                    flight.event.set()
                if self._inflight.get(key) is flight:
                    self._inflight.pop(key, None)

    @staticmethod
    def _with_remaining_timeout(
        request: SearchRequest,
        call_started: float,
    ) -> SearchRequest | None:
        timeout = request.timeout_seconds
        if timeout is None:
            return request
        remaining = timeout - max(0.0, time.monotonic() - call_started)
        if not math.isfinite(remaining) or remaining <= 0.0:
            return None
        return SearchRequest(
            request.query,
            max_results=request.max_results,
            category=request.category,
            timeout_seconds=remaining,
            query_variant_id=request.query_variant_id,
            query_purpose=request.query_purpose,
            cache_policy=request.cache_policy,
        )


@dataclass(frozen=True, repr=False)
class ProviderRouteStack:
    """Explicit cache-outer/circuit-inner composition for one provider route."""

    cache: CachedSearchProvider = field(repr=False)
    circuit: CircuitSearchProvider = field(repr=False)

    @property
    def name(self) -> str:
        return self.cache.name

    def search(self, request: SearchRequest) -> SearchResponse:
        return self.cache.search(request)

    @property
    def circuit_status(self) -> CircuitStatus:
        return self.circuit.status


def compose_provider_route(
    provider: SearchProvider,
    *,
    provider_identity: object,
    request_normalizer: Callable[[SearchRequest], SearchRequest],
    cache_policy: SearchCachePolicy | None = None,
    circuit_policy: CircuitPolicy | None = None,
    cache_monotonic: Callable[[], float] = time.monotonic,
    circuit_monotonic: Callable[[], float] = time.monotonic,
    jitter: Callable[[], float] = lambda: 0.0,
) -> ProviderRouteStack:
    """Build cache(single-flight(circuit(raw provider))) without runtime wiring."""
    circuit = CircuitSearchProvider(
        provider,
        policy=circuit_policy,
        monotonic=circuit_monotonic,
        jitter=jitter,
    )
    cache = CachedSearchProvider(
        circuit,
        provider_identity=provider_identity,
        request_normalizer=request_normalizer,
        policy=cache_policy,
        monotonic=cache_monotonic,
    )
    return ProviderRouteStack(cache, circuit)


__all__ = [
    "CACHE_POLICY_VERSION",
    "CachedSearchProvider",
    "ProviderRouteStack",
    "SearchCachePolicy",
    "compose_provider_route",
    "is_trusted_cache_response",
]

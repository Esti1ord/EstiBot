from __future__ import annotations

import ast
import copy
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date
from pathlib import Path
import re
import pickle
import threading
import time

import pytest

from qq_hermes_bridge.search import cache, contracts, orchestrator


def evidence(label: str = "one") -> contracts.Evidence:
    return contracts.Evidence(
        f"Acme public fact {label}",
        f"https://{label}.example.org/article",
        f"Acme public fact {label} detailed information",
    )


def success(label: str = "one", *, dispatched: int = 1, cached: bool = False) -> contracts.SearchResponse:
    return contracts.SearchResponse(
        True,
        (evidence(label),),
        cached=cached,
        execution_summary=contracts.SearchExecutionSummary(
            primary_attempts=1,
            primary_outcome="ok",
            tavily_basic_credit_equivalent_attempts=dispatched,
            stop_reason="sufficient",
        ),
    )


def normalize(request: contracts.SearchRequest) -> contracts.SearchRequest:
    query = re.sub(r"\[CQ:[^\]]*\]|@\S+", " ", request.query)
    query = " ".join(query.split()).strip().casefold()[:200]
    category = request.category if request.category in {"general", "news"} else "general"
    return contracts.SearchRequest(
        query,
        max_results=min(20, request.max_results),
        category=category,
        timeout_seconds=request.timeout_seconds,
        query_variant_id=request.query_variant_id,
        query_purpose=request.query_purpose,
        cache_policy=request.cache_policy,
    )


class Provider:
    name = "private-provider-name"

    def __init__(self, values=()):
        self.values = list(values)
        self.calls: list[contracts.SearchRequest] = []

    def search(self, request: contracts.SearchRequest) -> contracts.SearchResponse:
        self.calls.append(request)
        value = self.values.pop(0) if self.values else success(str(len(self.calls)))
        if isinstance(value, BaseException):
            raise value
        return value


def wrapper(provider: object, **kwargs) -> cache.CachedSearchProvider:
    return cache.CachedSearchProvider(
        provider,
        provider_identity=("tavily", "private-route-identity"),
        request_normalizer=normalize,
        **kwargs,
    )


def test_cache_import_boundary_is_pure_and_private():
    tree = ast.parse(Path(cache.__file__).read_text(encoding="utf-8"))
    imported = " ".join(
        [alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names]
        + [node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
    )
    for forbidden in (
        "runtime", "search_service", "orchestrator", "planner", "ranking",
        "assessment", "prompt", "config", "tavily", "anysearch", "searxng",
        "subprocess", "asyncio", "hermes", "session", "httpx",
    ):
        assert forbidden not in imported
    assert "_CacheKey" not in cache.__all__


def test_default_policy_uses_approved_deterministic_ranges_and_version():
    policy = cache.SearchCachePolicy()
    assert policy.version == cache.CACHE_POLICY_VERSION
    assert 1800 <= policy.ttl_for("stable") <= 3600
    assert 180 <= policy.ttl_for("current") <= 300
    assert 30 <= policy.ttl_for("live") <= 90
    assert 300 <= policy.ttl_for("high_risk") <= 900
    assert policy.ttl_for("forged") == 0
    bounded = cache.SearchCachePolicy(
        stable_ttl_seconds=-1,
        current_ttl_seconds=float("nan"),
        live_ttl_seconds=999,
        high_risk_ttl_seconds=9999,
        max_entries=99999,
    )
    assert bounded.stable_ttl_seconds == 1800
    assert bounded.current_ttl_seconds == 240
    assert bounded.live_ttl_seconds == 90
    assert bounded.high_risk_ttl_seconds == 900
    assert bounded.max_entries == 4096


def test_key_uses_normalized_dispatched_shape_and_omits_timeout_variant_metadata():
    provider = Provider()
    target = wrapper(provider)
    first = target.search(contracts.SearchRequest(
        "[CQ:at,qq=123] @member Public Topic", max_results=40,
        category="invalid", timeout_seconds=0.1, query_variant_id="plan-a",
        query_purpose="official",
    ))
    second = target.search(contracts.SearchRequest(
        "public topic", max_results=40, category="general", timeout_seconds=9,
        query_variant_id="plan-b", query_purpose="official",
    ))
    assert first.ok and not cache.is_trusted_cache_response(first)
    assert second.ok and cache.is_trusted_cache_response(second)
    assert len(provider.calls) == 1
    assert provider.calls[0].query == "public topic"
    assert provider.calls[0].max_results == 20
    private_key = next(iter(target._cache))
    assert "public topic" not in repr(private_key)
    assert "private-route-identity" not in repr(private_key)


@pytest.mark.parametrize("field,changed", [
    ("query", "different topic"),
    ("max_results", 4),
    ("category", "news"),
    ("query_purpose", "corroboration"),
    ("cache_policy", "current"),
])
def test_key_isolates_each_dispatched_or_policy_dimension(field, changed):
    provider = Provider()
    target = wrapper(provider)
    base = contracts.SearchRequest("public topic", max_results=5)
    assert target.search(base).ok
    assert target.search(replace(base, **{field: changed})).ok
    assert len(provider.calls) == 2


def test_cache_and_inflight_are_independent_per_wrapper_and_route():
    provider = Provider()
    first = wrapper(provider)
    second = cache.CachedSearchProvider(
        provider,
        provider_identity=("anysearch", "other-private-route"),
        request_normalizer=normalize,
    )
    request = contracts.SearchRequest("public topic")
    first.search(request)
    second.search(request)
    assert len(provider.calls) == 2


def test_policy_discriminator_prevents_stable_entry_from_serving_stricter_intents():
    provider = Provider()
    target = wrapper(provider)
    for policy_class in ("stable", "current", "live", "high_risk"):
        response = target.search(contracts.SearchRequest("same topic", cache_policy=policy_class))
        assert not cache.is_trusted_cache_response(response)
    for policy_class in ("stable", "current", "live", "high_risk"):
        assert cache.is_trusted_cache_response(
            target.search(contracts.SearchRequest("same topic", cache_policy=policy_class))
        )
    assert len(provider.calls) == 4


def test_ttl_starts_at_completion_and_expires_at_exact_boundary():
    clock = [10.0]

    class SlowProvider(Provider):
        def search(self, request):
            self.calls.append(request)
            clock[0] = 20.0
            return success("ttl")

    provider = SlowProvider()
    policy = cache.SearchCachePolicy(
        stable_ttl_seconds=1800,
    )
    target = wrapper(provider, policy=policy, monotonic=lambda: clock[0])
    request = contracts.SearchRequest("public topic")
    target.search(request)
    clock[0] = 1819.999
    assert cache.is_trusted_cache_response(target.search(request))
    clock[0] = 1820.0
    assert not cache.is_trusted_cache_response(target.search(request))
    assert len(provider.calls) == 2


@pytest.mark.parametrize(("policy_class", "ttl"), [
    ("stable", 1800.0),
    ("current", 180.0),
    ("live", 30.0),
    ("high_risk", 300.0),
])
def test_every_policy_class_uses_its_own_exact_expiry(policy_class, ttl):
    clock = [100.0]
    provider = Provider()
    policy = cache.SearchCachePolicy(
        stable_ttl_seconds=1800,
        current_ttl_seconds=180,
        live_ttl_seconds=30,
        high_risk_ttl_seconds=300,
    )
    target = wrapper(provider, policy=policy, monotonic=lambda: clock[0])
    request = contracts.SearchRequest("public topic", cache_policy=policy_class)
    target.search(request)
    clock[0] = 100.0 + ttl - 0.001
    assert cache.is_trusted_cache_response(target.search(request))
    clock[0] = 100.0 + ttl
    assert not cache.is_trusted_cache_response(target.search(request))
    assert len(provider.calls) == 2


@pytest.mark.parametrize("bad_clock", [float("nan"), float("inf"), "not-a-clock", True])
def test_nonfinite_or_nonnumeric_clock_disables_reuse_without_blocking_provider(bad_clock):
    provider = Provider()
    target = wrapper(provider, monotonic=lambda: bad_clock)
    request = contracts.SearchRequest("public topic")
    assert target.search(request).ok
    assert target.search(request).ok
    assert len(provider.calls) == 2


def test_decreasing_completion_clock_does_not_create_cache_entry():
    values = iter((10.0, 9.0, 11.0, 12.0))
    provider = Provider()
    target = wrapper(provider, monotonic=lambda: next(values))
    request = contracts.SearchRequest("public topic")
    assert target.search(request).ok
    assert target.search(request).ok
    assert len(provider.calls) == 2


def test_clock_reversal_clears_existing_entries_before_clock_recovers():
    clock = [10.0]
    provider = Provider()
    target = wrapper(provider, monotonic=lambda: clock[0])
    request = contracts.SearchRequest("public topic")
    target.search(request)
    clock[0] = 9.0
    assert not cache.is_trusted_cache_response(target.search(request))
    clock[0] = 11.0
    assert not cache.is_trusted_cache_response(target.search(request))
    assert cache.is_trusted_cache_response(target.search(request))
    assert len(provider.calls) == 3


def test_key_preserves_case_when_the_dispatched_normalizer_preserves_case():
    provider = Provider()

    def case_sensitive(request):
        return contracts.SearchRequest(
            request.query.strip(),
            max_results=request.max_results,
            category=request.category,
            timeout_seconds=request.timeout_seconds,
            query_variant_id=request.query_variant_id,
            query_purpose=request.query_purpose,
            cache_policy=request.cache_policy,
        )

    target = cache.CachedSearchProvider(
        provider,
        provider_identity=("route", "private"),
        request_normalizer=case_sensitive,
    )
    target.search(contracts.SearchRequest("US"))
    target.search(contracts.SearchRequest("us"))
    assert [item.query for item in provider.calls] == ["US", "us"]


@pytest.mark.parametrize("value", [
    contracts.SearchResponse(False, error_type="timeout"),
    contracts.SearchResponse(False, error_type="authentication_required"),
    contracts.SearchResponse(True, ()),
    RuntimeError("private response body"),
    object(),
])
def test_failures_empty_malformed_and_exceptions_are_never_cached(value):
    provider = Provider([value, value])
    target = wrapper(provider)
    request = contracts.SearchRequest("public topic")
    assert not target.search(request).ok
    assert not target.search(request).ok
    assert len(provider.calls) == 2


def test_forged_raw_cached_flag_is_stripped_and_prevents_caching():
    provider = Provider([success("forged", cached=True), success("real")])
    target = wrapper(provider)
    request = contracts.SearchRequest("public topic")
    first = target.search(request)
    second = target.search(request)
    assert first.ok and first.cached is False
    assert second.ok and not cache.is_trusted_cache_response(second)
    assert len(provider.calls) == 2


def test_arbitrary_response_subclass_cannot_mint_trusted_cache_state():
    class Forged(contracts.SearchResponse):
        pass

    forged = Forged(True, (evidence(),), cached=True)
    provider = Provider([forged, forged])
    target = wrapper(provider)
    request = contracts.SearchRequest("public topic")
    assert not target.search(request).ok
    assert not target.search(request).ok
    assert not cache.is_trusted_cache_response(forged)
    assert len(provider.calls) == 2


def test_trusted_marker_rejects_copy_replace_pickle_and_subclass_attacks():
    provider = Provider([success("trusted")])
    target = wrapper(provider)
    request = contracts.SearchRequest("public topic")
    target.search(request)
    trusted = target.search(request)
    assert cache.is_trusted_cache_response(trusted)

    class Forged(type(trusted)):
        pass

    attacks = (
        copy.copy(trusted),
        copy.deepcopy(trusted),
        replace(trusted, results=(evidence("replaced"),)),
        pickle.loads(pickle.dumps(trusted)),
        Forged(
            True,
            (evidence("subclass"),),
            cached=True,
            _trust_token=trusted._trust_token,
        ),
    )
    assert all(not cache.is_trusted_cache_response(value) for value in attacks)


def test_cache_hit_preserves_evidence_but_has_zero_provider_accounting():
    provider = Provider([success("accounting", dispatched=1)])
    target = wrapper(provider)
    request = contracts.SearchRequest("public topic")
    owner = target.search(request)
    hit = target.search(request)
    assert owner.execution_summary.primary_attempts == 1
    assert owner.execution_summary.tavily_basic_credit_equivalent_attempts == 1
    assert hit.results == owner.results
    assert hit.execution_summary.primary_attempts == 0
    assert hit.execution_summary.tavily_basic_credit_equivalent_attempts == 0
    assert hit.cached is True and cache.is_trusted_cache_response(hit)


def test_owner_and_hit_mutation_cannot_poison_cached_evidence():
    provider = Provider([success("immutable")])
    target = wrapper(provider)
    request = contracts.SearchRequest("public topic")
    owner = target.search(request)
    object.__setattr__(owner.results[0], "snippet", "poisoned owner content")
    first_hit = target.search(request)
    assert "poisoned" not in first_hit.results[0].snippet
    object.__setattr__(first_hit.results[0], "snippet", "poisoned hit content")
    second_hit = target.search(request)
    assert "poisoned" not in second_hit.results[0].snippet
    assert len(provider.calls) == 1


def test_one_owner_many_waiters_and_coalesced_hits_have_zero_cost():
    entered = threading.Event()
    release = threading.Event()

    class SlowProvider(Provider):
        def search(self, request):
            self.calls.append(request)
            entered.set()
            assert release.wait(timeout=2)
            return success("coalesced")

    provider = SlowProvider()
    target = wrapper(provider)
    request = contracts.SearchRequest("public topic", timeout_seconds=1)
    with ThreadPoolExecutor(max_workers=16) as pool:
        futures = [pool.submit(target.search, request) for _ in range(16)]
        assert entered.wait(timeout=1)
        time.sleep(0.03)
        release.set()
        responses = [future.result(timeout=2) for future in futures]
    assert len(provider.calls) == 1
    assert sum(not cache.is_trusted_cache_response(item) for item in responses) == 1
    assert all(item.ok for item in responses)
    assert sum(item.execution_summary.tavily_basic_credit_equivalent_attempts for item in responses) == 1


def test_waiter_timeout_does_not_cancel_owner_or_start_replacement():
    entered = threading.Event()
    release = threading.Event()

    class SlowProvider(Provider):
        def search(self, request):
            self.calls.append(request)
            entered.set()
            assert release.wait(timeout=2)
            return success("survivor")

    provider = SlowProvider()
    target = wrapper(provider)
    with ThreadPoolExecutor(max_workers=3) as pool:
        owner = pool.submit(target.search, contracts.SearchRequest("same", timeout_seconds=1))
        assert entered.wait(timeout=1)
        short = pool.submit(target.search, contracts.SearchRequest("same", timeout_seconds=0.02))
        assert short.result(timeout=1).error_type == "timeout"
        late = pool.submit(target.search, contracts.SearchRequest("same", timeout_seconds=1))
        time.sleep(0.03)
        assert len(provider.calls) == 1
        release.set()
        assert owner.result(timeout=1).ok
        late_result = late.result(timeout=1)
    assert cache.is_trusted_cache_response(late_result)
    assert len(provider.calls) == 1
    assert cache.is_trusted_cache_response(target.search(contracts.SearchRequest("same")))


def test_failed_owner_wakes_waiters_and_route_recovery_is_observable():
    entered = threading.Event()
    release = threading.Event()

    class RecoveringProvider(Provider):
        def search(self, request):
            self.calls.append(request)
            if len(self.calls) == 1:
                entered.set()
                release.wait(timeout=1)
                return contracts.SearchResponse(False, error_type="rate_limit")
            return success("recovered")

    provider = RecoveringProvider()
    target = wrapper(provider)
    request = contracts.SearchRequest("public topic", timeout_seconds=1)
    with ThreadPoolExecutor(max_workers=2) as pool:
        owner = pool.submit(target.search, request)
        assert entered.wait(timeout=1)
        waiter = pool.submit(target.search, request)
        release.set()
        assert not owner.result(timeout=1).ok
        assert not waiter.result(timeout=1).ok
    recovered = target.search(request)
    assert recovered.ok and not cache.is_trusted_cache_response(recovered)
    assert len(provider.calls) == 2


def test_late_joiner_after_failed_publication_starts_recovery_immediately():
    entered = threading.Event()
    release = threading.Event()
    allow_waiter_return = threading.Event()

    class BlockingEvent:
        def __init__(self):
            self.inner = threading.Event()

        def set(self):
            self.inner.set()

        def is_set(self):
            return self.inner.is_set()

        def wait(self, timeout=None):
            completed = self.inner.wait(timeout)
            if completed:
                allow_waiter_return.wait(timeout=1)
            return completed

    class RecoveringProvider(Provider):
        def search(self, request):
            self.calls.append(request)
            if len(self.calls) == 1:
                entered.set()
                release.wait(timeout=1)
                return contracts.SearchResponse(False, error_type="transport")
            return success("recovered-late")

    provider = RecoveringProvider()
    target = wrapper(provider)
    request = contracts.SearchRequest("public topic", timeout_seconds=1)
    with ThreadPoolExecutor(max_workers=3) as pool:
        owner = pool.submit(target.search, request)
        assert entered.wait(timeout=1)
        with target._lock:
            flight = next(iter(target._inflight.values()))
            flight.event = BlockingEvent()
        waiter = pool.submit(target.search, request)
        for _ in range(100):
            with target._lock:
                if flight.waiters == 1:
                    break
            time.sleep(0.001)
        assert flight.waiters == 1
        release.set()
        assert not owner.result(timeout=1).ok
        late = target.search(request)
        allow_waiter_return.set()
        assert not waiter.result(timeout=1).ok
    assert late.ok and not cache.is_trusted_cache_response(late)
    assert len(provider.calls) == 2


def test_reentrant_identical_request_fails_closed_without_deadlock():
    holder = {}

    class ReentrantProvider(Provider):
        def search(self, request):
            self.calls.append(request)
            nested = holder["target"].search(request)
            assert not nested.ok and nested.error_type == "internal_error"
            return success("outer")

    provider = ReentrantProvider()
    target = wrapper(provider)
    holder["target"] = target
    result = target.search(contracts.SearchRequest("same", timeout_seconds=0.5))
    assert result.ok
    assert len(provider.calls) == 1


def test_normalization_time_is_deducted_from_waiter_and_owner_timeout():
    observed = []

    def slow_normalize(request):
        time.sleep(0.02)
        return normalize(request)

    class ObservingProvider(Provider):
        def search(self, request):
            observed.append(request.timeout_seconds)
            return success("remaining")

    target = cache.CachedSearchProvider(
        ObservingProvider(),
        provider_identity=("tavily", "private-route"),
        request_normalizer=slow_normalize,
    )
    result = target.search(contracts.SearchRequest("same", timeout_seconds=0.1))
    assert result.ok
    assert observed and 0.001 <= observed[0] < 0.09


def test_bounded_lru_eviction_is_deterministic():
    provider = Provider()
    target = wrapper(provider, policy=cache.SearchCachePolicy(max_entries=2))
    for query in ("a", "b"):
        target.search(contracts.SearchRequest(query))
    assert cache.is_trusted_cache_response(target.search(contracts.SearchRequest("a")))
    target.search(contracts.SearchRequest("c"))
    assert not cache.is_trusted_cache_response(target.search(contracts.SearchRequest("b")))
    assert [request.query for request in provider.calls] == ["a", "b", "c", "b"]


def test_hostile_request_normalizer_and_provider_fail_closed_without_leakage():
    secret = "private-query-975688631"

    def hostile(_request):
        raise RuntimeError(secret)

    provider = Provider()
    target = cache.CachedSearchProvider(
        provider,
        provider_identity=("tavily", secret),
        request_normalizer=hostile,
    )
    result = target.search(contracts.SearchRequest(secret))
    assert result.error_type == "invalid_request"
    assert not provider.calls
    assert secret not in repr(target)
    assert secret not in repr(result)


def test_high_volume_reuse_stays_bounded_and_does_not_create_worker_threads():
    provider = Provider()
    target = wrapper(provider, policy=cache.SearchCachePolicy(max_entries=8))
    before = {thread.ident for thread in threading.enumerate()}
    for index in range(2000):
        target.search(contracts.SearchRequest(f"topic {index % 16}"))
    after = {thread.ident for thread in threading.enumerate()}
    assert before == after
    assert len(provider.calls) > 8
    assert len(target._cache) <= 8
    assert not target._inflight


def test_distinct_inflight_keys_are_bounded_under_hostile_contention():
    entered = threading.Event()
    release = threading.Event()

    class BlockingProvider(Provider):
        def search(self, request):
            self.calls.append(request)
            entered.set()
            release.wait(timeout=1)
            return success(request.query)

    provider = BlockingProvider()
    target = wrapper(provider, policy=cache.SearchCachePolicy(max_entries=2))
    with ThreadPoolExecutor(max_workers=3) as pool:
        first = pool.submit(target.search, contracts.SearchRequest("one", timeout_seconds=1))
        assert entered.wait(timeout=1)
        second = pool.submit(target.search, contracts.SearchRequest("two", timeout_seconds=1))
        for _ in range(100):
            with target._lock:
                if len(target._inflight) == 2:
                    break
            time.sleep(0.001)
        rejected = target.search(contracts.SearchRequest("three", timeout_seconds=1))
        assert rejected.error_type == "busy"
        assert len(target._inflight) == 2
        release.set()
        assert first.result(timeout=1).ok
        assert second.result(timeout=1).ok


def test_orchestrator_marks_only_trusted_hits_cached_and_refunds_attempt_cost():
    provider = Provider([success("orchestrated")])
    cached_provider = wrapper(provider)
    intent = contracts.SearchIntent(
        "search", "external_fact", "Acme public fact orchestrated",
        volatility="stable", risk="external_fact",
    )
    plan = contracts.RetrievalPlan(
        "cache-integration",
        intent,
        (contracts.QueryVariant("one", intent.subject, "primary"),),
        budget=contracts.RetrievalBudget(
            tavily_basic_request_limit=1,
            anysearch_call_limit=0,
            searxng_call_limit=0,
            page_fetch_limit=0,
        ),
    )

    def execute():
        return orchestrator.execute_plan(
            plan,
            primary=cached_provider,
            operational_date=date(2026, 7, 12),
            monotonic=time.monotonic,
        )

    owner = execute()
    hit = execute()
    assert owner.response.execution_summary.primary_attempts == 1
    assert owner.response.execution_summary.tavily_basic_credit_equivalent_attempts == 1
    assert owner.response.results[0].provenance[0].cached is False
    assert hit.response.execution_summary.primary_attempts == 0
    assert hit.response.execution_summary.primary_outcome == "cache_hit"
    assert hit.response.execution_summary.tavily_basic_credit_equivalent_attempts == 0
    assert hit.response.results[0].provenance[0].cached is True
    assert len(provider.calls) == 1


def test_unusable_cache_hit_still_has_zero_attempts_and_cache_hit_outcome():
    unsafe = contracts.Evidence(
        "Acme public fact unsafe",
        "ftp://private.example.invalid/result",
        "Acme public fact unsafe detailed information",
    )
    provider = Provider([contracts.SearchResponse(True, (unsafe,))])
    cached_provider = wrapper(provider)
    request = contracts.SearchRequest("Acme public fact unsafe", max_results=50)
    cached_provider.search(request)
    intent = contracts.SearchIntent(
        "search", "external_fact", request.query,
        volatility="stable", risk="external_fact",
    )
    plan = contracts.RetrievalPlan(
        "unusable-cache-hit",
        intent,
        (contracts.QueryVariant("one", request.query, "primary"),),
        budget=contracts.RetrievalBudget(
            tavily_basic_request_limit=1,
            anysearch_call_limit=0,
            searxng_call_limit=0,
            page_fetch_limit=0,
        ),
    )
    result = orchestrator.execute_plan(
        plan,
        primary=cached_provider,
        operational_date=date(2026, 7, 12),
        monotonic=time.monotonic,
    )
    summary = result.response.execution_summary
    assert not result.response.results
    assert summary.primary_attempts == 0
    assert summary.primary_outcome == "cache_hit"
    assert summary.tavily_basic_credit_equivalent_attempts == 0
    assert len(provider.calls) == 1


def test_orchestrator_policy_mapping_uses_strictest_current_or_live_class():
    assert orchestrator.SearchOrchestrator._cache_policy(
        contracts.SearchIntent("search", "external_fact", "x", risk="high_risk_metric")
    ) == "high_risk"
    assert orchestrator.SearchOrchestrator._cache_policy(
        contracts.SearchIntent("search", "current", "x", volatility="current", risk="high_risk_metric")
    ) == "current"
    assert orchestrator.SearchOrchestrator._cache_policy(
        contracts.SearchIntent("search", "event_schedule", "x", volatility="live", risk="high_risk_metric")
    ) == "live"


def test_cached_targeted_followup_has_zero_role_and_followup_attempts():
    weak = contracts.Evidence(
        "HLE vs BLG final",
        "https://one.example.org/article",
        "2026-07-11 HLE vs BLG final schedule",
        published_at="2026-07-11",
    )
    strong = contracts.Evidence(
        "HLE vs BLG final",
        "https://two.example.org/article",
        "2026-07-12 HLE vs BLG final schedule",
        published_at="2026-07-12",
    )
    provider = Provider([
        contracts.SearchResponse(True, (weak,)),
        contracts.SearchResponse(True, (strong,)),
    ])
    cached_provider = wrapper(provider)
    target = contracts.RetrievalPlan(
        "cached-followup",
        contracts.SearchIntent(
            "search", "event_schedule", "HLE vs BLG final",
            volatility="live", answer_slot="event_matchup",
            target_date=date(2026, 7, 12),
        ),
        (contracts.QueryVariant(
            "base", "HLE vs BLG final", "primary",
            target_date=date(2026, 7, 12),
        ),),
        budget=contracts.RetrievalBudget(
            tavily_basic_request_limit=2,
            anysearch_call_limit=0,
            searxng_call_limit=0,
            page_fetch_limit=0,
        ),
    )

    def execute():
        return orchestrator.execute_plan(
            target,
            primary=cached_provider,
            operational_date=date(2026, 7, 12),
            monotonic=time.monotonic,
        )

    first = execute()
    second = execute()
    assert first.response.execution_summary.followup_attempts == 1
    assert len(provider.calls) == 2
    summary = second.response.execution_summary
    assert summary.primary_attempts == 0
    assert summary.primary_outcome == "cache_hit"
    assert summary.followup_attempts == 0
    assert summary.followup_outcome == "cache_hit"

from __future__ import annotations

import ast
import copy
from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError
from datetime import date
import os
from pathlib import Path
import pickle
import threading

import pytest

from qq_hermes_bridge.search import cache, circuit, contracts, orchestrator


class Clock:
    def __init__(self, value: float = 100.0) -> None:
        self.value = value

    def __call__(self) -> float:
        return self.value


def evidence(label: str = "one") -> contracts.Evidence:
    return contracts.Evidence(
        f"Public fact {label}",
        f"https://{label}.example.org/article",
        f"Public fact {label} details",
    )


def success(label: str = "one", *, cost: int = 1) -> contracts.SearchResponse:
    return contracts.SearchResponse(
        True,
        (evidence(label),),
        execution_summary=contracts.SearchExecutionSummary(
            primary_attempts=1,
            primary_outcome="ok",
            tavily_basic_credit_equivalent_attempts=cost,
            stop_reason="sufficient",
        ),
    )


class Provider:
    name = "private-route"

    def __init__(self, responses=()) -> None:
        self.responses = list(responses)
        self.calls = []

    def search(self, request):
        self.calls.append(request)
        value = self.responses.pop(0) if self.responses else success(str(len(self.calls)))
        if isinstance(value, BaseException):
            raise value
        return value


def normalize(request):
    return contracts.SearchRequest(
        " ".join(request.query.casefold().split()),
        max_results=request.max_results,
        category=request.category,
        timeout_seconds=request.timeout_seconds,
        query_variant_id=request.query_variant_id,
        query_purpose=request.query_purpose,
        cache_policy=request.cache_policy,
    )


def wrapper(provider, clock=None, **kwargs):
    return circuit.CircuitSearchProvider(provider, monotonic=clock or Clock(), **kwargs)


def request(label="public topic"):
    return contracts.SearchRequest(label, timeout_seconds=1)


def test_import_boundary_is_provider_neutral_and_content_free():
    tree = ast.parse(Path(circuit.__file__).read_text(encoding="utf-8"))
    imported = " ".join(
        [alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names]
        + [node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
    )
    for forbidden in (
        "runtime", "config", "cache", "orchestrator", "planner", "ranking",
        "assessment", "prompt", "search_service", "tavily", "anysearch",
        "searxng", "httpx", "os", "subprocess", "hermes", "session",
    ):
        assert forbidden not in imported


@pytest.mark.parametrize(("error_type", "expected"), [
    ("missing_api_key", "authentication"),
    ("authentication_required", "authentication"),
    ("rate_limited", "rate_limit"),
    ("rate_limit", "rate_limit"),
    ("quota_exceeded", "quota"),
    ("timeout", "transport"),
    ("network_error", "transport"),
    ("transport_error", "transport"),
    ("http_error", "transport"),
    ("http_status", "transport"),
    ("internal_error", "transport"),
    ("invalid_json", None),
    ("invalid_response", None),
    ("empty_results", None),
    ("rpc_error", None),
    ("tool_error", None),
    ("disabled", None),
    ("invalid_endpoint", None),
])
def test_fixed_error_classification_matrix(error_type, expected):
    assert circuit.classify_provider_error(error_type) == expected


@pytest.mark.parametrize(("failure_class", "minimum", "maximum"), [
    ("transport", 2, 30),
    ("rate_limit", 30, 300),
    ("quota", 300, 3600),
    ("authentication", 60, 900),
])
def test_default_class_specific_backoff_ranges(failure_class, minimum, maximum):
    value = circuit.CircuitPolicy().range_for(failure_class)
    assert value.minimum_seconds == minimum
    assert value.maximum_seconds == maximum


def test_same_class_backoff_exponent_jitter_cap_and_class_reset():
    clock = Clock()
    policy = circuit.CircuitPolicy(
        transport=circuit.BackoffRange(2, 9),
        rate_limit=circuit.BackoffRange(30, 100),
        jitter_ratio=0.25,
    )
    provider = Provider([
        contracts.SearchResponse(False, error_type="timeout"),
        contracts.SearchResponse(False, error_type="timeout"),
        contracts.SearchResponse(False, error_type="timeout"),
        contracts.SearchResponse(False, error_type="rate_limited"),
    ])
    target = wrapper(provider, clock, policy=policy, jitter=lambda: 1.0)
    assert target.search(request()).error_type == "timeout"
    assert target.status.cooldown_remaining_seconds == 3
    clock.value += 3
    assert target.search(request()).error_type == "timeout"
    assert target.status.failure_count == 2
    assert target.status.cooldown_remaining_seconds == 5
    clock.value += 5
    assert target.search(request()).error_type == "timeout"
    assert target.status.cooldown_remaining_seconds == 9
    clock.value += 9
    assert target.search(request()).error_type == "rate_limited"
    assert target.status.failure_class == "rate_limit"
    assert target.status.failure_count == 1
    assert target.status.cooldown_remaining_seconds == 38


def test_hostile_policy_ranges_are_clamped_to_fixed_class_bounds():
    policy = circuit.CircuitPolicy(
        transport=circuit.BackoffRange(0.001, 86_400),
        rate_limit=circuit.BackoffRange(0.001, 86_400),
        quota=circuit.BackoffRange(0.001, 86_400),
        authentication=circuit.BackoffRange(0.001, 86_400),
    )
    assert policy.transport == circuit.BackoffRange(2, 30)
    assert policy.rate_limit == circuit.BackoffRange(30, 300)
    assert policy.quota == circuit.BackoffRange(300, 3600)
    assert policy.authentication == circuit.BackoffRange(60, 900)


def test_open_rejection_has_exact_zero_attempt_and_cost_and_boundary_is_inclusive():
    clock = Clock()
    provider = Provider([
        contracts.SearchResponse(False, error_type="timeout"), success("recovered"),
    ])
    target = wrapper(provider, clock)
    target.search(request("one"))
    rejected = target.search(request("two"))
    assert rejected.error_type == "circuit_open"
    assert rejected.results == () and rejected.cached is False
    assert rejected.execution_summary == contracts.SearchExecutionSummary()
    assert len(provider.calls) == 1
    clock.value += 1.999
    assert target.search(request("three")).error_type == "circuit_open"
    clock.value += 0.001
    assert target.search(request("four")).ok
    assert target.status == circuit.CircuitStatus("closed")


def test_admitted_provider_failure_preserves_exact_summary_but_rejection_refunds_all_cost():
    clock = Clock()
    summary = contracts.SearchExecutionSummary(
        primary_attempts=1,
        primary_outcome="timeout",
        tavily_basic_credit_equivalent_attempts=1,
        stop_reason="provider_failure",
    )
    target = wrapper(Provider([
        contracts.SearchResponse(False, error_type="timeout", execution_summary=summary),
    ]), clock)
    admitted = target.search(request("admitted"))
    assert admitted.execution_summary == summary
    rejected = target.search(request("rejected"))
    assert rejected.execution_summary == contracts.SearchExecutionSummary()


def test_exactly_one_route_wide_half_open_probe_across_distinct_keys():
    clock = Clock()
    entered = threading.Event()
    release = threading.Event()

    class BlockingProvider(Provider):
        def search(self, value):
            self.calls.append(value)
            if len(self.calls) == 1:
                return contracts.SearchResponse(False, error_type="timeout")
            entered.set()
            release.wait(timeout=2)
            return success("probe")

    provider = BlockingProvider()
    target = wrapper(provider, clock)
    target.search(request("open"))
    clock.value += 2
    with ThreadPoolExecutor(max_workers=12) as pool:
        probe = pool.submit(target.search, request("probe-owner"))
        assert entered.wait(timeout=1)
        rejected = [pool.submit(target.search, request(f"other-{index}")) for index in range(10)]
        assert all(item.result(timeout=1).error_type == "circuit_open" for item in rejected)
        assert target.status.state == "half_open" and target.status.probe_in_flight
        release.set()
        assert probe.result(timeout=1).ok
    assert len(provider.calls) == 2
    assert target.status.state == "closed"


def test_stale_pre_open_success_cannot_close_or_duplicate_active_half_open_probe():
    clock = Clock()
    stale_entered = threading.Event()
    release_stale = threading.Event()
    probe_entered = threading.Event()
    release_probe = threading.Event()

    class OrderedProvider(Provider):
        def search(self, value):
            self.calls.append(value)
            if value.query == "stale":
                stale_entered.set()
                release_stale.wait(timeout=2)
                return success("stale")
            if value.query == "failure":
                return contracts.SearchResponse(False, error_type="timeout")
            probe_entered.set()
            release_probe.wait(timeout=2)
            return success("probe")

    provider = OrderedProvider()
    target = wrapper(provider, clock)
    with ThreadPoolExecutor(max_workers=3) as pool:
        stale = pool.submit(target.search, request("stale"))
        assert stale_entered.wait(timeout=1)
        assert target.search(request("failure")).error_type == "timeout"
        clock.value += 2
        probe = pool.submit(target.search, request("probe"))
        assert probe_entered.wait(timeout=1)
        release_stale.set()
        assert stale.result(timeout=1).ok
        assert target.status.state == "half_open"
        assert target.search(request("must-reject")).error_type == "circuit_open"
        release_probe.set()
        assert probe.result(timeout=1).ok
    assert target.status.state == "closed"


def test_failed_half_open_probe_reopens_and_unclassified_probe_keeps_prior_class():
    clock = Clock()
    provider = Provider([
        contracts.SearchResponse(False, error_type="quota_exceeded"),
        contracts.SearchResponse(False, error_type="empty_results"),
        contracts.SearchResponse(False, error_type="authentication_required"),
    ])
    target = wrapper(provider, clock)
    target.search(request())
    clock.value += 300
    assert target.search(request()).error_type == "empty_results"
    assert target.status.state == "open"
    assert target.status.failure_class == "quota" and target.status.failure_count == 2
    clock.value += 600
    assert target.search(request()).error_type == "authentication_required"
    assert target.status.failure_class == "authentication" and target.status.failure_count == 1


def test_protocol_and_content_failures_do_not_open_closed_circuit():
    values = ("invalid_json", "invalid_response", "empty_results", "rpc_error", "tool_error")
    provider = Provider([contracts.SearchResponse(False, error_type=value) for value in values])
    target = wrapper(provider)
    for expected in values:
        assert target.search(request(expected)).error_type == expected
        assert target.status == circuit.CircuitStatus("closed")


def test_key_rotation_and_revocation_are_observed_at_call_time(monkeypatch):
    clock = Clock()
    env_name = "QQ_HERMES_FAKE_ROTATING_KEY"
    old_value = "fake-revoked-value"
    new_value = "fake-rotated-value"
    monkeypatch.delenv(env_name, raising=False)

    class RotatingProvider(Provider):
        def search(self, value):
            self.calls.append(value)
            current = os.getenv(env_name, "")
            if not current or current == old_value:
                return contracts.SearchResponse(False, error_type="authentication_required")
            return success("authenticated")

    provider = RotatingProvider()
    target = wrapper(provider, clock)
    assert target.search(request()).error_type == "authentication_required"
    monkeypatch.setenv(env_name, new_value)
    assert target.search(request()).error_type == "circuit_open"
    clock.value += 60
    assert target.search(request()).ok
    monkeypatch.setenv(env_name, old_value)
    assert target.search(request()).error_type == "authentication_required"
    state_text = repr((target.status, vars(target)))
    assert old_value not in state_text and new_value not in state_text


def test_independent_wrappers_do_not_share_state():
    clock = Clock()
    failed = wrapper(Provider([contracts.SearchResponse(False, error_type="timeout")]), clock)
    healthy_provider = Provider([success("healthy")])
    healthy = wrapper(healthy_provider, clock)
    failed.search(request())
    assert failed.status.state == "open"
    assert healthy.search(request()).ok
    assert healthy.status.state == "closed" and len(healthy_provider.calls) == 1


@pytest.mark.parametrize("bad_clock", [float("nan"), float("inf"), "bad", True])
def test_hostile_clock_fails_closed_without_dispatch(bad_clock):
    provider = Provider([success()])
    target = wrapper(provider, lambda: bad_clock)
    result = target.search(request())
    assert result.error_type == "circuit_open"
    assert not provider.calls
    assert target.status.state == "open"


def test_status_read_alone_fails_closed_on_invalid_clock():
    target = wrapper(Provider([success()]), lambda: float("nan"))
    assert target.status.state == "open"
    assert target.status.failure_class == "transport"
    assert not target._provider.calls


def test_clock_reversal_fails_closed_and_hostile_jitter_is_bounded():
    clock = Clock()
    provider = Provider([contracts.SearchResponse(False, error_type="timeout")])
    target = wrapper(provider, clock, jitter=lambda: float("inf"))
    target.search(request())
    assert target.status.cooldown_remaining_seconds == 2
    clock.value -= 1
    assert target.search(request()).error_type == "circuit_open"
    assert len(provider.calls) == 1
    assert target.status.cooldown_remaining_seconds <= 30


def test_provider_exception_subclass_and_forged_cached_response_fail_safely():
    class Forged(contracts.SearchResponse):
        pass

    for value in (
        RuntimeError("private body"),
        Forged(True, (evidence(),)),
        contracts.SearchResponse(True, (evidence(),), cached=True),
    ):
        target = wrapper(Provider([value]))
        response = target.search(request())
        assert response.error_type == "internal_error"
        assert target.status.failure_class == "transport"


def test_response_evidence_is_independently_rebuilt_and_hostile_nested_state_rejected():
    original = evidence("isolated")
    target = wrapper(Provider([contracts.SearchResponse(True, (original,))]))
    returned = target.search(request())
    assert returned.ok and returned.results[0] is not original
    object.__setattr__(original, "title", "mutated after return")
    assert returned.results[0].title == "Public fact isolated"

    hostile = evidence("hostile")
    object.__setattr__(hostile, "provenance", ["private credential"])
    target = wrapper(Provider([contracts.SearchResponse(True, (hostile,))]))
    assert target.search(request()).error_type == "internal_error"
    assert target.status.failure_class == "transport"

    hostile_summary = contracts.SearchExecutionSummary()
    object.__setattr__(hostile_summary, "primary_attempts", True)
    target = wrapper(Provider([
        contracts.SearchResponse(True, (evidence(),), execution_summary=hostile_summary),
    ]))
    assert target.search(request()).error_type == "internal_error"


def test_reentrancy_fails_fast_without_deadlock_or_second_dispatch():
    holder = {}

    class Reentrant(Provider):
        def search(self, value):
            self.calls.append(value)
            nested = holder["target"].search(value)
            assert nested.error_type == "internal_error"
            return success("outer")

    provider = Reentrant()
    target = wrapper(provider)
    holder["target"] = target
    assert target.search(request()).ok
    assert len(provider.calls) == 1 and target.status.state == "closed"


def test_reentrant_clock_and_jitter_callbacks_fail_closed_without_dispatch_loop():
    holder = {}
    clock_calls = []

    def hostile_clock():
        clock_calls.append(1)
        if "target" in holder:
            assert holder["target"].search(request("nested-clock")).error_type == "internal_error"
        return 100.0

    target = wrapper(Provider([contracts.SearchResponse(False, error_type="timeout")]), hostile_clock)
    holder["target"] = target
    target._jitter = lambda: (
        1.0
        if target.search(request("nested-jitter")).error_type == "internal_error"
        else 0.0
    )
    assert target.search(request("outer")).error_type == "timeout"
    assert len(target._provider.calls) == 1
    assert len(clock_calls) == 2


def test_clock_callback_status_reentry_cannot_turn_fail_closed_into_immediate_probe():
    holder = {}

    def hostile_clock():
        if "target" in holder:
            assert holder["target"].status.state == "open"
        return 100.0

    provider = Provider([success()])
    target = wrapper(provider, hostile_clock)
    holder["target"] = target
    assert target.search(request()).error_type == "circuit_open"
    assert not provider.calls
    assert target.status.state == "open"
    assert 0 <= target.status.cooldown_remaining_seconds <= 30


def test_status_is_frozen_safe_bounded_and_wrapper_rejects_copy_pickle():
    target = wrapper(Provider([contracts.SearchResponse(False, error_type="quota_exceeded")]))
    target.search(request("PRIVATE QUERY"))
    status = target.status
    assert set(vars(status)) == {
        "state", "failure_class", "failure_count", "probe_in_flight",
        "cooldown_remaining_seconds",
    }
    assert "PRIVATE" not in repr(status)
    with pytest.raises(FrozenInstanceError):
        status.state = "closed"
    with pytest.raises(TypeError):
        copy.copy(target)
    with pytest.raises(TypeError):
        copy.deepcopy(target)
    with pytest.raises(TypeError):
        pickle.dumps(target)


def test_cache_outer_bypasses_open_circuit_and_miss_respects_it():
    cache_clock = Clock()
    circuit_clock = Clock()
    provider = Provider([success("cached"), contracts.SearchResponse(False, error_type="timeout")])
    stack = cache.compose_provider_route(
        provider,
        provider_identity=("fake", "private"),
        request_normalizer=normalize,
        cache_monotonic=cache_clock,
        circuit_monotonic=circuit_clock,
    )
    assert stack.search(request("cached key")).ok
    assert stack.search(request("outage key")).error_type == "timeout"
    assert stack.circuit_status.state == "open"
    assert cache.is_trusted_cache_response(stack.search(request("cached key")))
    rejected = stack.search(request("new miss"))
    assert rejected.error_type == "circuit_open"
    assert rejected.execution_summary == contracts.SearchExecutionSummary()
    assert len(provider.calls) == 2


def test_same_key_cache_singleflight_has_one_circuit_owner_and_failure_is_not_cached():
    entered = threading.Event()
    release = threading.Event()

    class Blocking(Provider):
        def search(self, value):
            self.calls.append(value)
            entered.set()
            release.wait(timeout=2)
            return contracts.SearchResponse(False, error_type="rate_limited")

    provider = Blocking()
    stack = cache.compose_provider_route(
        provider, provider_identity="fake", request_normalizer=normalize,
    )
    with ThreadPoolExecutor(max_workers=8) as pool:
        owner = pool.submit(stack.search, request("same"))
        assert entered.wait(timeout=1)
        waiters = [pool.submit(stack.search, request("same")) for _ in range(6)]
        release.set()
        responses = [owner.result(timeout=1), *(item.result(timeout=1) for item in waiters)]
    assert all(item.error_type == "rate_limited" for item in responses)
    assert len(provider.calls) == 1
    assert stack.search(request("same")).error_type == "circuit_open"


def test_coalesced_failures_are_independently_rebuilt_for_each_waiter():
    entered = threading.Event()
    release = threading.Event()

    class Blocking(Provider):
        def search(self, value):
            self.calls.append(value)
            entered.set()
            release.wait(timeout=2)
            return contracts.SearchResponse(False, error_type="invalid_json")

    stack = cache.compose_provider_route(
        Blocking(), provider_identity="fake", request_normalizer=normalize,
    )
    with ThreadPoolExecutor(max_workers=4) as pool:
        owner = pool.submit(stack.search, request("same failure"))
        assert entered.wait(timeout=1)
        waiters = [pool.submit(stack.search, request("same failure")) for _ in range(2)]
        release.set()
        responses = [owner.result(timeout=1), *(item.result(timeout=1) for item in waiters)]
    assert all(item.error_type == "invalid_json" for item in responses)
    assert len({id(item) for item in responses}) == len(responses)
    object.__setattr__(responses[0], "error_type", "mutated")
    assert responses[1].error_type == responses[2].error_type == "invalid_json"


def test_half_open_success_is_visible_immediately_and_then_cacheable():
    cache_clock = Clock()
    circuit_clock = Clock()
    provider = Provider([
        contracts.SearchResponse(False, error_type="timeout"), success("recovered"),
    ])
    stack = cache.compose_provider_route(
        provider,
        provider_identity="fake",
        request_normalizer=normalize,
        cache_monotonic=cache_clock,
        circuit_monotonic=circuit_clock,
    )
    assert not stack.search(request("same")).ok
    circuit_clock.value += 2
    recovered = stack.search(request("same"))
    assert recovered.ok and not cache.is_trusted_cache_response(recovered)
    assert stack.circuit_status.state == "closed"
    assert cache.is_trusted_cache_response(stack.search(request("same")))


def test_orchestrator_falls_back_on_zero_cost_circuit_rejection():
    clock = Clock()
    raw = Provider([contracts.SearchResponse(False, error_type="timeout")])
    primary = wrapper(raw, clock)
    primary.search(request("prime circuit"))
    fallback = Provider([success("fallback", cost=0)])
    plan = contracts.RetrievalPlan(
        "circuit-fallback",
        contracts.SearchIntent("search", "explicit_search", "public topic", volatility="current"),
        (contracts.QueryVariant("q1", "public topic", "primary"),),
        budget=contracts.RetrievalBudget(
            total_seconds=8, tavily_basic_request_limit=1, anysearch_call_limit=0,
            searxng_call_limit=1, page_fetch_limit=0,
        ),
    )
    ticks = iter(index / 10 for index in range(100))
    result = orchestrator.SearchOrchestrator(
        primary=primary, fallback=fallback, monotonic=lambda: next(ticks),
    ).execute(plan, operational_date=date(2026, 7, 12))
    assert fallback.calls
    assert result.response.execution_summary.tavily_basic_credit_equivalent_attempts == 0


def test_high_contention_state_remains_bounded():
    provider = Provider([contracts.SearchResponse(False, error_type="timeout") for _ in range(100)])
    target = wrapper(provider)
    with ThreadPoolExecutor(max_workers=32) as pool:
        results = list(pool.map(lambda index: target.search(request(str(index))), range(200)))
    assert all(not item.ok for item in results)
    assert 1 <= target.status.failure_count <= 32
    assert target.status.state == "open"

"""Bounded, content-safe canaries for Search Runtime v2.

The public result shape deliberately contains no content-bearing values.  Live
configuration is loaded by the CLI only after an explicit ``--live`` opt-in.
"""
from __future__ import annotations

import argparse
import asyncio
from dataclasses import dataclass, replace
from datetime import date, datetime
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys
import threading
import time
from typing import Callable, Iterable, Mapping

from qq_hermes_bridge import config_utils, search_config, search_eval, search_preflight

from . import cache, circuit, contracts, orchestrator, planner, policy, stack
from .providers import anysearch, searxng, tavily


TOOL_VERSION = "2"
EXIT_OK = 0
EXIT_CHECK_FAILED = 1
EXIT_USAGE = 2
EXIT_NOT_READY = 3
EXIT_LIVE_FAILED = 4
_QUERY = "2026 英雄联盟 MSI 决赛 对阵 7月12日 官方赛程"
_ALLOWED_MODES = frozenset({"offline", "providers", "fallback", "cache", "replay", "service", "all"})
_ALLOWED_STAGES = frozenset({
    "evaluator", "selector", "cache", "auth_circuit", "rollback", "environment",
    "preflight", "primary", "assist", "fallback", "forced_fallback", "live_cache",
    "replay_run", "replay", "service_restart", "service_health", "service_preflight",
    "service_admin", "report",
})
_ALLOWED_ERRORS = frozenset({
    "none", "not_ready", "disabled", "timeout", "authentication", "rate_limit",
    "quota", "transport", "protocol", "empty", "assessment", "internal",
})
_ASSESSMENT_STATUS = frozenset({"none", "sufficient", "qualified", "insufficient", "conflicting"})
_ASSESSMENT_REASON = frozenset({
    "none", "adequate_evidence", "current_event_single_source",
    "current_event_needs_strong_match", "current_event_needs_target_date",
    "current_needs_recent_evidence", "event_matchup_conflict",
    "high_risk_needs_corroboration", "no_evidence", "numeric_conflict",
    "source_needs_original", "answer_slot_mismatch", "unknown",
})
_SAFE_STRING_FIELDS: dict[str, frozenset[str]] = {
    "duration_bucket": frozenset({"unknown", "lt_1s", "1_3s", "3_8s", "8_15s", "ge_15s"}),
    "stop_reason": frozenset({
        "sufficient", "qualified", "insufficient", "conflicting", "no_evidence",
        "budget_exhausted", "deadline", "failed", "disabled", "clarify", "not_searched",
    }),
    "assessment_status": _ASSESSMENT_STATUS,
    "assessment_reason": _ASSESSMENT_REASON,
    "circuit_state": frozenset({"closed", "open", "half_open", "unknown"}),
    "health_status": frozenset({"available", "unavailable", "authentication_required", "unknown"}),
}
_SAFE_BOOL_FIELDS = frozenset({
    "active_ready", "allowlisted_selected", "cache_hit", "canary_off_ready",
    "health_ready", "invalid_selected", "loopback_ready", "nonallowlisted_selected",
    "qualified_ready", "v1_selected", "v2_selected",
})
_SAFE_COUNT_FIELDS = frozenset({
    "assist_calls", "basic_attempts", "basic_median", "basic_p95", "category_count",
    "credential_count", "duplicate_count", "failure_count", "fallback_calls",
    "followup_calls", "halfopen_calls", "mutation_count", "network_calls",
    "page_fetch_calls", "passed_count", "precooldown_calls", "primary_calls",
    "provider_calls", "qualified_count", "request_count", "restart_count",
    "result_count", "role_count", "run_count", "source_count", "thread_leak_count",
    "unbounded_run_count", "usable_count",
})


def _bounded(value: object, maximum: int = 64) -> int:
    return max(0, min(maximum, value if type(value) is int else 0))


def _duration_bucket(seconds: float) -> str:
    if not math.isfinite(seconds) or seconds < 0:
        return "unknown"
    if seconds < 1:
        return "lt_1s"
    if seconds < 3:
        return "1_3s"
    if seconds < 8:
        return "3_8s"
    if seconds < 15:
        return "8_15s"
    return "ge_15s"


def _safe_error(response: contracts.SearchResponse | None) -> str:
    if response is None:
        return "internal"
    error = response.error_type
    if not error:
        return "none"
    if error in {"missing_api_key", "authentication_required"}:
        return "authentication"
    if error in {"rate_limited", "rate_limit", "circuit_open"}:
        return "rate_limit"
    if error == "quota_exceeded":
        return "quota"
    if error == "timeout":
        return "timeout"
    if error == "empty_results":
        return "empty"
    if error in {"invalid_json", "invalid_response", "rpc_error", "tool_error"}:
        return "protocol"
    if error in {"disabled"}:
        return "disabled"
    if error in {
        "http_error", "http_status", "network_error", "transport_error",
        "internal_error", "fetch_failed",
    }:
        return "transport"
    return "internal"


def _check(name: str, passed: bool, *, error: str = "none", **counts: object) -> dict[str, object]:
    item: dict[str, object] = {
        "stage": name if name in _ALLOWED_STAGES else "report",
        "status": "pass" if passed else "fail",
        "error": error if error in _ALLOWED_ERRORS else "internal",
        "pass": bool(passed),
    }
    for key, value in counts.items():
        if key in _SAFE_BOOL_FIELDS:
            item[key] = value is True
        elif key in _SAFE_STRING_FIELDS:
            item[key] = value if type(value) is str and value in _SAFE_STRING_FIELDS[key] else "unknown"
        elif key in _SAFE_COUNT_FIELDS:
            item[key] = _bounded(value)
    return item


class _FakeProvider:
    name = "fake"

    def __init__(self, responses: Iterable[contracts.SearchResponse]) -> None:
        self.responses = list(responses)
        self.calls = 0

    def search(self, request: contracts.SearchRequest) -> contracts.SearchResponse:
        self.calls += 1
        if self.responses:
            return self.responses.pop(0)
        return contracts.SearchResponse(False, error_type="empty_results")


class _FakeCredentialProvider:
    name = "fake"

    def __init__(self) -> None:
        self.ready = False
        self.calls = 0

    def search(self, request: contracts.SearchRequest) -> contracts.SearchResponse:
        self.calls += 1
        return _fake_success() if self.ready else contracts.SearchResponse(
            False, error_type="authentication_required",
        )


def _fake_success() -> contracts.SearchResponse:
    return contracts.SearchResponse(True, (contracts.Evidence(
        "title", "https://canary.example.com/item", "schedule event details",
        published_at="2026-07-12",
    ),))


def offline_checks(*, evaluator_path: Path) -> list[dict[str, object]]:
    checks: list[dict[str, object]] = []
    env_before = dict(os.environ)

    try:
        evaluated = search_eval.evaluate_file(evaluator_path)
        evaluator_ok = (
            not evaluated.get("failures")
            and evaluated.get("category_count", 0) >= 40
            and evaluated.get("overall") == 1.0
        )
        checks.append(_check(
            "evaluator", evaluator_ok,
            category_count=evaluated.get("category_count", 0),
            failure_count=len(evaluated.get("failures") or ()),
        ))
    except BaseException:
        checks.append(_check("evaluator", False, error="internal"))

    existing_slot = next((
        key for key in os.environ
        if type(key) is str and tavily.api_key_env_valid(key) and anysearch.api_key_env_valid(key)
    ), "")
    base_route = search_config.SearchProviderConfig("tavily", search_config.DEFAULT_TAVILY_ENDPOINT, existing_slot)
    assist_route = search_config.SearchProviderConfig("anysearch", search_config.DEFAULT_ANYSEARCH_ENDPOINT, existing_slot)
    fallback_route = search_config.SearchProviderConfig("searxng", "http://127.0.0.1:8080/search")
    base = search_config.SearchConfig(
        True, base_route, assist_route, 8.0, 5, 600.0,
        fallback=fallback_route, orchestrator="v1",
        orchestrator_config_status="selected_v1",
    )
    allow = replace(base, v2_canary_enabled=True, v2_canary_group_ids=frozenset({41}))
    selected = search_config.select_search_orchestrator(allow, group_id=41, v2_available=True)
    rejected = search_config.select_search_orchestrator(allow, group_id=42, v2_available=True)
    invalid = replace(base, orchestrator_config_status="invalid_mode_fallback_v1")
    invalid_selected = search_config.select_search_orchestrator(invalid, group_id=41, v2_available=True)
    checks.append(_check(
        "selector",
        selected.status == "selected_v2_canary" and rejected.effective_mode == "v1"
        and invalid_selected.effective_mode == "v1",
        allowlisted_selected=selected.effective_mode == "v2",
        nonallowlisted_selected=rejected.effective_mode == "v2",
        invalid_selected=invalid_selected.effective_mode == "v2",
    ))

    counter = _FakeProvider((_fake_success(),))
    cached = cache.CachedSearchProvider(
        counter,
        provider_identity=("fake", "offline"),
        request_normalizer=lambda request: request,
    )
    request = contracts.SearchRequest(_QUERY, cache_policy="live", timeout_seconds=1.0)
    first = cached.search(request)
    second = cached.search(request)
    checks.append(_check(
        "cache", first.ok and second.ok and cache.is_trusted_cache_response(second) and counter.calls == 1
        and second.execution_summary.tavily_basic_credit_equivalent_attempts == 0,
        provider_calls=counter.calls, network_calls=0,
        cache_hit=cache.is_trusted_cache_response(second),
        result_count=len(second.results),
    ))

    clock = [0.0]
    fake = _FakeCredentialProvider()
    guarded = circuit.CircuitSearchProvider(
        fake,
        policy=circuit.CircuitPolicy(authentication=circuit.BackoffRange(60.0, 60.0), jitter_ratio=0.0),
        monotonic=lambda: clock[0],
        jitter=lambda: 0.0,
    )
    opened = guarded.search(request)
    opened_state = guarded.status.state
    rejected_before = guarded.search(request)
    precooldown_call_count = fake.calls
    fake.ready = True
    clock[0] = 60.0
    recovered = guarded.search(request)
    recovered_state = guarded.status.state
    fake.ready = False
    revoked = guarded.search(request)
    checks.append(_check(
        "auth_circuit",
        _safe_error(opened) == "authentication" and rejected_before.error_type == "circuit_open"
        and recovered.ok and _safe_error(revoked) == "authentication" and fake.calls == 3
        and opened_state == "open" and precooldown_call_count == 1
        and recovered_state == "closed" and guarded.status.state == "open"
        and rejected_before.execution_summary == contracts.SearchExecutionSummary(),
        provider_calls=fake.calls,
        network_calls=0,
        precooldown_calls=max(0, precooldown_call_count - 1),
        halfopen_calls=1,
        circuit_state=guarded.status.state,
    ))

    explicit = replace(base, orchestrator="v2", orchestrator_config_status="v2_unavailable_fallback_v1")
    built = stack.build_v2_stack(explicit)
    unavailable_config = replace(
        explicit,
        fallback=search_config.SearchProviderConfig("searxng", "https://invalid.example.com/search"),
    )
    unavailable_stack = stack.build_v2_stack(unavailable_config)
    v2 = search_config.select_search_orchestrator(explicit, v2_available=built.available)
    v1 = search_config.select_search_orchestrator(base, v2_available=built.available)
    unavailable = search_config.select_search_orchestrator(explicit, v2_available=unavailable_stack.available)
    checks.append(_check(
        "rollback",
        bool(existing_slot) and built.available and not unavailable_stack.available
        and v2.effective_mode == "v2" and v1.effective_mode == "v1"
        and unavailable.effective_mode == "v1",
        provider_calls=0, v2_selected=v2.effective_mode == "v2",
        v1_selected=v1.effective_mode == "v1",
    ))
    checks.append(_check("environment", os.environ == env_before, mutation_count=0 if os.environ == env_before else 1))
    return checks


def _request(timeout: float) -> contracts.SearchRequest:
    return contracts.SearchRequest(
        _QUERY, max_results=8, category="news", timeout_seconds=timeout,
        query_variant_id="canary", query_purpose="date", cache_policy="live",
    )


def _provider_check(stage: str, provider: object, *, timeout: float) -> dict[str, object]:
    started = time.monotonic()
    response: contracts.SearchResponse | None = None
    try:
        response = provider.search(_request(timeout))
    except BaseException:
        pass
    elapsed = time.monotonic() - started
    exact = type(response) is contracts.SearchResponse
    results = response.results if exact else ()
    safe_typed = all(type(item) is contracts.Evidence for item in results)
    no_trust = all(not item.provenance and item.page_verification.status == "not_attempted" and not item.original_source for item in results)
    summary = response.execution_summary if exact else contracts.SearchExecutionSummary()
    health = getattr(provider, "runtime_health", "unknown")
    health = health if health in {"available", "unavailable", "authentication_required", "unknown"} else "unknown"
    expected_cost = 1 if stage == "primary" else 0
    passed = bool(
        exact and response.ok and results and safe_typed and no_trust
        and health == "available"
        and summary.tavily_basic_credit_equivalent_attempts == expected_cost
    )
    return _check(
        stage, passed, error=_safe_error(response), result_count=len(results),
        source_count=len({item.source for item in results if item.source}),
        request_count=1,
        basic_attempts=summary.tavily_basic_credit_equivalent_attempts,
        health_status=health,
        duration_bucket=_duration_bucket(elapsed),
    )


def live_provider_checks(config: search_config.SearchConfig, *, timeout: float) -> list[dict[str, object]]:
    checks: list[dict[str, object]] = []
    routes = (("primary", config.primary, tavily.TavilyProvider), ("assist", config.assist, anysearch.AnySearchProvider), ("fallback", config.fallback, searxng.SearxngProvider))
    for stage, route, provider_type in routes:
        if route is None:
            checks.append(_check(stage, False, error="not_ready", request_count=0))
            continue
        if stage == "primary" and not (
            route.name == "tavily" and tavily.valid_endpoint(route.endpoint)
            and tavily.api_key_env_valid(route.api_key_env)
        ):
            checks.append(_check(stage, False, error="not_ready", request_count=0))
            continue
        if stage == "assist" and not (
            route.name == "anysearch" and anysearch.valid_endpoint(route.endpoint)
            and anysearch.api_key_env_valid(route.api_key_env)
        ):
            checks.append(_check(stage, False, error="not_ready", request_count=0))
            continue
        if stage == "fallback" and not (
            route.name == "searxng" and searxng.valid_endpoint(route.endpoint)
        ):
            checks.append(_check(stage, False, error="not_ready", request_count=0, loopback_ready=False))
            continue
        if stage in {"primary", "assist"} and not os.getenv(route.api_key_env, "").strip():
            checks.append(_check(stage, False, error="not_ready", request_count=0))
            continue
        try:
            provider = provider_type(config, route=route)
        except BaseException:
            checks.append(_check(stage, False, error="internal", request_count=0))
            continue
        result = _provider_check(stage, provider, timeout=timeout)
        if stage == "fallback":
            result["loopback_ready"] = True
        checks.append(result)
    return checks


def live_cache_check(config: search_config.SearchConfig, *, timeout: float) -> dict[str, object]:
    provider = tavily.TavilyProvider(config, route=config.primary)
    class CountingProvider:
        name = provider.name

        def __init__(self) -> None:
            self.calls = 0

        def search(self, request: contracts.SearchRequest) -> contracts.SearchResponse:
            self.calls += 1
            return provider.search(request)

    counted = CountingProvider()
    wrapped = cache.CachedSearchProvider(
        counted, provider_identity=provider.identity,
        request_normalizer=provider.normalize_request,
    )
    request = _request(timeout)
    first = wrapped.search(request)
    second = wrapped.search(request)
    hit = cache.is_trusted_cache_response(second)
    attempts = first.execution_summary.tavily_basic_credit_equivalent_attempts
    hit_summary = second.execution_summary
    return _check(
        "live_cache", first.ok and second.ok and hit and counted.calls == 1 and attempts == 1
        and hit_summary == contracts.SearchExecutionSummary(),
        error=_safe_error(first), request_count=2, network_calls=counted.calls,
        cache_hit=hit, result_count=len(second.results), basic_attempts=attempts,
    )


def live_fallback_check(config: search_config.SearchConfig, *, timeout: float) -> dict[str, object]:
    if config.fallback is None or not searxng.valid_endpoint(config.fallback.endpoint):
        return _check("forced_fallback", False, error="not_ready", request_count=0)
    real = searxng.SearxngProvider(config, route=config.fallback)
    primary = _FakeProvider((contracts.SearchResponse(False, error_type="http_error"),) * 4)
    assist = _FakeProvider((contracts.SearchResponse(False, error_type="http_error"),) * 4)
    intent = policy.classify_search_intent(
        _QUERY, operational_date=date(2026, 7, 12), timezone_name="Asia/Shanghai",
    )
    plan = planner.build_retrieval_plan(intent, options=planner.PlannerOptions(
        max_results=config.max_results, candidate_results=config.candidate_results,
        total_budget_seconds=timeout,
    ))
    result = orchestrator.SearchOrchestrator(
        primary=primary, assist=assist, fallback=real,
        assist_authenticated=True, monotonic=time.monotonic,
    ).execute(plan, operational_date=date(2026, 7, 12))
    response = result.response
    summary = response.execution_summary
    passed = bool(
        type(response) is contracts.SearchResponse and response.ok and response.results
        and primary.calls == summary.primary_attempts == 2
        and assist.calls == summary.assist_attempts == 1
        and summary.fallback_attempts == 1
        and summary.primary_outcome == "failed" and summary.assist_outcome == "failed"
        and summary.fallback_outcome == "ok"
        and summary.page_fetch_attempts == 0 and summary.followup_attempts == 0
        and summary.tavily_basic_credit_equivalent_attempts == 0
        and result.assessment.status != "no_evidence"
    )
    return _check(
        "forced_fallback", passed, error=_safe_error(response),
        primary_calls=primary.calls, assist_calls=assist.calls,
        fallback_calls=summary.fallback_attempts,
        request_count=summary.fallback_attempts,
        result_count=len(response.results), stop_reason=summary.stop_reason,
        assessment_status=result.assessment.status,
        assessment_reason=result.assessment.reason,
        loopback_ready=True,
    )


async def _replay_once(config: search_config.SearchConfig, *, timeout: float) -> dict[str, object]:
    forced = replace(config, orchestrator="v2", orchestrator_config_status="v2_unavailable_fallback_v1", timeout_seconds=timeout)
    built = stack.build_v2_stack(forced)
    if not built.available:
        return _check("replay_run", False, error="not_ready", request_count=0)
    from .runtime import SearchRuntime
    runtime = SearchRuntime(
        legacy_search=lambda *_: (_ for _ in ()).throw(AssertionError()),
        legacy_formatter=lambda *_: "", admin_status_builder=dict,
        config=forced, v2_stack=built,
    )
    outcome = await runtime.search_direct(contracts.SearchTurn(
        _QUERY, "direct", datetime(2026, 7, 12, 12, 0), group_key=None, user_key=None,
    ))
    assessment = outcome.assessment
    summary = outcome.execution_summary
    assessment_status = assessment.status if assessment and assessment.status in _ASSESSMENT_STATUS else "none"
    assessment_reason = assessment.reason if assessment and assessment.reason in _ASSESSMENT_REASON else "unknown"
    usable = bool(outcome.response and outcome.response.ok and outcome.response.results)
    bounded_calls = bool(
        summary.primary_attempts <= 2 and summary.assist_attempts <= 1
        and summary.fallback_attempts <= 1 and summary.page_fetch_attempts <= 2
        and summary.followup_attempts <= 1
        and summary.tavily_basic_credit_equivalent_attempts <= 2
    )
    qualified = assessment_status in {"qualified", "sufficient"}
    passed = usable and bounded_calls and assessment_reason not in {"no_evidence", "answer_slot_mismatch"}
    return _check(
        "replay_run", passed, error="none" if usable else "assessment",
        result_count=len(outcome.response.results) if outcome.response else 0,
        request_count=summary.primary_attempts + summary.assist_attempts + summary.fallback_attempts,
        basic_attempts=summary.tavily_basic_credit_equivalent_attempts,
        primary_calls=summary.primary_attempts, assist_calls=summary.assist_attempts,
        fallback_calls=summary.fallback_attempts, page_fetch_calls=summary.page_fetch_attempts,
        followup_calls=summary.followup_attempts, qualified_ready=qualified,
        assessment_status=assessment_status, assessment_reason=assessment_reason,
        stop_reason=summary.stop_reason, duration_bucket=_duration_bucket(outcome.duration_ms / 1000.0),
    )


def live_replay_checks(config: search_config.SearchConfig, *, runs: int, timeout: float) -> list[dict[str, object]]:
    threads_before = sum(1 for item in threading.enumerate() if item.is_alive())
    run_results = [asyncio.run(_replay_once(config, timeout=timeout)) for _ in range(runs)]
    threads_after = sum(1 for item in threading.enumerate() if item.is_alive())
    leaks = max(0, threads_after - threads_before)
    costs = [int(item.get("basic_attempts", 0)) for item in run_results]
    usable = sum(item.get("pass") is True for item in run_results)
    qualified = sum(item.get("qualified_ready") is True for item in run_results)
    unbounded = sum(
        int(item.get("primary_calls", 0)) > 2 or int(item.get("assist_calls", 0)) > 1
        or int(item.get("fallback_calls", 0)) > 1 or int(item.get("page_fetch_calls", 0)) > 2
        or int(item.get("followup_calls", 0)) > 1 or int(item.get("basic_attempts", 0)) > 2
        for item in run_results
    )
    ordered = sorted(costs)
    median = int(statistics.median(ordered)) if ordered else 0
    p95 = ordered[max(0, math.ceil(len(ordered) * 0.95) - 1)] if ordered else 0
    aggregate = _check(
        "replay", usable == runs and qualified >= math.ceil(runs * 2 / 3)
        and median <= 1 and p95 <= 2 and leaks == 0 and unbounded == 0,
        error="none" if usable == runs and qualified >= math.ceil(runs * 2 / 3) else "assessment",
        run_count=runs, usable_count=usable, qualified_count=qualified,
        basic_median=median, basic_p95=p95,
        request_count=sum(int(item.get("request_count", 0)) for item in run_results),
        thread_leak_count=leaks, unbounded_run_count=unbounded,
    )
    return run_results + [aggregate]


def live_service_check(*, timeout: float, base_dir: Path | None = None) -> list[dict[str, object]]:
    checks: list[dict[str, object]] = []
    try:
        restarted = subprocess.run(
            ["systemctl", "--user", "restart", "qq-hermes-bridge.service"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=min(15.0, timeout + 5.0), check=False,
        ).returncode == 0
    except BaseException:
        restarted = False
    checks.append(_check("service_restart", restarted, error="none" if restarted else "internal", restart_count=1))
    active = False
    health_ok = False
    admin_ok = False
    admin_v2 = False
    admin_canary_off = False
    roles_ready = 0
    if restarted:
        deadline = time.monotonic() + min(15.0, timeout + 5.0)
        while time.monotonic() < deadline:
            try:
                active = subprocess.run(
                    ["systemctl", "--user", "is-active", "--quiet", "qq-hermes-bridge.service"],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    timeout=2.0, check=False,
                ).returncode == 0
                if active:
                    import httpx
                    health = httpx.get("http://127.0.0.1:18765/health", timeout=2.0, trust_env=False)
                    health_ok = health.status_code == 200 and health.json() == {"ok": True}
                    admin = httpx.get("http://127.0.0.1:18765/admin/state", timeout=2.0, trust_env=False)
                    raw = admin.json() if admin.status_code == 200 else {}
                    web = raw.get("web_search") if type(raw) is dict else {}
                    web = web if type(web) is dict else {}
                    admin_v2 = web.get("orchestrator_mode") == "v2"
                    admin_canary_off = web.get("v2_canary_enabled") is False
                    roles_ready = sum(
                        type(web.get(role)) is dict and web[role].get("ready") is True
                        for role in ("primary", "assist", "fallback")
                    )
                    admin_ok = admin_v2 and admin_canary_off and roles_ready == 3
                    if health_ok and admin_ok:
                        break
            except BaseException:
                pass
            time.sleep(0.2)
    checks.append(_check("service_health", active and health_ok, error="none" if health_ok else "transport", active_ready=active, health_ready=health_ok))
    try:
        root = base_dir or Path(__file__).resolve().parents[2]
        current_config = search_config.load_search_config()
        final_preflight = search_preflight.build_preflight(current_config, dotenv_path=root / ".env")
        preflight_ok = (
            final_preflight.get("ready_role_count") == 3
            and final_preflight.get("credential_ready_count") == 2
            and final_preflight.get("credential_duplicate_definition_count") == 0
        )
    except BaseException:
        final_preflight = {}
        preflight_ok = False
    checks.append(_check(
        "service_preflight", preflight_ok, error="none" if preflight_ok else "internal",
        role_count=final_preflight.get("ready_role_count", 0),
        credential_count=final_preflight.get("credential_ready_count", 0),
        duplicate_count=final_preflight.get("credential_duplicate_definition_count", 0),
    ))
    checks.append(_check(
        "service_admin", admin_ok, error="none" if admin_ok else "internal",
        v2_selected=admin_v2, canary_off_ready=admin_canary_off, role_count=roles_ready,
    ))
    return checks


def safe_report(result: Mapping[str, object], *, revision: str, tested_at: str) -> str:
    checks = result.get("checks") if type(result.get("checks")) is list else []
    safe_revision = revision if revision and len(revision) <= 40 and all(c in "0123456789abcdef" for c in revision) else "unknown"
    safe_tested_at = tested_at if (
        type(tested_at) is str and len(tested_at) <= 40
        and all(char in "0123456789-:T+.Z" for char in tested_at)
    ) else "unknown"
    dirty = result.get("working_tree_dirty") is True
    by_stage = {
        item.get("stage"): item for item in checks
        if type(item) is dict and item.get("stage") in _ALLOWED_STAGES
    }
    preflight = by_stage.get("preflight", {})
    offline_cache = by_stage.get("cache", {})
    auth_circuit = by_stage.get("auth_circuit", {})
    forced_fallback = by_stage.get("forced_fallback", {})
    live_cache = by_stage.get("live_cache", {})
    replay = by_stage.get("replay", {})
    service_health = by_stage.get("service_health", {})
    final_preflight = by_stage.get("service_preflight", preflight)
    service_admin = by_stage.get("service_admin", {})
    lines = [
        "# Search v2 canary report", "", f"- Tested at: {safe_tested_at}",
        f"- Committed revision: {safe_revision}",
        f"- Tested state: {'working-tree-with-uncommitted-changes' if dirty else 'committed'}",
        f"- Tool version: {TOOL_VERSION}",
        f"- Overall: {'pass' if result.get('status') == 'pass' else 'fail'}", "", "## Aggregate checks", "",
        f"- Provider requests: {_bounded(result.get('provider_request_count', 0))}",
        f"- Basic-equivalent attempts: {_bounded(result.get('basic_attempt_count', 0))}", "",
        "| Stage | Status | Error | Requests | Results | Cost |",
        "|---|---|---|---:|---:|---:|",
    ]
    for item in checks:
        if type(item) is not dict or item.get("stage") not in _ALLOWED_STAGES:
            continue
        lines.append(
            f"| {item.get('stage')} | {'pass' if item.get('status') == 'pass' else 'fail'} | "
            f"{item.get('error') if item.get('error') in _ALLOWED_ERRORS else 'internal'} | {_bounded(item.get('request_count', 0))} | "
            f"{_bounded(item.get('result_count', 0))} | {_bounded(item.get('basic_attempts', 0))} |"
        )
    lines.extend([
        "", "## Reliability and deployed state", "",
        f"- Preflight roles ready: {_bounded(final_preflight.get('role_count', 0))}/3",
        f"- Preflight credentials ready: {_bounded(final_preflight.get('credential_count', 0))}/2",
        f"- Duplicate active credential definitions: {_bounded(final_preflight.get('duplicate_count', 0))}",
        f"- Replay qualified or sufficient: {_bounded(replay.get('qualified_count', 0))}/{_bounded(replay.get('run_count', 0))}",
        f"- Replay usable: {_bounded(replay.get('usable_count', 0))}/{_bounded(replay.get('run_count', 0))}",
        f"- Replay basic-attempt median/p95: {_bounded(replay.get('basic_median', 0))}/{_bounded(replay.get('basic_p95', 0))}",
        f"- Provider thread leaks: {_bounded(replay.get('thread_leak_count', 0))}",
        f"- Unbounded replay runs: {_bounded(replay.get('unbounded_run_count', 0))}",
        f"- Offline cache provider calls / trusted hit: {_bounded(offline_cache.get('provider_calls', 0))}/{'yes' if offline_cache.get('cache_hit') is True else 'no'}",
        f"- Live cache network dispatches / trusted hit: {_bounded(live_cache.get('network_calls', 0))}/{'yes' if live_cache.get('cache_hit') is True else 'no'}",
        f"- Authentication drill provider/pre-cooldown/half-open calls: {_bounded(auth_circuit.get('provider_calls', 0))}/{_bounded(auth_circuit.get('precooldown_calls', 0))}/{_bounded(auth_circuit.get('halfopen_calls', 0))}",
        f"- Authentication drill final circuit open: {'yes' if auth_circuit.get('circuit_state') == 'open' else 'no'}",
        f"- Forced fallback primary/assist/local calls: {_bounded(forced_fallback.get('primary_calls', 0))}/{_bounded(forced_fallback.get('assist_calls', 0))}/{_bounded(forced_fallback.get('fallback_calls', 0))}",
        f"- Local fallback route validated: {'yes' if forced_fallback.get('loopback_ready') is True else 'no'}",
        f"- Service active and healthy: {'yes' if service_health.get('pass') is True else 'no'}",
        f"- Final v2 selected: {'yes' if service_admin.get('v2_selected') is True else 'no'}",
        f"- Final canary disabled: {'yes' if service_admin.get('canary_off_ready') is True else 'no'}",
        f"- Final roles ready: {_bounded(service_admin.get('role_count', 0))}/3",
        "", "## Rollback", "",
        "Startup selection was exercised without provider dispatch: explicit v2, explicit v1, and unavailable-v2 fallback.",
        "The deployed service must finish in v2 mode with group canary disabled.", "",
        "## Safety", "",
        "The canary made no model, OneBot, QQ, generation, or shadow requests. This report contains aggregate fixed fields only.",
    ])
    return "\n".join(lines) + "\n"


class _SafeParser(argparse.ArgumentParser):
    def error(self, _message: str) -> None:
        raise ValueError("invalid_arguments")


def build_parser() -> argparse.ArgumentParser:
    parser = _SafeParser(prog="search-v2-canary", add_help=False)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--mode", choices=sorted(_ALLOWED_MODES), default="offline")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--timeout", type=float, default=8.0)
    parser.add_argument("--report", type=Path)
    return parser


def run_cli(argv: list[str] | None = None, *, base_dir: Path | None = None) -> int:
    try:
        args = build_parser().parse_args(argv)
    except (ValueError, SystemExit):
        return EXIT_USAGE
    if args.runs < 1 or args.runs > 5 or not math.isfinite(args.timeout) or not 1.0 <= args.timeout <= 15.0:
        return EXIT_USAGE
    root = base_dir or Path(__file__).resolve().parents[2]
    report_path = args.report
    if report_path is not None:
        expected = root / "docs" / "search-v2-canary-report.md"
        candidate = report_path if report_path.is_absolute() else root / report_path
        try:
            if (
                candidate.absolute() != expected.absolute()
                or expected.parent.is_symlink()
                or candidate.is_symlink()
                or (candidate.exists() and not candidate.is_file())
            ):
                return EXIT_USAGE
        except OSError:
            return EXIT_USAGE
        report_path = candidate
        if not args.live or args.mode != "all" or args.runs != 3:
            return EXIT_USAGE
    if not args.live and args.mode != "offline":
        return EXIT_USAGE

    try:
        checks = offline_checks(evaluator_path=root / "tests" / "fixtures" / "search_quality_eval.json")
    except BaseException:
        checks = [_check("evaluator", False, error="internal")]
    if args.live:
        config: search_config.SearchConfig | None = None
        try:
            config_utils.load_dotenv(root / ".env")
            loaded = search_config.load_search_config()
            config = loaded if type(loaded) is search_config.SearchConfig else None
            preflight = search_preflight.build_preflight(loaded, dotenv_path=root / ".env")
            preflight_ok = (
                config is not None and preflight.get("ready_role_count") == 3
                and preflight.get("credential_ready_count") == 2
                and preflight.get("credential_duplicate_definition_count") == 0
            )
            checks.append(_check(
                "preflight", preflight_ok, error="none" if preflight_ok else "not_ready",
                role_count=preflight.get("ready_role_count", 0),
                credential_count=preflight.get("credential_ready_count", 0),
                duplicate_count=preflight.get("credential_duplicate_definition_count", 0),
            ))
        except BaseException:
            checks.append(_check("preflight", False, error="not_ready"))
        if config is not None:
            if args.mode in {"providers", "all"}:
                try:
                    checks.extend(live_provider_checks(config, timeout=args.timeout))
                except BaseException:
                    checks.append(_check("primary", False, error="internal"))
            if args.mode in {"fallback", "all"}:
                try:
                    checks.append(live_fallback_check(config, timeout=args.timeout))
                except BaseException:
                    checks.append(_check("forced_fallback", False, error="internal"))
            if args.mode in {"cache", "all"}:
                try:
                    checks.append(live_cache_check(config, timeout=args.timeout))
                except BaseException:
                    checks.append(_check("live_cache", False, error="internal"))
            if args.mode in {"replay", "all"}:
                try:
                    checks.extend(live_replay_checks(config, runs=args.runs, timeout=args.timeout))
                except BaseException:
                    checks.append(_check("replay", False, error="internal"))
            if args.mode in {"service", "all"}:
                try:
                    checks.extend(live_service_check(timeout=args.timeout, base_dir=root))
                except BaseException:
                    checks.append(_check("service_restart", False, error="internal"))

    passed = all(item.get("pass") is True for item in checks)
    provider_requests = sum(
        int(item.get("request_count", 0))
        for item in checks
        if item.get("stage") in {"primary", "assist", "fallback", "forced_fallback", "replay"}
    ) + sum(
        int(item.get("network_calls", 0))
        for item in checks if item.get("stage") == "live_cache"
    )
    basic_attempts = sum(
        int(item.get("basic_attempts", 0))
        for item in checks
        if item.get("stage") in {"primary", "live_cache", "replay_run"}
    )
    revision = "unknown"
    working_tree_dirty = True
    if report_path is not None:
        try:
            completed = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=root, stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                timeout=2.0, check=False,
            )
            candidate_revision = completed.stdout.strip()
            if completed.returncode == 0 and len(candidate_revision) == 40 and all(
                char in "0123456789abcdef" for char in candidate_revision
            ):
                revision = candidate_revision
            dirty_check = subprocess.run(
                ["git", "status", "--porcelain"], cwd=root, stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                timeout=2.0, check=False,
            )
            working_tree_dirty = dirty_check.returncode != 0 or bool(dirty_check.stdout)
        except BaseException:
            pass
    result = {
        "schema_version": 1, "tool_version": TOOL_VERSION,
        "mode": args.mode, "live": args.live, "status": "pass" if passed else "fail",
        "check_count": _bounded(len(checks)), "passed_count": _bounded(sum(item.get("pass") is True for item in checks)),
        "provider_request_count": _bounded(provider_requests),
        "basic_attempt_count": _bounded(basic_attempts),
        "working_tree_dirty": working_tree_dirty,
        "checks": checks,
    }
    if report_path is not None:
        try:
            report_path.write_text(
                safe_report(
                    result, revision=revision,
                    tested_at=datetime.now().astimezone().isoformat(timespec="seconds"),
                ),
                encoding="utf-8",
            )
        except BaseException:
            checks.append(_check("report", False, error="internal"))
            result["status"] = "fail"
            result["check_count"] = _bounded(len(checks))
            result["passed_count"] = _bounded(sum(item.get("pass") is True for item in checks))
            passed = False
    print(json.dumps(result, ensure_ascii=True, sort_keys=True, separators=(",", ":")))
    if passed:
        return EXIT_OK
    if args.live and any(item.get("error") == "not_ready" for item in checks):
        return EXIT_NOT_READY
    return EXIT_LIVE_FAILED if args.live else EXIT_CHECK_FAILED


__all__ = [
    "EXIT_CHECK_FAILED", "EXIT_LIVE_FAILED", "EXIT_NOT_READY", "EXIT_OK", "EXIT_USAGE",
    "TOOL_VERSION", "build_parser", "live_cache_check", "live_fallback_check",
    "live_provider_checks", "live_replay_checks", "offline_checks", "run_cli", "safe_report",
]

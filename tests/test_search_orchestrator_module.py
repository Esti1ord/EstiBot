from __future__ import annotations

import ast
from dataclasses import FrozenInstanceError, replace
from datetime import date, datetime
import itertools
from pathlib import Path
import statistics

import pytest

from qq_hermes_bridge.search import contracts, orchestrator


TODAY = date(2026, 7, 12)


class Clock:
    def __init__(self, value: float = 10.0, step: float = 0.001):
        self.value = value
        self.step = step

    def __call__(self) -> float:
        value = self.value
        self.value += self.step
        return value

    def advance(self, seconds: float) -> None:
        self.value += seconds


class RecordedProvider:
    def __init__(self, responses=(), *, clock: Clock | None = None, advance: float = 0.0):
        self.responses = list(responses)
        self.requests: list[contracts.SearchRequest] = []
        self.clock = clock
        self.advance = advance
        self.name = "hostile-provider-authored-name"

    def search(self, request: contracts.SearchRequest) -> contracts.SearchResponse:
        self.requests.append(request)
        if self.clock is not None:
            self.clock.advance(self.advance)
        value = self.responses.pop(0) if self.responses else contracts.SearchResponse(False, error_type="empty_results")
        if isinstance(value, BaseException):
            raise value
        return value


def item(
    domain: str = "alpha.cn",
    *,
    title: str = "Acme public facts",
    snippet: str = "Acme public facts detailed public information",
    published_at: str = "2026-07-12",
    path: str = "/article",
) -> contracts.Evidence:
    return contracts.Evidence(
        title,
        f"https://{domain}{path}",
        snippet,
        published_at=published_at,
    )


def response(*items: contracts.Evidence, cached: bool = False) -> contracts.SearchResponse:
    return contracts.SearchResponse(
        True,
        items,
        cached=cached,
        execution_summary=contracts.SearchExecutionSummary(
            tavily_basic_credit_equivalent_attempts=1,
        ),
    )


def failure(error_type: str, *, dispatched: bool = False) -> contracts.SearchResponse:
    return contracts.SearchResponse(
        False,
        error_type=error_type,
        execution_summary=contracts.SearchExecutionSummary(
            tavily_basic_credit_equivalent_attempts=1 if dispatched else 0,
        ),
    )


def plan(
    *,
    reason: str = "external_fact",
    subject: str = "Acme public facts",
    volatility: str = "stable",
    risk: str = "external_fact",
    answer_slot: str = "general",
    target_date: date | None = None,
    source_requested: bool = False,
    variants: tuple[contracts.QueryVariant, ...] | None = None,
    budget: contracts.RetrievalBudget | None = None,
) -> contracts.RetrievalPlan:
    intent = contracts.SearchIntent(
        "search",
        reason,
        subject,
        volatility=volatility,
        risk=risk,
        answer_slot=answer_slot,
        target_date=target_date,
        source_requested=source_requested,
    )
    return contracts.RetrievalPlan(
        "orchestrator-test",
        intent,
        variants or (contracts.QueryVariant("primary", subject, "primary"),),
        budget=budget or contracts.RetrievalBudget(),
    )


def run(target, *, primary=None, assist=None, fallback=None, fetch=None, clock=None, authenticated=True):
    return orchestrator.execute_plan(
        target,
        primary=primary,
        assist=assist,
        fallback=fallback,
        page_verifier=fetch,
        assist_authenticated=authenticated,
        operational_date=TODAY,
        monotonic=clock or Clock(),
    )


def test_orchestrator_import_boundary_is_pure_except_for_phase5_cache_trust():
    tree = ast.parse(Path(orchestrator.__file__).read_text(encoding="utf-8"))
    imported = " ".join(
        [alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names]
        + [node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
    )
    for forbidden in (
        "runtime", "config", "search_service", "prompt", "subprocess",
        "thread", "asyncio", "hermes", "session", "urllib.request", "httpx",
    ):
        assert forbidden not in imported


def test_primary_sufficient_stops_after_exactly_one_tavily_attempt():
    primary = RecordedProvider([response(item())])
    assist = RecordedProvider([response(item("beta.org"))])
    result = run(plan(), primary=primary, assist=assist)
    assert result.assessment.status == "sufficient"
    assert len(primary.requests) == 1
    assert not assist.requests
    assert result.response.execution_summary.tavily_basic_credit_equivalent_attempts == 1
    assert result.transitions[-1] is orchestrator.SearchTransition.STOP_SUFFICIENT


def test_assist_is_conditional_and_uses_targeted_variant():
    irrelevant = item(title="Weather elsewhere", snippet="Weather elsewhere unrelated report")
    primary = RecordedProvider([response(irrelevant)])
    assist = RecordedProvider([response(item("beta.org"))])
    variants = (
        contracts.QueryVariant("base", "Acme public facts", "primary"),
        contracts.QueryVariant("official", "Acme public facts official", "official"),
    )
    result = run(plan(variants=variants), primary=primary, assist=assist)
    assert result.assessment.status == "sufficient"
    assert [request.query_variant_id for request in assist.requests] == ["official"]
    assert result.response.execution_summary.assist_attempts == 1


def test_qualified_live_evidence_is_corroborated_when_assist_is_available():
    target = plan(
        reason="event_schedule",
        subject="HLE vs BLG final",
        volatility="live",
        answer_slot="event_matchup",
        target_date=TODAY,
    )
    first = item(title="HLE vs BLG final", snippet="2026-07-12 HLE vs BLG final schedule")
    second = item("beta.org", title=first.title, snippet=first.snippet)
    primary = RecordedProvider([response(first)])
    assist = RecordedProvider([response(second)])
    result = run(target, primary=primary, assist=assist)
    assert len(assist.requests) == 1
    assert result.assessment.status == "sufficient"
    assert result.assessment.independent_source_count == 2


def test_second_assist_is_reserved_for_high_risk_or_conflict_policy():
    variants = (
        contracts.QueryVariant("base", "Acme 2026 revenue", "primary"),
        contracts.QueryVariant("official", "Acme 2026 revenue official", "official"),
        contracts.QueryVariant("corroborate", "Acme 2026 revenue corroborate", "corroboration"),
    )
    target = plan(
        reason="high_risk_metric",
        subject="Acme 2026 revenue",
        risk="high_risk_metric",
        variants=variants,
        budget=contracts.RetrievalBudget(
            tavily_basic_request_limit=1,
            anysearch_call_limit=2,
            searxng_call_limit=0,
        ),
    )
    relevant = item(title="Acme 2026 revenue", snippet="Acme 2026 revenue 10 million public metric")
    irrelevant = item("weather.org", title="Weather", snippet="Weather unrelated")
    independent = item("beta.org", title=relevant.title, snippet=relevant.snippet)
    assist = RecordedProvider([response(irrelevant), response(independent)])
    result = run(target, primary=RecordedProvider([response(relevant)]), assist=assist)
    assert len(assist.requests) == 2
    assert result.assessment.status == "sufficient"


def test_ordinary_qualified_live_path_never_spends_a_second_assist_call():
    target = plan(
        reason="event_schedule",
        subject="HLE vs BLG final",
        volatility="live",
        answer_slot="event_matchup",
        target_date=TODAY,
        variants=(contracts.QueryVariant("base", "HLE vs BLG final", "primary"),),
        budget=contracts.RetrievalBudget(
            tavily_basic_request_limit=1,
            anysearch_call_limit=2,
            searxng_call_limit=0,
        ),
    )
    event = item(title="HLE vs BLG final", snippet="2026-07-12 HLE vs BLG final schedule")
    assist = RecordedProvider([response(event), response(item("gamma.net"))])
    result = run(target, primary=RecordedProvider([response(event)]), assist=assist)
    assert len(assist.requests) == 1
    assert result.assessment.status == "qualified"


def test_fallback_runs_only_after_external_routes_miss():
    primary = RecordedProvider([contracts.SearchResponse(False, error_type="timeout")])
    assist = RecordedProvider([contracts.SearchResponse(False, error_type="rate_limited")])
    fallback = RecordedProvider([response(item("gamma.net"))])
    result = run(plan(), primary=primary, assist=assist, fallback=fallback)
    assert len(primary.requests) == len(assist.requests) == len(fallback.requests) == 1
    assert result.assessment.status == "sufficient"
    assert orchestrator.SearchTransition.FALLBACK_DISPATCH in result.transitions


def test_fallback_does_not_run_after_primary_success():
    fallback = RecordedProvider([response(item("gamma.net"))])
    result = run(plan(), primary=RecordedProvider([response(item())]), fallback=fallback)
    assert result.assessment.status == "sufficient"
    assert not fallback.requests


def test_page_fetch_is_targeted_and_receives_absolute_deadline_and_remaining_timeout():
    target = plan(
        reason="event_schedule",
        subject="HLE vs BLG final",
        volatility="live",
        answer_slot="event_matchup",
        target_date=TODAY,
        budget=contracts.RetrievalBudget(page_fetch_limit=1, anysearch_call_limit=0),
    )
    weak = item(
        title="HLE vs BLG final",
        snippet="2026-07-11 HLE vs BLG final schedule",
        published_at="2026-07-11",
    )
    calls = []

    def fetch(evidence, *, deadline, timeout_seconds):
        calls.append((evidence, deadline, timeout_seconds))
        return contracts.PageVerification(
            "verified",
            "2026-07-12 HLE vs BLG final schedule",
            "2026-07-12",
            verified_at=datetime(2026, 7, 12),
        )

    result = run(target, primary=RecordedProvider([response(weak)]), fetch=fetch, clock=Clock(20.0))
    assert len(calls) == 1
    assert calls[0][1] > 20.0
    assert 0 < calls[0][2] <= target.budget.total_seconds
    assert result.response.results[0].page_verification.status == "verified"
    assert result.response.results[0].provenance
    assert result.response.execution_summary.page_fetch_attempts == 1


def test_failed_fetch_preserves_good_evidence_and_does_not_add_provenance():
    target = plan(
        reason="event_schedule",
        subject="HLE vs BLG final",
        volatility="live",
        answer_slot="event_matchup",
        target_date=TODAY,
        budget=contracts.RetrievalBudget(page_fetch_limit=1, anysearch_call_limit=0),
    )
    weak = item(title="HLE vs BLG final", snippet="HLE vs BLG final schedule")
    result = run(
        target,
        primary=RecordedProvider([response(weak)]),
        fetch=lambda *args, **kwargs: contracts.PageVerification("failed", error_type="timeout"),
    )
    assert result.response.results
    assert result.response.results[0].page_verification.status == "not_attempted"
    assert len(result.response.results[0].provenance) == 1


def test_page_fetch_is_not_spent_on_originality_that_typed_verification_cannot_prove():
    target = plan(
        source_requested=True,
        answer_slot="source",
        budget=contracts.RetrievalBudget(
            tavily_basic_request_limit=1,
            anysearch_call_limit=1,
            searxng_call_limit=0,
            page_fetch_limit=2,
        ),
    )
    calls = []

    def fetch(*args, **kwargs):
        calls.append((args, kwargs))
        return contracts.PageVerification("verified", "Acme public facts")

    result = run(
        target,
        primary=RecordedProvider([response(item())]),
        assist=RecordedProvider([response(item("beta.org"))]),
        fetch=fetch,
    )
    assert not calls
    assert result.response.execution_summary.page_fetch_attempts == 0


def test_forged_page_verification_fails_closed_without_losing_evidence():
    target = plan(
        reason="event_schedule",
        subject="HLE vs BLG final",
        volatility="live",
        answer_slot="event_matchup",
        target_date=TODAY,
        budget=contracts.RetrievalBudget(page_fetch_limit=1, anysearch_call_limit=0),
    )
    forged = object.__new__(contracts.PageVerification)
    object.__setattr__(forged, "status", "verified")
    object.__setattr__(forged, "excerpt", object())
    object.__setattr__(forged, "published_at", "2026-07-12")
    object.__setattr__(forged, "error_type", "")
    object.__setattr__(forged, "verified_at", datetime(2026, 7, 12))
    weak = item(title="HLE vs BLG final", snippet="HLE vs BLG final schedule")
    result = run(
        target,
        primary=RecordedProvider([response(weak)]),
        fetch=lambda *args, **kwargs: forged,
    )
    assert result.response.results
    assert result.response.results[0].page_verification.status == "not_attempted"


def test_one_typed_followup_is_non_recursive_and_consumes_both_budgets_before_dispatch():
    target = plan(
        reason="event_schedule",
        subject="HLE vs BLG final",
        volatility="live",
        answer_slot="event_matchup",
        target_date=TODAY,
        budget=contracts.RetrievalBudget(
            tavily_basic_request_limit=2,
            anysearch_call_limit=0,
            searxng_call_limit=0,
            page_fetch_limit=0,
        ),
    )
    weak = item(
        title="HLE vs BLG final",
        snippet="2026-07-11 HLE vs BLG final schedule",
        published_at="2026-07-11",
    )
    strong = item("beta.org", title="HLE vs BLG final", snippet="2026-07-12 HLE vs BLG final schedule")
    primary = RecordedProvider([response(weak), response(strong)])
    result = run(target, primary=primary)
    assert len(primary.requests) == 2
    assert primary.requests[1].query_variant_id == "followup"
    assert result.response.execution_summary.primary_attempts == 2
    assert result.response.execution_summary.followup_attempts == 1
    assert result.transitions.count(orchestrator.SearchTransition.FOLLOWUP_DISPATCH) == 1


@pytest.mark.parametrize("failure", [
    contracts.SearchResponse(False, error_type="disabled"),
    contracts.SearchResponse(False, error_type="authentication_required"),
    contracts.SearchResponse(False, error_type="rate_limited"),
    contracts.SearchResponse(False, error_type="quota_exceeded"),
    contracts.SearchResponse(False, error_type="transport_error"),
    contracts.SearchResponse(False, error_type="timeout"),
    contracts.SearchResponse(False, error_type="invalid_response"),
    RuntimeError("private query and response body"),
])
def test_provider_fault_matrix_keeps_fixed_content_free_failure(failure):
    result = run(
        plan(budget=contracts.RetrievalBudget(anysearch_call_limit=0, searxng_call_limit=0)),
        primary=RecordedProvider([failure]),
    )
    assert not result.response.ok
    assert result.response.error_type == "search_failed"
    assert result.response.execution_summary.primary_attempts == 1
    rendered = repr(result)
    assert "private query" not in rendered
    assert "response body" not in rendered


def test_partial_usable_evidence_survives_later_provider_exception():
    target = plan(
        risk="high_risk_metric",
        reason="high_risk_metric",
        subject="Acme 2026 revenue",
        budget=contracts.RetrievalBudget(tavily_basic_request_limit=1, anysearch_call_limit=1),
    )
    good = item(title="Acme 2026 revenue", snippet="Acme 2026 revenue 10 million public metric")
    result = run(
        target,
        primary=RecordedProvider([response(good)]),
        assist=RecordedProvider([RuntimeError("secret")]),
    )
    assert result.response.results
    assert result.assessment.status == "insufficient"
    assert result.response.execution_summary.assist_outcome == "failed"


@pytest.mark.parametrize("failure", [
    contracts.SearchResponse(False, error_type="authentication_required"),
    contracts.SearchResponse(False, error_type="rate_limited"),
    contracts.SearchResponse(False, error_type="quota_exceeded"),
    contracts.SearchResponse(False, error_type="timeout"),
    RuntimeError("private assist response body"),
])
def test_assist_fault_matrix_preserves_primary_evidence(failure):
    target = plan(
        reason="high_risk_metric",
        subject="Acme 2026 revenue",
        risk="high_risk_metric",
        budget=contracts.RetrievalBudget(
            tavily_basic_request_limit=1,
            anysearch_call_limit=1,
            searxng_call_limit=0,
            page_fetch_limit=0,
        ),
    )
    good = item(title="Acme 2026 revenue", snippet="Acme 2026 revenue 10 million")
    assist = RecordedProvider([failure])
    result = run(target, primary=RecordedProvider([response(good)]), assist=assist)
    assert len(assist.requests) == 1
    assert result.response.results
    assert result.response.execution_summary.assist_attempts == 1
    assert "private assist response body" not in repr(result)


@pytest.mark.parametrize("failure", [
    contracts.SearchResponse(False, error_type="disabled"),
    contracts.SearchResponse(False, error_type="transport_error"),
    contracts.SearchResponse(False, error_type="timeout"),
    RuntimeError("private fallback response body"),
])
def test_fallback_fault_matrix_is_terminal_and_content_free(failure):
    target = plan(budget=contracts.RetrievalBudget(anysearch_call_limit=0))
    fallback = RecordedProvider([failure])
    result = run(
        target,
        primary=RecordedProvider([contracts.SearchResponse(False, error_type="timeout")]),
        fallback=fallback,
    )
    assert len(fallback.requests) == 1
    assert result.response.execution_summary.fallback_attempts == 1
    assert not result.response.results
    assert "private fallback response body" not in repr(result)


def test_late_provider_response_is_discarded_and_no_call_occurs_after_deadline():
    clock = Clock(step=0.0)
    primary = RecordedProvider([response(item())], clock=clock, advance=9.0)
    assist = RecordedProvider([response(item("beta.org"))])
    target = plan(budget=contracts.RetrievalBudget(total_seconds=1.0))
    result = run(target, primary=primary, assist=assist, clock=clock)
    assert not result.response.results
    assert not assist.requests
    assert result.response.execution_summary.primary_outcome == "timeout"
    assert result.transitions[-1] is orchestrator.SearchTransition.STOP_DEADLINE


def test_deadline_race_reserves_route_budget_but_does_not_charge_undispatched_tavily():
    clock_values = iter((10.0, 11.0))
    primary = RecordedProvider([response(item())])
    target = plan(budget=contracts.RetrievalBudget(total_seconds=1.0))
    result = run(target, primary=primary, clock=lambda: next(clock_values))
    summary = result.response.execution_summary
    assert not primary.requests
    assert summary.primary_attempts == 1
    assert summary.tavily_basic_credit_equivalent_attempts == 0
    assert summary.primary_outcome == "timeout"


def test_provider_reported_timeout_keeps_fixed_timeout_outcome():
    result = run(
        plan(budget=contracts.RetrievalBudget(anysearch_call_limit=0, searxng_call_limit=0)),
        primary=RecordedProvider([contracts.SearchResponse(False, error_type="timeout")]),
    )
    assert result.response.execution_summary.primary_outcome == "timeout"


@pytest.mark.parametrize("error_type", [
    "missing_api_key", "invalid_endpoint", "empty_sanitized_query",
])
def test_primary_pre_http_failures_consume_route_budget_but_zero_tavily_credit(error_type):
    primary = RecordedProvider([failure(error_type)])
    result = run(
        plan(budget=contracts.RetrievalBudget(anysearch_call_limit=0, searxng_call_limit=0)),
        primary=primary,
    )
    summary = result.response.execution_summary
    assert len(primary.requests) == 1
    assert summary.primary_attempts == 1
    assert summary.tavily_basic_credit_equivalent_attempts == 0


@pytest.mark.parametrize("error_type", [
    "timeout", "http_error", "http_status", "invalid_json", "invalid_response",
])
def test_primary_dispatched_failures_retain_one_tavily_credit(error_type):
    primary = RecordedProvider([failure(error_type, dispatched=True)])
    result = run(
        plan(budget=contracts.RetrievalBudget(anysearch_call_limit=0, searxng_call_limit=0)),
        primary=primary,
    )
    summary = result.response.execution_summary
    assert len(primary.requests) == 1
    assert summary.primary_attempts == 1
    assert summary.tavily_basic_credit_equivalent_attempts == 1


def test_non_primary_and_response_subclass_cannot_forge_tavily_credit():
    class ForgedResponse(contracts.SearchResponse):
        pass

    forged = ForgedResponse(
        False,
        error_type="missing_api_key",
        execution_summary=contracts.SearchExecutionSummary(
            tavily_basic_credit_equivalent_attempts=64,
        ),
    )
    primary_result = run(
        plan(budget=contracts.RetrievalBudget(anysearch_call_limit=0, searxng_call_limit=0)),
        primary=RecordedProvider([forged]),
    )
    assert primary_result.response.execution_summary.tavily_basic_credit_equivalent_attempts == 0

    target = plan(
        risk="high_risk_metric",
        reason="high_risk_metric",
        subject="Acme 2026 revenue",
        budget=contracts.RetrievalBudget(
            tavily_basic_request_limit=1,
            anysearch_call_limit=1,
            searxng_call_limit=0,
            page_fetch_limit=0,
        ),
    )
    assist_result = run(
        target,
        primary=RecordedProvider([failure("missing_api_key")]),
        assist=RecordedProvider([response(item("beta.org"))]),
    )
    assert assist_result.response.execution_summary.tavily_basic_credit_equivalent_attempts == 0


def test_budget_and_remaining_time_are_exact_before_every_dispatch():
    clock = Clock(100.0, step=0.1)
    primary = RecordedProvider([
        response(item(title="Weather", snippet="Weather unrelated")),
        response(item("beta.org")),
    ])
    target = plan(
        variants=(
            contracts.QueryVariant("base", "Acme public facts", "primary"),
            contracts.QueryVariant("official", "Acme public facts official", "official"),
        ),
        budget=contracts.RetrievalBudget(
            total_seconds=2.0,
            tavily_basic_request_limit=2,
            anysearch_call_limit=0,
            searxng_call_limit=0,
        ),
    )
    result = run(target, primary=primary, clock=clock)
    assert len(primary.requests) == 2
    assert primary.requests[0].timeout_seconds > primary.requests[1].timeout_seconds > 0
    assert result.response.execution_summary.primary_attempts == 2
    assert result.response.execution_summary.tavily_basic_credit_equivalent_attempts == 2


def test_same_route_never_repeats_an_exhausted_query_purpose():
    target = plan(
        variants=(
            contracts.QueryVariant("base", "Acme public facts", "primary"),
            contracts.QueryVariant("official-a", "Acme public facts official", "official"),
            contracts.QueryVariant("official-b", "Acme public facts original source", "official"),
        ),
        budget=contracts.RetrievalBudget(
            tavily_basic_request_limit=4,
            anysearch_call_limit=0,
            searxng_call_limit=0,
            page_fetch_limit=0,
        ),
    )
    irrelevant = response(item(title="Weather", snippet="Weather unrelated"))
    primary = RecordedProvider([irrelevant, irrelevant, irrelevant])
    result = run(target, primary=primary)
    assert [(request.query_variant_id, request.query_purpose) for request in primary.requests] == [
        ("base", "primary"),
        ("official-a", "official"),
    ]
    assert result.response.execution_summary.primary_attempts == 2


def test_fallback_resolves_remaining_breadth_only_after_external_routes_are_exhausted():
    target = plan(
        budget=contracts.RetrievalBudget(
            tavily_basic_request_limit=1,
            anysearch_call_limit=1,
            searxng_call_limit=1,
            page_fetch_limit=0,
        ),
    )
    weak = item(title="Weather", snippet="Weather unrelated")
    fallback = RecordedProvider([response(item("gamma.net"))])
    result = run(
        target,
        primary=RecordedProvider([response(weak)]),
        assist=None,
        fallback=fallback,
    )
    assert len(fallback.requests) == 1
    assert result.assessment.status == "sufficient"


def test_forged_provider_metadata_cannot_promote_and_bridge_provenance_is_immutable():
    forged = replace(
        item(title="Weather", snippet="Weather unrelated"),
        provenance=(contracts.EvidenceProvenance(
            "forged-secret", "fallback", "forged", "official", 0, 999999.0,
            datetime(2099, 1, 1), date_constraint_applied=True, cached=True,
        ),),
        page_verification=contracts.PageVerification("verified", "Acme public facts"),
        original_source=True,
    )
    result = run(
        plan(budget=contracts.RetrievalBudget(anysearch_call_limit=0, searxng_call_limit=0)),
        primary=RecordedProvider([response(forged, cached=True)]),
    )
    admitted = result.response.results[0]
    assert admitted.page_verification.status == "not_attempted"
    assert admitted.provenance[0].provider_key == "tavily"
    assert admitted.provenance[0].role == "primary"
    assert admitted.provenance[0].provider_score is None
    assert admitted.provenance[0].cached is False
    with pytest.raises(FrozenInstanceError):
        admitted.provenance[0].role = "assist"


def test_plan_hints_cannot_forge_unapplied_date_or_domain_constraints():
    target = plan(
        target_date=TODAY,
        variants=(contracts.QueryVariant(
            "date-hint",
            "Acme public facts without a date",
            "date",
            target_date=TODAY,
            preferred_domains=("official.example.org",),
        ),),
        budget=contracts.RetrievalBudget(anysearch_call_limit=0, searxng_call_limit=0),
    )
    result = run(target, primary=RecordedProvider([response(item())]))
    provenance = result.response.results[0].provenance[0]
    assert provenance.date_constraint_applied is False
    assert provenance.domain_constraint_applied is False


def test_exact_target_date_query_records_bridge_computed_date_constraint():
    target = plan(
        target_date=TODAY,
        variants=(contracts.QueryVariant(
            "date",
            "Acme public facts 2026-07-12",
            "date",
            target_date=TODAY,
        ),),
    )
    result = run(target, primary=RecordedProvider([response(item())]))
    assert result.response.results[0].provenance[0].date_constraint_applied is True


@pytest.mark.parametrize("url", [
    "https://alpha.cn/path#private-fragment",
    "https://alpha.cn/path with space",
    "https://alpha.cn/path%0aheader",
    "https://alpha.cn/path%zz",
    "https://alpha.cn\\@evil.org/path",
    "https://alpha.cn:99999/path",
    "https://bad_host.cn/path",
])
def test_hostile_provider_urls_are_rejected_before_ranking(url):
    hostile = contracts.Evidence("Acme public facts", url, "Acme public facts")
    result = run(
        plan(budget=contracts.RetrievalBudget(anysearch_call_limit=0, searxng_call_limit=0)),
        primary=RecordedProvider([response(hostile)]),
    )
    assert not result.response.results


def test_hostile_response_tuple_subclass_fails_closed():
    class HostileTuple(tuple):
        def __getitem__(self, key):
            raise RuntimeError("private response body")

    malformed = object.__new__(contracts.SearchResponse)
    object.__setattr__(malformed, "ok", True)
    object.__setattr__(malformed, "results", HostileTuple((item(),)))
    object.__setattr__(malformed, "cached", False)
    object.__setattr__(malformed, "error_type", "")
    result = run(plan(), primary=RecordedProvider([malformed]))
    assert not result.response.ok


def test_duplicate_routes_merge_provenance_but_page_verification_stays_separate():
    target = plan(risk="high_risk_metric", reason="high_risk_metric", subject="Acme 2026 revenue")
    shared = item(title="Acme 2026 revenue", snippet="Acme 2026 revenue 10 million public metric")
    result = run(
        target,
        primary=RecordedProvider([response(shared)]),
        assist=RecordedProvider([response(shared)]),
    )
    merged = result.response.results[0]
    assert {record.role for record in merged.provenance} == {"primary", "assist"}
    assert merged.page_verification.status == "not_attempted"


def test_response_reversal_is_fully_order_invariant():
    alpha = item("alpha.cn", title="Acme public facts A", snippet="Acme public facts detailed A")
    beta = item("beta.org", title="Acme public facts B", snippet="Acme public facts detailed B")
    first = run(plan(), primary=RecordedProvider([response(alpha, beta)]), clock=Clock())
    second = run(plan(), primary=RecordedProvider([response(beta, alpha)]), clock=Clock())
    assert first.response.results == second.response.results
    assert first.assessment == second.assessment
    assert first.response.execution_summary.stop_reason == second.response.execution_summary.stop_reason
    assert first.transitions == second.transitions


def test_query_permutations_and_response_reversal_keep_state_machine_identical():
    variants = (
        contracts.QueryVariant("base", "Acme public facts", "primary"),
        contracts.QueryVariant("date", "Acme public facts 2026-07-12", "date", target_date=TODAY),
        contracts.QueryVariant("official", "Acme public facts official", "official"),
    )
    alpha = item("alpha.cn", title="Weather A", snippet="Weather unrelated A")
    beta = item("beta.org", title="Weather B", snippet="Weather unrelated B")
    baseline = None
    for variant_order in itertools.permutations(variants):
        for evidence_order in ((alpha, beta), (beta, alpha)):
            target = plan(
                target_date=TODAY,
                variants=variant_order,
                budget=contracts.RetrievalBudget(
                    tavily_basic_request_limit=3,
                    anysearch_call_limit=0,
                    searxng_call_limit=0,
                    page_fetch_limit=0,
                ),
            )
            result = run(
                target,
                primary=RecordedProvider([response(*evidence_order)] * 3),
            )
            observed = (
                result.response.results,
                result.assessment,
                result.response.execution_summary,
                result.transitions,
            )
            baseline = observed if baseline is None else baseline
            assert observed == baseline


def test_provider_presence_and_authentication_gate_fail_closed():
    assist = RecordedProvider([response(item("beta.org"))])
    result = run(plan(), primary=None, assist=assist, authenticated=False)
    assert not assist.requests
    assert not result.response.ok


def test_hostile_inputs_clocks_fetchers_and_malformed_responses_fail_closed():
    forged = object.__new__(contracts.RetrievalPlan)
    object.__setattr__(forged, "plan_id", "private-plan")
    object.__setattr__(forged, "intent", object())
    object.__setattr__(forged, "variants", ())
    object.__setattr__(forged, "budget", object())
    object.__setattr__(forged, "max_followups", 1)
    object.__setattr__(forged, "category", "general")
    result = run(forged, primary=RecordedProvider([response(item())]))
    assert not result.response.ok
    assert result.transitions[-1] is orchestrator.SearchTransition.STOP_FAILED

    bad_clock = lambda: float("nan")
    result = run(plan(), primary=RecordedProvider([response(item())]), clock=bad_clock)
    assert not result.response.ok

    clock_values = iter((10.0, 9.0))
    result = run(
        plan(),
        primary=RecordedProvider([response(item())]),
        clock=lambda: next(clock_values),
    )
    assert not result.response.ok
    assert result.response.execution_summary.primary_outcome == "timeout"

    malformed = object.__new__(contracts.SearchResponse)
    object.__setattr__(malformed, "ok", True)
    object.__setattr__(malformed, "results", "private-body")
    object.__setattr__(malformed, "cached", False)
    provider = RecordedProvider([malformed])
    result = run(plan(), primary=provider)
    assert not result.response.ok


def test_repr_and_transition_values_never_expose_content_or_identifiers():
    secret_query = "private-query-975688631"
    target = plan(subject=secret_query)
    result = run(target, primary=RecordedProvider([response(item())]))
    rendered = repr(result)
    assert secret_query not in rendered
    assert "975688631" not in rendered
    assert "https://" not in rendered
    assert all(type(value.value) is str for value in result.transitions)


def test_final_candidate_and_prompt_bounds_are_enforced():
    many = tuple(item(f"d{index}.example.org", title=f"Acme public facts {index}") for index in range(20))
    target = plan(budget=contracts.RetrievalBudget(max_candidates=7, max_prompt_evidence=3))
    result = run(target, primary=RecordedProvider([response(*many)]))
    assert len(result.response.results) == 3


def test_phase4_named_scenario_matrix_measures_credit_median_and_p95():
    scenarios = (
        [(f"stable-primary-{index}", "primary_sufficient", 1) for index in range(20)]
        + [(f"live-corroboration-{index}", "qualified_assist", 1) for index in range(8)]
        + [(f"primary-failure-{index}", "primary_failure_assist", 1) for index in range(6)]
        + [(f"targeted-primary-{index}", "targeted_primary", 2) for index in range(6)]
    )
    assert len(scenarios) == 40
    credits = []
    for name, kind, expected_credit in scenarios:
        assist = None
        if kind == "primary_sufficient":
            target = plan()
            primary = RecordedProvider([response(item(f"{name}.org"))])
        elif kind == "qualified_assist":
            target = plan(
                reason="event_schedule",
                subject="HLE vs BLG final",
                volatility="live",
                answer_slot="event_matchup",
                target_date=TODAY,
            )
            event = item(
                f"{name}.org",
                title="HLE vs BLG final",
                snippet="2026-07-12 HLE vs BLG final schedule",
            )
            primary = RecordedProvider([response(event)])
            assist = RecordedProvider([response(replace(event, url=f"https://assist-{name}.net/article"))])
        elif kind == "primary_failure_assist":
            target = plan()
            primary = RecordedProvider([failure("timeout", dispatched=True)])
            assist = RecordedProvider([response(item(f"{name}.org"))])
        else:
            target = plan(
                variants=(
                    contracts.QueryVariant("base", "Acme public facts", "primary"),
                    contracts.QueryVariant("official", "Acme public facts official", "official"),
                ),
                budget=contracts.RetrievalBudget(
                    tavily_basic_request_limit=2,
                    anysearch_call_limit=0,
                    searxng_call_limit=0,
                ),
            )
            primary = RecordedProvider([
                response(item(title="Weather", snippet="Weather unrelated")),
                response(item(f"{name}.org")),
            ])
        result = run(target, primary=primary, assist=assist)
        credit = result.response.execution_summary.tavily_basic_credit_equivalent_attempts
        assert credit == expected_credit, name
        credits.append(credit)
    assert statistics.median(credits) <= 1
    ordered = sorted(credits)
    p95 = ordered[max(0, int(len(ordered) * 0.95 + 0.999999) - 1)]
    assert p95 <= 2

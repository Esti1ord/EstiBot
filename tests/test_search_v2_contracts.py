from __future__ import annotations

import dataclasses
import importlib.util
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from qq_hermes_bridge import search_service
from qq_hermes_bridge.search import compat, contracts
from qq_hermes_bridge.search.providers.base import SearchProvider
from qq_hermes_bridge.search.runtime import SearchRuntime


BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def load_bridge_module():
    spec = importlib.util.spec_from_file_location("bridge_search_v2_under_test", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _provenance(provider: str, role: str, variant: str) -> contracts.EvidenceProvenance:
    return contracts.EvidenceProvenance(
        provider_key=provider,
        role=role,
        query_variant_id=variant,
        query_purpose="corroboration" if role == "assist" else "primary",
        provider_rank=1,
        provider_score=0.8,
        retrieved_at=datetime(2026, 7, 12, 12, 0, tzinfo=timezone.utc),
        date_constraint_applied=True,
        domain_constraint_applied=False,
        cached=False,
    )


def test_contracts_are_frozen_bounded_repr_hidden_and_runtime_independent():
    mutable_range = [date(2026, 7, 13), date(2026, 7, 12)]
    intent = contracts.SearchIntent(
        action="search",
        reason="event_schedule",
        subject="private-query-needle" * 30,
        volatility="live",
        risk="external_fact",
        answer_slot="event_matchup",
        target_date=date(2026, 7, 12),
        date_range=mutable_range,
        timezone_name="Asia/Shanghai",
    )
    variant = contracts.QueryVariant(
        variant_id="opaque-plan-fragment",
        text="private-query-needle",
        purpose="date",
        preferred_domains=tuple(f"site-{index}.org" for index in range(20)),
    )
    plan = contracts.RetrievalPlan(
        plan_id="opaque-plan-id",
        intent=intent,
        variants=(variant,) * 8,
        budget=contracts.RetrievalBudget(total_seconds=999, max_prompt_evidence=999),
        max_followups=9,
    )
    evidence = contracts.Evidence(
        title="private-title",
        url="https://private-url.example/item",
        snippet="private-snippet",
        provenance=(_provenance("private-provider", "primary", "private-variant"),),
    )
    request = contracts.SearchRequest("private-query-needle", query_variant_id="private-variant")
    response = contracts.SearchResponse(ok=True, results=(evidence,))
    turn = contracts.SearchTurn(
        "private-query-needle",
        "direct",
        datetime(2026, 7, 12, tzinfo=timezone.utc),
        group_key="private-group-key",
        user_key="private-user-key",
    )
    outcome = contracts.SearchOutcome(
        "ok",
        intent,
        response,
        contracts.EvidenceAssessment("sufficient", "adequate_evidence"),
        "private-rendered-context",
    )

    assert len(intent.subject) == 200
    assert intent.date_range == (date(2026, 7, 12), date(2026, 7, 13))
    mutable_range[0] = date(2030, 1, 1)
    assert intent.date_range == (date(2026, 7, 12), date(2026, 7, 13))
    assert len(variant.preferred_domains) == 8
    assert len(plan.variants) == 1
    assert plan.budget.total_seconds == 60.0
    assert plan.budget.max_prompt_evidence == 10
    assert plan.max_followups == 1
    combined_repr = repr((intent, variant, plan, evidence, request, response, turn, outcome))
    for unsafe in (
        "private-query-needle", "opaque-plan-id", "private-url", "private-provider",
        "private-group-key", "private-user-key", "private-rendered-context",
    ):
        assert unsafe not in combined_repr
    with pytest.raises(dataclasses.FrozenInstanceError):
        intent.subject = "changed"
    assert "qq_hermes_bridge.runtime" not in contracts.__dict__
    assert "search_provider" not in contracts.__dict__


def test_multi_provenance_merge_keeps_page_verification_separate():
    first = contracts.Evidence(
        title="Result",
        url="https://example.test/item?utm_source=a",
        snippet="First",
        provenance=(_provenance("tavily", "primary", "q1"),),
        page_verification=contracts.PageVerification(status="not_attempted"),
    )
    second = contracts.Evidence(
        title="Result duplicate",
        url="https://example.test/item",
        snippet="Second",
        provenance=(_provenance("anysearch", "assist", "q2"),),
        page_verification=contracts.PageVerification(
            status="verified",
            excerpt="verified page excerpt",
            verified_at=datetime(2026, 7, 12, tzinfo=timezone.utc),
        ),
    )
    third = contracts.Evidence(
        title="Result duplicate through another query",
        url="https://example.test/item?fbclid=tracking",
        snippet="Third",
        provenance=(_provenance("tavily", "primary", "q3"),),
        page_verification=contracts.PageVerification(status="failed", error_type="http_status"),
    )

    merged = compat.merge_evidence((first, second, third))

    assert len(merged) == 1
    assert {item.provider_key for item in merged[0].provenance} == {"tavily", "anysearch"}
    assert {(item.provider_key, item.query_variant_id) for item in merged[0].provenance} == {
        ("tavily", "q1"),
        ("anysearch", "q2"),
        ("tavily", "q3"),
    }
    assert merged[0].page_verification.status == "verified"
    assert merged[0].page_verification.excerpt == "verified page excerpt"
    assert all(not hasattr(item, "excerpt") for item in merged[0].provenance)


def test_provider_boundary_discards_spoofed_flags_but_bridge_boundary_roundtrips_all_v1_fields():
    legacy = search_service.SearchEvidence(
        title="Title",
        url="https://example.test/item",
        snippet="Snippet",
        source="example.test",
        published_at="2026-07-12",
        provider_ids=("spoofed-provider", "second-path"),
        provider_rank=7,
        page_excerpt="Page body",
        page_fetched=True,
        date_pinned_retrieval=True,
        original_source=True,
    )
    untrusted = compat.v1_evidence_to_v2(
        legacy,
        provider_keys=("bridge-provider",),
        role_by_provider={"bridge-provider": "assist"},
        query_variant_id="bridge-variant",
        query_purpose="official",
        date_constraint_applied=False,
        trust_bridge_metadata=False,
    )
    assert tuple(item.provider_key for item in untrusted.provenance) == ("bridge-provider",)
    assert untrusted.provenance[0].role == "assist"
    assert untrusted.provenance[0].provider_rank == 0
    assert untrusted.provenance[0].date_constraint_applied is False
    assert untrusted.page_verification.status == "not_attempted"
    assert untrusted.page_verification.excerpt == ""
    assert untrusted.original_source is False

    summary = search_service.SearchStageSummary(
        primary_attempts=2,
        primary_outcome="ok",
        assist_attempts=1,
        assist_outcome="timeout",
        tavily_basic_credit_equivalent_attempts=2,
        stop_reason="qualified",
    )
    response = search_service.SearchResponse(
        ok=True,
        results=(legacy,),
        error_type="",
        cached=True,
        stage_summary=summary,
    )
    untrusted_response = compat.v1_response_to_v2(response)
    untrusted_response_item = untrusted_response.results[0]
    assert tuple(item.provider_key for item in untrusted_response_item.provenance) == ("unknown",)
    assert untrusted_response_item.provenance[0].provider_rank == 0
    assert untrusted_response_item.provenance[0].date_constraint_applied is False
    assert untrusted_response_item.page_verification.status == "not_attempted"
    assert untrusted_response_item.original_source is False

    restored = compat.v2_response_to_v1(compat.v1_response_to_v2(
        response,
        trust_bridge_metadata=True,
    ))

    assert restored.ok == response.ok
    assert restored.error_type == response.error_type
    assert restored.cached == response.cached
    assert restored.results == response.results
    restored_item = restored.results[0]
    for field in search_service.SearchEvidence.__dataclass_fields__:
        assert getattr(restored_item, field) == getattr(legacy, field)
    for field in search_service.SearchStageSummary.__dataclass_fields__:
        assert getattr(restored.stage_summary, field) == getattr(summary, field)


def test_request_adapters_and_provider_protocol_preserve_sync_boundary():
    legacy = search_service.SearchRequest("private query", 17, "news", 2.5)
    restored = compat.v2_request_to_v1(compat.v1_request_to_v2(legacy, variant_id="q1", purpose="date"))
    assert restored == legacy

    class Provider:
        name = "fixture"

        def search(self, request: contracts.SearchRequest) -> contracts.SearchResponse:
            return contracts.SearchResponse(ok=False, error_type="empty_results")

    provider = Provider()
    assert isinstance(provider, SearchProvider)
    assert provider.search(contracts.SearchRequest("query")).error_type == "empty_results"

    source_intent = compat.v1_plan_to_intent(
        search_service.SearchPlan(
            decision=search_service.SearchDecision("search", "external_fact", "Project 官方原文"),
            queries=("Project 官方原文",),
        ),
        source_requested=True,
        target_date=date(2026, 7, 12),
        timezone_name="Asia/Shanghai",
    )
    assert source_intent.source_requested is True
    assert source_intent.answer_slot == "source"
    assert source_intent.target_date == date(2026, 7, 12)


def test_v1_backed_facade_preserves_context_and_routes_subject_admin_and_formatting():
    calls = []
    legacy_response = search_service.SearchResponse(
        ok=True,
        results=(search_service.SearchEvidence("Title", "https://example.test", "Snippet"),),
        stage_summary=search_service.SearchStageSummary(primary_attempts=1, primary_outcome="ok", stop_reason="sufficient"),
    )

    async def legacy_search(group_id, text, route):
        calls.append((group_id, text, route))
        return {
            "decision": search_service.SearchDecision("search", "explicit_search", text),
            "response": legacy_response,
            "status": "ok",
            "assessment": search_service.EvidenceAssessment("sufficient", "adequate_evidence", 1, 1, 1),
            "followup_attempted": False,
            "context": "exact legacy context",
            "duration_ms": 12,
        }

    runtime = SearchRuntime(
        legacy_search=legacy_search,
        legacy_formatter=lambda _response, max_chars: f"formatted:{max_chars}",
        admin_status_builder=lambda: {"enabled": True, "marker": "facade"},
        subject_memory=search_service.SearchSubjectMemory(today_fn=lambda: date(2026, 7, 12)),
    )
    turn = contracts.SearchTurn(
        user_text="搜一下最新消息",
        route="direct",
        current_time=datetime(2026, 7, 12, 20, 0, tzinfo=timezone.utc),
        group_key=123,
        user_key=456,
    )

    import asyncio
    outcome = asyncio.run(runtime.search_direct(turn))

    assert calls == [(123, "搜一下最新消息", "direct")]
    assert outcome.rendered_context == "exact legacy context"
    assert outcome.response is not None and outcome.response.ok
    assert compat.outcome_to_v1_result(outcome)["response"].results == legacy_response.results
    assert runtime.format_evidence(legacy_response, max_chars=321) == "formatted:321"
    assert runtime.admin_status() == {"enabled": True, "marker": "facade"}
    assert runtime.remember_subject(123, 456, "搜一下2026 MSI决赛对阵") is True
    resolved, inherited = runtime.resolve_subject(123, 456, "今天的呢")
    assert inherited is True and resolved.endswith("2026-07-12")


def test_v1_backed_facade_preserves_policy_signals_after_character_200():
    import asyncio

    text = ("这是一段没有联网意图的背景。" * 20) + "最后请搜一下2026英雄联盟MSI决赛对阵"
    assert len(text) > 200
    expected = search_service.build_search_plan(text).decision
    assert expected.action == "search"
    received = []

    async def legacy_search(group_id, user_text, route):
        received.append((group_id, user_text, route))
        decision = search_service.build_search_plan(user_text).decision
        return {
            "decision": decision,
            "response": None,
            "status": "failed",
            "assessment": None,
            "followup_attempted": False,
            "context": "legacy failure context",
            "duration_ms": 1,
        }

    runtime = SearchRuntime(
        legacy_search=legacy_search,
        legacy_formatter=lambda _response, _max_chars: "",
        admin_status_builder=dict,
    )
    turn = contracts.SearchTurn(
        user_text=text,
        route="direct",
        current_time=datetime(2026, 7, 12, 20, 0, tzinfo=timezone.utc),
        group_key=123,
    )

    outcome = asyncio.run(runtime.search_direct(turn))

    assert received == [(123, text, "direct")]
    assert outcome.intent.action == expected.action
    assert outcome.intent.reason == expected.reason
    assert outcome.intent.subject == expected.query


def test_bridge_global_facade_is_monkeypatchable_for_direct_proactive_admin_and_formatting():
    import asyncio

    bridge = load_bridge_module()
    calls = []
    intent = contracts.SearchIntent("answer", "local_subjective", "", timezone_name="Asia/Shanghai")
    outcome = contracts.SearchOutcome(
        status="not_required",
        intent=intent,
        response=None,
        assessment=None,
        rendered_context="facade replacement context",
        duration_ms=3,
        execution_summary=contracts.SearchExecutionSummary(stop_reason="no_search"),
    )

    class FakeRuntime:
        async def search_direct(self, turn):
            calls.append(("direct", turn.route))
            return outcome

        async def search_proactive(self, turn):
            calls.append(("proactive", turn.route))
            return outcome

        def format_evidence(self, response, *, max_chars=2200):
            calls.append(("format", max_chars))
            return "replacement evidence"

        def admin_status(self):
            calls.append(("admin", "status"))
            return {"enabled": False, "marker": "replacement"}

        def resolve_subject(self, group_key, user_key, text):
            return str(text), False

        def remember_subject(self, group_key, user_key, text):
            return False

    bridge.WEB_SEARCH_RUNTIME = FakeRuntime()

    direct = asyncio.run(bridge.orchestrate_direct_search(1, "hello"))
    proactive = asyncio.run(bridge.orchestrate_search(1, "hello", route="proactive"))
    formatted = bridge.format_search_evidence(search_service.SearchResponse(ok=False), max_chars=123)
    admin = bridge.build_admin_state()["web_search"]

    assert direct["context"] == proactive["context"] == "facade replacement context"
    assert formatted == "replacement evidence"
    assert admin == {"enabled": False, "marker": "replacement"}
    assert calls == [
        ("direct", "direct"),
        ("proactive", "proactive"),
        ("format", 123),
        ("admin", "status"),
    ]


def test_bridge_legacy_subject_memory_alias_remains_late_bound_until_phase_7():
    bridge = load_bridge_module()
    replacement = search_service.SearchSubjectMemory(
        today_fn=lambda: date(2026, 7, 12),
    )
    bridge._search_subject_memory = replacement

    assert bridge.WEB_SEARCH_RUNTIME.subject_memory is replacement
    assert bridge.WEB_SEARCH_RUNTIME.remember_subject(
        123, 456, "搜一下2026英雄联盟MSI决赛对阵",
    ) is True
    resolved, inherited = bridge.WEB_SEARCH_RUNTIME.resolve_subject(123, 456, "今天的呢")
    assert inherited is True
    assert resolved.endswith("2026-07-12")


def test_v1_direct_evidence_rendering_observes_root_facade_formatter(monkeypatch):
    import asyncio

    bridge = load_bridge_module()
    bridge.WEB_SEARCH_RUNTIME._config = dataclasses.replace(
        bridge.WEB_SEARCH_RUNTIME._config,
        orchestrator="v1",
        orchestrator_config_status="selected_v1",
    )
    bridge.WEB_SEARCH_ENABLED = True

    class ProviderService:
        def search(self, request):
            return search_service.SearchResponse(
                ok=True,
                results=(search_service.SearchEvidence(
                    "Result", "https://example.test/result", "Current result",
                ),),
            )

    bridge.WEB_SEARCH_SERVICE = ProviderService()
    monkeypatch.setattr(bridge, "log", lambda _event: None)
    monkeypatch.setattr(bridge, "emit_perf_stat", lambda *_args, **_kwargs: None)
    original = bridge.WEB_SEARCH_RUNTIME
    calls = []

    class ProxyRuntime:
        async def search_direct(self, turn):
            return await original.search_direct(turn)

        async def search_proactive(self, turn):
            return await original.search_proactive(turn)

        def format_evidence(self, response, *, max_chars=2200):
            calls.append((len(response.results), max_chars))
            return "replacement evidence context"

        def admin_status(self):
            return original.admin_status()

        def resolve_subject(self, group_key, user_key, text):
            return original.resolve_subject(group_key, user_key, text)

        def remember_subject(self, group_key, user_key, text):
            return original.remember_subject(group_key, user_key, text)

    bridge.WEB_SEARCH_RUNTIME = ProxyRuntime()

    result = asyncio.run(bridge.orchestrate_direct_search(123, "查一下最新新闻"))

    assert result["status"] == "ok"
    assert "replacement evidence context" in result["context"]
    assert calls == [(1, 2200)]

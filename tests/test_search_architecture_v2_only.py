from __future__ import annotations

import asyncio
from datetime import date, datetime
import importlib.util
from pathlib import Path

import httpx

from qq_hermes_bridge import search_config
from qq_hermes_bridge.search import assessment, contracts, planner, policy, ranking
from qq_hermes_bridge.search.providers import anysearch, searxng, tavily
from qq_hermes_bridge.search.runtime import SearchRuntime
from qq_hermes_bridge.search.stack import SearchV2Stack


TODAY = date(2026, 7, 13)
BRIDGE_PATH = Path(__file__).parents[1] / "bridge.py"


def _config() -> search_config.SearchConfig:
    return search_config.SearchConfig(
        enabled=True,
        primary=search_config.SearchProviderConfig("tavily", search_config.DEFAULT_TAVILY_ENDPOINT, "TEST_TAVILY"),
        assist=search_config.SearchProviderConfig("anysearch", search_config.DEFAULT_ANYSEARCH_ENDPOINT, "TEST_ANYSEARCH"),
        fallback=search_config.SearchProviderConfig("searxng", "http://127.0.0.1:8080/search"),
        timeout_seconds=8.0,
        max_results=5,
    )


def test_current_search_architecture_has_no_legacy_modules_or_selector_storage():
    root = Path(__file__).parents[1] / "qq_hermes_bridge"
    assert not (root / "search_service.py").exists()
    assert not (root / "search_provider.py").exists()
    assert not (root / "search" / "compat.py").exists()
    fields = search_config.SearchConfig.__dataclass_fields__
    assert set(("primary", "assist", "fallback")) <= set(fields)
    for obsolete in ("secondary", "orchestrator", "orchestrator_config_status", "v2_canary_enabled", "v2_canary_group_ids", "cache_ttl_seconds"):
        assert obsolete not in fields


def test_canonical_policy_plan_rank_and_assessment_form_one_typed_flow():
    intent = policy.classify_search_intent(
        "搜一下今天英雄联盟 MSI 决赛谁打谁", operational_date=TODAY,
    )
    plan = planner.build_retrieval_plan(intent, plan_id_factory=lambda: "typed-flow")
    rows = (
        contracts.Evidence(
            "MSI 决赛对阵", "https://official.example/final",
            "2026-07-13 MSI 决赛由 BLG 对阵 HLE。", published_at="2026-07-13",
            original_source=True,
            page_verification=contracts.PageVerification(
                "verified", "2026-07-13 MSI 决赛由 BLG 对阵 HLE。", "2026-07-13",
            ),
        ),
    )
    ranked = ranking.rank_evidence(rows, plan, today=TODAY, trust_bridge_metadata=True)
    result = assessment.assess_evidence(ranked, plan, today=TODAY, trust_bridge_metadata=True)
    assert intent.action == "search"
    assert plan.intent.target_date == TODAY
    assert ranked[0].title == "MSI 决赛对阵"
    assert result.status in {"sufficient", "qualified"}


def test_provider_request_compilers_are_bounded_and_role_specific():
    request = contracts.SearchRequest(
        "  Project   Atlas 最新发布  ", max_results=50, category="news",
        timeout_seconds=99.0, query_purpose="primary",
    )
    tavily_request = tavily.build_request(request)
    anysearch_request = anysearch.build_request(request)
    searxng_request = searxng.build_request(request)
    assert tavily_request["query"].strip() == "Project   Atlas 最新发布"
    assert tavily_request["max_results"] == 20
    assert anysearch_request["method"] == "tools/call"
    assert anysearch_request["params"]["arguments"]["max_results"] == 50
    assert searxng_request["q"].strip() == "Project   Atlas 最新发布"


def test_provider_normalizers_return_only_typed_evidence():
    tavily_response = tavily.normalize_response({
        "results": [{"title": "A", "url": "https://a.example/item", "content": "A useful result"}],
    }, max_results=5)
    searxng_response = searxng.normalize_response({
        "results": [{"title": "B", "url": "https://b.example/item", "content": "B useful result"}],
    }, max_results=5)
    anysearch_response = anysearch.normalize_response({
        "result": {"content": [{"type": "text", "text": '[{"title":"C","url":"https://c.example/item","snippet":"C useful result"}]'}]},
    }, max_results=5)
    for response in (tavily_response, searxng_response, anysearch_response):
        assert type(response) is contracts.SearchResponse
        assert all(type(item) is contracts.Evidence for item in response.results)


def test_runtime_fails_closed_when_the_only_stack_is_unavailable():
    runtime = SearchRuntime(config=_config(), v2_stack=SearchV2Stack(False))
    turn = contracts.SearchTurn(
        "搜一下今天的比赛", "direct", datetime(2026, 7, 13, 12, 0),
        group_key=1, user_key=2,
    )
    outcome = asyncio.run(runtime.search_direct(turn))
    assert outcome.status == "failed"
    assert outcome.response is None
    assert "provider" not in outcome.rendered_context.casefold()


def test_provider_transports_do_not_dispatch_during_construction(monkeypatch):
    monkeypatch.setenv("TEST_TAVILY", "configured")
    monkeypatch.setenv("TEST_ANYSEARCH", "configured")
    calls = []
    transport = httpx.MockTransport(lambda request: calls.append(request) or httpx.Response(500))
    tavily.TavilyProvider(_config(), route=_config().primary, transport=transport)
    anysearch.AnySearchProvider(_config(), route=_config().assist, transport=transport)
    searxng.SearxngProvider(_config(), route=_config().fallback, transport=transport)
    assert calls == []


def test_bridge_exec_namespace_preserves_base_dir_and_runtime_replacement():
    source = BRIDGE_PATH.read_text(encoding="utf-8")
    assert "exec(compile(" in source
    assert "globals()" in source
    spec = importlib.util.spec_from_file_location("bridge_v2_only_test", BRIDGE_PATH)
    bridge = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(bridge)
    calls = []

    class Replacement:
        async def search_direct(self, turn):
            calls.append(turn)
            intent = contracts.SearchIntent("answer", "not_required", "")
            return contracts.SearchOutcome(
                "not_required", intent, None, None, "replacement-context",
                execution_summary=contracts.SearchExecutionSummary(stop_reason="no_search"),
            )

    bridge.WEB_SEARCH_RUNTIME = Replacement()
    result = asyncio.run(bridge.orchestrate_direct_search(1, "普通问题"))

    assert bridge.BASE_DIR == BRIDGE_PATH.parent
    assert result["context"] == "replacement-context"
    assert len(calls) == 1

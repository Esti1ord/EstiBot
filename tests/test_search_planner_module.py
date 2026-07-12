from __future__ import annotations

import ast
import hashlib
import json
import math
import random
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from qq_hermes_bridge.search import planner, policy
from qq_hermes_bridge.search.contracts import QueryVariant, RetrievalPlan, SearchIntent
from qq_hermes_bridge.search.runtime import SearchRuntime


TODAY = date(2026, 7, 12)




def test_canonical_event_plan_has_explicit_purposes_and_no_fabricated_date():
    intent = policy.classify_search_intent(
        "搜一下2026英雄联盟MSI决赛对阵",
        operational_date=TODAY,
    )

    plan = planner.build_retrieval_plan(intent, plan_id_factory=lambda: "opaque-id")

    assert intent.target_date is None
    assert tuple(item.purpose for item in plan.variants) == (
        "primary", "official", "corroboration",
    )
    assert tuple(item.language for item in plan.variants) == ("zh", "zh", "en")
    assert all(item.target_date is None for item in plan.variants)
    assert all(TODAY.isoformat() not in item.text for item in plan.variants)
    assert all("July 12 2026" not in item.text for item in plan.variants)
    assert "opaque-id" not in repr(plan)




def test_exact_date_and_range_metadata_come_only_from_search_intent():
    exact = policy.classify_search_intent(
        "搜一下明天 MSI final 对阵",
        operational_date=TODAY,
    )
    exact_plan = planner.build_retrieval_plan(exact, plan_id_factory=lambda: "exact")
    assert exact.target_date == date(2026, 7, 13)
    assert tuple(item.purpose for item in exact_plan.variants) == (
        "primary", "date", "official", "corroboration",
    )
    assert exact_plan.variants[1].target_date == date(2026, 7, 13)
    assert "July 13 2026" in exact_plan.variants[3].text

    ranged = policy.classify_search_intent(
        "搜一下2026-07-10到2026-07-12 MSI赛程",
        operational_date=TODAY,
    )
    range_plan = planner.build_retrieval_plan(ranged, plan_id_factory=lambda: "range")
    assert ranged.target_date is None
    assert ranged.date_range == (date(2026, 7, 10), date(2026, 7, 12))
    assert range_plan.intent.date_range == ranged.date_range
    assert all(item.target_date is None for item in range_plan.variants)
    assert "July 10 2026" not in "\n".join(item.text for item in range_plan.variants)


def test_query_purposes_cover_official_disambiguation_metric_and_english_recall():
    cases = (
        ("这个官宣是真的吗", ("primary", "official")),
        ("帮我查一下 Arc 是哪家公司", ("primary", "corroboration")),
        (
            "搜一下 OpenAI 去年营收和增长率",
            ("primary", "official", "corroboration", "corroboration"),
        ),
    )
    for text, purposes in cases:
        intent = policy.classify_search_intent(text, operational_date=TODAY)
        plan = planner.build_retrieval_plan(intent, plan_id_factory=lambda: "id")
        assert tuple(item.purpose for item in plan.variants) == purposes
    assert planner.build_retrieval_plan(
        policy.classify_search_intent(cases[-1][0], operational_date=TODAY),
        plan_id_factory=lambda: "id",
    ).variants[-1].language == "en"


@pytest.mark.parametrize(
    ("value", "expected_results", "expected_candidates", "expected_budget"),
    [
        ((float("nan"), float("nan"), float("nan")), 5, 20, 8.0),
        ((float("inf"), float("inf"), float("inf")), 5, 20, 8.0),
        ((-999, -999, -999), 1, 10, 0.1),
        ((999, 999, 999), 10, 50, 60.0),
        (("invalid", "invalid", "invalid"), 5, 20, 8.0),
    ],
)
def test_invalid_and_oversized_budget_inputs_are_safely_bounded(
    value, expected_results, expected_candidates, expected_budget,
):
    max_results, candidates, total = value
    intent = policy.classify_search_intent("搜一下 OpenAI 最新消息", operational_date=TODAY)
    plan = planner.build_retrieval_plan(
        intent,
        options=planner.PlannerOptions(
            max_results=max_results,
            candidate_results=candidates,
            total_budget_seconds=total,
        ),
        plan_id_factory=lambda: "id",
    )

    assert plan.budget.max_prompt_evidence == expected_results
    assert plan.budget.max_candidates == expected_candidates
    assert plan.budget.total_seconds == expected_budget
    assert len(plan.variants) <= 4
    assert all(len(item.text) <= 200 for item in plan.variants)


def test_budget_profiles_are_bounded_and_intent_specific_without_execution_state():
    stable = SearchIntent("search", "external_fact", "公开事实")
    live = SearchIntent("search", "event_schedule", "MSI 决赛", volatility="live")
    metric = SearchIntent(
        "search", "high_risk_metric", "OpenAI revenue", volatility="current",
        risk="high_risk_metric", answer_slot="metric",
    )

    stable_budget = planner.build_retrieval_plan(stable, plan_id_factory=lambda: "s").budget
    live_budget = planner.build_retrieval_plan(live, plan_id_factory=lambda: "l").budget
    metric_budget = planner.build_retrieval_plan(metric, plan_id_factory=lambda: "m").budget

    assert stable_budget.tavily_basic_request_limit == 1
    assert live_budget.tavily_basic_request_limit == 2
    assert metric_budget.anysearch_call_limit == 2
    assert (stable_budget.page_fetch_limit, live_budget.page_fetch_limit, metric_budget.page_fetch_limit) == (1, 2, 3)


def test_variants_are_independently_sanitized_deduped_and_private_context_free():
    intent = policy.classify_search_intent(
        "[CQ:at,qq=3975680980] @群友 搜一下 OpenAI 最新消息 QQ: 123456789 群号 975805598",
        operational_date=TODAY,
    )
    plan = planner.build_retrieval_plan(intent, plan_id_factory=lambda: "private-plan-id")
    rendered = "\n".join(item.text for item in plan.variants)

    assert len({item.text.casefold() for item in plan.variants}) == len(plan.variants)
    for private in ("CQ:", "@群友", "3975680980", "123456789", "975805598", "private-plan-id"):
        assert private not in rendered
        assert private not in repr(plan)


def test_preferred_domains_are_validated_normalized_deduped_and_bounded():
    variant = QueryVariant(
        "q1",
        "public query",
        "official",
        preferred_domains=(
            "Example.COM", "example.com.", "https://unsafe.example/path", "bad/domain",
            "例子.测试", "localhost", "127.0.0.1", "127.1", "user@example.com",
            "private.local", "service.internal", "*.wild.example.com", *(
                f"site-{index}.org" for index in range(20)
            ),
        ),
    )

    assert variant.preferred_domains[:2] == ("example.com", "xn--fsqu00a.xn--0zwm56d")
    assert len(variant.preferred_domains) == 8
    assert "localhost" not in variant.preferred_domains
    assert "127.0.0.1" not in variant.preferred_domains
    assert "127.1" not in variant.preferred_domains
    assert "private.local" not in variant.preferred_domains
    assert "service.internal" not in variant.preferred_domains


def test_invalid_contract_containers_and_nonfinite_integer_bounds_fail_safe():
    intent = SearchIntent("search", "explicit_search", "public query")
    variant = QueryVariant(
        "q1", "public query", "primary", preferred_domains=None,  # type: ignore[arg-type]
    )
    plan = RetrievalPlan(
        "bad id with spaces",
        intent,
        None,  # type: ignore[arg-type]
        budget=object(),  # type: ignore[arg-type]
        max_followups=float("inf"),
    )

    assert variant.preferred_domains == ()
    assert plan.plan_id == ""
    assert plan.variants == ()
    assert plan.budget.max_candidates == 50
    assert plan.max_followups == 1


def test_retrieval_plan_contract_rejects_nonvariants_and_duplicate_query_text():
    intent = SearchIntent("search", "explicit_search", "query")
    first = QueryVariant("q1", "query", "primary")
    duplicate = QueryVariant("q2", "QUERY", "official")
    second = QueryVariant("q3", "query official", "official")
    plan = RetrievalPlan("id", intent, (first, duplicate, object(), second) * 3)

    assert plan.variants == (first, second)








def test_canonical_date_semantics_reject_legacy_version_and_metric_hyphen_quirks():
    version_event = policy.classify_search_intent(
        "搜一下 决赛 发布会 现在 v1-20",
        operational_date=TODAY,
    )
    version_plan = planner.build_retrieval_plan(version_event, plan_id_factory=lambda: "version")
    assert version_event.target_date is None
    assert "exact_date_literal" not in version_event.planning_facets
    assert tuple(item.purpose for item in version_plan.variants) == (
        "primary", "official", "corroboration",
    )
    assert "January 20" not in "\n".join(item.text for item in version_plan.variants)

    metric = policy.classify_search_intent(
        "搜一下 OpenAI 增长率 7-12%",
        operational_date=TODAY,
    )
    metric_plan = planner.build_retrieval_plan(metric, plan_id_factory=lambda: "metric")
    assert metric.target_date is None
    assert "exact_date_literal" not in metric.planning_facets
    assert all(item.target_date is None for item in metric_plan.variants)






def test_planner_module_has_only_pure_allowed_imports_and_no_forbidden_state_access():
    path = Path(planner.__file__)
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports = {
        node.module or ""
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
    }
    imports.update(
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    )

    assert all(
        not any(forbidden in module for forbidden in (
            "runtime", "search_service", "search_provider", "providers", "cache",
            "ranking", "assessment", "prompt",
        ))
        for module in imports
    )
    for forbidden_name in (
        "recent_chat", "profile", "ocr", "event_dict", "provider_result",
    ):
        assert forbidden_name not in source.casefold()

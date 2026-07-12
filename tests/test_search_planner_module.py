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

from qq_hermes_bridge import search_service
from qq_hermes_bridge.search import compat, planner, policy
from qq_hermes_bridge.search.contracts import QueryVariant, RetrievalPlan, SearchIntent
from qq_hermes_bridge.search.runtime import SearchRuntime


TODAY = date(2026, 7, 12)


@pytest.mark.parametrize(
    ("text", "queries", "category"),
    [
        (
            "帮我搜一下 OpenAI 最新消息",
            (
                "OpenAI 最新消息",
                "OpenAI 最新消息 2026-07-12 最新",
                "OpenAI official latest news 2026",
            ),
            "general",
        ),
        (
            "明天上海天气怎么样",
            ("明天上海天气怎么样", "明天上海天气怎么样 2026-07-13 最新"),
            "general",
        ),
        (
            "这个官宣是真的吗",
            ("这个官宣是真的吗", "这个官宣是真的吗 官方 原始来源"),
            "news",
        ),
        (
            "帮我查一下 Arc 是哪家公司",
            ("Arc 是哪家公司", "Arc 是哪家公司 全称 官方"),
            "general",
        ),
        (
            "这家公司去年营收和增长率多少",
            (
                "这家公司去年营收和增长率多少",
                "这家公司去年营收和增长率多少 官方 原始来源",
                "这家公司去年营收和增长率多少 官方数据 统计口径",
            ),
            "general",
        ),
        (
            "搜一下2026英雄联盟MSI决赛对阵",
            (
                "2026英雄联盟MSI决赛对阵",
                "2026英雄联盟MSI决赛对阵 2026-07-12 最新",
                "2026英雄联盟MSI决赛对阵 官方 赛程 对阵",
                "MSI final matchup schedule official July 12 2026",
            ),
            "general",
        ),
        (
            "搜一下2026-07-13英雄联盟MSI决赛对阵",
            (
                "2026-07-13英雄联盟MSI决赛对阵",
                "2026-07-13英雄联盟MSI决赛对阵 最新",
                "2026-07-13英雄联盟MSI决赛对阵 官方 赛程 对阵",
                "MSI final matchup schedule official July 13 2026",
            ),
            "general",
        ),
        (
            "搜一下 对阵 MSI 普通话题 下周",
            (
                "对阵 MSI 普通话题 下周",
                "对阵 MSI 普通话题 下周 官方 赛程 对阵",
                "MSI final matchup schedule official 2026",
            ),
            "general",
        ),
        (
            "搜一下 决赛 发布会 现在 v1-20",
            (
                "决赛 发布会 现在 v1-20",
                "决赛 发布会 现在 v1-20 最新",
                "决赛 发布会 现在 v1-20 官方 赛程 对阵",
                "v1-20 final matchup schedule official January 20 2026",
            ),
            "news",
        ),
        (
            "帮我搜一下 tomorrowland 增长率 营收 todayish 普通话题",
            (
                "tomorrowland 增长率 营收 todayish 普通话题",
                "tomorrowland 增长率 营收 todayish 普通话题 官方 原始来源",
                "tomorrowland 增长率 营收 todayish 普通话题 2026-07-13 最新",
                "tomorrowland 增长率 营收 todayish 普通话题 官方数据 统计口径",
            ),
            "general",
        ),
        ("你觉得这个梗好笑吗", (), "general"),
    ],
)
def test_v1_wrapper_keeps_exact_query_order_count_and_category(text, queries, category):
    plan = search_service.build_search_plan(
        text,
        max_results=7,
        candidate_results=31,
        total_budget_seconds=4.5,
        today=TODAY,
    )

    assert plan.queries == queries
    assert plan.category == category
    assert plan.max_results == 7
    assert plan.candidate_results == 31
    assert plan.total_budget_seconds == 4.5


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


def test_named_phase7_option_alone_retains_date_less_event_today_behavior():
    intent = policy.classify_search_intent(
        "搜一下2026英雄联盟MSI决赛对阵",
        operational_date=TODAY,
    )
    plan = planner.build_retrieval_plan(
        intent,
        options=planner.PlannerOptions(
            date_less_event_today_compatibility=True,
            compatibility_date=TODAY,
        ),
        plan_id_factory=lambda: "test-plan",
    )

    assert tuple(item.purpose for item in plan.variants) == (
        "primary", "date", "official", "corroboration",
    )
    assert plan.variants[1].target_date == TODAY
    assert plan.variants[3].target_date == TODAY
    assert TODAY.isoformat() in plan.variants[1].text
    assert "July 12 2026" in plan.variants[3].text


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


def test_v1_v2_plan_adapters_preserve_canonical_legacy_fields_and_purposes():
    legacy = search_service.build_search_plan(
        "搜一下2026英雄联盟MSI决赛对阵",
        max_results=6,
        candidate_results=33,
        total_budget_seconds=5.25,
        today=TODAY,
    )
    typed = compat.v1_plan_to_v2(
        legacy,
        plan_id="opaque",
        operational_date=TODAY,
        raw_text="搜一下2026英雄联盟MSI决赛对阵",
    )

    assert compat.v2_plan_to_v1(typed) == legacy
    assert tuple(item.purpose for item in typed.variants) == (
        "primary", "primary", "official", "primary",
    )


def test_arbitrary_valid_legacy_plan_roundtrip_preserves_fields_without_positional_guessing():
    legacy = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "explicit_search", "custom subject"),
        queries=("custom beta", "custom alpha official", "custom gamma"),
        max_results=9,
        candidate_results=47,
        category="news",
        total_budget_seconds=12.75,
    )

    typed = compat.v1_plan_to_v2(
        legacy,
        plan_id="opaque_custom_plan",
        operational_date=TODAY,
        raw_text="custom subject",
    )

    assert compat.v2_plan_to_v1(typed) == legacy
    assert tuple(item.text for item in typed.variants) == legacy.queries
    assert tuple(item.purpose for item in typed.variants) == ("primary",) * 3


def test_seeded_randomized_wrapper_matches_frozen_pre_extraction_plan_digest():
    rng = random.Random(20260712)
    prefixes = ("搜一下 ", "查一下 ", "", "帮我搜一下 ", "联网查一下 ")
    parts = (
        "OpenAI", "MSI", "Arc", "上海", "天气", "最新", "现在", "今天", "明天",
        "后天", "下周", "去年", "官网", "官方", "官宣", "出处", "哪家公司",
        "哪个版本", "营收", "增长率", "比分", "赛程", "对阵", "决赛", "发布会",
        "news", "today", "tomorrow", "tomorrowland", "todayish", "v1-20", "7-12",
        "2026-07-13", "20260713", "7月13日", "普通话题",
    )
    values = (-999, 0, 1, 5, 10, 20, 50, 999, "invalid", None)
    rows: list[list[object]] = []

    for _ in range(5000):
        text = f"{rng.choice(prefixes)}{' '.join(rng.sample(parts, rng.randint(1, 7)))}"
        max_results = rng.choice(values)
        candidates = rng.choice(values)
        total = rng.choice(values)
        legacy = search_service.build_search_plan(
            text,
            max_results=max_results,
            candidate_results=candidates,
            total_budget_seconds=total,
            today=TODAY,
        )
        rows.append([
            legacy.decision.action,
            legacy.decision.reason,
            legacy.decision.query,
            list(legacy.queries),
            legacy.max_results,
            legacy.candidate_results,
            legacy.category,
            legacy.total_budget_seconds,
        ])
        assert len(legacy.queries) <= 4
        assert len(set(item.casefold() for item in legacy.queries)) == len(legacy.queries)
        assert all(len(item) <= 200 for item in legacy.queries)
        assert math.isfinite(legacy.total_budget_seconds)

    digest = hashlib.sha256(
        json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()
    assert digest == "e7cf3923a49c8c655c3107c5d51dbf4af2f79990d9ac0bf08cc04f0b93ff8fc7"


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


def test_facade_build_plan_uses_canonical_planner_without_legacy_execution(monkeypatch):
    async def forbidden_legacy(*_args):
        raise AssertionError("legacy execution must not run while building a plan")

    runtime = SearchRuntime(
        legacy_search=forbidden_legacy,
        legacy_formatter=lambda _response, _max_chars: "",
        admin_status_builder=dict,
    )
    monkeypatch.setattr(SearchRuntime, "new_plan_id", staticmethod(lambda: "facade_plan"))
    intent = policy.classify_search_intent("搜一下 OpenAI 最新消息", operational_date=TODAY)

    plan = runtime.build_plan(intent)

    assert plan.intent == intent
    assert plan.plan_id == "facade_plan"
    assert plan.variants[0].text == "OpenAI 最新消息"
    assert "facade_plan" not in repr(plan)


@pytest.mark.parametrize(
    "statement",
    (
        "from qq_hermes_bridge import search_service; from qq_hermes_bridge.search import planner",
        "from qq_hermes_bridge.search import planner; from qq_hermes_bridge import search_service",
    ),
)
def test_planner_and_legacy_import_orders_are_independent(statement):
    completed = subprocess.run(
        [sys.executable, "-c", statement],
        cwd=Path(__file__).parents[1],
        text=True,
        capture_output=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr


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

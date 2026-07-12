import ast
from dataclasses import FrozenInstanceError
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from qq_hermes_bridge import search_service
from qq_hermes_bridge.search import compat, contracts, policy
from qq_hermes_bridge.search.runtime import SearchRuntime


@pytest.mark.parametrize(
    ("text", "action", "reason", "subject"),
    [
        ("帮我搜一下 OpenAI 最新消息", "search", "explicit_search", "OpenAI 最新消息"),
        ("这个软件现在最新版本是什么", "search", "current", "这个软件现在最新版本是什么"),
        ("明天上海天气怎么样", "search", "volatile", "明天上海天气怎么样"),
        ("这家公司去年营收和增长率多少", "search", "high_risk_metric", "这家公司去年营收和增长率多少"),
        ("这个官宣是真的吗", "search", "external_fact", "这个官宣是真的吗"),
        ("2026 英雄联盟 MSI 决赛谁打谁", "search", "event_schedule", "2026 英雄联盟 MSI 决赛谁打谁"),
        ("总结一下刚才群里的讨论", "answer", "local_or_transform", ""),
        ("你觉得这个梗好笑吗", "answer", "subjective", ""),
        ("解释概念：什么是递归", "answer", "stable_knowledge", ""),
        ("随便聊一句", "answer", "no_search_signal", ""),
        ("", "clarify", "empty_input", ""),
        ({"message": "帮我搜最新消息"}, "clarify", "invalid_input", ""),
    ],
)
def test_canonical_and_phase7_decision_entry_points_have_exact_v1_parity(
    text, action, reason, subject,
):
    intent = policy.classify_search_intent(text)
    legacy = search_service.decide_search(text)

    assert (intent.action, intent.reason, intent.subject) == (action, reason, subject)
    assert legacy == search_service.SearchDecision(action, reason, subject)


@pytest.mark.parametrize(
    ("text", "expected_reason"),
    [
        ("帮我搜一下刚才群里谁说了这句话", "local_or_transform"),
        ("帮我搜一下这家公司最新营收", "high_risk_metric"),
        ("帮我搜一下2026 MSI决赛对阵", "event_schedule"),
        ("你觉得现在股价怎么样", "subjective"),
        ("最新营收是多少", "high_risk_metric"),
        ("今天决赛谁打谁", "event_schedule"),
        ("今天的消息", "current"),
        ("上海天气", "volatile"),
        ("这个说法是真的吗", "external_fact"),
        ("解释概念：定义是什么", "stable_knowledge"),
    ],
)
def test_search_decision_precedence_is_explicit_and_adversarial(text, expected_reason):
    assert policy.classify_search_intent(text).reason == expected_reason


def test_policy_module_is_pure_and_intents_are_frozen_and_repr_safe():
    source = Path(policy.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    imported.update(
        node.module or ""
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
    )
    assert not any(
        name.startswith((
            "qq_hermes_bridge.runtime",
            "qq_hermes_bridge.search_service",
            "qq_hermes_bridge.search_provider",
            "qq_hermes_bridge.search.ranking",
            "qq_hermes_bridge.search.assessment",
        ))
        for name in imported
    )

    intent = policy.classify_search_intent("搜一下2026 MSI决赛对阵")
    assert isinstance(intent, contracts.SearchIntent)
    assert "MSI" not in repr(intent)
    with pytest.raises(FrozenInstanceError):
        intent.subject = "changed"


def test_privacy_sanitization_preserves_dates_and_email_and_removes_chat_identity():
    raw = (
        "[CQ:at,qq=3975680980] @群友A 查 foo@example.com 在 20260711 和 20260231 的发布会 "
        "QQ: 123456789 群号 975805598\x00"
    )
    canonical = policy.sanitize_search_query(raw)

    assert canonical == search_service.sanitize_search_query(raw)
    assert "foo@example.com" in canonical
    assert "20260711" in canonical
    assert "20260231" in canonical
    assert all(value not in canonical for value in (
        "CQ:", "@群友A", "3975680980", "123456789", "975805598", "\x00",
    ))


def test_private_prefix_is_removed_before_outbound_bound_and_late_signal_survives():
    private_prefix = ("[CQ:at,qq=3975680980] QQ: 123456789 群号 975805598 " * 12)
    raw = private_prefix + "搜一下2026英雄联盟MSI决赛对阵"

    intent = policy.classify_search_intent(raw)

    assert len(private_prefix) > 200
    assert intent.action == "search"
    assert intent.reason == "event_schedule"
    assert intent.subject == "2026英雄联盟MSI决赛对阵"
    assert len(intent.subject) <= 200
    assert all(value not in intent.subject for value in ("CQ:", "3975680980", "123456789", "975805598"))


def test_raw_turn_scan_is_bounded_independently_from_outbound_subject():
    raw = ("无" * policy.RAW_TURN_SCAN_CHARS) + "搜一下不能越界的消息"
    intent = policy.classify_search_intent(raw)

    assert intent.action == "answer"
    assert intent.reason == "no_search_signal"
    assert intent.subject == ""


@pytest.mark.parametrize(
    ("text", "volatility", "risk", "slot", "source_requested"),
    [
        ("2026 MSI决赛谁打谁", "live", "external_fact", "event_matchup", False),
        ("这家公司最新营收多少", "current", "high_risk_metric", "metric", False),
        ("搜一下Project官宣", "current", "external_fact", "announcement", False),
        ("这个软件现在最新版本是什么", "current", "external_fact", "version", False),
        ("这个官宣是真的吗", "stable", "external_fact", "announcement", False),
        ("搜一下Project最新消息，给我来源链接", "current", "external_fact", "source", True),
        ("解释一下递归定义", "stable", "ordinary", "general", False),
    ],
)
def test_typed_intent_semantics_are_canonical(
    text, volatility, risk, slot, source_requested,
):
    intent = policy.classify_search_intent(
        text,
        operational_date=date(2026, 7, 12),
        timezone_name="Asia/Shanghai",
    )

    assert intent.volatility == volatility
    assert intent.risk == risk
    assert intent.answer_slot == slot
    assert intent.source_requested is source_requested


def test_source_request_matching_preserves_income_source_false_positive_boundary():
    assert policy.explicit_source_requested("这个消息的信息来源是什么？") is True
    assert policy.explicit_source_requested("你这是从哪查到的？") is True
    assert policy.explicit_source_requested("这家公司的收入来源有哪些？") is False
    assert policy.explicit_source_requested("[CQ:reply,text=给我来源]普通问题") is False
    assert policy.explicit_source_requested({"message": "给我来源"}) is False


@pytest.mark.parametrize(
    ("text", "target", "date_range"),
    [
        ("查一下2026-07-12的赛程", date(2026, 7, 12), None),
        ("查一下20260712的赛程", date(2026, 7, 12), None),
        ("查一下7月12日的赛程", date(2026, 7, 12), None),
        ("查一下7-12 MSI决赛", date(2026, 7, 12), None),
        ("查一下07-12发生了什么", date(2026, 7, 12), None),
        ("查一下明天的赛程", date(2026, 7, 13), None),
        ("查一下昨天的赛果", date(2026, 7, 11), None),
        ("look up tomorrow's MSI final", date(2026, 7, 13), None),
        ("look up YESTERDAY's MSI result", date(2026, 7, 11), None),
        ("查一下2026年7月12日至2026年7月14日的赛程", None, (date(2026, 7, 12), date(2026, 7, 14))),
        ("查一下7-12到7-14的MSI赛程", None, (date(2026, 7, 12), date(2026, 7, 14))),
        ("查一下2026-02-30的赛程", None, None),
        ("查一下2026-02-30到2026-03-01的赛程", None, None),
        ("查一下下周的赛程", None, None),
        ("查一下去年的营收", None, None),
        ("查一下MSI决赛对阵", None, None),
        ("对比2025和2026的7月12日赛程", None, None),
    ],
)
def test_exact_dates_resolve_once_and_imprecise_dates_never_become_today(text, target, date_range):
    intent = policy.classify_search_intent(
        text,
        operational_date=date(2026, 7, 12),
        timezone_name="Asia/Shanghai",
    )

    assert intent.target_date == target
    assert intent.date_range == date_range


def test_missing_operational_date_never_falls_back_to_host_local_calendar():
    relative = policy.classify_search_intent("查一下今天的比赛", operational_date=None, timezone_name="UTC")
    month_day = policy.classify_search_intent("查一下7月12日的比赛", operational_date=None, timezone_name="UTC")
    invalid = policy.classify_search_intent("查一下今天的比赛", operational_date="2026-07-12")
    unresolved_datetime = policy.classify_search_intent(
        "查一下今天的比赛",
        operational_date=datetime(2026, 7, 12, 12, 0),
    )

    assert relative.target_date is None
    assert month_day.target_date is None
    assert invalid.target_date is None
    assert unresolved_datetime.target_date is None
    assert relative.timezone_name == "UTC"
    assert policy.classify_search_intent("查一下今天的比赛", timezone_name="not/a-zone").timezone_name == "Asia/Shanghai"


@pytest.mark.parametrize(
    "text",
    [
        "搜一下v1-20最新版本",
        "营收增长10-20%",
        "比分2-10谁赢了",
        "价格区间7-12元",
        "版本1-20更新内容",
    ],
)
def test_numeric_versions_scores_and_metric_ranges_are_not_calendar_dates(text):
    intent = policy.classify_search_intent(text, operational_date=date(2026, 7, 12))

    assert intent.target_date is None
    assert intent.date_range is None


def test_compat_adapter_consumes_canonical_intent_semantics_without_reason_inference():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "explicit_search", "Project 官宣"),
        queries=("Project 官宣",),
    )
    adapted = compat.v1_plan_to_intent(
        plan,
        operational_date=date(2026, 7, 12),
        timezone_name="Asia/Shanghai",
        raw_text="搜一下Project官宣，给我来源链接",
    )

    assert adapted == policy.intent_from_decision(
        "search",
        "explicit_search",
        "Project 官宣",
        raw_text="搜一下Project官宣，给我来源链接",
        operational_date=date(2026, 7, 12),
        timezone_name="Asia/Shanghai",
    )
    assert adapted.answer_slot == "source"


def test_subject_memory_alias_preserves_class_identity_and_all_memory_contracts():
    assert search_service.SearchSubjectMemory is policy.SearchSubjectMemory
    clock = [100.0]
    calendar_calls = []

    def today_fn():
        calendar_calls.append(True)
        return date(2026, 7, 12)

    memory = search_service.SearchSubjectMemory(
        ttl_seconds=60,
        max_entries=2,
        now_fn=lambda: clock[0],
        today_fn=today_fn,
    )
    private = "搜一下2026 MSI决赛对阵 [CQ:at,qq=3975680980] QQ: 123456789"

    assert memory.remember(1, 2, private) is True
    assert calendar_calls == []
    assert memory.resolve(1, 3, "今天的呢") == ("今天的呢", False)
    assert memory.resolve(9, 2, "今天的呢") == ("今天的呢", False)
    assert memory.resolve([], 2, "今天的呢") == ("今天的呢", False)
    assert memory.resolve(1, 2, "晚上呢") == ("2026 MSI决赛对阵 最新 晚上", True)
    assert calendar_calls == [True]
    assert memory.remember(1, 3, "2026 LPL决赛对阵") is True
    assert memory.remember(1, 4, "2026 LCK决赛对阵") is True
    assert memory.resolve(1, 2, "今天的呢") == ("今天的呢", False)
    assert memory.remember(1, 4, "哈哈") is False
    assert memory.resolve(1, 4, "今天的呢") == ("今天的呢", False)
    clock[0] = 161.0
    assert memory.resolve(1, 3, "今天的呢") == ("今天的呢", False)


def test_facade_uses_injected_timezone_calendar_at_utc_day_boundary():
    import asyncio

    async def legacy_search(_group_id, text, _route):
        return {
            "decision": search_service.decide_search(text),
            "response": None,
            "status": "failed",
            "assessment": None,
            "context": "",
            "duration_ms": 1,
        }

    runtime = SearchRuntime(
        legacy_search=legacy_search,
        legacy_formatter=lambda _response, _max_chars: "",
        admin_status_builder=dict,
    )
    turn = contracts.SearchTurn(
        user_text="查一下今天的MSI决赛对阵",
        route="direct",
        current_time=datetime(2026, 7, 12, 16, 30, tzinfo=timezone.utc),
        timezone_name="Asia/Shanghai",
        group_key=1,
    )

    outcome = asyncio.run(runtime.search_direct(turn))

    assert outcome.intent.target_date == date(2026, 7, 13)
    assert outcome.intent.timezone_name == "Asia/Shanghai"


def test_facade_projects_the_legacy_decision_without_duplicate_classification(monkeypatch):
    import asyncio

    decision = search_service.SearchDecision("search", "event_schedule", "2026 MSI决赛对阵")

    async def legacy_search(_group_id, _text, _route):
        return {
            "decision": decision,
            "response": None,
            "status": "failed",
            "assessment": None,
            "context": "",
            "duration_ms": 1,
        }

    monkeypatch.setattr(
        policy,
        "classify_search_intent",
        lambda *_args, **_kwargs: pytest.fail("facade must not classify an already-decided turn"),
    )
    runtime = SearchRuntime(
        legacy_search=legacy_search,
        legacy_formatter=lambda _response, _max_chars: "",
        admin_status_builder=dict,
    )
    turn = contracts.SearchTurn(
        user_text="查一下今天的2026 MSI决赛对阵",
        route="direct",
        current_time=datetime(2026, 7, 12, 12, 0, tzinfo=timezone.utc),
        timezone_name="Asia/Shanghai",
        group_key=1,
    )

    outcome = asyncio.run(runtime.search_direct(turn))

    assert outcome.intent.subject == decision.query
    assert outcome.intent.target_date == date(2026, 7, 12)

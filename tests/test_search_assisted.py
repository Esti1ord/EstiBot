import asyncio
from dataclasses import replace
from datetime import datetime
import json
from zoneinfo import ZoneInfo

import pytest

from qq_hermes_bridge.search import assisted, policy
from qq_hermes_bridge.search.contracts import EvidenceAssessment, SearchOutcome, SearchTurn
from qq_hermes_bridge.search.runtime import SearchRuntime
from test_search_runtime_v2_integration import _config, _FakeOrchestrator, _FakeStack


def turn(text="青丘计划是啥"):
    return SearchTurn(text, "direct", datetime(2026, 9, 20, tzinfo=ZoneInfo("Asia/Shanghai")))


def outcome(text="invented evidence", status="qualified"):
    return SearchOutcome(
        "ok", policy.classify_search_intent("搜一下 invented"), None,
        EvidenceAssessment(status, "adequate_evidence"), text,
    )


def run(text, actions, results):
    prompts, calls = [], []
    async def decide(prompt, timeout):
        prompts.append(prompt)
        assert 0 < timeout <= 4
        value = actions.pop(0)
        if isinstance(value, Exception):
            raise value
        return value
    async def search(source, query, timeout):
        calls.append((source, query, timeout))
        return results.pop(0)
    result = asyncio.run(assisted.search_assisted(turn(text), decide=decide, search=search))
    return result, prompts, calls


def test_semantic_search_catches_no_keyword_question_and_rewrites_query():
    text = "青丘计划是啥"
    assert policy.classify_search_intent(text).action == "answer"
    result, prompts, calls = run(text, [json.dumps({"action":"web_search", "query":"青丘计划 项目 介绍"})], [outcome(status="sufficient")])
    assert result.status == "ok"
    assert calls[0][1] == "青丘计划 项目 介绍"
    assert len(prompts) == 1


def test_casual_chat_needs_no_provider():
    result, _, calls = run("好耶", ['{"action":"answer"}'], [])
    assert result.status == "not_required"
    assert calls == []


@pytest.mark.parametrize("action", ['not-json', '{"action":"answer"}', '{"action":"web_search","query":""}', RuntimeError("private")])
def test_explicit_search_survives_planner_failure_or_opt_out(action):
    result, _, calls = run("帮我查 Python 发布说明", [action], [outcome()])
    assert result.status == "ok"
    assert len(calls) == 1 and calls[0][1] is None


def test_one_rewrite_and_failed_retry_keeps_previous_evidence():
    first = outcome()
    failed = replace(first, status="failed", assessment=None, rendered_context="failed")
    actions = ['{"action":"web_search","query":"青丘项目"}', '{"action":"web_search","query":"青丘计划 官方介绍"}']
    result, prompts, calls = run("青丘计划是啥", actions, [first, failed])
    assert len(calls) == 2 and len(prompts) == 2
    assert "invented evidence" in prompts[1]
    assert result.rendered_context == first.rendered_context
    assert result.followup_attempted


def test_repeated_query_is_not_executed_twice():
    action = '{"action":"web_search","query":"invented"}'
    _, _, calls = run("青丘计划是啥", [action, action], [outcome()])
    assert len(calls) == 1


def test_memory_question_does_not_send_history_to_planner_or_search():
    result, prompts, calls = run("谁推荐过那个键盘", [], [])
    assert result.status == "not_required"
    assert prompts == calls == []


def test_query_and_planner_input_strip_private_ids():
    _, prompts, calls = run("[CQ:at,qq=123456789] 群号:987654321 青丘计划是啥", ['{"action":"web_search","query":"[CQ:at,qq=123456789] 群号:987654321 青丘计划"}'], [outcome(status="sufficient")])
    assert "123456789" not in prompts[0] and "987654321" not in prompts[0]
    assert calls[0][1] == "青丘计划"


def test_runtime_planned_query_preserves_original_date_and_risk():
    engine = _FakeOrchestrator()
    runtime = SearchRuntime(config=_config(), v2_stack=_FakeStack(engine))
    source = turn("查一下明天 MSI 赛程")
    asyncio.run(runtime.search_planned(source, "MSI schedule September 21 2026", 2.0))
    plan = engine.calls[0][0]
    assert plan.intent.subject == "MSI schedule September 21 2026"
    original = policy.classify_search_intent(source.user_text, operational_date=source.current_time.date())
    assert plan.intent.target_date == original.target_date
    assert plan.intent.risk == original.risk
    assert plan.budget.total_seconds == 2.0


def test_runtime_forces_public_query_for_unknown_term():
    engine = _FakeOrchestrator()
    runtime = SearchRuntime(config=_config(), v2_stack=_FakeStack(engine))
    asyncio.run(runtime.search_planned(turn(), "青丘计划 项目介绍", 2.0))
    assert engine.calls[0][0].intent.action == "search"


def test_cancelled_planner_does_not_fall_back_or_swallow_cancellation():
    async def decide(*args):
        raise asyncio.CancelledError
    async def search(*args):
        pytest.fail("cancelled turn must not search")
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(assisted.search_assisted(turn(), decide=decide, search=search))


def test_runtime_direct_integration_and_proactive_unchanged(monkeypatch):
    import bridge
    seen = []
    monkeypatch.setattr(bridge, "WEB_SEARCH_MODEL_PLANNER_ENABLED", True)
    monkeypatch.setattr(bridge, "WEB_SEARCH_CONFIG", _config())
    monkeypatch.setattr(bridge, "direct_text_http_config_for_group", lambda gid: {"model":"invented"})
    def model(prompt, **kwargs):
        assert kwargs["purpose"] == "search_planning"
        assert kwargs["timeout_s"] <= 5
        return {"ok":True, "text":'{"action":"answer"}' if seen else '{"action":"web_search","query":"青丘计划"}'}
    monkeypatch.setattr(bridge, "run_text_http_result", model)
    class Runtime:
        async def search_tool(self, source, query, timeout):
            seen.append("planned")
            return replace(outcome(status="sufficient"), response=bridge.search_v2_contracts.SearchResponse(True, (bridge.search_v2_contracts.Evidence("invented", "https://example.com/a", "invented"),)))
        async def read_url_tool(self, source, url, timeout):
            pytest.fail("no URL requested")
        async def search_proactive(self, source):
            seen.append("proactive")
            return outcome()
    monkeypatch.setattr(bridge, "WEB_SEARCH_RUNTIME", Runtime())
    assert asyncio.run(bridge.orchestrate_direct_search(101, "青丘计划是啥"))["status"] == "ok"
    asyncio.run(bridge.orchestrate_search(101, "青丘计划是啥", route="proactive"))
    assert seen == ["planned", "proactive"]

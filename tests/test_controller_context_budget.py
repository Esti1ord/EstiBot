"""Invented capacity regressions; no private chat, provider or send I/O."""
import asyncio
from copy import deepcopy
import json

import httpx
import pytest

from qq_hermes_bridge import answer_agent, conversation_controller as cc, model_client, native_chat
from test_answer_agent import turn
from test_conversation_controller import submit
from test_conversation_controller_runtime import configure
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP
from test_speech_intent import targets


@pytest.mark.parametrize("raw,expected", [
    (None, 100000), ("", 100000), ("invalid", 100000),
    ("-1", 100000), ("160000", 160000), ("999999", 200000),
])
def test_bounded_context_configuration(raw, expected):
    assert answer_agent.configured_context_budget(raw) == expected


def dense_run(messages, budget):
    seen, events = [], []
    responses = iter([submit(), turn("可用的回答。")])
    state = cc.Controller(targets(), view_refs=("s1",))

    async def complete(session, *args):
        seen.append(deepcopy(session))
        return next(responses)

    async def execute(*args):
        pytest.fail("capacity alone must not trigger retrieval")

    result = asyncio.run(answer_agent.run(messages, tools=[], complete=complete,
        execute=execute, accept=bool, repair=lambda _: "修正", targets=state.targets,
        controller=state, reply_required=True, context_budget=budget,
        observe=lambda stage, data: events.append((stage, data))))
    return result, seen, events


def test_serialized_dense_context_reaches_model_and_keeps_all_sources(monkeypatch):
    # ~60k visible chars but >100k once JSON escapes are counted, as in quoted
    # code/structured history. The old fuse fails before the first model call.
    messages = [{"role": "user", "content": f"source-{i}:" + '"\\\n' * 200}
                for i in range(100)]
    original = deepcopy(messages)
    before, old_calls, events = dense_run(messages, 100000)
    assert before.reason == "controller_context_budget" and not old_calls
    diagnostic = dict(events)["controller_context_budget"]
    assert diagnostic["context_chars"] > 100000
    assert diagnostic["message_count"] < diagnostic["message_limit"]
    assert set(diagnostic) == {"phase", "context_chars", "context_budget_chars",
                               "message_count", "message_limit", "reserve_chars"}
    assert "source-" not in json.dumps(diagnostic)

    after, calls, events = dense_run(messages, 160000)
    assert after.text == "可用的回答。" and after.rounds == 2
    assert after.output_tokens < answer_agent.DEFAULT_TOKEN_BUDGET
    assert messages == original
    assert all(any(item["content"] in m.get("content", "") for m in calls[0]) for item in messages)
    assert all(sum(len(json.dumps(m, ensure_ascii=False)) for m in session) < 160000 for session in calls)

    # The provider transport must preserve this admitted input, not silently
    # apply another 100k input cap. Its 100k parser bound is for output only.
    monkeypatch.setenv("CONTEXT_BUDGET_TEST_KEY", "invented-key")
    def handler(request):
        body = json.loads(request.content)
        assert body["messages"] == calls[-1]
        return httpx.Response(200, json={"choices": [{"message": {"content": "可用。"}}]})
    result = asyncio.run(native_chat.complete(calls[-1], [],
        config=model_client.OpenAICompatibleTextConfig(
            "https://api.example.test/v1", "invented-model", "CONTEXT_BUDGET_TEST_KEY", 2, 0, 8192, "off"),
        transport=httpx.MockTransport(handler)))
    assert result.ok


@pytest.mark.parametrize("messages,dimension", [
    ([{"role": "user", "content": "虚构" * 81000}], "context_chars"),
    ([{"role": "user", "content": "虚构"}] * 129, "message_count"),
])
def test_larger_budget_keeps_character_and_message_fuses(messages, dimension):
    result, calls, events = dense_run(messages, 160000)
    assert result.reason == "controller_context_budget" and not calls
    diagnostic = dict(events)["controller_context_budget"]
    limit = "context_budget_chars" if dimension == "context_chars" else "message_limit"
    assert diagnostic[dimension] > diagnostic[limit]


@pytest.mark.parametrize("mode,expected", [
    ("context", 160000), ("release", 160000),
    ("outside", 100000), ("disabled", 100000), ("fallback", 100000),
])
def test_runtime_budget_scope_and_review_share_the_same_limit(monkeypatch, mode, expected):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, "CONVERSATION_CANDIDATE_STAGE", "release" if mode == "release" else "context")
    monkeypatch.setattr(bridge, "CONVERSATION_CONTROLLER_CONTEXT_BUDGET_CHARS", 160000)
    if mode == "outside":
        monkeypatch.setattr(bridge, "CONVERSATION_VIEW_TEST_GROUP_ID", GROUP + 1)
    elif mode == "disabled":
        monkeypatch.setattr(bridge, "CONVERSATION_CONTROLLER_ENABLED", False)
    elif mode == "fallback":
        monkeypatch.setattr(bridge.conversation_view, "project", lambda baseline, *a, **kw: baseline)
    real_run = bridge.answer_agent.run
    budgets, reviews = [], []
    async def run(*args, **kwargs):
        budgets.append(kwargs["context_budget"])
        return await real_run(*args, **kwargs)
    calls = 0
    async def complete(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 1 and mode in {"context", "release"}:
            return turn(calls=[("choose_delivery", {"turn_plan": {
                "point": "只谈已有信息。", "focus_refs": ["current"], "unresolved": [],
                "action": "answer", "addressee": {"kind": "group", "ref": ""}}})])
        return turn("虚构的完整正文。")
    async def review(*args, **kwargs):
        reviews.append(kwargs["context_budget"])
    monkeypatch.setattr(bridge.answer_agent, "run", run)
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge.speech_consistency, "review", review)
    event = make_at_event(message_id=51)
    prompt = bridge.build_prompt(event, "怎么看")
    result, _ = asyncio.run(bridge.generate_direct_agent_reply(prompt, GROUP, event, {}, "怎么看"))
    assert result["ok"] and budgets == [expected]
    assert bridge.build_admin_state(GROUP)["conversation_controller"]["context_budget_chars"] == 160000
    if mode == "release":
        asyncio.run(result["_speech_consistency_review"](result["reply"]))
        assert reviews == [expected]


def test_runtime_budget_failure_logs_counts_without_private_context(monkeypatch):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, "CONVERSATION_CANDIDATE_STAGE", "context")
    monkeypatch.setattr(bridge, "CONVERSATION_CONTROLLER_CONTEXT_BUDGET_CHARS", 160000)
    real_run = bridge.answer_agent.run
    logs = []
    async def oversized_run(messages, **kwargs):
        return await real_run([{"role": "user", "content": "PRIVATE_SOURCE_MUST_NOT_LOG" * 10000}], **kwargs)
    async def forbidden(*args, **kwargs):
        pytest.fail("over-budget context must not reach the provider")
    monkeypatch.setattr(bridge.answer_agent, "run", oversized_run)
    monkeypatch.setattr(bridge.native_chat, "complete", forbidden)
    monkeypatch.setattr(bridge, "log", logs.append)
    event = make_at_event(message_id=51)
    prompt = bridge.build_prompt(event, "怎么看")
    result, _ = asyncio.run(bridge.generate_direct_agent_reply(prompt, GROUP, event, {}, "怎么看"))
    assert result["generation_failed"] and result["reason"] == "controller_context_budget"
    diagnostics = [item for item in logs if item.get("type") == "controller_context_budget"]
    assert len(diagnostics) == 1 and diagnostics[0]["context_chars"] > 160000
    assert "PRIVATE_SOURCE_MUST_NOT_LOG" not in json.dumps(logs)

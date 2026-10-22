"""Name candidates require a model decision before retrieval or delivery."""
import asyncio
import json

import pytest

from qq_hermes_bridge import answer_agent, reply_actions
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP, configure_native, targets


def run_optional(replies, *, text="群里有Esti、甲和乙", accept=bool, selected=None):
    responses = iter(replies)
    seen, executed, observed = [], [], []

    async def complete(messages, tools, allow, *args):
        seen.append((json.loads(json.dumps(messages)), tools, allow))
        return next(responses)

    async def execute(name, args, *rest):
        executed.append(name)
        return "已取得资料"

    original = [{"role": "user", "content": "刚收到的消息：" + text}]
    result = asyncio.run(answer_agent.run(original, tools=answer_agent.TOOLS,
        complete=complete, execute=execute, accept=accept, repair=lambda _: "修正正文",
        targets=selected or targets(), participation_required=True,
        observe=lambda stage, data: observed.append((stage, data))))
    assert original == [{"role": "user", "content": "刚收到的消息：" + text}]
    return result, seen, executed, observed


@pytest.mark.parametrize("text", [
    "群里有Esti、甲和乙", "昨天Esti解释过这个", "故事里Esti教过调饮料",
    "@甲 我说的是Esti，不是在问它", "转发原话：Esti，帮我看看",
])
def test_model_silence_preserves_name_candidate_context_without_extra_call(text):
    result, seen, executed, observed = run_optional([turn(calls=[("skip_reply", {})])],
        text=text, accept=lambda _: pytest.fail("no body should be edited"))
    assert result.delivery == reply_actions.Delivery("silence")
    assert result.rounds == 1 and not result.text and not executed
    assert text in seen[0][0][-1]["content"]
    assert reply_actions.OPTIONAL_REPLY in seen[0][0][-1]["content"]
    assert reply_actions.OPTIONAL_REPLY not in seen[0][0][0]["content"]
    assert any(stage == "participation" and data["action"] == "silence" for stage, data in observed)


@pytest.mark.parametrize("first", [turn("我也补充一句。"),
    turn(calls=[("web_search", {"query": "不要执行"})])])
def test_missing_decision_repairs_before_any_body_or_retrieval(first):
    result, seen, executed, observed = run_optional([first, turn(calls=[("skip_reply", {})])],
        accept=lambda _: pytest.fail("unsolicited draft must not be accepted"))
    assert result.delivery.action == "silence" and result.rounds == 2
    assert not executed and not result.text
    assert any(stage == "participation_missing" for stage, _ in observed)
    assert "刚才的正文不会发送" in seen[-1][0][-1]["content"]


def test_speaking_choice_and_body_finish_in_same_round_without_forced_quote_or_at():
    result, seen, executed, _ = run_optional([turn("在，什么事？", calls=[("choose_delivery", {"addressed_to_me": True})])],
        text="Esti，在吗？")
    assert result.text == "在，什么事？" and len(seen) == 1 and not executed
    assert result.delivery.action == "speak"
    assert not result.delivery.reply_id and not result.delivery.mention_ids


def test_speaking_choice_and_search_can_share_a_round():
    result, seen, executed, _ = run_optional([
        turn(calls=[("choose_delivery", {"addressed_to_me": True}), ("web_search", {"query": "本轮查询"})]),
        turn("核查后的简短答案。")], text="Esti，查一下这个消息")
    assert result.text == "核查后的简短答案。" and len(seen) == 2
    assert executed == ["web_search"]


def test_repeated_missing_decision_is_failure_not_silence_or_implicit_speech():
    result, seen, executed, _ = run_optional([turn("未经判断的正文。"), turn("又一段正文。")],
        accept=lambda _: pytest.fail("missing choice must not accept body"))
    assert result.reason == "participation_decision_missing"
    assert result.delivery is None and not result.text and not executed and len(seen) == 2


def test_actual_at_keeps_direct_body_and_cannot_be_overridden_by_candidate_flag():
    selected = targets(make_at_event(text="", message_id=51))
    result, seen, _, _ = run_optional([turn("我在。")], selected=selected)
    assert result.text == "我在。" and result.delivery.action == "speak" and len(seen) == 1
    assert reply_actions.OPTIONAL_REPLY not in seen[0][0][0]["content"]
    assert "skip_reply" not in [t["function"]["name"] for t in seen[0][1]]


@pytest.mark.parametrize("mode", ["silence", "speak", "missing", "delivery_only", "provider_error"])
@pytest.mark.parametrize("compiler", ["transcript_v1", "social_v2", "envelope", "legacy"])
def test_runtime_name_route_respects_participation_through_send_and_history(monkeypatch, mode, compiler):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", compiler)
    monkeypatch.setattr(bridge, "model_fallback_available", lambda *args, **kwargs: False)
    monkeypatch.setattr(bridge, "PROACTIVE_NAME_TRIGGERS", ["Esti"])
    event = make_at_event(text="群里有Esti、甲和乙", message_id=51)
    event["message"] = [s for s in event["message"] if s["type"] != "at"]
    queued, sent, rounds, traces = [], [], [], []
    monkeypatch.setattr(bridge, "enqueue_reply_intent", lambda group, value: queued.append(value) or {"queued": True})
    route = bridge.select_direct_route_action(event, bridge.message_to_text(event["message"]), group_id=GROUP)
    assert route["intent"]["trigger"] == "name" and queued[0]["trigger"] == "name"

    async def complete(messages, schemas, **kwargs):
        rounds.append(messages)
        assert reply_actions.OPTIONAL_REPLY in messages[-1]["content"]
        return (turn(calls=[("skip_reply", {})]) if mode == "silence" else
                turn("嗯，我在。", calls=[("choose_delivery", {"addressed_to_me": True})]) if mode == "speak" else
                turn("未判断的引用。", calls=[("choose_delivery", {"reply_to": "m1"})]) if mode == "delivery_only" else
                answer_agent.native_chat.Turn(False, reason="timeout") if mode == "provider_error" else
                turn("未选择的插话。"))

    async def send(group, message):
        sent.append(message)
        return {"ok": True, "message_id": 52}

    async def forbidden(*args, **kwargs):
        pytest.fail("unselected turn must not reach editor")

    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    monkeypatch.setattr(bridge, "trace_reply_event", lambda event, stage, **data: traces.append((stage, data)))
    if mode != "speak":
        monkeypatch.setattr(bridge, "compress_direct_reply", forbidden)
        monkeypatch.setattr(bridge, "mark_user_replied", lambda *args: pytest.fail("not replied"))
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, queued[0]))
    assert len(rounds) == (2 if mode in {"missing", "delivery_only"} else 1)
    if mode == "speak":
        assert result["replied"] and len(sent) == 1
        assert sent[0] == [{"type": "text", "data": {"text": "嗯，我在。"}}]
        assert bridge.recent_messages_for_group(GROUP)[-1]["text"] == "嗯，我在。"
    else:
        assert not result["replied"] and not sent and not bridge.recent_messages_for_group(GROUP)
        assert result["ignored"] == ("direct_model_silent" if mode == "silence" else "direct_participation_undecided")
        assert result["ok"] is (mode == "silence")
        assert any(stage == "completed" for stage, _ in traces)


def test_delivery_alone_cannot_implicitly_confirm_participation():
    result, seen, executed, observed = run_optional([
        turn("可接的玩笑。", calls=[("choose_delivery", {"reply_to": "m1"}),
                                   ("web_search", {"query": "must not execute"})]),
        turn(calls=[("choose_delivery", {"addressed_to_me": False})]),
    ])
    assert result.delivery.action == "silence" and not result.text and not executed
    schema = next(t["function"] for t in seen[0][1] if t["function"]["name"] == "choose_delivery")
    assert schema["parameters"]["required"] == ["addressed_to_me"]
    assert any(stage == "participation_decision" and data["addressed_to_me"] is False for stage, data in observed)


@pytest.mark.parametrize("value", ["true", 1, None])
def test_participation_choice_requires_a_real_boolean(value):
    result, _, executed, _ = run_optional([
        turn("不可发送", calls=[("choose_delivery", {"addressed_to_me": value})]),
        turn(calls=[("skip_reply", {})]),
    ])
    assert result.delivery.action == "silence" and not executed


@pytest.mark.parametrize("extra", ["body", "retrieval"])
def test_false_participation_cannot_send_body_or_execute_retrieval(extra):
    calls = [("choose_delivery", {"addressed_to_me": False})]
    if extra == "retrieval":
        calls.append(("web_search", {"query": "must not execute"}))
    result, _, executed, _ = run_optional([
        turn("不可发送" if extra == "body" else "", calls=calls),
        turn(calls=[("skip_reply", {})]),
    ])
    assert result.delivery.action == "silence" and not result.text and not executed


def test_legacy_finish_cannot_bypass_pending_participation():
    from test_reply_actions import finish
    result, _, executed, _ = run_optional([
        turn(calls=[("finish_turn", finish())]), turn(calls=[("skip_reply", {})]),
    ])
    assert result.delivery.action == "silence" and not result.text and not executed


def test_real_at_cannot_select_false_participation():
    selected = targets(make_at_event(text="", message_id=51))
    assert selected.resolve_control({"addressed_to_me": False}, participation_pending=True) is None
    result, _, executed, _ = run_optional([
        turn(calls=[("choose_delivery", {"addressed_to_me": False})]), turn("我在。"),
    ], selected=selected)
    assert result.text == "我在。" and result.delivery.action == "speak" and not executed


def test_confirmed_participation_survives_failure_and_needs_no_repeat_boolean():
    result, seen, _, _ = run_optional([
        turn(calls=[("choose_delivery", {"addressed_to_me": True})]),
        turn("在呢。", calls=[("choose_delivery", {})]),
    ])
    assert result.text == "在呢。" and result.delivery.action == "speak"
    choice = next(t["function"] for t in seen[-1][1] if t["function"]["name"] == "choose_delivery")
    assert "addressed_to_me" not in choice["parameters"]["properties"]
    failed, _, _, _ = run_optional([
        turn(calls=[("choose_delivery", {"addressed_to_me": True})]),
        answer_agent.native_chat.Turn(False, reason="timeout"),
    ])
    assert failed.reason == "timeout" and failed.delivery.action == "speak" and not failed.text


def test_optional_pipeline_exception_cannot_post_an_unsolicited_error(monkeypatch):
    bridge = configure_native(monkeypatch)
    event = make_at_event(text="昨天Esti提过", message_id=51)
    event["message"] = [s for s in event["message"] if s["type"] != "at"]

    def broken(*args, **kwargs):
        raise RuntimeError("synthetic prompt failure")

    async def forbidden(*args, **kwargs):
        pytest.fail("no decision authorizes sending an error")

    monkeypatch.setattr(bridge, "build_prompt", broken)
    monkeypatch.setattr(bridge, "send_group_msg", forbidden)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP,
        {"event": event, "user_text": "昨天Esti提过", "trigger": "name"}))
    assert result["ignored"] == "direct_participation_undecided" and not result["replied"]
    assert result["reason"] == "direct_reply_failed"
    assert not bridge.recent_messages_for_group(GROUP)

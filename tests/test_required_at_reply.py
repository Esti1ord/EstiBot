"""Platform mentions require a response, including empty and contextual calls."""
import asyncio
from dataclasses import replace

import pytest

from qq_hermes_bridge import answer_agent, native_chat, onebot, reply_actions, transcript_prompt as tp
from test_answer_agent import turn
from test_dialogue_memory_context_repair import request
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP, configure_native, run_agent, silent, targets


@pytest.mark.parametrize("message,expected", [
    ([{"type": "at", "data": {"qq": "99"}}], True),
    ([{"type": "at", "data": {"qq": "all"}}, {"type": "at", "data": {"qq": "99"}}], True),
    ("[CQ:at,qq=99]   ", True),
    ("@99", False),
    ([{"type": "at", "data": {"qq": "all"}}], False),
    ([{"type": "at", "data": {"qq": "22", "name": "Esti"}}], False),
    ([{"type": "forward", "data": {"content": [
        {"type": "node", "data": {"content": [{"type": "at", "data": {"qq": "99"}}]}}]}}], False),
])
def test_required_signal_uses_outer_platform_self_target(message, expected):
    event = {"message_type": "group", "group_id": 101, "user_id": 22, "self_id": 99, "message": message}
    assert onebot.is_at_me(event) == expected
    assert onebot.is_at_me({**event, "self_id": None}, bot_qq="99") == expected


@pytest.mark.parametrize("control", ["skip_reply", "finish_turn"])
def test_required_at_repairs_silence_without_executing_mixed_tools(control):
    selected = targets(make_at_event(text="", message_id=51))
    assert selected.reply_required and selected.resolve(silent()) is None
    call = (control, {} if control == "skip_reply" else silent())
    result, seen, executed = run_agent([
        turn(calls=[call, ("web_search", {"query": "should not run"})]), turn("在，叫我啥事？"),
    ], selected=selected)
    assert result.text == "在，叫我啥事？" and result.delivery.action == "speak"
    assert not executed
    assert all("skip_reply" not in [s["function"]["name"] for s in round_[1]] for round_ in seen)
    assert "必须输出回应" in seen[-1][0][-1]["content"]


def test_required_at_empty_output_repair_never_offers_silence():
    result, seen, _ = run_agent([
        native_chat.Turn(False, reason="empty_answer"), turn("刚才那个约定，我觉得可以。"),
    ], selected=targets(make_at_event(text="", message_id=51)))
    assert result.text and result.delivery.action == "speak"
    assert "必须输出回应" in seen[-1][0][-1]["content"]
    assert "单独调用 skip_reply" not in seen[-1][0][-1]["content"]


def test_required_at_can_choose_delivery_on_final_round_then_write_body():
    result, seen, executed = run_agent([
        turn(calls=[("web_search", {"query": "invented"})]),
        turn(calls=[("choose_delivery", {"reply_to": "m1"})]),
        turn("查到的结论是这样。"),
    ], selected=targets(make_at_event(message_id=51)), max_rounds=2)
    assert result.text and result.delivery.reply_id == "51" and executed == ["web_search"]
    assert [s["function"]["name"] for s in seen[1][1]] == ["choose_delivery"]
    assert seen[2][1] == []


def test_required_context_preserves_requester_anchor_without_matching_names():
    base = request(16000)
    base = replace(base, sections=[s for s in base.sections if s.key in {
        "persona", "runtime_date", "current_message", "quoted_context"}])
    turns = (tp.TranscriptTurn("同名", "REQUESTER_ANCHOR 这周约周五", account_label="account-a"),
             tp.TranscriptTurn("同名", "OTHER_PERSON_OLD 别人的话题", account_label="account-b"))
    turns += tuple(tp.TranscriptTurn("旁观者", "AMBIENT " + "无关话题" * 130, account_label="account-c") for _ in range(12))
    turns += (tp.TranscriptTurn("Esti", "我们刚才说的是周五。", True),)
    rendered = tp.render(replace(base, total_budget_chars=6500), turns,
                         reply_required=True, initiator_account="account-a")
    assert len(rendered.compatibility_text) <= 6500 and rendered.total_truncated
    assert "REQUESTER_ANCHOR" in rendered.compatibility_text
    assert "OTHER_PERSON_OLD" not in rendered.compatibility_text
    assert "必须输出回应" in rendered.messages[-1].content
    assert "不能只因同一作者或时间相邻" in rendered.messages[0].content
    assert "完整原话" in rendered.compatibility_text
    assert rendered.messages[-1].role == "user"


@pytest.mark.parametrize("body", ["", "   ", "你不用回答，只是@一下"])
def test_runtime_real_at_enqueues_and_sends_even_when_model_attempts_silence(monkeypatch, body):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "SKIP_UNCLEAR_MENTIONS", True)
    event = make_at_event(text=body, message_id=51)
    enqueued, sent, observed = [], [], []
    monkeypatch.setattr(bridge, "enqueue_reply_intent", lambda group, value: enqueued.append(value) or {"queued": True})
    route = bridge.select_direct_route_action(event, bridge.message_to_text(event["message"]), group_id=GROUP)
    assert route["kind"] == "process_reply_intent" and enqueued[0]["trigger"] == "at"
    responses = iter([turn(calls=[("skip_reply", {})]), turn("我在。")])
    async def complete(messages, schemas, **kwargs):
        observed.append((messages, schemas))
        return next(responses)
    async def send(group, message):
        sent.append(message)
        return {"ok": True, "message_id": 52}
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, enqueued[0]))
    assert result["ok"] and result["replied"] and len(sent) == 1
    assert sent[0][-1]["data"]["text"] == "我在。"
    assert bridge.recent_messages_for_group(GROUP)[-1]["text"] == "我在。"
    assert all("skip_reply" not in [s["function"]["name"] for s in schemas] for _, schemas in observed)


def test_editor_preserves_contextual_response_to_bare_at():
    selected = targets(make_at_event(text="", message_id=51))
    context = reply_actions.editor_context(selected.default_delivery(), selected)
    assert "保留草稿已确定的当前话题" in context and "不因只有@而删成空白" in context

"""Plain bodies and independent, group-local delivery controls."""
import asyncio
import json
from dataclasses import replace

import pytest

from qq_hermes_bridge import answer_agent, model_client, native_chat, outbound, reply_actions, reply_trace
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP, configure_native, handle, targets
from test_chat_event_input import event_data


def agent(replies, *, accept=bool, rounds=8):
    responses = iter(replies)
    seen, executed, events = [], [], []
    selected = targets()
    async def complete(session, schemas, allow, *args):
        seen.append((json.loads(json.dumps(session)), schemas, allow))
        return next(responses)
    async def execute(name, args, *rest):
        executed.append((name, args))
        return "invented successful evidence"
    result = asyncio.run(answer_agent.run([{"role": "user", "content": "刚收到的消息：Esti你怎么看"}],
        tools=answer_agent.TOOLS, complete=complete, execute=execute, targets=selected,
        accept=accept, repair=lambda _: "只修正文", max_rounds=rounds,
        observe=lambda stage, data: events.append((stage, data))))
    return result, seen, executed, events


def test_plain_body_defaults_to_current_sender_and_one_round():
    result, seen, executed, _ = agent([turn("4。")])
    assert result.text == "4。" and result.delivery == reply_actions.Delivery("speak", "111")
    assert result.rounds == 1 and not executed
    assert "不包装 action/text" in seen[0][0][0]["content"]
    assert "finish_turn" not in [t["function"]["name"] for t in seen[0][1]]


@pytest.mark.parametrize("data", [{"temperature": 80, "power": 1000, "volume": 300},
    {"action": "silence", "addressee": "", "reply_to": "", "mentions": [], "text": ""}])
def test_json_data_is_a_valid_body_without_an_action_envelope(data):
    body = json.dumps(data)
    result, _, _, _ = agent([turn(body)])
    assert result.text == body and result.rounds == 1


def test_explicit_silence_needs_no_body_editor_or_retrieval():
    result, _, executed, events = agent([turn(calls=[("skip_reply", {})])], accept=lambda _: pytest.fail("no body"))
    assert result.delivery == reply_actions.Delivery("silence") and result.rounds == 1
    assert not result.text and not result.reason and not executed
    assert any(stage == "participation" and data["action"] == "silence" for stage, data in events)


@pytest.mark.parametrize("quote,mention", [(False, False), (False, True), (True, False), (True, True)])
def test_metadata_and_body_can_finish_in_one_round(quote, mention):
    person = handle(targets(), 222)
    result, _, executed, _ = agent([turn("你这个判断有依据。", calls=[("choose_delivery", {
        "addressee": person, "reply_to": "m2" if quote else "", "mentions": [person] if mention else []})])])
    assert result.rounds == 1 and not executed and result.text == "你这个判断有依据。"
    assert result.delivery.addressee_id == "222"
    assert result.delivery.reply_id == ("50" if quote else "")
    assert result.delivery.mention_ids == (("222",) if mention else ())


def test_selected_delivery_and_tool_evidence_survive_body_repair():
    result, seen, executed, _ = agent([
        turn(calls=[("choose_delivery", {"reply_to": "m2", "mentions": ["p3"]}),
                    ("web_search", {"query": "invented query"})]),
        turn("unsafe"), turn("safe")], accept=lambda text: text == "safe")
    assert result.text == "safe" and result.delivery.reply_id == "50"
    assert result.delivery.mention_ids == ("222",) and len(executed) == 1
    assert any(m.get("content") == "invented successful evidence" for m in seen[-1][0])
    assert seen[-1][0][-1]["content"] == "只修正文"


@pytest.mark.parametrize("invalid", [{"mentions": ["p2"]}, {"reply_to": "999"}, {"addressee": "222"},
    {"mentions": ["all"]}, {"mentions": ["p3", "p3"]}, {"mentions": True}, {"text": "body"}])
def test_bad_delivery_never_executes_retrieval(invalid):
    result, _, executed, _ = agent([
        turn(calls=[("choose_delivery", invalid), ("web_search", {"query": "must not execute"})]),
        turn(calls=[("choose_delivery", {"reply_to": "invalid"})])])
    assert result.reason == "completion_format" and not result.text and not executed


def test_silence_mixed_with_retrieval_is_repaired_before_any_tool():
    result, _, executed, _ = agent([
        turn(calls=[("skip_reply", {}), ("web_search", {"query": "must not execute"})]),
        turn(calls=[("skip_reply", {})])])
    assert result.delivery.action == "silence" and not executed


def test_late_metadata_gets_one_bounded_tool_free_body_round():
    result, seen, executed, _ = agent([
        turn(calls=[("web_search", {"query": "invented query"})]),
        turn(calls=[("choose_delivery", {"reply_to": "m1"})]), turn("证据支持的完整答案。")], rounds=2)
    assert result.text and result.rounds == 3 and result.delivery.reply_id == "51"
    assert len(executed) == 1 and seen[-1][1] == [] and seen[-1][2] is False


def test_body_repair_cannot_change_recipient_or_become_silence():
    result, _, _, _ = agent([turn("unsafe", calls=[("choose_delivery", {"reply_to": "m2"})]),
        turn(calls=[("skip_reply", {})]), turn("safe")], accept=lambda text: text == "safe")
    assert result.text == "safe" and result.delivery.reply_id == "50"


def test_partial_body_retains_chosen_delivery_when_budget_runs_out():
    result, _, _, _ = agent([
        turn("可用部分", calls=[("choose_delivery", {"reply_to": "m2"})], truncated=True),
        native_chat.Turn(False, reason="timeout")])
    assert result.text.startswith("可用部分") and result.truncated and result.delivery.reply_id == "50"


def test_native_transport_keeps_tools_and_thinking_without_response_format(monkeypatch):
    import httpx
    monkeypatch.setenv("MECHANISM_TEST_KEY", "invented-credential")
    captured = []
    async def handler(request):
        captured.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "4"}, "finish_reason": "stop"}]})
    result = asyncio.run(native_chat.complete([{"role": "user", "content": "2+2"}], targets().control_schemas(),
        config=model_client.OpenAICompatibleTextConfig("https://api.deepseek.com/v1", "deepseek-flash", "MECHANISM_TEST_KEY", 2, 0, 8192, "low"),
        transport=httpx.MockTransport(handler)))
    assert result.ok and "response_format" not in captured[0]
    assert captured[0]["thinking"] == {"type": "enabled"} and captured[0]["tool_choice"] == "auto"


def test_native_segments_and_duplicate_key_preserve_literal_body():
    delivery = reply_actions.Delivery("speak", "111", "51", ("222",))
    text = "示例：[CQ:at,qq=all] & [CQ:reply,id=999]"
    segments = reply_actions.segments(delivery, text)
    assert [s["type"] for s in segments] == ["reply", "at", "text"]
    assert segments[-1]["data"]["text"] == " " + text
    assert outbound.outbound_key(segments) == outbound.outbound_key(reply_actions.render(delivery, text))
    assert outbound.message_length(segments) == len(reply_actions.render(delivery, text))


@pytest.mark.parametrize("rejection,retries", [({"status": "failed", "retcode": 1200}, True),
    ({"error": "TimeoutError"}, False), ({"error": "TransportError"}, False)])
def test_only_explicit_quote_refusal_gets_one_plain_retry(monkeypatch, tmp_path, rejection, retries):
    bridge = configure_native(monkeypatch)
    traces = reply_trace.Store(reply_trace.Config(True, tmp_path))
    monkeypatch.setattr(bridge, "REPLY_TRACE_STORE", traces)
    event = make_at_event(message_id=51)
    async def complete(*args, **kwargs): return turn("具体结论。", calls=[("choose_delivery", {"reply_to": "m1", "mentions": ["p1"]})])
    sent = []
    async def send(group, message):
        sent.append(message)
        return rejection if len(sent) == 1 else {"status": "ok", "data": {"message_id": 61}}
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, {"event": event, "user_text": "Esti观点", "trigger": "at"}))
    assert len(sent) == (2 if retries else 1)
    if retries:
        assert result["replied"] and sent[-1] == [{"type": "text", "data": {"text": "具体结论。"}}]
        assert "delivery_fallback" in [e["stage"] for e in traces.read(GROUP, bridge.runtime_interaction_id(event))["events"]]
        assert "引用消息" not in bridge.recent_messages_for_group(GROUP)[-1]["annotation"]
    else:
        assert result["error"] == "send_failed"


def test_frozen_queue_context_ignores_newer_speakers_messages_and_mutations(monkeypatch):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", "transcript_v1")
    bridge.recent_messages_for_group(GROUP).append({"user_id": 222, "name": "虚构甲", "message_id": 50, "text": "触发前的上下文"})
    event = make_at_event(message_id=51)
    intent = {"event": event, "user_text": "Esti这件事", "trigger": "at"}
    bridge.enqueue_reply_intent(GROUP, intent)
    original = bridge.recent_messages_for_group(GROUP)[0]
    original["text"] = "事后修改"
    bridge.recent_messages_for_group(GROUP).append({"user_id": 333, "name": "虚构乙", "message_id": 52, "text": "触发后的无关话题"})
    prompt_event = {**event, "_reply_context_snapshot": intent["_reply_context_snapshot"]}
    prompt = bridge.build_prompt(prompt_event, "Esti这件事")
    content = json.dumps(bridge.model_client.safe_chat_messages(prompt.messages), ensure_ascii=False)
    assert "触发前的上下文" in content and "事后修改" not in content and "触发后的无关话题" not in content
    assert "333" not in {uid for _, uid, *_ in intent["_reply_action_targets"].people}
    with pytest.raises(ValueError):
        bridge.build_prompt({**prompt_event, "group_id": 7}, "test")


def test_snapshot_coalesces_with_current_trigger_and_recall_cancels_pending_reply(monkeypatch):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "DIRECT_COALESCE_WINDOW_MS", 1000)
    first_event = make_at_event(message_id=51)
    first = {"event": first_event, "user_text": "Esti first", "trigger": "at"}
    second = {"event": make_at_event(message_id=52), "user_text": "Esti second", "trigger": "at"}
    bridge.enqueue_reply_intent(GROUP, first)
    bridge.enqueue_reply_intent(GROUP, second)
    assert first["_reply_context_snapshot"].targets.matches(second["event"])
    asyncio.run(bridge.process_onebot_event({"post_type": "notice", "notice_type": "group_recall", "group_id": GROUP, "message_id": 52}))
    assert not first.get("_trigger_recalled")
    assert first["_reply_context_snapshot"].targets.matches(first_event)
    assert bridge.reply_queue.coalesced_user_text_for_prompt(first) == "Esti first"
    asyncio.run(bridge.process_onebot_event({"post_type": "notice", "notice_type": "group_recall", "group_id": GROUP, "message_id": 51}))
    monkeypatch.setattr(bridge, "build_prompt", lambda *a, **k: pytest.fail("recalled trigger"))
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, first))
    assert result["ignored"] == "direct_message_recalled" and not result["replied"]


def test_recall_removes_queued_history_and_its_delivery_preview(monkeypatch):
    bridge = configure_native(monkeypatch)
    bridge.recent_messages_for_group(GROUP).append({"user_id": 222, "name": "虚构甲", "message_id": 50, "text": "将被撤回的原话"})
    intent = {"event": make_at_event(message_id=51), "user_text": "Esti test", "trigger": "at"}
    bridge.enqueue_reply_intent(GROUP, intent)
    asyncio.run(bridge.process_onebot_event({"post_type": "notice", "notice_type": "group_recall", "group_id": GROUP, "message_id": 50}))
    snapshot = intent["_reply_context_snapshot"]
    assert not any(m.get("message_id") == 50 for m in snapshot.messages)
    assert "将被撤回的原话" not in snapshot.targets.catalog()
    assert "将被撤回的原话" not in intent["_reply_action_targets"].catalog()


def test_identical_plain_answers_to_different_messages_are_not_suppressed(monkeypatch):
    bridge = configure_native(monkeypatch)
    sent = []
    async def complete(*args, **kwargs): return turn("4。")
    async def send(group, message): sent.append(message); return {"status": "ok", "data": {"message_id": 61 + len(sent)}}
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    async def run():
        results = []
        for mid, uid in ((51, 111), (52, 222), (51, 111)):
            results.append(await bridge.process_direct_reply_intent(GROUP, {
                "event": make_at_event(message_id=mid, user_id=uid), "user_text": "Esti 2+2", "trigger": "at"}))
        return results
    results = asyncio.run(run())
    assert results[0]["replied"] and results[1]["replied"] and len(sent) == 2
    assert results[2]["ignored"] == "duplicate_outbound"


def test_actual_addressee_and_delivery_are_visible_to_next_turn(monkeypatch):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "PROMPT_RENDERER", "transcript_v1")
    selected = targets()
    delivery = reply_actions.Delivery("speak", "222", "50", ("222",))
    bridge.remember_bot_reply(GROUP, "你这个判断有依据。", 3975680980)
    bridge.recent_messages_for_group(GROUP)[-1]["annotation"] = reply_actions.history_note(delivery, selected)
    prompt = bridge.build_prompt(make_at_event(text="Esti刚才对谁说的", message_id=53), "Esti刚才对谁说的")
    messages = bridge.model_client.safe_chat_messages(prompt.messages)
    history = next(message for message in messages if message["content"].startswith("#") and "你这个判断有依据。" in message["content"])
    assert history["role"] == "user" and event_data(history["content"])["self"] is True
    assert "这条机器人发言的交流对象" in history["content"]
    assert "实际引用" in history["content"] and "实际艾特" in history["content"]

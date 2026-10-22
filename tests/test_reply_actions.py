import asyncio
import json
from dataclasses import replace

import pytest

from qq_hermes_bridge import answer_agent, native_chat, reply_actions, reply_compression, speaker_identity
from test_answer_agent import turn
from test_direct_reply_inflight import configure_bridge, load_bridge_module, make_at_event


GROUP = 975688631


def targets(event=None):
    if event is None:
        event = make_at_event(text="Esti 你怎么看", message_id=51)
        event["message"] = [seg for seg in event["message"] if seg["type"] != "at"]
    accounts = speaker_identity.GroupAccounts(GROUP, str(event["self_id"]))
    accounts.observe(222, "同名")
    accounts.observe(333, "同名")
    return reply_actions.build(event, [
        {"group_id": GROUP, "message_id": 50, "user_id": 222, "name": "同名", "text": "较早的观点"},
        {"group_id": GROUP, "message_id": 49, "user_id": 333, "name": "同名", "text": "另一位的观点"},
        {"group_id": 7, "message_id": 48, "user_id": 444, "name": "其他群", "text": "不可选"},
    ], accounts)


def handle(value, uid):
    return next(h for h, ident, *_ in value.people if ident == str(uid))


def finish(**overrides):
    return {"action": "speak", "addressee": "p1", "reply_to": "", "mentions": [], "text": "具体结论。", **overrides}


def silent():
    return finish(action="silence", addressee="", text="")


def run_agent(replies, *, selected=None, accept=bool, max_rounds=8):
    seen, executed = [], []
    responses = iter(replies)
    async def complete(session, tools, allow, *args):
        seen.append((json.loads(json.dumps(session)), tools, allow))
        return next(responses)
    async def execute(name, args, timeout):
        executed.append(name)
        return "有效资料"
    result = asyncio.run(answer_agent.run([{"role": "user", "content": "刚收到的消息：Esti 你怎么看"}],
        tools=answer_agent.TOOLS, complete=complete, execute=execute,
        accept=accept, repair=lambda _: "正文不安全，请修正", targets=selected or targets(), max_rounds=max_rounds))
    return result, seen, executed


def test_silence_is_a_successful_single_round_without_tools_or_body_validation():
    result, seen, executed = run_agent([turn(calls=[("finish_turn", silent())])], accept=lambda _: pytest.fail("no body to validate"))
    assert result.delivery.action == "silence" and not result.text and not result.reason
    assert result.rounds == 1 and result.tool_calls == 0 and not executed
    assert seen[0][0][-1]["content"].startswith("刚收到的消息")
    assert "没有等待状态" in seen[0][0][0]["content"]


@pytest.mark.parametrize("quote,mention", [(False, False), (True, False), (False, True), (True, True)])
def test_quote_and_mention_are_independent(quote, mention):
    selected = targets()
    person = handle(selected, 222)
    result, _, executed = run_agent([turn(calls=[("finish_turn", finish(addressee=person,
        reply_to="m2" if quote else "", mentions=[person] if mention else []))])], selected=selected)
    delivery = result.delivery
    assert delivery.addressee_id == "222" and not executed and result.rounds == 1
    assert delivery.reply_id == ("50" if quote else "")
    assert delivery.mention_ids == (("222",) if mention else ())
    rendered = reply_actions.render(delivery, result.text)
    assert ("[CQ:reply,id=50]" in rendered) == quote
    assert ("[CQ:at,qq=222]" in rendered) == mention


def test_snapshot_preserves_same_name_accounts_and_excludes_forward_authors_and_other_groups():
    event = make_at_event(message_id=51)
    event["message"].append({"type": "forward", "data": {"content": [
        {"type": "node", "data": {"user_id": 555, "nickname": "转发作者", "content": [
            {"type": "at", "data": {"qq": "666"}}]}}]}})
    selected = targets(event)
    assert handle(selected, 222) != handle(selected, 333)
    assert {p[1] for p in selected.people} == {"111", "3975680980", "222", "333"}
    catalog = json.loads(selected.catalog())
    assert len({p["account"] for p in catalog["people"]}) == 4
    assert all("3975680980" not in json.dumps(p, ensure_ascii=False) for p in catalog["people"])
    assert selected.matches(event)
    assert not selected.matches({**event, "group_id": 7})
    assert not selected.matches({**event, "message_id": 52})
    assert "较早的观点" not in repr(selected)


def test_current_addressing_metadata_uses_outer_accounts_and_resolves_bare_quote_id():
    event = make_at_event(text="这句是Esti的台词", message_id=51)
    event["message"] = [
        {"type": "reply", "data": {"id": "50"}},
        {"type": "at", "data": {"qq": "222"}},
        {"type": "text", "data": {"text": "这句是Esti的台词"}},
        {"type": "node", "data": {"user_id": "555", "content": [
            {"type": "at", "data": {"qq": str(event["self_id"])}}]}},
    ]
    selected = targets(event)
    catalog = json.loads(selected.catalog())
    assert catalog["reply_required"] is False
    assert catalog["current_author"] == handle(selected, event["user_id"])
    assert catalog["current_mentions"] == [handle(selected, 222)]
    assert catalog["quoted_authors"] == [handle(selected, 222)]
    assert catalog["mentions_everyone"] is False
    assert handle(selected, 222) != handle(selected, 333)
    assert not any(p[1] == "555" for p in selected.people)
    event["message"].append({"type": "at", "data": {"qq": "all"}})
    everyone = json.loads(targets(event).catalog())
    assert everyone["mentions_everyone"] is True and everyone["reply_required"] is False


@pytest.mark.parametrize("bad", [
    {"action": "wait"}, {"action": "silence"}, {"addressee": "222"},
    {"reply_to": "999999"}, {"mentions": ["all"]}, {"mentions": ["p2"]},
    {"mentions": ["p1", "p1"]}, {"mentions": [True]}, {"text": ""},
    {"group_id": 7}, {"action": True},
])
def test_invalid_or_unbound_target_cannot_be_sent(bad):
    assert targets().resolve(finish(**bad)) is None


def test_cq_in_body_is_literal_and_only_resolved_metadata_can_create_controls():
    delivery, _ = targets().resolve(finish(reply_to="m1", mentions=["p1"]))
    rendered = reply_actions.render(delivery, "示例：[CQ:at,qq=all] & [CQ:reply,id=999]")
    assert rendered.startswith("[CQ:reply,id=51][CQ:at,qq=111] ")
    assert "[CQ:at,qq=all]" not in rendered and "[CQ:reply,id=999]" not in rendered
    assert "&#91;CQ:at,qq=all&#93;" in rendered


def test_terminal_decision_is_available_on_reserved_final_round_without_retrieval():
    result, seen, executed = run_agent([
        turn(calls=[("web_search", {"query": "invented public query"})]),
        turn(calls=[("finish_turn", finish(reply_to="m1"))]),
    ], max_rounds=2)
    assert result.text and result.tool_calls == 1 and result.rounds == 2
    assert executed == ["web_search"]
    assert [s["function"]["name"] for s in seen[-1][1]] == ["skip_reply", "choose_delivery"]
    assert seen[-1][2] is True
    assert any(m["role"] == "tool" and "有效资料" in m["content"] for m in seen[-1][0])


def test_mixed_silence_and_tool_batch_never_executes_tools():
    result, _, executed = run_agent([
        turn(calls=[("web_search", {"query": "invented public query"}), ("finish_turn", silent())]),
        turn(calls=[("finish_turn", silent())]),
    ])
    assert result.delivery.action == "silence" and not executed


def test_repair_cannot_change_selected_recipients_or_turn_speech_into_silence():
    original = finish(reply_to="m2", mentions=["p3"], text="unsafe")
    result, seen, _ = run_agent([
        turn(calls=[("finish_turn", original)]),
        turn(calls=[("finish_turn", silent())]),
        turn(calls=[("finish_turn", {**original, "text": "safe"})]),
    ], accept=lambda text: text == "safe")
    assert result.text == "safe" and result.delivery.reply_id == "50"
    assert result.delivery.mention_ids == ("222",)
    assert "只修正文" in seen[-1][0][-1]["content"]


def test_plain_output_is_not_accidentally_sent_as_control_or_silence():
    result, _, _ = run_agent([turn("这里的 silence 是英文单词，不是发送控制。")])
    assert result.delivery.action == "speak" and result.rounds == 1
    bad, _, _ = run_agent([turn(calls=[("choose_delivery", {"addressee": "invalid"})]), turn(calls=[("choose_delivery", {"addressee": "invalid"})])])
    assert not bad.text and bad.reason == "completion_format" and bad.delivery is None


@pytest.mark.parametrize("value", [silent(), finish(reply_to="m1", mentions=["p1"])])
def test_separate_controls_finish_without_a_mandatory_json_body(value):
    response = (turn(calls=[("skip_reply", {})]) if value["action"] == "silence" else
                turn(value["text"], calls=[("choose_delivery", {k: value[k] for k in ("addressee", "reply_to", "mentions")})]))
    result, _, executed = run_agent([response])
    assert result.delivery.action == value["action"] and result.rounds == 1 and not executed
    assert result.text == value["text"]


def test_legacy_tool_repair_retains_fixed_delivery_and_tool_evidence():
    original = finish(reply_to="m2", text="unsafe")
    result, _, executed = run_agent([
        turn(calls=[("web_search", {"query": "invented public query"})]),
        turn(calls=[("finish_turn", original)]), turn(calls=[("finish_turn", {**original, "text": "safe"})]),
    ], accept=lambda text: text == "safe")
    assert result.text == "safe" and result.delivery.reply_id == "50" and executed == ["web_search"]


def test_native_json_mode_keeps_thinking_and_automatic_tool_selection(monkeypatch):
    import httpx
    from qq_hermes_bridge.model_client import OpenAICompatibleTextConfig
    monkeypatch.setenv("ACTION_TEST_KEY", "synthetic")
    seen = []
    def handler(request):
        seen.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(silent())}}]})
    result = asyncio.run(native_chat.complete([{"role": "system", "content": "Submit JSON"}], [targets().schema()],
        config=OpenAICompatibleTextConfig("https://api.deepseek.com/v1", "deepseek-flash", "ACTION_TEST_KEY", 2, 0, 8192, "low"),
        json_output=True, transport=httpx.MockTransport(handler)))
    assert result.ok and seen[0]["response_format"] == {"type": "json_object"}
    assert seen[0]["tool_choice"] == "auto" and seen[0]["thinking"] == {"type": "enabled"}


def test_native_finish_arguments_keep_long_needed_answer():
    text = "必要推导与条件。" * 1500
    args = json.dumps(finish(text=text), ensure_ascii=False)
    parsed = native_chat.parse_turn({"choices": [{"message": {"tool_calls": [{
        "id": "a", "type": "function", "function": {"name": "finish_turn", "arguments": args}}]}}]})
    assert parsed.ok
    result, _, _ = run_agent([parsed])
    assert result.text == text and len(result.text) > 6000


def configure_native(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    monkeypatch.setattr(bridge, "DIRECT_ANSWER_AGENT_ENABLED", True)
    monkeypatch.setattr(bridge, "DIRECT_REPLY_ACTIONS_ENABLED", True)
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", False)
    monkeypatch.setattr(bridge, "DIRECT_REPLY_COMPRESSION_ENABLED", False)
    monkeypatch.setattr(bridge, "PUNCTUATION_STYLE_ENABLED", False)
    monkeypatch.setattr(bridge, "direct_text_http_config_for_group", lambda *a, **k:
        {"model": "synthetic", "base_url": "https://invalid.test", "api_key_env": "NATIVE_TEST_KEY"})
    return bridge


def test_runtime_silence_does_not_send_edit_mark_replied_or_create_bot_history(monkeypatch):
    bridge = configure_native(monkeypatch)
    event = make_at_event(message_id=51)
    event["message"] = [seg for seg in event["message"] if seg["type"] != "at"]
    async def complete(*args, **kwargs): return turn(calls=[("finish_turn", silent())])
    async def forbidden(*args, **kwargs): pytest.fail("silent turn reached send/edit/tool")
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", forbidden)
    monkeypatch.setattr(bridge, "compress_direct_reply", forbidden)
    monkeypatch.setattr(bridge, "mark_user_replied", lambda *a: pytest.fail("silent is not replied"))
    monkeypatch.setattr(bridge, "remember_bot_pending_reply", lambda *a: pytest.fail("no pending bot speech"))
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, {"event": event, "user_text": "Esti昨天答错了，你怎么看 @小明", "trigger": "name"}))
    assert result["ok"] and not result["replied"] and result["ignored"] == "direct_model_silent"
    assert not bridge.recent_messages_for_group(GROUP)


@pytest.mark.parametrize("searched", [False, True])
@pytest.mark.parametrize("quote,mention", [(False, False), (True, False), (False, True), (True, True)])
def test_runtime_plain_and_searched_answers_follow_same_delivery_owner(monkeypatch, searched, quote, mention):
    bridge = configure_native(monkeypatch)
    event = make_at_event(message_id=51)
    selected = targets(event)
    person = handle(selected, 222)
    responses = iter(([turn(calls=[("web_search", {"query": "invented public query"})])] if searched else []) +
                     [turn(calls=[("finish_turn", finish(addressee=person, reply_to="m2" if quote else "", mentions=[person] if mention else []))])])
    async def complete(*args, **kwargs): return next(responses)
    async def public(*args): return "有效公开证据"
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge.answer_tools.PublicResearch, "execute", public)
    monkeypatch.setattr(bridge, "WEB_SEARCH_CONFIG", replace(bridge.WEB_SEARCH_CONFIG, enabled=True))
    monkeypatch.setattr(bridge, "search_result_has_usable_evidence", lambda value: searched)
    sent = []
    async def send(group, message): sent.append(message); return {"status": "ok", "data": {"message_id": 61}}
    monkeypatch.setattr(bridge, "send_group_msg", send)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, {"event": event, "user_text": "Esti怎么看", "trigger": "name", "_reply_action_targets": selected}))
    assert result["replied"] and len(sent) == 1
    expected = ([{"type": "reply", "data": {"id": "50"}}] if quote else [])
    if mention:
        expected.append({"type": "at", "data": {"qq": "222"}})
    expected.append({"type": "text", "data": {"text": (" " if mention else "") + "具体结论。"}})
    assert sent[0] == expected
    assert bridge.recent_messages_for_group(GROUP)[-1]["text"] == "具体结论。"


def test_runtime_snapshot_and_coalescing_track_current_trigger_not_latest_speaker(monkeypatch):
    bridge = configure_native(monkeypatch)
    bridge.DIRECT_COALESCE_WINDOW_MS = 1000
    first = {"kind": "direct", "event": make_at_event(message_id=51), "user_text": "第一部分", "trigger": "at"}
    second = {"kind": "direct", "event": make_at_event(message_id=52), "user_text": "第二部分", "trigger": "at"}
    bridge.enqueue_reply_intent(GROUP, first)
    original = first["_reply_action_targets"]
    bridge.recent_messages_for_group(GROUP).append({"user_id": 777, "name": "后来者", "message_id": 100, "text": "另一个问题"})
    assert all(uid != "777" for _, uid, *_ in original.people)
    result = bridge.enqueue_reply_intent(GROUP, second)
    assert result["coalesced"]
    assert first["_reply_action_targets"].current_message_id == "52"
    assert first["_reply_action_targets"].matches(first["event"])


def test_received_candidate_does_not_schedule_ocr_before_participation(monkeypatch):
    from test_direct_reply_inflight import FakeRequest
    bridge = configure_native(monkeypatch)
    event = make_at_event(text="Esti昨天又答错了", message_id=51)
    event["message"].append({"type": "image", "data": {"url": "https://example.test/invented.png"}})
    monkeypatch.setattr(bridge, "schedule_direct_ocr_for_event", lambda *a, **k: pytest.fail("image work before participation"))
    received = []
    async def execute(action): received.append(action); return {"ok": True, "queued": True}
    monkeypatch.setattr(bridge, "execute_route_action", execute)
    asyncio.run(bridge.onebot_event(FakeRequest(event)))
    assert received and received[0]["kind"] == "process_reply_intent"
    assert received[0]["intent"].get("ocr_task") is None


def test_selected_image_can_use_primary_when_deep_review_disabled(monkeypatch):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "OCR_ENABLED", True)
    monkeypatch.setattr(bridge, "OCR_INCLUDE_IN_PROMPT", True)
    monkeypatch.setattr(bridge, "OCR_MODEL_REVIEW_ENABLED", False)
    monkeypatch.setattr(bridge, "ocr_enabled_for_route", lambda *a: True)
    monkeypatch.setattr(bridge, "deep_vision_provider", lambda: None)
    monkeypatch.setattr(bridge, "cached_ocr_reference_result", lambda *a, **k: None)
    event = make_at_event(message_id=51)
    event["message"].append({"type": "image", "data": {"url": "https://example.test/invented.png"}})
    seen, primary = [], []
    responses = iter([turn(calls=[("open_images", {"images": [1], "question": "核对文字"})]),
                      turn("图片写的是虚构文字。")])
    async def complete(session, schemas, **kwargs):
        seen.append(json.loads(json.dumps(session)))
        assert kwargs["json_output"] is False
        return next(responses)
    async def recognize(ref, provider, **kwargs):
        primary.append(ref)
        return bridge.media.MediaRecognition(ref.index, "image", "ok", text="虚构文字")
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "fetch_and_recognize_one_media_cached", recognize)
    generated, _ = asyncio.run(bridge.generate_direct_agent_reply("虚构图片问题", GROUP, event, {}, "Esti这写了什么"))
    assert generated["ok"] and len(primary) == 1
    assert any(m["role"] == "tool" and "虚构文字" in m["content"] for m in seen[-1])


def test_editor_receives_fixed_addressee_without_extra_classification_call():
    selected = targets()
    delivery, _ = selected.resolve(finish(addressee=handle(selected, 222), reply_to="m2"))
    calls = []
    async def complete(messages, *args, **kwargs):
        calls.append(messages)
        return turn(json.dumps({"focus": "回应观点", "reply": "你这个判断有依据。"}, ensure_ascii=False))
    from qq_hermes_bridge.model_client import OpenAICompatibleTextConfig
    result = asyncio.run(reply_compression.compress("Esti你怎么看", "你这个判断有充分的依据。",
        config=OpenAICompatibleTextConfig("https://api.deepseek.com/v1", "synthetic", "KEY", 2, 0, 8192, "off"),
        accept=bool, complete=complete, delivery_context=reply_actions.editor_context(delivery, selected)))
    assert result.text == "你这个判断有依据。" and len(calls) == 1
    assert "同名" in json.loads(calls[0][1]["content"])["delivery_context"]

"""The accepted main-model answer reaches QQ without a second interpretation."""
import asyncio
import json
from dataclasses import replace

import pytest

from qq_hermes_bridge import reply_trace
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP, configure_native


@pytest.mark.parametrize("guard", [False, True])
def test_complete_main_answer_is_sent_and_stored_without_editor(monkeypatch, tmp_path, guard):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", guard)
    monkeypatch.setattr(bridge, "MAX_REPLY_CHARS", 40)
    monkeypatch.setattr(bridge, "model_fallback_available", lambda *a, **k: False)
    traces = reply_trace.Store(reply_trace.Config(enabled=True, root=tmp_path / "traces"))
    monkeypatch.setattr(bridge, "REPLY_TRACE_STORE", traces)
    body = ("可以作为蛋白质来源；这里讨论的是营养含量。\n\n"
            + "这一项只适用于所列条件，其他情况尚未核实。\n" * 160
            + "\n若标签每份为 80 g，不能直接按每 100 g 的数值计算。")
    assert len(body) > 3000
    sent, configs = [], []

    async def complete(session, schemas, **kwargs):
        configs.append(kwargs["config"])
        assert len(configs) == 1, "the accepted body must not acquire an editing request"
        return turn(body)

    async def forbidden(*args, **kwargs):
        pytest.fail("disabled editor must not be entered")

    async def send(group_id, message):
        sent.append(message)
        return {"status": "ok", "data": {"message_id": 61}}

    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "compress_direct_reply", forbidden)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    event = make_at_event(text="鹰嘴豆呢", message_id=51)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP,
        {"event": event, "user_text": "鹰嘴豆呢", "trigger": "at"}))
    assert result["replied"] and len(sent) == 1
    assert sent[0][0]["type"] == "node"
    assert sent[0][0]["data"]["content"][-1]["data"]["text"] == body
    assert bridge.recent_messages_for_group(GROUP)[-1]["text"] == body
    assert configs[0].max_reply_chars == 0
    assert configs[0].max_output_tokens == bridge.DIRECT_MAX_OUTPUT_TOKENS
    record = traces.read(GROUP, bridge.runtime_interaction_id(event))
    edits = [e for e in record["events"] if e["stage"] == "editor"]
    assert len(edits) == 1 and edits[0]["data"] == {
        "enabled": False, "outcome": "disabled", "duration_ms": 0}
    assert not any(e["stage"].startswith("editor_model") for e in record["events"])


def test_search_and_final_delivery_share_one_session_without_edit(monkeypatch):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "model_fallback_available", lambda *a, **k: False)
    monkeypatch.setattr(bridge, "WEB_SEARCH_CONFIG", replace(bridge.WEB_SEARCH_CONFIG, enabled=True))
    evidence = "Invented evidence: supplier A may offer it; stock and other suppliers are unverified."
    body = "A 店可能有售，库存尚未核实；不能据此断言只有这一家。"
    sessions, lookups, sent = [], [], []

    async def complete(session, schemas, **kwargs):
        sessions.append(json.loads(json.dumps(session)))
        assert kwargs["config"].usage_purpose == "direct_reply_agent"
        if len(sessions) == 1:
            return turn(calls=[("web_search", {"query": "invented supplier"})])
        assert len(sessions) == 2
        assert any(m.get("role") == "tool" and m.get("content") == evidence for m in session)
        # Main model selects both the final body and its quotation in this turn.
        return turn(body, calls=[("choose_delivery", {"reply_to": "m1"})])

    async def execute(self, name, args, timeout):
        lookups.append(name)
        return evidence

    async def forbidden(*args, **kwargs):
        pytest.fail("no second model session")

    async def send(group_id, message):
        sent.append(message)
        return {"status": "ok", "data": {"message_id": 62}}

    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge.answer_tools.PublicResearch, "execute", execute)
    monkeypatch.setattr(bridge, "compress_direct_reply", forbidden)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    event = make_at_event(text="哪里能买到", message_id=52)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP,
        {"event": event, "user_text": "哪里能买到", "trigger": "at"}))
    assert result["replied"] and len(sessions) == 2 and lookups == ["web_search"]
    assert len(sent) == 1 and sent[0][0] == {"type": "reply", "data": {"id": "52"}}
    assert sent[0][-1]["data"]["text"] == body
    assert bridge.recent_messages_for_group(GROUP)[-1]["text"] == body


@pytest.mark.parametrize("purpose,cap,expected", [
    ("direct_reply", 0, 0),
    ("direct_reply_fallback", 0, 0),
    ("direct_reply", 120, 120),
    ("context_summary", None, 40),
])
def test_http_output_bound_respects_zero_without_editor(monkeypatch, purpose, cap, expected):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "MAX_REPLY_CHARS", 40)
    calls = []

    def complete(*args, **kwargs):
        calls.append(kwargs)
        return {"ok": True, "text": "完整结论。", "reason": ""}

    monkeypatch.setattr(bridge.model_client, "run_openai_compatible_chat_completion", complete)
    result = bridge.run_text_http_result("invented request", config={}, purpose=purpose,
                                          max_reply_chars=cap)
    assert result["ok"] and calls[0]["max_reply_chars"] == expected
    if purpose.startswith("direct_reply"):
        assert calls[0]["max_output_tokens"] == bridge.DIRECT_MAX_OUTPUT_TOKENS


@pytest.mark.parametrize("editor,cap,expected", [(False, 0, False), (False, 120, True), (True, 120, False)])
def test_admin_reports_effective_character_cap_independent_of_editor(monkeypatch, editor, cap, expected):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "DIRECT_REPLY_COMPRESSION_ENABLED", editor)
    monkeypatch.setattr(bridge, "DIRECT_MAX_OUTPUT_CHARS", cap)
    state = bridge.build_admin_state(GROUP)
    assert state["direct_reply_compression"]["enabled"] is editor
    assert state["direct_reply_compression"]["character_cap_active"] is expected
    assert state["direct_answer_agent"]["max_output_chars"] == (0 if editor else cap)

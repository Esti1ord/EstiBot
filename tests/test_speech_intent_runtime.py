"""Invented runtime integration; all provider and OneBot calls mocked."""
import asyncio
import json

import pytest

from qq_hermes_bridge import speech_intent as si, turn_understanding as tu
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP, configure_native, targets
from test_speech_intent import proposal
from test_speech_intent_agent import FALSE, submit
from test_turn_understanding import proposal as interpretation


@pytest.mark.parametrize("enabled,actual_at,point", [(False, True, True), (True, True, True),
    (True, False, False), (True, True, False)])
def test_runtime_stages_and_real_at_failure_path(monkeypatch, enabled, actual_at, point):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "SPEECH_INTENT_ENABLED", enabled)
    monkeypatch.setattr(bridge, "DIRECT_TURN_UNDERSTANDING_ENABLED", False)
    event = make_at_event(text="虚构聊天", message_id=51)
    if not actual_at:
        event["message"] = [s for s in event["message"] if s["type"] != "at"]
    selected = targets(event)
    responses = ([turn(calls=[(tu.NAME, interpretation(selected))]), submit() if point else submit(FALSE)] if enabled else [])
    if enabled and actual_at and not point:
        responses += [submit(FALSE), submit(FALSE)]
    elif point:
        responses += [turn("虚构群聊发言")]
    replies = iter(responses)
    seen, sent, counts = [], [], []
    async def complete(messages, schemas, **kwargs):
        seen.append({s["function"]["name"] for s in schemas})
        return next(replies)
    async def send(group, message):
        sent.append(message)
        return {"status": "ok", "data": {"message_id": 61}}
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    monkeypatch.setattr(bridge, "increment_runtime_counter", lambda name, *a: counts.append(name))
    outcome = asyncio.run(bridge.process_direct_reply_intent(GROUP, {"event": event,
        "user_text": "虚构聊天", "trigger": "at" if actual_at else "name", "_reply_action_targets": selected}))
    assert len(seen) == len(responses)
    if enabled:
        assert tu.NAME in seen[0] and seen[1] == {si.NAME}
    else:
        assert si.NAME not in seen[0] and tu.NAME not in seen[0]
    if not actual_at:
        assert not sent and not outcome["replied"]
        assert counts.count("speech_intent_silence") == 1
    else:
        assert len(sent) == 1
        if point:
            assert outcome["replied"]
            assert "虚构群聊发言" in json.dumps(sent, ensure_ascii=False)
        else:
            assert "虚构群聊发言" not in json.dumps(sent, ensure_ascii=False)
        assert "speech_intent_silence" not in counts


def test_runtime_epoch_revocation_suppresses_real_at_failure_reply(monkeypatch):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "SPEECH_INTENT_ENABLED", True)
    event = make_at_event(text="虚构聊天", message_id=51)
    captured = []
    async def run(*args, **kwargs):
        state = kwargs["speech_intent"]
        understanding = kwargs["understanding"]
        assert state.targets is understanding.targets
        assert state.available() and understanding.available()
        bridge._reply_trace_epochs[GROUP] = bridge._reply_trace_epochs.get(GROUP, 0) + 1
        assert not state.available() and not understanding.available()
        captured.append(True)
        return bridge.answer_agent.Answer(reason="speech_intent_source_changed")
    async def forbidden(*args, **kwargs):
        pytest.fail("revoked source cannot send")
    monkeypatch.setattr(bridge.answer_agent, "run", run)
    monkeypatch.setattr(bridge, "send_group_msg", forbidden)
    outcome = asyncio.run(bridge.process_direct_reply_intent(GROUP, {"event": event,
        "user_text": "虚构聊天", "trigger": "at"}))
    assert captured and not outcome["replied"]


@pytest.mark.parametrize("agent,actions,enabled", [(True, True, True), (True, False, True),
    (False, True, True), (True, True, False)])
def test_admin_state_exposes_effective_dependencies_and_safe_counts(monkeypatch, agent, actions, enabled):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "SPEECH_INTENT_ENABLED", enabled)
    monkeypatch.setattr(bridge, "DIRECT_TURN_UNDERSTANDING_ENABLED", False)
    monkeypatch.setattr(bridge, "DIRECT_ANSWER_AGENT_ENABLED", agent)
    monkeypatch.setattr(bridge, "DIRECT_REPLY_ACTIONS_ENABLED", actions)
    monkeypatch.setitem(bridge._runtime_counters, "speech_intent_silence", 3)
    status = bridge.build_admin_state(GROUP)
    assert status["speech_intent"] == {"enabled": enabled, "active": agent and actions and enabled,
        "eligible": agent and actions and enabled, "fallback_only": False,
        "request_local": True, "shared_budget": True, "silence_count": 3}
    assert status["direct_turn_understanding"]["active"] == (agent and actions and enabled)

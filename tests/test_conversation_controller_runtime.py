"""Full native queue path with invented traffic and mocked model/send I/O."""
import asyncio
from copy import deepcopy
from datetime import datetime

import pytest

from qq_hermes_bridge import conversation_controller as cc, native_chat
from test_answer_agent import turn
from test_conversation_controller import submit
from test_conversation_view_runtime import configure as configure_view
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP


def configure(monkeypatch):
    bridge = configure_view(monkeypatch)
    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 10, 1, 12, tzinfo=tz)
    monkeypatch.setattr(bridge, "datetime", FixedDateTime)
    monkeypatch.setattr(bridge, "CONVERSATION_CONTROLLER_ENABLED", True)
    monkeypatch.setattr(bridge, "CONVERSATION_CANDIDATE_STAGE", "")
    monkeypatch.setattr(bridge, "SPEECH_INTENT_ENABLED", False)
    monkeypatch.setattr(bridge, "SPEECH_GATE_ENABLED", False)
    monkeypatch.setattr(bridge, "DIRECT_TURN_UNDERSTANDING_ENABLED", False)
    return bridge


def test_native_two_rounds_one_send_without_f5_or_auxiliary_model(monkeypatch):
    bridge = configure(monkeypatch)
    seen, sent = [], []
    replies = iter([submit(), turn("两点出发。")])
    async def complete(messages, tools, **kwargs):
        seen.append(deepcopy(messages))
        return next(replies)
    async def send(group, message):
        sent.append(message)
        return {"status": "ok", "data": {"message_id": 61}}
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, {
        "event": make_at_event(message_id=51), "user_text": "Esti怎么看", "trigger": "at"}))
    assert result["replied"] and len(sent) == 1 and len(seen) == 2
    assert cc.POLICY in seen[0][0]["content"]
    assert "submit_turn_understanding" not in str(seen)


@pytest.mark.parametrize("disabled", ["switch", "view", "empty_scope", "outside", "renderer", "budget_fallback"])
def test_ineligible_model_inputs_and_schemas_match_legacy_byte_for_byte(monkeypatch, disabled):
    bridge = configure(monkeypatch)
    event = make_at_event(message_id=51)
    if disabled == "switch":
        monkeypatch.setattr(bridge, "CONVERSATION_CONTROLLER_ENABLED", False)
    elif disabled == "view":
        monkeypatch.setattr(bridge, "CONVERSATION_VIEW_ENABLED", False)
    elif disabled == "empty_scope":
        monkeypatch.setattr(bridge, "CONVERSATION_VIEW_TEST_GROUP_ID", None)
    elif disabled == "outside":
        monkeypatch.setattr(bridge, "CONVERSATION_VIEW_TEST_GROUP_ID", GROUP + 1)
    elif disabled == "renderer":
        monkeypatch.setattr(bridge, "PROMPT_RENDERER", "social_v2")
    elif disabled == "budget_fallback":
        # Exhaust projection headroom too; fallback must still select the exact
        # legacy loop, without a second controller or narrower source set.
        monkeypatch.setattr(bridge.conversation_view, "VIEW_WRAPPER_HEADROOM_CHARS", 0)
        monkeypatch.setattr(bridge, "CONVERSATION_VIEW_ENABLED", False)
        baseline = bridge.build_prompt(event, "怎么看")
        monkeypatch.setattr(bridge, "DIRECT_PROMPT_TOTAL_BUDGET_CHARS", len(baseline) + 100)
        monkeypatch.setattr(bridge, "CONVERSATION_VIEW_ENABLED", True)
    seen = []
    async def complete(messages, tools, **kwargs):
        seen.append((deepcopy(messages), deepcopy(tools)))
        return turn("保持原行为。")
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    prompt = bridge.build_prompt(event, "怎么看")
    if disabled == "budget_fallback":
        assert not prompt.view_refs
    asyncio.run(bridge.generate_direct_agent_reply(prompt, GROUP, event, {}, "怎么看"))
    monkeypatch.setattr(bridge, "CONVERSATION_CONTROLLER_ENABLED", False)
    asyncio.run(bridge.generate_direct_agent_reply(prompt, GROUP, event, {}, "怎么看"))
    assert seen[0] == seen[1] and cc.POLICY not in str(seen)


@pytest.mark.parametrize("naturalness", [False, True])
def test_host_refs_survive_prompt_copy_and_naturalness_attachment(monkeypatch, naturalness):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", naturalness)
    prompt = bridge.build_prompt(make_at_event(message_id=51), "怎么看")
    assert prompt.view_refs and deepcopy(prompt).view_refs == prompt.view_refs
    assert prompt.view_sources and deepcopy(prompt).view_sources == prompt.view_sources
    assert "s1" not in repr(prompt)


@pytest.mark.parametrize("failure", [False, True])
def test_optional_silence_is_distinct_from_protocol_failure(monkeypatch, failure):
    bridge = configure(monkeypatch)
    event = make_at_event(message_id=51)
    event["message"] = [s for s in event["message"] if s["type"] != "at"]
    async def complete(*a, **kw):
        return turn("越过计划") if failure else turn(calls=[("skip_reply", {})])
    async def forbidden(*a, **kw):
        pytest.fail("optional failure/silence must not send or edit")
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", forbidden)
    monkeypatch.setattr(bridge, "compress_direct_reply", forbidden)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, {
        "event": event, "user_text": "Esti怎么看", "trigger": "name"}))
    assert not result["replied"]
    assert result["ignored"] == ("direct_participation_undecided" if failure else "direct_model_silent")
    assert result["ok"] != failure


@pytest.mark.parametrize("phase", ["model", "wait", "quote_retry"])
@pytest.mark.parametrize("change", ["epoch", "switch", "permission", "recall"])
def test_revoke_during_model_rate_wait_and_quote_retry_cancels(monkeypatch, phase, change):
    bridge = configure(monkeypatch)
    event = make_at_event(message_id=51)
    queued = {"event": event, "user_text": "Esti怎么看", "trigger": "at"}
    called, sent = [], []
    def revoke():
        if change == "epoch":
            bridge._reply_trace_epochs[GROUP] = bridge._reply_trace_epochs.get(GROUP, 0) + 1
        elif change == "switch":
            bridge.CONVERSATION_CONTROLLER_ENABLED = False
        elif change == "permission":
            monkeypatch.setattr(bridge, "is_allowed_group", lambda _: False)
        else:
            queued["_trigger_recalled"] = True
    async def complete(*a, **kw):
        called.append(True)
        if phase == "model":
            revoke()
        if len(called) == 1:
            value = {"turn_plan": {"point": "说一句", "focus_refs": ["current"]}}
            if phase == "quote_retry":
                value["reply_to"] = "51"
            return turn(calls=[("choose_delivery", value)])
        return turn("两点出发。")
    async def send(group, message):
        sent.append(message)
        if phase == "quote_retry":
            revoke()
            return {"status": "failed", "retcode": 1200, "message": "reply message not found"}
        pytest.fail("revoked turn reached transport")
    async def wait(_):
        revoke()
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    if phase == "wait":
        monkeypatch.setattr(bridge, "MIN_SECONDS_BETWEEN_REPLIES", 30)
        monkeypatch.setitem(bridge._last_reply_at_by_group, GROUP, bridge.time.time())
        monkeypatch.setattr(bridge.asyncio, "sleep", wait)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, queued))
    assert not result["replied"]
    assert len(sent) == (phase == "quote_retry")
    assert len(called) == (1 if phase == "model" else 2)


def test_true_at_transport_failure_retains_existing_bounded_failure_notice(monkeypatch):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, "model_fallback_available", lambda *a, **k: False)
    sent = []
    async def complete(*a, **kw):
        return native_chat.Turn(False, reason="transport_error")
    async def send(group, message):
        sent.append(message)
        return {"status": "ok", "data": {"message_id": 61}}
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, {
        "event": make_at_event(message_id=51), "user_text": "怎么看", "trigger": "at"}))
    assert result["generation_failed"] and len(sent) == 1

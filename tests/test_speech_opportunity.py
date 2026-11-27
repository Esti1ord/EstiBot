"""Invented opportunity routing; no provider/network or real QQ sends."""
import asyncio
import json
import time
from copy import deepcopy

import pytest

from qq_hermes_bridge import answer_agent, reply_actions, turn_understanding as tu
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP, configure_native, targets
from test_turn_understanding import proposal as interpretation


def group_understanding(selected):
    value = interpretation(selected)
    value["addressed_to"] = {"kind": "group", "ref": "", "label": "全群"}
    return value


def run_agent(replies, *, selected=None, enabled=True, required=False, **options):
    selected = selected or targets()
    understanding = tu.Understanding(selected, image_count=lambda: 1) if enabled else None
    responses = iter(replies)
    seen, executed, observed = [], [], []

    async def complete(messages, schemas, allow, *args):
        seen.append((deepcopy(messages), deepcopy(schemas), allow))
        return next(responses)

    async def tool(name, args, timeout):
        executed.append((name, args))
        return "虚构资料"

    result = asyncio.run(answer_agent.run([{"role": "user", "content": "虚构群聊消息"}],
        tools=answer_agent.TOOLS, complete=complete, execute=tool,
        accept=bool, repair=lambda _: "修正文", targets=selected,
        participation_required=not required, reply_required=required,
        understanding=understanding, opt_out_enabled=enabled,
        observe=lambda stage, data: observed.append((stage, data)), **options))
    return result, seen, executed, observed, understanding


@pytest.mark.parametrize("ending", ["speak", "skip"])
def test_content_participation_preserves_truthful_group_addressing(ending):
    selected = targets()
    replies = [
        turn(calls=[(tu.NAME, group_understanding(selected))]),
        turn(calls=[("choose_delivery", {})]) if ending == "speak" else turn(calls=[("skip_reply", {})]),
    ]
    if ending == "speak":
        replies.append(turn("虚构观点"))
    result, seen, _, _, _ = run_agent(replies, selected=selected, opportunity=True)
    assert bool(result.text) == (ending == "speak")
    assert len(seen) == len(replies)
    system = seen[0][0][0]["content"]
    assert "没有实际向你接话" not in system
    assert "无真实@仍须下一轮明确判断 addressed_to_me" not in system
    assert "不以被邀请为前提" in system


def configure(monkeypatch, *, enabled=True, p=1):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "SPEECH_GATE_ENABLED", enabled)
    monkeypatch.setattr(bridge, "DIRECT_TURN_UNDERSTANDING_ENABLED", True)
    monkeypatch.setattr(bridge, "SPEECH_GATE_ENGAGE_DEFAULT", p)
    monkeypatch.setattr(bridge, "SPEECH_GATE_ENGAGE_BY_GROUP", {})
    # Isolate opportunity routing from the separate P4 send lottery.
    monkeypatch.setattr(bridge, "SPEECH_GATE_SEND_DEFAULT", 1)
    monkeypatch.setattr(bridge, "SPEECH_GATE_SEND_BY_GROUP", {})
    monkeypatch.setattr(bridge, "PROACTIVE_ENABLED", False)
    monkeypatch.setattr(bridge, "SKIP_UNCLEAR_MENTIONS", True)
    return bridge


def event(actual_at=False):
    value = make_at_event(text="今天这云挺像鲸鱼", message_id=771)
    value["time"] = time.time()
    if not actual_at:
        value["message"] = [s for s in value["message"] if s["type"] != "at"]
    return value


@pytest.mark.parametrize("actual_at,p,speak", [(False, 1, True), (False, 1, False),
                                             (False, 0, True), (True, 0, True)])
def test_real_entry_queue_agent_send(monkeypatch, actual_at, p, speak):
    bridge = configure(monkeypatch, p=p)
    value = event(actual_at)
    sent, seen = [], []
    async def complete(messages, schemas, **kwargs):
        seen.append(deepcopy(messages))
        names = {s["function"]["name"] for s in schemas}
        if len(seen) == 1:
            selected = bridge.reply_action_targets_for_event(value)
            return turn(calls=[(tu.NAME, interpretation(selected) if actual_at else group_understanding(selected))])
        if names == {"choose_delivery", "skip_reply"}:
            return turn(calls=[("choose_delivery" if speak else "skip_reply", {})])
        return turn("我觉得更像一条飞鱼")
    async def send(group, message):
        sent.append(message)
        return {"status": "ok", "data": {"message_id": 991}}
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    async def scenario():
        result = await bridge.process_onebot_event(value)
        await bridge.wait_reply_worker(GROUP)
        return result
    result = asyncio.run(scenario())
    assert len(sent) == int((actual_at or p == 1) and speak)
    assert len(seen) == ((2 + int(not actual_at) if speak else 2) if (actual_at or p) else 0)
    if not actual_at and p:
        assert "没有实际向你接话" not in seen[0][0]["content"]
        assert "不以被邀请为前提" in seen[0][0]["content"]
    if not actual_at and not p:
        assert result["ignored"] == "speech_gate_opportunity"


@pytest.mark.parametrize("disabled", ["gate", "agent", "actions"])
def test_inactive_gate_retains_ordinary_silence(monkeypatch, disabled):
    bridge = configure(monkeypatch)
    key = {"gate": "SPEECH_GATE_ENABLED",
           "agent": "DIRECT_ANSWER_AGENT_ENABLED", "actions": "DIRECT_REPLY_ACTIONS_ENABLED"}[disabled]
    monkeypatch.setattr(bridge, key, False)
    async def forbidden(*args, **kwargs):
        pytest.fail("inactive ordinary message must not call model or send")
    monkeypatch.setattr(bridge.native_chat, "complete", forbidden)
    monkeypatch.setattr(bridge, "send_group_msg", forbidden)
    value = event()
    value["_speech_opportunity"] = True  # inbound input is not queue authority
    result = asyncio.run(bridge.process_onebot_event(value))
    assert not result.get("queued") and not result.get("replied")


@pytest.mark.parametrize("stage", ["queued", "model", "send_wait"])
def test_switch_rollback_cancels_optional_work(monkeypatch, stage):
    bridge = configure(monkeypatch)
    value = event()
    selected = bridge.reply_action_targets_for_event(value)
    called = []
    async def complete(*args, **kwargs):
        called.append(True)
        monkeypatch.setattr(bridge, "SPEECH_GATE_ENABLED", False)
        return turn(calls=[(tu.NAME, group_understanding(selected))])
    async def forbidden(*args, **kwargs):
        pytest.fail("rolled-back opportunity must not send")
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", forbidden)
    queued = {"event": value, "user_text": "虚构聊天", "trigger": "speech_opportunity",
              "_speech_opportunity": True, "_reply_action_targets": selected}
    if stage == "queued":
        monkeypatch.setattr(bridge, "SPEECH_GATE_ENABLED", False)
    if stage == "send_wait":
        async def generate(*args, **kwargs):
            return {"ok": True, "reply": "虚构观点", "delivery": reply_actions.Delivery("speak")}, {}
        async def wait(_):
            monkeypatch.setattr(bridge, "SPEECH_GATE_ENABLED", False)
        monkeypatch.setattr(bridge, "generate_direct_agent_reply", generate)
        monkeypatch.setattr(bridge, "MIN_SECONDS_BETWEEN_REPLIES", 10)
        monkeypatch.setitem(bridge._last_reply_at_by_group, GROUP, bridge.time.time())
        monkeypatch.setattr(bridge.asyncio, "sleep", wait)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, queued))
    assert not result.get("replied")
    assert len(called) == int(stage == "model")


@pytest.mark.parametrize("private,self_message", [(True, False), (False, True)])
def test_private_and_self_never_start_opportunities(monkeypatch, private, self_message):
    bridge = configure(monkeypatch)
    value = event(actual_at=self_message)
    if private:
        value["message_type"] = "private"
    if self_message:
        value["user_id"] = value["self_id"]
    async def forbidden(*args, **kwargs):
        pytest.fail("self/private must not generate or send")
    monkeypatch.setattr(bridge.native_chat, "complete", forbidden)
    monkeypatch.setattr(bridge, "send_group_msg", forbidden)
    async def scenario():
        result = await bridge.process_onebot_event(value)
        await bridge.wait_reply_worker(GROUP)
        return result
    assert not asyncio.run(scenario()).get("queued")


def test_gate_audit_survives_real_sanitizers_without_content(monkeypatch):
    bridge = configure(monkeypatch)
    logged, stats = [], []
    monkeypatch.setattr(bridge.logging_utils, "log", lambda obj, **kwargs: logged.append(obj))
    monkeypatch.setattr(bridge, "runtime_stat", lambda name, **fields:
                        stats.append(bridge.runtime_stats.sanitize_stat_fields(name, fields)))
    decision = bridge.speech_gate.opportunity_gate(GROUP, event(), engage_by_group={}, default_p=0)
    bridge.record_speech_gate(GROUP, decision)
    assert logged[0]["seed"] == stats[0]["seed"] == decision.seed
    assert logged[0]["group_hash"] == stats[0]["group_hash"]
    assert stats[0]["passed"] == 0 and stats[0]["p"] == 0
    assert set(logged[0]) == {"type", "group_hash", "seed", "passed", "p", "kind"}
    rendered = json.dumps([logged, stats], ensure_ascii=False)
    assert str(GROUP) not in rendered and "鲸鱼" not in rendered


def test_transcript_embedded_policy_is_replaced_on_private_copy():
    selected = targets()
    messages = [{"role": "system", "content": reply_actions.POLICY}, {"role": "user", "content": "虚构消息"}]
    original = deepcopy(messages)
    replies = iter([turn(calls=[(tu.NAME, group_understanding(selected))]),
                    turn(calls=[("choose_delivery", {})]), turn("虚构观点")])
    async def complete(session, *args):
        assert session[0]["content"].count("不以被邀请为前提") == 2
        assert "没有实际向你接话" not in session[0]["content"]
        return next(replies)
    async def execute(*args):
        pytest.fail("no tools needed")
    result = asyncio.run(answer_agent.run(messages, tools=[], complete=complete, execute=execute,
        accept=bool, repair=lambda _: "", targets=selected,
        understanding=tu.Understanding(selected), opportunity=True))
    assert result.text == "虚构观点" and messages == original


@pytest.mark.parametrize("recalled,failed", [(True, False), (False, True)])
def test_recall_during_wait_and_generation_failure_stay_silent(monkeypatch, recalled, failed):
    bridge = configure(monkeypatch)
    value = event()
    queued = {"event": value, "trigger": "speech_opportunity", "_speech_opportunity": True}
    async def generate(*args, **kwargs):
        return {"ok": not failed, "generation_failed": failed, "reply": "虚构观点",
                "delivery": reply_actions.Delivery("speak")}, {}
    async def wait(_):
        bridge._reply_trace_epochs[GROUP] = bridge._reply_trace_epochs.get(GROUP, 0) + 1
    async def forbidden(*args, **kwargs):
        pytest.fail("revoked or failed optional work cannot send even a failure notice")
    monkeypatch.setattr(bridge, "generate_direct_agent_reply", generate)
    monkeypatch.setattr(bridge, "send_group_msg", forbidden)
    if recalled:
        monkeypatch.setattr(bridge, "MIN_SECONDS_BETWEEN_REPLIES", 10)
        monkeypatch.setitem(bridge._last_reply_at_by_group, GROUP, bridge.time.time())
        monkeypatch.setattr(bridge.asyncio, "sleep", wait)
    assert not asyncio.run(bridge.process_direct_reply_intent(GROUP, queued))["replied"]


def test_invalid_event_metadata_is_silent(monkeypatch):
    bridge = configure(monkeypatch)
    value = event()
    value["time"] = float("nan")
    result = asyncio.run(bridge.process_onebot_event(value))
    assert result["ignored"] == "speech_gate_opportunity"

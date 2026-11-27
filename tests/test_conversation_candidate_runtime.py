"""Candidate stages through the actual scoped queue; all model/send I/O mocked."""
import asyncio
import json
from copy import deepcopy

import pytest

from qq_hermes_bridge import conversation_candidate as candidate
from qq_hermes_bridge.conversation_expression import HANDOFF, LANGUAGE
from test_conversation_controller_runtime import configure
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP
from test_answer_agent import turn


def scenario(monkeypatch, stage, *, outside=False, delta=False, dense=False):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, "CONVERSATION_CANDIDATE_STAGE", stage)
    if dense:
        bridge.recent_messages_for_group(GROUP).extend(
            {"message_id": str(1000 + i), "user_id": 222, "name": "甲",
             "text": f"已有条件{i}：" + "虚构的背景条件。" * 25} for i in range(100))
    if outside:
        monkeypatch.setattr(bridge, "CONVERSATION_VIEW_TEST_GROUP_ID", GROUP + 1)
    calls, sent, events = [], [], []
    plan_done = False
    if delta:
        arrivals = iter(["新的虚构条件：改去北馆。"])
        monkeypatch.setattr(bridge.chat_arrivals.Reader, "collect", lambda *a, **k: next(arrivals))

    async def complete(messages, schemas, **kwargs):
        nonlocal plan_done
        purpose = kwargs["config"].usage_purpose
        calls.append((purpose, deepcopy(messages)))
        direct_count = sum(p == "direct_reply_agent" for p, _ in calls)
        if not outside and (not plan_done or (delta and direct_count == 3)):
            plan_done = True
            return turn(calls=[("choose_delivery", {"turn_plan": {"point": "只谈已有信息。",
                "focus_refs": ["current"], "unresolved": [], "action": "answer",
                "addressee": {"kind": "group", "ref": ""}}})])
        return turn("根据新条件的正文。" if delta and direct_count == 4 else "虚构的完整正文。")

    async def send(group, message):
        sent.append(message)
        return {"status": "ok", "data": {"message_id": 61}}

    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    monkeypatch.setattr(bridge, "trace_reply_event", lambda event, stage, **data: events.append((stage, data)))
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, {
        "event": make_at_event(message_id=51), "user_text": "Esti怎么看", "trigger": "at"}))
    return result, calls, sent, events


@pytest.mark.parametrize("stage", candidate.STAGES)
def test_each_stage_uses_one_loop_and_one_send(monkeypatch, stage):
    result, calls, sent, events = scenario(monkeypatch, stage)
    assert result["replied"] and len(sent) == 1
    model = [m for p, m in calls if p == "direct_reply_agent"]
    assert len(model) == 2
    body = "\n".join(m.get("content", "") for m in model[-1])
    assert (HANDOFF in body) == (stage != "participation")
    assert (LANGUAGE in body) == (stage not in ("participation", "context"))


def test_dense_history_enters_context_controller_and_sends_once(monkeypatch):
    result, calls, sent, events = scenario(monkeypatch, "context", dense=True)
    assert result["replied"] and len(sent) == 1
    model = [m for p, m in calls if p == "direct_reply_agent"]
    assert len(model) == 2
    assert 0 < sum(len(m.get("content", "")) for m in model[0]) < 100000
    assert all(f"#{i} " in str(model[0]) for i in range(1, 100))
    assert HANDOFF in "\n".join(m.get("content", "") for m in model[-1])
    assert any(stage == "controller_plan" for stage, _ in events)


def test_final_delta_replans_and_sends_only_new_body(monkeypatch):
    result, calls, sent, events = scenario(monkeypatch, "continuity", delta=True)
    assert result["replied"] and len(sent) == 1
    assert [p for p, _ in calls] == ["direct_reply_agent"] * 4
    assert "根据新条件的正文。" in json.dumps(sent, ensure_ascii=False)
    assert "虚构的完整正文。" not in json.dumps(sent, ensure_ascii=False)


@pytest.mark.parametrize("stage", candidate.STAGES)
def test_candidate_stage_cannot_activate_outside_single_group(monkeypatch, stage):
    result, calls, sent, _ = scenario(monkeypatch, stage, outside=True)
    assert result["replied"] and len(sent) == 1
    assert HANDOFF not in "\n".join(m.get("content", "") for _, messages in calls for m in messages)


@pytest.mark.parametrize("value", ["unknown", " release", "release", "unedited", None, 1, True, [], {}])
def test_invalid_stage_never_activates_candidate(value):
    assert candidate.parse_stage(value) == ""


def test_suppressed_send_still_records_wait_measurement_without_sending(monkeypatch):
    bridge = configure(monkeypatch)
    stats = []
    monkeypatch.setattr(bridge, "emit_perf_stat", lambda name, **fields: stats.append((name, fields)))
    monkeypatch.setattr(bridge, "MIN_SECONDS_BETWEEN_REPLIES", 0)
    before = bridge._last_reply_at_by_group.get(GROUP)
    async def forbidden(*args, **kwargs):
        pytest.fail("suppressed source must not send")
    monkeypatch.setattr(bridge, "send_group_msg", forbidden)
    data, suppressed = asyncio.run(bridge.send_group_msg_rate_limited(GROUP, "private body",
        before_send=lambda: "controller_source_changed"))
    assert suppressed and data == {"ok": True, "suppressed_reason": "controller_source_changed"}
    assert bridge._last_reply_at_by_group.get(GROUP) == before
    assert len(stats) == 1 and "rate_limit_wait_ms" in stats[0][1]
    assert stats[0][1]["ok"] is False
    assert stats[0][1]["suppressed_before_send"] is True
    assert stats[0][1]["suppressed_duplicate"] is False
    assert "private body" not in str(stats)

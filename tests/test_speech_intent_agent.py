"""Invented model turns test orchestration, not human semantic quality."""
import asyncio
from copy import deepcopy
from dataclasses import replace

import pytest

from qq_hermes_bridge import answer_agent, native_chat, speech_intent as si, turn_understanding as tu
from test_answer_agent import turn
from test_speech_intent import targets, proposal
from test_turn_understanding import proposal as interpretation

FALSE = {"anchor": "current", "has_point": False}


def submit(value=None):
    return turn(calls=[(si.NAME, proposal() if value is None else value)])


def understand(selected=None):
    return turn(calls=[(tu.NAME, interpretation(selected or targets()))])


def run(replies, *, required=False, enabled=True, state=None, understanding=None,
        complete_hook=None, execute_hook=None, **options):
    selected = targets()
    state = state or si.SpeechIntent(selected)
    understanding = understanding or tu.Understanding(selected)
    seen, executed, observed = [], [], []
    replies = iter(replies)

    async def complete(messages, schemas, allowed, timeout, tokens):
        seen.append((deepcopy(messages), deepcopy(schemas), allowed, tokens))
        if complete_hook:
            complete_hook(len(seen))
        return next(replies)

    async def execute(*args):
        executed.append(args)
        if execute_hook:
            execute_hook()
        return "虚构的工具资料"

    result = asyncio.run(answer_agent.run([{"role": "user", "content": "虚构群聊"}],
        tools=answer_agent.TOOLS, complete=complete, execute=execute, accept=bool,
        repair=lambda _: "修正文", targets=selected, reply_required=required,
        participation_required=True, understanding=understanding if enabled else None,
        speech_intent=state if enabled else None,
        observe=lambda stage, data: observed.append((stage, data)), **options))
    return result, seen, executed, observed, state


def names(request):
    return {s["function"]["name"] for s in request[1]}


def test_order_and_point_feedback():
    result, seen, executed, observed, _ = run([understand(), submit(),
        turn("虚构结论", calls=[("choose_delivery", {"addressed_to_me": True})])])
    assert result.text == "虚构结论" and result.rounds == 3 and not executed
    assert si.NAME not in names(seen[0])
    assert names(seen[1]) == {si.NAME}
    assert {si.NAME, "choose_delivery", "skip_reply"} <= names(seen[2])
    assert any("本轮要点：" + proposal()["point"] in m.get("content", "") for m in seen[2][0])
    assert [(s, d) for s, d in observed if s == "speech_intent"] == [
        ("speech_intent", {"round": 2, "has_point": True, "stance": "answer"})]


def test_ordinary_no_point_is_immediate_successful_silence():
    result, seen, executed, observed, _ = run([understand(), submit(FALSE)])
    assert result.reason == "silence_no_point" and result.delivery.action == "silence"
    assert not result.text and not executed and len(seen) == 2
    assert ("speech_intent_silence", {"round": 2}) in observed


def test_real_at_false_revises_to_group_banter_without_answering_sender():
    value = proposal(point="接着群里刚才的梗开玩笑。", stance="banter", target="group", evidence=[])
    result, seen, _, _, state = run([understand(), submit(FALSE), submit(value), turn("这梗我先接了")], required=True)
    assert result.text == "这梗我先接了" and state.target == "group" and state.stance == "banter"
    assert names(seen[2]) == {si.NAME} and "skip_reply" not in names(seen[3])
    feedback = seen[2][0][-1]["content"]
    assert "必须发言" in feedback and "不限定话题、对象或立场" in feedback
    assert all("有正文就承接正文" not in m.get("content", "") for m in seen[0][0])


def test_repeated_real_at_false_exhausts_without_silence_or_extra_quota():
    result, seen, _, _, _ = run([understand(), submit(FALSE), submit(FALSE), submit(FALSE)], required=True)
    assert result.reason == "speech_intent_required" and not result.text
    assert result.delivery is None and len(seen) == 4


@pytest.mark.parametrize("bad", [
    turn("提前正文"), turn(calls=[("skip_reply", {})]),
    turn("提前正文", calls=[("choose_delivery", {"addressed_to_me": True})]),
    turn(calls=[("open_images", {"images": [1], "question": "不执行"})]),
    turn("混合正文", calls=[(si.NAME, proposal())]),
    turn(calls=[(si.NAME, proposal()), ("skip_reply", {})]),
    turn(calls=[(si.NAME, proposal())], truncated=True),
    submit({"anchor": "current", "has_point": True}),
])
def test_pending_stage_rejects_body_controls_tools_and_repairs(bad):
    result, seen, executed, observed, _ = run([understand(), bad, submit(),
        turn("正文", calls=[("choose_delivery", {"addressed_to_me": True})])])
    assert result.text == "正文" and not executed and len(seen) == 4
    assert any(s == "speech_intent_invalid" for s, _ in observed)


def test_intent_cannot_precede_understanding():
    result, _, _, observed, _ = run([submit(), understand(), submit(FALSE)])
    assert result.reason == "silence_no_point"
    assert any(s == "understanding_invalid" for s, _ in observed)


def test_invalid_revisions_never_reuse_previous_draft():
    result, _, _, _, _ = run([understand(), submit(), turn("旧正文", truncated=True),
        submit({"anchor": "current"}), submit({"anchor": "current"}), submit({"anchor": "current"})], required=True)
    assert result.reason == "speech_intent_invalid" and not result.text


def test_understanding_revision_requires_new_intent():
    result, seen, _, _, _ = run([understand(), submit(), understand(), submit(FALSE)])
    assert result.reason == "silence_no_point" and names(seen[3]) == {si.NAME}


def test_new_tool_evidence_refreshes_both_states():
    value = proposal(evidence=[{"kind": "observation", "ref": "o1"}])
    result, seen, executed, _, state = run([understand(), submit(),
        turn(calls=[("query_history", {"mode": "stats"})]), understand(), submit(value),
        turn("核对后的正文", calls=[("choose_delivery", {"addressed_to_me": True})])])
    assert result.text and len(executed) == 1 and state.observations == {"o1"}
    assert si.NAME not in names(seen[3]) and names(seen[4]) == {si.NAME}


@pytest.mark.parametrize("when", ["before", "model", "tool"])
def test_source_revocation(when):
    live = [when != "before"]
    state = si.SpeechIntent(targets(), available=lambda: live[0])
    def revoke(*_): live[0] = False
    result, seen, _, _, _ = run(
        [turn(calls=[("query_history", {"mode": "stats"})])] if when == "tool" else [understand()],
        state=state, complete_hook=revoke if when == "model" else None,
        execute_hook=revoke if when == "tool" else None)
    assert result.reason == "speech_intent_source_changed" and not result.text
    assert len(seen) == (0 if when == "before" else 1)


def test_source_mismatch_rejects_without_model_request():
    result, seen, _, _, _ = run([], state=si.SpeechIntent(replace(targets(), group_id=202)))
    assert result.reason == "speech_intent_source_mismatch" and not seen


def test_intent_creates_understanding_if_caller_omits_it():
    seen = []
    async def complete(messages, schemas, *args):
        seen.extend(s["function"]["name"] for s in schemas)
        return native_chat.Turn(False, reason="transport_error")
    result = asyncio.run(answer_agent.run([], tools=[], complete=complete, execute=None,
        accept=bool, repair=str, targets=targets(), speech_intent=si.SpeechIntent(targets())))
    assert tu.NAME in seen and si.NAME not in seen and result.reason == "transport_error"


def test_empty_repair_cannot_bypass_pending_intent():
    result, seen, _, _, _ = run([understand(), native_chat.Turn(False, reason="empty_answer"),
        submit(), turn("正文")], required=True)
    assert result.text and names(seen[2]) == {si.NAME} and seen[2][2]


def test_low_budget_wrapup_still_requires_intent():
    result, seen, _, _, _ = run([understand(), submit(), turn("正文")], required=True,
        max_rounds=2, token_budget=300)
    assert result.text and len(seen) == 3 and names(seen[1]) == {si.NAME}
    assert [row[3] for row in seen] == [300, 250, 200]


def test_budget_cannot_fall_back_to_body_without_intent():
    result, seen, _, _, _ = run([understand(), turn("未经要点的正文")], required=True, max_rounds=2)
    assert not result.text and result.reason == "speech_intent_missing" and len(seen) == 2


def test_context_limit_applies_to_intent_feedback():
    understanding = tu.Understanding(targets())
    assert understanding.submit(interpretation(targets()))
    result, seen, _, _, _ = run([submit()], understanding=understanding, context_budget=100)
    assert result.reason == "speech_intent_context_budget" and not result.text and len(seen) == 1


def test_disabled_has_no_added_stage_policy_or_trace():
    result, seen, _, observed, _ = run([turn("正文")], required=True, enabled=False)
    assert result.text and len(seen) == 1 and si.NAME not in names(seen[0])
    assert si.POLICY not in seen[0][0][0]["content"]
    assert not any(s.startswith("speech_intent") for s, _ in observed)


@pytest.mark.parametrize("budget", ["token", "deadline"])
def test_shared_budgets_end_pending_intent_without_fabricated_body(monkeypatch, budget):
    clock = [0.0]
    monkeypatch.setattr(answer_agent.time, "monotonic", lambda: clock[0])
    def advance(_):
        if budget == "deadline":
            clock[0] = 2.0
    result, seen, _, _, _ = run([understand()], required=True,
        complete_hook=advance, token_budget=100 if budget == "token" else 24576,
        timeout=1 if budget == "deadline" else 150)
    assert result.reason == ("token_budget" if budget == "token" else "timeout")
    assert not result.text and result.delivery is None and len(seen) == 1


def test_revocation_after_accepted_point_discards_final_body():
    live = [True]
    state = si.SpeechIntent(targets(), available=lambda: live[0])
    def revoke(round_number):
        if round_number == 3:
            live[0] = False
    result, _, _, _, _ = run([understand(), submit(), turn("已失效正文")],
        required=True, state=state, complete_hook=revoke)
    assert result.reason == "speech_intent_source_changed" and not result.text


def test_read_before_understanding_registers_shared_observation_once():
    state = si.SpeechIntent(targets())
    understanding = tu.Understanding(targets())
    value = proposal(evidence=[{"kind": "observation", "ref": "o1"}])
    result, seen, _, _, _ = run([turn(calls=[("query_history", {"mode": "stats"})]),
        understand(), submit(value), turn("正文")], required=True, state=state, understanding=understanding)
    assert result.text and state.observations == understanding.observations == {"o1"}
    assert seen[1][0][-1]["content"].count("本轮工具观察 o1") == 1

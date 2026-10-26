"""Invented C contracts; semantic/action suitability is reserved for humans."""
import asyncio
from copy import deepcopy

import pytest

from qq_hermes_bridge import reply_actions, conversation_controller as cc
from qq_hermes_bridge import conversation_social_plan as social, conversation_social_study as study
from test_answer_agent import turn
from test_conversation_controller import run, plan, submit, SKIP

def targets(required=False):
    return reply_actions.Targets(101, "999", "222", "200",
        (("p1", "222", "甲", "acct:222"), ("p2", "333", "甲", "acct:333"),
         ("p3", "999", "Esti", "acct:999")),
        (("m1", "200", "p1", "当前虚构消息", "current"),
         ("m2", "199", "p1", "较早虚构消息", "history")), reply_required=required)



def proposal(action="answer", kind="person", ref="p2", **kwargs):
    value = plan(**kwargs)
    value["turn_plan"].update(action=action, addressee={"kind": kind, "ref": ref})
    return value


def choose(state, value):
    return state.choose(value, addressed_required=True, invitation_required=True)


@pytest.mark.parametrize("action", social.ACTIONS)
def test_actions_use_existing_loop_and_do_not_implicitly_quote_or_mention(action):
    state = social.SocialController(targets())
    result, seen, executed, _ = run([submit(proposal(action)), turn("这是虚构正文。")], state=state)
    assert result.text and result.rounds == 2 and not executed
    assert state.action == action and result.delivery.addressee_id == "333"
    assert not result.delivery.mention_ids and not result.delivery.reply_id
    assert action in seen[1][0][-2]["content"]
    assert "action" not in repr(state)


def test_quote_and_recipient_are_independent_and_aliases_are_equivalent():
    state = social.SocialController(targets())
    label = next(label for _, uid, _, label in state.targets.people if uid == "333")
    value = proposal(ref=label, addressee="p2", reply_to="m2", mentions=["p1"])
    delivery, _ = choose(state, value)
    assert delivery.addressee_id == "333" and delivery.reply_id == "199"
    assert delivery.mention_ids == ("222",)


@pytest.mark.parametrize("mutate", [
    lambda p: p["turn_plan"].update(action="teach"),
    lambda p: p["turn_plan"].update(action=[]),
    lambda p: p["turn_plan"].pop("action"),
    lambda p: p["turn_plan"].update(addressee="p2"),
    lambda p: p["turn_plan"].update(addressee={"kind":"group", "ref":"p2"}),
    lambda p: p["turn_plan"].update(addressee={"kind":"person", "ref":""}),
    lambda p: p["turn_plan"].update(addressee={"kind":"person", "ref":"foreign"}),
    lambda p: p["turn_plan"].update(addressee={"kind":"person", "ref":"p3"}),
    lambda p: p["turn_plan"].update(addressee={"kind":"person", "ref":"p2", "extra":True}),
    lambda p: p.update(addressee="p1"),
    lambda p: p["turn_plan"].update(style_intent="new variable"),
    lambda p: p["turn_plan"].update(focus_refs=["foreign"]),
    lambda p: p.update(reply_to="foreign"),
])
def test_invalid_social_plan_is_atomic_and_uses_shared_repair(mutate):
    value = proposal(); mutate(value)
    state = social.SocialController(targets())
    with pytest.raises(ValueError):
        choose(state, value)
    assert state.plan is state.action is state.addressee is None
    result, _, executed, _ = run([submit(value), SKIP], state=state)
    assert result.delivery.action == "silence" and state.repairs == 1 and not executed


def test_invalidation_clears_action_and_replan_can_change_it():
    state = social.SocialController(targets())
    choose(state, proposal("banter"))
    assert state.start_read() and state.plan is state.action is state.addressee is None
    choose(state, proposal("correct", "group", ""))
    assert not state.start_read()
    assert state.action == "correct" and state.plan.delivery.addressee_id == ""


def test_real_at_requires_speech_without_locking_topic_or_recipient():
    state = social.SocialController(targets(True))
    value = proposal("banter", "group", "")
    value["turn_plan"]["point"] = "虚构的先前话题。"
    result, _, _, _ = run([SKIP, submit(value), turn("随口接一句。")], state=state)
    assert result.text and result.delivery.addressee_id == "" and state.repairs == 1


def test_fixed_speech_does_not_fake_platform_at_or_invitation():
    state = cc.Controller(targets(), fixed_decision="speak")
    value = plan(addressed_to_me=False)
    result, seen, _, _ = run([SKIP, submit(value), turn("实验固定的发言。")], state=state)
    assert result.text and not state.addressed_to_me and state.repairs == 1
    assert not state.targets.reply_required
    assert not any(c["function"]["name"] == "skip_reply" for c in seen[0][1])
    prompt = str(seen[0][0])
    assert "离线受控比较" in prompt and "本轮是可选接话" not in prompt
    assert "本轮平台确认当前群消息真实@了你" not in prompt


@pytest.mark.parametrize("kwargs,reason", [
    ({}, ""), ({"required": True}, "controller_fixed_real_at"),
    ({"opportunity": True}, "controller_fixed_gate_conflict"),
    ({"name_mention_gate": lambda _: True}, "controller_fixed_gate_conflict"),
])
def test_fixed_silence_is_zero_call_host_control(kwargs, reason):
    state = cc.Controller(targets(), fixed_decision="silence")
    result, seen, executed, _ = run([], state=state, **kwargs)
    assert result.reason == reason and not seen and not executed and not result.text
    assert (result.delivery is not None) == (not reason)
    if result.delivery:
        assert result.delivery.action == "silence" and result.rounds == 0


def test_fixed_validation_and_silence_revocation():
    with pytest.raises(ValueError, match="controller_fixed_decision"):
        cc.Controller(targets(), fixed_decision="maybe")
    with pytest.raises(ValueError, match="controller_fixed_real_at"):
        cc.Controller(targets(True), fixed_decision="silence")
    state = cc.Controller(targets(), fixed_decision="silence", available=lambda: False)
    result, seen, _, _ = run([], state=state)
    assert result.reason == "controller_source_changed" and not seen and result.delivery is None
    with pytest.raises(ValueError, match="controller_fixed_silence"):
        choose(state, plan())


def test_fixed_speak_still_honors_revocation_after_await():
    available = True
    state = cc.Controller(targets(), fixed_decision="speak", available=lambda: available)
    def revoke(_):
        nonlocal available
        available = False
    result, _, _, _ = run([submit()], state=state, complete_hook=revoke)
    assert not result.text and result.reason == "controller_source_changed"


@pytest.mark.parametrize("cls", [study.Baseline, study.Candidate])
@pytest.mark.parametrize("field,value", [("point", "改题"), ("focus_refs", ["message:200"]),
                                         ("unresolved", ["新增加的未知"])])
def test_study_content_cannot_change_in_either_arm(cls, field, value):
    content = study.FrozenContent("固定事实。")
    state = cls(targets(), content=content, fixed_decision="speak")
    value_plan = proposal() if cls is study.Candidate else plan()
    value_plan["turn_plan"].update(content.payload())
    value_plan["turn_plan"][field] = value
    with pytest.raises(ValueError, match="study_content_changed"):
        choose(state, value_plan)
    assert state.plan is None


@pytest.mark.parametrize("candidate", [False, True])
def test_study_reuses_loop_with_fixed_content_no_tools_and_two_rounds(candidate):
    content = study.FrozenContent("固定事实。", unresolved=("未知时间。",))
    value = proposal() if candidate else plan()
    value["turn_plan"].update(content.payload())
    replies = iter([submit(value), turn("只说已知部分。")]); seen = []
    async def complete(messages, schemas, *args):
        seen.append(deepcopy(schemas))
        return next(replies)
    result, state = asyncio.run(study.run([{"role":"user", "content":"虚构情境"}], targets=targets(),
        content=content, decision="speak", candidate=candidate, complete=complete,
        accept=bool, repair=lambda _: "重写"))
    assert result.rounds == 2 and result.text and result.tool_calls == 0
    assert state.plan.point == content.point and state.plan.unresolved == content.unresolved
    assert [s["function"]["name"] for s in seen[0]] == ["choose_delivery"]
    props = seen[0][0]["function"]["parameters"]["properties"]["turn_plan"]["properties"]
    assert props["point"]["enum"] == [content.point]
    assert ("action" in props) == candidate


def test_default_controller_contract_is_unchanged():
    left = cc.Controller(targets()); right = cc.Controller(targets(), fixed_decision=None)
    assert left.catalog() == right.catalog()
    assert left.schemas(required=False, addressed_required=True) == right.schemas(required=False, addressed_required=True)
    assert choose(left, plan()) == choose(right, plan())
    assert left.result() == right.result()


def test_frozen_content_rejects_mutable_sequences():
    with pytest.raises(ValueError, match="study_immutable_content"):
        study.FrozenContent("固定内容。", focus_refs=["current"])


def test_social_plan_opt_out_keeps_existing_owner():
    state = social.SocialController(targets(), opt_out_enabled=True)
    value = proposal(opt_out_minutes=9)
    delivery, minutes = choose(state, value)
    assert minutes == 9 and delivery.action == "speak"
    state = social.SocialController(targets(), opt_out_enabled=True)
    value = proposal(opt_out_minutes=True)
    with pytest.raises(ValueError):
        choose(state, value)
    assert state.plan is state.action is None

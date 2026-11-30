"""Invented protocol tests; mocked proposals do not measure model accuracy."""
import asyncio
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path

import pytest

from qq_hermes_bridge import answer_agent, native_chat, reply_actions, turn_understanding as tu
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP, configure_native, targets


def entity(kind="unknown", ref="", label="未确定"):
    return {"kind": kind, "ref": ref, "label": label}


def proposal(selected=None, *, image=False):
    selected = selected or targets()
    bot = next(label for _, uid, _, label in selected.people if uid == selected.self_id)
    return {"anchor": "current", "speech_act": "评价比较", "addressed_to": entity("person", bot, "本群机器人"),
            "propositions": [{"subject": entity("image_entity", "1", "截图中的外部助手") if image else entity(),
                              "relation": "能力不如", "object": entity("person", bot, "本群机器人"),
                              "polarity": "affirmed"}],
            "evidence": [{"kind": "message", "ref": "current"}] + ([{"kind": "image", "ref": "1"}] if image else []),
            "unresolved": ["未明确向谁发话"]}


def submit(value=None):
    return turn(calls=[(tu.NAME, value or proposal())])


def run(replies, *, selected=None, scope=None, enabled=True, execute=None, **options):
    selected = selected or targets()
    state = scope or tu.Understanding(selected, image_count=lambda: 1)
    responses = iter(replies)
    seen, executed, observed = [], [], []

    async def complete(messages, schemas, allow, *args):
        seen.append((deepcopy(messages), deepcopy(schemas), allow))
        return next(responses)

    async def tool(name, args, timeout):
        executed.append((name, args))
        return await execute(name, args, timeout) if execute else "虚构图片观察：截图中是外部助手。"

    original = [{"role": "user", "content": "乙：还是小岚更在行"}]
    result = asyncio.run(answer_agent.run(original, tools=answer_agent.TOOLS,
        complete=complete, execute=tool, accept=bool, repair=lambda _: "修正文",
        targets=selected, participation_required=True, understanding=state if enabled else None,
        observe=lambda stage, data: observed.append((stage, data)), **options))
    assert original == [{"role": "user", "content": "乙：还是小岚更在行"}]
    return result, seen, executed, observed, state


def names(request):
    return {s["function"]["name"] for s in request[1]}


def test_read_image_then_submit_then_decide_silence_in_same_session():
    value = proposal(image=True)
    value["evidence"].append({"kind": "observation", "ref": "o1"})
    result, seen, executed, observed, state = run([
        turn(calls=[("open_images", {"images": [1], "question": "核对被比较的对象"})]),
        submit(value), turn(calls=[("skip_reply", {})])])
    assert result.delivery.action == "silence" and not result.text and result.rounds == 3
    assert len(executed) == result.tool_calls == 1
    assert tu.NAME in names(seen[0]) and "open_images" in names(seen[0])
    assert not {"choose_delivery", "skip_reply", "web_search", "read_url"} & names(seen[0])
    assert "choose_delivery" in names(seen[2])
    assert state.proposal["propositions"][0]["subject"]["kind"] == "image_entity"
    assert any(m["role"] == "tool" and "o1" in m["content"] for m in seen[1][0])
    assert not any(s == "participation_decision" for s, _ in observed[:3])
    assert state.proposal["speaker"] != state.proposal["propositions"][0]["object"]["ref"]


def test_understanding_precedes_body_and_does_not_choose_delivery():
    result, seen, executed, _, state = run([submit(),
        turn("我理解你是在比较图里的助手。", calls=[("choose_delivery", {"addressed_to_me": True})])])
    assert result.text == "我理解你是在比较图里的助手。" and not executed
    assert result.rounds == 2 and result.delivery.addressee_id == state.targets.initiator_id
    assert seen[1][0][-1]["role"] == "tool" and "临时解释" in seen[1][0][-1]["content"]
    assert all(m["role"] != "system" or "截图中的外部助手" not in m["content"] for m in seen[1][0])


def test_read_after_submission_refreshes_understanding_before_participation():
    result, seen, executed, _, state = run([submit(),
        turn(calls=[("open_images", {"images": [1], "question": "进一步核对"})]),
        submit(proposal(image=True)), turn(calls=[("skip_reply", {})])])
    assert result.delivery.action == "silence" and len(executed) == 1
    assert "choose_delivery" not in names(seen[2])
    assert state.proposal["propositions"][0]["subject"]["kind"] == "image_entity"


@pytest.mark.parametrize("missing", ["image", "person"])
def test_invalid_source_repair_explains_exact_contract(missing):
    bad = proposal(image=missing == "image")
    if missing == "image":
        bad["evidence"] = [{"kind": "message", "ref": "current"}]
    else:
        bad["addressed_to"] = entity("person", "foreign-account", "某个未确认账号的人")
    result, seen, _, _, _ = run([submit(bad), submit(), turn(calls=[("skip_reply", {})])])
    assert result.delivery.action == "silence"
    feedback = seen[1][0][-1]["content"]
    assert ("kind=image" if missing == "image" else "person.ref必须") in feedback


@pytest.mark.parametrize("bad", [
    turn("未经理解的正文"),
    turn("不应发送", calls=[("choose_delivery", {"addressed_to_me": True})]),
    turn(calls=[("skip_reply", {})]),
    turn(calls=[("web_search", {"query": "不执行"})]),
    turn("夹带正文", calls=[(tu.NAME, proposal())]),
    turn(calls=[(tu.NAME, proposal()), ("open_images", {"images": [1], "question": "不执行"})]),
    turn(calls=[("open_images", {"images": [1], "question": "不执行"}), ("skip_reply", {})]),
    turn(calls=[("finish_turn", {"action": "silence"})]),
])
def test_understanding_boundary_rejects_mixed_or_premature_actions(bad):
    result, _, executed, observed, _ = run([bad, submit(), turn(calls=[("skip_reply", {})])])
    assert result.delivery.action == "silence" and not result.text and not executed
    assert any(s == "understanding_invalid" for s, _ in observed)


def test_repeated_invalid_structure_fails_without_fabricated_subject():
    result, seen, executed, _, state = run([submit({"anchor": "current"})] * 3)
    assert result.reason == "understanding_invalid" and not result.text and result.delivery is None
    assert state.proposal is None and len(seen) == 3 and not executed


def test_two_schema_repairs_do_not_consume_participation_consistency_repair():
    value = proposal()
    value["addressed_to"] = entity()
    result, _, _, _, _ = run([submit({"anchor": "current"}), submit({"anchor": "current"}),
        submit(value), turn("不发送", calls=[("choose_delivery", {"addressed_to_me": True})]),
        turn(calls=[("skip_reply", {})])])
    assert result.delivery.action == "silence" and result.rounds == 5


def test_read_commentary_is_discarded_without_consuming_a_schema_repair():
    result, _, executed, _, _ = run([
        turn("我先看一下这张图。", calls=[("open_images", {"images": [1], "question": "核对对象"})]),
        submit(proposal(image=True)), turn(calls=[("skip_reply", {})])])
    assert result.delivery.action == "silence" and not result.text and len(executed) == 1


@pytest.mark.parametrize("alias_kind", ["handle", "digest"])
def test_person_aliases_normalize_without_resolving_display_names(alias_kind):
    state = tu.Understanding(targets())
    handle, _, name, label = state.targets.people[0]
    value = proposal()
    value["addressed_to"] = entity("person", handle if alias_kind == "handle" else label.removeprefix("账号:"), "任意显示名")
    assert state.submit(value) and state.proposal["addressed_to"]["ref"] == label
    value["addressed_to"]["ref"] = name
    if name != label and name != handle:
        assert not state.submit(value)


@pytest.mark.parametrize("mutation", [
    lambda p: p.update(speaker="forged"),
    lambda p: p.update(anchor="other"),
    lambda p: p.update(speech_act=" "),
    lambda p: p.update(unresolved=["x"] * 9),
    lambda p: p.update(evidence=[]),
    lambda p: p["evidence"][0].update(ref="foreign-message"),
    lambda p: p["evidence"][0].update(kind="image", ref="2"),
    lambda p: p["evidence"][0].update(kind="observation", ref="o2"),
    lambda p: p["propositions"][0].update(subject=entity("person", "foreign-account", "同名")),
    lambda p: p["propositions"][0].update(subject=entity("image_entity", "1", "未绑定证据")),
    lambda p: p["propositions"][0].update(subject=entity("external", "account", "外部实体")),
    lambda p: p["propositions"][0].update(polarity=True),
    lambda p: p["propositions"][0].update(relation="x" * 241),
])
def test_schema_and_source_validation_is_atomic(mutation):
    state = tu.Understanding(targets(), image_count=lambda: 1)
    good = proposal()
    assert state.submit(good)
    retained = deepcopy(state.proposal)
    bad = deepcopy(good)
    mutation(bad)
    assert not state.submit(bad) and state.proposal == retained
    assert "speaker" not in good and "未确定" not in repr(state)


def test_source_alias_is_normalized_and_unknown_is_not_replaced_by_author():
    state = tu.Understanding(targets())
    value = proposal()
    value["evidence"].append({"kind": "message", "ref": "m2"})
    assert state.submit(value)
    assert state.proposal["evidence"][-1]["ref"] == "50"
    assert state.proposal["propositions"][0]["subject"] == entity()
    assert state.proposal["speaker"] in json.loads(state.targets.control_catalog())["people"]


def test_snapshot_mismatch_never_calls_model():
    other = replace(targets(), group_id=7)
    result, seen, executed, _, _ = run([], scope=tu.Understanding(other))
    assert result.reason == "understanding_source_mismatch" and not seen and not executed


def test_real_at_still_requires_response_after_understanding():
    selected = targets(make_at_event(message_id=51))
    result, seen, _, _, _ = run([submit(proposal(selected)), turn("我看的是截图里的助手。")], selected=selected)
    assert result.text and result.delivery.action == "speak" and result.rounds == 2
    assert all("skip_reply" not in names(request) for request in seen)


def test_real_at_cannot_silence_after_understanding():
    selected = targets(make_at_event(message_id=51))
    result, _, _, _, _ = run([submit(proposal(selected)), turn(calls=[("skip_reply", {})]), turn("这句指截图里的助手。")], selected=selected)
    assert result.text and result.delivery.action == "speak"


def test_missing_participation_after_submission_cannot_send_body():
    result, _, executed, _, _ = run([submit(), turn("仍未决定是否受邀"), turn(calls=[("skip_reply", {})])])
    assert result.delivery.action == "silence" and not result.text and not executed


@pytest.mark.parametrize("kind", ["unknown", "group"])
def test_optional_speech_must_agree_with_model_understood_addressee(kind):
    value = proposal()
    value["addressed_to"] = entity(kind)
    result, seen, executed, _, _ = run([submit(value),
        turn("矛盾的插话", calls=[("choose_delivery", {"addressed_to_me": True})]),
        turn(calls=[("skip_reply", {})])])
    assert result.delivery.action == "silence" and not result.text and not executed
    assert "不一致" in seen[-1][0][-1]["content"]


def test_model_can_revise_original_addressee_then_choose_speech():
    value = proposal()
    value["addressed_to"] = entity()
    result, _, _, _, state = run([submit(value),
        turn("暂不接受", calls=[("choose_delivery", {"addressed_to_me": True})]),
        submit(), turn("确认是在问我。", calls=[("choose_delivery", {"addressed_to_me": True})])])
    assert result.text == "确认是在问我。" and state.addressed_to_bot()


def test_real_at_does_not_depend_on_model_inferred_addressee():
    selected = targets(make_at_event(message_id=51))
    value = proposal(selected)
    value["addressed_to"] = entity()
    result, _, _, _, _ = run([submit(value), turn("我在。")], selected=selected)
    assert result.text == "我在。" and result.delivery.action == "speak"


def test_read_failure_can_submit_unknown_without_claiming_an_observation():
    async def fail(*args):
        raise TimeoutError
    result, _, _, _, state = run([turn(calls=[("open_images", {"images": [1], "question": "读图"})]),
        submit(), turn(calls=[("skip_reply", {})])], execute=fail)
    assert result.delivery.action == "silence" and state.observations == set()
    assert state.proposal["propositions"][0]["subject"]["kind"] == "unknown"


def test_empty_repair_keeps_submission_available_for_real_at():
    selected = targets(make_at_event(message_id=51))
    result, seen, _, _, _ = run([native_chat.Turn(False, reason="empty_answer"),
        submit(proposal(selected)), turn("我来看看。")], selected=selected)
    assert result.text and tu.NAME in names(seen[1]) and seen[1][2]


def test_submission_on_last_round_reuses_single_wrapup_and_keeps_optional_choice():
    result, seen, _, _, _ = run([turn(calls=[("open_images", {"images": [1], "question": "核对"})]),
        submit(), turn(calls=[("skip_reply", {})])], max_rounds=2)
    assert result.delivery.action == "silence" and result.rounds == 3
    assert names(seen[-1]) == {"skip_reply", "choose_delivery"}


def test_token_budget_exhaustion_does_not_bypass_understanding():
    result, seen, _, _, state = run([turn("正文不能发送", tokens=512)], token_budget=550)
    assert result.reason == "token_budget" and not result.text and state.proposal is None and len(seen) == 1


def test_revision_keeps_delivery_separate_and_original_messages_intact():
    revised = proposal(image=True)
    result, seen, _, _, state = run([submit(),
        turn(calls=[("choose_delivery", {"addressed_to_me": True, "reply_to": "m2"})]),
        submit(revised), turn("你是在评价图里的助手。")])
    assert result.delivery.reply_id == "50" and result.delivery.addressee_id == state.targets.initiator_id
    assert state.proposal["propositions"][0]["subject"]["kind"] == "image_entity"
    assert seen[-1][0][-1]["role"] == "tool"


def test_disabled_switch_preserves_existing_single_round_flow():
    result, seen, executed, _, _ = run([turn("直接回答。", calls=[("choose_delivery", {"addressed_to_me": True})])], enabled=False)
    assert result.text == "直接回答。" and result.rounds == 1 and not executed
    assert tu.NAME not in names(seen[0]) and tu.POLICY not in seen[0][0][0]["content"]


def test_runtime_controller_does_not_construct_legacy_understanding(monkeypatch):
    from test_conversation_controller import submit as submit_plan
    from test_conversation_controller_runtime import configure

    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, "DIRECT_TURN_UNDERSTANDING_ENABLED", True)
    event = make_at_event(text="怎么看？", message_id=51)
    prompt = bridge.build_prompt(event, "怎么看？")
    assert bridge.conversation_controller_active(event) and prompt.view_refs
    replies = iter([submit_plan(), turn("两点出发。")])

    def forbidden(*args, **kwargs):
        pytest.fail("the controller must not construct legacy Understanding")

    async def complete(*args, **kwargs):
        return next(replies)

    monkeypatch.setattr(bridge.turn_understanding, "Understanding", forbidden)
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    result, _ = asyncio.run(bridge.generate_direct_agent_reply(prompt, GROUP, event, {}, "怎么看？"))
    assert result["ok"] and result["reply"] == "两点出发。"


@pytest.mark.parametrize("actual_at", [False, True])
def test_runtime_wiring_sends_only_final_body_and_never_stores_interpretation(monkeypatch, actual_at):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "DIRECT_TURN_UNDERSTANDING_ENABLED", True)
    event = make_at_event(text="小岚，这句在比较谁？", message_id=51)
    if not actual_at:
        event["message"] = [seg for seg in event["message"] if seg["type"] != "at"]
    seen, sent, stages = [], [], []

    async def complete(messages, schemas, **kwargs):
        seen.append(deepcopy(messages))
        if len(seen) == 1:
            assert tu.NAME in {s["function"]["name"] for s in schemas}
            return submit(proposal())
        return turn("比较的是截图里的助手。", calls=[] if actual_at else [("choose_delivery", {"addressed_to_me": True})])

    async def send(group, body):
        sent.append((group, body))
        return {"ok": True, "message_id": 52}

    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    monkeypatch.setattr(bridge, "trace_reply_event", lambda event, stage, **data: stages.append(stage))
    outcome = asyncio.run(bridge.process_direct_reply_intent(GROUP, {"event": event,
        "user_text": bridge.message_to_text(event["message"]), "trigger": "at" if actual_at else "name"}))
    assert outcome["replied"] and len(sent) == 1 and len(seen) == 2
    assert "比较的是截图里的助手。" in json.dumps(sent, ensure_ascii=False)
    assert bridge.recent_messages_for_group(GROUP)[-1]["text"] == "比较的是截图里的助手。"
    assert "turn_understanding" in stages


def test_optional_runtime_understanding_failure_remains_local(monkeypatch):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "DIRECT_TURN_UNDERSTANDING_ENABLED", True)
    event = make_at_event(text="昨天小岚说过", message_id=51)
    event["message"] = [s for s in event["message"] if s["type"] != "at"]
    async def complete(*args, **kwargs):
        return turn("遗漏理解的正文")
    async def forbidden(*args, **kwargs):
        pytest.fail("optional failure must stay local")
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", forbidden)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, {"event": event,
        "user_text": "昨天小岚说过", "trigger": "name"}))
    assert result["ignored"] == "direct_participation_undecided" and not result["replied"]


@pytest.mark.parametrize("during_tool", [False, True])
def test_source_revocation_stops_inflight_answer_before_more_actions(during_tool):
    live = [True]
    scope = tu.Understanding(targets(), available=lambda: live[0])
    async def revoke(*args):
        live[0] = False
        return "已撤回的资料"
    if during_tool:
        replies = [turn(calls=[("open_images", {"images": [1], "question": "核对"})])]
    else:
        live[0] = False
        replies = []
    result, seen, executed, _, _ = run(replies, scope=scope, execute=revoke)
    assert result.reason == "understanding_source_changed" and not result.text and result.delivery is None
    assert len(seen) == len(executed) == int(during_tool)


def test_dynamic_forward_image_directory_reuses_existing_numbers():
    count = [0]
    state = tu.Understanding(targets(), image_count=lambda: count[0])
    assert not state.submit(proposal(image=True))
    count[0] = 1
    assert state.submit(proposal(image=True))


def test_structured_arguments_survive_native_transport_above_old_tool_limit():
    value = proposal()
    row = deepcopy(value["propositions"][0])
    row["subject"]["label"] = "虚构主体" * 40
    row["object"]["label"] = "虚构参照" * 40
    row["relation"] = "虚构关系" * 60
    value["propositions"] = [deepcopy(row) for _ in range(8)]
    arguments = json.dumps(value, ensure_ascii=False)
    assert 6000 < len(arguments) <= tu.MAX_ARGUMENT_CHARS
    parsed = native_chat.parse_turn({"choices": [{"message": {"tool_calls": [{"id": "synthetic", "type": "function",
        "function": {"name": tu.NAME, "arguments": arguments}}]}}]})
    assert parsed.ok and tu.Understanding(targets()).submit(value)
    too_long = arguments + " " * tu.MAX_ARGUMENT_CHARS
    invalid = native_chat.parse_turn({"choices": [{"message": {"tool_calls": [{"id": "synthetic", "type": "function",
        "function": {"name": tu.NAME, "arguments": too_long}}]}}]})
    assert not invalid.ok and invalid.reason == "invalid_tool_calls"


def test_understanding_and_result_share_context_budget():
    result, _, _, _, _ = run([submit()], context_budget=100)
    assert result.reason == "understanding_context_budget" and not result.text


def test_challenge_has_32_distinct_invented_cases_and_four_critical_anchors():
    fixture = json.loads((Path(__file__).parent / "fixtures/group_turn_understanding.json").read_text())
    cases = fixture["cases"]
    assert len(cases) == len({case["id"] for case in cases}) == 32
    assert len([case for case in cases if case.get("critical")]) == 4
    assert all(case["expected"]["speaker"] == "乙" and type(case["actual_at"]) is bool for case in cases)
    assert all(not case["actual_at"] or case["expected"]["action"] == "speak" for case in cases)
    assert {"speak", "silence"} == {case["expected"]["action"] for case in cases}


@pytest.mark.parametrize("actual_at", [False, True])
def test_runtime_recall_during_model_request_stops_before_sending(monkeypatch, actual_at):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "DIRECT_TURN_UNDERSTANDING_ENABLED", True)
    monkeypatch.setattr(bridge, "_reply_trace_epochs", {})
    event = make_at_event(text="小岚，看看这句", message_id=51)
    if not actual_at:
        event["message"] = [seg for seg in event["message"] if seg["type"] != "at"]
    async def complete(*args, **kwargs):
        # The existing recall handler increments this even with tracing off.
        bridge._reply_trace_epochs[GROUP] = 1
        return submit()
    async def forbidden(*args, **kwargs):
        pytest.fail("recalled source must not be sent")
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", forbidden)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, {"event": event,
        "user_text": "小岚，看看这句", "trigger": "at" if actual_at else "name"}))
    assert not result["replied"] and result["reason"] == "understanding_source_changed"


def test_truncated_submission_cannot_establish_understanding():
    result, _, _, _, state = run([turn(calls=[(tu.NAME, proposal())], truncated=True)] * 3)
    assert result.reason == "understanding_invalid" and state.proposal is None and not result.text


def test_revision_cannot_recover_partial_body_from_superseded_interpretation():
    result, _, _, _, _ = run([submit(), turn("旧的部分判断", truncated=True,
        calls=[("choose_delivery", {"addressed_to_me": True})]),
        submit(proposal(image=True)), native_chat.Turn(False, reason="timeout")])
    assert not result.text and result.reason == "timeout"


def test_recall_with_provider_failure_does_not_recover_old_partial():
    live = [True]
    selected = targets(make_at_event(message_id=51))
    scope = tu.Understanding(selected, available=lambda: live[0])
    responses = iter([submit(proposal(selected)), turn("可用的部分回答", truncated=True)])
    async def complete(*args):
        try:
            return next(responses)
        except StopIteration:
            live[0] = False
            return native_chat.Turn(False, reason="timeout")
    async def execute(*args):
        pytest.fail("no retrieval expected")
    result = asyncio.run(answer_agent.run([{"role": "user", "content": "@小岚 看看这句"}],
        tools=answer_agent.TOOLS, complete=complete, execute=execute, accept=bool,
        repair=lambda _: "修正文", targets=selected, understanding=scope))
    assert result.reason == "understanding_source_changed" and not result.text and result.delivery is None


@pytest.mark.parametrize("ref", ["12", "#12"])
def test_visible_history_ordinal_is_normalized_in_real_answer_loop(ref):
    value = proposal()
    value["evidence"].append({"kind": "message", "ref": ref})
    value["propositions"][0]["subject"] = entity("person", "unknown", "未确定的对象")
    result, seen, executed, observed, state = run(
        [submit(value), turn("明确回答。", calls=[("choose_delivery", {"addressed_to_me": True})])],
        visible_history=(("50", 12),))
    assert result.text == "明确回答。" and len(seen) == 2
    assert state.proposal["evidence"][-1]["ref"] == "50"
    assert not any(stage == "understanding_invalid" for stage, _ in observed)
    assert not executed


@pytest.mark.parametrize("history,ref", [
    ((), "12"),                         # Not visible.
    ((("foreign-message", 12),), "12"),  # Not in this group's authorized targets.
    ((("50", 12),), "13"),              # Not a visible ordinal.
    ((("50", 49),), "49"),              # Ambiguous with a different real ID.
])
def test_unknown_or_ambiguous_history_ordinals_remain_rejected(history, ref):
    state = tu.Understanding(targets(), visible_history=history)
    value = proposal()
    value["evidence"] = [{"kind": "message", "ref": ref}]
    assert not state.submit(value) and state.proposal is None


def test_explicit_history_marker_disambiguates_small_real_message_id():
    state = tu.Understanding(targets(), visible_history=(("50", 49),))
    value = proposal()
    value["evidence"] = [{"kind": "message", "ref": "#49"}]
    assert state.submit(value) and state.proposal["evidence"][0]["ref"] == "50"


@pytest.mark.parametrize("ref", ["", "unknown"])
def test_explicit_unknown_person_does_not_become_author_or_block_answer(ref):
    value = proposal()
    value["propositions"][0]["subject"] = entity("person", ref, "未确定的原话作者")
    original = deepcopy(value)
    state = tu.Understanding(targets())
    assert state.submit(value)
    subject = state.proposal["propositions"][0]["subject"]
    assert subject == entity("unknown", "", "未确定的原话作者")
    assert subject["ref"] != state.proposal["speaker"] and value == original

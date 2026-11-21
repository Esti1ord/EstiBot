"""Invented protocol tests; these do not score conversational quality."""
import asyncio
from copy import deepcopy
import json

import pytest

from qq_hermes_bridge import answer_agent, conversation_controller as cc, native_chat
from test_answer_agent import turn
from test_speech_intent import targets


def plan(refs=None, **fields):
    return {"addressed_to_me": True, "turn_plan": {
        "point": "说明已经知道的情况。", "focus_refs": refs or ["current"]}, **fields}


def submit(value=None):
    return turn(calls=[("choose_delivery", plan() if value is None else value)])


READ = turn(calls=[("query_history", {"mode": "stats"})])
SKIP = turn(calls=[("skip_reply", {})])


def run(replies, *, state=None, required=False, execute_hook=None, complete_hook=None,
        enabled=True, accept=bool, **kwargs):
    state = state or cc.Controller(targets(), view_refs=("s1",))
    seen, executed = [], []
    sequence = iter(replies)

    async def complete(messages, schemas, allowed, timeout, tokens):
        seen.append((deepcopy(messages), deepcopy(schemas), allowed, timeout, tokens))
        if complete_hook:
            complete_hook(len(seen))
        return next(sequence)

    async def execute(*args):
        executed.append(args)
        return execute_hook(*args) if execute_hook else "虚构的原始资料"

    result = asyncio.run(answer_agent.run([{"role": "user", "content": "虚构当前消息"}],
        tools=answer_agent.TOOLS, complete=complete, execute=execute,
        accept=accept, repair=lambda _: "修正正文", targets=state.targets,
        participation_required=True, reply_required=required,
        controller=state if enabled else None, **kwargs))
    return result, seen, executed, state


@pytest.mark.parametrize("required", [False, True])
def test_two_round_plan_and_body_with_no_old_submissions(required):
    result, seen, executed, _ = run([submit(), turn("可以。")], required=required)
    assert result.text == "可以。" and result.rounds == 2 and not executed
    names = {s["function"]["name"] for s in seen[0][1]}
    assert "submit_turn_understanding" not in names and "submit_speech_intent" not in names
    assert ("skip_reply" in names) != required
    assert "有正文就承接正文" not in str(seen[0][0])
    assert seen[1][4] < seen[0][4]


def test_one_round_silence_and_read_then_silence():
    for replies, count in [([SKIP], 0), ([READ, SKIP], 1), ([READ, READ, SKIP], 2)]:
        result, seen, executed, _ = run(replies)
        assert result.delivery.action == "silence" and not result.reason
        assert len(seen) == count + 1 and len(executed) == count


def test_read_then_plan_uses_host_observation_ref():
    result, seen, executed, state = run([READ, submit(plan(["o1"])), turn("根据读到的原话。")])
    assert result.text and len(executed) == 1 and state.observations == {"o1"}
    observation = json.loads(next(m["content"] for m in seen[1][0] if m["role"] == "tool"))
    assert observation["status"] == "returned" and observation["verified"] is False
    assert observation["completeness"] == "unknown"


def test_read_invalidates_plan_and_requires_replan():
    result, seen, executed, state = run([
        submit(), READ, turn("旧计划的正文"), submit(plan(["o1"])), turn("新计划的正文")])
    assert result.text == "新计划的正文" and len(seen) == 5 and len(executed) == 1
    assert state.reading_returns == 1 and state.repairs == 1


def test_repeated_return_to_read_uses_shared_budget_and_replans():
    result, seen, executed, state = run([
        submit(), READ, submit(), READ, submit(plan(["o2"])), turn("根据补充资料回答。")])
    assert result.text and len(executed) == 2 and state.reading_returns == 2
    assert state.repairs == 0 and len(seen) == 6
    assert state.plan.focus_refs == ("o2",)
    assert all(sum(m['content'].startswith('本轮剩余模型回合：')
                   for m in request[0] if m.get('role') == 'user') == 1 for request in seen)


def test_tool_commentary_is_not_a_reply_or_protocol_error():
    result, seen, executed, state = run([
        turn("我查一下。", calls=[("query_history", {"mode": "stats"})]),
        submit(plan(["o1"])), turn("根据原话回答。")])
    assert result.text == "根据原话回答。" and len(executed) == 1
    assert state.repairs == 0 and len(seen) == 3
    # Preserve the native assistant/tool pair, but only final prose is returned.
    assert any(m.get("content") == "我查一下。" for m in seen[-1][0])


@pytest.mark.parametrize("bad", [
    turn("早于计划的正文"),
    turn("混入正文", calls=[("choose_delivery", plan())]),
    turn(calls=[("choose_delivery", plan()), ("query_history", {"mode": "stats"})]),
    turn(calls=[("finish_turn", {})]),
    submit(plan(["foreign:group"])),
    submit(plan(["o1"])),
    submit(plan(addressee="outside-account")),
    submit(plan(reply_to="outside-message")),
    submit(plan(addressed_to_me=False)),
    turn(calls=[("choose_delivery", plan())], truncated=True),
    turn(calls=[("query_history", {"mode": "stats", "group_id": 999})]),
    turn(calls=[("query_history", {"mode": "stats"}), ("not_a_tool", {})]),
])
def test_invalid_batch_never_executes_and_shared_single_repair(bad):
    result, seen, executed, state = run([bad, SKIP])
    assert result.delivery.action == "silence" and len(seen) == 2 and not executed
    assert state.repairs == 1
    result, seen, executed, _ = run([bad, bad, submit(), turn("不能到达")])
    assert not result.text and not executed and len(seen) == 2
    assert result.delivery is None


def test_real_at_cannot_skip_but_can_choose_whole_group_and_another_topic():
    value = plan(addressee="")
    value["turn_plan"]["point"] = "接着之前的话题随口说一句。"
    result, seen, _, _ = run([SKIP, submit(value), turn("刚才那个我也记得。")], required=True)
    assert result.text and result.delivery.addressee_id == "" and len(seen) == 3


def test_duplicate_json_keys_cannot_change_plan_or_read_arguments():
    for name, raw in [("choose_delivery", '{"turn_plan":{},"turn_plan":{}}'),
                      ("query_history", '{"mode":"stats","mode":"read"}')]:
        bad = turn(calls=[(name, {})])
        bad.message["tool_calls"][0]["function"]["arguments"] = raw
        result, _, executed, _ = run([bad, SKIP])
        assert result.delivery.action == "silence" and not executed


def test_failed_read_is_unavailable_without_erasing_success():
    count = 0
    def execute(*_):
        nonlocal count
        count += 1
        if count == 2:
            raise RuntimeError("private diagnostic")
        return "先前成功资料"
    result, seen, _, state = run([READ, READ, submit(plan(["o1"])), turn("保留先前资料。")], execute_hook=execute)
    assert result.text and state.observations == {"o1"}
    rows = [json.loads(m["content"]) for m in seen[2][0] if m["role"] == "tool"]
    assert rows[0]["content"] == "先前成功资料"
    assert rows[1]["status"] == "unavailable" and rows[1]["ref"] is None
    assert "private diagnostic" not in str(seen)


def test_empty_return_is_an_observation_not_context_exhaustion_or_global_absence():
    result, seen, _, _ = run([READ, submit(plan(["o1"])), turn("这次没有读到内容。")],
                             execute_hook=lambda *_: "")
    assert result.text
    row = json.loads(next(m["content"] for m in seen[1][0] if m["role"] == "tool"))
    assert row["content"] == "" and row["status"] == "returned" and not row["verified"]


def test_partial_observation_and_serialized_context_budget():
    result, seen, _, state = run([READ, submit(plan(["o1"])), turn("只说明可见部分。")],
        execute_hook=lambda *_: '"\\\n' * 20000, context_budget=18000)
    assert result.text and state.observations == {"o1"}
    row = json.loads(next(m["content"] for m in seen[1][0] if m["role"] == "tool"))
    assert row["completeness"] == "partial"
    assert all(sum(len(json.dumps(m, ensure_ascii=False)) for m in call[0]) <= 18000 for call in seen)


@pytest.mark.parametrize("where", ["before", "model", "tool"])
def test_source_revocation_cancels_without_fallback_body(where):
    available = where != "before"
    state = cc.Controller(targets(), available=lambda: available)
    def revoke(*_):
        nonlocal available
        available = False
        return "已失效的内容"
    result, seen, executed, _ = run([READ, submit(), turn("不可发送")], state=state,
        complete_hook=revoke if where == "model" else None,
        execute_hook=revoke if where == "tool" else None)
    assert result.reason == "controller_source_changed" and not result.text
    assert len(seen) == (where != "before")
    assert len(executed) == (where == "tool")


def test_cancellation_propagates():
    def cancel(*_):
        raise asyncio.CancelledError()
    with pytest.raises(asyncio.CancelledError):
        run([READ], execute_hook=cancel)
    with pytest.raises(asyncio.CancelledError):
        run([READ], complete_hook=cancel)


def test_deadline_is_shared_after_reads(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(answer_agent.time, "monotonic", lambda: now[0])
    def read(*_):
        now[0] += 151
        return "迟到的资料"
    result, seen, executed, _ = run([READ, submit(), turn("越过时限")], execute_hook=read)
    assert result.reason == "timeout" and not result.text and len(seen) == len(executed) == 1


def test_new_arrivals_have_host_registered_refs_and_keep_tool_pairs():
    result, seen, _, state = run([READ, submit(plan(["a2"])), turn("按新消息说一句")],
                                arrivals=lambda _: "虚构补充消息")
    assert result.text and "a2" in state.observations
    roles = [m["role"] for m in seen[1][0]]
    tool = roles.index("tool")
    assert roles[tool - 1] == "assistant" and roles[tool + 1] == "user"


def test_shared_repair_covers_empty_output_and_body_guard():
    result, seen, _, _ = run([native_chat.Turn(False, reason="empty_answer"), submit(), turn("bad"), turn("safe")],
        accept=lambda text: text == "safe")
    assert not result.text and result.reason == "output_guard" and len(seen) == 3


def test_truncation_does_not_resurrect_partial_after_exhaustion():
    result, seen, _, _ = run([submit(), turn("截断内容", truncated=True), turn("再截断", truncated=True)])
    assert not result.text and len(seen) == 3 and result.reason == "controller_truncated"


def test_round_budget_has_no_hidden_wrapup_and_reserves_plan_and_body():
    result, seen, executed, _ = run([READ, submit(), turn("完成")], max_rounds=3)
    assert result.text and len(seen) == 3 and len(executed) == 1
    assert not any(s["function"]["name"] == "query_history" for s in seen[1][1])
    result, seen, executed, _ = run([turn("没提交"), submit(), turn("越界")], max_rounds=2)
    assert not result.text and len(seen) == 2 and not executed


def test_token_and_context_fuses_stop_before_next_call():
    result, seen, _, _ = run([submit(), turn("不调用")], token_budget=100)
    assert result.reason == "token_budget" and len(seen) == 1
    result, seen, _, _ = run([submit()], context_budget=10)
    assert result.reason == "controller_context_budget" and not seen


def test_candidate_replaces_old_protocol_but_disabled_loop_stays_legacy():
    result, seen, _, _ = run([turn("原行为", calls=[("choose_delivery", {"addressed_to_me": True})])], enabled=False)
    assert result.text == "原行为" and len(seen) == 1
    assert cc.POLICY not in str(seen)


def test_opportunity_and_name_gate_keep_original_admission_owner():
    admitted = []
    result, seen, _, _ = run([READ, submit(plan(addressed_to_me=False))], opportunity=True,
        name_mention_gate=lambda value: admitted.append(value) or False)
    assert admitted == [False] and result.reason == "speech_gate_opportunity"
    assert result.delivery.action == "silence" and len(seen) == 2


def test_opt_out_uses_existing_callback():
    state = cc.Controller(targets(), opt_out_enabled=True)
    committed = []
    result, _, _, _ = run([turn(calls=[("skip_reply", {"opt_out_minutes": 10})])],
                          state=state, commit_opt_out=committed.append)
    assert result.delivery.action == "silence" and committed == [10]


@pytest.mark.parametrize("refs", [["s1"], ["message:100"], ["current", "s1"]])
def test_host_registered_refs_are_accepted_without_parsing_source_bodies(refs):
    result, _, _, _ = run([submit(plan(refs)), turn("回答")])
    assert result.text

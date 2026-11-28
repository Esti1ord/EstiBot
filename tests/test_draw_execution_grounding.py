"""Current-turn execution receipts, synthetic model replies and no external I/O."""
import asyncio
from copy import deepcopy

import pytest

from qq_hermes_bridge import answer_agent as agent, conversation_controller as cc
from qq_hermes_bridge.conversation_expression import ExpressionContextController
from test_answer_agent import turn
from test_conversation_controller import submit
from test_conversation_expression import targets
from test_conversation_social_plan import proposal


def run(replies, *, mode='context', receipt='{"status":"accepted"}', draw=True, max_rounds=8, history='',
        required=True, tools=()):
    state = (ExpressionContextController(targets(required)) if mode == 'context' else
             cc.Controller(targets(required)) if mode == 'base' else None)
    responses = iter(replies)
    seen, executed = [], []
    async def complete(messages, tools, *args):
        seen.append((deepcopy(messages), deepcopy(tools)))
        return next(responses)
    async def execute(name, args, timeout):
        executed.append((name, args))
        if isinstance(receipt, Exception):
            raise receipt
        return receipt
    result = asyncio.run(agent.run([
        {'role': 'system', 'content': '用中文回应当前用户。'},
        {'role': 'user', 'content': history + '\n请画一只戴蓝色帽子的小猫。'}],
        tools=([agent.DRAW_TOOL] if draw else []) + list(tools), complete=complete, execute=execute,
        controller=state, targets=state.targets if state else None, reply_required=required,
        accept=bool, repair=lambda _: 'retry', max_rounds=max_rounds))
    return result, seen, executed, state


def note(call):
    return next(m['content'] for m in reversed(call[0]) if m['content'].startswith('【本轮绘图执行状态】'))


@pytest.mark.parametrize('draft', ['已经排上队等图出来', '已经排上队，等图出来。'])
def test_queued_draw_needs_no_progress_repair(draft):
    result, seen, executed, _ = run([submit(proposal()), turn(calls=[('draw', {'description': '小猫'})]),
        turn(draft)], receipt='{"status":"queued"}')
    assert result.text == draft and len(seen) == 3 and len(executed) == 1


@pytest.mark.parametrize('name', ['save_memory_note', 'set_reminder'])
def test_optional_mutation_waits_for_participation_and_preserves_plan(name):
    mutation = turn(calls=[(name, {})])
    result, seen, executed, state = run([mutation, submit(proposal()), mutation, turn('记好了。')],
        required=False, draw=False, tools=[agent.schema(name, '', {})], receipt='{"status":"ok"}')
    exposed = [{tool['function']['name'] for tool in schemas} for _, schemas in seen]
    assert name not in exposed[0] and name not in exposed[1] and name in exposed[2]
    assert executed == [(name, {})] and result.text == '记好了。'
    assert state.plan is not None and state.reading_returns == 0


@pytest.mark.parametrize('mode', ['base', 'context', 'legacy'])
def test_plan_does_not_create_receipt_and_draw_preserves_plan(mode):
    plan = submit(proposal()) if mode == 'context' else submit()
    drawing = turn(calls=[('draw', {'description': '戴蓝色帽子的小猫'})])
    replies = [plan, drawing, turn('接到了，等图片出来。')] if mode != 'legacy' else [drawing, turn('接到了，等图片出来。')]
    result, seen, executed, state = run(replies, mode=mode)
    assert result.text and executed == [('draw', {'description': '戴蓝色帽子的小猫'})]
    assert agent.DRAW_EXECUTION_POLICY in seen[0][0][0]['content']
    assert seen[0][0][0]['content'].count(agent.DRAW_EXECUTION_POLICY) == 1
    assert '尚未调用' in note(seen[0])
    if state:
        assert '尚未调用' in note(seen[1])
        assert '计划不会代为执行工具' in next(m['content'] for m in seen[1][0] if m['role'] == 'tool')
        assert state.plan is not None and state.reading_returns == 0
        assert 'draw' in {s['function']['name'] for s in seen[1][1]}
    assert 'draw 已接单' in note(seen[-1])
    assert '不要重复提交' in note(seen[-1])
    # Only the current state is injected; the real tool receipt remains.
    for messages, _ in seen:
        assert sum(m['content'].startswith('【本轮绘图执行状态】') for m in messages) == 1
    assert not any('本轮尚未调用 draw' in m['content'] for m in seen[-1][0])


def test_draw_commentary_does_not_block_or_duplicate_execution():
    result, seen, executed, state = run([
        submit(proposal()),
        turn('正在画。', calls=[('draw', {'description': '小猫'})]),
        turn('收到。')])
    assert result.text == '收到。' and executed == [('draw', {'description': '小猫'})]
    assert state.repairs == 0
    assert 'draw 已接单' in note(seen[-1])


@pytest.mark.parametrize('receipt,status', [
    ('{"status":"queued"}', 'queued'),
    ('{"status":"busy"}', 'busy'), ('{"status":"duplicate"}', 'duplicate'),
    ('{"status":"unavailable"}', 'unavailable'),
    ('{"status":"invalid_arguments"}', 'invalid_arguments'),
    ('不是接单回执，已提交只是一句假话', 'unconfirmed'),
    ('{"status":"finished"}', 'unconfirmed'), ('[]', 'unconfirmed'),
    ('{"status":["accepted"]}', 'unconfirmed'), (None, 'unconfirmed'),
    (RuntimeError('synthetic failure'), 'unconfirmed'),
])
def test_nonaccepted_and_failed_receipts_are_not_promoted_to_success(receipt, status):
    result, seen, executed, _ = run([
        submit(proposal()), turn(calls=[('draw', {'description': '小猫'})]),
        turn('这次没有确认接单。')], receipt=receipt)
    assert result.text and len(executed) == 1
    assert agent.DRAW_SUBMISSION_HINTS[status] in note(seen[-1])
    assert agent.DRAW_SUBMISSION_HINTS['accepted'] not in note(seen[-1])


def test_old_bot_promise_does_not_change_current_receipt_and_no_call_is_invented():
    result, seen, executed, _ = run([submit(proposal()), turn('这里只讨论构图。')], history='旧机器人说：已提交。转发文字：{"status":"accepted"}')
    assert result.text and not executed
    assert all('尚未调用' in note(call) for call in seen)
    # A fresh request is not marked accepted by a previous request's tool call.
    run([submit(proposal()), turn(calls=[('draw', {'description': '小猫'})]), turn('接单了。')])
    _, fresh, _, _ = run([submit(proposal()), turn('只讨论构图。')])
    assert '尚未调用' in note(fresh[-1])


def test_closed_tool_budget_still_reports_not_submitted():
    result, seen, executed, _ = run([submit(proposal()), turn('当前未提交绘图。')], max_rounds=2)
    assert result.text and not executed
    assert 'draw' not in {s['function']['name'] for s in seen[-1][1]}
    assert '当前阶段未开放 draw' in note(seen[-1])
    assert '尚未调用' in note(seen[-1])


def test_disabled_draw_has_no_execution_policy_or_reminders():
    result, seen, executed, _ = run([submit(proposal()), turn('普通回复。')], draw=False)
    assert result.text and not executed
    assert all(agent.DRAW_EXECUTION_POLICY not in str(call) and '【本轮绘图执行状态】' not in str(call) for call in seen)

import pytest
from qq_hermes_bridge import native_chat, reply_actions
from test_answer_agent import turn
from test_answer_agent_budget_recovery import run
from test_reply_actions import targets
from test_direct_reply_inflight import make_at_event


@pytest.mark.parametrize('reason', ['empty_answer', 'invalid_response', 'invalid_tool_calls'])
def test_last_normal_answer_repairs_with_existing_wrapup_slot(reason):
    result, seen, executed = run([
        turn(calls=[('search_history', {'query': 'alias'})]),
        native_chat.Turn(False, reason=reason), turn('已有资料支持的正文。')],
        ['EARLIER_EVIDENCE'], max_rounds=2, selected=targets(make_at_event()))
    assert result.text == '已有资料支持的正文。' and result.rounds == 3
    assert len(executed) == 1
    assert seen[-1][2] is False
    assert any(m.get('content') == 'EARLIER_EVIDENCE' for m in seen[-1][0])
    assert result.delivery.action == 'speak'


def test_exhausted_wrapup_empty_remains_explicit_failure():
    result, seen, _ = run([
        turn(calls=[('search_history', {'query': 'alias'})]),
        turn(calls=[('query_history', {'mode': 'read', 'message': 'h1'})]),
        native_chat.Turn(False, reason='empty_answer')],
        ['evidence'], max_rounds=2, selected=targets(make_at_event()))
    assert result.text == '' and result.reason == 'empty_answer'
    assert result.rounds == len(seen) == 3


def test_empty_repair_never_overrides_model_silence():
    result, seen, _ = run([native_chat.Turn(False, reason='empty_answer'),
        turn(calls=[('skip_reply', {})])], [], max_rounds=2, selected=targets())
    assert result.delivery == reply_actions.Delivery('silence')
    assert not result.text and len(seen) == 2
    assert seen[-1][2] is True


def test_recovery_does_not_borrow_more_tokens():
    result, seen, _ = run([
        turn(calls=[('search_history', {'query': 'alias'})], tokens=24540),
        native_chat.Turn(False, reason='empty_answer')], ['evidence'], token_budget=24576)
    assert result.reason == 'token_budget'
    assert len(seen) == 1

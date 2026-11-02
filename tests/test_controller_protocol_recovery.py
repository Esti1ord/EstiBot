import asyncio
import json

from qq_hermes_bridge import conversation_controller as cc, runtime_stats
from qq_hermes_bridge.conversation_expression import ExpressionContextController
from test_answer_agent import turn
from test_conversation_controller import run, submit, READ
from test_conversation_expression import targets
from test_conversation_social_plan import proposal
from test_conversation_controller_runtime import configure
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP


def names(call):
    return {t['function']['name'] for t in call[1]}


def test_accepted_plan_hides_choose_until_read_invalidates_it():
    result, calls, executed, _ = run([submit(proposal()), READ, submit(proposal()), turn('正文。')],
                                    state=ExpressionContextController(targets()))
    assert result.text and len(executed) == 1
    assert ['choose_delivery' in names(c) for c in calls] == [True, False, True, False]


def test_bad_reference_gets_specific_feedback_and_keeps_one_repair():
    bad = proposal()
    bad['turn_plan']['focus_refs'] = ['197']
    events = []
    result, calls, executed, state = run([submit(bad), submit(proposal()), turn('正文。')],
        state=ExpressionContextController(targets()), observe=lambda s, d: events.append((s, d)))
    assert result.text and state.repairs == 1 and not executed
    assert 'message:' in next(m['content'] for m in calls[1][0] if m['role'] == 'tool')
    errors = [d for s, d in events if s == 'controller_protocol']
    assert errors == [{'reason': 'controller_focus_refs', 'round': 1, 'repair_available': True}]
    failed, calls, _, _ = run([submit(bad), submit(bad)], state=ExpressionContextController(targets()))
    assert not failed.text and failed.reason == 'controller_protocol' and len(calls) == 2


def test_stale_repeated_plan_is_rejected_with_actionable_next_step():
    state = ExpressionContextController(targets())
    result, calls, _, _ = run([submit(proposal()), submit(proposal()), turn('保留计划的正文。')], state=state)
    assert result.text and state.repairs == 1
    assert 'choose_delivery' not in names(calls[1])
    assert '不重复提交旧计划' in [m['content'] for m in calls[2][0] if m['role'] == 'tool'][-1]


def test_protocol_statistics_drop_content_unknown_codes_and_raw_identifiers():
    data = runtime_stats.sanitize_stat_fields('controller_protocol', {
        'reason': 'private-content', 'round': 2, 'repair_available': False,
        'interaction_id': 'a'*20, 'group_id': 101, 'arguments': 'private-args',
        'message': 'private-message', 'error': 'private-error'})
    assert data == {'type': 'runtime_stat', 'stat': 'controller_protocol', 'reason': 'unknown',
                    'round': 2, 'repair_available': False, 'interaction_id': 'a'*20}
    assert cc.protocol_error_code(ValueError('private-content')) == 'unknown'
    assert cc.protocol_error_code(json.JSONDecodeError('private', 'private', 0)) == 'json'


def test_runtime_persists_fixed_subreason_with_existing_request_hash(monkeypatch):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'CONVERSATION_CANDIDATE_STAGE', 'context')
    event = make_at_event(message_id=51)
    seen = []
    monkeypatch.setattr(bridge, 'runtime_stat', lambda s, **d: seen.append((s, d)))
    async def complete(*args, **kwargs):
        return submit({'turn_plan': {'point': '虚构要点', 'focus_refs': ['outside'],
            'action': 'answer', 'addressee': {'kind': 'group', 'ref': ''}}})
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    result, _ = asyncio.run(bridge.generate_direct_agent_reply(bridge.build_prompt(event, '虚构问题'), GROUP, event, {}, '虚构问题'))
    assert result['generation_failed']
    errors = [runtime_stats.sanitize_stat_fields(s, d) for s, d in seen if s == 'controller_protocol']
    assert len(errors) == 2 and errors[0]['interaction_id'] == bridge.runtime_interaction_id(event)
    assert [r['repair_available'] for r in errors] == [True, False]
    assert all(r['reason'] == 'controller_focus_refs' for r in errors)
    assert '虚构' not in str(errors)

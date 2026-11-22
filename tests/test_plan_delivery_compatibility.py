"""Live-shaped plan regressions using invented people and mocked delivery."""
import asyncio
from copy import deepcopy

import pytest

from qq_hermes_bridge.conversation_controller import Controller
from qq_hermes_bridge.conversation_expression import ExpressionContextController
from test_answer_agent import turn
from test_conversation_controller import run, submit
from test_conversation_controller_runtime import configure
from test_conversation_social_plan import targets, proposal
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP


@pytest.mark.parametrize('cls', [Controller, ExpressionContextController])
def test_only_point_is_required_for_an_ordinary_reply(cls):
    state = cls(targets(True))
    value = {'turn_plan': {'point': '回应当前问题。'}}
    result, calls, executed, _ = run([submit(value), turn('可以。')], state=state, required=True)
    assert result.text == '可以。' and result.rounds == 2 and state.repairs == 0
    assert result.delivery.addressee_id == '222'
    assert result.delivery.mention_ids == () and not result.delivery.reply_id
    assert state.plan.focus_refs == ('current',) and not executed
    schema = next(t['function']['parameters'] for t in calls[0][1]
                  if t['function']['name'] == 'choose_delivery')
    assert schema['properties']['turn_plan']['required'] == ['point']


@pytest.mark.parametrize('cls', [Controller, ExpressionContextController])
@pytest.mark.parametrize('duplicate', [False, True])
def test_nested_quote_and_mentions_need_no_repair_and_preserve_input(cls, duplicate):
    state = cls(targets(True))
    value = {'turn_plan': {'point': '回应当前问题。', 'reply_to': 'm2', 'mentions': ['p2']}}
    if cls is ExpressionContextController:
        value['turn_plan'].update(action='banter', addressee={'kind': 'person', 'ref': 'p1'})
    if duplicate:
        value.update(reply_to='m2', mentions=['p2'])
    original = deepcopy(value)
    result, calls, executed, _ = run([submit(value), turn('接一句。')], state=state, required=True)
    assert value == original
    assert result.text and len(calls) == 2 and state.repairs == 0 and not executed
    assert result.delivery.addressee_id == '222'
    assert result.delivery.reply_id == '199' and result.delivery.mention_ids == ('333',)


@pytest.mark.parametrize('recipient,expected', [('p2', '333'), ('acct:333', '333'), ('', '')])
def test_recipient_accepts_simple_directory_keys(recipient, expected):
    state = ExpressionContextController(targets(True))
    value = {'turn_plan': {'point': '打个招呼。', 'addressee': recipient}}
    delivery, _ = state.choose(value, addressed_required=False, invitation_required=False)
    assert delivery.addressee_id == expected and not delivery.mention_ids


@pytest.mark.parametrize('field,inner,outer', [
    ('mentions', ['p1'], ['p2']), ('reply_to', 'm1', 'm2'),
    ('addressed_to_me', True, False), ('opt_out_minutes', 5, 10),
])
def test_conflicting_control_values_never_commit_or_send(field, inner, outer):
    state = ExpressionContextController(targets(), opt_out_enabled=True)
    value = proposal(**{field: outer})
    value['turn_plan'][field] = inner
    with pytest.raises(ValueError, match='controller_delivery_conflict'):
        state.choose(value, addressed_required=True, invitation_required=True)
    assert state.plan is state.action is state.addressee is None
    result, calls, executed, _ = run([submit(value), submit(value)], state=state)
    assert not result.text and result.delivery is None and not executed
    assert '同一发送字段' in next(m['content'] for m in calls[1][0] if m['role'] == 'tool')


@pytest.mark.parametrize('field,value', [
    ('mentions', ['foreign']), ('mentions', ['p3']), ('reply_to', 'foreign'),
    ('focus_refs', ['foreign']), ('addressed_to_me', False), ('opt_out_minutes', True),
])
def test_compatibility_does_not_bypass_targets_sources_or_participation(field, value):
    state = ExpressionContextController(targets(), opt_out_enabled=True)
    args = {'turn_plan': {'point': '不能发送。', field: value}}
    if field != 'addressed_to_me':
        args['addressed_to_me'] = True
    with pytest.raises(ValueError):
        state.choose(args, addressed_required=True, invitation_required=True)
    assert state.plan is state.action is state.addressee is None


def test_nested_opt_out_keeps_existing_control_owner():
    state = ExpressionContextController(targets(True), opt_out_enabled=True)
    value = {'turn_plan': {'point': '暂时退场。', 'opt_out_minutes': 5}}
    _, minutes = state.choose(value, addressed_required=False, invitation_required=False)
    assert minutes == 5


def test_runtime_recovers_live_shape_without_retry_or_duplicate_send(monkeypatch):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'CONVERSATION_CANDIDATE_STAGE', 'context')
    value = {'turn_plan': {'point': '回应当前提问，提醒当前发言者。', 'action': 'banter',
             'addressee': {'kind': 'person', 'ref': 'p1'}, 'mentions': ['p1'], 'reply_to': '51'}}
    replies = iter([submit(value), turn('接住了。')])
    calls, sent = [], []

    async def complete(messages, tools, **kwargs):
        calls.append(messages)
        return next(replies)

    async def send(group, message):
        sent.append(message)
        return {'status': 'ok', 'data': {'message_id': 61}}

    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, {
        'event': make_at_event(message_id=51), 'user_text': '说两句', 'trigger': 'at'}))
    assert result['replied'] and len(sent) == 1 and len(calls) == 2
    assert {'type': 'at', 'data': {'qq': '111'}} in sent[0]
    assert {'type': 'reply', 'data': {'id': '51'}} in sent[0]

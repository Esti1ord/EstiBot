"""Outer conversational address is independent of quoted/content referents.

Invented examples and scripted model outputs verify contracts, not comprehension.
"""
from dataclasses import replace

import pytest

from qq_hermes_bridge import reply_actions
from qq_hermes_bridge.answer_policy import CONVERSATION_POLICY
from qq_hermes_bridge.conversation_expression import ExpressionContextController
from test_answer_agent import turn
from test_conversation_controller import run, submit
from test_conversation_expression import targets
from test_conversation_social_plan import proposal
from test_turn_understanding import entity, proposal as understanding_proposal
from test_turn_understanding import run as understanding_run, submit as understanding_submit


@pytest.mark.parametrize('required', [False, True])
@pytest.mark.parametrize('action,body', [
    ('answer', '这段写的是小说里两个人分别时的选择。'),
    ('banter', '一个赶路，一个守城，分工倒挺明确。'),
])
def test_addressed_quote_can_receive_a_reply_without_becoming_about_bot(required, action, body):
    quoted = '你向北走，我留在旧城。'
    selected = targets(required)
    selected = replace(selected, messages=selected.messages[:-1]+(
        ('m0','200','p1','Esti，看看这句：'+quoted,'current'),), quoted_message_ids=())
    state = ExpressionContextController(selected, view_refs=('s1',))
    value = proposal(action=action,ref='p1',addressed_to_me=True)
    value['turn_plan']['point'] = '回应小说句子的含义或表达，人物仍属于所给文本。'
    if required:
        value.pop('addressed_to_me')  # Real @ must not acquire a new decision round.
    result, seen, executed, _ = run([submit(value),turn(body)],state=state,required=required)
    assert result.text == body and result.rounds == 2 and not executed
    assert result.delivery.addressee_id == '222'
    assert not result.delivery.mention_ids
    for messages, *_ in seen:
        system = '\n'.join(m['content'] for m in messages if m['role']=='system')
        assert system.count(CONVERSATION_POLICY)==1
        assert '和内容是否关于你是两回事' in system
    assert quoted in state.expression_context()['current_message']['preview']
    assert state.expression_context()['selected_addressee']['account']=='acct:222'
    assert not required or all(t['function']['name']!='skip_reply' for t in seen[0][1])


def test_optional_schema_owners_share_outer_address_definition():
    selected = targets()
    variants = [selected.control_schemas(participation_pending=True),
                ExpressionContextController(selected).schemas(required=False,addressed_required=True)]
    for tools in variants:
        choice = next(t['function'] for t in tools if t['function']['name']=='choose_delivery')
        assert choice['parameters']['properties']['addressed_to_me']['description']==reply_actions.ADDRESS_DESCRIPTION
        assert 'addressed_to_me' in choice['parameters']['required']


def test_legacy_understanding_can_address_bot_while_proposition_remains_external():
    value=understanding_proposal()
    value['speech_act']='递来小说句子征求反应'
    value['propositions']=[{'subject':entity('external',label='小说中的说话人'),
        'relation':'在引文中说自己留在旧城，让对方北行',
        'object':entity('external',label='小说中的受话人'),'polarity':'affirmed'}]
    value['unresolved']=[]
    body='这句把两个人选的路并排写出来了。'
    result, seen, executed, _, state=understanding_run([
        understanding_submit(value), turn(body,calls=[('choose_delivery',{'addressed_to_me':True})])])
    assert result.text==body and not executed and state.addressed_to_bot()
    assert state.proposal['propositions']==value['propositions']
    assert all(e['kind']=='external' for p in state.proposal['propositions'] for e in (p['subject'],p['object']))
    assert '不写引文原本对谁说' in seen[0][0][0]['content']

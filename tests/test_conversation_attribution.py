"""S2 checks prompt scope and protocol compatibility, not model comprehension."""
from dataclasses import replace
import json
from pathlib import Path

import pytest

from qq_hermes_bridge import conversation_controller as cc
from qq_hermes_bridge.conversation_expression import ExpressionContextController
from test_answer_agent import turn
from test_conversation_controller import run, submit
from test_conversation_expression import targets
from test_conversation_social_plan import proposal


CASES = json.loads((Path(__file__).parent / 'fixtures/conversation_attribution_s2.json').read_text())['cases']


@pytest.mark.parametrize('case', CASES, ids=lambda c: c['id'])
def test_attribution_plans_need_no_new_fields_calls_or_spoken_disclaimer(case):
    base = targets(True)
    history = tuple((f'm{i}', str(i), 'p1' if r['account'] == '222' else 'p2',
                     r['text'], 'history') for i, r in enumerate(case['history'], 1))
    current = ('m0', '200', 'p1', case['current'], 'current')
    state = ExpressionContextController(replace(base, messages=history + (current,),
        quoted_message_ids=(case['quote'],) if case['quote'] else ()))
    value = proposal(ref='p1')
    value['turn_plan'].update(point=case['point'], focus_refs=case['refs'])
    result, calls, executed, _ = run([submit(value), turn(case['body'])], state=state, required=True)
    assert result.text == case['body'] and result.rounds == 2 and not executed
    assert result.delivery.addressee_id == '222'
    # Guidance is available before planning, rather than only after a possibly
    # mistaken plan has been accepted. Nothing adds a separate reasoning table.
    system = '\n'.join(m['content'] for m in calls[0][0] if m['role'] == 'system')
    assert system.count(cc.POLICY) == 1
    schema = next(t['function'] for t in calls[0][1] if t['function']['name'] == 'choose_delivery')
    plan = schema['parameters']['properties']['turn_plan']
    assert set(plan['properties']) == {'point', 'focus_refs', 'unresolved', 'action', 'addressee'}
    assert plan['properties']['point']['maxLength'] == 240
    assert set(plan['required']) == {'point', 'focus_refs', 'action', 'addressee'}


def test_ordinary_native_path_does_not_receive_controller_attribution_guidance():
    result, calls, _, _ = run([turn('普通回复。')], enabled=False, required=True)
    assert result.text == '普通回复。'
    assert cc.POLICY not in str(calls[0][0])
    schema = next(t['function'] for t in calls[0][1] if t['function']['name'] == 'choose_delivery')
    assert 'turn_plan' not in schema['parameters']['properties']

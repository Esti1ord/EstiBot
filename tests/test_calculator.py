import asyncio
import json

import pytest

from qq_hermes_bridge import calculator
from test_answer_agent import turn
from test_conversation_controller_runtime import configure
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP


@pytest.mark.parametrize('expression,expected', [
    ('8*7', '56'), ('0.1+0.2', '0.3'), ('(24-20)+4', '8'),
    ('(500-80)*2', '840'), ('8000*(1-20/100)', '6400'),
    ('1500/1000', '1.5'), ('-(3+2)/2', '-2.5'), ('1e3 / 4', '250'), ('-0', '0'),
    ('2**10', '1024'), ('(5/8)**7', '0.037252902984619140625'),
])
def test_arithmetic_decimal_units_and_assumptions(expression, expected):
    result = json.loads(calculator.calculate(expression))
    assert result == {'ok': True, 'expression': expression, 'result': expected, 'rounded': False}


def test_integer_power_supports_small_probabilities():
    res = json.loads(calculator.calculate('(5/8)**40'))
    assert res['ok'] is True
    assert res['result'].startswith('0.00000000684227765783602')


@pytest.mark.parametrize('expression,error', [
    ('1/0', 'division_by_zero'), ('0**-1', 'division_by_zero'),
    ('2**1000000', 'result_out_of_range'), ('2**0.5', 'unsupported_expression'),
    ('__import__("os").system("echo secret")', 'unsupported_expression'),
    ('(1).__class__', 'unsupported_expression'), ('True+1', 'unsupported_expression'),
    ('[1]*3', 'unsupported_expression'), ('x+1', 'unsupported_expression'),
    ('1e200', 'result_out_of_range'), ('1e-200', 'result_out_of_range'),
    ('1e100*10', 'result_out_of_range'), ('', 'invalid_expression'),
    (None, 'invalid_expression'), ('9'*513, 'invalid_expression'),
    ('+', 'invalid_expression'), ('1+'*90+'1', 'expression_too_complex'),
])
def test_unsupported_or_unbounded_inputs_return_fixed_errors(expression, error):
    assert json.loads(calculator.calculate(expression)) == {'ok': False, 'error': error}


def test_rounding_is_explicit_and_context_does_not_leak():
    assert json.loads(calculator.calculate('1/3'))['rounded'] is True
    assert json.loads(calculator.calculate('1/4'))['rounded'] is False


@pytest.mark.parametrize('enrolled', [True, False])
def test_actual_runtime_exposes_and_executes_only_in_controller_scope(monkeypatch, enrolled):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'CONVERSATION_CANDIDATE_STAGE', 'context')
    if not enrolled:
        monkeypatch.setattr(bridge, 'CONVERSATION_CONTROLLER_ENABLED', False)
    event = make_at_event(message_id=51)
    seen = []
    async def complete(messages, tools, **kwargs):
        seen.append(messages)
        names = {t['function']['name'] for t in tools}
        if not enrolled:
            assert 'calculate' not in names
            return turn('普通回复。')
        if len(seen) == 1:
            assert 'calculate' in names
            return turn(calls=[('calculate', {'expression': '8*7'})])
        if len(seen) == 2:
            observation = json.loads(next(m['content'] for m in messages if m['role'] == 'tool'))
            assert json.loads(observation['content'])['result'] == '56'
            return turn(calls=[('choose_delivery', {'turn_plan': {'point': '八乘七等于五十六。',
                'focus_refs': ['o1'], 'action': 'answer', 'addressee': {'kind': 'group', 'ref': ''}}})])
        return turn('56。')
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    result, _ = asyncio.run(bridge.generate_direct_agent_reply(bridge.build_prompt(event, '8乘7'), GROUP, event, {}, '8乘7'))
    assert result['ok'] and result['reply'] == ('56。' if enrolled else '普通回复。')
    assert len(seen) == (3 if enrolled else 1)

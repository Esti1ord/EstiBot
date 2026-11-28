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


@pytest.mark.parametrize('expression,expected', [
    ('pi', '3.141592653589793238462643383279503'), ('e', '2.718281828459045235360287471352662'),
    ('abs(-2.50)', '2.5'), ('round(2.5)', '2'), ('round(1.375, 2)', '1.38'),
    ('round(350, -2)', '400'), ('round(1e100, 28)', '1' + '0' * 100), ('sqrt(2.25)', '1.5'),
    ('exp(0)', '1'), ('round(exp(1)-e,28)', '0'), ('ln(1)', '0'), ('log(1)', '0'),
    ('log10(100)', '2'), ('round(log2(8))', '3'), ('round(log(81,3))', '4'),
    ('sin(pi/2)', '1'), ('cos(0)', '1'), ('round(tan(pi/4),12)', '1'),
    ('factorial(0)', '1'), ('factorial(10)', '3628800'), ('comb(500,2)', '124750'),
    ('perm(500,2)', '249500'), ('comb(2,3)', '0'), ('min(-1,2)', '-1'),
    ('max((2,1+4))', '5'), ('mean([0.1,0.2])', '0.15'), ('sum(1,2,3)', '6'),
    ('sum([' + ','.join(['1'] * 64) + '])', '64'), ('mean(' + ','.join(['2'] * 64) + ')', '2'),
])
def test_stem_results(expression, expected):
    assert json.loads(calculator.calculate(expression))['result'] == expected


@pytest.mark.parametrize('expression', ['pi-pi', 'e', 'cos(0)', 'round(2.5)', 'sqrt(2)', 'ln(2)'])
def test_stem_inexact_flag(expression):
    assert json.loads(calculator.calculate(expression))['rounded'] is True


@pytest.mark.parametrize('error,expressions', [
    ('invalid_expression', ['abs()', 'sqrt(-1)', 'round(1,1.1)', 'round(1,-29)', 'round(1,29)',
                            'ln(0)', 'log2(-2)', 'log10(0)', 'log(4,-1)', 'log(4,1)',
                            'factorial(-1)', 'factorial(2.5)', 'comb(1,-1)', 'perm(2.5,1)',
                            'mean([])', 'sum()', 'min(())', 'max(' + ','.join(['1'] * 65) + ')']),
    ('result_out_of_range', ['exp(-236)', 'exp(235)', 'sin(1e10)', 'cos(-1e10)', 'tan(pi/2)',
                             'factorial(1e100)', 'factorial(200)', 'comb(501,0)', 'perm(1,501)',
                             'comb(500,250)', 'perm(200,100)']),
    ('unsupported_expression', ['(lambda:1)()', 'abs(True)', 'sum(["1"])', 'sqrt([4])',
                                'sum([1],[2])', 'sum([[1]])', 'sum(i for i in [1])', '[1][0]',
                                '(1).real', 'round(1,ndigits=0)', 'abs(*[1])', '(1,2)', 'pi()']),
    ('expression_too_complex', ['abs(' * 33 + '1' + ')' * 33]),
])
def test_stem_rejections(error, expressions):
    for expression in expressions:
        assert json.loads(calculator.calculate(expression)) == {'ok': False, 'error': error}, expression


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

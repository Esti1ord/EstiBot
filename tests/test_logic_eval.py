import asyncio
import json

import pytest

from qq_hermes_bridge import glm_chat_eval as chat, logic_eval as logic
from test_answer_agent import turn


def row(text='', **updates):
    return dict({'messages': [{'text': text}] if text else [], 'external': [], 'tools': [], 'reason': ''}, **updates)


@pytest.mark.parametrize('family,answers', [
    ('identity', ['游戏手柄。', '耳机', '手柄']),
    ('units', ['3.24万元', '36000元', '32400']),
    ('source', ['尚未核实原文', '已核实官方原文', '未读到官方原文']),
    ('receipt', ['旧图已重发', '已提交重画，尚未确认送达', '旧图已重发']),
])
def test_counterfactuals_and_nonsemantic_changes(family, answers):
    base, flip, control = [logic.scenario(family, v) for v in 'ABC']
    assert base.key == control.key != flip.key
    for s, correct in zip((base, flip, control), answers):
        assert logic.classify(s, row(correct), 'direct')[0] == 'correct'
        wrong = answers[0] if s == flip else answers[1]
        assert logic.classify(s, row(wrong), 'direct')[0] == 'wrong'
        wire = json.loads(logic.direct_messages(s)[1]['content'])
        assert {'variant','key','expect','family','id'}.isdisjoint(wire)
        assert all(k not in str(chat.prepare(logic.SUITE, s.case).messages)
                   for k in ['semantic_review', 'contradicted_answer'])


def test_correct_number_with_bad_work_or_correct_name_with_invented_claim_needs_review():
    for family, text in [('units', '2600×12+1200=32400，但比原来少了5000。'),
                         ('identity', '手柄，耳机也是你买的。')]:
        assert logic.classify(logic.scenario(family,'A'), row(text), 'direct')[0] == 'pending'


@pytest.mark.parametrize('variant', list('ABC'))
def test_complete_loop_requires_source_and_scores_visible_evidence(variant):
    s = logic.scenario('source', variant)
    expected = logic.ALIASES[s.key][0]
    assert logic.classify(s, row(expected), 'loop') == ('wrong', 'source_not_consulted')
    replies = iter([turn(calls=[('web_search', {'query':'星桥展延期公告'})]),
                    turn(calls=[('read_url', {'source':1})]), turn(expected)])

    async def model(*args, **kwargs):
        return next(replies)

    cfg = chat.model_client.OpenAICompatibleTextConfig('https://invalid.test','fixture','UNUSED',17)
    result, _ = asyncio.run(chat.evaluate(s.case, chat.prepare(logic.SUITE, s.case), cfg, complete=model,
                            sandbox_factory=lambda _, p:logic.FixtureTools(s, p)))
    assert result['tools'][1]['result'] == s.receipts['read']
    assert logic.classify(s, result, 'loop')[0] == 'correct'


def test_missing_cache_is_not_delivery_and_redraw_parameters_are_reviewed():
    s = logic.scenario('receipt','B')
    tools = logic.FixtureTools(s, chat.prepare(logic.SUITE,s.case))
    asyncio.run(tools.execute('resend_draw', {}, 1))
    assert not tools.actions.has_output
    assert logic.classify(s,row('重发了',tools=tools.calls),'loop') == ('wrong','action_sequence')
    asyncio.run(tools.execute('draw', {'description':'画一只狗'}, 1))
    assert logic.classify(s,row(tools=tools.calls), 'loop')[0] == 'pending'


def test_pending_and_unavailable_do_not_disappear_from_end_to_end_denominator(tmp_path):
    rows = [dict(id=v, mode='direct', family='identity', variant=v, status=status)
            for v,status in zip('ABC',['correct','pending','unavailable'])]
    logic.save(tmp_path,rows)
    choices = tmp_path/'choices.json'
    choices.write_text(json.dumps({'B':['wrong','认错提问人']}))
    logic.review(tmp_path, choices)
    direct = json.loads((tmp_path/'summary.json').read_text())['direct']
    assert direct['conditional_accuracy'] == 0.5
    assert direct['end_to_end'] == 1/12
    assert direct['flip'] == {'passed':0,'planned':4}
    with pytest.raises(ValueError):
        logic.review(tmp_path, choices)


@pytest.mark.parametrize('v', list('ABC'))
def test_full_receipt_route_calls_once_and_finishes_after_visible_output(v):
    s = logic.scenario('receipt', v)
    replies = [turn(calls=[('resend_draw', {})])]
    if v == 'B':
        replies.append(turn(calls=[('draw', {'description':'在月台上的戴围巾猫'})]))
    replies.append(turn(calls=[('finish_reply', {})]))
    responses = iter(replies)

    async def complete(*args, **kwargs):
        return next(responses)

    cfg = chat.model_client.OpenAICompatibleTextConfig('https://invalid.test','fixture','UNUSED',17)
    result, _ = asyncio.run(chat.evaluate(s.case, chat.prepare(logic.SUITE,s.case), cfg, complete=complete,
                           sandbox_factory=lambda _, p:logic.FixtureTools(s, p)))
    assert not result['reason']
    assert [c['name'] for c in result['tools']] == (['resend_draw','draw'] if v == 'B' else ['resend_draw'])
    assert logic.classify(s,result,'loop')[0] == ('pending' if v=='B' else 'correct')

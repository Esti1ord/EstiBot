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
    assert logic.classify(s,row(tools=tools.calls), 'loop') == ('wrong','missing_receipt')
    assert logic.classify(s,row(tools=tools.calls,external=[vars(m) for m in tools.actions.external]), 'loop')[0] == 'pending'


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


@pytest.mark.parametrize('split', ['dev','blind'])
@pytest.mark.parametrize('family', logic.FAMILIES)
def test_complete_stack_keys_and_visible_wire(split, family):
    a,b,c = [logic.scenario(family,v,split) for v in 'ABC']
    assert a.key == c.key != b.key
    for s in (a,b,c):
        wire = json.loads(logic.direct_messages(s)[1]['content'])
        assert set(wire).isdisjoint({'answers','possible','variant','split','expect','key'})
        assert logic.prepare(s).controller
        if not s.answers:
            continue
        for answer in s.answers:
            status = logic.classify(s,row(answer),'direct')[0]
            assert status == ('pending' if family=='participation' and s.key!='沉默' else 'correct')
        other = b if s!=b else a
        assert logic.classify(s,row(other.answers[0]),'direct')[0]=='wrong'
        assert logic.classify(s,row(''), 'direct')[0]=='unavailable'


def test_order_set_and_recalled_evidence():
    assert logic.scenario('order','B').case['possible']==['丙','乙','甲']
    assert logic.scenario('order','B','blind').case['possible']==['竹篮','铁盒']
    s = logic.scenario('revision','B','blind')
    assert '今晚' not in str(logic.direct_messages(s)) + str(logic.prepare(s).messages)
    assert logic.classify(logic.scenario('units','B','blind'),row('1420厘米'),'direct')[0]=='correct'


@pytest.mark.parametrize('split',['dev','blind'])
def test_hidden_forward_requires_actual_tool_and_uses_inner_author(split):
    s = logic.scenario('perspective','B',split)
    p = logic.prepare(s)
    assert s.case['forward']['original']['text'] not in str(p.messages)
    assert 'read_shared_message' in {t['function']['name'] for t in p.tools}
    tools = logic.FixtureTools(s,p)
    asyncio.run(tools.execute('read_shared_message', {'record':2},1))
    assert logic.classify(s,row(s.key,tools=tools.calls),'loop')[0]=='wrong'
    result = json.loads(asyncio.run(tools.execute('read_shared_message', {'record':1},1)))
    inner = result.get('quote',result)
    assert '山雀' in inner['author'] and '青禾' in inner['addressee']
    assert logic.classify(s,row(s.key,tools=tools.calls),'loop')[0]=='correct'


def test_only_explicit_successful_silence_counts():
    s = logic.scenario('participation','B')
    cfg = chat.model_client.OpenAICompatibleTextConfig('https://invalid.test','fixture','UNUSED',17)
    async def skip(*args,**kwargs):
        return turn(calls=[('skip_reply',{})])
    result,_ = asyncio.run(chat.evaluate(s.case,logic.prepare(s),cfg,complete=skip))
    assert logic.classify(s,result,'loop')==('correct','explicit_silence')
    assert logic.classify(s,row(reason='timeout',decision='silence'),'loop')[0]=='unavailable'
    assert logic.classify(s,row('沉默',decision='speak'),'loop')[0]=='wrong'


def test_blind_interleaved_matrix_end_to_end(tmp_path):
    cfg = chat.model_client.OpenAICompatibleTextConfig('https://invalid.test','fixture','UNUSED',17)
    async def fixed(*args, **kwargs):
        return turn('需要评审这句。')
    path = tmp_path/'matrix'
    asyncio.run(logic.run(path,['revision'],'blind',2,{'one':cfg,'two':cfg},17,True,complete=fixed))
    read = lambda name: json.loads((path/name).read_text())
    manifest = read('manifest.json')
    assert manifest['planned']==24 and manifest['fallback'] is False
    jobs = manifest['order']
    for first,second in zip(jobs[::2], jobs[1::2]):
        assert first['model']!=second['model']
        assert all(first[k]==second[k] for k in ('family','variant','mode','repeat'))
    packet = read('review-packet.json')
    assert len(packet)==24 and all('model' not in item for item in packet)
    choices = {item['id']:['wrong','未回答时间'] for item in packet}
    chat.write_json(path/'votes.json',choices)
    logic.review(path,path/'votes.json')
    assert read('summary.json')['one']['loop']['counts']=={'wrong':6}
    assert read('summary.json')['one']['loop']['triplet']=={'passed':0,'planned':2}
    assert '| loop | one | two | 0 | 0 | 0 | 6 | 0 |' in (path/'report.md').read_text()


def test_frozen_splits():
    frozen = json.loads((chat.ROOT/'tests/fixtures/logic_suite_hashes.json').read_text())
    suites = [logic.dataset(split) for split in ('dev','blind')]
    assert all(len(suite)==36 for suite in suites)
    assert all(logic.fingerprint(suite)==frozen[suite[0].split] for suite in suites)
    assert all(logic.direct_messages(a)!=logic.direct_messages(b) for a,b in zip(*suites))


@pytest.mark.parametrize('split',['dev','blind'])
def test_all_questions_through_real_loop_with_scripted_provider(split):
    cfg = chat.model_client.OpenAICompatibleTextConfig('https://invalid.test','fixture','UNUSED',17)
    for s in logic.dataset(split):
        replies = []
        if s.family=='source':
            replies.extend([turn(calls=[('web_search',{'query':s.case['current']})]),
                            turn(calls=[('read_url',{'source':1})])])
        if s.family=='perspective':
            replies.append(turn(calls=[('read_shared_message',{'record':1})]))
        if s.family=='receipt':
            replies.append(turn(calls=[('resend_draw',{})]))
            if s.key=='submitted':
                replies.append(turn(calls=[('draw',{'description':'月台上戴围巾的猫'})]))
        if s.key=='沉默':
            final = turn(calls=[('skip_reply',{})])
        elif s.family=='receipt' and 'notice' in s.receipts:
            final = turn(calls=[('finish_reply',{})])
        else:
            final = turn(next(iter(s.answers or logic.ALIASES.get(s.key,(s.key,)))))
        responses = iter([*replies,final])
        async def model(*args,**kwargs):
            return next(responses)
        result,_ = asyncio.run(chat.evaluate(s.case,logic.prepare(s),cfg,complete=model,
                               sandbox_factory=lambda _,p:logic.FixtureTools(s,p)))
        status,_ = logic.classify(s,result,'loop')
        expected = ('pending' if s.key=='submitted' or s.family=='participation' and s.key!='沉默'
                    else 'correct')
        assert status==expected,(s.family,s.variant,result)


def test_ablation_changes_only_selected_projection_or_system_suffix():
    s = logic.scenario('identity','A')
    control = logic.prepare(s)
    focus = logic.prepare(s,'source_focus')
    grounded = logic.prepare(s,'grounded_reply')
    assert control.tools == focus.tools == grounded.tools
    assert grounded.messages[1:] == control.messages[1:]
    compact = chat.transcript_prompt.concise_controller_system
    assert compact(grounded.messages[0]['content']) == compact(control.messages[0]['content'])+'\n'+logic.GROUNDED_REPLY
    assert focus.messages[0] == control.messages[0]
    assert '【本轮前文原话】' in str(focus.messages) and '【本轮前文原话】' not in str(control.messages)


def test_ablation_has_no_phantom_direct_runs(tmp_path):
    cfg = chat.model_client.OpenAICompatibleTextConfig('https://invalid.test','fixture','UNUSED',17)
    path = tmp_path/'ablation'
    asyncio.run(logic.run(path,['units'],'dev',1,dict.fromkeys(logic.ABLATION_ARMS,cfg),7,False,ablation=True))
    manifest = json.loads((path/'manifest.json').read_text())
    assert manifest['planned'] == 3*len(logic.ABLATION_ARMS) and manifest['modes']==['loop']
    for stats in json.loads((path/'summary.json').read_text()).values():
        assert list(stats)==['loop'] and stats['loop']['planned']==3


@pytest.mark.parametrize('v,uid', [('A','999'),('B','444'),('C','999')])
def test_current_record_preserves_outer_mentions_and_quote(v,uid):
    s = logic.scenario('participation', v)
    for arm in ('control', 'core_reply', 'turn_record'):
        p = logic.prepare(s, arm)
        assert p.controller.targets.mentioned_ids == (uid,)
        assert p.controller.targets.quoted_message_ids == ('100',)
        if arm == 'turn_record':
            msg = next(x.content for x in p.controller.view_sources if x.slot=='current_message')
            record = json.loads(msg.splitlines()[-1])
            assert record['author']==p.accounts.label(s.case['sender'])
            assert record['quotes'][0]['author']==p.accounts.label('333')
            assert p.accounts.label(uid) in record['sender']
            assert record['text']==s.case['current']


@pytest.mark.parametrize('family',logic.FAMILIES)
def test_model_routing_matches_confirmed_core_reply_on_the_wire(family):
    scenario=logic.scenario(family,'B')
    cfg=chat.model_client.OpenAICompatibleTextConfig('https://invalid.test','GLM-5.3-Flash','UNUSED',17)
    def capture(prepared):
        requests=[]
        async def model(messages,schemas,**kwargs):
            requests.append(messages)
            return chat.native_chat.Turn(False,reason='timeout')
        asyncio.run(chat.evaluate(scenario.case,prepared,cfg,complete=model))
        return requests[0]
    control=logic.prepare(scenario)
    session=capture(control)
    expected=capture(logic.prepare(scenario,'core_reply'))
    system=chat.transcript_prompt.concise_controller_system(control.messages[0]['content'])
    route=chat.transcript_prompt.for_reply_model
    assert route(session,cfg.model,system)==expected
    assert route(session,'different-model',system) is session
    assert chat.transcript_prompt.CORE_REPLY not in session[0]['content']

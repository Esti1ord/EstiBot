"""Offline D2 experiment integrity; never call providers or import runtime."""
import asyncio
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path

import pytest

from qq_hermes_bridge import model_client, native_chat
from test_answer_agent import turn

SPEC = spec_from_file_location('subagent_study', Path(__file__).parents[1] / 'scripts/evaluate-subagent.py')
study = module_from_spec(SPEC)
SPEC.loader.exec_module(study)


def case(kind='chat', at=True):
    return {'id':'example', 'kind':kind, 'family':'example', 'context':[['阿舟','小岚刚转来别人的话。']],
            'current':'看一下这句怎么回', 'real_at':at, 'documents':[{'title':'材料','text':'原作者对第三人说：你别来。'}],
            'rubric':'不把内层对象归机器人'}


def config():
    return model_client.OpenAICompatibleTextConfig('https://api.deepseek.com','fake','UNUSED',60,max_output_tokens=8192)


def test_frozen_corpus_has_no_private_chat_and_has_real_long_reading():
    cases=study.read(study.FIXTURE)['cases']
    study.validate_cases(cases)
    assert all(len(c['documents'][0]['text']) >= 4000 for c in cases if c['kind']=='reading')
    assert len({c['current'] for c in cases})==72
    assert all('425744312' not in json.dumps(c) for c in cases)


def test_evidence_owner_isolation_and_paging():
    async def scenario():
        parent=study.EvidenceSession([{'title':'x','text':'中"\n'*4000}])
        child=study.EvidenceSession(parent.docs)
        await parent.execute('web_search',{'query':'any chosen query'},1)
        missing=json.loads(await child.execute('read_evidence',{'source':1},1))
        assert missing['error']=='unknown_local_source'
        first=json.loads(await child.execute('read_url',{'url':'https://fixture.invalid/1'},1))
        assert first['next_offset'] and first['complete'] is False
        assert 'error' in json.loads(await child.execute('read_url',{'url':'https://other.invalid/'},1))
        pieces=[];offset=0
        while True:
            raw=await child.execute('read_evidence',{'source':1,'offset':offset,'limit':200},1)
            page=json.loads(raw);assert len(raw)<=200
            pieces.append(page['text'])
            if page['complete']:break
            offset=page['next_offset']
        assert ''.join(pieces)=='x\n'+parent.docs[0]['text']
    asyncio.run(scenario())


@pytest.mark.parametrize('arm',['direct','delegate'])
def test_real_parent_loop_and_shared_ledger(arm):
    replies=[turn(calls=[('choose_delivery',{'addressed_to_me':True,'turn_plan':{'point':'评论引文','focus_refs':['current'],'action':'answer','addressee':{'kind':'person','ref':'p1'}}})]),turn('这句是对小竹说的吧。')]
    seen=[]
    async def complete(messages,schemas,**kwargs):
        seen.append(deepcopy(schemas))
        return replies.pop(0)
    result=asyncio.run(study.run_arm(case(),arm,'你是Esti。',config(),transport_complete=complete))
    assert result['status']=='speak' and result['ledger']['model_attempts']==2
    assert result['ledger']['output_tokens']==100 and result['ledger']['reserved_tokens']==0
    assert not result['delegated']
    assert any(s['function']['name']=='delegate_task' for s in seen[0]) == (arm=='delegate')


def test_worker_real_protocol_then_parent_plan_and_reply():
    replies=[
        turn(calls=[('delegate_task',{'task':'分析原作者和受话人','context_refs':['current'],'tools':[]})]),
        turn(calls=[('finish_task',{'summary':'转发不等于对机器人说。','findings':[], 'open_questions':[]})]),
        turn(calls=[('choose_delivery',{'addressed_to_me':True,'turn_plan':{'point':'评论转发','focus_refs':['current'],'action':'answer','addressee':{'kind':'person','ref':'p1'}}})]),
        turn('他这话是在对原来的那个人说。')]
    async def complete(*args,**kwargs):return replies.pop(0)
    result=asyncio.run(study.run_arm(case(),'delegate','你是Esti。',config(),transport_complete=complete))
    assert result['status']=='speak' and result['delegated']
    assert result['ledger']['model_attempts']==4 and result['ledger']['child_output_tokens']==50
    assert result['delegate_attempts']==1


def test_unknown_usage_failure_is_not_free_or_a_human_pass():
    async def complete(*args,**kwargs):return native_chat.Turn(False,reason='transport_error')
    result=asyncio.run(study.run_arm(case(),'direct','你是Esti。',config(),transport_complete=complete))
    assert result['status']=='failed'
    assert result['ledger']['estimated_calls'] and result['ledger']['output_tokens']>=8192


def manifest(cases):
    return {'cases':cases,'source_hashes':{},'assignments':{c['id']:{'display':['delegate','direct']} for c in cases},'freeze_sha256':'frozen'}


def test_blind_packet_excludes_arm_metrics_reasoning_and_keeps_nulls():
    c=case();m=manifest([c])
    results={(c['id'],arm):{'status':'speak','reply':'回答','ledger':{'secret':'no'},'reasoning_content':'never'} for arm in study.ARMS}
    packet=study.packets(m,results)
    raw=json.dumps(packet)
    assert 'delegate' not in raw and 'direct' not in raw and 'ledger' not in raw and 'reasoning_content' not in raw
    assert all(v is None for v in packet['cases'][0]['answers']['A']['human'].values())
    assert packet['cases'][0]['preference'] is None


def test_freeze_tamper_source_drift_and_exclusive_writes(tmp_path,monkeypatch):
    value={'a':1};value['freeze_sha256']=study.digest(value)
    study.write(tmp_path/'freeze.json',value,exclusive=True)
    assert study.load_frozen(tmp_path)==value
    with pytest.raises(FileExistsError):study.write(tmp_path/'freeze.json',{},exclusive=True)
    value['a']=2;study.write(tmp_path/'freeze.json',value)
    with pytest.raises(ValueError,match='freeze_changed'):study.load_frozen(tmp_path)


def test_interrupted_attempt_is_never_reissued(tmp_path,monkeypatch):
    c=case();m=manifest([c]);m.update(order=['example'],settings={},persona='role')
    m['assignments']['example']['execution']=['direct','delegate']
    (tmp_path/'results').mkdir()
    (tmp_path/'results/example-direct.started').write_text('frozen')
    study.write(tmp_path/'results/example-delegate.json',{'status':'failed'})
    monkeypatch.setattr(study,'load_frozen',lambda *a,**k:m)
    monkeypatch.setattr(study,'route',lambda:(config(),{}))
    monkeypatch.setattr(study,'persona',lambda:'role')
    async def forbidden(*args):raise AssertionError('must not retry')
    monkeypatch.setattr(study,'run_arm',forbidden)
    asyncio.run(study.run(tmp_path))
    assert study.read(tmp_path/'results/example-direct.json')['status']=='interrupted'
    assert not (tmp_path/'running.lock').exists()


def test_incomplete_result_cannot_export_review(tmp_path):
    with pytest.raises(ValueError,match='results_incomplete'):
        study.all_results(tmp_path,manifest([case()]))


def test_freeze_balances_orders_and_prepares_every_case_without_labels(tmp_path,monkeypatch):
    monkeypatch.setattr(study,'route',lambda:(config(),{'model':'fake'}))
    monkeypatch.setattr(study,'persona',lambda:'你是Esti。')
    out=tmp_path/'run';study.freeze(out)
    frozen=study.load_frozen(out,verify_sources=True)
    for kind in ('investigation','analysis','reading','chat'):
        ids=[c['id'] for c in frozen['cases'] if c['kind']==kind]
        for field in ('execution','display'):
            assert sum(frozen['assignments'][i][field][0]=='direct' for i in ids)==len(ids)//2
    for c in frozen['cases']:
        messages,targets,refs,history=study.prepare(c,'你是Esti。')
        labelled={**c,'rubric':'HUMAN_ONLY_SENTINEL'}
        assert refs and study.prepare(labelled,'你是Esti。')[0]==messages
        assert targets.reply_required==c['real_at']
        if 'quote_index' in c: assert targets.quoted_message_ids
    monkeypatch.setattr(study,'sources',lambda:{})
    with pytest.raises(ValueError,match='study_sources_changed'):
        study.load_frozen(out,verify_sources=True)


def review_run(tmp_path):
    cases=study.read(study.FIXTURE)['cases']
    m=manifest(cases);m['freeze_sha256']=study.digest({k:v for k,v in m.items() if k!='freeze_sha256'})
    study.write(tmp_path/'freeze.json',m)
    (tmp_path/'results').mkdir()
    for c in cases:
        for arm in study.ARMS:
            row={'reply':'虚构回答','status':'speak','seconds':1,'estimated_cost':.001,'delegated':False,
                 'ledger':{'output_tokens':10,'reported_input_tokens':20,'model_attempts':1,
                           'estimated_calls':0,'tool_calls':0,'reserved_tokens':0}}
            study.write(tmp_path/'results'/f'{c["id"]}-{arm}.json',row)
    study.export(tmp_path)
    return study.read(tmp_path/'review.json')


def test_export_preserves_human_work_and_pending_is_not_pass(tmp_path):
    review_run(tmp_path)
    with pytest.raises(FileExistsError):study.export(tmp_path)
    study.summarize(tmp_path)
    result=study.read(tmp_path/'summary.json')
    assert result['human_gate']=='pending' and result['human_completed_pairs']==0 and not result['d3_eligible']


@pytest.mark.parametrize('bad',[4.5,True,6])
def test_review_requires_integer_naturalness_and_binds_answers(tmp_path,bad):
    review=review_run(tmp_path)
    review['cases'][0]['answers']['A']['human']['naturalness']=bad
    study.write(tmp_path/'review.json',review)
    with pytest.raises(ValueError,match='review_score'):study.summarize(tmp_path)
    review['cases'][0]['answers']['A']['human']['naturalness']=None
    review['cases'][0]['answers']['A']['reply']='changed'
    study.write(tmp_path/'review.json',review)
    with pytest.raises(ValueError,match='review_answer_changed'):study.summarize(tmp_path)


def test_complete_reviews_compute_class_results_without_enabling_production(tmp_path):
    review=review_run(tmp_path)
    for row in review['cases']:
        row['preference']='A'
        for answer in row['answers'].values():
            answer['human'].update(completion=2,serious_fact_source_person_error=False,
                missing_necessary_condition=False,naturalness=5,unnecessary_work=False)
    study.write(tmp_path/'review.json',review)
    study.summarize(tmp_path)
    result=study.read(tmp_path/'summary.json')
    assert result['human_completed_pairs']==72 and result['classes']['reading']['wins']==16
    assert not result['automatic_gate_candidate'] and not result['d3_eligible']
    assert not result['worker_exercised'] and not result['current_sources_match_freeze']


@pytest.mark.parametrize('failed',[False,True])
def test_fixed_execution_has_real_child_calls_without_phantom_parent_attempt(failed):
    final_plan=turn(calls=[('choose_delivery',{'addressed_to_me':True,'turn_plan':{
        'point':'评论引文','focus_refs':['fixed_task'],'action':'answer','addressee':{'kind':'person','ref':'p1'}}})])
    replies=[native_chat.Turn(False,reason='timeout') if failed else
             turn(calls=[('finish_task',{'summary':'引文原话针对第三人。','findings':[],'open_questions':[]})]),
             final_plan,turn('这是对原来的那个人说的。')]
    seen=[]
    async def complete(messages,schemas,**kwargs):
        seen.append(deepcopy(messages))
        return replies.pop(0)
    task={'task':'解释引文','context_refs':['current'],'tools':[]}
    result=asyncio.run(study.run_arm(case(),'delegate','你是Esti。',config(),
        transport_complete=complete,fixed_task=task))
    assert result['status']=='speak' and result['delegated'] and result['fixed_worker_requested']
    assert result['delegate_attempts']==0
    assert result['ledger']['model_attempts']==3
    assert result['ledger']['tool_calls']==1
    assert [c['owner'] for c in result['calls']]==['child','parent','parent']
    assert result['tasks'][0]['status']==('partial' if failed else 'completed')
    assert any('offline_fixed_worker_result' in m.get('content','') for m in seen[1])
    assert not any(m.get('role')=='assistant' for m in seen[1])


def test_fixed_execution_rejects_direct_arm_before_any_call():
    with pytest.raises(ValueError,match='fixed_worker_requires_delegate_arm'):
        asyncio.run(study.run_arm(case(),'direct','invented',config(),fixed_task={}))

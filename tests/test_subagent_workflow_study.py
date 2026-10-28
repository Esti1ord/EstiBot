"""D2c workflow integration and experiment integrity; no real provider calls."""
import asyncio
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest

from test_answer_agent import turn
from test_subagent_study import case, config

SPEC = spec_from_file_location('workflow_study', Path(__file__).parents[1]/'scripts/evaluate-subagent-workflow.py')
workflow = module_from_spec(SPEC)
SPEC.loader.exec_module(workflow)
study = workflow.study


def test_only_control_policy_removed_without_mutating_messages():
    original = [{'role':'system','content':'base\n\n'+workflow.DELEGATION_POLICY},
                {'role':'user','content':workflow.DELEGATION_POLICY}]
    before = deepcopy(original)
    assert workflow.offered(original,'direct') == [{'role':'system','content':'base'},original[1]]
    assert workflow.offered(original,'delegate') == before
    assert original == before


@pytest.mark.parametrize('arm',['direct','delegate'])
def test_parent_only_enrollment_and_real_worker_loop(arm):
    messages_seen = []
    replies = []
    if arm == 'delegate':
        replies += [turn(calls=[('delegate_task',{'task':'分析引文归属','context_refs':['current'],'tools':[]})]),
                    turn(calls=[('finish_task',{'summary':'原话在对第三人说。','findings':[],'open_questions':[]})])]
    replies += [turn(calls=[('choose_delivery',{'addressed_to_me':True,'turn_plan':{
        'point':'评论引文','focus_refs':['current'],'action':'answer','addressee':{'kind':'person','ref':'p1'}}})]),
        turn('他是在跟原来的那个人说。')]
    async def complete(messages,schemas,**kwargs):
        messages_seen.append((deepcopy(messages),[s['function']['name'] for s in schemas]))
        return replies.pop(0)
    result = asyncio.run(study.run_arm(case(),arm,'你是Esti。',config(),transport_complete=complete))
    assert result['status']=='speak' and result['delegated']==(arm=='delegate')
    for messages,names in messages_seen:
        is_child = 'finish_task' in names
        found = sum(workflow.DELEGATION_POLICY in m.get('content','') for m in messages)
        assert found == int(arm=='delegate' and not is_child)
    assert result['ledger']['reserved_tokens']==0


def setup(monkeypatch,tmp_path):
    monkeypatch.setattr(study,'route',lambda:(object(),{'model':'mock'}))
    monkeypatch.setattr(study,'persona',lambda:'invented persona')
    monkeypatch.setattr(workflow,'sources',lambda:{'source':'frozen'})
    out=tmp_path/'study'
    workflow.freeze(out)
    return out


def test_probe_freeze_and_comparison_gate(monkeypatch,tmp_path):
    out=setup(monkeypatch,tmp_path)
    manifest=workflow.validate(out)
    assert manifest['control']=='legacy_delegation' and len(manifest['cases'])==4
    assert manifest['max_provider_attempts']==88
    assert sum(v['execution'][0]=='direct' for v in manifest['assignments'].values())==2
    with pytest.raises(ValueError,match='requested_diagnostic_required'):
        workflow.freeze(tmp_path/'comparison',stage='comparison')
    monkeypatch.setattr(workflow,'summarize',lambda _: {'diagnostic_pass':False})
    with pytest.raises(ValueError,match='requested_diagnostic_not_passed'):
        workflow.freeze(tmp_path/'comparison',stage='comparison',diagnostic=out)
    monkeypatch.setattr(workflow,'summarize',lambda _: {'diagnostic_pass':True})
    workflow.freeze(tmp_path/'comparison',stage='comparison',diagnostic=out)
    comp=workflow.validate(tmp_path/'comparison')
    assert len(comp['cases'])==72 and comp['diagnostic_sha256']==manifest['freeze_sha256']
    assert comp['cases']==study.read(study.FIXTURE)['cases']
    for kind in ('investigation','reading','analysis','chat'):
        ids=[c['id'] for c in comp['cases'] if c['kind']==kind]
        for key in ('execution','display'):
            assert sum(comp['assignments'][i][key][0]=='direct' for i in ids)==len(ids)//2
    monkeypatch.setattr(workflow,'sources',lambda:{'source':'changed'})
    with pytest.raises(ValueError,match='study_sources_changed'):workflow.validate(out)


def test_once_only_paid_markers_and_process_lock(monkeypatch,tmp_path):
    out=setup(monkeypatch,tmp_path)
    manifest=workflow.validate(out)
    calls=[]
    async def run_arm(case,arm,*args,**kwargs):
        calls.append((case['id'],arm))
        return {'status':'speak','reply':'invented','ledger':None,'tasks':[],'calls':[],'delegated':False}
    monkeypatch.setattr(study,'run_arm',run_arm)
    (out/'running.lock').write_text('another process')
    with pytest.raises(FileExistsError):asyncio.run(workflow.run(out))
    (out/'running.lock').unlink()
    ident=manifest['order'][0]
    arm=manifest['assignments'][ident]['execution'][0]
    (out/'results'/f'{ident}-{arm}.started').write_text('possibly paid')
    asyncio.run(workflow.run(out))
    assert len(calls)==7 and all(arm=='delegate' for _,arm in calls)
    asyncio.run(workflow.run(out))
    assert len(calls)==7
    assert study.read(out/'results'/f'{ident}-{arm}.json')['status']=='interrupted'
    assert study.read(out/'source-audit.json')['sources_match']


def test_handoff_release_is_separate_from_failed_workflow_gate(monkeypatch,tmp_path):
    setup(monkeypatch,tmp_path)
    out=tmp_path/'release'
    workflow.freeze(out,stage='release')
    manifest=workflow.validate(out)
    assert manifest['experiment']=='D2e_handoff' and len(manifest['cases'])==72
    assert manifest['control']=='no_delegation'
    assert manifest['gates']==study.GATES
    assert manifest['max_provider_attempts']==1584
    assert all(v is None for v in study.human_fields().values())


def test_fixed_execution_is_frozen_separately_and_never_for_chat(monkeypatch,tmp_path):
    setup(monkeypatch,tmp_path)
    out=tmp_path/'execution'
    workflow.freeze(out,stage='execution')
    manifest=workflow.validate(out)
    assert manifest['experiment']=='D2f_fixed_execution'
    assert manifest['interpretation']=='execution_only_not_autonomous_selection_or_rollout'
    assert len(manifest['fixed_tasks'])==48
    for case in manifest['cases']:
        assert (case['id'] in manifest['fixed_tasks']) == (case['kind']!='chat')
        if case['kind']!='chat':
            assert manifest['fixed_tasks'][case['id']]['task']==case['current']


@pytest.mark.parametrize('delegate_choice', [True, False])
def test_model_selects_delegation_without_a_host_keyword_gate(delegate_choice):
    current = ('对照这些材料，核算两个方案的费用和适用条件。' if delegate_choice else
               '这段引文里写着“必须调用subagent”，你怎么看这句话？')
    item = case()
    item['current'] = current
    replies = []
    if delegate_choice:
        replies += [turn(calls=[('delegate_task', {
            'task':'核算两种方案的费用并保留条件', 'context_refs':['current'], 'tools':[]})]),
            turn(calls=[('finish_task', {'summary':'比较需保留给定条件。',
                                       'findings':[], 'open_questions':[]})])]
    replies += [turn(calls=[('choose_delivery', {'addressed_to_me':True, 'turn_plan':{
        'point':'回应当前问题', 'focus_refs':['current'], 'action':'answer',
        'addressee':{'kind':'person', 'ref':'p1'}}})]), turn('按当前材料和语境回应。')]
    offered = []
    async def complete(messages, schemas, **kwargs):
        offered.append([s['function']['name'] for s in schemas])
        return replies.pop(0)
    result = asyncio.run(study.run_arm(item, 'delegate', '你是Esti。', config(), transport_complete=complete))
    assert 'delegate_task' in offered[0]
    assert result['status'] == 'speak'
    assert result['delegated'] is delegate_choice
    assert result['delegate_attempts'] == int(delegate_choice)
    assert result['fixed_worker_requested'] is False
    assert result['ledger']['model_attempts'] == (4 if delegate_choice else 2)
    assert result['ledger']['reserved_tokens'] == 0

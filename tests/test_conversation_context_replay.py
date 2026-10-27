"""Invented-only archive and controlled-pair regressions; no deployment imports."""
import asyncio
from copy import deepcopy
import hashlib
import importlib.util
import json
import os
from pathlib import Path

import pytest

from qq_hermes_bridge import chat_archive
from qq_hermes_bridge.native_chat import Turn
from qq_hermes_bridge.conversation_expression import HANDOFF, LANGUAGE

SPEC = importlib.util.spec_from_file_location('context_replay', Path(__file__).parents[1] / 'scripts/evaluate-conversation-context.py')
replay = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(replay)


def data(tmp_path):
    archive=tmp_path/'archive'; source=archive/'101'/'2026-10'/'2026-10-24.jsonl'
    source.parent.mkdir(parents=True)
    rows=[{'ts':f'2026-10-24T10:00:0{i}+08:00','direction':'outbound' if i==1 else 'inbound',
        'group_id':101,'user_id':999 if i==1 else 222,'message_id':str(i),'name':'Esti' if i==1 else '甲',
        'text':text,'segment_types':['text']} for i,text in enumerate(['周日吧。','之前的玩笑。','那去哪里？','未来答案不能偷看'])]
    source.write_text('\n'.join(json.dumps(r,ensure_ascii=False) for r in rows)+'\n')
    details=[{'message_id':'2','parent':chat_archive.source_fingerprint(rows[2]),'text':'',
        'reply_to':'0','mentions':['999'],'complete':True}]
    source.with_suffix('.details').write_text(json.dumps(details[0])+'\n')
    projected=[replay.project(r,details[0] if i==2 else None,'999') for i,r in enumerate(rows)]
    case={'id':'real_01','topic':'虚构出行','group_id':'101','context':projected[:2],
        'current':projected[2],'referenced_earlier_messages':[],
        'limitations':{'missing_reference_ids':[]},'historical_observation':{
            'later_arrivals_not_predecision_input':[],'following_esti_messages':[projected[3]]}}
    directory=tmp_path/'review';directory.mkdir()
    (directory/'cases.json').write_text(json.dumps({'cases':[case]}))
    manifest={'group_id':'101','cases':[{'id':'real_01','sources':[{'file':str(source),
        'line':i+1,'message_id':str(i),'fingerprint':chat_archive.source_fingerprint(r)} for i,r in enumerate(rows)]}]}
    (directory/'source-manifest.json').write_text(json.dumps(manifest))
    (directory/'review.json').write_text(json.dumps({'human':'秘密评分不得外发'}))
    groups=tmp_path/'groups'
    return case,directory,archive,groups,source


def test_preparation_validates_originals_and_excludes_future_labels_and_raw_identity(tmp_path):
    case,directory,archive,groups,_=data(tmp_path)
    sources=replay.Sources(directory,archive,groups,b'x'*32)
    assert sources.validate()=={'cases':1,'distinct_exported_sources':4,'source_mismatches':0}
    pre=replay.prepare(case,'999','你是Esti。')
    messages=json.dumps(pre['messages'],ensure_ascii=False)
    assert '未来答案不能偷看' not in messages and '秘密评分' not in messages
    assert '周日吧。' in messages and '那去哪里' in messages
    assert pre['targets'].reply_required
    assert pre['targets'].initiator_id != '222' and pre['targets'].self_id != '999'
    assert pre['targets'].quoted_message_ids and pre['view_refs']
    assert 'reasoning_content' not in messages


@pytest.mark.parametrize('mutation',['parent','supplement','recall','deletion','projection','cross_group','future','manifest_escape'])
def test_source_revocation_and_projection_tampering_are_not_replayed(tmp_path,monkeypatch,mutation):
    case,directory,archive,groups,source=data(tmp_path)
    if mutation in ('projection','cross_group','future'):
        cases=replay.read_json(directory/'cases.json')
        if mutation=='projection':cases['cases'][0]['current']['text']='伪造内容'
        if mutation=='cross_group':cases['cases'][0]['group_id']='202'
        if mutation=='future':cases['cases'][0]['context'].append(case['historical_observation']['following_esti_messages'][0])
        (directory/'cases.json').write_text(json.dumps(cases))
    if mutation=='manifest_escape':
        obj=replay.read_json(directory/'source-manifest.json');obj['cases'][0]['sources'][0]['file']=str(tmp_path/'outside.jsonl')
        (directory/'source-manifest.json').write_text(json.dumps(obj))
    sources=replay.Sources(directory,archive,groups,b'x'*32)
    if mutation=='parent':source.write_text(source.read_text().replace('222','223'))
    if mutation=='supplement':source.with_suffix('.details').write_text(source.with_suffix('.details').read_text().replace('"0"','"1"'))
    if mutation=='recall':(source.parent.parent/'shared-recalled.jsonl').write_text('{"message_id":"2"}\n')
    if mutation=='deletion':monkeypatch.setattr(sources.repository,'history_excluded_turn_keys',lambda:frozenset({sources.memory.opaque_key(101,'turn','2')}))
    with pytest.raises(ValueError,match='^review_sources_unavailable$'):sources.validate()
    assert sources.invalidated


def submit(pre):
    return Turn(True,{'role':'assistant','content':'','tool_calls':[{'id':'plan','type':'function','function':{
        'name':'choose_delivery','arguments':json.dumps({'turn_plan':{'point':'时间已知，地点未知。',
        'focus_refs':['current'],'unresolved':['地点未知'],'action':'answer',
        'addressee':{'kind':'person','ref':'acct:'+pre['targets'].initiator_id}}})}}]},output_tokens=40)


@pytest.mark.parametrize('candidate_first',[False,True])
def test_pair_samples_one_plan_and_both_bodies_keep_identical_decision(tmp_path,candidate_first):
    case,*_=data(tmp_path);pre=replay.prepare(case,'999','你是Esti。')
    calls=[]
    async def complete(phase,messages,schemas,allowed,remaining,tokens):
        calls.append((phase,deepcopy(messages),tokens))
        return submit(pre) if phase=='shared_plan' else Turn(True,{'role':'assistant','content':'周日，地点还没定。'},output_tokens=10)
    result=asyncio.run(replay.pair(pre,complete,candidate_first=candidate_first))
    assert len(calls)==3 and result['shared_provider_turns']==1
    assert result['shared']['status']=='plan_frozen'
    assert result['results']['baseline']['delivery']==result['results']['candidate']['delivery']
    assert result['results']['baseline']['budget_output_tokens']==50
    for phase,messages,_ in calls:
        text='\n'.join(m.get('content','') for m in messages)
        assert (HANDOFF in text)==(phase=='candidate')
        assert LANGUAGE not in text and replay.SENTINEL not in text
    assert calls[1][2]==calls[2][2]  # same frozen planning token cost


def test_shared_optional_silence_is_one_model_decision_not_two_successes(tmp_path):
    case,*_=data(tmp_path);case['current']['real_at_esti']=False
    pre=replay.prepare(case,'999','你是Esti。');calls=[]
    async def complete(*args):
        calls.append(1)
        return Turn(True,{'role':'assistant','content':'','tool_calls':[{'id':'s','type':'function',
            'function':{'name':'skip_reply','arguments':'{}'}}]},output_tokens=4)
    result=asyncio.run(replay.pair(pre,complete))
    assert len(calls)==1 and result['shared']['status']=='shared_silence'
    assert all(r['status']=='shared_silence' and not r['reply'] for r in result['results'].values())


def test_pair_source_revocation_cancels_before_candidate_provider_call(tmp_path):
    case,*_=data(tmp_path);pre=replay.prepare(case,'999','你是Esti。');active=True;calls=[]
    async def complete(phase,*args):
        nonlocal active
        calls.append(phase)
        if phase=='shared_plan':return submit(pre)
        active=False
        return Turn(True,{'role':'assistant','content':'必须取消'},output_tokens=2)
    result=asyncio.run(replay.pair(pre,complete,available=lambda:active))
    assert calls==['shared_plan','baseline']
    assert all(not r['reply'] for r in result['results'].values())


def test_review_blinds_conditions_keeps_blank_scores_and_omits_hidden_reasoning(tmp_path):
    case,*_=data(tmp_path)
    turn=replay.visible_turn(Turn(True,{'role':'assistant','content':'可见正文','reasoning_content':'不得保存'},diagnostics={'secret':'never'}))
    assert 'reasoning_content' not in turn.message and not turn.diagnostics
    row={'status':'speak','reply':'本轮答案','reason':'','delivery':None}
    packets,mapping=replay.review_packets([case],[{'results':{'baseline':row,'candidate':row},'shared_action':'answer'}])
    assert packets[0]['human']['preferred'] is None
    assert all(v is None for k,v in packets[0]['human'].items() if k!='notes')
    assert 'shared_action' not in str(packets)
    assert set(mapping[0].values())=={'real_01','baseline','candidate'}
    text=replay.render_review([case],packets)
    assert '未来答案不能偷看' not in text and '本轮答案' in text


def test_main_restores_umask_on_preflight_failure(monkeypatch,tmp_path):
    async def fail(args):raise ValueError('invented_failure')
    monkeypatch.setattr(replay,'run',fail)
    before=os.umask(0o022);os.umask(before)
    with pytest.raises(ValueError,match='invented_failure'):
        asyncio.run(replay.main(['--input-dir',str(tmp_path),'--output-dir',str(tmp_path/'out')]))
    current=os.umask(before)
    assert current==before


@pytest.mark.parametrize('mode',['dry','live','recalled','unofficial'])
def test_cli_source_checks_official_route_private_outputs_and_invalidation_cleanup(tmp_path,monkeypatch,mode):
    from types import SimpleNamespace
    case,directory,archive,groups,source=data(tmp_path)
    groups.mkdir();(groups/'.style_learning_speaker_key').write_bytes(b'x'*32)
    monkeypatch.setattr(replay.config_utils,'load_dotenv',lambda *args:None)
    monkeypatch.setattr(replay,'configured_persona',lambda group:'你是Esti。')
    monkeypatch.setattr(replay.model_usage,'configure',lambda *args:None)
    monkeypatch.setenv('GROUP_CONFIG_DIR',str(groups));monkeypatch.setenv('CHAT_ARCHIVE_ROOT',str(archive))
    monkeypatch.delenv('STYLE_LEARNING_SPEAKER_SECRET',raising=False);monkeypatch.setenv('REPLAY_TEST_KEY','test-secret')
    route=SimpleNamespace(primary_base_url='https://example.invalid/v1' if mode=='unofficial' else 'https://api.deepseek.com/v1',
        primary_model='invented-model',primary_api_key_env='REPLAY_TEST_KEY')
    monkeypatch.setattr(replay.model_routing,'load_model_routing_config',lambda:route)
    pre=replay.prepare(case,'999','你是Esti。');calls=[]
    async def complete(messages,schemas,**kwargs):
        calls.append(deepcopy(messages))
        if mode=='recalled':(source.parent.parent/'shared-recalled.jsonl').write_text('{"message_id":"2"}\n')
        return submit(pre) if len(calls)==1 else Turn(True,{'role':'assistant','content':'去哪里还没定。','reasoning_content':'不可写入文件'},output_tokens=5)
    monkeypatch.setattr(replay.native_chat,'complete',complete)
    before=(directory/'review.json').read_bytes();out=tmp_path/'output'
    args=['--input-dir',str(directory),'--output-dir',str(out)]+([] if mode=='dry' else ['--live'])
    if mode in ('recalled','unofficial'):
        with pytest.raises(ValueError):asyncio.run(replay.main(args))
        assert len(calls)==(1 if mode=='recalled' else 0)
        if mode=='recalled':assert not out.exists()
    else:
        asyncio.run(replay.main(args))
        assert len(calls)==(0 if mode=='dry' else 3)
        assert (out.stat().st_mode & 0o777)==0o700
        assert ((out/'prepared-inputs.json').stat().st_mode & 0o777)==0o600
        if mode=='live':
            result=replay.read_json(out/'summary.json')
            assert result['provider_calls']==3 and result['frozen_plan_cases']==1
            assert result['human_reviews_completed']==0
            assert '不可写入文件' not in (out/'provider-calls.json').read_text()
            assert '未来答案不能偷看' not in json.dumps(calls,ensure_ascii=False)
    assert (directory/'review.json').read_bytes()==before

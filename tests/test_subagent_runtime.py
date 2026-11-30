"""Mocked provider + queue integration; never enables a live group."""
import asyncio
from copy import deepcopy
import json

import pytest

from qq_hermes_bridge import answer_budget, native_chat, subagent
from test_answer_agent import turn
from test_subagent import finish
from test_conversation_controller import submit, plan
from test_conversation_controller_runtime import configure as configure_controller
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP


def setup(monkeypatch):
    bridge=configure_controller(monkeypatch)
    monkeypatch.setattr(bridge,'SUBAGENT_ENABLED',True)
    monkeypatch.setattr(bridge,'SUBAGENT_GROUP_IDS',frozenset({GROUP}))
    monkeypatch.setattr(bridge,'model_fallback_available',lambda *a,**k:False)
    return bridge


def delegation():
    return turn(calls=[('delegate_task',{'task':'分析给定方案','context_refs':['current'],'tools':[]})])


def run(bridge):
    return asyncio.run(bridge.process_direct_reply_intent(GROUP,{
        'event':make_at_event(message_id=51), 'user_text':'分析给定方案', 'trigger':'at'}))


@pytest.mark.parametrize('mode',['switch','empty','outside','private'])
def test_disabled_never_exposes_tools_or_calls_worker(monkeypatch,mode):
    bridge=setup(monkeypatch)
    if mode=='switch':monkeypatch.setattr(bridge,'SUBAGENT_ENABLED',False)
    elif mode=='empty':monkeypatch.setattr(bridge,'SUBAGENT_GROUP_IDS',frozenset())
    elif mode=='outside':monkeypatch.setattr(bridge,'SUBAGENT_GROUP_IDS',frozenset({GROUP+1}))
    event=make_at_event(message_id=51)
    if mode=='private':
        event['message_type']='private'
    assert not bridge.subagent_active(event)
    if mode=='private':return
    seen=[];sent=[];responses=iter([submit(),turn('可以按这个条件比较。')])
    async def complete(messages,schemas,**kwargs):
        seen.append((deepcopy(schemas),kwargs['config']))
        return next(responses)
    async def send(*args):sent.append(args);return {'status':'ok','data':{'message_id':61}}
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    monkeypatch.setattr(bridge,'send_group_msg',send)
    result=run(bridge)
    assert result['replied'] and len(sent)==1 and len(seen)==2
    assert all(not subagent.NAMES & {s['function']['name'] for s in schemas} for schemas,_ in seen)
    assert all(config.usage_purpose=='direct_reply_agent' for _,config in seen)


def test_single_worker_replans_and_sends_exactly_once(monkeypatch):
    bridge=setup(monkeypatch)
    seen=[];sent=[];logs=[]
    responses=iter([submit(),delegation(),finish(['t1:e1']),submit(plan(['o1'])),turn('两种方案的前提不同，可以先统一条件。')])
    async def complete(messages,schemas,**kwargs):
        seen.append((deepcopy(messages),deepcopy(schemas),kwargs['config']))
        return next(responses)
    async def send(*args):sent.append(args);return {'status':'ok','data':{'message_id':61}}
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    monkeypatch.setattr(bridge,'send_group_msg',send)
    monkeypatch.setattr(bridge,'log',logs.append)
    result=run(bridge)
    assert result['replied'] and len(sent)==1 and len(seen)==5
    assert [x[2].usage_purpose for x in seen]==['direct_reply_agent']*2+['subagent']+['direct_reply_agent']*2
    worker=seen[2]
    assert {s['function']['name'] for s in worker[1]}=={'finish_task'}
    assert worker[2].model==seen[0][2].model and worker[2].max_output_tokens==4096
    assert worker[2].timeout<=45
    assert '子任务' not in str(sent)
    observation=json.loads(next(m['content'] for m in seen[3][0] if m['role']=='tool' and 'task_id' in m['content']))
    assert 'completed' in str(observation)
    metric=next(x for x in logs if x.get('type')=='subagent_task')
    assert metric['model_attempts']==3 and metric['tool_calls']==1 and metric['output_tokens']==150
    assert 'summary' not in metric and 'task' not in metric
    answer=next(x for x in logs if x.get('type')=='direct_answer_agent')
    assert answer['output_tokens']==250


@pytest.mark.parametrize('failure',['worker','final','switch'])
def test_recall_and_disable_never_send_derived_result(monkeypatch,failure):
    bridge=setup(monkeypatch)
    responses=iter([delegation(),finish(['t1:e1']),submit(plan(['o1'])),turn('不得发送的旧结论')])
    sent=[];index=0
    async def complete(*args,**kwargs):
        nonlocal index
        index+=1
        response=next(responses)
        if index==(2 if failure!='final' else 4):
            if failure=='switch':bridge.SUBAGENT_ENABLED=False
            else:bridge._reply_trace_epochs[GROUP]=bridge._reply_trace_epochs.get(GROUP,0)+1
        return response
    async def send(*args):sent.append(args);return {'status':'ok'}
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    monkeypatch.setattr(bridge,'send_group_msg',send)
    result=run(bridge)
    assert not result.get('replied') and not sent


@pytest.mark.parametrize('evict_read_record', [False, True])
def test_only_read_shared_records_bind_worker_lifetime(monkeypatch, evict_read_record):
    bridge = setup(monkeypatch)
    event = make_at_event(message_id=51)
    for mid, title in [(48, '较旧未读分享'), (49, '本轮读取分享')]:
        bridge.remember_message({**event, 'message_id': mid, 'message': [
            {'type': 'share', 'data': {'title': title, 'url': 'https://example.com'}}]})
    sent, purposes = [], []
    responses = iter([
        turn(calls=[('delegate_task', {'task': '读取分享', 'context_refs': ['current'], 'tools': ['read_shared_message']})]),
        turn(calls=[('read_shared_message', {'record': 1})]),
        finish(['t1:e2']), submit(plan(['o1'])), turn('分享已经核对。'),
    ])

    def evict(mid):
        recent = bridge.recent_messages_for_group(GROUP)
        recent.remove(bridge.recent_message_by_id(GROUP, mid))

    async def complete(messages, schemas, **kwargs):
        purposes.append(kwargs['config'].usage_purpose)
        if len(purposes) == 1:
            evict('48')
        elif len(purposes) == 3:
            assert any(message['role'] == 'tool' and '本轮读取分享' in message['content'] for message in messages)
            if evict_read_record:
                evict('49')
        return next(responses)

    async def send(*args):
        sent.append(args)
        return {'status': 'ok', 'data': {'message_id': 61}}

    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    result = run(bridge)
    assert purposes.count('subagent') == 2
    assert bool(result.get('replied')) is not evict_read_record
    assert len(sent) == (0 if evict_read_record else 1)


@pytest.mark.parametrize('reason', ['attempt_budget', 'missing_api_key', 'http_config_missing'])
def test_unattempted_model_result_does_not_clear_primary_probe(monkeypatch, reason):
    bridge = setup(monkeypatch)
    clock = [1.0]
    gate = bridge.model_congestion.Gate(enabled=True, failures=1, cooldown=1, clock=lambda: clock[0])
    lease, _ = gate.acquire()
    gate.finish(lease, failed=True)
    clock[0] += 2
    monkeypatch.setattr(bridge, 'primary_chat_gate', lambda *args: gate)

    async def complete(*args, **kwargs):
        return native_chat.Turn(False, reason=reason)

    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    event = make_at_event(message_id=51)
    prompt = bridge.build_prompt(event, '分析给定方案')
    asyncio.run(bridge.generate_direct_agent_reply(prompt, GROUP, event, {}, '分析给定方案'))
    lease, _ = gate.acquire()
    assert lease.probe and gate.status()['consecutive_failures'] == 1


def test_worker_failure_still_allows_real_at_answer(monkeypatch):
    bridge=setup(monkeypatch)
    responses=iter([delegation(),native_chat.Turn(False,reason='timeout'),submit(plan(['o1'])),turn('先按你给的条件比较就行。')])
    sent=[]
    async def complete(*args,**kwargs):return next(responses)
    async def send(*args):sent.append(args);return {'status':'ok','data':{'message_id':61}}
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    monkeypatch.setattr(bridge,'send_group_msg',send)
    assert run(bridge)['replied'] and len(sent)==1


@pytest.mark.parametrize("only_503", [False, True])
def test_every_real_fallback_attempt_charged_and_worker_does_not_steal_parent_repair(monkeypatch, only_503):
    bridge=setup(monkeypatch)
    monkeypatch.setattr(bridge,"MODEL_FALLBACK_503_ONLY",only_503)
    monkeypatch.setattr(bridge,'model_fallback_available',lambda *a,**k:True)
    monkeypatch.setattr(bridge,'fallback_text_http_config',lambda:{'model':'backup','base_url':'https://relay.example/v1','api_key_env':'SYNTHETIC'})
    ledgers=[]
    class Ledger(answer_budget.Budget):
        def __init__(self,*a,**k):super().__init__(*a,**k);ledgers.append(self)
    monkeypatch.setattr(bridge.answer_budget,'Budget',Ledger)
    responses=iter([delegation(),native_chat.Turn(False,reason='http_status',output_tokens=25,diagnostics={'http_status':503}),finish(['t1:e1']),submit(plan(['o1'])),turn('按条件来看是这样。')])
    configs=[]
    async def complete(*a,**kw):configs.append(kw['config']);return next(responses)
    async def send(*a):return {'status':'ok','data':{'message_id':61}}
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    monkeypatch.setattr(bridge,'send_group_msg',send)
    assert run(bridge)['replied']
    ledger=ledgers[0]
    assert ledger.attempts==5 and ledger.used==225 and ledger.child_used==75
    assert configs[2].model=='backup' and configs[-1].usage_phase=='fallback'
    assert ledger.snapshot()['reserved_tokens']==0


def test_memory_permission_revocation_also_cancels_analysis_without_memory_tools(monkeypatch,tmp_path):
    bridge=setup(monkeypatch)
    monkeypatch.setattr(bridge,'CHAT_ARCHIVE_CONFIG',bridge.chat_archive.config_from_values('true','jsonl',str(tmp_path/'archive'),'12000'))
    monkeypatch.setattr(bridge,'GROUP_CONFIG_DIR',tmp_path/'groups')
    calls=[]
    async def complete(*a,**kw):
        calls.append(kw['config'].usage_purpose)
        if len(calls)==1:return delegation()
        monkeypatch.setattr(bridge,'CHAT_ARCHIVE_CONFIG',bridge.chat_archive.config_from_values('false','jsonl',str(tmp_path/'archive'),'12000'))
        return finish(['t1:e1'])
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    result,_=asyncio.run(bridge.generate_direct_agent_reply('synthetic',GROUP,make_at_event(message_id=51),{},'analysis'))
    assert not result['ok'] and result['reason']=='subagent_source_changed'
    assert calls==['direct_reply_agent','subagent']

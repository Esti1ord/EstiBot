"""Invented tasks validate protocol, not real model quality."""
import asyncio
from copy import deepcopy
import json
import time

import pytest

from qq_hermes_bridge import answer_agent, native_chat, subagent, subagent_context as sc
from qq_hermes_bridge.answer_budget import Budget
from test_answer_agent import turn


def report(refs=()):
    return {'summary': '两个方案依赖不同前提。', 'findings': [
        {'kind': 'inference', 'text': '条件固定时才可比较。', 'evidence_refs': list(refs), 'conditions': ['给定条件成立']}],
        'open_questions': []}


def finish(refs=()):
    return turn(calls=[('finish_task', report(refs))])


def fixture(replies, *, execute=None, available=lambda: True, materials=None):
    budget = Budget(time.monotonic()+150)
    seen, events, calls = [], [], []
    replies = iter(replies)
    async def complete(messages, schemas, allowed, remaining, tokens):
        seen.append((deepcopy(messages), deepcopy(schemas)))
        ticket = budget.reserve(tokens, child=True)
        if ticket is None:
            return native_chat.Turn(False, reason='attempt_budget')
        response = None
        try:
            response = next(replies)
            return response
        finally:
            budget.settle(ticket, response)
    async def read(name, args, timeout):
        calls.append((name, args))
        return await execute(name, args, timeout) if execute else '{"source":1,"text":"invented evidence"}'
    delegation = subagent.Delegation(budget=budget, schemas=answer_agent.TOOLS,
        materials=materials or {'current': 'outer speaker shares a quote by someone else'},
        factory=lambda *a: subagent.ToolSession(read, available), complete=complete,
        available=available, observe=events.append)
    return delegation, budget, seen, events, calls


def delegate(manager, *, names=(), refs=(), **overrides):
    args = {'task': '比较两种方案', 'tools': list(names), 'context_refs': list(refs), **overrides}
    return manager.execute('delegate_task', args, 45)


def test_analysis_only_and_request_scope():
    manager, budget, seen, events, calls = fixture([finish()])
    value = json.loads(asyncio.run(delegate(manager)))
    assert value['status'] == 'completed' and not calls and budget.used == 50
    assert all(s['function']['name'] == 'finish_task' for s in seen[0][1])
    assert 'transient reasoning' not in str(value) and 'summary' not in str(events)
    assert json.loads(asyncio.run(delegate(manager)))['reason'] == 'task_limit'
    other, *_ = fixture([])
    assert json.loads(asyncio.run(other.execute('read_task_result', {'task_id': 't1', 'section': 'report'}, 1)))['error'] == 'unknown_task'


def test_reads_then_finish_bind_real_sources_and_preserve_quote_roles():
    manager, budget, seen, _, calls = fixture([
        turn(calls=[('web_search', {'query': 'synthetic'})]), finish(['t1:e1', 't1:e2'])])
    value = json.loads(asyncio.run(delegate(manager, names=['web_search'], refs=['current'])))
    assert value['status'] == 'completed' and budget.tool_calls == 1
    assert len(value['evidence']) == 2
    assert value['evidence'][0]['source_kind'] == 'selected_context'
    assert 'outer speaker shares' in seen[0][0][1]['content']
    assert value['evidence'][1]['local_handles'] == 'worker_only'
    assert calls == [('web_search', {'query': 'synthetic'})]


@pytest.mark.parametrize('overrides,reason', [
    ({'tools': ['choose_delivery']}, 'invalid_arguments'),
    ({'tools': ['open_images']}, 'invalid_arguments'),
    ({'group_id': 202}, 'invalid_arguments'),
    ({'context_refs': ['foreign:s1']}, 'unknown_context_ref'),
    ({'context_refs': ['current', 'current']}, 'invalid_arguments'),
    ({'task': ''}, 'invalid_arguments'),
    ({'task': True}, 'invalid_arguments'),
])
def test_reject_before_model_call(overrides, reason):
    manager, budget, *_ = fixture([])
    value = json.loads(asyncio.run(delegate(manager, **overrides)))
    assert value['status'] == 'not_started' and value['reason'] == reason
    assert budget.attempts == 0


def test_unavailable_tool_and_context_budget_do_not_start():
    manager, budget, *_ = fixture([], materials={'current': 'x'*24000})
    manager.schemas.pop('web_search')
    assert json.loads(asyncio.run(delegate(manager, names=['web_search'])))['reason'] == 'unauthorized_tools'
    assert json.loads(asyncio.run(delegate(manager, refs=['current'])))['reason'] == 'context_budget'
    budget.deadline = time.monotonic()+24
    assert json.loads(asyncio.run(delegate(manager)))['reason'] == 'insufficient_parent_budget'
    assert budget.attempts == 0


@pytest.mark.parametrize('bad', [
    turn(calls=[('finish_task', report()), ('web_search', {'query':'x'})]),
    turn(calls=[('send_group_msg', {}), ('web_search', {'query':'x'})]),
    finish(['invented:e99']),
    turn('not a structured result'),
])
def test_whole_bad_batch_has_no_side_effect_and_one_repair(bad):
    manager, budget, seen, _, calls = fixture([bad, finish()])
    value = json.loads(asyncio.run(delegate(manager, names=['web_search'])))
    assert value['status'] == 'completed' and not calls and len(seen) == 2
    manager, budget, seen, _, calls = fixture([bad, bad, finish()])
    value = json.loads(asyncio.run(delegate(manager, names=['web_search'])))
    assert value['status'] == 'failed' and len(seen) == 2 and not calls


def test_last_round_finish_only_and_partials_keep_raw_success():
    read = turn(calls=[('web_search', {'query':'x'})])
    manager, budget, seen, _, calls = fixture([read, read, read])
    value = json.loads(asyncio.run(delegate(manager, names=['web_search'])))
    assert value['status'] == 'partial' and 'summary' not in value
    assert len(calls) == 2 and len(seen) == 3
    assert [s['function']['name'] for s in seen[-1][1]] == ['finish_task']


def test_timeout_partial_cancel_and_no_late_evidence():
    async def scenario(revoke=False, cancel=False):
        allowed = [True]
        started = asyncio.Event()
        async def read(*_):
            started.set()
            await asyncio.sleep(2)
            return 'must not be captured'
        manager, budget, *_ = fixture([turn(calls=[('web_search', {'query':'x'})])],
            execute=read, available=lambda: allowed[0])
        args={'task':'test','tools':['web_search'],'context_refs':['current']}
        running=asyncio.create_task(manager.execute('delegate_task',args, .03 if not (revoke or cancel) else 1))
        await started.wait()
        if revoke:
            allowed[0]=False
        if cancel:
            running.cancel()
            with pytest.raises(asyncio.CancelledError):
                await running
            return manager.tasks['t1'].data()
        return json.loads(await running)
    timed=asyncio.run(scenario())
    assert timed['status']=='partial' and timed['reason']=='timeout'
    assert len(timed['evidence'])==1 and 'must not be captured' not in str(timed)
    for result in (asyncio.run(scenario(revoke=True)), asyncio.run(scenario(cancel=True))):
        assert result['status']=='cancelled' and not result['evidence'] and 'summary' not in result


def test_json_paging_roundtrip_and_invalidated_report():
    state=[True]
    task=sc.Task('t1',lambda:state[0],status='completed',report=report())
    task.capture('web_search','"\\\n中文'*3000,lambda:state[0])
    assert len(sc.encode(task.data())) > 6000  # Old projection hid even this short report.
    preview = json.loads(task.preview())
    assert len(task.preview()) <= 6000 and not preview['report_truncated']
    assert preview['findings'] == report()['findings']
    assert 'content' not in preview['evidence'][0]
    text=''; offset=0
    while True:
        raw=task.read('report',None,offset,200)
        assert len(raw)<=200
        value=json.loads(raw);text+=value['text']
        if value['next_offset'] is None:
            break
        assert value['next_offset']>offset
        offset=value['next_offset']
    assert json.loads(text)==task.report_data()
    source_text=''; offset=0
    while True:
        raw=task.read('evidence','t1:e1',offset,300)
        assert len(raw)<=300
        value=json.loads(raw);source_text+=value['text']
        if value['next_offset'] is None:break
        offset=value['next_offset']
    assert json.loads(source_text)==task.evidence['t1:e1'].data()
    state[0]=False
    assert json.loads(task.read('report',None,0,200))['status']=='cancelled'
    assert not task.evidence and not task.report


def test_native_finish_argument_limit_and_strict_nested_validation():
    value=report();value['findings']*=5
    value['findings']=deepcopy(value['findings'])
    for item in value['findings']:
        item['text']='长'*1400
    raw=sc.encode(value)
    assert 6000<len(raw)<16000
    msg=turn(calls=[('finish_task',{})]).message
    msg['tool_calls'][0]['function']['arguments']=raw
    assert native_chat.parse_turn({'choices':[{'message':msg}]}).ok
    assert subagent.validate_finish(raw,set())==value
    msg['tool_calls'][0]['function']['arguments']='x'*16001
    assert not native_chat.parse_turn({'choices':[{'message':msg}]}).ok
    with pytest.raises(ValueError):
        subagent.validate_finish('{"summary":"a","summary":"b","findings":[],"open_questions":[]}',set())
    value=report();value['findings'][0]['status']='verified'
    with pytest.raises(ValueError):
        subagent.validate_finish(sc.encode(value),set())


def test_materials_only_host_view_refs_exclude_system():
    source=sc.encode({'ref':'s1','slot':'current_message','content':'quote','author_ref':'outer'})
    value=sc.materials([{'role':'system','content':'PERSONA'}, {'role':'user','content':source}],('s1',))
    assert value=={'s1':source,'current':source}
    assert 'PERSONA' not in str(value)


def test_parent_small_context_keeps_valid_task_continuation_and_replans():
    from qq_hermes_bridge import conversation_controller as cc
    from test_speech_intent import targets
    from test_conversation_controller import submit, plan
    budget=Budget(time.monotonic()+150)
    state=cc.Controller(targets(),view_refs=('s1',))
    seen=[]
    replies=iter([turn(calls=[('delegate_task',{'task':'x','context_refs':[],'tools':[]})]),
                  submit(plan(['o1'])),turn('按前提比较。')])
    class Worker:
        def valid(self):return True
        async def execute(self,*args):
            return sc.encode({'task_id':'t1','status':'completed','summary':'"\\\n中文'*4000})
    async def complete(messages,*args):
        seen.append(deepcopy(messages))
        result=next(replies);budget.settle(budget.reserve(1000),result);return result
    async def forbidden(*args):pytest.fail('delegation must have its own dispatch')
    result=asyncio.run(answer_agent.run([],tools=subagent.TOOLS,complete=complete,execute=forbidden,
        accept=bool,repair=lambda _:'repair',targets=state.targets,controller=state,reply_required=True,
        budget=budget,delegation=Worker(),context_budget=10000))
    assert result.text=='按前提比较。'
    observation=json.loads(next(m['content'] for m in seen[1] if m['role']=='tool'))
    content=json.loads(observation['content'])
    assert content['task_id']=='t1' and content['report_truncated']


def test_optional_name_cannot_delegate_before_participation():
    from test_speech_intent import targets
    budget=Budget(time.monotonic()+150)
    class Worker:
        def valid(self):return True
        async def execute(self,*args):pytest.fail('unadmitted optional speech delegated')
    replies=iter([turn(calls=[('delegate_task',{'task':'x','context_refs':[],'tools':[]})]),
                  turn(calls=[('skip_reply',{})])])
    async def complete(*args):
        result=next(replies);budget.settle(budget.reserve(1000),result);return result
    async def forbidden(*args):pytest.fail('no tool should run')
    result=asyncio.run(answer_agent.run([],tools=subagent.TOOLS,complete=complete,execute=forbidden,
        accept=bool,repair=lambda _:'repair',targets=targets(),participation_required=True,
        budget=budget,delegation=Worker()))
    assert result.delivery.action=='silence' and budget.tool_calls==0


def test_hidden_delegation_during_optional_understanding_is_not_executed():
    from qq_hermes_bridge import turn_understanding
    from test_speech_intent import targets
    budget=Budget(time.monotonic()+150)
    chosen=targets()
    class Worker:
        def valid(self):return True
        async def execute(self,*args):pytest.fail('hidden tool bypassed participation')
    async def complete(*args):
        result=turn(calls=[('delegate_task',{'task':'x','context_refs':[],'tools':[]})])
        budget.settle(budget.reserve(1000),result)
        return result
    async def forbidden(*args):pytest.fail('no source tool should run')
    result=asyncio.run(answer_agent.run([],tools=subagent.TOOLS,complete=complete,execute=forbidden,
        accept=bool,repair=lambda _:'repair',targets=chosen,participation_required=True,
        understanding=turn_understanding.Understanding(chosen),budget=budget,delegation=Worker(),max_rounds=2))
    assert not result.text and not result.delivery


def test_long_report_pages_conditions_separately_from_raw_evidence():
    task=sc.Task('t1',lambda:True,status='completed',report=report())
    task.report['findings']=[dict(task.report['findings'][0], text='条件推论'*500) for _ in range(8)]
    evidence=task.capture('read_url','原文'*6000,lambda:True)
    preview=json.loads(task.preview())
    assert preview['report_truncated'] and 'findings' not in preview
    chunks=[]; offset=0
    while True:
        page=json.loads(task.read('report',None,offset,2400))
        chunks.append(page['text'])
        if page['next_offset'] is None:break
        offset=page['next_offset']
    data=json.loads(''.join(chunks))
    assert data['findings']==task.report['findings']
    assert 'content' not in data['evidence'][0]
    assert json.loads(task.read('evidence',evidence.ref,0,2400))['next_offset']


def test_completed_worker_keeps_short_report_when_source_is_long():
    async def read(*args):return '长原始材料\n'*3000
    manager,budget,seen,events,calls=fixture([
        turn(calls=[('read_url',{'url':'https://example.com/'})]),finish(('t1:e1',))],execute=read)
    preview=json.loads(asyncio.run(delegate(manager,names=['read_url'])))
    assert preview['status']=='completed' and not preview['report_truncated']
    assert preview['findings']==report(('t1:e1',))['findings']
    assert 'content' not in preview['evidence'][0]
    assert manager.tasks['t1'].evidence['t1:e1'].content.startswith('长原始材料')
    assert budget.snapshot()['reserved_tokens']==0

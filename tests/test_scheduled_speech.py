"""Recurring reminders use invented groups and mocked generation/delivery only."""
import asyncio
from datetime import datetime
import json
from zoneinfo import ZoneInfo

import pytest

from qq_hermes_bridge import scheduled_speech as ss

ZONE = ZoneInfo('Asia/Shanghai')
TIMES = [f'{hour:02d}:30' for hour in range(9, 24)]


def setup(tmp_path, dispatch, *, now=None):
    config = tmp_path / 'jobs.json'
    config.write_text(json.dumps({'jobs': [{'id': 'exercise', 'group_id': 101,
        'times': TIMES, 'instruction': '提醒大家做15个深蹲。'}]}))
    records = []
    scheduler = ss.Scheduler(config, tmp_path / 'state.sqlite3', dispatch=dispatch,
        record=records.append, now=now or (lambda: datetime(2026, 11, 23, 9, 30, tzinfo=ZONE)))
    return scheduler, records


@pytest.mark.parametrize('hour,minute,expected', [(9,29,False),(9,30,True),(9,31,False),
    (10,30,True),(11,30,True),(12,30,True),(20,30,True),(23,30,True),(23,31,False),(0,30,False)])
def test_full_day_slots_and_timezone(tmp_path, hour, minute, expected):
    scheduler,_ = setup(tmp_path,None)
    job, = ss.load_jobs(scheduler.config)
    when = datetime(2026,11,23,hour,minute,45,tzinfo=ZONE)
    assert bool(job.due(when.astimezone(ZoneInfo('UTC')))) == expected
    assert len(job.times) == 15


def test_all_fifteen_slots_once_and_next_day(tmp_path):
    calls=[]
    current=[datetime(2026,11,23,9,30,tzinfo=ZONE)]
    async def dispatch(job,slot,valid):
        assert valid()
        calls.append((job.group_id,slot));return 'sent'
    scheduler,records=setup(tmp_path,dispatch,now=lambda:current[0])
    async def run():
        for hour in range(9,24):
            current[0]=current[0].replace(hour=hour)
            await scheduler.tick();await scheduler.tick()
        restarted=ss.Scheduler(scheduler.config,scheduler.ledger.path,dispatch=dispatch,
            record=records.append,now=lambda:current[0])
        await restarted.tick()
        current[0]=datetime(2026,11,24,9,30,tzinfo=ZONE)
        await restarted.tick()
    asyncio.run(run())
    assert len(calls)==16 and all(group==101 for group,_ in calls)
    assert len(records)==16


def test_two_workers_claim_same_slot_atomically(tmp_path):
    calls=[]
    async def dispatch(*args):
        calls.append(1);await asyncio.sleep(.02);return 'sent'
    scheduler,records=setup(tmp_path,dispatch)
    second=ss.Scheduler(scheduler.config,scheduler.ledger.path,dispatch=dispatch,
        record=records.append,now=scheduler.now)
    async def run():await asyncio.gather(scheduler.tick(),second.tick())
    asyncio.run(run())
    assert calls==[1]


@pytest.mark.parametrize('outcome', ['failed','skipped','exception','cancel'])
def test_failed_or_uncertain_occurrence_is_not_resent(tmp_path,outcome):
    calls=[]
    async def dispatch(*args):
        calls.append(1)
        if outcome=='exception':raise RuntimeError('invented')
        if outcome=='cancel':raise asyncio.CancelledError()
        return outcome
    scheduler,_=setup(tmp_path,dispatch)
    async def run():
        try:await scheduler.tick()
        except asyncio.CancelledError:pass
        await scheduler.tick()
    asyncio.run(run())
    assert calls==[1] and scheduler.inflight==0


def test_no_catchup_and_live_disable_or_edit(tmp_path):
    current=[datetime(2026,11,23,9,31,tzinfo=ZONE)]
    calls=[]
    async def dispatch(job,slot,valid):
        assert valid()
        scheduler.config.write_text('{"jobs": []}')
        assert not valid()
        calls.append(1);return 'skipped'
    scheduler,_=setup(tmp_path,dispatch,now=lambda:current[0])
    async def run():
        await scheduler.tick();assert calls==[]
        current[0]=current[0].replace(hour=10,minute=30)
        await scheduler.tick()
    asyncio.run(run());assert calls==[1]


@pytest.mark.parametrize('times', [['24:30'],['9:30'],[],['09:61']])
def test_invalid_config_cannot_dispatch(tmp_path,times):
    scheduler,_=setup(tmp_path,None)
    data=json.loads(scheduler.config.read_text());data['jobs'][0]['times']=times
    scheduler.config.write_text(json.dumps(data))
    with pytest.raises(ValueError):ss.load_jobs(scheduler.config)


def test_prompt_uses_current_persona_and_task_not_fake_chat():
    job=ss.Job('exercise',101,tuple(TIMES),'提醒大家做15个深蹲。')
    persona='完整虚构人设，不改语气。'
    prompt=ss.prompt(job,datetime(2026,11,23,12,30,tzinfo=ZONE),persona)
    assert persona in prompt.messages[0].content
    assert '15个深蹲' in prompt.messages[1].content
    assert '12:30:00+08:00' in prompt.messages[1].content
    assert not any(m.role=='assistant' for m in prompt.messages)


def runtime_setup(monkeypatch):
    from test_conversation_controller_runtime import configure
    bridge=configure(monkeypatch)
    monkeypatch.setattr(bridge,'SCHEDULED_SPEECH_ENABLED',True)
    monkeypatch.setattr(bridge,'CONTEXT_PERSIST_ENABLED',False)
    monkeypatch.setattr(bridge,'group_access_enabled',lambda g:g==101)
    monkeypatch.setattr(bridge,'persona_bundle_for_prompt',lambda g:f'group-{g}-persona')
    sent,remembered=[],[]
    def generate(prompt,group,**kwargs):
        assert group==101 and 'group-101-persona' in prompt.messages[0].content
        assert kwargs=={'use_context':False,'purpose':'scheduled_reminder'}
        return {'ok':True,'text':'起来活动下 深蹲15个'}
    async def send(group,message,**kwargs):
        if kwargs['before_send']():return {'ok':True},True
        sent.append((group,message));return {'status':'ok','data':{'message_id':61}},False
    monkeypatch.setattr(bridge,'generate_direct_text_result',generate)
    monkeypatch.setattr(bridge,'send_group_msg_rate_limited',send)
    monkeypatch.setattr(bridge,'remember_bot_reply',lambda g,t,b:remembered.append({'text':t}))
    monkeypatch.setattr(bridge,'recent_messages_for_group',lambda g:remembered)
    return bridge,sent,remembered


def test_runtime_ledger_to_model_to_single_confirmed_send(tmp_path,monkeypatch):
    bridge,sent,remembered=runtime_setup(monkeypatch)
    scheduler,_=setup(tmp_path,bridge.dispatch_scheduled_speech)
    async def run():await scheduler.tick();await scheduler.tick()
    asyncio.run(run())
    assert len(sent)==len(remembered)==1 and sent[0][0]==101
    assert remembered[0]['message_id']=='61'
    assert '深蹲15个' in remembered[0]['text']


@pytest.mark.parametrize('failure', ['empty','whitespace','reasoning_only','model_error','disabled','revoked','no_receipt'])
def test_runtime_failure_or_revocation_never_records_success(monkeypatch,failure):
    bridge,sent,remembered=runtime_setup(monkeypatch)
    active=[True]
    if failure in ('empty','model_error'):
        monkeypatch.setattr(bridge,'generate_direct_text_result',lambda *a,**k:
            {'ok':failure!='model_error','text':'' if failure=='empty' else '错误内容'})
    if failure in ('whitespace','reasoning_only'):
        monkeypatch.setattr(bridge,'generate_direct_text_result',lambda *a,**k:
            {'ok':True,'text':'   ' if failure=='whitespace' else '<think>内部思考</think>'})
    if failure=='disabled':monkeypatch.setattr(bridge,'SCHEDULED_SPEECH_ENABLED',False)
    if failure=='revoked':
        def generate(*args,**kwargs):active[0]=False;return {'ok':True,'text':'深蹲15个'}
        monkeypatch.setattr(bridge,'generate_direct_text_result',generate)
    if failure=='no_receipt':
        async def send(*args,**kwargs):return {'status':'ok','data':{}},False
        monkeypatch.setattr(bridge,'send_group_msg_rate_limited',send)
    result=asyncio.run(bridge.dispatch_scheduled_speech(ss.Job('exercise',101,tuple(TIMES),'深蹲15个'),
        datetime(2026,11,23,9,30,tzinfo=ZONE),lambda:active[0]))
    assert result in ('failed','skipped') and not remembered and not sent


def test_lifespan_starts_and_closes_scheduler(tmp_path,monkeypatch):
    from test_persona_and_commands import load_bridge_module
    bridge=load_bridge_module()
    config=tmp_path/'empty.json';config.write_text('{"jobs": []}')
    monkeypatch.setattr(bridge,'SCHEDULED_SPEECH_ENABLED',True)
    monkeypatch.setattr(bridge,'SCHEDULED_SPEECH_FILE',config)
    monkeypatch.setattr(bridge,'SCHEDULED_SPEECH_STATE',tmp_path/'state.sqlite3')
    async def noop(*args,**kwargs):pass
    for name in ('warm_style_learning_cards','warm_local_ocr_runtime','wait_ocr_semantic_tasks',
                 'wait_feedback_learning_tasks','wait_style_learning_tasks'):
        monkeypatch.setattr(bridge,name,noop)
    monkeypatch.setattr(bridge,'start_memory_organization',lambda:None)
    monkeypatch.setattr(bridge,'schedule_episodic_memory_reconciliation',lambda group:None)
    async def run():
        async with bridge.app_lifespan(bridge.app):
            owner=bridge._scheduled_speech
            assert owner is not None and owner.task is not None
            task=owner.task
        assert task.done() and bridge._scheduled_speech is None
    asyncio.run(run())


def test_slow_first_group_does_not_drop_second_due_group(tmp_path):
    from datetime import timedelta
    current=[datetime(2026,11,23,9,30,50,tzinfo=ZONE)]
    calls=[]
    async def dispatch(job,slot,valid):
        assert valid()
        calls.append(job.group_id)
        current[0]+=timedelta(seconds=70)
        return 'sent'
    scheduler,_=setup(tmp_path,dispatch,now=lambda:current[0])
    data=json.loads(scheduler.config.read_text())
    data['jobs'].append({**data['jobs'][0],'id':'exercise-second','group_id':202})
    scheduler.config.write_text(json.dumps(data))
    asyncio.run(scheduler.tick())
    assert calls==[101,202]

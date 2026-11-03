import asyncio
import time

import pytest

from qq_hermes_bridge import speak_command, voice_output
from test_reply_actions import configure_native, GROUP
from test_direct_reply_inflight import make_at_event
from test_voice_output import SCRIPT, SPOKEN, WRITTEN, VOICE_CONTROL, wav
from test_answer_agent import turn


@pytest.mark.parametrize("text", ["/speak", " /SPEAK\n"])
def test_exact_command(text):
    assert speak_command.is_speak_command(text)


@pytest.mark.parametrize("text", ["speak", "/speaker", "/speak hello", "他说/speak", "https://example.test/speak"])
def test_not_embedded(text):
    assert not speak_command.is_speak_command(text)


def test_queue_one_running_one_waiting_global_and_duplicate():
    async def run():
        queue = speak_command.Queue()
        entered, release = asyncio.Event(), asyncio.Event()
        seen, errors = [], []
        async def process(job):
            seen.append(job.event['message_id'])
            entered.set()
            await release.wait()
        async def failed(job, reason):
            errors.append(reason)
        def submit(mid, group=1):
            return queue.submit({'group_id':group,'message_id':mid},0,process,failed)
        assert submit(1) == 'queued'
        await entered.wait()
        assert submit(1) == 'duplicate'
        assert submit(2,2) == 'queued'
        assert submit(3,3) == 'busy'
        release.set()
        await queue.task
        assert seen == [1,2] and not errors
        assert queue.active is None and not queue.waiting
        await queue.close()
    asyncio.run(run())


def test_timeout_releases_queue_but_uncertain_send_has_no_notice():
    async def run():
        q=speak_command.Queue(timeout=.01)
        notices=[]
        async def process(job):
            job.send_started = job.event['message_id'] == 2
            await asyncio.sleep(1)
        async def failed(job, reason):
            notices.append((job.event['message_id'],reason))
        for mid in (1,2):
            q.submit({'group_id':1,'message_id':mid},0,process,failed)
        await q.task
        assert notices == [(1,'timeout')]
        assert q.active is None
    asyncio.run(run())


def test_invalidation_removes_waiting_and_close_stops_active():
    async def run():
        q=speak_command.Queue()
        started=asyncio.Event()
        async def process(job):
            started.set()
            await asyncio.sleep(60)
        async def failed(*args):
            pytest.fail('cancelled work must stay silent')
        for mid in (1,2): q.submit({'group_id':1,'message_id':mid},0,process,failed)
        await started.wait()
        q.invalidate(1)
        assert q.active.cancelled and not q.waiting
        await q.close()
        assert q.active is None and q.task is None
    asyncio.run(run())


def configure(monkeypatch):
    bridge=configure_native(monkeypatch)
    bridge.VOICE_OUTPUT_SETTINGS=voice_output.Settings(True,frozenset({GROUP}))
    bridge.SPEAK_QUEUE=speak_command.Queue()
    monkeypatch.setattr(bridge,'group_access_enabled',lambda _:True)
    monkeypatch.setattr(bridge,'is_allowed_group',lambda e:e.get('group_id')==GROUP)
    monkeypatch.setattr(bridge,'MIN_SECONDS_BETWEEN_REPLIES',0)
    bridge._reply_trace_epochs.clear()
    event={**make_at_event(message_id=701),'_speak_command':True,
           'message':[{'type':'text','data':{'text':'/speak'}}]}
    return bridge,event


@pytest.mark.parametrize('mode',['ok','busy','edited','recalled','disabled','rejected','uncertain','missing_receipt'])
def test_request_generation_synthesis_delivery(monkeypatch,mode):
    bridge,event=configure(monkeypatch)
    async def complete(session,tools,**kwargs):
        assert any(speak_command.POLICY in str(m.get('content','')) for m in session)
        assert any('/speak' in str(m.get('content','')) for m in session)
        return turn(WRITTEN,calls=[('choose_delivery',VOICE_CONTROL)])
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    seen=[]
    async def synthesize(script):
        assert script==SCRIPT
        if mode=='recalled': bridge._reply_trace_epochs[GROUP]=1
        if mode=='disabled': bridge.VOICE_OUTPUT_SETTINGS=voice_output.Settings()
        return voice_output.Audio('busy') if mode=='busy' else voice_output.validate_wav(wav())
    monkeypatch.setattr(bridge.VOICE_OUTPUT_CLIENT,'synthesize',synthesize)
    if mode=='edited': monkeypatch.setattr(bridge,'finalize_direct_reply',lambda _: '已修改。')
    async def send(gid,message):
        seen.append((message,voice_output.ARCHIVE_TRANSCRIPT.get()))
        if message[0]['type']=='record':
            if mode=='rejected':return {'status':'failed','retcode':100}
            if mode=='uncertain':return {'error':'timeout'}
            if mode=='missing_receipt':return {'status':'ok','data':{}}
        return {'status':'ok','data':{'message_id':901}}
    monkeypatch.setattr(bridge,'send_group_msg',send)
    async def run():
        job=speak_command.Request(event,GROUP,0,time.monotonic())
        await bridge.process_speak_request(job)
        assert voice_output.ARCHIVE_TRANSCRIPT.get() is None
    asyncio.run(run())
    if mode in {'recalled','disabled'}:
        assert not seen
    elif mode in {'busy','edited'}:
        assert len(seen)==1 and seen[0][0][0]=={'type':'reply','data':{'id':'701'}}
    else:
        assert seen[0][0][0]['type']=='record' and seen[0][1]==(GROUP,SPOKEN)
        assert len(seen)==(2 if mode=='rejected' else 1)
    if mode=='ok':
        item=bridge.recent_messages_for_group(GROUP)[-1]
        assert item['text']==SPOKEN and item['message_id']=='901' and '语音' in item['annotation']
    else:
        assert not any(i.get('text')==SPOKEN for i in bridge.recent_messages_for_group(GROUP))


def test_command_without_at_queue_full_quotes_and_does_not_generate(monkeypatch):
    bridge,event=configure(monkeypatch)
    seen=[]
    class Full:
        def submit(self,*args):return 'busy'
    monkeypatch.setattr(bridge,'SPEAK_QUEUE',Full())
    async def send(gid,message):
        seen.append(message)
        return {'status':'ok','data':{'message_id':9}}
    monkeypatch.setattr(bridge,'send_group_msg',send)
    action=bridge.select_command_action(event,'/speak',GROUP)
    result=asyncio.run(bridge.execute_command_action(GROUP,event,action))
    assert result['replied'] and len(seen)==1
    assert seen[0][0]=={'type':'reply','data':{'id':'701'}}
    assert '稍后再试' in seen[0][1]['data']['text']


def test_webhook_routes_speak_before_learning_and_private_is_ignored(monkeypatch):
    bridge,event=configure(monkeypatch)
    submitted=[]
    class Capture:
        def submit(self,event,*args):
            submitted.append(event)
            return 'queued'
    monkeypatch.setattr(bridge,'SPEAK_QUEUE',Capture())
    def forbidden(*args,**kwargs):
        pytest.fail('command must not run ordinary learning, context OCR, or send inline')
    for name in ('remember_message_and_schedule_context_ocr','schedule_background_fact_learning',
                 'schedule_episodic_memory_learning','send_group_msg'):
        monkeypatch.setattr(bridge,name,forbidden)
    bridge.BRIDGE_INBOUND_TOKEN=''
    class Request:
        async def json(self):return event
    async def run():
        result=await bridge.onebot_event(Request())
        assert result['queued'] and len(submitted)==1
        event['message_type']='private'
        assert (await bridge.onebot_event(Request()))['ignored']=='not_group_message'
        assert len(submitted)==1
    asyncio.run(run())


def test_expired_waiting_job_is_not_generated():
    async def run():
        q=speak_command.Queue(max_wait=0)
        seen=[]
        async def process(job):pytest.fail('expired work must not generate')
        async def failed(job,reason):seen.append(reason)
        q.submit({'group_id':1,'message_id':1},0,process,failed)
        await q.task
        assert seen==['expired']
    asyncio.run(run())

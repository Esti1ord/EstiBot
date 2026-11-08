import asyncio
import time

import pytest

from qq_hermes_bridge import speak_command, voice_output
from test_reply_actions import configure_native, GROUP
from test_direct_reply_inflight import make_at_event
from test_voice_output import SCRIPT, SPOKEN, WRITTEN, VOICE_CONTROL, wav
from test_answer_agent import turn


@pytest.mark.parametrize("text", ["/speak", " /SPEAK\n", "/speak hello", "/speak 你好", "/speak\n你好"])
def test_exact_command(text):
    assert speak_command.is_speak_command(text)


@pytest.mark.parametrize("text", ["speak", "/speaker", "/speak你好", "他说/speak", "https://example.test/speak"])
def test_not_embedded(text):
    assert not speak_command.is_speak_command(text)


def test_queue_one_running_one_waiting_global_and_duplicate():
    async def run():
        queue = speak_command.Queue(capacity=2)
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
        q=speak_command.Queue(timeout=.01, capacity=2)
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
        q=speak_command.Queue(capacity=2)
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
    monkeypatch.setattr(bridge, "VOICE_OUTPUT_SETTINGS", voice_output.Settings(True,frozenset({GROUP})))
    monkeypatch.setattr(bridge, "SPEAK_QUEUE", speak_command.Queue())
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
    async def synthesize(script, **kwargs):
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
        assert len(seen)==(2 if mode in {'rejected','ok'} else 1)
    if mode=='ok':
        assert seen[1][0] == [{'type':'reply','data':{'id':'901'}}, {'type':'text','data':{'text':WRITTEN}}]
        assert seen[1][1] is None
        assert bridge.recent_messages_for_group(GROUP)[-1]['text'] == WRITTEN
        item=bridge.recent_messages_for_group(GROUP)[-2]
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


@pytest.mark.parametrize('command,expected', [('/SPEAK  Hello\n世界', 'Hello\n世界'), ('/speak\u3000こんにちは', 'こんにちは'), ('/speak', '')])
def test_command_preserves_argument(command, expected):
    assert speak_command.command_content(command) == expected


@pytest.mark.parametrize('content', ['', '今天终于完成考试了，陪我庆祝一下', '@12345'])
def test_argument_reaches_prompt_targets_and_answer(monkeypatch, content):
    from dataclasses import replace
    from test_reply_actions import targets
    bridge, event = configure(monkeypatch)
    event['message'][0]['data']['text'] = '/speak ' + content
    if content == '@12345':
        event['message'] = [{'type': 'text', 'data': {'text': '/speak '}}, {'type': 'at', 'data': {'qq': '12345'}}]
    question = content or '/speak'
    seen = []
    def target(e, text):
        seen.append(('targets', text))
        return targets()
    async def prompt(e, text, *args, **kwargs):
        seen.append(('prompt', text))
        return 'prompt'
    async def answer(p, group, e, intent, text):
        seen.append(('answer', text))
        return {'reply': SPOKEN, 'delivery': replace(targets().default_delivery(),
            output_mode='voice', voice_script=SCRIPT, voice_translation=WRITTEN)}, None
    async def synthesize(script, **kwargs):
        return voice_output.Audio('busy')
    async def notice(*args, **kwargs):
        pass
    monkeypatch.setattr(bridge, 'reply_action_targets_for_event', target)
    monkeypatch.setattr(bridge, 'build_prompt_async', prompt)
    monkeypatch.setattr(bridge, 'generate_direct_agent_reply', answer)
    monkeypatch.setattr(bridge.VOICE_OUTPUT_CLIENT, 'synthesize', synthesize)
    monkeypatch.setattr(bridge, 'speak_request_failed', notice)
    asyncio.run(bridge.process_speak_request(speak_command.Request(event, GROUP, 0, time.monotonic())))
    assert seen == [('targets', question), ('prompt', question), ('answer', question)]


@pytest.mark.parametrize('mode', ['rejected', 'uncertain', 'missing_receipt', 'recall_after_voice', 'recall_at_translation', 'ok'])
def test_translation_is_after_confirmed_voice_and_never_replays(monkeypatch, mode):
    bridge, event = configure(monkeypatch)
    async def complete(*args, **kwargs):
        return turn(WRITTEN, calls=[('choose_delivery', VOICE_CONTROL)])
    async def synthesize(script, **kwargs):
        return voice_output.validate_wav(wav())
    sent = []
    async def send(group, message, **kwargs):
        is_voice = message[0]['type'] == 'record'
        if mode == 'recall_at_translation' and not is_voice:
            bridge._reply_trace_epochs[GROUP] = 1
        if kwargs['before_send']():
            return {}, True
        sent.append(message)
        if is_voice:
            assert voice_output.ARCHIVE_TRANSCRIPT.get() == (GROUP, SPOKEN)
            if mode == 'recall_after_voice':
                bridge._reply_trace_epochs[GROUP] = 1
            return {'status': 'ok', 'data': {'message_id': 901}}, False
        assert voice_output.ARCHIVE_TRANSCRIPT.get() is None
        assert message[0] == {'type': 'reply', 'data': {'id': '901'}}
        return ({'status': 'failed', 'retcode': 100} if mode == 'rejected' else
                {'error': 'timeout'} if mode == 'uncertain' else
                {'status': 'ok', 'data': {}} if mode == 'missing_receipt' else
                {'status': 'ok', 'data': {'message_id': 902}}), False
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    monkeypatch.setattr(bridge.VOICE_OUTPUT_CLIENT, 'synthesize', synthesize)
    monkeypatch.setattr(bridge, 'send_group_msg_rate_limited', send)
    asyncio.run(bridge.process_speak_request(speak_command.Request(event, GROUP, 0, time.monotonic())))
    assert len(sent) == (1 if mode.startswith('recall_') else 2)
    translated = [i for i in bridge.recent_messages_for_group(GROUP) if i.get('text') == WRITTEN]
    assert bool(translated) == (mode == 'ok')
    if translated:
        assert translated[0]['message_id'] == '902'


def test_plain_answer_recovers_into_voice_and_translation(monkeypatch):
    bridge,event=configure(monkeypatch)
    rounds=[]
    async def complete(session,tools,**kwargs):
        rounds.append(1)
        if len(rounds)==1:
            return turn(WRITTEN)
        assert any(voice_output.COMPLETION_REMINDER in str(m.get('content','')) for m in session)
        return turn(WRITTEN,calls=[('choose_delivery',VOICE_CONTROL)])
    async def synthesize(script, **kwargs):
        assert script==SCRIPT
        return voice_output.validate_wav(wav())
    sent=[]
    async def send(group,message):
        sent.append(message)
        return {'status':'ok','data':{'message_id':900+len(sent)}}
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    monkeypatch.setattr(bridge.VOICE_OUTPUT_CLIENT,'synthesize',synthesize)
    monkeypatch.setattr(bridge,'send_group_msg',send)
    asyncio.run(bridge.process_speak_request(speak_command.Request(event,GROUP,0,time.monotonic())))
    assert len(rounds)==2 and len(sent)==2
    assert sent[0][0]['type']=='record'
    assert sent[1]==[{'type':'reply','data':{'id':'901'}},{'type':'text','data':{'text':WRITTEN}}]

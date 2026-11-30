"""Main-model voice tool: invented inputs and mocked TTS/QQ only."""
import asyncio
import json

import pytest

from qq_hermes_bridge import answer_agent, answer_tools, voice_output
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event
from test_speak_command import configure, GROUP
from test_voice_output import SPOKEN, WRITTEN, wav

ARGS = {'text': SPOKEN, 'translation': WRITTEN, 'language': 'ja'}


def setup(monkeypatch):
    bridge, _ = configure(monkeypatch)
    return bridge, make_at_event(message_id=801, text='用声音跟我打个招呼吧')


def test_tool_is_opt_in_and_not_a_subagent_read():
    from qq_hermes_bridge import subagent, turn_understanding
    assert 'speak' not in subagent.READ_TOOLS | turn_understanding.READ_TOOLS
    assert not answer_tools.enabled_tools(web=False, memory=False, images=False)
    assert answer_tools.enabled_tools(web=False, memory=False, images=False, speak=True) == [answer_agent.SPEAK_TOOL]


@pytest.mark.parametrize('mode', ['disabled', 'private', 'other_group', 'recalled', 'command'])
def test_admission_rechecks_scope(monkeypatch, mode):
    bridge, event = setup(monkeypatch)
    if mode == 'disabled': bridge.VOICE_OUTPUT_SETTINGS = voice_output.Settings()
    if mode == 'private': event['message_type'] = 'private'
    if mode == 'other_group': event['group_id'] += 1
    if mode == 'recalled': bridge._reply_trace_epochs[GROUP] = 1
    if mode == 'controller': monkeypatch.setattr(bridge, 'conversation_view_active', lambda _: True)
    if mode == 'command': event['_speak_command'] = True
    assert json.loads(bridge.submit_speak_tool(event, ARGS, epoch=0))['status'] == 'unavailable'
    assert bridge.SPEAK_QUEUE.task is None


@pytest.mark.parametrize('args', [{}, {'text': 'hello', 'translation': WRITTEN, 'language': 'ja'},
    {'text': '', 'translation': WRITTEN}, {'text': SPOKEN, 'translation': '', 'language': 'ja'},
    {**ARGS, 'group_id': 1}, {**ARGS, 'user_id': 1}, {**ARGS, 'text': 'あ' * 4001}])
def test_invalid_script_or_external_target_never_queues(monkeypatch, args):
    bridge, event = setup(monkeypatch)
    assert json.loads(bridge.submit_speak_tool(event, args, epoch=0))['status'] == 'invalid_arguments'
    assert bridge.SPEAK_QUEUE.task is None


@pytest.mark.parametrize('entry', ['', 'ambient'])
def test_main_model_submits_without_waiting_or_mandatory_voice_controls(monkeypatch, entry):
    bridge, event = setup(monkeypatch)
    if entry:
        event['_atmosphere_entry'] = entry
    args = {'text': WRITTEN} if entry == 'ambient' else ARGS
    release, started = asyncio.Event(), asyncio.Event()
    jobs, schemas = [], []
    async def process(job):
        jobs.append(job)
        started.set()
        await release.wait()
    monkeypatch.setattr(bridge, 'process_speak_request', process)
    replies = iter([turn(calls=[('speak', args)])])
    async def complete(session, tools, **kwargs):
        schemas.append(tools)
        return next(replies)
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    async def run():
        result, _ = await bridge.generate_direct_agent_reply('虚构请求', GROUP, event, {}, '用声音跟我打个招呼吧')
        assert result['ok'] and result['action'] == 'sent' and result['reply'] == ''
        assert len(schemas) == 1
        assert 'speak' in {s['function']['name'] for s in schemas[0]}
        speak = next(s['function'] for s in schemas[0] if s['function']['name'] == 'speak')
        assert speak['parameters']['properties']['language']['enum'] == (['zh'] if entry == 'ambient' else ['zh', 'ja'])
        controls = [s for s in schemas[0] if s['function']['name'] == 'choose_delivery']
        assert all('voice_script' not in s['function']['parameters']['properties'] for s in controls)
        await started.wait()
        assert len(jobs) == 1 and {k: v for k, v in jobs[0].event.items() if k != '_text_output_receipt'} == event
        assert isinstance(jobs[0].event['_text_output_receipt'], bridge.text_sending.ExternalReceipt)
        assert voice_output.script_text(jobs[0].script) == args['text']
        task = bridge.SPEAK_QUEUE.task
        assert not task.done()
        release.set()
        await task
        assert json.loads(bridge.submit_speak_tool(event, args, epoch=0))['status'] == 'duplicate'
        await bridge.SPEAK_QUEUE.close()
    asyncio.run(run())


@pytest.mark.parametrize('entry', ['ambient', 'at', 'name', 'reply_to_bot', ''])
def test_only_ambient_voice_rejects_japanese_and_keeps_chinese_default(monkeypatch, entry):
    bridge, event = setup(monkeypatch)
    event['_atmosphere_entry'] = entry
    queued = []
    class Queue:
        def submit(self, *args, **kwargs):
            queued.append(kwargs)
            return 'queued'
    monkeypatch.setattr(bridge, 'SPEAK_QUEUE', Queue())
    result = json.loads(bridge.submit_speak_tool(event, ARGS, epoch=0))
    assert result['status'] == ('invalid_arguments' if entry == 'ambient' else 'queued')
    assert len(queued) == (0 if entry == 'ambient' else 1)
    assert json.loads(bridge.submit_speak_tool(event, {'text': WRITTEN}, epoch=0))['status'] == 'queued'
    assert queued[-1]['script'] == (('zh', WRITTEN),)
    assert answer_agent.SPEAK_TOOL['function']['parameters']['properties']['language']['enum'] == ['zh', 'ja']


def test_tool_and_command_share_slot_and_do_not_retry_busy_message(monkeypatch):
    bridge, event = setup(monkeypatch)
    release, started = asyncio.Event(), asyncio.Event()
    jobs = []
    async def process(job):
        jobs.append(job)
        started.set()
        await release.wait()
    async def notice(*args, **kwargs): return {'ok': True}
    monkeypatch.setattr(bridge, 'process_speak_request', process)
    monkeypatch.setattr(bridge, 'speak_notice', notice)
    async def run():
        assert json.loads(bridge.submit_speak_tool(event, ARGS, epoch=0))['status'] == 'queued'
        await started.wait()
        assert (await bridge.enqueue_speak_command({**event, 'message_id': 802}))['ok']
        third = {**event, 'message_id': 803}
        assert json.loads(bridge.submit_speak_tool(third, ARGS, epoch=0))['status'] == 'busy'
        task = bridge.SPEAK_QUEUE.task
        release.set()
        await task
        assert len(jobs) == 1 and jobs[0].script
        assert json.loads(bridge.submit_speak_tool(third, ARGS, epoch=0))['status'] == 'duplicate'
        await bridge.SPEAK_QUEUE.close()
    asyncio.run(run())


@pytest.mark.parametrize('mode', ['ok', 'tts_failed', 'recalled', 'disabled', 'rejected', 'uncertain',
                                  'missing_receipt', 'recall_after_voice', 'recall_at_send'])
def test_tool_uses_existing_tts_send_translation_and_archive_owner(monkeypatch, mode):
    bridge, event = setup(monkeypatch)
    sent = []
    def forbidden(*args, **kwargs): pytest.fail('prepared tool must not generate a second script')
    monkeypatch.setattr(bridge, 'generate_direct_agent_reply', forbidden)
    async def synthesize(script, **kwargs):
        assert script == (('ja', SPOKEN),)
        if mode == 'recalled': bridge._reply_trace_epochs[GROUP] = 1
        if mode == 'disabled': bridge.VOICE_OUTPUT_SETTINGS = voice_output.Settings()
        return voice_output.Audio('busy') if mode == 'tts_failed' else voice_output.validate_wav(wav())
    async def send(group, message, **kwargs):
        assert group == GROUP
        is_voice = message[0]['type'] == 'record'
        if mode == 'recall_at_send': bridge._reply_trace_epochs[GROUP] = 1
        if kwargs['before_send'](): return {}, True
        sent.append((message, voice_output.ARCHIVE_TRANSCRIPT.get()))
        if is_voice:
            if mode == 'rejected': return {'status': 'failed', 'retcode': 100}, False
            if mode == 'uncertain': return {'error': 'timeout'}, False
            if mode == 'missing_receipt': return {'status': 'ok', 'data': {}}, False
            if mode == 'recall_after_voice': bridge._reply_trace_epochs[GROUP] = 1
        return {'status': 'ok', 'data': {'message_id': 901 if is_voice else 902}}, False
    monkeypatch.setattr(bridge.VOICE_OUTPUT_CLIENT, 'synthesize', synthesize)
    monkeypatch.setattr(bridge, 'send_group_msg_rate_limited', send)
    async def run():
        assert json.loads(bridge.submit_speak_tool(event, ARGS, epoch=0))['status'] == 'queued'
        await bridge.SPEAK_QUEUE.task
        assert voice_output.ARCHIVE_TRANSCRIPT.get() is None
        await bridge.SPEAK_QUEUE.close()
    asyncio.run(run())
    if mode in {'recalled', 'disabled', 'recall_at_send'}:
        assert not sent
    elif mode == 'ok':
        assert len(sent) == 2
        assert sent[0][1] == (GROUP, SPOKEN) and sent[1][1] is None
        assert sent[1][0] == [{'type': 'reply', 'data': {'id': '901'}}, {'type': 'text', 'data': {'text': WRITTEN}}]
        history = bridge.recent_messages_for_group(GROUP)
        assert list(history)[-2]['delivery']['addressee_id'] == str(event['user_id'])
        assert list(history)[-2]['delivery']['output_mode'] == 'voice'
        assert [(m['text'], m['message_id']) for m in list(history)[-2:]] == [(SPOKEN, '901'), (WRITTEN, '902')]
    else:
        assert len(sent) == (2 if mode == 'rejected' else 1)
        assert not any(m.get('text') == SPOKEN for m in bridge.recent_messages_for_group(GROUP))


@pytest.mark.parametrize('has_output', [False, True])
def test_speak_admission_reports_queued_only_without_a_delivery(monkeypatch, has_output):
    bridge, event = setup(monkeypatch)

    def submit(event, args, *, epoch):
        if has_output:
            event['_text_output_receipt'].message_id = '901'
        return '{"status":"queued"}'

    async def complete(*args, **kwargs):
        return turn(calls=[('speak', ARGS)])

    async def send(*args):
        pytest.fail('speak admission must not send a separate text reply')

    monkeypatch.setattr(bridge, 'submit_speak_tool', submit)
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, {
        'event': event, 'user_text': '用声音跟我打个招呼吧', 'trigger': 'at'}))
    assert result['ok']
    assert result.get('queued', False) is not has_output


@pytest.mark.parametrize('name,args', [('speak', ARGS), ('draw', {'description': '猫'})])
@pytest.mark.parametrize('required,early', [(False, False), (False, True), (True, True)])
def test_send_tools_preserve_controller_plan_and_participation(name, args, required, early):
    from qq_hermes_bridge import conversation_controller
    from test_reply_actions import targets
    from test_conversation_controller import submit, SKIP
    state = conversation_controller.Controller(targets())
    sending = turn(calls=[(name, args)])
    blocked = early and not required
    replies = iter([sending, SKIP] if blocked else
        [sending, submit(), turn('好呀。')] if early else [submit(), sending, turn('好呀。')])
    executed = []
    async def complete(*args): return next(replies)
    async def execute(name, args, timeout):
        executed.append(name)
        return '{"status":"queued"}'
    result = asyncio.run(answer_agent.run([], tools=[answer_agent.SPEAK_TOOL, answer_agent.DRAW_TOOL],
        complete=complete, execute=execute, accept=bool, repair=lambda _: 'retry',
        controller=state, targets=state.targets, participation_required=True, reply_required=required))
    if blocked:
        assert not executed and result.delivery.action == 'silence'
    else:
        assert executed == [name] and result.text == '好呀。'
        assert state.plan is not None and state.reading_returns == 0


@pytest.mark.parametrize('mode', ['disabled', 'private', 'other_group', 'command'])
def test_main_tool_catalog_excludes_unavailable_requests(monkeypatch, mode):
    bridge, event = setup(monkeypatch)
    intent = {}
    if mode == 'disabled': bridge.VOICE_OUTPUT_SETTINGS = voice_output.Settings()
    if mode == 'private': event['message_type'] = 'private'
    if mode == 'other_group': event['group_id'] += 1
    if mode == 'command': event['_speak_command'] = True
    seen = []
    async def complete(session, tools, **kwargs):
        seen.append({s['function']['name'] for s in tools})
        return turn('你好。')
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    asyncio.run(bridge.generate_direct_agent_reply('虚构请求', event['group_id'], event, intent, '你好'))
    assert seen and all('speak' not in names for names in seen)
    assert bridge.SPEAK_QUEUE.task is None

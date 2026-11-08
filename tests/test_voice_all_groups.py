"""All-group bilingual voice, with synthetic inputs and mocked transport."""
import asyncio
import json

import httpx
import pytest

from qq_hermes_bridge import speak_command, voice_output, voice_service
from test_answer_agent import turn
from test_conversation_controller import submit
from test_direct_reply_inflight import make_at_event
from test_speak_command import configure, GROUP
from test_voice_output import wav

ZH = '你好。今天过得怎么样？'
JA = 'こんにちは。'


def test_all_group_settings_keep_kill_switch_scope_and_invalid_config():
    settings = voice_output.Settings.from_env({'VOICE_OUTPUT_ENABLED': 'true', 'VOICE_OUTPUT_ALL_GROUPS': 'true'})
    assert settings.active(1) and settings.active(999999)
    assert not any(settings.active(g) for g in (None, 0, -1, True, '1'))
    assert not voice_output.Settings(all_groups=True).active(1)
    restricted = voice_output.Settings(True, frozenset({1}))
    assert restricted.active(1) and not restricted.active(2)
    assert not voice_output.Settings.from_env({'VOICE_OUTPUT_ENABLED': 'true', 'VOICE_OUTPUT_ALL_GROUPS': 'true',
                                              'VOICE_OUTPUT_URL': 'http://external.test'}).enabled


@pytest.mark.parametrize('script', [[{'text': ZH}], [{'text': ZH, 'language': 'zh'}],
    [{'text': JA, 'language': 'ja'}], [{'text': ZH, 'language': 'zh'}, {'text': JA, 'language': 'ja'}]])
def test_service_accepts_supported_scripts_and_defaults_chinese(script):
    parsed = voice_output.parse_script(script)
    assert parsed and parsed[0][0] == script[0].get('language', 'zh')
    seen = []
    def synthesize(value):
        seen.append(value)
        return wav()
    async def run():
        app = voice_service.create_app(synthesize)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://local') as client:
            assert (await client.post('/tts', json={'segments': script})).status_code == 200
    asyncio.run(run())
    assert seen == [parsed]


def test_groups_admit_independently_no_wait_dedup_recall_and_close():
    async def run():
        pool = speak_command.GroupQueues()
        entered = asyncio.Event()
        release = asyncio.Event()
        seen = []
        async def process(job):
            seen.append(job)
            if len(seen) == 2: entered.set()
            await release.wait()
        async def failed(*args): pytest.fail('unexpected failure')
        def event(g, mid): return {'group_id': g, 'message_id': mid}
        assert pool.submit(event(1, 1), 0, process, failed) == 'queued'
        assert pool.submit(event(1, 2), 0, process, failed) == 'busy'
        assert pool.submit(event(2, 1), 0, process, failed) == 'queued'
        await entered.wait()
        assert pool.status() == {'busy': True, 'active_groups': 2, 'waiting': 0}
        pool.invalidate(1)
        assert seen[0].cancelled and not seen[1].cancelled
        tasks = [q.task for q in pool.groups.values()]
        release.set()
        await asyncio.gather(*tasks)
        assert pool.submit(event(1, 2), 0, process, failed) == 'duplicate'
        assert not pool.status()['busy']
        await pool.close()
        assert pool.submit(event(3, 1), 0, process, failed) == 'unavailable'
    asyncio.run(run())


@pytest.mark.parametrize('cancel_waiter', [False, True])
def test_gpu_is_serialized_and_recalled_waiter_does_not_synthesize(cancel_waiter):
    async def run():
        entered, release = asyncio.Event(), asyncio.Event()
        sent = []
        available = True
        async def transport(req):
            sent.append(json.loads(req.content))
            if len(sent) == 1:
                entered.set()
                await release.wait()
            return httpx.Response(200, content=wav())
        client = voice_output.Client(voice_output.Settings(), transport=httpx.MockTransport(transport))
        first = asyncio.create_task(client.synthesize((('zh', ZH),)))
        await entered.wait()
        second = asyncio.create_task(client.synthesize((('ja', JA),), available=lambda: available))
        await asyncio.sleep(.01)
        assert len(sent) == 1
        if cancel_waiter: available = False
        release.set()
        a, b = await asyncio.gather(first, second)
        assert a.status == 'ok' and b.status == ('cancelled' if cancel_waiter else 'ok')
        assert len(sent) == (1 if cancel_waiter else 2) and not client.busy
    asyncio.run(run())


@pytest.mark.parametrize('language', [None, 'zh', 'ja'])
def test_tool_language_default_delivery_and_actual_group(monkeypatch, language):
    bridge, _ = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'VOICE_OUTPUT_SETTINGS', voice_output.Settings(True, all_groups=True))
    monkeypatch.setattr(bridge, 'SPEAK_QUEUE', speak_command.GroupQueues())
    monkeypatch.setattr(bridge, 'is_allowed_group', lambda e: e.get('message_type') == 'group')
    event = {**make_at_event(message_id=801), 'group_id': GROUP + 5}
    args = {'text': JA if language == 'ja' else ZH}
    if language: args['language'] = language
    if language == 'ja': args['translation'] = '你好。'
    scripts, sent = [], []
    async def synthesize(script, **kwargs):
        scripts.append(script)
        assert kwargs['available']()
        return voice_output.validate_wav(wav())
    async def send(group, message):
        assert group == GROUP + 5
        sent.append(message)
        return {'status': 'ok', 'data': {'message_id': 900 + len(sent)}}
    monkeypatch.setattr(bridge.VOICE_OUTPUT_CLIENT, 'synthesize', synthesize)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    async def run():
        assert json.loads(bridge.submit_speak_tool(event, args, epoch=0))['status'] == 'queued'
        await bridge.SPEAK_QUEUE.for_group(event['group_id']).task
        await bridge.SPEAK_QUEUE.close()
    asyncio.run(run())
    assert scripts == [((language or 'zh', args['text']),)]
    assert sent[0][0]['type'] == 'record' and len(sent) == (2 if language == 'ja' else 1)
    assert bridge.recent_messages_for_group(GROUP + 5)[0]['text'] == args['text']
    assert not bridge.recent_messages_for_group(GROUP)


@pytest.mark.parametrize('command', [False, True])
def test_controller_group_accepts_tool_and_chinese_command_without_translation(monkeypatch, command):
    from test_conversation_controller_runtime import configure as controller_configure
    bridge = controller_configure(monkeypatch)
    monkeypatch.setattr(bridge, 'VOICE_OUTPUT_SETTINGS', voice_output.Settings(True, all_groups=True))
    monkeypatch.setattr(bridge, 'SPEAK_QUEUE', speak_command.GroupQueues())
    monkeypatch.setattr(bridge, 'group_access_enabled', lambda _: True)
    monkeypatch.setattr(bridge, 'MIN_SECONDS_BETWEEN_REPLIES', 0)
    event = make_at_event(message_id=51, text='/speak 打个招呼' if command else '用声音打个招呼')
    if command:
        event['message'] = [{'type': 'text', 'data': {'text': '/speak 打个招呼'}}]
    responses = iter([turn(ZH, calls=[('choose_delivery', {'output_mode': 'voice', 'voice_script': [{'text': ZH}]})])]
        if command else [submit(), turn(calls=[('speak', {'text': ZH})]), turn('好呀。')])
    seen, sent = [], []
    async def complete(messages, tools, **kwargs):
        seen.append({s['function']['name'] for s in tools})
        if len(seen) == 1:
            control = next(s for s in tools if s['function']['name'] == 'choose_delivery')
            assert ('turn_plan' in control['function']['parameters']['properties']) is not command
        return next(responses)
    async def synthesize(script, **kwargs):
        assert script == (('zh', ZH),)
        return voice_output.validate_wav(wav())
    async def send(group, message):
        sent.append(message)
        return {'status': 'ok', 'data': {'message_id': 900 + len(sent)}}
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    monkeypatch.setattr(bridge.VOICE_OUTPUT_CLIENT, 'synthesize', synthesize)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    async def run():
        if command:
            assert (await bridge.enqueue_speak_command(event))['queued']
        else:
            prompt = bridge.build_prompt(event, '用声音打个招呼')
            assert prompt.view_refs
            result, _ = await bridge.generate_direct_agent_reply(prompt, GROUP, event, {}, '用声音打个招呼')
            assert result['ok'] and result['reply'] == '好呀。'
        task = bridge.SPEAK_QUEUE.for_group(GROUP).task
        if task: await task
        await bridge.SPEAK_QUEUE.close()
    asyncio.run(run())
    assert len(sent) == 1 and sent[0][0]['type'] == 'record'
    assert ('speak' in seen[0]) is not command

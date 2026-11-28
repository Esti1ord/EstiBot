import asyncio
import base64
import json
from types import SimpleNamespace

import httpx
import pytest

from qq_hermes_bridge import scheduled_speech
from test_draw_command import GROUP, configure
from test_scheduled_speech import runtime_setup


def test_operator_dispatch_waits_for_human_context(monkeypatch):
    bridge, sent, recent = runtime_setup(monkeypatch)
    recent.append({'annotation': '操作员配置的定时提醒', 'text': '起来活动'})
    job = scheduled_speech.Job('stretch', 101, ('09:30',), '活动一下')
    prompts = []
    def generate(prompt, *args, **kwargs):
        prompts.append(prompt.messages[-1].content)
        return {'ok': True, 'text': '起来走走吧'}
    monkeypatch.setattr(bridge, 'generate_direct_text_result', generate)
    async def run():
        assert await bridge.dispatch_scheduled_speech(job, '09:30', lambda: True) == 'skipped'
        assert not prompts and not sent
        recent.append({'name': '阿明', 'text': '刚写完作业'})
        assert await bridge.dispatch_scheduled_speech(job, '09:30', lambda: True) == 'sent'
        assert '刚写完作业' in prompts[0] and len(sent) == 1
    asyncio.run(run())


@pytest.mark.parametrize('host,token,supplied,status', [
    ('192.0.2.1', '', '', 401), ('192.0.2.1', '   ', '', 401), ('127.0.0.1', '', '', 200),
    ('testclient', '', '', 200), ('127.0.0.1', 'configured', '', 401), ('192.0.2.1', 'configured', 'configured', 200)])
def test_onebot_requires_token_outside_loopback(monkeypatch, host, token, supplied, status):
    bridge, _ = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'BRIDGE_INBOUND_TOKEN', token)

    async def run():
        transport = httpx.ASGITransport(app=bridge.app, client=(host, 1234))
        async with httpx.AsyncClient(transport=transport, base_url='http://bridge') as client:
            response = await client.post('/onebot', json={'message_type': 'private'}, headers={
                'x-bridge-token': supplied, 'x-forwarded-for': '127.0.0.1'})
            assert response.status_code == status
    asyncio.run(run())


def test_group_upload_is_remembered_as_file(monkeypatch):
    bridge, _ = configure(monkeypatch)
    uploaded = {'id': 'uploaded-id', 'name': 'table.csv'}
    event = dict(post_type='notice', notice_type='group_upload', group_id=GROUP, user_id=42, file=uploaded)
    result = asyncio.run(bridge.process_onebot_event(event))
    assert result == {'ok': True, 'ignored': 'group_upload_recorded'}
    stored = bridge.recent_messages_for_group(GROUP)[-1]['group_files'][0]
    assert (stored['name'], stored['file_id']) == ('table.csv', 'uploaded-id')


def test_user_alarm_survives_unrelated_recall(monkeypatch):
    bridge, sent, _ = runtime_setup(monkeypatch)
    monkeypatch.setattr(bridge, '_reply_trace_epochs', {})

    def generate(*args, **kwargs):
        bridge._reply_trace_epochs[101] = 1
        return {'ok': True, 'text': '时间到了。' * 100}

    monkeypatch.setattr(bridge, 'generate_direct_text_result', generate)
    reminder = scheduled_speech.UserReminder('rem-a', 101, '42', '阿明', 'daily', None, '09:30', 'Asia/Shanghai', '喝水', 0)
    assert asyncio.run(bridge.dispatch_user_reminder(reminder, '09:30', lambda: True)) == 'sent'
    mention, body = sent[0][1]
    assert mention == {'type': 'at', 'data': {'qq': '42'}}
    assert 1 < len(body['data']['text']) <= 181


def test_recall_purges_both_buffers_before_archive_work(monkeypatch):
    bridge, event = configure(monkeypatch)
    bridge.remember_message({**event, 'message_id': 71})
    assert bridge._recent_messages and bridge.recent_messages_for_group(GROUP)
    observed = []

    def revoke(group, message_id):
        observed.append((group, message_id, list(bridge.recent_messages_for_group(group)), list(bridge._recent_messages)))

    monkeypatch.setattr(bridge, 'CHAT_ARCHIVE_CONFIG', SimpleNamespace(enabled=True))
    monkeypatch.setattr(bridge, 'CHAT_ARCHIVE_SERVICE', SimpleNamespace(revoke_shared=revoke))
    asyncio.run(bridge.process_onebot_event({'post_type': 'notice', 'notice_type': 'group_recall',
                                              'group_id': GROUP, 'message_id': 71}))
    assert observed == [(GROUP, '71', [], [])]


def test_malformed_event_labels_and_reminder_credentials():
    from qq_hermes_bridge import handlers, text_utils
    record = handlers.event_log_record({'post_type': ['unexpected'], 'message_type': 'untrusted label'})
    assert record['post_type'] == record['message_type'] == 'unknown'
    assert text_utils.contains_authentication_secret('use tvly-0123456789_-')
    assert text_utils.contains_authentication_secret('use custom-value', extra_secrets=('custom-value',))
    assert not text_utils.contains_authentication_secret('short', extra_secrets=('short', ''))


@pytest.mark.parametrize('cold', [True, False])
def test_user_alarm_falls_back_and_mentions_creator(monkeypatch, cold):
    bridge, sent, recent = runtime_setup(monkeypatch)
    if cold:
        recent.append({'annotation': '操作员配置的定时提醒'})
    def generate(prompt, group, **options):
        assert options == {'purpose': 'user_reminder', 'use_context': False}
        raise TimeoutError
    monkeypatch.setattr(bridge, 'generate_direct_text_result', generate)
    reminder = scheduled_speech.UserReminder('rem-a', 101, '42', '阿明', 'daily', None, '09:30', 'Asia/Shanghai', '喝水', 0)
    assert asyncio.run(bridge.dispatch_user_reminder(reminder, '09:30', lambda: True)) == 'sent'
    assert sent == [(101, [{'type': 'at', 'data': {'qq': '42'}}, {'type': 'text', 'data': {'text': ' 提醒时间到啦：喝水'}}])]
    assert recent[-1]['annotation'] == '群友设置的定时提醒' and recent[-1]['text'].startswith('@阿明 ')


@pytest.mark.parametrize('group,identity', [(GROUP, '洛琪希'), (GROUP + 1, 'Esti')])
def test_report_uses_group_persona(monkeypatch, group, identity):
    bridge, _ = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'persona_bundle_for_prompt', lambda gid: 'Roxy' if gid == GROUP else 'Esti')
    monkeypatch.setattr(bridge, 'FUN_DAILY_MODEL_ENABLED', True)
    monkeypatch.setattr(bridge, 'fun_request_available', lambda job: True)
    monkeypatch.setattr(bridge, 'auxiliary_text_http_config_for_group', lambda gid: {'model': 'test'})
    def generate(prompt, **options):
        assert identity in prompt and options['group_id'] == group
        return {'ok': False}
    monkeypatch.setattr(bridge, 'run_text_http_result', generate)
    report = bridge.generate_daily_report(SimpleNamespace(group_id=group), {'samples': [], 'count': 7})
    assert ('7 条' in report['comment']) == (identity == 'Esti')


def test_answer_agent_card_file_and_reminders(monkeypatch, tmp_path):
    bridge, event = configure(monkeypatch)
    scheduler = scheduled_speech.Scheduler(tmp_path/'jobs.json', tmp_path/'ledger.db', dispatch=None, record=lambda _: None)
    monkeypatch.setattr(bridge, '_scheduled_speech', scheduler)
    monkeypatch.setattr(bridge, 'SCHEDULED_SPEECH_ENABLED', True)
    def card(url):
        return {'type': 'json', 'data': {'data': json.dumps({'meta': {'detail_1': {'qqdocurl': url}}})}}
    event['message'] = [card('https://example.com/current'), {'type': 'reply', 'data': {'id': '411'}},
                        {'type': 'file', 'data': {'name': 'notes.txt', 'file_id': 'notes-id', 'busid': 7}}]
    bridge.remember_message({**event, 'message_id': 411, 'message': [card('https://example.com/quoted')]})
    bridge.remember_message(event)
    async def resolve(group, file_id, busid, timeout):
        assert (group, file_id, busid) == (GROUP, 'notes-id', 7)
        return {'data': {'base64': base64.b64encode(b'test file contents').decode()}}
    monkeypatch.setattr(bridge, 'resolve_group_file_url', resolve)
    intent = {}
    async def agent(messages, *, tools, execute, **kwargs):
        names = {tool['function']['name'] for tool in tools}
        assert {'read_group_file', 'set_reminder', 'list_reminders', 'cancel_reminder'} <= names
        support = next(msg['content'] for msg in messages if '本轮可读群文件目录' in msg['content'])
        assert all(value in support for value in ('notes.txt', 'https://example.com/current', 'https://example.com/quoted'))
        async def call(name, **args):
            return json.loads(await execute(name, args, 5))
        assert (await call('read_group_file', file=1))['text'] == 'test file contents'
        created = await call('set_reminder', message='读书', daily_time='09:30')
        assert created['status'] == 'created'
        assert (await call('list_reminders'))['reminders'] == [created['reminder']]
        assert (await call('cancel_reminder', reminder_id=created['reminder']['id']))['status'] == 'cancelled'
        intent['_trigger_recalled'] = True
        assert (await call('read_group_file', file=1))['status'] == 'unavailable'
        assert (await call('list_reminders'))['status'] == 'unavailable'
        return bridge.answer_agent.Answer(text='完成')
    monkeypatch.setattr(bridge.answer_agent, 'run', agent)
    result, _ = asyncio.run(bridge.generate_direct_agent_reply('测试', GROUP, event, intent, '读取附件'))
    assert result['ok']

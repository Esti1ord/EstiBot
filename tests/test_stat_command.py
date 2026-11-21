"""Public stat uses only retained successful capability calls, never probes."""
import asyncio
import json
import threading

import pytest

from qq_hermes_bridge import stat_command, blocking_work
from test_persona_and_commands import load_bridge_module, make_event


@pytest.mark.parametrize('text', ['/stat', 'stat', ' /STAT\n', ' STAT '])
def test_exact_trigger(text):
    assert stat_command.is_stat_command(text)


@pytest.mark.parametrize('text', ['status', '/stats', '/stat extra', '看看/stat', '他说 stat', 'stat。', '@Esti stat', 'https://example.org/stat'])
def test_no_embedded_trigger(text):
    assert not stat_command.is_stat_command(text)



def test_only_three_successful_models_are_displayed():
    text = stat_command.render({'models': {'text': 'chat-backup', 'vision': 'vision-model',
        'image': 'image-model'}, 'routes': [{'model': 'unrelated-backup'}]})
    assert text == '当前状态\n\n文本模型：chat-backup\n识图模型：vision-model\n生图模型：image-model'


def test_no_record_and_unreadable_are_distinct():
    assert stat_command.render({'models': {}}).count('暂无成功记录') == 3
    assert stat_command.render({'ledger_unavailable': True}).count('记录暂不可读') == 3


@pytest.mark.parametrize('secret', ['https://private.example/v1', 'sk-inventedsecret123', '/private/credentials'])
def test_sensitive_labels_and_extra_fields_cannot_escape(secret):
    text = stat_command.render({'models': {'text': secret}, 'raw_error': 'private body'})
    assert secret not in text and 'private body' not in text
    text = stat_command.render({'models': {'text': '[CQ:at,qq=123]\nsecond line'}})
    assert '[CQ:' not in text and '\nsecond line' not in text


def configure(monkeypatch):
    bridge = load_bridge_module()
    monkeypatch.setattr(bridge, 'BRIDGE_INBOUND_TOKEN', '')
    monkeypatch.setattr(bridge, 'MIN_SECONDS_BETWEEN_REPLIES', 0)
    bridge._reply_queue_by_group.clear()
    bridge._reply_workers_by_group.clear()
    bridge._recent_messages_by_group.clear()
    bridge._context_summaries_by_group.clear()
    monkeypatch.setattr(bridge, '_stat_read_work', blocking_work.BoundedWork(capacity=1))
    monkeypatch.setattr(bridge, 'admin_api_routes', lambda group: [
        {'role': 'primary', 'model': 'configured-model', 'route_hash': 'route'}])
    monkeypatch.setattr(bridge.model_usage, 'last_successful_models', lambda routes:
        {'models': {'text': 'successful-backup', 'vision': 'vision-model', 'image': 'image-model'}})
    def forbidden(*a, **kw):
        pytest.fail('stat must not invoke a model or learning path')
    for name in ['generate_text', 'generate_text_raw', 'generate_direct_text_raw',
                 'schedule_background_fact_learning', 'schedule_episodic_memory_learning']:
        monkeypatch.setattr(bridge, name, forbidden)
    monkeypatch.setattr(bridge, 'remember_message_and_schedule_context_ocr', lambda event: None)
    monkeypatch.setattr(bridge.native_chat, 'complete', forbidden)
    return bridge


@pytest.mark.parametrize('group', [101, 202, 303])
@pytest.mark.parametrize('entry', ['command', 'tool'])
def test_both_entries_all_groups_use_same_card_without_model_calls(monkeypatch, group, entry):
    bridge = configure(monkeypatch)
    sent = []
    async def send(gid, text):
        if isinstance(text, list):
            text = ''.join(s['data']['text'] for s in text if s['type'] == 'text')
        sent.append((gid, text))
        return {'status': 'ok', 'data': {'message_id': 71}}
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    class Request:
        async def json(self):
            return {**make_event(text='/stat', group_id=group), 'message_id': f'stat-{group}-{entry}'}
    from test_action_tools import execute_tool_for_event
    async def run():
        if entry == 'tool':
            return await execute_tool_for_event(bridge, await Request().json(), 'stat')
        return await bridge.onebot_event(Request())
    asyncio.run(run())
    assert len(sent) == 1 and sent[0][0] == group
    assert '文本模型：successful-backup' in sent[0][1]
    assert 'configured-model' not in sent[0][1]
    assert '本群功能' not in sent[0][1] and '转备用' not in sent[0][1]


def test_private_message_does_not_read_or_send_status(monkeypatch):
    bridge = configure(monkeypatch)
    def forbidden(*a, **kw):
        pytest.fail('private stat must not read or send')
    monkeypatch.setattr(bridge, 'admin_api_routes', forbidden)
    monkeypatch.setattr(bridge, 'send_group_msg', forbidden)
    class Request:
        async def json(self):
            return {**make_event(text='/stat', group_id=101), 'message_type': 'private'}
    assert asyncio.run(bridge.onebot_event(Request()))['ignored'] == 'not_group_message'


@pytest.mark.parametrize('error', [blocking_work.Busy, blocking_work.TimedOut, OSError])
def test_unavailable_ledger_does_not_substitute_configured_model(monkeypatch, error):
    bridge = configure(monkeypatch)
    class BrokenWork:
        async def run(self, *args, **kwargs):
            raise error('private diagnostic')
    monkeypatch.setattr(bridge, '_stat_read_work', BrokenWork())
    text = asyncio.run(bridge.build_stat_command_reply(101, {}))
    assert text.count('记录暂不可读') == 3
    assert 'configured-model' not in text and 'private diagnostic' not in text


def test_read_runs_off_loop(monkeypatch):
    bridge = configure(monkeypatch)
    main = threading.get_ident()
    def read(routes):
        assert threading.get_ident() != main
        return {'models': {}}
    monkeypatch.setattr(bridge.model_usage, 'last_successful_models', read)
    assert '暂无成功记录' in asyncio.run(bridge.build_stat_command_reply(101, {}))

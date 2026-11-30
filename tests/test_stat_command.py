"""Public stat uses only retained successful capability calls, never probes."""
import asyncio
import gzip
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
        'image': 'image-model'}, 'durations_ms': {'text': 1234, 'vision': 2300, 'image': 34567},
        'routes': [{'model': 'unrelated-backup'}]}, fallback_usage={'requests': 100, 'fallback_requests': 64},
        search_enabled=True, image_enabled=True, voice_enabled=False, draw_enabled=True)
    assert text == ('当前状态\n\n文本模型：chat-backup｜耗时 1.2 秒\n识图模型：vision-model｜耗时 2.3 秒'
                    '\n生图模型：image-model｜耗时 34.6 秒\n\n近100次聊天请求主模型失败转备用：64%'
                    '\n\n本群功能：联网开 / 识图开 / 语音关 / 生图开'
                    '\n主动发言：关｜阈值 70/100')


def test_no_record_and_unreadable_are_distinct():
    assert stat_command.render({'models': {}}).count('暂无成功记录') == 3
    assert stat_command.render({'ledger_unavailable': True}).count('记录暂不可读') == 3


@pytest.mark.parametrize('secret', ['https://private.example/v1', 'sk-inventedsecret123', '/private/credentials'])
def test_sensitive_labels_and_extra_fields_cannot_escape(secret):
    text = stat_command.render({'models': {'text': secret}, 'raw_error': 'private body'})
    assert secret not in text and 'private body' not in text
    text = stat_command.render({'models': {'text': '[CQ:at,qq=123]\nsecond line'}})
    assert '[CQ:' not in text and '\nsecond line' not in text


@pytest.fixture(autouse=True)
def isolated_stat_logs(monkeypatch, tmp_path):
    monkeypatch.setattr(load_bridge_module(), 'RUNTIME_STATS_FILE', tmp_path / 'runtime_stats.jsonl')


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
    for name in ['generate_text', 'generate_text_raw', 'generate_direct_text_raw']:
        monkeypatch.setattr(bridge, name, forbidden)
    monkeypatch.setattr(bridge, 'remember_message_and_schedule_context_ocr', lambda event: None)
    monkeypatch.setattr(bridge.native_chat, 'complete', forbidden)
    monkeypatch.setattr(bridge, 'voice_output_active', lambda event: event.get('group_id') == 202)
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
    assert '本群功能' in sent[0][1] and '转备用' in sent[0][1]
    assert ('语音开' if group == 202 else '语音关') in sent[0][1]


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

    def forbidden(path):
        pytest.fail('a failed ledger read must skip the fallback scan')

    monkeypatch.setattr(bridge, '_stat_read_work', BrokenWork())
    monkeypatch.setattr(bridge.stat_command, 'recent_chat_fallbacks', forbidden)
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


def assert_ledger_only_card(text):
    assert '文本模型：successful-backup' in text
    assert '识图模型：vision-model' in text and '生图模型：image-model' in text
    assert '近100次聊天请求主模型失败转备用：暂无数据' in text
    assert '记录暂不可读' not in text


def test_failed_fallback_scan_keeps_ledger(monkeypatch):
    bridge = configure(monkeypatch)

    def scan(path):
        raise OSError('private diagnostic')

    monkeypatch.setattr(bridge.stat_command, 'recent_chat_fallbacks', scan)
    text = asyncio.run(bridge.build_stat_command_reply(101, {}))
    assert_ledger_only_card(text)
    assert 'private diagnostic' not in text


def test_timed_out_fallback_scan_keeps_ledger_and_does_not_block_next_read(monkeypatch):
    bridge = configure(monkeypatch)
    started, release = threading.Event(), threading.Event()
    monkeypatch.setattr(bridge.media_commands_runtime, '_stat_fallback_work', blocking_work.BoundedWork(capacity=1))

    def scan(path):
        started.set()
        release.wait()

    monkeypatch.setattr(bridge.stat_command, 'recent_chat_fallbacks', scan)
    try:
        assert_ledger_only_card(asyncio.run(bridge.build_stat_command_reply(101, {})))
        assert started.is_set()
        assert_ledger_only_card(asyncio.run(bridge.build_stat_command_reply(101, {})))
    finally:
        release.set()


@pytest.mark.parametrize(('command', 'change'), [('stat', 'read'), ('stat', 'recall'),
                                               ('jrrp', 'recall'), ('jrrp', 'blocked')])
def test_immediate_command_rechecks_source_at_send(monkeypatch, command, change):
    bridge = configure(monkeypatch)
    event = make_event(text=command, group_id=101)
    epochs = {101: 10}
    permitted = [True]
    sent = []
    monkeypatch.setattr(bridge, '_reply_trace_epochs', epochs)
    monkeypatch.setattr(bridge, 'sender_access_permitted', lambda event: permitted[0])

    async def build(group, event):
        if change == 'read':
            epochs[group] += 1
        return 'status card'

    real_send = bridge.send_group_msg_rate_limited

    async def rate_limited(*args, **kwargs):
        entered.set()
        return await real_send(*args, **kwargs)

    async def send(group, message):
        sent.append(message)
        return {'status': 'ok'}

    monkeypatch.setattr(bridge, 'build_stat_command_reply', build)
    monkeypatch.setattr(bridge, 'send_group_msg_rate_limited', rate_limited)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    entered = asyncio.Event()

    async def run():
        async with bridge.send_lock_for_group(101):
            pending = asyncio.create_task(bridge.execute_command_action(101, event,
                {'command': command, 'trigger': command, 'log_type': command, 'reply': 'daily luck'}))
            await asyncio.wait_for(entered.wait(), timeout=1)
            if change == 'recall':
                epochs[101] += 1
            if change == 'blocked':
                permitted[0] = False
        result = await pending
        assert result['ignored'] == ('blocked_user' if change == 'blocked' else 'command_source_changed')
        assert not result['replied']

    asyncio.run(run())
    assert not sent


def call_record(index, phase='primary', ok=True, purpose='direct_reply_agent', second=None):
    second = index if second is None else second
    return json.dumps({'ts': f'2026-01-01 00:{second // 60:02d}:{second % 60:02d}',
        'event': {'stat': 'model_call', 'purpose': purpose, 'interaction_id': f'{index:020x}',
                  'phase': phase, 'ok': ok}}) + '\n'


def test_recent_hundred_deduplicates_calls_across_rotation(tmp_path):
    path = tmp_path / 'runtime_stats.jsonl'
    rows = [call_record(i, ok=False) + (call_record(i, 'fallback') * 3 if i % 2 == 0 else '') for i in range(105)]
    with gzip.open(str(path) + '.2026-01-01.gz', 'wt') as stream:
        stream.write(''.join(rows[:60]))
    path.write_text(''.join(rows[60:]) + call_record(106, 'fallback', purpose='draw_prompt')
                    + call_record(107, 'fallback', purpose='subagent') + '{unfinished')
    assert stat_command.recent_chat_fallbacks(path) == {'requests': 100, 'fallback_requests': 50}


@pytest.mark.parametrize(('newer', 'older'), [('.1.gz', '.2.gz'), ('.2025-12-31.gz', '.2025-12-30.gz')])
@pytest.mark.parametrize('active_count', [40, 105])
def test_recent_hundred_stops_opening_archives_once_sample_is_full(tmp_path, monkeypatch, newer, older, active_count):
    path = tmp_path / 'runtime_stats.jsonl'
    path.write_text(''.join(call_record(index, second=1) for index in range(80, 80 + active_count)))
    with gzip.open(str(path) + newer, 'wt') as stream:
        stream.write(''.join(call_record(index, ok=False, second=0) +
                             (call_record(index, 'fallback', second=0) if index >= 20 else '') for index in range(80)))
    (tmp_path / (path.name + older)).touch()
    opened = []
    real_open = gzip.open

    def tracked_open(file, *args, **kwargs):
        opened.append(file.name)
        return real_open(file, *args, **kwargs)

    monkeypatch.setattr(stat_command.gzip, 'open', tracked_open)
    expected_fallbacks = 100 - active_count if active_count < 100 else 0
    assert stat_command.recent_chat_fallbacks(path) == {'requests': 100, 'fallback_requests': expected_fallbacks}
    assert opened == ([path.name + newer] if active_count < 100 else [])


def test_only_failed_primary_followed_by_actual_fallback_counts(tmp_path):
    path = tmp_path / 'runtime_stats.jsonl'
    path.write_text(call_record(1, 'fallback') +  # Cooldown, no primary attempt.
                    call_record(2, ok=False) +  # Failed, no backup call.
                    call_record(3) + call_record(3, 'fallback') +  # No recorded primary failure.
                    call_record(4, 'fallback', second=4) + call_record(4, ok=False, second=5) +
                    call_record(5, ok=False, second=6) + call_record(5, 'fallback', ok=False, second=7))
    assert stat_command.recent_chat_fallbacks(path) == {'requests': 5, 'fallback_requests': 1}


@pytest.mark.parametrize('usage,expected', [
    ({'requests': 3, 'fallback_requests': 1}, '近3次聊天请求主模型失败转备用：33%'),
    ({'requests': 2, 'fallback_requests': 0}, '近2次聊天请求主模型失败转备用：0%'),
    (None, '近100次聊天请求主模型失败转备用：暂无数据'),
])
def test_ratio_uses_actual_sample_size(usage, expected):
    assert expected in stat_command.render({}, fallback_usage=usage)


def test_missing_logs_and_missing_latency_are_not_zero(tmp_path):
    assert stat_command.recent_chat_fallbacks(tmp_path / 'missing.jsonl') is None
    assert '耗时' not in stat_command.render({'models': {'text': 'chat'}})

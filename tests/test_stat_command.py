"""Public /stat formatting and actual group routing without network/model calls."""
import asyncio
import gzip
import json
import time

import pytest

from qq_hermes_bridge import stat_command, blocking_work
from test_persona_and_commands import load_bridge_module, make_event


@pytest.fixture(autouse=True)
def isolated_stat_logs(monkeypatch, tmp_path):
    monkeypatch.setattr(load_bridge_module(), 'RUNTIME_STATS_FILE', tmp_path / 'runtime_stats.jsonl')


def call_record(index, phase='primary', purpose='direct_reply_agent'):
    return json.dumps({'ts': f'2026-01-01 00:{index // 60:02d}:{index % 60:02d}',
        'event': {'stat': 'model_call', 'purpose': purpose, 'interaction_id': f'{index:020x}',
                  'phase': phase, 'ok': False}}) + '\n'


def test_recent_hundred_requests_deduplicate_rounds_and_read_rotation(tmp_path):
    path = tmp_path / 'runtime_stats.jsonl'
    rows = [call_record(i) + (call_record(i, 'fallback') * 3 if i % 2 == 0 else '') for i in range(105)]
    with gzip.open(str(path) + '.2026-01-01.gz', 'wt') as stream:
        stream.write(''.join(rows[:60]))
    path.write_text(''.join(rows[60:]) + call_record(106, 'fallback', 'draw_prompt')
                    + call_record(107, 'fallback', 'subagent') + '{unfinished')
    assert stat_command.recent_chat_fallbacks(path) == {'requests': 100, 'fallback_requests': 50}


def test_fallback_only_attempt_counts_once_and_missing_identity_is_excluded(tmp_path):
    path = tmp_path / 'runtime_stats.jsonl'
    missing = json.loads(call_record(4)); missing['event'].pop('interaction_id')
    path.write_text(call_record(1, 'fallback') * 2 + call_record(2) + call_record(3)
                    + json.dumps(missing) + '\n')
    assert stat_command.recent_chat_fallbacks(path) == {'requests': 3, 'fallback_requests': 1}


@pytest.mark.parametrize('usage,expected', [
    ({'requests': 100, 'fallback_requests': 93}, '近100次聊天请求转备用：93%'),
    ({'requests': 3, 'fallback_requests': 1}, '近3次聊天请求转备用：33%'),
    ({'requests': 2, 'fallback_requests': 0}, '近2次聊天请求转备用：0%'),
    ({'requests': 0, 'fallback_requests': 0}, '近100次聊天请求转备用：暂无数据'),
    (None, '近100次聊天请求转备用：暂无数据'),
])
def test_fallback_percentage_and_actual_sample_size(usage, expected):
    text = stat_command.render({'routes': []}, search_enabled=True, image_enabled=True,
                               voice_enabled=True, fallback_usage=usage)
    assert expected in text


def test_fallback_stats_missing_file_is_unknown(tmp_path):
    assert stat_command.recent_chat_fallbacks(tmp_path / 'missing.jsonl') is None


@pytest.mark.parametrize('text', ['/stat', 'stat', ' /STAT\n', ' STAT '])
def test_exact_trigger(text):
    assert stat_command.is_stat_command(text)


@pytest.mark.parametrize('text', ['status', '/stats', '/stat extra', '看看/stat', '他说 stat', 'stat。', '@Esti stat', 'https://example.org/stat'])
def test_no_embedded_trigger(text):
    assert not stat_command.is_stat_command(text)


def render(rows):
    return stat_command.render({'routes': rows}, search_enabled=True, image_enabled=True, voice_enabled=False)


def test_safe_useful_status_fields_and_unknown_not_claimed_available():
    text = render([
        {'role': 'primary', 'model': 'model-a', 'status': 'available', 'last_duration_ms': 4200},
        {'role': 'fallback', 'model': 'model-b', 'status': 'unavailable', 'last_http_status': 503},
        {'role': 'vision', 'model': 'model-c', 'status': 'stale', 'last_duration_ms': 1200},
        {'role': 'vision_review', 'model': 'model-d', 'status': 'unknown'},
        {'role': 'vision_fallback', 'model': 'model-e', 'status': 'available'},
    ])
    assert text.startswith('当前状态\n\n')
    assert '识图备用：model-e｜上次成功' in text
    assert '主模型：model-a｜上次成功 · 耗时 4.2 秒' in text
    assert '备用模型：model-b｜上次失败（HTTP 503：服务暂不可用）' in text
    assert 'model-c｜上次结果未确认' in text and 'model-d｜暂无调用记录' in text
    assert '本群功能：联网开 / 识图开 / 语音关' in text
    assert all(label not in text for label in ['切换：', '本次运行：', '本群排队：', '状态依据', '非实时探测'])


@pytest.mark.parametrize('enabled,outcome,expected', [
    (True, 'ok', '上次成功'), (True, 'http_error', 'HTTP 503：服务暂不可用'),
    (True, None, '暂无调用记录'), (False, 'ok', '未启用'),
])
def test_draw_status_uses_actual_image_route_and_observations(monkeypatch, enabled, outcome, expected):
    from qq_hermes_bridge import image_generation, model_usage
    bridge = load_bridge_module()
    monkeypatch.setenv('INVENTED_DRAW_KEY', 'invented-test-value')
    route = image_generation.Route('https://image.test/v1', 'INVENTED_DRAW_KEY', 'invented-image-model')
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'image', route)
    monkeypatch.setattr(bridge, 'DRAW_ENABLED', enabled)
    key = model_usage.route_hash(route.base_url, route.model)
    row = next(r for r in bridge.admin_api_routes(101) if r['role'] == 'image_generation')
    assert row['route_hash'] == key and row['ready'] == enabled
    def observations(ids, *, latest_only=False):
        assert latest_only is True
        assert key in ids
        return {'generated_at': time.time(), 'enabled': True, 'ledger_unavailable': False,
                'window_seconds': 900, 'fresh_seconds': 300,
                'routes': {key: {'last_at': time.time(), 'last_outcome': outcome,
                    'last_response_state': 'valid' if outcome == 'ok' else None,
                    'last_http_status': 503 if outcome == 'http_error' else None}} if outcome else {}}
    monkeypatch.setattr(bridge.model_usage, 'route_observations', observations)
    monkeypatch.setattr(bridge, '_stat_read_work', blocking_work.BoundedWork(capacity=1))
    result = asyncio.run(bridge.build_stat_command_reply(101, {'group_id': 101}))
    assert '生图模型：invented-image-model' in result and expected in result
    assert ('生图开' if enabled else '生图关') in result
    assert 'https://image.test' not in result and 'invented-test-value' not in result


@pytest.mark.parametrize('secret', ['https://private.example/v1', 'sk-inventedsecret123', '/private/credentials'])
def test_sensitive_model_labels_and_unlisted_fields_cannot_escape(secret):
    text = render([{'role': 'primary', 'model': secret, 'status': 'unknown',
                    'source': 'private source', 'api_key': 'private key', 'raw_error': 'private body'}])
    assert secret not in text
    assert all(x not in text for x in ['private source', 'private key', 'private body'])
    cq = render([{'role': 'primary', 'model': '[CQ:at,qq=123]\nsecond line', 'status': 'unknown'}])
    assert '[CQ:' not in cq and '\nsecond line' not in cq


def configure(monkeypatch):
    bridge = load_bridge_module()
    bridge.BRIDGE_INBOUND_TOKEN = ''
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0
    bridge._reply_queue_by_group.clear()
    bridge._reply_workers_by_group.clear()
    bridge._recent_messages_by_group.clear()
    bridge._context_summaries_by_group.clear()
    monkeypatch.setattr(bridge, 'voice_output_active', lambda event: event.get('group_id') == 202)
    monkeypatch.setattr(bridge, 'admin_api_routes', lambda group: [
        {'role': 'primary', 'model': 'model-' + str(group), 'enabled': True, 'ready': True, 'route_hash': 'route'},
        {'role': 'fallback', 'model': 'backup', 'enabled': False, 'ready': True, 'route_hash': 'backup'},
    ])
    def observations(ids, *, latest_only=False):
        assert latest_only is True
        assert ids == ['route', 'backup']
        return {'generated_at': time.time(), 'enabled': True, 'ledger_unavailable': False,
                'window_seconds': 900, 'fresh_seconds': 300,
                'routes': {'route': {'last_at': time.time(), 'last_outcome': 'ok', 'last_response_state': 'valid', 'last_duration_ms': 1234}}}
    monkeypatch.setattr(bridge.model_usage, 'route_observations', observations)
    def forbidden(*a, **kw):
        pytest.fail('stat must not call a model, TTS or learning path')
    for name in ['generate_text', 'generate_text_raw', 'generate_direct_text_raw', 'schedule_background_fact_learning', 'schedule_episodic_memory_learning', 'remember_message_and_schedule_context_ocr']:
        monkeypatch.setattr(bridge, name, forbidden)
    monkeypatch.setattr(bridge.native_chat, 'complete', forbidden)
    return bridge


@pytest.mark.parametrize('group', [101, 202, 303])
def test_status_tool_all_groups_no_extra_model_and_no_cross_group_data(monkeypatch, group):
    bridge = configure(monkeypatch)
    bridge.recent_messages_for_group(999).append({'role': '用户', 'text': 'other group private fact'})
    sent = []
    async def send(gid, text):
        sent.append((gid, ''.join(s['data']['text'] for s in text if s['type'] == 'text')));return {'status': 'ok', 'data': {'message_id': 71}}
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    class Request:
        async def json(self):
            return {**make_event(text='/stat', group_id=group), 'message_id': f'invented-stat-{group}'}
    from test_action_tools import execute_tool_for_event
    async def run():
        return await execute_tool_for_event(bridge, await Request().json(), 'stat')
    result = asyncio.run(run())
    assert result['status'] == 'sent'
    assert len(sent) == 1 and sent[0][0] == group
    assert f'主模型：model-{group}' in sent[0][1]
    assert ('语音开' if group == 202 else '语音关') in sent[0][1]
    assert 'other group private fact' not in sent[0][1]
    assert sum('当前状态' in m.get('text', '') for m in bridge.recent_messages_for_group(group)) == 1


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
def test_unavailable_ledger_preserves_configuration_without_false_health(monkeypatch, error):
    bridge = configure(monkeypatch)
    class BrokenWork:
        async def run(self, *args, **kwargs):
            raise error('private diagnostic')
    monkeypatch.setattr(bridge, '_stat_read_work', BrokenWork())
    text = asyncio.run(bridge.build_stat_command_reply(101, make_event(text='/stat', group_id=101)))
    assert '主模型：model-101｜记录暂不可读' in text and 'private diagnostic' not in text
    assert '上次成功' not in text


def test_read_runs_off_loop(monkeypatch):
    import threading
    bridge = configure(monkeypatch)
    main = threading.get_ident()
    def read(ids, *, latest_only=False):
        assert latest_only is True
        assert threading.get_ident() != main
        return {'generated_at': time.time(), 'enabled': False, 'ledger_unavailable': False,
                'window_seconds': 900, 'fresh_seconds': 300, 'routes': {}}
    monkeypatch.setattr(bridge.model_usage, 'route_observations', read)
    assert '暂无调用记录' in asyncio.run(bridge.build_stat_command_reply(101, make_event(group_id=101)))


@pytest.mark.parametrize('fields, expected', [
    ({'last_http_status': 401}, 'HTTP 401：身份验证失败'),
    ({'last_http_status': 402}, 'HTTP 402：付费或额度要求未满足'),
    ({'last_http_status': 429}, 'HTTP 429：请求受限'),
    ({'last_http_status': 502}, 'HTTP 502：网关错误'),
    ({'last_http_status': 504}, 'HTTP 504：网关超时'),
    ({'last_http_status': 499}, 'HTTP 499：请求失败'),
    ({'last_reason': 'timeout'}, '请求超时'),
    ({'last_reason': 'transport_error'}, '连接失败'),
    ({'last_http_status': 200, 'last_reason': 'invalid_json'}, '返回内容不是有效 JSON'),
    ({'last_http_status': 200, 'last_reason': 'empty_response'}, '模型返回空内容'),
    ({'last_http_status': 200, 'last_reason': 'invalid_response'}, '模型响应格式异常'),
    ({'last_reason': 'private provider diagnostic'}, '调用失败'),
])
def test_failed_models_explain_only_known_error_metadata(fields, expected):
    text = render([{'role': 'primary', 'model': 'model-a', 'status': 'unavailable',
                    'raw_error': 'private provider diagnostic', **fields}])
    assert f'上次失败（{expected}）' in text
    assert 'private provider diagnostic' not in text

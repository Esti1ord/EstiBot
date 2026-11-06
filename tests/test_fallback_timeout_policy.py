"""Bounded direct-primary waiting and cancellation before failover."""
import asyncio
from dataclasses import replace
import json
import time

import httpx
import pytest

from qq_hermes_bridge import model_routing, native_chat
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event
from test_fallback_503_policy import setup


def configured(monkeypatch):
    bridge = setup(monkeypatch)
    monkeypatch.setattr(bridge, 'DIRECT_PRIMARY_TIMEOUT_SECONDS', 6)
    monkeypatch.setattr(bridge, 'DIRECT_MODEL_TIMEOUT_SECONDS', 60)
    return bridge


@pytest.mark.parametrize('condition', ['ready', 'disabled', 'missing_key', 'duplicate', 'missing_config'])
def test_cap_only_applies_with_usable_distinct_backup(monkeypatch, condition):
    bridge = configured(monkeypatch)
    primary = bridge.direct_text_http_config_for_group(975688631)
    if condition == 'disabled':
        monkeypatch.setattr(bridge, 'MODEL_FALLBACK_ENABLED', False)
    elif condition == 'missing_key':
        monkeypatch.delenv('SYNTHETIC_KEY')
    elif condition == 'duplicate':
        monkeypatch.setattr(bridge, 'FALLBACK_MODEL', 'first')
        monkeypatch.setattr(bridge, 'FALLBACK_MODEL_BASE_URL', primary['base_url'])
    elif condition == 'missing_config':
        monkeypatch.setattr(bridge, 'FALLBACK_MODEL_BASE_URL', '')
    assert bridge.direct_primary_timeout_seconds(primary, 975688631) == (6 if condition == 'ready' else 60)


@pytest.mark.parametrize('reason,status,expected', [
    ('timeout', None, True), ('http_status', 503, True),
    ('http_status', 408, True),
    ('http_status', 500, False), ('http_status', 429, False),
    ('invalid_response', None, False), ('empty_answer', None, False),
])
def test_direct_timeout_is_additional_trigger_only(monkeypatch, reason, status, expected):
    bridge = configured(monkeypatch)
    result = {'ok': False, 'text': '', 'reason': reason, 'status_code': status}
    assert bridge._model_result_needs_fallback(result, direct=True) is expected
    assert bridge._model_result_needs_fallback(result) is (status == 503)


def test_ordinary_direct_has_separate_primary_and_fallback_deadlines(monkeypatch):
    bridge = configured(monkeypatch)
    calls = []
    def generate(prompt, **kwargs):
        calls.append((kwargs['phase'], kwargs['timeout_s']))
        return {'ok': False, 'text': '', 'reason': 'timeout'} if kwargs['phase'] == 'primary' else {'ok': True, 'text': '好呀。'}
    monkeypatch.setattr(bridge, 'run_text_http_result', generate)
    assert bridge._generate_direct_text_result('invented', 975688631)['ok']
    assert calls == [('primary', 6), ('fallback', 60)]


def test_native_http_408_switches_to_backup(monkeypatch):
    bridge = configured(monkeypatch)
    models = []
    async def complete(*args, **kwargs):
        model = kwargs['config'].model
        models.append(model)
        return (native_chat.Turn(False, reason='http_status', diagnostics={'http_status': 408})
                if model == 'first' else turn('好呀。'))
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    result, _ = asyncio.run(bridge.generate_direct_agent_reply(
        'test', 975688631, make_at_event(text='test'), {}, 'test'))
    assert result['ok'] and models == ['first', 'second']


def test_native_cancels_primary_then_pins_backup_without_resetting_next_request(monkeypatch):
    bridge = configured(monkeypatch)
    # Scale the same real deadline transport to keep the cancellation test fast.
    monkeypatch.setattr(bridge, 'DIRECT_PRIMARY_TIMEOUT_SECONDS', .05)
    monkeypatch.setattr(bridge, 'WEB_SEARCH_CONFIG', replace(bridge.WEB_SEARCH_CONFIG, enabled=True))
    original = native_chat.complete
    events, configs, sessions = [], [], []
    primary_count = 0
    async def handler(request):
        nonlocal primary_count
        body = json.loads(request.content)
        sessions.append(body['messages'])
        if body['model'] == 'first':
            primary_count += 1
            events.append('primary')
            if primary_count == 1:
                try:
                    await asyncio.sleep(10)
                finally:
                    events.append('cancelled')
            message = {'role': 'assistant', 'content': '好呀。'}
        else:
            assert 'cancelled' in events
            events.append('fallback')
            message = ({'role': 'assistant', 'content': '根据刚才的结果，是这样。'}
                       if any(m.get('role') == 'tool' for m in body['messages']) else
                       turn(calls=[('web_search', {'query': 'invented'})]).message)
        return httpx.Response(200, json={'choices': [{'message': message}], 'usage': {'completion_tokens': 20}})
    async def complete(*args, **kwargs):
        configs.append(kwargs['config'])
        return await original(*args, **kwargs, transport=httpx.MockTransport(handler))
    async def execute(*args, **kwargs):
        return 'synthetic observation'
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    monkeypatch.setattr(bridge.answer_tools.PublicResearch, 'execute', execute)
    async def run():
        first, _ = await bridge.generate_direct_agent_reply('test', 975688631, make_at_event(text='test'), {}, 'test')
        second, _ = await bridge.generate_direct_agent_reply('next', 975688631, make_at_event(text='next'), {}, 'next')
        return first, second
    started = time.monotonic()
    first, second = asyncio.run(run())
    assert time.monotonic() - started < 3
    assert first['ok'] and second['ok']
    assert first['_answer_model_phase'] == 'fallback' and second['_answer_model_phase'] == 'primary'
    assert events == ['primary', 'cancelled', 'fallback', 'fallback', 'primary']
    assert [c.timeout for c in configs] == [.05, 60, 60, .05]
    assert sessions[0] == sessions[1]
    assert any(m.get('content') == 'synthetic observation' for m in sessions[2])


@pytest.mark.parametrize('raw,expected', [('0', 0), ('6', 6), ('-3', 0), ('999', 60)])
def test_config_bounds(monkeypatch, raw, expected):
    monkeypatch.setenv('DIRECT_PRIMARY_TIMEOUT_SECONDS', raw)
    assert model_routing.load_model_routing_config().direct_primary_timeout_seconds == expected

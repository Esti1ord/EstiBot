"""Synthetic tests of the opt-in 503-only backup policy; no external requests."""
import asyncio
import json

import httpx
import pytest

from qq_hermes_bridge import model_client, model_routing, native_chat
from test_answer_agent import turn
from test_direct_reply_inflight import configure_bridge, load_bridge_module, make_at_event


def setup(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    monkeypatch.setattr(bridge, 'MODEL_FALLBACK_503_ONLY', True)
    monkeypatch.setattr(bridge, 'MODEL_FALLBACK_ENABLED', True)
    monkeypatch.setattr(bridge, 'NATURALNESS_GUARD_ENABLED', False)
    for name, model, host in [('PRIMARY', 'first', 'primary'), ('FALLBACK', 'second', 'backup')]:
        monkeypatch.setattr(bridge, name + '_MODEL', model)
        monkeypatch.setattr(bridge, name + '_MODEL_PROVIDER', 'custom')
        monkeypatch.setattr(bridge, name + '_MODEL_BASE_URL', 'https://' + host + '.example/v1')
        monkeypatch.setattr(bridge, name + '_MODEL_API_KEY_ENV', 'SYNTHETIC_KEY')
    monkeypatch.setattr(bridge, 'direct_text_http_config_for_group', lambda *a, **k: bridge.primary_text_http_config_for_group(975688631))
    monkeypatch.setenv('SYNTHETIC_KEY', 'invented')
    return bridge


@pytest.mark.parametrize('status', [503, 500, 502, 429, 401, None])
@pytest.mark.parametrize('direct', [False, True])
def test_actual_text_transport_status_controls_fallback(monkeypatch, status, direct):
    bridge = setup(monkeypatch)
    calls = []
    def handler(request):
        model = json.loads(request.content)['model']
        calls.append(model)
        if model == 'first':
            if status is None:
                raise httpx.ReadTimeout('synthetic timeout', request=request)
            return httpx.Response(status, json={'error': {'message': 'synthetic'}})
        return httpx.Response(200, json={'choices': [{'message': {'content': '好呀。'}}]})
    client = model_client.OpenAICompatibleTextClient(transport=httpx.MockTransport(handler))
    def generate(prompt, **kw):
        return client.generate(prompt, messages=kw['messages'], config=model_client.OpenAICompatibleTextConfig(
            base_url=kw['base_url'], model=kw['model'], api_key_env=kw['api_key_env'], timeout=2))
    monkeypatch.setattr(bridge.model_client, 'run_openai_compatible_chat_completion', generate)
    fn = bridge._generate_direct_text_result if direct else bridge._generate_standard_text_result
    result = fn('invented question', 975688631)
    assert calls == (['first', 'second'] if status == 503 else ['first'])
    assert result['ok'] is (status == 503)


@pytest.mark.parametrize('status', [500, 502, 429, 401, None, '503', 503.0])
def test_native_non_503_does_not_switch(monkeypatch, status):
    bridge = setup(monkeypatch)
    calls = []
    async def complete(*args, **kwargs):
        calls.append(kwargs['config'].model)
        return native_chat.Turn(False, reason='http_status' if status else 'timeout', diagnostics={'http_status': status})
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    generated, _ = asyncio.run(bridge.generate_direct_agent_reply('test', 975688631, make_at_event(text='test'), {}, 'test'))
    assert generated['generation_failed']
    assert calls == ['first']


def test_native_503_pins_only_current_request_and_preserves_tools(monkeypatch):
    from dataclasses import replace
    bridge = setup(monkeypatch)
    responses = iter([
        native_chat.Turn(False, reason='http_status', diagnostics={'http_status': 503}),
        turn(calls=[('web_search', {'query': 'invented'})]),
        turn('依照刚才查到的内容，是这样。'),
        turn('好呀。'),
    ])
    seen = []
    async def complete(session, *args, **kwargs):
        seen.append((kwargs['config'], json.loads(json.dumps(session))))
        return next(responses)
    async def execute(*args, **kwargs):
        return 'synthetic tool observation'
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    monkeypatch.setattr(bridge.answer_tools.PublicResearch, 'execute', execute)
    monkeypatch.setattr(bridge, 'WEB_SEARCH_CONFIG', replace(bridge.WEB_SEARCH_CONFIG, enabled=True))
    async def run():
        first, _ = await bridge.generate_direct_agent_reply('test', 975688631, make_at_event(text='test'), {}, 'test')
        second, _ = await bridge.generate_direct_agent_reply('new request', 975688631, make_at_event(text='new request'), {}, 'new request')
        return first, second
    first, second = asyncio.run(run())
    assert first['ok'] and second['ok']
    assert first['_answer_model_phase'] == 'fallback'
    assert second['_answer_model_phase'] == 'primary'
    assert [c.model for c, _ in seen] == ['first', 'second', 'second', 'first']
    assert [c.usage_phase for c, _ in seen] == ['primary', 'fallback', 'fallback', 'primary']
    assert seen[0][1] == seen[1][1]
    assert any(m.get('content') == 'synthetic tool observation' for m in seen[2][1])
    assert seen[1][0].timeout <= seen[0][0].timeout


def test_policy_configuration_is_explicit(monkeypatch):
    monkeypatch.delenv('MODEL_FALLBACK_503_ONLY', raising=False)
    assert not model_routing.load_model_routing_config().fallback_503_only
    monkeypatch.setenv('MODEL_FALLBACK_503_ONLY', 'true')
    assert model_routing.load_model_routing_config().fallback_503_only

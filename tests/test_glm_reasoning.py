import asyncio
import json

import httpx
import pytest

from qq_hermes_bridge import model_client, native_chat


@pytest.mark.parametrize('native', [True, False])
@pytest.mark.parametrize('effort', ['none', 'low', 'medium', 'high'])
def test_explicit_glm_reasoning_reaches_transport(monkeypatch, native, effort):
    monkeypatch.setenv('GLM_REASONING_EFFORT', effort)
    monkeypatch.setenv('TEXT_MODEL_THINKING_DISABLED', 'true')
    monkeypatch.setenv('TEST_GLM_KEY', 'invented')
    def handler(request):
        body = json.loads(request.content)
        assert body['reasoning_effort'] == effort and 'thinking' not in body
        return httpx.Response(200, json={'choices': [{'finish_reason': 'stop',
            'message': {'role': 'assistant', 'content': '收到。'}}]})
    transport = httpx.MockTransport(handler)
    config = model_client.OpenAICompatibleTextConfig('https://example.invalid/v1',
        'GLM-5.3-Flash', 'TEST_GLM_KEY', 2)
    if native:
        assert asyncio.run(native_chat.complete([{'role': 'user', 'content': '虚构测试'}], [],
            config=config, transport=transport)).ok
    else:
        assert model_client.OpenAICompatibleTextClient(transport=transport).generate(
            '虚构测试', config=config)['ok']


def test_glm_option_does_not_change_other_model_or_unset_behavior(monkeypatch):
    monkeypatch.setenv('TEXT_MODEL_THINKING_DISABLED', 'true')
    monkeypatch.setenv('GLM_REASONING_EFFORT', 'high')
    other = {'model': 'other-model'}
    model_client.apply_text_thinking_override(other)
    assert other['thinking'] == {'type': 'disabled'} and 'reasoning_effort' not in other
    monkeypatch.delenv('GLM_REASONING_EFFORT')
    glm = {'model': 'GLM-5.3-Flash'}
    model_client.apply_text_thinking_override(glm)
    assert glm['reasoning_effort'] == 'none'


def test_native_tools_request_serial_execution(monkeypatch):
    monkeypatch.setenv('TEST_GLM_KEY', 'invented')
    def handler(request):
        body = json.loads(request.content)
        assert body['parallel_tool_calls'] is False
        assert body['tool_choice'] == 'auto'
        return httpx.Response(200, json={'choices': [{'finish_reason': 'tool_calls',
            'message': {'role': 'assistant', 'content': '', 'tool_calls': [{
                'id': 'call1', 'type': 'function', 'function': {
                    'name': 'send_text', 'arguments': '{"text":"收到"}'}}]}}]})
    from qq_hermes_bridge.text_sending import schemas
    config = model_client.OpenAICompatibleTextConfig('https://example.invalid/v1',
        'GLM-5.3-Flash', 'TEST_GLM_KEY', 2)
    result = asyncio.run(native_chat.complete([{'role': 'user', 'content': '虚构测试'}], schemas(),
        config=config, transport=httpx.MockTransport(handler)))
    assert result.ok and result.message['tool_calls'][0]['function']['name'] == 'send_text'


@pytest.mark.parametrize('url,allowed', [
    ('https://api.deepseek.com/v1', True),
    ('https://api.deepseek.com:443/chat/completions', True),
    ('http://api.deepseek.com/v1', False),
    ('https://api.deepseek.com.example.invalid/v1', False),
    ('https://api.deepseek.com@relay.invalid/v1', False),
    ('https://relay.invalid@api.deepseek.com/v1', False),
    ('https://api.deepseek.com:8443/v1', False),
    ('https://[invalid', False),
])
def test_official_only_replay_endpoint(url, allowed):
    assert native_chat.is_official_deepseek_endpoint(url) is allowed

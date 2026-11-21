"""Measured GLM wire setting shared by structured/background and native calls."""
import asyncio
import json

import httpx
import pytest

from qq_hermes_bridge import model_client, native_chat


@pytest.mark.parametrize('native', [False, True])
@pytest.mark.parametrize('disabled', [False, True])
def test_glm_reasoning_control_preserves_json_budget(monkeypatch, native, disabled):
    monkeypatch.setenv('TEXT_MODEL_THINKING_DISABLED', str(disabled).lower())
    monkeypatch.setenv('GLM_TEST_KEY', 'invented')
    calls = []
    def handler(request):
        body = json.loads(request.content)
        calls.append(body)
        if disabled:
            assert body['reasoning_effort'] == 'none'
            assert 'thinking' not in body
        else:
            assert 'reasoning_effort' not in body and 'thinking' not in body
        assert body['response_format'] == {'type': 'json_object'}
        return httpx.Response(200, json={'choices': [{'finish_reason': 'stop',
            'message': {'content': '{"facts":[]}' if disabled else '', 'reasoning_content': 'private'}}]})
    config = model_client.OpenAICompatibleTextConfig('https://relay.invalid/v1',
        'GLM-5.3-Flash', 'GLM_TEST_KEY', 2, max_output_tokens=512, json_output=True)
    if native:
        result = asyncio.run(native_chat.complete([{'role': 'user', 'content': 'invented'}], [],
            config=config, json_output=True, transport=httpx.MockTransport(handler)))
        assert result.ok is disabled
    else:
        result = model_client.OpenAICompatibleTextClient(transport=httpx.MockTransport(handler)).generate('invented', config=config)
        assert result['ok'] is disabled
    assert len(calls) == 1


def test_glm_override_does_not_change_unmeasured_models(monkeypatch):
    monkeypatch.setenv('TEXT_MODEL_THINKING_DISABLED', 'true')
    for model in ('another-model', 'GLM-unknown'):
        body = {'model': model}
        model_client.apply_text_thinking_override(body)
        assert body == {'model': model, 'thinking': {'type': 'disabled'}}

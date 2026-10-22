import json

import httpx
import pytest

from qq_hermes_bridge.model_client import run_openai_compatible_chat_completion


@pytest.mark.parametrize('host,model,disabled', [
    ('api.deepseek.com', 'deepseek-flash', True),
    ('api.deepseek.com', 'deepseek-v4-pro', True),
    ('api.deepseek.com.evil.test', 'deepseek-flash', False),
    ('other.test', 'deepseek-flash', False),
    ('api.deepseek.com', 'other-model', False),
])
def test_answer_budget_policy_is_scoped_to_official_models(monkeypatch, host, model, disabled):
    monkeypatch.setenv('TEST_DEEPSEEK_KEY', 'invented-key')
    calls = []

    def handler(request):
        body = json.loads(request.content)
        calls.append(body)
        assert (body.get('thinking') == {'type': 'disabled'}) == disabled
        return httpx.Response(200, json={'choices': [{'message': {'content': 'ok'}}]})

    result = run_openai_compatible_chat_completion(
        'invented question', base_url=f'https://{host}/v1', model=model,
        api_key_env='TEST_DEEPSEEK_KEY', timeout=2, max_reply_chars=16,
        transport=httpx.MockTransport(handler),
    )
    assert result['ok']
    assert len(calls) == 1
    assert calls[0]['max_tokens'] == 140


def test_reasoning_only_response_never_becomes_a_visible_answer(monkeypatch):
    monkeypatch.setenv('TEST_DEEPSEEK_KEY', 'invented-key')
    result = run_openai_compatible_chat_completion(
        'invented question', base_url='https://api.deepseek.com',
        model='deepseek-flash', api_key_env='TEST_DEEPSEEK_KEY', timeout=2,
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json={
            'choices': [{'finish_reason': 'length', 'message': {
                'content': '', 'reasoning_content': 'private invented reasoning',
            }}],
        })),
    )
    assert not result['ok']
    assert result['text'] == ''
    assert 'private invented reasoning' not in repr(result)

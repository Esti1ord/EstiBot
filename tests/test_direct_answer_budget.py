import httpx
import pytest
from qq_hermes_bridge import model_client, model_routing

@pytest.mark.parametrize('host,model,tokens,effort,thinking', [
    ('api.deepseek.com', 'deepseek-flash', 8192, 'low', 'enabled'),
    ('api.deepseek.com', 'deepseek-v4-pro', 4096, 'low', 'enabled'),
    ('api.deepseek.com', 'deepseek-flash', 1024, 'low', 'disabled'),
    ('api.deepseek.com', 'deepseek-flash', 8192, 'off', 'disabled'),
    ('other.invalid', 'deepseek-flash', 8192, 'low', None),
    ('api.deepseek.com', 'other-model', 8192, 'low', None),
])
def test_budget_and_provider_scoped_thinking(monkeypatch, host, model, tokens, effort, thinking):
    import json
    monkeypatch.setenv('TEST_TEXT_KEY', 'synthetic')
    bodies = []
    def respond(request):
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json={'choices': [{'message': {'content': '完整回答', 'reasoning_content': '不公开的推理'}}]})
    result = model_client.run_openai_compatible_chat_completion(
        'synthetic', base_url=f'https://{host}/v1', model=model,
        api_key_env='TEST_TEXT_KEY', timeout=1, max_reply_chars=3000,
        max_output_tokens=tokens, reasoning_effort=effort,
        transport=httpx.MockTransport(respond))
    assert result == {'ok': True, 'text': '完整回答', 'reason': ''}
    assert bodies[0]['max_tokens'] == tokens
    assert bodies[0].get('thinking') == (None if thinking is None else {'type': thinking})
    assert bodies[0].get('reasoning_effort') == ('low' if thinking == 'enabled' else None)

def test_config_defaults_and_bounds(monkeypatch):
    for name in ('DIRECT_MAX_OUTPUT_CHARS', 'DIRECT_MAX_OUTPUT_TOKENS', 'DIRECT_REASONING_EFFORT'):
        monkeypatch.delenv(name, raising=False)
    cfg = model_routing.load_model_routing_config()
    assert (cfg.direct_max_output_chars, cfg.direct_max_output_tokens, cfg.direct_reasoning_effort) == (3000, 8192, 'low')
    monkeypatch.setenv('DIRECT_MAX_OUTPUT_CHARS', '999999')
    monkeypatch.setenv('DIRECT_MAX_OUTPUT_TOKENS', '999999')
    monkeypatch.setenv('DIRECT_REASONING_EFFORT', 'invalid')
    cfg = model_routing.load_model_routing_config()
    assert (cfg.direct_max_output_chars, cfg.direct_max_output_tokens, cfg.direct_reasoning_effort) == (12000, 16384, 'off')

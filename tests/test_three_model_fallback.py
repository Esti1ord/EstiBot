"""Ordered three-route failover with synthetic providers and request-local state."""
import asyncio
from dataclasses import replace
import json

import pytest

from qq_hermes_bridge import model_routing, native_chat, stat_command
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event
from test_fallback_503_policy import setup

GROUP = 975688631


def configure(monkeypatch):
    b = setup(monkeypatch)
    for suffix, value in {'MODEL': 'third', 'MODEL_PROVIDER': 'custom',
                          'MODEL_BASE_URL': 'https://third.example/v1',
                          'MODEL_API_KEY_ENV': 'SYNTHETIC_KEY'}.items():
        monkeypatch.setattr(b, 'SECOND_FALLBACK_' + suffix, value)
    return b


@pytest.mark.parametrize('direct', [True, False])
@pytest.mark.parametrize('second_status,expected', [(503, ['first', 'second', 'third']),
                                                   (401, ['first', 'second'])])
def test_text_chain_preserves_eligibility(monkeypatch, direct, second_status, expected):
    b = configure(monkeypatch)
    seen = []
    def call(prompt, *, config, **kw):
        seen.append(config['model'])
        if config['model'] == 'third':
            return {'ok': True, 'text': '可以。'}
        return {'ok': False, 'reason': 'http_status', 'status_code': 503 if len(seen) == 1 else second_status}
    monkeypatch.setattr(b, 'run_text_http_result', call)
    fn = b._generate_direct_text_result if direct else b._generate_standard_text_result
    result = fn('invented', GROUP)
    assert seen == expected
    assert bool(result['ok']) == (second_status == 503)


@pytest.mark.parametrize('with_ledger', [False, True])
def test_native_third_route_keeps_tool_context_and_resets_next_request(monkeypatch, with_ledger):
    b = configure(monkeypatch)
    monkeypatch.setattr(b, 'subagent_active', lambda e: with_ledger)
    monkeypatch.setattr(b, 'WEB_SEARCH_CONFIG', replace(b.WEB_SEARCH_CONFIG, enabled=True))
    failed = native_chat.Turn(False, reason='http_status', diagnostics={'http_status': 503})
    # Missing usage on failures must consume the actual reservations.
    responses = iter([failed, failed, turn(calls=[('web_search', {'query': 'invented'})]),
                      turn('查到的结果是这样。'), turn('好呀。')])
    seen = []
    async def complete(session, schemas, **kw):
        seen.append((kw['config'], json.loads(json.dumps(session))))
        return next(responses)
    async def execute(*a, **kw): return 'synthetic evidence'
    monkeypatch.setattr(b.native_chat, 'complete', complete)
    monkeypatch.setattr(b.answer_tools.PublicResearch, 'execute', execute)
    async def run():
        first, _ = await b.generate_direct_agent_reply('test', GROUP, make_at_event(text='test'), {}, 'test')
        second, _ = await b.generate_direct_agent_reply('next', GROUP, make_at_event(text='next'), {}, 'next')
        return first, second
    first, second = asyncio.run(run())
    assert first['ok'] and second['ok']
    assert first['_answer_model_phase'] == 'fallback2'
    assert second['_answer_model_phase'] == 'primary'
    assert [c.model for c, _ in seen] == ['first', 'second', 'third', 'third', 'first']
    assert seen[0][1] == seen[1][1] == seen[2][1]
    assert any(m.get('content') == 'synthetic evidence' for m in seen[3][1])
    assert all(c.usage_phase == 'fallback' for c, _ in seen[1:4])


def test_route_dedup_disable_and_status(monkeypatch):
    b = configure(monkeypatch)
    primary = b.primary_text_http_config_for_group(GROUP)
    assert [c['model'] for c, _ in b.text_fallback_routes(primary)] == ['second', 'third']
    rows = b.admin_api_routes(GROUP)
    assert [r['model'] for r in rows if r['role'] in {'primary', 'fallback', 'fallback2'}] == ['first', 'second', 'third']
    assert '第二备用模型' not in stat_command.render({'models': {'text': 'third'}})
    assert '文本模型：third' in stat_command.render({'models': {'text': 'third'}})
    monkeypatch.setattr(b, 'second_fallback_text_http_config', b.fallback_text_http_config)
    assert len(b.text_fallback_routes(primary)) == 1
    monkeypatch.setattr(b, 'MODEL_FALLBACK_ENABLED', False)
    assert b.text_fallback_routes(primary) == []


def test_optional_config(monkeypatch):
    assert model_routing.load_model_routing_config().second_fallback_model == ''
    monkeypatch.setenv('SECOND_FALLBACK_MODEL', 'third')
    monkeypatch.setenv('SECOND_FALLBACK_MODEL_PROVIDER', 'custom')
    monkeypatch.setenv('SECOND_FALLBACK_MODEL_URL', 'https://third.example/v1')
    monkeypatch.setenv('SECOND_FALLBACK_MODEL_API_KEY_ENV', 'SYNTHETIC_KEY')
    c = model_routing.load_model_routing_config()
    assert c.second_fallback_model == 'third' and c.second_fallback_api_key_env == 'SYNTHETIC_KEY'


def test_final_editor_stays_on_third_route(monkeypatch):
    from types import SimpleNamespace
    b = configure(monkeypatch)
    monkeypatch.setattr(b, 'DIRECT_REPLY_COMPRESSION_ENABLED', True)
    seen = []
    async def compress(question, draft, *, config, **kw):
        seen.append(config)
        return SimpleNamespace(text=draft, outcome='unchanged', attempted=True, output_tokens=1)
    monkeypatch.setattr(b.reply_compression, 'compress', compress)
    result = asyncio.run(b.compress_direct_reply('可以。', 'test', prompt='test', group_id=GROUP, model_phase='fallback2'))
    assert result == '可以。'
    assert seen[0].model == 'third' and seen[0].usage_phase == 'fallback'


def test_explicit_drawing_route_is_independent_of_primary_key(monkeypatch):
    monkeypatch.setenv('DRAW_MODEL_URL', 'https://draw.example/v1')
    monkeypatch.setenv('DRAW_MODEL_API_KEY_ENV', 'DRAW_KEY')
    monkeypatch.setenv('PRIMARY_MODEL_API_KEY_ENV', 'NEW_PRIMARY_KEY')
    c = model_routing.load_model_routing_config()
    assert c.draw_api_key_env == 'DRAW_KEY' and c.primary_api_key_env == 'NEW_PRIMARY_KEY'
    assert c.draw_base_url == 'https://draw.example/v1'


def test_drawing_prompt_route_is_pinned_independently(monkeypatch):
    monkeypatch.setenv('DRAW_PROMPT_MODEL', 'invented-terra')
    monkeypatch.setenv('DRAW_PROMPT_MODEL_URL', 'https://prompt.example/v1')
    monkeypatch.setenv('DRAW_PROMPT_MODEL_API_KEY_ENV', 'PROMPT_KEY')
    monkeypatch.setenv('PRIMARY_MODEL', 'different-chat-model')
    monkeypatch.setenv('PRIMARY_MODEL_API_KEY_ENV', 'DIFFERENT_KEY')
    c = model_routing.load_model_routing_config()
    assert c.draw_prompt_model == 'invented-terra'
    assert c.draw_prompt_base_url == 'https://prompt.example/v1'
    assert c.draw_prompt_api_key_env == 'PROMPT_KEY'


def test_unset_drawing_prompt_route_keeps_primary_inheritance(monkeypatch):
    for key in ('DRAW_PROMPT_MODEL', 'DRAW_PROMPT_MODEL_URL', 'DRAW_PROMPT_MODEL_BASE_URL', 'DRAW_PROMPT_MODEL_API_KEY_ENV'):
        monkeypatch.delenv(key, raising=False)
    c = model_routing.load_model_routing_config()
    assert not (c.draw_prompt_model or c.draw_prompt_base_url or c.draw_prompt_api_key_env)


@pytest.mark.parametrize('failure', ['timeout', 402, 429, 500, 502, 503])
@pytest.mark.parametrize('failure_count', [1, 2])
def test_broad_policy_pins_selected_backup_after_failures(monkeypatch, failure, failure_count):
    b = configure(monkeypatch)
    monkeypatch.setattr(b, 'MODEL_FALLBACK_503_ONLY', False)
    monkeypatch.setattr(b, 'DIRECT_PRIMARY_TIMEOUT_SECONDS', 17)
    monkeypatch.setattr(b, 'WEB_SEARCH_CONFIG', replace(b.WEB_SEARCH_CONFIG, enabled=True))
    failed = native_chat.Turn(False, reason='timeout' if failure == 'timeout' else 'http_status',
                             diagnostics={} if failure == 'timeout' else {'http_status': failure})
    responses = iter([failed] * failure_count + [turn(calls=[('web_search', {'query': 'invented'})]),
                      turn('有结果了。'), turn('新的请求。')])
    seen = []
    async def complete(session, schemas, **kw):
        seen.append((kw['config'], json.loads(json.dumps(session))))
        return next(responses)
    async def execute(*a, **kw): return 'synthetic evidence'
    monkeypatch.setattr(b.native_chat, 'complete', complete)
    monkeypatch.setattr(b.answer_tools.PublicResearch, 'execute', execute)
    async def run():
        first, _ = await b.generate_direct_agent_reply('test', GROUP, make_at_event(text='test'), {}, 'test')
        second, _ = await b.generate_direct_agent_reply('next', GROUP, make_at_event(text='next'), {}, 'next')
        return first, second
    first, second = asyncio.run(run())
    assert first['ok'] and second['ok']
    assert first['_answer_model_phase'] == ('fallback' if failure_count == 1 else 'fallback2')
    chain = ['first', 'second', 'third'][:failure_count + 1]
    assert [cfg.model for cfg, _ in seen] == chain + [chain[-1], 'first']
    assert seen[0][0].timeout <= 17
    assert all(seen[0][1] == entry[1] for entry in seen[:failure_count + 1])
    assert any(m.get('content') == 'synthetic evidence' for m in seen[failure_count + 1][1])

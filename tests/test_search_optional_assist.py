"""Primary and page tools remain usable without optional search assist."""
import asyncio
from dataclasses import replace
from datetime import datetime, timezone

import httpx
import pytest

from test_page_fetch_module import public_resolver
from test_search_runtime_v2_integration import _config
from qq_hermes_bridge import answer_tools, page_fetch
from qq_hermes_bridge.search.contracts import SearchTurn
from qq_hermes_bridge.search.runtime import SearchRuntime
from qq_hermes_bridge.search.stack import build_v2_stack


@pytest.mark.parametrize('assist_mode', ['absent', 'missing', 'blank', 'disabled', 'bad_endpoint', 'empty_identity', 'ready'])
def test_optional_assist_matrix_primary_native_and_page(monkeypatch, assist_mode):
    monkeypatch.setenv('TEST_TAVILY_KEY', 'synthetic-primary')
    monkeypatch.delenv('TEST_ANYSEARCH_KEY', raising=False)
    config = replace(_config(), page_fetch_enabled=True)
    assist = config.assist
    if assist_mode == 'absent':
        assist = None
    elif assist_mode == 'disabled':
        assist = replace(assist, enabled=False)
    elif assist_mode == 'bad_endpoint':
        assist = replace(assist, endpoint='file:///invalid')
    elif assist_mode == 'empty_identity':
        assist = replace(assist, api_key_env='')
    elif assist_mode == 'blank':
        monkeypatch.setenv('TEST_ANYSEARCH_KEY', '  ')
    elif assist_mode == 'ready':
        monkeypatch.setenv('TEST_ANYSEARCH_KEY', 'synthetic-assist')
    config = replace(config, assist=assist)
    calls = []

    def handle(request):
        calls.append(request)
        return httpx.Response(200, json={'results': [{
            'title': 'Public release', 'url': 'https://example.com/release',
            'content': 'A public release has shipped.'}]})

    transport = httpx.MockTransport(handle)
    stack = build_v2_stack(config, transports={role: transport for role in ('primary', 'assist', 'fallback')})
    assert calls == []
    assert stack.available
    assert (stack.assist is not None) == (assist_mode == 'ready')
    status = stack.admin_status()
    assert status['assist']['ready'] == (assist_mode == 'ready')
    assert status['assist']['health'] == 'unknown'
    assert 'synthetic-primary' not in repr(status)

    class Fetcher:
        config = stack.fetcher.config
        def fetch(self, url, query, **kwargs):
            assert url == 'https://example.com/release'
            return page_fetch.PageFetchResult(True, excerpt='Public page body')

    stack = replace(stack, fetcher=Fetcher())
    runtime = SearchRuntime(config=config, v2_stack=stack)
    turn = SearchTurn('public release', 'direct', datetime.now(timezone.utc), group_key=101)
    result = asyncio.run(runtime.search_tool(turn, 'public release', 2))
    assert result.status == 'ok'
    assert result.execution_summary.primary_attempts == 1
    assert result.execution_summary.assist_attempts == 0
    assert len(calls) == 1
    result = asyncio.run(runtime.read_url_tool(turn, 'https://example.com/release', 2))
    assert result.status == 'ok'
    assert 'Public page body' in result.response.results[0].snippet
    assert len(calls) == 1


def test_assist_key_revocation_and_rotation_are_visible(monkeypatch):
    monkeypatch.setenv('TEST_TAVILY_KEY', 'synthetic-primary')
    monkeypatch.setenv('TEST_ANYSEARCH_KEY', 'synthetic-assist')
    stack = build_v2_stack(_config())
    assert stack.admin_status()['assist']['ready'] is True
    monkeypatch.setenv('TEST_ANYSEARCH_KEY', '')
    assert stack.admin_status()['assist']['ready'] is False
    monkeypatch.setenv('TEST_ANYSEARCH_KEY', 'rotated-synthetic-assist')
    assert stack.admin_status()['assist']['ready'] is True


@pytest.mark.parametrize('missing', ['primary', 'fallback'])
def test_required_routes_remain_required(monkeypatch, missing):
    monkeypatch.setenv('TEST_TAVILY_KEY', 'synthetic-primary')
    config = replace(_config(), assist=None, page_fetch_enabled=True)
    if missing == 'primary':
        monkeypatch.delenv('TEST_TAVILY_KEY')
    else:
        config = replace(config, fallback=None)
    stack = build_v2_stack(config)
    assert stack.available is False
    assert stack.fetcher is not None


@pytest.mark.parametrize('search_enabled', [False, True], ids=['search-disabled', 'missing-keys'])
def test_read_url_without_search_providers(monkeypatch, search_enabled):
    config = _config()
    fallback = replace(config.fallback, api_key_env='TEST_SEARXNG_KEY')
    for key in ('TEST_TAVILY_KEY', 'TEST_SEARXNG_KEY'):
        if search_enabled:
            monkeypatch.delenv(key, raising=False)
        else:
            monkeypatch.setenv(key, 'synthetic-key')
    config = replace(config, enabled=search_enabled, assist=None, fallback=fallback, page_fetch_enabled=True)
    url = 'https://public.example/release'
    calls = []

    def handle(request):
        calls.append(str(request.url))
        return httpx.Response(200, headers={'content-type': 'text/html'}, text='<p>Public release notice.</p>')

    stack = build_v2_stack(config, transports={'page': httpx.MockTransport(handle)})
    assert stack.available is False
    assert stack.fetcher is not None
    monkeypatch.setattr(stack.fetcher, '_resolver', public_resolver)
    events = []
    runtime = SearchRuntime(config=config, v2_stack=stack, observer=lambda stat, fields: events.append((stat, fields)))
    assert runtime.search_ready is False
    assert runtime.page_fetch_ready is True
    page_status = {'enabled': True, 'configured': True, 'ready': True, 'max_page_count': config.page_fetch_max_pages}
    assert stack.admin_status()['page_fetch'] == runtime.admin_status()['page_fetch'] == page_status

    turn = SearchTurn('public release', 'direct', datetime.now(timezone.utc))
    search = asyncio.run(runtime.search_tool(turn, 'public release', 2))
    assert search.status == 'failed'
    assert search.response.error_type == 'disabled'
    result = asyncio.run(runtime.read_url_tool(turn, url, 2))
    assert result.status == 'ok'
    assert 'Public release notice.' in result.response.results[0].snippet
    assert calls == [url]
    assert {fields['operation']: fields['enabled'] for stat, fields in events if stat == 'web_search_result'} == {
        'search': search_enabled, 'read_url': True,
    }


@pytest.mark.parametrize(('web', 'options', 'expected'), [
    (False, {'page_fetch': True}, {'read_url', 'read_evidence'}),
    (True, {'page_fetch': False}, {'web_search', 'read_evidence'}),
    (True, {'page_fetch': True}, {'web_search', 'read_url', 'read_evidence'}),
    (False, {'page_fetch': False, 'saved_evidence': True}, {'read_evidence'}),
    (False, {'page_fetch': False}, set()),
    (True, {}, {'web_search', 'read_url', 'read_evidence'}),
])
def test_enabled_tools_lists_search_and_page_fetch_independently(web, options, expected):
    tools = answer_tools.enabled_tools(web=web, memory=False, images=False, **options)
    assert {tool['function']['name'] for tool in tools} == expected


def test_search_tool_can_fall_back_without_assist(monkeypatch):
    monkeypatch.setenv('TEST_TAVILY_KEY', 'synthetic-primary')
    calls = []
    def primary(request):
        calls.append('primary')
        return httpx.Response(503)
    def fallback(request):
        calls.append('fallback')
        return httpx.Response(200, json={'results': [{
            'title': 'Release', 'url': 'https://example.com/release',
            'content': 'Public release information'}]})
    config = replace(_config(), assist=None)
    stack = build_v2_stack(config, transports={
        'primary': httpx.MockTransport(primary), 'fallback': httpx.MockTransport(fallback)})
    runtime = SearchRuntime(config=config, v2_stack=stack)
    turn = SearchTurn('public release', 'direct', datetime.now(timezone.utc), group_key=101)
    result = asyncio.run(runtime.search_tool(turn, 'public release', 2))
    assert 'fallback' in calls
    assert result.response.results
    assert result.execution_summary.assist_attempts == 0

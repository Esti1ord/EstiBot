"""Primary and page tools remain usable without optional search assist."""
import asyncio
from dataclasses import replace
from datetime import datetime, timezone

import httpx
import pytest

from test_search_runtime_v2_integration import _config
from qq_hermes_bridge import search_preflight, search_config, page_fetch
from qq_hermes_bridge.search.stack import build_v2_stack
from qq_hermes_bridge.search.runtime import SearchRuntime
from qq_hermes_bridge.search.contracts import SearchTurn, SearchIntent
from qq_hermes_bridge.search.planner import build_retrieval_plan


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
    engine = stack.orchestrator_for(build_retrieval_plan(SearchIntent('search', 'unknown', 'public release')))
    assert engine is not None
    assert engine._assist_authenticated == (assist_mode == 'ready')
    assert stack.available
    assert (stack.assist is not None) == (assist_mode == 'ready')
    status = stack.admin_status()
    assert status['assist']['ready'] == (assist_mode == 'ready')
    assert status['assist']['health'] == 'unknown'
    assert 'synthetic-primary' not in repr(status)
    assert search_preflight.build_preflight(config)['orchestrator']['status'] == 'selected_v2'

    class Fetcher:
        config = stack.fetcher.config
        def fetch(self, url, query, **kwargs):
            assert url == 'https://example.com/release'
            return page_fetch.PageFetchResult(True, excerpt='Public page body')

    # Keep the real URL owner covered by its existing SSRF suite; this test
    # isolates native tool construction from DNS and network availability.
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
    config = replace(_config(), assist=None)
    if missing == 'primary':
        monkeypatch.delenv('TEST_TAVILY_KEY')
    else:
        config = replace(config, fallback=None)
    assert not build_v2_stack(config).available


def test_legacy_orchestrator_can_fall_back_without_assist(monkeypatch):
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
    stack = build_v2_stack(replace(_config(), assist=None), transports={
        'primary': httpx.MockTransport(primary), 'fallback': httpx.MockTransport(fallback)})
    plan = build_retrieval_plan(SearchIntent('search', 'unknown', 'public release'))
    result = stack.orchestrator_for(plan).execute(plan, operational_date=datetime.now(timezone.utc).date())
    assert 'fallback' in calls
    assert result.response.results
    assert result.response.execution_summary.assist_attempts == 0

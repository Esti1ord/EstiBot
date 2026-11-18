"""Synthetic provider and native-tool fallback contracts; no network or QQ sends."""
import asyncio
import json
import time
from dataclasses import replace
from datetime import datetime, timezone
from types import SimpleNamespace

import httpx
import pytest

from qq_hermes_bridge import search_config, search_preflight, runtime_stats, metrics
from qq_hermes_bridge.search.contracts import Evidence, SearchRequest, SearchResponse, SearchTurn
from qq_hermes_bridge.search.providers import deepseek
from qq_hermes_bridge.search.runtime import SearchRuntime
from qq_hermes_bridge.search.stack import build_v2_stack
from test_search_runtime_v2_integration import _config


def config():
    return replace(_config(), deepseek=search_config.SearchProviderConfig(
        'deepseek', search_config.DEFAULT_DEEPSEEK_SEARCH_ENDPOINT, 'TEST_DS_SEARCH_KEY'))


def result():
    return {'results': [{'title': 'Python', 'url': 'https://python.org/',
                         'summary': 'Long summary', 'snippet': 'Short snippet',
                         'date': '2026-11-18T01:00:00Z'}]}


def provider(monkeypatch, handler, cfg=None):
    monkeypatch.setenv('TEST_DS_SEARCH_KEY', 'synthetic-secret')
    cfg = cfg or config()
    return deepseek.DeepSeekProvider(cfg, route=cfg.deepseek, transport=httpx.MockTransport(handler))


def test_payload_summary_key_rotation_and_no_tavily_charge(monkeypatch):
    calls = []
    p = provider(monkeypatch, lambda req: (calls.append(req) or httpx.Response(200, json=result())))
    q = '张三 123456 site:python.org "release notes"'
    req = SearchRequest(q, max_results=5, query_variant_id='native_model')
    first = p.search(req)
    assert first.ok and first.results[0].snippet == 'Long summary'
    assert first.results[0].published_at == '2026-11-18'
    assert first.execution_summary.tavily_basic_credit_equivalent_attempts == 0
    assert json.loads(calls[0].content) == {'query': q, 'count': 5, 'need_content': False}
    monkeypatch.setenv('TEST_DS_SEARCH_KEY', 'rotated-secret')
    assert p.search(req).ok
    assert calls[-1].headers['authorization'] == 'Bearer rotated-secret'
    monkeypatch.delenv('TEST_DS_SEARCH_KEY')
    assert p.search(req).error_type == 'missing_api_key'
    assert len(calls) == 2


@pytest.mark.parametrize('status,error', [(401,'authentication_required'),(402,'quota_exceeded'),
    (429,'rate_limited'),(504,'timeout'),(503,'http_status'),(302,'http_status')])
def test_errors_and_no_redirect(monkeypatch, status, error):
    calls = []
    p = provider(monkeypatch, lambda req: (calls.append(req) or httpx.Response(status, headers={'location':'https://example.com/'})))
    assert p.search(SearchRequest('Python')).error_type == error
    assert len(calls) == 1


def test_empty_invalid_and_unsafe_results():
    assert deepseek.normalize_response({'results':[]}, max_results=5).error_type == 'empty_results'
    for payload in [None, {}, {'results':'bad'}, {'results':['bad']}]:
        assert deepseek.normalize_response(payload, max_results=5).error_type == 'invalid_response'
    data = result()
    data['results'][0]['url'] = 'http://127.0.0.1/admin'
    assert not deepseek.normalize_response(data, max_results=5).ok


def test_bad_destination_and_long_query_never_dispatch(monkeypatch):
    calls=[]
    p=provider(monkeypatch, lambda req: calls.append(req))
    assert p.search(SearchRequest('a'*129, query_variant_id='native_model')).error_type == 'query_too_long'
    cfg=replace(config(), deepseek=replace(config().deepseek, endpoint='https://example.com/'))
    p=provider(monkeypatch, lambda req: calls.append(req), cfg)
    assert p.search(SearchRequest('Python')).error_type == 'invalid_endpoint'
    assert not calls


def test_timeout_and_invalid_json(monkeypatch):
    def timeout(req):
        raise httpx.ReadTimeout('private exception')
    assert provider(monkeypatch, timeout).search(SearchRequest('Python')).error_type == 'timeout'
    assert provider(monkeypatch, lambda req: httpx.Response(200,text='secret')).search(SearchRequest('Python')).error_type == 'invalid_json'


def run_routes(responses, timeout=2, cfg=None):
    calls=[]
    class Provider:
        def __init__(self, role): self.role=role
        def search(self, request):
            calls.append((self.role,request))
            response=responses[self.role]
            return response(request) if callable(response) else response
    runtime=SearchRuntime(config=cfg or config(), v2_stack=SimpleNamespace(
        **{role:Provider(role) for role in responses}))
    turn=SearchTurn('invented','direct',datetime.now(timezone.utc))
    return asyncio.run(runtime.search_tool(turn,'invented query',timeout)), calls


GOOD=SearchResponse(True,(Evidence('Title','https://python.org/','Summary'),))
BAD=SearchResponse(False,error_type='http_status')


@pytest.mark.parametrize('winner', ['primary','assist','fallback','deepseek'])
def test_priority_and_stop_at_first_success(winner):
    roles=['primary','assist','fallback','deepseek']
    out,calls=run_routes({role:GOOD if role==winner else BAD for role in roles})
    assert out.status=='ok'
    assert [role for role,_ in calls]==roles[:roles.index(winner)+1]
    assert all(req.query=='invented query' for _,req in calls)
    assert getattr(out.execution_summary,winner+'_outcome')=='ok'
    assert out.execution_summary.tavily_basic_credit_equivalent_attempts==0


def test_backup_timeout_leaves_time_for_deepseek():
    def slow(request):
        time.sleep(request.timeout_seconds*1.1)
        return BAD
    out,calls=run_routes({'primary':BAD,'assist':slow,'fallback':BAD,'deepseek':GOOD},timeout=.3)
    assert out.status=='ok' and calls[-1][0]=='deepseek'
    assert out.execution_summary.assist_outcome=='timeout'
    assert 0<calls[-1][1].timeout_seconds<.3


def test_empty_success_falls_through_disabled_and_exhausted_do_not_call():
    out,calls=run_routes({'primary':SearchResponse(True),'deepseek':GOOD})
    assert out.status=='ok' and len(calls)==2
    for cfg,timeout in [(replace(config(),enabled=False),1),(config(),0)]:
        out,calls=run_routes({'primary':BAD,'deepseek':GOOD},cfg=cfg,timeout=timeout)
        assert not calls and out.status=='failed'


def test_stack_readiness_real_composition_and_observability(monkeypatch):
    monkeypatch.setenv('TEST_TAVILY_KEY','synthetic-tavily')
    monkeypatch.setenv('TEST_ANYSEARCH_KEY','synthetic-anysearch')
    monkeypatch.setenv('TEST_DS_SEARCH_KEY','synthetic-secret')
    calls=[]
    def handle(req):
        calls.append(req.url.host)
        return httpx.Response(200,json=result()) if req.url.host=='api.deepseek.com' else httpx.Response(503)
    stack=build_v2_stack(config(),transports={r:httpx.MockTransport(handle) for r in ['primary','assist','fallback','deepseek']})
    events=[]
    runtime=SearchRuntime(config=config(),v2_stack=stack,observer=lambda kind,fields:events.append((kind,fields)))
    turn=SearchTurn('invented','direct',datetime.now(timezone.utc))
    out=asyncio.run(runtime.search_tool(turn,'Python',3))
    assert out.status=='ok' and calls[-1]=='api.deepseek.com'
    assert out.execution_summary.deepseek_attempts==1
    assert out.execution_summary.tavily_basic_credit_equivalent_attempts==1
    status=runtime.admin_status()
    assert status['provider_count']==4 and status['deepseek']['health']=='available'
    assert search_preflight.build_preflight(config())['roles']['deepseek']['route_ready']
    assert any(kind=='web_search_stage' and fields['stage']=='deepseek' and fields['outcome']=='ok' for kind,fields in events)
    assert 'deepseek' in runtime_stats.SEARCH_STAGE_ENUMS['stage']
    assert 'deepseek' in metrics._SEARCH_STAGES
    assert 'synthetic-secret' not in repr(status)
    monkeypatch.delenv('TEST_DS_SEARCH_KEY')
    assert not runtime.admin_status()['deepseek']['ready']
    assert build_v2_stack(config()).available


def test_optional_config_loading(monkeypatch):
    for suffix in ('PROVIDER', 'ENDPOINT', 'API_KEY_ENV'):
        monkeypatch.delenv('WEB_SEARCH_DEEPSEEK_' + suffix, raising=False)
    assert search_config.load_search_config().deepseek is None
    monkeypatch.setenv('WEB_SEARCH_DEEPSEEK_PROVIDER', 'deepseek')
    monkeypatch.setenv('WEB_SEARCH_DEEPSEEK_ENDPOINT', search_config.DEFAULT_DEEPSEEK_SEARCH_ENDPOINT)
    monkeypatch.setenv('WEB_SEARCH_DEEPSEEK_API_KEY_ENV', 'TEST_DS_SEARCH_KEY')
    assert search_config.load_search_config().deepseek == config().deepseek


def test_cancellation_never_starts_another_source():
    import threading
    started, release = threading.Event(), threading.Event()
    calls = []
    class Primary:
        def search(self, request):
            calls.append('primary')
            started.set()
            release.wait(1)
            return BAD
    class Backup:
        def search(self, request):
            calls.append('deepseek')
            return GOOD
    runtime = SearchRuntime(config=config(), v2_stack=SimpleNamespace(primary=Primary(), deepseek=Backup()))
    async def scenario():
        task = asyncio.create_task(runtime.search_tool(
            SearchTurn('invented', 'direct', datetime.now(timezone.utc)), 'Python', 2))
        while not started.is_set():
            await asyncio.sleep(0)
        task.cancel()
        try:
            with pytest.raises(asyncio.CancelledError):
                await task
        finally:
            release.set()
    asyncio.run(scenario())
    assert calls == ['primary']


@pytest.mark.parametrize('name', ['anysearch', 'searxng'])
def test_existing_backup_preserves_authorized_native_query(name):
    from qq_hermes_bridge.search.providers import anysearch, searxng
    cfg = config()
    p = (anysearch.AnySearchProvider(cfg, route=cfg.assist) if name == 'anysearch'
         else searxng.SearxngProvider(cfg, route=cfg.fallback))
    query = '张三 @名字 123456 site:python.org "release notes"'
    native = p.normalize_request(SearchRequest(query, query_variant_id='native_model'))
    legacy = p.normalize_request(SearchRequest(query))
    assert native.query == query
    assert '123456' not in legacy.query and '@名字' not in legacy.query

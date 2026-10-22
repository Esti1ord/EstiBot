"""Direct web input regressions; invented input, mocked network and model calls."""
import asyncio
from datetime import datetime
import json
from types import SimpleNamespace

import httpx
import pytest

from qq_hermes_bridge import answer_agent, answer_tools, native_chat
from qq_hermes_bridge.search import provenance
from qq_hermes_bridge.search.contracts import Evidence, SearchIntent, SearchOutcome, SearchResponse, SearchTurn, SearchRequest
from qq_hermes_bridge.search.providers import tavily
from test_tavily_provider_v2 import _config


def owner(runtime):
    return answer_tools.PublicResearch('去他说的这个网站看看', SearchTurn('', 'direct', datetime(2026,10,10)), search_runtime=runtime)


def test_followup_uses_context_resolved_query_then_direct_url_in_same_session():
    called, seen = [], []
    class Runtime:
        async def search_tool(self, turn, query, timeout):
            called.append(('query', query))
            return SearchOutcome('ok', SearchIntent('search','unknown',query), SearchResponse(True,(Evidence('Old table','https://example.com/202510','2025 table'),)),None,'')
        async def read_url_tool(self, turn, url, timeout, **kwargs):
            called.append(('url',url))
            return SearchOutcome('ok',SearchIntent('search','unknown',''),SearchResponse(True,(Evidence('Current table',url,'2026 fixture titles A and B'),)),None,'')
    research=owner(Runtime())
    def tool(name, args):
        return native_chat.Turn(True, {'role':'assistant','content':'','tool_calls':[{'id':name,'type':'function','function':{'name':name,'arguments':json.dumps(args)}}]})
    replies=iter([tool('web_search',{'query':'2026年10月新番 site:example.com'}), tool('read_url',{'url':'https://example.com/202610'}), native_chat.Turn(True,{'role':'assistant','content':'Current titles A and B, based on the current table.'})])
    async def complete(session,*args):seen.append(session.copy());return next(replies)
    result=asyncio.run(answer_agent.run([{'role':'user','content':'Current date: 2026-10-10; prior public link: https://example.com/202610'}, {'role':'user','content':'去他说的这个网站看看'}],tools=answer_agent.TOOLS,complete=complete,execute=research.execute,accept=bool,repair=lambda _:'repair'))
    assert result.text.startswith('Current titles')
    assert called==[('query','2026年10月新番 site:example.com'),('url','https://example.com/202610')]
    tool_observations=[json.loads(m['content']) for m in seen[-1] if m['role']=='tool']
    assert tool_observations[0]['query'].startswith('2026')
    assert tool_observations[1]['url'].endswith('/202610')
    assert research.outcome()['public_evidence']['sources'][0]['text']=='2026 fixture titles A and B'


def test_direct_url_keeps_pagination_and_find():
    requests=[]
    class Runtime:
        async def read_url_tool(self,turn,url,timeout,**kwargs):
            requests.append((url,kwargs))
            return SearchOutcome('ok',SearchIntent('search','unknown',''),SearchResponse(True,(Evidence('page',url,'later exact text'),)),None,'')
    r=owner(Runtime())
    result=json.loads(asyncio.run(r.execute('read_url',{'url':'https://example.com/202610','offset':8000,'find':'specific title'},20)))
    assert result['status']=='ok'
    assert requests==[('https://example.com/202610',{'offset':8000,'find':'specific title'})]


@pytest.mark.parametrize('name,args,error',[('web_search',{'query':''},'empty_query'),('read_url',{},'unknown_source'),('read_url',{'url':'http://127.0.0.1/'},'invalid_url')])
def test_not_executed_is_distinct_from_provider_empty(name,args,error):
    r=owner(SimpleNamespace())
    observation=json.loads(asyncio.run(r.execute(name,args,20)))
    assert observation['status']=='not_executed' and observation['error']==error
    assert provenance.from_outcome(r.outcome())=='not_executed'


def test_empty_result_and_read_error_do_not_erase_previous_success():
    class Runtime:
        async def search_tool(self,turn,query,timeout):
            response=SearchResponse(True,(Evidence('actual','https://example.com/','useful'),)) if query=='success' else SearchResponse(False,error_type='empty_results')
            return SearchOutcome('ok' if response.ok else 'failed',SearchIntent('search','unknown',query),response,None,'')
        async def read_url_tool(self,*args,**kwargs):return SearchOutcome('failed',SearchIntent('search','unknown',''),SearchResponse(False,error_type='http_error'),None,'')
    r=owner(Runtime())
    asyncio.run(r.execute('web_search',{'query':'success'},20))
    empty=json.loads(asyncio.run(r.execute('web_search',{'query':'no matching sources'},20)))
    failed=json.loads(asyncio.run(r.execute('read_url',{'url':'https://example.com/broken'},20)))
    assert empty['status']=='empty' and empty['error']=='empty_results'
    assert failed['status']=='failed' and failed['error']=='http_error'
    assert provenance.from_outcome(r.outcome())=='results_received'


def test_long_query_reaches_actual_provider_without_200_char_cutoff(monkeypatch):
    monkeypatch.setenv('TAVILY_TEST_KEY','synthetic')
    seen=[]
    def handle(request):
        seen.append(json.loads(request.content)['query'])
        return httpx.Response(200,json={'results':[]})
    provider=tavily.TavilyProvider(_config(),transport=httpx.MockTransport(handle))
    query='public animation comparisons '*20+'2026 site:example.com/202610'
    provider.search(SearchRequest(query, query_variant_id="native_model"))
    assert seen==[query]


def test_evidence_query_storage_reports_omission_without_empty_pop():
    from qq_hermes_bridge.search import evidence_capsule
    raw={'version':1,'queries':['public '+str(i)+' '+'x'*6000 for i in range(3)],'sources':[{'title':'fixture','url':'https://example.com/','text':'actual public excerpt','published_at':'','retrieved_at':1800000000,'truncated':False}]}
    normalized=evidence_capsule.normalize(raw)
    assert normalized['sources'] and normalized['omitted_queries']>0
    assert len(json.dumps(normalized,ensure_ascii=False))<=9000
    assert evidence_capsule.normalize(normalized)==normalized


def test_selected_query_preserves_public_numeric_terms_and_handles(monkeypatch):
    monkeypatch.setenv('TAVILY_TEST_KEY','synthetic')
    seen=[]
    query='600000 股票 @public_user site:example.com/202610'
    def handle(request):
        seen.append(json.loads(request.content)['query'])
        return httpx.Response(200,json={'results':[]})
    provider=tavily.TavilyProvider(_config(),transport=httpx.MockTransport(handle))
    from qq_hermes_bridge.search import policy
    from qq_hermes_bridge.search.runtime import SearchRuntime
    from dataclasses import replace
    from qq_hermes_bridge.search.stack import SearchV2Stack
    runtime=SearchRuntime(config=replace(_config(),enabled=True),v2_stack=SearchV2Stack(True,primary=provider))
    result=asyncio.run(runtime.search_tool(SearchTurn('', 'direct', datetime(2026,10,11)),policy.normalize_model_query(query),3))
    assert seen == [query]
    assert result.intent.subject == query

import asyncio
import json
from datetime import datetime

import httpx
import pytest

from qq_hermes_bridge import answer_agent, answer_tools, model_client, native_chat
from qq_hermes_bridge.search.contracts import Evidence, SearchIntent, SearchOutcome, SearchResponse, SearchTurn


def turn(text='', calls=(), *, tokens=50, truncated=False):
    msg = {'role': 'assistant', 'content': text}
    if calls:
        msg['tool_calls'] = [{'id': f'call_{i}', 'type': 'function', 'function': {'name': n, 'arguments': json.dumps(a)}} for i, (n, a) in enumerate(calls)]
        msg['reasoning_content'] = 'transient reasoning'
    return native_chat.Turn(True, msg, output_tokens=tokens, truncated=truncated)


def test_single_session_chains_tools_and_preserves_tool_roles():
    seen, executed = [], []
    replies = iter([turn(calls=[('web_search', {'query': 'invented public query'})]), turn(calls=[('read_url', {'source': 1})]), turn(calls=[('search_history', {'query': 'correction'})]), turn('完整结论\n\n比较与条件')])
    async def complete(session, *args):
        seen.append(json.loads(json.dumps(session)))
        return next(replies)
    async def execute(name, args, timeout):
        executed.append(name)
        return name + ': 成功资料'
    result = asyncio.run(answer_agent.run([{'role': 'user', 'content': 'test'}], tools=answer_agent.TOOLS,
        complete=complete, execute=execute, accept=bool, repair=lambda _: 'repair'))
    assert result.text == '完整结论\n\n比较与条件'
    assert executed == ['web_search', 'read_url', 'search_history']
    assert len([m for m in seen[-1] if m['role'] == 'tool']) == 3
    assert any(m.get('reasoning_content') == 'transient reasoning' for m in seen[-1])
    assert '完整结论' not in repr(result)


def test_invalid_arguments_cannot_override_group_or_tool_types():
    executed = []
    replies = iter([turn(calls=[('web_search', {'query': True}), ('search_history', {'query': 'a', 'group_id': 9}), ('read_url', {'source': True}), ('open_images', {'images': [True], 'question': 'x'})]), turn('answer')])
    async def complete(*args): return next(replies)
    async def execute(*args): executed.append(args); return 'bad'
    result = asyncio.run(answer_agent.run([], tools=answer_agent.TOOLS, complete=complete, execute=execute, accept=bool, repair=lambda _: 'repair'))
    assert result.text == 'answer' and not executed


def test_failure_and_guard_repair_keep_successful_observations():
    seen=[]
    replies=iter([turn(calls=[('web_search', {'query': 'invented public query'}), ('read_url', {'source': 1})]), turn('unsafe'), turn('safe')])
    async def complete(session, *args): seen.append(json.loads(json.dumps(session))); return next(replies)
    async def execute(name, *args):
        if name == 'read_url': raise RuntimeError('sensitive error')
        return 'valuable successful source'
    result=asyncio.run(answer_agent.run([], tools=answer_agent.TOOLS, complete=complete, execute=execute,
        accept=lambda t:t=='safe', repair=lambda _:'repair with existing evidence'))
    assert result.text=='safe'
    assert any('valuable successful' in m.get('content','') for m in seen[-1])
    assert all('sensitive error' not in m.get('content','') for m in seen[-1])
    assert seen[-1][-1]['content']=='repair with existing evidence'


def test_round_budget_reserves_final_call_and_partial_is_honest():
    allow=[]
    async def complete(session, tools, can_tools, *args):
        allow.append(can_tools)
        return turn(calls=[('web_search', {'query': 'invented public query'})]) if can_tools else turn('partial facts', truncated=True)
    async def execute(*args): return 'facts'
    result=asyncio.run(answer_agent.run([], tools=answer_agent.TOOLS, complete=complete, execute=execute,
        accept=bool, repair=lambda _:'repair', max_rounds=3))
    assert allow==[True, True, False]
    assert result.truncated and '未完整生成' in result.text


def test_direct_public_query_uses_model_selection_without_another_model():
    seen = []
    class Runtime:
        async def search_tool(self, turn, query, timeout):
            assert turn.group_key is None and turn.user_key is None
            seen.append(query)
            return SearchOutcome('ok', SearchIntent('search','unknown',''), SearchResponse(True,(Evidence('公开来源','https://www.python.org/','公开内容'),)),None,'')
    research=answer_tools.PublicResearch('去那个网站试试', SearchTurn('', 'direct', datetime(2026,10,10),group_key=999),search_runtime=Runtime())
    first=asyncio.run(research.execute('web_search',{'query':'2026年10月新番 site:youranimes.tw'},20))
    assert '公开内容' in first
    assert seen == ['2026年10月新番 site:youranimes.tw']
    assert research.outcome()['response'].results


def test_native_tool_only_response_and_private_reasoning():
    result=native_chat.parse_turn({'choices':[{'message':{'content':None,'reasoning_content':'hidden','tool_calls':[{'id':'a','type':'function','function':{'name':'web_search','arguments':'{}'}}]}}],'usage':{'completion_tokens':42}})
    assert result.ok and result.output_tokens==42 and result.message['content']==''
    assert 'hidden' not in repr(result)
    assert not native_chat.parse_turn({'choices':[{'message':{'reasoning_content':'hidden'}}]}).ok


def test_native_http_carries_transcript_and_budget(monkeypatch):
    monkeypatch.setenv('NATIVE_TEST_KEY','synthetic')
    seen=[]
    def handler(request):
        body=json.loads(request.content);seen.append(body)
        return httpx.Response(200,json={'choices':[{'message':{'content':'done'}}]})
    result=asyncio.run(native_chat.complete([{'role':'tool','tool_call_id':'a','content':'observed'}], answer_agent.TOOLS,
        config=model_client.OpenAICompatibleTextConfig('https://api.deepseek.com/v1','deepseek-flash','NATIVE_TEST_KEY',2,3000,8192,'low'),
        transport=httpx.MockTransport(handler),allow_tools=False))
    assert result.ok
    assert seen[0]['messages'][0]['role']=='tool'
    assert seen[0]['tool_choice']=='none' and seen[0]['thinking']=={'type':'enabled'}
    assert seen[0]['max_tokens']==8192


def test_runtime_native_route_uses_one_conversation_and_sends_once(monkeypatch):
    from test_direct_reply_inflight import configure_bridge, load_bridge_module, make_at_event
    bridge=load_bridge_module();configure_bridge(bridge)
    monkeypatch.setattr(bridge,'DIRECT_ANSWER_AGENT_ENABLED',True)
    monkeypatch.setattr(bridge,'NATURALNESS_GUARD_ENABLED',False)
    monkeypatch.setattr(bridge,'PUNCTUATION_STYLE_ENABLED',False)
    monkeypatch.setattr(bridge,'direct_text_http_config_for_group',lambda *a,**k:{'model':'synthetic','base_url':'https://invalid.test','api_key_env':'NATIVE_TEST_KEY'})
    calls=[];sent=[]
    async def complete(session, schemas, **kwargs):
        calls.append(session)
        return turn('结论明确。\n\n原因与必要条件完整。')
    async def legacy(*a): raise AssertionError('legacy planner should not run')
    async def send(group_id,message): sent.append(message);return {'status':'ok','retcode':0}
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    monkeypatch.setattr(bridge,'orchestrate_direct_search',legacy)
    monkeypatch.setattr(bridge,'orchestrate_direct_memory',legacy)
    monkeypatch.setattr(bridge,'review_direct_images',legacy)
    monkeypatch.setattr(bridge,'send_group_msg',send)
    event=make_at_event(text='Esti 解释',message_id=9765)
    result=asyncio.run(bridge.process_direct_reply_intent(975688631,{'event':event,'user_text':'解释','trigger':'at'}))
    assert result['replied'] and len(calls)==1 and len(sent)==1
    assert '结论明确。\n\n原因与必要条件完整。' in sent[0]

def test_native_runtime_memory_owner_remains_bound_to_current_group(monkeypatch):
    from types import SimpleNamespace
    from test_direct_reply_inflight import configure_bridge, load_bridge_module, make_at_event
    bridge=load_bridge_module();configure_bridge(bridge)
    monkeypatch.setattr(bridge,'direct_text_http_config_for_group',lambda *a,**k:{'model':'synthetic','base_url':'https://invalid.test','api_key_env':'NATIVE_TEST_KEY'})
    monkeypatch.setattr(bridge,'EPISODIC_MEMORY_SETTINGS',SimpleNamespace(prompt_enabled=True,model_recall_enabled=True,permits=lambda gid:gid==975688631))
    monkeypatch.setattr(bridge,'NATURALNESS_GUARD_ENABLED',False)
    repository=object();bound=[];actions=[]
    service=SimpleNamespace(repository_for_group=lambda gid:bound.append(gid) or repository,opaque_key=lambda *a:'opaque')
    monkeypatch.setattr(bridge,'episodic_memory_service_runtime',lambda:service)
    monkeypatch.setattr(bridge,'image_memory_store',lambda gid:None)
    class Owner:
        def __init__(self,repo,*args,**kwargs):assert repo is repository
        def execute(self,action):actions.append(action);return 'invented local fact'
    monkeypatch.setattr(bridge.memory_tools,'MemoryTools',Owner)
    replies=iter([turn(calls=[('search_history',{'query':'fixture'})]),turn('本群原话说明了条件。')])
    async def complete(*args,**kwargs):return next(replies)
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    event=make_at_event(text='test')
    generated,_=asyncio.run(bridge.generate_direct_agent_reply('test',975688631,event,{},'test'))
    assert generated['ok'] and bound==[975688631] and actions==[{'action':'search_history','query':'fixture'}]

@pytest.mark.parametrize('fallback_url,expected_models',[
    ('https://api.deepseek.com/v1',['first','first','second']),
    ('https://other.example/v1',['first','first','second']),
    ('http://127.0.0.1:18890/v1',['first','first','second']),
])
@pytest.mark.parametrize('primary_url',['https://api.deepseek.com/v1','http://127.0.0.1:18890/v1'])
@pytest.mark.parametrize('failure_reason',['timeout','http_status'])
def test_native_fallback_keeps_observations_with_configured_destination(monkeypatch,fallback_url,expected_models,primary_url,failure_reason):
    from test_direct_reply_inflight import configure_bridge,load_bridge_module,make_at_event
    from dataclasses import replace
    bridge=load_bridge_module();configure_bridge(bridge)
    monkeypatch.setattr(bridge,'direct_text_http_config_for_group',lambda *a,**k:{'model':'first','provider':'custom','base_url':primary_url,'api_key_env':'NATIVE_TEST_KEY'})
    monkeypatch.setattr(bridge,'fallback_text_http_config',lambda:{'model':'second','provider':'custom','base_url':fallback_url,'api_key_env':'NATIVE_TEST_KEY'})
    monkeypatch.setattr(bridge,'model_fallback_available',lambda *a,**k:True)
    monkeypatch.setattr(bridge,'NATURALNESS_GUARD_ENABLED',False)
    calls=[]
    replies=iter([turn(calls=[('web_search',{'query':'invented public query'})]),native_chat.Turn(False,reason=failure_reason),turn('利用先前证据完成回答。')])
    async def complete(session,*args,**kwargs):
        calls.append((kwargs['config'].model,json.loads(json.dumps(session))))
        return next(replies)
    async def public_execute(*args,**kwargs):return 'successful public fixture'
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    monkeypatch.setattr(bridge.answer_tools.PublicResearch,'execute',public_execute)
    monkeypatch.setattr(bridge,'WEB_SEARCH_CONFIG',replace(bridge.WEB_SEARCH_CONFIG,enabled=True))
    event=make_at_event(text='test')
    generated,_=asyncio.run(bridge.generate_direct_agent_reply('test',975688631,event,{},'test'))
    assert [c[0] for c in calls]==expected_models
    assert generated['ok'] and calls[1][1]==calls[2][1]
    assert generated['_answer_model_phase']=='fallback'
    assert any(m.get('content')=='successful public fixture' for m in calls[-1][1])


@pytest.mark.parametrize('enabled,configured,primary_ok,models',[
    (False,True,False,['first']),
    (True,False,False,['first']),
    (True,True,True,['first']),
    (True,True,False,['first','second']),
])
def test_native_fallback_switch_missing_config_success_and_exhaustion(monkeypatch,enabled,configured,primary_ok,models):
    from test_direct_reply_inflight import configure_bridge,load_bridge_module,make_at_event
    bridge=load_bridge_module();configure_bridge(bridge)
    monkeypatch.setattr(bridge,'direct_text_http_config_for_group',lambda *a,**k:{'model':'first','provider':'custom','base_url':'https://primary.example/v1','api_key_env':'SYNTHETIC'})
    monkeypatch.setattr(bridge,'fallback_text_http_config',lambda: {'model':'second','provider':'custom','base_url':'https://backup.example/v1','api_key_env':'SYNTHETIC'} if configured else None)
    monkeypatch.setattr(bridge,'MODEL_FALLBACK_ENABLED',enabled)
    monkeypatch.setattr(bridge,'FALLBACK_MODEL','second')
    monkeypatch.setattr(bridge,'NATURALNESS_GUARD_ENABLED',False)
    seen=[]
    async def complete(*args,**kwargs):
        seen.append(kwargs['config'].model)
        return turn('好呀。') if primary_ok else native_chat.Turn(False,reason='http_status')
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    generated,_=asyncio.run(bridge.generate_direct_agent_reply('test',975688631,make_at_event(text='test'),{},'test'))
    assert seen==models
    assert generated['ok'] is primary_ok
    if not primary_ok:
        assert generated['generation_failed'] and generated['reason']=='http_status'

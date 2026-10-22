import asyncio
import json
from dataclasses import replace
import time

import httpx

from qq_hermes_bridge import context_store, page_fetch, prompt_service, search_config, transcript_prompt
from qq_hermes_bridge.search import contracts, rendering
from test_dialogue_memory_context_repair import request
from test_page_fetch_module import public_resolver


def test_readable_order_pagination_recovers_late_detail_and_long_paragraph():
    html='<script>ignore me</script><div>Header visible</div>'+''.join(f'<p>Paragraph {i:04d}: '+'visible text '*6+'</p>' for i in range(600))+'<div>FINAL_CONDITION keep late requirement</div>'
    subject=page_fetch.SafePageFetcher(page_fetch.PageFetchConfig(enabled=True,max_excerpt_chars=8000),transport=httpx.MockTransport(lambda req:httpx.Response(200,headers={'content-type':'text/html'},text=html)),resolver=public_resolver)
    parts=[];offset=0
    for _ in range(15):
        result=subject.fetch('https://public.example/document','irrelevant',deadline=time.monotonic()+2,readable=True,offset=offset)
        assert result.ok and len(result.excerpt)<=8000
        parts.append(result.excerpt)
        if result.next_offset is None:break
        assert result.next_offset>offset
        offset=result.next_offset
    text=''.join(parts)
    assert 'ignore me' not in text
    assert text.index('Paragraph 0001')<text.index('Paragraph 0599')<text.index('FINAL_CONDITION')
    assert not result.truncated and result.next_offset is None
    assert len(text)==result.total_chars
    body,cut=page_fetch.extract_readable_text('<p>'+'a'*6000+'END</p>')
    assert body.endswith('END') and len(body)==6003 and not cut


def test_all_excerpt_capacity_layers_allow_eight_thousand(monkeypatch):
    monkeypatch.setenv('WEB_SEARCH_PAGE_FETCH_MAX_EXCERPT_CHARS','8000')
    config=search_config.load_search_config()
    assert config.page_fetch_max_excerpt_chars==8000
    assert page_fetch.normalized_page_fetch_config(page_fetch.PageFetchConfig(max_excerpt_chars=8000)).max_excerpt_chars==8000
    body='visible data '*500+'LATE_PAGE_MARKER'
    evidence=contracts.Evidence('public','https://public.example/document','short',page_verification=contracts.PageVerification('verified',body))
    assert evidence.page_verification.excerpt.endswith('LATE_PAGE_MARKER')
    rendered=rendering.render_evidence(contracts.SearchResponse(True,(evidence,)),max_chars=9000)
    assert 'LATE_PAGE_MARKER' in rendered and rendered.endswith('<<<外部搜索证据结束>>>')


def test_current_long_question_quote_and_ninety_turns_survive_transcript():
    base=request(48000)
    sections=[]
    for section in base.sections:
        if section.key=='current_message':section=replace(section,body=section.body+'\n'+('问题背景 '*850)+'FINAL_QUESTION_REQUIREMENT')
        if section.key=='quoted_context':section=replace(section,body=section.body+'\n'+('引用正文 '*800)+'FINAL_QUOTE_CONDITION')
        sections.append(section)
    rendered=transcript_prompt.render(replace(base,sections=sections),tuple(transcript_prompt.TranscriptTurn(f'成员{i}',f'历史线索_{i}') for i in range(90)))
    assert '历史线索_0' in rendered.compatibility_text and '历史线索_89' in rendered.compatibility_text
    assert 'FINAL_QUESTION_REQUIREMENT' in rendered.messages[-1].content
    assert 'FINAL_QUOTE_CONDITION' in rendered.compatibility_text
    assert len(rendered.compatibility_text)<=48000


def test_oversized_stored_and_current_text_keep_tail_conditions(monkeypatch):
    from test_direct_reply_inflight import configure_bridge,load_bridge_module,make_at_event
    bridge=load_bridge_module();configure_bridge(bridge)
    monkeypatch.setattr(bridge,'CONTEXT_MAX_CHARS_PER_MESSAGE',4000)
    monkeypatch.setattr(bridge,'MAX_PROMPT_CHARS',12000)
    monkeypatch.setattr(bridge,'DIRECT_PROMPT_TOTAL_BUDGET_CHARS',48000)
    monkeypatch.setattr(bridge,'PROMPT_RENDERER','transcript_v1')
    text='START_SETUP '+('detailed conditions '*1000)+' FINAL_USER_REQUIREMENT'
    event=make_at_event(text=text)
    item=bridge.remember_message(event)
    assert item['text'].startswith('START_SETUP') and item['text'].endswith('FINAL_USER_REQUIREMENT')
    assert len(item['text'])<=4000 and '省略' in item['text']
    prompt=bridge.build_prompt(event,text)
    assert 'FINAL_USER_REQUIREMENT' in prompt.messages[-1].content
    assert '省略' in prompt.messages[-1].content
    assert context_store.make_bot_reply_item(text,bot_id='fixture',max_chars=4000)['text'].endswith('FINAL_USER_REQUIREMENT')


def test_readable_mode_retains_ssrf_and_download_truncation():
    called=[]
    subject=page_fetch.SafePageFetcher(page_fetch.PageFetchConfig(enabled=True,max_bytes=32768),transport=httpx.MockTransport(lambda req:called.append(req) or httpx.Response(200,headers={'content-type':'text/html'},text='<div>'+('readable '*10000)+'</div>')),resolver=public_resolver)
    assert not subject.fetch('http://127.0.0.1/private','',deadline=time.monotonic()+2,readable=True).ok
    assert not called
    result=subject.fetch('https://public.example/document','',deadline=time.monotonic()+2,readable=True,allow_truncated=True)
    assert result.ok and result.truncated and result.excerpt and result.next_offset is not None
    assert not subject.fetch('https://public.example/document','',deadline=time.monotonic()+2,readable=True,offset=True).ok

def test_long_public_page_locator_uses_local_match_only():
    requests=[]
    html='<div>'+('public preface '*2000)+'</div><p>PurePath.full_match FINAL_PUBLIC_RULE</p>'
    def respond(req):requests.append(str(req.url));return httpx.Response(200,headers={'content-type':'text/html'},text=html)
    subject=page_fetch.SafePageFetcher(page_fetch.PageFetchConfig(enabled=True,max_excerpt_chars=8000),transport=httpx.MockTransport(respond),resolver=public_resolver)
    result=subject.fetch('https://public.example/document','',deadline=time.monotonic()+2,readable=True,find='PurePath.full_match')
    assert result.ok and result.match_found and result.offset>20000 and 'FINAL_PUBLIC_RULE' in result.excerpt
    assert requests==['https://public.example/document']
    absent=subject.fetch('https://public.example/document','',deadline=time.monotonic()+2,readable=True,find='private-query-not-present')
    assert absent.match_found is False and absent.excerpt
    assert all('private-query' not in req for req in requests)

def test_visible_direct_truncation_is_honest_and_bounded(monkeypatch):
    from test_direct_reply_inflight import configure_bridge,load_bridge_module
    bridge=load_bridge_module();configure_bridge(bridge)
    monkeypatch.setattr(bridge,'DIRECT_MAX_OUTPUT_CHARS',300)
    monkeypatch.setattr(bridge,'PUNCTUATION_STYLE_ENABLED',False)
    result=bridge.finalize_direct_reply('核心结论。\n\n'+'必要解释。'*100)
    assert result.startswith('核心结论。\n\n') and len(result)<=300
    assert '后文因长度上限省略' in result

def test_history_late_match_reaches_answer_with_owner_and_effective_deletion(tmp_path, monkeypatch):
    from test_memory_tools import setup_store,add_turn
    from qq_hermes_bridge import speaker_identity
    service,archive,repo,owner=setup_store(tmp_path)
    candidate=service.candidate
    monkeypatch.setattr(service, "candidate", lambda **kw: candidate(**{**kw, "text": kw["text"][-1100:]}))
    text='原始讨论背景。'*1000+'LATE_HISTORY_RULE：更正后必须先确认运输温度，不能仅凭包装判断。'
    stored=add_turn(service,archive,repo,text=text)
    result=owner.execute({'action':'search_history','query':'LATE_HISTORY_RULE'})
    assert 'LATE_HISTORY_RULE' in result and '先确认运输温度' in result
    entry = json.loads(result)['results'][0]
    assert entry['account'] == speaker_identity.account_label(stored.speaker_key)
    assert entry['author'] == '虚构甲' and entry['excerpt']
    assert '…' in result and len(result)<=12000
    repo.delete_episode('episode-a')
    assert 'LATE_HISTORY_RULE' not in owner.execute({'action':'search_history','query':'LATE_HISTORY_RULE'})


def test_history_multiple_long_hits_do_not_cut_attribution_or_budget(tmp_path, monkeypatch):
    from test_memory_tools import setup_store,add_turn
    from qq_hermes_bridge import speaker_identity
    service,archive,repo,owner=setup_store(tmp_path)
    candidate=service.candidate
    monkeypatch.setattr(service, "candidate", lambda **kw: candidate(**{**kw, "text": kw["text"][-1100:]}))
    for i in range(8):stored=add_turn(service,archive,repo,text='MATCH_PHRASE '+('合成历史说明。'*800)+str(i),mid=i+1,name=f'合成人物{i}',episode=f'episode-{i}')
    result=owner.execute({'action':'search_history','query':'MATCH_PHRASE'})
    entries = json.loads(result)['results']
    assert len(result)<=12000 and len(entries) == 8
    assert all(entry['excerpt'] and '…' in entry['text'] for entry in entries)
    assert all(entry['account'] == speaker_identity.account_label(stored.speaker_key) for entry in entries)
    assert {entry['author'] for entry in entries} == {f'合成人物{i}' for i in range(8)}

def test_long_model_query_keeps_final_requirements_without_projection():
    from datetime import datetime
    from qq_hermes_bridge import answer_tools
    from qq_hermes_bridge.search.contracts import SearchTurn,SearchOutcome,SearchIntent,SearchResponse
    captured=[]
    class Runtime:
        async def search_tool(self,turn,query,timeout):
            captured.append(query)
            return SearchOutcome('failed',SearchIntent('search','unknown',query),SearchResponse(False,error_type='empty_results'),None,'')
    question='[CQ:at,qq=123456789] '+('公开问题背景。'*1500)+' FINAL_PUBLIC_REQUIREMENT'
    owner=answer_tools.PublicResearch(question,SearchTurn('','direct',datetime.now()),search_runtime=Runtime())
    query='600000 '+('检索背景 '*120)+'FINAL_PUBLIC_REQUIREMENT'
    asyncio.run(owner.execute('web_search',{'query':query},20))
    assert captured==[query]
    assert len(owner.question)<=12000


def test_native_entry_does_not_send_two_hundred_character_subject_as_full_question(monkeypatch):
    from test_direct_reply_inflight import configure_bridge,load_bridge_module,make_at_event
    bridge=load_bridge_module();configure_bridge(bridge)
    monkeypatch.setattr(bridge,'DIRECT_ANSWER_AGENT_ENABLED',True)
    monkeypatch.setattr(bridge,'WEB_SEARCH_MODEL_PLANNER_ENABLED',False)
    seen=[]
    async def generate(prompt,group,event,queued,question,**kwargs):
        seen.append(question);return {'ok':True,'generation_failed':False,'reply':'完整回答。'},{}
    async def send(*args):return {'status':'ok','retcode':0}
    monkeypatch.setattr(bridge,'generate_direct_agent_reply',generate)
    monkeypatch.setattr(bridge,'send_group_msg',send)
    question=('公开提问背景。'*500)+' FINAL_PUBLIC_REQUIREMENT'
    event=make_at_event(text=question,message_id=867)
    result=asyncio.run(bridge.process_direct_reply_intent(975688631,{'event':event,'user_text':question,'trigger':'at'}))
    assert result['replied'] and seen==[question]

def test_question_and_query_truncation_cannot_hide_credential_label():
    import json
    from datetime import datetime
    from qq_hermes_bridge import answer_tools
    from qq_hermes_bridge.search.contracts import SearchTurn
    calls=[]
    class Runtime:
        async def search_tool(self,*args):calls.append(args)
    question=('公开背景。'*1800)+'password='+('opaque'*1000)+('结束。'*300)
    owner=answer_tools.PublicResearch(question,SearchTurn('','direct',datetime.now()),search_runtime=Runtime())
    observation=json.loads(asyncio.run(owner.execute('web_search',{'query':question},20)))
    assert not calls and not owner.question
    assert observation['status']=='not_executed' and observation['error']=='credential_in_query'

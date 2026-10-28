"""Owner isolation and deletion using only invented sources and temporary stores."""
import asyncio
from datetime import datetime
import json
from types import SimpleNamespace

import pytest

from qq_hermes_bridge import answer_tools, shared_messages, source_lifetime, subagent_tools
from qq_hermes_bridge.search.contracts import Evidence, SearchIntent, SearchOutcome, SearchResponse, SearchTurn
from qq_hermes_bridge.background_facts_repository import BackgroundFactRepository
from qq_hermes_bridge.episodic_memory_repository import EpisodicMemoryRepository
from test_memory_assertions import assertion, batch, commit


def test_web_source_one_is_bound_to_each_owner_not_parent():
    class Runtime:
        async def search_tool(self,turn,query,timeout):
            return SearchOutcome('ok',SearchIntent('search','unknown',''),
                SearchResponse(True,(Evidence(query,'https://example.org/'+query,'body-'+query),)),None,'')
    runtime=Runtime(); clock=SearchTurn('', 'direct',datetime(2026,10,28))
    parent=answer_tools.PublicResearch('',clock,search_runtime=runtime,group_id=101)
    def child():
        return subagent_tools.session(task='',names=['web_search','read_evidence'],turn=clock,group_id=101,
            search_runtime=runtime,memory_factory=lambda:pytest.fail('no memory'),
            shared_factory=lambda:pytest.fail('no shares'),permitted=lambda _:True)
    a,b=child(),child()
    async def scenario():
        await parent.execute('web_search',{'query':'parent'},1)
        await a.execute('web_search',{'query':'alpha'},1)
        await b.execute('web_search',{'query':'beta'},1)
        return [await owner.execute('read_evidence',{'source':1},1) for owner in (parent,a,b)]
    results=asyncio.run(scenario())
    assert all(expected in raw for expected,raw in zip(('body-parent','body-alpha','body-beta'),results))
    assert 'body-beta' not in results[1] and 'body-parent' not in results[1]


def test_memory_cursors_local_and_permission_revoked_after_thread(tmp_path):
    created=[]; permitted=[True]
    repo=SimpleNamespace(database_path=tmp_path/'episode.sqlite3')
    class Owner:
        def __init__(self):self.repository=repo;self.fact_repository=None;self.counter=0;created.append(self)
        def execute(self,args):
            self.counter+=1
            return json.dumps({'episode':'e1','cursor':'c1','owner':created.index(self),'calls':self.counter})
    def child():
        return subagent_tools.session(task='task',names=['recall_events','search_history'],
            turn=SearchTurn('','direct',datetime(2026,10,28)),group_id=101,search_runtime=None,
            memory_factory=Owner,shared_factory=lambda:None,permitted=lambda _:permitted[0])
    a,b=child(),child()
    async def scenario():
        first=await a.execute('recall_events',{},1)
        second=await b.execute('recall_events',{},1)
        permitted[0]=False
        with pytest.raises(ValueError):await a.execute('search_history',{'cursor':'c1'},1)
        return first,second
    first,second=asyncio.run(scenario())
    assert json.loads(first)['owner']==0 and json.loads(second)['owner']==1
    assert len(created)==2 and all(owner.counter==1 for owner in created)
    assert not a.available() and not b.available()


def test_shared_text_owner_preserves_inner_authors_without_parent_image_mutation():
    payload=json.dumps([{'type':'node','data':{'user_id':222,'nickname':'内层作者','content':[{'type':'text','data':{'text':'引文中的你不是分享者'}}]}}])
    record=shared_messages.SharedRecord(101,'分享者：外层作者','51',payload)
    owners=[]
    async def no_network(*a):pytest.fail('inline source needs no RPC')
    def shared():
        owner=shared_messages.SharedMessages((record,),group_id=101,fetch_forward=no_network)
        owners.append(owner);return owner
    child=subagent_tools.session(task='归属分析',names=['read_shared_message'],
        turn=SearchTurn('','direct',datetime(2026,10,28)),group_id=101,search_runtime=None,
        memory_factory=lambda:pytest.fail('no memory'),shared_factory=shared,permitted=lambda _:True)
    result=json.loads(asyncio.run(child.execute('read_shared_message',{'record':1},1)))
    assert result['source']=='分享者：外层作者'
    assert '内层作者' in result['text'] and '不是当前分享者' in result['attribution']
    assert len(owners)==1 and owners[0].image_text is None


@pytest.mark.parametrize('method,args',[
    ('delete_fact',('missing',)),('delete_subject',('someone',)),('set_enabled',('missing',False)),
    ('delete_assertions',()),('reset',()),
])
def test_fact_mutations_revoke_existing_read_leases_even_via_another_instance(tmp_path,method,args):
    first=BackgroundFactRepository(tmp_path/'101');first.initialize_assertions()
    lease=source_lifetime.watch(first.database_path)
    second=BackgroundFactRepository(tmp_path/'101')
    getattr(second,method)(*args)
    assert not lease()


@pytest.mark.parametrize('method,args',[
    ('delete_item',('missing',)),('delete_episode',('missing',)),('delete_participant',('someone',)),
    ('set_enabled',('missing',False)),('reset',()),
])
def test_episode_mutations_revoke_leases(tmp_path,method,args):
    repo=EpisodicMemoryRepository(tmp_path/'101',group_id=101)
    repo.rebuild_tokens()
    lease=source_lifetime.watch(repo.database_path)
    getattr(repo,method)(*args)
    assert not lease()


def test_actual_assertion_delete_invalidates_completed_task_and_selected_memory(tmp_path):
    from qq_hermes_bridge.subagent_context import Task
    repo=BackgroundFactRepository(tmp_path/'123');repo.initialize_assertions()
    commit(repo,batch(assertion()))
    rows=repo.query_assertions()
    assert rows
    lease=source_lifetime.watch(repo.database_path)
    task=Task('t1',lease,status='completed',report={'summary':'derived conclusion'})
    task.capture('query_facts',json.dumps(rows),lease)
    repo.delete_assertions(subject='member-one')
    assert not repo.query_assertions()
    result=json.loads(task.read('report',None,0,2400))
    assert result['status']=='cancelled' and not task.report and not task.evidence


def test_real_history_file_removed_after_worker_read_invalidates_snapshot(tmp_path):
    from test_history_query import setup, add
    archive,_,_,memory=setup(tmp_path)
    add(archive,'约定下午两点，尚未进入摘要。')
    child=subagent_tools.session(task='查原话',names=['search_history'],
        turn=SearchTurn('','direct',datetime(2026,10,28)),group_id=101,search_runtime=None,
        memory_factory=lambda:memory,shared_factory=lambda:None,permitted=lambda _:True)
    result=json.loads(asyncio.run(child.execute('search_history',{'query':'约定'},1)))
    assert result['results'] and child.available()
    path=next((tmp_path/'archive'/'101').glob('*/*.jsonl'))
    original=path.read_bytes();path.unlink();path.write_bytes(original)
    assert not child.available()

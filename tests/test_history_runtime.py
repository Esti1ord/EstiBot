"""Exercise the native answer/runtime/archive chain without real QQ sends."""
import asyncio
import json
from types import SimpleNamespace

from qq_hermes_bridge import history_query
from test_answer_agent import turn
from test_direct_reply_inflight import configure_bridge, load_bridge_module, make_at_event
from test_history_query import add, setup


def test_native_model_search_then_reads_context_with_real_history_owner(tmp_path, monkeypatch):
    bridge=load_bridge_module();configure_bridge(bridge)
    gid=975688631
    archive,service,repo,_=setup(tmp_path,group=gid)
    add(archive,'未进入记忆的内容：先去东门',group=gid,when=history_query.time.time()-120)
    add(archive,'更正为北门',group=gid,mid=2,when=history_query.time.time()-100)
    monkeypatch.setattr(bridge,'CHAT_ARCHIVE_CONFIG',archive.config)
    monkeypatch.setattr(bridge,'CHAT_ARCHIVE_SERVICE',archive)
    monkeypatch.setattr(bridge,'BOT_QQ','999')
    monkeypatch.setattr(bridge,'episodic_memory_service_runtime',lambda:service)
    monkeypatch.setattr(bridge,'image_memory_store',lambda gid:None)
    monkeypatch.setattr(bridge,'direct_text_http_config_for_group',lambda *a,**kw:{'model':'fixture','base_url':'https://invalid.test','api_key_env':'NATIVE_TEST_KEY'})
    monkeypatch.setattr(bridge,'EPISODIC_MEMORY_SETTINGS',SimpleNamespace(prompt_enabled=True,model_recall_enabled=True,permits=lambda group:True))
    monkeypatch.setattr(bridge,'NATURALNESS_GUARD_ENABLED',False)
    rounds=[]
    async def complete(messages,tools,**kwargs):
        rounds.append(messages.copy())
        assert {'search_history','query_history'}<={t['function']['name'] for t in tools}
        if len(rounds)==1:return turn(calls=[('search_history',{'query':'东门'})])
        if len(rounds)==2:
            result=json.loads(messages[-1]['content'])
            return turn(calls=[('query_history',{'message':result['results'][0]['message'],'mode':'context','after_count':2})])
        result=json.loads(messages[-1]['content'])
        assert any('更正为北门' in r['text'] for r in result['results'])
        return turn('后来更正了，去北门。')
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    def no_send(*args,**kwargs):raise AssertionError('generation test must not send')
    monkeypatch.setattr(bridge,'send_group_msg',no_send)
    result,_=asyncio.run(bridge.generate_direct_agent_reply('当前问题',gid,make_at_event(text='之前约在哪个门？'),{},'之前约在哪个门？'))
    assert result['ok'] and len(rounds)==3
    assert result['reply']=='后来更正了，去北门。'


def test_native_query_history_rechecks_global_switch_before_execution(monkeypatch):
    bridge=load_bridge_module();configure_bridge(bridge)
    monkeypatch.setattr(bridge,'direct_text_http_config_for_group',lambda *a,**kw:{'model':'fixture','base_url':'https://invalid.test','api_key_env':'NATIVE_TEST_KEY'})
    enabled=SimpleNamespace(prompt_enabled=True,model_recall_enabled=True,permits=lambda gid:True)
    monkeypatch.setattr(bridge,'EPISODIC_MEMORY_SETTINGS',enabled)
    monkeypatch.setattr(bridge,'NATURALNESS_GUARD_ENABLED',False)
    def no_owner():raise AssertionError('disabled retrieval must not initialize owner')
    monkeypatch.setattr(bridge,'episodic_memory_service_runtime',no_owner)
    calls=[]
    async def complete(messages,tools,**kwargs):
        calls.append(messages.copy())
        if len(calls)==1:
            enabled.model_recall_enabled=False
            return turn(calls=[('query_history',{'mode':'stats'})])
        assert '未启用' in messages[-1]['content']
        return turn('这次原文暂时读不了。')
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    result,_=asyncio.run(bridge.generate_direct_agent_reply('test',975688631,make_at_event(text='test'),{},'test'))
    assert result['ok'] and len(calls)==2


def test_background_index_coalesces_and_does_not_block_archive(tmp_path,monkeypatch):
    bridge=load_bridge_module()
    archive,_,_,_=setup(tmp_path)
    monkeypatch.setattr(bridge,'CHAT_ARCHIVE_CONFIG',archive.config)
    monkeypatch.setattr(bridge,'CHAT_ARCHIVE_SERVICE',archive)
    counts=[]
    def update(index):counts.append(index.group_id);return {'status':'ok'}
    monkeypatch.setattr(bridge.history_query.HistoryIndex,'update',update)
    async def run():
        for i in range(20):bridge.schedule_history_index(101)
        assert len(bridge._history_index_tasks)==1 and counts==[]
        await asyncio.gather(*bridge._history_index_tasks.values())
        assert counts==[101] and not bridge._history_index_tasks
    asyncio.run(run())

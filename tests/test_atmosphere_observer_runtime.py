"""Observer integration uses invented local context and mocked provider/send I/O."""
import asyncio
import json

from qq_hermes_bridge import atmosphere_observer as ao, native_chat, reply_trace
from test_direct_reply_inflight import load_bridge_module, make_at_event


def configure(monkeypatch, tmp_path):
    bridge = load_bridge_module()
    monkeypatch.setattr(bridge, 'ATMOSPHERE_SETTINGS', ao.Settings(enabled=True, interval_seconds=.001))
    monkeypatch.setattr(bridge, '_atmosphere_observer', None)
    monkeypatch.setattr(bridge, '_recent_messages_by_group', {})
    monkeypatch.setattr(bridge, 'CONTEXT_PERSIST_ENABLED', False)
    monkeypatch.setattr(bridge, 'group_access_enabled', lambda g: g in (101,102))
    monkeypatch.setattr(bridge, 'normal_chat_persona_bundle_for_prompt', lambda g: f'虚构角色{g}')
    monkeypatch.setattr(bridge, 'collect_self_learning_sample_for_item', lambda *a,**kw: None)
    monkeypatch.setattr(bridge, 'schedule_style_learning_for_item', lambda *a,**kw: None)
    monkeypatch.setattr(bridge, 'mark_repeated_bot_wording_for_human_message', lambda *a: None)
    monkeypatch.setattr(bridge, 'REPLY_TRACE_STORE', reply_trace.Store(reply_trace.Config(True, tmp_path)))
    async def forbidden(*args, **kwargs):
        raise AssertionError('observer must never send QQ messages')
    monkeypatch.setattr(bridge, 'send_group_msg', forbidden)
    return bridge


def test_real_remember_hook_is_group_local_and_records_without_sending(monkeypatch,tmp_path):
    bridge=configure(monkeypatch,tmp_path)
    seen=[]
    async def complete(messages,tools,**kwargs):
        data=json.loads(messages[-1]['content']); seen.append((messages[0]['content'],data))
        return native_chat.Turn(True, {'content':json.dumps(dict(
            note='虚构理解', urge=75, anchor=data['messages'][-1]['ref'], point='接一句。'))})
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    async def scenario():
        for group,text in ((101,'甲群独有'),(102,'乙群独有')):
            event=make_at_event(text=text,group_id=group,message_id=group)
            event['message'].insert(0,{'type':'reply','data':{'id':'old','qq':'222','text':'乙的引用原话'}})
            bridge.remember_message(event)
        observer=bridge.atmosphere_runtime()
        await asyncio.gather(*(s.task for s in observer.states.values()))
        assert len(seen)==2
        for role,data in seen:
            assert len(data['messages'])==1
            assert data['messages'][0]['real_at_bot']
            group = 101 if '101' in role else 102
            accounts = bridge.account_roster_for_event({'message_type':'group', 'group_id':group})
            assert data['messages'][0]['quote']['author']==accounts.label('222')
            assert data['messages'][0]['reply_to']=='old'
            if '101' in role: assert data['messages'][0]['text'].endswith('甲群独有')
            else: assert data['messages'][0]['text'].endswith('乙群独有')
        assert observer.status(101)['observations']==2
        for group in (101,102):
            records=list(bridge.REPLY_TRACE_STORE._records(group))
            assert len(records)==1 and records[0]['stage']=='atmosphere_observation'
            assert records[0]['data']['candidate']
            assert records[0]['data']['input_profile'] == 'transcript_sources_v1'
        await observer.close()
    asyncio.run(scenario())


def test_blocked_private_bot_and_pending_do_not_trigger_observation(monkeypatch,tmp_path):
    bridge=configure(monkeypatch,tmp_path)
    monkeypatch.setattr(bridge,'sender_access_permitted',lambda e:e.get('user_id')!=333)
    private=make_at_event(group_id=101);private['message_type']='private'
    assert bridge.remember_message(private) is None
    assert bridge.remember_message(make_at_event(group_id=101,user_id=333)) is None
    async def scenario():
        bridge.remember_message(make_at_event(group_id=101,user_id=bridge.BOT_QQ,self_id=bridge.BOT_QQ))
        bridge.remember_bot_pending_reply(101,'未发送',pending_id='test')
        assert bridge._atmosphere_observer is None
        bridge.recent_messages_for_group(101).append(dict(user_id=333,text='屏蔽内容'))
        _,rows,_=bridge.atmosphere_snapshot(101)
        assert all('屏蔽内容' not in r['text'] and '未发送' not in r['text'] for r in rows)
    asyncio.run(scenario())


def test_recall_hook_cancels_inflight_and_clears_existing_trace(monkeypatch,tmp_path):
    bridge=configure(monkeypatch,tmp_path)
    entered=asyncio.Event()
    async def complete(*args,**kwargs):
        entered.set()
        await asyncio.Event().wait()
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    async def scenario():
        bridge.remember_message(make_at_event(group_id=101,message_id=44))
        observer=bridge.atmosphere_runtime();task=observer.states[101].task
        await entered.wait()
        bridge.REPLY_TRACE_STORE.write(101,'a'*20,'atmosphere_observation',{'observation':'old'})
        await bridge.process_onebot_event(dict(post_type='notice',notice_type='group_recall',
            group_id=101,message_id=44,user_id=111))
        await asyncio.gather(task,return_exceptions=True)
        assert not observer.states and not list(bridge.REPLY_TRACE_STORE._records(101))
        assert not any(str(r.get('message_id'))=='44' for r in bridge.recent_messages_for_group(101))
        await observer.close()
    asyncio.run(scenario())

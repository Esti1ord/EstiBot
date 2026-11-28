"""Unified admission uses invented traffic and the existing mocked answer/send loop."""
import asyncio
import json
import time

import pytest

from qq_hermes_bridge import atmosphere_observer as ao, native_chat, speaker_identity
from test_atmosphere_observer import rows, turn as observation
from test_answer_agent import turn
from test_conversation_controller_runtime import configure as configure_controller
from test_conversation_social_plan import proposal
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP


@pytest.mark.parametrize('delay,mentions,delivery,expected', [
    (90, [], {}, False),
    (90, [], {'addressee_id': '1'}, True),
    (300, [], {'reply_id': '10'}, True),
    (90, [], {'mention_ids': ['1']}, True),
    (90, ['2'], {'addressee_id': '1'}, False),
    (400, [], {'addressee_id': '1'}, False),
    (90, [], {'reply_id': 'unknown'}, False),
])
def test_recent_dialogue_partner_admission(delay, mentions, delivery, expected):
    if delivery:
        delivery = dict({'addressee_id': '', 'reply_id': '', 'mention_ids': [], 'output_mode': 'text'}, **delivery)
    items = [dict(user_id=1, message_id=10, timestamp=100, text='我明天去。'),
             dict(user_id=9, message_id=11, timestamp=200, text='几点出发？', delivery=delivery),
             dict(user_id=1, message_id=12, timestamp=200 + delay, text='八点。', mentions=mentions)]
    context = ao.context_rows(items, bot_id=9, accounts=speaker_identity.GroupAccounts(101, '9'), limit=40)
    anchor = context[-1]['ref']
    response = observation(urge=60, anchor=anchor)
    follow_ups = frozenset(row['ref'] for row in context if row.get('recent_bot_dialogue_partner'))
    assert follow_ups == ({anchor} if expected else set())
    decision = ao.parse_decision(response.message['content'], frozenset({anchor}), threshold=70, follow_up_ids=follow_ups)
    assert decision.should_reply is expected
    if not expected:
        assert decision.reason == 'below_threshold'

    async def scenario():
        async def complete(*args, **kwargs):
            return response
        queued = []
        cfg = ao.Settings(enabled=True, send_enabled=True, interval_seconds=.001)
        observer = ao.Observer(cfg, cfg.model_config('https://example.invalid', 'FAKE'),
            snapshot=lambda _: ('角色', context, 0), available=lambda *_: True, busy=lambda _: False,
            complete=complete, record=lambda *_: None,
            dispatch=lambda group, event, trigger: queued.append(event['message_id']) or {'queued': True})
        observer.notify(101, {'message_id': 12})
        await observer.states[101].task
        assert queued == ([12] if expected else [])
        await observer.close()
    asyncio.run(scenario())


def test_follow_up_relief_never_increases_low_threshold():
    refs = frozenset({'message:1'})
    assert ao.parse_decision(observation(urge=20).message['content'], refs,
                             threshold=20, follow_up_ids=refs).should_reply


def test_at_and_name_admission_does_not_wait_for_observer_or_threshold():
    async def scenario():
        seen = []
        async def forbidden(*a, **kw):
            pytest.fail('direct invitation must not call the observer model')
        cfg = ao.Settings(enabled=True, send_enabled=True, threshold=100)
        observer = ao.Observer(cfg, cfg.model_config('https://example.invalid','FAKE'),
            snapshot=lambda _: None, available=lambda *_: True, busy=lambda _: True,
            record=lambda *a: None, complete=forbidden,
            dispatch=lambda g,e,t: seen.append((g,e['message_id'],t)) or {'queued':True})
        for i, trigger in enumerate(('at','name','reply_to_bot')):
            assert observer.notify(101, {'message_id':i+1}, trigger=trigger)['queued']
        assert [s[2] for s in seen] == ['at','name','reply_to_bot']
        assert not observer.states[101].task
        await observer.close()
    asyncio.run(scenario())


@pytest.mark.parametrize('invalid', ['handled', 'unknown', 'revoked'])
def test_observer_cannot_queue_consumed_hidden_or_revoked_anchor(invalid):
    async def scenario():
        context = rows()
        context[0]['reply_requested'] = invalid == 'handled'
        calls = []
        async def complete(*a, **kw):
            return observation(anchor='message:1')
        cfg = ao.Settings(enabled=True, send_enabled=True, interval_seconds=.001)
        observer = ao.Observer(cfg, cfg.model_config('https://example.invalid','FAKE'),
            snapshot=lambda _: ('角色', context, 0), available=lambda *_:invalid != 'revoked',
            busy=lambda _:False, record=lambda *a:None, complete=complete,
            dispatch=lambda *a:calls.append(a) or {'queued':True})
        observer.notify(101, {'message_id':2 if invalid == 'unknown' else 1})
        await observer.states[101].task
        assert not calls
        await observer.close()
    asyncio.run(scenario())


def configure(monkeypatch):
    bridge = configure_controller(monkeypatch)
    monkeypatch.setattr(bridge, 'BOT_QQ', '999')
    monkeypatch.setattr(bridge,'CONVERSATION_CANDIDATE_STAGE','context')
    monkeypatch.setattr(bridge,'ATMOSPHERE_SETTINGS', ao.Settings(
        enabled=True,send_enabled=True,interval_seconds=.001,timeout_seconds=.1))
    monkeypatch.setattr(bridge,'_atmosphere_observer',None)
    monkeypatch.setattr(bridge,'group_access_enabled',lambda g:g==GROUP)
    monkeypatch.setattr(bridge,'OCR_ENABLED',False)
    monkeypatch.setattr(bridge,'CONTEXT_PERSIST_ENABLED',False)
    monkeypatch.setattr(bridge,'PROACTIVE_NAME_TRIGGERS',('esti',))
    return bridge


def event(bridge, text, mid, *, at=False):
    value = make_at_event(text=text, group_id=GROUP, self_id=bridge.BOT_QQ, message_id=mid)
    if not at:
        value['message'] = [s for s in value['message'] if s['type'] != 'at']
    value['time'] = time.time()
    return value


@pytest.mark.parametrize('kind', ['at', 'name', 'ambient'])
@pytest.mark.parametrize('silent', [False, True])
def test_all_entries_share_main_answer_and_one_send(monkeypatch, kind, silent):
    bridge = configure(monkeypatch)
    seen, sent = [], []
    at = kind == 'at'
    text = 'esti 在这里吗' if kind == 'name' else '虚构的当前话题'
    value = event(bridge,text,51,at=at)
    plan = proposal(kind='group',ref='')
    if not at: plan['addressed_to_me'] = kind == 'name'
    sequence = iter([turn(calls=[('skip_reply',{})])] if silent and not at else
                    [turn(calls=[('choose_delivery',plan)]),turn('按本群角色说一句。')])
    async def complete(messages, tools, **kwargs):
        purpose = kwargs['config'].usage_purpose
        seen.append((purpose, messages, tools))
        if purpose == 'atmosphere_observer':
            payload = json.loads(messages[-1]['content'])
            return observation(anchor=payload['messages'][-1]['ref'])
        names = {t['function']['name'] for t in tools}
        if at: assert 'skip_reply' not in names
        return next(sequence)
    async def send(g, message):
        sent.append((g,message)); return {'status':'ok','data':{'message_id':61}}
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    monkeypatch.setattr(bridge,'send_group_msg',send)
    async def scenario():
        result = await bridge.process_onebot_event(value)
        assert result.get('queued') or result.get('observing'), result
        observer = bridge.atmosphere_runtime()
        if observer.states[GROUP].task:
            await observer.states[GROUP].task
        await bridge.wait_reply_worker(GROUP)
        source = next(r for r in bridge.recent_messages_for_group(GROUP) if str(r.get('message_id'))=='51')
        assert source['reply_requested']
        assert bridge.atmosphere_dispatch(GROUP,value,kind)['ignored']=='atmosphere_source_handled'
        await observer.close()
    asyncio.run(scenario())
    assert len(sent)==int(not silent or at)
    if not silent or at:
        assert any('stat' in {t['function']['name'] for t in tools}
                   for purpose,_,tools in seen if purpose != 'atmosphere_observer')
    assert sum(p=='atmosphere_observer' for p,_,_ in seen)==int(kind=='ambient')
    assert all('两人在交流。' not in str(messages) and '接一句。' not in str(messages)
               for purpose,messages,_ in seen if purpose!='atmosphere_observer')


def test_at_arriving_during_observation_is_admitted_immediately(monkeypatch):
    bridge = configure(monkeypatch)
    entered, release = asyncio.Event(), asyncio.Event()
    queued = []
    async def complete(*a, **kw):
        entered.set(); await release.wait(); return observation(anchor='message:51')
    monkeypatch.setattr(bridge.native_chat,'complete',complete)
    monkeypatch.setattr(bridge,'ensure_reply_worker',lambda g: queued.append(g) or {'queued':True})
    async def scenario():
        await bridge.process_onebot_event(event(bridge,'随便聊聊',51))
        observer=bridge.atmosphere_runtime()
        await entered.wait()
        result=await bridge.process_onebot_event(event(bridge,'需要你回复',52,at=True))
        assert result['queued'] and len(queued)==1
        release.set()
        await asyncio.sleep(.005)
        assert len(queued)==1  # The in-flight optional result cannot race the @.
        await observer.close()
    asyncio.run(scenario())


def test_reply_requested_survives_cache_reload(monkeypatch,tmp_path):
    bridge=configure(monkeypatch)
    monkeypatch.setattr(bridge,'CONTEXT_CACHE_FILE',tmp_path/'context.jsonl')
    bridge.recent_messages_for_group(GROUP).append(dict(user_id=111,name='甲',text='虚构',
        message_id='55',reply_requested=True))
    bridge.save_context_cache();bridge.load_context_cache()
    assert next(r for r in bridge.recent_messages_for_group(GROUP)
                if r.get('message_id')=='55')['reply_requested']


def test_optional_dispatch_rechecks_blocks_epoch_and_feature(monkeypatch):
    bridge=configure(monkeypatch)
    value=event(bridge,'虚构话题',55)
    value['_reply_trace_epoch']=bridge._reply_trace_epochs.get(GROUP,0)
    bridge.remember_message(value)
    monkeypatch.setattr(bridge,'ensure_reply_worker',lambda _:pytest.fail('revoked source must not queue'))
    monkeypatch.setattr(bridge,'is_allowed_group',lambda _:False)
    assert bridge.atmosphere_dispatch(GROUP,value,'ambient')['ignored']=='atmosphere_source_changed'
    monkeypatch.setattr(bridge,'is_allowed_group',lambda _:True)
    bridge._reply_trace_epochs[GROUP]=value['_reply_trace_epoch']+1
    assert bridge.atmosphere_dispatch(GROUP,value,'ambient')['ignored']=='atmosphere_source_changed'


def test_observer_timeout_does_not_block_next_at():
    async def scenario():
        called=[]
        async def fail(*a,**kw): raise TimeoutError()
        cfg=ao.Settings(enabled=True,send_enabled=True,interval_seconds=.001)
        observer=ao.Observer(cfg,cfg.model_config('https://example.invalid','FAKE'),
            snapshot=lambda _:('角色',rows(),0),available=lambda *_:True,busy=lambda _:False,
            record=lambda *a:None,complete=fail,
            dispatch=lambda *a:called.append(a) or {'queued':True})
        observer.notify(101,{'message_id':1})
        await observer.states[101].task
        assert observer.counts['failures']==1
        assert observer.notify(101,{'message_id':2},trigger='at')['queued']
        assert len(called)==1
        await observer.close()
    asyncio.run(scenario())

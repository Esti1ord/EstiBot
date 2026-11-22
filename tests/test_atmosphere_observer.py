"""Invented observer traffic: mechanics only, no social-quality claims."""
import asyncio
from dataclasses import replace
import json

import pytest

from qq_hermes_bridge import atmosphere_observer as ao, model_usage, native_chat, speaker_identity, transcript_prompt


def turn(urge=80, point="接一句。", anchor="message:1", note="两人在交流。"):
    return native_chat.Turn(True, {"content": json.dumps(
        dict(note=note, urge=urge, point=point, anchor=anchor), ensure_ascii=False)})


def rows(text="虚构原话", mid=1):
    return ao.context_rows([dict(user_id=2, name="甲", message_id=mid, text=text,
                                timestamp=1)], bot_id=9, accounts=speaker_identity.GroupAccounts(101, "9"), limit=40)


def make_observer(*, complete, snapshot=None, busy=lambda _: False, available=lambda *_: True, **settings):
    cfg = ao.Settings(enabled=True, interval_seconds=.001, timeout_seconds=.2, **settings)
    records = []
    observer = ao.Observer(cfg, cfg.model_config("https://example.invalid/v1", "FAKE_KEY"),
        snapshot=snapshot or (lambda _: ("虚构人设", rows(), 0)), busy=busy, available=available,
        record=lambda event, data: records.append((event, data)), complete=complete)
    return observer, records


def test_settings_and_independent_model_route(monkeypatch):
    monkeypatch.setenv("ATMOSPHERE_THRESHOLD", "50")
    monkeypatch.setenv("ATMOSPHERE_THRESHOLDS_BY_GROUP", '{"123":85}')
    monkeypatch.setenv("ATMOSPHERE_BASE_URL", "https://example.invalid/observer")
    monkeypatch.setenv("ATMOSPHERE_API_KEY_ENV", "OBSERVER_TEST_KEY")
    config = ao.Settings.from_env()
    assert config.threshold_for(123) == 85 and config.threshold_for(124) == 50
    route = config.model_config("unused", "unused")
    assert route.base_url.endswith('/observer') and route.api_key_env == "OBSERVER_TEST_KEY"
    assert route.usage_purpose in model_usage.PURPOSES
    assert route.usage_purpose not in model_usage.SUCCESS_MODEL_PURPOSES['text']


@pytest.mark.parametrize('kwargs', [dict(threshold=-1), dict(threshold=101),
    dict(threshold=True), dict(interval_seconds=0), dict(timeout_seconds=float('nan')),
    dict(context_messages=0), dict(concurrency=0), dict(thresholds_by_group={0:70})])
def test_invalid_local_settings_are_explicit(kwargs):
    with pytest.raises(ValueError):
        ao.Settings(**kwargs)


def test_projection_keeps_authors_self_quotes_and_bounds_without_pending():
    items = [dict(user_id=2, message_id=1, text='旧消息'),
             dict(user_id=9, message_id=2, text='已经说过', reply_to='1'),
             dict(user_id=9, role='机器人，正在生成回复', text='未发送')]
    value = ao.context_rows(items, bot_id=9, accounts=speaker_identity.GroupAccounts(101, "9"), limit=2)
    assert len(value) == 2 and value[-1]['self'] and value[-1]['reply_to'] == '1'
    value = ao.context_rows([dict(text='x' * 30000)], bot_id=9, accounts=speaker_identity.GroupAccounts(101, "9"), limit=2)
    assert len(value[0]['text']) == ao.SOURCE_CHARS and value[0]['partial']


def test_threshold_is_monotonic_and_absent_from_model_input(monkeypatch):
    monkeypatch.setattr(ao.time, 'time', lambda: 123)
    value = ao.parse(turn(), rows())
    assert [ao.candidate(value, n) for n in (50,70,80,85)] == [True,True,True,False]
    assert not ao.candidate(ao.parse(turn(0, '', ''), rows()), 0)
    assert 'threshold' not in str(ao.messages('角色', rows(), '旧笔记'))


@pytest.mark.parametrize('bad', [turn(anchor='foreign:7'), turn(urge=True), turn(urge=101),
    turn(urge=0), native_chat.Turn(True, {'content':'[]'}),
    native_chat.Turn(True, {'content':'not json'}), replace(turn(), truncated=True)])
def test_invalid_observation_not_a_candidate(bad):
    with pytest.raises(ValueError):
        ao.parse(bad, rows())


def test_burst_coalesces_and_quiet_group_stops():
    async def scenario():
        seen = []
        async def complete(messages, tools, **kwargs):
            seen.append(messages)
            assert tools == [] and kwargs['json_output'] and not kwargs['allow_tools']
            return turn()
        observer, records = make_observer(complete=complete)
        for i in range(20):
            observer.notify(1, {'message_id':i})
        task = observer.states[1].task
        await task
        await asyncio.sleep(.01)
        assert len(seen) == len(records) == 1 and records[0][0]['message_id'] == 19
        assert observer.status(1)['candidates'] == 1 and observer.status(1)['pending_groups'] == 0
        await observer.close()
    asyncio.run(scenario())


def test_new_messages_during_call_are_observed_once_with_updated_note():
    async def scenario():
        seen, latest = [], [rows()]
        async def complete(messages, tools, **kwargs):
            seen.append(json.loads(messages[-1]['content']))
            if len(seen) == 1:
                latest[0] = rows('新的原话', 2)
                for i in range(5): observer.notify(1, {'message_id':2})
                return turn()
            return turn(anchor='message:2')
        observer, records = make_observer(complete=complete, snapshot=lambda _: ('角色',latest[0],0))
        observer.notify(1, {'message_id':1})
        await observer.states[1].task
        assert len(seen) == 2
        assert seen[1]['previous_note'] == '两人在交流。'
        assert seen[1]['messages'][0]['text'] == '新的原话'
        assert records[0][1]['new_messages_during_call'] == 5
        await observer.close()
    asyncio.run(scenario())


def test_global_slot_and_busy_wait_capture_latest_context():
    async def scenario():
        entered, release = asyncio.Event(), asyncio.Event()
        latest, busy, seen = ['before'], [True], []
        async def complete(messages, tools, **kwargs):
            payload=json.loads(messages[-1]['content']); seen.append(payload)
            if len(seen)==1:
                entered.set(); await release.wait()
            return turn()
        observer, _ = make_observer(complete=complete, concurrency=1,
            busy=lambda g: g==2 and busy[0],
            snapshot=lambda g: (str(g), rows(str(g)+latest[0]),0))
        observer.notify(1, {}); observer.notify(2, {})
        await entered.wait()
        await asyncio.sleep(.005)
        assert len(seen)==1
        busy[0]=False
        await asyncio.sleep(.005)
        latest[0]='after'; release.set()
        await asyncio.gather(*(s.task for s in observer.states.values() if s.task))
        assert len(seen)==2 and seen[1]['messages'][0]['text']=='2after'
        assert observer.counts['inflight']==0
        await observer.close()
    asyncio.run(scenario())


@pytest.mark.parametrize('kind', ['invalid','error','timeout'])
def test_failure_has_no_retry_and_recovers_on_next_event(kind):
    async def scenario():
        count=0
        async def complete(*args,**kwargs):
            nonlocal count
            count+=1
            if count>1: return turn()
            if kind=='invalid': return native_chat.Turn(True, {'content':'wrong'})
            if kind=='error': raise RuntimeError('private provider detail')
            raise TimeoutError()
        observer, records=make_observer(complete=complete)
        observer.notify(1, {})
        await observer.states[1].task
        assert count==1 and records[0][1]['status']=='failed'
        assert 'private' not in str(records)
        observer.notify(1,{})
        await observer.states[1].task
        assert count==2 and observer.counts['observations']==1
        await observer.close()
    asyncio.run(scenario())


@pytest.mark.parametrize('action',['recall','revoke','shutdown'])
def test_inflight_invalidation_cannot_recreate_note_or_record(action):
    async def scenario():
        entered, release=asyncio.Event(),asyncio.Event()
        valid=[True]
        async def complete(*args,**kwargs):
            entered.set(); await release.wait(); return turn()
        observer, records=make_observer(complete=complete,available=lambda *_:valid[0])
        observer.notify(1,{})
        task=observer.states[1].task
        await entered.wait()
        if action=='recall': observer.invalidate(1)
        elif action=='shutdown': await observer.close()
        else: valid[0]=False
        release.set()
        await asyncio.gather(task,return_exceptions=True)
        assert not records and not observer.states and observer.counts['inflight']==0
        await observer.close()
    asyncio.run(scenario())


def test_changed_lease_or_expired_note_is_not_reused():
    async def scenario():
        lease,seen=[0],[]
        async def complete(messages,*args,**kwargs):
            seen.append(json.loads(messages[-1]['content']))
            return turn()
        observer,_=make_observer(complete=complete,snapshot=lambda _:('角色',rows(),lease[0]))
        for n in range(3):
            if n==1: lease[0]=1
            if n==2: observer.states[1].note_time=0
            observer.notify(1,{})
            await observer.states[1].task
        assert all(not v['previous_note'] for v in seen)
        await observer.close()
    asyncio.run(scenario())


def test_observer_reuses_answer_source_identity_and_platform_notes():
    accounts = speaker_identity.GroupAccounts(101, '9')
    items = [
        dict(user_id=2, name='同名', message_id=1, timestamp='100',
             text='转来的截图：我的收藏', mentions=['9'], real_at_bot=True,
             reply_to='previous', quote_preview={'author':'3', 'text':'我的收藏'}),
        dict(user_id=3, name='同名', message_id=2, text='另一个人'),
        dict(user_id=2, name='新显示名', message_id=3, text='仍是第一个人'),
        dict(user_id=9, name='群角色', message_id=4, text='生成图片的说明',
             annotation='来自绘图提示词，不是像素识别。',
             delivery={'addressee_id':'2', 'reply_id':'1', 'mention_ids':['3'], 'output_mode':'text'}),
        dict(user_id=4, name='Esti', message_id=5, text='我叫 Esti'),
    ]
    direct = transcript_prompt.history_from_context(items, current_mid='',
        current_user_id=None, current_text_forms=set(), bot_id='9', accounts=accounts)
    observed = ao.context_rows(items, bot_id=9, limit=40, accounts=accounts)
    assert [(r['author'], r['name'], r['self'], r['time'], r['text']) for r in observed] == [
        (t.account_label, t.speaker, t.is_bot, t.timestamp, t.text) for t in direct]
    assert observed[0]['author'] == observed[2]['author'] != observed[1]['author']
    assert observed[0]['quote']['author'] == observed[1]['author']
    assert observed[0]['mentions'] == [observed[3]['author']]
    assert observed[0]['reply_to'] == 'previous' and observed[0]['real_at_bot']
    assert observed[3]['platform_note']['text'] == direct[3].platform_note
    assert observed[3]['delivery'] == direct[3].delivery
    assert observed[3]['delivery']['addressee'] == observed[0]['author']
    assert observed[3]['delivery']['mentions'] == [observed[1]['author']]
    assert observed[3]['self'] and not observed[4]['self']
    other = ao.context_rows(items, bot_id=9, limit=40,
                            accounts=speaker_identity.GroupAccounts(102, '9'))
    assert other[0]['author'] != observed[0]['author']
    assert items[0]['quote_preview']['author'] == '3'
    policy = ao.messages('群角色', observed, '')[0]['content']
    from qq_hermes_bridge.answer_policy import SOURCE_POLICY, CONVERSATION_POLICY
    assert SOURCE_POLICY in policy and SOURCE_POLICY in CONVERSATION_POLICY
    assert '只输出给群友的正文' not in policy  # The observer still produces JSON only.


def test_notes_and_quotes_share_source_budget(monkeypatch):
    monkeypatch.setattr(ao, 'SOURCE_CHARS', 12)
    row = ao.context_rows([dict(user_id=9, text='abcd', annotation='123456789',
        quote_preview={'author':'2', 'text':'efgh'})], bot_id=9, limit=40,
        accounts=speaker_identity.GroupAccounts(101, '9'))[0]
    assert row['text'] == 'abcd' and row['quote']['text'] == 'efgh'
    assert row['platform_note'] == {'text':'1234', 'partial':True}

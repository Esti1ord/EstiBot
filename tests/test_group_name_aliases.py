"""Group-local bot names; synthetic events and mocked model/QQ I/O only."""
import asyncio

import pytest

from qq_hermes_bridge import group_moderation
from test_answer_agent import turn
from test_conversation_controller import submit
from test_conversation_controller_runtime import configure
from test_direct_reply_inflight import load_bridge_module, make_at_event
from test_reply_actions import GROUP


def configured(monkeypatch):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'PROACTIVE_NAME_TRIGGERS', ['Esti'])
    monkeypatch.setattr(bridge, 'PROACTIVE_NAME_TRIGGERS_BY_GROUP', {GROUP: ['Lamp', '小灯']})
    monkeypatch.setattr(bridge, 'PROACTIVE_ENABLED', False)
    return bridge


def event(text='@Lamp 你怎么看？', **kwargs):
    value = make_at_event(text=text, message_id=81, **kwargs)
    value['message'] = [s for s in value['message'] if s['type'] != 'at']
    return value


def test_environment_map_normalizes_each_group_without_leaking(monkeypatch):
    monkeypatch.setenv('PROACTIVE_NAME_TRIGGERS', 'Esti')
    monkeypatch.setenv('PROACTIVE_NAME_TRIGGERS_BY_GROUP', '101=Lamp|lamp|bot|小灯,202=Echo,invalid=oops')
    bridge = load_bridge_module()
    assert bridge.name_triggers_for_group(101) == ['Esti', 'Lamp', '小灯']
    assert bridge.name_triggers_for_group(202) == ['Esti', 'Echo']
    assert bridge.name_triggers_for_group(303) == ['Esti']
    assert bridge.name_triggers_for_group(None) == ['Esti']


@pytest.mark.parametrize('text,matched', [
    ('@Lamp 你怎么看？', True), ('lamp在吗', True), ('小灯，帮我看看', True),
    ('Esti 你好', True), ('lampshade', False), ('my_lamp', False), ('普通聊天', False),
])
def test_group_name_route_is_not_a_real_mention(monkeypatch, text, matched):
    bridge = configured(monkeypatch)
    value = event(text)
    assert bridge.is_name_mention(value) is matched
    assert bridge.should_trigger_direct_reply(value) is matched
    assert not bridge.is_at_me(value)
    if text != 'Esti 你好':
        assert not bridge.is_name_mention({**value, 'group_id': GROUP + 1})
    value['message'].insert(0, {'type': 'at', 'data': {'qq': str(value['self_id'])}})
    assert bridge.is_at_me(value) and bridge.should_trigger_direct_reply(value)


def test_group_aliases_reach_identity_transcript_and_score(monkeypatch):
    bridge = configured(monkeypatch)
    monkeypatch.setattr(bridge, 'SPEAKER_IDENTITY_PROMPT_ENABLED', True)
    assert bridge.speaker_identity_context_for_prompt(GROUP, use_current_configuration=True).aliases == ('Esti', 'Lamp', '小灯')
    assert bridge.speaker_identity_context_for_prompt(GROUP + 1, use_current_configuration=True).aliases == ('Esti',)
    prompt = bridge.build_prompt(event(), '@Lamp 你怎么看？')
    assert '"self_aliases": ["Esti", "Lamp", "小灯"]' in str(prompt).replace('\\"', '"')
    assert 'name:Lamp' in bridge.proactive_message_score('Lamp在吗', GROUP)[1]
    assert 'name:Lamp' not in bridge.proactive_message_score('Lamp在吗', GROUP + 1)[1]


@pytest.mark.parametrize('speak', [True, False])
def test_ingress_queue_controller_can_reply_or_decline_name_mention(monkeypatch, speak):
    bridge = configured(monkeypatch)
    seen, sent = [], []
    responses = iter([submit(), turn('我在，听你说。')] if speak else [turn(calls=[('skip_reply', {})])])
    async def complete(messages, tools, **kwargs):
        seen.append(messages)
        assert '"self_aliases": ["Esti", "Lamp", "小灯"]' in '\n'.join(m.get('content', '') for m in messages).replace('\\"', '"')
        return next(responses)
    async def send(gid, message):
        sent.append((gid, message))
        return {'status': 'ok', 'data': {'message_id': 82}}
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    async def run():
        value = event('@Lamp 你怎么看？' if speak else '我昨天说到了Lamp。')
        assert not bridge.is_at_me(value)
        result = await bridge.process_onebot_event(value)
        assert result.get('queued')
        await bridge.wait_reply_worker(GROUP)
    asyncio.run(run())
    assert len(seen) == (2 if speak else 1)
    assert len(sent) == int(speak)


def test_blocked_sender_cannot_enter_via_group_name(monkeypatch, tmp_path):
    bridge = configured(monkeypatch)
    store = group_moderation.Store(tmp_path / 'blocked.json')
    monkeypatch.setattr(bridge, 'GROUP_MODERATION', store)
    async def forbidden(*args, **kwargs):
        pytest.fail('blocked name mention must never generate')
    monkeypatch.setattr(bridge.native_chat, 'complete', forbidden)
    async def run():
        value = event()
        await store.change(GROUP, value['user_id'], blocked=True)
        assert (await bridge.process_onebot_event(value))['ignored'] == 'blocked_user'
    asyncio.run(run())

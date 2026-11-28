"""All-group rollout uses the existing isolated controller, with mocked I/O."""
import asyncio
from copy import deepcopy

import pytest

from qq_hermes_bridge.group_registration import MAX_GROUP_ID
from test_answer_agent import turn
from test_conversation_controller import submit
from test_conversation_controller_runtime import configure
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP


def setup(monkeypatch):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'CONVERSATION_VIEW_ALL_GROUPS', True)
    monkeypatch.setattr(bridge, 'SUBAGENT_ALL_GROUPS', True)
    monkeypatch.setattr(bridge, 'SUBAGENT_ENABLED', True)
    monkeypatch.setattr(bridge, 'SUBAGENT_GROUP_IDS', frozenset({GROUP}))
    monkeypatch.setattr(bridge, 'CONVERSATION_CANDIDATE_STAGE', 'context')
    return bridge


@pytest.mark.parametrize('gid', [GROUP, GROUP + 1, GROUP + 2])
def test_all_group_scope_status_and_rollback(monkeypatch, gid):
    bridge = setup(monkeypatch)
    event = make_at_event(group_id=gid)
    assert bridge.conversation_controller_active(event)
    assert bridge.subagent_active(event)
    state = bridge.build_admin_state(gid)
    assert state['answer_flow']['preferred_owner'] == 'controller'
    assert state['conversation_view']['all_groups']
    assert state['subagent']['all_groups'] and state['subagent']['eligible']
    monkeypatch.setattr(bridge, 'CONVERSATION_VIEW_ALL_GROUPS', False)
    monkeypatch.setattr(bridge, 'SUBAGENT_ALL_GROUPS', False)
    assert bridge.conversation_controller_active(event) == (gid == GROUP)
    assert bridge.subagent_active(event) == (gid == GROUP)


@pytest.mark.parametrize('gid', [None, 0, -1, True, '123', MAX_GROUP_ID])
def test_invalid_group_cannot_enter_new_loop_or_worker(monkeypatch, gid):
    bridge = setup(monkeypatch)
    event = make_at_event(group_id=gid)
    assert not bridge.conversation_view_active(event)
    assert not bridge.subagent_active(event)


def test_master_switches_and_private_messages_still_apply(monkeypatch):
    bridge = setup(monkeypatch)
    event = make_at_event(group_id=GROUP + 1)
    private = {**event, 'message_type': 'private'}
    assert not bridge.conversation_controller_active(private)
    assert not bridge.subagent_active(private)
    monkeypatch.setattr(bridge, 'CONVERSATION_VIEW_ENABLED', False)
    monkeypatch.setattr(bridge, 'SUBAGENT_ENABLED', False)
    assert not bridge.conversation_controller_active(event)
    assert not bridge.subagent_active(event)


def test_two_groups_keep_persona_history_and_send_destination(monkeypatch):
    bridge = setup(monkeypatch)
    seen, sent = [], []
    monkeypatch.setattr(bridge, 'normal_chat_persona_bundle_for_prompt', lambda gid: f'PERSONA_{gid}')
    for gid in (GROUP, GROUP + 1):
        bridge.recent_messages_for_group(gid).append({
            'message_id': str(gid), 'user_id': 222, 'name': '虚构群友', 'text': f'HISTORY_{gid}'})
    plan = {'turn_plan': {'point': '只谈已有信息。', 'focus_refs': ['current'],
                         'unresolved': [], 'action': 'answer',
                         'addressee': {'kind': 'group', 'ref': ''}}}
    replies = iter([submit(plan), turn('可以。'), submit(plan), turn('好呀。')])
    async def complete(messages, schemas, **kwargs):
        seen.append(deepcopy(messages))
        return next(replies)
    async def send(gid, message):
        sent.append(gid)
        return {'status': 'ok', 'data': {'message_id': 900 + len(sent)}}
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    async def run():
        for gid in (GROUP, GROUP + 1):
            result = await bridge.process_direct_reply_intent(gid, {
                'event': make_at_event(group_id=gid, message_id=51),
                'user_text': '怎么看', 'trigger': 'at'})
            assert result['replied']
    asyncio.run(run())
    assert sent == [GROUP, GROUP + 1] and len(seen) == 4
    for idx, gid in enumerate((GROUP, GROUP + 1)):
        rendered = str(seen[idx * 2])
        other = GROUP + 1 if gid == GROUP else GROUP
        assert f'PERSONA_{gid}' in rendered and f'HISTORY_{gid}' in rendered
        assert f'PERSONA_{other}' not in rendered and f'HISTORY_{other}' not in rendered
        assert bridge.conversation_controller.DIRECT_POLICY in seen[idx * 2][0]['content']


def test_text_tool_sends_in_both_groups_without_enrollment(monkeypatch):
    from test_text_sending import send as send_turn
    bridge = setup(monkeypatch)
    monkeypatch.setattr(bridge, 'TEXT_SEND_TOOL_ENABLED', True)
    monkeypatch.setattr(bridge, 'SUBAGENT_ENABLED', False)
    monkeypatch.setattr(bridge, 'CONVERSATION_CANDIDATE_STAGE', '')
    sent = []
    replies = iter([submit(), send_turn('本轮回答。', end_turn=True)] * 2)
    async def complete(messages, schemas, **kwargs):
        return next(replies)
    async def deliver(gid, message):
        sent.append(gid)
        return {'status': 'ok', 'data': {'message_id': 900 + len(sent)}}
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    monkeypatch.setattr(bridge, 'send_group_msg', deliver)
    async def run():
        for gid in (GROUP, GROUP + 1):
            assert bridge.build_admin_state(gid)['text_send_tool']['selected_group_enabled']
            result = await bridge.process_direct_reply_intent(gid, {
                'event': make_at_event(group_id=gid, message_id=51),
                'user_text': '怎么看', 'trigger': 'at'})
            assert result['replied'] and result['text_messages_sent'] == 1
    asyncio.run(run())
    assert sent == [GROUP, GROUP + 1]


def test_voice_greeting_respects_all_group_view_scope(monkeypatch):
    bridge = setup(monkeypatch)
    from types import SimpleNamespace
    monkeypatch.setattr(bridge, 'VOICE_OUTPUT_SETTINGS', SimpleNamespace(active=lambda gid: True))
    assert not bridge.voice_greeting_permitted(GROUP + 1)
    monkeypatch.setattr(bridge, 'CONVERSATION_VIEW_ALL_GROUPS', False)
    assert bridge.voice_greeting_permitted(GROUP + 1)
    assert not bridge.voice_greeting_permitted(GROUP)

"""Name candidates use model interpretation; all traffic is invented/mocked."""
import asyncio

import pytest

from qq_hermes_bridge import speech_intent as si, turn_understanding as tu
from test_answer_agent import turn
from test_reply_actions import GROUP
from test_speech_intent_agent import FALSE, submit
from test_speech_opportunity import configure, event, group_understanding
from test_turn_understanding import proposal as interpretation


@pytest.mark.parametrize('addressed,ending,engage,send_p,expected,rounds', [
    (True, 'speak', 0, 0, 1, 4),
    (True, 'no_point', 0, 0, 0, 2),
    (True, 'skip', 0, 0, 0, 3),
    (False, 'speak', 0, 1, 0, 1),
    (False, 'speak', 1, 0, 0, 4),
    (False, 'speak', 1, 1, 1, 4),
])
def test_name_entry_understanding_then_optional_response(monkeypatch, addressed, ending, engage, send_p, expected, rounds):
    bridge = configure(monkeypatch, p=engage)
    monkeypatch.setattr(bridge, 'PROACTIVE_NAME_TRIGGERS', ('esti',))
    monkeypatch.setattr(bridge, 'SPEECH_GATE_SEND_DEFAULT', send_p)
    monkeypatch.setattr(bridge, 'REACTION_EVENT_PROBE_ENABLED', True)
    value = event()
    value['message'] = [{'type': 'text', 'data': {'text': 'esti，虚构讨论'}}]
    seen, sent, audits, feedback, outcomes = [], [], [], [], []
    original_record = bridge.record_direct_reply_runtime_result
    def record(*args, **kwargs):
        outcomes.append(kwargs['result'])
        return original_record(*args, **kwargs)
    monkeypatch.setattr(bridge, 'record_direct_reply_runtime_result', record)
    async def complete(messages, schemas, **kwargs):
        seen.append(messages)
        if len(seen) == 1:
            assert not audits  # No engage lottery before name interpretation.
            selected = bridge.reply_action_targets_for_event(value)
            return turn(calls=[(tu.NAME, interpretation(selected) if addressed else group_understanding(selected))])
        if {s['function']['name'] for s in schemas} == {si.NAME}:
            return submit(FALSE) if ending == 'no_point' else submit()
        if {s['function']['name'] for s in schemas} == {'choose_delivery', 'skip_reply'}:
            return turn(calls=[('skip_reply' if ending == 'skip' else 'choose_delivery', {})])
        return turn(calls=[('skip_reply', {})]) if ending == 'skip' else turn('虚构群聊观点')
    async def send(group, message):
        sent.append(message)
        return {'status': 'ok', 'data': {'message_id': 991}}
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    monkeypatch.setattr(bridge, 'record_speech_gate', lambda group, decision: audits.append(decision))
    monkeypatch.setattr(bridge, 'observe_speech_sent', lambda *a, **kw: feedback.append(kw))
    async def scenario():
        await bridge.process_onebot_event(value)
        await bridge.wait_reply_worker(GROUP)
    asyncio.run(scenario())
    assert len(sent) == expected
    assert len(seen) == rounds
    assert '名字提及只唤起理解' in seen[0][0]['content']
    assert '本轮是抽中的普通' not in seen[0][0]['content']
    assert all('无真实@须确认原作者确在向机器人发话' not in m.get('content', '')
               for request in seen for m in request if m['role'] == 'tool')
    assert sum(d.kind == 'opportunity' for d in audits) == int(not addressed)
    if not addressed and not engage:
        assert outcomes[-1]['ignored'] == 'speech_gate_opportunity'
    elif ending in {'no_point', 'skip'}:
        assert outcomes[-1]['ignored'] == 'direct_model_silent'
    if expected:
        assert feedback[-1]['spontaneous'] is not addressed
        assert audits[-1].p == (1 if addressed else send_p)
        if addressed:
            assert audits[-1].seed == ''


@pytest.mark.parametrize('final_addressed', [False, True])
def test_send_exemption_tracks_final_interpretation_and_draw_is_cached(monkeypatch, final_addressed):
    bridge = configure(monkeypatch, p=1)
    monkeypatch.setattr(bridge, 'PROACTIVE_NAME_TRIGGERS', ('esti',))
    monkeypatch.setattr(bridge, 'SPEECH_GATE_SEND_DEFAULT', 0)
    value = event()
    value['message'] = [{'type': 'text', 'data': {'text': 'esti，虚构的指代歧义'}}]
    selected = bridge.reply_action_targets_for_event(value)
    responses = iter([
        turn(calls=[(tu.NAME, interpretation(selected))]), submit(),
        turn(calls=[(tu.NAME, group_understanding(selected))]), submit(),
        turn(calls=[(tu.NAME, interpretation(selected) if final_addressed else group_understanding(selected))]),
        submit(), turn(calls=[('choose_delivery', {})]), turn('修订理解后的虚构回复'),
    ])
    sent, audits = [], []
    async def complete(*args, **kwargs):
        return next(responses)
    async def send(group, message):
        sent.append(message)
        return {'status': 'ok', 'data': {'message_id': 991}}
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    monkeypatch.setattr(bridge, 'record_speech_gate', lambda group, decision: audits.append(decision))
    async def scenario():
        await bridge.process_onebot_event(value)
        await bridge.wait_reply_worker(GROUP)
    asyncio.run(scenario())
    assert len(sent) == int(final_addressed)
    assert [d.kind for d in audits] == ['opportunity', 'send']
    assert audits[-1].p == int(final_addressed)


def test_inbound_name_marker_cannot_bypass_lottery(monkeypatch):
    bridge = configure(monkeypatch, p=0)
    value = event()
    value['_speech_name_mention'] = True
    value['_speech_name_addressed'] = True
    async def forbidden(*args, **kwargs):
        pytest.fail('inbound marker cannot admit a name candidate')
    monkeypatch.setattr(bridge.native_chat, 'complete', forbidden)
    assert asyncio.run(bridge.process_onebot_event(value))['ignored'] == 'speech_gate_opportunity'


@pytest.mark.parametrize('revoke', ['switch', 'scope', 'source'])
def test_name_revision_cannot_survive_revocation(monkeypatch, revoke):
    bridge = configure(monkeypatch, p=0)
    monkeypatch.setattr(bridge, 'PROACTIVE_NAME_TRIGGERS', ('esti',))
    value = event()
    value['message'] = [{'type': 'text', 'data': {'text': 'esti，虚构请求'}}]
    selected = bridge.reply_action_targets_for_event(value)
    seen = []
    async def complete(*args, **kwargs):
        seen.append(True)
        if revoke == 'switch':
            monkeypatch.setattr(bridge, 'SPEECH_GATE_ENABLED', False)
        elif revoke == 'scope':
            monkeypatch.setattr(bridge, 'SPEECH_EXPERIMENT_GROUP_IDS', frozenset())
        else:
            bridge._reply_trace_epochs[GROUP] = bridge._reply_trace_epochs.get(GROUP, 0) + 1
        return turn(calls=[(tu.NAME, interpretation(selected))])
    async def forbidden(*args, **kwargs):
        pytest.fail('revoked name candidate must not send')
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    monkeypatch.setattr(bridge, 'send_group_msg', forbidden)
    async def scenario():
        await bridge.process_onebot_event(value)
        await bridge.wait_reply_worker(GROUP)
    asyncio.run(scenario())
    assert seen == [True]


def test_name_queue_marker_is_local_and_separate_from_at(monkeypatch):
    from qq_hermes_bridge import handlers
    queued = []
    for actual_at in (False, True):
        value = event(actual_at)
        value['_speech_name_addressed'] = True
        handlers.direct_action_for_event(value, user_text='esti', speech_opportunity=True,
            skip_unclear_mentions=True, should_skip_unclear_mention_fn=lambda text: True,
            should_rate_limit_fn=lambda *a: (False, ''), group_id_fn=lambda e: GROUP,
            is_reply_to_me_fn=lambda e: False, is_at_me_fn=lambda e: actual_at,
            is_name_mention_fn=lambda e: True,
            enqueue_reply_intent_fn=lambda g, intent: queued.append(intent) or {'queued': True},
            log_fn=lambda obj: None)
    assert queued[0]['trigger'] == 'speech_name_mention'
    assert queued[0]['_speech_name_mention'] is True
    assert '_speech_name_addressed' not in queued[0]
    assert queued[1]['trigger'] == 'at'
    assert '_speech_name_mention' not in queued[1]
    assert '_speech_opportunity' not in queued[1]

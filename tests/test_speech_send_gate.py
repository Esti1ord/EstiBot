"""P4 send lottery exercises the actual rate-limited QQ boundary."""
import asyncio

import pytest

from qq_hermes_bridge import reply_actions, speech_gate
from test_speech_opportunity import configure, event
from test_reply_actions import GROUP


def queued(value, *, opportunity=True):
    return {'event': value, 'user_text': '虚构语境',
            'trigger': 'speech_opportunity' if opportunity else 'at',
            **({'_speech_opportunity': True} if opportunity else {})}


def prepare(monkeypatch, *, actual_at=False, p=0, enabled=True, quote=False):
    bridge = configure(monkeypatch, enabled=enabled)
    monkeypatch.setattr(bridge, 'SPEECH_GATE_SEND_DEFAULT', p)
    monkeypatch.setattr(bridge, 'SPEECH_GATE_SEND_BY_GROUP', {})
    value = event(actual_at)
    selected = bridge.reply_action_targets_for_event(value)
    delivery = reply_actions.Delivery('speak', reply_id=str(value['message_id']) if quote else '')
    async def generate(prompt, group, event, intent, *args, **kwargs):
        intent['_reply_action_targets'] = selected
        return {'ok': True, 'reply': '我觉得像条飞鱼', 'delivery': delivery}, {}
    monkeypatch.setattr(bridge, 'generate_direct_agent_reply', generate)
    return bridge, value


@pytest.mark.parametrize('actual_at,p,enabled,expected', [
    (False, 0, True, 0), (False, 1, True, 1), (True, 0, True, 1),
    (True, 1, True, 1), (False, 0, False, 1)])
def test_send_boundary_and_obligation(monkeypatch, actual_at, p, enabled, expected):
    bridge, value = prepare(monkeypatch, actual_at=actual_at, p=p, enabled=enabled)
    sent, audits = [], []
    async def send(group, message):
        sent.append(message)
        return {'status': 'ok', 'data': {'message_id': 991}}
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    monkeypatch.setattr(bridge, 'record_speech_gate', lambda group, decision: audits.append(decision))
    outcome = asyncio.run(bridge.process_direct_reply_intent(GROUP,
        queued(value, opportunity=enabled and not actual_at)))
    assert len(sent) == expected and outcome['replied'] == bool(expected)
    assert len(audits) == int(enabled)
    if actual_at and enabled:
        assert audits[0] == speech_gate.GateDecision(True, 1., '', 'send')
    if not expected:
        assert outcome['ok'] and outcome['ignored'] == 'speech_gate_send'
        assert not bridge.recent_messages_for_group(GROUP)
        assert GROUP not in bridge._last_reply_at_by_group


def test_rate_wait_precedes_draw_and_suppression_does_not_charge_cooldown(monkeypatch):
    bridge, value = prepare(monkeypatch)
    steps = []
    before = bridge.time.time()
    monkeypatch.setattr(bridge, 'MIN_SECONDS_BETWEEN_REPLIES', 30)
    monkeypatch.setitem(bridge._last_reply_at_by_group, GROUP, before)
    original_gate = speech_gate.send_gate
    async def wait(delay):
        steps.append('wait')
    def draw(*args, **kwargs):
        steps.append('draw')
        return original_gate(*args, **kwargs)
    async def forbidden(*args, **kwargs):
        pytest.fail('suppression cannot reach QQ')
    monkeypatch.setattr(bridge.asyncio, 'sleep', wait)
    monkeypatch.setattr(bridge.speech_gate, 'send_gate', draw)
    monkeypatch.setattr(bridge, 'send_group_msg', forbidden)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value)))
    assert result['ignored'] == 'speech_gate_send' and steps == ['wait', 'draw']
    assert bridge._last_reply_at_by_group[GROUP] == before


def test_rejected_quote_reuses_one_send_decision(monkeypatch):
    bridge, value = prepare(monkeypatch, p=1, quote=True)
    sent, audits = [], []
    async def send(group, message):
        sent.append(message)
        return {'status': 'failed', 'retcode': 1200} if len(sent) == 1 else {'status': 'ok', 'data': {'message_id': 991}}
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    monkeypatch.setattr(bridge, 'record_speech_gate', lambda group, decision: audits.append(decision))
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value)))
    assert result['replied'] and len(sent) == 2 and len(audits) == 1
    assert sent[0][0]['type'] == 'reply' and all(s['type'] != 'reply' for s in sent[1])


def test_silent_control_is_successful_silence_in_turn_trace(monkeypatch):
    bridge, value = prepare(monkeypatch)
    traces = []
    monkeypatch.setattr(bridge, 'emit_dialogue_turn_trace', lambda **kw: traces.append(kw))
    outcome = asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value)))
    assert outcome['ignored'] == 'speech_gate_send'
    assert traces[-1]['outcome'] is bridge.dialogue_turn_trace.TurnOutcome.SILENT
    assert traces[-1]['outcome_status'] is bridge.dialogue_turn_trace.TurnStatus.OK
    assert traces[-1]['perf']['trace_send_status'] == 'skipped'


def test_group_override(monkeypatch):
    bridge, value = prepare(monkeypatch, p=0)
    monkeypatch.setattr(bridge, 'SPEECH_GATE_SEND_BY_GROUP', {GROUP: 1, 7: 0})
    sent = []
    async def send(group, message):
        sent.append(message)
        return {'status': 'ok', 'data': {'message_id': 991}}
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    assert asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value)))['replied']
    assert len(sent) == 1


def test_real_at_failure_notice_is_not_a_send_lottery_candidate(monkeypatch):
    bridge, value = prepare(monkeypatch, actual_at=True, p=0)
    sent = []
    async def fail(*args, **kwargs):
        return {'ok': False, 'generation_failed': True, 'reason': 'round_budget', 'reply': ''}, {}
    async def send(group, message):
        sent.append(message)
        return {'status': 'ok', 'data': {'message_id': 991}}
    monkeypatch.setattr(bridge, 'generate_direct_agent_reply', fail)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    monkeypatch.setattr(bridge.speech_gate, 'send_gate', lambda *a, **k: pytest.fail('no lottery for failure notice'))
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value, opportunity=False)))
    assert len(sent) == 1 and result['failure_notice_sent']

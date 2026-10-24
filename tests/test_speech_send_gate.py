"""P4 send lottery exercises the actual rate-limited QQ boundary."""
import asyncio
import time

import pytest

from qq_hermes_bridge import reply_actions, speech_gate
from test_speech_opportunity import configure, event
from test_reply_actions import GROUP


def queued(value, *, opportunity=True):
    return {'event': value, 'user_text': '虚构语境',
            '_perf_enqueued_at': time.monotonic(),
            'trigger': 'speech_opportunity' if opportunity else 'at',
            **({'_speech_opportunity': True} if opportunity else {})}


def prepare(monkeypatch, *, actual_at=False, p=0, enabled=True, quote=False):
    bridge = configure(monkeypatch, enabled=enabled)
    monkeypatch.setattr(bridge, 'SPEECH_GATE_SEND_DEFAULT', p)
    monkeypatch.setattr(bridge, 'SPEECH_GATE_SEND_BY_GROUP', {})
    value = event(actual_at)
    value['time'] = bridge.time.time()
    selected = bridge.reply_action_targets_for_event(value)
    delivery = reply_actions.Delivery('speak', reply_id=str(value['message_id']) if quote else '')
    async def generate(prompt, group, event, intent, *args, **kwargs):
        intent['_reply_action_targets'] = selected
        return {'ok': True, 'reply': '我觉得像条飞鱼', 'delivery': delivery}, {}
    monkeypatch.setattr(bridge, 'generate_direct_agent_reply', generate)
    bridge.remember_message(value)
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
        assert not any(str(m.get('user_id')) == str(value['self_id']) for m in bridge.recent_messages_for_group(GROUP))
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


@pytest.mark.parametrize('reason', ['queue_age', 'anchor_stale', 'evicted', 'missing_queue', 'missing_time'])
def test_stale_optional_candidate_is_successful_silence(monkeypatch, reason):
    bridge, value = prepare(monkeypatch, p=1)
    intent = queued(value)
    if reason == 'queue_age':
        intent['_perf_enqueued_at'] -= 31
    elif reason == 'missing_queue':
        intent.pop('_perf_enqueued_at')
    elif reason == 'anchor_stale':
        value['time'] -= 31
    elif reason == 'missing_time':
        value.pop('time')
    else:
        bridge.recent_messages_for_group(GROUP).clear()
    async def forbidden(*args, **kwargs):
        pytest.fail('stale candidate cannot reach QQ')
    traces = []
    monkeypatch.setattr(bridge, 'send_group_msg', forbidden)
    monkeypatch.setattr(bridge, 'emit_dialogue_turn_trace', lambda **kw: traces.append(kw))
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, intent))
    assert result['ok'] and not result['replied'] and result['ignored'] == 'speech_stale_drop'
    counter = 'queue_age' if reason in {'queue_age', 'missing_queue'} else 'anchor_stale'
    assert bridge._runtime_counters['speech_stale_drop_' + counter] == 1
    assert GROUP not in bridge._last_reply_at_by_group
    assert traces[-1]['outcome'] is bridge.dialogue_turn_trace.TurnOutcome.SILENT


@pytest.mark.parametrize('actual_at,enabled', [(True, True), (False, False)])
def test_stale_checks_exempt_actual_at_and_disabled_legacy(monkeypatch, actual_at, enabled):
    bridge, value = prepare(monkeypatch, actual_at=actual_at, enabled=enabled, p=1)
    value['time'] -= 300
    bridge.recent_messages_for_group(GROUP).clear()
    intent = queued(value, opportunity=enabled and not actual_at)
    intent['_perf_enqueued_at'] -= 300
    sent = []
    async def send(*args):
        sent.append(args)
        return {'status': 'ok', 'data': {'message_id': 991}}
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    assert asyncio.run(bridge.process_direct_reply_intent(GROUP, intent))['replied'] and len(sent) == 1


def test_stale_check_runs_after_rate_wait_and_draw_including_name_candidates(monkeypatch):
    bridge, value = prepare(monkeypatch, p=1)
    intent = queued(value)
    intent['_speech_name_mention'] = True
    steps = []
    monkeypatch.setattr(bridge, 'MIN_SECONDS_BETWEEN_REPLIES', 10)
    monkeypatch.setitem(bridge._last_reply_at_by_group, GROUP, bridge.time.time())
    original = bridge.speech_gate.send_gate
    async def wait(_):
        steps.append('wait')
        intent['_perf_enqueued_at'] -= 31
    def draw(*args, **kw):
        steps.append('draw')
        return original(*args, **kw)
    async def forbidden(*args, **kwargs):
        pytest.fail('expired name candidate cannot send')
    monkeypatch.setattr(bridge.asyncio, 'sleep', wait)
    monkeypatch.setattr(bridge.speech_gate, 'send_gate', draw)
    monkeypatch.setattr(bridge, 'send_group_msg', forbidden)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, intent))
    assert result['ignored'] == 'speech_stale_drop' and steps == ['wait', 'draw']


def test_rejected_quote_rechecks_anchor_presence(monkeypatch):
    bridge, value = prepare(monkeypatch, p=1, quote=True)
    sent = []
    async def send(*args):
        sent.append(args)
        bridge.recent_messages_for_group(GROUP).clear()
        return {'status': 'failed', 'retcode': 1200}
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value)))
    assert result['ignored'] == 'speech_stale_drop' and len(sent) == 1


@pytest.mark.parametrize('raw,expected', [(None, 30), ('nan', 30), ('inf', 30), ('0', 30), ('-1', 30), ('45.5', 45.5)])
def test_freshness_config_uses_positive_finite_seconds(raw, expected):
    assert speech_gate.configured_seconds(raw) == expected


def test_freshness_exact_boundaries():
    args = dict(enqueued_at=100., now=130., anchor_time=1000., wall_now=1030.,
                anchor_present=True, queue_seconds=30., anchor_seconds=30.)
    assert speech_gate.stale_reason(**args) == ''
    assert speech_gate.stale_reason(**{**args, 'now': 130.001}) == 'queue_age'
    assert speech_gate.stale_reason(**{**args, 'wall_now': 1030.001}) == 'anchor_stale'


def test_anchor_recalled_while_waiting_has_distinct_safe_counter(monkeypatch):
    bridge, value = prepare(monkeypatch, p=1)
    intent = queued(value)
    logged, stats = [], []
    monkeypatch.setattr(bridge.logging_utils, 'log', lambda row, **kw: logged.append(row))
    monkeypatch.setattr(bridge, 'runtime_stat', lambda name, **fields:
        stats.append(bridge.runtime_stats.sanitize_stat_fields(name, fields)))
    monkeypatch.setattr(bridge, 'MIN_SECONDS_BETWEEN_REPLIES', 10)
    monkeypatch.setitem(bridge._last_reply_at_by_group, GROUP, bridge.time.time())
    async def wait(_):
        intent['_trigger_recalled'] = True
        bridge._reply_trace_epochs[GROUP] = bridge._reply_trace_epochs.get(GROUP, 0) + 1
    async def forbidden(*args):
        pytest.fail('recalled anchor cannot send')
    monkeypatch.setattr(bridge.asyncio, 'sleep', wait)
    monkeypatch.setattr(bridge, 'send_group_msg', forbidden)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, intent))
    assert result['ignored'] == 'speech_stale_drop'
    record = next(row for row in logged if row.get('type') == 'speech_stale_drop')
    assert set(record) == {'type', 'reason', 'count', 'group_hash'}
    assert record['reason'] == 'anchor_stale' and str(GROUP) not in str(record)
    assert any(row.get('stat') == 'speech_stale_drop' and row['reason'] == 'anchor_stale' for row in stats)

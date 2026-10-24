"""Final-body review through the actual queue/model/send path, invented data only."""
import asyncio
from copy import deepcopy
from dataclasses import replace
import json

import pytest

from qq_hermes_bridge import speech_intent as si, turn_understanding as tu
from test_answer_agent import turn
from test_reply_actions import GROUP
from test_speech_intent import proposal
from test_speech_opportunity import configure, event, group_understanding
from test_speech_send_gate import queued
from test_turn_understanding import proposal as interpretation


def scenario(monkeypatch, *, actual_at=False, guard=True, verdict=True, recheck=True,
             unavailable=False, compressed=False, name=False, inactive='', revoke='', high_usage=False):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'CONSISTENCY_GUARD_ENABLED', guard)
    monkeypatch.setattr(bridge, 'DIRECT_REPLY_COMPRESSION_ENABLED', compressed)
    if inactive == 'intent':
        monkeypatch.setattr(bridge, 'SPEECH_INTENT_ENABLED', False)
    elif inactive == 'scope':
        monkeypatch.setattr(bridge, 'SPEECH_EXPERIMENT_GROUP_IDS', frozenset({GROUP + 1}))
    value = event(actual_at)
    selected = bridge.reply_action_targets_for_event(value)
    bridge.remember_message(value)
    calls, sent, logs, traces = [], [], [], []
    async def raw_complete(messages, schemas, **kwargs):
        purpose = kwargs['config'].usage_purpose
        calls.append((deepcopy(messages), purpose, kwargs['config'].max_output_tokens))
        if purpose == 'speech_consistency_check':
            if revoke == 'check':
                bridge._reply_trace_epochs[GROUP] = bridge._reply_trace_epochs.get(GROUP, 0) + 1
            if unavailable:
                raise RuntimeError('PRIVATE_PROVIDER_ERROR')
            ok = verdict if sum(c[1] == purpose for c in calls) == 1 else recheck
            return turn(json.dumps({'consistent': ok, 'issues': [] if ok else ['未知项写成事实']}))
        if purpose == 'speech_consistency_repair':
            return turn('还不能确定甲的职业')
        names = {s['function']['name'] for s in schemas}
        if names == {tu.NAME}:
            understood = interpretation(selected) if actual_at or name else group_understanding(selected)
            return turn(calls=[(tu.NAME, understood)])
        if names == {si.NAME}:
            return turn(calls=[(si.NAME, proposal())])
        if names == {'choose_delivery', 'skip_reply'}:
            return turn(calls=[('choose_delivery', {})])
        return turn('我觉得更像一条飞鱼')
    async def complete(messages, schemas, **kwargs):
        value = await raw_complete(messages, schemas, **kwargs)
        return replace(value, output_tokens=6000) if high_usage and kwargs['config'].usage_purpose == 'direct_reply_agent' else value
    async def compress(*args, **kwargs):
        return '压缩后的虚构正文'
    async def send(group, message):
        sent.append(message)
        return {'status': 'ok', 'data': {'message_id': 991}}
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    monkeypatch.setattr(bridge, 'compress_direct_reply', compress)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    monkeypatch.setattr(bridge, 'log', logs.append)
    monkeypatch.setattr(bridge, 'emit_dialogue_turn_trace', lambda **kw: traces.append(kw))
    if revoke == 'wait':
        monkeypatch.setattr(bridge, 'MIN_SECONDS_BETWEEN_REPLIES', 30)
        monkeypatch.setitem(bridge._last_reply_at_by_group, GROUP, bridge.time.time())
        async def wait(_):
            bridge._reply_trace_epochs[GROUP] = bridge._reply_trace_epochs.get(GROUP, 0) + 1
        monkeypatch.setattr(bridge.asyncio, 'sleep', wait)
    intent = queued(value, opportunity=not actual_at)
    if name:
        intent['_speech_name_mention'] = True
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, intent))
    return bridge, result, calls, sent, logs, traces


@pytest.mark.parametrize('actual_at,name', [(False, False), (False, True), (True, False)])
def test_failed_recheck_optional_silence_required_repair(monkeypatch, actual_at, name):
    bridge, result, calls, sent, logs, traces = scenario(monkeypatch, actual_at=actual_at, name=name,
                                                       verdict=False, recheck=False)
    assert [c[1] for c in calls][-3:] == ['speech_consistency_check', 'speech_consistency_repair', 'speech_consistency_check']
    assert len(sent) == int(actual_at)
    if actual_at:
        assert '还不能确定甲的职业' in json.dumps(sent, ensure_ascii=False)
        assert bridge._runtime_counters['speech_consistency_obligation_send'] == 1
    else:
        assert result['ok'] and result['ignored'] == 'speech_consistency_drop'
        assert GROUP not in bridge._last_reply_at_by_group
        assert traces[-1]['outcome'] is bridge.dialogue_turn_trace.TurnOutcome.SILENT
        assert not any(str(m.get('user_id')) == '999' for m in bridge.recent_messages_for_group(GROUP))
    records = [v for v in logs if v.get('type', '').startswith('speech_consistency_')]
    assert records and all(set(v) == {'type', 'group_hash', 'reason', 'count'} for v in records)


@pytest.mark.parametrize('actual_at', [False, True])
def test_provider_unavailable_policy(monkeypatch, actual_at):
    _, result, calls, sent, logs, _ = scenario(monkeypatch, actual_at=actual_at, unavailable=True)
    assert result['replied'] == actual_at and len(sent) == int(actual_at)
    assert 'PRIVATE_PROVIDER_ERROR' not in json.dumps(logs)


def test_final_compressed_body_is_checked_and_unchanged(monkeypatch):
    _, result, calls, sent, _, _ = scenario(monkeypatch, compressed=True)
    checked = [c for c in calls if c[1] == 'speech_consistency_check']
    assert len(checked) == 1 and result['replied']
    data = json.loads(checked[0][0][1]['content'])
    assert data['draft'] == '压缩后的虚构正文'
    assert data['understanding'] and data['intent']['point'] and data['evidence']
    assert '压缩后的虚构正文' in json.dumps(sent, ensure_ascii=False)


@pytest.mark.parametrize('inactive', ['', 'intent', 'scope'])
def test_guard_off_or_inactive_makes_no_review_requests(monkeypatch, inactive):
    _, result, calls, sent, _, _ = scenario(monkeypatch, actual_at=True, guard=bool(inactive), inactive=inactive)
    assert result['replied'] and len(sent) == 1
    assert all(c[1] == 'direct_reply_agent' for c in calls)


@pytest.mark.parametrize('revoke', ['check', 'wait'])
def test_recall_even_required_cannot_send_old_sources(monkeypatch, revoke):
    _, result, _, sent, _, _ = scenario(monkeypatch, actual_at=True, revoke=revoke)
    assert not sent and not result['replied'] and result['ignored'] == 'speech_consistency_drop'


def test_consistency_shares_original_output_budget(monkeypatch):
    _, result, calls, _, _, _ = scenario(monkeypatch, high_usage=True)
    checked = [c for c in calls if c[1] == 'speech_consistency_check']
    assert result['replied'] and len(checked) == 1
    assert checked[0][2] == 24576 - 4 * 6000

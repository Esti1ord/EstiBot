"""Probe-enabled event/send/admin boundaries use invented in-process data."""
import asyncio
import json
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from qq_hermes_bridge import speech_feedback as sf
from test_speech_opportunity import configure, event
from test_speech_send_gate import prepare, queued
from test_reply_actions import GROUP
from test_speech_feedback import notice


def setup(monkeypatch, *, enabled=True):
    bridge = configure(monkeypatch, enabled=False)
    monkeypatch.setattr(bridge, 'REACTION_EVENT_PROBE_ENABLED', enabled)
    monkeypatch.setattr(bridge, 'SPEECH_FEEDBACK_PROBE', sf.Probe())
    return bridge


def register(bridge, group=GROUP, *, spontaneous=True):
    bridge.observe_speech_sent(group, {'status': 'ok', 'data': {'message_id': 991}},
                               stance='banter', spontaneous=spontaneous)


def test_reaction_notice_only_observes_and_never_enters_message_route(monkeypatch):
    bridge = setup(monkeypatch)
    register(bridge)
    async def forbidden(*args, **kwargs):
        pytest.fail('probe cannot call provider or send')
    monkeypatch.setattr(bridge.native_chat, 'complete', forbidden)
    monkeypatch.setattr(bridge, 'send_group_msg', forbidden)
    value = notice(group_id=GROUP, message_id=991)
    before = asyncio.run(bridge.process_onebot_event(value))
    report = bridge.speech_feedback_report(GROUP)
    assert before['ignored'] == 'not_group_message'
    assert report['reaction_status'] == 'observed'
    assert report['reaction_counts'] == {'like': 2, 'other': 0}
    assert report['samples'][0]['stance'] == 'banter'
    assert str(GROUP) not in json.dumps(report)


def test_disabled_probe_does_not_register_or_observe(monkeypatch):
    bridge = setup(monkeypatch, enabled=False)
    register(bridge)
    asyncio.run(bridge.process_onebot_event(notice(group_id=GROUP, message_id=991)))
    report = bridge.speech_feedback_report(GROUP)
    assert not report['enabled'] and report['samples'] == []
    assert report['reaction_status'] == 'disabled'


def test_zero_samples_private_and_other_group_never_count(monkeypatch):
    bridge = setup(monkeypatch)
    register(bridge)
    assert bridge.speech_feedback_report(GROUP)['reaction_status'] == 'no_events'
    asyncio.run(bridge.process_onebot_event(notice(group_id=7, message_id=991)))
    asyncio.run(bridge.process_onebot_event(notice(group_id=GROUP, message_id=991, message_type='private')))
    report = bridge.speech_feedback_report(GROUP)
    assert report['reaction_status'] == 'no_events' and report['reaction_counts']['like'] == 0


def test_short_words_are_observations_and_recall_erases_group_records(monkeypatch):
    bridge = setup(monkeypatch)
    register(bridge)
    value = event()
    value['message'] = [{'type': 'reply', 'data': {'id': '991'}}, {'type': 'text', 'data': {'text': '说得对！'}}]
    # Avoid the legacy candidate path; the probe must not depend on it.
    monkeypatch.setattr(bridge, 'should_trigger_direct_reply', lambda _: False)
    async def no_quote(*a, **k): return 'skipped'
    monkeypatch.setattr(bridge.reply_resolution, 'hydrate_quotes', no_quote)
    asyncio.run(bridge.process_onebot_event(value))
    report = bridge.speech_feedback_report(GROUP)
    assert report['samples'][0]['feedback_counts'] == {'positive': 1}
    register(bridge, 7)
    asyncio.run(bridge.process_onebot_event({'post_type': 'notice', 'notice_type': 'group_recall',
                                            'group_id': GROUP, 'message_id': value['message_id']}))
    assert bridge.speech_feedback_report(GROUP)['samples'] == []
    assert len(bridge.speech_feedback_report(7)['samples']) == 1


def test_only_successful_sent_opportunity_enters_review(monkeypatch):
    bridge, value = prepare(monkeypatch, p=0)
    monkeypatch.setattr(bridge, 'REACTION_EVENT_PROBE_ENABLED', True)
    monkeypatch.setattr(bridge, 'SPEECH_FEEDBACK_PROBE', sf.Probe())
    async def send(*args): return {'status': 'ok', 'data': {'message_id': 991}}
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value)))
    assert bridge.speech_feedback_report(GROUP)['samples'] == []
    monkeypatch.setattr(bridge, 'SPEECH_GATE_SEND_DEFAULT', 1)
    asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value)))
    assert len(bridge.speech_feedback_report(GROUP)['samples']) == 1


def test_readonly_endpoint_auth_limits_and_content_safe_fields(monkeypatch):
    bridge = setup(monkeypatch)
    register(bridge)
    local = SimpleNamespace(client=SimpleNamespace(host='127.0.0.1'), headers={})
    remote = SimpleNamespace(client=SimpleNamespace(host='198.51.100.2'), headers={})
    with pytest.raises(HTTPException) as exc:
        asyncio.run(bridge.admin_speech_feedback(remote, group_id=GROUP))
    assert exc.value.status_code == 403
    for limit in [0, 201]:
        with pytest.raises(HTTPException):
            asyncio.run(bridge.admin_speech_feedback(local, group_id=GROUP, limit=limit))
    report = asyncio.run(bridge.admin_speech_feedback(local, group_id=GROUP, limit=10))
    assert report['content_hidden'] and len(report['samples']) == 1
    assert not any(key in json.dumps(report) for key in ['reply_key', 'user_id', 'message_id', 'text', 'point'])


def test_broken_observer_does_not_change_send_success(monkeypatch):
    bridge, value = prepare(monkeypatch, p=1)
    monkeypatch.setattr(bridge, 'REACTION_EVENT_PROBE_ENABLED', True)
    def broken(*args, **kwargs):
        raise RuntimeError('synthetic observer failure')
    async def send(*args): return {'status': 'ok', 'data': {'message_id': 991}}
    monkeypatch.setattr(bridge, 'observe_speech_sent', broken)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    assert asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value)))['replied']
    assert bridge._runtime_counters['speech_feedback_errors'] >= 1


def test_probe_on_off_preserves_native_model_requests_and_send_and_keeps_only_stance(monkeypatch):
    from datetime import datetime
    from copy import deepcopy
    from qq_hermes_bridge import turn_understanding as tu
    from test_answer_agent import turn
    from test_speech_intent_agent import submit
    from test_speech_intent import proposal
    from test_speech_opportunity import group_understanding
    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls.fromtimestamp(1800000000, tz=tz)
    runs = []
    for enabled in (False, True):
        bridge = configure(monkeypatch)
        monkeypatch.setattr(bridge, 'REACTION_EVENT_PROBE_ENABLED', enabled)
        monkeypatch.setattr(bridge, 'SPEECH_FEEDBACK_PROBE', sf.Probe())
        monkeypatch.setattr(bridge, 'datetime', FixedDateTime)
        value = event()
        value['time'] = 1800000000
        bridge.remember_message(value)
        selected = bridge.reply_action_targets_for_event(value)
        replies = iter([turn(calls=[(tu.NAME, group_understanding(selected))]),
                        submit(proposal(point='这次我接一个虚构梗', target='group', stance='banter', evidence=[])),
                        turn(calls=[('choose_delivery', {})]),
                        turn('这云怕不是游丢了')])
        seen, sent = [], []
        async def complete(messages, schemas, **kwargs):
            seen.append((deepcopy(messages), deepcopy(schemas)))
            return next(replies)
        async def send(group, message):
            sent.append(message)
            return {'status': 'ok', 'data': {'message_id': 991}}
        monkeypatch.setattr(bridge.native_chat, 'complete', complete)
        monkeypatch.setattr(bridge, 'send_group_msg', send)
        result = asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value)))
        assert result['replied']
        report = bridge.speech_feedback_report(GROUP)
        if enabled:
            assert report['samples'][0]['stance'] == 'banter'
        else:
            assert report['samples'] == []
        assert '游丢了' not in json.dumps(report, ensure_ascii=False)
        assert '虚构梗' not in json.dumps(report, ensure_ascii=False)
        runs.append((seen, sent))
    assert runs[0] == runs[1]


def test_duplicate_short_feedback_does_not_double_count(monkeypatch):
    bridge = setup(monkeypatch)
    register(bridge)
    value = event()
    value['message'] = [{'type': 'text', 'data': {'text': '没懂'}}]
    asyncio.run(bridge.process_onebot_event(value))
    assert asyncio.run(bridge.process_onebot_event(value))['ignored'] == 'duplicate_event'
    assert bridge.speech_feedback_report(GROUP)['samples'][0]['feedback_counts'] == {'unclear': 1}


@pytest.mark.parametrize('data', [
    {'status': 'failed', 'data': {'message_id': 991}},
    {'ok': False, 'error': 'synthetic'}, {'status': 'ok', 'data': {}},
])
def test_failed_or_unidentifiable_send_is_not_a_feedback_target(monkeypatch, data):
    bridge = setup(monkeypatch)
    bridge.observe_speech_sent(GROUP, data, stance='answer', spontaneous=True)
    assert bridge.speech_feedback_report(GROUP)['tracked_replies'] == 0

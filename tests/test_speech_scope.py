"""Scoped preparation only; no deployment or human-acceptance claim."""
import asyncio

import pytest

from qq_hermes_bridge import config_utils
from test_direct_reply_inflight import load_bridge_module, make_at_event
from test_reply_actions import GROUP
from test_speech_opportunity import configure, event


@pytest.mark.parametrize('raw,expected', [('', None), ('101,202;303', frozenset({101,202,303})),
    ('invalid', frozenset()), ('0,-1', frozenset()), ('101,bad', frozenset({101}))])
def test_optional_scope_config_reuses_existing_parser_without_invalid_global_fallback(monkeypatch, raw, expected):
    monkeypatch.setattr(config_utils, 'load_dotenv', lambda _: None)
    monkeypatch.setenv('SPEECH_EXPERIMENT_GROUP_IDS', raw)
    bridge = load_bridge_module()
    assert bridge.SPEECH_EXPERIMENT_GROUP_IDS == expected


@pytest.mark.parametrize('selected', [True, False])
@pytest.mark.parametrize('standalone', [True, False])
def test_scoped_real_at_has_intent_only_in_selected_group(monkeypatch, selected, standalone):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'SPEECH_EXPERIMENT_GROUP_IDS', frozenset({GROUP}))
    monkeypatch.setattr(bridge, 'DIRECT_TURN_UNDERSTANDING_ENABLED', standalone)
    group = GROUP if selected else 7
    value = make_at_event(group_id=group, message_id=811)
    seen, sent = [], []
    async def run(*args, **kwargs):
        seen.append((kwargs['speech_intent'] is not None, kwargs['understanding'] is not None))
        return bridge.answer_agent.Answer(text='虚构回应', delivery=kwargs['targets'].default_delivery())
    async def send(group, message):
        sent.append(message)
        return {'status': 'ok', 'data': {'message_id': 991}}
    monkeypatch.setattr(bridge.answer_agent, 'run', run)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    result = asyncio.run(bridge.process_direct_reply_intent(group, {'event': value, 'trigger': 'at', 'user_text': '虚构消息'}))
    assert result['replied'] and len(sent) == 1 and seen == [(selected, selected or standalone)]
    assert bridge.build_admin_state(group)['speech_intent']['active'] == selected
    assert bridge.build_admin_state(group)['speech_gate']['active'] == selected


def test_other_group_keeps_old_ordinary_silence_without_lottery(monkeypatch):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'SPEECH_EXPERIMENT_GROUP_IDS', frozenset({7}))
    monkeypatch.setattr(bridge.speech_gate, 'opportunity_gate', lambda *a, **kw: pytest.fail('outside scope'))
    result = asyncio.run(bridge.process_onebot_event(event()))
    assert not result.get('queued') and result.get('ignored') != 'speech_gate_opportunity'


def test_scope_rollback_cancels_pending_opportunity_without_model_or_send(monkeypatch):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'SPEECH_EXPERIMENT_GROUP_IDS', frozenset({7}))
    async def forbidden(*a, **kw): pytest.fail('outside scope')
    monkeypatch.setattr(bridge.native_chat, 'complete', forbidden)
    monkeypatch.setattr(bridge, 'send_group_msg', forbidden)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, {'event': event(),
        'trigger': 'speech_opportunity', '_speech_opportunity': True}))
    assert result['ignored'] == 'speech_opportunity_disabled'


def test_probe_is_scoped_and_admin_does_not_publish_group_list(monkeypatch):
    from qq_hermes_bridge import speech_feedback
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'SPEECH_EXPERIMENT_GROUP_IDS', frozenset({GROUP}))
    monkeypatch.setattr(bridge, 'REACTION_EVENT_PROBE_ENABLED', True)
    monkeypatch.setattr(bridge, 'SPEECH_FEEDBACK_PROBE', speech_feedback.Probe())
    for group in (GROUP, 7):
        bridge.observe_speech_sent(group, {'status': 'ok', 'data': {'message_id': 991}}, stance='banter', spontaneous=True)
    assert len(bridge.speech_feedback_report(GROUP)['samples']) == 1
    assert bridge.speech_feedback_report(7)['samples'] == []
    assert not bridge.speech_feedback_report(7)['active']
    status = bridge.build_admin_state(GROUP)['speech_gate']
    assert status['scoped'] and status['scope_group_count'] == 1
    assert 'scope_groups' not in status


def test_scope_change_during_rate_wait_cancels_optional_send(monkeypatch):
    from test_speech_send_gate import prepare, queued
    bridge, value = prepare(monkeypatch, p=1)
    monkeypatch.setattr(bridge, 'SPEECH_EXPERIMENT_GROUP_IDS', frozenset({GROUP}))
    monkeypatch.setattr(bridge, 'MIN_SECONDS_BETWEEN_REPLIES', 30)
    monkeypatch.setitem(bridge._last_reply_at_by_group, GROUP, bridge.time.time())
    async def wait(_):
        monkeypatch.setattr(bridge, 'SPEECH_EXPERIMENT_GROUP_IDS', frozenset({7}))
    async def forbidden(*a, **kw): pytest.fail('removed from scope before send')
    monkeypatch.setattr(bridge.asyncio, 'sleep', wait)
    monkeypatch.setattr(bridge, 'send_group_msg', forbidden)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value)))
    assert result['ignored'] == 'speech_opportunity_disabled' and not result['replied']


@pytest.mark.parametrize('key', ['DIRECT_ANSWER_AGENT_ENABLED', 'DIRECT_REPLY_ACTIONS_ENABLED'])
def test_scope_never_enables_native_prerequisites(monkeypatch, key):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'SPEECH_EXPERIMENT_GROUP_IDS', frozenset({GROUP}))
    monkeypatch.setattr(bridge, key, False)
    assert not bridge.speech_intent_active(event()) and not bridge.speech_gate_active(event())

import asyncio

import pytest

from qq_hermes_bridge import native_chat, runtime_stats
from test_conversation_controller_runtime import configure
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP


def test_admin_distinguishes_preferred_controller_from_legacy_fallback(monkeypatch):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'DIRECT_TURN_UNDERSTANDING_ENABLED', True)
    monkeypatch.setattr(bridge, 'SPEECH_INTENT_ENABLED', True)
    monkeypatch.setattr(bridge, 'SPEECH_EXPERIMENT_GROUP_IDS', None)
    monkeypatch.setattr(bridge, 'CONSISTENCY_GUARD_ENABLED', True)
    monkeypatch.setattr(bridge, 'CONVERSATION_CANDIDATE_STAGE', 'context')
    state = bridge.build_admin_state(GROUP)
    assert state['answer_flow']['preferred_owner'] == 'controller'
    for key in ('direct_turn_understanding', 'speech_intent'):
        assert state[key]['eligible'] and state[key]['fallback_only'] and not state[key]['active']
    assert not state['speech_consistency']['active']
    monkeypatch.setattr(bridge, 'CONVERSATION_CANDIDATE_STAGE', 'release')
    assert bridge.build_admin_state(GROUP)['speech_consistency']['active']
    monkeypatch.setattr(bridge, 'CONVERSATION_CONTROLLER_ENABLED', False)
    state = bridge.build_admin_state(GROUP)
    assert state['answer_flow']['preferred_owner'] == 'legacy_understanding'
    assert state['direct_turn_understanding']['active'] and not state['direct_turn_understanding']['fallback_only']
    assert state['speech_intent']['active'] and state['speech_consistency']['active']


@pytest.mark.parametrize('mode,owner', [('controller', 'controller'), ('outside', 'legacy_understanding'),
                                     ('budget_fallback', 'legacy_understanding'), ('native', 'native')])
def test_selected_owner_is_recorded_from_actual_request_not_global_flags(monkeypatch, mode, owner):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'CONVERSATION_CANDIDATE_STAGE', 'context')
    monkeypatch.setattr(bridge, 'DIRECT_TURN_UNDERSTANDING_ENABLED', True)
    monkeypatch.setattr(bridge, 'model_fallback_available', lambda *a, **kw: False)
    event = make_at_event(message_id=51)
    if mode == 'outside':
        monkeypatch.setattr(bridge, 'CONVERSATION_VIEW_TEST_GROUP_ID', GROUP + 1)
    elif mode == 'native':
        monkeypatch.setattr(bridge, 'CONVERSATION_CONTROLLER_ENABLED', False)
        monkeypatch.setattr(bridge, 'DIRECT_TURN_UNDERSTANDING_ENABLED', False)
    elif mode == 'budget_fallback':
        monkeypatch.setattr(bridge.conversation_view, 'VIEW_WRAPPER_HEADROOM_CHARS', 0)
        monkeypatch.setattr(bridge, 'CONVERSATION_VIEW_ENABLED', False)
        baseline = bridge.build_prompt(event, '虚构问题')
        monkeypatch.setattr(bridge, 'DIRECT_PROMPT_TOTAL_BUDGET_CHARS', len(baseline) + 100)
        monkeypatch.setattr(bridge, 'CONVERSATION_VIEW_ENABLED', True)
    prompt = bridge.build_prompt(event, '虚构问题')
    if mode == 'budget_fallback':
        assert not prompt.view_refs
    stats = []
    monkeypatch.setattr(bridge, 'runtime_stat', lambda s, **d: stats.append(runtime_stats.sanitize_stat_fields(s, d)))
    async def complete(*args, **kwargs):
        return native_chat.Turn(False, reason='http_status', diagnostics={'http_status': 402, 'provider_error': 'private body'})
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    asyncio.run(bridge.generate_direct_agent_reply(prompt, GROUP, event, {}, '虚构问题'))
    rows = [r for r in stats if r['stat'] == 'answer_owner']
    assert len(rows) == 1 and rows[0]['owner'] == owner
    assert rows[0]['understanding'] == (owner == 'legacy_understanding')
    assert rows[0]['candidate_stage'] == ('context' if owner == 'controller' else '')
    models = [r for r in stats if r['stat'] == 'model_call']
    assert models and all(r['http_status'] == 402 for r in models)
    assert 'private body' not in str(stats)


def test_owner_statistics_do_not_accept_content_or_raw_ids():
    row = runtime_stats.sanitize_stat_fields('answer_owner', {'owner': 'private text',
        'candidate_stage': 'private text', 'group_id': 101, 'context': 'private text',
        'interaction_id': 'raw-id', 'understanding': False, 'intent': False})
    assert row == {'type': 'runtime_stat', 'stat': 'answer_owner', 'owner': 'unknown',
                   'candidate_stage': 'unknown', 'understanding': False, 'intent': False}

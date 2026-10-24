"""Invented F2 controls and real runtime seams; no provider or QQ traffic."""
import asyncio
import json

import pytest

from qq_hermes_bridge import reply_actions
from test_answer_agent import turn
from test_reply_actions import GROUP
from test_speech_intent_agent import run, submit, understand
from test_speech_intent import targets
from test_speech_opportunity import configure, event, group_understanding
from test_speech_send_gate import prepare, queued


def install_state(monkeypatch, bridge):
    from qq_hermes_bridge.speech_exit_state import State
    state = State()
    monkeypatch.setattr(bridge, 'SPEECH_EXIT_STATE', state)
    return state


def test_state_expiry_isolation_and_restart():
    from qq_hermes_bridge.speech_exit_state import State
    state = State()
    state.set('a' * 16, 1, now=100)
    state.set('b' * 16, 60, now=100)
    assert state.active('a' * 16, now=159.999)
    assert not state.active('a' * 16, now=160)
    assert state.active('b' * 16, now=160)
    state.clear('a' * 16)
    assert state.active('b' * 16, now=160)
    assert not State().active('b' * 16, now=160)
    assert not state.active('b' * 16, now=3700)


def test_new_at_invalidates_only_older_inflight_withdrawals():
    from qq_hermes_bridge.speech_exit_state import State
    state = State()
    state.set('a' * 16, 10, now=100)
    state.clear('a' * 16, now=110)
    assert state.set('a' * 16, 10, now=120, since=105) is None
    assert not state.active('a' * 16, now=120)
    assert state.set('a' * 16, 1, now=121, since=111) == 181
    assert state.active('a' * 16, now=121)
    assert not state.active('b' * 16, now=121)


def test_control_schema_is_opt_in_and_bounded():
    selected = targets()
    baseline = selected.control_schemas()
    assert 'opt_out_minutes' not in json.dumps(baseline)
    enabled = selected.control_schemas(opt_out_enabled=True)
    for schema in enabled:
        params = schema['function']['parameters']
        field = params['properties']['opt_out_minutes']
        assert field['type'] == 'integer' and field['minimum'] == 1 and field['maximum'] == 60
        assert 'opt_out_minutes' not in params.get('required', [])
    assert selected.control_schemas() == baseline


@pytest.mark.parametrize('minutes', [0, 61, -1, True, 1.5, '10', None])
def test_invalid_exit_field_is_repaired_without_committing(minutes):
    committed = []
    result, _, _, _, _ = run([
        understand(), submit(), turn(calls=[('skip_reply', {'opt_out_minutes': minutes})]),
        turn(calls=[('skip_reply', {})]),
    ], opportunity=True, commit_opt_out=committed.append)
    assert not result.text and result.delivery.action == 'silence' and not committed


@pytest.mark.parametrize('control,minutes', [('skip_reply', 1), ('skip_reply', 60), ('choose_delivery', 10)])
def test_valid_exit_control_commits_only_after_acceptance(control, minutes):
    committed = []
    responses = [understand(), submit(), turn(calls=[(control, {'opt_out_minutes': minutes})])]
    if control == 'choose_delivery':
        responses.append(turn('虚构退场说明'))
    result, _, _, _, _ = run(responses, opportunity=True, commit_opt_out=committed.append)
    assert committed == [minutes]
    assert bool(result.text) == (control == 'choose_delivery')


@pytest.mark.parametrize('bad', [
    turn('混合正文', calls=[('skip_reply', {'opt_out_minutes': 10})]),
    turn(calls=[('choose_delivery', {'opt_out_minutes': 10})], truncated=True),
    turn(calls=[('choose_delivery', {'opt_out_minutes': 10, 'reply_to': 'invented-foreign'})]),
])
def test_invalid_control_cannot_commit_exit(bad):
    committed = []
    result, _, _, _, _ = run([understand(), submit(), bad, turn(calls=[('skip_reply', {})])],
                             opportunity=True, commit_opt_out=committed.append)
    assert not result.text and not committed


@pytest.mark.parametrize('enabled', [False, True])
def test_absent_field_never_commits_and_disabled_schemas_are_unchanged(enabled):
    committed = []
    replies = ([understand(), submit()] if enabled else []) + [turn(calls=[('skip_reply', {})])]
    result, seen, _, _, _ = run(replies, enabled=enabled, commit_opt_out=committed.append)
    assert result.delivery.action == 'silence' and not committed
    if not enabled:
        assert 'opt_out_minutes' not in json.dumps(seen)


def test_disabled_path_rejects_invented_exit_field():
    committed = []
    result, _, _, _, _ = run([turn(calls=[('skip_reply', {'opt_out_minutes': 10})]),
                              turn(calls=[('skip_reply', {})])],
                             enabled=False, commit_opt_out=committed.append)
    assert result.delivery.action == 'silence' and not committed


def test_real_at_can_commit_exit_and_speak_without_extra_round():
    committed = []
    result, seen, _, _, _ = run([understand(), submit(),
        turn('虚构退场说明', calls=[('choose_delivery', {'opt_out_minutes': 10})])],
        required=True, commit_opt_out=committed.append)
    assert result.text == '虚构退场说明' and len(seen) == 3 and committed == [10]


def test_real_at_cannot_commit_exit_through_forbidden_silence():
    committed = []
    result, _, _, _, _ = run([understand(), submit(),
        turn(calls=[('skip_reply', {'opt_out_minutes': 10})]), turn('虚构回应')],
        required=True, commit_opt_out=committed.append)
    assert result.text == '虚构回应' and not committed


@pytest.mark.parametrize('name', [False, True])
def test_active_exit_blocks_entry_before_model_or_lottery(monkeypatch, name):
    bridge = configure(monkeypatch)
    state = install_state(monkeypatch, bridge)
    monkeypatch.setattr(bridge, 'PROACTIVE_NAME_TRIGGERS', ('esti',))
    value = event()
    if name:
        value['message'] = [{'type': 'text', 'data': {'text': 'esti，虚构问题'}}]
    state.set(bridge.speech_feedback_group_hash(GROUP), 10, now=bridge.time.time())
    async def forbidden(*args, **kwargs):
        pytest.fail('withdrawn group cannot generate or send')
    monkeypatch.setattr(bridge.native_chat, 'complete', forbidden)
    monkeypatch.setattr(bridge, 'send_group_msg', forbidden)
    monkeypatch.setattr(bridge.speech_gate, 'opportunity_gate', lambda *a, **k: pytest.fail('exit before lottery'))
    result = asyncio.run(bridge.process_onebot_event(value))
    assert result['ignored'] == 'speech_opt_out' and not result.get('queued')
    assert bridge._runtime_counters['speech_opt_out_skip'] == 1


def test_model_skip_commits_state_and_blocks_next_message(monkeypatch):
    from qq_hermes_bridge import turn_understanding as tu
    bridge = configure(monkeypatch)
    state = install_state(monkeypatch, bridge)
    value = event()
    selected = bridge.reply_action_targets_for_event(value)
    responses = iter([turn(calls=[(tu.NAME, group_understanding(selected))]), submit(),
                      turn(calls=[('skip_reply', {'opt_out_minutes': 10})])])
    async def complete(*args, **kwargs):
        return next(responses)
    async def forbidden(*args, **kwargs):
        pytest.fail('skip cannot send')
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    monkeypatch.setattr(bridge, 'send_group_msg', forbidden)
    async def scenario():
        await bridge.process_onebot_event(value)
        await bridge.wait_reply_worker(GROUP)
        assert state.active(bridge.speech_feedback_group_hash(GROUP), now=bridge.time.time())
        return await bridge.process_onebot_event({**event(), 'message_id': 772})
    assert asyncio.run(scenario())['ignored'] == 'speech_opt_out'


def test_real_at_clears_exit_at_arrival_and_still_sends(monkeypatch):
    bridge, value = prepare(monkeypatch, actual_at=True, p=0)
    state = install_state(monkeypatch, bridge)
    key = bridge.speech_feedback_group_hash(GROUP)
    state.set(key, 10, now=bridge.time.time())
    sent = []
    async def send(*args):
        sent.append(args)
        return {'status': 'ok', 'data': {'message_id': 991}}
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    async def scenario():
        await bridge.process_onebot_event(value)
        assert not state.active(key, now=bridge.time.time())
        await bridge.wait_reply_worker(GROUP)
    asyncio.run(scenario())
    assert len(sent) == 1


@pytest.mark.parametrize('name', [False, True])
def test_exit_set_during_rate_wait_suppresses_queued_candidate(monkeypatch, name):
    bridge, value = prepare(monkeypatch, p=1)
    state = install_state(monkeypatch, bridge)
    before = bridge.time.time()
    monkeypatch.setattr(bridge, 'MIN_SECONDS_BETWEEN_REPLIES', 10)
    monkeypatch.setitem(bridge._last_reply_at_by_group, GROUP, before)
    async def wait(_):
        state.set(bridge.speech_feedback_group_hash(GROUP), 10, now=bridge.time.time())
    async def forbidden(*args, **kwargs):
        pytest.fail('queued candidate must recheck exit before QQ')
    monkeypatch.setattr(bridge.asyncio, 'sleep', wait)
    monkeypatch.setattr(bridge, 'send_group_msg', forbidden)
    intent = queued(value)
    if name:
        intent['_speech_name_mention'] = True
    traces = []
    monkeypatch.setattr(bridge, 'emit_dialogue_turn_trace', lambda **kw: traces.append(kw))
    outcome = asyncio.run(bridge.process_direct_reply_intent(GROUP, intent))
    assert outcome['ignored'] == 'speech_opt_out' and outcome['ok']
    assert bridge._last_reply_at_by_group[GROUP] == before
    assert traces[-1]['outcome'] is bridge.dialogue_turn_trace.TurnOutcome.SILENT
    assert traces[-1]['outcome_status'] is bridge.dialogue_turn_trace.TurnStatus.OK


def test_disabled_exit_has_no_effect_on_legacy_send(monkeypatch):
    bridge, value = prepare(monkeypatch, enabled=False, p=1)
    monkeypatch.setattr(bridge, 'SPEECH_INTENT_ENABLED', False)
    state = install_state(monkeypatch, bridge)
    state.set(bridge.speech_feedback_group_hash(GROUP), 10, now=bridge.time.time())
    sent = []
    async def send(*args):
        sent.append(args)
        return {'status': 'ok', 'data': {'message_id': 991}}
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    assert asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value, opportunity=False)))['replied']
    assert len(sent) == 1


def test_current_exit_statement_can_send_but_next_name_cannot(monkeypatch):
    from qq_hermes_bridge import turn_understanding as tu
    bridge = configure(monkeypatch)
    state = install_state(monkeypatch, bridge)
    monkeypatch.setattr(bridge, 'PROACTIVE_NAME_TRIGGERS', ('esti',))
    value = event()
    selected = bridge.reply_action_targets_for_event(value)
    responses = iter([turn(calls=[(tu.NAME, group_understanding(selected))]), submit(),
        turn(calls=[('choose_delivery', {'opt_out_minutes': 10})]), turn('虚构退场说明')])
    sent = []
    async def complete(*args, **kwargs):
        return next(responses)
    async def send(*args):
        assert state.active(bridge.speech_feedback_group_hash(GROUP), now=bridge.time.time())
        sent.append(args)
        return {'status': 'ok', 'data': {'message_id': 991}}
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    async def scenario():
        await bridge.process_onebot_event(value)
        await bridge.wait_reply_worker(GROUP)
        name = {**event(), 'message_id': 772, 'message': [{'type': 'text', 'data': {'text': 'esti，虚构提问'}}]}
        return await bridge.process_onebot_event(name)
    assert asyncio.run(scenario())['ignored'] == 'speech_opt_out' and len(sent) == 1


def test_expired_state_and_other_group_state_do_not_block_entry(monkeypatch):
    bridge = configure(monkeypatch)
    state = install_state(monkeypatch, bridge)
    state.set(bridge.speech_feedback_group_hash(GROUP), 1, now=bridge.time.time() - 61)
    state.set(bridge.speech_feedback_group_hash(7), 10, now=bridge.time.time())
    actions = []
    async def execute(action):
        actions.append(action)
        return {'ok': True, 'queued': True}
    monkeypatch.setattr(bridge, 'execute_route_action', execute)
    assert asyncio.run(bridge.process_onebot_event(event()))['queued']
    assert len(actions) == 1


def test_actual_at_remains_exempt_if_state_changes_during_rate_wait(monkeypatch):
    bridge, value = prepare(monkeypatch, actual_at=True, p=0)
    state = install_state(monkeypatch, bridge)
    monkeypatch.setattr(bridge, 'MIN_SECONDS_BETWEEN_REPLIES', 10)
    monkeypatch.setitem(bridge._last_reply_at_by_group, GROUP, bridge.time.time())
    async def wait(_):
        state.set(bridge.speech_feedback_group_hash(GROUP), 10, now=bridge.time.time())
    sent = []
    async def send(*args):
        sent.append(args)
        return {'status': 'ok', 'data': {'message_id': 991}}
    monkeypatch.setattr(bridge.asyncio, 'sleep', wait)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    assert asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value, opportunity=False)))['replied']
    assert len(sent) == 1


def test_at_dequeue_clears_exit_committed_by_older_queued_work(monkeypatch):
    bridge, value = prepare(monkeypatch, actual_at=True, p=0)
    state = install_state(monkeypatch, bridge)
    key = bridge.speech_feedback_group_hash(GROUP)
    bridge.resume_speech_on_at(value)
    state.set(key, 10, now=bridge.time.time())
    async def send(*args):
        assert not state.active(key, now=bridge.time.time())
        return {'status': 'ok', 'data': {'message_id': 991}}
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    assert asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value, opportunity=False)))['replied']


def test_recall_clears_only_affected_group_exit(monkeypatch):
    bridge = configure(monkeypatch)
    state = install_state(monkeypatch, bridge)
    key = bridge.speech_feedback_group_hash(GROUP)
    other = bridge.speech_feedback_group_hash(7)
    state.set(key, 10, now=bridge.time.time())
    state.set(other, 10, now=bridge.time.time())
    asyncio.run(bridge.process_onebot_event({'post_type': 'notice', 'notice_type': 'group_recall',
        'group_id': GROUP, 'message_id': 771, 'user_id': 111}))
    assert not state.active(key, now=bridge.time.time())
    assert state.active(other, now=bridge.time.time())


def test_disabled_recall_does_not_collect_group_timestamps(monkeypatch):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'SPEECH_INTENT_ENABLED', False)
    state = install_state(monkeypatch, bridge)
    asyncio.run(bridge.process_onebot_event({'post_type': 'notice', 'notice_type': 'group_recall',
        'group_id': GROUP, 'message_id': 771, 'user_id': 111}))
    assert not state._until and not state._cleared_at


def test_exit_logs_are_content_safe_after_real_sanitizers(monkeypatch):
    bridge = configure(monkeypatch)
    logged, stats = [], []
    monkeypatch.setattr(bridge.logging_utils, 'log', lambda obj, **kwargs: logged.append(obj))
    monkeypatch.setattr(bridge, 'runtime_stat', lambda name, **fields:
        stats.append(bridge.runtime_stats.sanitize_stat_fields(name, fields)))
    bridge.record_speech_opt_out(GROUP, 'set')
    bridge.record_speech_opt_out(GROUP, 'skip')
    assert len(logged) == len(stats) == 2
    assert all(set(row) == {'type', 'group_hash', 'count'} for row in logged)
    assert all(set(row) == {'type', 'stat', 'group_hash', 'count'} for row in stats)
    assert str(GROUP) not in json.dumps([logged, stats])
    assert logged[0]['group_hash'] == stats[0]['group_hash']


def test_new_exit_during_quote_fallback_revokes_current_statement_exemption(monkeypatch):
    bridge, value = prepare(monkeypatch, p=1, quote=True)
    state = install_state(monkeypatch, bridge)
    original_generate = bridge.generate_direct_agent_reply
    key = bridge.speech_feedback_group_hash(GROUP)
    async def generate(*args, **kwargs):
        result, search = await original_generate(*args, **kwargs)
        result['_speech_opt_out_until'] = state.set(key, 10, now=bridge.time.time())
        return result, search
    sent = []
    async def send(*args):
        sent.append(args)
        state.set(key, 20, now=bridge.time.time())
        return {'status': 'failed', 'retcode': 1200}
    monkeypatch.setattr(bridge, 'generate_direct_agent_reply', generate)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value)))
    assert result['ignored'] == 'speech_opt_out' and len(sent) == 1


def test_queued_optional_work_does_not_generate_after_another_exit(monkeypatch):
    bridge, value = prepare(monkeypatch, p=1)
    state = install_state(monkeypatch, bridge)
    state.set(bridge.speech_feedback_group_hash(GROUP), 10, now=bridge.time.time())
    async def forbidden(*args, **kwargs):
        pytest.fail('queued optional work must recheck withdrawal before generation')
    monkeypatch.setattr(bridge, 'generate_direct_agent_reply', forbidden)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, queued(value)))
    assert result['ignored'] == 'speech_opt_out'


@pytest.mark.parametrize('kind', ['self', 'all', 'other', 'embedded'])
def test_non_obligatory_mentions_cannot_clear_withdrawal(monkeypatch, kind):
    bridge = configure(monkeypatch)
    state = install_state(monkeypatch, bridge)
    key = bridge.speech_feedback_group_hash(GROUP)
    state.set(key, 10, now=bridge.time.time())
    value = event(actual_at=kind == 'self')
    if kind == 'self':
        value['user_id'] = value['self_id']
    elif kind in {'all', 'other'}:
        value['message'].append({'type': 'at', 'data': {'qq': 'all' if kind == 'all' else '222'}})
    else:
        value['message'] = [{'type': 'text', 'data': {'text': 'esti，文字里的@esti'}}]
    async def forbidden(*args, **kwargs):
        pytest.fail('non-obligatory mention cannot generate while withdrawn')
    monkeypatch.setattr(bridge.native_chat, 'complete', forbidden)
    asyncio.run(bridge.process_onebot_event(value))
    assert state.active(key, now=bridge.time.time())

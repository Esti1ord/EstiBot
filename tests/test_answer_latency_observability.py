import asyncio
from copy import deepcopy

import pytest

from qq_hermes_bridge import answer_agent, runtime_stats
from test_answer_agent import turn
from test_conversation_controller_runtime import configure
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP


def test_deadline_timeout_is_not_mislabeled_transport_failure():
    async def complete(*args):
        raise TimeoutError()
    async def execute(*args):
        pytest.fail('no tool requested')
    result = asyncio.run(answer_agent.run([{'role': 'user', 'content': 'private input'}],
        tools=[], complete=complete, execute=execute, accept=bool, repair=lambda _: 'repair'))
    assert result.reason == 'timeout' and result.rounds == 1 and not result.text


def test_runtime_model_and_tool_durations_join_only_their_request(monkeypatch):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'CONVERSATION_CANDIDATE_STAGE', 'context')
    stats = []
    monkeypatch.setattr(bridge, 'runtime_stat', lambda s, **d: stats.append(runtime_stats.sanitize_stat_fields(s, d)))
    counts = {}
    async def one(mid):
        event = make_at_event(message_id=mid)
        return await bridge.generate_direct_agent_reply(bridge.build_prompt(event, '计算8乘7'), GROUP, event, {}, '计算8乘7')
    async def complete(messages, tools, **kwargs):
        # Sessions belong to independent requests, even while the model awaits.
        key = id(messages)
        counts[key] = counts.get(key, 0) + 1
        await asyncio.sleep(0)
        if counts[key] == 1:
            return turn(calls=[('calculate', {'expression': '8*7'})])
        if counts[key] == 2:
            return turn(calls=[('choose_delivery', {'turn_plan': {'point': '结果56', 'focus_refs': ['o1'],
                'action': 'answer', 'addressee': {'kind': 'group', 'ref': ''}}})])
        return turn('56。')
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    async def run():
        return await asyncio.gather(one(51), one(52))
    results = asyncio.run(run())
    assert all(r[0]['ok'] for r in results)
    for mid in (51, 52):
        key = bridge.runtime_interaction_id(make_at_event(message_id=mid))
        model = [r for r in stats if r['stat'] == 'model_call' and r.get('interaction_id') == key]
        tool = [r for r in stats if r['stat'] == 'answer_tool' and r.get('interaction_id') == key]
        assert len(model) == 3 and len(tool) == 1
        assert all(r['duration_ms'] >= 0 for r in model + tool)
        assert tool[0]['tool'] == 'calculate' and tool[0]['returned'] is True
    assert '计算8乘7' not in str(stats) and 'expression' not in str(stats)


def test_interrupted_provider_attempt_records_duration_and_propagates_cancellation(monkeypatch):
    bridge = configure(monkeypatch)
    event = make_at_event(message_id=51)
    stats = []
    monkeypatch.setattr(bridge, 'runtime_stat', lambda s, **d: stats.append((s, deepcopy(d))))
    async def complete(*args, **kwargs):
        raise asyncio.CancelledError()
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(bridge.generate_direct_agent_reply(bridge.build_prompt(event, 'private content'), GROUP, event, {}, 'private content'))
    attempts = [d for s, d in stats if s == 'model_call']
    assert len(attempts) == 1 and attempts[0]['error'] == 'interrupted'
    assert attempts[0]['interaction_id'] == bridge.runtime_interaction_id(event)
    assert not attempts[0]['ok'] and attempts[0]['duration_ms'] >= 0
    assert 'private content' not in str(attempts)

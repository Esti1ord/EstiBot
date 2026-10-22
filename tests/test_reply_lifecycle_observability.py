import asyncio
import pytest
from test_direct_reply_inflight import load_bridge_module, configure_bridge


def test_direct_activity_has_one_request_owner_even_with_overlapping_callers(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    group = 123
    started = {i: asyncio.Event() for i in (1, 2)}
    release = {i: asyncio.Event() for i in (1, 2)}
    async def process(group_id, intent, **kwargs):
        started[intent['tag']].set()
        await release[intent['tag']].wait()
        return {'ok': True}
    monkeypatch.setattr(bridge, '_process_direct_reply_intent', process)
    async def run():
        first = asyncio.create_task(bridge.process_direct_reply_intent(group, {'tag': 1}))
        second = asyncio.create_task(bridge.process_direct_reply_intent(group, {'tag': 2}))
        await asyncio.wait_for(asyncio.gather(*(x.wait() for x in started.values())), 2)
        assert len(bridge._direct_reply_inflight_groups[group]) == 2
        assert bridge._admin_group_state(group, 1000)['direct_inflight'] is True
        release[1].set()
        await first
        assert len(bridge._direct_reply_inflight_groups[group]) == 1
        second.cancel()
        with pytest.raises(asyncio.CancelledError):
            await second
        assert group not in bridge._direct_reply_inflight_groups
        assert bridge._admin_group_state(group, 1000)['direct_inflight'] is False
    asyncio.run(run())


def test_deprecated_scoring_and_allowlist_values_are_not_parsed(monkeypatch):
    for key in ('PROACTIVE_BURST_MESSAGE_THRESHOLD', 'PROACTIVE_BURST_USER_THRESHOLD',
                'PROACTIVE_SCORE_BURST', 'PROACTIVE_SCORE_MULTI_USER', 'SELF_LEARNING_ALLOWED_GROUP_IDS'):
        monkeypatch.setenv(key, 'retired-value')
    bridge = load_bridge_module()
    assert bridge.SELF_LEARNING_CONFIG.allowed_group_ids == frozenset()

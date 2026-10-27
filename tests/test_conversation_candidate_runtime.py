"""Before-send cancellation preserves duration without a platform send."""
import asyncio
import pytest
from test_conversation_controller_runtime import configure
from test_reply_actions import GROUP


def test_suppressed_send_still_records_wait_measurement_without_sending(monkeypatch):
    bridge=configure(monkeypatch)
    stats=[]
    monkeypatch.setattr(bridge,'emit_perf_stat',lambda name,**fields:stats.append((name,fields)))
    monkeypatch.setattr(bridge,'MIN_SECONDS_BETWEEN_REPLIES',0)
    before=bridge._last_reply_at_by_group.get(GROUP)
    async def forbidden(*args,**kwargs):pytest.fail('suppressed source must not send')
    monkeypatch.setattr(bridge,'send_group_msg',forbidden)
    data,suppressed=asyncio.run(bridge.send_group_msg_rate_limited(GROUP,'private body',
        before_send=lambda:'controller_source_changed'))
    assert suppressed and data=={'ok':True,'suppressed_reason':'controller_source_changed'}
    assert bridge._last_reply_at_by_group.get(GROUP)==before
    assert len(stats)==1 and 'rate_limit_wait_ms' in stats[0][1]
    assert stats[0][1]['ok'] is False
    assert stats[0][1]['suppressed_before_send'] is True
    assert stats[0][1]['suppressed_duplicate'] is False
    assert 'private body' not in str(stats)

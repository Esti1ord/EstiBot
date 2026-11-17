"""Restored command paths bypass model admission and preserve access checks."""
import asyncio

import pytest

from test_jrrp_command_ingress import prepare
from test_group_moderation import setup, command_event, GROUP, USER


@pytest.mark.parametrize('text', ['/stat', 'STAT'])
def test_stat_works_without_model(monkeypatch, tmp_path, text):
    b, event, sent = prepare(monkeypatch, tmp_path, text)
    async def build(*a): return '当前状态\n主模型：测试'
    monkeypatch.setattr(b, 'build_stat_command_reply', build)
    result = asyncio.run(b.process_onebot_event(event))
    assert result['replied'] and len(sent) == 1
    assert sent[0][3] == 'stat' and sent[0][1].startswith('当前状态')
    assert not b.JRRP_STATE_FILE.exists()


def test_moderation_ingress_authority_scope_dedup_and_unblock(monkeypatch, tmp_path):
    b, sent = setup(monkeypatch, tmp_path)
    def forbidden(*a, **kw): pytest.fail('moderation command reached chat model')
    monkeypatch.setattr(b, 'should_trigger_direct_reply', forbidden)
    async def run():
        denied = await b.process_onebot_event(command_event(sender=222, mid=800))
        assert denied['replied'] and not b.GROUP_MODERATION.blocked(GROUP, USER)
        event = command_event(mid=801)
        assert (await b.process_onebot_event(event))['replied']
        assert b.GROUP_MODERATION.blocked(GROUP, USER)
        assert not b.GROUP_MODERATION.blocked(GROUP + 1, USER)
        assert (await b.process_onebot_event(event))['ignored'] == 'duplicate_event'
        assert (await b.process_onebot_event(command_event('/取消屏蔽', mid=802)))['replied']
        assert not b.GROUP_MODERATION.blocked(GROUP, USER)
        assert (await b.process_onebot_event({**command_event(mid=803), 'message_type': 'private'}))['ignored'] == 'not_group_message'
    asyncio.run(run())
    assert len(sent) == 3

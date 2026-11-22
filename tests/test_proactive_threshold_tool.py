"""Per-group operator settings, with temporary storage and mocked model/QQ I/O."""
import asyncio
import json

import pytest

from qq_hermes_bridge import atmosphere_observer as ao
from test_action_tools import call, executor
from test_answer_agent import turn
from test_atmosphere_observer import rows, turn as observation
from test_conversation_controller import submit
from test_reply_actions import GROUP
from test_text_sending import bodies, finish, scenario


def test_saved_threshold_overrides_env_and_survives_new_settings(tmp_path):
    settings = ao.Settings(threshold=70, thresholds_by_group={101: 80})
    assert ao.group_threshold(tmp_path, 101, settings) == 80
    ao.save_group_threshold(tmp_path, 101, 60)
    assert ao.group_threshold(tmp_path, 101, settings) == 60
    assert ao.group_threshold(tmp_path, 102, settings) == 70
    assert ao.group_threshold(tmp_path, 101, ao.Settings()) == 60
    path = tmp_path / '101' / 'atmosphere.json'
    assert path.stat().st_mode & 0o777 == 0o600
    path.unlink()
    assert ao.group_threshold(tmp_path, 101, settings) == 80


def test_failed_save_preserves_previous_value(monkeypatch, tmp_path):
    ao.save_group_threshold(tmp_path, 101, 65)
    def fail(*args): raise OSError('invented failure')
    monkeypatch.setattr(ao.os, 'replace', fail)
    with pytest.raises(OSError):
        ao.save_group_threshold(tmp_path, 101, 40)
    assert ao.group_threshold(tmp_path, 101, ao.Settings()) == 65
    assert not list((tmp_path / '101').glob('.atmosphere-*'))


def test_existing_observer_reads_updated_threshold_and_direct_at_bypasses_it(tmp_path):
    async def run():
        records, dispatched = [], []
        settings = ao.Settings(enabled=True, send_enabled=True, interval_seconds=.001)
        async def complete(*args, **kwargs): return observation(urge=65)
        observer = ao.Observer(settings, None, snapshot=lambda _: ('角色', rows(), 0),
            available=lambda *a: True, busy=lambda *a: False,
            record=lambda e, d: records.append(d), complete=complete,
            dispatch=lambda g, e, t: dispatched.append((g, t)) or {'queued': True},
            threshold_for=lambda group: ao.group_threshold(tmp_path, group, settings))
        observer.notify(101, {'message_id': 1})
        await observer.states[101].task
        assert not dispatched and records[-1]['threshold'] == 70
        ao.save_group_threshold(tmp_path, 101, 60)
        observer.notify(101, {'message_id': 1})
        await observer.states[101].task
        assert dispatched == [(101, 'ambient')]
        assert records[-1]['threshold'] == observer.status(101)['threshold'] == 60
        assert observer.status(102)['threshold'] == 70
        ao.save_group_threshold(tmp_path, 101, 100)
        assert observer.notify(101, {'message_id': 2}, trigger='at')['queued']
        assert dispatched[-1] == (101, 'at')
        await observer.close()
    asyncio.run(run())


@pytest.mark.parametrize('admin', [False, True])
def test_only_authenticated_operator_can_change_current_group(monkeypatch, tmp_path, admin):
    b, event, _, _, sent, execute = executor(monkeypatch, admin=admin)
    monkeypatch.setattr(b, 'GROUP_CONFIG_DIR', tmp_path)
    monkeypatch.setattr(b, 'ATMOSPHERE_SETTINGS', ao.Settings())
    event['sender'] = {'nickname': '管理员', 'role': 'owner', 'user_id': 999}
    async def run():
        result = await execute('set_proactive_threshold', threshold=55)
        assert result['status'] == ('sent' if admin else 'forbidden')
        assert b.atmosphere_threshold(GROUP) == (55 if admin else 70)
        assert b.atmosphere_threshold(GROUP + 1) == 70
        if admin:
            assert (await execute('set_proactive_threshold', threshold=55)) == result
    asyncio.run(run())
    assert len(sent) == int(admin)


@pytest.mark.parametrize('args', [{'threshold': -1}, {'threshold': 101}, {'threshold': True},
    {'threshold': 60.5}, {'threshold': '60'}, {'threshold': 60, 'group_id': 102}])
def test_invalid_values_and_cross_group_arguments_do_not_write(monkeypatch, tmp_path, args):
    b, _, _, _, sent, execute = executor(monkeypatch, admin=True)
    monkeypatch.setattr(b, 'GROUP_CONFIG_DIR', tmp_path)
    assert asyncio.run(execute('set_proactive_threshold', **args))['status'] == 'invalid_arguments'
    assert not list(tmp_path.iterdir()) and not sent


def test_storage_error_does_not_claim_success(monkeypatch, tmp_path):
    b, _, _, _, sent, execute = executor(monkeypatch, admin=True)
    monkeypatch.setattr(b, 'GROUP_CONFIG_DIR', tmp_path)
    ao.save_group_threshold(tmp_path, GROUP, 65)
    def fail(*args): raise OSError('private diagnostic')
    monkeypatch.setattr(ao, 'save_group_threshold', fail)
    result = asyncio.run(execute('set_proactive_threshold', threshold=50))
    assert result['status'] == 'sent'
    assert '未能保存' in bodies(sent)[0] and 'private diagnostic' not in bodies(sent)[0]
    assert b.atmosphere_threshold(GROUP) == 65


@pytest.mark.parametrize('admin', [False, True])
def test_main_model_tool_visibility_and_completion(monkeypatch, tmp_path, admin):
    def setup(b):
        monkeypatch.setattr(b, 'BOT_ADMIN_IDS', frozenset({111}) if admin else frozenset())
        monkeypatch.setattr(b, 'GROUP_CONFIG_DIR', tmp_path)
        monkeypatch.setattr(b, 'ATMOSPHERE_SETTINGS', ao.Settings())
    replies = [call('set_proactive_threshold', threshold=60), finish()] if admin else [submit(), turn('你好。')]
    b, result, sent, seen, _, _ = scenario(monkeypatch, replies, setup=setup)
    assert result['replied'] and len(sent) == 1
    assert ('set_proactive_threshold' in {t['function']['name'] for t in seen[0][1]}) is admin
    assert b.atmosphere_threshold(GROUP) == (60 if admin else 70)
    if admin:
        assert bodies(sent) == ['本群主动发言阈值已设为 60/100。'] and len(seen) == 2


def test_stat_command_and_tool_show_same_live_threshold(monkeypatch, tmp_path):
    b, event, _, _, sent, execute = executor(monkeypatch, admin=True)
    monkeypatch.setattr(b, 'GROUP_CONFIG_DIR', tmp_path)
    monkeypatch.setattr(b, 'ATMOSPHERE_SETTINGS', ao.Settings(enabled=True, send_enabled=True))
    monkeypatch.setattr(b, 'conversation_controller_active', lambda e: True)
    monkeypatch.setattr(b.model_usage, 'last_successful_models', lambda routes: {'models': {}})
    monkeypatch.setattr(b, 'RUNTIME_STATS_FILE', tmp_path / 'missing.jsonl')
    async def run():
        await execute('set_proactive_threshold', threshold=45)
        card = await b.build_stat_command_reply(GROUP, event)
        assert '主动发言：开｜阈值 45/100' in card
        assert '越低' not in card
        result = await execute('stat')
        assert result['status'] == 'sent' and result['text'] == card
    asyncio.run(run())
    assert len(sent) == 2

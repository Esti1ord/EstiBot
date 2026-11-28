import asyncio
from datetime import date
import json

import pytest

from qq_hermes_bridge import daily_report, fun_commands
from test_draw_command import configure, GROUP
from test_fun_commands import owner, add, NOW


def setup_runtime(monkeypatch, command='/日报'):
    bridge, event = configure(monkeypatch)
    event['message'] = [{'type': 'text', 'data': {'text': command}}]
    monkeypatch.setattr(bridge, 'FUN_GROUPS', frozenset({GROUP}))
    monkeypatch.setattr(bridge, 'FUN_DAILY_MODEL_ENABLED', True)
    monkeypatch.setattr(bridge, 'FUN_JOBS', fun_commands.Jobs())
    return bridge, event


@pytest.mark.parametrize('mode', ['ok', 'no_receipt', 'uncertain', 'before_send_recall', 'disabled_during_render'])
def test_daily_dispatch_sends_once_and_checks_sources_at_send(monkeypatch, mode):
    bridge, event = setup_runtime(monkeypatch)
    sent = []
    monkeypatch.setattr(bridge, 'prepare_daily_report', lambda *args: {'count': 1, 'day': '2026-11-09'})
    monkeypatch.setattr(bridge, 'generate_daily_report', lambda *args: {'fallback': False})
    def render(snapshot, report, *, persona):
        assert persona == bridge.persona_bundle_for_prompt(GROUP)
        if mode == 'disabled_during_render':
            bridge.FUN_GROUPS = frozenset()
        return b'invented-rendered-png'
    monkeypatch.setattr(daily_report, 'render', render)
    async def send(group, message, *, before_send, **kwargs):
        assert group == GROUP
        if any(p['type'] == 'image' for p in message) and mode == 'before_send_recall':
            bridge._reply_trace_epochs[GROUP] = 1
        if before_send():
            return {}, True
        sent.append(message)
        if any(p['type'] == 'image' for p in message):
            if mode == 'no_receipt': return {'status': 'ok', 'data': {}}, False
            if mode == 'uncertain': return {'error': 'timeout'}, False
        return {'status': 'ok', 'data': {'message_id': 91}}, False
    monkeypatch.setattr(bridge, 'send_group_msg_rate_limited', send)
    async def run():
        action = bridge.select_command_action(event, '', GROUP)
        assert action['command'] == 'daily'
        assert (await bridge.execute_command_action(GROUP, event, action))['status'] == 'accepted'
        await next(iter(bridge.FUN_JOBS.active.values()))[1]
        images = [m for m in sent if any(p['type'] == 'image' for p in m)]
        assert len(images) == (0 if mode in {'before_send_recall', 'disabled_during_render'} else 1)
        if images:
            assert images[0][0] == {'type': 'reply', 'data': {'id': '701'}}
        if mode in {'uncertain', 'no_receipt'}:
            assert '没有确认送达' in sent[-1][-1]['data']['text']
        await bridge.FUN_JOBS.close()
    asyncio.run(run())


def test_group_gate_and_help_never_start_work(monkeypatch):
    bridge, event = setup_runtime(monkeypatch, '/日报')
    sent = []
    async def notice(event, text, **kwargs):
        sent.append(text)
        return {'ok': True}
    monkeypatch.setattr(bridge, 'fun_notice', notice)
    async def run():
        await bridge.submit_fun_command({**event, 'group_id': GROUP+1})
        await bridge.submit_fun_command({**event, 'message': '/日报 帮助'})
        await bridge.submit_fun_command({**event, 'message': '/日报 错误日期'})
        assert not bridge.FUN_JOBS.active
        assert '尚未开启' in sent[0] and '昨天' in sent[1] and 'YYYY-MM-DD' in sent[2]
    asyncio.run(run())


@pytest.mark.parametrize('command', ['/表情', '/表情 摸摸', '/meme', '/meme 加字 测试'])
def test_removed_workshop_has_no_command_or_job(monkeypatch, command):
    bridge, event = setup_runtime(monkeypatch, command)
    assert bridge.select_command_action(event, command, GROUP) is None
    result = asyncio.run(bridge.submit_fun_command(event))
    assert result['ignored'] == 'not_fun_command'
    assert not bridge.FUN_JOBS.active
    assert bridge.fun_status()['commands'] == []
    assert bridge.fun_status()['tools'] == ['daily_report', 'sticker_catalog', 'make_sticker']


@pytest.mark.parametrize('mode', ['ok', 'model_failure', 'source_removed'])
def test_daily_pipeline_uses_same_group_and_falls_back_without_inventing(monkeypatch, tmp_path, mode):
    bridge, event = setup_runtime(monkeypatch, '/日报 2026-10-14')
    archive, tool, guards = owner(tmp_path, GROUP)
    add(archive, '第一次烤面包变成了煤球', group=GROUP)
    calls, sent = [], []
    def prepare(job, day, cutoff):
        assert job.group_id == GROUP and day == date(2026, 10, 14)
        data = tool.daily_snapshot(day, cutoff=NOW)
        job.guards.extend(guards)
        return data
    monkeypatch.setattr(bridge, 'prepare_daily_report', prepare)
    monkeypatch.setattr(bridge, 'auxiliary_text_http_config_for_group', lambda gid: {'model': 'invented'})
    def model(prompt, **kwargs):
        assert kwargs['group_id'] == GROUP and kwargs['purpose'] == 'group_daily_report'
        calls.append(prompt)
        if mode == 'source_removed':
            for path in (tmp_path/'archive').rglob('*.jsonl'):
                path.unlink()
        return {'ok': mode != 'model_failure', 'text': json.dumps({'topics': [
            {'title': '烤面包', 'body': '一次不太顺利的尝试。', 'sources': ['m1']}], 'quotes': [], 'comment': ''})}
    monkeypatch.setattr(bridge, 'run_text_http_result', model)
    async def send(group, message, *, before_send, **kwargs):
        if before_send():
            return {}, True
        sent.append(message)
        return {'status': 'ok', 'data': {'message_id': 91}}, False
    monkeypatch.setattr(bridge, 'send_group_msg_rate_limited', send)
    async def run():
        await bridge.submit_fun_command(event)
        await next(iter(bridge.FUN_JOBS.active.values()))[1]
        assert len(calls) == 1
        images = [m for m in sent if any(p['type'] == 'image' for p in m)]
        assert len(images) == (0 if mode == 'source_removed' else 1)
        if mode == 'model_failure':
            assert '附聊天统计' in images[0][-1]['data']['text']
        await bridge.FUN_JOBS.close()
    asyncio.run(run())


def test_daily_model_off_never_calls_provider(monkeypatch):
    bridge, event = setup_runtime(monkeypatch)
    monkeypatch.setattr(bridge, 'FUN_DAILY_MODEL_ENABLED', False)
    monkeypatch.setattr(bridge, 'run_text_http_result', lambda *a, **k: pytest.fail('model must stay off'))
    report = bridge.generate_daily_report(fun_commands.Job(event, 'daily', '', 0), {'samples': [], 'count': 0})
    assert report['fallback'] and '尚未开启' in report['comment']


@pytest.mark.parametrize('kind,command,flag', [
    ('daily', '/日报', 'FUN_ALL_GROUPS'),
    ('sticker', '/贴纸 02 01 你好', 'STICKER_ALL_GROUPS')])
def test_all_group_commands_admit_new_groups_and_keep_job_scope(monkeypatch, kind, command, flag):
    bridge, event = setup_runtime(monkeypatch, command)
    monkeypatch.setattr(bridge, 'FUN_GROUPS', frozenset())
    monkeypatch.setattr(bridge, 'STICKER_GROUPS', frozenset())
    monkeypatch.setattr(bridge, flag, True)
    monkeypatch.setattr(bridge, 'ALLOWED_GROUP_IDS', set())
    calls = []
    async def process(job):
        assert job.kind == kind and bridge.fun_request_available(job)
        calls.append(job.group_id)
    monkeypatch.setattr(bridge, 'process_fun_request', process)
    async def run():
        for group in (GROUP + 101, GROUP + 102):
            e = {**event, 'group_id': group}
            assert (await bridge.submit_fun_command(e))['status'] == 'accepted'
            await bridge.FUN_JOBS.active[(group, kind)][1]
            await asyncio.sleep(0)
        assert calls == [GROUP + 101, GROUP + 102]
        await bridge.FUN_JOBS.close()
    asyncio.run(run())
    other = 'sticker' if kind == 'daily' else 'daily'
    assert not bridge.fun_group_enabled(other, GROUP + 101)


@pytest.mark.parametrize('kind,flag', [('daily', 'FUN_ALL_GROUPS'), ('sticker', 'STICKER_ALL_GROUPS')])
def test_all_group_final_send_still_checks_feature_recall_and_private(monkeypatch, kind, flag):
    bridge, event = setup_runtime(monkeypatch)
    monkeypatch.setattr(bridge, 'FUN_GROUPS', frozenset())
    monkeypatch.setattr(bridge, 'STICKER_GROUPS', frozenset())
    monkeypatch.setattr(bridge, flag, True)
    job = fun_commands.Job(event, kind, '', 0)
    assert bridge.fun_request_available(job)
    monkeypatch.setattr(bridge, flag, False)
    assert not bridge.fun_request_available(job)
    monkeypatch.setattr(bridge, flag, True)
    bridge._reply_trace_epochs[GROUP] = 1
    assert not bridge.fun_request_available(job)
    private = {**event, 'message_type': 'private'}
    assert not bridge.fun_request_available(fun_commands.Job(private, kind, '', 1))
    result = asyncio.run(bridge.submit_fun_command(private))
    assert result['ignored'] == 'not_fun_command'
    assert not bridge.FUN_JOBS.active


def test_all_group_status_reports_independent_switches(monkeypatch):
    bridge, _ = setup_runtime(monkeypatch)
    monkeypatch.setattr(bridge, 'FUN_ALL_GROUPS', True)
    monkeypatch.setattr(bridge, 'STICKER_ALL_GROUPS', True)
    status = bridge.fun_status()
    assert status['all_groups'] and status['sticker_all_groups']
    assert status['daily_scheduled'] is False

import asyncio
from datetime import date
import json

import pytest

from qq_hermes_bridge import daily_report, fun_commands, media, meme_workshop
from test_draw_command import configure, GROUP
from test_fun_commands import png, owner, add, NOW


def setup_runtime(monkeypatch, command='/表情 举牌 今天也要加油'):
    bridge, event = configure(monkeypatch)
    event['message'] = [{'type': 'text', 'data': {'text': command}}]
    monkeypatch.setattr(bridge, 'FUN_GROUPS', frozenset({GROUP}))
    monkeypatch.setattr(bridge, 'FUN_DAILY_MODEL_ENABLED', True)
    monkeypatch.setattr(bridge, 'FUN_JOBS', fun_commands.Jobs())
    return bridge, event


@pytest.mark.parametrize('mode', ['ok', 'no_receipt', 'uncertain', 'before_send_recall', 'disabled_during_render'])
def test_meme_dispatch_sends_once_and_checks_sources_at_send(monkeypatch, mode):
    bridge, event = setup_runtime(monkeypatch)
    sent = []
    original_render = meme_workshop.render
    def render(*args):
        if mode == 'disabled_during_render':
            bridge.FUN_GROUPS = frozenset()
        return original_render(*args)
    monkeypatch.setattr(meme_workshop, 'render', render)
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
        assert action['command'] == 'meme'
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
        await bridge.submit_fun_command({**event, 'message': '/表情'})
        await bridge.submit_fun_command({**event, 'message': '/日报 错误日期'})
        assert not bridge.FUN_JOBS.active
        assert '测试群' in sent[0] and '摸摸' in sent[1] and '/日报' in sent[2]
    asyncio.run(run())


@pytest.mark.parametrize('scope', ['same', 'other', 'private'])
def test_quoted_image_scope_and_attachment_precedence(monkeypatch, scope):
    bridge, event = setup_runtime(monkeypatch, '/表情 加字 测试')
    event['message'].insert(0, {'type': 'reply', 'data': {'id': '42'}})
    monkeypatch.setattr(bridge, 'recent_message_by_id', lambda *args: None)
    async def fetch(mid):
        assert mid == '42'
        return {'status': 'ok', 'retcode': 0, 'data': {'message_id': 42,
            'group_id': GROUP if scope != 'other' else GROUP+1,
            'message_type': 'private' if scope == 'private' else 'group',
            'message': [{'type': 'image', 'data': {'url': 'https://example.test/quote.png'}}]}}
    monkeypatch.setattr(bridge, 'fetch_quoted_message', fetch)
    async def run():
        job = fun_commands.Job(event, 'meme', '加字 测试', 0)
        if scope == 'same':
            assert (await bridge.fun_image_ref(job)).url.endswith('/quote.png')
        else:
            with pytest.raises(fun_commands.InputError):
                await bridge.fun_image_ref(job)
        event['message'].append({'type': 'image', 'data': {'url': 'https://example.test/attached.png'}})
        assert (await bridge.fun_image_ref(job)).url.endswith('/attached.png')
    asyncio.run(run())


def test_mentions_choose_target_avatar(monkeypatch):
    bridge, event = setup_runtime(monkeypatch, '/表情 摸摸')
    event['message'].extend([{'type': 'at', 'data': {'qq': bridge.BOT_QQ}}, {'type': 'at', 'data': {'qq': '12345'}}])
    ref = asyncio.run(bridge.fun_image_ref(fun_commands.Job(event, 'meme', '摸摸', 0)))
    assert 'nk=12345&' in ref.url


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
    report = bridge.generate_daily_report(fun_commands.Job(event, 'daily', '', 0), {'samples': []})
    assert report['fallback'] and '尚未开启' in report['comment']

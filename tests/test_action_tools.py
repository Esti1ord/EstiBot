"""Invented requests; native model, QQ sends and persistence are isolated."""
import asyncio
import json

import pytest

from qq_hermes_bridge import action_tools, group_moderation, text_sending
from test_answer_agent import turn
from test_conversation_controller import submit
from test_text_sending import scenario, finish, bodies
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP
from test_conversation_controller_runtime import configure


def call(name, **args):
    return turn(calls=[(name, args)])


@pytest.mark.parametrize('name,body', [('stat', '当前状态\n主模型：虚构模型'), ('jrrp', '今天的人品是82分。'),
                                     ('show_context', '我现在记住的前情：虚构讨论。')])
def test_function_result_can_finish_in_non_pilot_groups(monkeypatch, name, body):
    def setup(b):
        async def stat(*args): return body
        monkeypatch.setattr(b, 'build_stat_command_reply', stat)
        monkeypatch.setattr(b, 'build_jrrp_reply', lambda uid, nick: (body, True))
        monkeypatch.setattr(b, 'build_context_command_reply', lambda gid: body)
    b, result, sent, seen, _, _ = scenario(monkeypatch, [call(name), finish()], enabled=False, setup=setup)
    assert result['replied'] and bodies(sent) == [body] and len(seen) == 2
    assert 'send_text' not in {t['function']['name'] for t in seen[-1][1]}
    assert 'finish_reply' in {t['function']['name'] for t in seen[-1][1]}
    assert sum(m.get('text') == body for m in b.recent_messages_for_group(GROUP)) == 1


def test_duplicate_immediate_tool_is_not_sent_twice(monkeypatch):
    calls = []
    def setup(b):
        async def stat(*args): calls.append(1); return '当前状态：正常'
        monkeypatch.setattr(b, 'build_stat_command_reply', stat)
    _, result, sent, _, _, _ = scenario(monkeypatch, [call('stat'), call('stat'), finish()], enabled=False, setup=setup)
    assert result['replied'] and len(sent) == len(calls) == 1


def test_failure_after_tool_result_does_not_send_total_failure_notice(monkeypatch):
    def setup(b):
        async def stat(*args): return '当前状态：正常'
        monkeypatch.setattr(b, 'build_stat_command_reply', stat)
    _, result, sent, _, _, _ = scenario(monkeypatch, [call('stat')], enabled=False, setup=setup)
    assert result['replied'] and bodies(sent) == ['当前状态：正常']


def test_read_only_tool_cannot_finish_without_sending(monkeypatch):
    def setup(b): monkeypatch.setattr(b, 'STICKER_ALL_GROUPS', True)
    _, result, sent, _, _, _ = scenario(monkeypatch,
        [call('sticker_catalog'), finish(), submit(), turn('可以做初音未来贴纸。')], enabled=False, setup=setup)
    assert result['replied'] and bodies(sent) == ['可以做初音未来贴纸。']


@pytest.mark.parametrize('kind', ['draw', 'speak', 'daily_report', 'make_sticker', 'wordcloud'])
@pytest.mark.parametrize('delivery_mode', ['without_text_tool', 'controller', 'projection_fallback'])
@pytest.mark.parametrize('ending', ['finish', 'model_failure'])
def test_async_job_actual_output_allows_finish(monkeypatch, kind, delivery_mode, ending):
    def setup(b):
        if delivery_mode == 'projection_fallback':
            monkeypatch.setattr(b.conversation_view, 'project', lambda baseline, *a, **kw: baseline)
        monkeypatch.setattr(b, 'DRAW_ENABLED', True)
        monkeypatch.setattr(b, 'speak_tool_active', lambda e: True)
        monkeypatch.setattr(b, 'FUN_ALL_GROUPS', True)
        monkeypatch.setattr(b, 'WORDCLOUD_ENABLED', True)
        monkeypatch.setattr(b, 'STICKER_ALL_GROUPS', True)
        def submit_job(event, *args, **kw):
            asyncio.create_task(b.draw_notice(event, '已实际发送任务提示。', epoch=kw.get('epoch', 0)))
            return json.dumps({'status': 'queued' if kind == 'speak' else 'accepted'})
        monkeypatch.setattr(b, 'submit_draw_tool', submit_job)
        monkeypatch.setattr(b, 'submit_speak_tool', submit_job)
        class Jobs:
            def submit(self, event, *args):
                submit_job(event)
                return 'accepted'
        monkeypatch.setattr(b, 'FUN_JOBS', Jobs())
    args = {'draw': {'description': '虚构景色'}, 'speak': {'text': '你好'},
            'daily_report': {}, 'wordcloud': {}, 'make_sticker': {'character': 1, 'action': 1, 'text': '你好'}}[kind]
    replies = [call(kind, **args)] + ([finish()] if ending == 'finish' else [])
    _, result, sent, seen, _, _ = scenario(monkeypatch, replies,
        enabled=delivery_mode != 'without_text_tool', setup=setup)
    assert result['replied'] and len(sent) == 1
    if ending == 'finish':
        assert len(seen) == 2
    assert not result.get('generation_failed') and not result.get('failure_notice_sent')


async def execute_tool_for_event(b, event, name, args=None):
    targets = b.reply_action_targets_for_event(event, '虚构功能请求')
    return json.loads(await b.execute_group_action_tool(event, name, args or {}, targets=targets,
        outputs=action_tools.Outputs(), epoch=b._reply_trace_epochs.get(event['group_id'], 0)))


def executor(monkeypatch, *, admin=False):
    b = configure(monkeypatch)
    monkeypatch.setattr(b, 'BOT_ADMIN_IDS', frozenset({111}) if admin else frozenset())
    monkeypatch.setattr(b, 'GROUP_MODERATION', group_moderation.Store(None))
    event = make_at_event(message_id=72, user_id=111)
    b.recent_messages_for_group(GROUP).append({'role': '用户', 'user_id': 222, 'name': '乙', 'message_id': '71', 'text': '虚构记录'})
    targets = b.reply_action_targets_for_event(event, '当前虚构请求')
    outputs = action_tools.Outputs()
    sent = []
    async def send(group, message):
        assert group == GROUP
        sent.append(message)
        return {'status': 'ok', 'data': {'message_id': 900 + len(sent)}}
    monkeypatch.setattr(b, 'send_group_msg', send)
    async def execute(name, **args):
        raw = await b.execute_group_action_tool(event, name, args, targets=targets, outputs=outputs,
                                                epoch=b._reply_trace_epochs.get(GROUP, 0))
        return json.loads(raw)
    return b, event, targets, outputs, sent, execute


@pytest.mark.parametrize('admin', [False, True])
def test_moderation_authentic_actor_and_group_scoped_target(monkeypatch, admin):
    b, event, targets, _, sent, execute = executor(monkeypatch, admin=admin)
    event['sender'] = {'nickname': '管理员', 'role': 'owner', 'user_id': 111}
    target = next(p[0] for p in targets.people if str(p[1]) == '222')
    async def run():
        result = await execute('moderate_user', action='block', person=target)
        assert result['status'] == ('sent' if admin else 'forbidden')
        assert b.GROUP_MODERATION.blocked(GROUP, 222) == admin
        assert not b.GROUP_MODERATION.blocked(GROUP + 1, 222)
        if admin:
            assert (await execute('moderate_user', action='unblock', person=target))['status'] == 'sent'
            assert not b.GROUP_MODERATION.blocked(GROUP, 222)
    asyncio.run(run())
    assert len(sent) == (2 if admin else 0)


def test_tools_cannot_inject_group_user_or_unknown_target(monkeypatch):
    b, _, _, _, sent, execute = executor(monkeypatch, admin=True)
    async def run():
        for name, args in [('stat', {'group_id': GROUP + 1}), ('jrrp', {'user_id': 222}),
                           ('moderate_user', {'action': 'block', 'person': '222'})]:
            assert (await execute(name, **args))['status'] in {'invalid_arguments', 'invalid_target'}
        assert not b.GROUP_MODERATION.groups
    asyncio.run(run());assert not sent


def test_unknown_delivery_cached_and_not_finishable(monkeypatch):
    b, _, _, outputs, _, execute = executor(monkeypatch)
    attempts = []
    async def stat(*args): return '当前状态：正常'
    async def send(*args): attempts.append(1); return {'error': 'timeout'}
    monkeypatch.setattr(b, 'build_stat_command_reply', stat)
    monkeypatch.setattr(b, 'send_group_msg', send)
    async def run():
        assert (await execute('stat'))['status'] == 'delivery_unknown'
        assert (await execute('stat'))['status'] == 'delivery_unknown'
        assert not outputs.has_output and attempts == [1]
    asyncio.run(run())


def test_resend_tool_passes_explicit_flag_not_fake_slash_message(monkeypatch):
    b, event, _, _, _, execute = executor(monkeypatch)
    monkeypatch.setattr(b, 'DRAW_ENABLED', True)
    jobs = []
    class Draw:
        def submit(self, received, *args, **kwargs):
            jobs.append((received, kwargs));return 'accepted'
    monkeypatch.setattr(b, 'DRAW_FLIGHT', Draw())
    assert asyncio.run(execute('resend_draw'))['status'] == 'accepted'
    assert jobs[0][1] == {'resend': True} and jobs[0][0]['message'] == event['message']


def test_resend_missing_image_returns_real_receipt_without_background_send(monkeypatch):
    from qq_hermes_bridge.draw_command import GroupFlights
    b, _, _, outputs, sent, execute = executor(monkeypatch)
    monkeypatch.setattr(b, 'DRAW_ENABLED', True)
    flights = GroupFlights()
    monkeypatch.setattr(b, 'DRAW_FLIGHT', flights)
    receipt = asyncio.run(execute('resend_draw'))
    assert receipt['status'] == 'no_image' and '没有可重发' in receipt['message']
    assert not flights.status()['busy'] and not sent and not outputs.has_output


@pytest.mark.parametrize('text', ['/draw 猫', '/speak 你好', '/context', '/日报', '/贴纸 01', '/wordcloud', '/词云'])
def test_old_commands_have_no_immediate_ingress_path(monkeypatch, text):
    b = configure(monkeypatch)
    event = make_at_event(text=text, message_id=778)
    def forbidden(*args, **kwargs): pytest.fail('retired command path executed')
    for name in ('select_command_action', 'execute_command_action', 'process_moderation_command'):
        monkeypatch.setattr(b, name, forbidden)
    captured = []
    def queue(event, **kwargs):
        captured.append(kwargs['user_text'])
        return {'ok': True, 'queued': True}
    monkeypatch.setattr(b.handlers, 'direct_action_for_event', queue)
    monkeypatch.setattr(b, 'should_trigger_direct_reply', lambda event: True)
    monkeypatch.setattr(b, 'schedule_background_fact_learning', lambda *args: None)
    monkeypatch.setattr(b, 'schedule_episodic_memory_learning', lambda *args: None)
    result = asyncio.run(b.process_onebot_event(event))
    assert result['queued'] and captured == [b.onebot.message_to_text(event['message'], bot_qq=b.BOT_QQ, include_rich=False)]


def test_bare_old_command_does_not_restore_uninvited_execution(monkeypatch):
    b = configure(monkeypatch)
    event = make_at_event(text='/draw 猫', message_id=901)
    event['message'] = [s for s in event['message'] if s['type'] != 'at']
    def forbidden(*args, **kwargs): pytest.fail('uninvited command reached execution')
    monkeypatch.setattr(b, 'select_command_action', forbidden)
    monkeypatch.setattr(b.handlers, 'direct_action_for_event', forbidden)
    monkeypatch.setattr(b, 'PROACTIVE_ENABLED', False)
    monkeypatch.setattr(b, 'should_trigger_direct_reply', lambda event: False)
    assert asyncio.run(b.process_onebot_event(event))['ignored'] == 'not_at_me'


def test_recall_during_status_build_prevents_delivery(monkeypatch):
    b, _, _, outputs, sent, execute = executor(monkeypatch)
    async def stat(*args):
        monkeypatch.setitem(b._reply_trace_epochs, GROUP, b._reply_trace_epochs.get(GROUP, 0) + 1)
        return '不应发出的旧状态'
    monkeypatch.setattr(b, 'build_stat_command_reply', stat)
    assert asyncio.run(execute('stat'))['status'] == 'unavailable'
    assert not sent and not outputs.has_output


def test_resend_reuses_pixels_and_quota_without_generation(monkeypatch):
    from qq_hermes_bridge import draw_command
    b, event, _, outputs, sent, execute = executor(monkeypatch)
    monkeypatch.setattr(b, 'DRAW_ENABLED', True)
    flights = draw_command.GroupFlights()
    monkeypatch.setattr(b, 'DRAW_FLIGHT', flights)
    async def forbidden(*args): pytest.fail('resend regenerated or charged quota')
    monkeypatch.setattr(b.DRAW_CLIENT, 'generate', forbidden)
    monkeypatch.setattr(b.DRAW_QUOTA, 'reserve', forbidden)
    async def run():
        source = draw_command.Request({**event, 'message_id': 70}, GROUP, b._reply_trace_epochs.get(GROUP, 0),
                                      image_prompt='虚构图', quota_used=3)
        flights.for_group(GROUP).retain(source, b'invented-png')
        assert (await execute('resend_draw'))['status'] == 'accepted'
        await flights.for_group(GROUP).task
        assert outputs.has_output
        assert len(sent) == 1 and any(s['type'] == 'image' for s in sent[0])
        assert '(3/5)' in str(sent[0])
        await flights.close()
    asyncio.run(run())


def test_management_tool_hidden_from_non_admin_model(monkeypatch):
    _, _, _, seen, _, _ = scenario(monkeypatch, [submit(), turn('你好。')], enabled=False,
                                  setup=lambda b: monkeypatch.setattr(b, 'BOT_ADMIN_IDS', frozenset()))
    assert all('moderate_user' not in {t['function']['name'] for t in tools} for _, tools in seen)

"""Synthetic group administration and early ingress rejection, no QQ/provider I/O."""
import asyncio
import json

import pytest

from qq_hermes_bridge import group_moderation as gm
from test_draw_command import configure, GROUP, png
from test_direct_reply_inflight import make_at_event

ADMIN, USER = 555, 111


def command_event(text='/屏蔽', target=USER, sender=ADMIN, gid=GROUP, mid=300):
    return {**make_at_event(group_id=gid, user_id=sender, message_id=mid), 'message': [
        {'type': 'text', 'data': {'text': text + ' '}},
        {'type': 'at', 'data': {'qq': str(target)}}]}


def setup(monkeypatch, tmp_path):
    bridge, event = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'BOT_ADMIN_IDS', frozenset({ADMIN}))
    monkeypatch.setattr(bridge, 'GROUP_MODERATION', gm.Store(tmp_path / 'blocks.json'))
    sent = []
    async def send(gid, message):
        sent.append((gid, message))
        return {'status': 'ok', 'data': {'message_id': 901}}
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    # configure() mocks admission; use the actual sender guard as production does.
    monkeypatch.setattr(bridge, 'is_allowed_group', lambda e: e.get('message_type') == 'group'
                        and bridge.group_access_enabled(e.get('group_id')) and bridge.sender_access_permitted(e))
    return bridge, sent


async def invoke_moderation(bridge, event):
    from qq_hermes_bridge import action_tools
    action, uid = gm.command(event)
    targets = bridge.reply_action_targets_for_event(event, '虚构管理员请求')
    token = next((p[0] for p in targets.people if str(p[1]) == str(uid)), 'missing')
    return json.loads(await bridge.execute_group_action_tool(event, 'moderate_user',
        {'action': action, 'person': token}, targets=targets, outputs=action_tools.Outputs(),
        epoch=bridge._reply_trace_epochs.get(event['group_id'], 0)))


def test_telegram_block_protects_only_telegram_admins(monkeypatch, tmp_path):
    bridge, sent = setup(monkeypatch, tmp_path)
    gid = bridge.telegram_adapter.tg_chat_to_group_id(-123)
    monkeypatch.setattr(bridge, 'TELEGRAM_ENABLED', True)
    monkeypatch.setattr(bridge, 'TELEGRAM_ADMIN_IDS', {USER, 777})
    async def run():
        for mid, target in enumerate((777, ADMIN), 1):
            event = command_event(target=target, sender=USER, gid=gid, mid=mid)
            await bridge.process_onebot_event(event)
        assert not bridge.GROUP_MODERATION.blocked(gid, 777)
        assert bridge.GROUP_MODERATION.blocked(gid, ADMIN)
        assert '不能屏蔽' in sent[0][1][-1]['data']['text']
    asyncio.run(run())


def test_scheduler_uses_live_creator_permissions(monkeypatch, tmp_path):
    bridge, _ = setup(monkeypatch, tmp_path)
    monkeypatch.setattr(bridge, 'SCHEDULED_SPEECH_ENABLED', True)
    monkeypatch.setattr(bridge, 'SCHEDULED_SPEECH_STATE', tmp_path / 'state.sqlite3')
    monkeypatch.setattr(bridge, 'SCHEDULED_SPEECH_FILE', tmp_path / 'jobs.json')
    async def run():
        async with bridge.app_lifespan(bridge.app):
            permitted = bridge._scheduled_speech.user_permitted
            assert permitted(GROUP, USER)
            await bridge.GROUP_MODERATION.change(GROUP, USER, blocked=True)
            assert not permitted(GROUP, USER) and permitted(GROUP + 1, USER)
    asyncio.run(run())


def test_parser_uses_only_platform_mentions_and_top_level_command():
    event = command_event()
    assert gm.command(event) == ('block', USER)
    assert gm.command(command_event('/取消屏蔽')) == ('unblock', USER)
    event['message'].insert(0, {'type': 'at', 'data': {'qq': str(event['self_id'])}})
    assert gm.command(event) == ('block', USER)
    for segments in ([{'type': 'text', 'data': {'text': '/屏蔽 @111'}}],
                     command_event(target='all')['message'],
                     command_event()['message'] + [{'type': 'at', 'data': {'qq': '222'}}]):
        assert gm.command({**event, 'message': segments}) == ('block', None)
    assert gm.command({**event, 'message': [{'type': 'reply', 'data': {'text': '/屏蔽', 'qq': USER}},
                                          {'type': 'text', 'data': {'text': '普通聊天'}}]}) is None
    assert gm.command({**event, 'message': [{'type': 'forward', 'data': {'content': command_event()['message']}}]}) is None
    assert gm.admin_ids('555,invalid,0,True') == frozenset({ADMIN})


def test_persistence_idempotency_group_scope_and_unblock(tmp_path):
    path = tmp_path / 'blocks.json'
    async def run():
        store = gm.Store(path)
        assert await store.change(GROUP, USER, blocked=True)
        assert not await store.change(GROUP, USER, blocked=True)
        assert store.blocked(GROUP, USER) and not store.blocked(GROUP + 1, USER)
        restart = gm.Store(path)
        await restart.ready()
        assert restart.blocked(GROUP, USER)
        assert await restart.change(GROUP, USER, blocked=False)
        assert not restart.blocked(GROUP, USER)
        assert json.loads(path.read_text())['groups'] == {}
    asyncio.run(run())
    assert path.stat().st_mode & 0o777 == 0o600


def test_storage_failure_does_not_confirm_or_replace_previous_state(tmp_path, monkeypatch):
    path = tmp_path / 'blocks.json'
    async def run():
        store = gm.Store(path)
        await store.change(GROUP, USER, blocked=True)
        old = path.read_bytes()
        def fail(*args): raise OSError('synthetic')
        monkeypatch.setattr(store, '_save', fail)
        with pytest.raises(gm.Unavailable): await store.change(GROUP, USER, blocked=False)
        assert store.blocked(GROUP, USER) and path.read_bytes() == old
        path.write_text('invalid')
        broken = gm.Store(path)
        with pytest.raises(gm.Unavailable): await broken.ready()
        with pytest.raises(gm.Unavailable): await broken.change(GROUP, USER, blocked=False)
        assert path.read_text() == 'invalid'
    asyncio.run(run())


@pytest.mark.parametrize('sender,role', [(USER, 'owner'), (222, 'admin')])
def test_group_roles_and_spoofed_names_do_not_grant_operator_rights(monkeypatch, tmp_path, sender, role):
    bridge, sent = setup(monkeypatch, tmp_path)
    event = command_event(sender=sender)
    event['sender'] = {'role': role, 'nickname': str(ADMIN), 'user_id': ADMIN}
    assert asyncio.run(invoke_moderation(bridge, event))['status'] == 'forbidden'
    assert not sent
    assert not bridge.GROUP_MODERATION.blocked(GROUP, USER)


@pytest.mark.parametrize('text', ['普通聊天', '/draw 猫', '/speak 你好', '/stat', '/jrrp', '/日报', '/贴纸', '/屏蔽'])
def test_blocked_sender_stops_before_logging_archive_context_models_and_commands(monkeypatch, tmp_path, text):
    bridge, sent = setup(monkeypatch, tmp_path)
    def forbidden(*args, **kwargs): pytest.fail('blocked message reached downstream work')
    for name in ('initialize_discovered_group', 'runtime_now', 'archive_inbound_event',
                 'log', 'select_command_action', 'remember_message_and_schedule_context_ocr'):
        monkeypatch.setattr(bridge, name, forbidden)
    async def run():
        await bridge.GROUP_MODERATION.change(GROUP, USER, blocked=True)
        event = make_at_event(text=text, user_id=USER)
        assert (await bridge.process_onebot_event(event))['ignored'] == 'blocked_user'
        assert not sent
        other = make_at_event(text=text, user_id=USER, group_id=GROUP + 1)
        assert bridge.sender_access_permitted(other)
    asyncio.run(run())


def test_admin_command_unblock_and_old_requests_remain_invalid(monkeypatch, tmp_path):
    bridge, sent = setup(monkeypatch, tmp_path)
    old = make_at_event(user_id=USER)
    old['_user_access_revision'] = 0
    async def run():
        result = await invoke_moderation(bridge, command_event())
        assert result['status'] == 'sent' and bridge.GROUP_MODERATION.blocked(GROUP, USER)
        assert not bridge.sender_access_permitted(old)
        assert (await bridge.process_direct_reply_intent(GROUP, {'event': old}))['ignored'] == 'blocked_user'
        await invoke_moderation(bridge, command_event('/取消屏蔽', mid=301))
        assert not bridge.GROUP_MODERATION.blocked(GROUP, USER)
        assert not bridge.sender_access_permitted(old)
        assert bridge.sender_access_permitted(make_at_event(user_id=USER))
        assert len(sent) == 2
    asyncio.run(run())


@pytest.mark.parametrize('target', [ADMIN, 3975680980, 'all'])
def test_protected_or_invalid_targets_not_written(monkeypatch, tmp_path, target):
    bridge, sent = setup(monkeypatch, tmp_path)
    assert asyncio.run(invoke_moderation(bridge, command_event(target=target)))['status'] == 'invalid_target'
    assert not bridge.GROUP_MODERATION.groups and not sent


def test_admin_draw_bypasses_only_quota_and_displays_exemption(monkeypatch, tmp_path):
    bridge, sent = setup(monkeypatch, tmp_path)
    calls = []
    async def forbidden(*args): pytest.fail('admin reached quota storage')
    async def prepare(job, content): calls.append('review'); return 'cat'
    async def generate(prompt): calls.append('image'); return png()
    monkeypatch.setattr(bridge.DRAW_QUOTA, 'reserve', forbidden)
    monkeypatch.setattr(bridge, 'prepare_draw_prompt', prepare)
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'generate', generate)
    async def run():
        for i in range(6):
            event = make_at_event(text='/draw cat', user_id=ADMIN, message_id=800+i)
            if i % 2:
                result = json.loads(bridge.submit_draw_tool(event, {'description': 'cat'}, epoch=0))
            else:
                result = await bridge.submit_draw_command(event)
            assert result['status'] == 'accepted'
            await bridge.DRAW_FLIGHT.for_group(GROUP).task
            assert sent[-1][1][-1]['data']['text'] == ' (管理员，不限次数)'
        assert calls == ['review', 'image'] * 6
        assert await bridge.DRAW_QUOTA.used(ADMIN) == 0
    asyncio.run(run())


def test_provider_policy_rejection_does_not_charge_admin(monkeypatch, tmp_path):
    bridge, sent = setup(monkeypatch, tmp_path)
    async def post(route, payload, **kwargs):
        if kwargs.get('image'):
            raise bridge.image_generation.GenerationError('http_error', diagnostics={'provider_error': 'policy_rejection'})
        return {'result': 'cat'}
    monkeypatch.setattr(bridge.DRAW_CLIENT, '_post', post)
    async def run():
        await bridge.submit_draw_command(make_at_event(text='/draw cat', user_id=ADMIN))
        await bridge.DRAW_FLIGHT.for_group(GROUP).task
        assert sent[-1][1][-1]['data']['text'] == '生图服务拒绝了这次请求，本次不计入绘图次数。'
        assert await bridge.DRAW_QUOTA.used(ADMIN) == 0
    asyncio.run(run())


def test_block_during_image_generation_suppresses_delivery(monkeypatch, tmp_path):
    bridge, sent = setup(monkeypatch, tmp_path)
    async def prepare(*args): return 'cat'
    async def generate(*args):
        await bridge.GROUP_MODERATION.change(GROUP, USER, blocked=True)
        return png()
    monkeypatch.setattr(bridge, 'prepare_draw_prompt', prepare)
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'generate', generate)
    async def run():
        event = make_at_event(text='/draw cat', user_id=USER)
        event['_user_access_revision'] = 0
        await bridge.submit_draw_command(event)
        await bridge.DRAW_FLIGHT.for_group(GROUP).task
        assert all(s['type'] != 'image' for _, message in sent for s in message)
        assert not bridge.DRAW_FLIGHT.for_group(GROUP).retained
        assert bridge.GROUP_MODERATION.blocked(GROUP, USER)
        assert await bridge.DRAW_QUOTA.used(USER) == 0 and not bridge.DRAW_QUOTA.pending
    asyncio.run(run())


def test_inflight_direct_reply_stays_suppressed_after_block_and_unblock(monkeypatch, tmp_path):
    from test_conversation_controller_runtime import configure as configure_controller
    from test_conversation_controller import submit
    from test_answer_agent import turn
    bridge = configure_controller(monkeypatch)
    monkeypatch.setattr(bridge, 'GROUP_MODERATION', gm.Store(tmp_path / 'blocks.json'))
    event = make_at_event(user_id=USER)
    event['_user_access_revision'] = 0
    calls = []
    async def complete(*args, **kwargs):
        calls.append(1)
        if len(calls) == 1: return submit()
        await bridge.GROUP_MODERATION.change(GROUP, USER, blocked=True)
        await bridge.GROUP_MODERATION.change(GROUP, USER, blocked=False)
        return turn('这个过期回复不应发送。')
    async def forbidden(*args, **kwargs): pytest.fail('revoked reply sent')
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    monkeypatch.setattr(bridge, 'send_group_msg', forbidden)
    result = asyncio.run(bridge.process_direct_reply_intent(GROUP, {
        'event': event, 'user_text': '问题', 'trigger': 'at'}))
    assert not result['replied'] and len(calls) == 2


def test_voice_and_fun_job_guards_reject_blocked_sender(monkeypatch, tmp_path):
    from types import SimpleNamespace
    bridge, _ = setup(monkeypatch, tmp_path)
    monkeypatch.setattr(bridge, 'voice_output_active', lambda e: True)
    monkeypatch.setattr(bridge, 'fun_group_enabled', lambda *a: True)
    event = make_at_event(user_id=USER)
    job = SimpleNamespace(event=event, group_id=GROUP, epoch=0, cancelled=False,
                          script=None, kind='daily', sources_available=lambda: True)
    assert bridge.speak_request_available(job) and bridge.fun_request_available(job)
    asyncio.run(bridge.GROUP_MODERATION.change(GROUP, USER, blocked=True))
    assert not bridge.speak_request_available(job) and not bridge.fun_request_available(job)


def test_admin_status_exposes_counts_not_accounts(monkeypatch, tmp_path):
    bridge, _ = setup(monkeypatch, tmp_path)
    asyncio.run(bridge.GROUP_MODERATION.change(GROUP, USER, blocked=True))
    summary = bridge.build_admin_state(GROUP)['moderation']
    assert summary == {'admin_count': 1, 'group_scoped': True, 'blocked_count': 1,
                       'loaded': True, 'storage_failed': False}
    assert bridge.build_admin_state(GROUP + 1)['moderation']['blocked_count'] == 0


def test_cancelled_store_write_publishes_committed_state(tmp_path, monkeypatch):
    import threading
    store = gm.Store(tmp_path / 'blocks.json')
    entered, release = threading.Event(), threading.Event()
    original = store._save
    def slow(groups):
        entered.set()
        release.wait(3)
        original(groups)
    monkeypatch.setattr(store, '_save', slow)
    async def run():
        task = asyncio.create_task(store.change(GROUP, USER, blocked=True))
        await asyncio.to_thread(entered.wait, 3)
        task.cancel()
        release.set()
        with pytest.raises(asyncio.CancelledError): await task
        assert store.blocked(GROUP, USER) and store.revision(GROUP, USER) == 1
        restart = gm.Store(store.path)
        await restart.ready()
        assert restart.blocked(GROUP, USER)
    asyncio.run(run())

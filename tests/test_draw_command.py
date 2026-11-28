import asyncio
import base64
import io
import json

import httpx
import pytest
from PIL import Image

from qq_hermes_bridge import draw_quota, draw_command, image_generation, outbound, chat_archive, blocking_work, speaker_identity
from test_reply_actions import configure_native, GROUP
from test_direct_reply_inflight import make_at_event


def png(size=(24, 16)):
    output = io.BytesIO()
    Image.new('RGB', size, 'blue').save(output, format='PNG')
    return output.getvalue()


@pytest.mark.parametrize('value,expected', [('/draw', ''), (' /DRAW cat ', 'cat'),
    ('/draw\n猫', '猫'), ('/drawer', None), ('/draw猫', None), ('他说/draw cat', None)])
def test_command_boundary(value, expected):
    assert draw_command.command_content(value) == expected


def test_single_global_slot_before_task_start_and_busy_never_queued():
    async def run():
        owner = draw_command.SingleFlight()
        started, finish = asyncio.Event(), asyncio.Event()
        calls = []
        async def process(job):
            calls.append(job.group_id)
            started.set()
            await finish.wait()
        async def failed(*args):
            pytest.fail('unexpected failure')
        assert owner.submit({'group_id': 1, 'message_id': 1}, 0, process, failed) == 'accepted'
        assert owner.submit({'group_id': 2, 'message_id': 2}, 0, process, failed) == 'busy'
        assert owner.submit({'group_id': 1, 'message_id': 1}, 0, process, failed) == 'duplicate'
        task = owner.task
        await started.wait()
        finish.set()
        await task
        assert calls == [1] and owner.active is None
        # Replayed rejected events must not become new paid jobs after release.
        assert owner.submit({'group_id': 2, 'message_id': 2}, 0, process, failed) == 'duplicate'
        await owner.close()
    asyncio.run(run())


def test_command_resend_is_not_queued_or_resubmitted_on_replay():
    async def run():
        owner = draw_command.SingleFlight(max_waiting=2)
        resend = {'group_id': 1, 'message_id': 2, 'message': [{'type': 'text', 'data': {'text': '/draw 重发'}}]}
        calls = []
        async def process(job):
            calls.append(job.event['message_id'])
        assert owner.submit(resend, 0, process, None) == 'no_image'
        assert owner.submit({'group_id': 1, 'message_id': 1}, 0, process, None) == 'accepted'
        assert owner.submit(resend, 0, process, None) == 'busy'
        await owner.task
        assert owner.submit(resend, 0, process, None) == 'duplicate'
        assert calls == [1]
        await owner.close()
    asyncio.run(run())


def test_timeout_recall_close_and_retained_result_scope_expiry():
    async def run():
        owner = draw_command.SingleFlight(timeout=.01, retention_seconds=.01)
        errors = []
        async def process(job):
            await asyncio.sleep(1)
        async def failed(job, reason):
            errors.append(reason)
        event = {'group_id': 1, 'message_id': 1, 'user_id': 2}
        owner.submit(event, 0, process, failed)
        await owner.task
        assert errors == ['timeout'] and owner.active is None
        source = draw_command.Request(event, 1, 0)
        owner.retain(source, b'image')
        assert owner.retained_image(source) == b'image'
        assert owner.retained_image(draw_command.Request({**event, 'user_id': 3}, 1, 0)) is None
        assert owner.retained_image(draw_command.Request(event, 2, 0)) is None
        assert owner.retained_image(draw_command.Request(event, 1, 1)) is None
        await asyncio.sleep(.02)
        assert owner.retained is None
        owner.retain(source, b'image')
        owner.invalidate(1)
        assert owner.retained is None
        owner.submit({**event, 'message_id': 3}, 0, process, failed)
        owner.invalidate(1)
        await owner.close()
        assert owner.active is None and owner.task is None and errors == ['timeout']
    asyncio.run(run())


def test_bounded_provider_and_refinement(monkeypatch):
    monkeypatch.setenv('DRAW_TEST_KEY', 'invented')
    calls = []
    def handler(request):
        body = json.loads(request.content)
        calls.append((request.url.path, body))
        if request.url.path.endswith('/chat/completions'):
            return httpx.Response(200, json={'choices': [{'message': {'content': '蓝色小猫，不要文字'}}]})
        return httpx.Response(200, json={'data': [{'b64_json': base64.b64encode(png()).decode()}]})
    route = image_generation.Route('https://provider.test', 'DRAW_TEST_KEY', 'gpt-image-2')
    client = image_generation.Client(route, route, transport=httpx.MockTransport(handler))
    async def run():
        prompt = await client.refine('蓝猫，不要文字', '参考语境')
        assert prompt == '蓝色小猫，不要文字'
        assert '参考语境' in calls[0][1]['messages'][1]['content']
        result = await client.generate(prompt)
        with Image.open(io.BytesIO(result)) as img:
            assert img.size == (24, 16)  # Supplier size mismatch is supported.
    asyncio.run(run())
    assert [x[0] for x in calls] == ['/v1/chat/completions', '/v1/images/generations']
    assert calls[1][1]['prompt'] == '蓝色小猫，不要文字'
    assert calls[1][1]['n'] == 1


@pytest.mark.parametrize('mode', ['503', 'html', 'bad_base64', 'url_only', 'oversize', 'slow', 'invalid_pixels'])
def test_provider_failure_no_retry(monkeypatch, mode):
    monkeypatch.setenv('DRAW_TEST_KEY', 'invented')
    count = 0
    async def handler(request):
        nonlocal count
        count += 1
        if mode == 'slow':
            await asyncio.sleep(.05)
        if mode == '503': return httpx.Response(503, text='private upstream error')
        if mode == 'html': return httpx.Response(200, text='<html>error</html>')
        if mode == 'oversize': return httpx.Response(200, content=b'x'*200)
        if mode == 'url_only': return httpx.Response(200, json={'data': [{'url': 'http://127.0.0.1/private'}]})
        value = '!!!' if mode == 'bad_base64' else base64.b64encode(b'not an image').decode()
        return httpx.Response(200, json={'data': [{'b64_json': value}]})
    if mode == 'oversize': monkeypatch.setattr(image_generation, 'MAX_RESPONSE_BYTES', 100)
    route = image_generation.Route('https://provider.test/v1', 'DRAW_TEST_KEY', 'image')
    client = image_generation.Client(route, route, transport=httpx.MockTransport(handler), image_timeout=.01)
    with pytest.raises(image_generation.GenerationError):
        asyncio.run(client.generate('invented subject'))
    assert count == 1


@pytest.mark.parametrize('mode', ['timeout', 'empty', '503'])
def test_rewrite_failure_reports_unavailable(monkeypatch, mode):
    monkeypatch.setenv('DRAW_TEST_KEY', 'invented')
    async def handler(request):
        if mode == 'timeout': await asyncio.sleep(.05)
        return httpx.Response(503 if mode == '503' else 200, json={'choices': [{'message': {'content': ''}}]})
    route = image_generation.Route('https://provider.test', 'DRAW_TEST_KEY', 'deepseek-flash')
    client = image_generation.Client(route, route, transport=httpx.MockTransport(handler), rewrite_timeout=.01)
    with pytest.raises(image_generation.GenerationError, match='prompt_unavailable'):
        asyncio.run(client.refine('小猫'))


def configure(monkeypatch, *, mock_send=True):
    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, 'DRAW_ENABLED', True)
    monkeypatch.setattr(bridge, 'DRAW_FLIGHT', draw_command.GroupFlights())
    monkeypatch.setattr(bridge, 'DRAW_QUOTA', draw_quota.Store(None))
    monkeypatch.setattr(bridge, 'account_roster_for_event', lambda e: speaker_identity.GroupAccounts(e['group_id'], str(e.get('self_id') or '')))
    monkeypatch.setattr(bridge, 'MIN_SECONDS_BETWEEN_REPLIES', 0)
    monkeypatch.setattr(bridge, 'is_allowed_group', lambda event: event.get('message_type') == 'group')
    bridge._reply_trace_epochs.clear()
    async def unexpected_send(*args, **kwargs):
        pytest.fail('test must explicitly mock expected sends')
    if mock_send:
        monkeypatch.setattr(bridge, 'send_group_msg', unexpected_send)
    event = {**make_at_event(message_id=701), 'message': [{'type': 'text', 'data': {'text': '/draw 小猫'}}]}
    return bridge, event


@pytest.mark.parametrize('count', [1, 2])
def test_multipart_edit(monkeypatch, count):
    monkeypatch.setenv('DRAW_TEST_KEY', 'invented')
    raw = png()
    async def handler(request):
        assert request.url.path == '/v1/images/edits'
        assert request.headers['authorization'] == 'Bearer invented'
        assert request.headers['content-type'].startswith('multipart/form-data; boundary=')
        body = await request.aread()
        assert body.count(b'name="image";') == count
        for index in range(1, count + 1):
            assert f'name="image"; filename="ref_{index}.png"'.encode() in body
        for field in (b'name="image"; filename="ref_1.png"', b'image/png', raw, b'1024x1024', b'repaint'):
            assert field in body
        assert b'name="quality"' not in body
        return httpx.Response(200, json={'data': [{'b64_json': base64.b64encode(raw).decode()}]})
    route = image_generation.Route('https://provider.test', 'DRAW_TEST_KEY', 'image')
    client = image_generation.Client(route, route, transport=httpx.MockTransport(handler))
    assert asyncio.run(client.generate('repaint', images=[png() for _ in range(count)])) == raw


def test_reference_submission_through_generation(monkeypatch):
    bridge, event = configure(monkeypatch)
    seen = []
    ref = object()
    async def fetch(selected, **kwargs):
        assert selected is ref
        return bridge.media_fetch.MediaFetchResult(ref, 'ok', png())
    async def refine(content, **kwargs):
        assert kwargs['edit'] is True
        return content
    async def generate(prompt, *, images):
        seen.append((prompt, images))
        return images[0]
    async def send(*args, **kwargs):
        return {'status': 'ok', 'data': {'message_id': 12}}
    monkeypatch.setattr(bridge.image_recovery, 'fetch_image_with_recovery', fetch)
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'refine', refine)
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'generate', generate)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    async def run():
        args = {'description': '换颜色', 'reference_images': [1, 1]}
        assert json.loads(bridge.submit_draw_tool(event, args, epoch=0))['status'] == 'invalid_arguments'
        assert json.loads(bridge.submit_draw_tool(event, args, epoch=0, image_refs=(ref,)))['status'] == 'accepted'
        await bridge.DRAW_FLIGHT.for_group(GROUP).task
        assert seen == [('换颜色', [png()])]
        await bridge.DRAW_FLIGHT.close()
    asyncio.run(run())


@pytest.mark.parametrize('mode', ['ok', 'recall', 'disabled', 'rejected', 'uncertain', 'no_receipt',
                                  'send_recall', 'send_disabled'])
def test_runtime_pipeline_and_manual_resend(monkeypatch, mode):
    bridge, event = configure(monkeypatch)
    calls, sent = [], []
    async def refine(content, quote="", **kwargs):
        calls.append('refine')
        assert content == '小猫'
        assert sent[0][1][-1]['data']['text'] == '任务收到，生成中。'
        return '蓝色小猫，柔光'
    async def generate(prompt):
        calls.append('generate')
        assert prompt == '蓝色小猫，柔光'
        if mode == 'recall':
            bridge._reply_trace_epochs[GROUP] = 1
            bridge.DRAW_FLIGHT.invalidate(GROUP)
        if mode == 'disabled': monkeypatch.setattr(bridge, 'DRAW_ENABLED', False)
        return png()
    async def send(group, message):
        sent.append((group, message))
        metadata = draw_command.ARCHIVE_REQUEST.get()
        assert (metadata.image_prompt if metadata else None) == (
            '蓝色小猫，柔光' if any(p['type'] == 'image' for p in message) else None)
        if any(p['type'] == 'image' for p in message) and len(sent) == 2:
            if mode == 'send_recall': bridge._reply_trace_epochs[GROUP] = 1
            if mode == 'send_disabled': monkeypatch.setattr(bridge, 'DRAW_ENABLED', False)
            if mode == 'rejected': return {'status': 'failed', 'retcode': 100}
            if mode == 'uncertain': return {'error': 'timeout'}
            if mode == 'no_receipt': return {'status': 'ok', 'data': {}}
        return {'status': 'ok', 'data': {'message_id': 901}}
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'refine', refine)
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'generate', generate)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    async def run():
        assert bridge.select_command_action(event, '/draw 小猫', GROUP)['command'] == 'draw'
        result = await bridge.submit_draw_command(event)
        assert result['status'] == 'accepted'
        await bridge.DRAW_FLIGHT.for_group(GROUP).task
        assert calls == ['refine', 'generate']
        if mode != 'ok':
            assert not bridge.recent_messages_for_group(GROUP)
        if mode in {'recall', 'disabled', 'send_recall', 'send_disabled'}:
            assert len(sent) == (2 if mode.startswith('send_') else 1)
            assert bridge.DRAW_FLIGHT.for_group(GROUP).retained is None
        else:
            assert sent[0][0] == GROUP
            assert sent[0][1][0] == {'type': 'reply', 'data': {'id': '701'}}
            assert sent[1][1][0] == {'type': 'at', 'data': {'qq': str(event['user_id'])}}
            assert sent[1][1][1]['type'] == 'image'
            if mode == 'ok': assert bridge.DRAW_FLIGHT.for_group(GROUP).retained is None
            else:
                assert bridge.DRAW_FLIGHT.for_group(GROUP).retained is not None
                retry = {**event, 'message_id': 702, 'message': [{'type': 'text', 'data': {'text': '/draw 重发'}}]}
                await bridge.submit_draw_command(retry)
                await bridge.DRAW_FLIGHT.for_group(GROUP).task
                assert calls == ['refine', 'generate']
                assert len(sent) == 4 and bridge.DRAW_FLIGHT.for_group(GROUP).retained is None
        if mode not in {'recall', 'disabled', 'send_recall', 'send_disabled'}:
            item = bridge.recent_messages_for_group(GROUP)[-1]
            assert item['message_id'] == '901'
            assert item['text'] == '[生成图片内容说明（绘图提示词）] 蓝色小猫，柔光'
            assert '绘图提示词' in item['annotation']
            assert not bridge.recent_messages_for_group(GROUP+1)
        assert draw_command.ARCHIVE_REQUEST.get() is None
        await bridge.DRAW_FLIGHT.close()
    asyncio.run(run())


def test_same_group_fifo_waiting_cap_and_chat_is_independent(monkeypatch):
    bridge, event = configure(monkeypatch)
    release, started = asyncio.Event(), asyncio.Event()
    calls, notices = [], []
    async def process(job):
        calls.append(job.event['message_id'])
        started.set()
        await release.wait()
    async def notice(event, text, *, epoch):
        notices.append(text)
        return {'ok': True}
    monkeypatch.setattr(bridge, 'process_draw_request', process)
    monkeypatch.setattr(bridge, 'draw_notice', notice)
    async def run():
        await bridge.submit_draw_command(event)
        await started.wait()
        for mid in (702, 703):
            assert (await bridge.submit_draw_command({**event, 'message_id': mid}))['status'] == 'queued'
        await bridge.submit_draw_command({**event, 'message_id': 704})
        assert notices == ['上一张还在画，已帮你排上队（排到时核对今日额度），画完就发。'] * 2 + ['上一张还在画，等画完再叫我吧。']
        chat_event = {**event, 'message': [{'type': 'text', 'data': {'text': '普通聊天'}}]}
        assert bridge.select_command_action(chat_event, '普通聊天', GROUP) is None
        task = bridge.DRAW_FLIGHT.for_group(GROUP).task
        release.set()
        await task
        assert calls == [event['message_id'], 702, 703]
        await bridge.DRAW_FLIGHT.close()
    asyncio.run(run())


def test_disabled_and_private_no_provider(monkeypatch):
    bridge, event = configure(monkeypatch)
    seen = []
    async def notice(event, text, *, epoch):
        seen.append(text)
        return {'ok': True}
    monkeypatch.setattr(bridge, 'draw_notice', notice)
    async def run():
        monkeypatch.setattr(bridge, 'DRAW_ENABLED', False)
        await bridge.submit_draw_command(event)
        assert '暂未启用' in seen[-1]
        result = await bridge.submit_draw_command({**event, 'message_type': 'private'})
        assert result['ignored'] == 'not_group_message'
        assert bridge.DRAW_FLIGHT.for_group(GROUP).task is None
    asyncio.run(run())


def test_media_dedup_and_archive_do_not_embed_bytes():
    message = image_generation.segments(png(), 42)
    key = outbound.message_key_text(message)
    assert 'base64' not in key and len(key) < 120
    assert outbound.outbound_key(message) != outbound.outbound_key(image_generation.segments(png((12,12)), 42))
    from datetime import datetime
    record = chat_archive.outbound_record(1, 2, message, {'data': {'message_id': 3}},
        max_text_chars=12000, now_fn=lambda: datetime.now().astimezone())
    rendered = chat_archive.render_jsonl(record).decode() + json.dumps(chat_archive.message_details(record, message))
    assert 'base64' not in rendered and message[1]['data']['file'][9:] not in rendered


@pytest.mark.parametrize('mode', ['ok', 'no_receipt', 'recalled', 'disabled', 'other_group'])
def test_real_send_archive_metadata_is_receipt_and_source_bound(monkeypatch, tmp_path, mode):
    # Exercise the actual transport/archive hook, not the mocked pipeline sender.
    bridge, event = configure(monkeypatch, mock_send=False)
    monkeypatch.setattr(bridge, 'ONEBOT_REVERSE_WS_ENABLED', True)
    service = chat_archive.ChatArchive(chat_archive.config_from_values(
        'true', 'jsonl', str(tmp_path/'archive'), '12000'))
    monkeypatch.setattr(bridge, 'CHAT_ARCHIVE_SERVICE', service)
    monkeypatch.setattr(bridge, 'schedule_history_index', lambda *a: None)
    job = draw_command.Request(event, GROUP, 0, image_prompt='蓝色小猫，柔光')
    async def call(*args, **kwargs):
        if mode == 'recalled': bridge._reply_trace_epochs[GROUP] = 1
        if mode == 'disabled': monkeypatch.setattr(bridge, 'DRAW_ENABLED', False)
        return {'status': 'ok', 'data': {} if mode == 'no_receipt' else {'message_id': 901}}
    monkeypatch.setattr(bridge.ONEBOT_REVERSE_WS, 'call', call)
    async def run():
        token = draw_command.ARCHIVE_REQUEST.set(job)
        try:
            return await bridge.send_group_msg(GROUP+1 if mode == 'other_group' else GROUP,
                                               image_generation.segments(png(), event['user_id']))
        finally:
            draw_command.ARCHIVE_REQUEST.reset(token)
    result = asyncio.run(run())
    rows = list((tmp_path/'archive').rglob('*.jsonl'))
    if mode == 'no_receipt':
        assert result == {'error': 'draw_receipt_missing'} and not rows
    else:
        body = rows[0].read_text()
        assert ('蓝色小猫' in body) == (mode == 'ok')
        assert 'base64' not in body
    assert draw_command.ARCHIVE_REQUEST.get() is None


def test_webhook_uses_normal_model_route_instead_of_command_bypass(monkeypatch):
    from test_action_tools import test_old_commands_have_no_immediate_ingress_path
    test_old_commands_have_no_immediate_ingress_path(monkeypatch, '/draw 猫')


@pytest.mark.parametrize('quote_group,expected', [(GROUP, True), (GROUP+1, False)])
def test_only_explicit_same_group_quote_reaches_refiner(monkeypatch, quote_group, expected):
    bridge, event = configure(monkeypatch)
    event['message'].insert(0, {'type': 'reply', 'data': {'id': '123'}})
    seen = []
    async def notice(*args, **kwargs): return {'ok': True}
    monkeypatch.setattr(bridge, 'draw_notice', notice)
    monkeypatch.setattr(bridge, 'recent_message_by_id', lambda *args: None)
    async def fetch(mid):
        return {'status': 'ok', 'retcode': 0, 'data': {'group_id': quote_group,
            'message_id': 123, 'message_type': 'group', 'message': '蓝色背景'}}
    async def refine(content, quote="", **kwargs):
        seen.append(kwargs.get("context", quote))
        bridge._reply_trace_epochs[GROUP] = 1  # Stop before a paid image request.
        return content
    monkeypatch.setattr(bridge, 'fetch_quoted_message', fetch)
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'refine', refine)
    async def run():
        await bridge.submit_draw_command(event)
        await bridge.DRAW_FLIGHT.for_group(GROUP).task
        assert ('蓝色背景' in seen[0]) is expected
    asyncio.run(run())


def test_recall_while_waiting_for_send_lock_suppresses_image(monkeypatch):
    bridge, event = configure(monkeypatch)
    sent = []
    async def notice(*args, **kwargs): return {'ok': True}
    monkeypatch.setattr(bridge, 'draw_notice', notice)
    async def refine(*args, **kwargs): return '小猫'
    async def generate(*args): return png()
    async def send(*args): sent.append(args)
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'refine', refine)
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'generate', generate)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    async def run():
        lock = bridge.send_lock_for_group(GROUP)
        await lock.acquire()
        await bridge.submit_draw_command(event)
        task = bridge.DRAW_FLIGHT.for_group(GROUP).task
        for _ in range(100):
            await asyncio.sleep(.005)
            if bridge.DRAW_FLIGHT.for_group(GROUP).active.send_started: break
        assert bridge.DRAW_FLIGHT.for_group(GROUP).active.send_started
        bridge._reply_trace_epochs[GROUP] = 1
        bridge.DRAW_FLIGHT.invalidate(GROUP)
        lock.release()
        await task
        assert not sent and bridge.DRAW_FLIGHT.for_group(GROUP).retained is None
    asyncio.run(run())


def test_event_command_quote_mention_and_forward_boundaries():
    assert draw_command.event_content({'message': '[CQ:reply,id=123][CQ:at,qq=42] /draw 小猫'}) == '小猫'
    assert draw_command.event_content({'message': [{'type': 'node', 'data': {
        'content': [{'type': 'text', 'data': {'text': '/draw 小猫'}}]}}]}) is None
    assert draw_command.event_content({'message': '/drawer cat'}) is None


def test_decoded_pixel_and_byte_bounds(monkeypatch):
    payload = {'data': [{'b64_json': base64.b64encode(png()).decode()}]}
    monkeypatch.setattr(image_generation, 'MAX_PIXELS', 100)
    with pytest.raises(image_generation.GenerationError, match='invalid_image'):
        image_generation.decode_image(payload)
    monkeypatch.setattr(image_generation, 'MAX_PIXELS', 1000)
    monkeypatch.setattr(image_generation, 'MAX_IMAGE_BYTES', 10)
    with pytest.raises(image_generation.GenerationError, match='invalid_image'):
        image_generation.decode_image(payload)


def test_health_draw_state_requires_authorization(monkeypatch):
    bridge, _ = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'BRIDGE_INBOUND_TOKEN', 'invented')
    class Request:
        headers = {}
    async def run():
        req = Request()
        assert 'draw' not in await bridge.health(req)
        req.headers = {'authorization': 'Bearer invented'}
        data = await bridge.health(req)
        assert data['draw'] == {'enabled': True, 'busy': False, 'waiting': 0, 'retained_result': False,
                                'active_groups': 0, 'retained_groups': 0,
                                'preparation_timeout_seconds': 30.0,
                                'prompt_model': bridge.DRAW_CLIENT.rewrite.model}
        assert bridge.build_admin_state(GROUP)['draw'] == data['draw']
    asyncio.run(run())


@pytest.mark.parametrize('mode', ['ok', 'rewrite_failed', 'ack_failed', 'ack_timeout', 'recalled_during_ack'])
def test_empty_draw_is_acknowledged_then_model_invents_prompt(monkeypatch, mode):
    bridge, event = configure(monkeypatch)
    event['message'] = [{'type': 'text', 'data': {'text': '/draw   '}}]
    calls, messages = [], []
    async def post(route, body, **kwargs):
        calls.append(body)
        assert messages[0][-1]['data']['text'] == '任务收到，生成中。'
        assert '未提供' in body['messages'][1]['content']
        if mode == 'rewrite_failed': raise image_generation.GenerationError('timeout')
        return {'result': '山顶的一座白色灯塔，夜空，水彩画。'}
    async def generate(prompt):
        assert prompt == '山顶的一座白色灯塔，夜空，水彩画。'
        calls.append('image')
        return png()
    async def send(group, message):
        messages.append(message)
        assert group == GROUP
        if len(messages) == 1:
            if mode == 'ack_failed': return {'status': 'failed', 'retcode': 100}
            if mode == 'ack_timeout': raise TimeoutError
            if mode == 'recalled_during_ack':
                bridge._reply_trace_epochs[GROUP] = 1
                bridge.DRAW_FLIGHT.invalidate(GROUP)
        return {'status': 'ok', 'data': {'message_id': 902}}
    monkeypatch.setattr(bridge.DRAW_CLIENT, '_post', post)
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'generate', generate)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    async def run():
        result = await bridge.submit_draw_command(event)
        assert result['status'] == 'accepted'
        await bridge.DRAW_FLIGHT.for_group(GROUP).task
        assert bridge.DRAW_FLIGHT.for_group(GROUP).active is None
        if mode == 'recalled_during_ack':
            assert not calls and len(messages) == 1
        elif mode == 'rewrite_failed':
            assert len(calls) == 1 and len(messages) == 2
            assert messages[1][-1]['data']['text'] == '这次没能准备好绘图提示词，请稍后再试。本次不计入绘图次数。'
        else:
            assert len(calls) == 2 and len(messages) == 2
            assert messages[1][0] == {'type': 'at', 'data': {'qq': str(event['user_id'])}}
            assert messages[1][1]['type'] == 'image'
    asyncio.run(run())


def test_empty_draw_queues_and_duplicate_not_acknowledged(monkeypatch):
    bridge, event = configure(monkeypatch)
    event['message'] = [{'type': 'text', 'data': {'text': '/draw'}}]
    entered, release = asyncio.Event(), asyncio.Event()
    messages, rewrites = [], []
    async def refine(*args, **kwargs):
        rewrites.append(args)
        entered.set()
        await release.wait()
        return '小猫'
    async def generate(*args): return png()
    async def send(group, message):
        messages.append(message)
        return {'status': 'ok', 'data': {'message_id': 903}}
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'refine', refine)
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'generate', generate)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    async def run():
        await bridge.submit_draw_command(event)
        await entered.wait()
        assert (await bridge.submit_draw_command(event))['status'] == 'duplicate'
        await bridge.submit_draw_command({**event, 'message_id': 702})
        assert [m[-1]['data']['text'] for m in messages] == ['任务收到，生成中。', '上一张还在画，已帮你排上队（排到时核对今日额度），画完就发。']
        assert len(rewrites) == 1
        task = bridge.DRAW_FLIGHT.for_group(GROUP).task
        release.set()
        await task
    asyncio.run(run())

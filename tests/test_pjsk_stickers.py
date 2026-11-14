"""Actual pinned assets, synthetic captions and mocked QQ/model boundaries."""
import asyncio
import base64
import hashlib
import io
import json

from PIL import Image
import pytest

from qq_hermes_bridge import fun_commands, pjsk_stickers as stickers
from test_fun_runtime import setup_runtime, GROUP


@pytest.mark.parametrize('content,expected', [('', None), ('01', stickers.Request(1)),
    ('1', stickers.Request(1)), ('01 02', stickers.Request(1, 2)),
    ('1 2 今天也要加油', stickers.Request(1, 2, '今天也要加油')),
    ('26 14 早上  好\n第 2 天', stickers.Request(26, 14, '早上  好\n第 2 天')),
    ('01 01 123', stickers.Request(1, 1, '123')),
    ('01 01 /模板 02', stickers.Request(1, 1, '/模板 02'))])
def test_positional_ids_and_literal_body(content, expected):
    assert stickers.parse(content) == expected


@pytest.mark.parametrize('content', ['00', '27', '01 00 hi', '01 14 hi', '26 15 hi',
    '359 hi', '-1 01 hi', '初音 01 hi', '01 今天好', '01 001 hi',
    '../../x', 'https://example.com', '01 01 ' + '字'*81,
    '01 01 a\nb\nc\nd\ne', '01 01 a\x00b'])
def test_invalid_id_paths_and_bounds(content):
    with pytest.raises(fun_commands.InputError):
        stickers.parse(content)


def test_fixed_manifest_asset_integrity_and_font_fallback():
    manifest = json.loads((stickers.ASSETS/'manifest.json').read_text())
    assert list(stickers.catalog()) == list(range(1, 360))
    assert stickers.catalog()[5]['source_path'].endswith('Miku_06.png')
    for item in manifest['templates'] + manifest['fonts'] + manifest['notices']:
        data = (stickers.ASSETS/item['file']).read_bytes()
        assert hashlib.sha256(data).hexdigest() == item['sha256']
        assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest() == item['blob']
    assert all(stickers._font_index(char) in (0, 1) for char in '今天也要加油吗こんにちは！abc123')
    with pytest.raises(fun_commands.InputError, match='Emoji'):
        stickers.render(1, '早上好🫠')


@pytest.mark.parametrize('number', list(stickers.catalog()))
def test_every_preview_is_transparent_png(number):
    image = stickers.render(number)
    with Image.open(io.BytesIO(image)) as result:
        assert result.format == 'PNG' and result.size == (888, 768) and result.mode == 'RGBA'
        assert result.getextrema()[3][0] == 0
    assert len(image) < 2_000_000


@pytest.mark.parametrize('text', ['今天也要加油', 'こんにちは！', '今天も元気です！',
    '没有问题\n交给我吧', 'a  b  c', '一个较长的中文测试句子需要自动调整字号但不可以丢掉任何文字'])
def test_caption_fits_and_preserves_text(text):
    item = stickers.catalog()[1]
    layer, size = stickers.caption_layer(text, item)
    assert size >= stickers.MIN_SIZE and layer.width <= 840 and layer.height <= 420
    stroke = max(2, round(size * .095)) * stickers.SCALE
    lines = stickers._wrap(text, size, 270*stickers.SCALE - 2*stroke)
    assert len(lines) <= 4 and ''.join(lines) == text.replace('\n', '')
    result = stickers.render(1, text)
    assert result != stickers.render(1) and len(result) < 2_000_000


def test_short_caption_prefers_one_line_and_overflow_is_not_truncated():
    text = '今天也要加油'
    _, size = stickers.caption_layer(text, stickers.catalog()[1])
    stroke = max(2, round(size * .095))*stickers.SCALE
    assert len(stickers._wrap(text, size, 270*stickers.SCALE - 2*stroke)) == 1
    with pytest.raises(fun_commands.InputError, match='放不下'):
        stickers.render(1, '满'*80)


def runtime(monkeypatch, command='/贴纸 01 01 今天也要加油'):
    bridge, event = setup_runtime(monkeypatch, command)
    monkeypatch.setattr(bridge, 'STICKER_GROUPS', frozenset({GROUP}))
    monkeypatch.setattr(bridge, 'run_text_http_result', lambda *a, **k: pytest.fail('stickers must not call a model'))
    return bridge, event


@pytest.mark.parametrize('command', ['/贴纸', '/贴纸 01', '/贴纸 02', '/贴纸 01 01', '/贴纸 01 01 今天也要加油', '/贴纸 26 14 你好'])
def test_help_preview_generate_routing(monkeypatch, command):
    bridge, event = runtime(monkeypatch, command)
    sent = []
    async def send(group, message, *, before_send, **kwargs):
        assert group == GROUP and not before_send()
        sent.append(message)
        return {'status': 'ok', 'data': {'message_id': 72}}, False
    monkeypatch.setattr(bridge, 'send_group_msg_rate_limited', send)
    async def run():
        action = bridge.select_command_action(event, command, GROUP)
        assert action['command'] == 'sticker'
        response = await bridge.execute_command_action(GROUP, event, action)
        if command == '/贴纸':
            assert not bridge.FUN_JOBS.active
            assert sent[0][-1]['data']['text'] == stickers.help_text()
        else:
            assert response['status'] == 'accepted'
            await next(iter(bridge.FUN_JOBS.active.values()))[1]
            assert len(sent) == 1 and sent[0][0]['type'] == 'reply'
            data = next(p['data']['file'] for p in sent[0] if p['type'] == 'image')
            with Image.open(io.BytesIO(base64.b64decode(data.removeprefix('base64://')))) as image:
                assert image.mode == 'RGBA'
        await bridge.FUN_JOBS.close()
    asyncio.run(run())


@pytest.mark.parametrize('mode', ['other_group', 'invalid', 'removed_alias'])
def test_boundaries_do_not_create_jobs(monkeypatch, mode):
    bridge, event = runtime(monkeypatch)
    notices = []
    async def notice(event, text, **kwargs):
        notices.append(text)
        return {'ok': True}
    monkeypatch.setattr(bridge, 'fun_notice', notice)
    if mode == 'other_group': event['group_id'] = GROUP+1
    if mode == 'invalid': event['message'] = '/贴纸 999 hi'
    if mode == 'removed_alias': event['message'] = '/模板 01'
    asyncio.run(bridge.submit_fun_command(event))
    assert not bridge.FUN_JOBS.active
    if mode == 'removed_alias':
        assert not notices and bridge.select_command_action(event, '/模板 01', GROUP) is None
    else:
        assert len(notices) == 1


@pytest.mark.parametrize('mode', ['recall', 'disabled', 'uncertain', 'no_receipt'])
def test_final_send_guard_and_no_automatic_retry(monkeypatch, mode):
    bridge, event = runtime(monkeypatch)
    sent = []
    async def send(group, message, *, before_send, **kwargs):
        is_image = any(p['type'] == 'image' for p in message)
        if is_image and mode == 'recall': bridge._reply_trace_epochs[GROUP] = 1
        if is_image and mode == 'disabled': bridge.STICKER_GROUPS = frozenset()
        if before_send(): return {}, True
        sent.append(message)
        if is_image:
            return ({'error': 'timeout'} if mode == 'uncertain' else {'status': 'ok', 'data': {}}), False
        return {'status': 'ok', 'data': {'message_id': 72}}, False
    monkeypatch.setattr(bridge, 'send_group_msg_rate_limited', send)
    async def run():
        await bridge.submit_fun_command(event)
        await next(iter(bridge.FUN_JOBS.active.values()))[1]
        if mode in {'recall', 'disabled'}:
            assert not sent
        else:
            assert sum(any(p['type']=='image' for p in m) for m in sent) == 1
            assert '没有确认送达' in sent[-1][-1]['data']['text']
        await bridge.FUN_JOBS.close()
    asyncio.run(run())


def test_user_cooldown_group_singleflight_and_cancel_before_start():
    async def run():
        now = [100.]
        owner = fun_commands.Jobs(clock=lambda: now[0])
        release = asyncio.Event()
        calls = []
        async def work(job):
            calls.append(job)
            await release.wait()
        async def failed(*a): pytest.fail('unexpected')
        e = {'group_id': 1, 'message_id': 1, 'user_id': 10}
        assert owner.submit(e, 'sticker', '01 hi', 0, work, failed) == 'accepted'
        assert owner.submit(e, 'sticker', '01 hi', 0, work, failed) == 'duplicate'
        assert owner.submit({**e, 'message_id': 2, 'user_id': 20}, 'sticker', '01 hi', 0, work, failed) == 'busy'
        owner.invalidate(1)
        task = next(iter(owner.active.values()))[1]
        await asyncio.gather(task, return_exceptions=True)
        await asyncio.sleep(0)
        assert not calls and not owner.active
        assert owner.submit({**e, 'message_id': 3}, 'sticker', '01 hi', 0, work, failed) == 'cooldown'
        assert owner.submit({**e, 'message_id': 4, 'user_id': 20}, 'sticker', '01 hi', 0, work, failed) == 'accepted'
        await owner.close()
    asyncio.run(run())


def test_character_directory_is_complete_and_bounded():
    directory = stickers.help_text()
    assert '26个角色 / 359张模板' in directory
    assert len(directory) < 2000
    assert list(stickers.characters()) == list(range(1, 27))
    for number, items in stickers.characters().items():
        assert f'{number:02d} · {items[0]["character_name"]}' in directory
        assert [item['action_id'] for item in items] == list(range(1, len(items) + 1))
        assert all(item['character_id'] == number for item in items)
    assert stickers.characters()[1][0]['character'] == 'miku'
    assert stickers.characters()[2][0]['character'] == 'rin'
    assert stickers.characters()[26][0]['character'] == 'mizuki'
    assert stickers.parse('01 02 镜音铃 03') == stickers.Request(1, 2, '镜音铃 03')


@pytest.mark.parametrize('character', range(1, 27))
def test_character_action_sheet_and_preview_mapping(character):
    request = stickers.parse(str(character))
    output = stickers.render_request(request)
    with Image.open(io.BytesIO(output)) as sheet:
        assert sheet.format == 'PNG' and sheet.width == 960
        assert sheet.height <= 896
    assert len(output) < 2_000_000
    assert '告诉我动作编号和想配的文字' in stickers.reply_label(request)
    assert '/贴纸' not in stickers.reply_label(request)
    for item in stickers.characters()[character]:
        request = stickers.parse(f'{character} {item["action_id"]}')
        assert stickers.render_request(request) == stickers.render(item['id'])


def test_original_miku_ids_and_assets_are_unchanged():
    suffixes = [1, 2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 14, 16]
    for number, suffix in enumerate(suffixes, 1):
        item = stickers.catalog()[number]
        assert item['character'] == 'miku'
        assert item['source_path'].endswith(f'Miku_{suffix:02d}.png')
    assert stickers.catalog()[1]['name'] == '初音未来·挥手'
    assert stickers.catalog()[13]['name'] == '初音未来·灰发爱心'


@pytest.mark.parametrize('number', list(stickers.catalog()))
def test_all_character_layouts_keep_caption_inside_canvas(number):
    item = stickers.catalog()[number]
    layer, size = stickers.caption_layer('今天也要加油', item)
    y = max(6 * stickers.SCALE, round((item['text']['y'] - size) * stickers.SCALE))
    assert y + layer.height <= stickers.CANVAS[1]
    assert layer.width + 12 * stickers.SCALE <= stickers.CANVAS[0]
    assert len(stickers.render(number, '今天也要加油')) < 2_000_000

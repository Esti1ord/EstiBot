import asyncio
import base64
import io
import json
import logging
import wave

import httpx
import pytest

from qq_hermes_bridge import media, message_content, reply_trace, telegram_adapter as tg, text_utils, voice_output
from test_direct_reply_inflight import configure_bridge, load_bridge_module


TOKEN = '123456789:AAFakeSyntheticTokenForUnitTestsOnly01'
CHAT = -1001234567890
GROUP = tg.tg_chat_to_group_id(CHAT)
USER = {'id': 1234, 'username': 'Nova', 'first_name': '小星'}
BOT = {'id': 123456789, 'username': 'Estilord_bot', 'first_name': 'Esti'}


def update(**message):
    return {'message': {'message_id': 23, 'from': USER, 'chat': {'id': CHAT, 'type': 'supergroup'}, **message}}


def runtime(handler=None, **kwargs):
    value = tg.TelegramRuntime(TOKEN, enabled=True, transport=httpx.MockTransport(handler) if handler else None, **kwargs)
    value.bot_username = BOT['username']
    return value


def test_namespace_and_config(tmp_path):
    for chat in (-1, CHAT, -49_999_999_999_999):
        group = tg.tg_chat_to_group_id(chat)
        assert tg.is_telegram_group(group) and not tg.is_telegram_private(group) and 0 < group < 10**15
        assert tg.group_id_to_tg_chat_id(group) == chat
        assert voice_output.Settings(enabled=True, all_groups=True).active(group)
        assert reply_trace.Store(reply_trace.Config(True, tmp_path)).write(group, 'a'*20, 'test', {})
    priv = tg.tg_chat_to_group_id(USER['id'], allow_private=True)
    assert tg.is_telegram_group(priv) and tg.is_telegram_private(priv) and tg.group_id_to_tg_chat_id(priv) == USER['id']
    for value in (True, -10**14, 0, 1, '-1'):
        assert tg.tg_chat_to_group_id(value) is None
    assert not tg.is_telegram_group(tg.TG_GROUP_MAX)
    with pytest.raises(ValueError):
        tg.group_id_to_tg_chat_id(2)
    assert tg.parse_allowed_groups(f'{CHAT}, {GROUP}, invalid, 23') == {GROUP}
    assert tg.normalize_proxy_url(' socks://local:9090 ') == 'http://local:9090'
    assert tg.bot_id_from_token(TOKEN) == str(BOT['id'])
    assert tg.bot_id_from_token('invalid') == ''


def test_entities_and_admission():
    value = runtime()
    text = '😀 @ESTILORD_bot @nova 甲 link @unknown'
    _, event = value.normalize_update(update(text=text, entities=[
        {'type': 'mention', 'offset': 3, 'length': 13}, {'type': 'mention', 'offset': 17, 'length': 5},
        {'type': 'text_mention', 'offset': 23, 'length': 1, 'user': {'id': 45, 'first_name': '甲'}},
        {'type': 'text_link', 'offset': 25, 'length': 4, 'url': 'https://example.org/path'},
        {'type': 'mention', 'offset': 30, 'length': 8}]))
    parts = event['message']
    assert [part['data']['qq'] for part in parts if part['type'] == 'at'] == [str(BOT['id']), '1234', '45']
    assert message_content.extract_public_urls(parts) == ('https://example.org/path',)
    assert parts[-1]['data']['text'] == '@unknown'
    for suffix, expected in [('Estilord_bot', '/draw'), ('OtherBot', '/draw@OtherBot')]:
        command = '/draw@' + suffix
        _, event = value.normalize_update(update(text=command + ' 猫', entities=[
            {'type': 'bot_command', 'offset': 0, 'length': len(command)}]))
        assert event['message'][0] == {'type': 'text', 'data': {'text': expected}}
        assert (event.get('_telegram_command') == '/draw') == (suffix != 'OtherBot')
    assert value.normalize_update(update(chat={'type': 'channel', 'id': CHAT})) == ('ignore', None)
    assert runtime(private_enabled=False).normalize_update(update(chat={'type': 'private', 'id': USER['id']}, text='hi')) == ('ignore', None)
    assert value.normalize_update(update(new_chat_members=[BOT])) == ('ignore', None)
    assert runtime(allowed_groups={GROUP+1}).normalize_update(update()) == ('ignore', None)


def test_reply_and_media():
    value = runtime(max_image_bytes=4)
    reply = {'message_id': 1, 'from': BOT, 'forum_topic_created': {}}
    _, event = value.normalize_update(update(is_topic_message=True, reply_to_message=reply, text='hello'))
    assert [part['type'] for part in event['message']] == ['text']
    photo = [{'file_id': 'small', 'file_size': 3}, {'file_id': 'large', 'file_size': 8}]
    reply.update(photo=photo, caption='sunset')
    _, event = value.normalize_update(update(is_topic_message=True, reply_to_message=reply, text='why?'))
    bridge = load_bridge_module()
    assert bridge.is_reply_to_me(event)
    assert bridge.media_refs_for_event(event, max_refs=2, include_reply_media=True)[0].file_id == 'tgfile:small'
    assert event['message'][0]['data']['text'] == 'sunset'
    for sticker, expected in [({'file_id': 'webp'}, 'webp'), ({'is_animated': True, 'thumb': {'file_id': 'thumb'}}, 'thumb')]:
        _, event = value.normalize_update(update(sticker=sticker))
        assert event['message'][0]['data'] == {'file': 'tgfile:'+expected, 'sub_type': 1, 'summary': '贴纸'}
    _, event = value.normalize_update(update(document={'file_id': 'mypng', 'mime_type': 'image/png'},
        caption='@Estilord_bot', caption_entities=[{'type': 'mention', 'length': 13, 'offset': 0}],
        forward_origin={'type': 'hidden_user', 'sender_user_name': '远方'}))
    assert [part['type'] for part in event['message']] == ['text', 'at', 'image']
    assert '远方' in event['message'][0]['data']['text']


def test_cache_bounds_and_collision():
    value = runtime()
    for mid in range(501):
        value.normalize_update(update(message_id=mid, **{'from': {'id': 1000+mid, 'username': f'user{mid}'}}))
    assert len(value.messages[GROUP]) == 200 and len(value.members[GROUP]) == len(value.usernames[GROUP]) == 500
    assert value.get_cached_message('300') is None
    value.normalize_update(update(message_id=500, chat={'id': CHAT-1, 'type': 'group'}))
    assert value.get_cached_message('500') is None
    assert value.get_cached_message('500', GROUP)['group_id'] == GROUP


def test_platform_scope(monkeypatch):
    bridge = load_bridge_module()
    value = runtime()
    _, event = value.normalize_update(update())
    monkeypatch.setattr(bridge, 'TELEGRAM_RUNTIME', value)
    monkeypatch.setattr(bridge, 'TELEGRAM_ALLOWED_GROUP_IDS', {GROUP})
    monkeypatch.setattr(bridge, 'TELEGRAM_ADMIN_IDS', {USER['id']})
    monkeypatch.setattr(bridge, 'BOT_ADMIN_IDS', {42})
    monkeypatch.setattr(bridge, 'BOT_QQ', '987654321')
    assert bridge.bot_id_for_group(17) == '987654321' and bridge.bot_id_for_group(GROUP) == str(BOT['id'])
    assert bridge.bot_admin(event) and not bridge.bot_admin({**event, 'group_id': 17})
    assert not bridge.bot_admin({**event, 'user_id': 42})
    assert bridge.is_allowed_group(event) and not bridge.is_allowed_group({**event, 'group_id': GROUP+1})
    async def run():
        assert (await bridge.fetch_quoted_message('23'))['data']['group_id'] == GROUP
        assert (await bridge.quote_fetcher_for_group(GROUP+1)('23'))['status'] == 'failed'
        assert (await bridge.process_qq_event(event))['ignored'] == 'other_group'
        assert (await bridge.process_qq_event({'post_type': 'message', 'message_type': 'group', 'group_id': 17,
            'message': [{'type': 'image', 'data': {'file': 'tgfile:injected'}}]}))['ignored'] == 'invalid_media'
        with pytest.raises(ValueError, match='invalid_file_id'):
            await bridge.resolve_group_file_url(17, 'tgfile:injected')
    asyncio.run(run())
    monkeypatch.setattr(bridge, 'TELEGRAM_RUNTIME', tg.TelegramRuntime(TOKEN, enabled=False))
    monkeypatch.setattr(bridge, 'TELEGRAM_ENABLED', False)
    assert not bridge.group_access_enabled(GROUP)


@pytest.mark.parametrize('name,handler', [('draw', 'submit_draw_command'), ('speak', 'enqueue_speak_command'),
    ('daily', 'submit_fun_command'), ('wordcloud', 'submit_fun_command'), ('jrrp', 'execute_command_action'),
    ('stat', 'execute_command_action')])
def test_addressed_slash_command_ingress(monkeypatch, name, handler):
    bridge = load_bridge_module()
    value = runtime()
    monkeypatch.setattr(bridge, 'TELEGRAM_RUNTIME', value)
    async def dispatched(*args):
        if handler == 'execute_command_action':
            assert args[-1]['command'] == name
        return {'handled': name}
    monkeypatch.setattr(bridge, handler, dispatched)
    monkeypatch.setattr(bridge, 'build_jrrp_reply', lambda *args: ('synthetic', False))
    command = '/'+name+'@ESTILORD_bot'
    _, event = value.normalize_update(update(text=command, entities=[
        {'type': 'bot_command', 'offset': 0, 'length': len(command)}]))
    assert asyncio.run(bridge.process_onebot_event(event)) == {'handled': name}


def test_delivery(caplog):
    caplog.set_level(logging.INFO, logger='httpx')
    calls = []

    def handle(request):
        calls.append((request.url.path.rsplit('/', 1)[1], request.content))
        return httpx.Response(200, json={'ok': True, 'result': {'message_id': len(calls)}})

    value = runtime(handle)
    value.normalize_update(update())

    async def run():
        message = '[CQ:reply,id=23][CQ:at,qq=1234] hi\n' + 'b'*4000
        result = await value.send_group_msg(GROUP, [{'type': 'node', 'data': {'content': message}}])
        assert result['data']['message_id'] == 2
        first, second = [json.loads(body) for _, body in calls]
        assert first['reply_parameters'] == {'message_id': 23, 'allow_sending_without_reply': True}
        assert first['text'] == '@Nova hi\n' and second['text'] == 'b'*4000
        assert first['link_preview_options'] == {'is_disabled': True}
        image = {'type': 'image', 'data': {'file': 'base64://'+base64.b64encode(b'photo').decode()}}
        for length in (1024, 1025):
            await value.send_group_msg(GROUP, [image, {'type': 'text', 'data': {'text': 'x'*length}}])
        assert calls[2][0] == calls[3][0] == 'sendPhoto'
        assert b'x'*1024 in calls[2][1] and b'caption' not in calls[3][1]
        assert json.loads(calls[4][1])['text'] == 'x'*1025
        wav = io.BytesIO()
        with wave.open(wav, 'wb') as stream:
            stream.setparams((1, 2, 32000, 0, 'NONE', ''))
            stream.writeframes(bytes(6400))
        result = await value.send_group_msg(GROUP, [{'type': 'record', 'data': {
            'file': 'base64://'+base64.b64encode(wav.getvalue()).decode()}}])
        assert result['retcode'] == 0 and calls[-1][0] == 'sendVoice'
        assert b'OggS' in calls[-1][1] and b'OpusHead' in calls[-1][1]
        await value.close()

    asyncio.run(run())
    assert TOKEN not in caplog.text


def test_secrets_and_failures():
    for secret in (
        TOKEN,
        'https://api.telegram.org/file/bot'+TOKEN+'/photos/1.jpg',
        'https://tg-proxy.example.org/bot'+TOKEN+'/getMe',
    ):
        assert text_utils.contains_authentication_secret(secret)
        assert TOKEN not in text_utils.redact_secrets(secret)
    valid_buf = io.BytesIO()
    with wave.open(valid_buf, 'wb') as stream:
        stream.setparams((1, 2, 16000, 0, 'NONE', ''))
        stream.writeframes(b'\x00\x00' * 16)
    zero_rate = bytearray(valid_buf.getvalue())
    zero_rate[24:28] = (0).to_bytes(4, 'little')
    one_rate = bytearray(valid_buf.getvalue())
    one_rate[24:28] = (1).to_bytes(4, 'little')
    for bad in (b'', bytes(zero_rate), bytes(one_rate)):
        with pytest.raises(ValueError):
            tg.wav_to_ogg_opus(bad)
    value = runtime(lambda req: httpx.Response(403, json={'ok': False, 'error_code': 403, 'description': TOKEN+' secret chat'}))
    _, event = value.normalize_update(update(photo=[{'file_id': 'image123'}]))
    assert 'tgfile:image123' in str(event) and TOKEN not in str(event)
    async def run():
        result = await value.send_group_msg(GROUP, 'secret chat')
        assert result == {'status': 'failed', 'retcode': 403, 'status_code': 403, 'error': 'api_rejected'}
        await value.close()
    asyncio.run(run())


@pytest.mark.parametrize('path,size,raw,expected', [('../outside', 4, b'', 'invalid_file_path'),
    ('https://other', 4, b'', 'invalid_file_path'), ('images/file', 20, b'', 'file_too_large'),
    ('images/file', 0, bytes(11), 'file_too_large'), ('images/file', 0, b'plain', 'unsupported_content_type'),
    ('images/file', 8, b'\x89PNG\r\n\x1a\n', '')])
def test_file_fetch(path, size, raw, expected):
    def handle(req):
        if req.method == 'POST':
            return httpx.Response(200, json={'ok': True, 'result': {'file_path': path, 'file_size': size}})
        return httpx.Response(200, content=raw)
    value = runtime(handle)
    async def run():
        result = await value.fetch_media(media.MediaRef(0, 'image', 'tgfile:test'), timeout=1, max_bytes=10,
                                        allowed_content_types={'image/png'})
        assert result.error == expected
        if not expected:
            assert result.content == raw and result.source_host == 'api.telegram.org'
        await value.close()
    asyncio.run(run())


def test_end_to_end_and_edit(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    sent = []
    def handle(request):
        assert request.url.path.endswith('/sendMessage')
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={'ok': True, 'result': {'message_id': 24}})
    value = runtime(handle)
    monkeypatch.setattr(bridge, 'TELEGRAM_RUNTIME', value)
    monkeypatch.setattr(bridge, 'generate_text_raw', lambda *args, **kw: '合成回答')
    monkeypatch.setattr(bridge, 'CONTEXT_PERSIST_ENABLED', False)
    async def run():
        _, event = value.normalize_update(update(is_topic_message=True, message_thread_id=81, text='@Estilord_bot 你好', entities=[
            {'type': 'mention', 'offset': 0, 'length': 13}]))
        assert (await bridge.process_onebot_event(event))['queued']
        await bridge.wait_reply_worker(GROUP)
        assert len(sent) == 1 and sent[0]['chat_id'] == CHAT and sent[0]['text'] == '合成回答'
        assert sent[0]['message_thread_id'] == 81
        kind, edited = value.normalize_update({'edited_message': update(text='编辑后')['message']})
        assert kind == 'edit'
        await bridge.apply_edited_group_message(edited)
        assert bridge.recent_message_by_id(GROUP, '23')['text'] == '编辑后'
        assert len(sent) == 1 and not bridge.recent_messages_for_group(975688631)
        # Telegram private DM works without @mention, while QQ OneBot private remains ignored.
        priv_group = tg.tg_chat_to_group_id(USER['id'], allow_private=True)
        _, dm_event = value.normalize_update(update(chat={'id': USER['id'], 'type': 'private'}, message_id=99, text='私聊你好'))
        assert (await bridge.process_onebot_event(dm_event))['queued']
        await bridge.wait_reply_worker(priv_group)
        assert len(sent) == 2 and sent[1]['chat_id'] == USER['id'] and sent[1]['text'] == '合成回答'
        assert 'message_thread_id' not in sent[1]
        assert (await bridge.process_qq_event({'post_type': 'message', 'message_type': 'private', 'user_id': 1234, 'message': 'hi'}))['ignored'] == 'not_group_message'
        await value.close()
    asyncio.run(run())


def test_long_poll_and_status(monkeypatch):
    async def run():
        ready = asyncio.Event()
        methods, delivered = [], []
        async def handle(req):
            method = req.url.path.rsplit('/', 1)[1]
            params = json.loads(req.content)
            methods.append(method)
            if method == 'getUpdates':
                assert params['allowed_updates'] == ['message', 'edited_message'] and params['timeout'] == 25
                if params['offset']:
                    assert params['offset'] == 12
                    ready.set()
                    await asyncio.Event().wait()
                result = [{'update_id': 10, **update(text='one')},
                          {'update_id': 11, 'edited_message': update(text='two')['message']}]
            elif method == 'getMe':
                result = BOT
            elif method == 'getWebhookInfo':
                result = {'url': 'https://example.org/hook'}
            else:
                if method == 'deleteWebhook':
                    assert params == {'drop_pending_updates': False}
                if method == 'setMyCommands':
                    assert {item['command'] for item in params['commands']} == {'jrrp', 'stat', 'draw', 'speak', 'daily', 'wordcloud'}
                result = True
            return httpx.Response(200, json={'ok': True, 'result': result})
        async def message(event):
            delivered.append(('message', event['group_id']))
        async def edit(event):
            delivered.append(('edit', event['group_id']))
        value = runtime(handle)
        bridge = load_bridge_module()
        monkeypatch.setattr(bridge, 'TELEGRAM_RUNTIME', value)
        monkeypatch.setattr(bridge, 'BRIDGE_INBOUND_TOKEN', 'synthetic-inbound')
        monkeypatch.setattr(bridge, 'ONEBOT_ACCESS_TOKEN', 'synthetic-onebot')
        try:
            await value.start(message, edit)
            await asyncio.wait_for(ready.wait(), 2)
            assert methods[:4] == ['getMe', 'getWebhookInfo', 'deleteWebhook', 'setMyCommands']
            assert delivered == [('message', GROUP), ('edit', GROUP)]
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=bridge.app), base_url='http://test') as client:
                assert (await client.get('/health')).json() == {'ok': True}
                assert (await client.get('/telegram/status')).status_code == 401
                for token in ('synthetic-inbound', 'synthetic-onebot'):
                    result = await client.get('/telegram/status', headers={'Authorization': 'Bearer '+token})
                    assert result.json() == value.status() and result.json()['connected'] and TOKEN not in result.text
                health = await client.get('/health', headers={'Authorization': 'Bearer synthetic-inbound'})
                assert health.json()['telegram'] == value.status()
        finally:
            await value.close()
        assert not value.status()['connected']
    asyncio.run(run())

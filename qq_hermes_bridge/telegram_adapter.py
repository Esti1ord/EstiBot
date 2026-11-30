"""Translate Telegram Bot API updates and receipts at the OneBot boundary."""

import asyncio
import base64
from collections import OrderedDict
from contextlib import contextmanager, suppress
from contextvars import ContextVar
import io
import json
import logging
import re
from typing import Any
import wave

import httpx

from . import media, media_fetch, message_content, outbound


TG_GROUP_NAMESPACE = 800_000_000_000_000
TG_PRIVATE_NAMESPACE = 850_000_000_000_000
TG_GROUP_MAX = 900_000_000_000_000
_outbound_topic = ContextVar('telegram_outbound_topic', default=(None, None))


@contextmanager
def event_topic(event):
    token = _outbound_topic.set((event.get('group_id'), event.get('message_thread_id')))
    try:
        yield
    finally:
        _outbound_topic.reset(token)


_SERVICE_MESSAGE_KEYS = frozenset({
    'new_chat_members', 'left_chat_member', 'new_chat_title', 'new_chat_photo',
    'delete_chat_photo', 'group_chat_created', 'supergroup_chat_created',
    'message_auto_delete_timer_changed', 'pinned_message', 'forum_topic_created',
    'forum_topic_edited', 'forum_topic_closed', 'forum_topic_reopened',
})


def tg_chat_to_group_id(chat_id: object, *, allow_private: bool = False) -> int | None:
    if type(chat_id) is not int:
        return None
    if -49_999_999_999_999 <= chat_id < 0:
        return TG_GROUP_NAMESPACE - chat_id
    if allow_private and 0 < chat_id <= 49_999_999_999_999:
        return TG_PRIVATE_NAMESPACE + chat_id
    return None


def is_telegram_group(group_id: object) -> bool:
    return type(group_id) is int and TG_GROUP_NAMESPACE <= group_id < TG_GROUP_MAX


def is_telegram_private(group_id: object) -> bool:
    return type(group_id) is int and TG_PRIVATE_NAMESPACE <= group_id < TG_GROUP_MAX


def group_id_to_tg_chat_id(group_id: int) -> int:
    if not is_telegram_group(group_id):
        raise ValueError('invalid telegram group')
    if is_telegram_private(group_id):
        return group_id - TG_PRIVATE_NAMESPACE
    return TG_GROUP_NAMESPACE - group_id


def bot_id_from_token(token: str) -> str:
    match = re.match(r'^(\d{5,20}):.+', token)
    return match[1] if match else ''


def normalize_proxy_url(proxy: str) -> str | None:
    proxy = proxy.strip()
    return ('http://' + proxy[8:] if proxy.startswith('socks://') else proxy) or None


def parse_allowed_groups(raw: str) -> frozenset[int]:
    groups = set()
    for entry in raw.split(','):
        if re.fullmatch(r'-?[0-9]{1,15}', entry.strip()):
            number = int(entry)
            group = number if is_telegram_group(number) else tg_chat_to_group_id(number)
            if group is not None:
                groups.add(group)
    return frozenset(groups)


def wav_to_ogg_opus(wav_bytes: bytes) -> bytes:
    import numpy as np
    import soundfile

    if not wav_bytes or len(wav_bytes) > 16 * 1024 * 1024:
        raise ValueError('wav_size')
    with wave.open(io.BytesIO(wav_bytes), 'rb') as source:
        channels, width = source.getnchannels(), source.getsampwidth()
        rate, nframes = source.getframerate(), source.getnframes()
        if width != 2 or channels not in {1, 2} or not 8000 <= rate <= 96000 or not 0 < nframes <= rate * 60:
            raise ValueError('invalid_wav_format')
        pcm = source.readframes(nframes)
        if len(pcm) != nframes * channels * 2:
            raise ValueError('truncated_wav')
        samples = np.frombuffer(pcm, dtype='<i2').astype(np.float32)
        samples = samples.reshape(-1, channels).mean(axis=1) / 32768.0
    if rate not in {8000, 12000, 16000, 24000, 48000}:
        positions = np.arange(round(len(samples) * 48000 / rate)) * rate / 48000
        samples = np.interp(positions, np.arange(len(samples)), samples).astype(np.float32)
        rate = 48000
    buf = io.BytesIO()
    soundfile.write(buf, samples, rate, format='OGG', subtype='OPUS')
    return buf.getvalue()


def _name(user):
    return ' '.join(filter(None, (user.get('first_name'), user.get('last_name')))) or str(
        user.get('title') or user.get('username') or user.get('id') or '')


def _text(value):
    return {'type': 'text', 'data': {'text': value}}


def _omit_bot_request(record):
    if isinstance(record.args, tuple) and any(
        (isinstance(arg, httpx.URL) and re.search(r'/(?:file/)?bot\d+:', arg.path))
        or (isinstance(arg, (str, bytes)) and re.search(r'/(?:file/)?bot\d+:', arg.decode('latin1') if isinstance(arg, bytes) else arg))
        for arg in record.args
    ):
        return False
    with suppress(Exception):
        if re.search(r'/(?:file/)?bot\d+:', record.getMessage()):
            return False
    return True


def _chunks(text):
    while len(text) > 4000:
        boundary = text.rfind('\n', 0, 4000) + 1 or 4000
        yield text[:boundary]
        text = text[boundary:]
    if text:
        yield text


class TelegramError(ValueError):
    def __init__(self, reason, code=1, status=0):
        super().__init__(reason)
        self.code = code
        self.status = status


class TelegramRuntime:
    def __init__(self, token='', *, enabled=False, private_enabled=True, proxy='',
                 api_base_url='https://api.telegram.org', allowed_groups=frozenset(),
                 max_image_bytes=10 * 1024 * 1024, transport=None):
        self.token = token
        self.enabled = enabled
        self.private_enabled = private_enabled
        self.proxy = normalize_proxy_url(proxy)
        self.base = api_base_url.rstrip('/')
        self.transport = transport
        self.allowed_groups = allowed_groups
        self.max_image_bytes = max_image_bytes
        self.bot_id = bot_id_from_token(token)
        self.bot_username = self.bot_name = ''
        self.connected = False
        self.members = {}
        self.usernames = {}
        self.messages = {}
        self.client = self.task = None

    def _remember(self, group, user):
        uid = str(user.get('id') or '')
        if not uid:
            return
        members = self.members.setdefault(group, OrderedDict())
        names = self.usernames.setdefault(group, {})
        previous = members.pop(uid, ('', ''))
        if names.get(previous[0].casefold(), (None,))[0] == uid:
            names.pop(previous[0].casefold())
        username, name = user.get('username') or '', _name(user)
        members[uid] = (username, name)
        if username:
            old_uid, old_name = names.get(username.casefold(), (uid, name))
            if old_uid != uid:
                members[old_uid] = ('', old_name)
            names[username.casefold()] = (uid, name)
        if len(members) > 500:
            old_uid, (old_name, _) = members.popitem(last=False)
            if names.get(old_name.casefold(), (None,))[0] == old_uid:
                names.pop(old_name.casefold())

    def _entities(self, group, text, entities):
        raw = text.encode('utf-16-le')
        cursor = 0
        for entity in sorted(entities, key=lambda item: item.get('offset', 0)):
            offset, length = entity.get('offset', -1), entity.get('length', 0)
            if offset < 0 or length <= 0:
                continue
            start = offset * 2
            end = start + length * 2
            if start < cursor or end > len(raw):
                continue
            visible = raw[start:end].decode('utf-16-le')
            kind = entity['type']
            target = None
            if kind == 'mention':
                username = visible[1:].casefold()
                target = self.usernames.get(group, {}).get(username)
                if username == self.bot_username.casefold() and self.bot_id:
                    target = (self.bot_id, self.bot_username)
            elif kind == 'text_mention':
                user = entity['user']
                self._remember(group, user)
                target = (str(user['id']), _name(user))
            elif kind == 'bot_command' and not start and self.bot_username:
                command, _, suffix = visible.partition('@')
                if suffix.casefold() == self.bot_username.casefold():
                    visible = command
            elif kind == 'text_link':
                url = entity.get('url', '')
                if url.startswith(('http://', 'https://')) and url not in visible:
                    visible += f' ({url})'
            else:
                continue
            if start > cursor:
                yield _text(raw[cursor:start].decode('utf-16-le'))
            yield {'type': 'at', 'data': {'qq': target[0], 'name': target[1]}} if target else _text(visible)
            cursor = end
        if cursor < len(raw):
            yield _text(raw[cursor:].decode('utf-16-le'))

    def _segments(self, group, msg):
        origin = msg.get('forward_origin') or {}
        author = (origin.get('sender_user_name') or msg.get('forward_sender_name') or
                  _name(origin.get('sender_user') or origin.get('sender_chat') or origin.get('chat') or
                        msg.get('forward_from') or msg.get('forward_from_chat') or {}))
        if origin or author:
            yield _text(f'[转发消息，原作者：{author or "未知"}]\n')
        text = msg.get('text') or msg.get('caption') or ''
        yield from self._entities(group, text, msg.get('entities') or msg.get('caption_entities') or [])
        photo, sticker, doc = msg.get('photo'), msg.get('sticker'), msg.get('document')
        if photo:
            selected = max((item for item in photo if item.get('file_size', 0) <= self.max_image_bytes),
                           key=lambda item: (item.get('width', 0) * item.get('height', 0), item.get('file_size', 0)),
                           default=min(photo, key=lambda item: item.get('file_size') or 0))
            yield {'type': 'image', 'data': {'file': 'tgfile:' + selected['file_id'], 'sub_type': 0}}
        elif sticker:
            image = (sticker.get('thumbnail') or sticker.get('thumb')) if (
                sticker.get('is_animated') or sticker.get('is_video')) else sticker
            if image and image.get('file_id'):
                yield {'type': 'image', 'data': {'file': 'tgfile:' + image['file_id'], 'sub_type': 1,
                                                 'summary': sticker.get('emoji') or '贴纸'}}
            else:
                yield _text('[贴纸]')
        elif doc:
            file_id = 'tgfile:' + doc['file_id']
            if doc.get('mime_type') in {'image/png', 'image/jpeg', 'image/webp', 'image/gif'}:
                yield {'type': 'image', 'data': {'file': file_id, 'sub_type': 0}}
            else:
                yield {'type': 'file', 'data': {'file_id': file_id, 'name': doc.get('file_name') or 'document',
                                                'size': doc.get('file_size')}}
        elif not text and any(key in msg for key in ('voice', 'video_note', 'audio')):
            yield _text('[音频]' if 'audio' in msg else '[语音]')

    def normalize_update(self, update):
        edited = 'edited_message' in update
        msg = update.get('edited_message' if edited else 'message') or {}
        chat = msg.get('chat') or {}
        chat_type = chat.get('type')
        is_private = chat_type == 'private' and self.private_enabled
        group = tg_chat_to_group_id(chat.get('id'), allow_private=is_private)
        if (chat_type not in ({'group', 'supergroup', 'private'} if self.private_enabled else {'group', 'supergroup'})
                or group is None or (not is_private and self.allowed_groups and group not in self.allowed_groups)):
            return 'ignore', None
        user = msg.get('from') or msg.get('sender_chat') or {}
        self._remember(group, user)
        parts = []
        reply = msg.get('reply_to_message')
        if reply and not (msg.get('is_topic_message') and 'forum_topic_created' in reply and not any(
                reply.get(key) for key in ('text', 'caption', 'photo', 'sticker', 'document', 'voice', 'audio', 'video_note'))):
            sender = reply.get('from') or reply.get('sender_chat') or {}
            self._remember(group, sender)
            parts.append({'type': 'reply', 'data': {'id': str(reply['message_id']), 'qq': str(sender.get('id') or ''),
                         'name': _name(sender), 'text': reply.get('text') or reply.get('caption') or '',
                         'message': list(self._segments(group, reply))}})
        parts.extend(self._segments(group, msg))
        if not parts and (_SERVICE_MESSAGE_KEYS & msg.keys()):
            return 'ignore', None
        event = {'post_type': 'message', 'message_type': 'group', '_platform': 'telegram', 'group_id': group,
                 'self_id': self.bot_id, 'message_id': msg['message_id'], 'message': parts,
                 'time': msg.get('date'), 'user_id': user.get('id'),
                 'sender': {'user_id': user.get('id'), 'nickname': _name(user)}}
        if is_private:
            event['_telegram_private'] = True
        if msg.get('is_topic_message') and type(msg.get('message_thread_id')) is int:
            event['message_thread_id'] = msg['message_thread_id']
        for entity in msg.get('entities') or msg.get('caption_entities') or ():
            if entity['type'] == 'bot_command' and entity['offset'] == 0 and not any(
                    key.startswith('forward_') for key in msg):
                source = (msg.get('text') or msg.get('caption') or '').encode('utf-16-le')
                end = entity['length'] * 2
                command = source[:end].decode('utf-16-le')
                command, _, target = command.partition('@')
                if not target or target.casefold() == self.bot_username.casefold():
                    event['_telegram_command'] = command
                    event['_telegram_args'] = source[end:].decode('utf-16-le').strip()
                break
        if (is_private and self.bot_id and parts
                and event.get('_telegram_command') not in {'/draw', '/speak', '/wordcloud', '/daily', '/jrrp', '/stat'}
                and str(user.get('id') or '') != self.bot_id
                and not any(p.get('type') == 'at' and str(p['data'].get('qq')) == self.bot_id for p in parts)):
            insert_at = 1 if parts[0].get('type') == 'reply' else 0
            parts.insert(insert_at, {'type': 'at', 'data': {'qq': self.bot_id, 'name': self.bot_username or 'Esti'}})
        cache = self.messages.setdefault(group, OrderedDict())
        mid = str(msg['message_id'])
        cache[mid] = event
        cache.move_to_end(mid)
        if len(cache) > 200:
            cache.popitem(last=False)
        return 'edit' if edited else 'message', event

    def get_cached_message(self, message_id, group_id=None):
        if group_id is not None:
            return self.messages.get(group_id, {}).get(str(message_id))
        matches = [cache[str(message_id)] for cache in self.messages.values() if str(message_id) in cache]
        return matches[0] if len(matches) == 1 else None

    def _http(self):
        if self.client is None:
            for logger_name in ('httpx', 'httpcore'):
                logging.getLogger(logger_name).addFilter(_omit_bot_request)
            self.client = httpx.AsyncClient(proxy=self.proxy, transport=self.transport, trust_env=False)
        return self.client

    async def _api(self, method, params=None, files=None, timeout=15):
        params = params or {}
        kwargs = {'data': {key: json.dumps(value) if isinstance(value, dict) else str(value)
                           for key, value in params.items()}, 'files': files} if files else {'json': params}
        if not re.fullmatch(r'[0-9]{5,20}:[A-Za-z0-9_-]+', self.token):
            raise TelegramError('not_configured')
        try:
            response = await self._http().post(f'{self.base}/bot{self.token}/{method}', timeout=timeout, **kwargs)
        except httpx.HTTPError:
            raise TelegramError('request_failed') from None
        try:
            body = response.json()
            if not response.is_success or not body.get('ok'):
                raise TelegramError('api_rejected', int(body.get('error_code') or 1), response.status_code)
            return body['result']
        except TelegramError:
            raise
        except (KeyError, TypeError, ValueError, AttributeError):
            raise TelegramError('invalid_api_response', status=response.status_code) from None

    async def send_group_msg(self, group_id: int, message: str | list[dict]) -> dict[str, Any]:
        params = {'chat_id': group_id_to_tg_chat_id(group_id)}
        topic_group, thread = _outbound_topic.get()
        if group_id == topic_group and type(thread) is int:
            params['message_thread_id'] = thread
        if outbound.is_forward_reply(message):
            message = message[0]['data']['content']
        parts = message_content.segments(message) if isinstance(message, list) or '[CQ:' in message else [_text(message)]
        text, attachments = [], []
        for part in parts:
            kind, data = part['type'], part['data']
            if kind == 'reply' and str(data.get('id')).isdecimal():
                params['reply_parameters'] = {'message_id': int(data['id']), 'allow_sending_without_reply': True}
                target = self.get_cached_message(data['id'], group_id) or {}
                if target.get('message_thread_id'):
                    params['message_thread_id'] = target['message_thread_id']
            elif kind == 'text':
                text.append(data['text'])
            elif kind == 'at':
                uid = str(data.get('qq', ''))
                username, name = self.members.get(group_id, {}).get(uid, ('', data.get('name') or uid))
                text.append('@' + (username or name))
            elif kind in {'record', 'image'}:
                attachments.append((kind, data.get('file', ''), str(data.get('sub_type')) == '1'))
        caption = ''.join(text)
        receipt = None
        try:
            for kind, file, sticker in attachments:
                if not file.startswith('base64://') or len(file) > 24 * 1024 * 1024:
                    raise TelegramError('unsupported_attachment')
                raw = base64.b64decode(file[9:], validate=True)
                if kind == 'record':
                    audio = await asyncio.to_thread(wav_to_ogg_opus, raw)
                    receipt = await self._api('sendVoice', params, {'voice': ('voice.ogg', audio, 'audio/ogg')})
                else:
                    fields = params.copy()
                    ctype = media_fetch._image_content_type(raw) or 'application/octet-stream'
                    if sticker and ctype == 'image/webp':
                        receipt = await self._api('sendSticker', fields, {'sticker': ('sticker.webp', raw, ctype)})
                        continue
                    if caption and len(caption) <= 1024:
                        fields['caption'], caption = caption, ''
                    if sticker and ctype == 'image/gif':
                        receipt = await self._api('sendAnimation', fields, {'animation': ('sticker.gif', raw, ctype)})
                    else:
                        receipt = await self._api('sendPhoto', fields, {'photo': ('photo', raw, ctype)})
            for chunk in _chunks(caption):
                receipt = await self._api('sendMessage', {**params, 'text': chunk, 'link_preview_options': {'is_disabled': True}})
            if not receipt or not receipt.get('message_id'):
                raise TelegramError('missing_receipt')
            return {'status': 'ok', 'retcode': 0, 'data': {'message_id': int(receipt['message_id'])}}
        except TelegramError as exc:
            return {'status': 'failed', 'retcode': exc.code, 'status_code': exc.status, 'error': str(exc)}
        except (ValueError, ArithmeticError, RuntimeError, wave.Error, EOFError):
            return {'status': 'failed', 'retcode': 1, 'status_code': 0, 'error': 'invalid_media'}

    async def download_tgfile(self, file_id: str, *, max_bytes: int, timeout: float) -> tuple[bytes, str]:
        file_id = file_id.removeprefix('tgfile:')
        if not re.fullmatch(r'[A-Za-z0-9_-]{4,256}', file_id):
            raise TelegramError('invalid_file_id')
        try:
            async with asyncio.timeout(timeout):
                info = await self._api('getFile', {'file_id': file_id}, timeout=timeout)
                path = info.get('file_path', '')
                if not re.fullmatch(r'[\w.-]+(?:/[\w.-]+)*', path, re.ASCII) or '..' in path:
                    raise TelegramError('invalid_file_path')
                if info.get('file_size', 0) > max_bytes:
                    raise TelegramError('file_too_large')
                async with self._http().stream('GET', f'{self.base}/file/bot{self.token}/{path}', timeout=timeout) as response:
                    response.raise_for_status()
                    raw = bytearray()
                    async for chunk in response.aiter_bytes():
                        if len(raw) + len(chunk) > max_bytes:
                            raise TelegramError('file_too_large')
                        raw.extend(chunk)
                    ctype = media_fetch._image_content_type(raw) or response.headers.get('content-type', '').partition(';')[0].lower()
                    return bytes(raw), ctype or 'application/octet-stream'
        except (httpx.HTTPError, TimeoutError):
            raise TelegramError('download_failed') from None

    async def fetch_media(self, ref: media.MediaRef, *, timeout: float, max_bytes: int,
                          allowed_content_types: set[str]) -> media_fetch.MediaFetchResult:
        try:
            raw, ctype = await self.download_tgfile(ref.file_id, max_bytes=max_bytes, timeout=timeout)
            if ctype not in allowed_content_types:
                raise TelegramError('unsupported_content_type')
            return media_fetch.MediaFetchResult(ref=ref, status='ok', content=raw, content_type=ctype,
                                               source_host='api.telegram.org', status_code=200)
        except TelegramError as exc:
            return media_fetch._failure(ref, str(exc))

    async def resolve_file_base64(self, file_id: str, *, max_bytes=2 * 1024 * 1024, timeout=5.0):
        raw, _ = await self.download_tgfile(file_id, max_bytes=max_bytes, timeout=timeout)
        return {'data': {'base64': base64.b64encode(raw).decode('ascii')}}

    async def _poll(self, on_event, on_edit):
        offset, delay, initialized = 0, 1, False
        while True:
            try:
                if not initialized:
                    user = await self._api('getMe')
                    self.bot_id, self.bot_username, self.bot_name = str(user['id']), user['username'], _name(user)
                    if (await self._api('getWebhookInfo')).get('url'):
                        await self._api('deleteWebhook', {'drop_pending_updates': False})
                    with suppress(TelegramError):
                        await self._api('setMyCommands', {'commands': [
                            {'command': command, 'description': description} for command, description in
                            [('jrrp', '今日人品'), ('stat', '运行状态'), ('draw', '绘图'),
                             ('speak', '语音回复'), ('daily', '群聊小报'), ('wordcloud', '本群词云')]]})
                    initialized = True
                self.connected = True
                updates = await self._api('getUpdates', {'offset': offset, 'timeout': 25,
                                          'allowed_updates': ['message', 'edited_message']}, timeout=35)
                for update in updates:
                    offset = update['update_id'] + 1
                    try:
                        kind, event = self.normalize_update(update)
                        if event is not None:
                            await (on_edit if kind == 'edit' else on_event)(event)
                    except Exception as item_exc:
                        logging.getLogger(__name__).warning('Telegram update skipped: %s', type(item_exc).__name__)
                delay = 1
            except Exception as exc:
                self.connected = False
                logging.getLogger(__name__).warning('Telegram polling interrupted: %s', type(exc).__name__)
                await asyncio.sleep(delay)
                delay = min(30, delay * 2)

    async def start(self, on_event, on_edit):
        if self.task is None:
            self.task = asyncio.create_task(self._poll(on_event, on_edit))

    async def close(self):
        if self.task:
            self.task.cancel()
            with suppress(asyncio.CancelledError):
                await self.task
            self.task = None
        if self.client:
            await self.client.aclose()
            self.client = None
        self.connected = False

    def status(self):
        return {'enabled': self.enabled, 'private_enabled': self.private_enabled,
                'configured': bool(self.token), 'connected': self.connected,
                'bot_id': self.bot_id, 'bot_username': self.bot_username}

"""Turn-local, group-bound file handles; no model-supplied paths or URLs."""
from __future__ import annotations

import asyncio
import base64
import json
import math
import os
import re
import socket
import time
from collections.abc import Sequence
from dataclasses import dataclass, replace
from io import BytesIO
from pathlib import PurePath

from . import message_content, onebot
from .page_fetch import _bounded_public_get
from .text_utils import collect_env_secrets, redact_secrets


MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_EXTRACTED_CHARS = 40_000
DEFAULT_LIMIT_CHARS = 3_200
MAX_DIRECTORY_FILES = 8
_EXTENSIONS = frozenset(".txt .md .markdown .py .js .ts .tsx .jsx .json .jsonl .yaml .yml .toml .ini .cfg .conf .csv .tsv .log .sh .sql .xml .html .css .c .cpp .h .hpp .rs .go .java .kt .tex .pdf".split())


def _integer(value):
    if type(value) is int or (isinstance(value, str) and value.isascii() and value.isdigit() and len(value) <= 20):
        return int(value)
    return None


def _descriptor(data):
    return dict(name=str(data.get('name') or data.get('fileName') or data.get('file') or ''),
                file_id=str(data.get('file_id') or data.get('fileId') or data.get('id') or ''),
                busid=_integer(data.get('busid')), url=str(data.get('url') or ''),
                size=_integer(data.get('size', data.get('file_size', data.get('fileSize')))))


def extract_file_descriptors(message: object) -> list[dict]:
    return [_descriptor(part['data']) for part in message_content.segments(message)
            if part.get('type') in ('file', 'onlinefile') and isinstance(part.get('data'), dict)]


@dataclass(frozen=True)
class GroupFileRecord:
    group_id: int
    message_id: str
    relation: str
    name: str
    file_id: str = ''
    busid: int | None = None
    url: str = ''
    size: int | None = None
    lazy: bool = False

    @property
    def is_supported(self):
        return PurePath(self.name).suffix.lower() in _EXTENSIONS


def _same_group(value, group_id):
    return type(group_id) is int and group_id > 0 and type(value) is int and value == group_id


def records_for_event(event: dict, context_messages: Sequence[dict], group_id: int) -> list[GroupFileRecord]:
    if not _same_group(event.get('group_id'), group_id) or event.get('message_type') == 'private':
        return []
    records, seen = [], set()

    def add(record):
        key = ('id', record.file_id) if record.file_id else ('url', record.url) if record.url else (record.message_id, record.name)
        if key not in seen and len(records) < MAX_DIRECTORY_FILES:
            seen.add(key)
            records.append(record)

    current_id = str(event.get('message_id') or '')
    for descriptor in extract_file_descriptors(event.get('message')):
        add(GroupFileRecord(group_id, current_id, 'current', **descriptor))

    quoted = {onebot.reply_segment_message_id(part['data']) for part in message_content.segments(event.get('message'))
              if part.get('type') == 'reply' and isinstance(part.get('data'), dict)} - {''}
    if event.get('_platform') == 'telegram':
        for part in onebot.reply_segments(event):
            for descriptor in extract_file_descriptors(part['data'].get('message')):
                add(GroupFileRecord(group_id, current_id, 'reply', **descriptor))
    for relation in ('reply', 'recent'):
        for item in reversed(context_messages):
            if len(records) >= MAX_DIRECTORY_FILES:
                return records
            if not isinstance(item, dict) or not _same_group(item.get('group_id', group_id), group_id) or item.get('message_type') == 'private':
                continue
            mid = str(item.get('message_id') or '')
            if (mid and mid == current_id) or (mid in quoted) != (relation == 'reply'):
                continue
            shared = item.get('shared_message') or {}
            descriptors = item.get('group_files')
            if not descriptors and isinstance(shared, dict) and _same_group(shared.get('group_id', group_id), group_id):
                descriptors = extract_file_descriptors(shared.get('message'))
            if descriptors:
                for descriptor in descriptors:
                    if isinstance(descriptor, dict):
                        add(GroupFileRecord(group_id, mid, relation, **_descriptor(descriptor)))
            elif mid and '[文件' in str(item.get('text') or ''):
                match = re.search(r'\[文件[：:]([^；;\]]+)', str(item['text']))
                add(GroupFileRecord(group_id, mid, relation, match[1] if match else '文件', lazy=True))
    return records


def _extract(name, raw):
    if PurePath(name).suffix.lower() == '.pdf':
        if not raw.startswith(b'%PDF-'):
            raise ValueError('invalid_pdf')
        from pypdf import PdfReader
        reader = PdfReader(BytesIO(raw), strict=False)
        parts = []
        remaining = MAX_EXTRACTED_CHARS
        for page in reader.pages[:30]:
            part = (page.extract_text() or '').replace('\0', '')[:remaining + 1024]
            parts.append(part)
            remaining -= len(part) + 1
            if remaining <= 0:
                break
        text = '\n'.join(parts)
        text = text.encode('utf-8', errors='replace').decode('utf-8')
    else:
        if b'\0' in raw:
            raise ValueError('binary_file')
        try:
            text = raw.decode('utf-8-sig')
        except UnicodeDecodeError:
            try:
                text = raw.decode('gb18030')
            except UnicodeDecodeError as exc:
                raise ValueError('binary_file') from exc
    return redact_secrets(text[:MAX_EXTRACTED_CHARS + 1024], extra_secrets=tuple(collect_env_secrets(os.environ)))[:MAX_EXTRACTED_CHARS]


class GroupFileReader:
    def __init__(self, records, *, group_id: int, resolve_file_url=None, fetch_message=None,
                 fetcher_transport=None, resolver=socket.getaddrinfo, available=None):
        self.records = tuple(record for record in records if isinstance(record, GroupFileRecord)
                             and _same_group(record.group_id, group_id))[:MAX_DIRECTORY_FILES]
        self.group_id = group_id
        self.resolve_file_url = resolve_file_url
        self.fetch_message = fetch_message
        self.transport = fetcher_transport
        self.resolver = resolver
        self.available = available
        self.cache = {}

    def catalog(self) -> list[dict]:
        return [dict(file=index, name=record.name, size=record.size, relation=record.relation,
                     readable=record.is_supported) for index, record in enumerate(self.records, 1)]

    def _check(self, record):
        if record.message_id and self.available and not self.available(record.message_id):
            raise ValueError('recalled')

    async def _load(self, record, deadline):
        if record.lazy:
            if not self.fetch_message:
                raise ValueError('unavailable')
            response = await self.fetch_message(record.message_id)
            data = response.get('data', response)
            if (not isinstance(data, dict) or not _same_group(data.get('group_id'), self.group_id)
                    or data.get('message_type') == 'private' or str(data.get('message_id', record.message_id)) != record.message_id):
                raise ValueError('scope_mismatch')
            files = extract_file_descriptors(data.get('message'))
            selected = next((file for file in files if file['name'] == record.name), None)
            if not selected and len(files) == 1:
                selected = files[0]
            if not selected:
                raise ValueError('unavailable')
            record = replace(record, **selected, lazy=False)
        self._check(record)
        if not record.is_supported:
            raise ValueError('unsupported_file')
        if record.size is not None and record.size > MAX_FILE_BYTES:
            raise ValueError('too_large')
        source = record.url
        if not source and record.file_id and self.resolve_file_url:
            source = await self.resolve_file_url(self.group_id, record.file_id, record.busid, deadline - time.monotonic())
        self._check(record)
        encoded = None
        if isinstance(source, dict):
            data = source.get('data', source)
            source, encoded = data.get('url'), data.get('base64')
        if isinstance(source, str) and source:
            raw = await asyncio.to_thread(_bounded_public_get, source, transport=self.transport, resolver=self.resolver,
                                          deadline=deadline, max_bytes=MAX_FILE_BYTES, accept='*/*')
        elif isinstance(encoded, str):
            if len(encoded) > 4 * ((MAX_FILE_BYTES + 2) // 3):
                raise ValueError('too_large')
            raw = base64.b64decode(encoded, validate=True)
            if len(raw) > MAX_FILE_BYTES:
                raise ValueError('too_large')
        else:
            raise ValueError('unavailable')
        return record.name, await asyncio.to_thread(_extract, record.name, raw)

    async def execute(self, args: dict, timeout: float = 10.0) -> str:
        try:
            index, offset, find = args.get('file'), args.get('offset', 0), args.get('find', '')
            if type(index) is not int or not 1 <= index <= len(self.records):
                raise ValueError('invalid_file')
            if type(offset) is not int or not 0 <= offset <= 200000 or type(find) is not str or len(find) > 200:
                raise ValueError('invalid_arguments')
            record = self.records[index - 1]
            self._check(record)
            if index not in self.cache:
                if not math.isfinite(timeout) or timeout <= 0:
                    raise TimeoutError
                loaded = await asyncio.wait_for(self._load(record, time.monotonic() + timeout), timeout)
                self._check(record)
                self.cache[index] = loaded
            name, text = self.cache[index]
            if find and (at := text.find(find, offset)) >= 0:
                offset = max(offset, at - 240)
            end = offset + DEFAULT_LIMIT_CHARS
            result = dict(status='ok', file=index, name=name, total_chars=len(text), offset=offset,
                          next_offset=end if end < len(text) else None, text=text[offset:end])
        except Exception as exc:
            safe_errors = {'invalid_file', 'invalid_arguments', 'scope_mismatch', 'unsupported_file', 'too_large',
                           'recalled', 'invalid_url', 'unsafe_address', 'invalid_pdf', 'binary_file'}
            error = str(exc) if type(exc) is ValueError and str(exc) in safe_errors else 'unavailable'
            result = dict(status='error', error=error)
        return json.dumps(result, ensure_ascii=False, separators=(',', ':'))

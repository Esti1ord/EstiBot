"""Operator-owned administrators and durable, group-local ignored senders."""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import re
import tempfile

from . import message_content


def account(value) -> int | None:
    if type(value) is int and 0 < value < 10**20:
        return value
    if isinstance(value, str) and re.fullmatch(r'[1-9][0-9]{0,19}', value):
        return int(value)
    return None


def admin_ids(raw: str) -> frozenset[int]:
    return frozenset(uid for part in raw.split(',') if (uid := account(part.strip())) is not None)


def command(event: dict) -> tuple[str, int | None] | None:
    """Only top-level commands and actual at segments; no nickname/text targets."""
    parts = message_content.segments(event.get('message'))
    text = ''.join(str((s.get('data') or {}).get('text') or '') for s in parts if s.get('type') == 'text').strip()
    match = re.match(r'^/(取消屏蔽|屏蔽)(?=\s|$)', text)
    if not match:
        return None
    action = 'unblock' if match.group(1) == '取消屏蔽' else 'block'
    targets = []
    started = False
    valid = text == match.group(0)
    for segment in parts:
        kind, data = segment.get('type'), segment.get('data') or {}
        if kind == 'reply':
            continue
        if kind == 'text':
            started = started or bool(str(data.get('text') or '').strip())
        elif kind == 'at':
            uid = account(data.get('qq'))
            if not started and uid == account(event.get('self_id')):
                continue
            targets.append(uid)
        else:
            valid = False
    return action, targets[0] if valid and len(targets) == 1 else None


class Unavailable(Exception):
    """Fixed failure; never reset a corrupt blacklist."""


class Store:
    def __init__(self, path: Path | None):
        self.path = path
        self.groups: dict[int, set[int]] = {}
        self.revisions: dict[tuple[int, int], int] = {}
        self.loaded = False
        self.failed = False
        self.lock = asyncio.Lock()

    def _load(self):
        if self.path is None:
            return {}
        if self.path.is_symlink():
            raise ValueError('invalid_file')
        if not self.path.exists():
            return {}
        if self.path.stat().st_size > 1024 * 1024:
            raise ValueError('invalid_file')
        data = json.loads(self.path.read_text())
        if type(data) is not dict or data.get('version') != 1 or type(data.get('groups')) is not dict:
            raise ValueError('invalid_shape')
        groups = {}
        for gid, users in data['groups'].items():
            if not re.fullmatch(r'[1-9][0-9]{0,31}', gid) or type(users) is not list:
                raise ValueError('invalid_group')
            if any(type(uid) is not int or account(uid) is None for uid in users):
                raise ValueError('invalid_user')
            groups[int(gid)] = set(users)
        return groups

    async def _ready(self):
        if self.failed:
            raise Unavailable()
        if not self.loaded:
            try:
                self.groups = await asyncio.to_thread(self._load)
            except (OSError, ValueError, TypeError):
                self.failed = True
                raise Unavailable() from None
            self.loaded = True

    async def ready(self):
        async with self.lock:
            await self._ready()

    def blocked(self, group_id, user_id) -> bool:
        return account(user_id) in self.groups.get(group_id, ())

    def revision(self, group_id, user_id) -> int:
        return self.revisions.get((group_id, account(user_id)), 0)

    def _save(self, groups):
        if self.path is None:
            return
        if self.path.is_symlink():
            raise OSError('invalid_file')
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix='.group-blocks-', dir=self.path.parent)
        try:
            with os.fdopen(fd, 'w') as f:
                json.dump({'version': 1, 'groups': {str(g): sorted(u) for g, u in groups.items() if u}}, f)
                f.flush()
                os.fsync(f.fileno())
            os.replace(name, self.path)
        finally:
            if os.path.exists(name):
                os.unlink(name)

    async def change(self, group_id: int, user_id: int, *, blocked: bool) -> bool:
        if type(group_id) is not int or not 0 < group_id < 10**32 or type(user_id) is not int or account(user_id) is None:
            raise ValueError('invalid_target')
        async with self.lock:
            await self._ready()
            if self.blocked(group_id, user_id) == blocked:
                return False
            groups = {gid: set(users) for gid, users in self.groups.items()}
            users = groups.setdefault(group_id, set())
            if blocked:
                users.add(user_id)
            else:
                users.discard(user_id)
            task = asyncio.create_task(asyncio.to_thread(self._save, groups))
            cancelled = False
            try:
                try:
                    await asyncio.shield(task)
                except asyncio.CancelledError:
                    cancelled = True
                    await task
            except OSError:
                raise Unavailable() from None
            self.groups = groups
            key = (group_id, user_id)
            self.revisions[key] = self.revisions.get(key, 0) + 1
            if cancelled:
                raise asyncio.CancelledError
            return True

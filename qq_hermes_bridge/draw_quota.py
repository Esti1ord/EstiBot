"""Single-process account quota: successful images, reset at 08:00 Asia/Shanghai."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from zoneinfo import ZoneInfo

LIMIT = 5
ZONE = ZoneInfo('Asia/Shanghai')
EXHAUSTED = f'今日绘图次数已用尽（{LIMIT}/{LIMIT}），北京时间每天 08:00 刷新。'


def period(now: datetime | None = None) -> str:
    return ((now or datetime.now(ZONE)).astimezone(ZONE) - timedelta(hours=8)).date().isoformat()


class Unavailable(Exception):
    """The quota ledger cannot be trusted; do not start another paid generation."""


@dataclass(eq=False, repr=False)
class Reservation:
    account: str
    day: str
    used: int = 0


class Store:
    def __init__(self, path: Path | None, *, now=None):
        self.path = path
        self.now = now or (lambda: datetime.now(ZONE))
        self.days = None
        self.pending: set[Reservation] = set()
        self.lock = asyncio.Lock()
        self.failed = False

    def _load(self):
        if self.path is None:
            return {}
        if self.path.is_symlink():
            raise ValueError('quota_file')
        if not self.path.exists():
            return {}
        if self.path.stat().st_size > 4 * 1024 * 1024:
            raise ValueError('quota_file')
        data = json.loads(self.path.read_text())
        if data.get('version') != 1 or type(data.get('days')) is not dict:
            raise ValueError('quota_shape')
        # Usage is historical fact: lowering today's limit must not invalidate
        # or clamp counts earned under a previous, higher allowance.
        for day, accounts in data['days'].items():
            if datetime.strptime(day, '%Y-%m-%d').date().isoformat() != day or type(accounts) is not dict:
                raise ValueError('quota_day')
            if any(not re.fullmatch('[0-9a-f]{64}', key) or type(count) is not int
                   or count < 0 for key, count in accounts.items()):
                raise ValueError('quota_count')
        return data['days']

    def _save(self, days):
        if self.path is None:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix='.draw-quota-', dir=self.path.parent)
        try:
            with os.fdopen(fd, 'w') as stream:
                json.dump({'version': 1, 'days': days}, stream, separators=(',', ':'))
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(name, self.path)
        finally:
            if os.path.exists(name):
                os.unlink(name)

    async def _ready(self):
        if self.failed:
            raise Unavailable()
        if self.days is None:
            try:
                self.days = await asyncio.to_thread(self._load)
            except (OSError, ValueError, TypeError, AttributeError):
                self.failed = True
                raise Unavailable() from None

    @staticmethod
    def account(user_id) -> str:
        value = str(user_id)
        if not re.fullmatch('[1-9][0-9]{0,19}', value):
            raise Unavailable()
        return hashlib.sha256(value.encode()).hexdigest()

    async def reserve(self, user_id) -> Reservation | None:
        account, day = self.account(user_id), period(self.now())
        async with self.lock:
            await self._ready()
            used = self.days.get(day, {}).get(account, 0)
            reserved = sum(r.account == account and r.day == day for r in self.pending)
            if used + reserved >= LIMIT:
                return None
            reservation = Reservation(account, day)
            self.pending.add(reservation)
            return reservation

    def release(self, reservation: Reservation) -> None:
        self.pending.discard(reservation)

    async def complete(self, reservation: Reservation) -> int:
        async with self.lock:
            if reservation.used:
                return reservation.used
            if reservation not in self.pending:
                raise Unavailable()
            # Keep in-memory charging even if disk fails; further admission then
            # fails closed, while the successfully generated image may be sent.
            accounts = self.days.setdefault(reservation.day, {})
            accounts[reservation.account] = accounts.get(reservation.account, 0) + 1
            reservation.used = accounts[reservation.account]
            self.release(reservation)
            oldest = (self.now().astimezone(ZONE) - timedelta(days=2, hours=8)).date().isoformat()
            keep = {r.day for r in self.pending} | {reservation.day}
            self.days = {day: counts for day, counts in self.days.items() if day >= oldest or day in keep}
            task = asyncio.create_task(asyncio.to_thread(self._save, self.days))
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError:
                # Never release the serialization lock while its writer is live.
                try:
                    await task
                except OSError:
                    self.failed = True
                raise
            except OSError:
                self.failed = True
                raise Unavailable() from None
            return reservation.used

    async def used(self, user_id) -> int:
        async with self.lock:
            await self._ready()
            return self.days.get(period(self.now()), {}).get(self.account(user_id), 0)

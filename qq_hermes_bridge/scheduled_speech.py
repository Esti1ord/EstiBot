"""Operator-configured daily speech; persistent at-most-once dispatch per slot."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3
from typing import Awaitable, Callable
from zoneinfo import ZoneInfo

from . import generation_service, persona_prompt
from .prompt_envelope import PromptMessage


@dataclass(frozen=True)
class Job:
    id: str
    group_id: int
    times: tuple[str, ...]
    instruction: str
    timezone: str = "Asia/Shanghai"

    def due(self, now: datetime) -> datetime | None:
        local = now.astimezone(ZoneInfo(self.timezone))
        if local.strftime('%H:%M') in self.times:
            return local.replace(second=0, microsecond=0)
        return None


def load_jobs(path: Path) -> tuple[Job, ...]:
    if not path.exists():
        return ()
    raw = json.loads(path.read_text(encoding='utf-8'))
    if type(raw) is not dict or type(raw.get('jobs')) is not list:
        raise ValueError('invalid_schedule')
    jobs, ids = [], set()
    for value in raw['jobs']:
        if type(value) is not dict:
            raise ValueError('invalid_schedule')
        if type(value.get('enabled', True)) is not bool:
            raise ValueError('invalid_schedule')
        if value.get('enabled', True) is False:
            continue
        identity, group, times = value.get('id'), value.get('group_id'), value.get('times')
        instruction, zone = value.get('instruction'), value.get('timezone', 'Asia/Shanghai')
        if (type(identity) is not str or not re.fullmatch(r'[a-zA-Z0-9_-]{1,80}', identity)
                or identity in ids or type(group) is not int or not 0 < group < 10**32
                or type(times) is not list or not times
                or any(type(t) is not str or not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', t) for t in times)
                or type(instruction) is not str or not instruction.strip()
                or type(zone) is not str):
            raise ValueError('invalid_schedule')
        ZoneInfo(zone)
        ids.add(identity)
        jobs.append(Job(identity, group, tuple(sorted(set(times))), instruction.strip(), zone))
    return tuple(jobs)


def prompt(job: Job, slot: datetime, persona: str) -> generation_service.StructuredPromptText:
    policy = (persona + '\n\n' + persona_prompt.MERGE_POLICY
              + '\n【定时发言】\n这是操作员预设的群提醒，请按当前人设自主组织一条自然的提醒正文。'
                '保留提醒事项，不写执行说明或工具调用，不声称群友已经完成。')
    task = f'本次计划时间：{slot.isoformat()}（{job.timezone}）\n提醒事项：{job.instruction}'
    return generation_service.StructuredPromptText(policy + '\n\n' + task,
        (PromptMessage('system', policy), PromptMessage('user', task)))


class Ledger:
    def __init__(self, path: Path):
        self.path = path

    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        db = sqlite3.connect(self.path, timeout=5)
        db.execute('CREATE TABLE IF NOT EXISTS occurrences ('
                   'job TEXT, slot TEXT, status TEXT, PRIMARY KEY(job, slot))')
        return db

    def claim(self, job: Job, slot: datetime) -> bool:
        db = self.connect()
        try:
            with db:
                result = db.execute('INSERT OR IGNORE INTO occurrences VALUES (?, ?, ?)',
                                    (job.id, slot.isoformat(), 'claimed'))
            return result.rowcount == 1
        finally:
            db.close()

    def finish(self, job: Job, slot: datetime, status: str) -> None:
        db = self.connect()
        try:
            with db:
                db.execute('UPDATE occurrences SET status=? WHERE job=? AND slot=?',
                           (status, job.id, slot.isoformat()))
        finally:
            db.close()


class Scheduler:
    def __init__(self, config: Path, state: Path, *,
                 dispatch: Callable[[Job, datetime, Callable[[], bool]], Awaitable[str]],
                 record: Callable[[dict], None], now: Callable[[], datetime] | None = None):
        self.config, self.ledger = config, Ledger(state)
        self.dispatch, self.record = dispatch, record
        self.now = now or (lambda: datetime.now(timezone.utc))
        self.task: asyncio.Task | None = None
        self.inflight = 0

    def valid(self, job: Job, slot: datetime) -> bool:
        try:
            return (0 <= (self.now() - slot).total_seconds() < 300
                    and job in load_jobs(self.config))
        except (OSError, ValueError, KeyError, TypeError):
            return False

    async def tick(self) -> None:
        jobs = await asyncio.to_thread(load_jobs, self.config)
        due_at = self.now()
        for job in jobs:
            slot = job.due(due_at)
            if slot is None or not await asyncio.to_thread(self.ledger.claim, job, slot):
                continue
            status = 'failed'
            self.inflight += 1
            try:
                async with asyncio.timeout(120):
                    status = await self.dispatch(job, slot, lambda: self.valid(job, slot))
                if status not in {'sent', 'skipped', 'failed'}:
                    status = 'failed'
            except asyncio.CancelledError:
                # The durable claim intentionally survives interruption: no blind resend.
                raise
            except Exception:
                status = 'failed'
            finally:
                self.inflight -= 1
            await asyncio.to_thread(self.ledger.finish, job, slot, status)
            self.record({'type': 'scheduled_speech', 'job': job.id,
                         'slot': slot.isoformat(), 'status': status})

    async def run(self) -> None:
        while True:
            try:
                await self.tick()
            except Exception:
                self.record({'type': 'scheduled_speech', 'status': 'scheduler_error'})
            await asyncio.sleep(10)

    def start(self) -> None:
        self.task = asyncio.create_task(self.run())

    async def close(self) -> None:
        if self.task is not None:
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
            self.task = None

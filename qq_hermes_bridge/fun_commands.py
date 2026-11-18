"""Explicit, group-scoped report/sticker commands and bounded background ownership."""
from __future__ import annotations

import asyncio
from collections import OrderedDict
from dataclasses import dataclass, field
import re
import time

from . import blocking_work, message_content

class InputError(ValueError):
    """Fixed local validation notice safe to show in chat."""


ALIASES = {'日报': 'daily', 'daily': 'daily', '贴纸': 'sticker'}


def parse_text(text):
    match = re.fullmatch(r'/(日报|daily|贴纸)(?:\s+(.*))?', str(text or '').strip(), re.I | re.S)
    return (ALIASES[match[1].lower()], (match[2] or '').strip()) if match else None


def parse_event(event):
    # Only outer text is executable. Images, mentions and quotes are operands.
    parts = []
    for segment in message_content.segments(event.get('message')):
        if segment.get('type') == 'text':
            parts.append(str((segment.get('data') or {}).get('text') or ''))
        elif segment.get('type') not in {'at', 'reply', 'image'}:
            return None
    return parse_text(''.join(parts))


def groups(value):
    return frozenset(int(v) for v in re.split(r'[,\s]+', str(value)) if v.isdigit() and int(v) > 0)


@dataclass(repr=False)
class Job:
    event: dict
    kind: str
    content: str
    epoch: int
    cancelled: bool = False
    send_started: bool = False
    guards: list = field(default_factory=list)

    @property
    def group_id(self):
        return self.event['group_id']

    def sources_available(self):
        return not self.cancelled and all(check() for check in self.guards)


class Jobs:
    """One active job per group/feature; no waiting queue, bounded real threads."""
    def __init__(self, *, clock=time.monotonic):
        self.clock = clock
        self.active = {}
        self.seen = OrderedDict()
        self.last = {}
        self.closed = False
        self.work = blocking_work.BoundedWork(capacity=2)

    def submit(self, event, kind, content, epoch, run, failed):
        if self.closed or kind not in {'daily', 'sticker', 'wordcloud'}:
            return 'unavailable'
        key = (event['group_id'], kind)
        identity = (event['group_id'], str(event.get('message_id') or ''))
        now = self.clock()
        while self.seen and (now - next(iter(self.seen.values())) > 600 or len(self.seen) >= 1024):
            self.seen.popitem(last=False)
        if identity[1] and identity in self.seen:
            return 'duplicate'
        if identity[1]:
            self.seen[identity] = now
        if key in self.active or len(self.active) >= 2:
            return 'busy'
        self.last = {k: t for k, t in self.last.items() if now - t < 120}
        cooldown_key = key if kind == 'daily' else (*key, str(event.get('user_id') or ''))
        if now - self.last.get(cooldown_key, -1e9) < {'daily': 120, 'sticker': 5, 'wordcloud': 0}[kind]:
            return 'cooldown'
        job = Job(dict(event), kind, content, epoch)
        if len(self.last) >= 1024:
            self.last.pop(next(iter(self.last)))
        self.last[cooldown_key] = now
        task = asyncio.create_task(self._run(job, run, failed))
        self.active[key] = (job, task)
        task.add_done_callback(lambda done: self.active.pop(key, None))
        return 'accepted'

    async def _run(self, job, run, failed):
        try:
            async with asyncio.timeout(120):
                if not job.cancelled:
                    await run(job)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            if not job.cancelled and not job.send_started:
                try:
                    await asyncio.wait_for(failed(job, 'timeout' if isinstance(error, TimeoutError) else 'failed'), 8)
                except Exception:
                    pass

    def invalidate(self, group):
        for (gid, _), (job, task) in self.active.items():
            if gid == group:
                job.cancelled = True
                task.cancel()

    async def close(self):
        self.closed = True
        tasks = []
        for job, task in list(self.active.values()):
            job.cancelled = True
            task.cancel()
            tasks.append(task)
        await asyncio.gather(*tasks, return_exceptions=True)
        self.active.clear()

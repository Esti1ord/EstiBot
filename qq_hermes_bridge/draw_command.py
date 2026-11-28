"""Image requests: independent group owners with bounded FIFO waiting."""
from __future__ import annotations

import asyncio
from collections import deque
from contextvars import ContextVar
from dataclasses import dataclass
import re
import time

from . import blocking_work, message_content, onebot, draw_quota


def command_content(text: str) -> str | None:
    match = re.fullmatch(r"/draw(?:\s+(.*))?", str(text or "").strip(), re.I | re.S)
    return (match.group(1) or "").strip() if match else None


def is_draw_command(text: str) -> bool:
    return command_content(text) is not None


def event_content(event: dict) -> str | None:
    """Ignore quote headers and leading mentions, never nested forwarded commands."""
    parts = []
    started = False
    for segment in message_content.segments(event.get("message")):
        if segment.get("type") == "reply":
            continue
        if not started:
            if segment.get("type") == "at":
                continue
            if segment.get("type") == "text" and not str((segment.get("data") or {}).get("text") or "").strip():
                continue
        started = True
        parts.append(segment)
    return command_content(onebot.message_to_text(parts, include_rich=False))


@dataclass(repr=False)
class Request:
    event: dict
    group_id: int
    epoch: int
    cancelled: bool = False
    send_started: bool = False
    image_prompt: str = ""
    description: str | None = None
    resend: bool = False
    quota: draw_quota.Reservation | None = None
    quota_used: int = 0
    quota_day: str = ""
    reference_refs: tuple = ()


# Task-local metadata for the confirmed outbound image, never sent as QQ text.
ARCHIVE_REQUEST: ContextVar[Request | None] = ContextVar("draw_archive_request", default=None)


class SingleFlight:
    def __init__(self, *, timeout: float | None = None, retention_seconds: float = 600, max_waiting: int = 0):
        self.max_waiting = max_waiting
        self.waiting = deque()
        self.timeout = timeout
        self.retention_seconds = retention_seconds
        self.active = None
        self.task = None
        self.closed = False
        self.retained = None
        self.expiry = None
        self.seen = {}
        self.context_work = blocking_work.BoundedWork(capacity=1)

    def submit(self, event: dict, epoch: int, run, failed, *, description: str | None = None, resend: bool = False, reference_refs: tuple = ()) -> str:
        if self.closed:
            return "unavailable"
        now = time.monotonic()
        self.seen = {key: ts for key, ts in self.seen.items() if now - ts < 600}
        key = (event["group_id"], str(event.get("message_id") or ""))
        if key[1] and key in self.seen:
            return "duplicate"
        is_resend = resend or (description is None and event_content(event) == "重发")
        if is_resend and self.active is None and self.retained_image(Request(event, event["group_id"], epoch)) is None:
            # No submission happened. A requested redraw may still use this event.
            return "no_image"
        if key[1]:
            if len(self.seen) >= 1024:
                self.seen.pop(next(iter(self.seen)))
            self.seen[key] = now
        job = Request(dict(event), event["group_id"], epoch, description=description, resend=is_resend, reference_refs=tuple(reference_refs))
        if self.active is not None:
            if not is_resend and len(self.waiting) < self.max_waiting:
                self.waiting.append((job, run, failed))
                return "queued"
            return "busy"
        # Reserve synchronously, before even the first task starts running.
        self.active = job
        self.task = asyncio.create_task(self._work(job, run, failed))
        return "accepted"

    async def _work(self, job, run, failed):
        try:
            while not self.closed:
                if not job.cancelled:
                    self.active = job
                    await self._run_one(job, run, failed)
                if not self.waiting:
                    break
                job, run, failed = self.waiting.popleft()
        finally:
            self.active = None
            self.task = None

    async def _run_one(self, job, run, failed):
        try:
            if not job.cancelled:
                # Preparation/send have their own bounds; generation may take
                # longer while its connection is still receiving data.
                await asyncio.wait_for(run(job), self.timeout)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            if not job.cancelled and not job.send_started:
                try:
                    await asyncio.wait_for(failed(job, "timeout" if isinstance(error, TimeoutError) else "failed"), 10)
                except Exception:
                    pass

    def retain(self, job: Request, png: bytes) -> None:
        self.clear_retained()
        self.retained = (job, png)
        self.expiry = asyncio.get_running_loop().call_later(self.retention_seconds, self.clear_retained)

    def clear_retained(self) -> None:
        self.retained = None
        if self.expiry:
            self.expiry.cancel()
            self.expiry = None

    def retained_image(self, job: Request) -> bytes | None:
        if self.retained:
            source, png = self.retained
            if (not source.cancelled and source.group_id == job.group_id and source.epoch == job.epoch
                    and str(source.event.get("user_id")) == str(job.event.get("user_id"))):
                job.image_prompt = source.image_prompt
                job.quota_used = source.quota_used
                job.quota_day = source.quota_day
                return png
        return None

    def invalidate(self, group_id: int) -> None:
        for entry in list(self.waiting):
            if entry[0].group_id == group_id:
                entry[0].cancelled = True
                self.waiting.remove(entry)
        if self.active and self.active.group_id == group_id:
            self.active.cancelled = True
        if self.retained and self.retained[0].group_id == group_id:
            self.clear_retained()

    async def close(self) -> None:
        self.closed = True
        for job, _, _ in self.waiting:
            job.cancelled = True
        self.waiting.clear()
        self.clear_retained()
        if self.active:
            self.active.cancelled = True
        if self.task:
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
        # A task cancelled before its first step never enters _work's finally.
        self.active = None
        self.task = None


class GroupFlights:
    """Keep pixels, dedup and bounded preparation work within their group."""

    def __init__(self, *, max_waiting: int = 2):
        self.max_waiting = max_waiting
        self.groups: dict[int, SingleFlight] = {}
        self.closed = False

    def for_group(self, group_id: int) -> SingleFlight:
        now = time.monotonic()
        for gid, owner in list(self.groups.items()):
            if (gid != group_id and owner.active is None and not owner.waiting and owner.retained is None
                    and owner.context_work.oldest_active_age() == 0
                    and all(now - ts >= 600 for ts in owner.seen.values())):
                del self.groups[gid]
        if group_id not in self.groups:
            owner = SingleFlight(max_waiting=self.max_waiting)
            owner.closed = self.closed
            self.groups[group_id] = owner
        return self.groups[group_id]

    def submit(self, event: dict, epoch: int, run, failed, *, description: str | None = None, resend: bool = False, reference_refs: tuple = ()) -> str:
        if self.closed:
            return "unavailable"
        return self.for_group(event["group_id"]).submit(event, epoch, run, failed, description=description, resend=resend, reference_refs=reference_refs)

    def invalidate(self, group_id: int) -> None:
        if group_id in self.groups:
            self.groups[group_id].invalidate(group_id)

    def in_progress(self, group_id: int, user_id, epoch: int) -> bool:
        owner = self.groups.get(group_id)
        return bool(owner and any(job and not job.cancelled and job.epoch == epoch
                    and str(job.event.get("user_id")) == str(user_id)
                    for job in (owner.active, *(entry[0] for entry in owner.waiting))))

    def status(self) -> dict:
        active = sum(owner.active is not None for owner in self.groups.values())
        retained = sum(owner.retained is not None for owner in self.groups.values())
        return {"busy": bool(active), "waiting": sum(len(owner.waiting) for owner in self.groups.values()), "retained_result": bool(retained),
                "active_groups": active, "retained_groups": retained}

    async def close(self) -> None:
        self.closed = True
        await asyncio.gather(*(owner.close() for owner in self.groups.values()))
        self.groups.clear()

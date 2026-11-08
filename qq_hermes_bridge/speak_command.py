"""Group-scoped speech jobs sharing the local GPU synthesis service."""
from __future__ import annotations

import asyncio
from collections import deque
from dataclasses import dataclass
import re
import time

from . import voice_output


POLICY = (
    "本轮用户调用了 /speak，这是明确的语音请求，必须回应，不需要再次判断是否被邀请。"
    "命令后有内容时，将其作为当前明确向你提出的话，优先针对它回应，近期聊天只作背景；没有附加内容时，结合本群角色设定、当前引用、近期对话和请求者，自主决定此刻适合说什么；"
    "不要解释命令，也不要要求用户另外提供台词。没有明确话题时可以自然打招呼或接话。"
    "/speak只是文字命令，不代表收到音频；没有对应证据时不要声称听见对方声音或看到了图片。"
    "用 choose_delivery 设置 output_mode=voice，单独编写 voice_script，未指定语言默认中文zh，当前请求明确指定日文时用ja。"
    "口播必须独立完整；日文填写voice_translation并在语音后发送中文译文，中文无需译文。不发送普通文字草稿。"
    "通常是一小段自然对话，表达符合情境的观点或反应，不把近期聊天逐条翻译或总结。"
    "不固定套用安慰、说教、害羞或魔法比喻；不编造事实、共同经历或关系承诺。"
    "保持当前请求者为交流对象，不设置reply_to或mentions；平台负责绑定命令消息。"
    "可按需使用现有工具核实内容，但不为没有事实问题的问候强行搜索。"
)


def command_content(text: str) -> str | None:
    """Match the command boundary while preserving the supplied message."""
    match = re.fullmatch(r"/speak(?:\s+(.*))?", str(text or "").strip(), re.IGNORECASE | re.DOTALL)
    return (match.group(1) or "").strip() if match else None


def is_speak_command(text: str) -> bool:
    return command_content(text) is not None


@dataclass(repr=False)
class Request:
    event: dict
    group_id: int
    epoch: int
    queued_at: float
    cancelled: bool = False
    send_started: bool = False
    script: voice_output.Script | None = None
    translation: str = ""


class Queue:
    def __init__(self, *, timeout: float = 120, max_wait: float = 150, capacity: int = 1):
        self.capacity = capacity
        self.timeout = timeout
        self.max_wait = max_wait
        self.waiting = deque()
        self.active = None
        self.task = None
        self.closed = False
        self.seen = {}

    def submit(self, event: dict, epoch: int, run, failed, *,
               script: voice_output.Script | None = None, translation: str = "") -> str:
        if self.closed:
            return "unavailable"
        key = (event["group_id"], str(event.get("message_id") or ""))
        jobs = list(self.waiting) + ([self.active] if self.active else [])
        if any((job.group_id, str(job.event.get("message_id") or "")) == key for job in jobs):
            return "duplicate"
        now = time.monotonic()
        self.seen = {k: ts for k, ts in self.seen.items() if now - ts < 600}
        if key[1] and key in self.seen:
            return "duplicate"
        if key[1]:
            if len(self.seen) >= 1024:
                self.seen.pop(next(iter(self.seen)))
            self.seen[key] = now
        if len(jobs) >= self.capacity:
            return "busy"
        self.waiting.append(Request(dict(event), event["group_id"], epoch, now,
                                    script=script, translation=translation))
        if self.task is None or self.task.done():
            self.task = asyncio.create_task(self._work(run, failed))
        return "queued"

    async def _work(self, run, failed):
        try:
            while self.waiting:
                job = self.waiting.popleft()
                self.active = job
                try:
                    if job.cancelled:
                        continue
                    if time.monotonic() - job.queued_at > self.max_wait:
                        await failed(job, "expired")
                        continue
                    await asyncio.wait_for(run(job), self.timeout)
                except asyncio.CancelledError:
                    raise
                except Exception as error:
                    # A cancelled/uncertain dispatch must not produce a second send.
                    if not job.cancelled and not job.send_started:
                        try:
                            await asyncio.wait_for(failed(job, "timeout" if isinstance(error, TimeoutError) else "failed"), 10)
                        except Exception:
                            pass
                finally:
                    self.active = None
        finally:
            self.task = None

    def invalidate(self, group_id: int) -> None:
        if self.active and self.active.group_id == group_id:
            self.active.cancelled = True
        self.waiting = deque(job for job in self.waiting if job.group_id != group_id)

    async def close(self):
        self.closed = True
        self.waiting.clear()
        if self.active:
            self.active.cancelled = True
        task = self.task
        if task:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


class GroupQueues:
    """One admitted job per group, no same-group waiting slot."""

    def __init__(self):
        self.groups: dict[int, Queue] = {}
        self.closed = False

    def for_group(self, group_id: int) -> Queue:
        now = time.monotonic()
        for gid, owner in list(self.groups.items()):
            if (gid != group_id and owner.task is None and not owner.waiting
                    and all(now - ts >= 600 for ts in owner.seen.values())):
                del self.groups[gid]
        if group_id not in self.groups:
            self.groups[group_id] = Queue()
        return self.groups[group_id]

    def submit(self, event: dict, epoch: int, run, failed, **kwargs) -> str:
        if self.closed:
            return "unavailable"
        return self.for_group(event["group_id"]).submit(event, epoch, run, failed, **kwargs)

    def invalidate(self, group_id: int) -> None:
        if group_id in self.groups:
            self.groups[group_id].invalidate(group_id)

    def status(self) -> dict:
        active = sum(bool(owner.active or owner.waiting) for owner in self.groups.values())
        return {"busy": bool(active), "active_groups": active, "waiting": 0}

    async def close(self) -> None:
        self.closed = True
        await asyncio.gather(*(owner.close() for owner in self.groups.values()))
        self.groups.clear()

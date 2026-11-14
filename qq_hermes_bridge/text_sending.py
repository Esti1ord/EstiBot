"""Request-local receipts for model-owned text delivery; no transport or model I/O."""
from __future__ import annotations

import asyncio
from contextvars import ContextVar
from dataclasses import dataclass, field
import re
from typing import Awaitable, Callable


POLICY = """【文字发送】
通常直接输出一条最终正文即可。需要先回应再处理、分别回应或自然补充时，单独调用 send_text 实际发出一条文字；不能同时输出另一段正文或调用其他工具。
已发送内容不能撤作草稿；后续结合已说内容和新增群聊决定是否继续，短接梗也可以，不必每条都有新事实。不要重复已发文字或绘图、语音的接单提示，不为旁人的新问题另开任务。
end_turn=true 表示发完结束；已成功发言或本轮媒体任务已实际发送提示后也可单独 finish_reply 结束而不补总结。需要对方回答的问题问完就结束，不等待或自问自答。每轮最多两条模型文字，最终正文也计入，共享本轮时间和调用预算。"""

ARCHIVE_AVAILABLE: ContextVar[Callable[[], bool] | None] = ContextVar("text_archive_available", default=None)


NAMES = frozenset({'send_text', 'finish_reply'})


def schemas() -> list[dict]:
    return [
        {'type': 'function', 'function': {'name': 'send_text',
         'description': '立即发送本轮已确定的一条文字；可在同轮剩余预算内继续处理。须先完成参与/计划；单独调用。',
         'parameters': {'type': 'object', 'additionalProperties': False,
          'properties': {'text': {'type': 'string', 'minLength': 1, 'maxLength': 10000},
           'addressee': {'type': 'string', 'description': '本轮 people 目录的对象；省略沿用当前计划。'},
           'reply_to': {'type': 'string', 'description': '本轮 messages 目录的引用；空字符串不引用。'},
           'mentions': {'type': 'array', 'items': {'type': 'string'}, 'uniqueItems': True,
                        'description': '本轮 people 目录中的提醒对象；省略不新增艾特。'},
           'end_turn': {'type': 'boolean', 'default': False}}, 'required': ['text']}}},
        {'type': 'function', 'function': {'name': 'finish_reply',
         'description': '本轮已成功发出文字或媒体任务已实际发送消息后结束，不再补正文；接单计划不算已发消息。',
         'parameters': {'type': 'object', 'additionalProperties': False, 'properties': {}, 'required': []}}},
    ]


@dataclass(repr=False)
class ExternalReceipt:
    """Small shared marker for a job's actual visible output, never a model plan."""
    message_id: str = ""
    text: str = ""


@dataclass(repr=False)
class TextTurn:
    """One owner handles tools and ordinary final prose under the same allowance."""
    deliver: Callable[[dict, dict], Awaitable[dict]]
    available: Callable[[], bool]
    limit: int = 2
    receipts: list[dict] = field(default_factory=list)
    last_result: dict = field(default_factory=dict)
    uncertain: bool = False
    dispatching: bool = False
    busy: bool = False
    closed: bool = False
    external: list[ExternalReceipt] = field(default_factory=list)
    deadline: float | None = None

    @property
    def has_output(self) -> bool:
        return bool(self.receipts) or any(r.message_id for r in self.external)

    @property
    def sent_count(self) -> int:
        return len(self.receipts)

    def duplicate(self, text: str) -> bool:
        key = re.sub(r'\s+', '', text)
        return any(re.sub(r'\s+', '', r['text']) == key for r in self.receipts)

    def receipt(self, status: str, **fields) -> dict:
        return {'status': status, 'sent_count': self.sent_count,
                'remaining_messages': max(0, self.limit - self.sent_count), **fields}

    async def send(self, generated: dict, research: dict, timeout: float | None = None) -> dict:
        if self.closed or self.uncertain or self.busy or not self.available():
            return self.receipt('not_sent', reason='unavailable')
        if self.sent_count >= self.limit:
            self.closed = True
            return self.receipt('not_sent', reason='message_limit')
        self.busy = True
        self.dispatching = False
        archive_token = ARCHIVE_AVAILABLE.set(self.available)
        try:
            async with asyncio.timeout(timeout):
                result = await self.deliver(generated, research)
            self.last_result = result
            sent = result.get('_text_receipt')
            if result.get('replied') and type(sent) is dict:
                self.receipts.append(sent)
                return self.receipt('sent', **sent)
            if result.get('_delivery_unknown'):
                self.uncertain = self.closed = True
                return self.receipt('delivery_unknown')
            return self.receipt('not_sent', reason=result.get('ignored') or result.get('error') or 'not_delivered')
        except asyncio.CancelledError:
            self.uncertain = self.closed = self.dispatching
            raise
        except Exception:
            if self.dispatching:
                self.uncertain = self.closed = True
                return self.receipt('delivery_unknown')
            return self.receipt('not_sent', reason='validation_unavailable')
        finally:
            ARCHIVE_AVAILABLE.reset(archive_token)
            self.busy = False

    def outcome(self, trigger: str, remaining: int) -> dict:
        return {'ok': self.has_output and not self.uncertain,
                'replied': self.has_output, 'trigger': trigger, 'queue_remaining': remaining,
                'text_messages_sent': self.sent_count,
                **({'delivery_unknown': True} if self.uncertain else {})}

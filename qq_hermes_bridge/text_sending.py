"""Request-local receipts for model-owned text delivery; no transport or model I/O."""
from __future__ import annotations

import asyncio
from contextvars import ContextVar
from dataclasses import dataclass, field
import re
from typing import Awaitable, Callable

from .conversation_controller import parse_arguments


POLICY = """【文字发送】
通常直接输出一条最终正文即可。需要先回应再处理、分别回应或自然补充时，单独调用 send_text 实际发出一条文字；send_text 附言不会发送，不混入其他工具调用。
已发送内容不能撤作草稿；后续结合已说内容和新增群聊决定是否继续，短接梗也可以，不必每条都有新事实。不要重复已发文字或绘图、语音的接单提示，不为旁人的新问题另开任务。
end_turn=true 表示发完结束；已成功发言或本轮媒体任务已实际发送提示后也可单独 finish_reply 结束而不补总结。需要对方回答的问题问完就结束，不等待或自问自答。每轮最多两条模型文字，最终正文也计入，共享本轮时间和调用预算。"""

DIRECT_POLICY = """【文字发送与分条】
默认一条自然正文说完即可。单次触发最多可发 3 条文字气泡（表情包 send_meme 另计最多 1 张），无需申请额外次数。
仅在以下场景按需分多条发送，普通同一对象的问答或闲聊不拆碎刷屏：
1. 多对象或多件事分别回应：用 send_text 的 messages 数组一次提交 2～3 条气泡，分别为每条指定各自的 reply_to 引用或 mentions；
2. 明显转折或简短补刀：先给干脆结论、再追一句独立吐槽或补充时，可用 messages 分 2 条发出；
3. 耗时查询先接话：需要联网深搜、读长文/群文件或深度看图时，可在调用查询工具的同一轮并列调用一次 send_text 先发一句简短自然的接话，查完后再根据结果发正式结论（若无需再补则调用 finish_reply）。
单独调用 send_text 时 end_turn 默认 true（发完即结束本轮）；若发完后还需继续下一步操作，显式设 end_turn=false。已发内容不能撤回，后续不重复已发意思，也不代答处理期间旁人新开的独立问题。"""

ARCHIVE_AVAILABLE: ContextVar[Callable[[], bool] | None] = ContextVar("text_archive_available", default=None)


NAMES = frozenset({'send_text', 'finish_reply'})
MAX_ARGUMENT_CHARS = 70000
MAX_BATCH_ARGUMENT_CHARS = 380000


def normalize_arguments(args: dict) -> dict:
    """Accept unambiguous boolean spellings for the optional completion flag."""
    value = args.get('end_turn')
    if type(value) is str and value.strip().lower() in {'true', 'false'}:
        return {**args, 'end_turn': value.strip().lower() == 'true'}
    return args


def delivery_fields(args: dict) -> dict:
    """Resolve the plan's typed recipient spelling before directory validation."""
    fields = {k: v for k, v in args.items() if k in {'addressee', 'reply_to', 'mentions'}}
    recipient = fields.get('addressee')
    if type(recipient) is str and recipient.lstrip().startswith('{'):
        try:
            value = parse_arguments(recipient)
        except ValueError:
            raise ValueError('text_invalid_target') from None
        kind, ref = value.get('kind'), value.get('ref')
        if (set(value) != {'kind', 'ref'} or type(kind) is not str
                or kind not in ('person', 'group') or type(ref) is not str
                or (kind == 'group') != (ref == '')):
            raise ValueError('text_invalid_target')
        fields['addressee'] = ref
    return fields


_REPAIR_NOTES = {
    'text_protocol': '只调用一个当前开放的工具，按其参数格式填写。',
    'text_plan_required': '先调用 choose_delivery 确认本轮参与，再输出正文或调用 send_text。',
    'text_finish_before_send': '尚未确认任何消息发送成功，不能 finish_reply；请先完成实际回复。',
    'text_invalid_target': 'addressee 通常省略沿用计划；改对象时填本轮人物键。reply_to 填消息键字符串，mentions 填人物键列表。',
    'text_invalid_body': 'text 填可发送的非空正文，不夹带内部标签或发送控制代码。',
    'text_context_budget': '本轮上下文空间不足以执行 send_text，直接输出最终正文。',
    'text_arrivals_unavailable': '新增消息暂不可读，可以依据已接受的计划直接输出最终正文。',
}


def rejected_send(error: Exception, *, planned: bool, plan_optional: bool = False) -> dict:
    """Fixed error feedback must not invalidate an already accepted plan."""
    code = error.args[0] if type(error) is ValueError and len(error.args) == 1 else None
    code = code if type(code) is str and code in _REPAIR_NOTES else 'text_protocol'
    stage = ('计划已经接受且仍有效，不要重新提交 choose_delivery。修正发送参数后重试，或直接输出最终正文。'
             if planned else '尚无已接受的计划，先按当前阶段完成计划。')
    if plan_optional:
        stage = '沿用当前发送对象，修正发送参数后重试；已确认参与时也可直接输出正文。'
    return {'status': 'not_sent', 'reason': code, 'instruction': stage + _REPAIR_NOTES[code]}


def extract_bubbles(args: dict, *, plan_optional: bool) -> list[dict]:
    if type(args) is not dict or ('text' in args) == ('messages' in args) or ('messages' in args and not plan_optional):
        raise ValueError('text_protocol')
    bubbles = args.get('messages', [args])
    if type(bubbles) is not list or not 1 <= len(bubbles) <= 3:
        raise ValueError('text_protocol')
    defaults = delivery_fields(args)
    result = []
    for bubble in bubbles:
        if type(bubble) is not dict or type(bubble.get('text')) is not str or not 1 <= len(bubble['text']) <= 10000:
            raise ValueError('text_invalid_body')
        result.append({'text': bubble['text'], **defaults, **delivery_fields(bubble)})
    return result


def schemas(*, plan_optional: bool = False) -> list[dict]:
    tools = [
        {'type': 'function', 'function': {'name': 'send_text',
         'description': '立即发送本轮已确定的一条文字；确认参与后可调用，并在同轮剩余预算内继续处理。单独调用。',
         'parameters': {'type': 'object', 'additionalProperties': False,
          'properties': {'text': {'type': 'string', 'minLength': 1, 'maxLength': 10000},
           'addressee': {'type': 'string', 'description': '通常省略，沿用当前发送对象。改对象时填本轮 people 人物键字符串。'},
           'reply_to': {'type': 'string', 'description': '本轮 messages 目录的引用；空字符串不引用。'},
           'mentions': {'type': 'array', 'items': {'type': 'string'}, 'uniqueItems': True,
                        'description': '本轮 people 目录中的提醒对象；省略不新增艾特。'},
           'end_turn': {'type': 'boolean', 'default': False}}, 'required': ['text']}}},
        {'type': 'function', 'function': {'name': 'finish_reply',
         'description': '本轮已成功发出文字或媒体任务已实际发送消息后结束，不再补正文；接单计划不算已发消息。',
         'parameters': {'type': 'object', 'additionalProperties': False, 'properties': {}, 'required': []}}},
    ]
    if plan_optional:
        function = tools[0]['function']
        function['description'] = '立即发送 text 或 messages（二选一），可与查询工具同轮调用。'
        params = function['parameters']
        fields = params['properties']
        fields['messages'] = {'type': 'array', 'minItems': 1, 'maxItems': 3, 'items': {
            'type': 'object', 'additionalProperties': False, 'required': ['text'],
            'properties': {key: value for key, value in fields.items() if key != 'end_turn'}}}
        fields['end_turn'] = {'type': 'boolean', 'description': '单独调用默认 true；与查询并用时自动继续。'}
        params['required'] = []
    return tools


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

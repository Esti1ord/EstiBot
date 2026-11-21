"""Scoped expression candidates; reuse the accepted plan and source directory."""
from __future__ import annotations

import json

from .conversation_plan_repair import RepairController


# Duplication is bounded inside the existing request budget. Original evidence
# stays in the session; this is a handoff, not another source selection pass.
MAX_HANDOFF_CHARS = 12000


HANDOFF = """【表达上下文】
以下是已接受计划的对象和资料预览，可能不完整。按 point、action 和所选对象表达；引文中的人物关系仍属于原文。
unresolved 是内部事实缺口，不是正文待答清单。需要补读时按现有流程重新规划。"""

LANGUAGE = """【按本轮动作直接表达】
保持当前管理员角色和已选动作、对象、事实条件；从已有原话的语境自然表达。
回答止于当前所问的层级：类别或名称只列名称，问理由或操作才展开相应部分；已有解释后的追问只补新差别。
意见、接梗、共情、赞同或收尾可以一句完成，不强制补建议、解释、追问或总结。
确实在询问操作时再说明相应步骤；认真提问也按群友接话，不自动展开教程。保留影响答案的条件、否定、时间或不确定性。
角色允许时可以有态度、轻微抱怨或适度玩笑；不把礼貌等同于统一客服口气。
被点名要求停止主动插话时，可以略带抱怨地简短接受，然后实际退出主动介入；
不把轻微抱怨扩大成争执，也不把退出当作拒绝未来真实@的依据。不要机械复用固定句子。
不为顺口增加个人经历、别人的动机、普遍规律或工具执行故事。纠错可直接承认，不编造原先为何那样说。
发现依据缺口仍用既有有界读取机会，不在正文里偷偷改选对象或补造事实。"""


class ExpressionContextController(RepairController):
    """C2: only the post-plan handoff differs from C1."""

    def expression_context(self, *, source_chars: int | None = MAX_HANDOFF_CHARS) -> dict:
        assert self.plan is not None
        records = {record.ref.alias: record for record in self.view_sources}
        people = {uid: {"account": label, "name": name}
                  for _, uid, name, label in self.targets.people}
        authors = {handle: people[uid] for handle, uid, *_ in self.targets.people}
        messages = {mid: {"message": mid, "author": authors.get(author),
                          "preview": text, "completeness": "preview_only", "relation": relation}
                    for _, mid, author, text, relation in self.targets.messages}

        def source(mid):
            # Never substitute the latest message or model text for a missing original.
            return messages.get(mid, {"message": mid, "status": "unavailable"})

        def focus(ref):
            if ref == "current":
                return {"ref": ref, "source": source(self.targets.current_message_id)}
            if ref.startswith("message:"):
                return {"ref": ref, "source": source(ref[len("message:"):])}
            retained = None
            if source_chars is not None and ref in records:
                retained = records[ref].prompt_data()
            elif source_chars is not None and ref in self.observations:
                retained = self.observation_sources.get(ref)
            if retained is not None:
                content = retained["content"]
                return {"ref": ref, "status": "retained_source", "verified": False,
                        "source": {**retained, "content": content[:source_chars]},
                        "handoff_completeness": ("retained" if len(content) <= source_chars
                                                 else "excerpt" if source_chars else "omitted")}
            return {"ref": ref, "status": "see_original_session", "verified": False}

        delivery = self.plan.delivery
        return {
            "current_author": people.get(self.targets.initiator_id),
            "current_message": source(self.targets.current_message_id),
            "real_at_requires_speech": self.targets.reply_required,
            "input_quotes": [source(mid) for mid in self.targets.quoted_message_ids],
            "selected_addressee": ({"kind": "person", **people[delivery.addressee_id]}
                                   if delivery.addressee_id else {"kind": "group"}),
            "output_quote": source(delivery.reply_id) if delivery.reply_id else None,
            "output_mentions": [people[uid] for uid in delivery.mention_ids],
            "focus": [focus(ref) for ref in self.plan.focus_refs],
        }

    def result(self) -> str:
        return self.result_for_budget(MAX_HANDOFF_CHARS)

    def expression_suffix(self) -> str:
        return ""

    def result_for_budget(self, max_chars: int) -> str:
        prefix = super().result() + "\n" + HANDOFF + "\n"

        def render(source_chars):
            return (prefix + json.dumps(self.expression_context(source_chars=source_chars),
                                        ensure_ascii=False) + self.expression_suffix())

        def cost(value):
            # The handoff is itself JSON text inside a provider message; count
            # escaping as the answer loop does, not only source character count.
            return len(json.dumps(value, ensure_ascii=False)) - 2

        fallback = render(None)  # Exact prior handoff if no extra space remains.
        limit = min(MAX_HANDOFF_CHARS, max_chars)
        best = render(0)
        if cost(best) > limit:
            return fallback
        low, high = 0, MAX_HANDOFF_CHARS
        while low < high:
            mid = (low + high + 1) // 2
            candidate = render(mid)
            if cost(candidate) <= limit:
                low, best = mid, candidate
            else:
                high = mid - 1
        return best


class DirectExpressionController(ExpressionContextController):
    """D1: fixed plan and handoff, varying only realization instructions."""

    def expression_suffix(self) -> str:
        return "\n" + LANGUAGE

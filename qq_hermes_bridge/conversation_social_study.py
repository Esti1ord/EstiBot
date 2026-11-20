"""Invented-only fixed-content B/C comparison using the existing answer loop.

No runtime wiring or executor. Callers supply invented prompt materials and a
completion callback. Success measures protocol completion, never social quality.
"""
from __future__ import annotations

from dataclasses import dataclass
import json

from . import answer_agent, reply_actions
from .conversation_controller import Controller, REPAIR, protocol_error_code
from .conversation_social_plan import SocialController
from .conversation_plan_repair import RepairController
from .conversation_expression import ExpressionContextController, DirectExpressionController


@dataclass(frozen=True, repr=False)
class FrozenContent:
    point: str
    focus_refs: tuple[str, ...] = ("current",)
    unresolved: tuple[str, ...] = ()

    def __post_init__(self):
        if type(self.focus_refs) is not tuple or type(self.unresolved) is not tuple:
            raise ValueError("study_immutable_content")

    def payload(self) -> dict:
        return {"point": self.point, "focus_refs": list(self.focus_refs),
                "unresolved": list(self.unresolved)}


class _FrozenContent:
    def __init__(self, targets, *, content: FrozenContent, **kwargs):
        super().__init__(targets, **kwargs)
        # Reuse the production parser for shape/ref validation without setting
        # this controller's state. The assigned decision is not a human label.
        validator = Controller(targets, view_refs=self.view_refs, fixed_decision="speak")
        validator.choose({"turn_plan": content.payload()},
                         addressed_required=False, invitation_required=False)
        if content.point != content.point.strip():
            raise ValueError("study_point_whitespace")
        self.content = content

    def catalog(self) -> str:
        return super().catalog() + ("\n离线实验固定的内容条件（两组相同，不增删或改写这些字段；"
            "只限制计划，不要求逐字复述正文）：" + json.dumps(self.content.payload(), ensure_ascii=False))

    def schemas(self, **kwargs):
        controls = super().schemas(**kwargs)
        for control in controls:
            if control["function"]["name"] == "choose_delivery":
                plan = control["function"]["parameters"]["properties"]["turn_plan"]
                for key, value in self.content.payload().items():
                    plan["properties"][key]["enum"] = [value]
                plan["required"] = list(dict.fromkeys([*plan["required"], "unresolved"]))
        return controls

    def choose(self, args, **kwargs):
        plan = args.get("turn_plan")
        if type(plan) is not dict or any(plan.get(k) != v for k, v in self.content.payload().items()):
            raise ValueError("study_content_changed")
        return super().choose(args, **kwargs)


class Baseline(_FrozenContent, Controller):
    """B with the same host-fixed content and participation as the candidate."""


class _FrozenSocialProtocol:
    """Keep archived duplicate-recipient experiments independent of live fixes."""

    def catalog(self):
        return super().catalog().replace(
            "交流对象只填写 turn_plan.addressee。",
            "顶层 addressee 如同时给出，必须与计划对象一致。")

    def schemas(self, **kwargs):
        controls = super().schemas(**kwargs)
        for control in controls:
            if control['function']['name'] == 'choose_delivery':
                params = control['function']['parameters']
                params['properties'] = {
                    'addressee': self.targets.schema()['function']['parameters']['properties']['addressee'],
                    **params['properties']}
        return controls

    def choose(self, args, **kwargs):
        plan = args.get('turn_plan')
        recipient = plan.get('addressee') if type(plan) is dict else None
        if type(recipient) is dict and 'addressee' in args:
            inner = self.targets.resolve_control({'addressee': recipient.get('ref')})
            outer = self.targets.resolve_control({'addressee': args['addressee']})
            if inner is not None and (outer is None or outer.addressee_id != inner.addressee_id):
                raise ValueError('social_addressee_conflict')
        return super().choose(args, **kwargs)


class Candidate(_FrozenContent, _FrozenSocialProtocol, SocialController):
    """Only the action/typed-addressee plan extension differs from Baseline."""


class _FrozenSocialRepair(_FrozenSocialProtocol):
    def repair_note(self, error):
        if protocol_error_code(error) == 'social_addressee_conflict':
            return REPAIR + '\n' + (
                '顶层 addressee 与 turn_plan.addressee 指向不同对象。二者必须指向同一目录成员或全群；'
                '也可以省略顶层 addressee，仅保留计划对象。引用和@仍各自独立。')
        return super().repair_note(error)


class RepairCandidate(_FrozenContent, _FrozenSocialRepair, RepairController):
    """C1 varies only the feedback after a rejected control submission."""


class ContextCandidate(_FrozenContent, _FrozenSocialRepair, ExpressionContextController):
    """C2 resolved source/object handoff; content and participation stay fixed."""


class LanguageCandidate(_FrozenContent, _FrozenSocialRepair, DirectExpressionController):
    """D1 realization candidate; use fixed_plan to hold the social decision fixed."""


async def run(messages, *, targets: reply_actions.Targets, content: FrozenContent,
              decision: str, candidate: bool, complete, accept, repair,
              view_refs: tuple[str, ...] = (), available=lambda: True, repair_feedback: bool = False,
              expression_stage: str = "", fixed_plan: dict | None = None):
    if decision not in ("speak", "silence"):
        raise ValueError("study_decision")
    if repair_feedback and not candidate:
        raise ValueError("study_repair_requires_social_plan")
    if expression_stage not in ("", "context", "language"):
        raise ValueError("study_expression_stage")
    if expression_stage and (not candidate or not repair_feedback):
        raise ValueError("study_expression_requires_repair_candidate")
    cls = RepairCandidate if repair_feedback else Candidate if candidate else Baseline
    cls = {"context": ContextCandidate, "language": LanguageCandidate}.get(expression_stage, cls)
    state = cls(targets, content=content,
        view_refs=view_refs, available=available, fixed_decision=decision)
    if fixed_plan is not None:
        if decision != "speak":
            raise ValueError("study_fixed_plan_requires_speech")
        # Pre-accept exactly the same frozen social decision in both arms.
        # A schema enum cannot freeze an independently sampled model decision.
        state.choose(json.loads(json.dumps(fixed_plan)),
                     addressed_required=False, invitation_required=False)
        messages = [*messages, {"role": "user", "content":
            "离线固定计划已由宿主验证，本次只比较表达；不重新选择动作或对象。\n" + state.result()}]

    async def no_reads(*_):
        raise AssertionError("study_has_no_read_tools")

    result = await answer_agent.run(messages, tools=[], complete=complete, execute=no_reads,
        accept=accept, repair=repair, targets=targets, reply_required=targets.reply_required,
        controller=state)
    return result, state

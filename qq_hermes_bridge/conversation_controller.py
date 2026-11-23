"""Request-local B protocol; the existing answer agent owns all I/O and budgets."""
from __future__ import annotations

from dataclasses import dataclass, field
import json
from typing import Callable

from . import conversation_view, reply_actions


POLICY = """【发言流程】
自主读取资料，或单独 skip_reply 沉默；决定发言时单独 choose_delivery 提交 turn_plan，只需用 point 简述要说什么。focus_refs 可省略，默认当前消息；需要定位其他资料时再填，unresolved 按需填写。
计划单独提交。按需调用工具，调用时附带的文字不会发送；实际发言使用正文或 send_text。补读后旧计划失效，重新提交计划。空白或工具失败不算沉默。
focus_refs 只定位资料，不是工具参数或真实性证明。计划只确定如何回复，不会执行其他工具，也不代表已经发送。
真实平台 @ 必须发言，不限定话题、对象或立场；名字和引文中的 @ 不产生该义务。其他候选按本轮参与提醒判断。"""

REPAIR = "本次输出未接受，也未执行混合工具。按本轮阶段单独读取、单独提交有效计划或沉默；已接受计划后才能单独输出正文。"

DIRECT_POLICY = """【发言流程】
结合当前消息和已有资料直接回复，按需调用工具，不必先写计划。
可选发言先用 choose_delivery 确认参与或 skip_reply 保持沉默；已确定参与时直接接话。
普通回复默认面向当前作者。需要指定对象、引用或提及时可用 choose_delivery。
查询时附带的正文会先发送；控制和操作工具的附言不发送。也可用 send_text 发言，已有发送结果可 finish_reply。工具回执是执行结果，先前计划不是。"""

PROTOCOL_ERRORS = frozenset({
    "json", "unknown", "controller_duplicate_key", "controller_arguments", "controller_constant",
    "controller_nesting", "controller_object", "controller_standalone", "controller_plan",
    "controller_plan_already_set", "controller_point", "controller_focus_refs", "controller_unresolved",
    "controller_addressed_to_me", "controller_invitation_use_skip", "controller_delivery", "controller_delivery_conflict", "controller_skip",
    "controller_fixed_silence", "controller_reads_invalid",
    "controller_plan_missing", "social_plan", "social_action", "social_addressee",
    "social_addressee_conflict", "study_content_changed",
})


def protocol_error_code(error: Exception) -> str:
    if isinstance(error, json.JSONDecodeError):
        return "json"
    if type(error) is ValueError and len(error.args) == 1 and type(error.args[0]) is str:
        return error.args[0] if error.args[0] in PROTOCOL_ERRORS else "unknown"
    return "unknown"


def parse_arguments(raw: str, *, max_chars: int = 8000) -> dict:
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("controller_duplicate_key")
            result[key] = value
        return result
    if type(raw) is not str or len(raw) > max_chars:
        raise ValueError("controller_arguments")
    def reject_constant(_):
        raise ValueError("controller_constant")
    try:
        value = json.loads(raw, object_pairs_hook=unique, parse_constant=reject_constant)
    except RecursionError:
        raise ValueError("controller_nesting") from None
    if type(value) is not dict:
        raise ValueError("controller_object")
    return value


def normalize_plan_delivery(args: dict) -> dict:
    """Accept misplaced delivery fields without guessing targets or doing I/O."""
    plan = args.get("turn_plan")
    if type(plan) is not dict:
        return args
    result, plan = dict(args), dict(plan)
    for key in ("reply_to", "mentions", "addressed_to_me", "opt_out_minutes"):
        if key in plan:
            if key in result and result[key] != plan[key]:
                raise ValueError("controller_delivery_conflict")
            result[key] = plan.pop(key)
    result["turn_plan"] = plan
    return result


@dataclass(frozen=True, repr=False)
class Plan:
    point: str
    focus_refs: tuple[str, ...]
    unresolved: tuple[str, ...]
    delivery: reply_actions.Delivery


@dataclass(repr=False)
class Controller:
    targets: reply_actions.Targets
    view_refs: tuple[str, ...] = ()
    available: Callable[[], bool] = field(default=lambda: True)
    opt_out_enabled: bool = False
    send_time_remaining: Callable[[], float | None] = field(default=lambda: None)
    # Offline controlled studies only; runtime never sets this field.
    fixed_decision: str | None = None
    # Opt-in E2 candidate only; default B/C never performs a final delta read.
    final_recheck: bool = False
    # Only a host-admitted name entry may separate address from participation.
    allow_unaddressed: bool = False
    # The current context path can answer directly; frozen study stages keep plans.
    plan_optional: bool = False
    view_sources: tuple[conversation_view.SourceRecord, ...] = field(default=(), repr=False)
    plan: Plan | None = field(default=None, init=False)
    addressed_to_me: bool = field(default=False, init=False)
    observations: set[str] = field(default_factory=set, init=False)
    observation_sources: dict[str, dict] = field(default_factory=dict, init=False, repr=False)
    reading_returns: int = field(default=0, init=False)
    repairs: int = field(default=0, init=False)
    delta_redecisions: int = field(default=0, init=False)

    def __post_init__(self):
        conversation_view.validate_sources(self.view_sources, self.view_refs)
        if any(r.ref.scope.group_id != self.targets.group_id
               or r.ref.scope.current_message_id != self.targets.current_message_id
               for r in self.view_sources):
            raise ValueError("controller_source_scope")
        if self.fixed_decision not in (None, "speak", "silence"):
            raise ValueError("controller_fixed_decision")
        if self.fixed_decision == "silence" and self.targets.reply_required:
            raise ValueError("controller_fixed_real_at")

    def repair_note(self, error: Exception) -> str:
        # Default B/C feedback stays byte-identical; offline subclasses may vary it.
        if self.plan_optional:
            return '本次提交未接受。按工具格式修正；已确认参与时可直接回复，未确认的可选发言先选择是否参与。'
        return REPAIR

    def repair_once(self) -> bool:
        if self.repairs:
            return False
        self.repairs += 1
        return True

    def known_refs(self) -> set[str]:
        return {"current", *self.view_refs, *self.observations,
                *("message:" + mid for _, mid, *_ in self.targets.messages)}

    def catalog(self) -> str:
        return ("本轮计划来源编号（仅为定位，不代表核实）：" +
                json.dumps(sorted(self.known_refs()), ensure_ascii=False) +
                "。current 是当前输入；message: 前缀定位发送目录中的原话或预览；s 编号定位信息视图。")

    def schemas(self, *, required: bool, addressed_required: bool) -> list[dict]:
        required = required or self.fixed_decision == "speak"
        addressed_required = addressed_required and self.fixed_decision is None
        controls = self.targets.control_schemas(opt_out_enabled=self.opt_out_enabled)
        controls = [c for c in controls if not required or c["function"]["name"] != "skip_reply"]
        if self.plan is not None:
            controls = [c for c in controls if c["function"]["name"] != "choose_delivery"]
        for control in controls:
            fn = control["function"]
            if fn["name"] != "choose_delivery":
                continue
            fn["description"] = "单独提交简短发言计划及发送方式，不能同时输出正文或调用其他工具；计划不会代为执行工具，必要操作需另行调用后再表达。"
            if self.plan_optional:
                fn['description'] = '确认可选参与或指定发送对象、引用及提及；必答请求的普通回复可直接输出正文，无须调用。'
            params = fn["parameters"]
            if self.plan_optional:
                if addressed_required:
                    params["properties"]["addressed_to_me"] = {
                        "type": "boolean", "description": reply_actions.ADDRESS_DESCRIPTION}
                    params["required"] = ["addressed_to_me"]
                continue
            params["properties"]["turn_plan"] = {
                "type": "object", "additionalProperties": False,
                "properties": {
                    "point": {"type": "string", "minLength": 1, "maxLength": 240,
                              "description": "本轮要说的关键内容，简短写清对象和必要条件。"},
                    "focus_refs": {"type": "array", "items": {"type": "string"},
                                   "description": "可省略，默认 current；需要定位其他原话或材料时再填对应编号。",
                                   "minItems": 1, "maxItems": 8, "uniqueItems": True},
                    "unresolved": {"type": "array", "items": {"type": "string", "maxLength": 160}, "maxItems": 4}},
                "required": ["point"]}
            params["required"] = ["turn_plan"]
            if addressed_required:
                params["properties"]["addressed_to_me"] = {"type": "boolean",
                    "description": reply_actions.ADDRESS_DESCRIPTION}
                params["required"].append("addressed_to_me")
        return controls

    def choose(self, args: dict, *, addressed_required: bool,
               invitation_required: bool) -> tuple[reply_actions.Delivery, int | None]:
        if self.fixed_decision == "silence":
            raise ValueError("controller_fixed_silence")
        if self.fixed_decision == "speak":
            addressed_required = invitation_required = False
        if self.plan is not None:
            raise ValueError("controller_plan_already_set")
        args = normalize_plan_delivery(args)
        if self.opt_out_enabled:
            args, minutes = reply_actions.split_opt_out(args)
        else:
            minutes = None
        if self.plan_optional and "turn_plan" not in args:
            addressed = args.get("addressed_to_me")
            if (addressed_required or "addressed_to_me" in args) and type(addressed) is not bool:
                raise ValueError("controller_addressed_to_me")
            if invitation_required and addressed is not True:
                raise ValueError("controller_invitation_use_skip")
            delivery = self.targets.resolve_control({k: v for k, v in args.items() if k != "addressed_to_me"})
            if delivery is None:
                raise ValueError("controller_delivery")
            self.addressed_to_me = addressed is True
            return delivery, minutes
        value = args.get("turn_plan")
        if type(value) is not dict or set(value) - {"point", "focus_refs", "unresolved"}:
            raise ValueError("controller_plan")
        point, refs, unresolved = value.get("point"), value.get("focus_refs", ["current"]), value.get("unresolved", [])
        if type(point) is not str or not point.strip() or len(point) > 240:
            raise ValueError("controller_point")
        if (type(refs) is not list or not 1 <= len(refs) <= 8
                or any(type(ref) is not str or ref not in self.known_refs() for ref in refs)
                or len(set(refs)) != len(refs)):
            raise ValueError("controller_focus_refs")
        if (type(unresolved) is not list or len(unresolved) > 4
                or any(type(v) is not str or not v.strip() or len(v) > 160 for v in unresolved)):
            raise ValueError("controller_unresolved")
        addressed = args.get("addressed_to_me")
        if (addressed_required or "addressed_to_me" in args) and type(addressed) is not bool:
            raise ValueError("controller_addressed_to_me")
        if invitation_required and (self.plan_optional or not self.allow_unaddressed) and addressed is not True:
            raise ValueError("controller_invitation_use_skip")
        delivery_args = {k: v for k, v in args.items() if k not in {"turn_plan", "addressed_to_me"}}
        # False means incidental mention only on the existing opportunity route.
        # The original scoped opportunity gate still owns that admission.
        delivery = self.targets.resolve_control(delivery_args)
        if delivery is None:
            raise ValueError("controller_delivery")
        self.plan = Plan(point.strip(), tuple(refs), tuple(unresolved), delivery)
        self.addressed_to_me = addressed is True
        return delivery, minutes

    def skip(self, args: dict, *, required: bool) -> int | None:
        minutes = None
        if self.opt_out_enabled:
            args, minutes = reply_actions.split_opt_out(args)
        if required or self.fixed_decision == "speak" or args:
            raise ValueError("controller_skip")
        return minutes

    def start_read(self) -> bool:
        if self.plan is not None:
            self.reading_returns += 1
            self.invalidate_plan()
        return True

    def invalidate_plan(self) -> None:
        self.plan = None

    def reconsider_delta(self) -> bool:
        if not self.final_recheck or self.delta_redecisions:
            return False
        self.delta_redecisions += 1
        self.invalidate_plan()
        return True

    def result(self) -> str:
        assert self.plan is not None
        return ("计划已接受，尚未发送。计划不会代为执行工具。\n" +
                json.dumps({"point": self.plan.point, "focus_refs": self.plan.focus_refs,
                            "unresolved": self.plan.unresolved}, ensure_ascii=False))

    def observation(self, number: int, content: str, *, returned: bool, partial: bool) -> str:
        ref = f"o{number}"
        if returned:
            self.observations.add(ref)
        data = {"ref": ref if returned else None, "kind": "tool_observation",
            "status": "returned" if returned else "unavailable",
            "completeness": "partial" if partial else "unknown",
            "verified": False, "content": content}
        if returned:
            # Replaced when the answer loop trims the observation to fit. Keep
            # only the exact retained version, never its discarded longer input.
            self.observation_sources[ref] = data
        else:
            self.observations.discard(ref)
            self.observation_sources.pop(ref, None)
        return json.dumps(data, ensure_ascii=False)

    def result_for_budget(self, max_chars: int) -> str:
        """Default stages retain their original result byte for byte."""
        return self.result()

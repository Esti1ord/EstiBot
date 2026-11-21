"""Request-local B protocol; the existing answer agent owns all I/O and budgets."""
from __future__ import annotations

from dataclasses import dataclass, field
import json
from typing import Callable

from . import conversation_view, reply_actions


POLICY = """【发言流程】
自主读取资料，或单独 skip_reply 沉默；决定发言时单独 choose_delivery 提交 turn_plan，写简短 point、focus_refs 和必要的 unresolved，以及工具要求的动作和对象。
读取、计划和正文分开提交。计划接受后，如需执行本轮开放的操作工具，先单独调用并取得结果，再输出正文；如需补读，可返回读取一次，旧计划失效，读后重新提交计划。空白或工具失败不算沉默。
focus_refs 只定位资料，不是工具参数或真实性证明。计划只确定如何回复，不会执行其他工具，也不代表已经发送。
真实平台 @ 必须发言，不限定话题、对象或立场；名字和引文中的 @ 不产生该义务。其他候选按本轮参与提醒判断。"""

REPAIR = "本次输出未接受，也未执行混合工具。按本轮阶段单独读取、单独提交有效计划或沉默；已接受计划后才能单独输出正文。"

PROTOCOL_ERRORS = frozenset({
    "json", "unknown", "controller_duplicate_key", "controller_arguments", "controller_constant",
    "controller_nesting", "controller_object", "controller_standalone", "controller_plan",
    "controller_plan_already_set", "controller_point", "controller_focus_refs", "controller_unresolved",
    "controller_addressed_to_me", "controller_invitation_use_skip", "controller_delivery", "controller_skip",
    "controller_fixed_silence", "controller_reads_invalid", "controller_read_return_exhausted",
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
            params = fn["parameters"]
            params["properties"]["turn_plan"] = {
                "type": "object", "additionalProperties": False,
                "properties": {
                    "point": {"type": "string", "minLength": 1, "maxLength": 240,
                              "description": "只计划本轮明确索取的内容和层级；问类别或名称就只写名称，不扩成逐项说明、例子、操作或提醒。背景目标不自动成为待解任务。涉及多人或转述时简短写清主体和相关条件。"},
                    "focus_refs": {"type": "array", "items": {"type": "string"},
                                   "description": "支持本轮要点的原话或材料编号；所选资料应对应正在谈论的人和图片。",
                                   "minItems": 1, "maxItems": 8, "uniqueItems": True},
                    "unresolved": {"type": "array", "items": {"type": "string", "maxLength": 160}, "maxItems": 4}},
                "required": ["point", "focus_refs"]}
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
        if self.opt_out_enabled:
            args, minutes = reply_actions.split_opt_out(args)
        else:
            minutes = None
        value = args.get("turn_plan")
        if type(value) is not dict or set(value) - {"point", "focus_refs", "unresolved"}:
            raise ValueError("controller_plan")
        point, refs, unresolved = value.get("point"), value.get("focus_refs"), value.get("unresolved", [])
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
        if invitation_required and not self.allow_unaddressed and addressed is not True:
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
            if self.reading_returns:
                return False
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
        return ("计划已接受，尚未发送。计划不会代为执行工具；需要操作时先单独调用本轮开放的对应工具，再根据结果输出正文；如需读取，旧计划将失效。\n" +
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

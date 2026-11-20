"""Request-local social plan; the answer loop owns model calls and sending."""
from __future__ import annotations

from dataclasses import dataclass, field
import json

from .conversation_controller import Controller


ACTIONS = ("acknowledge", "answer", "supplement", "correct", "agree", "disagree",
           "empathize", "banter", "clarify", "close")
POLICY = """【本轮社会动作 C】
在原有 turn_plan 中选择一个主 action 和交流对象 addressee；不增加角色或改写内容条件。
action 可选 acknowledge（接住/确认）、answer（回答）、supplement（补充）、correct（纠正）、
agree（赞同）、disagree（不同意）、empathize（共情）、banter（玩笑）、clarify（澄清）、close（收束）。
根据当前互动选择，不按关键词或固定比例选动作。收到计划接受后围绕主动作表达，不罗列动作标签。
addressee 为 {kind:person,ref:目录人物键} 或 {kind:group,ref:空字符串}。
原作者向谁说、谈论谁、引用谁和你准备向谁说是不同选择；自己的叙述称谓应与所选交流对象一致，引文称谓保留材料原有关系。
交流对象只填写 turn_plan.addressee。reply_to 和 mentions 仍分别选择，不能自动跟随对象。
对象和动作只组织表达，不证明事实，不增添来源没有的关系、经历、意图或情绪。"""


@dataclass(repr=False)
class SocialController(Controller):
    action: str | None = field(default=None, init=False)
    addressee: tuple[str, str] | None = field(default=None, init=False)

    def catalog(self) -> str:
        return super().catalog() + "\n" + POLICY

    def schemas(self, *, required: bool, addressed_required: bool) -> list[dict]:
        controls = super().schemas(required=required, addressed_required=addressed_required)
        for control in controls:
            if control["function"]["name"] != "choose_delivery":
                continue
            properties = control["function"]["parameters"]["properties"]
            # The plan already selects the recipient. Advertising another
            # differently shaped copy creates conflicts without adding a choice.
            properties.pop("addressee", None)
            plan = properties["turn_plan"]
            plan["properties"].update({
                "action": {"type": "string", "enum": list(ACTIONS)},
                "addressee": {"type": "object", "additionalProperties": False,
                    "properties": {"kind": {"type": "string", "enum": ["person", "group"]},
                                   "ref": {"type": "string"}},
                    "required": ["kind", "ref"]}})
            plan["required"] += ["action", "addressee"]
        return controls

    def choose(self, args: dict, *, addressed_required: bool, invitation_required: bool):
        value = args.get("turn_plan")
        if type(value) is not dict:
            raise ValueError("social_plan")
        action, recipient = value.get("action"), value.get("addressee")
        if type(action) is not str or action not in ACTIONS:
            raise ValueError("social_action")
        if type(recipient) is not dict or set(recipient) != {"kind", "ref"}:
            raise ValueError("social_addressee")
        kind, ref = recipient["kind"], recipient["ref"]
        if (type(kind) is not str or type(ref) is not str
                or kind not in ("person", "group") or (kind == "group") != (ref == "")):
            raise ValueError("social_addressee")
        delivery = self.targets.resolve_control({"addressee": ref})
        if delivery is None:
            raise ValueError("social_addressee")
        # Only the validated plan owns this choice, including when a model
        # repeats the retired top-level field. Quotes and mentions stay separate.
        stripped = {**args, "addressee": ref, "turn_plan": {
            k: v for k, v in value.items() if k not in {"action", "addressee"}}}
        # Base parser owns every other field and commits only after full validation.
        result = super().choose(stripped, addressed_required=addressed_required,
                                invitation_required=invitation_required)
        self.action, self.addressee = action, (kind, ref)
        return result

    def start_read(self) -> bool:
        accepted = super().start_read()
        if accepted and self.plan is None:
            self.action = self.addressee = None
        return accepted

    def invalidate_plan(self) -> None:
        super().invalidate_plan()
        self.action = self.addressee = None

    def result(self) -> str:
        result = super().result()
        assert self.action is not None and self.addressee is not None
        return result + "\n" + json.dumps({"action": self.action,
            "addressee": {"kind": self.addressee[0], "ref": self.addressee[1]}}, ensure_ascii=False)

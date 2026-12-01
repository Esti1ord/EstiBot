"""Request-local social plan; the answer loop owns model calls and sending."""
from __future__ import annotations

from dataclasses import dataclass, field
import json

from .conversation_controller import Controller, normalize_plan_delivery


ACTIONS = ("acknowledge", "answer", "supplement", "correct", "agree", "disagree",
           "empathize", "banter", "clarify", "close")
POLICY = """【回复对象与方式】
普通回复只写 turn_plan.point 即可；默认回应当前发言者，不自动引用或@。
需要指定表达方式时再填 action；省略按普通回答处理，保持角色语气。
交流对象只填写 turn_plan.addressee。可直接填目录人物键，空字符串表示全群；也兼容 {kind:person,ref:人物键} 或 {kind:group,ref:空字符串}。
需要引用或提醒时才填 reply_to、mentions；放在顶层或 turn_plan 内均可，同一字段不要给出冲突值。
交流对象、引用作者和被讨论者各自独立；这些选择不证明事实或人物关系。"""


@dataclass(repr=False)
class SocialController(Controller):
    action: str | None = field(default=None, init=False)
    addressee: tuple[str, str] | None = field(default=None, init=False)

    def catalog(self) -> str:
        return super().catalog() + "\n" + POLICY

    def schemas(self, *, required: bool, addressed_required: bool) -> list[dict]:
        controls = super().schemas(required=required, addressed_required=addressed_required)
        if self.plan_optional:
            return controls
        for control in controls:
            if control["function"]["name"] != "choose_delivery":
                continue
            properties = control["function"]["parameters"]["properties"]
            # The plan already selects the recipient. Advertising another
            # differently shaped copy creates conflicts without adding a choice.
            properties.pop("addressee", None)
            plan = properties["turn_plan"]
            plan["properties"].update({
                "action": {"type": "string", "enum": list(ACTIONS),
                           "description": "可省略，默认普通回答 answer；需要时再选择表达方式。"},
                "addressee": {"description": "可省略，默认当前发言者；人物键字符串，空字符串表示全群。也兼容 kind/ref 对象。",
                    "anyOf": [{"type": "string"}, {"type": "object", "additionalProperties": False,
                    "properties": {"kind": {"type": "string", "enum": ["person", "group"]},
                                   "ref": {"type": "string"}},
                    "required": ["kind", "ref"]}]}})
        return controls

    def choose(self, args: dict, *, addressed_required: bool, invitation_required: bool):
        if self.plan_optional and "turn_plan" not in args:
            return super().choose(args, addressed_required=addressed_required, invitation_required=invitation_required)
        args = normalize_plan_delivery(args)
        value = args.get("turn_plan")
        if type(value) is not dict:
            raise ValueError("social_plan")
        action = value.get("action", "answer")
        if "addressee" in value:
            recipient = value["addressee"]
        elif "addressee" in args:
            # Accept an explicit legacy target when no plan target was given.
            recipient = args["addressee"]
        else:
            recipient = next((h for h, uid, *_ in self.targets.people
                              if uid == self.targets.initiator_id), None)
        if type(recipient) is str:
            recipient = {"kind": "person" if recipient else "group", "ref": recipient}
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

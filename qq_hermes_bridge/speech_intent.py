"""Request-local content proposals using the existing source snapshot.

Validation establishes shape and source membership, never semantic truth.
Nothing here changes delivery or persists a proposal.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
import json
from typing import Callable

from . import reply_actions

NAME = "submit_speech_intent"
MAX_ARGUMENT_CHARS = 8000
TARGETS = ("current_sender", "quoted_sender", "group", "other_person")
STANCES = ("answer", "correct", "supplement", "agree", "empathize", "banter", "disagree")

POLICY = """【先形成要点，再决定参与和表达】
理解当前对话后，单独调用 submit_speech_intent 提交本轮想说的关键内容；下一轮再决定说不说、对谁说和正文，不在提交时输出正文。
上下文是素材，不是逐条必须作答的作业；不要只因为最后一条消息存在就凑出要点。结合人设、兴趣、既有立场和本群记忆，考虑你会注意到什么。
point 只写关键内容，不写开场白、称呼、句数或格式要求。没有要点就如实提交 has_point=false，不编造要点或来源。
依据用本轮 message、image 或工具结果 o 编号；answer/correct 至少给出一项依据或尚未核实的 unresolved。来源存在不代表事实已经核实，保留不确定项，不把结构校验当成语义认可。
这只是临时要点，不能自行决定发送。平台真实@仅要求本轮必须发言，不限定话题、对象或立场；可结合上下文、人设与记忆自行选点，不必回答点名者的问题。"""


REQUIRED_REPLY = "本轮平台确认真实@了你：必须发言，不能选择沉默；不限定话题、对象或立场。可结合群聊语境、人设和本群记忆自主选择内容，不要求回答点名者的问题。"

def schema() -> dict:
    def string(size, minimum=0):
        return {"type": "string", "minLength": minimum, "maxLength": size}

    evidence = {"type": "object", "additionalProperties": False,
                "required": ["kind", "ref"], "properties": {
                    "kind": {"type": "string", "enum": ["message", "image", "observation"]},
                    "ref": string(80, 1)}}
    params = {"type": "object", "additionalProperties": False,
              "required": ["anchor", "has_point"], "properties": {
                  "anchor": {"type": "string", "enum": ["current"]},
                  "has_point": {"type": "boolean"}, "point": string(160),
                  "target": {"type": "string", "enum": ["", *TARGETS]},
                  "stance": {"type": "string", "enum": ["", *STANCES]},
                  "evidence": {"type": "array", "maxItems": 8, "items": evidence},
                  "unresolved": {"type": "array", "maxItems": 4, "items": string(240, 1)}},
              "anyOf": [
                  {"properties": {"has_point": {"const": True}, "point": {"minLength": 1},
                                  "target": {"enum": list(TARGETS)}, "stance": {"enum": list(STANCES)}},
                   "required": ["point", "target", "stance"]},
                  {"properties": {"has_point": {"const": False}, "point": {"maxLength": 0}}},
              ]}
    return {"type": "function", "function": {"name": NAME,
        "description": "单独提交本轮要点，无正文；没有要点可提交false。只核对结构与来源，不代表内容正确或允许发送。",
        "parameters": params}}


def _shape_error(value: object, spec: dict, path: str = "arguments") -> str:
    """Report known field paths only; never echo rejected model values."""
    kind = spec["type"]
    if kind == "boolean":
        return "" if type(value) is bool else path
    if kind == "string":
        if type(value) is not str:
            return path
        if not spec.get("minLength", 0) <= len(value.strip()) <= spec.get("maxLength", 80):
            return path
        if len(value) > spec.get("maxLength", 80) or ("enum" in spec and value not in spec["enum"]):
            return path
        return ""
    if kind == "array":
        if type(value) is not list or len(value) > spec["maxItems"]:
            return path
        for i, item in enumerate(value):
            error = _shape_error(item, spec["items"], f"{path}[{i}]")
            if error:
                return error
        return ""
    if kind == "object":
        if type(value) is not dict:
            return path
        props = spec["properties"]
        if set(value) - set(props):
            return path + ".extra"
        for key in spec["required"]:
            if key not in value:
                return key if path == "arguments" else path + "." + key
        for key, item in value.items():
            error = _shape_error(item, props[key], key if path == "arguments" else path + "." + key)
            if error:
                return error
        return ""
    return path


@dataclass(repr=False)
class SpeechIntent:
    targets: reply_actions.Targets
    image_count: Callable[[], int] = field(default=lambda: 0, repr=False)
    available: Callable[[], bool] = field(default=lambda: True, repr=False)
    observations: set[str] = field(default_factory=set, repr=False)
    visible_history: tuple[tuple[str, int], ...] = field(default=(), repr=False)
    proposal: dict | None = field(default=None, init=False, repr=False)
    error: str = field(default="", init=False, repr=False)
    error_code: str = field(default="", init=False, repr=False)

    def _reject(self, code: str, message: str) -> bool:
        self.error_code, self.error = code, message
        return False

    def submit(self, value: object) -> bool:
        """Atomically retain a valid proposal, without choosing participation."""
        if not self.available():
            self.proposal = None
            return self._reject("source_changed", "source_changed：本轮来源已失效。")
        invalid = _shape_error(value, schema()["function"]["parameters"])
        if invalid:
            return self._reject("shape", invalid + "：字段结构不符，请按工具schema修正。")
        if len(json.dumps(value, ensure_ascii=False)) > MAX_ARGUMENT_CHARS:
            return self._reject("argument_limit", "arguments：参数超过本轮字符上限。")
        has_point = value["has_point"]
        if has_point:
            for key in ("point", "target", "stance"):
                if not value.get(key, "").strip():
                    return self._reject("shape", key + "：has_point=true时必须填写非空值。")
        elif value.get("point", "") != "":
            return self._reject("shape", "point：has_point=false时必须缺省或为空。")

        evidence, unresolved = value.get("evidence", []), value.get("unresolved", [])
        message_keys = self.targets.evidence_message_refs(self.visible_history)
        sources = {"message": set(message_keys) | {"current"},
                   "image": {str(i) for i in range(1, self.image_count() + 1)},
                   "observation": self.observations}
        for i, row in enumerate(evidence):
            if row["ref"] not in sources[row["kind"]]:
                return self._reject("source", f"evidence[{i}].ref：证据编号不在本轮对应来源目录中。")
        if has_point and value["stance"] in {"answer", "correct"} and not evidence and not unresolved:
            return self._reject("source", "evidence/unresolved：answer或correct至少提供一项依据或未核实项。")
        accepted = deepcopy(value)
        for key, default in (("point", ""), ("target", ""), ("stance", ""), ("evidence", []), ("unresolved", [])):
            accepted.setdefault(key, default)
        for row in accepted["evidence"]:
            if row["kind"] == "message":
                row["ref"] = message_keys.get(row["ref"], row["ref"])
        self.proposal = accepted
        self.error = self.error_code = ""
        return True

    def _current(self) -> dict:
        return (self.proposal or {}) if self.available() else {}

    def has_point(self) -> bool:
        return self._current().get("has_point", False)

    @property
    def point(self) -> str:
        return self._current().get("point", "")

    @property
    def target(self) -> str:
        return self._current().get("target", "")

    @property
    def stance(self) -> str:
        return self._current().get("stance", "")

    @property
    def evidence(self) -> list[dict]:
        return deepcopy(self._current().get("evidence", []))

    @property
    def unresolved(self) -> list[str]:
        return list(self._current().get("unresolved", []))

    def result(self) -> str:
        current = self._current()
        if not current:
            return "本轮尚无可用要点提交；核对来源后重新提交。"
        return "已记录临时要点（仅结构与来源有效，未经语义确认，不代表发送许可）。\n" + json.dumps(
            current, ensure_ascii=False, separators=(",", ":"))

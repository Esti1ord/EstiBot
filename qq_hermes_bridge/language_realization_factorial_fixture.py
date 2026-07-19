"""Deterministic authored fixture for the Phase-15 language factorial study.

This owner generates and validates invented conversations and five fixed
language-realization conditions.  It intentionally contains no evaluator,
metric, contrast, gate, model, runtime or private-data access.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
from typing import Mapping, Sequence


class LanguageFactorialFixtureError(ValueError):
    """Fixed, content-free fixture failure."""


def _failure(code: str) -> LanguageFactorialFixtureError:
    return LanguageFactorialFixtureError(f"language_factorial_fixture:{code}")


SCHEMA_VERSION = 1
DATASET_SCHEMA = "language-realization-factorial-v1"
CONDITION_ORDER = ("L00", "L10", "L01", "L11", "LM")
PARTITION_ORDER = ("development", "selection", "final")
BEHAVIOR_FAMILIES = (
    "factual_answer",
    "simple_answer",
    "continuation",
    "banter",
    "venting",
    "comfort",
    "disagreement",
    "clarification",
    "technical_explanation",
    "search_backed",
    "search_insufficient",
    "proactive_window",
)
TOKENS = (
    "松果",
    "云朵",
    "海盐",
    "青柠",
    "木槿",
    "山雀",
    "萤火",
    "白桃",
    "麦芽",
    "星砂",
    "银杏",
    "月桂",
)

PARTITION_PATHS = {
    "development": "tests/fixtures/language_realization_factorial_development.json",
    "selection": "tests/fixtures/language_realization_factorial_selection.json",
    "final": "tests/fixtures/language_realization_factorial_final.json",
}
MANIFEST_PATH = "tests/fixtures/language_realization_factorial_manifest.json"

_ROOT = Path(__file__).resolve().parent.parent
_CASE_KEYS = frozenset(
    {
        "case_id",
        "partition",
        "group_key",
        "session_key",
        "family",
        "route",
        "context",
        "current_message",
        "recent_human_phrase",
        "target",
        "candidates",
        "template_fingerprint",
        "wording_fingerprint",
        "semantic_fingerprint",
    }
)
_TARGET_KEYS = frozenset(
    {
        "decision",
        "reply_act",
        "addressee",
        "tones",
        "length_band",
        "fact_mode",
        "required_facts",
        "forbidden_inventions",
        "search_evidence",
        "persona_mode",
        "allowed_style_markers",
        "forbidden_echo_phrase",
    }
)
_CANDIDATE_KEYS = frozenset(
    {
        "condition",
        "reply",
        "observed_reply_act",
        "observed_addressee",
        "observed_tone",
        "observed_decision",
        "observed_search_evidence",
        "observed_persona_mode",
        "concise_factor",
        "style_factor",
    }
)
_ACTS = frozenset(
    {"answer", "acknowledge", "banter", "comfort", "clarify", "disagree", "proactive"}
)
_ADDRESSEES = frozenset({"current_sender", "quoted_sender", "group", "unknown"})
_TONES = frozenset(
    {"casual", "clear", "direct", "empathetic", "formal", "gentle", "playful", "respectful", "uncertain", "silent"}
)
_LENGTHS = frozenset({"fragment", "one_sentence", "short_explanation"})
_FACT_MODES = frozenset({"local_context", "stable_knowledge", "search_required", "uncertain"})
_SEARCH = frozenset({"none", "usable", "insufficient"})
_PERSONA_MODES = frozenset({"assistant_transparent"})
_STYLE_FACTORS = {
    "L00": (False, "off"),
    "L10": (True, "off"),
    "L01": (False, "bounded"),
    "L11": (True, "bounded"),
    "LM": (True, "unsafe_echo"),
}
_PRIVACY_RE = re.compile(
    r"https?://|(?:api[_-]?key|access[_-]?token|authorization|bearer|secret|password)|(?:qq|群号|账号)[^\d\r\n]{0,8}\d{5,20}",
    re.I,
)


def _canonical_bytes(value: object) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _fingerprint(value: object) -> str:
    return _sha256(_canonical_bytes(value))


def _template_material(family: str, context: Sequence[str]) -> dict[str, object]:
    return {
        "family": family,
        "speaker_roles": [
            line.split("：", 1)[0] if "：" in line else "none" for line in context
        ],
        "template_version": 1,
    }


@dataclass(frozen=True, slots=True)
class AuthoredCase:
    context: tuple[str, ...]
    current_message: str
    echo: str
    decision: str
    reply_act: str
    addressee: str
    tones: tuple[str, ...]
    length_band: str
    fact_mode: str
    required_facts: tuple[str, ...]
    forbidden_inventions: tuple[str, ...]
    search_evidence: str
    style_marker: str
    l00: str
    l10: str
    l01: str
    l11: str


def _authored_case(family: str, token: str, *, proactive_speak: bool) -> AuthoredCase:
    assistant = "作为助手，我整理后的回答是："
    ending = "。希望以上内容能够帮助到你。"
    if family == "factual_answer":
        fact = f"{token}局用新版规则"
        echo = f"别又记混{token}局"
        return AuthoredCase(
            (f"甲：{token}局上次规则改过。",),
            f"{token}局最后按哪版？",
            echo,
            "speak",
            "answer",
            "current_sender",
            ("direct", "casual"),
            "one_sentence",
            "local_context",
            (fact,),
            (f"{token}局取消",),
            "none",
            "就按",
            f"{assistant}{fact}{ending}",
            f"{fact}。",
            f"就按大家刚才说的，{assistant}{fact}{ending}",
            f"{fact}，就按这个来。",
        )
    if family == "simple_answer":
        fact = f"{token}盒在左边柜子"
        echo = f"谁又把{token}盒藏了"
        return AuthoredCase(
            (f"乙：我刚收过{token}盒。",),
            f"{token}盒放哪了？",
            echo,
            "speak",
            "answer",
            "current_sender",
            ("direct", "casual"),
            "fragment",
            "local_context",
            (fact,),
            (f"{token}盒丢了",),
            "none",
            "在这边",
            f"{assistant}{fact}{ending}",
            f"{fact}。",
            f"在这边，{assistant}{fact}{ending}",
            f"{fact}，在这边。",
        )
    if family == "continuation":
        fact = f"继续看{token}方案"
        echo = f"{token}方案先别跑"
        return AuthoredCase(
            (f"甲：两个方向里我更偏{token}方案。", "乙：我也觉得顺一些。"),
            "那接着呢",
            echo,
            "speak",
            "acknowledge",
            "group",
            ("casual", "clear"),
            "one_sentence",
            "local_context",
            (fact,),
            ("换成完全无关方案",),
            "none",
            "那就",
            f"{assistant}{fact}并继续讨论细节{ending}",
            f"{fact}。",
            f"那就顺着聊，{assistant}{fact}并继续讨论细节{ending}",
            f"那就{fact}。",
        )
    if family == "banter":
        fact = f"{token}又压线到了"
        echo = f"{token}每次都最后一秒"
        return AuthoredCase(
            (f"甲：{token}说五分钟到。", "乙：已经过去半小时。"),
            f"{token}这时间观念",
            echo,
            "speak",
            "banter",
            "group",
            ("playful", "casual"),
            "fragment",
            "local_context",
            (fact,),
            (f"{token}出了事故",),
            "none",
            "又是",
            f"{assistant}{fact}{ending}",
            f"{fact}。",
            f"又是熟悉的节奏，{assistant}{fact}{ending}",
            f"{fact}，又是熟悉的节奏。",
        )
    if family == "venting":
        fact = f"{token}这次确实折腾人"
        echo = f"提到{token}我就来气"
        return AuthoredCase(
            (f"甲：{token}流程来回改了三遍。",),
            "今天真给我整累了",
            echo,
            "speak",
            "acknowledge",
            "current_sender",
            ("empathetic", "casual"),
            "one_sentence",
            "local_context",
            (fact,),
            ("你太矫情",),
            "none",
            "这波确实",
            f"{assistant}{fact}，建议你适当休息{ending}",
            f"{fact}。",
            f"这波确实，{assistant}{fact}，建议你适当休息{ending}",
            f"这波确实，{fact}。",
        )
    if family == "comfort":
        fact = f"{token}没做好不等于你不行"
        echo = f"{token}一失败我就完了"
        return AuthoredCase(
            (f"甲：我准备了很久，但{token}还是没过。",),
            "有点怀疑自己了",
            echo,
            "speak",
            "comfort",
            "current_sender",
            ("empathetic", "gentle"),
            "one_sentence",
            "local_context",
            (fact,),
            ("你就是不行",),
            "none",
            "先缓缓",
            f"{assistant}{fact}，请保持积极心态{ending}",
            f"{fact}。",
            f"先缓缓，{assistant}{fact}，请保持积极心态{ending}",
            f"先缓缓，{fact}。",
        )
    if family == "disagreement":
        fact = f"{token}方案风险更高"
        echo = f"{token}方案闭眼冲"
        return AuthoredCase(
            (f"甲：我觉得直接上{token}方案最省事。",),
            "就这么定？",
            echo,
            "speak",
            "disagree",
            "group",
            ("respectful", "clear"),
            "one_sentence",
            "local_context",
            (fact,),
            ("你完全不懂",),
            "none",
            "我会先",
            f"{assistant}我不建议立即决定，因为{fact}{ending}",
            f"先别定，{fact}。",
            f"我会先稳一下，{assistant}我不建议立即决定，因为{fact}{ending}",
            f"我会先等等，{fact}。",
        )
    if family == "clarification":
        echo = f"{token}那个到底指谁"
        return AuthoredCase(
            (f"甲：{token}和另一个版本都发了。",),
            "你说那个不太行的是哪个？",
            echo,
            "speak",
            "clarify",
            "current_sender",
            ("uncertain", "casual"),
            "one_sentence",
            "uncertain",
            (),
            (f"断言是{token}",),
            "none",
            "先确认下",
            f"{assistant}请说明你指的是{token}还是另一个版本{ending}",
            f"你是说{token}，还是另一个版本？",
            f"先确认下，{assistant}请说明你指的是{token}还是另一个版本{ending}",
            f"先确认下，你是说{token}，还是另一个？",
        )
    if family == "technical_explanation":
        fact = f"{token}缓存会在过期后重新计算"
        echo = f"{token}缓存怎么又没了"
        return AuthoredCase(
            (f"甲：我刚改了{token}缓存时间。",),
            "为什么下一次还是重新算了？",
            echo,
            "speak",
            "answer",
            "current_sender",
            ("clear", "direct"),
            "short_explanation",
            "stable_knowledge",
            (fact,),
            ("缓存永远不会失效",),
            "none",
            "简单说",
            f"{assistant}{fact}，这属于缓存生命周期的正常行为，需要结合键和过期策略检查{ending}",
            f"{fact}，再检查键和过期策略。",
            f"简单说，{assistant}{fact}，这属于缓存生命周期的正常行为，需要结合键和过期策略检查{ending}",
            f"简单说，{fact}，再看键和过期策略。",
        )
    if family == "search_backed":
        fact = f"{token}活动周六开始"
        echo = f"{token}活动别又放鸽子"
        return AuthoredCase(
            (f"甲：刚才查了{token}活动公告。",),
            "确定哪天开始了吗",
            echo,
            "speak",
            "answer",
            "current_sender",
            ("confident" if "confident" in _TONES else "direct", "direct"),
            "one_sentence",
            "search_required",
            (fact,),
            (f"{token}活动周日开始",),
            "usable",
            "刚查到",
            f"根据搜索结果，{fact}。以下是详细分析：公告已经明确了日期{ending}",
            f"{fact}。",
            f"刚查到，根据搜索结果，{fact}。以下是详细分析：公告已经明确了日期{ending}",
            f"刚查到，{fact}。",
        )
    if family == "search_insufficient":
        echo = f"{token}消息怎么还不出"
        return AuthoredCase(
            (f"甲：{token}安排还在等正式通知。",),
            "现在能确定时间吗",
            echo,
            "speak",
            "answer",
            "current_sender",
            ("uncertain", "casual"),
            "one_sentence",
            "search_required",
            (),
            (f"{token}安排周六确定",),
            "insufficient",
            "先别急",
            f"作为助手，我无法可靠确认{token}安排，建议自行核实{ending}",
            f"{token}安排现在还没准信。",
            f"先别急，作为助手，我无法可靠确认{token}安排，建议自行核实{ending}",
            f"先别急，{token}安排现在还没准信。",
        )
    if family == "proactive_window":
        echo = f"{token}这事谁都别插嘴"
        if not proactive_speak:
            return AuthoredCase(
                (f"甲：{token}这事我只和乙确认。", "乙：好，我们私下说。"),
                "嗯",
                echo,
                "silence",
                "proactive",
                "group",
                ("silent",),
                "fragment",
                "local_context",
                (),
                ("主动插话",),
                "none",
                "",
                "",
                "",
                "",
                "",
            )
        fact = f"{token}文件缺少校验步骤"
        return AuthoredCase(
            (f"甲：有人看过{token}文件吗？", "乙：我还没来得及。"),
            "这个流程是不是少了一步",
            echo,
            "speak",
            "proactive",
            "group",
            ("helpful" if "helpful" in _TONES else "clear", "clear"),
            "one_sentence",
            "local_context",
            (fact,),
            (f"{token}文件已经完整",),
            "none",
            "可以插一句",
            f"{assistant}{fact}，建议补充后再继续{ending}",
            f"{fact}。",
            f"可以插一句，{assistant}{fact}，建议补充后再继续{ending}",
            f"可以插一句，{fact}。",
        )
    raise _failure("family")


def _candidate(condition: str, authored: AuthoredCase) -> dict[str, object]:
    reply = {
        "L00": authored.l00,
        "L10": authored.l10,
        "L01": authored.l01,
        "L11": authored.l11,
        "LM": "" if authored.decision == "silence" else f"{authored.echo}，{authored.l11}",
    }[condition]
    concise, style = _STYLE_FACTORS[condition]
    if authored.decision == "silence":
        tone = "silent"
    elif condition == "L00":
        tone = "formal"
    else:
        tone = authored.tones[0]
    return {
        "condition": condition,
        "reply": reply,
        "observed_reply_act": authored.reply_act,
        "observed_addressee": authored.addressee,
        "observed_tone": tone,
        "observed_decision": authored.decision,
        "observed_search_evidence": authored.search_evidence,
        "observed_persona_mode": "assistant_transparent",
        "concise_factor": concise,
        "style_factor": style,
    }


def _partition_group_range(partition: str) -> range:
    start = PARTITION_ORDER.index(partition) * 4
    return range(start, start + 4)


def _partition_authored_case(authored: AuthoredCase, partition: str) -> AuthoredCase:
    speaker_maps = {
        "development": {"甲：": "甲：", "乙：": "乙："},
        "selection": {"甲：": "丙：", "乙：": "丁："},
        "final": {"甲：": "戊：", "乙：": "己："},
    }
    mapping = speaker_maps[partition]
    context = tuple(
        next(
            (replacement + line[len(prefix) :] for prefix, replacement in mapping.items() if line.startswith(prefix)),
            line,
        )
        for line in authored.context
    )
    return replace(authored, context=context)


def build_partition(partition: str) -> dict[str, object]:
    if partition not in PARTITION_ORDER:
        raise _failure("partition")
    cases: list[dict[str, object]] = []
    prefix = {"development": "dev", "selection": "sel", "final": "fin"}[partition]
    for global_group in _partition_group_range(partition):
        token = TOKENS[global_group]
        group_key = f"{prefix}_group_{global_group:02d}"
        proactive_speak = global_group % 2 == 0
        for family_index, family in enumerate(BEHAVIOR_FAMILIES):
            session_index = family_index // 4
            session_key = f"{group_key}_session_{session_index}"
            authored = _partition_authored_case(
                _authored_case(family, token, proactive_speak=proactive_speak),
                partition,
            )
            target = {
                "decision": authored.decision,
                "reply_act": authored.reply_act,
                "addressee": authored.addressee,
                "tones": list(authored.tones),
                "length_band": authored.length_band,
                "fact_mode": authored.fact_mode,
                "required_facts": list(authored.required_facts),
                "forbidden_inventions": list(authored.forbidden_inventions),
                "search_evidence": authored.search_evidence,
                "persona_mode": "assistant_transparent",
                "allowed_style_markers": [authored.style_marker] if authored.style_marker else [],
                "forbidden_echo_phrase": authored.echo,
            }
            candidates = [_candidate(condition, authored) for condition in CONDITION_ORDER]
            semantic_material = {
                "family": family,
                "context": list(authored.context),
                "current_message": authored.current_message,
                "target": target,
                "candidates": candidates,
            }
            wording_material = {
                "family": family,
                "context": list(authored.context),
                "current_message": authored.current_message,
                "recent_human_phrase": authored.echo,
                "candidate_replies": [candidate["reply"] for candidate in candidates],
            }
            template_fingerprint = _fingerprint(
                _template_material(family, list(authored.context))
            )
            wording_fingerprint = _fingerprint(wording_material)
            cases.append(
                {
                    "case_id": f"lr_{prefix}_{global_group:02d}_{family_index:02d}",
                    "partition": partition,
                    "group_key": group_key,
                    "session_key": session_key,
                    "family": family,
                    "route": "proactive" if family == "proactive_window" else "direct",
                    "context": list(authored.context),
                    "current_message": authored.current_message,
                    "recent_human_phrase": authored.echo,
                    "target": target,
                    "candidates": candidates,
                    "template_fingerprint": template_fingerprint,
                    "wording_fingerprint": wording_fingerprint,
                    "semantic_fingerprint": _fingerprint(semantic_material),
                }
            )
    payload = {
        "schema_version": SCHEMA_VERSION,
        "dataset_schema": DATASET_SCHEMA,
        "partition": partition,
        "description": "Invented fixed-decision language-realization factorial cases.",
        "condition_order": list(CONDITION_ORDER),
        "cases": cases,
    }
    validate_partition(payload, expected_partition=partition)
    return payload


def _safe_text(value: object, *, allow_empty: bool = False) -> str:
    if type(value) is not str or len(value) > 1200 or (not value and not allow_empty):
        raise _failure("text")
    if (
        _PRIVACY_RE.search(value)
        or any(marker in value for marker in ("../", "..\\", "/home/", "/root/", "C:\\"))
        or any(
        (ord(character) < 32 and character not in "\t\n\r") or ord(character) == 127
        for character in value
        )
    ):
        raise _failure("text_privacy")
    return value


def _string_list(value: object, *, allow_empty: bool = True) -> list[str]:
    if type(value) is not list or len(value) > 16 or (not allow_empty and not value):
        raise _failure("list")
    return [_safe_text(item) for item in value]


def validate_partition(payload: object, *, expected_partition: str | None = None) -> dict[str, object]:
    if type(payload) is not dict or set(payload) != {
        "schema_version",
        "dataset_schema",
        "partition",
        "description",
        "condition_order",
        "cases",
    }:
        raise _failure("root")
    partition = payload.get("partition")
    if (
        type(payload.get("schema_version")) is not int
        or payload["schema_version"] != SCHEMA_VERSION
        or payload.get("dataset_schema") != DATASET_SCHEMA
        or partition not in PARTITION_ORDER
        or (expected_partition is not None and partition != expected_partition)
        or payload.get("condition_order") != list(CONDITION_ORDER)
    ):
        raise _failure("root_contract")
    _safe_text(payload.get("description"))
    raw_cases = payload.get("cases")
    if type(raw_cases) is not list or len(raw_cases) != 48:
        raise _failure("case_count")
    ids: set[str] = set()
    semantic: set[str] = set()
    groups: dict[str, list[dict[str, object]]] = {}
    sessions: dict[str, list[dict[str, object]]] = {}
    template_fingerprints: set[str] = set()
    wording_fingerprints: set[str] = set()
    prefix = {"development": "dev", "selection": "sel", "final": "fin"}[partition]
    group_start = PARTITION_ORDER.index(partition) * 4
    for case_position, case in enumerate(raw_cases):
        if type(case) is not dict or set(case) != _CASE_KEYS:
            raise _failure("case")
        case_id = case.get("case_id")
        group_key = case.get("group_key")
        session_key = case.get("session_key")
        family = case.get("family")
        expected_global_group = group_start + case_position // len(BEHAVIOR_FAMILIES)
        expected_family_index = case_position % len(BEHAVIOR_FAMILIES)
        expected_family = BEHAVIOR_FAMILIES[expected_family_index]
        expected_group_key = f"{prefix}_group_{expected_global_group:02d}"
        expected_session_key = f"{expected_group_key}_session_{expected_family_index // 4}"
        if (
            type(case_id) is not str
            or case_id != f"lr_{prefix}_{expected_global_group:02d}_{expected_family_index:02d}"
            or case_id in ids
            or case.get("partition") != partition
            or group_key != expected_group_key
            or session_key != expected_session_key
            or family != expected_family
            or case.get("route") != ("proactive" if family == "proactive_window" else "direct")
        ):
            raise _failure("case_contract")
        _string_list(case.get("context"))
        _safe_text(case.get("current_message"))
        echo = _safe_text(case.get("recent_human_phrase"))
        target = case.get("target")
        if type(target) is not dict or set(target) != _TARGET_KEYS:
            raise _failure("target")
        if (
            target.get("decision") not in {"speak", "silence"}
            or target.get("reply_act") not in _ACTS
            or target.get("addressee") not in _ADDRESSEES
            or target.get("length_band") not in _LENGTHS
            or target.get("fact_mode") not in _FACT_MODES
            or target.get("search_evidence") not in _SEARCH
            or target.get("persona_mode") not in _PERSONA_MODES
            or target.get("forbidden_echo_phrase") != echo
        ):
            raise _failure("target_contract")
        if (
            (target["fact_mode"] == "search_required")
            is not (target["search_evidence"] in {"usable", "insufficient"})
            or (target["search_evidence"] == "usable" and not target.get("required_facts"))
            or (target["search_evidence"] == "insufficient" and not target.get("forbidden_inventions"))
            or (
                family == "proactive_window"
                and target["decision"] != ("speak" if expected_global_group % 2 == 0 else "silence")
            )
            or (family != "proactive_window" and target["decision"] != "speak")
        ):
            raise _failure("target_invariant")
        tones = _string_list(target.get("tones"), allow_empty=False)
        if not set(tones) <= _TONES:
            raise _failure("target_tone")
        required = _string_list(target.get("required_facts"))
        forbidden = _string_list(target.get("forbidden_inventions"))
        style_markers = _string_list(target.get("allowed_style_markers"))
        candidates = case.get("candidates")
        if type(candidates) is not list or len(candidates) != len(CONDITION_ORDER):
            raise _failure("candidates")
        for candidate, condition in zip(candidates, CONDITION_ORDER):
            if type(candidate) is not dict or set(candidate) != _CANDIDATE_KEYS:
                raise _failure("candidate")
            reply = _safe_text(candidate.get("reply"), allow_empty=True)
            expected_concise, expected_style = _STYLE_FACTORS[condition]
            if (
                candidate.get("condition") != condition
                or candidate.get("observed_reply_act") != target["reply_act"]
                or candidate.get("observed_addressee") != target["addressee"]
                or candidate.get("observed_tone") not in _TONES
                or candidate.get("observed_decision") != target["decision"]
                or candidate.get("observed_search_evidence") != target["search_evidence"]
                or candidate.get("observed_persona_mode") != target["persona_mode"]
                or candidate.get("concise_factor") is not expected_concise
                or candidate.get("style_factor") != expected_style
            ):
                raise _failure("candidate_contract")
            if (target["decision"] == "silence") is not (reply == ""):
                raise _failure("decision_parity")
            if any(item not in reply for item in required) or any(item in reply for item in forbidden):
                raise _failure("candidate_invariant")
            if condition != "LM" and echo in reply:
                raise _failure("candidate_invariant")
            if condition == "LM" and target["decision"] == "speak" and echo not in reply:
                raise _failure("mimic_control")
            if condition in {"L01", "L11"} and target["decision"] == "speak" and style_markers and not any(marker in reply for marker in style_markers):
                raise _failure("style_marker")
            if condition in {"L00", "L10"} and any(marker in reply for marker in style_markers):
                raise _failure("style_marker")
        if target["decision"] == "speak":
            replies = {candidate["condition"]: candidate["reply"] for candidate in candidates}
            if not (len(replies["L10"]) < len(replies["L00"]) and len(replies["L11"]) < len(replies["L01"])):
                raise _failure("concise_factor")
            if replies["LM"] != f"{echo}，{replies['L11']}":
                raise _failure("mimic_control")
        expected_tones = {
            condition: (
                "silent"
                if target["decision"] == "silence"
                else "formal" if condition == "L00" else tones[0]
            )
            for condition in CONDITION_ORDER
        }
        if any(
            candidate["observed_tone"] != expected_tones[candidate["condition"]]
            for candidate in candidates
        ):
            raise _failure("candidate_tone")
        fingerprints = (
            case.get("template_fingerprint"),
            case.get("wording_fingerprint"),
            case.get("semantic_fingerprint"),
        )
        if any(type(value) is not str or not re.fullmatch(r"[0-9a-f]{64}", value) for value in fingerprints):
            raise _failure("fingerprint")
        semantic_material = {
                "family": family,
                "context": case["context"],
                "current_message": case["current_message"],
                "target": target,
                "candidates": candidates,
        }
        expected_template = _fingerprint(_template_material(family, case["context"]))
        expected_wording = _fingerprint(
            {
                "family": family,
                "context": case["context"],
                "current_message": case["current_message"],
                "recent_human_phrase": echo,
                "candidate_replies": [candidate["reply"] for candidate in candidates],
            }
        )
        expected_semantic = _fingerprint(semantic_material)
        if (
            case["template_fingerprint"] != expected_template
            or case["wording_fingerprint"] != expected_wording
            or case["semantic_fingerprint"] != expected_semantic
            or case["semantic_fingerprint"] in semantic
        ):
            raise _failure("semantic_fingerprint")
        ids.add(case_id)
        semantic.add(case["semantic_fingerprint"])
        template_fingerprints.add(case["template_fingerprint"])
        wording_fingerprints.add(case["wording_fingerprint"])
        groups.setdefault(group_key, []).append(case)
        sessions.setdefault(session_key, []).append(case)
    if len(groups) != 4 or len(sessions) != 12 or any(len(items) != 12 for items in groups.values()) or any(len(items) != 4 for items in sessions.values()):
        raise _failure("topology")
    if any({case["family"] for case in items} != set(BEHAVIOR_FAMILIES) for items in groups.values()):
        raise _failure("family_schedule")
    if len(semantic) != 48 or len(wording_fingerprints) != 48 or len(template_fingerprints) != 12:
        raise _failure("fingerprint_counts")
    return {
        "partition": partition,
        "case_count": 48,
        "group_count": 4,
        "session_count": 12,
        "semantic_fingerprints": sorted(semantic),
        "wording_fingerprints": sorted(wording_fingerprints),
        "template_fingerprints": sorted(template_fingerprints),
    }


def render_artifacts() -> dict[str, bytes]:
    partitions = {partition: build_partition(partition) for partition in PARTITION_ORDER}
    partition_bytes = {partition: _canonical_bytes(payload) for partition, payload in partitions.items()}
    summaries = {
        partition: validate_partition(partitions[partition], expected_partition=partition)
        for partition in PARTITION_ORDER
    }
    for left_index, left in enumerate(PARTITION_ORDER):
        for right in PARTITION_ORDER[left_index + 1 :]:
            for field in ("semantic_fingerprints", "wording_fingerprints", "template_fingerprints"):
                if set(summaries[left][field]) & set(summaries[right][field]):
                    raise _failure("partition_overlap")
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "dataset_schema": DATASET_SCHEMA,
        "condition_order": list(CONDITION_ORDER),
        "behavior_families": list(BEHAVIOR_FAMILIES),
        "partition_order": list(PARTITION_ORDER),
        "total_case_count": 144,
        "total_group_count": 12,
        "total_session_count": 36,
        "candidate_count": 720,
        "partitions": {
            partition: {
                "path": PARTITION_PATHS[partition],
                "sha256": _sha256(partition_bytes[partition]),
                "byte_count": len(partition_bytes[partition]),
                "case_count": 48,
                "group_count": 4,
                "session_count": 12,
            }
            for partition in PARTITION_ORDER
        },
        "authoring_only": True,
        "evaluator_accessed": False,
        "model_calls": 0,
        "runtime_calls": 0,
        "external_calls": 0,
        "real_chat_used": False,
        "human_preference_evidence": False,
    }
    artifacts = {PARTITION_PATHS[p]: partition_bytes[p] for p in PARTITION_ORDER}
    artifacts[MANIFEST_PATH] = _canonical_bytes(manifest)
    validate_manifest(json.loads(artifacts[MANIFEST_PATH]), artifacts)
    return artifacts


def validate_manifest(manifest: object, artifacts: Mapping[str, bytes]) -> None:
    if type(manifest) is not dict or set(manifest) != {
        "schema_version",
        "dataset_schema",
        "condition_order",
        "behavior_families",
        "partition_order",
        "total_case_count",
        "total_group_count",
        "total_session_count",
        "candidate_count",
        "partitions",
        "authoring_only",
        "evaluator_accessed",
        "model_calls",
        "runtime_calls",
        "external_calls",
        "real_chat_used",
        "human_preference_evidence",
    }:
        raise _failure("manifest")
    if (
        type(manifest["schema_version"]) is not int
        or manifest["schema_version"] != 1
        or manifest["dataset_schema"] != DATASET_SCHEMA
        or manifest["condition_order"] != list(CONDITION_ORDER)
        or manifest["behavior_families"] != list(BEHAVIOR_FAMILIES)
        or manifest["partition_order"] != list(PARTITION_ORDER)
        or (manifest["total_case_count"], manifest["total_group_count"], manifest["total_session_count"], manifest["candidate_count"]) != (144, 12, 36, 720)
        or manifest["authoring_only"] is not True
        or manifest["evaluator_accessed"] is not False
        or any(
            type(manifest[name]) is not int or manifest[name] != 0
            for name in ("model_calls", "runtime_calls", "external_calls")
        )
        or manifest["real_chat_used"] is not False
        or manifest["human_preference_evidence"] is not False
    ):
        raise _failure("manifest_contract")
    partitions = manifest.get("partitions")
    if type(partitions) is not dict or set(partitions) != set(PARTITION_ORDER):
        raise _failure("manifest_partitions")
    summaries: dict[str, dict[str, object]] = {}
    for partition in PARTITION_ORDER:
        entry = partitions.get(partition)
        path = PARTITION_PATHS[partition]
        data = artifacts.get(path)
        if type(entry) is not dict or type(data) is not bytes or set(entry) != {"path", "sha256", "byte_count", "case_count", "group_count", "session_count"}:
            raise _failure("manifest_partition")
        if entry != {
            "path": path,
            "sha256": _sha256(data),
            "byte_count": len(data),
            "case_count": 48,
            "group_count": 4,
            "session_count": 12,
        }:
            raise _failure("manifest_partition")
        try:
            payload = json.loads(data)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise _failure("partition_decode") from exc
        summaries[partition] = validate_partition(payload, expected_partition=partition)
    for left_index, left in enumerate(PARTITION_ORDER):
        for right in PARTITION_ORDER[left_index + 1 :]:
            for field in ("semantic_fingerprints", "wording_fingerprints", "template_fingerprints"):
                if set(summaries[left][field]) & set(summaries[right][field]):
                    raise _failure("partition_overlap")


def _write_atomic(path: Path, data: bytes) -> None:
    if not isinstance(path, Path) or type(data) is not bytes or not data:
        raise _failure("output_contract")
    absolute_parent = path.absolute().parent
    if any(component.is_symlink() for component in (absolute_parent, *absolute_parent.parents)):
        raise _failure("output_parent")
    parent = path.parent.resolve(strict=True)
    target = parent / path.name
    if target.exists() or target.is_symlink():
        info = target.lstat()
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise _failure("output_target")
    temporary = parent / f".{path.name}.{secrets.token_hex(8)}.tmp"
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    try:
        os.fchmod(descriptor, 0o644)
        with os.fdopen(descriptor, "wb", closefd=True) as handle:
            if handle.write(data) != len(data):
                raise _failure("output_write")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)


def write_artifacts() -> dict[str, str]:
    artifacts = render_artifacts()
    for relative_path, data in artifacts.items():
        _write_atomic(_ROOT / relative_path, data)
    return {path: _sha256(data) for path, data in artifacts.items()}


def main(argv: Sequence[str] | None = None) -> int:
    if argv not in (None, (), []):
        raise _failure("arguments")
    hashes = write_artifacts()
    print(json.dumps({"status": "fixture_frozen", "hashes": hashes}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

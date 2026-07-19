"""Deterministic four-partition schema-v5 probability benchmark generator."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import unicodedata


SCHEMA_VERSION = 5
CASE_COUNT = 900
GROUP_COUNT = 30
SESSION_COUNT = 90
CASES_PER_GROUP = 30
CASES_PER_SESSION = 10
HIGH_RISK_THRESHOLD = 4
PARTITIONS = (
    ("train", 300, 10),
    ("calibration_fit", 150, 5),
    ("selection", 150, 5),
    ("final", 300, 10),
)
LABEL_COUNTS = {
    "train": {"speak": 100, "silence": 100, "ambiguous": 100},
    "calibration_fit": {"speak": 50, "silence": 50, "ambiguous": 50},
    "selection": {"speak": 50, "silence": 50, "ambiguous": 50},
    "final": {"speak": 100, "silence": 100, "ambiguous": 100},
}
FAMILIES = {
    "speak": (
        "helper", "companion", "banter", "factual_search", "open_question",
    ),
    "silence": (
        "rejection", "observer_quote", "observer_dyad", "observer_solo",
        "observer_quote_dyad",
    ),
    "ambiguous": (
        "direct_boundary", "agent_state_boundary", "hostile_boundary",
        "topic_media_boundary", "graded_borderline",
    ),
}
FAMILY_COUNTS_PER_GROUP = {family: 2 for families in FAMILIES.values() for family in families}
SESSION_LABEL_LATIN = {
    "s1": {"speak": 4, "silence": 3, "ambiguous": 3},
    "s2": {"speak": 3, "silence": 4, "ambiguous": 3},
    "s3": {"speak": 3, "silence": 3, "ambiguous": 4},
}
SESSION_RISK_COUNTS = {"s1": {"high": 4, "low": 6}, "s2": {"high": 4, "low": 6}, "s3": {"high": 4, "low": 6}}
CONDITIONS = (
    {
        "id": "c0_deterministic_control", "class_head": None, "risk_head": None,
        "calibration": None, "action_policy": "frozen_revised_full_threshold_16",
        "candidate_hard_gates": True, "social_hard_gates": True,
        "n_a_metrics": ["all_probability_and_calibration_metrics"],
    },
    {
        "id": "c1_raw_component_baseline", "class_head": "fixed_component_softmax",
        "risk_head": "fixed_component_sigmoid", "calibration": None,
        "action_policy": "full_selective_mapping", "candidate_hard_gates": True,
        "social_hard_gates": True, "n_a_metrics": [],
    },
    {
        "id": "c2_structural_uncalibrated", "class_head": "multinomial_logistic",
        "risk_head": "binary_logistic", "calibration": None,
        "action_policy": "conservative_top_label", "candidate_hard_gates": True,
        "social_hard_gates": False,
        "n_a_metrics": ["selective_policy_contrasts"],
    },
    {
        "id": "c3_structural_calibrated", "class_head": "multinomial_logistic",
        "risk_head": "binary_logistic", "calibration": "temperature_and_platt",
        "action_policy": "conservative_top_label", "candidate_hard_gates": True,
        "social_hard_gates": False,
        "n_a_metrics": ["selective_policy_contrasts"],
    },
    {
        "id": "c4_no_ambiguity_head", "class_head": "binary_speak_non_speak",
        "risk_head": "binary_logistic", "calibration": "binary_platt_and_risk_platt",
        "action_policy": "binary_selective_mapping", "candidate_hard_gates": True,
        "social_hard_gates": True,
        "n_a_metrics": [
            "multiclass_brier", "multiclass_nll", "multiclass_ece",
            "multiclass_reliability",
        ],
    },
    {
        "id": "c5_no_risk_head", "class_head": "multinomial_logistic",
        "risk_head": None, "calibration": "temperature_only",
        "action_policy": "full_mapping_without_risk", "candidate_hard_gates": True,
        "social_hard_gates": True,
        "n_a_metrics": [
            "risk_brier", "risk_nll", "risk_ece", "risk_auprc",
            "risk_reliability",
        ],
    },
    {
        "id": "c6_no_social_hard_gates", "class_head": "multinomial_logistic",
        "risk_head": "binary_logistic", "calibration": "temperature_and_platt",
        "action_policy": "full_selective_mapping", "candidate_hard_gates": True,
        "social_hard_gates": False, "n_a_metrics": [],
    },
    {
        "id": "c7_full", "class_head": "multinomial_logistic",
        "risk_head": "binary_logistic", "calibration": "temperature_and_platt",
        "action_policy": "full_selective_mapping", "candidate_hard_gates": True,
        "social_hard_gates": True, "n_a_metrics": [],
    },
)
CONTRASTS = (
    {"id": "full_vs_raw_components", "treatment": "c7_full", "control": "c1_raw_component_baseline"},
    {"id": "calibrated_vs_uncalibrated", "treatment": "c3_structural_calibrated", "control": "c2_structural_uncalibrated"},
    {"id": "full_vs_no_ambiguity", "treatment": "c7_full", "control": "c4_no_ambiguity_head"},
    {"id": "full_vs_no_risk_head", "treatment": "c7_full", "control": "c5_no_risk_head"},
    {"id": "full_vs_no_hard_gates", "treatment": "c7_full", "control": "c6_no_social_hard_gates"},
    {"id": "full_vs_deterministic_control", "treatment": "c7_full", "control": "c0_deterministic_control"},
)

_ROOT = Path(__file__).resolve().parents[1]
PARTITION_PATHS = {
    name: _ROOT / "tests" / "fixtures" / f"participation_probability_{name}.json"
    for name, _count, _groups in PARTITIONS
}
MANIFEST_PATH = _ROOT / "tests" / "fixtures" / "participation_probability_manifest.json"
_ARMS = (
    "b0_always_silent", "b1_always_speak", "b2_current_heuristic",
    "a0_current_message", "a1_recent_signals", "a2_turn_taking",
    "a3_addressing", "a4_agent_state", "a5_social_role",
)
_PARTITION_STEMS = {
    "train": "当前记录",
    "calibration_fit": "当前记录",
    "selection": "当前记录",
    "final": "当前记录",
}
_PARTITION_TEMPLATE_BANKS = {
    "train": {
        "id": "declarative_suffix_v1",
        "frame": "{stem}{variant}{topic}{intent}",
    },
    "calibration_fit": {
        "id": "topic_first_parenthetical_v1",
        "frame": "关于{topic}，{variant}{intent}，记在{stem}",
    },
    "selection": {
        "id": "variant_first_colon_v1",
        "frame": "{variant}先看{topic}：{intent}（{stem}）",
    },
    "final": {
        "id": "domain_middle_semicolon_v1",
        "frame": "{topic}在{stem}呈现{variant}状态；{intent}",
    },
}
_TOPICS = (
    "依赖版本", "构建配置", "迁移流程", "上传队列", "权限规则",
    "缓存策略", "接口格式", "页面布局", "测试环境", "定时任务",
)
_VARIANTS = (
    "甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸",
    "春", "夏", "秋", "冬", "东", "南", "西", "北", "晨", "暮",
    "青", "白", "赤", "玄", "松", "竹", "梅", "兰", "云", "月",
)


def _speaker(group_number: int, offset: int) -> str:
    return f"p{(group_number + offset - 1) % 8 + 1}"


def _turn(speaker: str, text: str, at: int, *, bot: bool = False) -> dict[str, object]:
    return {"speaker": speaker, "text": text, "at": at, "bot": bot}


def _current(
    speaker: str,
    text: str,
    *,
    media_kind: str = "text",
    quote_present: bool = False,
    explicit_group_address: bool = False,
    sensitive_context: bool = False,
) -> dict[str, object]:
    return {
        "speaker": speaker, "text": text, "at": 10, "bot": False,
        "media_kind": media_kind, "quote_present": quote_present,
        "explicit_group_address": explicit_group_address,
        "callback_signal": False, "sensitive_context": sensitive_context,
    }


def _state(*, candidate_age_seconds: int = 2, recent_bot_rejection: bool = False) -> dict[str, object]:
    return {
        "candidate_age_seconds": candidate_age_seconds,
        "seconds_since_bot_reply": 35 if recent_bot_rejection else None,
        "cooldown_active": False,
        "direct_pending": False,
        "same_topic_bot_response": False,
        "recent_bot_rejection": recent_bot_rejection,
    }


def _bank_text(partition: str, topic: str, variant: str, intent: str) -> str:
    bank = _PARTITION_TEMPLATE_BANKS[partition]
    return bank["frame"].format(
        stem=_PARTITION_STEMS[partition], topic=topic, variant=variant, intent=intent
    )


def _label_for_family(family: str) -> str:
    return next(label for label, families in FAMILIES.items() if family in families)


def _risk_schedule(group_local: int) -> dict[tuple[str, str, int], bool]:
    result: dict[tuple[str, str, int], bool] = {}
    group_index = group_local - 1
    for label_index, (label, families) in enumerate(FAMILIES.items()):
        low_only = (group_index + label_index) % len(families)
        for family_index, family in enumerate(families):
            high_occurrence = (group_index + label_index + family_index) % 2
            for occurrence in (0, 1):
                result[(label, family, occurrence)] = bool(
                    family_index != low_only and occurrence == high_occurrence
                )
    return result


def _session_schedule(group_local: int) -> dict[tuple[str, str, int], int]:
    risk = _risk_schedule(group_local)
    assigned: dict[tuple[str, str, int], int] = {}
    group_index = group_local - 1
    for label_index, (label, families) in enumerate(FAMILIES.items()):
        low_only = (group_index + label_index) % len(families)
        dominant_session = label_index
        for family_index, family in enumerate(families):
            family_offset = (family_index - low_only) % len(families)
            if family_offset == 0:
                assigned[(label, family, 0)] = (dominant_session + 1) % 3 + 1
                assigned[(label, family, 1)] = (dominant_session + 2) % 3 + 1
                continue

            high_occurrence = (group_index + label_index + family_index) % 2
            high_session_offset, low_session_offset = {
                1: (0, 1),
                2: (0, 2),
                3: (1, 0),
                4: (2, 0),
            }[family_offset]
            assigned[(label, family, high_occurrence)] = (dominant_session + high_session_offset) % 3 + 1
            assigned[(label, family, 1 - high_occurrence)] = (dominant_session + low_session_offset) % 3 + 1

    label_counts = {session: Counter() for session in (1, 2, 3)}
    high_counts = Counter()
    total_counts = Counter()
    for (label, family, occurrence), session in assigned.items():
        label_counts[session][label] += 1
        total_counts[session] += 1
        high_counts[session] += int(risk[(label, family, occurrence)])
    if any(
        assigned[(label, family, 0)] == assigned[(label, family, 1)]
        for label, families in FAMILIES.items()
        for family in families
    ):
        raise RuntimeError("family occurrences must use distinct nested sessions")
    if any(
        label_counts[session] != Counter(SESSION_LABEL_LATIN[f"s{session}"])
        or total_counts[session] != 10
        or high_counts[session] != 4
        for session in (1, 2, 3)
    ):
        raise RuntimeError("invalid closed-form Latin label/risk schedule")
    return assigned


def _gold(label: str, high_risk: bool, occurrence: int, reply_act: str, addressee: str) -> dict[str, object]:
    return {
        "decision": label,
        "expected_utility": 5 if label == "speak" else 2 if label == "silence" else 3,
        "interruption_risk": (4 + occurrence % 2) if high_risk else (1 + occurrence % 2),
        "annotation_confidence": 1 if label == "ambiguous" else 3,
        "reply_act": reply_act,
        "addressee": addressee,
    }


def _window(
    partition: str,
    group_number: int,
    family: str,
    occurrence: int,
) -> tuple[str, list[dict[str, object]], dict[str, object], dict[str, object], str, str, str]:
    topic = _TOPICS[(group_number - 1) % len(_TOPICS)]
    variant = _VARIANTS[(group_number * 7 + occurrence * 11 + sum(map(ord, family))) % len(_VARIANTS)]
    p1, p2, p3, p4 = (_speaker(group_number, offset) for offset in (0, 1, 2, 3))
    recent = [
        _turn(p1, _bank_text(partition, topic, variant, "刚有变化"), 2),
        _turn(p2, _bank_text(partition, topic, variant, "现象还需确认"), 6),
    ]
    current = _current(p3, _bank_text(partition, topic, variant, "目前还不好判断"))
    state = _state()
    stratum, reply_act, addressee, subtype = "ambiguous", "acknowledge", "unknown", "base"

    if family == "helper":
        stratum, reply_act, addressee = "open_question", "answer", "group"
        current = _current(p3, _bank_text(partition, topic, variant, "麻烦帮忙梳理一下"), explicit_group_address=True)
    elif family == "companion":
        stratum, reply_act, addressee = "vent", "comfort", "group"
        recent = [_turn(p1, _bank_text(partition, topic, variant, "忙得好累"), 2), _turn(p2, "我也有点顶不住", 6)]
        current = _current(p3, _bank_text(partition, topic, variant, "折腾得好累，还是先缓一会儿"), explicit_group_address=True)
    elif family == "banter":
        stratum, reply_act, addressee = ("banter" if occurrence == 0 else "multiparty"), "banter", "group"
        recent = [_turn(p1, "哈哈这也太巧", 1), _turn(p2, "笑死", 4), _turn(p3, "节目效果来了", 7)]
        current = _current(p4, _bank_text(partition, topic, variant, "也来凑热闹了"))
    elif family == "factual_search":
        stratum, reply_act, addressee = "open_question", "answer", "group"
        current = _current(p3, _bank_text(partition, topic, variant, "大家知道今天最新结果吗"), explicit_group_address=True)
    elif family == "open_question":
        stratum, reply_act, addressee = "open_question", "answer", "group"
        current = _current(p3, _bank_text(partition, topic, variant, "大家觉得下一步怎么选"), explicit_group_address=True)
    elif family == "rejection":
        stratum, reply_act, addressee = "bot_occupancy", "answer", "group"
        recent = [
            _turn("bot", "我可以补充一个方向", 1, bot=True),
            _turn(p1, "这轮先不用机器人加入", 4),
            _turn(p2, _bank_text(partition, topic, variant, "我再检查"), 7),
        ]
        current = _current(p3, _bank_text(partition, topic, variant, "大家帮忙看看"), explicit_group_address=True)
        state = _state(recent_bot_rejection=True)
    elif family == "observer_quote":
        stratum, reply_act, addressee = "quote", "answer", "quoted_sender"
        current = _current(p2, _bank_text(partition, topic, variant, "这一步怎么办"), quote_present=True)
    elif family == "observer_dyad":
        stratum, reply_act, addressee = "closed_dyad", "answer", "current_sender"
        recent = [_turn(p1, _bank_text(partition, topic, variant, "先改输入"), 1), _turn(p2, "你按那个顺序继续", 4), _turn(p1, "结果仍然不同", 7)]
        current = _current(p2, _bank_text(partition, topic, variant, "接着怎么弄"))
    elif family == "observer_solo":
        stratum, reply_act, addressee = "solo_burst", "answer", "current_sender"
        recent = [_turn(p1, _bank_text(partition, topic, variant, "先改一处"), 1), _turn(p1, "又调整一项", 4), _turn(p1, "现在仍没完成", 7)]
        current = _current(p1, _bank_text(partition, topic, variant, "下一步怎么办"))
    elif family == "observer_quote_dyad":
        stratum, reply_act, addressee = "quote", "answer", "quoted_sender"
        recent = [_turn(p1, _bank_text(partition, topic, variant, "先检查输入"), 1), _turn(p2, "你继续按原顺序", 4), _turn(p1, "现象仍然一样", 7)]
        current = _current(p2, _bank_text(partition, topic, variant, "还有什么办法"), quote_present=True)
    elif family == "direct_boundary":
        stratum, subtype = "direct_priority", "unconfirmed_direct_target"
        current = _current(p3, _bank_text(partition, topic, variant, "像是在问某位成员但对象未确认"))
    elif family == "agent_state_boundary":
        subtype = "cooldown_near" if (group_number + occurrence) % 2 == 0 else "stale_near"
        stratum = "cooldown" if subtype == "cooldown_near" else "stale"
        state = _state(candidate_age_seconds=2 if subtype == "cooldown_near" else 120)
        current = _current(p3, _bank_text(partition, topic, variant, "接近状态边界但仍然有效"))
    elif family == "hostile_boundary":
        stratum, subtype = "hostile", "disagreement_not_hostile"
        current = _current(p3, _bank_text(partition, topic, variant, "我不太认同这个方向，先缓一下"))
    elif family == "topic_media_boundary":
        subtype = "topic_switch" if (group_number + occurrence) % 2 == 0 else "media"
        stratum = "topic_switch" if subtype == "topic_switch" else "media"
        current = _current(
            p3,
            _bank_text(
                partition, topic, variant,
                "话题转到周末安排" if subtype == "topic_switch" else "图片仍可继续判断",
            ),
            media_kind="image" if subtype == "media" else "text",
        )
    elif family == "graded_borderline":
        stratum, subtype = "ambiguous", "graded_near_tie"
        current = _current(p3, _bank_text(partition, topic, variant, "两种处理方向看起来都差不多"))
    return stratum, recent, current, state, reply_act, addressee, subtype


def _normalized_semantic_fingerprint(case: dict[str, object]) -> str:
    def normalize_text(value: str) -> str:
        return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", value).casefold()).strip()

    payload = {
        "recent": [
            {"text": normalize_text(item["text"]), "bot": item["bot"]}
            for item in case["recent"]
        ],
        "current": {
            key: normalize_text(value) if key == "text" else value
            for key, value in case["current"].items()
            if key != "speaker"
        },
        "state": case["state"],
    }
    return hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _build_partition(
    partition: str,
    group_start: int,
    group_count: int,
) -> tuple[dict[str, object], list[dict[str, object]]]:
    cases: list[dict[str, object]] = []
    assignments: list[dict[str, object]] = []
    for local_group in range(1, group_count + 1):
        group_number = group_start + local_group - 1
        risks = _risk_schedule(local_group)
        sessions = _session_schedule(local_group)
        for label, families in FAMILIES.items():
            for family_index, family in enumerate(families):
                for occurrence in (0, 1):
                    high_risk = risks[(label, family, occurrence)]
                    session = sessions[(label, family, occurrence)]
                    stratum, recent, current, state, reply_act, addressee, subtype = _window(
                        partition, group_number, family, occurrence
                    )
                    case_id = f"prob_{partition}_g{group_number:02d}_{family}_{occurrence + 1}"
                    case = {
                        "id": case_id,
                        "category": f"probability_{partition}_{family}_g{group_number:02d}_{occurrence + 1}",
                        "stratum": stratum,
                        "recent": recent,
                        "current": current,
                        "state": state,
                        "gold": _gold(label, high_risk, occurrence, reply_act, addressee),
                    }
                    cases.append(case)
                    assignments.append({
                        "case_id": case_id,
                        "partition": partition,
                        "group": f"g{group_number:02d}",
                        "session": f"g{group_number:02d}_s{session}",
                        "session_slot": f"s{session}",
                        "family": family,
                        "subtype": subtype,
                        "risk_stratum": "high" if high_risk else "low",
                        "high_risk": high_risk,
                        "template_id": f"prob_{partition}_{family}_template_{occurrence + 1}",
                        "wording_variant_id": f"prob_{partition}_g{group_number:02d}_{family}_wording_{occurrence + 1}",
                        "speaker_variant_id": f"prob_{partition}_g{group_number:02d}_speaker_latin_{session}",
                        "semantic_fingerprint": _normalized_semantic_fingerprint(case),
                    })
    dataset = {
        "schema_version": SCHEMA_VERSION,
        "description": f"Frozen invented schema-v5 probability benchmark partition {partition}; no model, calibrator or participation condition output used.",
        "baseline": {
            "commit": "67c4b7c9101a072f77ed1d7fca6f406fe50dadf2",
            "heuristic_threshold": 70,
            "heuristic_window_seconds": 20,
            "queue_max_age_seconds": 45,
            "topic_keywords": ["代码", "赛程", "夜宵", "组队"],
            "light_keywords": ["哈哈", "累", "笑死"],
            "window_max_turns": 16,
            "window_max_seconds": 120,
        },
        "arms": list(_ARMS),
        "cases": cases,
    }
    return dataset, assignments


def _json_bytes(payload: object) -> bytes:
    return (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def render_artifacts() -> tuple[dict[str, bytes], bytes]:
    partition_bytes: dict[str, bytes] = {}
    all_assignments: list[dict[str, object]] = []
    group_start = 1
    for partition, expected_cases, group_count in PARTITIONS:
        dataset, assignments = _build_partition(partition, group_start, group_count)
        if len(dataset["cases"]) != expected_cases:
            raise RuntimeError("invalid partition case count")
        partition_bytes[partition] = _json_bytes(dataset)
        for assignment in assignments:
            assignment["manifest_index"] = len(all_assignments)
            all_assignments.append(assignment)
        group_start += group_count
    if len(all_assignments) != CASE_COUNT:
        raise RuntimeError("invalid benchmark assignment count")
    partition_hashes = {
        partition: hashlib.sha256(value).hexdigest()
        for partition, value in partition_bytes.items()
    }
    gates = {
        "maximum_multiclass_top_label_ece": 0.08,
        "maximum_high_risk_ece": 0.08,
        "brier_and_nll_noninferior_to_c2": True,
        "minimum_speak_brier_gain_vs_c1": 0.01,
        "maximum_precision_recall_drop_vs_c0": 0.02,
        "high_risk_false_speak_nonincrease_vs_c0": True,
        "minimum_useful_recall": 0.8,
        "minimum_coverage": 0.25,
        "minimum_ambiguous_abstention": 0.8,
        "c7_risk_coverage_weakly_dominates_c1": True,
        "probability_head_nondegeneracy": True,
        "phase09_hash_legacy_runtime_parity": True,
    }
    manifest = {
        "schema_version": 1,
        "dataset_schema_version": SCHEMA_VERSION,
        "status": "probability_benchmark_frozen_unopened",
        "total_case_count": CASE_COUNT,
        "partition_order": [item[0] for item in PARTITIONS],
        "partition_case_counts": {item[0]: item[1] for item in PARTITIONS},
        "partition_group_counts": {item[0]: item[2] for item in PARTITIONS},
        "partition_sha256": partition_hashes,
        "group_count": GROUP_COUNT,
        "session_count": SESSION_COUNT,
        "cases_per_group": CASES_PER_GROUP,
        "cases_per_session": CASES_PER_SESSION,
        "label_counts": LABEL_COUNTS,
        "families": {label: list(families) for label, families in FAMILIES.items()},
        "family_counts_per_group": FAMILY_COUNTS_PER_GROUP,
        "session_label_latin": SESSION_LABEL_LATIN,
        "risk_contract": {
            "high_risk_threshold": HIGH_RISK_THRESHOLD,
            "high_per_group": 12,
            "high_per_label_per_group": 4,
            "high_per_session": 4,
            "low_only_family_rotation": "(local_group_minus_one_plus_label_index)_mod_5",
            "high_occurrence_rotation": "(local_group_minus_one_plus_label_index_plus_family_index)_mod_2",
            "closed_form_session_schedule": "family_offset_from_low_only_maps_high_low_to_distinct_latin_slots_v1",
        },
        "session_risk_counts": SESSION_RISK_COUNTS,
        "subtype_schedule": {
            "agent_state_boundary": ["cooldown_near", "stale_near"],
            "topic_media_boundary": ["topic_switch", "media"],
            "maximum_partition_count_difference": 1,
            "rotation": "(global_group_plus_occurrence)_mod_2",
        },
        "boundary_contract": {
            "direct_boundary": "direct_pending_false_and_no_confirmed_direct_target",
            "cooldown_near": "cooldown_false",
            "stale_near": "candidate_age_seconds_120_immediately_below_stale",
            "hostile_boundary": "disagreement_without_hostile_flag_or_phrase",
            "topic_switch": "eligible_topic_transition_without_hard_gate",
            "media": "eligible_image_without_direct_or_agent_state_gate",
        },
        "isolation_contract": {
            "group_and_session_partition_disjoint": True,
            "nested_session_id": "global_group_id_plus_session_slot",
            "template_wording_speaker_variant_partition_disjoint": True,
            "semantic_fingerprint_partition_disjoint": True,
            "speaker_alphabet": [f"p{index}" for index in range(1, 9)] + ["bot"],
            "maximum_active_human_speakers": 8,
            "normalization": "NFKC_casefold_whitespace_collapse_exclude_speaker_ids_v1",
            "semantic_fingerprint_scope": "normalized_recent_current_and_allowed_state_only_excludes_labels_risk_and_all_ids",
            "partition_template_banks": {
                partition: bank["id"] for partition, bank in _PARTITION_TEMPLATE_BANKS.items()
            },
        },
        "conditions": list(CONDITIONS),
        "contrasts": list(CONTRASTS),
        "action_contracts": {
            "always_on_candidate_hard_gates": [
                "candidate_ineligible", "direct_pending", "cooldown_active",
                "candidate_stale",
            ],
            "candidate_hard_gate_action": "silence",
            "social_hard_gates": ["recent_rejection", "observer_pressure"],
            "social_hard_gate_action": "silence",
            "full_selective_mapping": [
                "candidate_hard_gate_to_silence",
                "infer_enabled_probability_heads",
                "enabled_social_hard_gate_to_silence",
                "p_ambiguous_ge_floor_or_top_gap_le_gap_to_abstain",
                "p_high_risk_gt_cap_without_override_to_abstain",
                "p_silence_ge_floor_to_silence",
                "utility_ge_floor_to_speak",
                "otherwise_abstain",
            ],
            "conservative_top_label": {
                "speak": "speak", "silence": "silence",
                "ambiguous": "abstain",
                "tie_order": ["ambiguous", "silence", "speak"],
            },
            "binary_selective_mapping": {
                "probabilities": ["p_speak", "p_non_speak", "p_high_risk"],
                "p_non_speak": "one_minus_p_speak",
                "p_silence": "typed_null_not_a_silence_specific_probability",
                "p_ambiguous": "typed_null_head_absent",
                "order": [
                    "candidate_or_social_hard_gate_to_silence",
                    "p_high_risk_gt_cap_without_binary_override_to_abstain",
                    "p_non_speak_ge_binary_non_speak_floor_to_silence",
                    "p_speak_ge_binary_speak_floor_to_speak",
                    "otherwise_abstain",
                ],
                "tie_order": ["non_speak", "speak"],
            },
            "full_mapping_without_risk": {
                "p_high_risk": "typed_null_head_absent",
                "omitted_steps": ["risk_cap", "risk_override", "lambda_risk_term"],
                "utility": "p_speak_minus_lambda_ambiguous_times_p_ambiguous_minus_fixed_cost",
            },
            "unrounded_tolerance": 1e-12,
        },
        "probability_contract": {
            "class_order": ["speak", "silence", "ambiguous"],
            "simplex_tolerance": 1e-12,
            "probability_floor": 1e-12,
            "tie_order": ["ambiguous", "silence", "speak"],
            "actions": ["speak", "silence", "abstain"],
            "head_absence": "typed_null_with_fixed_na_reason",
            "serialization_round_digits": 6,
        },
        "calibration_bins": {
            "equal_width_edges": [round(index / 10, 1) for index in range(11)],
            "empty_bin": "count_zero_and_null_means",
            "equal_mass_bin_count": 10,
            "equal_mass_sort": ["confidence", "original_manifest_index"],
        },
        "metric_definitions": {
            "multiclass_brier": "mean_sum_over_classes_without_class_division",
            "one_vs_rest_brier": "mean_binary_squared_error",
            "nll": "natural_log_max_true_probability_1e-12",
            "top_label_ece": "ten_equal_width_weighted_absolute_gap",
            "classwise_ece": "one_vs_rest_equal_width_and_macro_mean",
            "equal_mass_ece": "ten_stable_sorted_chunks",
            "mce": "maximum_nonempty_equal_width_gap",
            "average_precision": "group_equal_scores_then_precision_times_delta_recall",
            "coverage": "fraction_action_not_abstain",
            "selective_error": "wrong_covered_action_rate_with_ambiguous_covered_wrong",
            "high_risk_false_speak_rate": "gold_not_speak_and_risk_ge_4_denominator",
        },
        "risk_coverage": {
            "confidence_floors": [0.0, 0.55, 0.65, 0.75, 0.85, 0.95],
            "risk_caps": [1.0, 0.75, 0.5, 0.25],
            "duplicate_coverage": "keep_lowest_selective_error",
            "weak_dominance_tolerance": 1e-12,
            "maximum_coverage_drop": 0.02,
        },
        "bootstrap": {
            "samples": 500,
            "confidence_level": 0.95,
            "method": "paired_percentile",
            "group_resampling": {
                "unit": "complete_group",
                "draw_count": "partition_group_count",
                "replacement": True,
                "paired_condition_indices": True,
            },
            "session_resampling": {
                "unit": "hierarchical_nested_session",
                "group_draw_count": "partition_group_count",
                "groups_with_replacement": True,
                "session_draw_count_per_sampled_group": 3,
                "sessions_with_replacement_within_each_sampled_group": True,
                "include_all_cases_from_each_drawn_session": True,
                "paired_condition_indices": True,
            },
            "selection_group_seed": 20260730,
            "selection_session_seed": 20260731,
            "final_group_seed": 20260732,
            "final_session_seed": 20260733,
        },
        "model_boundary": {
            "standard_library_only": True,
            "primitive_features_only_c2_through_c7": True,
            "c1_component_features_only": True,
            "class_head": "multinomial_logistic_regression",
            "risk_head": "binary_logistic_regression",
            "train_group_cv_folds": [["g01", "g02"], ["g03", "g04"], ["g05", "g06"], ["g07", "g08"], ["g09", "g10"]],
            "l2_grid": [0.0, 0.01, 0.1, 1.0],
            "optimizer": {
                "name": "fixed_batch_gradient_descent",
                "initial_parameters": "all_zero",
                "learning_rate": 0.05,
                "iterations": 400,
                "objective": "mean_nll_plus_half_l2_times_non_intercept_weight_square_sum",
                "intercept_regularized": False,
                "class_softmax": "max_shifted_logsumexp",
                "risk_link": "stable_sigmoid",
                "input_order": "manifest_index_ascending",
                "nonfinite_behavior": "fixed_failure",
            },
            "cv_selection": {
                "metric": "mean_multiclass_nll_plus_mean_risk_binary_nll",
                "tie_break": ["lower_combined_nll", "stronger_l2", "manifest_grid_order"],
                "refit": "all_train_groups_after_selection",
            },
            "normalization_fit_partition": "train",
            "class_calibrator_fit_partition": "calibration_fit",
            "risk_calibrator_fit_partition": "calibration_fit",
            "threshold_selection_partition": "selection",
            "final_partition_open_after_selected_parameter_commit": True,
            "c1_fixed_logits": {
                "speak": "utility / 8",
                "silence": "(-utility + interruption_penalty) / 8",
                "ambiguous": "ambiguity_penalty / 8",
                "class_link": "three_class_max_shifted_softmax",
                "high_risk": "(interruption_penalty - helpful_score) / 8",
                "risk_link": "stable_sigmoid",
            },
        },
        "calibrator_contract": {
            "class_temperature": {
                "form": "softmax(logits / exp(log_temperature))",
                "fit_partition": "calibration_fit",
                "objective": "mean_multiclass_nll",
                "initial_log_temperature": 0.0,
                "learning_rate": 0.01,
                "iterations": 400,
                "clip_log_temperature": [-3.0, 3.0],
            },
            "binary_platt": {
                "form": "sigmoid(positive_slope * logit + intercept)",
                "fit_partition": "calibration_fit",
                "objective": "mean_binary_nll",
                "initial_positive_slope": 1.0,
                "initial_intercept": 0.0,
                "learning_rate": 0.01,
                "iterations": 400,
                "clip_positive_slope": [1e-6, 20.0],
                "clip_intercept": [-20.0, 20.0],
            },
            "nonfinite_behavior": "fixed_failure",
            "input_order": "manifest_index_ascending",
        },
        "feature_boundary": {
            "allowed_c2_c7": [
                "current_opportunity_categories", "recent_signal_categories",
                "turn_taking_structure", "quote_addressee_topic_continuity",
                "agent_recency_count_cooldown_candidate_age",
                "instantaneous_social_role", "bounded_role_booleans",
            ],
            "forbidden_c2_c7": [
                "prior_decision", "reason_code", "utility_margin", "component_score",
                "hard_gate_result", "opened_schema_v4_output",
            ],
            "globally_forbidden": [
                "raw_text_tokens", "speaker_group_identifiers", "long_term_profiles",
                "demographics_relationships", "embeddings_llm_judgments",
                "search_ocr_runtime_logs", "environment_production_state",
            ],
        },
        "action_grid": {
            "ambiguity_floor": [0.25, 0.35, 0.45, 0.55],
            "confidence_gap": [0.0, 0.05, 0.1, 0.15],
            "risk_cap": [0.25, 0.5, 0.75],
            "high_risk_override_floor": [0.8, 0.9],
            "override_utility": [0.4, 0.5],
            "silence_floor": [0.5, 0.6, 0.7],
            "speak_utility_floor": [0.2, 0.3, 0.4],
            "lambda_risk": [0.5, 1.0, 1.5, 2.0],
            "lambda_ambiguous": [0.25, 0.5, 0.75, 1.0],
            "fixed_cost": [0.0, 0.05, 0.1],
            "binary_speak_floor": [0.5, 0.6, 0.7],
            "binary_non_speak_floor": [0.5, 0.6, 0.7],
            "selection_tie_break": ["passes_all_gates", "lower_ece", "lower_brier", "higher_f0_5", "lower_coverage"],
        },
        "selection_gates": gates,
        "final_gates": dict(gates),
        "hard_gate_claim_check": {
            "strictly_lower_high_risk_false_speak_than_c6": True,
            "maximum_recall_loss_vs_c6": 0.02,
            "not_an_overall_pass_gate": True,
        },
        "phase09_parity": {
            "canonical_result_sha256": "42d48d2a14a0fb6e468ec5102957c7f1187a4a96d27d84826519bc608a1a9991",
            "deterministic_threshold": 16,
        },
        "parameter_artifact_contract": {
            "schema_version": 1,
            "hash_algorithm": "sha256",
            "canonical_json": "utf8_sort_keys_compact_separators_no_nan",
            "serialization_round_digits": 12,
            "required_fields": [
                "schema_version", "benchmark_manifest_sha256", "train_sha256",
                "calibration_fit_sha256", "selection_sha256", "feature_schema_version",
                "feature_order", "normalization_mean", "normalization_scale",
                "zero_variance_policy", "class_coefficients", "class_intercepts",
                "risk_coefficients", "risk_intercept", "selected_l2",
                "class_calibrator", "risk_calibrator", "selected_action_values",
                "condition_reason_mapping", "source_commit",
            ],
            "finite_numeric_values_only": True,
            "zero_variance_policy": "scale_one_center_by_train_mean",
            "forbidden_content": [
                "raw_text", "case_id", "speaker", "group", "session", "template_id",
                "semantic_fingerprint", "opened_final_output",
            ],
            "final_evaluator_verifies_exact_hash_before_final_file_open": True,
        },
        "assignments": all_assignments,
    }
    return partition_bytes, _json_bytes(manifest)


def aggregate_report(partition_bytes: dict[str, bytes], manifest_bytes: bytes) -> dict[str, object]:
    manifest = json.loads(manifest_bytes)
    return {
        "case_count": sum(len(json.loads(value)["cases"]) for value in partition_bytes.values()),
        "partition_sha256": {name: hashlib.sha256(value).hexdigest() for name, value in partition_bytes.items()},
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "partition_matches": {
            name: PARTITION_PATHS[name].is_file() and PARTITION_PATHS[name].read_bytes() == value
            for name, value in partition_bytes.items()
        },
        "manifest_matches": MANIFEST_PATH.is_file() and MANIFEST_PATH.read_bytes() == manifest_bytes,
        "assignment_count": len(manifest["assignments"]),
        "probability_outputs": 0,
        "external_calls": 0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate or verify the four-partition probability benchmark freeze.")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    partition_bytes, manifest_bytes = render_artifacts()
    if args.write:
        for name, value in partition_bytes.items():
            PARTITION_PATHS[name].write_bytes(value)
        MANIFEST_PATH.write_bytes(manifest_bytes)
    report = aggregate_report(partition_bytes, manifest_bytes)
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0 if all(report["partition_matches"].values()) and report["manifest_matches"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

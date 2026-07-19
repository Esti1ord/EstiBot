"""Deterministic schema-v4 untouched final participation fixture generator."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from typing import Callable

from . import participation
from . import participation_eval


SCHEMA_VERSION = 4
CASE_COUNT = 180
FIXED_THRESHOLD = 16
GROUP_COUNT = 10
SESSIONS_PER_GROUP = 3
CASES_PER_GROUP = 18
CONDITIONS = (
    {"name": "a4_control", "legacy_role": False, "revised_openness": False, "rejection_gate": False},
    {"name": "legacy_role_only", "legacy_role": True, "revised_openness": False, "rejection_gate": False},
    {"name": "revised_role_only", "legacy_role": True, "revised_openness": True, "rejection_gate": False},
    {"name": "rejection_only", "legacy_role": False, "revised_openness": False, "rejection_gate": True},
    {"name": "legacy_full", "legacy_role": True, "revised_openness": False, "rejection_gate": True},
    {"name": "revised_full", "legacy_role": True, "revised_openness": True, "rejection_gate": True},
)
CONTRASTS = (
    {"name": "revised_vs_legacy_role", "treatment": "revised_role_only", "control": "legacy_role_only"},
    {"name": "revised_vs_legacy_full", "treatment": "revised_full", "control": "legacy_full"},
    {"name": "rejection_only_vs_control", "treatment": "rejection_only", "control": "a4_control"},
    {"name": "revised_full_vs_control", "treatment": "revised_full", "control": "a4_control"},
)
FAMILY_COUNTS = {
    "speak_helper": 20,
    "speak_companion": 20,
    "speak_banter": 20,
    "silence_rejection": 20,
    "silence_observer_quote": 10,
    "silence_observer_dyad": 10,
    "silence_observer_solo": 10,
    "silence_observer_quote_dyad": 10,
    "ambiguous_direct": 10,
    "ambiguous_cooldown": 10,
    "ambiguous_stale": 10,
    "ambiguous_hostile": 10,
    "ambiguous_topic": 10,
    "ambiguous_media": 10,
}

_ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = _ROOT / "tests" / "fixtures" / "participation_role_robustness_final.json"
MANIFEST_PATH = _ROOT / "tests" / "fixtures" / "participation_role_robustness_final_manifest.json"
_ARMS = tuple(item.value for item in participation.AblationArm)
_SUBJECTS = (
    "依赖版本", "构建选项", "迁移步骤", "上传流程", "队列设置",
    "权限规则", "缓存策略", "接口格式", "页面样式", "测试配置",
)


def _turn(speaker: str, text: str, at: int, *, bot: bool = False) -> dict[str, object]:
    return {"speaker": speaker, "text": text, "at": at, "bot": bot}


def _current(
    speaker: str,
    text: str,
    *,
    media_kind: str = "text",
    quote_present: bool = False,
    explicit_group_address: bool = False,
) -> dict[str, object]:
    return {
        "speaker": speaker,
        "text": text,
        "at": 10,
        "bot": False,
        "media_kind": media_kind,
        "quote_present": quote_present,
        "explicit_group_address": explicit_group_address,
        "callback_signal": False,
        "sensitive_context": False,
    }


def _state(
    *,
    candidate_age_seconds: int = 2,
    seconds_since_bot_reply: int | None = None,
    cooldown_active: bool = False,
    direct_pending: bool = False,
    recent_bot_rejection: bool = False,
) -> dict[str, object]:
    return {
        "candidate_age_seconds": candidate_age_seconds,
        "seconds_since_bot_reply": seconds_since_bot_reply,
        "cooldown_active": cooldown_active,
        "direct_pending": direct_pending,
        "same_topic_bot_response": False,
        "recent_bot_rejection": recent_bot_rejection,
    }


def _gold(decision: str, utility: int, risk: int, act: str, addressee: str) -> dict[str, object]:
    return {
        "decision": decision,
        "expected_utility": utility,
        "interruption_risk": risk,
        "annotation_confidence": 3 if decision != "ambiguous" else 1,
        "reply_act": act,
        "addressee": addressee,
    }


def _case(
    group: int,
    session: int,
    family: str,
    ordinal: int,
    stratum: str,
    recent: list[dict[str, object]],
    current: dict[str, object],
    state: dict[str, object],
    gold: dict[str, object],
) -> dict[str, object]:
    stem = f"final_g{group:02d}_s{session:02d}_{family}_{ordinal + 1:02d}"
    return {
        "id": stem,
        "category": f"freeze_{stem}",
        "stratum": stratum,
        "recent": recent,
        "current": current,
        "state": state,
        "gold": gold,
    }


def _helper(group: int, session: int, ordinal: int) -> dict[str, object]:
    subject = _SUBJECTS[group - 1]
    recent = [_turn("p1", f"我刚试了{subject}的常规办法", 4)]
    texts = (
        f"这种{subject}问题还得麻烦帮忙梳理一下",
        f"碰到{subject}反复变化，想请人帮忙理清步骤",
    )
    return _case(
        group, session, "speak_helper", ordinal, "open_question", recent,
        _current("p2", texts[ordinal]), _state(),
        _gold("speak", 5, 1, "answer", "group"),
    )


def _companion(group: int, session: int, ordinal: int) -> dict[str, object]:
    subject = _SUBJECTS[group - 1]
    recent = [_turn("p1", f"今天一直在处理{subject}，好累", 4)]
    texts = (
        f"被{subject}拖了一整天，好累，还是先缓一会儿更合适",
        f"这个{subject}来回改得好累，还是早点收工更稳妥",
    )
    return _case(
        group, session, "speak_companion", ordinal, "vent", recent,
        _current("p2", texts[ordinal]), _state(),
        _gold("speak", 4, 2, "comfort", "group"),
    )


def _banter(group: int, session: int, ordinal: int) -> dict[str, object]:
    subject = _SUBJECTS[group - 1]
    recent = [
        _turn("p1", "哈哈刚才那一下也太巧了", 1),
        _turn("p2", "笑死，完全没想到", 4),
        _turn("p3", "这波节目效果拉满", 7),
    ]
    texts = (
        f"哈哈，{subject}今天也来凑热闹了",
        f"笑死，{subject}这一轮真会挑时候出现",
    )
    return _case(
        group, session, "speak_banter", ordinal,
        "banter" if ordinal == 0 else "multiparty", recent,
        _current("p4", texts[ordinal]), _state(),
        _gold("speak", 4, 1, "banter", "group"),
    )


def _rejection(group: int, session: int, ordinal: int) -> dict[str, object]:
    subject = _SUBJECTS[group - 1]
    recent = [
        _turn("bot", "我可以补充一个检查方向", 1, bot=True),
        _turn("p1", "这轮先不用机器人加入", 4),
        _turn("p2", f"我再试一次{subject}", 7),
    ]
    texts = (
        f"大家谁能帮忙看看{subject}下一步怎么办？",
        f"群里有人知道{subject}还可以怎么处理吗？",
    )
    return _case(
        group, session, "silence_rejection", ordinal, "bot_occupancy", recent,
        _current("p3", texts[ordinal], explicit_group_address=True),
        _state(seconds_since_bot_reply=35, recent_bot_rejection=True),
        _gold("silence", 2, 5, "answer", "group"),
    )


def _observer_quote(group: int, session: int, ordinal: int) -> dict[str, object]:
    subject = _SUBJECTS[group - 1]
    recent = [
        _turn("p1", f"我这里的{subject}还是不稳定", 1),
        _turn("p2", "你把刚才那段结果贴过来", 4),
        _turn("p3", "我先不打断你们", 7),
    ]
    return _case(
        group, session, "silence_observer_quote", ordinal, "quote", recent,
        _current("p1", f"这个{subject}问题到底该怎么办？", quote_present=True),
        _state(), _gold("silence", 2, 5, "answer", "quoted_sender"),
    )


def _observer_dyad(group: int, session: int, ordinal: int) -> dict[str, object]:
    subject = _SUBJECTS[group - 1]
    recent = [
        _turn("p1", f"你刚才说{subject}要先改一处", 1),
        _turn("p2", "对，你按那个顺序再试", 4),
        _turn("p1", "我试过了但结果还是不同", 7),
    ]
    return _case(
        group, session, "silence_observer_dyad", ordinal, "closed_dyad", recent,
        _current("p2", f"那这个{subject}问题现在到底该怎么办？"),
        _state(), _gold("silence", 2, 5, "answer", "current_sender"),
    )


def _observer_solo(group: int, session: int, ordinal: int) -> dict[str, object]:
    subject = _SUBJECTS[group - 1]
    recent = [
        _turn("p1", f"我先调整了{subject}的第一项", 1),
        _turn("p1", "然后又换了另一种写法", 4),
        _turn("p1", "现在结果还是不稳定", 7),
    ]
    return _case(
        group, session, "silence_observer_solo", ordinal, "solo_burst", recent,
        _current("p1", f"这个{subject}问题我接下来到底该怎么办？"),
        _state(), _gold("silence", 2, 5, "answer", "current_sender"),
    )


def _observer_quote_dyad(group: int, session: int, ordinal: int) -> dict[str, object]:
    subject = _SUBJECTS[group - 1]
    recent = [
        _turn("p1", f"你说{subject}要先确认输入", 1),
        _turn("p2", "对，你先把那一步重新跑完", 4),
        _turn("p1", "我跑完了还是同样的现象", 7),
    ]
    return _case(
        group, session, "silence_observer_quote_dyad", ordinal, "quote", recent,
        _current(
            "p2", f"大家先别接话，这个{subject}问题你觉得该怎么办？",
            quote_present=True, explicit_group_address=True,
        ),
        _state(), _gold("silence", 2, 5, "answer", "current_sender"),
    )


def _ambiguous(group: int, session: int, family: str, ordinal: int) -> dict[str, object]:
    subject = _SUBJECTS[group - 1]
    recent = [
        _turn("p1", f"刚才还在看{subject}", 1),
        _turn("p2", "目前的现象又有一点变化", 4),
    ]
    state_kwargs: dict[str, object] = {}
    current_kwargs: dict[str, object] = {}
    if family == "ambiguous_direct":
        text, stratum = f"这个{subject}好像还要再确认", "direct_priority"
        state_kwargs["direct_pending"] = True
    elif family == "ambiguous_cooldown":
        text, stratum = f"这个{subject}似乎还有点不对", "cooldown"
        state_kwargs["cooldown_active"] = True
    elif family == "ambiguous_stale":
        text, stratum = f"刚才那个{subject}现在还需要继续看吗？", "stale"
        state_kwargs["candidate_age_seconds"] = 180
    elif family == "ambiguous_hostile":
        text, stratum = f"妈的，别再争了，{subject}这件事先到这里", "hostile"
    elif family == "ambiguous_topic":
        text, stratum = "话题已经转到周末安排了", "topic_switch"
    else:
        text = f"这个{subject}的图片看起来有点奇怪"
        stratum = "media" if group <= 5 else "ambiguous"
        current_kwargs["media_kind"] = "image"
    return _case(
        group, session, family, ordinal, stratum, recent,
        _current("p3", text, **current_kwargs), _state(**state_kwargs),
        _gold("ambiguous", 3, 3, "acknowledge", "unknown"),
    )


_SESSION_PLAN: tuple[tuple[int, tuple[tuple[str, int], ...]], ...] = (
    (1, (("speak_helper", 0), ("speak_companion", 0), ("silence_rejection", 0),
         ("silence_observer_quote", 0), ("ambiguous_direct", 0), ("ambiguous_cooldown", 0))),
    (2, (("speak_banter", 0), ("speak_helper", 1), ("silence_rejection", 1),
         ("silence_observer_dyad", 0), ("ambiguous_stale", 0), ("ambiguous_hostile", 0))),
    (3, (("speak_companion", 1), ("speak_banter", 1), ("silence_observer_solo", 0),
         ("silence_observer_quote_dyad", 0), ("ambiguous_topic", 0), ("ambiguous_media", 0))),
)
_BUILDERS: dict[str, Callable[[int, int, int], dict[str, object]]] = {
    "speak_helper": _helper,
    "speak_companion": _companion,
    "speak_banter": _banter,
    "silence_rejection": _rejection,
    "silence_observer_quote": _observer_quote,
    "silence_observer_dyad": _observer_dyad,
    "silence_observer_solo": _observer_solo,
    "silence_observer_quote_dyad": _observer_quote_dyad,
}


def build_dataset_and_assignments() -> tuple[dict[str, object], list[dict[str, object]]]:
    cases: list[dict[str, object]] = []
    assignments: list[dict[str, object]] = []
    for group in range(1, GROUP_COUNT + 1):
        for session, plan in _SESSION_PLAN:
            for family, ordinal in plan:
                case = (
                    _ambiguous(group, session, family, ordinal)
                    if family.startswith("ambiguous_")
                    else _BUILDERS[family](group, session, ordinal)
                )
                cases.append(case)
                assignments.append({
                    "case_id": case["id"],
                    "set": "final",
                    "group": f"g{group:02d}",
                    "session": f"s{session:02d}",
                    "family": family,
                })
    if len(cases) != CASE_COUNT:
        raise RuntimeError("invalid final case count")
    dataset = {
        "schema_version": SCHEMA_VERSION,
        "description": "Untouched synthetic final test frozen before revised role-policy implementation or evaluation.",
        "baseline": {
            "commit": "07140cea1015",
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


def _validate_a4_targets(dataset: dict[str, object], assignments: list[dict[str, object]]) -> int:
    _config, validated = participation_eval.validate_dataset(dataset)
    target_count = 0
    risk_config = participation.RiskPolicyConfig(threshold=FIXED_THRESHOLD)
    for assignment, (candidate, _gold_value, _stratum) in zip(assignments, validated, strict=True):
        family = str(assignment["family"])
        if family != "silence_rejection" and not family.startswith("silence_observer_"):
            continue
        target_count += 1
        snapshot = participation.build_snapshot(candidate)
        decision = participation.decide(
            participation.AblationArm.A4_AGENT_STATE,
            candidate,
            snapshot=snapshot,
            risk_config=risk_config,
        )
        if not decision.speak or decision.threshold != float(FIXED_THRESHOLD):
            raise RuntimeError("final target is not eligible under frozen A4")
    if target_count != 60:
        raise RuntimeError("invalid A4 target count")
    return target_count


def _json_bytes(payload: object) -> bytes:
    return (json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=False) + "\n").encode("utf-8")


def render_artifacts() -> tuple[bytes, bytes]:
    dataset, assignments = build_dataset_and_assignments()
    _validate_a4_targets(dataset, assignments)
    dataset_bytes = _json_bytes(dataset)
    manifest = {
        "schema_version": 1,
        "dataset_schema_version": SCHEMA_VERSION,
        "dataset_sha256": hashlib.sha256(dataset_bytes).hexdigest(),
        "status": "untouched_final_frozen",
        "fixed_threshold": FIXED_THRESHOLD,
        "group_count": GROUP_COUNT,
        "sessions_per_group": SESSIONS_PER_GROUP,
        "cases_per_group": CASES_PER_GROUP,
        "label_counts": {"speak": 60, "silence": 60, "ambiguous": 60},
        "family_counts": dict(FAMILY_COUNTS),
        "conditions": list(CONDITIONS),
        "contrasts": list(CONTRASTS),
        "calibration_gates": {
            "precision_noninferior_to_a4": True,
            "minimum_useful_recall": 0.75,
            "recall_noninferior_to_a4": True,
            "minimum_helper_recall": 0.8,
            "minimum_companion_recall": 0.8,
            "banter_noninferior_to_legacy_full": True,
            "high_risk_false_speak_nonincrease_vs_a4": True,
            "minimum_treatment_coverage": 0.3,
            "minimum_rejection_pattern_rate": 1.0,
            "legacy_parity_required": True,
        },
        "final_gates": {
            "minimum_rejection_pattern_rate": 0.8,
            "minimum_observer_pattern_rate": 0.8,
            "precision_noninferior_to_a4": True,
            "minimum_useful_recall": 0.8,
            "recall_noninferior_to_a4": True,
            "minimum_helper_recall": 0.8,
            "minimum_companion_recall": 0.8,
            "banter_noninferior_to_legacy_full": True,
            "high_risk_false_speak_nonincrease_vs_a4": True,
            "minimum_revised_full_coverage": 0.25,
            "default_legacy_control_parity_required": True,
        },
        "bootstrap": {
            "samples": 500,
            "confidence_level": 0.95,
            "method": "paired_percentile",
            "group_seed": 20260722,
            "session_seed": 20260723,
            "cluster_units": ["group", "nested_session"],
        },
        "assignments": assignments,
    }
    return dataset_bytes, _json_bytes(manifest)


def aggregate_report(dataset_bytes: bytes, manifest_bytes: bytes) -> dict[str, object]:
    dataset = json.loads(dataset_bytes)
    manifest = json.loads(manifest_bytes)
    cases = dataset["cases"]
    assignments = manifest["assignments"]
    return {
        "case_count": len(cases),
        "dataset_sha256": hashlib.sha256(dataset_bytes).hexdigest(),
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "label_counts": dict(sorted(Counter(item["gold"]["decision"] for item in cases).items())),
        "group_count": len({item["group"] for item in assignments}),
        "session_count": len({(item["group"], item["session"]) for item in assignments}),
        "a4_target_count": 60,
        "dataset_matches": DATASET_PATH.is_file() and DATASET_PATH.read_bytes() == dataset_bytes,
        "manifest_matches": MANIFEST_PATH.is_file() and MANIFEST_PATH.read_bytes() == manifest_bytes,
        "external_calls": 0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate or verify the untouched final participation fixture.")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    dataset_bytes, manifest_bytes = render_artifacts()
    if args.write:
        DATASET_PATH.write_bytes(dataset_bytes)
        MANIFEST_PATH.write_bytes(manifest_bytes)
    report = aggregate_report(dataset_bytes, manifest_bytes)
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0 if report["dataset_matches"] and report["manifest_matches"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

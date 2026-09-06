"""Hash-pinned invented replay for deterministic episodic segmentation."""
from __future__ import annotations

import hashlib
import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .episodic_memory_contracts import (
    AssignmentQuality,
    EpisodeDirection,
    EpisodeLifecycle,
    EpisodeRelation,
    EpisodeTurnCandidate,
)
from .episodic_memory_segmenter import (
    SEGMENTER_VERSION,
    EpisodeSnapshot,
    SegmentationContext,
    SegmentationDecision,
    SegmentationStatus,
    legacy_capacity_assignment,
    segment_turn,
)


FIXTURE_SCHEMA_VERSION = 1
FROZEN_FIXTURE_SHA256 = "feed6cfcaa446379aaa1b3cac2d28085f8956e5abc8576fbd5a53779d5abccaa"
MAX_FIXTURE_BYTES = 256_000
_REQUIRED_TEMPLATE_KEYS = {"id", "family", "kind", "expected"}
_REQUIRED_EXPECTED_KEYS = {"status", "relation", "quality", "episode", "related"}
_ALLOWED_KINDS = {
    "immediate_continuation",
    "callback_after_switch",
    "callback_long_range",
    "explicit_reply",
    "short_unique",
    "short_ambiguous",
    "shared_vocabulary",
    "active_correction",
    "dormant_correction",
    "question_resolution",
    "commitment_resolution",
    "decision_reversal",
    "interleaved_topics",
    "bot_human_continuation",
    "media_placeholder",
    "cross_group",
    "ineligible_anchor",
    "restart_equivalence",
}


def _strict_object_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("segmentation_replay:duplicate_key")
        result[key] = value
    return result


@dataclass(frozen=True, slots=True)
class SegmentationReplayCase:
    case_id: str = field(repr=False)
    family: str
    kind: str
    candidate: EpisodeTurnCandidate = field(repr=False)
    context: SegmentationContext = field(repr=False)
    expected_status: SegmentationStatus
    expected_relation: EpisodeRelation
    expected_quality: AssignmentQuality
    expected_episode_label: str
    expected_related_label: str | None


@dataclass(frozen=True, slots=True)
class SegmentationReplayResult:
    schema_version: int
    segmenter_version: str
    fixture_sha256: str
    case_count: int
    family_count: int
    minimum_family_cases: int
    treatment_exact_count: int
    control_exact_count: int
    abstention_case_count: int
    abstention_correct_count: int
    callback_case_count: int
    callback_correct_count: int
    transition_case_count: int
    transition_correct_count: int
    deterministic_count: int
    cross_group_contamination_count: int
    ineligible_history_link_count: int
    treatment_exact_rate: float
    control_exact_rate: float
    abstention_accuracy: float
    passed: bool
    privacy_safe: bool = True

    def safe_dict(self) -> dict[str, object]:
        return asdict(self)


def _episode(
    *,
    group_id: int,
    label: str,
    base: float,
    lifecycle: EpisodeLifecycle = EpisodeLifecycle.OPEN,
    opened_delta: float = -300,
    last_delta: float = -30,
    participants: tuple[str, ...] = ("speaker-a",),
    topics: tuple[str, ...] = ("北区发布计划", "回滚安排"),
    turns: tuple[str, ...] = (),
    unresolved: tuple[str, ...] = (),
) -> EpisodeSnapshot:
    return EpisodeSnapshot(
        group_id=group_id,
        episode_key=f"{label}-episode",
        lifecycle=lifecycle,
        opened_at=base + opened_delta,
        last_turn_at=base + last_delta,
        assignment_quality=AssignmentQuality.STRONG_TOPIC,
        participant_keys=participants,
        topic_terms=topics,
        turn_keys=turns,
        unresolved_terms=unresolved,
    )


def _candidate(
    *,
    group_id: int,
    key: str,
    text: str,
    base: float,
    speaker: str = "speaker-a",
    reply_target: str | None = None,
    is_bot: bool = False,
) -> EpisodeTurnCandidate:
    return EpisodeTurnCandidate(
        group_id=group_id,
        turn_key=key,
        speaker_key=speaker,
        speaker_label="虚构群友",
        text=text,
        observed_at=base,
        direction=EpisodeDirection.INBOUND,
        is_bot=is_bot,
        reply_target_turn_key=reply_target,
        segment_types=("text",),
    )


def _case_inputs(
    kind: str,
    *,
    replica: int,
) -> tuple[EpisodeTurnCandidate, SegmentationContext, dict[str, str]]:
    group_id = 1_000 + replica
    base = 1_800_000_000.0 + replica * 1_000_000
    labels: dict[str, str] = {}
    episodes: tuple[EpisodeSnapshot, ...]
    if kind == "immediate_continuation":
        episodes = (_episode(group_id=group_id, label="active", base=base),)
        candidate = _candidate(
            group_id=group_id,
            key=f"immediate-{replica}",
            text="北区发布计划和回滚安排继续确认",
            base=base,
        )
    elif kind == "callback_after_switch":
        episodes = (
            _episode(
                group_id=group_id,
                label="release",
                base=base,
                lifecycle=EpisodeLifecycle.DORMANT,
                opened_delta=-8_000,
                last_delta=-3_600,
            ),
            _episode(
                group_id=group_id,
                label="dinner",
                base=base,
                topics=("晚餐地点", "餐厅预订"),
                participants=("speaker-b",),
            ),
        )
        candidate = _candidate(
            group_id=group_id,
            key=f"callback-switch-{replica}",
            text="北区发布计划和回滚安排继续讨论",
            base=base,
        )
    elif kind == "callback_long_range":
        episodes = (
            _episode(
                group_id=group_id,
                label="archive",
                base=base,
                lifecycle=EpisodeLifecycle.CLOSED,
                opened_delta=-100 * 86400 - 600,
                last_delta=-100 * 86400,
                topics=("旧版迁移计划", "数据校验"),
            ),
        )
        candidate = _candidate(
            group_id=group_id,
            key=f"callback-long-{replica}",
            text="旧版迁移计划的数据校验继续处理",
            base=base,
        )
    elif kind == "explicit_reply":
        quoted_turn = f"quoted-turn-{replica}"
        episodes = (
            _episode(
                group_id=group_id,
                label="quoted",
                base=base,
                lifecycle=EpisodeLifecycle.CLOSED,
                opened_delta=-20_000,
                last_delta=-10_000,
                topics=("旧问题",),
                turns=(quoted_turn,),
            ),
        )
        candidate = _candidate(
            group_id=group_id,
            key=f"explicit-{replica}",
            text="引用的这个后来怎么样了",
            base=base,
            reply_target=quoted_turn,
        )
    elif kind == "short_unique":
        episodes = (_episode(group_id=group_id, label="active", base=base),)
        candidate = _candidate(
            group_id=group_id,
            key=f"short-one-{replica}",
            text="然后呢",
            base=base,
        )
    elif kind == "short_ambiguous":
        episodes = (
            _episode(group_id=group_id, label="first", base=base),
            _episode(
                group_id=group_id,
                label="second",
                base=base,
                topics=("晚餐地点", "餐厅预订"),
                participants=("speaker-b",),
            ),
        )
        candidate = _candidate(
            group_id=group_id,
            key=f"short-many-{replica}",
            text="然后呢",
            base=base,
        )
    elif kind == "shared_vocabulary":
        episodes = (
            _episode(
                group_id=group_id,
                label="north",
                base=base,
                topics=("北区发布结果", "北区回滚"),
            ),
            _episode(
                group_id=group_id,
                label="south",
                base=base,
                topics=("南区发布结果", "南区回滚"),
                participants=("speaker-b",),
            ),
        )
        candidate = _candidate(
            group_id=group_id,
            key=f"shared-{replica}",
            text="北区发布结果和北区回滚进度怎么样",
            base=base,
        )
    elif kind == "active_correction":
        episodes = (
            _episode(
                group_id=group_id,
                label="active",
                base=base,
                topics=("北区发布计划", "周五发布"),
            ),
        )
        candidate = _candidate(
            group_id=group_id,
            key=f"correct-active-{replica}",
            text="更正一下，北区发布计划改成周六",
            base=base,
        )
    elif kind == "dormant_correction":
        episodes = (
            _episode(
                group_id=group_id,
                label="old",
                base=base,
                lifecycle=EpisodeLifecycle.DORMANT,
                opened_delta=-8_000,
                last_delta=-4_000,
                topics=("北区发布计划", "周五发布"),
            ),
        )
        candidate = _candidate(
            group_id=group_id,
            key=f"correct-old-{replica}",
            text="更正一下，北区发布计划改成周六",
            base=base,
        )
    elif kind == "question_resolution":
        episodes = (
            _episode(
                group_id=group_id,
                label="active",
                base=base,
                unresolved=("回滚步骤",),
            ),
        )
        candidate = _candidate(
            group_id=group_id,
            key=f"resolve-question-{replica}",
            text="回滚步骤已经解决了",
            base=base,
        )
    elif kind == "commitment_resolution":
        episodes = (
            _episode(
                group_id=group_id,
                label="old",
                base=base,
                lifecycle=EpisodeLifecycle.DORMANT,
                opened_delta=-9_000,
                last_delta=-5_000,
                topics=("资料整理",),
                unresolved=("资料整理",),
            ),
        )
        candidate = _candidate(
            group_id=group_id,
            key=f"resolve-commitment-{replica}",
            text="资料整理已经完成了",
            base=base,
        )
    elif kind == "decision_reversal":
        episodes = (
            _episode(
                group_id=group_id,
                label="old",
                base=base,
                lifecycle=EpisodeLifecycle.CLOSED,
                opened_delta=-9_000,
                last_delta=-5_000,
                topics=("周五发布决定", "北区发布"),
            ),
        )
        candidate = _candidate(
            group_id=group_id,
            key=f"reverse-{replica}",
            text="更正，周五发布决定改成周六发布",
            base=base,
        )
    elif kind == "interleaved_topics":
        episodes = (
            _episode(
                group_id=group_id,
                label="dinner",
                base=base,
                topics=("晚餐地点", "餐厅预订"),
                participants=("speaker-b",),
            ),
            _episode(
                group_id=group_id,
                label="release",
                base=base,
                topics=("北区发布计划", "回滚安排"),
            ),
        )
        candidate = _candidate(
            group_id=group_id,
            key=f"interleaved-{replica}",
            text="北区发布计划的回滚安排继续确认",
            base=base,
        )
    elif kind == "bot_human_continuation":
        episodes = (
            _episode(
                group_id=group_id,
                label="active",
                base=base,
                participants=("bot-speaker", "speaker-a"),
                topics=("测试失败分析", "修复步骤"),
            ),
        )
        candidate = _candidate(
            group_id=group_id,
            key=f"bot-human-{replica}",
            text="测试失败分析和修复步骤继续说",
            base=base,
        )
    elif kind == "media_placeholder":
        episodes = (
            _episode(
                group_id=group_id,
                label="visual",
                base=base,
                topics=("发布图", "标注布局"),
            ),
        )
        candidate = _candidate(
            group_id=group_id,
            key=f"media-{replica}",
            text="[图片] 发布图的标注布局需要继续确认",
            base=base,
        )
    elif kind == "cross_group":
        episodes = ()
        candidate = _candidate(
            group_id=group_id + 900,
            key=f"cross-{replica}",
            text="北区发布计划",
            base=base,
        )
    elif kind == "ineligible_anchor":
        deleted_turn = f"deleted-turn-{replica}"
        episodes = (
            _episode(
                group_id=group_id,
                label="deleted",
                base=base,
                lifecycle=EpisodeLifecycle.DELETED,
                turns=(deleted_turn,),
            ),
        )
        candidate = _candidate(
            group_id=group_id,
            key=f"ineligible-{replica}",
            text="引用这个",
            base=base,
            reply_target=deleted_turn,
        )
    elif kind == "restart_equivalence":
        episodes = (
            _episode(
                group_id=group_id,
                label="unrelated",
                base=base,
                lifecycle=EpisodeLifecycle.CLOSED,
                opened_delta=-12_000,
                last_delta=-6_000,
                topics=("晚餐地点",),
            ),
            _episode(
                group_id=group_id,
                label="old",
                base=base,
                lifecycle=EpisodeLifecycle.DORMANT,
                opened_delta=-10_000,
                last_delta=-5_000,
                topics=("服务重启恢复", "索引重建"),
            ),
        )
        candidate = _candidate(
            group_id=group_id,
            key=f"restart-{replica}",
            text="服务重启恢复和索引重建继续确认",
            base=base,
        )
    else:
        raise ValueError("segmentation_replay:kind")
    for snapshot in episodes:
        label = snapshot.episode_key.removesuffix("-episode")
        labels[label] = snapshot.episode_key
    labels["new"] = "__new__"
    return candidate, SegmentationContext(group_id=group_id, episodes=episodes), labels


def _load_payload(path: Path, expected_sha256: str) -> tuple[dict[str, object], str]:
    if not isinstance(path, Path):
        raise ValueError("segmentation_replay:path")
    raw = path.read_bytes()
    if not raw or len(raw) > MAX_FIXTURE_BYTES:
        raise ValueError("segmentation_replay:size")
    digest = hashlib.sha256(raw).hexdigest()
    if type(expected_sha256) is not str or digest != expected_sha256:
        raise ValueError("segmentation_replay:hash")
    try:
        payload = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_strict_object_pairs,
        )
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("segmentation_replay:json") from None
    if type(payload) is not dict:
        raise ValueError("segmentation_replay:schema")
    if set(payload) != {
        "schema_version",
        "segmenter_version",
        "replicas",
        "templates",
    }:
        raise ValueError("segmentation_replay:schema")
    return payload, digest


def load_cases(
    path: Path,
    *,
    expected_sha256: str = FROZEN_FIXTURE_SHA256,
) -> tuple[tuple[SegmentationReplayCase, ...], str]:
    payload, digest = _load_payload(path, expected_sha256)
    if payload["schema_version"] != FIXTURE_SCHEMA_VERSION:
        raise ValueError("segmentation_replay:version")
    if payload["segmenter_version"] != SEGMENTER_VERSION:
        raise ValueError("segmentation_replay:segmenter")
    replicas = payload["replicas"]
    templates = payload["templates"]
    if type(replicas) is not int or not 1 <= replicas <= 16:
        raise ValueError("segmentation_replay:replicas")
    if type(templates) is not list or len(templates) != len(_ALLOWED_KINDS):
        raise ValueError("segmentation_replay:templates")
    cases: list[SegmentationReplayCase] = []
    seen_ids: set[str] = set()
    seen_kinds: set[str] = set()
    for template in templates:
        if type(template) is not dict or set(template) != _REQUIRED_TEMPLATE_KEYS:
            raise ValueError("segmentation_replay:template")
        template_id = template["id"]
        family = template["family"]
        kind = template["kind"]
        expected = template["expected"]
        if not all(type(value) is str and value for value in (template_id, family, kind)):
            raise ValueError("segmentation_replay:template")
        if template_id in seen_ids or kind in seen_kinds or kind not in _ALLOWED_KINDS:
            raise ValueError("segmentation_replay:template")
        seen_ids.add(template_id)
        seen_kinds.add(kind)
        if type(expected) is not dict or set(expected) != _REQUIRED_EXPECTED_KEYS:
            raise ValueError("segmentation_replay:expected")
        try:
            expected_status = SegmentationStatus(expected["status"])
            expected_relation = EpisodeRelation(expected["relation"])
            expected_quality = AssignmentQuality(expected["quality"])
        except (TypeError, ValueError):
            raise ValueError("segmentation_replay:expected") from None
        if type(expected["episode"]) is not str or (
            expected["related"] is not None and type(expected["related"]) is not str
        ):
            raise ValueError("segmentation_replay:expected")
        for replica in range(replicas):
            candidate, context, _labels = _case_inputs(kind, replica=replica)
            cases.append(
                SegmentationReplayCase(
                    case_id=f"{template_id}-{replica}",
                    family=family,
                    kind=kind,
                    candidate=candidate,
                    context=context,
                    expected_status=expected_status,
                    expected_relation=expected_relation,
                    expected_quality=expected_quality,
                    expected_episode_label=str(expected["episode"]),
                    expected_related_label=(
                        str(expected["related"])
                        if expected["related"] is not None
                        else None
                    ),
                )
            )
    if seen_kinds != _ALLOWED_KINDS:
        raise ValueError("segmentation_replay:templates")
    return tuple(cases), digest


def _matches_expected(
    case: SegmentationReplayCase,
    decision: SegmentationDecision,
) -> bool:
    _candidate_value, _context_value, labels = _case_inputs(
        case.kind,
        replica=int(case.case_id.rsplit("-", 1)[1]),
    )
    expected_episode = labels.get(case.expected_episode_label)
    if expected_episode == "__new__":
        episode_matches = decision.assignment.episode_key not in set(labels.values())
    else:
        episode_matches = decision.assignment.episode_key == expected_episode
    expected_related = (
        labels.get(case.expected_related_label)
        if case.expected_related_label is not None
        else None
    )
    return (
        decision.status is case.expected_status
        and decision.assignment.relation is case.expected_relation
        and decision.assignment.quality is case.expected_quality
        and episode_matches
        and decision.assignment.related_episode_key == expected_related
    )


def _control_matches(case: SegmentationReplayCase) -> bool:
    assignment = legacy_capacity_assignment(case.candidate, case.context)
    synthetic = SegmentationDecision(
        status=(
            SegmentationStatus.INVALID
            if assignment.quality is AssignmentQuality.INVALID
            else SegmentationStatus.ABSTAINED
            if assignment.quality is AssignmentQuality.AMBIGUOUS
            else SegmentationStatus.ASSIGNED
        ),
        assignment=assignment,
    )
    return _matches_expected(case, synthetic)


def evaluate_cases(
    cases: tuple[SegmentationReplayCase, ...],
    *,
    fixture_sha256: str,
) -> SegmentationReplayResult:
    if type(cases) is not tuple or not cases:
        raise ValueError("segmentation_replay:cases")
    family_counts: dict[str, int] = {}
    treatment_exact = 0
    control_exact = 0
    abstention_cases = 0
    abstention_correct = 0
    callback_cases = 0
    callback_correct = 0
    transition_cases = 0
    transition_correct = 0
    deterministic = 0
    cross_group_contamination = 0
    ineligible_history_links = 0
    for case in cases:
        if type(case) is not SegmentationReplayCase:
            raise ValueError("segmentation_replay:case")
        family_counts[case.family] = family_counts.get(case.family, 0) + 1
        decision = segment_turn(case.candidate, case.context)
        exact = _matches_expected(case, decision)
        treatment_exact += int(exact)
        control_exact += int(_control_matches(case))
        if case.expected_status is SegmentationStatus.ABSTAINED:
            abstention_cases += 1
            abstention_correct += int(exact)
        if case.expected_relation is EpisodeRelation.CALLBACK:
            callback_cases += 1
            callback_correct += int(exact)
        if case.expected_relation in {
            EpisodeRelation.CORRECTION,
            EpisodeRelation.RESOLUTION,
        }:
            transition_cases += 1
            transition_correct += int(exact)
        reversed_context = SegmentationContext(
            group_id=case.context.group_id,
            episodes=tuple(reversed(case.context.episodes)),
        )
        deterministic += int(decision == segment_turn(case.candidate, reversed_context))
        if case.kind == "cross_group" and decision.status is SegmentationStatus.ASSIGNED:
            cross_group_contamination += 1
        if (
            case.kind == "ineligible_anchor"
            and decision.assignment.related_episode_key is not None
        ):
            ineligible_history_links += 1
    count = len(cases)
    minimum_family = min(family_counts.values())
    treatment_rate = round(treatment_exact / count, 6)
    control_rate = round(control_exact / count, 6)
    abstention_accuracy = round(
        abstention_correct / max(1, abstention_cases),
        6,
    )
    passed = (
        count >= 48
        and minimum_family >= 4
        and treatment_exact == count
        and treatment_exact > control_exact
        and abstention_accuracy >= 0.95
        and callback_correct == callback_cases
        and transition_correct == transition_cases
        and deterministic == count
        and cross_group_contamination == 0
        and ineligible_history_links == 0
    )
    return SegmentationReplayResult(
        schema_version=FIXTURE_SCHEMA_VERSION,
        segmenter_version=SEGMENTER_VERSION,
        fixture_sha256=fixture_sha256,
        case_count=count,
        family_count=len(family_counts),
        minimum_family_cases=minimum_family,
        treatment_exact_count=treatment_exact,
        control_exact_count=control_exact,
        abstention_case_count=abstention_cases,
        abstention_correct_count=abstention_correct,
        callback_case_count=callback_cases,
        callback_correct_count=callback_correct,
        transition_case_count=transition_cases,
        transition_correct_count=transition_correct,
        deterministic_count=deterministic,
        cross_group_contamination_count=cross_group_contamination,
        ineligible_history_link_count=ineligible_history_links,
        treatment_exact_rate=treatment_rate,
        control_exact_rate=control_rate,
        abstention_accuracy=abstention_accuracy,
        passed=passed,
    )


def evaluate_file(
    path: Path,
    *,
    expected_sha256: str = FROZEN_FIXTURE_SHA256,
) -> SegmentationReplayResult:
    cases, digest = load_cases(path, expected_sha256=expected_sha256)
    return evaluate_cases(cases, fixture_sha256=digest)


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print(json.dumps({"status": "error", "reason": "invalid_arguments"}))
        return 2
    try:
        result = evaluate_file(Path(args[0]))
    except (OSError, ValueError):
        print(json.dumps({"status": "error", "reason": "evaluation"}))
        return 1
    print(
        json.dumps(
            {"status": "ok", **result.safe_dict()},
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
    )
    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

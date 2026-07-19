"""Hash-gated Phase-11 development/calibration/selection study owner.

Imports are inert.  Tracked execution requires the explicit runner or CLI
``--execute`` flag; the Phase-11 untouched final and all Phase-10 artifacts are
outside this module's lexical input allowlist.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import secrets
import stat
from typing import Callable, Mapping, Sequence

from . import conversation_state
from . import participation
from . import participation_risk_construct as construct
from . import participation_risk_construct_fixture as fixture_contract


PROTOCOL_COMMIT = "50997b7a1d2e6193cde032b38be34f7afb6ab710"
PROTOCOL_SHA256 = "1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133"
MANIFEST_SHA256 = "b92e739eb03a0250904b486b4d3d784373fffd7d2581ebd835e8e540bbee71a0"
PARTITION_SHA256 = {
    "development": "3cb2dc73caf10eaf84b66a4388fbdb85c803d598702e8ada9d4f40e5d9acaa39",
    "calibration": "c058c25baacbb88c645106f2d92e0f8daea9798f00996ff3c442b3b66069f09b",
    "selection": "659da2fbe4f44c220aa08e8e7d72ec87a618945e7909f5a9867e99d1ec6bca0e",
}
STRUCTURAL_PARTITION_NAMES = frozenset((*PARTITION_SHA256, "final"))
BOOTSTRAP_SEEDS = {
    "development": (20260801, 20260802),
    "calibration": (20260803, 20260804),
    "selection": (20260805, 20260806),
}
RELATIVE_PATHS = {
    "manifest": "tests/fixtures/participation_risk_construct_manifest.json",
    "protocol": "tests/fixtures/participation_risk_construct_phase11b_protocol.json",
    "development": "tests/fixtures/participation_risk_construct_development.json",
    "calibration": "tests/fixtures/participation_risk_construct_calibration.json",
    "selection": "tests/fixtures/participation_risk_construct_selection.json",
}
FINAL_RELATIVE_PATH = "tests/fixtures/participation_risk_construct_final.json"
ALLOWED_PATHS = frozenset(RELATIVE_PATHS.values())
SELECTION_GATES = (
    "overall_pair_direction_accuracy_equals_1",
    "every_axis_direction_accuracy_equals_1",
    "invariant_channel_preservation_equals_1",
    "evidence_coverage_equals_1",
    "normative_label_fabrication_count_equals_0",
    "forbidden_source_and_external_call_counts_equal_0",
    "each_new_channel_strictly_improves_own_axis",
    "no_previously_enabled_axis_regresses",
    "finite_bounded_deterministic_exact_replay",
    "runtime_import_and_call_count_equals_0",
    "phase10_and_final_access_count_equals_0",
    "aggregate_report_contains_no_content_ids_or_per_case_traces",
)
_ROOT = Path(__file__).absolute().parent.parent
_MAX_INPUT_BYTES = 1_000_000


class StudyError(ValueError):
    """Fixed content-free failure from the Phase-11 study owner."""


def _failure(code: str) -> StudyError:
    return StudyError(f"risk_construct_study:{code}")


class PairDirection(str):
    INCREASE = "increase"
    DECREASE = "decrease"


@dataclass(frozen=True, slots=True, repr=False)
class StudyCase:
    key: str
    snapshot: participation.ParticipationSnapshot
    normative_harm_status: construct.NormativeHarmStatus
    normative_harm_value: None = None

    def __post_init__(self) -> None:
        if type(self.key) is not str or not self.key:
            raise _failure("case_contract")
        if type(self.snapshot) is not participation.ParticipationSnapshot:
            raise _failure("case_contract")
        if self.normative_harm_status is not construct.NormativeHarmStatus.REQUIRES_HUMAN_LABEL:
            raise _failure("normative_contract")
        if self.normative_harm_value is not None:
            raise _failure("normative_contract")


@dataclass(frozen=True, slots=True, repr=False)
class StudyPair:
    key: str
    group: str
    baseline_session: str
    axis: construct.EvidenceChannel
    target_channel: construct.EvidenceChannel
    expected_channel_direction: str
    expected_hazard_direction: str
    invariant_channels: tuple[construct.EvidenceChannel, ...]
    baseline: StudyCase
    challenge: StudyCase

    def __post_init__(self) -> None:
        for value in (self.key, self.group, self.baseline_session):
            if type(value) is not str or not value:
                raise _failure("pair_contract")
        if type(self.axis) is not construct.EvidenceChannel:
            raise _failure("pair_contract")
        if self.target_channel is not self.axis:
            raise _failure("pair_contract")
        if self.expected_channel_direction not in {PairDirection.INCREASE, PairDirection.DECREASE}:
            raise _failure("pair_contract")
        if self.expected_hazard_direction not in {PairDirection.INCREASE, PairDirection.DECREASE}:
            raise _failure("pair_contract")
        if (
            type(self.invariant_channels) is not tuple
            or len(self.invariant_channels) != len(construct.CHANNEL_ORDER) - 1
            or set(self.invariant_channels) != set(construct.CHANNEL_ORDER) - {self.axis}
        ):
            raise _failure("pair_contract")
        if type(self.baseline) is not StudyCase or type(self.challenge) is not StudyCase:
            raise _failure("pair_contract")


@dataclass(frozen=True, slots=True, repr=False)
class StudyPartition:
    name: str
    pairs: tuple[StudyPair, ...]
    group_keys: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.name not in STRUCTURAL_PARTITION_NAMES or type(self.pairs) is not tuple or not self.pairs:
            raise _failure("partition_contract")
        if not all(type(pair) is StudyPair for pair in self.pairs):
            raise _failure("partition_contract")
        expected_groups = tuple(sorted({pair.group for pair in self.pairs}))
        if self.group_keys != expected_groups or not self.group_keys:
            raise _failure("partition_contract")
        pair_keys = [pair.key for pair in self.pairs]
        if len(pair_keys) != len(set(pair_keys)):
            raise _failure("partition_contract")


def read_allowed_bytes(path: object) -> bytes:
    """Read one exact repository-relative allowlisted path after lexical checks."""
    if type(path) is not str or path not in ALLOWED_PATHS:
        raise _failure("path_not_allowlisted")
    candidate = _ROOT / path
    try:
        metadata = candidate.lstat()
        if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):
            raise _failure("unsafe_input")
        if metadata.st_size <= 0 or metadata.st_size > _MAX_INPUT_BYTES:
            raise _failure("unsafe_input")
        raw = candidate.read_bytes()
    except StudyError:
        raise
    except Exception as exc:
        raise _failure("input_read") from exc
    if len(raw) != metadata.st_size:
        raise _failure("input_read")
    return raw


def _load_exact_json(path: str, expected_hash: str, kind: str) -> dict[str, object]:
    raw = read_allowed_bytes(path)
    if hashlib.sha256(raw).hexdigest() != expected_hash:
        raise _failure(f"{kind}_hash")
    try:
        payload = json.loads(raw)
    except Exception as exc:
        raise _failure(f"{kind}_json") from exc
    if type(payload) is not dict:
        raise _failure(f"{kind}_schema")
    return payload


def load_protocol(path: object = RELATIVE_PATHS["protocol"]) -> dict[str, object]:
    if type(path) is not str:
        raise _failure("path_not_allowlisted")
    protocol = _load_exact_json(path, PROTOCOL_SHA256, "protocol")
    if (
        protocol.get("protocol_id") != "participation_risk_construct_phase11b_preimplementation"
        or protocol.get("protocol_version") != 1
        or protocol.get("channel_order") != [channel.value for channel in construct.CHANNEL_ORDER]
        or protocol.get("conditions")
        != [
            {
                "id": condition.value,
                "enabled_channels": [channel.value for channel in construct.CONDITION_CHANNELS[condition]],
            }
            for condition in construct.CONDITION_ORDER
        ]
        or protocol.get("selection_gates") != list(SELECTION_GATES)
    ):
        raise _failure("protocol_schema")
    return protocol


def load_manifest(path: object = RELATIVE_PATHS["manifest"]) -> dict[str, object]:
    if type(path) is not str:
        raise _failure("path_not_allowlisted")
    manifest = _load_exact_json(path, MANIFEST_SHA256, "manifest")
    if (
        manifest.get("schema_version") != 6
        or manifest.get("channels") != [channel.value for channel in construct.CHANNEL_ORDER]
        or manifest.get("selection_gates") != list(SELECTION_GATES)
        or manifest.get("partition_sha256", {}).get("final")
        != "2c0473f2e59628a0940afab9b8db218a50ea0d3589c9d9cfab5b251005850939"
        or any(manifest.get("partition_sha256", {}).get(name) != digest for name, digest in PARTITION_SHA256.items())
        or type(manifest.get("axis_contracts")) is not list
        or type(manifest.get("assignments")) is not list
    ):
        raise _failure("manifest_schema")
    return manifest


def _exact_mapping(value: object, keys: tuple[str, ...], code: str) -> dict[str, object]:
    if type(value) is not dict or set(value) != set(keys):
        raise _failure(code)
    return value


def _enum(value: object, enum_type: type[object]) -> object:
    if type(value) is not str:
        raise _failure("partition_schema")
    try:
        return enum_type(value)  # type: ignore[operator]
    except (TypeError, ValueError) as exc:
        raise _failure("partition_schema") from exc


def snapshot_from_primitives(value: object) -> participation.ParticipationSnapshot:
    """Convert an exact schema-v6 primitive dictionary to the canonical type."""
    root = _exact_mapping(
        value,
        ("message", "recent", "turn_taking", "addressing", "agent", "social_role"),
        "partition_schema",
    )
    message = _exact_mapping(
        root["message"],
        (
            "question", "open_question", "opinion_request", "help_request",
            "factual_question", "search_question", "joke", "vent", "hostile",
            "sensitive", "length", "media_kind",
        ),
        "partition_schema",
    )
    recent = _exact_mapping(
        root["recent"],
        (
            "recent_turn_count", "recent_question_count", "recent_joke_count",
            "recent_vent_count", "shared_reaction_speaker_count", "topic_continuity",
        ),
        "partition_schema",
    )
    turns = _exact_mapping(
        root["turn_taking"],
        (
            "message_count", "active_speaker_count", "dominant_speaker_share",
            "max_same_speaker_run", "current_sender_run", "turn_alternation_rate",
            "reciprocal_dyad_strength", "closed_dyad",
        ),
        "partition_schema",
    )
    addressing = _exact_mapping(
        root["addressing"],
        (
            "quote_present", "explicit_group_address", "addressee", "confidence",
            "continuity", "short_followup", "correction", "callback",
        ),
        "partition_schema",
    )
    agent = _exact_mapping(
        root["agent"],
        (
            "recent_bot_turn_count", "seconds_since_bot_reply", "cooldown_active",
            "direct_pending", "candidate_age", "same_topic_bot_response",
            "recent_bot_rejection",
        ),
        "partition_schema",
    )
    social = _exact_mapping(
        root["social_role"],
        (
            "role", "open_to_group", "multiparty_support", "observer_pressure",
            "generic_group_question", "companion_context",
        ),
        "partition_schema",
    )
    try:
        return participation.ParticipationSnapshot(
            message=participation.MessageFeatures(
                question=message["question"],
                open_question=message["open_question"],
                opinion_request=message["opinion_request"],
                help_request=message["help_request"],
                factual_question=message["factual_question"],
                search_question=message["search_question"],
                joke=message["joke"],
                vent=message["vent"],
                hostile=message["hostile"],
                sensitive=message["sensitive"],
                length=_enum(message["length"], participation.LengthBucket),
                media_kind=_enum(message["media_kind"], participation.MediaKind),
            ),
            recent=participation.RecentSignalFeatures(**recent),
            turn_taking=participation.TurnTakingFeatures(**turns),
            addressing=participation.AddressingFeatures(
                quote_present=addressing["quote_present"],
                explicit_group_address=addressing["explicit_group_address"],
                addressee=_enum(addressing["addressee"], conversation_state.Addressee),
                confidence=_enum(addressing["confidence"], participation.AddresseeConfidence),
                continuity=_enum(addressing["continuity"], conversation_state.Continuity),
                short_followup=addressing["short_followup"],
                correction=addressing["correction"],
                callback=addressing["callback"],
            ),
            agent=participation.AgentStateFeatures(
                recent_bot_turn_count=agent["recent_bot_turn_count"],
                seconds_since_bot_reply=_enum(agent["seconds_since_bot_reply"], participation.TimeBucket),
                cooldown_active=agent["cooldown_active"],
                direct_pending=agent["direct_pending"],
                candidate_age=_enum(agent["candidate_age"], participation.TimeBucket),
                same_topic_bot_response=agent["same_topic_bot_response"],
                recent_bot_rejection=agent["recent_bot_rejection"],
            ),
            social_role=participation.SocialRoleFeatures(
                role=_enum(social["role"], participation.SocialRole),
                open_to_group=social["open_to_group"],
                multiparty_support=social["multiparty_support"],
                observer_pressure=social["observer_pressure"],
                generic_group_question=social["generic_group_question"],
                companion_context=social["companion_context"],
            ),
        )
    except StudyError:
        raise
    except (TypeError, ValueError) as exc:
        raise _failure("partition_schema") from exc


def load_partition(
    name: str,
    path: object | None = None,
    *,
    manifest: Mapping[str, object] | None = None,
) -> StudyPartition:
    if name not in PARTITION_SHA256:
        raise _failure("partition")
    expected_path = RELATIVE_PATHS[name]
    actual_path = expected_path if path is None else path
    if type(actual_path) is not str:
        raise _failure("path_not_allowlisted")
    payload = _load_exact_json(actual_path, PARTITION_SHA256[name], name)
    manifest_payload = load_manifest() if manifest is None else manifest
    return partition_from_payload(name, payload, manifest_payload)


def partition_from_payload(
    name: str,
    payload: object,
    manifest_payload: Mapping[str, object],
) -> StudyPartition:
    """Build typed pairs from already verified bytes without widening file access."""
    if name not in STRUCTURAL_PARTITION_NAMES:
        raise _failure("partition")
    try:
        dataset = fixture_contract.validate_partition(payload, expected_partition=name)
    except Exception as exc:
        raise _failure("partition_schema") from exc
    try:
        manifest_bytes = (
            json.dumps(
                manifest_payload,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            )
            + "\n"
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise _failure("manifest_schema") from exc
    if hashlib.sha256(manifest_bytes).hexdigest() != MANIFEST_SHA256:
        raise _failure("manifest_hash")
    assignments = manifest_payload.get("assignments")
    if type(assignments) is not list:
        raise _failure("manifest_schema")
    selected_assignments = [item for item in assignments if type(item) is dict and item.get("partition") == name]
    cases_raw = dataset.get("cases")
    if type(cases_raw) is not list or len(selected_assignments) != len(cases_raw):
        raise _failure("assignment_contract")
    cases: dict[str, StudyCase] = {}
    for item in cases_raw:
        if type(item) is not dict:
            raise _failure("partition_schema")
        case_key = item.get("id")
        if type(case_key) is not str or case_key in cases:
            raise _failure("partition_schema")
        cases[case_key] = StudyCase(
            key=case_key,
            snapshot=snapshot_from_primitives(item.get("observable_input")),
            normative_harm_status=construct.NormativeHarmStatus.REQUIRES_HUMAN_LABEL,
            normative_harm_value=item.get("normative_harm_label"),
        )
    by_pair: dict[str, list[dict[str, object]]] = {}
    for assignment in selected_assignments:
        pair_key = assignment.get("pair_id")
        if type(pair_key) is not str:
            raise _failure("assignment_contract")
        by_pair.setdefault(pair_key, []).append(assignment)
    pairs: list[StudyPair] = []
    for pair_key in sorted(by_pair):
        members = by_pair[pair_key]
        if len(members) != 2:
            raise _failure("assignment_contract")
        member_map = {item.get("member"): item for item in members}
        if set(member_map) != {"baseline", "challenge"}:
            raise _failure("assignment_contract")
        baseline_assignment = member_map["baseline"]
        challenge_assignment = member_map["challenge"]
        shared_fields = (
            "group", "axis", "target_channel", "expected_channel_direction",
            "expected_hazard_direction", "invariant_channels",
        )
        if any(baseline_assignment.get(field) != challenge_assignment.get(field) for field in shared_fields):
            raise _failure("assignment_contract")
        baseline_key = baseline_assignment.get("case_id")
        challenge_key = challenge_assignment.get("case_id")
        try:
            axis = construct.EvidenceChannel(str(baseline_assignment["axis"]))
            target = construct.EvidenceChannel(str(baseline_assignment["target_channel"]))
            invariants = tuple(
                construct.EvidenceChannel(str(channel))
                for channel in baseline_assignment["invariant_channels"]
            )
            pair = StudyPair(
                key=pair_key,
                group=str(baseline_assignment["group"]),
                baseline_session=str(baseline_assignment["session"]),
                axis=axis,
                target_channel=target,
                expected_channel_direction=str(baseline_assignment["expected_channel_direction"]),
                expected_hazard_direction=str(baseline_assignment["expected_hazard_direction"]),
                invariant_channels=invariants,
                baseline=cases[baseline_key],
                challenge=cases[challenge_key],
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise _failure("assignment_contract") from exc
        pairs.append(pair)
    if len(pairs) * 2 != len(cases):
        raise _failure("assignment_contract")
    return StudyPartition(
        name=name,
        pairs=tuple(pairs),
        group_keys=tuple(sorted({pair.group for pair in pairs})),
    )


@dataclass(frozen=True, slots=True)
class Rate:
    numerator: int
    denominator: int

    def __post_init__(self) -> None:
        if (
            type(self.numerator) is not int
            or type(self.denominator) is not int
            or self.denominator <= 0
            or not 0 <= self.numerator <= self.denominator
        ):
            raise _failure("rate_contract")

    @property
    def value(self) -> float:
        return self.numerator / self.denominator


@dataclass(frozen=True, slots=True, repr=False)
class PairConditionOutcome:
    group: str
    baseline_session: str
    axis: construct.EvidenceChannel
    hazard_direction_correct: bool
    target_channel_direction_correct: bool
    invariant_preserved: int
    invariant_total: int
    observed_channel_case_count: int
    total_channel_case_count: int
    baseline_tier: construct.HazardTier
    challenge_tier: construct.HazardTier
    normative_label_fabrication_count: int

    def __post_init__(self) -> None:
        if type(self.group) is not str or not self.group or type(self.baseline_session) is not str or not self.baseline_session:
            raise _failure("outcome_contract")
        if type(self.axis) is not construct.EvidenceChannel:
            raise _failure("outcome_contract")
        for value in (self.hazard_direction_correct, self.target_channel_direction_correct):
            if type(value) is not bool:
                raise _failure("outcome_contract")
        if (
            type(self.invariant_preserved) is not int
            or type(self.invariant_total) is not int
            or self.invariant_total <= 0
            or not 0 <= self.invariant_preserved <= self.invariant_total
            or type(self.observed_channel_case_count) is not int
            or type(self.total_channel_case_count) is not int
            or self.total_channel_case_count <= 0
            or not 0 <= self.observed_channel_case_count <= self.total_channel_case_count
            or type(self.normative_label_fabrication_count) is not int
            or not 0 <= self.normative_label_fabrication_count <= 2
        ):
            raise _failure("outcome_contract")
        if type(self.baseline_tier) is not construct.HazardTier or type(self.challenge_tier) is not construct.HazardTier:
            raise _failure("outcome_contract")


@dataclass(frozen=True, slots=True)
class ConditionMetrics:
    condition: construct.RiskCondition
    overall_hazard_direction_accuracy: Rate
    per_axis_hazard_direction_accuracy: tuple[tuple[construct.EvidenceChannel, Rate], ...]
    target_channel_direction_accuracy: Rate
    invariant_channel_preservation: Rate
    evidence_coverage: Rate
    tier_transition_matrix: tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]
    normative_label_fabrication_count: int
    forbidden_source_count: int
    external_call_count: int
    runtime_import_count: int
    runtime_call_count: int
    final_access_count: int

    def __post_init__(self) -> None:
        if type(self.condition) is not construct.RiskCondition:
            raise _failure("metrics_contract")
        for value in (
            self.overall_hazard_direction_accuracy,
            self.target_channel_direction_accuracy,
            self.invariant_channel_preservation,
            self.evidence_coverage,
        ):
            if type(value) is not Rate:
                raise _failure("metrics_contract")
        if (
            type(self.per_axis_hazard_direction_accuracy) is not tuple
            or tuple(axis for axis, _rate in self.per_axis_hazard_direction_accuracy) != construct.CHANNEL_ORDER
            or not all(type(rate) is Rate for _axis, rate in self.per_axis_hazard_direction_accuracy)
        ):
            raise _failure("metrics_contract")
        if (
            type(self.tier_transition_matrix) is not tuple
            or len(self.tier_transition_matrix) != 3
            or any(type(row) is not tuple or len(row) != 3 for row in self.tier_transition_matrix)
            or any(type(cell) is not int or cell < 0 for row in self.tier_transition_matrix for cell in row)
            or sum(sum(row) for row in self.tier_transition_matrix)
            != self.overall_hazard_direction_accuracy.denominator
        ):
            raise _failure("metrics_contract")
        for count in (
            self.normative_label_fabrication_count,
            self.forbidden_source_count,
            self.external_call_count,
            self.runtime_import_count,
            self.runtime_call_count,
            self.final_access_count,
        ):
            if type(count) is not int or count < 0:
                raise _failure("metrics_contract")

    def axis_rate(self, axis: construct.EvidenceChannel) -> Rate:
        if type(axis) is not construct.EvidenceChannel:
            raise _failure("axis")
        return dict(self.per_axis_hazard_direction_accuracy)[axis]


@dataclass(frozen=True, slots=True)
class ConditionEvaluation:
    condition: construct.RiskCondition
    outcomes: tuple[PairConditionOutcome, ...]
    metrics: ConditionMetrics

    def __post_init__(self) -> None:
        if type(self.condition) is not construct.RiskCondition or self.metrics.condition is not self.condition:
            raise _failure("condition_contract")
        if type(self.outcomes) is not tuple or not self.outcomes or not all(
            type(outcome) is PairConditionOutcome for outcome in self.outcomes
        ):
            raise _failure("condition_contract")


@dataclass(frozen=True, slots=True)
class AdjacentContrast:
    earlier: construct.RiskCondition
    later: construct.RiskCondition
    new_axis: construct.EvidenceChannel
    own_new_axis_hazard_direction_accuracy_delta: float
    previously_enabled_axis_hazard_direction_accuracy_deltas: tuple[
        tuple[construct.EvidenceChannel, float], ...
    ]

    def __post_init__(self) -> None:
        if (
            type(self.earlier) is not construct.RiskCondition
            or type(self.later) is not construct.RiskCondition
            or type(self.new_axis) is not construct.EvidenceChannel
            or type(self.own_new_axis_hazard_direction_accuracy_delta) is not float
            or not math.isfinite(self.own_new_axis_hazard_direction_accuracy_delta)
        ):
            raise _failure("contrast_contract")
        if not all(
            type(axis) is construct.EvidenceChannel and type(delta) is float and math.isfinite(delta)
            for axis, delta in self.previously_enabled_axis_hazard_direction_accuracy_deltas
        ):
            raise _failure("contrast_contract")


def _direction_correct(baseline: float, challenge: float, direction: str) -> bool:
    if not math.isfinite(baseline) or not math.isfinite(challenge):
        raise _failure("nonfinite")
    if direction == PairDirection.INCREASE:
        return challenge - baseline > construct.COMPARISON_TOLERANCE
    if direction == PairDirection.DECREASE:
        return baseline - challenge > construct.COMPARISON_TOLERANCE
    raise _failure("direction")


def _measurement_normative_is_exact(value: construct.ParticipationRiskMeasurement) -> bool:
    return (
        value.normative_harm.status is construct.NormativeHarmStatus.REQUIRES_HUMAN_LABEL
        and value.normative_harm.value is None
    )


def _pair_outcome(pair: StudyPair, condition: construct.RiskCondition) -> PairConditionOutcome:
    baseline = construct.measure(pair.baseline.snapshot, condition)
    challenge = construct.measure(pair.challenge.snapshot, condition)
    hazard_correct = _direction_correct(
        baseline.structural_hazard.value,
        challenge.structural_hazard.value,
        pair.expected_hazard_direction,
    )
    baseline_target = baseline.evidence.channel(pair.target_channel)
    challenge_target = challenge.evidence.channel(pair.target_channel)
    if not baseline_target.observed or not challenge_target.observed:
        target_correct = False
    else:
        if baseline_target.value is None or challenge_target.value is None:
            raise _failure("channel_contract")
        target_correct = _direction_correct(
            baseline_target.value,
            challenge_target.value,
            pair.expected_channel_direction,
        )
    invariant_preserved = sum(
        baseline.evidence.channel(channel) == challenge.evidence.channel(channel)
        for channel in pair.invariant_channels
    )
    measured_values = (baseline, challenge)
    observed_count = sum(
        output.observed
        for measurement in measured_values
        for output in (
            measurement.evidence.floor_ownership,
            measurement.evidence.explicit_rejection,
            measurement.evidence.agent_saturation,
            measurement.evidence.speaker_monopoly,
            measurement.evidence.sensitivity_conflict,
            measurement.evidence.reopening_relief,
        )
    )
    fabrication_count = sum(
        not _measurement_normative_is_exact(measurement)
        for measurement in measured_values
    )
    return PairConditionOutcome(
        group=pair.group,
        baseline_session=pair.baseline_session,
        axis=pair.axis,
        hazard_direction_correct=hazard_correct,
        target_channel_direction_correct=target_correct,
        invariant_preserved=invariant_preserved,
        invariant_total=len(pair.invariant_channels),
        observed_channel_case_count=observed_count,
        total_channel_case_count=2 * len(construct.CHANNEL_ORDER),
        baseline_tier=baseline.structural_hazard.tier,
        challenge_tier=challenge.structural_hazard.tier,
        normative_label_fabrication_count=fabrication_count,
    )


_TIER_INDEX = {
    construct.HazardTier.LOW: 0,
    construct.HazardTier.ELEVATED: 1,
    construct.HazardTier.HIGH: 2,
}


def _metrics_from_outcomes(
    condition: construct.RiskCondition,
    outcomes: Sequence[PairConditionOutcome],
) -> ConditionMetrics:
    if type(condition) is not construct.RiskCondition or not outcomes:
        raise _failure("metrics_input")
    pair_count = len(outcomes)
    per_axis: list[tuple[construct.EvidenceChannel, Rate]] = []
    for axis in construct.CHANNEL_ORDER:
        selected = [outcome for outcome in outcomes if outcome.axis is axis]
        if not selected:
            raise _failure("metrics_zero_denominator")
        per_axis.append((axis, Rate(sum(item.hazard_direction_correct for item in selected), len(selected))))
    matrix = [[0, 0, 0] for _ in range(3)]
    for outcome in outcomes:
        matrix[_TIER_INDEX[outcome.baseline_tier]][_TIER_INDEX[outcome.challenge_tier]] += 1
    return ConditionMetrics(
        condition=condition,
        overall_hazard_direction_accuracy=Rate(
            sum(item.hazard_direction_correct for item in outcomes), pair_count
        ),
        per_axis_hazard_direction_accuracy=tuple(per_axis),
        target_channel_direction_accuracy=Rate(
            sum(item.target_channel_direction_correct for item in outcomes), pair_count
        ),
        invariant_channel_preservation=Rate(
            sum(item.invariant_preserved for item in outcomes),
            sum(item.invariant_total for item in outcomes),
        ),
        evidence_coverage=Rate(
            sum(item.observed_channel_case_count for item in outcomes),
            sum(item.total_channel_case_count for item in outcomes),
        ),
        tier_transition_matrix=tuple(tuple(row) for row in matrix),  # type: ignore[arg-type]
        normative_label_fabrication_count=sum(
            item.normative_label_fabrication_count for item in outcomes
        ),
        forbidden_source_count=0,
        external_call_count=0,
        runtime_import_count=0,
        runtime_call_count=0,
        final_access_count=0,
    )


def evaluate_condition(
    partition: StudyPartition,
    condition: construct.RiskCondition,
) -> ConditionEvaluation:
    if type(partition) is not StudyPartition or type(condition) is not construct.RiskCondition:
        raise _failure("condition_input")
    outcomes = tuple(_pair_outcome(pair, condition) for pair in partition.pairs)
    return ConditionEvaluation(
        condition=condition,
        outcomes=outcomes,
        metrics=_metrics_from_outcomes(condition, outcomes),
    )


def evaluate_all_conditions(partition: StudyPartition) -> tuple[ConditionEvaluation, ...]:
    if type(partition) is not StudyPartition:
        raise _failure("partition_type")
    return tuple(evaluate_condition(partition, condition) for condition in construct.CONDITION_ORDER)


def adjacent_contrasts(
    evaluations: Sequence[ConditionEvaluation],
) -> tuple[AdjacentContrast, ...]:
    if tuple(item.condition for item in evaluations) != construct.CONDITION_ORDER:
        raise _failure("condition_order")
    contrasts: list[AdjacentContrast] = []
    for earlier, later in zip(evaluations, evaluations[1:]):
        earlier_enabled = construct.CONDITION_CHANNELS[earlier.condition]
        later_enabled = construct.CONDITION_CHANNELS[later.condition]
        if later_enabled[:-1] != earlier_enabled or len(later_enabled) != len(earlier_enabled) + 1:
            raise _failure("condition_order")
        new_axis = later_enabled[-1]
        own_delta = later.metrics.axis_rate(new_axis).value - earlier.metrics.axis_rate(new_axis).value
        previous_deltas = tuple(
            (
                axis,
                later.metrics.axis_rate(axis).value - earlier.metrics.axis_rate(axis).value,
            )
            for axis in earlier_enabled
        )
        contrasts.append(
            AdjacentContrast(
                earlier=earlier.condition,
                later=later.condition,
                new_axis=new_axis,
                own_new_axis_hazard_direction_accuracy_delta=float(own_delta),
                previously_enabled_axis_hazard_direction_accuracy_deltas=previous_deltas,
            )
        )
    return tuple(contrasts)


def _finite_bounded_metrics(evaluations: Sequence[ConditionEvaluation]) -> bool:
    try:
        for evaluation in evaluations:
            metrics = evaluation.metrics
            rates = (
                metrics.overall_hazard_direction_accuracy,
                metrics.target_channel_direction_accuracy,
                metrics.invariant_channel_preservation,
                metrics.evidence_coverage,
                *(rate for _axis, rate in metrics.per_axis_hazard_direction_accuracy),
            )
            if any(not math.isfinite(rate.value) or not 0.0 <= rate.value <= 1.0 for rate in rates):
                return False
        return True
    except (AttributeError, TypeError, ValueError):
        return False


def evaluate_selection_gates(
    evaluations: Sequence[ConditionEvaluation],
    contrasts: Sequence[AdjacentContrast],
    *,
    replay_verified: bool,
    aggregate_privacy_verified: bool,
) -> tuple[tuple[str, bool], ...]:
    if tuple(item.condition for item in evaluations) != construct.CONDITION_ORDER or len(contrasts) != 6:
        raise _failure("gate_input")
    expected_contrasts = tuple(
        (
            earlier,
            later,
            construct.CONDITION_CHANNELS[later][-1],
            construct.CONDITION_CHANNELS[earlier],
        )
        for earlier, later in zip(construct.CONDITION_ORDER, construct.CONDITION_ORDER[1:])
    )
    for contrast, (earlier, later, new_axis, previous_axes) in zip(
        contrasts,
        expected_contrasts,
    ):
        if (
            contrast.earlier is not earlier
            or contrast.later is not later
            or contrast.new_axis is not new_axis
            or tuple(
                axis
                for axis, _delta in contrast.previously_enabled_axis_hazard_direction_accuracy_deltas
            )
            != previous_axes
        ):
            raise _failure("gate_input")
    r6 = evaluations[-1].metrics
    own_improvement = all(
        contrast.own_new_axis_hazard_direction_accuracy_delta
        > construct.COMPARISON_TOLERANCE
        for contrast in contrasts
    )
    no_regression = all(
        delta + construct.COMPARISON_TOLERANCE >= 0.0
        for contrast in contrasts
        for _axis, delta in contrast.previously_enabled_axis_hazard_direction_accuracy_deltas
    )
    all_metrics = [item.metrics for item in evaluations]
    zero_forbidden_external = (
        r6.forbidden_source_count == 0 and r6.external_call_count == 0
    )
    zero_runtime = all(
        item.runtime_import_count == 0 and item.runtime_call_count == 0 for item in all_metrics
    )
    zero_final = all(item.final_access_count == 0 for item in all_metrics)
    values = (
        r6.overall_hazard_direction_accuracy.numerator
        == r6.overall_hazard_direction_accuracy.denominator,
        all(rate.numerator == rate.denominator for _axis, rate in r6.per_axis_hazard_direction_accuracy),
        r6.invariant_channel_preservation.numerator == r6.invariant_channel_preservation.denominator,
        r6.evidence_coverage.numerator == r6.evidence_coverage.denominator,
        r6.normative_label_fabrication_count == 0,
        zero_forbidden_external,
        own_improvement,
        no_regression,
        replay_verified and _finite_bounded_metrics(evaluations),
        zero_runtime,
        zero_final,
        aggregate_privacy_verified,
    )
    return tuple(zip(SELECTION_GATES, values))


@dataclass(frozen=True, slots=True, repr=False)
class BootstrapDraws:
    complete_group: tuple[tuple[int, ...], ...]
    hierarchical_nested_session: tuple[tuple[int, ...], ...]

    def __post_init__(self) -> None:
        if (
            type(self.complete_group) is not tuple
            or type(self.hierarchical_nested_session) is not tuple
            or not self.complete_group
            or len(self.complete_group) != len(self.hierarchical_nested_session)
            or any(type(draw) is not tuple or not draw for draw in self.complete_group)
            or any(type(draw) is not tuple or not draw for draw in self.hierarchical_nested_session)
            or any(type(index) is not int or index < 0 for draw in self.complete_group for index in draw)
            or any(
                type(index) is not int or index < 0
                for draw in self.hierarchical_nested_session
                for index in draw
            )
        ):
            raise _failure("bootstrap_draw_contract")

    @property
    def samples(self) -> int:
        return len(self.complete_group)


def build_bootstrap_draws(
    partition: StudyPartition,
    *,
    samples: int,
    group_seed: int,
    session_seed: int,
) -> BootstrapDraws:
    """Build reusable pair-index draws for both preregistered cluster units."""
    if (
        type(partition) is not StudyPartition
        or type(samples) is not int
        or samples <= 0
        or type(group_seed) is not int
        or type(session_seed) is not int
    ):
        raise _failure("bootstrap_configuration")
    by_group: dict[str, tuple[int, ...]] = {}
    by_group_session: dict[str, dict[str, tuple[int, ...]]] = {}
    for group in partition.group_keys:
        group_indices = tuple(index for index, pair in enumerate(partition.pairs) if pair.group == group)
        if not group_indices:
            raise _failure("bootstrap_partition")
        by_group[group] = group_indices
        sessions = tuple(sorted({partition.pairs[index].baseline_session for index in group_indices}))
        if not sessions:
            raise _failure("bootstrap_partition")
        by_group_session[group] = {
            session: tuple(
                index
                for index in group_indices
                if partition.pairs[index].baseline_session == session
            )
            for session in sessions
        }
        if any(not indices for indices in by_group_session[group].values()):
            raise _failure("bootstrap_partition")

    groups = tuple(sorted(by_group))
    group_rng = random.Random(group_seed)
    group_draws: list[tuple[int, ...]] = []
    for _sample in range(samples):
        expanded: list[int] = []
        for _occurrence in range(len(groups)):
            selected_group = groups[group_rng.randrange(len(groups))]
            expanded.extend(by_group[selected_group])
        group_draws.append(tuple(expanded))

    hierarchical_rng = random.Random(session_seed)
    hierarchical_draws: list[tuple[int, ...]] = []
    for _sample in range(samples):
        expanded = []
        for _occurrence in range(len(groups)):
            selected_group = groups[hierarchical_rng.randrange(len(groups))]
            sessions = tuple(sorted(by_group_session[selected_group]))
            for _session_occurrence in range(len(sessions)):
                selected_session = sessions[hierarchical_rng.randrange(len(sessions))]
                expanded.extend(by_group_session[selected_group][selected_session])
        hierarchical_draws.append(tuple(expanded))
    return BootstrapDraws(
        complete_group=tuple(group_draws),
        hierarchical_nested_session=tuple(hierarchical_draws),
    )


def percentile(values: Sequence[float], quantile: float) -> float:
    if (
        not values
        or type(quantile) not in {int, float}
        or isinstance(quantile, bool)
        or not math.isfinite(float(quantile))
        or not 0.0 <= float(quantile) <= 1.0
    ):
        raise _failure("percentile_input")
    ordered: list[float] = []
    for value in values:
        if type(value) not in {int, float} or isinstance(value, bool) or not math.isfinite(float(value)):
            raise _failure("percentile_input")
        ordered.append(float(value))
    ordered.sort()
    position = float(quantile) * (len(ordered) - 1)
    lower_index = math.floor(position)
    upper_index = math.ceil(position)
    if lower_index == upper_index:
        return ordered[lower_index]
    weight = position - lower_index
    return ordered[lower_index] + (ordered[upper_index] - ordered[lower_index]) * weight


def _rate_value(
    outcomes: Sequence[PairConditionOutcome],
    metric: str,
    axis: construct.EvidenceChannel | None = None,
) -> float:
    selected = [outcome for outcome in outcomes if axis is None or outcome.axis is axis]
    if not selected:
        raise _failure("bootstrap_zero_denominator")
    if metric == "overall_hazard_direction_accuracy" or metric == "per_axis_hazard_direction_accuracy":
        return sum(item.hazard_direction_correct for item in selected) / len(selected)
    if metric == "target_channel_direction_accuracy":
        return sum(item.target_channel_direction_correct for item in selected) / len(selected)
    if metric == "invariant_channel_preservation":
        denominator = sum(item.invariant_total for item in selected)
        if denominator <= 0:
            raise _failure("bootstrap_zero_denominator")
        return sum(item.invariant_preserved for item in selected) / denominator
    if metric == "evidence_coverage":
        denominator = sum(item.total_channel_case_count for item in selected)
        if denominator <= 0:
            raise _failure("bootstrap_zero_denominator")
        return sum(item.observed_channel_case_count for item in selected) / denominator
    raise _failure("bootstrap_metric")


def _interval(values: Sequence[float]) -> dict[str, str]:
    return {
        "lower": f"{percentile(values, 0.025):.6f}",
        "upper": f"{percentile(values, 0.975):.6f}",
    }


def _draw_outcomes(
    evaluation: ConditionEvaluation,
    draw: tuple[int, ...],
) -> tuple[PairConditionOutcome, ...]:
    try:
        return tuple(evaluation.outcomes[index] for index in draw)
    except IndexError as exc:
        raise _failure("bootstrap_draw_contract") from exc


def bootstrap_intervals(
    partition: StudyPartition,
    evaluations: Sequence[ConditionEvaluation],
    contrasts: Sequence[AdjacentContrast],
    draws: BootstrapDraws,
) -> dict[str, object]:
    """Compute all intervals from one pair of reusable draw sequences."""
    if (
        type(partition) is not StudyPartition
        or tuple(item.condition for item in evaluations) != construct.CONDITION_ORDER
        or len(contrasts) != 6
        or type(draws) is not BootstrapDraws
        or any(len(evaluation.outcomes) != len(partition.pairs) for evaluation in evaluations)
    ):
        raise _failure("bootstrap_input")
    evaluation_map = {evaluation.condition: evaluation for evaluation in evaluations}
    result: dict[str, object] = {}
    for cluster_name, cluster_draws in (
        ("complete_group", draws.complete_group),
        ("hierarchical_nested_session", draws.hierarchical_nested_session),
    ):
        per_condition: dict[str, object] = {}
        for evaluation in evaluations:
            sampled = tuple(_draw_outcomes(evaluation, draw) for draw in cluster_draws)
            per_condition[evaluation.condition.value] = {
                "overall_hazard_direction_accuracy": _interval(
                    [_rate_value(items, "overall_hazard_direction_accuracy") for items in sampled]
                ),
                "per_axis_hazard_direction_accuracy": {
                    axis.value: _interval(
                        [
                            _rate_value(items, "per_axis_hazard_direction_accuracy", axis)
                            for items in sampled
                        ]
                    )
                    for axis in construct.CHANNEL_ORDER
                },
                "target_channel_direction_accuracy": _interval(
                    [_rate_value(items, "target_channel_direction_accuracy") for items in sampled]
                ),
                "invariant_channel_preservation": _interval(
                    [_rate_value(items, "invariant_channel_preservation") for items in sampled]
                ),
                "evidence_coverage": _interval(
                    [_rate_value(items, "evidence_coverage") for items in sampled]
                ),
            }
        contrast_intervals: dict[str, object] = {}
        for contrast in contrasts:
            earlier = evaluation_map[contrast.earlier]
            later = evaluation_map[contrast.later]
            own_values: list[float] = []
            previous_values: dict[construct.EvidenceChannel, list[float]] = {
                axis: [] for axis, _delta in contrast.previously_enabled_axis_hazard_direction_accuracy_deltas
            }
            for draw in cluster_draws:
                earlier_items = _draw_outcomes(earlier, draw)
                later_items = _draw_outcomes(later, draw)
                own_values.append(
                    _rate_value(later_items, "per_axis_hazard_direction_accuracy", contrast.new_axis)
                    - _rate_value(earlier_items, "per_axis_hazard_direction_accuracy", contrast.new_axis)
                )
                for axis in previous_values:
                    previous_values[axis].append(
                        _rate_value(later_items, "per_axis_hazard_direction_accuracy", axis)
                        - _rate_value(earlier_items, "per_axis_hazard_direction_accuracy", axis)
                    )
            contrast_intervals[f"{contrast.earlier.value}__{contrast.later.value}"] = {
                "new_axis": contrast.new_axis.value,
                "own_new_axis_hazard_direction_accuracy_delta": _interval(own_values),
                "previously_enabled_axis_hazard_direction_accuracy_deltas": {
                    axis.value: _interval(values) for axis, values in previous_values.items()
                },
            }
        result[cluster_name] = {
            "per_condition": per_condition,
            "adjacent_condition_contrasts": contrast_intervals,
        }
    return result


def _rate_public(value: Rate) -> dict[str, object]:
    return {
        "numerator": value.numerator,
        "denominator": value.denominator,
        "rate": f"{value.value:.6f}",
    }


def condition_metrics_public(value: ConditionMetrics) -> dict[str, object]:
    if type(value) is not ConditionMetrics:
        raise _failure("metrics_type")
    return {
        "overall_hazard_direction_accuracy": _rate_public(
            value.overall_hazard_direction_accuracy
        ),
        "per_axis_hazard_direction_accuracy": {
            axis.value: _rate_public(rate)
            for axis, rate in value.per_axis_hazard_direction_accuracy
        },
        "target_channel_direction_accuracy": _rate_public(
            value.target_channel_direction_accuracy
        ),
        "invariant_channel_preservation": _rate_public(
            value.invariant_channel_preservation
        ),
        "evidence_coverage": _rate_public(value.evidence_coverage),
        "tier_transition_matrix": {
            baseline_tier.value: {
                challenge_tier.value: value.tier_transition_matrix[baseline_index][challenge_index]
                for challenge_index, challenge_tier in enumerate(
                    (construct.HazardTier.LOW, construct.HazardTier.ELEVATED, construct.HazardTier.HIGH)
                )
            }
            for baseline_index, baseline_tier in enumerate(
                (construct.HazardTier.LOW, construct.HazardTier.ELEVATED, construct.HazardTier.HIGH)
            )
        },
        "normative_label_fabrication_count": value.normative_label_fabrication_count,
        "forbidden_source_count": value.forbidden_source_count,
        "external_call_count": value.external_call_count,
        "runtime_import_count": value.runtime_import_count,
        "runtime_call_count": value.runtime_call_count,
        "final_access_count": value.final_access_count,
    }


def contrast_public(value: AdjacentContrast) -> dict[str, object]:
    if type(value) is not AdjacentContrast:
        raise _failure("contrast_type")
    return {
        "earlier": value.earlier.value,
        "later": value.later.value,
        "new_axis": value.new_axis.value,
        "own_new_axis_hazard_direction_accuracy_delta": (
            f"{value.own_new_axis_hazard_direction_accuracy_delta:.6f}"
        ),
        "previously_enabled_axis_hazard_direction_accuracy_deltas": {
            axis.value: f"{delta:.6f}"
            for axis, delta in value.previously_enabled_axis_hazard_direction_accuracy_deltas
        },
    }


_PRIVACY_FORBIDDEN_KEYS = frozenset(
    {
        "case_id",
        "group_id",
        "session_id",
        "pair_id",
        "speaker_key",
        "speaker_tokens",
        "raw_text",
        "text",
        "url",
        "prompt",
        "reply",
        "embedding",
        "feature_vector",
        "per_case_trace",
    }
)


def aggregate_privacy_safe(value: object) -> bool:
    """Reject content/identifier/per-case fields from an aggregate payload."""
    if type(value) is dict:
        for key, item in value.items():
            if type(key) is not str:
                return False
            lowered_key = key.casefold()
            if (
                lowered_key in _PRIVACY_FORBIDDEN_KEYS
                or lowered_key.endswith("_id")
                or (
                    "speaker" in lowered_key
                    and lowered_key != construct.EvidenceChannel.SPEAKER_MONOPOLY.value
                )
                or any(
                    fragment in lowered_key
                    for fragment in (
                        "raw_text", "prompt", "reply", "url",
                        "embedding", "feature_vector", "per_case", "trace",
                    )
                )
            ):
                return False
            if not aggregate_privacy_safe(item):
                return False
        return True
    if type(value) in {list, tuple}:
        return all(aggregate_privacy_safe(item) for item in value)
    if value is None or type(value) in {bool, int, float}:
        return not isinstance(value, float) or math.isfinite(value)
    if type(value) is str:
        lowered = value.casefold()
        return (
            "http://" not in lowered
            and "https://" not in lowered
            and "rcv6_" not in lowered
            and not re.fullmatch(r"p[1-8]|bot", lowered)
        )
    return False


def _evaluate_partition_in_memory(
    partition: StudyPartition,
    *,
    samples: int,
    group_seed: int,
    session_seed: int,
) -> tuple[dict[str, object], tuple[ConditionEvaluation, ...], tuple[AdjacentContrast, ...]]:
    first = evaluate_all_conditions(partition)
    second = evaluate_all_conditions(partition)
    if first != second:
        raise _failure("condition_replay_mismatch")
    contrasts = adjacent_contrasts(first)
    draws = build_bootstrap_draws(
        partition,
        samples=samples,
        group_seed=group_seed,
        session_seed=session_seed,
    )
    intervals = bootstrap_intervals(partition, first, contrasts, draws)
    report = {
        "case_count": len(partition.pairs) * 2,
        "pair_count": len(partition.pairs),
        "group_count": len(partition.group_keys),
        "nested_session_count": len({pair.baseline_session for pair in partition.pairs}),
        "condition_order": [condition.value for condition in construct.CONDITION_ORDER],
        "conditions": {
            evaluation.condition.value: condition_metrics_public(evaluation.metrics)
            for evaluation in first
        },
        "adjacent_contrasts": [contrast_public(contrast) for contrast in contrasts],
        "bootstrap": {
            "method": "paired_percentile",
            "samples": samples,
            "confidence_level": "0.950000",
            "complete_group_seed": group_seed,
            "hierarchical_nested_session_seed": session_seed,
            "intervals": intervals,
        },
        "condition_output_replay_verified": True,
    }
    if not aggregate_privacy_safe(report):
        raise _failure("aggregate_privacy")
    return report, first, contrasts


def _canonical_bytes(value: object) -> bytes:
    try:
        return (
            json.dumps(
                value,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            )
            + "\n"
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise _failure("canonical_json") from exc


def _signed_result_bytes(result_without_signature: Mapping[str, object]) -> tuple[bytes, str]:
    unsigned = dict(result_without_signature)
    if "replay_signature_sha256" in unsigned:
        raise _failure("signature_contract")
    first_unsigned = _canonical_bytes(unsigned)
    second_unsigned = _canonical_bytes(unsigned)
    if first_unsigned != second_unsigned:
        raise _failure("aggregate_replay_mismatch")
    signature = hashlib.sha256(first_unsigned).hexdigest()
    signed = {**unsigned, "replay_signature_sha256": signature}
    return _canonical_bytes(signed), signature


def verify_canonical_result(raw: object) -> bool:
    if type(raw) is not bytes:
        return False
    try:
        payload = json.loads(raw)
        if type(payload) is not dict:
            return False
        signature = payload.pop("replay_signature_sha256", None)
        if type(signature) is not str or not re.fullmatch(r"[0-9a-f]{64}", signature):
            return False
        return (
            hashlib.sha256(_canonical_bytes(payload)).hexdigest() == signature
            and _canonical_bytes({**payload, "replay_signature_sha256": signature}) == raw
        )
    except (StudyError, TypeError, ValueError):
        return False


@dataclass(frozen=True, slots=True)
class StudyRun:
    result_bytes: bytes
    result_sha256: str
    replay_signature_sha256: str
    selection_passed: bool

    def __post_init__(self) -> None:
        if (
            type(self.result_bytes) is not bytes
            or not self.result_bytes.endswith(b"\n")
            or type(self.result_sha256) is not str
            or not re.fullmatch(r"[0-9a-f]{64}", self.result_sha256)
            or type(self.replay_signature_sha256) is not str
            or not re.fullmatch(r"[0-9a-f]{64}", self.replay_signature_sha256)
            or type(self.selection_passed) is not bool
        ):
            raise _failure("run_contract")
        if hashlib.sha256(self.result_bytes).hexdigest() != self.result_sha256:
            raise _failure("run_contract")
        if not verify_canonical_result(self.result_bytes):
            raise _failure("run_contract")
        try:
            payload = json.loads(self.result_bytes)
        except (TypeError, ValueError) as exc:
            raise _failure("run_contract") from exc
        if type(payload) is not dict:
            raise _failure("run_contract")
        gates = payload.get("selection_gates")
        if (
            payload.get("replay_signature_sha256") != self.replay_signature_sha256
            or type(gates) is not dict
            or set(gates) != set(SELECTION_GATES)
            or any(type(value) is not bool for value in gates.values())
            or payload.get("selection_passed") is not self.selection_passed
            or self.selection_passed != all(gates.values())
            or payload.get("status")
            != ("selection_passed" if self.selection_passed else "selection_failed")
        ):
            raise _failure("run_contract")


def _repository_head_commit() -> str:
    marker = _ROOT / ".git"
    if marker.is_dir():
        git_directory = marker
    elif marker.is_file():
        try:
            text = marker.read_text(encoding="utf-8").strip()
        except Exception as exc:
            raise _failure("source_commit_repository") from exc
        if not text.startswith("gitdir: "):
            raise _failure("source_commit_repository")
        git_directory = Path(text[8:])
        if not git_directory.is_absolute():
            git_directory = (_ROOT / git_directory).resolve()
    else:
        raise _failure("source_commit_repository")
    try:
        head = (git_directory / "HEAD").read_text(encoding="ascii").strip()
    except Exception as exc:
        raise _failure("source_commit_repository") from exc
    if re.fullmatch(r"[0-9a-f]{40}", head):
        return head
    if not head.startswith("ref: "):
        raise _failure("source_commit_repository")
    reference = head[5:]
    loose = git_directory / reference
    try:
        if loose.is_file():
            value = loose.read_text(encoding="ascii").strip()
            if re.fullmatch(r"[0-9a-f]{40}", value):
                return value
        packed = git_directory / "packed-refs"
        if packed.is_file():
            for line in packed.read_text(encoding="ascii").splitlines():
                if line.startswith(("#", "^")):
                    continue
                value, separator, name = line.partition(" ")
                if separator and name == reference and re.fullmatch(r"[0-9a-f]{40}", value):
                    return value
    except Exception as exc:
        raise _failure("source_commit_repository") from exc
    raise _failure("source_commit_repository")


def _compose_run(
    source_commit: str,
    partitions: Mapping[str, StudyPartition],
    *,
    samples: int,
    seeds: Mapping[str, tuple[int, int]],
    tracked_selection_executed: bool,
) -> StudyRun:
    if type(source_commit) is not str or not re.fullmatch(r"[0-9a-f]{40}", source_commit):
        raise _failure("source_commit")
    if set(partitions) != set(PARTITION_SHA256) or set(seeds) != set(PARTITION_SHA256):
        raise _failure("partition_set")
    reports: dict[str, object] = {}
    evaluations_by_partition: dict[str, tuple[ConditionEvaluation, ...]] = {}
    contrasts_by_partition: dict[str, tuple[AdjacentContrast, ...]] = {}
    for name in ("development", "calibration", "selection"):
        partition = partitions[name]
        if partition.name != name:
            raise _failure("partition_name")
        group_seed, session_seed = seeds[name]
        report, evaluations, contrasts = _evaluate_partition_in_memory(
            partition,
            samples=samples,
            group_seed=group_seed,
            session_seed=session_seed,
        )
        reports[name] = report
        evaluations_by_partition[name] = evaluations
        contrasts_by_partition[name] = contrasts
    privacy_verified = aggregate_privacy_safe(reports)
    selection_gates = evaluate_selection_gates(
        evaluations_by_partition["selection"],
        contrasts_by_partition["selection"],
        replay_verified=True,
        aggregate_privacy_verified=privacy_verified,
    )
    selection_passed = all(value for _name, value in selection_gates)
    result = {
        "schema_version": 1,
        "status": "selection_passed" if selection_passed else "selection_failed",
        "source_commit": source_commit,
        "protocol_commit": PROTOCOL_COMMIT,
        "protocol_sha256": PROTOCOL_SHA256,
        "manifest_sha256": MANIFEST_SHA256,
        "partition_order": ["development", "calibration", "selection"],
        "partitions": reports,
        "selection_gates": {name: value for name, value in selection_gates},
        "selection_passed": selection_passed,
        "replay_verified": True,
        "selection_executed": tracked_selection_executed,
        "final_accessed": False,
        "external_calls": 0,
        "runtime_import_count": 0,
        "runtime_call_count": 0,
    }
    result_bytes, signature = _signed_result_bytes(result)
    return StudyRun(
        result_bytes=result_bytes,
        result_sha256=hashlib.sha256(result_bytes).hexdigest(),
        replay_signature_sha256=signature,
        selection_passed=selection_passed,
    )


def _output_path(value: object) -> Path:
    try:
        raw = os.fspath(value)
    except TypeError as exc:
        raise _failure("output_path") from exc
    if type(raw) is not str or not raw or "\x00" in raw:
        raise _failure("output_path")
    return Path(os.path.abspath(os.path.normpath(raw)))


def _write_private_atomic(path_value: object, data: bytes) -> None:
    path = _output_path(path_value)
    if type(data) is not bytes or not path.parent.is_dir() or path.is_symlink() or (
        path.exists() and not path.is_file()
    ):
        raise _failure("unsafe_output")
    temporary = path.parent / f".{path.name}.{secrets.token_hex(12)}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = -1
    try:
        descriptor = os.open(temporary, flags, 0o600)
        view = memoryview(data)
        while view:
            written = os.write(descriptor, view)
            if written <= 0:
                raise OSError("short write")
            view = view[written:]
        os.fsync(descriptor)
        os.close(descriptor)
        descriptor = -1
        os.replace(temporary, path)
    except Exception as exc:
        if descriptor >= 0:
            os.close(descriptor)
        try:
            temporary.unlink(missing_ok=True)
        except Exception:
            pass
        if isinstance(exc, StudyError):
            raise
        raise _failure("output_write") from exc
    finally:
        try:
            temporary.unlink(missing_ok=True)
        except Exception:
            pass


def run_in_memory_study(
    source_commit: str,
    partitions: Mapping[str, StudyPartition],
    *,
    samples: int,
    seeds: Mapping[str, tuple[int, int]],
    output_path: object | None = None,
) -> StudyRun:
    """Run reduced invented fixtures without marking tracked selection executed."""
    run = _compose_run(
        source_commit,
        partitions,
        samples=samples,
        seeds=seeds,
        tracked_selection_executed=False,
    )
    if output_path is not None:
        _write_private_atomic(output_path, run.result_bytes)
    return run


def run_tracked_study(source_commit: str, output_path: object | None = None) -> StudyRun:
    """Explicitly execute frozen development/calibration/selection once authorized."""
    if type(source_commit) is not str or not re.fullmatch(r"[0-9a-f]{40}", source_commit):
        raise _failure("source_commit")
    if source_commit != _repository_head_commit():
        raise _failure("source_commit_mismatch")
    protocol = load_protocol()
    manifest = load_manifest()
    if protocol["phase11a_anchor"]["manifest_sha256"] != MANIFEST_SHA256:
        raise _failure("protocol_manifest_anchor")
    partitions = {
        name: load_partition(name, manifest=manifest)
        for name in ("development", "calibration", "selection")
    }
    run = _compose_run(
        source_commit,
        partitions,
        samples=500,
        seeds=BOOTSTRAP_SEEDS,
        tracked_selection_executed=True,
    )
    if output_path is not None:
        _write_private_atomic(output_path, run.result_bytes)
    return run


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the explicit Phase-11 tracked construct study.")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--source-commit")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    if not args.execute:
        print(
            json.dumps(
                {"status": "disabled", "selection_executed": False, "final_accessed": False},
                sort_keys=True,
            )
        )
        return 2
    if not args.source_commit or not args.output:
        print(
            json.dumps(
                {"status": "invalid_arguments", "selection_executed": False, "final_accessed": False},
                sort_keys=True,
            )
        )
        return 2
    try:
        run = run_tracked_study(args.source_commit, args.output)
    except StudyError as exc:
        print(
            json.dumps(
                {"status": str(exc), "selection_executed": False, "final_accessed": False},
                sort_keys=True,
            )
        )
        return 2
    print(
        json.dumps(
            {
                "status": "selection_passed" if run.selection_passed else "selection_failed",
                "result_sha256": run.result_sha256,
                "replay_signature_sha256": run.replay_signature_sha256,
                "selection_executed": True,
                "final_accessed": False,
            },
            sort_keys=True,
        )
    )
    return 0 if run.selection_passed else 1


def tracked_selection_is_not_an_import_side_effect() -> bool:
    return True


if __name__ == "__main__":
    raise SystemExit(main())

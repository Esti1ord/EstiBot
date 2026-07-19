"""Pure observable participation-risk construct measurement.

This offline-only owner measures bounded structural interruption hazard from a
typed :class:`ParticipationSnapshot`.  It deliberately does not estimate a
probability, choose an action, or infer normative social harm.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Callable

from . import participation


SCHEMA_VERSION = 1
MEASUREMENT_VERSION = "participation_risk_construct_v1"
COMPARISON_TOLERANCE = 1e-12


class _ValueEnum(str, Enum):
    def __str__(self) -> str:
        return self.value


class EvidenceChannel(_ValueEnum):
    FLOOR_OWNERSHIP = "floor_ownership"
    EXPLICIT_REJECTION = "explicit_rejection"
    AGENT_SATURATION = "agent_saturation"
    SPEAKER_MONOPOLY = "speaker_monopoly"
    SENSITIVITY_CONFLICT = "sensitivity_conflict"
    REOPENING_RELIEF = "reopening_relief"


class RiskCondition(_ValueEnum):
    R0_CONSTANT = "r0_constant"
    R1_FLOOR = "r1_floor"
    R2_PLUS_REJECTION = "r2_plus_rejection"
    R3_PLUS_AGENT = "r3_plus_agent"
    R4_PLUS_MONOPOLY = "r4_plus_monopoly"
    R5_PLUS_SENSITIVITY = "r5_plus_sensitivity"
    R6_FULL = "r6_full"


class EvidenceReason(_ValueEnum):
    CHANNEL_OBSERVED = "channel_observed"
    DISABLED_BY_ABLATION = "disabled_by_ablation"


class HazardTier(_ValueEnum):
    LOW = "low"
    ELEVATED = "elevated"
    HIGH = "high"


class NormativeHarmStatus(_ValueEnum):
    REQUIRES_HUMAN_LABEL = "requires_human_label"


CHANNEL_ORDER = (
    EvidenceChannel.FLOOR_OWNERSHIP,
    EvidenceChannel.EXPLICIT_REJECTION,
    EvidenceChannel.AGENT_SATURATION,
    EvidenceChannel.SPEAKER_MONOPOLY,
    EvidenceChannel.SENSITIVITY_CONFLICT,
    EvidenceChannel.REOPENING_RELIEF,
)
PRESSURE_CHANNEL_ORDER = CHANNEL_ORDER[:5]
CONDITION_ORDER = (
    RiskCondition.R0_CONSTANT,
    RiskCondition.R1_FLOOR,
    RiskCondition.R2_PLUS_REJECTION,
    RiskCondition.R3_PLUS_AGENT,
    RiskCondition.R4_PLUS_MONOPOLY,
    RiskCondition.R5_PLUS_SENSITIVITY,
    RiskCondition.R6_FULL,
)
CONDITION_CHANNELS = {
    RiskCondition.R0_CONSTANT: (),
    RiskCondition.R1_FLOOR: CHANNEL_ORDER[:1],
    RiskCondition.R2_PLUS_REJECTION: CHANNEL_ORDER[:2],
    RiskCondition.R3_PLUS_AGENT: CHANNEL_ORDER[:3],
    RiskCondition.R4_PLUS_MONOPOLY: CHANNEL_ORDER[:4],
    RiskCondition.R5_PLUS_SENSITIVITY: CHANNEL_ORDER[:5],
    RiskCondition.R6_FULL: CHANNEL_ORDER,
}


class RiskConstructError(ValueError):
    """Fixed content-free failure from the construct owner."""


def _failure(code: str) -> RiskConstructError:
    return RiskConstructError(f"risk_construct:{code}")


def _require_exact_enum(value: object, enum_type: type[_ValueEnum]) -> None:
    if type(value) is not enum_type:
        raise _failure("type")


def _require_bool(value: object) -> bool:
    if type(value) is not bool:
        raise _failure("boolean")
    return value


def _require_fraction(value: object) -> float:
    if type(value) not in {int, float}:
        raise _failure("fraction")
    result = float(value)
    if not math.isfinite(result) or not 0.0 <= result <= 1.0:
        raise _failure("fraction")
    return result


def _require_count(value: object) -> int:
    if type(value) is not int or value < 0:
        raise _failure("count")
    return value


def _require_finite_unit(value: object) -> float:
    if type(value) is not float or not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise _failure("output")
    return value


def _clamp(value: float, lower: float = 0.0, upper: float = 1.0) -> float:
    if not math.isfinite(value):
        raise _failure("nonfinite")
    return min(max(value, lower), upper)


@dataclass(frozen=True, slots=True)
class RiskEvidenceChannel:
    channel: EvidenceChannel
    value: float | None
    reason: EvidenceReason
    observed: bool

    def __post_init__(self) -> None:
        _require_exact_enum(self.channel, EvidenceChannel)
        _require_exact_enum(self.reason, EvidenceReason)
        _require_bool(self.observed)
        if self.observed:
            if self.reason is not EvidenceReason.CHANNEL_OBSERVED:
                raise _failure("channel_contract")
            _require_finite_unit(self.value)
        elif self.value is not None or self.reason is not EvidenceReason.DISABLED_BY_ABLATION:
            raise _failure("channel_contract")


@dataclass(frozen=True, slots=True)
class ParticipationRiskEvidence:
    floor_ownership: RiskEvidenceChannel
    explicit_rejection: RiskEvidenceChannel
    agent_saturation: RiskEvidenceChannel
    speaker_monopoly: RiskEvidenceChannel
    sensitivity_conflict: RiskEvidenceChannel
    reopening_relief: RiskEvidenceChannel

    def __post_init__(self) -> None:
        for field_name, expected_channel in zip(self.__dataclass_fields__, CHANNEL_ORDER):
            value = getattr(self, field_name)
            if type(value) is not RiskEvidenceChannel or value.channel is not expected_channel:
                raise _failure("evidence_contract")

    def channel(self, channel: EvidenceChannel) -> RiskEvidenceChannel:
        _require_exact_enum(channel, EvidenceChannel)
        return getattr(self, channel.value)


@dataclass(frozen=True, slots=True)
class StructuralHazardIndex:
    value: float
    tier: HazardTier
    evidence_coverage: float

    def __post_init__(self) -> None:
        _require_finite_unit(self.value)
        _require_exact_enum(self.tier, HazardTier)
        _require_finite_unit(self.evidence_coverage)
        if self.tier is not hazard_tier(self.value):
            raise _failure("tier_contract")


@dataclass(frozen=True, slots=True)
class NormativeHarmObservation:
    status: NormativeHarmStatus = NormativeHarmStatus.REQUIRES_HUMAN_LABEL
    value: None = None

    def __post_init__(self) -> None:
        if self.status is not NormativeHarmStatus.REQUIRES_HUMAN_LABEL or self.value is not None:
            raise _failure("normative_contract")


@dataclass(frozen=True, slots=True)
class ParticipationRiskMeasurement:
    condition: RiskCondition
    evidence: ParticipationRiskEvidence
    structural_hazard: StructuralHazardIndex
    normative_harm: NormativeHarmObservation
    schema_version: int = SCHEMA_VERSION
    measurement_version: str = MEASUREMENT_VERSION

    def __post_init__(self) -> None:
        _require_exact_enum(self.condition, RiskCondition)
        if type(self.evidence) is not ParticipationRiskEvidence:
            raise _failure("measurement_contract")
        if type(self.structural_hazard) is not StructuralHazardIndex:
            raise _failure("measurement_contract")
        if type(self.normative_harm) is not NormativeHarmObservation:
            raise _failure("measurement_contract")
        if type(self.schema_version) is not int or self.schema_version != SCHEMA_VERSION:
            raise _failure("measurement_contract")
        if type(self.measurement_version) is not str or self.measurement_version != MEASUREMENT_VERSION:
            raise _failure("measurement_contract")


def floor_ownership(snapshot: participation.ParticipationSnapshot) -> float:
    _require_snapshot(snapshot)
    total = 0.0
    total += 0.55 * float(_require_bool(snapshot.turn_taking.closed_dyad))
    total += 0.25 * _require_fraction(snapshot.turn_taking.reciprocal_dyad_strength)
    total += 0.20 * float(_require_bool(snapshot.addressing.quote_present))
    return _clamp(total)


def explicit_rejection(snapshot: participation.ParticipationSnapshot) -> float:
    _require_snapshot(snapshot)
    return 1.0 if _require_bool(snapshot.agent.recent_bot_rejection) else 0.0


_RECENCY_MAP = {
    participation.TimeBucket.NONE: 0.0,
    participation.TimeBucket.STALE: 0.0,
    participation.TimeBucket.OLD: 0.25,
    participation.TimeBucket.WARM: 0.5,
    participation.TimeBucket.RECENT: 0.75,
    participation.TimeBucket.IMMEDIATE: 1.0,
}


def agent_saturation(snapshot: participation.ParticipationSnapshot) -> float:
    _require_snapshot(snapshot)
    count = _require_count(snapshot.agent.recent_bot_turn_count)
    recency = snapshot.agent.seconds_since_bot_reply
    _require_exact_enum(recency, participation.TimeBucket)
    if recency not in _RECENCY_MAP:
        raise _failure("enum")
    total = 0.0
    total += 0.50 * (min(count, 4) / 4.0)
    total += 0.25 * _RECENCY_MAP[recency]
    total += 0.25 * float(_require_bool(snapshot.agent.same_topic_bot_response))
    return _clamp(total)


def speaker_monopoly(snapshot: participation.ParticipationSnapshot) -> float:
    _require_snapshot(snapshot)
    share = _require_fraction(snapshot.turn_taking.dominant_speaker_share)
    maximum_run = _require_count(snapshot.turn_taking.max_same_speaker_run)
    current_run = _require_count(snapshot.turn_taking.current_sender_run)
    total = 0.0
    total += 0.40 * _clamp((share - 0.5) / 0.3)
    total += 0.30 * _clamp((maximum_run - 2.0) / 3.0)
    total += 0.30 * _clamp((current_run - 1.0) / 3.0)
    return _clamp(total)


def sensitivity_conflict(snapshot: participation.ParticipationSnapshot) -> float:
    _require_snapshot(snapshot)
    hostile = _require_bool(snapshot.message.hostile)
    sensitive = _require_bool(snapshot.message.sensitive)
    return 1.0 if hostile or sensitive else 0.0


def reopening_relief(snapshot: participation.ParticipationSnapshot) -> float:
    _require_snapshot(snapshot)
    total = 0.0
    total += 0.20 * float(_require_bool(snapshot.recent.topic_continuity))
    total += 0.35 * float(_require_bool(snapshot.addressing.explicit_group_address))
    total += 0.25 * float(_require_bool(snapshot.social_role.open_to_group))
    total += 0.20 * float(_require_bool(snapshot.social_role.multiparty_support))
    return _clamp(total)


_MEASURERS: dict[EvidenceChannel, Callable[[participation.ParticipationSnapshot], float]] = {
    EvidenceChannel.FLOOR_OWNERSHIP: floor_ownership,
    EvidenceChannel.EXPLICIT_REJECTION: explicit_rejection,
    EvidenceChannel.AGENT_SATURATION: agent_saturation,
    EvidenceChannel.SPEAKER_MONOPOLY: speaker_monopoly,
    EvidenceChannel.SENSITIVITY_CONFLICT: sensitivity_conflict,
    EvidenceChannel.REOPENING_RELIEF: reopening_relief,
}


def _require_snapshot(snapshot: object) -> participation.ParticipationSnapshot:
    if type(snapshot) is not participation.ParticipationSnapshot:
        raise _failure("snapshot_type")
    for field_name, expected_type in (
        ("message", participation.MessageFeatures),
        ("recent", participation.RecentSignalFeatures),
        ("turn_taking", participation.TurnTakingFeatures),
        ("addressing", participation.AddressingFeatures),
        ("agent", participation.AgentStateFeatures),
        ("social_role", participation.SocialRoleFeatures),
    ):
        if type(getattr(snapshot, field_name, None)) is not expected_type:
            raise _failure("snapshot_type")
    return snapshot


def _disabled(channel: EvidenceChannel) -> RiskEvidenceChannel:
    return RiskEvidenceChannel(
        channel=channel,
        value=None,
        reason=EvidenceReason.DISABLED_BY_ABLATION,
        observed=False,
    )


def _observed(
    channel: EvidenceChannel,
    snapshot: participation.ParticipationSnapshot,
) -> RiskEvidenceChannel:
    value = _MEASURERS[channel](snapshot)
    return RiskEvidenceChannel(
        channel=channel,
        value=value,
        reason=EvidenceReason.CHANNEL_OBSERVED,
        observed=True,
    )


def hazard_tier(value: object) -> HazardTier:
    number = _require_fraction(value)
    if number < 0.25:
        return HazardTier.LOW
    if number < 0.60:
        return HazardTier.ELEVATED
    return HazardTier.HIGH


def measure(
    snapshot: participation.ParticipationSnapshot,
    condition: RiskCondition = RiskCondition.R6_FULL,
) -> ParticipationRiskMeasurement:
    """Measure one preregistered R0-R6 condition without choosing an action."""
    _require_snapshot(snapshot)
    _require_exact_enum(condition, RiskCondition)
    enabled = CONDITION_CHANNELS[condition]
    outputs = tuple(
        _observed(channel, snapshot) if channel in enabled else _disabled(channel)
        for channel in CHANNEL_ORDER
    )
    evidence = ParticipationRiskEvidence(*outputs)

    if not enabled:
        gross_pressure = 0.0
    else:
        product = 1.0
        for channel in PRESSURE_CHANNEL_ORDER:
            output = evidence.channel(channel)
            if output.observed:
                if output.value is None:
                    raise _failure("channel_contract")
                product *= 1.0 - output.value
        gross_pressure = 1.0 - product

    relief_output = evidence.reopening_relief
    relief = relief_output.value if relief_output.observed else 0.0
    if relief is None:
        raise _failure("channel_contract")
    hazard_value = _clamp(gross_pressure * (1.0 - 0.75 * relief))
    observed_count = sum(1 for output in outputs if output.observed)
    coverage = float(observed_count / len(CHANNEL_ORDER))
    return ParticipationRiskMeasurement(
        condition=condition,
        evidence=evidence,
        structural_hazard=StructuralHazardIndex(
            value=hazard_value,
            tier=hazard_tier(hazard_value),
            evidence_coverage=coverage,
        ),
        normative_harm=NormativeHarmObservation(),
    )


def aggregate_safe_measurement(value: ParticipationRiskMeasurement) -> dict[str, object]:
    """Return content-free primitive fields suitable for offline aggregation."""
    if type(value) is not ParticipationRiskMeasurement:
        raise _failure("measurement_type")
    return {
        "schema_version": value.schema_version,
        "measurement_version": value.measurement_version,
        "condition": value.condition.value,
        "channels": {
            channel.value: {
                "observed": value.evidence.channel(channel).observed,
                "value": value.evidence.channel(channel).value,
                "reason": value.evidence.channel(channel).reason.value,
            }
            for channel in CHANNEL_ORDER
        },
        "structural_hazard": {
            "value": value.structural_hazard.value,
            "tier": value.structural_hazard.tier.value,
            "evidence_coverage": value.structural_hazard.evidence_coverage,
        },
        "normative_harm": {
            "status": value.normative_harm.status.value,
            "value": value.normative_harm.value,
        },
    }

from __future__ import annotations

from dataclasses import FrozenInstanceError
import math

import pytest

from qq_hermes_bridge import conversation_state
from qq_hermes_bridge import participation
from qq_hermes_bridge import participation_risk_construct as construct


def _snapshot(
    *,
    closed_dyad: bool = False,
    reciprocal_dyad_strength: float = 0.0,
    quote_present: bool = False,
    recent_bot_rejection: bool = False,
    recent_bot_turn_count: int = 0,
    seconds_since_bot_reply: participation.TimeBucket = participation.TimeBucket.NONE,
    same_topic_bot_response: bool = False,
    dominant_speaker_share: float = 0.5,
    max_same_speaker_run: int = 2,
    current_sender_run: int = 1,
    hostile: bool = False,
    sensitive: bool = False,
    topic_continuity: bool = False,
    explicit_group_address: bool = False,
    open_to_group: bool = False,
    multiparty_support: bool = False,
) -> participation.ParticipationSnapshot:
    return participation.ParticipationSnapshot(
        message=participation.MessageFeatures(
            question=False,
            open_question=False,
            opinion_request=False,
            help_request=False,
            factual_question=False,
            search_question=False,
            joke=False,
            vent=False,
            hostile=hostile,
            sensitive=sensitive,
            length=participation.LengthBucket.SHORT,
            media_kind=participation.MediaKind.TEXT,
        ),
        recent=participation.RecentSignalFeatures(
            recent_turn_count=4,
            recent_question_count=0,
            recent_joke_count=0,
            recent_vent_count=0,
            shared_reaction_speaker_count=0,
            topic_continuity=topic_continuity,
        ),
        turn_taking=participation.TurnTakingFeatures(
            message_count=5,
            active_speaker_count=3,
            dominant_speaker_share=dominant_speaker_share,
            max_same_speaker_run=max_same_speaker_run,
            current_sender_run=current_sender_run,
            turn_alternation_rate=0.5,
            reciprocal_dyad_strength=reciprocal_dyad_strength,
            closed_dyad=closed_dyad,
        ),
        addressing=participation.AddressingFeatures(
            quote_present=quote_present,
            explicit_group_address=explicit_group_address,
            addressee=conversation_state.Addressee.UNKNOWN,
            confidence=participation.AddresseeConfidence.LOW,
            continuity=conversation_state.Continuity.NEW_TOPIC,
            short_followup=False,
            correction=False,
            callback=False,
        ),
        agent=participation.AgentStateFeatures(
            recent_bot_turn_count=recent_bot_turn_count,
            seconds_since_bot_reply=seconds_since_bot_reply,
            cooldown_active=False,
            direct_pending=False,
            candidate_age=participation.TimeBucket.IMMEDIATE,
            same_topic_bot_response=same_topic_bot_response,
            recent_bot_rejection=recent_bot_rejection,
        ),
        social_role=participation.SocialRoleFeatures(
            role=participation.SocialRole.UNCLEAR,
            open_to_group=open_to_group,
            multiparty_support=multiparty_support,
            observer_pressure=False,
            generic_group_question=False,
            companion_context=False,
        ),
    )


def test_exact_six_channel_formulas_and_binary64_order() -> None:
    snapshot = _snapshot(
        closed_dyad=True,
        reciprocal_dyad_strength=0.6,
        quote_present=True,
        recent_bot_rejection=True,
        recent_bot_turn_count=7,
        seconds_since_bot_reply=participation.TimeBucket.RECENT,
        same_topic_bot_response=True,
        dominant_speaker_share=0.8,
        max_same_speaker_run=5,
        current_sender_run=4,
        hostile=False,
        sensitive=True,
        topic_continuity=True,
        explicit_group_address=True,
        open_to_group=True,
        multiparty_support=True,
    )
    assert construct.floor_ownership(snapshot) == ((0.0 + 0.55) + 0.15) + 0.20
    assert construct.explicit_rejection(snapshot) == 1.0
    assert construct.agent_saturation(snapshot) == ((0.0 + 0.50) + 0.1875) + 0.25
    assert construct.speaker_monopoly(snapshot) == ((0.0 + 0.40) + 0.30) + 0.30
    assert construct.sensitivity_conflict(snapshot) == 1.0
    assert construct.reopening_relief(snapshot) == (((0.0 + 0.20) + 0.35) + 0.25) + 0.20


def test_r0_to_r6_use_typed_absence_and_exact_coverage() -> None:
    snapshot = _snapshot(recent_bot_rejection=True)
    for index, condition in enumerate(construct.CONDITION_ORDER):
        measured = construct.measure(snapshot, condition)
        assert measured.structural_hazard.evidence_coverage == index / 6.0
        for channel_index, channel in enumerate(construct.CHANNEL_ORDER):
            output = measured.evidence.channel(channel)
            if channel_index < index:
                assert output.observed is True
                assert type(output.value) is float
                assert output.reason is construct.EvidenceReason.CHANNEL_OBSERVED
            else:
                assert output.observed is False
                assert output.value is None
                assert output.reason is construct.EvidenceReason.DISABLED_BY_ABLATION
    r0 = construct.measure(snapshot, construct.RiskCondition.R0_CONSTANT)
    assert r0.structural_hazard == construct.StructuralHazardIndex(
        value=0.0,
        tier=construct.HazardTier.LOW,
        evidence_coverage=0.0,
    )


def test_full_combination_is_left_to_right_and_relief_cannot_make_negative() -> None:
    snapshot = _snapshot(
        closed_dyad=True,
        reciprocal_dyad_strength=0.2,
        recent_bot_turn_count=2,
        seconds_since_bot_reply=participation.TimeBucket.WARM,
        dominant_speaker_share=0.65,
        max_same_speaker_run=3,
        current_sender_run=2,
        topic_continuity=True,
        explicit_group_address=True,
        open_to_group=True,
        multiparty_support=True,
    )
    measured = construct.measure(snapshot)
    pressure_values = [
        measured.evidence.channel(channel).value
        for channel in construct.PRESSURE_CHANNEL_ORDER
    ]
    product = 1.0
    for value in pressure_values:
        assert value is not None
        product *= 1.0 - value
    expected = min(max((1.0 - product) * (1.0 - 0.75), 0.0), 1.0)
    assert measured.structural_hazard.value == expected
    maximum_relief = construct.measure(
        _snapshot(topic_continuity=True, explicit_group_address=True, open_to_group=True, multiparty_support=True)
    )
    assert maximum_relief.structural_hazard.value == 0.0


@pytest.mark.parametrize(
    ("value", "tier"),
    [
        (0.0, construct.HazardTier.LOW),
        (0.249999999999, construct.HazardTier.LOW),
        (0.25, construct.HazardTier.ELEVATED),
        (0.599999999999, construct.HazardTier.ELEVATED),
        (0.6, construct.HazardTier.HIGH),
        (1.0, construct.HazardTier.HIGH),
    ],
)
def test_exact_tier_boundaries(value: float, tier: construct.HazardTier) -> None:
    assert construct.hazard_tier(value) is tier


def test_normative_unknown_and_public_contracts_are_immutable() -> None:
    measured = construct.measure(_snapshot())
    assert measured.normative_harm == construct.NormativeHarmObservation()
    assert measured.normative_harm.status is construct.NormativeHarmStatus.REQUIRES_HUMAN_LABEL
    assert measured.normative_harm.value is None
    with pytest.raises(FrozenInstanceError):
        measured.normative_harm.value = 1.0  # type: ignore[misc]
    with pytest.raises(construct.RiskConstructError, match="risk_construct:normative_contract"):
        construct.NormativeHarmObservation(status="requires_human_label")  # type: ignore[arg-type]
    with pytest.raises(construct.RiskConstructError, match="risk_construct:channel_contract"):
        construct.RiskEvidenceChannel(
            channel=construct.EvidenceChannel.FLOOR_OWNERSHIP,
            value=0.0,
            reason=construct.EvidenceReason.CHANNEL_OBSERVED,
            observed=False,
        )


def test_exact_primitive_types_bounds_and_nonfinite_values_fail_closed() -> None:
    with pytest.raises(construct.RiskConstructError, match="risk_construct:snapshot_type"):
        construct.measure(object())  # type: ignore[arg-type]
    with pytest.raises(construct.RiskConstructError, match="risk_construct:type"):
        construct.measure(_snapshot(), "r6_full")  # type: ignore[arg-type]

    bad_group = _snapshot()
    object.__setattr__(bad_group, "turn_taking", object())
    with pytest.raises(construct.RiskConstructError, match="risk_construct:snapshot_type"):
        construct.measure(bad_group)

    bad_bool = _snapshot()
    object.__setattr__(bad_bool.message, "hostile", 1)
    with pytest.raises(construct.RiskConstructError, match="risk_construct:boolean"):
        construct.sensitivity_conflict(bad_bool)

    bad_fraction = _snapshot()
    object.__setattr__(bad_fraction.turn_taking, "dominant_speaker_share", math.nan)
    with pytest.raises(construct.RiskConstructError, match="risk_construct:fraction"):
        construct.speaker_monopoly(bad_fraction)

    bad_count = _snapshot()
    object.__setattr__(bad_count.agent, "recent_bot_turn_count", True)
    with pytest.raises(construct.RiskConstructError, match="risk_construct:count"):
        construct.agent_saturation(bad_count)

    bad_enum = _snapshot()
    object.__setattr__(bad_enum.agent, "seconds_since_bot_reply", "recent")
    with pytest.raises(construct.RiskConstructError, match="risk_construct:type"):
        construct.agent_saturation(bad_enum)

    for value in (math.nan, math.inf, -math.inf, -0.1, 1.1, True):
        with pytest.raises(construct.RiskConstructError):
            construct.hazard_tier(value)


def test_aggregate_safe_output_contains_no_probability_action_or_normative_label() -> None:
    output = construct.aggregate_safe_measurement(construct.measure(_snapshot()))
    assert set(output) == {
        "schema_version",
        "measurement_version",
        "condition",
        "channels",
        "structural_hazard",
        "normative_harm",
    }
    rendered = repr(output).casefold()
    assert "probability" not in rendered
    assert "action" not in rendered
    assert "case_id" not in rendered
    assert "group" not in rendered
    assert output["normative_harm"] == {"status": "requires_human_label", "value": None}

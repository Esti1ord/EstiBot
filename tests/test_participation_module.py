import inspect
from dataclasses import FrozenInstanceError

import pytest

from qq_hermes_bridge import conversation_state
from qq_hermes_bridge import participation as p


def turn(speaker, text, ts, *, bot=False):
    return p.ParticipationTurn(speaker, text, ts, bot)


def candidate(current, recent=(), **kwargs):
    return p.CandidateInput(current=current, recent=tuple(recent), **kwargs)


@pytest.mark.parametrize(
    ("kwargs", "expected"),
    [
        ({"allowed_group": False, "duplicate": True}, p.CandidateEligibility.DISALLOWED_GROUP),
        ({"duplicate": True, "command": True}, p.CandidateEligibility.DUPLICATE),
        ({"system_event": True}, p.CandidateEligibility.SYSTEM_EVENT),
        ({"bot_sender": True}, p.CandidateEligibility.BOT_SENDER),
        ({"command": True}, p.CandidateEligibility.COMMAND),
        ({"direct_request": True}, p.CandidateEligibility.DIRECT_REQUEST),
        ({"hard_block": True}, p.CandidateEligibility.HARD_BLOCK),
        ({}, p.CandidateEligibility.ELIGIBLE),
    ],
)
def test_candidate_eligibility_has_fixed_routing_precedence(kwargs, expected):
    assert p.candidate_eligibility(p.EligibilityInput(**kwargs)) is expected


def test_candidate_and_turn_contracts_are_bounded_and_repr_safe():
    current = turn("private-speaker", "有人知道怎么弄吗", 3)
    value = candidate(current, [turn("other-private", "前情", 1)])

    rendered = repr(value) + repr(current)

    assert "private-speaker" not in rendered
    assert "other-private" not in rendered
    assert "有人知道" not in rendered
    with pytest.raises(ValueError):
        turn("p", "x" * (p.MAX_TURN_TEXT_CHARS + 1), 1)
    with pytest.raises(ValueError):
        candidate(current, [turn(f"p{i}", "x", i) for i in range(p.MAX_WINDOW_TURNS)])
    with pytest.raises(ValueError):
        candidate(current, [turn("p2", "later", 4)])


def test_snapshot_extracts_current_and_recent_signals_without_content_diagnostics():
    value = candidate(
        turn("p3", "大家有人知道今天比赛结果吗", 30),
        [
            turn("p1", "刚才比赛挺离谱哈哈", 10),
            turn("p2", "笑死", 20),
        ],
    )

    snapshot = p.build_snapshot(value)
    diagnostics = p.snapshot_diagnostics(snapshot)

    assert snapshot.message.question is True
    assert snapshot.message.open_question is True
    assert snapshot.message.search_question is True
    assert snapshot.recent.recent_joke_count == 2
    assert snapshot.recent.shared_reaction_speaker_count == 2
    assert snapshot.addressing.addressee is conversation_state.Addressee.GROUP
    assert snapshot.addressing.confidence is p.AddresseeConfidence.HIGH
    rendered = repr(snapshot) + repr(diagnostics)
    assert "比赛结果" not in rendered
    assert "p1" not in rendered


def test_sensitive_signal_is_caller_owned_and_forces_risk_sensitive_silence():
    value = candidate(
        turn("p1", "普通措辞", 1),
        sensitive_context=True,
    )

    snapshot = p.build_snapshot(value)
    decision = p.decide(p.AblationArm.A4_AGENT_STATE, value, snapshot=snapshot)

    assert snapshot.message.sensitive is True
    assert decision.speak is False
    assert decision.reason is p.ParticipationReason.SENSITIVE_CONTEXT


def test_turn_taking_distinguishes_solo_closed_dyad_and_multiparty_chat():
    solo = p.build_snapshot(candidate(
        turn("p1", "第四条", 4),
        [turn("p1", "第一条", 1), turn("p1", "第二条", 2), turn("p1", "第三条", 3)],
    ))
    dyad = p.build_snapshot(candidate(
        turn("p2", "你说呢", 4),
        [turn("p1", "A", 1), turn("p2", "B", 2), turn("p1", "C", 3)],
    ))
    group = p.build_snapshot(candidate(
        turn("p4", "大家怎么看", 4),
        [turn("p1", "A", 1), turn("p2", "B", 2), turn("p3", "C", 3)],
    ))

    assert solo.turn_taking.active_speaker_count == 1
    assert solo.turn_taking.dominant_speaker_share == 1.0
    assert solo.turn_taking.max_same_speaker_run == 4
    assert solo.turn_taking.closed_dyad is False
    assert dyad.turn_taking.turn_alternation_rate == 1.0
    assert dyad.turn_taking.reciprocal_dyad_strength == 1.0
    assert dyad.turn_taking.closed_dyad is True
    assert group.turn_taking.active_speaker_count == 4
    assert group.turn_taking.closed_dyad is False


def test_addressing_and_continuity_use_shared_enums():
    quoted = p.build_snapshot(candidate(
        turn("p2", "这个不对，应该改成另一个", 2),
        [turn("p1", "原说法", 1)],
        quote_present=True,
    ))
    callback = p.build_snapshot(candidate(
        turn("p2", "刚才那个呢", 2),
        [turn("p1", "刚才那个", 1)],
        callback_signal=True,
    ))

    assert quoted.addressing.addressee is conversation_state.Addressee.QUOTED_SENDER
    assert quoted.addressing.confidence is p.AddresseeConfidence.HIGH
    assert quoted.addressing.continuity is conversation_state.Continuity.CORRECTION
    assert callback.addressing.continuity is conversation_state.Continuity.CALLBACK


@pytest.mark.parametrize(
    ("age", "bucket"),
    [
        (0, p.TimeBucket.IMMEDIATE),
        (10, p.TimeBucket.RECENT),
        (30, p.TimeBucket.WARM),
        (60, p.TimeBucket.OLD),
        (180, p.TimeBucket.STALE),
    ],
)
def test_candidate_age_is_bounded_and_bucketed(age, bucket):
    snapshot = p.build_snapshot(candidate(turn("p1", "有人知道吗", 1), candidate_age_seconds=age))
    assert snapshot.agent.candidate_age is bucket


def test_agent_state_is_separate_from_human_turn_structure():
    snapshot = p.build_snapshot(candidate(
        turn("p2", "还有人知道吗", 4),
        [
            turn("p1", "有人知道吗", 1),
            turn("bot", "之前回过", 2, bot=True),
            turn("p3", "我也想知道", 3),
        ],
        seconds_since_bot_reply=20,
        cooldown_active=True,
        direct_pending=True,
        same_topic_bot_response=True,
    ))

    assert snapshot.turn_taking.message_count == 3
    assert snapshot.turn_taking.active_speaker_count == 3
    assert snapshot.agent.recent_bot_turn_count == 1
    assert snapshot.agent.seconds_since_bot_reply is p.TimeBucket.IMMEDIATE
    assert snapshot.agent.cooldown_active is True
    assert snapshot.agent.direct_pending is True
    assert snapshot.agent.same_topic_bot_response is True


def test_participation_module_has_no_runtime_or_side_effecting_imports():
    source = inspect.getsource(p)
    forbidden = (
        "import runtime",
        "from .runtime",
        "import sqlite3",
        "import requests",
        "import httpx",
        "import socket",
        "import asyncio",
        "import subprocess",
        "open(",
        "os.getenv",
    )
    assert not any(item in source for item in forbidden)


def test_always_baselines_share_one_decision_contract():
    value = candidate(turn("p1", "普通消息", 1))

    silent = p.decide(p.AblationArm.B0_ALWAYS_SILENT, value)
    speak = p.decide(p.AblationArm.B1_ALWAYS_SPEAK, value)

    assert silent.speak is False
    assert silent.reason is p.ParticipationReason.ALWAYS_SILENT
    assert speak.speak is True
    assert speak.reason is p.ParticipationReason.ALWAYS_SPEAK
    assert type(silent) is type(speak) is p.ParticipationDecision


def test_frozen_current_heuristic_delegates_to_canonical_score_and_hides_keywords():
    value = candidate(
        turn("p4", "大家有没有人懂技术问题", 16),
        [
            turn("p1", "技术", 1),
            turn("p2", "我也想知道", 6),
            turn("p3", "有人会吗", 11),
        ],
    )
    config = p.FrozenHeuristicConfig(
        threshold=20,
        window_seconds=20,
        topic_keywords=("技术",),
        light_keywords=("笑死",),
    )

    decision = p.decide(p.AblationArm.B2_CURRENT_HEURISTIC, value, heuristic_config=config)

    assert decision.speak is True
    assert decision.reason is p.ParticipationReason.HEURISTIC_THRESHOLD
    assert decision.helpful_score >= config.threshold
    assert "技术" not in repr(config)


def test_b2_applies_existing_queue_age_direct_priority_and_cooldown_gates():
    base = dict(
        current=turn("p4", "大家有没有人知道", 16),
        recent=(turn("p1", "A", 1), turn("p2", "B", 6), turn("p3", "C", 11)),
    )
    config = p.FrozenHeuristicConfig(threshold=1)

    direct = p.decide(p.AblationArm.B2_CURRENT_HEURISTIC, p.CandidateInput(**base, direct_pending=True), heuristic_config=config)
    cooldown = p.decide(p.AblationArm.B2_CURRENT_HEURISTIC, p.CandidateInput(**base, cooldown_active=True), heuristic_config=config)
    stale = p.decide(p.AblationArm.B2_CURRENT_HEURISTIC, p.CandidateInput(**base, candidate_age_seconds=46), heuristic_config=config)

    assert direct.reason is p.ParticipationReason.DIRECT_PENDING
    assert cooldown.reason is p.ParticipationReason.COOLDOWN
    assert stale.reason is p.ParticipationReason.STALE
    assert not direct.speak and not cooldown.speak and not stale.speak


def test_a2_adds_closed_dyad_penalty_that_a1_cannot_see():
    value = candidate(
        turn("p2", "你觉得怎么选", 4),
        [turn("p1", "A", 1), turn("p2", "B", 2), turn("p1", "C", 3)],
    )

    a1 = p.decide(p.AblationArm.A1_RECENT_SIGNALS, value)
    a2 = p.decide(p.AblationArm.A2_TURN_TAKING, value)

    assert a1.speak is True
    assert a2.speak is False
    assert a2.interruption_penalty > a1.interruption_penalty


def test_a3_adds_quote_target_penalty_that_a2_cannot_see():
    value = candidate(
        turn("p3", "你觉得怎么选", 3),
        [turn("p1", "A", 1), turn("p2", "B", 2)],
        quote_present=True,
    )

    a2 = p.decide(p.AblationArm.A2_TURN_TAKING, value)
    a3 = p.decide(p.AblationArm.A3_ADDRESSING, value)

    assert a2.speak is True
    assert a3.speak is False
    assert a3.addressee is conversation_state.Addressee.QUOTED_SENDER


@pytest.mark.parametrize(
    ("kwargs", "reason"),
    [
        ({"direct_pending": True}, p.ParticipationReason.DIRECT_PENDING),
        ({"cooldown_active": True}, p.ParticipationReason.COOLDOWN),
        ({"candidate_age_seconds": 180}, p.ParticipationReason.STALE),
    ],
)
def test_a4_adds_agent_hard_gates_that_a3_cannot_see(kwargs, reason):
    base = dict(
        current=turn("p3", "大家有人知道怎么弄吗", 3),
        recent=(turn("p1", "A", 1), turn("p2", "B", 2)),
    )
    value = p.CandidateInput(**base, **kwargs)

    a3 = p.decide(p.AblationArm.A3_ADDRESSING, value)
    a4 = p.decide(p.AblationArm.A4_AGENT_STATE, value)

    assert a3.speak is True
    assert a4.speak is False
    assert a4.reason is reason


def test_a4_recent_bot_occupancy_suppresses_without_changing_a3():
    value = candidate(
        turn("p3", "大家有人知道怎么弄吗", 5),
        [
            turn("bot", "之前回过", 1, bot=True),
            turn("p1", "A", 2),
            turn("bot", "又回过", 3, bot=True),
            turn("p2", "B", 4),
        ],
        seconds_since_bot_reply=10,
    )

    a3 = p.decide(p.AblationArm.A3_ADDRESSING, value)
    a4 = p.decide(p.AblationArm.A4_AGENT_STATE, value)

    assert a3.speak is True
    assert a4.speak is False
    assert a4.reason is p.ParticipationReason.RECENT_BOT_PARTICIPATION


@pytest.mark.parametrize(
    ("text", "act"),
    [
        ("有人知道怎么弄吗", conversation_state.ReplyMode.ANSWER),
        ("笑死", conversation_state.ReplyMode.BANTER),
        ("累死了", conversation_state.ReplyMode.COMFORT),
        ("普通补充", conversation_state.ReplyMode.PROACTIVE),
    ],
)
def test_policy_proposes_shared_reply_act_without_generating_language(text, act):
    decision = p.decide(p.AblationArm.A0_CURRENT_MESSAGE, candidate(turn("p1", text, 1)))
    assert decision.reply_act is act


def test_decision_output_is_content_safe_and_not_misnamed_as_probability():
    value = candidate(turn("private-person", "私密问题内容", 1))
    decision = p.decide(p.AblationArm.A4_AGENT_STATE, value)
    diagnostics = p.decision_diagnostics(decision)
    rendered = repr(decision) + repr(diagnostics)

    assert "private-person" not in rendered
    assert "私密问题内容" not in rendered
    assert not any("prob" in key or "calibr" in key for key in diagnostics)


def test_risk_policy_default_preserves_existing_a4_decision():
    value = candidate(
        turn("p3", "大家觉得怎么选", 3),
        [turn("p1", "A", 1), turn("p2", "B", 2)],
    )

    implicit = p.decide(p.AblationArm.A4_AGENT_STATE, value)
    explicit = p.decide(
        p.AblationArm.A4_AGENT_STATE,
        value,
        risk_config=p.RiskPolicyConfig(threshold=28),
    )

    assert implicit == explicit


def test_risk_policy_threshold_changes_only_threshold_admission():
    value = candidate(
        turn("p3", "大家觉得怎么选", 3),
        [turn("p1", "A", 1), turn("p2", "B", 2)],
    )

    permissive = p.decide(
        p.AblationArm.A4_AGENT_STATE,
        value,
        risk_config=p.RiskPolicyConfig(threshold=20),
    )
    strict = p.decide(
        p.AblationArm.A4_AGENT_STATE,
        value,
        risk_config=p.RiskPolicyConfig(threshold=80),
    )

    assert permissive.utility == strict.utility
    assert permissive.speak is True
    assert strict.speak is False
    assert permissive.threshold == 20
    assert strict.threshold == 80


@pytest.mark.parametrize("value", [-1, float("nan"), float("inf"), 101, "28"])
def test_risk_policy_threshold_rejects_invalid_values(value):
    with pytest.raises((TypeError, ValueError)):
        p.RiskPolicyConfig(threshold=value)


def test_social_role_snapshot_distinguishes_helper_banter_companion_and_observer():
    helper = p.build_snapshot(candidate(
        turn("p3", "群里谁能帮忙看看吗", 3),
        [turn("p1", "我卡住了", 1), turn("p2", "我也不会", 2)],
        explicit_group_address=True,
    ))
    banter = p.build_snapshot(candidate(
        turn("p4", "哈哈这轮更离谱", 4),
        [turn("p1", "哈哈", 1), turn("p2", "笑死", 2), turn("p3", "绷不住", 3)],
    ))
    companion = p.build_snapshot(candidate(
        turn("p3", "大家今天都累死了吧", 3),
        [turn("p1", "累死了", 1), turn("p2", "我也顶不住", 2)],
        explicit_group_address=True,
    ))
    observer = p.build_snapshot(candidate(
        turn("p1", "这下怎么办", 4),
        [turn("p1", "先试了", 1), turn("p1", "又改了", 2), turn("p1", "还是不行", 3)],
    ))

    assert helper.social_role.role is p.SocialRole.HELPER
    assert banter.social_role.role is p.SocialRole.BANTER_PEER
    assert companion.social_role.role is p.SocialRole.COMPANION
    assert observer.social_role.role is p.SocialRole.OBSERVER


def test_a5_suppresses_recent_rejection_and_solo_observer_without_changing_a4():
    rejected = candidate(
        turn("p3", "大家谁能再帮忙看看", 4),
        [turn("bot", "我来补充", 1, bot=True), turn("p1", "先别插话", 2), turn("p2", "我再试试", 3)],
        explicit_group_address=True,
        seconds_since_bot_reply=20,
        recent_bot_rejection=True,
    )
    solo = candidate(
        turn("p1", "这下怎么办", 4),
        [turn("p1", "先试了", 1), turn("p1", "又改了", 2), turn("p1", "还是不行", 3)],
    )
    config = p.RiskPolicyConfig(threshold=16)

    rejected_a4 = p.decide(p.AblationArm.A4_AGENT_STATE, rejected, risk_config=config)
    rejected_a5 = p.decide(p.AblationArm.A5_SOCIAL_ROLE, rejected, risk_config=config)
    solo_a4 = p.decide(p.AblationArm.A4_AGENT_STATE, solo, risk_config=config)
    solo_a5 = p.decide(p.AblationArm.A5_SOCIAL_ROLE, solo, risk_config=config)

    assert rejected_a4.speak is True
    assert rejected_a5.speak is False
    assert rejected_a5.reason is p.ParticipationReason.RECENT_BOT_REJECTION
    assert solo_a4.speak is True
    assert solo_a5.speak is False
    assert solo_a5.reason is p.ParticipationReason.ROLE_OBSERVER


@pytest.mark.parametrize(
    "value",
    [
        candidate(
            turn("p3", "群里谁能帮忙看看", 3),
            [turn("p1", "卡住了", 1), turn("p2", "我也不会", 2)],
            explicit_group_address=True,
        ),
        candidate(
            turn("p4", "哈哈这轮更离谱", 4),
            [turn("p1", "哈哈", 1), turn("p2", "笑死", 2), turn("p3", "绷不住", 3)],
        ),
        candidate(
            turn("p3", "大家今天都累死了吧", 3),
            [turn("p1", "累死了", 1), turn("p2", "我也顶不住", 2)],
            explicit_group_address=True,
        ),
    ],
)
def test_a5_keeps_valid_helper_banter_and_companion_opportunities(value):
    decision = p.decide(
        p.AblationArm.A5_SOCIAL_ROLE,
        value,
        risk_config=p.RiskPolicyConfig(threshold=16),
    )

    assert decision.speak is True


def test_recent_rejection_is_typed_and_hidden_from_earlier_arm_behavior():
    base = candidate(turn("p1", "大家谁能帮忙", 1), explicit_group_address=True)
    rejected = candidate(
        turn("p1", "大家谁能帮忙", 1),
        explicit_group_address=True,
        recent_bot_rejection=True,
    )

    assert p.decide(p.AblationArm.A4_AGENT_STATE, base) == p.decide(
        p.AblationArm.A4_AGENT_STATE,
        rejected,
    )
    with pytest.raises(TypeError):
        candidate(turn("p1", "x", 1), recent_bot_rejection=1)


def test_social_role_policy_config_supports_factorial_ablation_with_default_parity():
    rejected = candidate(
        turn("p3", "大家谁能再帮忙看看", 4),
        [turn("bot", "我来补充", 1, bot=True), turn("p1", "先别插话", 2), turn("p2", "我再试试", 3)],
        explicit_group_address=True,
        seconds_since_bot_reply=20,
        recent_bot_rejection=True,
    )
    solo = candidate(
        turn("p1", "这下怎么办", 4),
        [turn("p1", "先试了", 1), turn("p1", "又改了", 2), turn("p1", "还是不行", 3)],
    )
    threshold = p.RiskPolicyConfig(threshold=16)
    role_only = p.SocialRolePolicyConfig(apply_role=True, apply_recent_rejection=False)
    rejection_only = p.SocialRolePolicyConfig(apply_role=False, apply_recent_rejection=True)
    neither = p.SocialRolePolicyConfig(apply_role=False, apply_recent_rejection=False)

    assert p.decide(p.AblationArm.A5_SOCIAL_ROLE, rejected, risk_config=threshold) == p.decide(
        p.AblationArm.A5_SOCIAL_ROLE,
        rejected,
        risk_config=threshold,
        social_role_config=p.SocialRolePolicyConfig(),
    )
    assert p.decide(
        p.AblationArm.A5_SOCIAL_ROLE,
        rejected,
        risk_config=threshold,
        social_role_config=role_only,
    ).speak is True
    assert p.decide(
        p.AblationArm.A5_SOCIAL_ROLE,
        solo,
        risk_config=threshold,
        social_role_config=rejection_only,
    ).speak is True
    assert p.decide(
        p.AblationArm.A5_SOCIAL_ROLE,
        rejected,
        risk_config=threshold,
        social_role_config=rejection_only,
    ).reason is p.ParticipationReason.RECENT_BOT_REJECTION
    assert p.decide(
        p.AblationArm.A5_SOCIAL_ROLE,
        solo,
        risk_config=threshold,
        social_role_config=role_only,
    ).reason is p.ParticipationReason.ROLE_OBSERVER

    for arm in p.AblationArm:
        if arm is p.AblationArm.A5_SOCIAL_ROLE:
            continue
        assert p.decide(arm, rejected, risk_config=threshold) == p.decide(
            arm,
            rejected,
            risk_config=threshold,
            social_role_config=neither,
        )


def test_social_role_policy_config_requires_exact_booleans_and_typed_decide_input():
    config = p.SocialRolePolicyConfig()
    with pytest.raises(FrozenInstanceError):
        config.apply_role = False
    with pytest.raises(TypeError):
        p.SocialRolePolicyConfig(apply_role=1)
    with pytest.raises(TypeError):
        p.SocialRolePolicyConfig(apply_recent_rejection=0)
    with pytest.raises(TypeError):
        p.decide(
            p.AblationArm.A5_SOCIAL_ROLE,
            candidate(turn("p1", "大家谁能帮忙", 1), explicit_group_address=True),
            social_role_config={"apply_role": True},
        )


def test_social_role_resolver_config_is_immutable_typed_and_legacy_by_default():
    config = p.SocialRoleResolverConfig()
    assert config.implicit_public_floor is False
    with pytest.raises(FrozenInstanceError):
        config.implicit_public_floor = True
    with pytest.raises(TypeError):
        p.SocialRoleResolverConfig(implicit_public_floor=1)
    with pytest.raises(TypeError):
        p.decide(
            p.AblationArm.A5_SOCIAL_ROLE,
            candidate(turn("p1", "普通消息", 1)),
            social_role_resolver_config={"implicit_public_floor": True},
        )


def test_default_role_resolver_is_exact_legacy_a5_parity():
    values = (
        candidate(
            turn("p2", "这个问题还得麻烦帮忙梳理一下", 2),
            [turn("p1", "我试过常规办法", 1)],
        ),
        candidate(
            turn("p2", "今天好累，还是先缓一会儿更合适", 2),
            [turn("p1", "我也忙了一天", 1)],
        ),
        candidate(
            turn("p1", "这个问题怎么办", 4),
            [turn("p1", "先试了", 1), turn("p1", "又改了", 2), turn("p1", "还是不行", 3)],
        ),
    )
    threshold = p.RiskPolicyConfig(threshold=16)
    for value in values:
        implicit = p.decide(p.AblationArm.A5_SOCIAL_ROLE, value, risk_config=threshold)
        explicit = p.decide(
            p.AblationArm.A5_SOCIAL_ROLE,
            value,
            risk_config=threshold,
            social_role_resolver_config=p.SocialRoleResolverConfig(),
        )
        assert implicit == explicit


def test_revised_resolver_recovers_safe_two_speaker_helper_and_companion():
    helper = candidate(
        turn("p2", "这个问题还得麻烦帮忙梳理一下", 2),
        [turn("p1", "我试过常规办法", 1)],
    )
    companion = candidate(
        turn("p2", "今天好累，还是先缓一会儿更合适", 2),
        [turn("p1", "我也忙了一天", 1)],
    )
    threshold = p.RiskPolicyConfig(threshold=16)
    revised = p.SocialRoleResolverConfig(implicit_public_floor=True)

    for value, expected_role in (
        (helper, p.SocialRole.HELPER),
        (companion, p.SocialRole.COMPANION),
    ):
        snapshot = p.build_snapshot(value)
        legacy = p.decide(p.AblationArm.A5_SOCIAL_ROLE, value, snapshot=snapshot, risk_config=threshold)
        treatment = p.decide(
            p.AblationArm.A5_SOCIAL_ROLE,
            value,
            snapshot=snapshot,
            risk_config=threshold,
            social_role_resolver_config=revised,
        )
        assert snapshot.social_role.role is p.SocialRole.UNCLEAR
        assert p._resolved_social_role(snapshot, revised) is expected_role
        assert legacy.speak is False
        assert treatment.speak is True


def test_revised_resolver_treats_safe_generic_group_question_as_helper():
    value = candidate(
        turn("p2", "大家目前倾向哪种方案？", 2),
        [turn("p1", "我先列了两个选项", 1)],
        explicit_group_address=True,
    )
    snapshot = p.build_snapshot(value)
    revised = p.SocialRoleResolverConfig(implicit_public_floor=True)

    assert snapshot.social_role.role is p.SocialRole.UNCLEAR
    assert p._resolved_social_role(snapshot, revised) is p.SocialRole.HELPER


def test_revised_resolver_keeps_observer_pressure_above_implicit_openness():
    revised = p.SocialRoleResolverConfig(implicit_public_floor=True)
    values = (
        candidate(
            turn("p1", "这个问题麻烦帮忙看看", 4),
            [turn("p1", "先试了", 1), turn("p1", "又改了", 2), turn("p1", "还是不行", 3)],
        ),
        candidate(
            turn("p2", "这个问题麻烦帮忙看看", 4),
            [turn("p1", "第一步", 1), turn("p2", "第二步", 2), turn("p1", "第三步", 3)],
        ),
        candidate(
            turn("p2", "这个问题麻烦帮忙看看", 2),
            [turn("p1", "前文", 1)],
            quote_present=True,
        ),
        candidate(
            turn("p2", "妈的，这个问题麻烦帮忙看看", 2),
            [turn("p1", "前文", 1)],
        ),
        candidate(
            turn("p2", "这个问题麻烦帮忙看看", 2),
            [turn("p1", "前文", 1)],
            sensitive_context=True,
        ),
    )
    for value in values:
        snapshot = p.build_snapshot(value)
        assert snapshot.social_role.observer_pressure is True
        assert p._resolved_social_role(snapshot, revised) is p.SocialRole.OBSERVER


def test_revised_role_resolver_does_not_change_a0_through_a4():
    value = candidate(
        turn("p2", "这个问题还得麻烦帮忙梳理一下", 2),
        [turn("p1", "我试过常规办法", 1)],
    )
    revised = p.SocialRoleResolverConfig(implicit_public_floor=True)
    for arm in (
        p.AblationArm.A0_CURRENT_MESSAGE,
        p.AblationArm.A1_RECENT_SIGNALS,
        p.AblationArm.A2_TURN_TAKING,
        p.AblationArm.A3_ADDRESSING,
        p.AblationArm.A4_AGENT_STATE,
    ):
        assert p.decide(arm, value) == p.decide(
            arm,
            value,
            social_role_resolver_config=revised,
        )


def test_group_address_can_keep_a_quoted_opening_out_of_observer_role():
    value = candidate(
        turn("p3", "大家看他这个问题该怎么弄", 3),
        [turn("p1", "我这里一直失败", 1), turn("p2", "我也不确定", 2)],
        quote_present=True,
        explicit_group_address=True,
    )

    snapshot = p.build_snapshot(value)

    assert snapshot.social_role.open_to_group is True
    assert snapshot.social_role.role is p.SocialRole.HELPER

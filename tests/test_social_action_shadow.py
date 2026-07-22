from __future__ import annotations

import importlib.util
import json
from dataclasses import replace
from pathlib import Path

import pytest

from qq_hermes_bridge import conversation_state, metrics, participation
from qq_hermes_bridge import participation_shadow
from qq_hermes_bridge import social_action_shadow as social_shadow


GROUP_ID = 246810
BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def _load_bridge():
    spec = importlib.util.spec_from_file_location("bridge_under_test_social_action_shadow", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _candidate(text: str, recent: tuple[tuple[str, str], ...]) -> participation.CandidateInput:
    return participation.CandidateInput(
        current=participation.ParticipationTurn(
            speaker_key="p9",
            text=text,
            observed_at=float(len(recent)),
        ),
        recent=tuple(
            participation.ParticipationTurn(
                speaker_key=speaker,
                text=turn_text,
                observed_at=float(index),
            )
            for index, (speaker, turn_text) in enumerate(recent)
        ),
    )


def _decision(
    arm: participation.AblationArm,
    *,
    speak: bool,
    reply_act: conversation_state.ReplyMode,
    addressee: conversation_state.Addressee = conversation_state.Addressee.GROUP,
) -> participation.ParticipationDecision:
    return participation.ParticipationDecision(
        arm=arm,
        speak=speak,
        reason=(
            participation.ParticipationReason.UTILITY_THRESHOLD
            if speak
            else participation.ParticipationReason.LOW_UTILITY
        ),
        helpful_score=30.0,
        interruption_penalty=0.0,
        ambiguity_penalty=0.0,
        cost_penalty=0.0,
        utility=30.0 if speak else 0.0,
        threshold=participation_shadow.RISK_THRESHOLD,
        reply_act=reply_act,
        addressee=addressee,
    )


def _upstream(
    a5: participation.ParticipationDecision,
    *,
    production_speak: bool = False,
    role: participation.SocialRole = participation.SocialRole.HELPER,
) -> participation_shadow.ParticipationShadowObservation:
    return participation_shadow.ParticipationShadowObservation(
        production_speak=production_speak,
        a4=_decision(
            participation.AblationArm.A4_AGENT_STATE,
            speak=False,
            reply_act=a5.reply_act,
            addressee=a5.addressee,
        ),
        a5=a5,
        social_role=role,
        latency_ms=1.0,
    )


def _active_observer(**kwargs) -> social_shadow.SocialActionShadowObserver:
    return social_shadow.SocialActionShadowObserver(
        social_shadow.SocialActionShadowConfig(enabled=True, upstream_active=True),
        **kwargs,
    )


def _actual_case(
    text: str,
    recent: tuple[tuple[str, str], ...],
    *,
    production_speak: bool = False,
):
    candidate = _candidate(text, recent)
    snapshot = participation.build_snapshot(candidate)
    risk = participation.RiskPolicyConfig(threshold=participation_shadow.RISK_THRESHOLD)
    a4 = participation.decide(
        participation.AblationArm.A4_AGENT_STATE,
        candidate,
        snapshot=snapshot,
        risk_config=risk,
    )
    a5 = participation.decide(
        participation.AblationArm.A5_SOCIAL_ROLE,
        candidate,
        snapshot=snapshot,
        risk_config=risk,
        social_role_config=participation.SocialRolePolicyConfig(
            apply_role=True,
            apply_recent_rejection=False,
        ),
        social_role_resolver_config=participation.SocialRoleResolverConfig(
            implicit_public_floor=True,
        ),
    )
    upstream = participation_shadow.ParticipationShadowObservation(
        production_speak=production_speak,
        a4=a4,
        a5=a5,
        social_role=participation.resolved_social_role(
            snapshot,
            participation.SocialRoleResolverConfig(implicit_public_floor=True),
        ),
        latency_ms=1.0,
    )
    return candidate, snapshot, upstream


def _control() -> conversation_state.ReplyBrief:
    return conversation_state.ReplyBrief(
        mode=conversation_state.ReplyMode.PROACTIVE,
        addressee=conversation_state.Addressee.UNKNOWN,
        topic="private topic",
        stance=conversation_state.Stance.NEUTRAL,
        detail=conversation_state.DetailLevel.ONE_SENTENCE,
        social_risk=conversation_state.SocialRisk.MEDIUM,
        fact_mode=conversation_state.FactMode.SEARCHED,
        continuity=conversation_state.Continuity.CALLBACK,
        confidence=conversation_state.ConfidenceBand.LOW,
        reasons=(conversation_state.DecisionReason.PROACTIVE_INSERTION,),
    )


def test_default_off_and_upstream_inactive_do_not_construct_control(monkeypatch):
    candidate, snapshot, upstream = _actual_case(
        "大家这个 Python 接口怎么配？",
        (("p1", "刚才那个配置"), ("p2", "我也没弄懂")),
    )
    monkeypatch.setattr(
        conversation_state,
        "resolve_reply",
        lambda _value: (_ for _ in ()).throw(AssertionError("disabled path must not resolve")),
    )
    disabled = social_shadow.SocialActionShadowObserver()
    missing_upstream = social_shadow.SocialActionShadowObserver(
        social_shadow.SocialActionShadowConfig(enabled=True, upstream_active=False)
    )

    disabled.observe(candidate, snapshot, upstream)
    missing_upstream.observe(candidate, snapshot, upstream)

    assert disabled.summary()["observations"] == 0
    assert missing_upstream.summary()["observations"] == 0
    assert disabled.summary()["active"] is False
    assert missing_upstream.summary()["active"] is False


@pytest.mark.parametrize(
    ("mode", "technical", "stance", "detail"),
    [
        (conversation_state.ReplyMode.ANSWER, False, conversation_state.Stance.DIRECT, conversation_state.DetailLevel.ONE_SENTENCE),
        (conversation_state.ReplyMode.ANSWER, True, conversation_state.Stance.DIRECT, conversation_state.DetailLevel.SHORT_EXPLANATION),
        (conversation_state.ReplyMode.ACKNOWLEDGE, False, conversation_state.Stance.NEUTRAL, conversation_state.DetailLevel.FRAGMENT),
        (conversation_state.ReplyMode.BANTER, False, conversation_state.Stance.PLAYFUL, conversation_state.DetailLevel.FRAGMENT),
        (conversation_state.ReplyMode.COMFORT, False, conversation_state.Stance.EMPATHETIC, conversation_state.DetailLevel.ONE_SENTENCE),
        (conversation_state.ReplyMode.CLARIFY, False, conversation_state.Stance.TENTATIVE, conversation_state.DetailLevel.ONE_SENTENCE),
        (conversation_state.ReplyMode.DISAGREE, False, conversation_state.Stance.DIRECT, conversation_state.DetailLevel.ONE_SENTENCE),
        (conversation_state.ReplyMode.PROACTIVE, False, conversation_state.Stance.NEUTRAL, conversation_state.DetailLevel.ONE_SENTENCE),
    ],
)
def test_frozen_projection_changes_only_social_action_fields(mode, technical, stance, detail):
    control = _control()
    a5 = _decision(
        participation.AblationArm.A5_SOCIAL_ROLE,
        speak=True,
        reply_act=mode,
        addressee=conversation_state.Addressee.GROUP,
    )

    treatment = social_shadow.project_treatment_brief(
        control,
        a5,
        technical_question=technical,
    )

    assert treatment.mode is mode
    assert treatment.addressee is conversation_state.Addressee.GROUP
    assert treatment.stance is stance
    assert treatment.detail is detail
    for name in social_shadow.PRESERVED_FIELDS:
        assert getattr(treatment, name) == getattr(control, name)


@pytest.mark.parametrize("addressee", tuple(conversation_state.Addressee))
def test_projection_uses_exact_a5_addressee(addressee):
    control = _control()
    a5 = _decision(
        participation.AblationArm.A5_SOCIAL_ROLE,
        speak=True,
        reply_act=conversation_state.ReplyMode.ANSWER,
        addressee=addressee,
    )

    treatment = social_shadow.project_treatment_brief(
        control,
        a5,
        technical_question=False,
    )

    assert treatment.addressee is addressee


def test_technical_answer_detail_requires_a_technical_question():
    candidate = _candidate(
        "Python 接口配置记录",
        (("p1", "刚才那个配置"), ("p2", "我也看到了")),
    )
    snapshot = participation.build_snapshot(candidate)
    control, technical_question = social_shadow._control_brief(candidate, snapshot)
    a5 = _decision(
        participation.AblationArm.A5_SOCIAL_ROLE,
        speak=True,
        reply_act=conversation_state.ReplyMode.ANSWER,
    )

    treatment = social_shadow.project_treatment_brief(
        control,
        a5,
        technical_question=technical_question,
    )

    assert technical_question is False
    assert treatment.detail is conversation_state.DetailLevel.ONE_SENTENCE


def test_upstream_callback_reuses_exact_candidate_snapshot_and_a5_without_second_decision(monkeypatch):
    production = {"score": 80.0, "should_trigger": True, "reasons": [], "blocked": ""}
    built: list[participation.CandidateInput] = []
    decisions: list[tuple[participation.ParticipationDecision, participation.ParticipationSnapshot]] = []
    callbacks = []
    original_build = participation.build_snapshot
    original_decide = participation.decide
    social = _active_observer()

    def capture_build(value):
        built.append(value)
        return original_build(value)

    def capture_decide(*args, **kwargs):
        decision = original_decide(*args, **kwargs)
        decisions.append((decision, kwargs["snapshot"]))
        return decision

    def callback(candidate, snapshot, upstream):
        callbacks.append((candidate, snapshot, upstream))
        social.observe(candidate, snapshot, upstream)

    monkeypatch.setattr(participation, "build_snapshot", capture_build)
    monkeypatch.setattr(participation, "decide", capture_decide)
    observer = participation_shadow.ParticipationShadowObserver(
        participation_shadow.ParticipationShadowConfig(
            enabled=True,
            allowed_group_ids=frozenset({GROUP_ID}),
        ),
        on_structured_observation=callback,
    )

    returned = observer.observe(
        group_id=GROUP_ID,
        event={"user_id": 9, "message_id": 7, "message": "大家这个 Python 接口怎么配？"},
        current_text="大家这个 Python 接口怎么配？",
        recent_items=(
            {"user_id": 1, "text": "刚才那个配置"},
            {"user_id": 2, "text": "我也没弄懂"},
        ),
        production_result=production,
    )

    assert returned is production
    assert len(built) == 1
    assert len(decisions) == 2
    assert callbacks[0][0] is built[0]
    assert callbacks[0][1] is decisions[0][1]
    assert callbacks[0][1] is decisions[1][1]
    assert callbacks[0][2].a5 is decisions[1][0]
    assert social.summary()["eligibility"]["a5_speak"] == 1


def test_authored_replay_covers_answer_banter_comfort_generic_and_a5_silence():
    observed: list[social_shadow.SocialActionShadowObservation] = []
    clock = iter(value / 1000.0 for value in range(20)).__next__
    observer = _active_observer(on_observation=observed.append, monotonic=clock)
    cases = (
        ("大家这个 Python 接口怎么配？", (("p1", "刚才那个配置"), ("p2", "我也没弄懂")), True),
        ("哈哈笑死了", (("p1", "哈哈"), ("p2", "笑死")), False),
        ("大家今天真的好累，顶不住了", (("p1", "我也累"), ("p2", "今天都累")), False),
        ("大家求助，救一下", (("p1", "刚看到"), ("p2", "确实")), True),
        ("普通消息", (("p1", "甲"),), False),
    )
    for text, recent, production_speak in cases:
        candidate, snapshot, upstream = _actual_case(
            text,
            recent,
            production_speak=production_speak,
        )
        observer.observe(candidate, snapshot, upstream)

    assert [item.treatment_mode for item in observed] == [
        conversation_state.ReplyMode.ANSWER,
        conversation_state.ReplyMode.BANTER,
        conversation_state.ReplyMode.COMFORT,
        conversation_state.ReplyMode.PROACTIVE,
        None,
    ]
    summary = observer.summary()
    assert summary["observations"] == 5
    assert summary["eligibility"] == {"a5_speak": 4, "a5_silence": 1}
    assert summary["eligible_production_strata"] == {
        "production_speak": 2,
        "production_silence": 2,
    }
    assert summary["control_modes"]["proactive"] == 4
    assert summary["treatment_modes"]["answer"] == 1
    assert summary["treatment_modes"]["banter"] == 1
    assert summary["treatment_modes"]["comfort"] == 1
    assert summary["treatment_modes"]["proactive"] == 1
    assert summary["exact_matches"]["brief"] == 1
    assert summary["role_action_consistency"] == {"consistent": 3, "inconsistent": 1}
    assert all(summary["changed_fields"][name] == 0 for name in social_shadow.PRESERVED_FIELDS)


def test_projection_telemetry_and_clock_failures_are_fail_open(monkeypatch):
    candidate, snapshot, upstream = _actual_case(
        "大家这个 Python 接口怎么配？",
        (("p1", "刚才那个配置"), ("p2", "我也没弄懂")),
    )
    failing_projection = _active_observer()
    monkeypatch.setattr(
        conversation_state,
        "resolve_reply",
        lambda _value: (_ for _ in ()).throw(RuntimeError("PRIVATE TOPIC")),
    )
    assert failing_projection.observe(candidate, snapshot, upstream) is None
    assert failing_projection.summary()["errors"] == 1
    assert failing_projection.summary()["observations"] == 0

    monkeypatch.undo()
    telemetry_failure = _active_observer(
        on_observation=lambda _value: (_ for _ in ()).throw(RuntimeError("PRIVATE"))
    )
    telemetry_failure.observe(candidate, snapshot, upstream)
    assert telemetry_failure.summary()["observations"] == 1
    assert telemetry_failure.summary()["errors"] == 1

    calls = 0

    def broken_first_clock():
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError("PRIVATE CLOCK")
        return 1.0

    clock_failure = _active_observer(monotonic=broken_first_clock)
    clock_failure.observe(candidate, snapshot, upstream)
    assert clock_failure.summary()["observations"] == 1
    assert clock_failure.summary()["errors"] == 1
    assert clock_failure.summary()["latency_ms"]["max"] == 0.0

    aggregation_failure = _active_observer()
    monkeypatch.setattr(
        aggregation_failure.aggregate,
        "record",
        lambda _value: (_ for _ in ()).throw(RuntimeError("PRIVATE AGGREGATE")),
    )
    aggregation_failure.observe(candidate, snapshot, upstream)
    assert aggregation_failure.summary()["observations"] == 0
    assert aggregation_failure.summary()["errors"] == 1


def test_a5_silence_records_only_fixed_ineligibility_without_control(monkeypatch):
    candidate, snapshot, upstream = _actual_case("普通消息", (("p1", "甲"),))
    assert upstream.a5.speak is False
    monkeypatch.setattr(
        conversation_state,
        "resolve_reply",
        lambda _value: (_ for _ in ()).throw(AssertionError("A5 silence must not resolve")),
    )
    observer = _active_observer(monotonic=iter((0.0, 0.001)).__next__)

    observer.observe(candidate, snapshot, upstream)

    summary = observer.summary()
    assert summary["observations"] == 1
    assert summary["eligibility"] == {"a5_speak": 0, "a5_silence": 1}
    assert sum(summary["control_modes"].values()) == 0
    assert sum(summary["treatment_modes"].values()) == 0


def test_reset_clears_every_runtime_aggregate():
    candidate, snapshot, upstream = _actual_case(
        "大家这个 Python 接口怎么配？",
        (("p1", "刚才那个配置"), ("p2", "我也没弄懂")),
    )
    observer = _active_observer(monotonic=iter((0.0, 0.001)).__next__)
    observer.observe(candidate, snapshot, upstream)
    observer.record_error()

    observer.reset()

    summary = observer.summary()
    assert summary["observations"] == 0
    assert summary["errors"] == 0
    assert all(value == 0 for value in summary["eligibility"].values())
    assert all(value == 0 for value in summary["eligible_production_strata"].values())
    assert all(value == 0 for value in summary["control_modes"].values())
    assert all(value == 0 for value in summary["treatment_modes"].values())
    assert all(value == 0 for value in summary["changed_fields"].values())
    assert all(value == 0 for value in summary["exact_matches"].values())
    assert all(value == 0 for value in summary["role_action_consistency"].values())
    assert summary["latency_ms"]["count"] == 0
    assert summary["latency_ms"]["mean"] == 0.0
    assert summary["latency_ms"]["max"] == 0.0
    assert all(
        value == 0
        for value in summary["latency_ms"]["cumulative_buckets"].values()
    )


def test_admin_and_metrics_are_aggregate_only_without_group_labels():
    metrics.reset()
    metrics.configure(enabled=True, include_group_id_label=False)
    observer = _active_observer(
        on_observation=metrics.record_social_action_shadow_observation,
        on_error=metrics.record_social_action_shadow_error,
        monotonic=iter((0.0, 0.002)).__next__,
    )
    candidate, snapshot, upstream = _actual_case(
        "大家这个 Python 接口怎么配？ SECRET_TOPIC https://private.invalid",
        (("p1", "历史 SECRET_CHAT"), ("p2", "另一个 998877")),
    )

    observer.observe(candidate, snapshot, upstream)

    rendered = json.dumps(observer.summary(), ensure_ascii=False, sort_keys=True)
    prometheus = metrics.generate_latest()
    combined = rendered + prometheus
    assert "qq_hermes_social_action_shadow_observations_total 1" in prometheus
    assert 'qq_hermes_social_action_shadow_eligibility_total{status="a5_speak"} 1' in prometheus
    assert 'qq_hermes_social_action_shadow_mode_total{mode="answer",type="treatment"} 1' in prometheus
    assert "qq_hermes_social_action_shadow_latency_seconds_count 1" in prometheus
    for forbidden in (
        "SECRET_TOPIC", "SECRET_CHAT", "private.invalid", "998877",
        str(GROUP_ID), "group_id", "speaker_key", "topic_chars", "current_text",
    ):
        assert forbidden not in combined


def test_runtime_gate_requires_participation_and_never_changes_production(monkeypatch):
    monkeypatch.setenv("GROUP_IDS", str(GROUP_ID))
    monkeypatch.setenv("SOCIAL_ACTION_SHADOW_ENABLED", "true")
    monkeypatch.setenv("PARTICIPATION_SHADOW_ENABLED", "true")
    monkeypatch.setenv("PARTICIPATION_SHADOW_ALLOWED_GROUP_IDS", str(GROUP_ID))
    bridge = _load_bridge()
    production = {"score": 80.0, "should_trigger": True, "reasons": [], "blocked": ""}
    captured = []
    bridge.PARTICIPATION_SHADOW._on_structured_observation = (
        lambda *_args: (_ for _ in ()).throw(RuntimeError("PRIVATE CALLBACK"))
    )
    monkeypatch.setattr(bridge, "update_proactive_score", lambda *_args, **_kwargs: production)
    monkeypatch.setattr(
        bridge.handlers,
        "proactive_action_for_non_direct_reply",
        lambda _event, *, proactive, **_kwargs: captured.append(proactive) or {"proactive": proactive},
    )
    monkeypatch.setattr(
        bridge,
        "generate_text",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("model forbidden")),
    )
    monkeypatch.setattr(
        bridge,
        "orchestrate_search",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("search forbidden")),
    )
    monkeypatch.setattr(
        bridge,
        "send_group_msg",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("send forbidden")),
    )
    event = {
        "group_id": GROUP_ID,
        "user_id": 9,
        "message_id": 7,
        "message": "大家这个 Python 接口怎么配？",
    }

    result = bridge.select_proactive_route_action(event, GROUP_ID)

    assert bridge.SOCIAL_ACTION_SHADOW.summary()["active"] is True
    assert result["proactive"] is production
    assert captured == [production]
    assert bridge.PARTICIPATION_SHADOW.summary()["observations"] == 1
    assert bridge.PARTICIPATION_SHADOW.summary()["errors"] == 1

from __future__ import annotations

import ast
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path

import pytest

from qq_hermes_bridge import conversation_state, metrics, participation
from qq_hermes_bridge import participation_shadow, role_action_shadow
from qq_hermes_bridge import social_action_shadow


GROUP_ID = 246810
ROOT = Path(__file__).resolve().parents[1]
BRIDGE_PATH = ROOT / "bridge.py"
FIXTURE_PATH = ROOT / "tests/fixtures/role_action_reconciliation_challenge.json"
FIXTURE_SHA256 = "809219ab2c1e3f0c3c546229c1b77e06952ef89925a4bb55062572c0549e504a"


def _load_bridge():
    spec = importlib.util.spec_from_file_location("bridge_under_test_role_action_shadow", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _candidate(text: str = "大家求助，救一下") -> participation.CandidateInput:
    return participation.CandidateInput(
        current=participation.ParticipationTurn(
            speaker_key="p3",
            text=text,
            observed_at=2.0,
        ),
        recent=(
            participation.ParticipationTurn("p1", "刚看到", 0.0),
            participation.ParticipationTurn("p2", "确实", 1.0),
        ),
    )


def _decision(
    arm: participation.AblationArm,
    *,
    reply_act: conversation_state.ReplyMode,
    speak: bool = True,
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
        addressee=conversation_state.Addressee.GROUP,
    )


def _upstream(
    role: participation.SocialRole,
    *,
    reply_act: conversation_state.ReplyMode = conversation_state.ReplyMode.PROACTIVE,
    production_speak: bool = False,
    a5_speak: bool = True,
    a5_arm: participation.AblationArm = participation.AblationArm.A5_SOCIAL_ROLE,
) -> participation_shadow.ParticipationShadowObservation:
    return participation_shadow.ParticipationShadowObservation(
        production_speak=production_speak,
        a4=_decision(participation.AblationArm.A4_AGENT_STATE, reply_act=reply_act),
        a5=_decision(
            a5_arm,
            reply_act=reply_act,
            speak=a5_speak,
        ),
        social_role=role,
        latency_ms=1.0,
    )


def _brief(
    mode: conversation_state.ReplyMode,
    *,
    stance: conversation_state.Stance = conversation_state.Stance.NEUTRAL,
    detail: conversation_state.DetailLevel = conversation_state.DetailLevel.ONE_SENTENCE,
) -> conversation_state.ReplyBrief:
    return conversation_state.ReplyBrief(
        mode=mode,
        addressee=conversation_state.Addressee.QUOTED_SENDER,
        topic="private sentinel topic",
        stance=stance,
        detail=detail,
        social_risk=conversation_state.SocialRisk.MEDIUM,
        fact_mode=conversation_state.FactMode.SEARCHED,
        continuity=conversation_state.Continuity.CALLBACK,
        confidence=conversation_state.ConfidenceBand.LOW,
        reasons=(
            conversation_state.DecisionReason.PROACTIVE_INSERTION,
            conversation_state.DecisionReason.QUOTED_TARGET,
        ),
    )


def _active_observer(**kwargs) -> role_action_shadow.RoleActionShadowObserver:
    return role_action_shadow.RoleActionShadowObserver(
        role_action_shadow.RoleActionShadowConfig(enabled=True, upstream_active=True),
        **kwargs,
    )


def _fixture() -> dict[str, object]:
    raw = FIXTURE_PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == FIXTURE_SHA256
    return json.loads(raw)


def test_committed_challenge_fixture_passes_without_mutation():
    payload = _fixture()
    assert payload["schema_version"] == 1
    assert payload["baseline_commit"] == "417dd6e"
    assert payload["frozen_before_implementation"] is True
    passed = 0
    for case in payload["cases"]:
        role = participation.SocialRole(case["role"])
        control = _brief(
            conversation_state.ReplyMode(case["control_mode"]),
            stance=conversation_state.Stance(case["control_stance"]),
            detail=conversation_state.DetailLevel(case["control_detail"]),
        )
        result = role_action_shadow.reconcile_role_action(
            role,
            control,
            technical_question=case["technical_question"],
        )
        assert result.outcome == case["expected_outcome"], case["id"]
        if case["expected_treatment_mode"] is None:
            assert result.treatment is None, case["id"]
        else:
            assert result.treatment is not None, case["id"]
            assert result.treatment.mode.value == case["expected_treatment_mode"], case["id"]
            assert result.treatment.stance.value == case["expected_stance"], case["id"]
            assert result.treatment.detail.value == case["expected_detail"], case["id"]
            for name in role_action_shadow.PROTECTED_FIELDS:
                assert getattr(result.treatment, name) == getattr(control, name), case["id"]
            if result.outcome == "unchanged":
                assert result.treatment is control, case["id"]
        passed += 1
    assert passed == 17
    assert hashlib.sha256(FIXTURE_PATH.read_bytes()).hexdigest() == FIXTURE_SHA256


def test_fixture_driven_aggregate_has_frozen_outcomes_and_consistency():
    payload = _fixture()
    observer = _active_observer(
        monotonic=iter(value / 1000.0 for value in range(40)).__next__
    )
    candidate = _candidate()
    snapshot = participation.build_snapshot(candidate)
    for index, case in enumerate(payload["cases"]):
        role = participation.SocialRole(case["role"])
        treatment = _brief(
            conversation_state.ReplyMode(case["control_mode"]),
            stance=conversation_state.Stance(case["control_stance"]),
            detail=conversation_state.DetailLevel(case["control_detail"]),
        )
        observer.observe(
            candidate,
            snapshot,
            _upstream(
                role,
                reply_act=treatment.mode,
                production_speak=index % 2 == 0,
            ),
            _brief(conversation_state.ReplyMode.PROACTIVE),
            treatment,
            case["technical_question"],
        )

    summary = observer.summary()
    assert summary["observations"] == 17
    assert summary["errors"] == 0
    assert summary["outcomes"] == {
        "unchanged": 7,
        "remapped": 7,
        "no_eligible_action": 3,
    }
    assert summary["consistency"] == {
        "before_consistent": 5,
        "before_inconsistent": 12,
        "after_consistent": 15,
        "after_inconsistent": 2,
    }
    assert summary["changed_fields"]["mode"] == 7
    assert summary["changed_fields"]["stance"] == 7
    assert summary["changed_fields"]["detail"] == 5
    assert all(
        summary["changed_fields"][name] == 0
        for name in role_action_shadow.PROTECTED_FIELDS
    )
    assert summary["roles"] == {
        "helper": 4,
        "banter_peer": 3,
        "companion": 3,
        "observer": 3,
        "unclear": 4,
    }
    assert summary["production_strata"] == {
        "production_speak": 9,
        "production_silence": 8,
    }
    assert summary["latency_ms"]["mean"] == 1.0


def test_aligned_and_unclear_briefs_remain_exact_objects():
    aligned = _brief(
        conversation_state.ReplyMode.ANSWER,
        stance=conversation_state.Stance.TENTATIVE,
        detail=conversation_state.DetailLevel.FRAGMENT,
    )
    aligned_result = role_action_shadow.reconcile_role_action(
        participation.SocialRole.HELPER,
        aligned,
        technical_question=True,
    )
    unclear_result = role_action_shadow.reconcile_role_action(
        participation.SocialRole.UNCLEAR,
        aligned,
        technical_question=True,
    )

    assert aligned_result.outcome == "unchanged"
    assert aligned_result.treatment is aligned
    assert unclear_result.outcome == "unchanged"
    assert unclear_result.treatment is aligned
    assert unclear_result.changed_fields == ()
    assert unclear_result.before_consistent is False
    assert unclear_result.after_consistent is False


def test_observer_has_no_eligible_treatment_for_every_current_action():
    for mode in conversation_state.ReplyMode:
        result = role_action_shadow.reconcile_role_action(
            participation.SocialRole.OBSERVER,
            _brief(mode),
            technical_question=True,
        )
        assert result.outcome == "no_eligible_action"
        assert result.treatment is None
        assert result.before_consistent is False
        assert result.after_consistent is True


def test_phase02_helper_is_the_only_stance_detail_realization_owner(monkeypatch):
    control = _brief(conversation_state.ReplyMode.PROACTIVE)
    calls = []
    original = social_action_shadow.realize_action_brief

    def capture(*args, **kwargs):
        calls.append((args, kwargs))
        return original(*args, **kwargs)

    monkeypatch.setattr(social_action_shadow, "realize_action_brief", capture)
    result = role_action_shadow.reconcile_role_action(
        participation.SocialRole.HELPER,
        control,
        technical_question=True,
    )

    assert len(calls) == 1
    assert calls[0][0][0] is control
    assert calls[0][0][1] is conversation_state.ReplyMode.ANSWER
    assert calls[0][1]["addressee"] is control.addressee
    assert calls[0][1]["technical_question"] is True
    assert result.treatment.detail is conversation_state.DetailLevel.SHORT_EXPLANATION


def test_exact_phase01_phase02_objects_flow_without_recomputation(monkeypatch):
    built = []
    decisions = []
    resolutions = []
    controls = []
    treatments = []
    structured = []
    original_build = participation.build_snapshot
    original_decide = participation.decide
    original_resolve = conversation_state.resolve_reply
    original_control = social_action_shadow._control_brief
    original_project = social_action_shadow.project_treatment_brief
    role_observer = _active_observer()

    def capture_build(value):
        built.append(value)
        return original_build(value)

    def capture_decide(*args, **kwargs):
        result = original_decide(*args, **kwargs)
        decisions.append((result, kwargs["snapshot"]))
        return result

    def capture_resolve(value):
        resolutions.append(value)
        return original_resolve(value)

    def capture_control(*args, **kwargs):
        result = original_control(*args, **kwargs)
        controls.append(result)
        return result

    def capture_project(*args, **kwargs):
        result = original_project(*args, **kwargs)
        treatments.append(result)
        return result

    def role_callback(*args):
        structured.append(args)
        role_observer.observe(*args)

    social_observer = social_action_shadow.SocialActionShadowObserver(
        social_action_shadow.SocialActionShadowConfig(enabled=True, upstream_active=True),
        on_structured_observation=role_callback,
    )
    participation_observer = participation_shadow.ParticipationShadowObserver(
        participation_shadow.ParticipationShadowConfig(
            enabled=True,
            allowed_group_ids=frozenset({GROUP_ID}),
        ),
        on_structured_observation=social_observer.observe,
    )
    monkeypatch.setattr(participation, "build_snapshot", capture_build)
    monkeypatch.setattr(participation, "decide", capture_decide)
    monkeypatch.setattr(conversation_state, "resolve_reply", capture_resolve)
    monkeypatch.setattr(social_action_shadow, "_control_brief", capture_control)
    monkeypatch.setattr(
        social_action_shadow,
        "project_treatment_brief",
        capture_project,
    )
    production = {"score": 80.0, "should_trigger": True, "reasons": [], "blocked": ""}

    returned = participation_observer.observe(
        group_id=GROUP_ID,
        event={"user_id": 3, "message_id": 7, "message": "大家求助，救一下"},
        current_text="大家求助，救一下",
        recent_items=(
            {"user_id": 1, "text": "刚看到"},
            {"user_id": 2, "text": "确实"},
        ),
        production_result=production,
    )

    assert returned is production
    assert len(built) == 1
    assert len(decisions) == 2
    assert len(resolutions) == 1
    assert len(controls) == 1
    assert len(treatments) == 1
    assert len(structured) == 1
    candidate, snapshot, upstream, phase2_control, phase2_treatment, technical = structured[0]
    assert candidate is built[0]
    assert snapshot is decisions[0][1]
    assert snapshot is decisions[1][1]
    assert upstream.a5 is decisions[1][0]
    assert phase2_control is controls[0][0]
    assert phase2_treatment is treatments[0]
    assert phase2_control.mode is conversation_state.ReplyMode.PROACTIVE
    assert phase2_treatment.mode is conversation_state.ReplyMode.PROACTIVE
    assert technical is False
    assert role_observer.summary()["outcomes"]["remapped"] == 1


def test_default_off_and_upstream_inactive_do_not_validate_or_observe():
    disabled = role_action_shadow.RoleActionShadowObserver()
    upstream_inactive = role_action_shadow.RoleActionShadowObserver(
        role_action_shadow.RoleActionShadowConfig(enabled=True, upstream_active=False)
    )

    disabled.observe(None, None, None, None, None, None)
    upstream_inactive.observe(None, None, None, None, None, None)

    assert disabled.summary()["observations"] == 0
    assert upstream_inactive.summary()["observations"] == 0
    assert disabled.summary()["active"] is False
    assert upstream_inactive.summary()["active"] is False


@pytest.mark.parametrize(
    "upstream",
    (
        _upstream(participation.SocialRole.UNCLEAR, a5_speak=False),
        _upstream(
            participation.SocialRole.UNCLEAR,
            a5_arm=participation.AblationArm.A4_AGENT_STATE,
        ),
    ),
)
def test_owner_rejects_non_a5_speak_inputs_without_observation(upstream):
    candidate = _candidate()
    snapshot = participation.build_snapshot(candidate)
    observer = _active_observer()

    observer.observe(
        candidate,
        snapshot,
        upstream,
        _brief(conversation_state.ReplyMode.PROACTIVE),
        _brief(conversation_state.ReplyMode.PROACTIVE),
        False,
    )

    summary = observer.summary()
    assert summary["observations"] == 0
    assert summary["errors"] == 1


def test_runtime_registers_no_phase03_callback_when_gate_is_disabled(monkeypatch):
    monkeypatch.setenv("GROUP_IDS", str(GROUP_ID))
    monkeypatch.setenv("PARTICIPATION_SHADOW_ENABLED", "true")
    monkeypatch.setenv("PARTICIPATION_SHADOW_ALLOWED_GROUP_IDS", str(GROUP_ID))
    monkeypatch.setenv("SOCIAL_ACTION_SHADOW_ENABLED", "true")
    monkeypatch.setenv("ROLE_ACTION_SHADOW_ENABLED", "false")

    bridge = _load_bridge()

    assert bridge.ROLE_ACTION_SHADOW.summary()["active"] is False
    assert bridge.SOCIAL_ACTION_SHADOW._on_structured_observation is None


def test_projection_callback_clock_aggregate_and_metrics_fail_open(monkeypatch):
    candidate = _candidate()
    snapshot = participation.build_snapshot(candidate)
    upstream = _upstream(participation.SocialRole.HELPER)
    phase2_control = _brief(conversation_state.ReplyMode.PROACTIVE)
    phase2_treatment = _brief(conversation_state.ReplyMode.PROACTIVE)

    projection_failure = _active_observer()
    monkeypatch.setattr(
        social_action_shadow,
        "realize_action_brief",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("PRIVATE")),
    )
    projection_failure.observe(
        candidate, snapshot, upstream, phase2_control, phase2_treatment, False
    )
    assert projection_failure.summary()["errors"] == 1
    assert projection_failure.summary()["observations"] == 0
    monkeypatch.undo()

    telemetry_failure = _active_observer(
        on_observation=lambda _value: (_ for _ in ()).throw(RuntimeError("PRIVATE"))
    )
    telemetry_failure.observe(
        candidate, snapshot, upstream, phase2_control, phase2_treatment, False
    )
    assert telemetry_failure.summary()["observations"] == 1
    assert telemetry_failure.summary()["errors"] == 1

    first_calls = 0

    def broken_first_clock():
        nonlocal first_calls
        first_calls += 1
        if first_calls == 1:
            raise RuntimeError("PRIVATE")
        return 1.0

    first_clock = _active_observer(monotonic=broken_first_clock)
    first_clock.observe(
        candidate, snapshot, upstream, phase2_control, phase2_treatment, False
    )
    assert first_clock.summary()["observations"] == 1
    assert first_clock.summary()["errors"] == 1
    assert first_clock.summary()["latency_ms"]["max"] == 0.0

    second_clock = _active_observer(
        monotonic=iter((0.0,)).__next__,
    )
    second_clock.observe(
        candidate, snapshot, upstream, phase2_control, phase2_treatment, False
    )
    assert second_clock.summary()["observations"] == 1
    assert second_clock.summary()["errors"] == 1
    assert second_clock.summary()["latency_ms"]["max"] == 0.0

    aggregate_failure = _active_observer()
    monkeypatch.setattr(
        aggregate_failure.aggregate,
        "record",
        lambda _value: (_ for _ in ()).throw(RuntimeError("PRIVATE")),
    )
    aggregate_failure.observe(
        candidate, snapshot, upstream, phase2_control, phase2_treatment, False
    )
    assert aggregate_failure.summary()["observations"] == 0
    assert aggregate_failure.summary()["errors"] == 1

    hostile_aggregate = _active_observer()
    monkeypatch.setattr(
        hostile_aggregate.aggregate,
        "record",
        lambda _value: (_ for _ in ()).throw(RuntimeError("PRIVATE")),
    )
    monkeypatch.setattr(
        hostile_aggregate.aggregate,
        "record_error",
        lambda: (_ for _ in ()).throw(RuntimeError("PRIVATE")),
    )
    assert hostile_aggregate.observe(
        candidate, snapshot, upstream, phase2_control, phase2_treatment, False
    ) is None

    malicious_role_callback = social_action_shadow.SocialActionShadowObserver(
        social_action_shadow.SocialActionShadowConfig(enabled=True, upstream_active=True),
        on_structured_observation=(
            lambda *_args: (_ for _ in ()).throw(RuntimeError("PRIVATE CALLBACK"))
        ),
    )
    malicious_role_callback.observe(candidate, snapshot, upstream)
    assert malicious_role_callback.summary()["observations"] == 1
    assert malicious_role_callback.summary()["errors"] == 1


def test_reset_clears_every_aggregate_field():
    candidate = _candidate()
    snapshot = participation.build_snapshot(candidate)
    observer = _active_observer(monotonic=iter((0.0, 0.001)).__next__)
    observer.observe(
        candidate,
        snapshot,
        _upstream(participation.SocialRole.HELPER),
        _brief(conversation_state.ReplyMode.PROACTIVE),
        _brief(conversation_state.ReplyMode.PROACTIVE),
        False,
    )
    observer.record_error()

    observer.reset()

    summary = observer.summary()
    assert summary["observations"] == 0
    assert summary["errors"] == 0
    for key in (
        "production_strata", "roles", "control_modes", "treatment_modes",
        "outcomes", "changed_fields", "consistency",
    ):
        assert all(value == 0 for value in summary[key].values())
    assert summary["latency_ms"]["count"] == 0
    assert summary["latency_ms"]["mean"] == 0.0
    assert summary["latency_ms"]["max"] == 0.0
    assert all(
        value == 0
        for value in summary["latency_ms"]["cumulative_buckets"].values()
    )


def test_summary_failure_returns_fixed_content_free_admin_shape(monkeypatch):
    observer = _active_observer()
    monkeypatch.setattr(
        observer.aggregate,
        "snapshot",
        lambda _config: (_ for _ in ()).throw(RuntimeError("PRIVATE SUMMARY")),
    )

    summary = observer.summary()

    assert summary["enabled"] is True
    assert summary["active"] is True
    assert summary["observations"] == 0
    assert summary["errors"] == 1
    assert summary["content_hidden"] is True
    assert summary["identifiers_hidden"] is True
    assert "PRIVATE SUMMARY" not in json.dumps(summary, sort_keys=True)


def test_admin_and_prometheus_are_aggregate_only_even_with_group_labels_enabled():
    metrics.reset()
    metrics.configure(enabled=True, include_group_id_label=True)
    observer = _active_observer(
        on_observation=metrics.record_role_action_shadow_observation,
        on_error=metrics.record_role_action_shadow_error,
        monotonic=iter((0.0, 0.002)).__next__,
    )
    candidate = participation.CandidateInput(
        current=participation.ParticipationTurn(
            "p998877", "SECRET_TOPIC https://private.invalid", 1.0
        ),
        recent=(participation.ParticipationTurn("p112233", "SECRET_CHAT", 0.0),),
    )
    snapshot = participation.build_snapshot(candidate)
    observer.observe(
        candidate,
        snapshot,
        _upstream(participation.SocialRole.HELPER),
        _brief(conversation_state.ReplyMode.PROACTIVE),
        _brief(conversation_state.ReplyMode.PROACTIVE),
        False,
    )

    summary = json.dumps(observer.summary(), ensure_ascii=False, sort_keys=True)
    prometheus = metrics.generate_latest()
    combined = summary + prometheus
    assert "qq_hermes_role_action_shadow_observations_total 1" in prometheus
    assert 'qq_hermes_role_action_shadow_outcome_total{status="remapped"} 1' in prometheus
    assert 'qq_hermes_role_action_shadow_mode_total{mode="answer",type="treatment"} 1' in prometheus
    assert 'qq_hermes_role_action_shadow_consistency_total{stage="after",status="consistent"} 1' in prometheus
    assert "qq_hermes_role_action_shadow_latency_seconds_count 1" in prometheus
    for forbidden in (
        "SECRET_TOPIC", "SECRET_CHAT", "private.invalid", "998877", "112233",
        str(GROUP_ID), "group_id", "speaker_key", "private sentinel topic",
    ):
        assert forbidden not in combined


def test_runtime_role_action_shadow_never_changes_production_or_calls_downstream(monkeypatch):
    monkeypatch.setenv("GROUP_IDS", str(GROUP_ID))
    monkeypatch.setenv("PARTICIPATION_SHADOW_ENABLED", "true")
    monkeypatch.setenv("PARTICIPATION_SHADOW_ALLOWED_GROUP_IDS", str(GROUP_ID))
    monkeypatch.setenv("SOCIAL_ACTION_SHADOW_ENABLED", "true")
    monkeypatch.setenv("ROLE_ACTION_SHADOW_ENABLED", "true")
    bridge = _load_bridge()
    production = {"score": 80.0, "should_trigger": True, "reasons": [], "blocked": ""}
    captured = []
    resolver_calls = []
    original_resolve = bridge.conversation_state.resolve_reply
    monkeypatch.setattr(bridge, "update_proactive_score", lambda *_args, **_kwargs: production)
    monkeypatch.setattr(
        bridge.conversation_state,
        "resolve_reply",
        lambda value: resolver_calls.append(value) or original_resolve(value),
    )
    monkeypatch.setattr(
        bridge.handlers,
        "proactive_action_for_non_direct_reply",
        lambda _event, *, proactive, **_kwargs: captured.append(proactive) or {"proactive": proactive},
    )
    for name in (
        "build_proactive_prompt", "generate_text", "orchestrate_search",
        "enqueue_reply_intent", "send_group_msg",
    ):
        monkeypatch.setattr(
            bridge,
            name,
            lambda *_args, _name=name, **_kwargs: (
                _ for _ in ()
            ).throw(AssertionError(f"{_name} forbidden")),
        )
    event = {
        "group_id": GROUP_ID,
        "user_id": 3,
        "message_id": 7,
        "message": "大家求助，救一下",
    }

    result = bridge.select_proactive_route_action(event, GROUP_ID)

    assert result["proactive"] is production
    assert captured == [production]
    assert len(resolver_calls) == 1
    assert bridge.PARTICIPATION_SHADOW.summary()["observations"] == 1
    assert bridge.SOCIAL_ACTION_SHADOW.summary()["observations"] == 1
    assert bridge.ROLE_ACTION_SHADOW.summary()["observations"] == 1
    assert bridge.ROLE_ACTION_SHADOW.summary()["outcomes"]["remapped"] == 1
    admin_summary = bridge.build_admin_state()["role_action_shadow"]
    assert admin_summary == bridge.ROLE_ACTION_SHADOW.summary()
    assert admin_summary["content_hidden"] is True
    assert admin_summary["identifiers_hidden"] is True


def test_phase03_owner_has_no_forbidden_recomputation_or_capabilities():
    source = inspect.getsource(role_action_shadow)
    tree = ast.parse(source)
    called_names = {
        node.func.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    }
    assert "build_snapshot" not in called_names
    assert "decide" not in called_names
    assert "resolve_reply" not in called_names
    for forbidden in (
        "subprocess", "requests", "httpx", "Path(", "open(",
        "build_proactive_prompt", "generate_text", "orchestrate_search",
        "enqueue_reply_intent", "send_group_msg",
    ):
        assert forbidden not in source

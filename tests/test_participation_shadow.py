from __future__ import annotations

import json
import importlib.util
from dataclasses import replace
from pathlib import Path

from qq_hermes_bridge import conversation_state, metrics, participation
from qq_hermes_bridge import participation_shadow as shadow


GROUP_ID = 246810
BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"


def _load_bridge():
    spec = importlib.util.spec_from_file_location("bridge_under_test_participation_shadow", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _event(*, user_id: int = 9001, message_id: int = 77, text: str = "求助", reply: bool = False):
    message = []
    if reply:
        message.append({"type": "reply", "data": {"id": "11"}})
    message.append({"type": "text", "data": {"text": text}})
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": GROUP_ID,
        "user_id": user_id,
        "message_id": message_id,
        "message": message,
    }


def _observer(**kwargs) -> shadow.ParticipationShadowObserver:
    return shadow.ParticipationShadowObserver(
        shadow.ParticipationShadowConfig(enabled=True, allowed_group_ids=frozenset({GROUP_ID})),
        **kwargs,
    )


def _candidate(text: str = "求助", *, quote: bool = False) -> participation.CandidateInput:
    return participation.CandidateInput(
        current=participation.ParticipationTurn(
            speaker_key="p2", text=text, observed_at=1.0,
        ),
        recent=(
            participation.ParticipationTurn(
                speaker_key="p1", text="刚吃完饭", observed_at=0.0,
            ),
        ),
        quote_present=quote,
    )


def _decision(
    arm: participation.AblationArm,
    speak: bool,
    *,
    reply_act: conversation_state.ReplyMode = conversation_state.ReplyMode.ANSWER,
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
        helpful_score=20.0,
        interruption_penalty=0.0,
        ambiguity_penalty=0.0,
        cost_penalty=0.0,
        utility=20.0 if speak else 0.0,
        threshold=shadow.RISK_THRESHOLD,
        reply_act=reply_act,
        addressee=addressee,
    )


def test_disabled_or_non_allowlisted_shadow_is_a_true_noop(monkeypatch):
    production = {"score": 72.0, "should_trigger": True, "reasons": ["private-text"]}
    disabled = shadow.ParticipationShadowObserver()
    non_allowlisted = _observer()
    monkeypatch.setattr(
        participation,
        "build_snapshot",
        lambda _value: (_ for _ in ()).throw(AssertionError("must not execute")),
    )

    assert disabled.observe(
        group_id=GROUP_ID,
        event=_event(),
        current_text="求助",
        recent_items=(),
        production_result=production,
    ) is production
    assert non_allowlisted.observe(
        group_id=GROUP_ID + 1,
        event=_event(),
        current_text="求助",
        recent_items=(),
        production_result=production,
    ) is production
    assert disabled.summary()["observations"] == 0
    assert non_allowlisted.summary()["observations"] == 0


def test_one_anonymized_bounded_candidate_builds_one_snapshot_and_fixed_a4_a5(monkeypatch):
    captured: dict[str, object] = {"decisions": []}
    original_build = participation.build_snapshot
    original_decide = participation.decide

    def capture_build(value):
        captured["candidate"] = value
        return original_build(value)

    def capture_decide(arm, value, **kwargs):
        captured["decisions"].append((arm, value, kwargs))
        return original_decide(arm, value, **kwargs)

    monkeypatch.setattr(participation, "build_snapshot", capture_build)
    monkeypatch.setattr(participation, "decide", capture_decide)
    recent = [
        {"user_id": 100000 + index, "text": f"历史{index}" + "甲" * 400, "message_id": index}
        for index in range(20)
    ]
    recent.append({"user_id": 9001, "text": "求助", "message_id": 77})
    production = {"score": 11.0, "should_trigger": False, "reasons": [], "blocked": ""}

    returned = _observer().observe(
        group_id=GROUP_ID,
        event=_event(),
        current_text="求助",
        recent_items=recent,
        production_result=production,
        seconds_since_bot_reply=12.0,
    )

    assert returned is production
    candidate = captured["candidate"]
    assert type(candidate) is participation.CandidateInput
    assert len(candidate.recent) == participation.MAX_WINDOW_TURNS - 1
    assert all(len(turn.text) <= participation.MAX_TURN_TEXT_CHARS for turn in candidate.recent)
    assert candidate.current.text == "求助"
    assert sum(turn.text == "求助" for turn in candidate.recent) == 0
    assert all(turn.speaker_key == "bot" or turn.speaker_key.startswith("p") for turn in (*candidate.recent, candidate.current))
    assert all("1000" not in turn.speaker_key and "9001" not in turn.speaker_key for turn in (*candidate.recent, candidate.current))
    decisions = captured["decisions"]
    assert [item[0] for item in decisions] == [
        participation.AblationArm.A4_AGENT_STATE,
        participation.AblationArm.A5_SOCIAL_ROLE,
    ]
    assert decisions[0][2]["snapshot"] is decisions[1][2]["snapshot"]
    assert decisions[0][2]["risk_config"].threshold == shadow.RISK_THRESHOLD
    assert decisions[1][2]["risk_config"].threshold == shadow.RISK_THRESHOLD
    assert decisions[1][2]["social_role_config"] == participation.SocialRolePolicyConfig(
        apply_role=True, apply_recent_rejection=False,
    )
    assert decisions[1][2]["social_role_resolver_config"] == participation.SocialRoleResolverConfig(
        implicit_public_floor=True,
    )


def test_aggregate_owns_all_four_cells_interventions_alignment_and_disagreements():
    aggregate = shadow.ParticipationShadowAggregate()
    pairs = ((False, False), (False, True), (True, False), (True, True))
    for index, (a4_speak, a5_speak) in enumerate(pairs):
        a4 = _decision(participation.AblationArm.A4_AGENT_STATE, a4_speak)
        a5 = _decision(participation.AblationArm.A5_SOCIAL_ROLE, a5_speak)
        if index == 1:
            a5 = replace(
                a5,
                reply_act=conversation_state.ReplyMode.COMFORT,
                addressee=conversation_state.Addressee.CURRENT_SENDER,
            )
        aggregate.record(
            shadow.ParticipationShadowObservation(
                production_speak=index % 2 == 0,
                a4=a4,
                a5=a5,
                social_role=participation.SocialRole.HELPER,
                latency_ms=2.5 + index,
            )
        )

    summary = aggregate.snapshot(
        shadow.ParticipationShadowConfig(enabled=True, allowed_group_ids=frozenset({GROUP_ID}))
    )
    assert summary["observations"] == 4
    assert summary["agreement"] == {cell: 1 for cell in shadow.AGREEMENT_CELLS}
    assert summary["arm_speak"] == {"a4": 2, "a5": 2}
    assert summary["interventions"] == {"a5_silence": 1, "a5_addition": 1}
    assert summary["decision_disagreements"] == {"reply_act": 1, "addressee": 1}
    assert sum(summary["production_alignment"].values()) == 8
    assert summary["latency_ms"]["count"] == 4


def test_shadow_failure_and_telemetry_failure_both_fail_open(monkeypatch):
    production = {"score": 9.0, "should_trigger": False, "reasons": []}
    errors = []
    observer = _observer(on_error=lambda: errors.append("error"))
    original_build = participation.build_snapshot
    monkeypatch.setattr(
        participation,
        "build_snapshot",
        lambda _value: (_ for _ in ()).throw(RuntimeError("PRIVATE RAW CHAT")),
    )
    assert observer.observe(
        group_id=GROUP_ID,
        event=_event(),
        current_text="PRIVATE RAW CHAT",
        recent_items=(),
        production_result=production,
    ) is production
    assert observer.summary()["errors"] == 1
    assert errors == ["error"]

    monkeypatch.setattr(participation, "build_snapshot", original_build)
    telemetry_failure = _observer(
        on_observation=lambda _value: (_ for _ in ()).throw(RuntimeError("PRIVATE")),
    )
    assert telemetry_failure.observe(
        group_id=GROUP_ID,
        event=_event(),
        current_text="求助",
        recent_items=({"user_id": 12, "text": "刚吃完饭"},),
        production_result=production,
    ) is production
    assert telemetry_failure.summary()["observations"] == 1
    assert telemetry_failure.summary()["errors"] == 1

    clock_failure = _observer(
        monotonic=lambda: (_ for _ in ()).throw(RuntimeError("PRIVATE CLOCK")),
    )
    assert clock_failure.observe(
        group_id=GROUP_ID,
        event=_event(),
        current_text="求助",
        recent_items=(),
        production_result=production,
    ) is production
    assert clock_failure.summary()["errors"] == 1


def test_runtime_invalid_shadow_allowlist_entries_fail_closed_without_blocking_import(monkeypatch):
    monkeypatch.setenv("GROUP_IDS", str(GROUP_ID))
    monkeypatch.setenv("PARTICIPATION_SHADOW_ENABLED", "true")
    monkeypatch.setenv(
        "PARTICIPATION_SHADOW_ALLOWED_GROUP_IDS",
        f"0,-2,invalid,{GROUP_ID}",
    )

    bridge = _load_bridge()
    summary = bridge.PARTICIPATION_SHADOW.summary()

    assert summary["enabled"] is True
    assert summary["active"] is True
    assert summary["allowlisted_group_count"] == 1


def test_authored_replay_has_expected_revised_role_addition_and_silence():
    observer = _observer(monotonic=iter((0.0, 0.001, 1.0, 1.002)).__next__)
    production = {"score": 0.0, "should_trigger": False, "reasons": [], "blocked": ""}
    observer.observe(
        group_id=GROUP_ID,
        event=_event(text="求助"),
        current_text="求助",
        recent_items=({"user_id": 1, "text": "刚吃完饭"},),
        production_result=production,
    )
    observer.observe(
        group_id=GROUP_ID,
        event=_event(text="谁能帮忙", reply=True, message_id=78),
        current_text="谁能帮忙",
        recent_items=({"user_id": 1, "text": "甲"},),
        production_result=production,
    )
    summary = observer.summary()
    assert summary["agreement"]["a4_silence_a5_speak"] == 1
    assert summary["agreement"]["a4_speak_a5_silence"] == 1
    assert summary["interventions"] == {"a5_silence": 1, "a5_addition": 1}
    assert summary["social_roles"]["helper"] == 1
    assert summary["social_roles"]["observer"] == 1


def test_admin_shape_and_prometheus_are_aggregate_only():
    metrics.reset()
    metrics.configure(enabled=True, include_group_id_label=False)
    observer = _observer(
        on_observation=metrics.record_participation_shadow_observation,
        on_error=metrics.record_participation_shadow_error,
    )
    production = {"score": 0.0, "should_trigger": False, "reasons": [], "blocked": ""}
    observer.observe(
        group_id=GROUP_ID,
        event=_event(user_id=998877, text="求助"),
        current_text="求助",
        recent_items=({"user_id": 112233, "text": "SECRET_CHAT https://private.invalid"},),
        production_result=production,
    )

    rendered_summary = json.dumps(observer.summary(), ensure_ascii=False, sort_keys=True)
    rendered_metrics = metrics.generate_latest()
    combined = rendered_summary + rendered_metrics
    assert "qq_hermes_participation_shadow_observations_total 1" in rendered_metrics
    assert 'qq_hermes_participation_shadow_agreement_total{status="a4_silence_a5_speak"} 1' in rendered_metrics
    assert "participation_shadow_decision_latency_seconds_count 1" in rendered_metrics
    for forbidden in (
        "SECRET_CHAT", "private.invalid", "998877", "112233", str(GROUP_ID),
        "speaker_key", "current_text", "message_id", "group_id",
    ):
        assert forbidden not in combined


def test_runtime_shadow_success_or_failure_never_changes_proactive_routing(monkeypatch):
    bridge = _load_bridge()
    production = {"score": 71.0, "should_trigger": True, "reasons": ["opening:open_question"], "blocked": ""}
    captured = []

    class FakeShadow:
        fail = False
        allowed = True
        errors = 0

        def allows(self, group_id):
            return self.allowed and group_id == GROUP_ID

        def observe(self, **kwargs):
            assert kwargs["production_result"] is production
            if self.fail:
                raise RuntimeError("PRIVATE")
            return {"score": 0.0, "should_trigger": False}

        def record_error(self):
            self.errors += 1

    fake_shadow = FakeShadow()
    monkeypatch.setattr(bridge, "PARTICIPATION_SHADOW", fake_shadow)
    monkeypatch.setattr(bridge, "update_proactive_score", lambda *_args, **_kwargs: production)
    monkeypatch.setattr(
        bridge.handlers,
        "proactive_action_for_non_direct_reply",
        lambda _event, *, proactive, **_kwargs: captured.append(proactive) or {"proactive": proactive},
    )
    monkeypatch.setattr(
        bridge,
        "generate_text",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("model call forbidden")),
    )
    monkeypatch.setattr(
        bridge,
        "orchestrate_search",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("search call forbidden")),
    )
    monkeypatch.setattr(
        bridge,
        "send_group_msg",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("OneBot call forbidden")),
    )
    event = _event(text="大家觉得呢？")

    first = bridge.select_proactive_route_action(event, GROUP_ID)
    fake_shadow.fail = True
    second = bridge.select_proactive_route_action(event, GROUP_ID)
    fake_shadow.fail = False
    fake_shadow.allowed = False
    monkeypatch.setattr(
        bridge,
        "recent_messages_for_group",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("disabled Shadow must not inspect context")),
    )
    third = bridge.select_proactive_route_action(event, GROUP_ID)

    assert first["proactive"] is production
    assert second["proactive"] is production
    assert third["proactive"] is production
    assert captured == [production, production, production]
    assert fake_shadow.errors == 1

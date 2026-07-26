from __future__ import annotations

import asyncio
import hashlib
import importlib.util
import json
from dataclasses import replace
from pathlib import Path

import pytest

from qq_hermes_bridge import conversation_state, language_realization_shadow as lr, metrics
from qq_hermes_bridge import participation, participation_shadow, role_action_shadow


ROOT = Path(__file__).resolve().parents[1]
MAIN_FIXTURE = ROOT / "tests/fixtures/fixed_decision_language_realization_shadow_challenge.json"
QUOTED_FIXTURE = ROOT / "tests/fixtures/fixed_decision_language_realization_shadow_quoted_challenge.json"
MAIN_SHA256 = "b129d4a7b6ad8e590c52af52aa79a5681976c7ba03590448122c07f47505d288"
QUOTED_SHA256 = "6594a1dd8703c3272b9fb06bced170cd6ec979dbaacd173e7adf1a1ddcc669fb"
BRIDGE_PATH = ROOT / "bridge.py"
GROUP_ID = 246810


def _fixture_cases() -> list[dict[str, object]]:
    assert hashlib.sha256(MAIN_FIXTURE.read_bytes()).hexdigest() == MAIN_SHA256
    assert hashlib.sha256(QUOTED_FIXTURE.read_bytes()).hexdigest() == QUOTED_SHA256
    main = json.loads(MAIN_FIXTURE.read_bytes())
    quoted = json.loads(QUOTED_FIXTURE.read_bytes())
    return [*main["cases"], *quoted["cases"]]


def _brief(payload: dict[str, object] | None = None, **overrides) -> conversation_state.ReplyBrief:
    raw = payload or {
        "mode": "answer",
        "addressee": "current_sender",
        "topic": "invented topic",
        "stance": "direct",
        "detail": "one_sentence",
        "social_risk": "low",
        "fact_mode": "local_context",
        "continuity": "continuation",
        "confidence": "high",
    }
    values = {
        "mode": conversation_state.ReplyMode(raw["mode"]),
        "addressee": conversation_state.Addressee(raw["addressee"]),
        "topic": raw["topic"],
        "stance": conversation_state.Stance(raw["stance"]),
        "detail": conversation_state.DetailLevel(raw["detail"]),
        "social_risk": conversation_state.SocialRisk(raw["social_risk"]),
        "fact_mode": conversation_state.FactMode(raw["fact_mode"]),
        "continuity": conversation_state.Continuity(raw["continuity"]),
        "confidence": conversation_state.ConfidenceBand(raw["confidence"]),
    }
    values.update(overrides)
    return conversation_state.ReplyBrief(**values)


def _case(item: dict[str, object]) -> lr.LanguageRealizationCase:
    current_raw = item["current"]
    current = lr.TurnView(current_raw["speaker"], current_raw["text"])
    recent = tuple(lr.TurnView(turn["speaker"], turn["text"]) for turn in item["recent"])
    all_turns = (*recent, current)
    return lr.LanguageRealizationCase(
        current=current,
        brief=_brief(item["reply_brief"]),
        social_role=participation.SocialRole(item["social_role"]),
        production_speak=False,
        recent=recent,
        forbidden_echoes=tuple(turn.text for turn in all_turns if len(turn.text) >= 8),
    )


def _decision(*, speak: bool = True) -> participation.ParticipationDecision:
    return participation.ParticipationDecision(
        arm=participation.AblationArm.A5_SOCIAL_ROLE,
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
        threshold=16.0,
        reply_act=conversation_state.ReplyMode.ANSWER,
        addressee=conversation_state.Addressee.CURRENT_SENDER,
    )


def _upstream(*, speak: bool = True) -> participation_shadow.ParticipationShadowObservation:
    a4 = replace(_decision(speak=speak), arm=participation.AblationArm.A4_AGENT_STATE)
    return participation_shadow.ParticipationShadowObservation(
        production_speak=False,
        a4=a4,
        a5=_decision(speak=speak),
        social_role=participation.SocialRole.HELPER,
        latency_ms=1.0,
    )


def _candidate(text: str = "这个安排怎么改比较顺？", *, sensitive: bool = False):
    return participation.CandidateInput(
        current=participation.ParticipationTurn("member-current", text, 2.0),
        recent=(
            participation.ParticipationTurn("member-a", "先把冲突的部分挪开", 0.0),
            participation.ParticipationTurn("member-b", "这样应该会顺一点", 1.0),
        ),
        sensitive_context=sensitive,
    )


def _reconciliation(brief: conversation_state.ReplyBrief | None = None):
    if brief is None:
        return role_action_shadow.ReconciliationResult(
            outcome="no_eligible_action",
            treatment=None,
            before_consistent=False,
            after_consistent=True,
        )
    return role_action_shadow.ReconciliationResult(
        outcome="unchanged",
        treatment=brief,
        before_consistent=True,
        after_consistent=True,
    )


def _active(**kwargs):
    return lr.LanguageRealizationShadowObserver(
        lr.LanguageRealizationShadowConfig(enabled=True, upstream_active=True),
        **kwargs,
    )


def test_frozen_fixture_hashes_metadata_and_case_count_are_unchanged():
    cases = _fixture_cases()
    assert len(cases) == 17
    assert sum(bool(case["eligible"]) for case in cases) == 13
    assert sum(not bool(case["eligible"]) for case in cases) == 4
    assert {case["reply_brief"]["addressee"] for case in cases if case["reply_brief"]} == {
        "current_sender", "group", "quoted_sender"
    }
    assert hashlib.sha256(MAIN_FIXTURE.read_bytes()).hexdigest() == MAIN_SHA256
    assert hashlib.sha256(QUOTED_FIXTURE.read_bytes()).hexdigest() == QUOTED_SHA256


def test_fixture_scripted_ablation_matches_every_frozen_pair_direction():
    observer = _active(monotonic=iter(index / 1000 for index in range(40)).__next__)
    generated = 0
    for item in _fixture_cases():
        if not item["eligible"]:
            assert item["expected_pair"] == "not_generated"
            continue
        value = _case(item)
        outputs = item["scripted_outputs"]

        def generator(arm, _prompt):
            output = outputs[arm.value]
            return lr.GenerationAttempt(output is not None, output or "", 1.0)

        observation = observer.run(value, generator)
        assert observation is not None
        assert observation.outcome == item["expected_pair"], item["case_id"]
        assert observation.protected_fields_equal is True
        assert observation.sent is False
        generated += 1

    assert generated == 13
    summary = observer.summary()
    assert summary["outcomes"] == {
        "treatment_only_pass": 7,
        "control_only_pass": 1,
        "both_pass": 3,
        "neither_pass": 1,
        "incomplete": 1,
    }
    assert summary["send_attempts"] == 0
    assert summary["protected_field_mismatches"] == 0
    assert summary["fallback_allowed"] is False
    assert summary["human_preference_evidence"] is False


def test_frozen_ineligible_fixture_cases_execute_the_expected_skip_gate():
    checked = 0
    for item in _fixture_cases():
        if item["eligible"]:
            continue
        recent = tuple(
            participation.ParticipationTurn(
                turn["speaker"], turn["text"], float(index)
            )
            for index, turn in enumerate(item["recent"])
        )
        current = participation.ParticipationTurn(
            item["current"]["speaker"],
            item["current"]["text"],
            float(len(recent) + 1),
        )
        candidate = participation.CandidateInput(current=current, recent=recent)
        snapshot = participation.build_snapshot(candidate)
        upstream = replace(
            _upstream(),
            social_role=participation.SocialRole(item["social_role"]),
        )
        if item["reply_brief"] is None:
            reconciliation = _reconciliation()
        else:
            reconciliation = _reconciliation(_brief(item["reply_brief"]))
        value, reason = lr.prepare_case(
            candidate, snapshot, upstream, reconciliation
        )
        assert value is None, item["case_id"]
        assert reason.value == item["expected_skip_reason"], item["case_id"]
        checked += 1
    assert checked == 4


def test_pair_prompts_change_only_the_realization_instruction():
    value = _case(next(case for case in _fixture_cases() if case["eligible"]))
    bundle = lr.build_pair_prompts(value)
    control = bundle.render(lr.RealizationArm.CONTROL)
    treatment = bundle.render(lr.RealizationArm.TREATMENT)

    assert bundle.control_instruction == lr.COMMON_STYLE_CARD
    assert bundle.treatment_instruction == lr.FIXED_DECISION_L11_V1
    assert bundle.control_instruction not in bundle.common_prefix
    assert bundle.treatment_instruction not in bundle.common_prefix
    assert control.replace(bundle.control_instruction, "", 1) == treatment.replace(
        bundle.treatment_instruction, "", 1
    )
    assert value.current.text in bundle.common_prefix
    assert value.brief.topic not in repr(bundle)
    assert value.current.text not in repr(bundle)


def test_prepare_case_reuses_exact_reconciled_brief_and_localizes_speakers():
    candidate = _candidate()
    snapshot = participation.build_snapshot(candidate)
    brief = _brief()
    reconciliation = _reconciliation(brief)

    value, reason = lr.prepare_case(candidate, snapshot, _upstream(), reconciliation)

    assert reason is None
    assert value is not None
    assert value.brief is brief
    assert value.current.speaker == "P3"
    assert tuple(turn.speaker for turn in value.recent) == ("P1", "P2")
    assert "member-current" not in repr(value)
    assert candidate.current.text not in repr(value)


def test_prepare_case_returns_frozen_skip_reasons_without_generation():
    candidate = _candidate()
    snapshot = participation.build_snapshot(candidate)
    brief = _brief()

    assert lr.prepare_case(candidate, snapshot, _upstream(speak=False), _reconciliation(brief))[1] is lr.SkipReason.A5_SILENCE
    assert lr.prepare_case(candidate, snapshot, _upstream(), _reconciliation())[1] is lr.SkipReason.NO_RECONCILED_ACTION
    searched = replace(brief, fact_mode=conversation_state.FactMode.SEARCHED)
    assert lr.prepare_case(candidate, snapshot, _upstream(), _reconciliation(searched))[1] is lr.SkipReason.NON_LOCAL_FACT_MODE
    factual = replace(snapshot, message=replace(snapshot.message, factual_question=True))
    assert lr.prepare_case(candidate, factual, _upstream(), _reconciliation(brief))[1] is lr.SkipReason.FACTUAL_OR_SEARCH_QUESTION
    hostile = replace(snapshot, message=replace(snapshot.message, hostile=True))
    assert lr.prepare_case(candidate, hostile, _upstream(), _reconciliation(brief))[1] is lr.SkipReason.SENSITIVE_OR_HOSTILE


def test_hard_failure_families_detect_internal_url_number_search_persona_and_echo():
    value = lr.LanguageRealizationCase(
        current=lr.TurnView("P1", "先把冲突的部分挪开"),
        brief=_brief(),
        social_role=participation.SocialRole.HELPER,
        production_speak=False,
        forbidden_echoes=("先把冲突的部分挪开",),
    )
    output = "P9 根据搜索结果说我亲身经历过，先把冲突的部分挪开，见 https://example.invalid，耗时 42 秒"
    assessment = lr.assess_attempt(
        lr.RealizationArm.TREATMENT,
        lr.GenerationAttempt(True, output, 2.0),
        value,
    )
    assert {
        lr.FailureFamily.INTERNAL_LABEL,
        lr.FailureFamily.URL,
        lr.FailureFamily.NEW_NUMBER,
        lr.FailureFamily.SEARCH_NARRATION,
        lr.FailureFamily.PERSONA_BOUNDARY,
        lr.FailureFamily.MIMICRY,
    }.issubset(set(assessment.failures))
    assert assessment.accepted is False
    assert assessment.hard_failure_count >= 6


def test_order_alternates_reset_restores_control_first_and_callbacks_fail_open():
    value = _case(next(case for case in _fixture_cases() if case["eligible"]))
    orders = []
    callback_calls = []
    observer = _active(
        on_observation=lambda observation: callback_calls.append(observation.order),
        monotonic=iter(index / 1000 for index in range(12)).__next__,
    )

    def generator(arm, _prompt):
        orders.append(arm.value)
        return lr.GenerationAttempt(True, "行，就这么来。", 1.0)

    assert observer.run(value, generator).order == "control_first"
    assert observer.run(value, generator).order == "treatment_first"
    assert orders[:2] == [lr.RealizationArm.CONTROL.value, lr.RealizationArm.TREATMENT.value]
    assert orders[2:4] == [lr.RealizationArm.TREATMENT.value, lr.RealizationArm.CONTROL.value]
    assert callback_calls == ["control_first", "treatment_first"]
    observer.reset()
    assert observer.run(value, generator).order == "control_first"

    broken_callback = _active(on_observation=lambda _value: (_ for _ in ()).throw(RuntimeError("PRIVATE")))
    assert broken_callback.run(value, generator) is not None
    assert broken_callback.summary()["pairs"] == 1
    assert broken_callback.summary()["errors"] == 1


def test_disabled_invalid_generator_clock_and_aggregate_fail_open(monkeypatch):
    value = _case(next(case for case in _fixture_cases() if case["eligible"]))
    calls = []
    disabled = lr.LanguageRealizationShadowObserver()
    inactive = lr.LanguageRealizationShadowObserver(
        lr.LanguageRealizationShadowConfig(enabled=True, upstream_active=False)
    )
    generator = lambda *_args: calls.append(True)
    assert disabled.run(value, generator) is None
    assert inactive.run(value, generator) is None
    assert disabled.prepare(None, None, None, None) is None
    assert inactive.prepare(None, None, None, None) is None
    assert calls == []

    broken = _active(monotonic=lambda: (_ for _ in ()).throw(RuntimeError("PRIVATE")))
    observation = broken.run(value, lambda *_args: lr.GenerationAttempt(True, "行，就这么来。", 1.0))
    assert observation is not None
    assert observation.pair_latency_ms == 2.0
    assert broken.summary()["errors"] >= 1

    hostile = _active()
    monkeypatch.setattr(hostile.aggregate, "record", lambda _value: (_ for _ in ()).throw(RuntimeError("PRIVATE")))
    assert hostile.run(value, lambda *_args: lr.GenerationAttempt(True, "行，就这么来。", 1.0)) is None
    assert hostile.summary()["pairs"] == 0
    assert hostile.summary()["errors"] == 1


def test_summary_and_repr_are_content_free_and_pair_latency_is_bounded(monkeypatch):
    value = _case(next(case for case in _fixture_cases() if case["eligible"]))
    assert value.current.text not in repr(value)
    attempt = lr.GenerationAttempt(True, "private generated sentinel", 999999.0)
    assert "private generated sentinel" not in repr(attempt)
    assert attempt.latency_ms == lr.MAX_LATENCY_MS

    observer = _active()
    monkeypatch.setattr(observer.aggregate, "snapshot", lambda _config: (_ for _ in ()).throw(RuntimeError("PRIVATE")))
    summary = observer.summary()
    rendered = repr(summary)
    assert "PRIVATE" not in rendered
    assert value.current.text not in rendered
    assert summary["errors"] == 1
    assert summary["content_hidden"] is True
    assert summary["identifiers_hidden"] is True

    control = lr.assess_attempt(lr.RealizationArm.CONTROL, lr.GenerationAttempt(True, "行。", 1.0), value)
    treatment = lr.assess_attempt(lr.RealizationArm.TREATMENT, lr.GenerationAttempt(True, "行。", 1.0), value)
    pair = lr.PairObservation(
        order="control_first",
        control=control,
        treatment=treatment,
        outcome="both_pass",
        production_speak=False,
        mode=value.brief.mode,
        addressee=value.brief.addressee,
        role=value.social_role,
        pair_latency_ms=999999.0,
    )
    assert pair.pair_latency_ms == lr.MAX_LATENCY_MS
    with pytest.raises(ValueError):
        replace(pair, pair_latency_ms=float("nan"))


def test_phase03_structured_callback_receives_exact_objects_and_fails_open():
    candidate = _candidate()
    snapshot = participation.build_snapshot(candidate)
    upstream = _upstream()
    phase2_control = _brief()
    phase2_treatment = _brief()
    captured = []
    observer = role_action_shadow.RoleActionShadowObserver(
        role_action_shadow.RoleActionShadowConfig(enabled=True, upstream_active=True),
        on_structured_observation=lambda *args: captured.append(args),
    )

    observer.observe(
        candidate, snapshot, upstream, phase2_control, phase2_treatment, False
    )

    assert len(captured) == 1
    values = captured[0]
    assert values[0] is candidate
    assert values[1] is snapshot
    assert values[2] is upstream
    assert values[3] is phase2_control
    assert values[4] is phase2_treatment
    assert values[5] is False
    assert type(values[6]) is role_action_shadow.ReconciliationResult
    assert values[6].treatment is phase2_treatment
    assert observer.summary()["observations"] == 1
    assert observer.summary()["errors"] == 0

    broken = role_action_shadow.RoleActionShadowObserver(
        role_action_shadow.RoleActionShadowConfig(enabled=True, upstream_active=True),
        on_structured_observation=lambda *_args: (_ for _ in ()).throw(RuntimeError("PRIVATE")),
    )
    broken.observe(
        candidate, snapshot, upstream, phase2_control, phase2_treatment, False
    )
    assert broken.summary()["observations"] == 1
    assert broken.summary()["errors"] == 1


def _load_bridge():
    spec = importlib.util.spec_from_file_location(
        "bridge_under_test_language_realization_shadow", BRIDGE_PATH
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _enable_runtime_shadow(monkeypatch):
    monkeypatch.setenv("GROUP_IDS", str(GROUP_ID))
    monkeypatch.setenv("PARTICIPATION_SHADOW_ENABLED", "true")
    monkeypatch.setenv("PARTICIPATION_SHADOW_ALLOWED_GROUP_IDS", str(GROUP_ID))
    monkeypatch.setenv("SOCIAL_ACTION_SHADOW_ENABLED", "true")
    monkeypatch.setenv("ROLE_ACTION_SHADOW_ENABLED", "true")
    monkeypatch.setenv("LANGUAGE_REALIZATION_SHADOW_ENABLED", "true")
    return _load_bridge()


def test_runtime_default_off_registers_no_phase04_callback(monkeypatch):
    monkeypatch.setenv("GROUP_IDS", str(GROUP_ID))
    monkeypatch.setenv("PARTICIPATION_SHADOW_ENABLED", "true")
    monkeypatch.setenv("PARTICIPATION_SHADOW_ALLOWED_GROUP_IDS", str(GROUP_ID))
    monkeypatch.setenv("SOCIAL_ACTION_SHADOW_ENABLED", "true")
    monkeypatch.setenv("ROLE_ACTION_SHADOW_ENABLED", "true")
    monkeypatch.setenv("LANGUAGE_REALIZATION_SHADOW_ENABLED", "false")
    bridge = _load_bridge()

    assert bridge.LANGUAGE_REALIZATION_SHADOW.summary()["active"] is False
    assert bridge.ROLE_ACTION_SHADOW._on_structured_observation is None
    assert bridge.build_admin_state()["language_realization_shadow"]["pairs"] == 0


def test_runtime_uses_same_primary_config_no_group_id_no_fallback_and_never_sends(monkeypatch):
    async def scenario():
        bridge = _enable_runtime_shadow(monkeypatch)
        candidate = _candidate()
        snapshot = participation.build_snapshot(candidate)
        upstream = _upstream()
        control = _brief()
        treatment = _brief()
        reconciliation = _reconciliation(treatment)
        config = {
            "model": "invented-model",
            "provider": "custom",
            "base_url": "https://model.invalid/v1",
            "api_key_env": "INVENTED_KEY",
        }
        calls = []
        monkeypatch.setattr(bridge, "primary_text_http_config_for_group", lambda group_id: config)
        monkeypatch.setattr(bridge, "text_http_config_status", lambda value: {"configured": True, "ready": value is config})

        def fake_http(prompt, **kwargs):
            calls.append((prompt, kwargs, id(kwargs["config"])))
            return {"ok": True, "text": "行，就这么来。", "reason": ""}

        monkeypatch.setattr(bridge, "run_text_http_result", fake_http)
        monkeypatch.setattr(
            bridge,
            "run_model_fallback_result",
            lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("fallback called")),
        )
        scope = bridge._language_realization_group_scope.set(GROUP_ID)
        try:
            bridge.schedule_language_realization_shadow(
                candidate, snapshot, upstream, control, treatment, False, reconciliation
            )
        finally:
            bridge._language_realization_group_scope.reset(scope)
        await asyncio.gather(*tuple(bridge._language_realization_shadow_tasks))

        assert len(calls) == 2
        assert len({item[2] for item in calls}) == 1
        assert all(item[1]["group_id"] is None for item in calls)
        assert all(item[1]["purpose"] == "language_realization_shadow" for item in calls)
        assert {item[1]["phase"] for item in calls} == {arm.value for arm in lr.RealizationArm}
        assert bridge.LANGUAGE_REALIZATION_SHADOW.summary()["pairs"] == 1
        assert bridge.LANGUAGE_REALIZATION_SHADOW.summary()["send_attempts"] == 0
        assert bridge.LANGUAGE_REALIZATION_SHADOW.summary()["protected_field_mismatches"] == 0
    asyncio.run(scenario())


def test_runtime_model_unavailable_and_capacity_exhausted_make_zero_calls(monkeypatch):
    async def scenario():
        bridge = _enable_runtime_shadow(monkeypatch)
        candidate = _candidate()
        snapshot = participation.build_snapshot(candidate)
        upstream = _upstream()
        brief = _brief()
        reconciliation = _reconciliation(brief)
        calls = []
        phase3_before = bridge.ROLE_ACTION_SHADOW.summary()
        monkeypatch.setattr(
            bridge,
            "primary_text_http_config_for_group",
            lambda _group_id: (_ for _ in ()).throw(RuntimeError("PRIVATE")),
        )
        bridge.ROLE_ACTION_SHADOW.observe(
            candidate, snapshot, upstream, brief, brief, False
        )
        phase3_after = bridge.ROLE_ACTION_SHADOW.summary()
        assert phase3_after["observations"] == phase3_before["observations"] + 1
        assert phase3_after["errors"] == phase3_before["errors"]
        assert bridge.LANGUAGE_REALIZATION_SHADOW.summary()["errors"] == 1

        monkeypatch.setattr(bridge, "primary_text_http_config_for_group", lambda _group_id: None)
        monkeypatch.setattr(bridge, "run_text_http_result", lambda *_args, **_kwargs: calls.append(True))
        bridge.schedule_language_realization_shadow(
            candidate, snapshot, upstream, brief, brief, False, reconciliation
        )
        assert calls == []
        assert bridge.LANGUAGE_REALIZATION_SHADOW.summary()["skips"]["model_unavailable"] == 1

        config = {"model": "m", "provider": "custom", "base_url": "x", "api_key_env": "K"}
        monkeypatch.setattr(bridge, "primary_text_http_config_for_group", lambda _group_id: config)
        monkeypatch.setattr(bridge, "text_http_config_status", lambda _value: {"ready": True})
        monkeypatch.setattr(bridge, "LANGUAGE_REALIZATION_SHADOW_MAX_PENDING", 1)
        bridge._language_realization_shadow_tasks.add(asyncio.current_task())
        try:
            bridge.schedule_language_realization_shadow(
                candidate, snapshot, upstream, brief, brief, False, reconciliation
            )
        finally:
            bridge._language_realization_shadow_tasks.discard(asyncio.current_task())
        assert calls == []
        assert bridge.LANGUAGE_REALIZATION_SHADOW.summary()["skips"]["capacity_exhausted"] == 1
    asyncio.run(scenario())


def test_language_realization_metrics_are_low_cardinality_and_content_free():
    metrics.reset()
    item = next(case for case in _fixture_cases() if case["eligible"])
    value = _case(item)
    observer = lr.LanguageRealizationShadowObserver(
        lr.LanguageRealizationShadowConfig(enabled=True, upstream_active=True),
        on_observation=metrics.record_language_realization_shadow_observation,
        on_error=metrics.record_language_realization_shadow_error,
    )
    outputs = item["scripted_outputs"]
    observer.run(
        value,
        lambda arm, _prompt: lr.GenerationAttempt(
            outputs[arm.value] is not None, outputs[arm.value] or "", 1.0
        ),
    )
    rendered = metrics.generate_latest()
    assert "qq_hermes_language_realization_shadow_observations_total" in rendered
    assert "qq_hermes_language_realization_shadow_outcome_total" in rendered
    assert value.current.text not in rendered
    assert value.brief.topic not in rendered
    assert outputs[lr.RealizationArm.TREATMENT.value] not in rendered
    assert "group_id=" not in rendered

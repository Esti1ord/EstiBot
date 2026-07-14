import asyncio
import json

import bridge

from qq_hermes_bridge import prompt_rollout as rollout
from qq_hermes_bridge import prompt_rollout_runtime
from qq_hermes_bridge import style_learning


class FakeRequest:
    def __init__(self):
        self.client = type("Client", (), {"host": "127.0.0.1"})()
        self.headers = {}


def event(group_id=123, user_id=456):
    return {"message_type": "group", "group_id": group_id, "user_id": user_id, "message": "你好"}


def parsed(**changes):
    values = {
        "PROMPT_ROLLOUT_ENABLED": "true",
        "PROMPT_ROLLOUT_MODE": "stable",
        "PROMPT_ROLLOUT_GROUPS": "123",
        "PROMPT_ROLLOUT_STAGE": "4",
        "PROMPT_ROLLOUT_PERCENT": "100",
        "PROMPT_ROLLOUT_ASSIGNMENT_SCOPE": "group",
        "PROMPT_ROLLOUT_HMAC_SECRET": "synthetic-secret-material",
        "PROMPT_RENDERER": "social_v2",
        "REPLY_STRATEGY": "reply_brief",
        "PROMPT_ROLLOUT_CONTROL_RENDERER": "legacy",
        "PROMPT_ROLLOUT_TREATMENT_RENDERER": "social_v2",
        "PROMPT_ROLLOUT_ROLLBACK_RENDERER": "legacy",
        "PROMPT_ROLLOUT_CONTROL_REPLY_STRATEGY": "legacy",
        "PROMPT_ROLLOUT_TREATMENT_REPLY_STRATEGY": "reply_brief",
        "PROMPT_ROLLOUT_ROLLBACK_REPLY_STRATEGY": "legacy",
        "PROMPT_ROLLOUT_CONTROL_GENERATION": "3",
        "PROMPT_ROLLOUT_ROLLBACK_GENERATION": "2",
    }
    values.update(changes)
    return prompt_rollout_runtime.load_rollout_settings(values)


def test_default_disabled_plan_preserves_current_configuration(monkeypatch):
    monkeypatch.setattr(
        bridge,
        "PROMPT_ROLLOUT_SETTINGS",
        parsed(PROMPT_ROLLOUT_ENABLED="false", PROMPT_ROLLOUT_GROUPS="123"),
    )
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {123})
    plan = bridge.rollout_plan_for_event(event(), route=rollout.RolloutRoute.DIRECT)
    assert plan.reason is rollout.RolloutReason.DISABLED
    assert plan.use_current_configuration is True
    assert plan.live_renderer.value == bridge.PROMPT_RENDERER


def test_rollout_enrollment_never_widens_allowed_groups(monkeypatch):
    monkeypatch.setattr(bridge, "PROMPT_ROLLOUT_SETTINGS", parsed())
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {999})
    plan = bridge.rollout_plan_for_event(event(), route=rollout.RolloutRoute.DIRECT)
    assert plan.reason is rollout.RolloutReason.INVALID_CONFIG
    assert plan.eligible is False
    assert plan.use_current_configuration is True


def test_rollback_does_not_change_an_unenrolled_or_disallowed_group(monkeypatch):
    monkeypatch.setattr(
        bridge,
        "PROMPT_ROLLOUT_SETTINGS",
        parsed(PROMPT_ROLLOUT_MODE="rollback", PROMPT_ROLLOUT_GROUPS="123"),
    )
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {999})
    disallowed = bridge.rollout_plan_for_event(event(123), route=rollout.RolloutRoute.DIRECT)
    assert disallowed.reason is rollout.RolloutReason.INVALID_CONFIG
    assert disallowed.use_current_configuration is True

    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {123, 999})
    unenrolled = bridge.rollout_plan_for_event(event(999), route=rollout.RolloutRoute.DIRECT)
    assert unenrolled.reason is rollout.RolloutReason.NOT_ENROLLED
    assert unenrolled.use_current_configuration is True

    enrolled = bridge.rollout_plan_for_event(event(123), route=rollout.RolloutRoute.DIRECT)
    assert enrolled.reason is rollout.RolloutReason.ROLLBACK
    assert enrolled.live_renderer is rollout.RolloutRenderer.LEGACY


def test_active_stage_respects_global_layer_kill_switches(monkeypatch):
    monkeypatch.setattr(bridge, "PROMPT_ROLLOUT_SETTINGS", parsed())
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {123})
    monkeypatch.setattr(bridge, "STYLE_LEARNING_MODE", style_learning.LearningMode.INJECT)
    monkeypatch.setattr(bridge, "USER_STYLE_MODE", style_learning.LearningMode.DISABLED)
    monkeypatch.setattr(bridge, "FEEDBACK_LEARNING_MODE", style_learning.FeedbackMode.APPLY)
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED", True)
    monkeypatch.setattr(bridge, "STYLE_LEARNING_MODE_BY_GROUP", {})
    monkeypatch.setattr(bridge, "USER_STYLE_MODE_BY_GROUP", {})
    monkeypatch.setattr(bridge, "FEEDBACK_LEARNING_MODE_BY_GROUP", {})
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED_BY_GROUP", {})
    plan = bridge.rollout_plan_for_event(event(), route=rollout.RolloutRoute.DIRECT)
    assert plan.reason is rollout.RolloutReason.STABLE_TREATMENT
    assert plan.features == rollout.FeatureFlags(True, True, False, False)


def test_proactive_user_scope_assignment_is_forced_to_group(monkeypatch):
    monkeypatch.setattr(
        bridge,
        "PROMPT_ROLLOUT_SETTINGS",
        parsed(PROMPT_ROLLOUT_MODE="experiment", PROMPT_ROLLOUT_ASSIGNMENT_SCOPE="user"),
    )
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {123})
    first = bridge.rollout_plan_for_event(event(user_id=456), route=rollout.RolloutRoute.PROACTIVE)
    second = bridge.rollout_plan_for_event(event(user_id=789), route=rollout.RolloutRoute.PROACTIVE)
    assert first.live_variant is second.live_variant
    assert first.sticky_bucket == second.sticky_bucket


def test_plan_resolution_does_not_update_observer(monkeypatch):
    observer = prompt_rollout_runtime.RolloutObserver()
    monkeypatch.setattr(bridge, "ROLLOUT_OBSERVER", observer)
    monkeypatch.setattr(bridge, "PROMPT_ROLLOUT_SETTINGS", parsed())
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {123})
    bridge.rollout_plan_for_event(event(), route=rollout.RolloutRoute.DIRECT)
    assert sum(observer.snapshot()["outcomes"].values()) == 0


def test_stage_zero_social_prompt_skips_all_learned_layers(monkeypatch):
    monkeypatch.setattr(
        bridge,
        "PROMPT_ROLLOUT_SETTINGS",
        parsed(PROMPT_ROLLOUT_STAGE="0"),
    )
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {123})
    monkeypatch.setattr(bridge, "STYLE_LEARNING_MODE", style_learning.LearningMode.INJECT)
    monkeypatch.setattr(bridge, "USER_STYLE_MODE", style_learning.LearningMode.INJECT)
    monkeypatch.setattr(bridge, "FEEDBACK_LEARNING_MODE", style_learning.FeedbackMode.APPLY)
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED", True)
    monkeypatch.setattr(bridge, "STYLE_LEARNING_MODE_BY_GROUP", {})
    monkeypatch.setattr(bridge, "USER_STYLE_MODE_BY_GROUP", {})
    monkeypatch.setattr(bridge, "FEEDBACK_LEARNING_MODE_BY_GROUP", {})
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED_BY_GROUP", {})

    def forbidden(*args, **kwargs):
        raise AssertionError("stage zero must not read learned style layers")

    monkeypatch.setattr(bridge, "style_learning_card_object_for_prompt", forbidden)
    monkeypatch.setattr(bridge, "user_style_card_object_for_prompt", forbidden)
    current = event()
    observer = prompt_rollout_runtime.RolloutObserver()
    monkeypatch.setattr(bridge, "ROLLOUT_OBSERVER", observer)
    prompt = bridge.build_prompt(current, "你好")
    assert prompt
    assert "_style_application_trace" not in current
    snapshot = observer.snapshot()
    assert snapshot["outcomes"]["resolved"] == 1
    assert snapshot["outcomes"]["compiler_success"] == 1


def test_rollout_disabled_prompt_is_byte_identical_to_current_path(monkeypatch):
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {123})
    monkeypatch.setattr(
        bridge,
        "PROMPT_ROLLOUT_SETTINGS",
        parsed(PROMPT_ROLLOUT_ENABLED="false"),
    )
    first_event = event()
    first = bridge.build_prompt(first_event, "今天吃什么")

    monkeypatch.setattr(
        bridge,
        "PROMPT_ROLLOUT_SETTINGS",
        parsed(PROMPT_ROLLOUT_ENABLED="false", PROMPT_ROLLOUT_GROUPS=""),
    )
    second_event = event()
    second = bridge.build_prompt(second_event, "今天吃什么")
    assert second == first


def test_control_and_rollback_use_frozen_legacy_strategy_while_treatment_stays_reply_brief(monkeypatch):
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {123})
    monkeypatch.setattr(bridge, "REPLY_STRATEGY", "reply_brief")
    monkeypatch.setattr(
        bridge,
        "PROMPT_ROLLOUT_SETTINGS",
        parsed(PROMPT_ROLLOUT_MODE="experiment", PROMPT_ROLLOUT_PERCENT="0"),
    )
    control = bridge.build_prompt(event(), "随便聊聊")
    assert bridge.prompt_service.PINNED_LEGACY_STYLE_HINT in control

    monkeypatch.setattr(
        bridge,
        "PROMPT_ROLLOUT_SETTINGS",
        parsed(PROMPT_ROLLOUT_MODE="rollback"),
    )
    rollback_prompt = bridge.build_prompt(event(), "随便聊聊")
    assert bridge.prompt_service.PINNED_LEGACY_STYLE_HINT in rollback_prompt

    monkeypatch.setattr(bridge, "REPLY_STRATEGY", "legacy")
    monkeypatch.setattr(
        bridge,
        "PROMPT_ROLLOUT_SETTINGS",
        parsed(PROMPT_ROLLOUT_MODE="stable"),
    )
    treatment = bridge.build_prompt(event(), "随便聊聊")
    assert bridge.prompt_service.PINNED_LEGACY_STYLE_HINT not in treatment


def test_proactive_control_bypasses_treatment_pre_model_silence(monkeypatch):
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {123})
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", False)
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *_args, **_kwargs: "顺手接一句")
    current = event()
    monkeypatch.setattr(
        bridge,
        "PROMPT_ROLLOUT_SETTINGS",
        parsed(PROMPT_ROLLOUT_MODE="experiment", PROMPT_ROLLOUT_PERCENT="0"),
    )
    assert bridge.run_proactive_reply(current, []) == "顺手接一句"

    monkeypatch.setattr(
        bridge,
        "PROMPT_ROLLOUT_SETTINGS",
        parsed(PROMPT_ROLLOUT_MODE="stable"),
    )
    assert bridge.run_proactive_reply(current, []) == ""


def test_shadow_uses_one_read_only_treatment_snapshot_without_cache_or_session_mutation(monkeypatch):
    monkeypatch.setattr(
        bridge,
        "PROMPT_ROLLOUT_SETTINGS",
        parsed(PROMPT_ROLLOUT_MODE="shadow", PROMPT_ROLLOUT_STAGE="3"),
    )
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {123})
    monkeypatch.setattr(bridge, "STYLE_LEARNING_MODE", style_learning.LearningMode.INJECT)
    monkeypatch.setattr(bridge, "USER_STYLE_MODE", style_learning.LearningMode.INJECT)
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED", True)
    monkeypatch.setattr(bridge, "STYLE_LEARNING_MODE_BY_GROUP", {})
    monkeypatch.setattr(bridge, "USER_STYLE_MODE_BY_GROUP", {})
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED_BY_GROUP", {})
    observer = prompt_rollout_runtime.RolloutObserver()
    monkeypatch.setattr(bridge, "ROLLOUT_OBSERVER", observer)
    def forbidden(*args, **kwargs):
        raise AssertionError("shadow must not use mutating live snapshot/cache resolvers")

    monkeypatch.setattr(bridge, "style_learning_card_object_for_prompt", forbidden)
    monkeypatch.setattr(bridge, "user_style_card_object_for_prompt", forbidden)
    monkeypatch.setattr(bridge, "session_rhythm_resolution_for_group", forbidden)
    counts = {"cards": 0, "user": 0, "session": 0}
    original_cards = bridge._phase9_preview_cached_cards
    original_user_preview = bridge.STYLE_LEARNING_SERVICE.preview_user_style_card
    original_session_preview = bridge.SESSION_RHYTHM_TRACKER.preview_snapshot

    def preview_cards(*args, **kwargs):
        counts["cards"] += 1
        return original_cards(*args, **kwargs)

    def preview_user(*args, **kwargs):
        counts["user"] += 1
        return original_user_preview(*args, **kwargs)

    def preview_session(*args, **kwargs):
        counts["session"] += 1
        return original_session_preview(*args, **kwargs)

    monkeypatch.setattr(bridge, "_phase9_preview_cached_cards", preview_cards)
    monkeypatch.setattr(bridge.STYLE_LEARNING_SERVICE, "preview_user_style_card", preview_user)
    monkeypatch.setattr(bridge.SESSION_RHYTHM_TRACKER, "preview_snapshot", preview_session)
    caches_before = (
        dict(bridge._style_learning_card_cache),
        dict(bridge._style_learning_card_cached_at),
        dict(bridge._user_style_card_cache),
        dict(bridge._user_style_card_cached_at),
    )
    tracker_before = (
        tuple(bridge.SESSION_RHYTHM_TRACKER._windows),
        bridge.SESSION_RHYTHM_TRACKER._last_clock,
        bridge.SESSION_RHYTHM_TRACKER._expired_count,
        bridge.SESSION_RHYTHM_TRACKER._capacity_eviction_count,
    )
    prompt = bridge.build_prompt(event(), "这事怎么看")
    assert prompt
    assert counts == {"cards": 1, "user": 1, "session": 1}
    assert caches_before == (
        bridge._style_learning_card_cache,
        bridge._style_learning_card_cached_at,
        bridge._user_style_card_cache,
        bridge._user_style_card_cached_at,
    )
    assert tracker_before == (
        tuple(bridge.SESSION_RHYTHM_TRACKER._windows),
        bridge.SESSION_RHYTHM_TRACKER._last_clock,
        bridge.SESSION_RHYTHM_TRACKER._expired_count,
        bridge.SESSION_RHYTHM_TRACKER._capacity_eviction_count,
    )
    snapshot = observer.snapshot()
    assert snapshot["shadow"] == {"success": 1, "failure": 0, "healthy": True}
    assert snapshot["compiler"]["success"] == 1


def test_shadow_compiler_failure_never_changes_live_prompt(monkeypatch):
    monkeypatch.setattr(
        bridge,
        "PROMPT_ROLLOUT_SETTINGS",
        parsed(PROMPT_ROLLOUT_MODE="shadow", PROMPT_ROLLOUT_STAGE="0"),
    )
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {123})
    observer = prompt_rollout_runtime.RolloutObserver()
    monkeypatch.setattr(bridge, "ROLLOUT_OBSERVER", observer)

    def fail_candidate(**kwargs):
        raise RuntimeError("private candidate compiler detail")

    monkeypatch.setattr(bridge.prompt_service, "build_rendered_chat_social_v2", fail_candidate)
    prompt = bridge.build_prompt(event(), "照常回答")
    assert prompt
    snapshot = observer.snapshot()
    assert snapshot["shadow"] == {"success": 0, "failure": 1, "healthy": False}
    assert snapshot["compiler"]["failure"] == 1
    assert "private candidate" not in repr(snapshot)


def test_proactive_shadow_uses_only_read_only_snapshots(monkeypatch):
    monkeypatch.setattr(
        bridge,
        "PROMPT_ROLLOUT_SETTINGS",
        parsed(PROMPT_ROLLOUT_MODE="shadow", PROMPT_ROLLOUT_STAGE="2"),
    )
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {123})
    monkeypatch.setattr(bridge, "STYLE_LEARNING_MODE", style_learning.LearningMode.INJECT)
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED", True)
    monkeypatch.setattr(bridge, "STYLE_LEARNING_MODE_BY_GROUP", {})
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED_BY_GROUP", {})

    def forbidden(*args, **kwargs):
        raise AssertionError("proactive shadow must not use mutating live resolvers")

    monkeypatch.setattr(bridge, "style_learning_card_object_for_prompt", forbidden)
    monkeypatch.setattr(bridge, "session_rhythm_resolution_for_group", forbidden)
    counts = {"cards": 0, "session": 0}
    original_cards = bridge._phase9_preview_cached_cards
    original_session = bridge.SESSION_RHYTHM_TRACKER.preview_snapshot

    def preview_cards(*args, **kwargs):
        counts["cards"] += 1
        return original_cards(*args, **kwargs)

    def preview_session(*args, **kwargs):
        counts["session"] += 1
        return original_session(*args, **kwargs)

    monkeypatch.setattr(bridge, "_phase9_preview_cached_cards", preview_cards)
    monkeypatch.setattr(bridge.SESSION_RHYTHM_TRACKER, "preview_snapshot", preview_session)
    before = (
        dict(bridge._style_learning_card_cache),
        dict(bridge._style_learning_card_cached_at),
        tuple(bridge.SESSION_RHYTHM_TRACKER._windows),
        bridge.SESSION_RHYTHM_TRACKER._last_clock,
    )
    prompt = bridge.build_proactive_prompt(event(), ["opening:question"])
    assert prompt
    assert counts == {"cards": 1, "session": 1}
    assert before == (
        bridge._style_learning_card_cache,
        bridge._style_learning_card_cached_at,
        tuple(bridge.SESSION_RHYTHM_TRACKER._windows),
        bridge.SESSION_RHYTHM_TRACKER._last_clock,
    )


def test_admin_rollout_state_is_aggregate_only(monkeypatch):
    private_group = 987654321
    secret = "private-rollout-secret-material"
    monkeypatch.setattr(
        bridge,
        "PROMPT_ROLLOUT_SETTINGS",
        parsed(
            PROMPT_ROLLOUT_MODE="shadow",
            PROMPT_ROLLOUT_GROUPS=str(private_group),
            PROMPT_ROLLOUT_HMAC_SECRET=secret,
        ),
    )
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {private_group})
    summary = bridge._admin_rollout_summary()
    rendered = json.dumps(summary, sort_keys=True)
    assert summary["enabled"] is True
    assert summary["mode"] == "shadow"
    assert summary["enrolled_count"] == 1
    assert summary["eligible_count"] == 1
    assert summary["release_gate"] == "insufficient_evidence"
    assert summary["enrolled_ids_hidden"] is True
    assert summary["assignments_hidden"] is True
    assert str(private_group) not in rendered
    assert secret not in rendered


def test_admin_rollout_state_marks_widened_enrollment_invalid(monkeypatch):
    monkeypatch.setattr(bridge, "PROMPT_ROLLOUT_SETTINGS", parsed(PROMPT_ROLLOUT_GROUPS="123,999"))
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {123})
    summary = bridge._admin_rollout_summary()
    assert summary["valid"] is False
    assert summary["rollback_ready"] is False


def test_rollout_preview_is_explicit_and_does_not_mutate_observer(monkeypatch):
    observer = prompt_rollout_runtime.RolloutObserver()
    monkeypatch.setattr(bridge, "ROLLOUT_OBSERVER", observer)
    monkeypatch.setattr(bridge, "STYLE_LEARNING_MODE", style_learning.LearningMode.INJECT)
    monkeypatch.setattr(bridge, "USER_STYLE_MODE", style_learning.LearningMode.INJECT)
    monkeypatch.setattr(bridge, "FEEDBACK_LEARNING_MODE", style_learning.FeedbackMode.APPLY)
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED", True)
    monkeypatch.setattr(bridge, "STYLE_LEARNING_MODE_BY_GROUP", {})
    monkeypatch.setattr(bridge, "USER_STYLE_MODE_BY_GROUP", {})
    monkeypatch.setattr(bridge, "FEEDBACK_LEARNING_MODE_BY_GROUP", {})
    monkeypatch.setattr(bridge, "SESSION_RHYTHM_ENABLED_BY_GROUP", {})
    monkeypatch.setattr(
        bridge,
        "_phase9_preview_cached_cards",
        lambda group_id, speaker_key: (style_learning.StyleCard(), style_learning.UserStyleCard()),
    )
    monkeypatch.setattr(
        bridge.SESSION_RHYTHM_TRACKER,
        "preview_snapshot",
        lambda group_key: bridge.session_rhythm.SessionRhythmState(),
    )
    before = observer.snapshot()
    result = asyncio.run(bridge.admin_style_preview(
        FakeRequest(),
        bridge.AdminPreviewRequest(
            group_id=bridge.TARGET_GROUP_ID,
            current_text="这是合成文本",
            rollout_scenario="shadow",
            rollout_stage=3,
        ),
    ))
    assert result["rollout"] == {
        "scenario": "shadow",
        "preview_target": "shadow_candidate",
        "renderer": "social_v2",
        "stage": 3,
        "features": {
            "group_style": True,
            "session_rhythm": True,
            "user_style": True,
            "feedback_apply": False,
        },
        "side_effect_free": True,
        "assignment_hidden": True,
        "content_hidden": True,
    }
    assert observer.snapshot() == before


def test_rollout_preview_masks_cards_and_session_at_stage_zero(monkeypatch):
    monkeypatch.setattr(
        bridge,
        "_phase9_preview_cached_cards",
        lambda group_id, speaker_key: (_ for _ in ()).throw(
            AssertionError("stage zero must not read learned card caches")
        ),
    )
    monkeypatch.setattr(
        bridge.SESSION_RHYTHM_TRACKER,
        "preview_snapshot",
        lambda group_key: (_ for _ in ()).throw(AssertionError("stage zero must not read session state")),
    )
    result = asyncio.run(bridge.admin_style_preview(
        FakeRequest(),
        bridge.AdminPreviewRequest(
            group_id=bridge.TARGET_GROUP_ID,
            user_id=123,
            current_text="请简短回答",
            rollout_scenario="stable",
            rollout_stage=0,
        ),
    ))
    assert result["rollout"]["features"] == {
        "group_style": False,
        "session_rhythm": False,
        "user_style": False,
        "feedback_apply": False,
    }
    assert result["group_style"] == {}
    assert result["user_style"] == {}
    assert "session" not in result["selected_categories"]


def test_current_rollout_preview_resolves_actual_rollback_plan(monkeypatch):
    gid = bridge.TARGET_GROUP_ID
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {gid})
    monkeypatch.setattr(
        bridge,
        "PROMPT_ROLLOUT_SETTINGS",
        parsed(PROMPT_ROLLOUT_MODE="rollback", PROMPT_ROLLOUT_GROUPS=str(gid)),
    )
    result = asyncio.run(bridge.admin_style_preview(
        FakeRequest(),
        bridge.AdminPreviewRequest(
            group_id=gid,
            current_text="合成预览",
            compiler="social_v2",
            rollout_scenario="current",
            rollout_stage=4,
        ),
    ))
    assert result["rollout"]["renderer"] == "legacy"
    assert result["rollout"]["stage"] == 0
    assert result["rollout"]["features"] == {
        "group_style": False,
        "session_rhythm": False,
        "user_style": False,
        "feedback_apply": False,
    }


def test_runtime_observer_records_guard_search_privacy_proactive_transport_and_latency(monkeypatch):
    observer = prompt_rollout_runtime.RolloutObserver()
    monkeypatch.setattr(bridge, "ROLLOUT_OBSERVER", observer)
    monkeypatch.setattr(bridge, "PROMPT_ROLLOUT_SETTINGS", parsed(PROMPT_ROLLOUT_STAGE="2"))
    monkeypatch.setattr(bridge, "ALLOWED_GROUP_IDS", {123})
    current = event()
    bridge.record_direct_reply_runtime_result(
        123,
        current,
        trigger="at",
        result={"ok": True, "replied": True},
        output_len=20,
        duration_start=bridge.runtime_now(),
        perf={"guard_action": "retry", "e2e_ms": 700},
    )
    bridge.record_proactive_runtime_result(
        123,
        current,
        {"score": 2},
        result={"ok": True, "proactive_replied": True},
        output_len=12,
        suppressed_duplicate=False,
        duration_start=bridge.runtime_now(),
        perf={"rollout_candidate": True, "e2e_ms": 1200},
    )
    evidence = bridge.search_v2_contracts.Evidence(
        "官方页面", "https://official.example/item", "已确认",
    )
    search_result = {
        "status": "ok",
        "response": bridge.search_v2_contracts.SearchResponse(True, (evidence,)),
        "assessment": bridge.search_v2_contracts.EvidenceAssessment("sufficient", "adequate_evidence"),
        "decision": type("Decision", (), {"reason": "current"})(),
        "followup_attempted": False,
    }
    bridge.naturalize_search_backed_reply(
        "SearXNG provider 返回了两条。\n我暂时不能确认。",
        user_text="查一下",
        search_result=search_result,
        route="direct",
        max_chars=200,
        rollout_event=current,
    )
    bridge._observe_rollout_runtime_outcome(
        current,
        route=rollout.RolloutRoute.DIRECT,
        outcome=prompt_rollout_runtime.RolloutOutcome.TRANSPORT_FAILURE,
        latency_ms=2200,
    )
    snapshot = observer.snapshot()
    assert snapshot["outcomes"]["direct_retry"] == 1
    assert snapshot["outcomes"]["proactive_send"] == 1
    assert snapshot["outcomes"]["search_false_refusal"] == 1
    assert snapshot["outcomes"]["artifact_failure"] == 1
    assert snapshot["outcomes"]["privacy_failure"] == 1
    assert snapshot["outcomes"]["transport_failure"] == 1
    assert snapshot["latency"]["500_1000"] == 1
    assert snapshot["latency"]["1000_2000"] == 1
    assert snapshot["latency"]["ge_2000"] == 1

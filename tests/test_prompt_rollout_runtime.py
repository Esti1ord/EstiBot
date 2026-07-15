import copy
import os
import pickle
from concurrent.futures import ThreadPoolExecutor

import pytest

from qq_hermes_bridge import conversation_state
from qq_hermes_bridge import prompt_rollout as rollout
from qq_hermes_bridge import prompt_rollout_runtime as runtime


def test_shared_synthetic_environment_never_inherits_live_rollout():
    assert os.environ["PROMPT_ROLLOUT_ENABLED"] == "false"


def settings(**changes):
    values = {
        "PROMPT_ROLLOUT_ENABLED": "true",
        "PROMPT_ROLLOUT_MODE": "experiment",
        "PROMPT_ROLLOUT_GROUPS": "123,456",
        "PROMPT_ROLLOUT_STAGE": "2",
        "PROMPT_ROLLOUT_STAGE_BY_GROUP": "456:4",
        "PROMPT_ROLLOUT_PERCENT": "25",
        "PROMPT_ROLLOUT_ASSIGNMENT_SCOPE": "user",
        "PROMPT_ROLLOUT_HMAC_SECRET": "synthetic-secret-material",
        "PROMPT_ROLLOUT_GENERATION": "7",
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
    return runtime.load_rollout_settings(values, allowed_group_ids={123, 456})


def observation(**changes):
    values = dict(
        variant=rollout.RolloutVariant.TREATMENT,
        stage=rollout.FeatureStage.SESSION_RHYTHM,
        route=rollout.RolloutRoute.DIRECT,
        outcome=runtime.RolloutOutcome.RESOLVED,
        size_bucket=runtime.PromptSizeBucket.MEDIUM,
        latency_bucket="500_1000",
    )
    values.update(changes)
    return runtime.RolloutObservation(**values)


def test_settings_parse_exact_enrollment_stage_and_pinned_config():
    value = settings()
    assert value.policy.enabled is True
    assert value.policy.mode is rollout.RolloutMode.EXPERIMENT
    assert value.policy.stage is rollout.FeatureStage.SESSION_RHYTHM
    assert value.policy.percent == 25
    assert value.policy.assignment_scope is rollout.AssignmentScope.USER
    assert value.policy.config_generation == 7
    assert value.policy.control_generation == 3
    assert value.policy.rollback_generation == 2
    assert value.policy.control_reply_strategy is rollout.RolloutReplyStrategy.LEGACY
    assert value.policy.treatment_reply_strategy is rollout.RolloutReplyStrategy.REPLY_BRIEF
    assert value.control_configured is True
    assert value.rollback_configured is True
    assert value.enrolled(123) is True
    assert value.enrolled(999) is False
    assert value.policy_for_group(123).stage is rollout.FeatureStage.SESSION_RHYTHM
    assert value.policy_for_group(456).stage is rollout.FeatureStage.FEEDBACK_APPLY


@pytest.mark.parametrize("key,value", [
    ("PROMPT_ROLLOUT_ENABLED", "maybe"),
    ("PROMPT_ROLLOUT_MODE", "random"),
    ("PROMPT_ROLLOUT_GROUPS", "123,123"),
    ("PROMPT_ROLLOUT_STAGE", "5"),
    ("PROMPT_ROLLOUT_STAGE_BY_GROUP", "123:2,123:3"),
    ("PROMPT_ROLLOUT_PERCENT", "101"),
    ("PROMPT_ROLLOUT_ASSIGNMENT_SCOPE", "speaker-ish"),
    ("PROMPT_ROLLOUT_GENERATION", "0"),
    ("PROMPT_ROLLOUT_CONTROL_RENDERER", "current"),
    ("PROMPT_ROLLOUT_CONTROL_REPLY_STRATEGY", "random"),
])
def test_invalid_settings_fail_closed_without_raising(key, value):
    parsed = settings(**{key: value})
    assert parsed.policy.valid is False
    plan = rollout.resolve_rollout(
        parsed.policy_for_group(123), enrolled=parsed.enrolled(123),
        route=rollout.RolloutRoute.DIRECT, secret=parsed.secret,
        group_key="123", user_key="456",
    )
    assert plan.reason is rollout.RolloutReason.INVALID_CONFIG
    assert plan.eligible is False


def test_settings_reject_hostile_container_and_hide_private_values():
    class Hostile(dict):
        def items(self):
            raise AssertionError("must not inspect hostile mapping")

    invalid = runtime.load_rollout_settings(Hostile())
    assert invalid.policy.valid is False

    value = settings()
    rendered = repr(value)
    assert "123" not in rendered
    assert "456" not in rendered
    assert "synthetic-secret-material" not in rendered
    assert copy.copy(value) is value
    assert copy.deepcopy(value) is value
    with pytest.raises(TypeError, match="not serializable"):
        pickle.dumps(value)


def test_enrollment_and_stage_overrides_fail_closed_against_global_boundaries():
    widened = settings(PROMPT_ROLLOUT_GROUPS="123,999")
    assert widened.policy.valid is False
    orphan_stage = settings(PROMPT_ROLLOUT_STAGE_BY_GROUP="999:2")
    assert orphan_stage.policy.valid is False


def test_shadow_metadata_is_fixed_enum_and_content_safe():
    metadata = runtime.ShadowPromptMetadata(
        outcome=runtime.CompilerOutcome.SUCCESS,
        live_size=runtime.PromptSizeBucket.SMALL,
        candidate_size=runtime.PromptSizeBucket.MEDIUM,
        delta=runtime.PromptDeltaBucket.LARGER,
        section_count=7,
        truncated=True,
        reply_mode=conversation_state.ReplyMode.ANSWER,
        addressee=conversation_state.Addressee.CURRENT_SENDER,
        group_style=True,
        session_rhythm=True,
        user_style=False,
    )
    assert metadata.to_public() == {
        "outcome": "success",
        "live_size": "small",
        "candidate_size": "medium",
        "delta": "larger",
        "section_count": 7,
        "truncated": True,
        "reply_mode": "answer",
        "addressee": "current_sender",
        "group_style": True,
        "session_rhythm": True,
        "user_style": False,
        "failure_reason": "none",
        "content_hidden": True,
    }
    with pytest.raises(TypeError, match="reply mode"):
        runtime.ShadowPromptMetadata(
            runtime.CompilerOutcome.SUCCESS,
            runtime.PromptSizeBucket.SMALL,
            runtime.PromptSizeBucket.SMALL,
            runtime.PromptDeltaBucket.SIMILAR,
            reply_mode="answer",
        )


@pytest.mark.parametrize("size,expected", [
    (0, runtime.PromptSizeBucket.EMPTY),
    (1, runtime.PromptSizeBucket.SMALL),
    (1000, runtime.PromptSizeBucket.SMALL),
    (1001, runtime.PromptSizeBucket.MEDIUM),
    (3001, runtime.PromptSizeBucket.LARGE),
    (7001, runtime.PromptSizeBucket.OVERSIZE),
    (-1, runtime.PromptSizeBucket.EMPTY),
])
def test_prompt_size_buckets_are_bounded(size, expected):
    assert runtime.prompt_size_bucket(size) is expected


@pytest.mark.parametrize("milliseconds,expected", [
    (0, "lt_250"),
    (250, "250_500"),
    (500, "500_1000"),
    (1000, "1000_2000"),
    (2000, "ge_2000"),
    (float("nan"), "unknown"),
    (-1, "unknown"),
    (True, "unknown"),
])
def test_latency_buckets_are_fixed(milliseconds, expected):
    assert runtime.latency_bucket(milliseconds) == expected


def test_observer_is_thread_safe_fixed_cardinality_and_resettable():
    observer = runtime.RolloutObserver()
    values = [observation() for _ in range(400)]
    with ThreadPoolExecutor(max_workers=8) as executor:
        assert all(executor.map(observer.observe, values))
    assert observer.observe({"reply": "private"}) is False
    with pytest.raises(TypeError, match="cannot be copied"):
        copy.copy(observer)
    with pytest.raises(TypeError, match="cannot be copied"):
        copy.deepcopy(observer)
    with pytest.raises(TypeError, match="cannot be pickled"):
        pickle.dumps(observer)

    snapshot = observer.snapshot()
    assert snapshot["variants"] == {"control_legacy": 0, "social_v2": 400}
    assert snapshot["stages"] == {"0": 0, "1": 0, "2": 400, "3": 0, "4": 0}
    assert snapshot["routes"] == {"direct": 400, "proactive": 0}
    assert snapshot["outcomes"]["resolved"] == 400
    assert snapshot["prompt_sizes"] == {
        "empty": 0, "small": 0, "medium": 400, "large": 0, "oversize": 0,
    }
    assert snapshot["latency"] == {
        "unknown": 0, "lt_250": 0, "250_500": 0, "500_1000": 400,
        "1000_2000": 0, "ge_2000": 0,
    }
    assert snapshot["prompt_delta"] == {
        "much_smaller": 0, "smaller": 0, "similar": 0, "larger": 0, "much_larger": 0,
    }
    assert snapshot["compiler"] == {"success": 0, "failure": 0}
    assert snapshot["content_hidden"] is True
    assert snapshot["assignments_hidden"] is True
    assert "private" not in repr(snapshot)

    observer.reset()
    reset = observer.snapshot()
    assert sum(reset["variants"].values()) == 0
    assert sum(reset["outcomes"].values()) == 0


def test_shadow_observation_records_only_fixed_aggregate_metadata():
    observer = runtime.RolloutObserver()
    metadata = runtime.ShadowPromptMetadata(
        outcome=runtime.CompilerOutcome.SUCCESS,
        live_size=runtime.PromptSizeBucket.SMALL,
        candidate_size=runtime.PromptSizeBucket.MEDIUM,
        delta=runtime.PromptDeltaBucket.LARGER,
        section_count=5,
        reply_mode=conversation_state.ReplyMode.ANSWER,
    )
    assert observer.observe_shadow(
        metadata,
        stage=rollout.FeatureStage.USER_STYLE,
        route=rollout.RolloutRoute.DIRECT,
    ) is True
    snapshot = observer.snapshot()
    assert snapshot["shadow"] == {"success": 1, "failure": 0, "healthy": True}
    assert snapshot["prompt_delta"]["larger"] == 1
    assert snapshot["compiler"]["success"] == 1


def test_delta_bucket_boundaries_are_deterministic():
    assert runtime.prompt_delta_bucket(100, 60) is runtime.PromptDeltaBucket.MUCH_SMALLER
    assert runtime.prompt_delta_bucket(100, 85) is runtime.PromptDeltaBucket.SMALLER
    assert runtime.prompt_delta_bucket(100, 115) is runtime.PromptDeltaBucket.SIMILAR
    assert runtime.prompt_delta_bucket(100, 150) is runtime.PromptDeltaBucket.LARGER
    assert runtime.prompt_delta_bucket(100, 151) is runtime.PromptDeltaBucket.MUCH_LARGER
    assert runtime.prompt_delta_bucket(0, 100) is runtime.PromptDeltaBucket.SIMILAR

import copy
import pickle

import pytest

from qq_hermes_bridge import prompt_rollout as rollout


SECRET = b"synthetic-rollout-secret-material"


def config(**changes):
    values = dict(
        enabled=True,
        mode=rollout.RolloutMode.STABLE,
        stage=rollout.FeatureStage.COMPILER_ONLY,
        percent=0,
        assignment_scope=rollout.AssignmentScope.GROUP,
        secret_configured=True,
        current_renderer=rollout.RolloutRenderer.SOCIAL_V2,
        control_renderer=rollout.RolloutRenderer.LEGACY,
        treatment_renderer=rollout.RolloutRenderer.SOCIAL_V2,
        rollback_renderer=rollout.RolloutRenderer.LEGACY,
        config_generation=7,
        control_generation=3,
        rollback_generation=2,
    )
    values.update(changes)
    return rollout.RolloutConfig(**values)


def resolve(value=None, **kwargs):
    return rollout.resolve_rollout(
        value or config(), enrolled=kwargs.pop("enrolled", True),
        route=kwargs.pop("route", rollout.RolloutRoute.DIRECT),
        secret=kwargs.pop("secret", SECRET), group_key=kwargs.pop("group_key", "g1"),
        user_key=kwargs.pop("user_key", "u1"), **kwargs,
    )


@pytest.mark.parametrize("stage,expected", [
    (rollout.FeatureStage.COMPILER_ONLY, (False, False, False, False)),
    (rollout.FeatureStage.GROUP_STYLE, (True, False, False, False)),
    (rollout.FeatureStage.SESSION_RHYTHM, (True, True, False, False)),
    (rollout.FeatureStage.USER_STYLE, (True, True, True, False)),
    (rollout.FeatureStage.FEEDBACK_APPLY, (True, True, True, True)),
])
def test_stage_flags_are_exact_and_monotonic(stage, expected):
    flags = rollout.flags_for_stage(stage)
    assert (flags.group_style, flags.session_rhythm, flags.user_style, flags.feedback_apply) == expected


def test_kill_switches_cascade_without_skipping_dependencies():
    flags = rollout.flags_for_stage(
        rollout.FeatureStage.FEEDBACK_APPLY,
        rollout.LayerKillSwitches(group_style=True, session_rhythm=False, user_style=True, feedback_apply=True),
    )
    assert flags == rollout.FeatureFlags(True, False, False, False)


def test_stage_transition_accepts_only_same_or_next():
    assert rollout.transition_stage(rollout.FeatureStage.GROUP_STYLE, rollout.FeatureStage.GROUP_STYLE) is rollout.FeatureStage.GROUP_STYLE
    assert rollout.transition_stage(rollout.FeatureStage.GROUP_STYLE, rollout.FeatureStage.SESSION_RHYTHM) is rollout.FeatureStage.SESSION_RHYTHM
    assert rollout.transition_stage(rollout.FeatureStage.GROUP_STYLE, rollout.FeatureStage.FEEDBACK_APPLY) is None
    assert rollout.transition_stage(rollout.FeatureStage.USER_STYLE, rollout.FeatureStage.SESSION_RHYTHM) is None


def test_precedence_disabled_rollback_unenrolled_shadow_and_stable():
    disabled = resolve(config(enabled=False))
    assert disabled.reason is rollout.RolloutReason.DISABLED
    assert disabled.use_current_configuration is True
    rollback = resolve(config(mode=rollout.RolloutMode.ROLLBACK), enrolled=False)
    assert rollback.reason is rollout.RolloutReason.NOT_ENROLLED
    assert rollback.use_current_configuration is True
    enrolled_rollback = resolve(config(mode=rollout.RolloutMode.ROLLBACK), enrolled=True)
    assert enrolled_rollback.reason is rollout.RolloutReason.ROLLBACK
    assert enrolled_rollback.live_renderer is rollout.RolloutRenderer.LEGACY
    assert enrolled_rollback.live_reply_strategy is rollout.RolloutReplyStrategy.LEGACY
    unenrolled = resolve(config(), enrolled=False)
    assert unenrolled.reason is rollout.RolloutReason.NOT_ENROLLED
    assert unenrolled.use_current_configuration is True
    shadow = resolve(config(mode=rollout.RolloutMode.SHADOW, stage=rollout.FeatureStage.USER_STYLE))
    assert shadow.live_variant is rollout.RolloutVariant.CONTROL
    assert shadow.shadow_variant is rollout.RolloutVariant.TREATMENT
    assert shadow.features == rollout.FeatureFlags(True, True, True, False)
    stable = resolve(config(stage=rollout.FeatureStage.SESSION_RHYTHM))
    assert stable.live_variant is rollout.RolloutVariant.TREATMENT
    assert stable.features == rollout.FeatureFlags(True, True, False, False)
    assert stable.use_current_configuration is False


def test_experiment_boundaries_and_missing_secret_fail_closed():
    zero = resolve(config(mode=rollout.RolloutMode.EXPERIMENT, percent=0))
    full = resolve(config(mode=rollout.RolloutMode.EXPERIMENT, percent=100))
    assert zero.live_variant is rollout.RolloutVariant.CONTROL
    assert zero.live_reply_strategy is rollout.RolloutReplyStrategy.LEGACY
    assert zero.config_generation == 3
    assert full.live_variant is rollout.RolloutVariant.TREATMENT
    assert full.live_reply_strategy is rollout.RolloutReplyStrategy.REPLY_BRIEF
    assert full.config_generation == 7
    missing = resolve(config(mode=rollout.RolloutMode.EXPERIMENT, percent=50, secret_configured=False), secret=b"")
    assert missing.reason is rollout.RolloutReason.INVALID_CONFIG


def test_sticky_group_assignment_is_restart_stable_and_generation_rotates():
    first = rollout.sticky_assignment(
        secret=SECRET, generation=1, percent=50, scope=rollout.AssignmentScope.GROUP,
        group_key="group-a", user_key="user-a",
    )
    second = rollout.sticky_assignment(
        secret=SECRET, generation=1, percent=50, scope=rollout.AssignmentScope.GROUP,
        group_key="group-a", user_key="other-user",
    )
    rotated = rollout.sticky_assignment(
        secret=SECRET, generation=2, percent=50, scope=rollout.AssignmentScope.GROUP,
        group_key="group-a", user_key="user-a",
    )
    assert first == second
    assert rotated is not None and first is not None and rotated.bucket != first.bucket


def test_user_scope_is_sticky_but_proactive_forces_group_scope():
    direct_a = rollout.sticky_assignment(
        secret=SECRET, generation=1, percent=50, scope=rollout.AssignmentScope.USER,
        group_key="g", user_key="u-a", route=rollout.RolloutRoute.DIRECT,
    )
    direct_b = rollout.sticky_assignment(
        secret=SECRET, generation=1, percent=50, scope=rollout.AssignmentScope.USER,
        group_key="g", user_key="u-b", route=rollout.RolloutRoute.DIRECT,
    )
    proactive_a = rollout.sticky_assignment(
        secret=SECRET, generation=1, percent=50, scope=rollout.AssignmentScope.USER,
        group_key="g", user_key="u-a", route=rollout.RolloutRoute.PROACTIVE,
    )
    proactive_b = rollout.sticky_assignment(
        secret=SECRET, generation=1, percent=50, scope=rollout.AssignmentScope.USER,
        group_key="g", user_key="u-b", route=rollout.RolloutRoute.PROACTIVE,
    )
    assert direct_a is not None and direct_b is not None
    assert proactive_a == proactive_b
    assert proactive_a.scope is rollout.AssignmentScope.GROUP


def test_cross_group_assignment_and_hostile_inputs_fail_closed():
    first = rollout.sticky_assignment(secret=SECRET, generation=1, percent=50,
                                      scope=rollout.AssignmentScope.GROUP, group_key="g-a")
    second = rollout.sticky_assignment(secret=SECRET, generation=1, percent=50,
                                       scope=rollout.AssignmentScope.GROUP, group_key="g-b")
    assert first is not None and second is not None and first.bucket != second.bucket

    class Hostile:
        def __str__(self):
            raise AssertionError("must not coerce hostile key")

    assert rollout.sticky_assignment(secret=SECRET, generation=1, percent=50,
                                     scope=rollout.AssignmentScope.GROUP, group_key=Hostile()) is None


def test_contract_copy_pickle_and_repr_hide_bucket_and_keys():
    plan = resolve(config(mode=rollout.RolloutMode.EXPERIMENT, percent=50), group_key="private-group", user_key="private-user")
    assert copy.copy(plan) == plan
    assert copy.deepcopy(plan) == plan
    assert pickle.loads(pickle.dumps(plan)) == plan
    rendered = repr(plan)
    assert "private-group" not in rendered
    assert "private-user" not in rendered
    assert str(plan.sticky_bucket) not in rendered

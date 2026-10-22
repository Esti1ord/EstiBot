"""Pure immutable staged prompt-rollout policy and sticky assignment."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, IntEnum
import hashlib
import hmac
import math


class _ValueEnum(str, Enum):
    def __str__(self) -> str:
        return self.value


class RolloutMode(_ValueEnum):
    STABLE = "stable"
    SHADOW = "shadow"
    EXPERIMENT = "experiment"
    ROLLBACK = "rollback"


class AssignmentScope(_ValueEnum):
    GROUP = "group"
    USER = "user"


class RolloutVariant(_ValueEnum):
    CONTROL = "control_legacy"
    TREATMENT = "social_v2"


class RolloutRenderer(_ValueEnum):
    LEGACY = "legacy"
    ENVELOPE = "envelope"
    SOCIAL_V2 = "social_v2"
    TRANSCRIPT_V1 = "transcript_v1"


class RolloutReplyStrategy(_ValueEnum):
    LEGACY = "legacy"
    REPLY_BRIEF = "reply_brief"


class RolloutRoute(_ValueEnum):
    DIRECT = "direct"
    PROACTIVE = "proactive"


class RolloutReason(_ValueEnum):
    DISABLED = "disabled"
    INVALID_CONFIG = "invalid_config"
    ROLLBACK = "rollback"
    NOT_ENROLLED = "not_enrolled"
    SHADOW = "shadow"
    EXPERIMENT_CONTROL = "experiment_control"
    EXPERIMENT_TREATMENT = "experiment_treatment"
    STABLE_TREATMENT = "stable_treatment"


class FeatureStage(IntEnum):
    COMPILER_ONLY = 0
    GROUP_STYLE = 1
    SESSION_RHYTHM = 2
    USER_STYLE = 3
    FEEDBACK_APPLY = 4


@dataclass(frozen=True, slots=True)
class LayerKillSwitches:
    group_style: bool = True
    session_rhythm: bool = True
    user_style: bool = True
    feedback_apply: bool = True

    def __post_init__(self) -> None:
        if any(type(value) is not bool for value in (
            self.group_style, self.session_rhythm, self.user_style, self.feedback_apply,
        )):
            raise TypeError("invalid rollout kill switch")


@dataclass(frozen=True, slots=True)
class FeatureFlags:
    group_style: bool = False
    session_rhythm: bool = False
    user_style: bool = False
    feedback_apply: bool = False

    def __post_init__(self) -> None:
        if any(type(value) is not bool for value in (
            self.group_style, self.session_rhythm, self.user_style, self.feedback_apply,
        )):
            raise TypeError("invalid rollout feature flags")
        if self.feedback_apply and not (self.group_style and self.session_rhythm and self.user_style):
            raise ValueError("feedback stage requires prior layers")
        if self.user_style and not (self.group_style and self.session_rhythm):
            raise ValueError("user stage requires prior layers")
        if self.session_rhythm and not self.group_style:
            raise ValueError("session stage requires group style")


@dataclass(frozen=True, slots=True)
class RolloutConfig:
    enabled: bool = False
    mode: RolloutMode = RolloutMode.STABLE
    stage: FeatureStage = FeatureStage.COMPILER_ONLY
    percent: int = 0
    assignment_scope: AssignmentScope = AssignmentScope.GROUP
    secret_configured: bool = False
    current_renderer: RolloutRenderer = RolloutRenderer.SOCIAL_V2
    control_renderer: RolloutRenderer = RolloutRenderer.LEGACY
    treatment_renderer: RolloutRenderer = RolloutRenderer.SOCIAL_V2
    rollback_renderer: RolloutRenderer = RolloutRenderer.LEGACY
    current_reply_strategy: RolloutReplyStrategy = RolloutReplyStrategy.REPLY_BRIEF
    control_reply_strategy: RolloutReplyStrategy = RolloutReplyStrategy.LEGACY
    treatment_reply_strategy: RolloutReplyStrategy = RolloutReplyStrategy.REPLY_BRIEF
    rollback_reply_strategy: RolloutReplyStrategy = RolloutReplyStrategy.LEGACY
    config_generation: int = 1
    control_generation: int = 1
    rollback_generation: int = 1
    valid: bool = True

    def __post_init__(self) -> None:
        if type(self.enabled) is not bool or type(self.secret_configured) is not bool or type(self.valid) is not bool:
            raise TypeError("invalid rollout config flag")
        for name, kind in (("mode", RolloutMode), ("stage", FeatureStage), ("assignment_scope", AssignmentScope),
                           ("current_renderer", RolloutRenderer), ("control_renderer", RolloutRenderer),
                           ("treatment_renderer", RolloutRenderer), ("rollback_renderer", RolloutRenderer),
                           ("current_reply_strategy", RolloutReplyStrategy),
                           ("control_reply_strategy", RolloutReplyStrategy),
                           ("treatment_reply_strategy", RolloutReplyStrategy),
                           ("rollback_reply_strategy", RolloutReplyStrategy)):
            if type(getattr(self, name)) is not kind:
                raise TypeError(f"invalid rollout {name}")
        if type(self.percent) is not int or not 0 <= self.percent <= 100:
            raise ValueError("invalid rollout percent")
        for name in ("config_generation", "control_generation", "rollback_generation"):
            value = getattr(self, name)
            if type(value) is not int or not 1 <= value <= 1_000_000_000:
                raise ValueError("invalid rollout generation")


@dataclass(frozen=True, slots=True, repr=False)
class StickyAssignment:
    variant: RolloutVariant
    bucket: int = field(repr=False)
    scope: AssignmentScope = AssignmentScope.GROUP

    def __post_init__(self) -> None:
        if type(self.variant) is not RolloutVariant or type(self.scope) is not AssignmentScope:
            raise TypeError("invalid sticky assignment")
        if type(self.bucket) is not int or not 0 <= self.bucket < 10_000:
            raise ValueError("invalid sticky bucket")

    def __repr__(self) -> str:
        return f"StickyAssignment(variant={self.variant.value!r}, scope={self.scope.value!r})"


@dataclass(frozen=True, slots=True, repr=False)
class RolloutPlan:
    mode: RolloutMode
    live_variant: RolloutVariant
    live_renderer: RolloutRenderer
    live_reply_strategy: RolloutReplyStrategy
    shadow_variant: RolloutVariant | None
    shadow_renderer: RolloutRenderer | None
    shadow_reply_strategy: RolloutReplyStrategy | None
    stage: FeatureStage
    features: FeatureFlags
    control_features: FeatureFlags
    reason: RolloutReason
    config_generation: int
    rollback_generation: int
    sticky_bucket: int = field(default=0, repr=False)
    eligible: bool = False

    def __post_init__(self) -> None:
        for name, kind in (("mode", RolloutMode), ("live_variant", RolloutVariant),
                           ("live_renderer", RolloutRenderer), ("live_reply_strategy", RolloutReplyStrategy),
                           ("stage", FeatureStage),
                           ("features", FeatureFlags), ("control_features", FeatureFlags),
                           ("reason", RolloutReason)):
            if type(getattr(self, name)) is not kind:
                raise TypeError(f"invalid rollout plan {name}")
        if self.shadow_variant is not None and type(self.shadow_variant) is not RolloutVariant:
            raise TypeError("invalid shadow variant")
        if self.shadow_renderer is not None and type(self.shadow_renderer) is not RolloutRenderer:
            raise TypeError("invalid shadow renderer")
        if self.shadow_reply_strategy is not None and type(self.shadow_reply_strategy) is not RolloutReplyStrategy:
            raise TypeError("invalid shadow reply strategy")
        if len({self.shadow_variant is None, self.shadow_renderer is None, self.shadow_reply_strategy is None}) != 1:
            raise ValueError("incomplete shadow plan")
        if any(type(value) is not int or not 1 <= value <= 1_000_000_000 for value in (
            self.config_generation, self.rollback_generation,
        )):
            raise ValueError("invalid plan generation")
        if type(self.sticky_bucket) is not int or not 0 <= self.sticky_bucket < 10_000:
            raise ValueError("invalid plan bucket")
        if type(self.eligible) is not bool:
            raise TypeError("invalid eligibility")

    @property
    def shadow_enabled(self) -> bool:
        return self.shadow_variant is not None

    @property
    def use_current_configuration(self) -> bool:
        return self.reason in {
            RolloutReason.DISABLED,
            RolloutReason.INVALID_CONFIG,
            RolloutReason.NOT_ENROLLED,
        }

    def __repr__(self) -> str:
        return (
            "RolloutPlan("
            f"mode={self.mode.value!r}, live_variant={self.live_variant.value!r}, "
            f"live_renderer={self.live_renderer.value!r}, live_reply_strategy={self.live_reply_strategy.value!r}, "
            f"stage={int(self.stage)}, "
            f"reason={self.reason.value!r}, eligible={self.eligible}, shadow_enabled={self.shadow_enabled})"
        )


def flags_for_stage(stage: FeatureStage, kills: LayerKillSwitches | None = None) -> FeatureFlags:
    if type(stage) is not FeatureStage:
        raise TypeError("stage must be FeatureStage")
    active = kills if type(kills) is LayerKillSwitches else LayerKillSwitches()
    group = bool(stage >= FeatureStage.GROUP_STYLE and active.group_style)
    session = bool(stage >= FeatureStage.SESSION_RHYTHM and group and active.session_rhythm)
    user = bool(stage >= FeatureStage.USER_STYLE and session and active.user_style)
    feedback = bool(stage >= FeatureStage.FEEDBACK_APPLY and user and active.feedback_apply)
    return FeatureFlags(group, session, user, feedback)


def transition_stage(current: object, requested: object) -> FeatureStage | None:
    if type(current) is not FeatureStage or type(requested) is not FeatureStage:
        return None
    return requested if requested == current or int(requested) == int(current) + 1 else None


def sticky_assignment(
    *,
    secret: object,
    generation: object,
    percent: object,
    scope: object,
    group_key: object,
    user_key: object = "",
    route: RolloutRoute = RolloutRoute.DIRECT,
) -> StickyAssignment | None:
    if (
        type(secret) is not bytes or len(secret) < 16
        or type(generation) is not int or not 1 <= generation <= 1_000_000_000
        or type(percent) is not int or not 0 <= percent <= 100
        or type(scope) is not AssignmentScope or type(route) is not RolloutRoute
        or type(group_key) is not str or not _safe_scope_key(group_key)
        or type(user_key) is not str or (user_key and not _safe_scope_key(user_key))
    ):
        return None
    effective_scope = AssignmentScope.GROUP if route is RolloutRoute.PROACTIVE else scope
    if effective_scope is AssignmentScope.USER and not user_key:
        return None
    scope_value = group_key if effective_scope is AssignmentScope.GROUP else f"{group_key}:{user_key}"
    material = f"prompt-rollout-v1\0{generation}\0{effective_scope.value}\0{scope_value}".encode("ascii")
    digest = hmac.new(secret, material, hashlib.sha256).digest()
    bucket = int.from_bytes(digest[:8], "big") % 10_000
    variant = RolloutVariant.TREATMENT if bucket < percent * 100 else RolloutVariant.CONTROL
    return StickyAssignment(variant, bucket, effective_scope)


def resolve_rollout(
    config: object,
    *,
    enrolled: object,
    route: RolloutRoute,
    secret: object = b"",
    group_key: object = "",
    user_key: object = "",
    kills: LayerKillSwitches | None = None,
) -> RolloutPlan:
    if type(config) is not RolloutConfig or type(enrolled) is not bool or type(route) is not RolloutRoute:
        return _fallback_plan(RolloutRenderer.SOCIAL_V2, RolloutReason.INVALID_CONFIG)
    fallback = _fallback_plan(config.current_renderer, RolloutReason.DISABLED,
                              reply_strategy=config.current_reply_strategy, generation=config.config_generation,
                              rollback_generation=config.rollback_generation)
    if not config.valid:
        return _fallback_plan(config.current_renderer, RolloutReason.INVALID_CONFIG,
                              reply_strategy=config.current_reply_strategy,
                              generation=config.config_generation, rollback_generation=config.rollback_generation)
    if not config.enabled:
        return fallback
    if not enrolled:
        return _fallback_plan(config.current_renderer, RolloutReason.NOT_ENROLLED,
                              reply_strategy=config.current_reply_strategy,
                              generation=config.config_generation, rollback_generation=config.rollback_generation)
    if config.mode is RolloutMode.ROLLBACK:
        return RolloutPlan(
            mode=RolloutMode.ROLLBACK, live_variant=RolloutVariant.CONTROL,
            live_renderer=config.rollback_renderer, live_reply_strategy=config.rollback_reply_strategy,
            shadow_variant=None, shadow_renderer=None, shadow_reply_strategy=None,
            stage=FeatureStage.COMPILER_ONLY, features=FeatureFlags(), control_features=FeatureFlags(),
            reason=RolloutReason.ROLLBACK, config_generation=config.rollback_generation,
            rollback_generation=config.rollback_generation, eligible=enrolled,
        )
    treatment_flags = flags_for_stage(config.stage, kills)
    if config.mode is RolloutMode.SHADOW:
        return RolloutPlan(
            mode=config.mode, live_variant=RolloutVariant.CONTROL, live_renderer=config.control_renderer,
            live_reply_strategy=config.control_reply_strategy,
            shadow_variant=RolloutVariant.TREATMENT, shadow_renderer=config.treatment_renderer,
            shadow_reply_strategy=config.treatment_reply_strategy,
            stage=config.stage, features=treatment_flags, control_features=FeatureFlags(),
            reason=RolloutReason.SHADOW, config_generation=config.control_generation,
            rollback_generation=config.rollback_generation, eligible=True,
        )
    if config.mode is RolloutMode.EXPERIMENT:
        if not config.secret_configured:
            return _fallback_plan(config.current_renderer, RolloutReason.INVALID_CONFIG,
                                  reply_strategy=config.current_reply_strategy,
                                  generation=config.config_generation, rollback_generation=config.rollback_generation)
        assignment = sticky_assignment(
            secret=secret, generation=config.config_generation, percent=config.percent,
            scope=config.assignment_scope, group_key=group_key, user_key=user_key, route=route,
        )
        if assignment is None:
            return _fallback_plan(config.current_renderer, RolloutReason.INVALID_CONFIG,
                                  reply_strategy=config.current_reply_strategy,
                                  generation=config.config_generation, rollback_generation=config.rollback_generation)
        treatment = assignment.variant is RolloutVariant.TREATMENT
        return RolloutPlan(
            mode=config.mode, live_variant=assignment.variant,
            live_renderer=config.treatment_renderer if treatment else config.control_renderer,
            live_reply_strategy=config.treatment_reply_strategy if treatment else config.control_reply_strategy,
            shadow_variant=None, shadow_renderer=None, shadow_reply_strategy=None, stage=config.stage,
            features=treatment_flags if treatment else FeatureFlags(), control_features=FeatureFlags(),
            reason=RolloutReason.EXPERIMENT_TREATMENT if treatment else RolloutReason.EXPERIMENT_CONTROL,
            config_generation=config.config_generation if treatment else config.control_generation,
            rollback_generation=config.rollback_generation,
            sticky_bucket=assignment.bucket, eligible=True,
        )
    return RolloutPlan(
        mode=config.mode, live_variant=RolloutVariant.TREATMENT, live_renderer=config.treatment_renderer,
        live_reply_strategy=config.treatment_reply_strategy,
        shadow_variant=None, shadow_renderer=None, shadow_reply_strategy=None, stage=config.stage,
        features=treatment_flags, control_features=FeatureFlags(),
        reason=RolloutReason.STABLE_TREATMENT, config_generation=config.config_generation,
        rollback_generation=config.rollback_generation, eligible=True,
    )


def _fallback_plan(
    renderer: RolloutRenderer,
    reason: RolloutReason,
    *,
    reply_strategy: RolloutReplyStrategy = RolloutReplyStrategy.REPLY_BRIEF,
    generation: int = 1,
    rollback_generation: int = 1,
) -> RolloutPlan:
    return RolloutPlan(
        mode=RolloutMode.STABLE, live_variant=RolloutVariant.TREATMENT,
        live_renderer=renderer, live_reply_strategy=reply_strategy,
        shadow_variant=None, shadow_renderer=None, shadow_reply_strategy=None,
        stage=FeatureStage.FEEDBACK_APPLY, features=FeatureFlags(True, True, True, True),
        control_features=FeatureFlags(), reason=reason,
        config_generation=generation, rollback_generation=rollback_generation,
        eligible=False,
    )


def _safe_scope_key(value: str) -> bool:
    return 1 <= len(value) <= 128 and value.isascii() and all(char.isalnum() or char in "_-" for char in value)

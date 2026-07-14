"""Content-safe runtime configuration, shadow metadata, and rollout telemetry."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum
import math
import re
import threading

from . import prompt_rollout
from . import conversation_state


ROLLOUT_ENV_KEYS = (
    "PROMPT_ROLLOUT_ENABLED",
    "PROMPT_ROLLOUT_MODE",
    "PROMPT_ROLLOUT_GROUPS",
    "PROMPT_ROLLOUT_STAGE",
    "PROMPT_ROLLOUT_STAGE_BY_GROUP",
    "PROMPT_ROLLOUT_PERCENT",
    "PROMPT_ROLLOUT_ASSIGNMENT_SCOPE",
    "PROMPT_ROLLOUT_HMAC_SECRET",
    "PROMPT_ROLLOUT_GENERATION",
    "PROMPT_ROLLOUT_CONTROL_RENDERER",
    "PROMPT_ROLLOUT_TREATMENT_RENDERER",
    "PROMPT_ROLLOUT_ROLLBACK_RENDERER",
    "PROMPT_ROLLOUT_CONTROL_REPLY_STRATEGY",
    "PROMPT_ROLLOUT_TREATMENT_REPLY_STRATEGY",
    "PROMPT_ROLLOUT_ROLLBACK_REPLY_STRATEGY",
    "PROMPT_ROLLOUT_CONTROL_GENERATION",
    "PROMPT_ROLLOUT_ROLLBACK_GENERATION",
    "PROMPT_RENDERER",
    "REPLY_STRATEGY",
)


class _ValueEnum(str, Enum):
    def __str__(self) -> str:
        return self.value


class PromptSizeBucket(_ValueEnum):
    EMPTY = "empty"
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"
    OVERSIZE = "oversize"


class PromptDeltaBucket(_ValueEnum):
    MUCH_SMALLER = "much_smaller"
    SMALLER = "smaller"
    SIMILAR = "similar"
    LARGER = "larger"
    MUCH_LARGER = "much_larger"


class CompilerOutcome(_ValueEnum):
    SUCCESS = "success"
    FAILURE = "failure"


class RolloutOutcome(_ValueEnum):
    RESOLVED = "resolved"
    COMPILER_SUCCESS = "compiler_success"
    COMPILER_FAILURE = "compiler_failure"
    SHADOW_SUCCESS = "shadow_success"
    SHADOW_FAILURE = "shadow_failure"
    DIRECT_ACCEPT = "direct_accept"
    DIRECT_RETRY = "direct_retry"
    DIRECT_FAILURE = "direct_failure"
    PROACTIVE_CANDIDATE = "proactive_candidate"
    PROACTIVE_SILENCE = "proactive_silence"
    PROACTIVE_SEND = "proactive_send"
    PROACTIVE_SUPPRESS = "proactive_suppress"
    SEARCH_SUFFICIENT = "search_sufficient"
    SEARCH_FAILED = "search_failed"
    SEARCH_FALSE_REFUSAL = "search_false_refusal"
    PRIVACY_FAILURE = "privacy_failure"
    SAFETY_FAILURE = "safety_failure"
    ARTIFACT_FAILURE = "artifact_failure"
    TRANSPORT_FAILURE = "transport_failure"


class ShadowFailureReason(_ValueEnum):
    NONE = "none"
    INVALID_PLAN = "invalid_plan"
    COMPILE_ERROR = "compile_error"
    INVALID_RENDER = "invalid_render"
    INTERNAL_ERROR = "internal_error"


@dataclass(frozen=True, slots=True, repr=False)
class RuntimeRolloutSettings:
    policy: prompt_rollout.RolloutConfig
    enrolled_groups: frozenset[int] = field(default_factory=frozenset, repr=False)
    group_stages: tuple[tuple[int, prompt_rollout.FeatureStage], ...] = field(default=(), repr=False)
    secret: bytes = field(default=b"", repr=False)
    control_configured: bool = False
    rollback_configured: bool = False

    def __post_init__(self) -> None:
        if type(self.policy) is not prompt_rollout.RolloutConfig:
            raise TypeError("invalid rollout policy")
        if type(self.enrolled_groups) is not frozenset or len(self.enrolled_groups) > 128 or any(
            type(value) is not int or not 0 < value < 10**32 for value in self.enrolled_groups
        ):
            raise TypeError("invalid rollout enrollment")
        if type(self.group_stages) is not tuple or len(self.group_stages) > 128 or any(
            type(item) is not tuple or len(item) != 2 or type(item[0]) is not int
            or not 0 < item[0] < 10**32 or type(item[1]) is not prompt_rollout.FeatureStage
            for item in self.group_stages
        ):
            raise TypeError("invalid rollout stage map")
        if len({item[0] for item in self.group_stages}) != len(self.group_stages):
            raise ValueError("duplicate rollout stage")
        if type(self.secret) is not bytes or len(self.secret) > 256:
            raise TypeError("invalid rollout secret")
        if type(self.control_configured) is not bool or type(self.rollback_configured) is not bool:
            raise TypeError("invalid pinned rollout configuration")

    def __repr__(self) -> str:
        return (
            "RuntimeRolloutSettings("
            f"enabled={self.policy.enabled}, mode={self.policy.mode.value!r}, "
            f"enrolled_count={len(self.enrolled_groups)}, stage_override_count={len(self.group_stages)}, "
            f"secret_configured={bool(self.secret)}, rollback_configured={self.rollback_configured})"
        )

    def __copy__(self) -> "RuntimeRolloutSettings":
        return self

    def __deepcopy__(self, memo: object) -> "RuntimeRolloutSettings":
        return self

    def __reduce_ex__(self, protocol: int) -> object:
        raise TypeError("runtime rollout settings are not serializable")

    def valid_for_allowed_groups(self, allowed_group_ids: object) -> bool:
        return bool(
            type(allowed_group_ids) in {set, frozenset}
            and all(type(value) is int and 0 < value < 10**32 for value in allowed_group_ids)
            and self.enrolled_groups.issubset(allowed_group_ids)
            and {item[0] for item in self.group_stages}.issubset(self.enrolled_groups)
        )

    def policy_for_group(
        self,
        group_id: object,
        *,
        allowed_group_ids: object = None,
    ) -> prompt_rollout.RolloutConfig:
        if type(group_id) is not int:
            return replace(self.policy, valid=False)
        if allowed_group_ids is not None and not self.valid_for_allowed_groups(allowed_group_ids):
            return replace(self.policy, valid=False)
        stage = dict(self.group_stages).get(group_id, self.policy.stage)
        return replace(self.policy, stage=stage)

    def enrolled(self, group_id: object) -> bool:
        return type(group_id) is int and group_id in self.enrolled_groups


@dataclass(frozen=True, slots=True)
class ShadowPromptMetadata:
    outcome: CompilerOutcome
    live_size: PromptSizeBucket
    candidate_size: PromptSizeBucket
    delta: PromptDeltaBucket
    section_count: int = 0
    truncated: bool = False
    reply_mode: conversation_state.ReplyMode | None = None
    addressee: conversation_state.Addressee = conversation_state.Addressee.UNKNOWN
    group_style: bool = False
    session_rhythm: bool = False
    user_style: bool = False
    failure_reason: ShadowFailureReason = ShadowFailureReason.NONE

    def __post_init__(self) -> None:
        for name, kind in (("outcome", CompilerOutcome), ("live_size", PromptSizeBucket),
                           ("candidate_size", PromptSizeBucket), ("delta", PromptDeltaBucket),
                           ("failure_reason", ShadowFailureReason)):
            if type(getattr(self, name)) is not kind:
                raise TypeError(f"invalid shadow {name}")
        if type(self.section_count) is not int or not 0 <= self.section_count <= 64:
            raise ValueError("invalid shadow section count")
        if any(type(value) is not bool for value in (
            self.truncated, self.group_style, self.session_rhythm, self.user_style,
        )):
            raise TypeError("invalid shadow flags")
        if self.reply_mode is not None and type(self.reply_mode) is not conversation_state.ReplyMode:
            raise TypeError("invalid shadow reply mode")
        if type(self.addressee) is not conversation_state.Addressee:
            raise TypeError("invalid shadow addressee")

    def to_public(self) -> dict[str, object]:
        return {
            "outcome": self.outcome.value,
            "live_size": self.live_size.value,
            "candidate_size": self.candidate_size.value,
            "delta": self.delta.value,
            "section_count": self.section_count,
            "truncated": self.truncated,
            "reply_mode": self.reply_mode.value if self.reply_mode is not None else "unknown",
            "addressee": self.addressee.value,
            "group_style": self.group_style,
            "session_rhythm": self.session_rhythm,
            "user_style": self.user_style,
            "failure_reason": self.failure_reason.value,
            "content_hidden": True,
        }


@dataclass(frozen=True, slots=True)
class RolloutObservation:
    variant: prompt_rollout.RolloutVariant
    stage: prompt_rollout.FeatureStage
    route: prompt_rollout.RolloutRoute
    outcome: RolloutOutcome
    size_bucket: PromptSizeBucket = PromptSizeBucket.EMPTY
    latency_bucket: str = "unknown"

    def __post_init__(self) -> None:
        for name, kind in (("variant", prompt_rollout.RolloutVariant), ("stage", prompt_rollout.FeatureStage),
                           ("route", prompt_rollout.RolloutRoute), ("outcome", RolloutOutcome),
                           ("size_bucket", PromptSizeBucket)):
            if type(getattr(self, name)) is not kind:
                raise TypeError(f"invalid rollout observation {name}")
        if self.latency_bucket not in {"unknown", "lt_250", "250_500", "500_1000", "1000_2000", "ge_2000"}:
            raise ValueError("invalid latency bucket")


class RolloutObserver:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counts: dict[tuple[str, int, str, str], int] = {}
        self._size_counts: dict[str, int] = {}
        self._latency_counts: dict[str, int] = {}
        self._delta_counts: dict[str, int] = {}
        self._compiler_counts: dict[str, int] = {}
        self._shadow_success = 0
        self._shadow_failure = 0

    def __repr__(self) -> str:
        with self._lock:
            return f"RolloutObserver(category_count={len(self._counts)})"

    def __copy__(self) -> None:
        raise TypeError("rollout observers cannot be copied")

    def __deepcopy__(self, _memo: object) -> None:
        raise TypeError("rollout observers cannot be copied")

    def __reduce__(self) -> None:
        raise TypeError("rollout observers cannot be pickled")

    def observe(self, value: object) -> bool:
        if type(value) is not RolloutObservation:
            return False
        key = (value.variant.value, int(value.stage), value.route.value, value.outcome.value)
        with self._lock:
            self._counts[key] = min(2**31 - 1, self._counts.get(key, 0) + 1)
            self._size_counts[value.size_bucket.value] = min(2**31 - 1, self._size_counts.get(value.size_bucket.value, 0) + 1)
            self._latency_counts[value.latency_bucket] = min(2**31 - 1, self._latency_counts.get(value.latency_bucket, 0) + 1)
            if value.outcome is RolloutOutcome.SHADOW_SUCCESS:
                self._shadow_success = min(2**31 - 1, self._shadow_success + 1)
            elif value.outcome is RolloutOutcome.SHADOW_FAILURE:
                self._shadow_failure = min(2**31 - 1, self._shadow_failure + 1)
        return True

    def observe_shadow(
        self,
        metadata: object,
        *,
        stage: object,
        route: object,
    ) -> bool:
        if (
            type(metadata) is not ShadowPromptMetadata
            or type(stage) is not prompt_rollout.FeatureStage
            or type(route) is not prompt_rollout.RolloutRoute
        ):
            return False
        outcome = (
            RolloutOutcome.SHADOW_SUCCESS
            if metadata.outcome is CompilerOutcome.SUCCESS
            else RolloutOutcome.SHADOW_FAILURE
        )
        observed = self.observe(RolloutObservation(
            variant=prompt_rollout.RolloutVariant.TREATMENT,
            stage=stage,
            route=route,
            outcome=outcome,
            size_bucket=metadata.candidate_size,
        ))
        if not observed:
            return False
        with self._lock:
            self._delta_counts[metadata.delta.value] = min(
                2**31 - 1,
                self._delta_counts.get(metadata.delta.value, 0) + 1,
            )
            self._compiler_counts[metadata.outcome.value] = min(
                2**31 - 1,
                self._compiler_counts.get(metadata.outcome.value, 0) + 1,
            )
        return True

    def snapshot(self) -> dict[str, object]:
        with self._lock:
            variants = {variant.value: 0 for variant in prompt_rollout.RolloutVariant}
            stages = {str(int(stage)): 0 for stage in prompt_rollout.FeatureStage}
            routes = {route.value: 0 for route in prompt_rollout.RolloutRoute}
            outcomes = {outcome.value: 0 for outcome in RolloutOutcome}
            for (variant, stage, route, outcome), count in self._counts.items():
                variants[variant] += count
                stages[str(stage)] += count
                routes[route] += count
                outcomes[outcome] += count
            return {
                "variants": variants,
                "stages": stages,
                "routes": routes,
                "outcomes": outcomes,
                "prompt_sizes": {
                    bucket.value: self._size_counts.get(bucket.value, 0)
                    for bucket in PromptSizeBucket
                },
                "latency": {
                    bucket: self._latency_counts.get(bucket, 0)
                    for bucket in ("unknown", "lt_250", "250_500", "500_1000", "1000_2000", "ge_2000")
                },
                "prompt_delta": {
                    bucket.value: self._delta_counts.get(bucket.value, 0)
                    for bucket in PromptDeltaBucket
                },
                "compiler": {
                    outcome.value: self._compiler_counts.get(outcome.value, 0)
                    for outcome in CompilerOutcome
                },
                "shadow": {"success": self._shadow_success, "failure": self._shadow_failure,
                           "healthy": self._shadow_failure == 0},
                "content_hidden": True,
                "assignments_hidden": True,
            }

    def reset(self) -> None:
        with self._lock:
            self._counts.clear()
            self._size_counts.clear()
            self._latency_counts.clear()
            self._delta_counts.clear()
            self._compiler_counts.clear()
            self._shadow_success = 0
            self._shadow_failure = 0


def load_rollout_settings(
    values: object,
    *,
    allowed_group_ids: object = None,
) -> RuntimeRolloutSettings:
    if type(values) is not dict or len(values) > 64 or any(type(key) is not str or type(value) is not str for key, value in values.items()):
        return RuntimeRolloutSettings(prompt_rollout.RolloutConfig(valid=False))
    valid = True
    enabled, enabled_valid = _parse_bool(values.get("PROMPT_ROLLOUT_ENABLED", "false"))
    valid &= enabled_valid
    mode = _enum(values.get("PROMPT_ROLLOUT_MODE", "stable"), prompt_rollout.RolloutMode)
    scope = _enum(values.get("PROMPT_ROLLOUT_ASSIGNMENT_SCOPE", "group"), prompt_rollout.AssignmentScope)
    current_renderer = _enum(values.get("PROMPT_RENDERER", "social_v2"), prompt_rollout.RolloutRenderer)
    control_renderer = _enum(values.get("PROMPT_ROLLOUT_CONTROL_RENDERER", "legacy"), prompt_rollout.RolloutRenderer)
    treatment_renderer = _enum(values.get("PROMPT_ROLLOUT_TREATMENT_RENDERER", "social_v2"), prompt_rollout.RolloutRenderer)
    rollback_renderer = _enum(values.get("PROMPT_ROLLOUT_ROLLBACK_RENDERER", "legacy"), prompt_rollout.RolloutRenderer)
    current_reply_strategy = _enum(values.get("REPLY_STRATEGY", "reply_brief"), prompt_rollout.RolloutReplyStrategy)
    control_reply_strategy = _enum(values.get("PROMPT_ROLLOUT_CONTROL_REPLY_STRATEGY", "legacy"), prompt_rollout.RolloutReplyStrategy)
    treatment_reply_strategy = _enum(values.get("PROMPT_ROLLOUT_TREATMENT_REPLY_STRATEGY", "reply_brief"), prompt_rollout.RolloutReplyStrategy)
    rollback_reply_strategy = _enum(values.get("PROMPT_ROLLOUT_ROLLBACK_REPLY_STRATEGY", "legacy"), prompt_rollout.RolloutReplyStrategy)
    if None in {
        mode, scope, current_renderer, control_renderer, treatment_renderer, rollback_renderer,
        current_reply_strategy, control_reply_strategy, treatment_reply_strategy, rollback_reply_strategy,
    }:
        valid = False
    stage = _bounded_int(values.get("PROMPT_ROLLOUT_STAGE", "0"), 0, 4)
    percent = _bounded_int(values.get("PROMPT_ROLLOUT_PERCENT", "0"), 0, 100)
    generation = _bounded_int(values.get("PROMPT_ROLLOUT_GENERATION", "1"), 1, 1_000_000_000)
    control_generation = _bounded_int(values.get("PROMPT_ROLLOUT_CONTROL_GENERATION", "1"), 1, 1_000_000_000)
    rollback_generation = _bounded_int(values.get("PROMPT_ROLLOUT_ROLLBACK_GENERATION", "1"), 1, 1_000_000_000)
    if None in {stage, percent, generation, control_generation, rollback_generation}:
        valid = False
    groups = _parse_groups(values.get("PROMPT_ROLLOUT_GROUPS", ""))
    stages = _parse_stage_map(values.get("PROMPT_ROLLOUT_STAGE_BY_GROUP", ""))
    if groups is None or stages is None:
        valid = False
    if groups is not None and stages is not None and not set(stages).issubset(groups):
        valid = False
    if allowed_group_ids is not None:
        if type(allowed_group_ids) not in {set, frozenset} or any(type(value) is not int for value in allowed_group_ids):
            valid = False
        elif groups is not None and not groups.issubset(allowed_group_ids):
            valid = False
    secret_text = values.get("PROMPT_ROLLOUT_HMAC_SECRET", "")
    secret = secret_text.encode("utf-8") if 16 <= len(secret_text.encode("utf-8")) <= 256 else b""
    policy = prompt_rollout.RolloutConfig(
        enabled=enabled if enabled_valid else False,
        mode=mode or prompt_rollout.RolloutMode.STABLE,
        stage=prompt_rollout.FeatureStage(stage or 0),
        percent=percent or 0,
        assignment_scope=scope or prompt_rollout.AssignmentScope.GROUP,
        secret_configured=bool(secret),
        current_renderer=current_renderer or prompt_rollout.RolloutRenderer.SOCIAL_V2,
        control_renderer=control_renderer or prompt_rollout.RolloutRenderer.LEGACY,
        treatment_renderer=treatment_renderer or prompt_rollout.RolloutRenderer.SOCIAL_V2,
        rollback_renderer=rollback_renderer or prompt_rollout.RolloutRenderer.LEGACY,
        current_reply_strategy=current_reply_strategy or prompt_rollout.RolloutReplyStrategy.REPLY_BRIEF,
        control_reply_strategy=control_reply_strategy or prompt_rollout.RolloutReplyStrategy.LEGACY,
        treatment_reply_strategy=treatment_reply_strategy or prompt_rollout.RolloutReplyStrategy.REPLY_BRIEF,
        rollback_reply_strategy=rollback_reply_strategy or prompt_rollout.RolloutReplyStrategy.LEGACY,
        config_generation=generation or 1,
        control_generation=control_generation or 1,
        rollback_generation=rollback_generation or 1,
        valid=valid,
    )
    control_configured = all(
        type(values.get(key)) is str and bool(values[key].strip())
        for key in (
            "PROMPT_ROLLOUT_CONTROL_RENDERER",
            "PROMPT_ROLLOUT_CONTROL_REPLY_STRATEGY",
            "PROMPT_ROLLOUT_CONTROL_GENERATION",
        )
    )
    rollback_configured = all(
        type(values.get(key)) is str and bool(values[key].strip())
        for key in (
            "PROMPT_ROLLOUT_ROLLBACK_RENDERER",
            "PROMPT_ROLLOUT_ROLLBACK_REPLY_STRATEGY",
            "PROMPT_ROLLOUT_ROLLBACK_GENERATION",
        )
    )
    return RuntimeRolloutSettings(
        policy,
        frozenset(groups or ()),
        tuple(sorted((stages or {}).items())),
        secret,
        control_configured,
        rollback_configured,
    )


def prompt_size_bucket(value: object) -> PromptSizeBucket:
    count = value if type(value) is int and value >= 0 else 0
    return PromptSizeBucket.EMPTY if count == 0 else PromptSizeBucket.SMALL if count <= 1000 else PromptSizeBucket.MEDIUM if count <= 3000 else PromptSizeBucket.LARGE if count <= 7000 else PromptSizeBucket.OVERSIZE


def prompt_delta_bucket(live: object, candidate: object) -> PromptDeltaBucket:
    if type(live) is not int or type(candidate) is not int or live <= 0 or candidate < 0:
        return PromptDeltaBucket.SIMILAR
    ratio = candidate / live
    return PromptDeltaBucket.MUCH_SMALLER if ratio <= .6 else PromptDeltaBucket.SMALLER if ratio <= .85 else PromptDeltaBucket.SIMILAR if ratio <= 1.15 else PromptDeltaBucket.LARGER if ratio <= 1.5 else PromptDeltaBucket.MUCH_LARGER


def latency_bucket(milliseconds: object) -> str:
    if type(milliseconds) not in {int, float} or not math.isfinite(float(milliseconds)) or float(milliseconds) < 0:
        return "unknown"
    value = float(milliseconds)
    return "lt_250" if value < 250 else "250_500" if value < 500 else "500_1000" if value < 1000 else "1000_2000" if value < 2000 else "ge_2000"


def _parse_bool(value: str) -> tuple[bool, bool]:
    clean = value.strip().lower()
    if clean in {"1", "true", "yes"}:
        return True, True
    if clean in {"0", "false", "no", ""}:
        return False, True
    return False, False


def _enum(value: str, kind):
    try:
        return kind(value.strip().lower())
    except (TypeError, ValueError):
        return None


def _bounded_int(value: str, minimum: int, maximum: int) -> int | None:
    if not re.fullmatch(r"[0-9]{1,10}", value.strip()):
        return None
    number = int(value)
    return number if minimum <= number <= maximum else None


def _parse_groups(value: str) -> set[int] | None:
    if not value.strip():
        return set()
    parts = [part.strip() for part in re.split(r"[,，]", value)]
    if len(parts) > 128 or any(not re.fullmatch(r"[1-9][0-9]{0,31}", part) for part in parts):
        return None
    groups = {int(part) for part in parts}
    return groups if len(groups) == len(parts) else None


def _parse_stage_map(value: str) -> dict[int, prompt_rollout.FeatureStage] | None:
    if not value.strip():
        return {}
    result: dict[int, prompt_rollout.FeatureStage] = {}
    parts = [part.strip() for part in re.split(r"[,，]", value)]
    if len(parts) > 128:
        return None
    for part in parts:
        match = re.fullmatch(r"([1-9][0-9]{0,31})[:=]([0-4])", part)
        if not match:
            return None
        group_id = int(match.group(1))
        if group_id in result:
            return None
        result[group_id] = prompt_rollout.FeatureStage(int(match.group(2)))
    return result

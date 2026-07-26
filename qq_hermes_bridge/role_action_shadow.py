"""Aggregate-only Shadow for fixed immediate-role action reconciliation.

The observer consumes the exact transient objects produced by the participation
and social-action Shadows.  It never rebuilds their state and never returns a
treatment brief to runtime.  Only fixed enums, booleans, counts, and bounded
latency are retained.
"""
from __future__ import annotations

import math
import threading
import time
from collections import Counter
from dataclasses import dataclass, field
from typing import Callable

from . import conversation_state, participation, participation_shadow, social_action_shadow


MAX_LATENCY_MS = 60_000.0
LATENCY_BUCKETS_MS = (
    1.0, 2.0, 5.0, 10.0, 25.0, 50.0, 100.0, 250.0, 1000.0, MAX_LATENCY_MS,
)
OUTCOMES = ("unchanged", "remapped", "no_eligible_action")
PRODUCTION_STRATA = ("production_speak", "production_silence")
CHANGEABLE_FIELDS = frozenset({"mode", "stance", "detail"})
PROTECTED_FIELDS = frozenset({"addressee"}) | social_action_shadow.PRESERVED_FIELDS
_MAX_COUNTER = 2**63 - 1

_ACTION_BY_ROLE = {
    participation.SocialRole.HELPER: conversation_state.ReplyMode.ANSWER,
    participation.SocialRole.BANTER_PEER: conversation_state.ReplyMode.BANTER,
    participation.SocialRole.COMPANION: conversation_state.ReplyMode.COMFORT,
}


@dataclass(frozen=True, slots=True)
class RoleActionShadowConfig:
    enabled: bool = False
    upstream_active: bool = False

    def __post_init__(self) -> None:
        if type(self.enabled) is not bool or type(self.upstream_active) is not bool:
            raise TypeError("shadow gates must be boolean")

    @property
    def active(self) -> bool:
        return self.enabled and self.upstream_active


@dataclass(frozen=True, slots=True)
class ReconciliationResult:
    outcome: str
    treatment: conversation_state.ReplyBrief | None = field(default=None, repr=False)
    before_consistent: bool = False
    after_consistent: bool = False
    changed_fields: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if type(self.outcome) is not str or self.outcome not in OUTCOMES:
            raise ValueError("invalid reconciliation outcome")
        if self.treatment is not None and type(self.treatment) is not conversation_state.ReplyBrief:
            raise TypeError("treatment brief must be typed")
        if type(self.before_consistent) is not bool or type(self.after_consistent) is not bool:
            raise TypeError("consistency fields must be boolean")
        if type(self.changed_fields) is not tuple or any(
            type(name) is not str or name not in social_action_shadow.BRIEF_FIELD_NAMES
            for name in self.changed_fields
        ):
            raise ValueError("invalid changed fields")
        if len(set(self.changed_fields)) != len(self.changed_fields):
            raise ValueError("duplicate changed fields")
        if any(name not in CHANGEABLE_FIELDS for name in self.changed_fields):
            raise ValueError("protected field changed")
        if self.outcome == "no_eligible_action":
            if self.treatment is not None or self.changed_fields:
                raise ValueError("observer outcome cannot contain treatment")
        elif self.treatment is None:
            raise ValueError("eligible outcome requires treatment")
        elif self.outcome == "unchanged" and self.changed_fields:
            raise ValueError("unchanged outcome cannot change fields")
        elif self.outcome == "remapped" and not self.changed_fields:
            raise ValueError("remapped outcome must change fields")


@dataclass(frozen=True, slots=True)
class RoleActionShadowObservation:
    production_speak: bool
    social_role: participation.SocialRole
    control_mode: conversation_state.ReplyMode
    treatment_mode: conversation_state.ReplyMode | None
    outcome: str
    changed_fields: tuple[str, ...]
    before_consistent: bool
    after_consistent: bool
    latency_ms: float

    def __post_init__(self) -> None:
        if type(self.production_speak) is not bool:
            raise TypeError("production stratum must be boolean")
        if type(self.social_role) is not participation.SocialRole:
            raise TypeError("social role must be typed")
        if type(self.control_mode) is not conversation_state.ReplyMode:
            raise TypeError("control mode must be typed")
        if self.treatment_mode is not None and type(self.treatment_mode) is not conversation_state.ReplyMode:
            raise TypeError("treatment mode must be typed")
        if type(self.outcome) is not str or self.outcome not in OUTCOMES:
            raise ValueError("invalid reconciliation outcome")
        if type(self.changed_fields) is not tuple or any(
            type(name) is not str or name not in CHANGEABLE_FIELDS
            for name in self.changed_fields
        ):
            raise ValueError("invalid changed fields")
        if len(set(self.changed_fields)) != len(self.changed_fields):
            raise ValueError("duplicate changed fields")
        if type(self.before_consistent) is not bool or type(self.after_consistent) is not bool:
            raise TypeError("consistency fields must be boolean")
        if self.outcome == "no_eligible_action":
            if self.treatment_mode is not None or self.changed_fields:
                raise ValueError("observer outcome cannot contain treatment")
        elif self.treatment_mode is None:
            raise ValueError("eligible outcome requires treatment")
        elif self.outcome == "unchanged" and self.changed_fields:
            raise ValueError("unchanged outcome cannot change fields")
        elif self.outcome == "remapped" and not self.changed_fields:
            raise ValueError("remapped outcome must change fields")
        if type(self.latency_ms) not in {int, float} or not math.isfinite(float(self.latency_ms)):
            raise ValueError("invalid latency")
        object.__setattr__(
            self,
            "latency_ms",
            round(max(0.0, min(MAX_LATENCY_MS, float(self.latency_ms))), 3),
        )

    @property
    def production_stratum(self) -> str:
        return "production_speak" if self.production_speak else "production_silence"


def _changed_fields(
    control: conversation_state.ReplyBrief,
    treatment: conversation_state.ReplyBrief,
) -> tuple[str, ...]:
    return tuple(
        name for name in social_action_shadow.BRIEF_FIELD_NAMES
        if getattr(control, name) != getattr(treatment, name)
    )


def reconcile_role_action(
    role: participation.SocialRole,
    control: conversation_state.ReplyBrief,
    *,
    technical_question: bool,
) -> ReconciliationResult:
    """Apply the frozen role constraint to one exact Phase-02 treatment brief."""
    if type(role) is not participation.SocialRole:
        raise TypeError("social role must be typed")
    if type(control) is not conversation_state.ReplyBrief:
        raise TypeError("control brief must be typed")
    if type(technical_question) is not bool:
        raise TypeError("technical question flag must be boolean")
    if role is participation.SocialRole.OBSERVER:
        return ReconciliationResult(
            outcome="no_eligible_action",
            treatment=None,
            before_consistent=False,
            after_consistent=True,
        )
    if role is participation.SocialRole.UNCLEAR:
        consistent = social_action_shadow.role_action_consistent(role, control.mode)
        return ReconciliationResult(
            outcome="unchanged",
            treatment=control,
            before_consistent=consistent,
            after_consistent=consistent,
        )
    action = _ACTION_BY_ROLE[role]
    if control.mode is action:
        consistent = social_action_shadow.role_action_consistent(role, control.mode)
        return ReconciliationResult(
            outcome="unchanged",
            treatment=control,
            before_consistent=consistent,
            after_consistent=consistent,
        )
    treatment = social_action_shadow.realize_action_brief(
        control,
        action,
        addressee=control.addressee,
        technical_question=technical_question,
    )
    changed = _changed_fields(control, treatment)
    if any(getattr(control, name) != getattr(treatment, name) for name in PROTECTED_FIELDS):
        raise RuntimeError("role_action_shadow:preservation")
    if any(name not in CHANGEABLE_FIELDS for name in changed):
        raise RuntimeError("role_action_shadow:changed_fields")
    return ReconciliationResult(
        outcome="remapped",
        treatment=treatment,
        before_consistent=social_action_shadow.role_action_consistent(role, control.mode),
        after_consistent=social_action_shadow.role_action_consistent(role, treatment.mode),
        changed_fields=changed,
    )


class RoleActionShadowAggregate:
    """Fixed-size process-local aggregate without brief or content storage."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.reset()

    @staticmethod
    def _bounded_increment(value: int, amount: int = 1) -> int:
        return min(_MAX_COUNTER, max(0, value) + max(0, amount))

    def reset(self) -> None:
        with getattr(self, "_lock", threading.RLock()):
            self._observations = 0
            self._errors = 0
            self._production_strata = Counter({key: 0 for key in PRODUCTION_STRATA})
            self._roles = Counter({role.value: 0 for role in participation.SocialRole})
            self._control_modes = Counter({mode.value: 0 for mode in conversation_state.ReplyMode})
            self._treatment_modes = Counter({mode.value: 0 for mode in conversation_state.ReplyMode})
            self._outcomes = Counter({outcome: 0 for outcome in OUTCOMES})
            self._changed_fields = Counter({name: 0 for name in social_action_shadow.BRIEF_FIELD_NAMES})
            self._consistency = Counter({
                "before_consistent": 0,
                "before_inconsistent": 0,
                "after_consistent": 0,
                "after_inconsistent": 0,
            })
            self._latency_count = 0
            self._latency_total_ms = 0.0
            self._latency_max_ms = 0.0
            self._latency_buckets = Counter({str(int(bound)): 0 for bound in LATENCY_BUCKETS_MS})

    def record_error(self) -> None:
        with self._lock:
            self._errors = self._bounded_increment(self._errors)

    def record(self, value: RoleActionShadowObservation) -> None:
        if type(value) is not RoleActionShadowObservation:
            raise TypeError("observation must be typed")
        with self._lock:
            self._observations = self._bounded_increment(self._observations)
            self._production_strata[value.production_stratum] = self._bounded_increment(
                self._production_strata[value.production_stratum]
            )
            self._roles[value.social_role.value] = self._bounded_increment(
                self._roles[value.social_role.value]
            )
            self._control_modes[value.control_mode.value] = self._bounded_increment(
                self._control_modes[value.control_mode.value]
            )
            if value.treatment_mode is not None:
                self._treatment_modes[value.treatment_mode.value] = self._bounded_increment(
                    self._treatment_modes[value.treatment_mode.value]
                )
            self._outcomes[value.outcome] = self._bounded_increment(self._outcomes[value.outcome])
            for name in value.changed_fields:
                self._changed_fields[name] = self._bounded_increment(self._changed_fields[name])
            for stage, consistent in (
                ("before", value.before_consistent),
                ("after", value.after_consistent),
            ):
                key = f"{stage}_{'consistent' if consistent else 'inconsistent'}"
                self._consistency[key] = self._bounded_increment(self._consistency[key])
            self._record_latency(value.latency_ms)

    def _record_latency(self, latency_ms: float) -> None:
        self._latency_count = self._bounded_increment(self._latency_count)
        self._latency_total_ms = min(float(_MAX_COUNTER), self._latency_total_ms + latency_ms)
        self._latency_max_ms = max(self._latency_max_ms, latency_ms)
        for bound in LATENCY_BUCKETS_MS:
            if latency_ms <= bound:
                key = str(int(bound))
                self._latency_buckets[key] = self._bounded_increment(self._latency_buckets[key])

    @staticmethod
    def empty_snapshot(
        config: RoleActionShadowConfig,
        *,
        error_count: int = 0,
    ) -> dict[str, object]:
        """Return the fixed aggregate schema without relying on mutable state."""
        if type(config) is not RoleActionShadowConfig:
            raise TypeError("config must be typed")
        return {
            "enabled": config.enabled,
            "active": config.active,
            "upstream_social_action_required": True,
            "uses_participation_allowlist": True,
            "content_hidden": True,
            "identifiers_hidden": True,
            "persistent": False,
            "production_routing_unchanged": True,
            "prompt_generation_unchanged": True,
            "observations": 0,
            "errors": min(_MAX_COUNTER, max(0, int(error_count))),
            "production_strata": {key: 0 for key in PRODUCTION_STRATA},
            "roles": {role.value: 0 for role in participation.SocialRole},
            "control_modes": {mode.value: 0 for mode in conversation_state.ReplyMode},
            "treatment_modes": {mode.value: 0 for mode in conversation_state.ReplyMode},
            "outcomes": {outcome: 0 for outcome in OUTCOMES},
            "changed_fields": {
                name: 0 for name in social_action_shadow.BRIEF_FIELD_NAMES
            },
            "consistency": {
                key: 0
                for key in (
                    "before_consistent",
                    "before_inconsistent",
                    "after_consistent",
                    "after_inconsistent",
                )
            },
            "latency_ms": {
                "count": 0,
                "mean": 0.0,
                "max": 0.0,
                "cumulative_buckets": {
                    str(int(bound)): 0 for bound in LATENCY_BUCKETS_MS
                },
            },
        }

    def snapshot(self, config: RoleActionShadowConfig) -> dict[str, object]:
        if type(config) is not RoleActionShadowConfig:
            raise TypeError("config must be typed")
        with self._lock:
            mean_ms = self._latency_total_ms / self._latency_count if self._latency_count else 0.0
            result = self.empty_snapshot(config)
            result.update({
                "observations": self._observations,
                "errors": self._errors,
                "production_strata": {
                    key: self._production_strata[key] for key in PRODUCTION_STRATA
                },
                "roles": {role.value: self._roles[role.value] for role in participation.SocialRole},
                "control_modes": {
                    mode.value: self._control_modes[mode.value] for mode in conversation_state.ReplyMode
                },
                "treatment_modes": {
                    mode.value: self._treatment_modes[mode.value] for mode in conversation_state.ReplyMode
                },
                "outcomes": {outcome: self._outcomes[outcome] for outcome in OUTCOMES},
                "changed_fields": {
                    name: self._changed_fields[name]
                    for name in social_action_shadow.BRIEF_FIELD_NAMES
                },
                "consistency": {
                    key: self._consistency[key]
                    for key in (
                        "before_consistent",
                        "before_inconsistent",
                        "after_consistent",
                        "after_inconsistent",
                    )
                },
                "latency_ms": {
                    "count": self._latency_count,
                    "mean": round(mean_ms, 3),
                    "max": round(self._latency_max_ms, 3),
                    "cumulative_buckets": {
                        key: self._latency_buckets[key]
                        for key in (str(int(bound)) for bound in LATENCY_BUCKETS_MS)
                    },
                },
            })
            return result


StructuredObservationCallback = Callable[
    [
        participation.CandidateInput,
        participation.ParticipationSnapshot,
        participation_shadow.ParticipationShadowObservation,
        conversation_state.ReplyBrief,
        conversation_state.ReplyBrief,
        bool,
        ReconciliationResult,
    ],
    None,
]


class RoleActionShadowObserver:
    """Observe exact Phase-02 treatments without altering any upstream path."""

    def __init__(
        self,
        config: RoleActionShadowConfig = RoleActionShadowConfig(),
        *,
        on_observation: Callable[[RoleActionShadowObservation], None] | None = None,
        on_structured_observation: StructuredObservationCallback | None = None,
        on_error: Callable[[], None] | None = None,
        monotonic: Callable[[], float] = time.perf_counter,
    ) -> None:
        if type(config) is not RoleActionShadowConfig:
            raise TypeError("config must be typed")
        self.config = config
        self.aggregate = RoleActionShadowAggregate()
        self._on_observation = on_observation
        self._on_structured_observation = on_structured_observation
        self._on_error = on_error
        self._monotonic = monotonic

    def reset(self) -> None:
        self.aggregate.reset()

    def summary(self) -> dict[str, object]:
        try:
            return self.aggregate.snapshot(self.config)
        except Exception:
            self.record_error()
            return RoleActionShadowAggregate.empty_snapshot(
                self.config,
                error_count=1,
            )

    def record_error(self) -> None:
        try:
            self.aggregate.record_error()
        except Exception:
            pass
        try:
            if self._on_error is not None:
                self._on_error()
        except Exception:
            pass

    def _elapsed(self, started: float | None) -> float:
        if started is None:
            return 0.0
        try:
            return (self._monotonic() - started) * 1000.0
        except Exception:
            self.record_error()
            return 0.0

    def observe(
        self,
        candidate: participation.CandidateInput,
        snapshot: participation.ParticipationSnapshot,
        upstream: participation_shadow.ParticipationShadowObservation,
        phase2_control: conversation_state.ReplyBrief,
        phase2_treatment: conversation_state.ReplyBrief,
        technical_question: bool,
    ) -> None:
        """Consume transient exact objects and retain only aggregate comparison."""
        if not self.config.active:
            return
        try:
            try:
                started: float | None = self._monotonic()
            except Exception:
                self.record_error()
                started = None
            if type(candidate) is not participation.CandidateInput:
                raise TypeError("candidate must be typed")
            if type(snapshot) is not participation.ParticipationSnapshot:
                raise TypeError("snapshot must be typed")
            if type(upstream) is not participation_shadow.ParticipationShadowObservation:
                raise TypeError("upstream observation must be typed")
            if type(phase2_control) is not conversation_state.ReplyBrief:
                raise TypeError("phase-02 control must be typed")
            if type(phase2_treatment) is not conversation_state.ReplyBrief:
                raise TypeError("phase-02 treatment must be typed")
            if type(technical_question) is not bool:
                raise TypeError("technical question flag must be boolean")
            if upstream.a5.arm is not participation.AblationArm.A5_SOCIAL_ROLE:
                raise ValueError("unexpected A5 arm")
            if not upstream.a5.speak:
                raise ValueError("A5 silence is not eligible")
            result = reconcile_role_action(
                upstream.social_role,
                phase2_treatment,
                technical_question=technical_question,
            )
            observation = RoleActionShadowObservation(
                production_speak=upstream.production_speak,
                social_role=upstream.social_role,
                control_mode=phase2_treatment.mode,
                treatment_mode=(result.treatment.mode if result.treatment is not None else None),
                outcome=result.outcome,
                changed_fields=result.changed_fields,
                before_consistent=result.before_consistent,
                after_consistent=result.after_consistent,
                latency_ms=self._elapsed(started),
            )
            self.aggregate.record(observation)
            try:
                if self._on_observation is not None:
                    self._on_observation(observation)
            except Exception:
                self.record_error()
            try:
                if self._on_structured_observation is not None:
                    self._on_structured_observation(
                        candidate,
                        snapshot,
                        upstream,
                        phase2_control,
                        phase2_treatment,
                        technical_question,
                        result,
                    )
            except Exception:
                self.record_error()
        except Exception:
            self.record_error()

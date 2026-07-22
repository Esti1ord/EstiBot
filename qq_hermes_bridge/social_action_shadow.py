"""Fixed-speak aggregate-only Shadow for participation-derived social action.

This observer runs only behind the upstream participation Shadow.  It receives
the exact transient candidate, snapshot, and A5 observation already produced by
that owner, derives one generic proactive control brief, and projects a
structured treatment brief without rendering a prompt or generating language.
Only fixed enums, booleans, counters, and bounded latency leave this module.
"""
from __future__ import annotations

import math
import threading
import time
from collections import Counter
from dataclasses import dataclass, field, fields, replace
from typing import Callable

from . import conversation_state, participation, participation_shadow


MAX_LATENCY_MS = 60_000.0
LATENCY_BUCKETS_MS = (
    1.0, 2.0, 5.0, 10.0, 25.0, 50.0, 100.0, 250.0, 1000.0, MAX_LATENCY_MS,
)
ELIGIBILITY_REASONS = ("a5_speak", "a5_silence")
PRODUCTION_STRATA = ("production_speak", "production_silence")
BRIEF_FIELD_NAMES = tuple(item.name for item in fields(conversation_state.ReplyBrief))
SOCIAL_ACTION_FIELDS = frozenset({"mode", "addressee", "stance", "detail"})
PRESERVED_FIELDS = frozenset(BRIEF_FIELD_NAMES) - SOCIAL_ACTION_FIELDS
_MAX_COUNTER = 2**63 - 1

_STANCE_DETAIL_BY_MODE = {
    conversation_state.ReplyMode.ANSWER: (
        conversation_state.Stance.DIRECT,
        conversation_state.DetailLevel.ONE_SENTENCE,
    ),
    conversation_state.ReplyMode.ACKNOWLEDGE: (
        conversation_state.Stance.NEUTRAL,
        conversation_state.DetailLevel.FRAGMENT,
    ),
    conversation_state.ReplyMode.BANTER: (
        conversation_state.Stance.PLAYFUL,
        conversation_state.DetailLevel.FRAGMENT,
    ),
    conversation_state.ReplyMode.COMFORT: (
        conversation_state.Stance.EMPATHETIC,
        conversation_state.DetailLevel.ONE_SENTENCE,
    ),
    conversation_state.ReplyMode.CLARIFY: (
        conversation_state.Stance.TENTATIVE,
        conversation_state.DetailLevel.ONE_SENTENCE,
    ),
    conversation_state.ReplyMode.DISAGREE: (
        conversation_state.Stance.DIRECT,
        conversation_state.DetailLevel.ONE_SENTENCE,
    ),
    conversation_state.ReplyMode.PROACTIVE: (
        conversation_state.Stance.NEUTRAL,
        conversation_state.DetailLevel.ONE_SENTENCE,
    ),
}

_ROLE_ACTIONS = {
    participation.SocialRole.HELPER: frozenset({conversation_state.ReplyMode.ANSWER}),
    participation.SocialRole.BANTER_PEER: frozenset({conversation_state.ReplyMode.BANTER}),
    participation.SocialRole.COMPANION: frozenset({conversation_state.ReplyMode.COMFORT}),
    participation.SocialRole.OBSERVER: frozenset(),
    participation.SocialRole.UNCLEAR: frozenset({
        conversation_state.ReplyMode.ACKNOWLEDGE,
        conversation_state.ReplyMode.PROACTIVE,
    }),
}


@dataclass(frozen=True, slots=True)
class SocialActionShadowConfig:
    enabled: bool = False
    upstream_active: bool = False

    def __post_init__(self) -> None:
        if type(self.enabled) is not bool or type(self.upstream_active) is not bool:
            raise TypeError("shadow gates must be boolean")

    @property
    def active(self) -> bool:
        return self.enabled and self.upstream_active


@dataclass(frozen=True, slots=True)
class SocialActionShadowObservation:
    eligible: bool
    production_speak: bool
    social_role: participation.SocialRole
    control_mode: conversation_state.ReplyMode | None
    treatment_mode: conversation_state.ReplyMode | None
    changed_fields: tuple[str, ...] = field(default=())
    brief_exact_match: bool | None = None
    social_action_exact_match: bool | None = None
    role_action_consistent: bool | None = None
    latency_ms: float = 0.0

    def __post_init__(self) -> None:
        if type(self.eligible) is not bool or type(self.production_speak) is not bool:
            raise TypeError("observation gates must be boolean")
        if type(self.social_role) is not participation.SocialRole:
            raise TypeError("social role must be typed")
        if type(self.changed_fields) is not tuple or any(
            type(name) is not str or name not in BRIEF_FIELD_NAMES
            for name in self.changed_fields
        ):
            raise ValueError("invalid changed fields")
        if len(set(self.changed_fields)) != len(self.changed_fields):
            raise ValueError("duplicate changed fields")
        if type(self.latency_ms) not in {int, float} or not math.isfinite(float(self.latency_ms)):
            raise ValueError("invalid latency")
        object.__setattr__(
            self,
            "latency_ms",
            round(max(0.0, min(MAX_LATENCY_MS, float(self.latency_ms))), 3),
        )
        if not self.eligible:
            if any(value is not None for value in (
                self.control_mode,
                self.treatment_mode,
                self.brief_exact_match,
                self.social_action_exact_match,
                self.role_action_consistent,
            )) or self.changed_fields:
                raise ValueError("ineligible observation cannot contain treatment data")
            return
        if type(self.control_mode) is not conversation_state.ReplyMode:
            raise TypeError("control mode must be typed")
        if type(self.treatment_mode) is not conversation_state.ReplyMode:
            raise TypeError("treatment mode must be typed")
        for value in (
            self.brief_exact_match,
            self.social_action_exact_match,
            self.role_action_consistent,
        ):
            if type(value) is not bool:
                raise TypeError("eligible comparison fields must be boolean")

    @property
    def eligibility_reason(self) -> str:
        return "a5_speak" if self.eligible else "a5_silence"

    @property
    def production_stratum(self) -> str:
        return "production_speak" if self.production_speak else "production_silence"


class SocialActionShadowAggregate:
    """Fixed-size process-local aggregate with no candidate or topic storage."""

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
            self._eligibility = Counter({reason: 0 for reason in ELIGIBILITY_REASONS})
            self._production_strata = Counter({item: 0 for item in PRODUCTION_STRATA})
            self._control_modes = Counter({mode.value: 0 for mode in conversation_state.ReplyMode})
            self._treatment_modes = Counter({mode.value: 0 for mode in conversation_state.ReplyMode})
            self._changed_fields = Counter({name: 0 for name in BRIEF_FIELD_NAMES})
            self._exact_matches = Counter({"brief": 0, "social_action": 0})
            self._role_action = Counter({"consistent": 0, "inconsistent": 0})
            self._latency_count = 0
            self._latency_total_ms = 0.0
            self._latency_max_ms = 0.0
            self._latency_buckets = Counter({str(int(bound)): 0 for bound in LATENCY_BUCKETS_MS})

    def record_error(self) -> None:
        with self._lock:
            self._errors = self._bounded_increment(self._errors)

    def record(self, value: SocialActionShadowObservation) -> None:
        if type(value) is not SocialActionShadowObservation:
            raise TypeError("observation must be typed")
        with self._lock:
            self._observations = self._bounded_increment(self._observations)
            self._eligibility[value.eligibility_reason] = self._bounded_increment(
                self._eligibility[value.eligibility_reason]
            )
            self._record_latency(value.latency_ms)
            if not value.eligible:
                return
            self._production_strata[value.production_stratum] = self._bounded_increment(
                self._production_strata[value.production_stratum]
            )
            self._control_modes[value.control_mode.value] = self._bounded_increment(
                self._control_modes[value.control_mode.value]
            )
            self._treatment_modes[value.treatment_mode.value] = self._bounded_increment(
                self._treatment_modes[value.treatment_mode.value]
            )
            for name in value.changed_fields:
                self._changed_fields[name] = self._bounded_increment(self._changed_fields[name])
            if value.brief_exact_match:
                self._exact_matches["brief"] = self._bounded_increment(self._exact_matches["brief"])
            if value.social_action_exact_match:
                self._exact_matches["social_action"] = self._bounded_increment(
                    self._exact_matches["social_action"]
                )
            consistency = "consistent" if value.role_action_consistent else "inconsistent"
            self._role_action[consistency] = self._bounded_increment(self._role_action[consistency])

    def _record_latency(self, latency_ms: float) -> None:
        self._latency_count = self._bounded_increment(self._latency_count)
        self._latency_total_ms = min(float(_MAX_COUNTER), self._latency_total_ms + latency_ms)
        self._latency_max_ms = max(self._latency_max_ms, latency_ms)
        for bound in LATENCY_BUCKETS_MS:
            if latency_ms <= bound:
                key = str(int(bound))
                self._latency_buckets[key] = self._bounded_increment(self._latency_buckets[key])

    def snapshot(self, config: SocialActionShadowConfig) -> dict[str, object]:
        if type(config) is not SocialActionShadowConfig:
            raise TypeError("config must be typed")
        with self._lock:
            mean_ms = self._latency_total_ms / self._latency_count if self._latency_count else 0.0
            return {
                "enabled": config.enabled,
                "active": config.active,
                "upstream_participation_required": True,
                "uses_participation_allowlist": True,
                "content_hidden": True,
                "identifiers_hidden": True,
                "persistent": False,
                "production_routing_unchanged": True,
                "prompt_generation_unchanged": True,
                "observations": self._observations,
                "errors": self._errors,
                "eligibility": {key: self._eligibility[key] for key in ELIGIBILITY_REASONS},
                "eligible_production_strata": {
                    key: self._production_strata[key] for key in PRODUCTION_STRATA
                },
                "control_modes": {
                    mode.value: self._control_modes[mode.value] for mode in conversation_state.ReplyMode
                },
                "treatment_modes": {
                    mode.value: self._treatment_modes[mode.value] for mode in conversation_state.ReplyMode
                },
                "changed_fields": {name: self._changed_fields[name] for name in BRIEF_FIELD_NAMES},
                "exact_matches": {
                    key: self._exact_matches[key] for key in ("brief", "social_action")
                },
                "role_action_consistency": {
                    key: self._role_action[key] for key in ("consistent", "inconsistent")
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
            }


def _conversation_input(
    candidate: participation.CandidateInput,
    snapshot: participation.ParticipationSnapshot,
) -> conversation_state.ConversationInput:
    if type(candidate) is not participation.CandidateInput:
        raise TypeError("candidate must be typed")
    if type(snapshot) is not participation.ParticipationSnapshot:
        raise TypeError("snapshot must be typed")
    current = conversation_state.classify_turn_signals(
        candidate.current.text,
        is_bot_turn=candidate.current.is_bot,
        is_sensitive=candidate.sensitive_context,
    )
    recent = tuple(
        conversation_state.classify_turn_signals(turn.text, is_bot_turn=turn.is_bot)
        for turn in candidate.recent
    )
    return conversation_state.ConversationInput(
        route=conversation_state.ReplyRoute.PROACTIVE,
        current=current,
        recent=recent,
        fact_mode=conversation_state.FactMode.LOCAL_CONTEXT,
        quoted_sender_present=candidate.quote_present,
        quote_is_target=(
            snapshot.addressing.addressee is conversation_state.Addressee.QUOTED_SENDER
        ),
        reply_to_bot=False,
        explicit_group_address=snapshot.addressing.explicit_group_address,
        ambiguous_intent=False,
        callback_signal=candidate.callback_signal,
        proactive_candidate=True,
        insertion_point=True,
        active_speaker_count=snapshot.turn_taking.active_speaker_count,
        recent_bot_turn_count=snapshot.agent.recent_bot_turn_count,
    )


def _control_brief(
    candidate: participation.CandidateInput,
    snapshot: participation.ParticipationSnapshot,
) -> tuple[conversation_state.ReplyBrief, bool]:
    conversation_input = _conversation_input(candidate, snapshot)
    decision = conversation_state.resolve_reply(conversation_input)
    if type(decision) is not conversation_state.ReplyDecision or not decision.should_send:
        raise RuntimeError("social_action_shadow:control_silence")
    if type(decision.brief) is not conversation_state.ReplyBrief:
        raise RuntimeError("social_action_shadow:control_type")
    return decision.brief, bool(
        conversation_input.current.is_question
        and conversation_input.current.is_technical
    )


def project_treatment_brief(
    control: conversation_state.ReplyBrief,
    a5: participation.ParticipationDecision,
    *,
    technical_question: bool,
) -> conversation_state.ReplyBrief:
    """Apply only the frozen social-action projection to one control brief."""
    if type(a5) is not participation.ParticipationDecision:
        raise TypeError("A5 decision must be typed")
    return realize_action_brief(
        control,
        a5.reply_act,
        addressee=a5.addressee,
        technical_question=technical_question,
    )


def realize_action_brief(
    control: conversation_state.ReplyBrief,
    action: conversation_state.ReplyMode,
    *,
    addressee: conversation_state.Addressee,
    technical_question: bool,
) -> conversation_state.ReplyBrief:
    """Realize one frozen action while preserving all non-social-action fields."""
    if type(control) is not conversation_state.ReplyBrief:
        raise TypeError("control brief must be typed")
    if type(action) is not conversation_state.ReplyMode:
        raise TypeError("action must be typed")
    if type(addressee) is not conversation_state.Addressee:
        raise TypeError("addressee must be typed")
    if type(technical_question) is not bool:
        raise TypeError("technical question flag must be boolean")
    stance, detail = _STANCE_DETAIL_BY_MODE[action]
    if action is conversation_state.ReplyMode.ANSWER and technical_question:
        detail = conversation_state.DetailLevel.SHORT_EXPLANATION
    treatment = replace(
        control,
        mode=action,
        addressee=addressee,
        stance=stance,
        detail=detail,
    )
    if any(getattr(control, name) != getattr(treatment, name) for name in PRESERVED_FIELDS):
        raise RuntimeError("social_action_shadow:preservation")
    return treatment


def _changed_fields(
    control: conversation_state.ReplyBrief,
    treatment: conversation_state.ReplyBrief,
) -> tuple[str, ...]:
    return tuple(
        name for name in BRIEF_FIELD_NAMES
        if getattr(control, name) != getattr(treatment, name)
    )


def role_action_consistent(
    role: participation.SocialRole,
    action: conversation_state.ReplyMode,
) -> bool:
    """Return the frozen Phase-02 diagnostic without applying policy."""
    if type(role) is not participation.SocialRole:
        raise TypeError("social role must be typed")
    if type(action) is not conversation_state.ReplyMode:
        raise TypeError("action must be typed")
    return action in _ROLE_ACTIONS[role]


class SocialActionShadowObserver:
    """Compare generic and participation-derived briefs without side effects."""

    def __init__(
        self,
        config: SocialActionShadowConfig = SocialActionShadowConfig(),
        *,
        on_observation: Callable[[SocialActionShadowObservation], None] | None = None,
        on_structured_observation: Callable[
            [
                participation.CandidateInput,
                participation.ParticipationSnapshot,
                participation_shadow.ParticipationShadowObservation,
                conversation_state.ReplyBrief,
                conversation_state.ReplyBrief,
                bool,
            ],
            None,
        ] | None = None,
        on_error: Callable[[], None] | None = None,
        monotonic: Callable[[], float] = time.perf_counter,
    ) -> None:
        if type(config) is not SocialActionShadowConfig:
            raise TypeError("config must be typed")
        self.config = config
        self.aggregate = SocialActionShadowAggregate()
        self._on_observation = on_observation
        self._on_structured_observation = on_structured_observation
        self._on_error = on_error
        self._monotonic = monotonic

    def reset(self) -> None:
        self.aggregate.reset()

    def summary(self) -> dict[str, object]:
        return self.aggregate.snapshot(self.config)

    def record_error(self) -> None:
        self.aggregate.record_error()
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
    ) -> None:
        """Consume one transient upstream observation and never return treatment state."""
        if not self.config.active:
            return
        try:
            started: float | None
            try:
                started = self._monotonic()
            except Exception:
                self.record_error()
                started = None
            if type(candidate) is not participation.CandidateInput:
                raise TypeError("candidate must be typed")
            if type(snapshot) is not participation.ParticipationSnapshot:
                raise TypeError("snapshot must be typed")
            if type(upstream) is not participation_shadow.ParticipationShadowObservation:
                raise TypeError("upstream observation must be typed")
            a5 = upstream.a5
            if a5.arm is not participation.AblationArm.A5_SOCIAL_ROLE:
                raise ValueError("unexpected A5 arm")
            if not a5.speak:
                observation = SocialActionShadowObservation(
                    eligible=False,
                    production_speak=upstream.production_speak,
                    social_role=upstream.social_role,
                    control_mode=None,
                    treatment_mode=None,
                    latency_ms=self._elapsed(started),
                )
            else:
                control, technical_question = _control_brief(candidate, snapshot)
                treatment = project_treatment_brief(
                    control,
                    a5,
                    technical_question=technical_question,
                )
                changed = _changed_fields(control, treatment)
                observation = SocialActionShadowObservation(
                    eligible=True,
                    production_speak=upstream.production_speak,
                    social_role=upstream.social_role,
                    control_mode=control.mode,
                    treatment_mode=treatment.mode,
                    changed_fields=changed,
                    brief_exact_match=control == treatment,
                    social_action_exact_match=not bool(SOCIAL_ACTION_FIELDS.intersection(changed)),
                    role_action_consistent=role_action_consistent(
                        upstream.social_role,
                        treatment.mode,
                    ),
                    latency_ms=self._elapsed(started),
                )
            self.aggregate.record(observation)
            try:
                if self._on_observation is not None:
                    self._on_observation(observation)
            except Exception:
                self.record_error()
            if a5.speak:
                try:
                    if self._on_structured_observation is not None:
                        self._on_structured_observation(
                            candidate,
                            snapshot,
                            upstream,
                            control,
                            treatment,
                            technical_question,
                        )
                except Exception:
                    self.record_error()
        except Exception:
            self.record_error()

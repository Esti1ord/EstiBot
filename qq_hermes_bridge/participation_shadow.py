"""Bounded aggregate-only runtime Shadow adapter for participation research.

The adapter may inspect one opt-in in-memory window transiently, but it never
returns or stores chat content or identifiers.  A4 and the revised-role-only A5
arm share one snapshot, and no Shadow outcome can own the production send path.
"""
from __future__ import annotations

import math
import threading
import time
from collections import Counter, deque
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Mapping

from . import participation


RISK_THRESHOLD = 16.0
MAX_LATENCY_MS = 60_000.0
LATENCY_BUCKETS_MS = (1.0, 2.0, 5.0, 10.0, 25.0, 50.0, 100.0, 250.0, 1000.0, MAX_LATENCY_MS)
AGREEMENT_CELLS = (
    "a4_silence_a5_silence",
    "a4_silence_a5_speak",
    "a4_speak_a5_silence",
    "a4_speak_a5_speak",
)
OPERATIONAL_COOLDOWN_BLOCKS = frozenset(
    {"group_cooldown", "rate_limit", "daily_limit", "sensitive_cooldown"}
)
_MAX_COUNTER = 2**63 - 1


@dataclass(frozen=True, slots=True)
class ParticipationShadowConfig:
    enabled: bool = False
    allowed_group_ids: frozenset[int] = field(default_factory=frozenset, repr=False)

    def __post_init__(self) -> None:
        if type(self.enabled) is not bool:
            raise TypeError("enabled must be boolean")
        if type(self.allowed_group_ids) is not frozenset:
            raise TypeError("allowed_group_ids must be a frozenset")
        if any(type(value) is not int or value <= 0 for value in self.allowed_group_ids):
            raise ValueError("invalid allowed group")

    @property
    def active(self) -> bool:
        return self.enabled and bool(self.allowed_group_ids)

    def allows(self, group_id: object) -> bool:
        return self.active and type(group_id) is int and group_id in self.allowed_group_ids


@dataclass(frozen=True, slots=True)
class ParticipationShadowObservation:
    production_speak: bool
    a4: participation.ParticipationDecision
    a5: participation.ParticipationDecision
    social_role: participation.SocialRole
    latency_ms: float

    def __post_init__(self) -> None:
        if type(self.production_speak) is not bool:
            raise TypeError("production_speak must be boolean")
        if type(self.a4) is not participation.ParticipationDecision:
            raise TypeError("a4 decision must be typed")
        if type(self.a5) is not participation.ParticipationDecision:
            raise TypeError("a5 decision must be typed")
        if type(self.social_role) is not participation.SocialRole:
            raise TypeError("social_role must be typed")
        if type(self.latency_ms) not in {int, float} or not math.isfinite(float(self.latency_ms)):
            raise ValueError("invalid latency")
        object.__setattr__(self, "latency_ms", round(max(0.0, min(MAX_LATENCY_MS, float(self.latency_ms))), 3))

    @property
    def agreement_cell(self) -> str:
        return f"a4_{'speak' if self.a4.speak else 'silence'}_a5_{'speak' if self.a5.speak else 'silence'}"


class ParticipationShadowAggregate:
    """Fixed-size, content-free, process-local aggregate state."""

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
            self._a4_speak = 0
            self._a5_speak = 0
            self._agreement = Counter({cell: 0 for cell in AGREEMENT_CELLS})
            self._production_alignment = Counter(
                {"a4_aligned": 0, "a4_misaligned": 0, "a5_aligned": 0, "a5_misaligned": 0}
            )
            self._roles = Counter({role.value: 0 for role in participation.SocialRole})
            self._a4_reasons = Counter({reason.value: 0 for reason in participation.ParticipationReason})
            self._a5_reasons = Counter({reason.value: 0 for reason in participation.ParticipationReason})
            self._a5_silence_interventions = 0
            self._a5_addition_interventions = 0
            self._reply_act_disagreements = 0
            self._addressee_disagreements = 0
            self._latency_count = 0
            self._latency_total_ms = 0.0
            self._latency_max_ms = 0.0
            self._latency_buckets = Counter({str(int(bound)): 0 for bound in LATENCY_BUCKETS_MS})

    def record_error(self) -> None:
        with self._lock:
            self._errors = self._bounded_increment(self._errors)

    def record(self, value: ParticipationShadowObservation) -> None:
        if type(value) is not ParticipationShadowObservation:
            raise TypeError("observation must be typed")
        with self._lock:
            self._observations = self._bounded_increment(self._observations)
            self._a4_speak = self._bounded_increment(self._a4_speak, int(value.a4.speak))
            self._a5_speak = self._bounded_increment(self._a5_speak, int(value.a5.speak))
            self._agreement[value.agreement_cell] = self._bounded_increment(
                self._agreement[value.agreement_cell]
            )
            for arm, decision in (("a4", value.a4), ("a5", value.a5)):
                status = "aligned" if decision.speak is value.production_speak else "misaligned"
                key = f"{arm}_{status}"
                self._production_alignment[key] = self._bounded_increment(self._production_alignment[key])
            self._roles[value.social_role.value] = self._bounded_increment(self._roles[value.social_role.value])
            self._a4_reasons[value.a4.reason.value] = self._bounded_increment(
                self._a4_reasons[value.a4.reason.value]
            )
            self._a5_reasons[value.a5.reason.value] = self._bounded_increment(
                self._a5_reasons[value.a5.reason.value]
            )
            if value.a4.speak and not value.a5.speak:
                self._a5_silence_interventions = self._bounded_increment(self._a5_silence_interventions)
            if not value.a4.speak and value.a5.speak:
                self._a5_addition_interventions = self._bounded_increment(self._a5_addition_interventions)
            if value.a4.reply_act is not value.a5.reply_act:
                self._reply_act_disagreements = self._bounded_increment(self._reply_act_disagreements)
            if value.a4.addressee is not value.a5.addressee:
                self._addressee_disagreements = self._bounded_increment(self._addressee_disagreements)
            self._latency_count = self._bounded_increment(self._latency_count)
            self._latency_total_ms = min(
                float(_MAX_COUNTER), self._latency_total_ms + value.latency_ms
            )
            self._latency_max_ms = max(self._latency_max_ms, value.latency_ms)
            for bound in LATENCY_BUCKETS_MS:
                if value.latency_ms <= bound:
                    key = str(int(bound))
                    self._latency_buckets[key] = self._bounded_increment(self._latency_buckets[key])

    def snapshot(self, config: ParticipationShadowConfig) -> dict[str, object]:
        if type(config) is not ParticipationShadowConfig:
            raise TypeError("config must be typed")
        with self._lock:
            mean_ms = self._latency_total_ms / self._latency_count if self._latency_count else 0.0
            return {
                "enabled": config.enabled,
                "active": config.active,
                "allowlisted_group_count": len(config.allowed_group_ids),
                "content_hidden": True,
                "identifiers_hidden": True,
                "persistent": False,
                "production_routing_unchanged": True,
                "risk_threshold": RISK_THRESHOLD,
                "observations": self._observations,
                "errors": self._errors,
                "arm_speak": {"a4": self._a4_speak, "a5": self._a5_speak},
                "agreement": {key: self._agreement[key] for key in AGREEMENT_CELLS},
                "production_alignment": {
                    key: self._production_alignment[key]
                    for key in ("a4_aligned", "a4_misaligned", "a5_aligned", "a5_misaligned")
                },
                "social_roles": {role.value: self._roles[role.value] for role in participation.SocialRole},
                "reasons": {
                    "a4": {reason.value: self._a4_reasons[reason.value] for reason in participation.ParticipationReason},
                    "a5": {reason.value: self._a5_reasons[reason.value] for reason in participation.ParticipationReason},
                },
                "interventions": {
                    "a5_silence": self._a5_silence_interventions,
                    "a5_addition": self._a5_addition_interventions,
                },
                "decision_disagreements": {
                    "reply_act": self._reply_act_disagreements,
                    "addressee": self._addressee_disagreements,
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


def _safe_text(value: object) -> str:
    if type(value) is not str:
        return ""
    clean = "".join(
        char if not ((ord(char) < 32 and char not in "\t\n\r") or ord(char) == 127) else " "
        for char in value
    )
    return clean[: participation.MAX_TURN_TEXT_CHARS]


def _identity_fields(value: Mapping[str, Any]) -> tuple[tuple[str, object], ...]:
    fields: list[tuple[str, object]] = []
    for key in ("message_id", "id", "msg_id", "message_seq", "real_id"):
        item = value.get(key)
        if type(item) in {str, int} and item not in ("", 0):
            fields.append((key, item))
    return tuple(fields)


def _deduplicate_current(
    recent_items: Iterable[Mapping[str, Any]],
    event: Mapping[str, Any],
    current_text: str,
) -> list[Mapping[str, Any]]:
    bounded: deque[Mapping[str, Any]] = deque(maxlen=participation.MAX_WINDOW_TURNS)
    for item in recent_items:
        if type(item) is dict:
            bounded.append(item)
    items = list(bounded)
    current_ids = dict(_identity_fields(event))
    remove_index: int | None = None
    if current_ids:
        for index in range(len(items) - 1, -1, -1):
            item_ids = dict(_identity_fields(items[index]))
            if any(item_ids.get(key) == value for key, value in current_ids.items()):
                remove_index = index
                break
    if remove_index is None and items:
        newest = items[-1]
        same_sender = type(event.get("user_id")) in {str, int} and newest.get("user_id") == event.get("user_id")
        same_text = _safe_text(newest.get("text")) == current_text
        if same_sender and same_text:
            remove_index = len(items) - 1
    if remove_index is not None:
        del items[remove_index]
    return items[-(participation.MAX_WINDOW_TURNS - 1):]


def _segment_types(message: object) -> frozenset[str]:
    if type(message) is str:
        found = set()
        if "[CQ:image" in message:
            found.add("image")
        if "[CQ:reply" in message:
            found.add("reply")
        return frozenset(found)
    if type(message) is not list:
        return frozenset()
    found: set[str] = set()
    for segment in message[:64]:
        if type(segment) is not dict:
            continue
        segment_type = segment.get("type")
        if type(segment_type) is str and segment_type in {"text", "image", "reply", "at"}:
            found.add(segment_type)
    return frozenset(found)


def _media_kind(event: Mapping[str, Any], current_text: str) -> participation.MediaKind:
    segment_types = _segment_types(event.get("message"))
    has_image = "image" in segment_types
    has_text = bool(current_text.strip()) and current_text != "（非文本消息）"
    if has_image and has_text:
        return participation.MediaKind.MIXED
    if has_image:
        return participation.MediaKind.IMAGE
    if has_text:
        return participation.MediaKind.TEXT
    return participation.MediaKind.OTHER


def _speaker_source(item: Mapping[str, Any], *, fallback: str) -> tuple[str, bool]:
    role = item.get("role") if type(item.get("role")) is str else ""
    is_bot = "机器人" in role
    raw = item.get("user_id")
    if type(raw) not in {str, int} or raw == "":
        return fallback, is_bot
    return f"{type(raw).__name__}:{raw}", is_bot


def _build_candidate(
    *,
    event: Mapping[str, Any],
    current_text: object,
    recent_items: Iterable[Mapping[str, Any]],
    production_result: Mapping[str, Any],
    seconds_since_bot_reply: float | None,
    direct_pending: bool,
) -> participation.CandidateInput:
    text = _safe_text(current_text)
    recent = _deduplicate_current(recent_items, event, text)
    aliases: dict[str, str] = {}
    next_alias = 1

    def alias_for(source: str, is_bot: bool) -> str:
        nonlocal next_alias
        if is_bot:
            return "bot"
        if source not in aliases:
            aliases[source] = f"p{next_alias}"
            next_alias += 1
        return aliases[source]

    turns: list[participation.ParticipationTurn] = []
    for index, item in enumerate(recent):
        source, is_bot = _speaker_source(item, fallback=f"missing:{index}")
        turns.append(
            participation.ParticipationTurn(
                speaker_key=alias_for(source, is_bot),
                text=_safe_text(item.get("text")),
                observed_at=float(index),
                is_bot=is_bot,
            )
        )
    current_source, current_is_bot = _speaker_source(event, fallback="current")
    current_turn = participation.ParticipationTurn(
        speaker_key=alias_for(current_source, current_is_bot),
        text=text,
        observed_at=float(len(turns)),
        is_bot=current_is_bot,
    )
    if seconds_since_bot_reply is not None:
        seconds_since_bot_reply = max(0.0, min(participation.MAX_BOT_GAP_SECONDS, seconds_since_bot_reply))
    blocked = production_result.get("blocked")
    reasons = production_result.get("reasons")
    safe_reasons = reasons if type(reasons) is list else []
    return participation.CandidateInput(
        current=current_turn,
        recent=tuple(turns),
        media_kind=_media_kind(event, text),
        quote_present="reply" in _segment_types(event.get("message")),
        explicit_group_address=False,
        callback_signal=False,
        sensitive_context="sensitive" in safe_reasons,
        candidate_age_seconds=0.0,
        seconds_since_bot_reply=seconds_since_bot_reply,
        cooldown_active=type(blocked) is str and blocked in OPERATIONAL_COOLDOWN_BLOCKS,
        direct_pending=direct_pending,
        same_topic_bot_response=False,
        recent_bot_rejection=False,
    )


class ParticipationShadowObserver:
    """Evaluate and aggregate one runtime window without changing routing."""

    def __init__(
        self,
        config: ParticipationShadowConfig = ParticipationShadowConfig(),
        *,
        on_observation: Callable[[ParticipationShadowObservation], None] | None = None,
        on_structured_observation: Callable[
            [
                participation.CandidateInput,
                participation.ParticipationSnapshot,
                ParticipationShadowObservation,
            ],
            None,
        ] | None = None,
        on_error: Callable[[], None] | None = None,
        monotonic: Callable[[], float] = time.perf_counter,
    ) -> None:
        if type(config) is not ParticipationShadowConfig:
            raise TypeError("config must be typed")
        self.config = config
        self.aggregate = ParticipationShadowAggregate()
        self._on_observation = on_observation
        self._on_structured_observation = on_structured_observation
        self._on_error = on_error
        self._monotonic = monotonic

    def reset(self) -> None:
        self.aggregate.reset()

    def allows(self, group_id: object) -> bool:
        return self.config.allows(group_id)

    def record_error(self) -> None:
        self.aggregate.record_error()
        try:
            if self._on_error is not None:
                self._on_error()
        except Exception:
            pass

    def summary(self) -> dict[str, object]:
        return self.aggregate.snapshot(self.config)

    def observe(
        self,
        *,
        group_id: object,
        event: Mapping[str, Any],
        current_text: object,
        recent_items: Iterable[Mapping[str, Any]],
        production_result: dict[str, Any],
        seconds_since_bot_reply: float | None = None,
        direct_pending: bool = False,
    ) -> dict[str, Any]:
        """Return the exact production result object on every path."""
        if not self.config.allows(group_id):
            return production_result
        try:
            started = self._monotonic()
            candidate = _build_candidate(
                event=event,
                current_text=current_text,
                recent_items=recent_items,
                production_result=production_result,
                seconds_since_bot_reply=seconds_since_bot_reply,
                direct_pending=direct_pending,
            )
            snapshot = participation.build_snapshot(candidate)
            risk = participation.RiskPolicyConfig(threshold=RISK_THRESHOLD)
            a4 = participation.decide(
                participation.AblationArm.A4_AGENT_STATE,
                candidate,
                snapshot=snapshot,
                risk_config=risk,
            )
            a5 = participation.decide(
                participation.AblationArm.A5_SOCIAL_ROLE,
                candidate,
                snapshot=snapshot,
                risk_config=risk,
                social_role_config=participation.SocialRolePolicyConfig(
                    apply_role=True,
                    apply_recent_rejection=False,
                ),
                social_role_resolver_config=participation.SocialRoleResolverConfig(
                    implicit_public_floor=True,
                ),
            )
            elapsed_ms = (self._monotonic() - started) * 1000.0
            observation = ParticipationShadowObservation(
                production_speak=production_result.get("should_trigger") is True,
                a4=a4,
                a5=a5,
                social_role=participation.resolved_social_role(
                    snapshot,
                    participation.SocialRoleResolverConfig(implicit_public_floor=True),
                ),
                latency_ms=elapsed_ms,
            )
            self.aggregate.record(observation)
            try:
                if self._on_observation is not None:
                    self._on_observation(observation)
            except Exception:
                self.record_error()
            try:
                if self._on_structured_observation is not None:
                    self._on_structured_observation(candidate, snapshot, observation)
            except Exception:
                self.record_error()
        except Exception:
            self.record_error()
        return production_result

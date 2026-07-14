"""Pure bounded, ephemeral group-session rhythm contracts and tracker.

The runtime is responsible for turning chat events into aggregate signals and
opaque process-local keys.  This module never receives message text, names,
identifiers, preferences, replies, transport objects, or provider/model state.
"""
from __future__ import annotations

import math
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable

from . import conversation_state


class _ValueEnum(str, Enum):
    def __str__(self) -> str:
        return self.value


class Tempo(_ValueEnum):
    QUIET = "quiet"
    STEADY = "steady"
    RAPID = "rapid"


class Participation(_ValueEnum):
    SOLO = "solo"
    SMALL = "small"
    CROWDED = "crowded"


class MessageLength(_ValueEnum):
    SHORT = "short"
    NORMAL = "normal"
    LONG = "long"


class Expressiveness(_ValueEnum):
    SPARSE = "sparse"
    NORMAL = "normal"
    HIGH = "high"


class TopicHeat(_ValueEnum):
    COOL = "cool"
    WARM = "warm"
    HOT = "hot"


class Freshness(_ValueEnum):
    FRESH = "fresh"
    EXPIRING = "expiring"
    EXPIRED = "expired"


EmotionalTemperature = conversation_state.EmotionalTemperature
ConfidenceBand = conversation_state.ConfidenceBand


class ProactiveBlockReason(_ValueEnum):
    NONE = "none"
    RECENT_BOT_PARTICIPATION = "recent_bot_participation"
    SOCIAL_RISK = "social_risk"
    SATURATED = "saturated"


_OPAQUE_KEY_LENGTHS = frozenset({16, 24, 32, 40, 48, 56, 64})


def _require_enum(value: object, enum_type: type[_ValueEnum], field_name: str) -> None:
    if type(value) is not enum_type:
        raise TypeError(f"{field_name} must use its declared enum")


def _require_bool(value: object, field_name: str) -> None:
    if type(value) is not bool:
        raise TypeError(f"{field_name} must be boolean")


def _bounded_int(value: object, field_name: str, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"invalid {field_name}")
    return value


def _finite_number(value: object, field_name: str, *, minimum: float = 0.0) -> float:
    if type(value) not in {int, float}:
        raise TypeError(f"{field_name} must be numeric")
    number = float(value)
    if not math.isfinite(number) or number < minimum:
        raise ValueError(f"invalid {field_name}")
    return number


def _opaque_key(value: object, field_name: str, *, allow_empty: bool = False) -> str:
    if type(value) is not str:
        raise TypeError(f"{field_name} must be opaque text")
    if allow_empty and value == "":
        return ""
    if len(value) not in _OPAQUE_KEY_LENGTHS or any(ch not in "0123456789abcdef" for ch in value):
        raise ValueError(f"invalid {field_name}")
    return value


@dataclass(frozen=True, slots=True)
class SessionRhythmPolicy:
    max_groups: int = 128
    max_observations: int = 12
    ttl_seconds: float = 900.0
    rapid_delta_seconds: float = 12.0
    steady_delta_seconds: float = 90.0
    topic_switch_distance: int = 22
    recent_bot_window: int = 3

    def __post_init__(self) -> None:
        _bounded_int(self.max_groups, "maximum groups", 1, 4096)
        _bounded_int(self.max_observations, "maximum observations", 2, 64)
        object.__setattr__(self, "ttl_seconds", _finite_number(self.ttl_seconds, "TTL", minimum=1.0))
        object.__setattr__(self, "rapid_delta_seconds", _finite_number(
            self.rapid_delta_seconds, "rapid delta", minimum=0.1,
        ))
        object.__setattr__(self, "steady_delta_seconds", _finite_number(
            self.steady_delta_seconds, "steady delta", minimum=self.rapid_delta_seconds,
        ))
        _bounded_int(self.topic_switch_distance, "topic switch distance", 1, 64)
        _bounded_int(self.recent_bot_window, "recent bot window", 1, self.max_observations)


@dataclass(frozen=True, slots=True, repr=False)
class SessionSignals:
    """One content-free aggregate observation supplied by the runtime."""

    message_length: MessageLength
    expressiveness: Expressiveness
    active_speaker_count: int
    emotional_temperature: EmotionalTemperature
    topic_fingerprint: str = field(default="", repr=False)
    serious: bool = False
    sensitive: bool = False
    hostile: bool = False
    bot_participation: bool = False

    def __post_init__(self) -> None:
        _require_enum(self.message_length, MessageLength, "message length")
        _require_enum(self.expressiveness, Expressiveness, "expressiveness")
        _require_enum(self.emotional_temperature, EmotionalTemperature, "emotional temperature")
        _bounded_int(self.active_speaker_count, "active speaker count", 0, 32)
        object.__setattr__(self, "topic_fingerprint", _opaque_key(
            self.topic_fingerprint, "topic fingerprint", allow_empty=True,
        ))
        for name in ("serious", "sensitive", "hostile", "bot_participation"):
            _require_bool(getattr(self, name), name)

    def __repr__(self) -> str:
        return (
            "SessionSignals("
            f"message_length={self.message_length.value!r}, "
            f"expressiveness={self.expressiveness.value!r}, "
            f"active_speaker_count={self.active_speaker_count}, "
            f"emotional_temperature={self.emotional_temperature.value!r}, "
            f"serious={self.serious}, sensitive={self.sensitive}, "
            f"hostile={self.hostile}, bot_participation={self.bot_participation}, "
            f"has_topic={bool(self.topic_fingerprint)})"
        )


@dataclass(frozen=True, slots=True, repr=False)
class SessionObservation:
    signals: SessionSignals
    observed_at: float = field(repr=False)
    delta_seconds: float | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if type(self.signals) is not SessionSignals:
            raise TypeError("observation signals must be SessionSignals")
        object.__setattr__(self, "observed_at", _finite_number(self.observed_at, "observation time"))
        if self.delta_seconds is not None:
            object.__setattr__(self, "delta_seconds", _finite_number(
                self.delta_seconds, "observation delta",
            ))

    def __repr__(self) -> str:
        return (
            "SessionObservation("
            f"message_length={self.signals.message_length.value!r}, "
            f"expressiveness={self.signals.expressiveness.value!r}, "
            f"bot_participation={self.signals.bot_participation}, "
            f"has_delta={self.delta_seconds is not None})"
        )


@dataclass(frozen=True, slots=True, repr=False)
class SessionRhythmState:
    tempo: Tempo = Tempo.QUIET
    participation: Participation = Participation.SOLO
    message_length: MessageLength = MessageLength.NORMAL
    expressiveness: Expressiveness = Expressiveness.NORMAL
    topic_heat: TopicHeat = TopicHeat.COOL
    emotional_temperature: EmotionalTemperature = EmotionalTemperature.COOL
    serious_sensitive_clamp: bool = False
    recent_bot_participation: bool = False
    freshness: Freshness = Freshness.EXPIRED
    confidence: ConfidenceBand = ConfidenceBand.LOW
    observation_count: int = 0
    topic_fingerprint: str = field(default="", repr=False)
    last_observed_at: float | None = field(default=None, repr=False)
    expires_at: float | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        for name, enum_type in (
            ("tempo", Tempo), ("participation", Participation),
            ("message_length", MessageLength), ("expressiveness", Expressiveness),
            ("topic_heat", TopicHeat), ("emotional_temperature", EmotionalTemperature),
            ("freshness", Freshness), ("confidence", ConfidenceBand),
        ):
            _require_enum(getattr(self, name), enum_type, name)
        _require_bool(self.serious_sensitive_clamp, "serious/sensitive clamp")
        _require_bool(self.recent_bot_participation, "recent bot participation")
        _bounded_int(self.observation_count, "observation count", 0, 64)
        object.__setattr__(self, "topic_fingerprint", _opaque_key(
            self.topic_fingerprint, "topic fingerprint", allow_empty=True,
        ))
        for name in ("last_observed_at", "expires_at"):
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, _finite_number(value, name))
        if self.observation_count == 0 and self.last_observed_at is not None:
            raise ValueError("empty state cannot carry time")

    def __repr__(self) -> str:
        return (
            "SessionRhythmState("
            f"tempo={self.tempo.value!r}, participation={self.participation.value!r}, "
            f"message_length={self.message_length.value!r}, "
            f"expressiveness={self.expressiveness.value!r}, topic_heat={self.topic_heat.value!r}, "
            f"emotional_temperature={self.emotional_temperature.value!r}, "
            f"serious_sensitive_clamp={self.serious_sensitive_clamp}, "
            f"recent_bot_participation={self.recent_bot_participation}, "
            f"freshness={self.freshness.value!r}, confidence={self.confidence.value!r}, "
            f"observation_count={self.observation_count}, has_topic={bool(self.topic_fingerprint)})"
        )

    @property
    def active(self) -> bool:
        return self.observation_count > 0 and self.freshness is not Freshness.EXPIRED


@dataclass(frozen=True, slots=True, repr=False)
class SessionStyleCard:
    text: str = field(default="", repr=False)
    active: bool = False
    confidence: ConfidenceBand = ConfidenceBand.LOW
    freshness: Freshness = Freshness.EXPIRED
    teasing_allowed: bool = False
    emoji_allowed: bool = False
    bands: tuple[tuple[str, str], ...] = field(default=(), repr=False)

    def __post_init__(self) -> None:
        if type(self.text) is not str or len(self.text) > 180:
            raise ValueError("invalid session style card")
        _require_bool(self.active, "style card active")
        _require_enum(self.confidence, ConfidenceBand, "style card confidence")
        _require_enum(self.freshness, Freshness, "style card freshness")
        _require_bool(self.teasing_allowed, "teasing allowed")
        _require_bool(self.emoji_allowed, "emoji allowed")
        allowed = {
            "tempo": {item.value for item in Tempo},
            "participation": {item.value for item in Participation},
            "message_length": {item.value for item in MessageLength},
            "expressiveness": {item.value for item in Expressiveness},
            "topic_heat": {item.value for item in TopicHeat},
            "emotional_temperature": {item.value for item in EmotionalTemperature},
            "freshness": {item.value for item in Freshness},
            "confidence": {item.value for item in ConfidenceBand},
            "serious_clamp": {"yes", "no"},
            "teasing_allowed": {"yes", "no"},
            "emoji_allowed": {"yes", "no"},
        }
        if (
            type(self.bands) is not tuple
            or len(self.bands) > len(allowed)
            or any(
                type(item) is not tuple
                or len(item) != 2
                or type(item[0]) is not str
                or type(item[1]) is not str
                or item[0] not in allowed
                or item[1] not in allowed[item[0]]
                for item in self.bands
            )
            or len({item[0] for item in self.bands}) != len(self.bands)
        ):
            raise TypeError("invalid session style bands")
        if not self.active and self.text:
            raise ValueError("inactive session style card must be empty")

    def __repr__(self) -> str:
        return (
            "SessionStyleCard("
            f"active={self.active}, confidence={self.confidence.value!r}, "
            f"freshness={self.freshness.value!r}, teasing_allowed={self.teasing_allowed}, "
            f"emoji_allowed={self.emoji_allowed}, char_count={len(self.text)})"
        )


@dataclass(frozen=True, slots=True)
class SessionResolution:
    brief: conversation_state.ReplyBrief
    card: SessionStyleCard
    proactive_block_reason: ProactiveBlockReason
    serious_clamp: bool = False

    def __post_init__(self) -> None:
        if type(self.brief) is not conversation_state.ReplyBrief:
            raise TypeError("session resolution brief must be ReplyBrief")
        if type(self.card) is not SessionStyleCard:
            raise TypeError("session resolution card must be SessionStyleCard")
        _require_enum(self.proactive_block_reason, ProactiveBlockReason, "proactive block reason")
        _require_bool(self.serious_clamp, "session resolution serious clamp")

    @property
    def proactive_allowed(self) -> bool:
        return self.proactive_block_reason is ProactiveBlockReason.NONE


def classify_message_length(char_count: object) -> MessageLength:
    count = _bounded_int(char_count, "message char count", 0, 2000)
    if count <= 24:
        return MessageLength.SHORT
    if count <= 120:
        return MessageLength.NORMAL
    return MessageLength.LONG


def classify_expressiveness(
    punctuation_count: object,
    emoji_count: object,
    *,
    char_count: object,
) -> Expressiveness:
    punctuation = _bounded_int(punctuation_count, "punctuation count", 0, 512)
    emoji = _bounded_int(emoji_count, "emoji count", 0, 128)
    chars = _bounded_int(char_count, "message char count", 0, 2000)
    intensity = punctuation + emoji * 2
    if intensity == 0:
        return Expressiveness.SPARSE
    if intensity >= 5 or emoji >= 2 or (chars > 0 and intensity / chars >= 0.18):
        return Expressiveness.HIGH
    return Expressiveness.NORMAL


@dataclass(slots=True, repr=False)
class _Window:
    observations: list[SessionObservation]
    topic_fingerprint: str = field(default="", repr=False)

    def __repr__(self) -> str:
        return f"_Window(observation_count={len(self.observations)}, has_topic={bool(self.topic_fingerprint)})"


def _dominant(values: list[_ValueEnum], default: _ValueEnum) -> _ValueEnum:
    if not values:
        return default
    counts: dict[_ValueEnum, int] = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    best = max(counts.values())
    for value in reversed(values):
        if counts[value] == best:
            return value
    return default


def _median(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2.0


def _count_bucket(count: int) -> str:
    if count <= 0:
        return "0"
    if count <= 4:
        return "1-4"
    if count <= 8:
        return "5-8"
    return "9+"


class SessionRhythmTracker:
    """Thread-safe in-memory LRU tracker; copying/pickling is prohibited."""

    def __init__(
        self,
        policy: SessionRhythmPolicy | None = None,
        *,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        if policy is not None and type(policy) is not SessionRhythmPolicy:
            raise TypeError("session rhythm policy must be SessionRhythmPolicy")
        if not callable(monotonic):
            raise TypeError("monotonic clock must be callable")
        self._policy = policy or SessionRhythmPolicy()
        self._monotonic = monotonic
        self._lock = threading.RLock()
        self._windows: OrderedDict[str, _Window] = OrderedDict()
        self._last_clock: float | None = None
        self._reading_clock = False
        self._expired_count = 0
        self._topic_reset_count = 0
        self._capacity_eviction_count = 0
        self._invalid_clock_count = 0

    def __repr__(self) -> str:
        with self._lock:
            return (
                "SessionRhythmTracker("
                f"group_state_count={len(self._windows)}, "
                f"observation_count={sum(len(window.observations) for window in self._windows.values())}, "
                f"max_groups={self._policy.max_groups}, "
                f"max_observations={self._policy.max_observations})"
            )

    def __copy__(self) -> None:
        raise TypeError("session rhythm trackers cannot be copied")

    def __deepcopy__(self, _memo: object) -> None:
        raise TypeError("session rhythm trackers cannot be copied")

    def __reduce__(self) -> None:
        raise TypeError("session rhythm trackers cannot be pickled")

    @property
    def policy(self) -> SessionRhythmPolicy:
        return self._policy

    def _fail_closed_locked(self) -> None:
        self._windows.clear()
        self._invalid_clock_count = min(2**31 - 1, self._invalid_clock_count + 1)

    def _now_locked(self, supplied: object | None) -> float | None:
        try:
            if supplied is None:
                if self._reading_clock:
                    self._fail_closed_locked()
                    return None
                self._reading_clock = True
                try:
                    raw = self._monotonic()
                finally:
                    self._reading_clock = False
            else:
                raw = supplied
            now = _finite_number(raw, "monotonic time")
        except BaseException:
            self._reading_clock = False
            self._fail_closed_locked()
            return None
        if self._last_clock is not None and now < self._last_clock:
            self._fail_closed_locked()
            return None
        self._last_clock = now
        return now

    def _expire_locked(self, now: float) -> None:
        expired = [
            key
            for key, window in self._windows.items()
            if not window.observations
            or now - window.observations[-1].observed_at >= self._policy.ttl_seconds
        ]
        for key in expired:
            self._windows.pop(key, None)
            self._expired_count = min(2**31 - 1, self._expired_count + 1)

    def _topic_switched(self, previous: str, current: str) -> bool:
        if not previous or not current:
            return False
        distance = (int(previous, 16) ^ int(current, 16)).bit_count()
        return distance > self._policy.topic_switch_distance

    def observe(
        self,
        group_key: object,
        signals: SessionSignals,
        *,
        now: object | None = None,
    ) -> SessionRhythmState:
        key = _opaque_key(group_key, "group key")
        if type(signals) is not SessionSignals:
            raise TypeError("session signals must be SessionSignals")
        with self._lock:
            timestamp = self._now_locked(now)
            if timestamp is None:
                return SessionRhythmState()
            self._expire_locked(timestamp)
            window = self._windows.get(key)
            if window is None:
                if len(self._windows) >= self._policy.max_groups:
                    self._windows.popitem(last=False)
                    self._capacity_eviction_count = min(
                        2**31 - 1, self._capacity_eviction_count + 1,
                    )
                window = _Window([])
                self._windows[key] = window
            elif self._topic_switched(window.topic_fingerprint, signals.topic_fingerprint):
                window.observations.clear()
                window.topic_fingerprint = ""
                self._topic_reset_count = min(2**31 - 1, self._topic_reset_count + 1)
            previous_at = window.observations[-1].observed_at if window.observations else None
            delta = None if previous_at is None else max(0.0, timestamp - previous_at)
            topic = signals.topic_fingerprint or window.topic_fingerprint
            window.topic_fingerprint = topic
            window.observations.append(SessionObservation(signals, timestamp, delta))
            if len(window.observations) > self._policy.max_observations:
                del window.observations[:-self._policy.max_observations]
            self._windows.move_to_end(key)
            return self._state_locked(window, timestamp)

    def snapshot(self, group_key: object, *, now: object | None = None) -> SessionRhythmState:
        key = _opaque_key(group_key, "group key")
        with self._lock:
            timestamp = self._now_locked(now)
            if timestamp is None:
                return SessionRhythmState()
            self._expire_locked(timestamp)
            window = self._windows.get(key)
            if window is None:
                return SessionRhythmState()
            self._windows.move_to_end(key)
            return self._state_locked(window, timestamp)

    def preview_snapshot(self, group_key: object, *, now: object | None = None) -> SessionRhythmState:
        """Read one state without expiry, LRU, clock, counter, or window mutation."""
        key = _opaque_key(group_key, "group key")
        with self._lock:
            try:
                raw = self._monotonic() if now is None else now
                timestamp = _finite_number(raw, "monotonic time")
            except BaseException:
                return SessionRhythmState()
            if self._last_clock is not None and timestamp < self._last_clock:
                return SessionRhythmState()
            window = self._windows.get(key)
            if (
                window is None
                or not window.observations
                or timestamp - window.observations[-1].observed_at >= self._policy.ttl_seconds
            ):
                return SessionRhythmState()
            return self._state_locked(window, timestamp)

    def reset(self, group_key: object) -> bool:
        key = _opaque_key(group_key, "group key")
        with self._lock:
            return self._windows.pop(key, None) is not None

    def clear(self) -> None:
        with self._lock:
            self._windows.clear()

    def _state_locked(self, window: _Window, now: float) -> SessionRhythmState:
        observations = window.observations
        if not observations:
            return SessionRhythmState()
        # A bot turn is retained only so the resolver can avoid barging in again.
        # It must not train the bot on its own length, punctuation, emotion, or
        # apparent response speed.
        human = [item for item in observations if not item.signals.bot_participation]
        recent_human = human[-6:]
        human_deltas = [
            recent_human[index].observed_at - recent_human[index - 1].observed_at
            for index in range(1, len(recent_human))
        ]
        median_delta = _median(human_deltas)
        if len(human) >= 3 and median_delta is not None and median_delta <= self._policy.rapid_delta_seconds:
            tempo = Tempo.RAPID
        elif len(human) >= 2 and median_delta is not None and median_delta <= self._policy.steady_delta_seconds:
            tempo = Tempo.STEADY
        else:
            tempo = Tempo.QUIET
        active = max(
            (item.signals.active_speaker_count for item in human[-4:]),
            default=0,
        )
        participation = Participation.SOLO if active <= 1 else (
            Participation.SMALL if active <= 3 else Participation.CROWDED
        )
        lengths = [item.signals.message_length for item in human[-5:]]
        expressions = [item.signals.expressiveness for item in human[-5:]]
        message_length = _dominant(lengths, MessageLength.NORMAL)
        expressiveness = _dominant(expressions, Expressiveness.NORMAL)
        topic_heat = TopicHeat.HOT if tempo is Tempo.RAPID and len(human) >= 5 else (
            TopicHeat.WARM if len(human) >= 2 else TopicHeat.COOL
        )
        recent = human[-3:]
        serious = any(
            item.signals.serious or item.signals.sensitive or item.signals.hostile
            for item in recent
        )
        if serious or any(
            item.signals.emotional_temperature is EmotionalTemperature.HEATED
            for item in recent
        ):
            emotional = EmotionalTemperature.HEATED
        elif any(
            item.signals.emotional_temperature is EmotionalTemperature.WARM
            for item in recent
        ):
            emotional = EmotionalTemperature.WARM
        else:
            emotional = EmotionalTemperature.COOL
        bot_window = observations[-self._policy.recent_bot_window:]
        recent_bot = any(item.signals.bot_participation for item in bot_window)
        age = max(0.0, now - observations[-1].observed_at)
        freshness = (
            Freshness.EXPIRING
            if age >= self._policy.ttl_seconds * 0.67
            else Freshness.FRESH
        )
        count = len(observations)
        human_count = len(human)
        confidence = ConfidenceBand.HIGH if human_count >= 4 else (
            ConfidenceBand.MEDIUM if human_count >= 2 else ConfidenceBand.LOW
        )
        return SessionRhythmState(
            tempo=tempo,
            participation=participation,
            message_length=message_length,
            expressiveness=expressiveness,
            topic_heat=topic_heat,
            emotional_temperature=emotional,
            serious_sensitive_clamp=serious,
            recent_bot_participation=recent_bot,
            freshness=freshness,
            confidence=confidence,
            observation_count=count,
            topic_fingerprint=window.topic_fingerprint,
            last_observed_at=observations[-1].observed_at,
            expires_at=observations[-1].observed_at + self._policy.ttl_seconds,
        )

    def diagnostics(self, *, now: object | None = None) -> dict[str, object]:
        with self._lock:
            timestamp = self._now_locked(now)
            if timestamp is not None:
                self._expire_locked(timestamp)
            observation_count = sum(len(window.observations) for window in self._windows.values())
            return {
                "healthy": timestamp is not None,
                "group_state_count": len(self._windows),
                "observation_count_bucket": _count_bucket(observation_count),
                "expired_count": self._expired_count,
                "topic_reset_count": self._topic_reset_count,
                "capacity_eviction_count": self._capacity_eviction_count,
                "invalid_clock_count": self._invalid_clock_count,
                "bounded": True,
                "persistent": False,
                "content_hidden": True,
            }


def _adjust_brief_for_clamp(
    brief: conversation_state.ReplyBrief,
    state: SessionRhythmState,
    explicit_detail: conversation_state.DetailLevel | None,
) -> conversation_state.ReplyBrief:
    clamp = (
        state.serious_sensitive_clamp
        or state.emotional_temperature is EmotionalTemperature.HEATED
        or brief.social_risk is not conversation_state.SocialRisk.LOW
    )
    detail = brief.detail
    if explicit_detail is not None:
        if type(explicit_detail) is not conversation_state.DetailLevel:
            raise TypeError("explicit detail must be DetailLevel")
        protects_required_explanation = (
            brief.detail is conversation_state.DetailLevel.SHORT_EXPLANATION
            and explicit_detail is conversation_state.DetailLevel.FRAGMENT
            and (
                brief.fact_mode is not conversation_state.FactMode.LOCAL_CONTEXT
                or brief.social_risk is not conversation_state.SocialRisk.LOW
            )
        )
        if not protects_required_explanation or explicit_detail is conversation_state.DetailLevel.SHORT_EXPLANATION:
            detail = explicit_detail
    stance = (
        conversation_state.Stance.NEUTRAL
        if clamp and brief.stance is conversation_state.Stance.PLAYFUL
        else brief.stance
    )
    if stance is brief.stance and detail is brief.detail:
        return brief
    return conversation_state.ReplyBrief(
        mode=brief.mode,
        addressee=brief.addressee,
        topic=brief.topic,
        stance=stance,
        detail=detail,
        social_risk=brief.social_risk,
        fact_mode=brief.fact_mode,
        continuity=brief.continuity,
        confidence=brief.confidence,
        reasons=brief.reasons,
    )


def proactive_block_for_state(state: SessionRhythmState) -> ProactiveBlockReason:
    """Return a suppress-only insertion modifier for the current session."""
    if type(state) is not SessionRhythmState:
        raise TypeError("session state must be SessionRhythmState")
    if not state.active:
        return ProactiveBlockReason.NONE
    if state.serious_sensitive_clamp or state.emotional_temperature is EmotionalTemperature.HEATED:
        return ProactiveBlockReason.SOCIAL_RISK
    if state.recent_bot_participation:
        return ProactiveBlockReason.RECENT_BOT_PARTICIPATION
    if state.participation is Participation.CROWDED and state.topic_heat is TopicHeat.HOT:
        return ProactiveBlockReason.SATURATED
    return ProactiveBlockReason.NONE


def resolve_session_style(
    state: SessionRhythmState,
    brief: conversation_state.ReplyBrief,
    *,
    explicit_detail: conversation_state.DetailLevel | None = None,
) -> SessionResolution:
    """Resolve one shared direct/proactive modifier without weakening the brief."""
    if type(state) is not SessionRhythmState:
        raise TypeError("session state must be SessionRhythmState")
    if type(brief) is not conversation_state.ReplyBrief:
        raise TypeError("reply brief must be ReplyBrief")
    if explicit_detail is not None and type(explicit_detail) is not conversation_state.DetailLevel:
        raise TypeError("explicit detail must be DetailLevel")
    effective_brief = _adjust_brief_for_clamp(brief, state, explicit_detail)
    serious = (
        state.serious_sensitive_clamp
        or state.emotional_temperature is EmotionalTemperature.HEATED
        or brief.social_risk is conversation_state.SocialRisk.HIGH
    )
    if not state.active:
        return SessionResolution(
            brief=effective_brief,
            card=SessionStyleCard(),
            proactive_block_reason=ProactiveBlockReason.NONE,
            serious_clamp=serious,
        )
    block_reason = proactive_block_for_state(state)
    required_detail = (
        effective_brief.detail is conversation_state.DetailLevel.SHORT_EXPLANATION
        or effective_brief.fact_mode in {conversation_state.FactMode.SEARCHED, conversation_state.FactMode.UNCERTAIN}
        or effective_brief.social_risk is not conversation_state.SocialRisk.LOW
    )
    playful_act = effective_brief.mode in {
        conversation_state.ReplyMode.BANTER,
        conversation_state.ReplyMode.ACKNOWLEDGE,
        conversation_state.ReplyMode.PROACTIVE,
    }
    teasing_allowed = bool(playful_act and not serious)
    emoji_allowed = bool(
        playful_act
        and not serious
        and state.expressiveness is Expressiveness.HIGH
    )
    active = state.confidence is not ConfidenceBand.LOW or serious
    if not active:
        card = SessionStyleCard()
    else:
        if serious:
            text = "这轮语气克制，表情从简，专注当前问题并把必要事实说完整。"
        elif state.tempo is Tempo.RAPID and playful_act and not required_detail:
            text = "群里正聊得快，这句顺势短接，语气可以轻松一点，同时把当前意思说完整。"
        elif state.participation is Participation.CROWDED and state.topic_heat is TopicHeat.HOT:
            text = "大家正在密集接话，这句保持简短、贴题，留出接话空间。"
        elif state.tempo is Tempo.QUIET or required_detail or state.message_length is MessageLength.LONG:
            text = "这轮节奏较慢，先给结论，再补一句当前问题需要的解释。"
        elif state.expressiveness is Expressiveness.HIGH:
            text = "跟着这轮活跃语气自然接话，标点可以稍有活气，内容仍以当前问题为准。"
        else:
            text = "跟着当前群聊的平稳节奏，自然、贴题地把这句说完整。"
        card = SessionStyleCard(
            text,
            active=True,
            confidence=state.confidence,
            freshness=state.freshness,
            teasing_allowed=teasing_allowed,
            emoji_allowed=emoji_allowed,
            bands=(
                ("tempo", state.tempo.value),
                ("participation", state.participation.value),
                ("message_length", state.message_length.value),
                ("expressiveness", state.expressiveness.value),
                ("topic_heat", state.topic_heat.value),
                ("emotional_temperature", state.emotional_temperature.value),
                ("freshness", state.freshness.value),
                ("confidence", state.confidence.value),
                ("serious_clamp", "yes" if serious else "no"),
                ("teasing_allowed", "yes" if teasing_allowed else "no"),
                ("emoji_allowed", "yes" if emoji_allowed else "no"),
            ),
        )
    return SessionResolution(
        brief=effective_brief,
        card=card,
        proactive_block_reason=block_reason,
        serious_clamp=serious,
    )


def state_diagnostics(state: SessionRhythmState) -> dict[str, object]:
    if type(state) is not SessionRhythmState:
        raise TypeError("session state must be SessionRhythmState")
    return {
        "active": state.active,
        "tempo": state.tempo.value,
        "participation": state.participation.value,
        "message_length": state.message_length.value,
        "expressiveness": state.expressiveness.value,
        "topic_heat": state.topic_heat.value,
        "emotional_temperature": state.emotional_temperature.value,
        "serious_sensitive_clamp": state.serious_sensitive_clamp,
        "recent_bot_participation": state.recent_bot_participation,
        "freshness": state.freshness.value,
        "confidence": state.confidence.value,
        "observation_count_bucket": _count_bucket(state.observation_count),
        "content_hidden": True,
    }

"""Immutable content-safe contracts for bounded style feedback learning."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Final

from .contracts import FEATURE_VALUES, USER_PREFERENCE_NAMES, USER_PREFERENCE_VALUES


class _ValueEnum(str, Enum):
    def __str__(self) -> str:
        return self.value


class FeedbackMode(_ValueEnum):
    DISABLED = "disabled"
    OBSERVE = "observe"
    APPLY = "apply"

    @classmethod
    def normalize(cls, value: object, *, default: "FeedbackMode | None" = None) -> "FeedbackMode":
        fallback = default if type(default) is cls else cls.OBSERVE
        if type(value) is str:
            try:
                return cls(value.strip().lower())
            except ValueError:
                pass
        return fallback


class FeedbackEventKind(_ValueEnum):
    DIRECT = "direct"
    REPLY = "reply"
    DELETE = "delete"
    ADMIN = "admin"
    GUARD = "guard"


class FeedbackSignalKind(_ValueEnum):
    NONE = "none"
    EXPLICIT_APPROVAL = "explicit_approval"
    POSITIVE_CONTINUATION = "positive_continuation"
    POSITIVE_QUOTE = "positive_quote"
    ADMIN_REINFORCE = "admin_reinforce"
    EXPLICIT_CORRECTION = "explicit_correction"
    PREFERENCE_REJECTION = "preference_rejection"
    ADMIN_DISABLE = "admin_disable"
    MESSAGE_DELETION = "message_deletion"
    NATURALNESS_REPAIR = "naturalness_repair"
    AMBIGUOUS_LAUGHTER = "ambiguous_laughter"
    AMBIGUOUS_FOLLOWUP = "ambiguous_followup"
    AMBIGUOUS_SILENCE = "ambiguous_silence"
    AMBIGUOUS_TOPIC_CHANGE = "ambiguous_topic_change"
    AMBIGUOUS_ACKNOWLEDGEMENT = "ambiguous_acknowledgement"
    AMBIGUOUS_ACTIVITY = "ambiguous_activity"


class FeedbackStrength(_ValueEnum):
    NONE = "none"
    WEAK = "weak"
    HIGH = "high"


class FeedbackPolarity(_ValueEnum):
    NONE = "none"
    POSITIVE = "positive"
    NEGATIVE = "negative"
    AMBIGUOUS = "ambiguous"


class FeedbackTarget(_ValueEnum):
    GROUP = "group"
    USER = "user"
    SESSION = "session"


class FeedbackResultStatus(_ValueEnum):
    DISABLED = "disabled"
    UNRELATED = "unrelated"
    IGNORED = "ignored"
    OBSERVED = "observed"
    APPLIED = "applied"
    REPAIR_TRACKED = "repair_tracked"
    BUSY = "busy"
    ERROR = "error"


_OPAQUE_LENGTHS: Final[frozenset[int]] = frozenset({16, 24, 32, 40, 48, 56, 64})
_TRACE_USER_VALUES: Final[dict[str, frozenset[str]]] = {
    **USER_PREFERENCE_VALUES,
    "nickname": frozenset({"present"}),
}
_SESSION_BANDS: Final[dict[str, frozenset[str]]] = {
    "tempo": frozenset({"quiet", "steady", "rapid"}),
    "participation": frozenset({"solo", "small", "crowded"}),
    "message_length": frozenset({"short", "normal", "long"}),
    "expressiveness": frozenset({"sparse", "normal", "high"}),
    "topic_heat": frozenset({"cool", "warm", "hot"}),
    "emotional_temperature": frozenset({"cool", "warm", "heated"}),
    "freshness": frozenset({"fresh", "expiring", "expired"}),
    "confidence": frozenset({"low", "medium", "high"}),
    "serious_clamp": frozenset({"yes", "no"}),
    "teasing_allowed": frozenset({"yes", "no"}),
    "emoji_allowed": frozenset({"yes", "no"}),
}
_GUARD_REASONS: Final[frozenset[str]] = frozenset({
    "accepted", "empty", "report_framing", "assistant_meta", "excessive_list",
    "excessive_paragraphs", "stacked_disclaimer", "silence_contract",
    "recent_repetition", "detail_violation", "stance_violation", "guard_error", "none",
})
_GUARD_ACTIONS: Final[frozenset[str]] = frozenset({"accept", "retry", "suppress", "none"})


def _opaque(value: object, field_name: str, *, allow_empty: bool = False) -> str:
    if type(value) is not str:
        raise TypeError(f"{field_name} must be opaque text")
    if allow_empty and not value:
        return ""
    if len(value) not in _OPAQUE_LENGTHS or any(char not in "0123456789abcdef" for char in value):
        raise ValueError(f"invalid {field_name}")
    return value


def _pairs(
    value: object,
    allowed: dict[str, frozenset[str]],
    field_name: str,
    *,
    limit: int,
) -> tuple[tuple[str, str], ...]:
    if type(value) is not tuple or len(value) > limit:
        raise TypeError(f"{field_name} must be a bounded tuple")
    names: set[str] = set()
    copied: list[tuple[str, str]] = []
    for item in value:
        if (
            type(item) is not tuple
            or len(item) != 2
            or type(item[0]) is not str
            or type(item[1]) is not str
            or item[0] not in allowed
            or item[1] not in allowed[item[0]]
            or item[0] in names
        ):
            raise TypeError(f"invalid {field_name}")
        names.add(item[0])
        copied.append(item)
    return tuple(copied)


@dataclass(frozen=True, slots=True, repr=False)
class StyleApplicationTrace:
    group_features: tuple[tuple[str, str], ...] = field(default=(), repr=False)
    user_preferences: tuple[tuple[str, str], ...] = field(default=(), repr=False)
    session_bands: tuple[tuple[str, str], ...] = field(default=(), repr=False)
    guard_reason: str = "none"
    guard_action: str = "none"
    route: str = "direct"
    user_key: str = field(default="", repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "group_features", _pairs(
            self.group_features, FEATURE_VALUES, "group features", limit=len(FEATURE_VALUES),
        ))
        object.__setattr__(self, "user_preferences", _pairs(
            self.user_preferences, _TRACE_USER_VALUES, "user preferences", limit=len(USER_PREFERENCE_NAMES),
        ))
        object.__setattr__(self, "session_bands", _pairs(
            self.session_bands, _SESSION_BANDS, "session bands", limit=len(_SESSION_BANDS),
        ))
        if type(self.guard_reason) is not str or self.guard_reason not in _GUARD_REASONS:
            raise ValueError("invalid guard reason")
        if type(self.guard_action) is not str or self.guard_action not in _GUARD_ACTIONS:
            raise ValueError("invalid guard action")
        if type(self.route) is not str or self.route not in {"direct", "proactive"}:
            raise ValueError("invalid feedback route")
        object.__setattr__(self, "user_key", _opaque(self.user_key, "user key", allow_empty=self.route == "proactive"))

    def __repr__(self) -> str:
        return (
            "StyleApplicationTrace("
            f"group_feature_count={len(self.group_features)}, "
            f"user_preference_count={len(self.user_preferences)}, "
            f"session_band_count={len(self.session_bands)}, "
            f"guard_reason={self.guard_reason!r}, guard_action={self.guard_action!r}, "
            f"route={self.route!r}, user_key_set={bool(self.user_key)})"
        )


@dataclass(frozen=True, slots=True, repr=False)
class PendingInteraction:
    group_key: str = field(repr=False)
    reply_key: str = field(repr=False)
    trace: StyleApplicationTrace
    created_at: float = field(repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "group_key", _opaque(self.group_key, "group key"))
        object.__setattr__(self, "reply_key", _opaque(self.reply_key, "reply key"))
        if type(self.trace) is not StyleApplicationTrace:
            raise TypeError("pending trace must be StyleApplicationTrace")
        if type(self.created_at) not in {int, float} or not math.isfinite(float(self.created_at)) or self.created_at < 0:
            raise ValueError("invalid pending time")
        object.__setattr__(self, "created_at", float(self.created_at))

    def __repr__(self) -> str:
        return f"PendingInteraction(trace={self.trace!r})"


@dataclass(frozen=True, slots=True, repr=False)
class CanonicalFeedbackEvent:
    kind: FeedbackEventKind
    group_key: str = field(repr=False)
    speaker_key: str = field(default="", repr=False)
    reply_key: str = field(default="", repr=False)
    direct_to_bot: bool = False
    reply_to_bot: bool = False
    same_topic: bool = False
    explicit_approval: bool = False
    positive_continuation: bool = False
    positive_quote: bool = False
    explicit_correction: bool = False
    rejected_preferences: tuple[str, ...] = ()
    administrator: bool = False
    admin_reinforce: bool = False
    admin_disable: bool = False
    deleted: bool = False
    guard_reason: str = "none"
    guard_action: str = "none"
    laughter: bool = False
    acknowledgement: bool = False
    immediate_followup: bool = False
    topic_change: bool = False
    continued_activity: bool = False
    silence: bool = False

    def __post_init__(self) -> None:
        if type(self.kind) is not FeedbackEventKind:
            raise TypeError("feedback event kind must be enum")
        object.__setattr__(self, "group_key", _opaque(self.group_key, "group key"))
        object.__setattr__(self, "speaker_key", _opaque(
            self.speaker_key, "speaker key", allow_empty=self.kind in {FeedbackEventKind.DELETE, FeedbackEventKind.GUARD},
        ))
        object.__setattr__(self, "reply_key", _opaque(self.reply_key, "reply key", allow_empty=True))
        bool_fields = (
            "direct_to_bot", "reply_to_bot", "same_topic", "explicit_approval", "positive_continuation", "positive_quote",
            "explicit_correction", "administrator", "admin_reinforce", "admin_disable", "deleted",
            "laughter", "acknowledgement", "immediate_followup", "topic_change", "continued_activity", "silence",
        )
        if any(type(getattr(self, name)) is not bool for name in bool_fields):
            raise TypeError("feedback flags must be boolean")
        if (
            type(self.rejected_preferences) is not tuple
            or len(self.rejected_preferences) > len(USER_PREFERENCE_NAMES)
            or len(set(self.rejected_preferences)) != len(self.rejected_preferences)
            or any(type(name) is not str or name not in USER_PREFERENCE_NAMES for name in self.rejected_preferences)
        ):
            raise TypeError("invalid rejected preferences")
        if type(self.guard_reason) is not str or self.guard_reason not in _GUARD_REASONS:
            raise ValueError("invalid guard reason")
        if type(self.guard_action) is not str or self.guard_action not in _GUARD_ACTIONS:
            raise ValueError("invalid guard action")

    def __repr__(self) -> str:
        enabled_flags = sum(
            int(bool(getattr(self, name)))
            for name in (
                "direct_to_bot", "reply_to_bot", "same_topic", "explicit_approval",
                "positive_continuation", "positive_quote", "explicit_correction",
                "administrator", "admin_reinforce", "admin_disable", "deleted",
                "laughter", "acknowledgement", "immediate_followup", "topic_change",
                "continued_activity", "silence",
            )
        )
        return (
            "CanonicalFeedbackEvent("
            f"kind={self.kind.value!r}, flag_count={enabled_flags}, "
            f"rejected_preference_count={len(self.rejected_preferences)}, "
            f"guard_reason={self.guard_reason!r}, guard_action={self.guard_action!r}, "
            f"speaker_set={bool(self.speaker_key)}, reply_set={bool(self.reply_key)})"
        )


@dataclass(frozen=True, slots=True, repr=False)
class FeedbackSignal:
    kind: FeedbackSignalKind = FeedbackSignalKind.NONE
    polarity: FeedbackPolarity = FeedbackPolarity.NONE
    strength: FeedbackStrength = FeedbackStrength.NONE
    rejected_preferences: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if type(self.kind) is not FeedbackSignalKind:
            raise TypeError("feedback signal kind must be enum")
        if type(self.polarity) is not FeedbackPolarity or type(self.strength) is not FeedbackStrength:
            raise TypeError("feedback signal classes must be enums")
        if (
            type(self.rejected_preferences) is not tuple
            or len(set(self.rejected_preferences)) != len(self.rejected_preferences)
            or any(type(name) is not str or name not in USER_PREFERENCE_NAMES for name in self.rejected_preferences)
        ):
            raise TypeError("invalid signal preferences")

    def __repr__(self) -> str:
        return (
            "FeedbackSignal("
            f"kind={self.kind.value!r}, polarity={self.polarity.value!r}, "
            f"strength={self.strength.value!r}, "
            f"rejected_preference_count={len(self.rejected_preferences)})"
        )


@dataclass(frozen=True, slots=True, repr=False)
class AggregateFeedbackUpdate:
    target: FeedbackTarget
    feature_name: str
    feature_value: str = field(repr=False)
    positive_weight: float = 0.0
    negative_weight: float = 0.0
    ambiguous_weight: float = 0.0
    repair_increment: int = 0

    def __post_init__(self) -> None:
        if type(self.target) is not FeedbackTarget:
            raise TypeError("feedback target must be enum")
        allowed = FEATURE_VALUES if self.target is FeedbackTarget.GROUP else _TRACE_USER_VALUES if self.target is FeedbackTarget.USER else _SESSION_BANDS
        if type(self.feature_name) is not str or self.feature_name not in allowed:
            raise ValueError("invalid feedback feature")
        if type(self.feature_value) is not str or self.feature_value not in allowed[self.feature_name]:
            raise ValueError("invalid feedback value")
        for name in ("positive_weight", "negative_weight", "ambiguous_weight"):
            value = getattr(self, name)
            if type(value) not in {int, float} or not math.isfinite(float(value)) or not 0.0 <= float(value) <= 4.0:
                raise ValueError("invalid feedback weight")
            object.__setattr__(self, name, float(value))
        if type(self.repair_increment) is not int or self.repair_increment not in {0, 1}:
            raise ValueError("invalid repair increment")

    def __repr__(self) -> str:
        return (
            "AggregateFeedbackUpdate("
            f"target={self.target.value!r}, positive={self.positive_weight > 0}, "
            f"negative={self.negative_weight > 0}, ambiguous={self.ambiguous_weight > 0}, "
            f"repair_increment={self.repair_increment})"
        )


@dataclass(frozen=True, slots=True)
class FeedbackResult:
    status: FeedbackResultStatus
    signal: FeedbackSignalKind = FeedbackSignalKind.NONE
    update_count: int = 0
    applied_count: int = 0
    repair_streak_bucket: str = "none"

    def __post_init__(self) -> None:
        if type(self.status) is not FeedbackResultStatus or type(self.signal) is not FeedbackSignalKind:
            raise TypeError("feedback result enums required")
        if any(type(value) is not int or not 0 <= value <= 128 for value in (self.update_count, self.applied_count)):
            raise ValueError("invalid feedback result count")
        if self.repair_streak_bucket not in {"none", "one", "repeated", "high"}:
            raise ValueError("invalid repair streak bucket")


@dataclass(frozen=True, slots=True)
class FeedbackPolicy:
    pending_ttl_seconds: float = 900.0
    max_pending: int = 512
    bot_origin_window_seconds: float = 900.0
    echo_adoption_ttl_seconds: float = 86_400.0
    max_bot_origin_entries: int = 512
    echo_min_distinct_speakers: int = 2
    repair_threshold: int = 3
    ambiguous_min_distinct_speakers: int = 4
    max_feedback_count: int = 100_000

    def __post_init__(self) -> None:
        for name, minimum, maximum in (
            ("pending_ttl_seconds", 1.0, 86_400.0),
            ("bot_origin_window_seconds", 1.0, 86_400.0),
            ("echo_adoption_ttl_seconds", 60.0, 2_592_000.0),
        ):
            value = getattr(self, name)
            if type(value) not in {int, float} or not math.isfinite(float(value)):
                raise ValueError(f"invalid {name}")
            object.__setattr__(self, name, max(minimum, min(maximum, float(value))))
        for name, minimum, maximum in (
            ("max_pending", 1, 8192), ("max_bot_origin_entries", 1, 8192),
            ("echo_min_distinct_speakers", 2, 16), ("repair_threshold", 2, 16),
            ("ambiguous_min_distinct_speakers", 2, 32), ("max_feedback_count", 100, 1_000_000),
        ):
            value = getattr(self, name)
            if type(value) is not int:
                raise TypeError(f"{name} must be integer")
            object.__setattr__(self, name, max(minimum, min(maximum, value)))


def trace_user_value(name: str, value: str) -> str:
    if name == "nickname":
        return "present"
    return value

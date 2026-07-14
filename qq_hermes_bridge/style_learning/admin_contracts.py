"""Immutable content-safe contracts for style administration and preview."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import hashlib
import json
import math
import re
from typing import Final

from .contracts import FEATURE_VALUES, USER_PREFERENCE_VALUES
from .feedback_contracts import FeedbackMode
from .contracts import LearningMode


EXPORT_VERSION: Final[int] = 1
MAX_EXPORT_FEATURES: Final[int] = 64
MAX_EXPORT_USERS: Final[int] = 256
MAX_AUDIT_EVENTS: Final[int] = 256
MAX_SYNTHETIC_CHARS: Final[int] = 600
_SLOT_RE = re.compile(r"u[1-9][0-9]{0,5}")
_FIXED_VALUE_RE = re.compile(r"[a-z0-9_]{1,64}")
_PREVIEW_BRIEF_KEYS: Final[frozenset[str]] = frozenset({
    "decision", "reason", "mode", "addressee", "stance", "detail",
    "social_risk", "fact_mode", "continuity", "confidence",
})


class _ValueEnum(str, Enum):
    def __str__(self) -> str:
        return self.value


class MigrationState(_ValueEnum):
    MISSING = "missing"
    READY = "ready"
    NEEDS_RETRY = "needs_retry"
    CORRUPT = "corrupt"
    FUTURE = "future"


class AdminAction(_ValueEnum):
    SET_MODE = "set_mode"
    PIN = "pin"
    WEAKEN = "weaken"
    DISABLE = "disable"
    REINFORCE_USER = "reinforce_user"
    DISABLE_USER = "disable_user"
    RESET = "reset"
    EXPORT = "export"
    RESTORE = "restore"
    RETRY_MIGRATION = "retry_migration"
    PERSONA_REPLACE = "persona_replace"
    PERSONA_RESET = "persona_reset"


class AdminTarget(_ValueEnum):
    GROUP_MODE = "group_mode"
    USER_MODE = "user_mode"
    FEEDBACK_MODE = "feedback_mode"
    GROUP_FEATURE = "group_feature"
    USER_PREFERENCE = "user_preference"
    GROUP_AUTOMATIC = "group_automatic"
    USER_PROFILE = "user_profile"
    FEEDBACK = "feedback"
    SESSION = "session"
    ALL_LEARNED = "all_learned"
    CONFIGURATION = "configuration"
    MIGRATION = "migration"
    PERSONA = "persona"


class AdminResult(_ValueEnum):
    SUCCESS = "success"
    REJECTED = "rejected"
    NOT_FOUND = "not_found"
    CONFLICT = "conflict"
    BUSY = "busy"
    ERROR = "error"


class AuthorizationSource(_ValueEnum):
    LOCAL = "local"
    TOKEN = "token"


class ConfidenceBand(_ValueEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class FreshnessBand(_ValueEnum):
    FRESH = "fresh"
    AGING = "aging"
    STALE = "stale"
    UNKNOWN = "unknown"


class WeightBand(_ValueEnum):
    WEAK = "weak"
    NORMAL = "normal"
    STRONG = "strong"


class PersonaSizeBand(_ValueEnum):
    EMPTY = "empty"
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"


def confidence_band(value: object) -> ConfidenceBand:
    if type(value) not in {int, float} or not math.isfinite(float(value)):
        return ConfidenceBand.LOW
    number = max(0.0, min(1.0, float(value)))
    return ConfidenceBand.HIGH if number >= .75 else ConfidenceBand.MEDIUM if number >= .45 else ConfidenceBand.LOW


def freshness_band(age_seconds: object) -> FreshnessBand:
    if type(age_seconds) not in {int, float} or not math.isfinite(float(age_seconds)) or float(age_seconds) < 0:
        return FreshnessBand.UNKNOWN
    age = float(age_seconds)
    return FreshnessBand.FRESH if age <= 7 * 86400 else FreshnessBand.AGING if age <= 45 * 86400 else FreshnessBand.STALE


@dataclass(frozen=True, slots=True)
class AuditEvent:
    sequence: int
    action: AdminAction
    target: AdminTarget
    result: AdminResult
    authorization_source: AuthorizationSource
    changed: bool = False
    delta_count: int = 0
    day_bucket: int = 0

    def __post_init__(self) -> None:
        if type(self.sequence) is not int or self.sequence < 0:
            raise ValueError("invalid audit sequence")
        for name, kind in (("action", AdminAction), ("target", AdminTarget), ("result", AdminResult), ("authorization_source", AuthorizationSource)):
            if type(getattr(self, name)) is not kind:
                raise TypeError(f"invalid audit {name}")
        if type(self.changed) is not bool or type(self.delta_count) is not int or not -10000 <= self.delta_count <= 10000:
            raise ValueError("invalid audit delta")
        if type(self.day_bucket) is not int or not 0 <= self.day_bucket <= 10_000_000:
            raise ValueError("invalid audit day")

    def to_public(self) -> dict[str, object]:
        return {"sequence": self.sequence, "action": self.action.value, "target": self.target.value,
                "result": self.result.value, "authorization_source": self.authorization_source.value,
                "changed": self.changed, "delta_count": self.delta_count, "day_bucket": self.day_bucket}


@dataclass(frozen=True, slots=True, repr=False)
class FeatureAdminSummary:
    name: str
    value: str = field(repr=False)
    confidence: ConfidenceBand = ConfidenceBand.LOW
    freshness: FreshnessBand = FreshnessBand.UNKNOWN
    pinned: bool = False
    disabled: bool = False
    qualified: bool = False
    weight: WeightBand = WeightBand.NORMAL

    def __post_init__(self) -> None:
        if type(self.name) is not str or self.name not in FEATURE_VALUES:
            raise ValueError("invalid feature")
        if type(self.value) is not str or self.value not in FEATURE_VALUES[self.name]:
            raise ValueError("invalid feature value")
        for name, kind in (("confidence", ConfidenceBand), ("freshness", FreshnessBand), ("weight", WeightBand)):
            if type(getattr(self, name)) is not kind:
                raise TypeError(f"invalid feature {name}")
        if any(type(value) is not bool for value in (self.pinned, self.disabled, self.qualified)):
            raise TypeError("invalid feature flags")

    def to_public(self) -> dict[str, object]:
        return {"name": self.name, "value": self.value, "confidence": self.confidence.value,
                "freshness": self.freshness.value, "pinned": self.pinned, "disabled": self.disabled,
                "qualified": self.qualified, "weight": self.weight.value}


@dataclass(frozen=True, slots=True, repr=False)
class ExportFeature:
    name: str
    value: str = field(repr=False)
    pinned: bool = False
    disabled: bool = False
    weight: WeightBand = WeightBand.NORMAL

    def __post_init__(self) -> None:
        FeatureAdminSummary(self.name, self.value, weight=self.weight)
        if type(self.pinned) is not bool or type(self.disabled) is not bool:
            raise TypeError("invalid export flags")

    def to_public(self) -> dict[str, object]:
        return {"name": self.name, "value": self.value, "pinned": self.pinned,
                "disabled": self.disabled, "weight": self.weight.value}


@dataclass(frozen=True, slots=True, repr=False)
class ExportUserPreference:
    slot: str
    name: str
    value: str = field(repr=False)
    pinned: bool = True
    disabled: bool = False

    def __post_init__(self) -> None:
        if type(self.slot) is not str or _SLOT_RE.fullmatch(self.slot) is None:
            raise ValueError("invalid export slot")
        if type(self.name) is not str or self.name not in USER_PREFERENCE_VALUES:
            raise ValueError("invalid preference")
        if type(self.value) is not str or self.value not in USER_PREFERENCE_VALUES[self.name]:
            raise ValueError("invalid preference value")
        if type(self.pinned) is not bool or type(self.disabled) is not bool:
            raise TypeError("invalid preference flags")

    def to_public(self) -> dict[str, object]:
        return {"slot": self.slot, "name": self.name, "value": self.value,
                "pinned": self.pinned, "disabled": self.disabled}


@dataclass(frozen=True, slots=True, repr=False)
class NonContentExport:
    version: int = EXPORT_VERSION
    group_mode: LearningMode = LearningMode.OBSERVE
    user_mode: LearningMode = LearningMode.OBSERVE
    feedback_mode: FeedbackMode = FeedbackMode.OBSERVE
    features: tuple[ExportFeature, ...] = field(default=(), repr=False)
    users: tuple[ExportUserPreference, ...] = field(default=(), repr=False)
    persona_configured: bool = False
    persona_size: PersonaSizeBand = PersonaSizeBand.EMPTY
    snapshot_id: str = field(default="", repr=False)

    def __post_init__(self) -> None:
        if type(self.version) is not int or self.version != EXPORT_VERSION:
            raise ValueError("unsupported export version")
        if type(self.group_mode) is not LearningMode or type(self.user_mode) is not LearningMode or type(self.feedback_mode) is not FeedbackMode:
            raise TypeError("invalid export modes")
        if type(self.features) is not tuple or len(self.features) > MAX_EXPORT_FEATURES or any(type(item) is not ExportFeature for item in self.features):
            raise TypeError("invalid export features")
        if type(self.users) is not tuple or len(self.users) > MAX_EXPORT_USERS or any(type(item) is not ExportUserPreference for item in self.users):
            raise TypeError("invalid export users")
        feature_keys = tuple((item.name, item.value) for item in self.features)
        user_keys = tuple((item.slot, item.name) for item in self.users)
        if len(set(feature_keys)) != len(feature_keys) or len(set(user_keys)) != len(user_keys):
            raise ValueError("duplicate export item")
        if type(self.persona_configured) is not bool or type(self.persona_size) is not PersonaSizeBand:
            raise TypeError("invalid persona metadata")
        if type(self.snapshot_id) is not str or (
            self.snapshot_id
            and (
                len(self.snapshot_id) != 32
                or any(char not in "0123456789abcdef" for char in self.snapshot_id)
            )
        ):
            raise ValueError("invalid snapshot")

    def to_public(self) -> dict[str, object]:
        return {"version": self.version, "group_mode": self.group_mode.value, "user_mode": self.user_mode.value,
                "feedback_mode": self.feedback_mode.value, "features": [item.to_public() for item in self.features],
                "users": [item.to_public() for item in self.users], "persona_configured": self.persona_configured,
                "persona_size": self.persona_size.value, "snapshot_id": self.snapshot_id}

    def digest(self) -> str:
        encoded = json.dumps(self.to_public(), ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii")
        return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True, slots=True, repr=False)
class SyntheticPreviewInput:
    current_text: str = field(repr=False)
    quoted: bool = False
    reply_to_bot: bool = False
    explicit_group_address: bool = False
    searched: bool = False
    uncertain: bool = False
    proactive: bool = False
    insertion_point: bool = True
    sensitive: bool = False
    user_identifier: int | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if type(self.current_text) is not str or not self.current_text.strip() or len(self.current_text) > MAX_SYNTHETIC_CHARS or "\x00" in self.current_text:
            raise ValueError("invalid synthetic text")
        for name in ("quoted", "reply_to_bot", "explicit_group_address", "searched", "uncertain", "proactive", "insertion_point", "sensitive"):
            if type(getattr(self, name)) is not bool:
                raise TypeError("invalid synthetic flag")
        if self.searched and self.uncertain:
            raise ValueError("conflicting fact flags")
        if self.user_identifier is not None and (type(self.user_identifier) is not int or not 0 < self.user_identifier < 10**32):
            raise ValueError("invalid transient user")

    def __repr__(self) -> str:
        return f"SyntheticPreviewInput(chars={len(self.current_text)}, proactive={self.proactive}, has_user={self.user_identifier is not None})"


@dataclass(frozen=True, slots=True, repr=False)
class SyntheticPreviewResult:
    reply_brief: tuple[tuple[str, str], ...]
    group_style: tuple[tuple[str, str], ...] = field(default=(), repr=False)
    user_style: tuple[tuple[str, str], ...] = field(default=(), repr=False)
    selected_categories: tuple[str, ...] = ()
    compiler: str = "social_v2"
    profile: str = ""
    total_truncated: bool = False
    precedence_applied: bool = True
    silent: bool = False

    def __post_init__(self) -> None:
        for value, maximum in ((self.reply_brief, 10), (self.group_style, 16), (self.user_style, 8)):
            if type(value) is not tuple or len(value) > maximum or any(type(item) is not tuple or len(item) != 2 or any(type(part) is not str or len(part) > 64 for part in item) for item in value):
                raise TypeError("invalid preview fields")
        if (
            len({item[0] for item in self.reply_brief}) != len(self.reply_brief)
            or any(
                key not in _PREVIEW_BRIEF_KEYS or _FIXED_VALUE_RE.fullmatch(value) is None
                for key, value in self.reply_brief
            )
            or len({item[0] for item in self.group_style}) != len(self.group_style)
            or any(name not in FEATURE_VALUES or value not in FEATURE_VALUES[name] for name, value in self.group_style)
            or len({item[0] for item in self.user_style}) != len(self.user_style)
            or any(
                name == "nickname"
                or name not in USER_PREFERENCE_VALUES
                or value not in USER_PREFERENCE_VALUES[name]
                for name, value in self.user_style
            )
        ):
            raise ValueError("invalid preview values")
        allowed_categories = set(FEATURE_VALUES) | set(USER_PREFERENCE_VALUES) | {"session"}
        if type(self.selected_categories) is not tuple or len(self.selected_categories) > 24 or any(type(item) is not str or item not in allowed_categories for item in self.selected_categories):
            raise TypeError("invalid preview categories")
        if (
            type(self.compiler) is not str
            or self.compiler not in {"social_v2", "envelope", "legacy"}
            or type(self.profile) is not str
            or (self.profile and _FIXED_VALUE_RE.fullmatch(self.profile) is None)
        ):
            raise ValueError("invalid preview compiler")
        if any(type(value) is not bool for value in (self.total_truncated, self.precedence_applied, self.silent)):
            raise TypeError("invalid preview flags")

    def to_public(self) -> dict[str, object]:
        return {"reply_brief": dict(self.reply_brief), "group_style": dict(self.group_style),
                "user_style": dict(self.user_style), "selected_categories": list(self.selected_categories),
                "compiler": self.compiler, "profile": self.profile, "total_truncated": self.total_truncated,
                "precedence_applied": self.precedence_applied, "silent": self.silent,
                "content_hidden": True, "side_effect_free": True}


def persona_size_band(char_count: object) -> PersonaSizeBand:
    count = char_count if type(char_count) is int and char_count >= 0 else 0
    return PersonaSizeBand.EMPTY if count == 0 else PersonaSizeBand.SHORT if count <= 400 else PersonaSizeBand.MEDIUM if count <= 1600 else PersonaSizeBand.LONG


@dataclass(frozen=True, slots=True)
class PersonaSummary:
    configured: bool = False
    using_default: bool = True
    size: PersonaSizeBand = PersonaSizeBand.EMPTY

    def __post_init__(self) -> None:
        if type(self.configured) is not bool or type(self.using_default) is not bool or type(self.size) is not PersonaSizeBand:
            raise TypeError("invalid persona summary")

    def to_public(self) -> dict[str, object]:
        return {"configured": self.configured, "using_default": self.using_default,
                "size": self.size.value, "content_hidden": True}

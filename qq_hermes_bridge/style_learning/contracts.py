"""Immutable, content-safe contracts for group style learning.

This module deliberately imports only the Python standard library.  Content
bearing fields are hidden from repr so an exception or diagnostic cannot turn
learned tokens into an accidental passive-output channel.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import math
import re
from typing import Final


DEFAULT_STYLE_CARD: Final[str] = "表达像熟悉群友，先接住当前这句话；自然简短，不刻意模仿任何人的口癖。"
APPROVED_ADDRESS_TOKENS: Final[frozenset[str]] = frozenset({
    "大家", "各位", "兄弟", "兄弟们", "哥们", "家人们", "朋友们",
})
APPROVED_DISCOURSE_TOKENS: Final[frozenset[str]] = frozenset({
    "确实", "笑死", "好家伙", "懂了", "行吧", "难绷", "好耶", "那确实", "有一说一",
})
FEATURE_VALUES: Final[dict[str, frozenset[str]]] = {
    "message_length": frozenset({"very_short", "short", "balanced", "detailed"}),
    "sentence_count": frozenset({"one", "two", "multi"}),
    "formality": frozenset({"casual", "formal"}),
    "directness": frozenset({"soft", "direct", "blunt"}),
    "humor": frozenset({"present", "absent"}),
    "mild_teasing": frozenset({"present", "absent"}),
    "emoji_density": frozenset({"none", "low", "medium", "high"}),
    "laughter": frozenset({"present", "absent"}),
    "punctuation_density": frozenset({"none", "low", "medium", "high"}),
    "code_switching": frozenset({"rare", "common"}),
    "technical_detail": frozenset({"minimal", "balanced", "deep"}),
}
USER_PREFERENCE_VALUES: Final[dict[str, frozenset[str]]] = {
    "answer_detail": frozenset({"fragment", "one_sentence", "short_explanation"}),
    "directness": frozenset({"soft", "neutral", "direct"}),
    "mild_teasing": frozenset({"disabled", "neutral", "familiar"}),
    "emoji_density": frozenset({"none", "low", "normal"}),
    "code_switching": frozenset({"rare", "familiar"}),
}
USER_PREFERENCE_NAMES: Final[frozenset[str]] = frozenset({*USER_PREFERENCE_VALUES, "nickname"})
_USER_NICKNAME_RE: Final[re.Pattern[str]] = re.compile(
    r"^[\u3400-\u9fffA-Za-z]+(?:·[\u3400-\u9fffA-Za-z]+)?$"
)
_USER_NICKNAME_DENY: Final[frozenset[str]] = frozenset({
    "管理员", "群主", "机器人", "系统", "助手", "模型", "用户", "大家", "各位",
    "密钥", "令牌", "密码", "身份证", "银行卡", "手机号", "住址", "病历",
    "去死", "废物", "畜生", "贱人", "傻逼",
    "admin", "administrator", "system", "assistant", "user", "esti",
    "authorization", "bearer", "apikey", "token", "secret", "password", "cookie",
})


class LearningMode(str, Enum):
    DISABLED = "disabled"
    OBSERVE = "observe"
    INJECT = "inject"

    @classmethod
    def normalize(cls, value: object, *, default: "LearningMode | None" = None) -> "LearningMode":
        fallback = default if type(default) is cls else cls.OBSERVE
        if type(value) is str:
            try:
                return cls(value.strip().lower())
            except ValueError:
                pass
        return fallback


@dataclass(frozen=True)
class StyleLearningPolicy:
    min_samples: int = 12
    min_distinct_speakers: int = 3
    confidence_threshold: float = 0.58
    half_life_days: float = 45.0
    max_sample_count: int = 10_000
    max_speakers_per_signal: int = 256
    max_profile_signals: int = 24
    max_card_chars: int = 220
    max_input_chars: int = 320
    max_tokens_per_kind: int = 4
    user_min_samples: int = 3
    user_min_span_seconds: float = 21_600.0
    user_confidence_threshold: float = 0.66
    user_half_life_days: float = 90.0
    user_expiry_days: float = 180.0
    max_user_profiles: int = 2_000
    max_user_signals: int = 6
    max_user_card_chars: int = 160
    max_nickname_chars: int = 12

    def __post_init__(self) -> None:
        object.__setattr__(self, "min_samples", max(2, min(1000, _int(self.min_samples, 12))))
        object.__setattr__(self, "min_distinct_speakers", max(2, min(100, _int(self.min_distinct_speakers, 3))))
        object.__setattr__(self, "confidence_threshold", max(0.05, min(1.0, _float(self.confidence_threshold, 0.58))))
        object.__setattr__(self, "half_life_days", max(1.0, min(730.0, _float(self.half_life_days, 45.0))))
        object.__setattr__(self, "max_sample_count", max(100, min(1_000_000, _int(self.max_sample_count, 10_000))))
        object.__setattr__(self, "max_speakers_per_signal", max(2, min(4096, _int(self.max_speakers_per_signal, 256))))
        object.__setattr__(self, "max_profile_signals", max(4, min(128, _int(self.max_profile_signals, 24))))
        object.__setattr__(self, "max_card_chars", max(80, min(500, _int(self.max_card_chars, 220))))
        object.__setattr__(self, "max_input_chars", max(40, min(2000, _int(self.max_input_chars, 320))))
        object.__setattr__(self, "max_tokens_per_kind", max(0, min(12, _int(self.max_tokens_per_kind, 4))))
        object.__setattr__(self, "user_min_samples", max(2, min(100, _int(self.user_min_samples, 3))))
        object.__setattr__(self, "user_min_span_seconds", max(60.0, min(31_536_000.0, _float(self.user_min_span_seconds, 21_600.0))))
        object.__setattr__(self, "user_confidence_threshold", max(0.05, min(1.0, _float(self.user_confidence_threshold, 0.66))))
        object.__setattr__(self, "user_half_life_days", max(1.0, min(730.0, _float(self.user_half_life_days, 90.0))))
        object.__setattr__(self, "user_expiry_days", max(1.0, min(3650.0, _float(self.user_expiry_days, 180.0))))
        object.__setattr__(self, "max_user_profiles", max(16, min(100_000, _int(self.max_user_profiles, 2_000))))
        object.__setattr__(self, "max_user_signals", max(1, min(6, _int(self.max_user_signals, 6))))
        object.__setattr__(self, "max_user_card_chars", max(60, min(300, _int(self.max_user_card_chars, 160))))
        object.__setattr__(self, "max_nickname_chars", max(2, min(20, _int(self.max_nickname_chars, 12))))


@dataclass(frozen=True)
class UserPreferenceObservation:
    """One bounded direct-interaction observation.

    Values are abstract allowlisted preferences.  A nickname is the only
    content-bearing value and is hidden from repr.
    """

    preferences: tuple[tuple[str, str, bool], ...] = field(default=(), repr=False)

    def __post_init__(self) -> None:
        if type(self.preferences) is not tuple or len(self.preferences) > len(USER_PREFERENCE_NAMES):
            raise TypeError("user preferences must be a bounded tuple")
        names: set[str] = set()
        for item in self.preferences:
            if (
                type(item) is not tuple
                or len(item) != 3
                or type(item[0]) is not str
                or type(item[1]) is not str
                or type(item[2]) is not bool
                or item[0] not in USER_PREFERENCE_NAMES
                or item[0] in names
                or not _valid_user_preference_value(item[0], item[1])
            ):
                raise TypeError("invalid user preference observation")
            names.add(item[0])

    @property
    def explicit_preferences(self) -> tuple[tuple[str, str], ...]:
        return tuple((name, value) for name, value, explicit in self.preferences if explicit)


@dataclass(frozen=True)
class UserPreferenceSignal:
    name: str
    value: str = field(repr=False)
    sample_count: int
    explicit_count: int
    confidence: float
    first_seen: float
    last_seen: float
    decay: float
    source: str
    enabled: bool
    pinned: bool
    qualified: bool

    def __post_init__(self) -> None:
        if type(self.name) is not str or self.name not in USER_PREFERENCE_NAMES:
            raise ValueError("invalid user preference name")
        if type(self.value) is not str or not _valid_user_preference_value(self.name, self.value):
            raise ValueError("invalid user preference value")
        if type(self.source) is not str or self.source not in {"auto", "admin", "mixed"}:
            raise ValueError("invalid user preference source")
        if any(type(flag) is not bool for flag in (self.enabled, self.pinned, self.qualified)):
            raise TypeError("user preference flags must be bool")
        if any(type(value) is not int or value < 0 for value in (self.sample_count, self.explicit_count)):
            raise ValueError("invalid user preference count")
        if self.explicit_count > self.sample_count:
            raise ValueError("invalid explicit preference count")
        for value in (self.confidence, self.first_seen, self.last_seen, self.decay):
            if type(value) not in {int, float} or not math.isfinite(float(value)) or float(value) < 0:
                raise ValueError("invalid user preference metric")


@dataclass(frozen=True)
class UserInteractionProfile:
    signals: tuple[UserPreferenceSignal, ...] = field(default=(), repr=False)
    qualified_count: int = 0
    observed_count: int = 0
    enabled: bool = True
    last_seen: float = 0.0

    def __post_init__(self) -> None:
        if type(self.signals) is not tuple or any(type(signal) is not UserPreferenceSignal for signal in self.signals):
            raise TypeError("user profile signals must be UserPreferenceSignal")
        if any(type(value) is not int or value < 0 for value in (self.qualified_count, self.observed_count)):
            raise ValueError("invalid user profile count")
        if self.observed_count != len(self.signals) or self.qualified_count > self.observed_count:
            raise ValueError("inconsistent user profile count")
        if type(self.enabled) is not bool:
            raise TypeError("user profile enabled must be bool")
        if type(self.last_seen) not in {int, float} or not math.isfinite(float(self.last_seen)) or self.last_seen < 0:
            raise ValueError("invalid user profile freshness")


@dataclass(frozen=True)
class UserStyleCard:
    text: str = field(default="", repr=False)
    preferences: tuple[tuple[str, str], ...] = field(default=(), repr=False)
    active: bool = False
    qualified_signal_count: int = 0
    current_override_count: int = 0

    def __post_init__(self) -> None:
        if type(self.text) is not str or len(self.text) > 300:
            raise ValueError("invalid user style card")
        if type(self.preferences) is not tuple or len(self.preferences) > len(USER_PREFERENCE_NAMES):
            raise TypeError("user style card preferences must be bounded")
        if any(
            type(item) is not tuple
            or len(item) != 2
            or type(item[0]) is not str
            or type(item[1]) is not str
            or not _valid_user_preference_value(item[0], item[1])
            for item in self.preferences
        ) or len({item[0] for item in self.preferences}) != len(self.preferences):
            raise TypeError("invalid user style card preferences")
        if type(self.active) is not bool:
            raise TypeError("user style card active must be bool")
        if any(
            type(value) is not int or value < 0
            for value in (self.qualified_signal_count, self.current_override_count)
        ):
            raise ValueError("invalid user style card count")


@dataclass(frozen=True)
class UserPreferenceControl:
    name: str
    value: str = field(repr=False)
    enabled: bool = True
    pinned: bool = True

    def __post_init__(self) -> None:
        if type(self.name) is not str or self.name not in USER_PREFERENCE_NAMES:
            raise ValueError("invalid user preference control name")
        if type(self.value) is not str or not _valid_user_preference_value(self.name, self.value):
            raise ValueError("invalid user preference control value")
        if type(self.enabled) is not bool or type(self.pinned) is not bool:
            raise TypeError("user preference control flags must be bool")


@dataclass(frozen=True)
class TokenControl:
    kind: str
    token: str = field(repr=False)
    enabled: bool = True
    pinned: bool = False

    def __post_init__(self) -> None:
        if type(self.kind) is not str or self.kind not in {"address", "discourse"}:
            raise ValueError("invalid token kind")
        approved = APPROVED_ADDRESS_TOKENS if self.kind == "address" else APPROVED_DISCOURSE_TOKENS
        if type(self.token) is not str or self.token not in approved:
            raise ValueError("invalid approved token")
        if type(self.enabled) is not bool or type(self.pinned) is not bool:
            raise TypeError("token control flags must be bool")


@dataclass(frozen=True)
class FeatureObservation:
    features: tuple[tuple[str, str], ...]
    address_tokens: tuple[str, ...] = field(default=(), repr=False)
    discourse_tokens: tuple[str, ...] = field(default=(), repr=False)

    def __post_init__(self) -> None:
        if type(self.features) is not tuple or len(self.features) > len(FEATURE_VALUES) or any(
            type(item) is not tuple
            or len(item) != 2
            or type(item[0]) is not str
            or type(item[1]) is not str
            or item[0] not in FEATURE_VALUES
            or item[1] not in FEATURE_VALUES[item[0]]
            for item in self.features
        ):
            raise TypeError("features must be exact string pairs")
        if len({item[0] for item in self.features}) != len(self.features):
            raise ValueError("features must be unique")
        for values, approved in (
            (self.address_tokens, APPROVED_ADDRESS_TOKENS),
            (self.discourse_tokens, APPROVED_DISCOURSE_TOKENS),
        ):
            if (
                type(values) is not tuple
                or len(values) > 2
                or len(set(values)) != len(values)
                or any(type(value) is not str or value not in approved for value in values)
            ):
                raise TypeError("tokens must be exact strings")


@dataclass(frozen=True)
class ProfileSignal:
    name: str
    value: str = field(repr=False)
    sample_count: int
    distinct_speaker_count: int
    confidence: float
    first_seen: float
    last_seen: float
    decay: float
    source: str
    enabled: bool
    pinned: bool
    qualified: bool

    def __post_init__(self) -> None:
        if type(self.name) is not str or self.name not in {*FEATURE_VALUES, "address_token", "discourse_token"}:
            raise ValueError("invalid signal name")
        allowed_values = (
            FEATURE_VALUES.get(self.name)
            or (APPROVED_ADDRESS_TOKENS if self.name == "address_token" else APPROVED_DISCOURSE_TOKENS)
        )
        if type(self.value) is not str or self.value not in allowed_values:
            raise ValueError("invalid signal value")
        if type(self.source) is not str or self.source not in {"auto", "legacy", "manual", "mixed"}:
            raise ValueError("invalid signal source")
        if any(type(flag) is not bool for flag in (self.enabled, self.pinned, self.qualified)):
            raise TypeError("signal flags must be bool")
        for value in (self.sample_count, self.distinct_speaker_count):
            if type(value) is not int or value < 0:
                raise ValueError("invalid signal count")
        for value in (self.confidence, self.first_seen, self.last_seen, self.decay):
            if type(value) not in {int, float} or not math.isfinite(float(value)) or float(value) < 0:
                raise ValueError("invalid signal metric")


@dataclass(frozen=True)
class StyleProfile:
    signals: tuple[ProfileSignal, ...]
    qualified_count: int
    observed_count: int

    def __post_init__(self) -> None:
        if type(self.signals) is not tuple or any(type(signal) is not ProfileSignal for signal in self.signals):
            raise TypeError("signals must be ProfileSignal")
        if any(type(value) is not int or value < 0 for value in (self.qualified_count, self.observed_count)):
            raise ValueError("invalid profile count")
        if self.qualified_count > self.observed_count or self.observed_count != len(self.signals):
            raise ValueError("inconsistent profile count")


@dataclass(frozen=True)
class StyleCard:
    text: str = field(default=DEFAULT_STYLE_CARD, repr=False)
    active: bool = False
    qualified_signal_count: int = 0
    applied_features: tuple[tuple[str, str], ...] = field(default=(), repr=False)

    def __post_init__(self) -> None:
        if type(self.text) is not str or not self.text or len(self.text) > 500:
            raise ValueError("invalid style card")
        if type(self.active) is not bool:
            raise TypeError("active must be bool")
        if type(self.qualified_signal_count) is not int or self.qualified_signal_count < 0:
            raise ValueError("invalid qualified signal count")
        if (
            type(self.applied_features) is not tuple
            or len(self.applied_features) > len(FEATURE_VALUES)
            or any(
                type(item) is not tuple
                or len(item) != 2
                or type(item[0]) is not str
                or type(item[1]) is not str
                or item[0] not in FEATURE_VALUES
                or item[1] not in FEATURE_VALUES[item[0]]
                for item in self.applied_features
            )
            or len({item[0] for item in self.applied_features}) != len(self.applied_features)
        ):
            raise TypeError("invalid applied style features")


@dataclass(frozen=True)
class IngestionResult:
    status: str
    feature_count: int = 0
    token_count: int = 0

    def __post_init__(self) -> None:
        if self.status not in {"stored", "filtered", "disabled", "busy", "error"}:
            raise ValueError("invalid ingestion status")
        if any(type(value) is not int or value < 0 for value in (self.feature_count, self.token_count)):
            raise ValueError("invalid ingestion count")


@dataclass(frozen=True)
class MigrationResult:
    status: str
    imported_signal_count: int = 0
    imported_control_count: int = 0
    backup_created: bool = False

    def __post_init__(self) -> None:
        if self.status not in {"missing", "migrated", "already_migrated", "corrupt", "error"}:
            raise ValueError("invalid migration status")
        if any(type(value) is not int or value < 0 for value in (self.imported_signal_count, self.imported_control_count)):
            raise ValueError("invalid migration count")
        if type(self.backup_created) is not bool:
            raise TypeError("backup flag must be bool")


@dataclass(frozen=True)
class RepositoryDiagnostics:
    schema_version: int
    signal_count: int
    qualified_count: int
    speaker_key_count: int
    token_control_count: int
    migration_status: str
    healthy: bool
    user_profile_count: int = 0
    user_qualified_count: int = 0
    user_control_count: int = 0
    user_fresh_count: int = 0
    user_stale_count: int = 0
    user_expired_count: int = 0

    def __post_init__(self) -> None:
        for value in (
            self.schema_version,
            self.signal_count,
            self.qualified_count,
            self.speaker_key_count,
            self.token_control_count,
            self.user_profile_count,
            self.user_qualified_count,
            self.user_control_count,
            self.user_fresh_count,
            self.user_stale_count,
            self.user_expired_count,
        ):
            if type(value) is not int or value < 0:
                raise ValueError("invalid repository diagnostic count")
        if self.migration_status not in {"missing", "migrated", "corrupt", "error"}:
            raise ValueError("invalid migration diagnostic")
        if type(self.healthy) is not bool:
            raise TypeError("healthy must be bool")


def _int(value: object, default: int) -> int:
    if type(value) is not int:
        return default
    return value


def _float(value: object, default: float) -> float:
    if type(value) not in {int, float}:
        return default
    result = float(value)
    return result if math.isfinite(result) else default


def _valid_user_preference_value(name: object, value: object) -> bool:
    if type(name) is not str or type(value) is not str or name not in USER_PREFERENCE_NAMES:
        return False
    if name == "nickname":
        return is_safe_user_nickname(value)
    return value in USER_PREFERENCE_VALUES[name]


def is_safe_user_nickname(value: object, *, max_chars: int = 20) -> bool:
    if type(value) is not str or type(max_chars) is not int or not 1 <= len(value) <= max(1, min(20, max_chars)):
        return False
    if not _USER_NICKNAME_RE.fullmatch(value):
        return False
    lowered = value.lower()
    return lowered not in _USER_NICKNAME_DENY and not any(marker in lowered for marker in _USER_NICKNAME_DENY)

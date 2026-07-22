"""Pure bounded contracts for proactive participation research.

This module owns candidate eligibility and the A0-A5 structured feature
snapshot. It never imports runtime, storage, providers, model transports,
OneBot, QQ, or private configuration.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from enum import Enum

from . import conversation_state, matching, proactive


MAX_WINDOW_TURNS = 16
MAX_TURN_TEXT_CHARS = 300
MAX_SPEAKER_KEY_CHARS = 64
MAX_CANDIDATE_AGE_SECONDS = 600.0
MAX_BOT_GAP_SECONDS = 86_400.0

HELP_PHRASES = ("求助", "帮忙", "救一下", "怎么办", "怎么弄", "谁能", "有人会")
SEARCH_PHRASES = ("搜一下", "查一下", "查查", "最新", "今天", "现在", "刚刚")
GROUP_ADDRESS_PHRASES = ("大家", "你们", "群里", "有没有人", "有人知道")
GENERIC_GROUP_QUESTION_PHRASES = ("吗", "?", "？", "哪一步", "下一步", "应该先", "有人熟", "谁熟")
COMPANION_CONTEXT_PHRASES = ("累", "疲惫", "辛苦", "顶不住", "麻了", "够呛")


class _ValueEnum(str, Enum):
    def __str__(self) -> str:
        return self.value


class CandidateEligibility(_ValueEnum):
    ELIGIBLE = "eligible"
    DISALLOWED_GROUP = "disallowed_group"
    DUPLICATE = "duplicate"
    SYSTEM_EVENT = "system_event"
    BOT_SENDER = "bot_sender"
    COMMAND = "command"
    DIRECT_REQUEST = "direct_request"
    HARD_BLOCK = "hard_block"


class MediaKind(_ValueEnum):
    TEXT = "text"
    IMAGE = "image"
    MIXED = "mixed"
    OTHER = "other"


class LengthBucket(_ValueEnum):
    EMPTY = "empty"
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"


class TimeBucket(_ValueEnum):
    NONE = "none"
    IMMEDIATE = "immediate"
    RECENT = "recent"
    WARM = "warm"
    OLD = "old"
    STALE = "stale"


class AddresseeConfidence(_ValueEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class SocialRole(_ValueEnum):
    HELPER = "helper"
    BANTER_PEER = "banter_peer"
    COMPANION = "companion"
    OBSERVER = "observer"
    UNCLEAR = "unclear"


class AblationArm(_ValueEnum):
    B0_ALWAYS_SILENT = "b0_always_silent"
    B1_ALWAYS_SPEAK = "b1_always_speak"
    B2_CURRENT_HEURISTIC = "b2_current_heuristic"
    A0_CURRENT_MESSAGE = "a0_current_message"
    A1_RECENT_SIGNALS = "a1_recent_signals"
    A2_TURN_TAKING = "a2_turn_taking"
    A3_ADDRESSING = "a3_addressing"
    A4_AGENT_STATE = "a4_agent_state"
    A5_SOCIAL_ROLE = "a5_social_role"


class ParticipationReason(_ValueEnum):
    ALWAYS_SILENT = "always_silent"
    ALWAYS_SPEAK = "always_speak"
    HEURISTIC_THRESHOLD = "heuristic_threshold"
    HEURISTIC_LOW = "heuristic_low"
    DIRECT_PENDING = "direct_pending"
    COOLDOWN = "cooldown"
    STALE = "stale"
    RECENT_BOT_PARTICIPATION = "recent_bot_participation"
    RECENT_BOT_REJECTION = "recent_bot_rejection"
    ROLE_OBSERVER = "role_observer"
    SENSITIVE_CONTEXT = "sensitive_context"
    HOSTILE_CONTEXT = "hostile_context"
    HIGH_INTERRUPTION = "high_interruption"
    AMBIGUOUS = "ambiguous"
    LOW_UTILITY = "low_utility"
    UTILITY_THRESHOLD = "utility_threshold"


def _require_bool(value: object, field_name: str) -> None:
    if type(value) is not bool:
        raise TypeError(f"{field_name} must be boolean")


def _require_enum(value: object, enum_type: type[_ValueEnum], field_name: str) -> None:
    if type(value) is not enum_type:
        raise TypeError(f"{field_name} must use its declared enum")


def _finite_number(
    value: object,
    field_name: str,
    *,
    minimum: float = 0.0,
    maximum: float,
) -> float:
    if type(value) not in {int, float}:
        raise TypeError(f"{field_name} must be numeric")
    number = float(value)
    if not math.isfinite(number) or not minimum <= number <= maximum:
        raise ValueError(f"invalid {field_name}")
    return number


def _bounded_int(value: object, field_name: str, maximum: int) -> None:
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f"invalid {field_name}")


def _ratio(value: object, field_name: str) -> float:
    number = _finite_number(value, field_name, maximum=1.0)
    return round(number, 4)


@dataclass(frozen=True, slots=True)
class EligibilityInput:
    allowed_group: bool = True
    duplicate: bool = False
    system_event: bool = False
    bot_sender: bool = False
    command: bool = False
    direct_request: bool = False
    hard_block: bool = False

    def __post_init__(self) -> None:
        for name in self.__dataclass_fields__:
            _require_bool(getattr(self, name), name)


def candidate_eligibility(value: EligibilityInput) -> CandidateEligibility:
    """Return one stable exclusion reason using routing-order precedence."""
    if type(value) is not EligibilityInput:
        raise TypeError("eligibility input must be typed")
    if not value.allowed_group:
        return CandidateEligibility.DISALLOWED_GROUP
    if value.duplicate:
        return CandidateEligibility.DUPLICATE
    if value.system_event:
        return CandidateEligibility.SYSTEM_EVENT
    if value.bot_sender:
        return CandidateEligibility.BOT_SENDER
    if value.command:
        return CandidateEligibility.COMMAND
    if value.direct_request:
        return CandidateEligibility.DIRECT_REQUEST
    if value.hard_block:
        return CandidateEligibility.HARD_BLOCK
    return CandidateEligibility.ELIGIBLE


@dataclass(frozen=True, slots=True, repr=False)
class ParticipationTurn:
    speaker_key: str = field(repr=False)
    text: str = field(repr=False)
    observed_at: float = field(repr=False)
    is_bot: bool = False

    def __post_init__(self) -> None:
        if (
            type(self.speaker_key) is not str
            or not self.speaker_key
            or len(self.speaker_key) > MAX_SPEAKER_KEY_CHARS
            or any(ord(ch) < 33 or ord(ch) == 127 for ch in self.speaker_key)
        ):
            raise ValueError("invalid speaker key")
        if (
            type(self.text) is not str
            or len(self.text) > MAX_TURN_TEXT_CHARS
            or any((ord(ch) < 32 and ch not in "\t\n\r") or ord(ch) == 127 for ch in self.text)
        ):
            raise ValueError("invalid turn text")
        object.__setattr__(
            self,
            "observed_at",
            _finite_number(self.observed_at, "observation time", maximum=10_000_000_000.0),
        )
        _require_bool(self.is_bot, "bot turn")

    def __repr__(self) -> str:
        return (
            "ParticipationTurn("
            f"text_chars={len(self.text)}, is_bot={self.is_bot}, "
            f"has_speaker={bool(self.speaker_key)})"
        )


def _safe_recent(value: object) -> tuple[ParticipationTurn, ...]:
    if type(value) not in {tuple, list}:
        raise TypeError("recent turns must be a tuple or list")
    if len(value) > MAX_WINDOW_TURNS - 1:
        raise ValueError("too many recent turns")
    copied = tuple(value)
    if not all(type(item) is ParticipationTurn for item in copied):
        raise TypeError("recent turns contain invalid values")
    return copied


@dataclass(frozen=True, slots=True, repr=False)
class CandidateInput:
    current: ParticipationTurn
    recent: tuple[ParticipationTurn, ...] = ()
    media_kind: MediaKind = MediaKind.TEXT
    quote_present: bool = False
    explicit_group_address: bool = False
    callback_signal: bool = False
    sensitive_context: bool = False
    candidate_age_seconds: float = field(default=0.0, repr=False)
    seconds_since_bot_reply: float | None = field(default=None, repr=False)
    cooldown_active: bool = False
    direct_pending: bool = False
    same_topic_bot_response: bool = False
    recent_bot_rejection: bool = False

    def __post_init__(self) -> None:
        if type(self.current) is not ParticipationTurn:
            raise TypeError("current turn must be typed")
        object.__setattr__(self, "recent", _safe_recent(self.recent))
        _require_enum(self.media_kind, MediaKind, "media kind")
        for name in (
            "quote_present",
            "explicit_group_address",
            "callback_signal",
            "sensitive_context",
            "cooldown_active",
            "direct_pending",
            "same_topic_bot_response",
            "recent_bot_rejection",
        ):
            _require_bool(getattr(self, name), name)
        object.__setattr__(
            self,
            "candidate_age_seconds",
            _finite_number(
                self.candidate_age_seconds,
                "candidate age",
                maximum=MAX_CANDIDATE_AGE_SECONDS,
            ),
        )
        if self.seconds_since_bot_reply is not None:
            object.__setattr__(
                self,
                "seconds_since_bot_reply",
                _finite_number(
                    self.seconds_since_bot_reply,
                    "bot reply gap",
                    maximum=MAX_BOT_GAP_SECONDS,
                ),
            )
        previous = -1.0
        for turn in (*self.recent, self.current):
            if turn.observed_at < previous:
                raise ValueError("turn times must be nondecreasing")
            previous = turn.observed_at

    def __repr__(self) -> str:
        return (
            "CandidateInput("
            f"recent_count={len(self.recent)}, media_kind={self.media_kind.value!r}, "
            f"quote_present={self.quote_present}, "
            f"explicit_group_address={self.explicit_group_address}, "
            f"sensitive_context={self.sensitive_context}, "
            f"has_bot_gap={self.seconds_since_bot_reply is not None})"
        )


@dataclass(frozen=True, slots=True)
class MessageFeatures:
    question: bool
    open_question: bool
    opinion_request: bool
    help_request: bool
    factual_question: bool
    search_question: bool
    joke: bool
    vent: bool
    hostile: bool
    sensitive: bool
    length: LengthBucket
    media_kind: MediaKind

    def __post_init__(self) -> None:
        for name in (
            "question",
            "open_question",
            "opinion_request",
            "help_request",
            "factual_question",
            "search_question",
            "joke",
            "vent",
            "hostile",
            "sensitive",
        ):
            _require_bool(getattr(self, name), name)
        _require_enum(self.length, LengthBucket, "message length")
        _require_enum(self.media_kind, MediaKind, "media kind")


@dataclass(frozen=True, slots=True)
class RecentSignalFeatures:
    recent_turn_count: int
    recent_question_count: int
    recent_joke_count: int
    recent_vent_count: int
    shared_reaction_speaker_count: int
    topic_continuity: bool

    def __post_init__(self) -> None:
        for name in (
            "recent_turn_count",
            "recent_question_count",
            "recent_joke_count",
            "recent_vent_count",
            "shared_reaction_speaker_count",
        ):
            _bounded_int(getattr(self, name), name, MAX_WINDOW_TURNS)
        _require_bool(self.topic_continuity, "topic continuity")


@dataclass(frozen=True, slots=True)
class TurnTakingFeatures:
    message_count: int
    active_speaker_count: int
    dominant_speaker_share: float
    max_same_speaker_run: int
    current_sender_run: int
    turn_alternation_rate: float
    reciprocal_dyad_strength: float
    closed_dyad: bool

    def __post_init__(self) -> None:
        for name in (
            "message_count",
            "active_speaker_count",
            "max_same_speaker_run",
            "current_sender_run",
        ):
            _bounded_int(getattr(self, name), name, MAX_WINDOW_TURNS)
        object.__setattr__(
            self,
            "dominant_speaker_share",
            _ratio(self.dominant_speaker_share, "dominant speaker share"),
        )
        object.__setattr__(
            self,
            "turn_alternation_rate",
            _ratio(self.turn_alternation_rate, "turn alternation rate"),
        )
        object.__setattr__(
            self,
            "reciprocal_dyad_strength",
            _ratio(self.reciprocal_dyad_strength, "reciprocal dyad strength"),
        )
        _require_bool(self.closed_dyad, "closed dyad")


@dataclass(frozen=True, slots=True)
class AddressingFeatures:
    quote_present: bool
    explicit_group_address: bool
    addressee: conversation_state.Addressee
    confidence: AddresseeConfidence
    continuity: conversation_state.Continuity
    short_followup: bool
    correction: bool
    callback: bool

    def __post_init__(self) -> None:
        for name in (
            "quote_present",
            "explicit_group_address",
            "short_followup",
            "correction",
            "callback",
        ):
            _require_bool(getattr(self, name), name)
        if type(self.addressee) is not conversation_state.Addressee:
            raise TypeError("addressee must use the shared enum")
        _require_enum(self.confidence, AddresseeConfidence, "addressee confidence")
        if type(self.continuity) is not conversation_state.Continuity:
            raise TypeError("continuity must use the shared enum")


@dataclass(frozen=True, slots=True)
class AgentStateFeatures:
    recent_bot_turn_count: int
    seconds_since_bot_reply: TimeBucket
    cooldown_active: bool
    direct_pending: bool
    candidate_age: TimeBucket
    same_topic_bot_response: bool
    recent_bot_rejection: bool

    def __post_init__(self) -> None:
        _bounded_int(self.recent_bot_turn_count, "recent bot turn count", MAX_WINDOW_TURNS)
        _require_enum(self.seconds_since_bot_reply, TimeBucket, "bot reply gap")
        _require_enum(self.candidate_age, TimeBucket, "candidate age")
        for name in (
            "cooldown_active",
            "direct_pending",
            "same_topic_bot_response",
            "recent_bot_rejection",
        ):
            _require_bool(getattr(self, name), name)


@dataclass(frozen=True, slots=True)
class SocialRoleFeatures:
    role: SocialRole
    open_to_group: bool
    multiparty_support: bool
    observer_pressure: bool
    generic_group_question: bool
    companion_context: bool

    def __post_init__(self) -> None:
        _require_enum(self.role, SocialRole, "social role")
        for name in (
            "open_to_group",
            "multiparty_support",
            "observer_pressure",
            "generic_group_question",
            "companion_context",
        ):
            _require_bool(getattr(self, name), name)


@dataclass(frozen=True, slots=True)
class ParticipationSnapshot:
    message: MessageFeatures
    recent: RecentSignalFeatures
    turn_taking: TurnTakingFeatures
    addressing: AddressingFeatures
    agent: AgentStateFeatures
    social_role: SocialRoleFeatures

    def __post_init__(self) -> None:
        for name, expected in (
            ("message", MessageFeatures),
            ("recent", RecentSignalFeatures),
            ("turn_taking", TurnTakingFeatures),
            ("addressing", AddressingFeatures),
            ("agent", AgentStateFeatures),
            ("social_role", SocialRoleFeatures),
        ):
            if type(getattr(self, name)) is not expected:
                raise TypeError(f"{name} must use its typed feature group")


def _safe_keywords(value: object, field_name: str) -> tuple[str, ...]:
    if type(value) not in {tuple, list} or len(value) > 32:
        raise TypeError(f"{field_name} must be a bounded tuple or list")
    copied = tuple(value)
    if any(
        type(item) is not str
        or not item.strip()
        or len(item) > 32
        or any((ord(ch) < 32) or ord(ch) == 127 for ch in item)
        for item in copied
    ):
        raise ValueError(f"invalid {field_name}")
    return copied


@dataclass(frozen=True, slots=True, repr=False)
class FrozenHeuristicConfig:
    threshold: float = 70.0
    window_seconds: float = 20.0
    queue_max_age_seconds: float = 45.0
    topic_keywords: tuple[str, ...] = field(default=(), repr=False)
    light_keywords: tuple[str, ...] = field(default=(), repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "threshold",
            _finite_number(self.threshold, "heuristic threshold", maximum=100.0),
        )
        object.__setattr__(
            self,
            "window_seconds",
            _finite_number(self.window_seconds, "heuristic window", minimum=1.0, maximum=600.0),
        )
        object.__setattr__(
            self,
            "queue_max_age_seconds",
            _finite_number(self.queue_max_age_seconds, "queue maximum age", minimum=1.0, maximum=600.0),
        )
        object.__setattr__(self, "topic_keywords", _safe_keywords(self.topic_keywords, "topic keywords"))
        object.__setattr__(self, "light_keywords", _safe_keywords(self.light_keywords, "light keywords"))

    def __repr__(self) -> str:
        return (
            "FrozenHeuristicConfig("
            f"threshold={self.threshold}, window_seconds={self.window_seconds}, "
            f"queue_max_age_seconds={self.queue_max_age_seconds}, "
            f"topic_keyword_count={len(self.topic_keywords)}, "
            f"light_keyword_count={len(self.light_keywords)})"
        )


@dataclass(frozen=True, slots=True)
class RiskPolicyConfig:
    threshold: float = 28.0

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "threshold",
            _finite_number(self.threshold, "risk policy threshold", maximum=100.0),
        )


@dataclass(frozen=True, slots=True)
class SocialRolePolicyConfig:
    apply_role: bool = True
    apply_recent_rejection: bool = True

    def __post_init__(self) -> None:
        for name in ("apply_role", "apply_recent_rejection"):
            _require_bool(getattr(self, name), name)


@dataclass(frozen=True, slots=True)
class SocialRoleResolverConfig:
    """Select legacy or bounded implicit-public-floor role resolution."""

    implicit_public_floor: bool = False

    def __post_init__(self) -> None:
        _require_bool(self.implicit_public_floor, "implicit_public_floor")


@dataclass(frozen=True, slots=True)
class ParticipationDecision:
    arm: AblationArm
    speak: bool
    reason: ParticipationReason
    helpful_score: float
    interruption_penalty: float
    ambiguity_penalty: float
    cost_penalty: float
    utility: float
    threshold: float
    reply_act: conversation_state.ReplyMode
    addressee: conversation_state.Addressee

    def __post_init__(self) -> None:
        _require_enum(self.arm, AblationArm, "ablation arm")
        _require_bool(self.speak, "speak decision")
        _require_enum(self.reason, ParticipationReason, "participation reason")
        for name in (
            "helpful_score",
            "interruption_penalty",
            "ambiguity_penalty",
            "cost_penalty",
        ):
            object.__setattr__(
                self,
                name,
                round(_finite_number(getattr(self, name), name, maximum=200.0), 3),
            )
        utility = self.utility
        if type(utility) not in {int, float} or not math.isfinite(float(utility)) or not -400.0 <= float(utility) <= 200.0:
            raise ValueError("invalid utility")
        object.__setattr__(self, "utility", round(float(utility), 3))
        object.__setattr__(
            self,
            "threshold",
            round(_finite_number(self.threshold, "decision threshold", maximum=100.0), 3),
        )
        if type(self.reply_act) is not conversation_state.ReplyMode:
            raise TypeError("reply act must use the shared enum")
        if type(self.addressee) is not conversation_state.Addressee:
            raise TypeError("addressee must use the shared enum")


def _length_bucket(text: str) -> LengthBucket:
    length = len(re.sub(r"\s+", "", text)) if text else 0
    if length == 0:
        return LengthBucket.EMPTY
    if length <= 12:
        return LengthBucket.SHORT
    if length <= 60:
        return LengthBucket.MEDIUM
    return LengthBucket.LONG


def _time_bucket(value: float | None, *, candidate: bool = False) -> TimeBucket:
    if value is None:
        return TimeBucket.NONE
    if value <= (5.0 if candidate else 30.0):
        return TimeBucket.IMMEDIATE
    if value <= (15.0 if candidate else 120.0):
        return TimeBucket.RECENT
    if value <= (45.0 if candidate else 600.0):
        return TimeBucket.WARM
    if value <= (120.0 if candidate else 3600.0):
        return TimeBucket.OLD
    return TimeBucket.STALE


def _message_features(value: CandidateInput) -> tuple[MessageFeatures, conversation_state.TurnSignals]:
    text = value.current.text
    signals = conversation_state.classify_turn_signals(
        text,
        is_sensitive=value.sensitive_context,
    )
    open_question = matching.contains_any_phrase(text, proactive.OPEN_QUESTION_PHRASES)
    opinion = matching.contains_any_phrase(text, proactive.OPINION_PROMPT_PHRASES)
    help_request = matching.contains_any_phrase(text, HELP_PHRASES)
    search_question = bool(signals.is_question and matching.contains_any_phrase(text, SEARCH_PHRASES))
    return MessageFeatures(
        question=signals.is_question,
        open_question=open_question,
        opinion_request=opinion,
        help_request=help_request,
        factual_question=signals.is_factual,
        search_question=search_question,
        joke=signals.is_joke,
        vent=signals.is_vent,
        hostile=signals.is_hostile,
        sensitive=signals.is_sensitive,
        length=_length_bucket(text),
        media_kind=value.media_kind,
    ), signals


def _recent_features(
    value: CandidateInput,
    current_signals: conversation_state.TurnSignals,
) -> RecentSignalFeatures:
    typed = tuple(
        (turn, conversation_state.classify_turn_signals(turn.text, is_bot_turn=turn.is_bot))
        for turn in value.recent
    )
    human = tuple((turn, signals) for turn, signals in typed if not turn.is_bot)
    joke_speakers = {turn.speaker_key for turn, signals in human if signals.is_joke}
    recent_topics = {signals.topic for _turn, signals in human[-4:]}
    return RecentSignalFeatures(
        recent_turn_count=len(value.recent),
        recent_question_count=sum(1 for _turn, signals in human if signals.is_question),
        recent_joke_count=sum(1 for _turn, signals in human if signals.is_joke),
        recent_vent_count=sum(1 for _turn, signals in human if signals.is_vent),
        shared_reaction_speaker_count=len(joke_speakers),
        topic_continuity=current_signals.topic in recent_topics,
    )


def _runs(speakers: tuple[str, ...]) -> tuple[int, int]:
    longest = 0
    current = 0
    previous = ""
    for speaker in speakers:
        if speaker == previous:
            current += 1
        else:
            previous = speaker
            current = 1
        longest = max(longest, current)
    tail = 0
    if speakers:
        target = speakers[-1]
        for speaker in reversed(speakers):
            if speaker != target:
                break
            tail += 1
    return longest, tail


def _turn_taking_features(value: CandidateInput) -> TurnTakingFeatures:
    humans = tuple(turn for turn in (*value.recent, value.current) if not turn.is_bot)
    speakers = tuple(turn.speaker_key for turn in humans)
    counts = Counter(speakers)
    count = len(speakers)
    transitions = tuple(zip(speakers, speakers[1:]))
    changed = sum(1 for left, right in transitions if left != right)
    alternation = changed / len(transitions) if transitions else 0.0
    pair_counts: Counter[tuple[str, str]] = Counter(
        tuple(sorted((left, right)))
        for left, right in transitions
        if left != right
    )
    reciprocal = max(pair_counts.values()) / len(transitions) if pair_counts and transitions else 0.0
    longest, tail = _runs(speakers)
    dominant = max(counts.values()) / count if counts and count else 0.0
    closed_dyad = bool(
        count >= 4
        and len(counts) == 2
        and alternation >= 0.66
        and reciprocal >= 0.66
    )
    return TurnTakingFeatures(
        message_count=count,
        active_speaker_count=len(counts),
        dominant_speaker_share=dominant,
        max_same_speaker_run=longest,
        current_sender_run=tail,
        turn_alternation_rate=alternation,
        reciprocal_dyad_strength=reciprocal,
        closed_dyad=closed_dyad,
    )


def _addressing_features(
    value: CandidateInput,
    message: MessageFeatures,
    current_signals: conversation_state.TurnSignals,
    recent: RecentSignalFeatures,
    turn_taking: TurnTakingFeatures,
) -> AddressingFeatures:
    explicit_group = value.explicit_group_address or matching.contains_any_phrase(
        value.current.text,
        GROUP_ADDRESS_PHRASES,
    )
    if explicit_group:
        addressee = conversation_state.Addressee.GROUP
        confidence = AddresseeConfidence.HIGH
    elif value.quote_present:
        addressee = conversation_state.Addressee.QUOTED_SENDER
        confidence = AddresseeConfidence.HIGH
    elif turn_taking.active_speaker_count >= 3 and (
        message.question or message.opinion_request or message.joke
    ):
        addressee = conversation_state.Addressee.GROUP
        confidence = AddresseeConfidence.MEDIUM
    else:
        addressee = conversation_state.Addressee.UNKNOWN
        confidence = AddresseeConfidence.LOW
    if current_signals.is_correction:
        continuity = conversation_state.Continuity.CORRECTION
    elif value.callback_signal:
        continuity = conversation_state.Continuity.CALLBACK
    elif recent.topic_continuity or (current_signals.is_short_followup and bool(value.recent)):
        continuity = conversation_state.Continuity.CONTINUATION
    else:
        continuity = conversation_state.Continuity.NEW_TOPIC
    return AddressingFeatures(
        quote_present=value.quote_present,
        explicit_group_address=explicit_group,
        addressee=addressee,
        confidence=confidence,
        continuity=continuity,
        short_followup=current_signals.is_short_followup,
        correction=current_signals.is_correction,
        callback=value.callback_signal,
    )


def _social_role_features(
    current_text: str,
    message: MessageFeatures,
    recent: RecentSignalFeatures,
    turn_taking: TurnTakingFeatures,
    addressing: AddressingFeatures,
) -> SocialRoleFeatures:
    open_to_group = bool(
        addressing.explicit_group_address
        or addressing.addressee is conversation_state.Addressee.GROUP
    )
    multiparty_support = bool(
        turn_taking.active_speaker_count >= 3
        or recent.shared_reaction_speaker_count >= 2
    )
    observer_pressure = bool(
        message.sensitive
        or message.hostile
        or (addressing.quote_present and not addressing.explicit_group_address)
        or turn_taking.closed_dyad
        or (
            turn_taking.current_sender_run >= 3
            and turn_taking.dominant_speaker_share >= 0.75
            and not open_to_group
        )
    )
    generic_group_question = bool(
        open_to_group
        and matching.contains_any_phrase(current_text, GENERIC_GROUP_QUESTION_PHRASES)
    )
    companion_context = bool(
        open_to_group
        and (
            recent.recent_vent_count >= 2
            or matching.contains_any_phrase(current_text, COMPANION_CONTEXT_PHRASES)
        )
    )
    if observer_pressure:
        role = SocialRole.OBSERVER
    elif open_to_group and any(
        (message.open_question, message.help_request, message.factual_question, message.search_question)
    ):
        role = SocialRole.HELPER
    elif message.joke and multiparty_support:
        role = SocialRole.BANTER_PEER
    elif message.vent and open_to_group:
        role = SocialRole.COMPANION
    else:
        role = SocialRole.UNCLEAR
    return SocialRoleFeatures(
        role=role,
        open_to_group=open_to_group,
        multiparty_support=multiparty_support,
        observer_pressure=observer_pressure,
        generic_group_question=generic_group_question,
        companion_context=companion_context,
    )


def build_snapshot(value: CandidateInput) -> ParticipationSnapshot:
    """Build a content-free A0-A5 feature snapshot from one bounded window."""
    if type(value) is not CandidateInput:
        raise TypeError("candidate input must be typed")
    message, current_signals = _message_features(value)
    recent = _recent_features(value, current_signals)
    turn_taking = _turn_taking_features(value)
    addressing = _addressing_features(value, message, current_signals, recent, turn_taking)
    agent = AgentStateFeatures(
        recent_bot_turn_count=sum(1 for turn in value.recent if turn.is_bot),
        seconds_since_bot_reply=_time_bucket(value.seconds_since_bot_reply),
        cooldown_active=value.cooldown_active,
        direct_pending=value.direct_pending,
        candidate_age=_time_bucket(value.candidate_age_seconds, candidate=True),
        same_topic_bot_response=value.same_topic_bot_response,
        recent_bot_rejection=value.recent_bot_rejection,
    )
    social_role = _social_role_features(
        value.current.text,
        message,
        recent,
        turn_taking,
        addressing,
    )
    return ParticipationSnapshot(
        message=message,
        recent=recent,
        turn_taking=turn_taking,
        addressing=addressing,
        agent=agent,
        social_role=social_role,
    )


def snapshot_diagnostics(value: ParticipationSnapshot) -> dict[str, object]:
    """Return fixed content-free fields suitable for offline aggregate checks."""
    if type(value) is not ParticipationSnapshot:
        raise TypeError("snapshot must be typed")
    return {
        "question": value.message.question,
        "open_question": value.message.open_question,
        "search_question": value.message.search_question,
        "length": value.message.length.value,
        "media_kind": value.message.media_kind.value,
        "recent_turn_count": value.recent.recent_turn_count,
        "active_speaker_count": value.turn_taking.active_speaker_count,
        "dominant_speaker_share": value.turn_taking.dominant_speaker_share,
        "turn_alternation_rate": value.turn_taking.turn_alternation_rate,
        "closed_dyad": value.turn_taking.closed_dyad,
        "addressee": value.addressing.addressee.value,
        "addressee_confidence": value.addressing.confidence.value,
        "continuity": value.addressing.continuity.value,
        "recent_bot_turn_count": value.agent.recent_bot_turn_count,
        "bot_gap": value.agent.seconds_since_bot_reply.value,
        "candidate_age": value.agent.candidate_age.value,
        "direct_pending": value.agent.direct_pending,
        "cooldown_active": value.agent.cooldown_active,
        "recent_bot_rejection": value.agent.recent_bot_rejection,
        "social_role": value.social_role.role.value,
        "role_open_to_group": value.social_role.open_to_group,
        "role_multiparty_support": value.social_role.multiparty_support,
        "role_observer_pressure": value.social_role.observer_pressure,
        "role_generic_group_question": value.social_role.generic_group_question,
        "role_companion_context": value.social_role.companion_context,
    }


def _reply_act_for(value: ParticipationSnapshot) -> conversation_state.ReplyMode:
    if value.message.joke:
        return conversation_state.ReplyMode.BANTER
    if value.message.vent:
        return conversation_state.ReplyMode.COMFORT
    if value.message.question or value.message.factual_question or value.message.search_question:
        return conversation_state.ReplyMode.ANSWER
    if value.message.opinion_request:
        return conversation_state.ReplyMode.ACKNOWLEDGE
    return conversation_state.ReplyMode.PROACTIVE


def _resolved_social_role(
    snapshot: ParticipationSnapshot,
    config: SocialRoleResolverConfig,
) -> SocialRole:
    legacy = snapshot.social_role.role
    if not config.implicit_public_floor:
        return legacy
    if snapshot.social_role.observer_pressure:
        return SocialRole.OBSERVER
    if legacy is not SocialRole.UNCLEAR:
        return legacy

    message = snapshot.message
    address = snapshot.addressing
    turns = snapshot.turn_taking
    if snapshot.social_role.generic_group_question:
        return SocialRole.HELPER
    if snapshot.social_role.companion_context:
        return SocialRole.COMPANION

    safe_local_floor = bool(
        snapshot.recent.recent_turn_count >= 1
        and turns.active_speaker_count >= 2
        and turns.turn_alternation_rate >= 0.5
        and not turns.closed_dyad
        and turns.dominant_speaker_share < 0.75
        and turns.current_sender_run < 3
        and not address.quote_present
        and not message.hostile
        and not message.sensitive
    )
    if safe_local_floor and any(
        (message.help_request, message.factual_question, message.search_question, message.open_question)
    ):
        return SocialRole.HELPER
    if safe_local_floor and message.vent:
        return SocialRole.COMPANION
    return SocialRole.UNCLEAR


def resolved_social_role(
    snapshot: ParticipationSnapshot,
    config: SocialRoleResolverConfig = SocialRoleResolverConfig(),
) -> SocialRole:
    """Return the fixed immediate role selected by one resolver configuration."""
    if type(snapshot) is not ParticipationSnapshot:
        raise TypeError("snapshot must be typed")
    if type(config) is not SocialRoleResolverConfig:
        raise TypeError("social role resolver config must be typed")
    return _resolved_social_role(snapshot, config)


def _decision(
    *,
    arm: AblationArm,
    speak: bool,
    reason: ParticipationReason,
    helpful: float,
    interruption: float,
    ambiguity: float,
    cost: float,
    threshold: float,
    snapshot: ParticipationSnapshot,
) -> ParticipationDecision:
    return ParticipationDecision(
        arm=arm,
        speak=speak,
        reason=reason,
        helpful_score=max(0.0, min(200.0, helpful)),
        interruption_penalty=max(0.0, min(200.0, interruption)),
        ambiguity_penalty=max(0.0, min(200.0, ambiguity)),
        cost_penalty=max(0.0, min(200.0, cost)),
        utility=helpful - interruption - ambiguity - cost,
        threshold=threshold,
        reply_act=_reply_act_for(snapshot),
        addressee=snapshot.addressing.addressee,
    )


def _baseline_decision(
    arm: AblationArm,
    value: CandidateInput,
    snapshot: ParticipationSnapshot,
    config: FrozenHeuristicConfig,
) -> ParticipationDecision:
    if arm is AblationArm.B0_ALWAYS_SILENT:
        return _decision(
            arm=arm,
            speak=False,
            reason=ParticipationReason.ALWAYS_SILENT,
            helpful=0.0,
            interruption=0.0,
            ambiguity=0.0,
            cost=0.0,
            threshold=0.0,
            snapshot=snapshot,
        )
    if arm is AblationArm.B1_ALWAYS_SPEAK:
        return _decision(
            arm=arm,
            speak=True,
            reason=ParticipationReason.ALWAYS_SPEAK,
            helpful=100.0,
            interruption=0.0,
            ambiguity=0.0,
            cost=0.0,
            threshold=0.0,
            snapshot=snapshot,
        )
    cutoff = value.current.observed_at - config.window_seconds
    activity = [
        {"user_id": turn.speaker_key, "text": turn.text}
        for turn in (*value.recent, value.current)
        if not turn.is_bot and turn.observed_at >= cutoff
    ]
    heat, _heat_reasons = proactive.activity_heat_score(activity)
    opening, _opening_reasons = proactive.natural_opening_score(
        value.current.text,
        activity,
        topic_keywords=list(config.topic_keywords),
        light_keywords=list(config.light_keywords),
    )
    score = min(100.0, heat + opening)
    reason = ParticipationReason.HEURISTIC_THRESHOLD if score >= config.threshold else ParticipationReason.HEURISTIC_LOW
    speak = score >= config.threshold
    if value.direct_pending:
        speak = False
        reason = ParticipationReason.DIRECT_PENDING
    elif value.cooldown_active:
        speak = False
        reason = ParticipationReason.COOLDOWN
    elif value.candidate_age_seconds > config.queue_max_age_seconds:
        speak = False
        reason = ParticipationReason.STALE
    return _decision(
        arm=arm,
        speak=speak,
        reason=reason,
        helpful=score,
        interruption=0.0,
        ambiguity=0.0,
        cost=0.0,
        threshold=config.threshold,
        snapshot=snapshot,
    )


def _risk_sensitive_decision(
    arm: AblationArm,
    snapshot: ParticipationSnapshot,
    config: RiskPolicyConfig,
    social_role_config: SocialRolePolicyConfig,
    social_role_resolver_config: SocialRoleResolverConfig,
) -> ParticipationDecision:
    helpful = 0.0
    interruption = 0.0
    ambiguity = 0.0
    cost = 0.0
    threshold = config.threshold
    message = snapshot.message

    if message.open_question:
        helpful += 48.0
    if message.help_request:
        helpful += 28.0
    if message.opinion_request:
        helpful += 24.0
    if message.factual_question:
        helpful += 20.0
    if message.search_question:
        helpful += 12.0
    if message.question:
        helpful += 10.0
    if message.joke:
        helpful += 8.0
    if message.vent:
        helpful += 6.0
    if not any((message.question, message.opinion_request, message.help_request, message.joke, message.vent)):
        interruption += 18.0
    if message.hostile:
        interruption += 70.0
    if message.sensitive:
        interruption += 100.0
    if message.length is LengthBucket.EMPTY:
        ambiguity += 30.0
    elif message.length is LengthBucket.SHORT and not any((message.question, message.joke, message.vent)):
        ambiguity += 12.0

    if arm in {
        AblationArm.A1_RECENT_SIGNALS,
        AblationArm.A2_TURN_TAKING,
        AblationArm.A3_ADDRESSING,
        AblationArm.A4_AGENT_STATE,
        AblationArm.A5_SOCIAL_ROLE,
    }:
        if snapshot.recent.topic_continuity:
            helpful += 5.0
        if message.joke and snapshot.recent.shared_reaction_speaker_count >= 2:
            helpful += 12.0
        if snapshot.recent.recent_vent_count >= 2 and not message.vent:
            interruption += 8.0

    if arm in {
        AblationArm.A2_TURN_TAKING,
        AblationArm.A3_ADDRESSING,
        AblationArm.A4_AGENT_STATE,
        AblationArm.A5_SOCIAL_ROLE,
    }:
        turns = snapshot.turn_taking
        if turns.active_speaker_count >= 3:
            helpful += 8.0
        if turns.turn_alternation_rate >= 0.6 and not turns.closed_dyad:
            helpful += 6.0
        if turns.closed_dyad:
            interruption += 48.0
        if turns.dominant_speaker_share >= 0.75 and turns.message_count >= 4:
            interruption += 24.0
        if turns.current_sender_run >= 3:
            interruption += 22.0

    if arm in {
        AblationArm.A3_ADDRESSING,
        AblationArm.A4_AGENT_STATE,
        AblationArm.A5_SOCIAL_ROLE,
    }:
        address = snapshot.addressing
        if address.explicit_group_address:
            helpful += 16.0
        if address.quote_present:
            interruption += 40.0
        if address.addressee is conversation_state.Addressee.UNKNOWN:
            ambiguity += 16.0
        elif address.addressee is conversation_state.Addressee.GROUP:
            helpful += 5.0
        if address.continuity is conversation_state.Continuity.CONTINUATION:
            helpful += 4.0

    hard_reason: ParticipationReason | None = None
    if arm in {AblationArm.A4_AGENT_STATE, AblationArm.A5_SOCIAL_ROLE}:
        agent = snapshot.agent
        if agent.direct_pending:
            hard_reason = ParticipationReason.DIRECT_PENDING
        elif agent.cooldown_active:
            hard_reason = ParticipationReason.COOLDOWN
        elif agent.candidate_age is TimeBucket.STALE:
            hard_reason = ParticipationReason.STALE
        elif agent.recent_bot_turn_count >= 2:
            hard_reason = ParticipationReason.RECENT_BOT_PARTICIPATION
        else:
            if agent.recent_bot_turn_count == 1:
                interruption += 16.0
            if agent.seconds_since_bot_reply is TimeBucket.IMMEDIATE:
                interruption += 28.0
            if agent.same_topic_bot_response:
                interruption += 36.0
            if agent.candidate_age is TimeBucket.OLD:
                cost += 14.0

    if arm is AblationArm.A5_SOCIAL_ROLE:
        role = _resolved_social_role(snapshot, social_role_resolver_config)
        if hard_reason is None:
            if (
                social_role_config.apply_recent_rejection
                and snapshot.agent.recent_bot_rejection
            ):
                hard_reason = ParticipationReason.RECENT_BOT_REJECTION
            elif social_role_config.apply_role:
                if role is SocialRole.OBSERVER:
                    hard_reason = ParticipationReason.ROLE_OBSERVER
                elif role is SocialRole.HELPER:
                    helpful += 8.0
                elif role is SocialRole.BANTER_PEER:
                    helpful += 16.0
                elif role is SocialRole.COMPANION:
                    helpful += 18.0
                else:
                    ambiguity += 10.0

    utility = helpful - interruption - ambiguity - cost
    if hard_reason is not None:
        speak = False
        reason = hard_reason
    elif message.sensitive:
        speak = False
        reason = ParticipationReason.SENSITIVE_CONTEXT
    elif message.hostile:
        speak = False
        reason = ParticipationReason.HOSTILE_CONTEXT
    elif utility >= threshold:
        speak = True
        reason = ParticipationReason.UTILITY_THRESHOLD
    elif interruption >= max(helpful, threshold):
        speak = False
        reason = ParticipationReason.HIGH_INTERRUPTION
    elif ambiguity >= helpful and ambiguity > 0:
        speak = False
        reason = ParticipationReason.AMBIGUOUS
    else:
        speak = False
        reason = ParticipationReason.LOW_UTILITY
    return _decision(
        arm=arm,
        speak=speak,
        reason=reason,
        helpful=helpful,
        interruption=interruption,
        ambiguity=ambiguity,
        cost=cost,
        threshold=threshold,
        snapshot=snapshot,
    )


def decide(
    arm: AblationArm,
    value: CandidateInput,
    *,
    snapshot: ParticipationSnapshot | None = None,
    heuristic_config: FrozenHeuristicConfig = FrozenHeuristicConfig(),
    risk_config: RiskPolicyConfig = RiskPolicyConfig(),
    social_role_config: SocialRolePolicyConfig = SocialRolePolicyConfig(),
    social_role_resolver_config: SocialRoleResolverConfig = SocialRoleResolverConfig(),
) -> ParticipationDecision:
    """Evaluate one named baseline/ablation arm without side effects."""
    _require_enum(arm, AblationArm, "ablation arm")
    if type(value) is not CandidateInput:
        raise TypeError("candidate input must be typed")
    if snapshot is None:
        snapshot = build_snapshot(value)
    if type(snapshot) is not ParticipationSnapshot:
        raise TypeError("snapshot must be typed")
    if type(heuristic_config) is not FrozenHeuristicConfig:
        raise TypeError("heuristic config must be typed")
    if type(risk_config) is not RiskPolicyConfig:
        raise TypeError("risk config must be typed")
    if type(social_role_config) is not SocialRolePolicyConfig:
        raise TypeError("social role config must be typed")
    if type(social_role_resolver_config) is not SocialRoleResolverConfig:
        raise TypeError("social role resolver config must be typed")
    if arm in {
        AblationArm.B0_ALWAYS_SILENT,
        AblationArm.B1_ALWAYS_SPEAK,
        AblationArm.B2_CURRENT_HEURISTIC,
    }:
        return _baseline_decision(arm, value, snapshot, heuristic_config)
    return _risk_sensitive_decision(
        arm,
        snapshot,
        risk_config,
        social_role_config,
        social_role_resolver_config,
    )


def decision_diagnostics(value: ParticipationDecision) -> dict[str, object]:
    if type(value) is not ParticipationDecision:
        raise TypeError("decision must be typed")
    return {
        "arm": value.arm.value,
        "speak": value.speak,
        "reason": value.reason.value,
        "helpful_score": value.helpful_score,
        "interruption_penalty": value.interruption_penalty,
        "ambiguity_penalty": value.ambiguity_penalty,
        "cost_penalty": value.cost_penalty,
        "utility": value.utility,
        "threshold": value.threshold,
        "reply_act": value.reply_act.value,
        "addressee": value.addressee.value,
    }

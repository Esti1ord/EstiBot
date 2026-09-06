"""Immutable contracts for group-scoped episodic dialogue memory."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from enum import Enum


MAX_KEY_CHARS = 160
MAX_SPEAKER_LABEL_CHARS = 80
MAX_TURN_TEXT_CHARS = 1_200
MAX_TOPIC_LABEL_CHARS = 160
MAX_SUMMARY_CHARS = 1_200
MAX_ITEM_TEXT_CHARS = 800
MAX_QUERY_CHARS = 1_200
MAX_VERSION_CHARS = 80
MAX_REASON_CODES = 8
MAX_PARTICIPANTS = 32
MAX_TOPIC_TERMS = 32
MAX_SEGMENT_TYPES = 16
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class EpisodeLifecycle(str, Enum):
    OPEN = "open"
    DORMANT = "dormant"
    CLOSED = "closed"
    SUPERSEDED = "superseded"
    DISABLED = "disabled"
    DELETED = "deleted"


class EpisodeRelation(str, Enum):
    SEED = "seed"
    CONTINUATION = "continuation"
    CALLBACK = "callback"
    CORRECTION = "correction"
    RESOLUTION = "resolution"
    SUPERSESSION = "supersession"


class AssignmentQuality(str, Enum):
    EXPLICIT_ANCHOR = "explicit_anchor"
    STRONG_TOPIC = "strong_topic"
    UNIQUE_RECENT_FOLLOWUP = "unique_recent_followup"
    NEW_TOPIC = "new_topic"
    AMBIGUOUS = "ambiguous"
    INVALID = "invalid"


class EpisodeProjectionState(str, Enum):
    ABSENT = "absent"
    PENDING = "pending"
    VALIDATED = "validated"
    REJECTED = "rejected"
    ERROR = "error"


class EpisodeItemKind(str, Enum):
    TOPIC = "topic"
    SUMMARY = "summary"
    OPEN_QUESTION = "open_question"
    COMMITMENT = "commitment"
    DECISION = "decision"
    OUTCOME = "outcome"
    CORRECTION = "correction"


class EpisodeItemLifecycle(str, Enum):
    ACTIVE = "active"
    RESOLVED = "resolved"
    SUPERSEDED = "superseded"
    DISABLED = "disabled"
    DELETED = "deleted"


class EpisodeFreshness(str, Enum):
    ACTIVE = "active"
    RECENT = "recent"
    AGING = "aging"
    ARCHIVAL = "archival"


class EpisodeRoute(str, Enum):
    DIRECT = "direct"
    PROACTIVE = "proactive"


class EpisodeDirection(str, Enum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class PlannerHintConfidence(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class EvidenceBundleStatus(str, Enum):
    SELECTED = "selected"
    EMPTY = "empty"
    AMBIGUOUS = "ambiguous"
    DISABLED = "disabled"
    MISSING = "missing"
    ERROR = "error"
    INVALID = "invalid"


def strict_text(
    value: object,
    *,
    name: str,
    maximum: int,
    allow_empty: bool = False,
) -> str:
    if type(value) is not str:
        raise TypeError(f"{name} must be str")
    normalized = " ".join(value.replace("\r", " ").replace("\n", " ").split())
    if _CONTROL_RE.search(normalized):
        raise ValueError(f"invalid {name}")
    if (not normalized and not allow_empty) or len(normalized) > maximum:
        raise ValueError(f"invalid {name}")
    return normalized


def strict_timestamp(value: object, *, name: str) -> float:
    if type(value) not in {int, float} or type(value) is bool:
        raise TypeError(f"{name} must be numeric")
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"invalid {name}")
    return number


def _strict_string_tuple(
    value: object,
    *,
    name: str,
    maximum_items: int,
    maximum_chars: int,
) -> tuple[str, ...]:
    if type(value) is not tuple or len(value) > maximum_items:
        raise ValueError(f"invalid {name}")
    normalized = tuple(
        strict_text(item, name=name, maximum=maximum_chars)
        for item in value
    )
    if len(set(normalized)) != len(normalized):
        raise ValueError(f"duplicate {name}")
    return normalized


@dataclass(frozen=True, slots=True)
class EpisodeTurnCandidate:
    group_id: int = field(repr=False)
    turn_key: str = field(repr=False)
    speaker_key: str = field(repr=False)
    speaker_label: str = field(repr=False)
    text: str = field(repr=False)
    observed_at: float
    direction: EpisodeDirection
    is_bot: bool
    reply_target_turn_key: str | None = field(default=None, repr=False)
    segment_types: tuple[str, ...] = field(default=(), repr=False)
    source_digest: str | None = field(default=None, repr=False)
    candidate_version: str = "episode-turn-v1"

    def __post_init__(self) -> None:
        if type(self.group_id) is not int or self.group_id <= 0:
            raise ValueError("invalid group")
        for name, maximum in (
            ("turn_key", MAX_KEY_CHARS),
            ("speaker_key", MAX_KEY_CHARS),
            ("speaker_label", MAX_SPEAKER_LABEL_CHARS),
            ("text", MAX_TURN_TEXT_CHARS),
            ("candidate_version", MAX_VERSION_CHARS),
        ):
            object.__setattr__(
                self,
                name,
                strict_text(getattr(self, name), name=name, maximum=maximum),
            )
        object.__setattr__(
            self,
            "observed_at",
            strict_timestamp(self.observed_at, name="observed_at"),
        )
        if type(self.direction) is not EpisodeDirection:
            raise TypeError("invalid direction")
        if type(self.is_bot) is not bool:
            raise TypeError("is_bot must be bool")
        if self.reply_target_turn_key is not None:
            object.__setattr__(
                self,
                "reply_target_turn_key",
                strict_text(
                    self.reply_target_turn_key,
                    name="reply_target_turn_key",
                    maximum=MAX_KEY_CHARS,
                ),
            )
        object.__setattr__(
            self,
            "segment_types",
            _strict_string_tuple(
                self.segment_types,
                name="segment_type",
                maximum_items=MAX_SEGMENT_TYPES,
                maximum_chars=40,
            ),
        )

        if self.source_digest is not None:
            if (
                type(self.source_digest) is not str
                or re.fullmatch(r"[0-9a-f]{64}", self.source_digest) is None
            ):
                raise ValueError("invalid source_digest")
        if self.candidate_version == "episode-turn-v2" and self.source_digest is None:
            raise ValueError("v2 candidate requires source_digest")


@dataclass(frozen=True, slots=True, repr=False)
class EpisodeProjectionTurnSource:
    turn_key: str
    speaker_key: str
    observed_at: float
    ordinal: int
    direction: EpisodeDirection
    relation: EpisodeRelation
    reply_target_turn_key: str | None
    content_digest: str
    candidate_version: str

    def __post_init__(self) -> None:
        for name in ("turn_key", "speaker_key"):
            object.__setattr__(
                self,
                name,
                strict_text(getattr(self, name), name=name, maximum=MAX_KEY_CHARS),
            )
        object.__setattr__(
            self,
            "observed_at",
            strict_timestamp(self.observed_at, name="observed_at"),
        )
        if type(self.ordinal) is not int or not 0 <= self.ordinal < 1_000_000:
            raise ValueError("invalid ordinal")
        if type(self.direction) is not EpisodeDirection:
            raise TypeError("invalid direction")
        if type(self.relation) is not EpisodeRelation:
            raise TypeError("invalid relation")
        if self.reply_target_turn_key is not None:
            object.__setattr__(
                self,
                "reply_target_turn_key",
                strict_text(
                    self.reply_target_turn_key,
                    name="reply_target_turn_key",
                    maximum=MAX_KEY_CHARS,
                ),
            )
        if (
            type(self.content_digest) is not str
            or re.fullmatch(r"[0-9a-f]{64}", self.content_digest) is None
        ):
            raise ValueError("invalid content_digest")
        object.__setattr__(
            self,
            "candidate_version",
            strict_text(
                self.candidate_version,
                name="candidate_version",
                maximum=MAX_VERSION_CHARS,
            ),
        )


@dataclass(frozen=True, slots=True, repr=False)
class EpisodeProjectionWorkItem:
    group_id: int
    episode_key: str
    lifecycle: EpisodeLifecycle
    projection_state: EpisodeProjectionState
    active_revision_key: str | None
    opened_at: float
    last_turn_at: float
    turns: tuple[EpisodeProjectionTurnSource, ...]

    def __post_init__(self) -> None:
        if type(self.group_id) is not int or self.group_id <= 0:
            raise ValueError("invalid group")
        object.__setattr__(
            self,
            "episode_key",
            strict_text(self.episode_key, name="episode_key", maximum=MAX_KEY_CHARS),
        )
        if type(self.lifecycle) is not EpisodeLifecycle:
            raise TypeError("invalid lifecycle")
        if type(self.projection_state) is not EpisodeProjectionState:
            raise TypeError("invalid projection_state")
        if self.active_revision_key is not None:
            object.__setattr__(
                self,
                "active_revision_key",
                strict_text(
                    self.active_revision_key,
                    name="active_revision_key",
                    maximum=MAX_KEY_CHARS,
                ),
            )
        object.__setattr__(
            self,
            "opened_at",
            strict_timestamp(self.opened_at, name="opened_at"),
        )
        object.__setattr__(
            self,
            "last_turn_at",
            strict_timestamp(self.last_turn_at, name="last_turn_at"),
        )
        if self.last_turn_at < self.opened_at:
            raise ValueError("episode time order")
        if (
            type(self.turns) is not tuple
            or not self.turns
            or len(self.turns) > 512
            or not all(type(item) is EpisodeProjectionTurnSource for item in self.turns)
        ):
            raise ValueError("invalid projection turns")
        if tuple(item.ordinal for item in self.turns) != tuple(range(len(self.turns))):
            raise ValueError("invalid projection turn order")
        keys = tuple(item.turn_key for item in self.turns)
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate projection turn")


@dataclass(frozen=True, slots=True)
class EpisodeAssignment:
    episode_key: str = field(repr=False)
    relation: EpisodeRelation
    quality: AssignmentQuality
    related_episode_key: str | None = field(default=None, repr=False)
    reason_codes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "episode_key",
            strict_text(self.episode_key, name="episode_key", maximum=MAX_KEY_CHARS),
        )
        if type(self.relation) is not EpisodeRelation:
            raise TypeError("invalid relation")
        if type(self.quality) is not AssignmentQuality:
            raise TypeError("invalid assignment quality")
        if self.related_episode_key is not None:
            object.__setattr__(
                self,
                "related_episode_key",
                strict_text(
                    self.related_episode_key,
                    name="related_episode_key",
                    maximum=MAX_KEY_CHARS,
                ),
            )
        object.__setattr__(
            self,
            "reason_codes",
            _strict_string_tuple(
                self.reason_codes,
                name="reason_code",
                maximum_items=MAX_REASON_CODES,
                maximum_chars=64,
            ),
        )
        if self.quality in {AssignmentQuality.AMBIGUOUS, AssignmentQuality.INVALID}:
            if self.related_episode_key is not None:
                raise ValueError("uncertain assignment cannot link an episode")
        if self.relation in {
            EpisodeRelation.CALLBACK,
            EpisodeRelation.CORRECTION,
            EpisodeRelation.RESOLUTION,
            EpisodeRelation.SUPERSESSION,
        } and self.related_episode_key is None:
            raise ValueError("historical relation requires related episode")
        if self.relation is EpisodeRelation.SEED and self.related_episode_key is not None:
            raise ValueError("seed cannot link an episode")


@dataclass(frozen=True, slots=True)
class EpisodeProjectionItem:
    item_ref: str = field(repr=False)
    kind: EpisodeItemKind
    text: str = field(repr=False)
    source_turn_keys: tuple[str, ...] = field(repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "item_ref",
            strict_text(self.item_ref, name="item_ref", maximum=80),
        )
        if type(self.kind) is not EpisodeItemKind:
            raise TypeError("invalid item kind")
        object.__setattr__(
            self,
            "text",
            strict_text(self.text, name="item_text", maximum=MAX_ITEM_TEXT_CHARS),
        )
        object.__setattr__(
            self,
            "source_turn_keys",
            _strict_string_tuple(
                self.source_turn_keys,
                name="source_turn_key",
                maximum_items=24,
                maximum_chars=MAX_KEY_CHARS,
            ),
        )
        if not self.source_turn_keys:
            raise ValueError("projection item requires a source")


@dataclass(frozen=True, slots=True)
class EpisodeProjectionProposal:
    projector_version: str
    episode_key: str = field(repr=False)
    topic_label: str = field(repr=False)
    summary: str = field(repr=False)
    source_turn_keys: tuple[str, ...] = field(repr=False)
    items: tuple[EpisodeProjectionItem, ...] = field(default=(), repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "projector_version",
            strict_text(
                self.projector_version,
                name="projector_version",
                maximum=MAX_VERSION_CHARS,
            ),
        )
        object.__setattr__(
            self,
            "episode_key",
            strict_text(self.episode_key, name="episode_key", maximum=MAX_KEY_CHARS),
        )
        object.__setattr__(
            self,
            "topic_label",
            strict_text(
                self.topic_label,
                name="topic_label",
                maximum=MAX_TOPIC_LABEL_CHARS,
            ),
        )
        object.__setattr__(
            self,
            "summary",
            strict_text(self.summary, name="summary", maximum=MAX_SUMMARY_CHARS),
        )
        object.__setattr__(
            self,
            "source_turn_keys",
            _strict_string_tuple(
                self.source_turn_keys,
                name="source_turn_key",
                maximum_items=24,
                maximum_chars=MAX_KEY_CHARS,
            ),
        )
        if not self.source_turn_keys:
            raise ValueError("projection requires a source")
        if type(self.items) is not tuple or len(self.items) > 24:
            raise ValueError("invalid projection items")
        if not all(type(item) is EpisodeProjectionItem for item in self.items):
            raise TypeError("invalid projection item")
        if any(
            item.kind in {EpisodeItemKind.TOPIC, EpisodeItemKind.SUMMARY}
            for item in self.items
        ):
            raise ValueError("topic and summary are top-level projection fields")
        refs = [item.item_ref for item in self.items]
        if len(refs) != len(set(refs)):
            raise ValueError("duplicate item ref")


@dataclass(frozen=True, slots=True)
class PlannerEpisodeHint:
    version: str
    anchor_turn_key: str = field(repr=False)
    confidence: PlannerHintConfidence
    unresolved: bool

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "version",
            strict_text(self.version, name="planner_hint_version", maximum=MAX_VERSION_CHARS),
        )
        object.__setattr__(
            self,
            "anchor_turn_key",
            strict_text(
                self.anchor_turn_key,
                name="anchor_turn_key",
                maximum=MAX_KEY_CHARS,
            ),
        )
        if type(self.confidence) is not PlannerHintConfidence:
            raise TypeError("invalid planner hint confidence")
        if type(self.unresolved) is not bool:
            raise TypeError("unresolved must be bool")


@dataclass(frozen=True, slots=True)
class EpisodeQuery:
    group_id: int = field(repr=False)
    route: EpisodeRoute
    text: str = field(repr=False)
    query_time: float
    participant_keys: tuple[str, ...] = field(default=(), repr=False)
    topic_terms: tuple[str, ...] = field(default=(), repr=False)
    reply_target_turn_key: str | None = field(default=None, repr=False)
    planner_hint: PlannerEpisodeHint | None = field(default=None, repr=False)
    max_episodes: int = 2
    max_items: int = 6
    max_chars: int = 900

    def __post_init__(self) -> None:
        if type(self.group_id) is not int or self.group_id <= 0:
            raise ValueError("invalid group")
        if type(self.route) is not EpisodeRoute:
            raise TypeError("invalid route")
        object.__setattr__(
            self,
            "text",
            strict_text(
                self.text,
                name="query",
                maximum=MAX_QUERY_CHARS,
                allow_empty=True,
            ),
        )
        object.__setattr__(
            self,
            "query_time",
            strict_timestamp(self.query_time, name="query_time"),
        )
        object.__setattr__(
            self,
            "participant_keys",
            _strict_string_tuple(
                self.participant_keys,
                name="participant_key",
                maximum_items=MAX_PARTICIPANTS,
                maximum_chars=MAX_KEY_CHARS,
            ),
        )
        object.__setattr__(
            self,
            "topic_terms",
            _strict_string_tuple(
                self.topic_terms,
                name="topic_term",
                maximum_items=MAX_TOPIC_TERMS,
                maximum_chars=80,
            ),
        )
        if self.reply_target_turn_key is not None:
            object.__setattr__(
                self,
                "reply_target_turn_key",
                strict_text(
                    self.reply_target_turn_key,
                    name="reply_target_turn_key",
                    maximum=MAX_KEY_CHARS,
                ),
            )
        if self.planner_hint is not None and type(self.planner_hint) is not PlannerEpisodeHint:
            raise TypeError("invalid planner hint")
        if type(self.max_episodes) is not int or not 1 <= self.max_episodes <= 2:
            raise ValueError("invalid max_episodes")
        if type(self.max_items) is not int or not 1 <= self.max_items <= 6:
            raise ValueError("invalid max_items")
        if type(self.max_chars) is not int or not 100 <= self.max_chars <= 900:
            raise ValueError("invalid max_chars")


@dataclass(frozen=True, slots=True)
class EpisodicItemEvidence:
    item_key: str = field(repr=False)
    kind: EpisodeItemKind
    text: str = field(repr=False)
    lifecycle: EpisodeItemLifecycle = EpisodeItemLifecycle.ACTIVE
    source_count: int = 0

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "item_key",
            strict_text(self.item_key, name="item_key", maximum=MAX_KEY_CHARS),
        )
        if type(self.kind) is not EpisodeItemKind:
            raise TypeError("invalid item kind")
        object.__setattr__(
            self,
            "text",
            strict_text(self.text, name="item_text", maximum=MAX_ITEM_TEXT_CHARS),
        )
        if type(self.lifecycle) is not EpisodeItemLifecycle:
            raise TypeError("invalid item lifecycle")
        if type(self.source_count) is not int or not 1 <= self.source_count <= 24:
            raise ValueError("invalid source count")


@dataclass(frozen=True, slots=True)
class EpisodicEvidence:
    episode_key: str = field(repr=False)
    relation: EpisodeRelation
    lifecycle: EpisodeLifecycle
    freshness: EpisodeFreshness
    assignment_quality: AssignmentQuality
    projection_state: EpisodeProjectionState
    items: tuple[EpisodicItemEvidence, ...] = field(default=(), repr=False)
    source_coverage_count: int = 0
    latest_relevant_at: float = field(default=0.0, repr=False)
    deletion_key: str = field(default="", repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "episode_key",
            strict_text(self.episode_key, name="episode_key", maximum=MAX_KEY_CHARS),
        )
        if type(self.relation) is not EpisodeRelation:
            raise TypeError("invalid relation")
        if type(self.lifecycle) is not EpisodeLifecycle:
            raise TypeError("invalid lifecycle")
        if type(self.freshness) is not EpisodeFreshness:
            raise TypeError("invalid freshness")
        if type(self.assignment_quality) is not AssignmentQuality:
            raise TypeError("invalid assignment quality")
        if type(self.projection_state) is not EpisodeProjectionState:
            raise TypeError("invalid projection state")
        if type(self.items) is not tuple or not self.items:
            raise ValueError("evidence requires items")
        if not all(type(item) is EpisodicItemEvidence for item in self.items):
            raise TypeError("invalid evidence item")
        if (
            type(self.source_coverage_count) is not int
            or self.source_coverage_count < 1
            or self.source_coverage_count > 10_000
        ):
            raise ValueError("invalid source coverage")
        object.__setattr__(
            self,
            "latest_relevant_at",
            strict_timestamp(
                self.latest_relevant_at,
                name="latest_relevant_at",
            ),
        )
        object.__setattr__(
            self,
            "deletion_key",
            strict_text(
                self.deletion_key,
                name="deletion_key",
                maximum=MAX_KEY_CHARS,
            ),
        )


@dataclass(frozen=True, slots=True)
class EpisodicEvidenceBundle:
    status: EvidenceBundleStatus
    evidence: tuple[EpisodicEvidence, ...] = field(default=(), repr=False)
    candidate_count: int = 0
    selected_episode_count: int = 0
    selected_item_count: int = 0
    rendered_chars: int = 0
    ambiguous: bool = False
    reason: str = ""

    def __post_init__(self) -> None:
        if type(self.status) is not EvidenceBundleStatus:
            raise TypeError("invalid bundle status")
        if type(self.evidence) is not tuple:
            raise TypeError("invalid evidence")
        if not all(type(item) is EpisodicEvidence for item in self.evidence):
            raise TypeError("invalid evidence")
        for name in (
            "candidate_count",
            "selected_episode_count",
            "selected_item_count",
            "rendered_chars",
        ):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise ValueError(f"invalid {name}")
        if type(self.ambiguous) is not bool:
            raise TypeError("ambiguous must be bool")
        object.__setattr__(
            self,
            "reason",
            strict_text(
                self.reason,
                name="reason",
                maximum=80,
                allow_empty=True,
            ),
        )
        if self.selected_episode_count != len(self.evidence):
            raise ValueError("selected episode count mismatch")
        if self.selected_item_count != sum(len(item.items) for item in self.evidence):
            raise ValueError("selected item count mismatch")
        if self.status is EvidenceBundleStatus.SELECTED and not self.evidence:
            raise ValueError("selected bundle requires evidence")
        if self.status is not EvidenceBundleStatus.SELECTED and self.evidence:
            raise ValueError("non-selected bundle cannot contain evidence")
        if self.ambiguous != (self.status is EvidenceBundleStatus.AMBIGUOUS):
            raise ValueError("ambiguous status mismatch")

    @classmethod
    def empty(
        cls,
        status: EvidenceBundleStatus = EvidenceBundleStatus.EMPTY,
        reason: str = "",
    ) -> "EpisodicEvidenceBundle":
        return cls(status=status, evidence=(), reason=reason)

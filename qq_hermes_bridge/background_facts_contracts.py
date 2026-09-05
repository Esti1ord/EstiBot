"""Immutable contracts for group-scoped learned background facts."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from enum import Enum


MIN_ELIGIBLE_CONFIDENCE = 0.60
MAX_SUBJECT_CHARS = 120
MAX_PREDICATE_CHARS = 120
MAX_OBJECT_CHARS = 800
MAX_QUERY_CHARS = 1200
MAX_EXTRACTOR_VERSION_CHARS = 80
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class FactKind(str, Enum):
    PERSON_ATTRIBUTE = "person_attribute"
    RELATIONSHIP = "relationship"
    PREFERENCE = "preference"
    EXPERIENCE = "experience"
    HEALTH = "health"
    LOCATION = "location"
    GROUP_NORM = "group_norm"
    GROUP_EVENT = "group_event"
    RECURRING_TOPIC = "recurring_topic"
    EXTERNAL_CLAIM = "external_claim"
    UNRESOLVED_COMMITMENT = "unresolved_commitment"


class ClaimPolarity(str, Enum):
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
    CORRECTION = "correction"
    RETRACTS = "retracts"


class FactLifecycle(str, Enum):
    CANDIDATE = "candidate"
    ELIGIBLE = "eligible"
    CONTRADICTED = "contradicted"
    SUPERSEDED = "superseded"
    DISABLED = "disabled"
    DELETED = "deleted"


class ExtractionCertainty(str, Enum):
    EXPLICIT = "explicit"
    IMPLIED = "implied"
    UNCERTAIN = "uncertain"


class EvidenceSource(str, Enum):
    LEARNED_FACT = "learned_fact"
    PERSONA = "persona"
    PEOPLE = "people"
    KNOWLEDGE = "knowledge"
    RECENT_TURN = "recent_turn"
    SUMMARY = "summary"
    ARCHIVE = "archive"


class EvidenceAuthority(str, Enum):
    ADMINISTRATOR_CURATED = "administrator_curated"
    PARTICIPANT_OBSERVED = "participant_observed"
    SYSTEM_INFERRED = "system_inferred"


class Freshness(str, Enum):
    TIMELESS = "timeless"
    ACTIVE = "active"
    AGING = "aging"
    STALE = "stale"
    EXPIRED = "expired"


def _strict_text(value: object, *, name: str, maximum: int, allow_empty: bool = False) -> str:
    if type(value) is not str:
        raise TypeError(f"{name} must be str")
    normalized = " ".join(value.replace("\r", " ").replace("\n", " ").split())
    if _CONTROL_RE.search(normalized):
        raise ValueError(f"invalid {name}")
    if (not normalized and not allow_empty) or len(normalized) > maximum:
        raise ValueError(f"invalid {name}")
    return normalized


def normalize_confidence(value: object) -> float | None:
    """Return a fixed-precision built-in float or reject hostile/nonfinite input."""
    if type(value) not in {int, float} or type(value) is bool:
        return None
    number = float(value)
    if not math.isfinite(number) or number < 0.0 or number > 1.0:
        return None
    return round(number, 6)


def confidence_is_eligible(value: object) -> bool:
    normalized = normalize_confidence(value)
    return normalized is not None and normalized >= MIN_ELIGIBLE_CONFIDENCE


def fact_is_eligible(
    confidence: object,
    lifecycle: object,
    freshness: object,
) -> bool:
    return (
        lifecycle is FactLifecycle.ELIGIBLE
        and freshness is not Freshness.EXPIRED
        and confidence_is_eligible(confidence)
    )


@dataclass(frozen=True, slots=True)
class FactLearningCandidate:
    group_id: int = field(repr=False)
    turn_key: str = field(repr=False)
    speaker_key: str = field(repr=False)
    speaker_label: str = field(repr=False)
    text: str = field(repr=False)
    observed_at: float

    def __post_init__(self) -> None:
        if type(self.group_id) is not int or self.group_id <= 0:
            raise ValueError("invalid group")
        object.__setattr__(self, "turn_key", _strict_text(self.turn_key, name="turn_key", maximum=160))
        object.__setattr__(self, "speaker_key", _strict_text(self.speaker_key, name="speaker_key", maximum=160))
        object.__setattr__(self, "speaker_label", _strict_text(self.speaker_label, name="speaker_label", maximum=80))
        object.__setattr__(self, "text", _strict_text(self.text, name="text", maximum=1200))
        if type(self.observed_at) not in {int, float} or type(self.observed_at) is bool:
            raise TypeError("observed_at must be numeric")
        timestamp = float(self.observed_at)
        if not math.isfinite(timestamp) or timestamp < 0:
            raise ValueError("invalid observed_at")
        object.__setattr__(self, "observed_at", timestamp)


@dataclass(frozen=True, slots=True)
class FactProposal:
    source_ref: str = field(repr=False)
    subject_ref: str = field(repr=False)
    subject_text: str = field(repr=False)
    predicate: str = field(repr=False)
    object_text: str = field(repr=False)
    kind: FactKind
    polarity: ClaimPolarity
    certainty: ExtractionCertainty
    extractor_confidence: float
    self_claim: bool = False
    correction: bool = False
    ttl_days: int | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "source_ref", _strict_text(self.source_ref, name="source_ref", maximum=80))
        object.__setattr__(self, "subject_ref", _strict_text(self.subject_ref, name="subject_ref", maximum=80))
        object.__setattr__(self, "subject_text", _strict_text(self.subject_text, name="subject_text", maximum=MAX_SUBJECT_CHARS))
        object.__setattr__(self, "predicate", _strict_text(self.predicate, name="predicate", maximum=MAX_PREDICATE_CHARS))
        object.__setattr__(self, "object_text", _strict_text(self.object_text, name="object_text", maximum=MAX_OBJECT_CHARS))
        if type(self.kind) is not FactKind or type(self.polarity) is not ClaimPolarity:
            raise TypeError("invalid fact enum")
        if type(self.certainty) is not ExtractionCertainty:
            raise TypeError("invalid certainty")
        confidence = normalize_confidence(self.extractor_confidence)
        if confidence is None:
            raise ValueError("invalid extractor confidence")
        object.__setattr__(self, "extractor_confidence", confidence)
        if type(self.self_claim) is not bool or type(self.correction) is not bool:
            raise TypeError("claim flags must be bool")
        if self.ttl_days is not None:
            if type(self.ttl_days) is not int or self.ttl_days < 1 or self.ttl_days > 3650:
                raise ValueError("invalid ttl_days")


@dataclass(frozen=True, slots=True)
class FactObservation:
    observation_key: str = field(repr=False)
    subject_key: str = field(repr=False)
    subject_text: str = field(repr=False)
    predicate: str = field(repr=False)
    object_text: str = field(repr=False)
    kind: FactKind
    polarity: ClaimPolarity
    speaker_key: str = field(repr=False)
    source_turn_key: str = field(repr=False)
    observed_at: float
    extractor_confidence: float
    certainty: ExtractionCertainty
    self_claim: bool
    correction: bool
    extractor_version: str
    expires_at: float | None = None

    def __post_init__(self) -> None:
        for name, maximum in (
            ("observation_key", 160),
            ("subject_key", 160),
            ("subject_text", MAX_SUBJECT_CHARS),
            ("predicate", MAX_PREDICATE_CHARS),
            ("object_text", MAX_OBJECT_CHARS),
            ("speaker_key", 160),
            ("source_turn_key", 160),
            ("extractor_version", MAX_EXTRACTOR_VERSION_CHARS),
        ):
            object.__setattr__(self, name, _strict_text(getattr(self, name), name=name, maximum=maximum))
        if type(self.kind) is not FactKind or type(self.polarity) is not ClaimPolarity:
            raise TypeError("invalid fact enum")
        if type(self.certainty) is not ExtractionCertainty:
            raise TypeError("invalid certainty")
        confidence = normalize_confidence(self.extractor_confidence)
        if confidence is None:
            raise ValueError("invalid extractor confidence")
        object.__setattr__(self, "extractor_confidence", confidence)
        if type(self.self_claim) is not bool or type(self.correction) is not bool:
            raise TypeError("observation flags must be bool")
        for name in ("observed_at", "expires_at"):
            value = getattr(self, name)
            if value is None and name == "expires_at":
                continue
            if type(value) not in {int, float} or type(value) is bool or not math.isfinite(float(value)) or float(value) < 0:
                raise ValueError(f"invalid {name}")
            object.__setattr__(self, name, float(value))


@dataclass(frozen=True, slots=True)
class ConfidenceComponents:
    positive_observations: int
    negative_observations: int
    distinct_speakers: int
    mean_extractor_confidence: float
    explicit_ratio: float
    uncertainty_ratio: float
    self_claim: bool
    correction: bool
    active_conflicts: int


@dataclass(frozen=True, slots=True)
class ConfidenceScoredFact:
    fact_key: str = field(repr=False)
    subject_key: str = field(repr=False)
    subject_text: str = field(repr=False)
    predicate: str = field(repr=False)
    object_text: str = field(repr=False)
    kind: FactKind
    confidence: float
    lifecycle: FactLifecycle
    freshness: Freshness
    components: ConfidenceComponents
    first_seen: float
    last_seen: float
    expires_at: float | None = None


@dataclass(frozen=True, slots=True)
class BackgroundQuery:
    group_id: int = field(repr=False)
    text: str = field(repr=False)
    participant_keys: tuple[str, ...] = field(default=(), repr=False)
    topic_terms: tuple[str, ...] = field(default=(), repr=False)
    max_facts: int = 8
    max_chars: int = 1200

    def __post_init__(self) -> None:
        if type(self.group_id) is not int or self.group_id <= 0:
            raise ValueError("invalid group")
        object.__setattr__(self, "text", _strict_text(self.text, name="query", maximum=MAX_QUERY_CHARS, allow_empty=True))
        if type(self.participant_keys) is not tuple or len(self.participant_keys) > 32:
            raise ValueError("invalid participant keys")
        if type(self.topic_terms) is not tuple or len(self.topic_terms) > 32:
            raise ValueError("invalid topic terms")
        for item in self.participant_keys:
            _strict_text(item, name="participant_key", maximum=160)
        for item in self.topic_terms:
            _strict_text(item, name="topic_term", maximum=80)
        if type(self.max_facts) is not int or not 1 <= self.max_facts <= 16:
            raise ValueError("invalid max_facts")
        if type(self.max_chars) is not int or not 100 <= self.max_chars <= 4000:
            raise ValueError("invalid max_chars")


@dataclass(frozen=True, slots=True)
class BackgroundEvidence:
    fact_key: str = field(repr=False)
    text: str = field(repr=False)
    kind: FactKind
    source: EvidenceSource
    authority: EvidenceAuthority
    confidence: float
    freshness: Freshness
    support_count: int
    distinct_speakers: int
    deletion_key: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class BackgroundEvidenceBundle:
    status: str
    evidence: tuple[BackgroundEvidence, ...] = field(default=(), repr=False)
    candidate_count: int = 0
    selected_count: int = 0
    rendered_chars: int = 0
    reason: str = ""

    @classmethod
    def empty(cls, status: str = "empty", reason: str = "") -> "BackgroundEvidenceBundle":
        return cls(status=status, evidence=(), reason=reason)

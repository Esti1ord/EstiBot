"""Pure deterministic episode segmentation with explicit abstention."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum

from .episodic_memory_contracts import (
    AssignmentQuality,
    EpisodeAssignment,
    EpisodeLifecycle,
    EpisodeRelation,
    EpisodeTurnCandidate,
    strict_text,
    strict_timestamp,
)
from .episodic_memory_lexical import canonical_text, lexical_tokens, topic_overlap


SEGMENTER_VERSION = "deterministic-segmenter-v1"
ACTIVE_GAP_SECONDS = 20 * 60
MAX_EPISODE_SPAN_SECONDS = 6 * 60 * 60
CALLBACK_HORIZON_SECONDS = 365 * 86400
SHORT_FOLLOWUP_CHARS = 12
TOPIC_SCORE_MARGIN = 1
_CORRECTION_MARKERS = (
    "更正",
    "改成",
    "说错",
    "不是",
    "纠正",
    "撤回",
)
_RESOLUTION_MARKERS = (
    "解决了",
    "搞定了",
    "完成了",
    "已经完成",
    "不用了",
    "取消了",
    "有结果了",
)


class SegmentationStatus(str, Enum):
    ASSIGNED = "assigned"
    ABSTAINED = "abstained"
    INVALID = "invalid"


def _bounded_tuple(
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
    if len(normalized) != len(set(normalized)):
        raise ValueError(f"duplicate {name}")
    return normalized


@dataclass(frozen=True, slots=True)
class EpisodeSnapshot:
    group_id: int = field(repr=False)
    episode_key: str = field(repr=False)
    lifecycle: EpisodeLifecycle
    opened_at: float
    last_turn_at: float
    assignment_quality: AssignmentQuality
    participant_keys: tuple[str, ...] = field(default=(), repr=False)
    topic_terms: tuple[str, ...] = field(default=(), repr=False)
    turn_keys: tuple[str, ...] = field(default=(), repr=False)
    unresolved_terms: tuple[str, ...] = field(default=(), repr=False)

    def __post_init__(self) -> None:
        if type(self.group_id) is not int or self.group_id <= 0:
            raise ValueError("invalid group")
        object.__setattr__(
            self,
            "episode_key",
            strict_text(self.episode_key, name="episode_key", maximum=160),
        )
        if type(self.lifecycle) is not EpisodeLifecycle:
            raise TypeError("invalid lifecycle")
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
        if type(self.assignment_quality) is not AssignmentQuality:
            raise TypeError("invalid assignment quality")
        object.__setattr__(
            self,
            "participant_keys",
            _bounded_tuple(
                self.participant_keys,
                name="participant_key",
                maximum_items=32,
                maximum_chars=160,
            ),
        )
        object.__setattr__(
            self,
            "topic_terms",
            _bounded_tuple(
                self.topic_terms,
                name="topic_term",
                maximum_items=64,
                maximum_chars=80,
            ),
        )
        object.__setattr__(
            self,
            "turn_keys",
            _bounded_tuple(
                self.turn_keys,
                name="turn_key",
                maximum_items=256,
                maximum_chars=160,
            ),
        )
        object.__setattr__(
            self,
            "unresolved_terms",
            _bounded_tuple(
                self.unresolved_terms,
                name="unresolved_term",
                maximum_items=32,
                maximum_chars=80,
            ),
        )


@dataclass(frozen=True, slots=True)
class SegmentationContext:
    group_id: int = field(repr=False)
    episodes: tuple[EpisodeSnapshot, ...] = field(default=(), repr=False)

    def __post_init__(self) -> None:
        if type(self.group_id) is not int or self.group_id <= 0:
            raise ValueError("invalid group")
        if type(self.episodes) is not tuple or len(self.episodes) > 512:
            raise ValueError("invalid episodes")
        if not all(type(item) is EpisodeSnapshot for item in self.episodes):
            raise TypeError("invalid episode snapshot")
        if any(item.group_id != self.group_id for item in self.episodes):
            raise ValueError("cross-group episode snapshot")
        keys = [item.episode_key for item in self.episodes]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate episode snapshot")
        turn_keys = [turn for item in self.episodes for turn in item.turn_keys]
        if len(turn_keys) != len(set(turn_keys)):
            raise ValueError("turn assigned to multiple episodes")


@dataclass(frozen=True, slots=True)
class SegmentationDecision:
    status: SegmentationStatus
    assignment: EpisodeAssignment = field(repr=False)
    dormant_episode_keys: tuple[str, ...] = field(default=(), repr=False)
    matched_candidate_count: int = 0

    def __post_init__(self) -> None:
        if type(self.status) is not SegmentationStatus:
            raise TypeError("invalid segmentation status")
        if type(self.assignment) is not EpisodeAssignment:
            raise TypeError("invalid assignment")
        object.__setattr__(
            self,
            "dormant_episode_keys",
            _bounded_tuple(
                self.dormant_episode_keys,
                name="dormant_episode_key",
                maximum_items=512,
                maximum_chars=160,
            ),
        )
        if type(self.matched_candidate_count) is not int or self.matched_candidate_count < 0:
            raise ValueError("invalid matched candidate count")
        if (
            self.status is SegmentationStatus.ABSTAINED
            and self.assignment.quality is not AssignmentQuality.AMBIGUOUS
        ):
            raise ValueError("abstention requires ambiguous assignment")
        if (
            self.status is SegmentationStatus.INVALID
            and self.assignment.quality is not AssignmentQuality.INVALID
        ):
            raise ValueError("invalid status requires invalid assignment")


def _new_episode_key(candidate: EpisodeTurnCandidate) -> str:
    payload = (
        f"{SEGMENTER_VERSION}\x1f{candidate.group_id}\x1f{candidate.turn_key}"
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _uncertain_assignment(
    candidate: EpisodeTurnCandidate,
    *,
    quality: AssignmentQuality,
    reason: str,
) -> EpisodeAssignment:
    return EpisodeAssignment(
        episode_key=_new_episode_key(candidate),
        relation=EpisodeRelation.SEED,
        quality=quality,
        reason_codes=(reason,),
    )


def _new_topic_assignment(
    candidate: EpisodeTurnCandidate,
    *,
    reason: str,
) -> EpisodeAssignment:
    return EpisodeAssignment(
        episode_key=_new_episode_key(candidate),
        relation=EpisodeRelation.SEED,
        quality=AssignmentQuality.NEW_TOPIC,
        reason_codes=(reason,),
    )


def _is_active(snapshot: EpisodeSnapshot, observed_at: float) -> bool:
    return (
        snapshot.lifecycle is EpisodeLifecycle.OPEN
        and observed_at >= snapshot.last_turn_at
        and observed_at - snapshot.last_turn_at <= ACTIVE_GAP_SECONDS
        and observed_at - snapshot.opened_at <= MAX_EPISODE_SPAN_SECONDS
    )


def _is_historical_candidate(
    snapshot: EpisodeSnapshot,
    observed_at: float,
) -> bool:
    if snapshot.lifecycle in {
        EpisodeLifecycle.DISABLED,
        EpisodeLifecycle.DELETED,
        EpisodeLifecycle.SUPERSEDED,
    }:
        return False
    return (
        observed_at >= snapshot.last_turn_at
        and observed_at - snapshot.last_turn_at <= CALLBACK_HORIZON_SECONDS
    )


def _dormant_keys(
    episodes: tuple[EpisodeSnapshot, ...],
    observed_at: float,
) -> tuple[str, ...]:
    return tuple(
        sorted(
            snapshot.episode_key
            for snapshot in episodes
            if snapshot.lifecycle is EpisodeLifecycle.OPEN
            and observed_at >= snapshot.last_turn_at
            and not _is_active(snapshot, observed_at)
        )
    )


def _topic_score(
    candidate: EpisodeTurnCandidate,
    snapshot: EpisodeSnapshot,
) -> tuple[int, int, float, int]:
    candidate_tokens = lexical_tokens(candidate.text)
    episode_tokens = lexical_tokens(
        *snapshot.topic_terms,
        *snapshot.unresolved_terms,
    )
    overlap, ratio = topic_overlap(candidate_tokens, episode_tokens)
    participant = int(candidate.speaker_key in snapshot.participant_keys)
    unresolved_overlap, _ = topic_overlap(
        candidate_tokens,
        lexical_tokens(*snapshot.unresolved_terms),
    )
    score = overlap * 4 + participant * 2 + min(2, unresolved_overlap) * 3
    if ratio >= 0.5:
        score += 1
    return score, overlap, ratio, participant


def _relation_marker(text: str) -> EpisodeRelation | None:
    normalized = canonical_text(text)
    if any(marker in normalized for marker in _CORRECTION_MARKERS):
        return EpisodeRelation.CORRECTION
    if any(marker in normalized for marker in _RESOLUTION_MARKERS):
        return EpisodeRelation.RESOLUTION
    return None


def _linked_assignment(
    candidate: EpisodeTurnCandidate,
    snapshot: EpisodeSnapshot,
    *,
    relation: EpisodeRelation,
    quality: AssignmentQuality,
    reason: str,
) -> EpisodeAssignment:
    if _is_active(snapshot, candidate.observed_at):
        return EpisodeAssignment(
            episode_key=snapshot.episode_key,
            relation=relation,
            quality=quality,
            related_episode_key=(
                None
                if relation is EpisodeRelation.CONTINUATION
                else snapshot.episode_key
            ),
            reason_codes=(reason,),
        )
    return EpisodeAssignment(
        episode_key=_new_episode_key(candidate),
        relation=relation if relation is not EpisodeRelation.CONTINUATION else EpisodeRelation.CALLBACK,
        quality=quality,
        related_episode_key=snapshot.episode_key,
        reason_codes=(reason,),
    )


def _ranked_topic_candidates(
    candidate: EpisodeTurnCandidate,
    episodes: tuple[EpisodeSnapshot, ...],
) -> list[tuple[int, int, float, int, float, str, EpisodeSnapshot]]:
    ranked: list[tuple[int, int, float, int, float, str, EpisodeSnapshot]] = []
    for snapshot in episodes:
        if not _is_historical_candidate(snapshot, candidate.observed_at):
            continue
        score, overlap, ratio, participant = _topic_score(candidate, snapshot)
        if overlap < 2 and not (overlap >= 1 and participant):
            continue
        ranked.append(
            (
                score,
                overlap,
                ratio,
                participant,
                snapshot.last_turn_at,
                snapshot.episode_key,
                snapshot,
            )
        )
    ranked.sort(
        key=lambda item: (
            -item[0],
            -item[1],
            -item[2],
            -item[3],
            -item[4],
            item[5],
        )
    )
    return ranked


def segment_turn(
    candidate: EpisodeTurnCandidate,
    context: SegmentationContext,
) -> SegmentationDecision:
    if type(candidate) is not EpisodeTurnCandidate or type(context) is not SegmentationContext:
        raise TypeError("invalid segmenter input")
    if candidate.group_id != context.group_id:
        return SegmentationDecision(
            status=SegmentationStatus.INVALID,
            assignment=_uncertain_assignment(
                candidate,
                quality=AssignmentQuality.INVALID,
                reason="group_mismatch",
            ),
        )
    episodes = tuple(
        sorted(
            context.episodes,
            key=lambda item: (-item.last_turn_at, item.episode_key),
        )
    )
    dormant = _dormant_keys(episodes, candidate.observed_at)
    if any(candidate.observed_at < item.last_turn_at for item in episodes):
        return SegmentationDecision(
            status=SegmentationStatus.INVALID,
            assignment=_uncertain_assignment(
                candidate,
                quality=AssignmentQuality.INVALID,
                reason="reordered",
            ),
            dormant_episode_keys=dormant,
        )

    if candidate.reply_target_turn_key is not None:
        anchored = [
            item
            for item in episodes
            if candidate.reply_target_turn_key in item.turn_keys
        ]
        if len(anchored) != 1:
            return SegmentationDecision(
                status=(
                    SegmentationStatus.ABSTAINED
                    if len(anchored) > 1
                    else SegmentationStatus.INVALID
                ),
                assignment=_uncertain_assignment(
                    candidate,
                    quality=(
                        AssignmentQuality.AMBIGUOUS
                        if len(anchored) > 1
                        else AssignmentQuality.INVALID
                    ),
                    reason=(
                        "duplicate_reply_anchor"
                        if len(anchored) > 1
                        else "missing_reply_anchor"
                    ),
                ),
                dormant_episode_keys=dormant,
                matched_candidate_count=len(anchored),
            )
        snapshot = anchored[0]
        if snapshot.lifecycle in {
            EpisodeLifecycle.DISABLED,
            EpisodeLifecycle.DELETED,
            EpisodeLifecycle.SUPERSEDED,
        }:
            return SegmentationDecision(
                status=SegmentationStatus.INVALID,
                assignment=_uncertain_assignment(
                    candidate,
                    quality=AssignmentQuality.INVALID,
                    reason="ineligible_reply_anchor",
                ),
                dormant_episode_keys=dormant,
                matched_candidate_count=1,
            )
        relation = (
            EpisodeRelation.CONTINUATION
            if _is_active(snapshot, candidate.observed_at)
            else EpisodeRelation.CALLBACK
        )
        return SegmentationDecision(
            status=SegmentationStatus.ASSIGNED,
            assignment=_linked_assignment(
                candidate,
                snapshot,
                relation=relation,
                quality=AssignmentQuality.EXPLICIT_ANCHOR,
                reason="reply_anchor",
            ),
            dormant_episode_keys=dormant,
            matched_candidate_count=1,
        )

    marker = _relation_marker(candidate.text)
    active = tuple(item for item in episodes if _is_active(item, candidate.observed_at))
    if marker is not None:
        ranked = _ranked_topic_candidates(candidate, episodes)
        if not ranked and len(active) == 1:
            ranked = [(1, 0, 0.0, 0, active[0].last_turn_at, active[0].episode_key, active[0])]
        if ranked:
            top_score = ranked[0][0]
            tied = [item for item in ranked if top_score - item[0] <= TOPIC_SCORE_MARGIN]
            if len(tied) != 1:
                return SegmentationDecision(
                    status=SegmentationStatus.ABSTAINED,
                    assignment=_uncertain_assignment(
                        candidate,
                        quality=AssignmentQuality.AMBIGUOUS,
                        reason="ambiguous_transition",
                    ),
                    dormant_episode_keys=dormant,
                    matched_candidate_count=len(tied),
                )
            return SegmentationDecision(
                status=SegmentationStatus.ASSIGNED,
                assignment=_linked_assignment(
                    candidate,
                    tied[0][6],
                    relation=marker,
                    quality=AssignmentQuality.STRONG_TOPIC,
                    reason=(
                        "correction_marker"
                        if marker is EpisodeRelation.CORRECTION
                        else "resolution_marker"
                    ),
                ),
                dormant_episode_keys=dormant,
                matched_candidate_count=len(ranked),
            )

    visible_length = len(
        "".join(
            character
            for character in canonical_text(candidate.text)
            if character.isalnum()
        )
    )
    if visible_length <= SHORT_FOLLOWUP_CHARS:
        if len(active) == 1:
            return SegmentationDecision(
                status=SegmentationStatus.ASSIGNED,
                assignment=EpisodeAssignment(
                    episode_key=active[0].episode_key,
                    relation=EpisodeRelation.CONTINUATION,
                    quality=AssignmentQuality.UNIQUE_RECENT_FOLLOWUP,
                    reason_codes=("unique_recent_followup",),
                ),
                dormant_episode_keys=dormant,
                matched_candidate_count=1,
            )
        if len(active) > 1:
            return SegmentationDecision(
                status=SegmentationStatus.ABSTAINED,
                assignment=_uncertain_assignment(
                    candidate,
                    quality=AssignmentQuality.AMBIGUOUS,
                    reason="multiple_recent_threads",
                ),
                dormant_episode_keys=dormant,
                matched_candidate_count=len(active),
            )

    ranked = _ranked_topic_candidates(candidate, episodes)
    if not ranked:
        return SegmentationDecision(
            status=SegmentationStatus.ASSIGNED,
            assignment=_new_topic_assignment(candidate, reason="no_topic_match"),
            dormant_episode_keys=dormant,
        )
    if (
        len(ranked) >= 2
        and ranked[0][0] - ranked[1][0] <= TOPIC_SCORE_MARGIN
    ):
        return SegmentationDecision(
            status=SegmentationStatus.ABSTAINED,
            assignment=_uncertain_assignment(
                candidate,
                quality=AssignmentQuality.AMBIGUOUS,
                reason="competing_topics",
            ),
            dormant_episode_keys=dormant,
            matched_candidate_count=len(ranked),
        )
    best = ranked[0][6]
    return SegmentationDecision(
        status=SegmentationStatus.ASSIGNED,
        assignment=_linked_assignment(
            candidate,
            best,
            relation=(
                EpisodeRelation.CONTINUATION
                if _is_active(best, candidate.observed_at)
                else EpisodeRelation.CALLBACK
            ),
            quality=AssignmentQuality.STRONG_TOPIC,
            reason="unique_topic_match",
        ),
        dormant_episode_keys=dormant,
        matched_candidate_count=len(ranked),
    )


def legacy_capacity_assignment(
    candidate: EpisodeTurnCandidate,
    context: SegmentationContext,
) -> EpisodeAssignment:
    if type(candidate) is not EpisodeTurnCandidate or type(context) is not SegmentationContext:
        raise TypeError("invalid segmenter input")
    if candidate.group_id != context.group_id:
        return _uncertain_assignment(
            candidate,
            quality=AssignmentQuality.INVALID,
            reason="group_mismatch",
        )
    active = sorted(
        (
            item
            for item in context.episodes
            if _is_active(item, candidate.observed_at)
        ),
        key=lambda item: (-item.last_turn_at, item.episode_key),
    )
    if active:
        return EpisodeAssignment(
            episode_key=active[0].episode_key,
            relation=EpisodeRelation.CONTINUATION,
            quality=AssignmentQuality.UNIQUE_RECENT_FOLLOWUP,
            reason_codes=("legacy_recent",),
        )
    return _new_topic_assignment(candidate, reason="legacy_new")

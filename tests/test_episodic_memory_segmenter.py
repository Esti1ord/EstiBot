from __future__ import annotations

import pytest

from qq_hermes_bridge.episodic_memory_contracts import (
    AssignmentQuality,
    EpisodeDirection,
    EpisodeLifecycle,
    EpisodeRelation,
    EpisodeTurnCandidate,
)
from qq_hermes_bridge.episodic_memory_segmenter import (
    ACTIVE_GAP_SECONDS,
    EpisodeSnapshot,
    SegmentationContext,
    SegmentationStatus,
    legacy_capacity_assignment,
    segment_turn,
)


NOW = 1_800_000_000.0


def turn(
    key: str,
    text: str,
    *,
    group_id: int = 101,
    speaker: str = "speaker-a",
    at: float = NOW,
    reply_target: str | None = None,
    is_bot: bool = False,
) -> EpisodeTurnCandidate:
    return EpisodeTurnCandidate(
        group_id=group_id,
        turn_key=key,
        speaker_key=speaker,
        speaker_label="群友",
        text=text,
        observed_at=at,
        direction=EpisodeDirection.INBOUND,
        is_bot=is_bot,
        reply_target_turn_key=reply_target,
        segment_types=("text",),
    )


def episode(
    key: str,
    *,
    group_id: int = 101,
    lifecycle: EpisodeLifecycle = EpisodeLifecycle.OPEN,
    opened_at: float = NOW - 300,
    last_turn_at: float = NOW - 30,
    participants: tuple[str, ...] = ("speaker-a",),
    topics: tuple[str, ...] = ("发布计划", "回滚安排"),
    turns: tuple[str, ...] = (),
    unresolved: tuple[str, ...] = (),
) -> EpisodeSnapshot:
    return EpisodeSnapshot(
        group_id=group_id,
        episode_key=key,
        lifecycle=lifecycle,
        opened_at=opened_at,
        last_turn_at=last_turn_at,
        assignment_quality=AssignmentQuality.STRONG_TOPIC,
        participant_keys=participants,
        topic_terms=topics,
        turn_keys=turns,
        unresolved_terms=unresolved,
    )


def context(*episodes: EpisodeSnapshot, group_id: int = 101) -> SegmentationContext:
    return SegmentationContext(group_id=group_id, episodes=episodes)


def test_explicit_anchor_continues_open_and_callbacks_closed_episode():
    active = episode("active", turns=("active-turn",))
    continued = segment_turn(
        turn("new", "这个呢", reply_target="active-turn"),
        context(active),
    )
    assert continued.status is SegmentationStatus.ASSIGNED
    assert continued.assignment.episode_key == "active"
    assert continued.assignment.relation is EpisodeRelation.CONTINUATION
    assert continued.assignment.quality is AssignmentQuality.EXPLICIT_ANCHOR

    closed = episode(
        "closed",
        lifecycle=EpisodeLifecycle.CLOSED,
        opened_at=NOW - 10_000,
        last_turn_at=NOW - 5_000,
        turns=("closed-turn",),
    )
    callback = segment_turn(
        turn("callback", "之前那个呢", reply_target="closed-turn"),
        context(closed),
    )
    assert callback.assignment.episode_key != "closed"
    assert callback.assignment.related_episode_key == "closed"
    assert callback.assignment.relation is EpisodeRelation.CALLBACK


def test_short_followup_requires_one_active_thread_and_abstains_between_two():
    only = segment_turn(turn("one", "然后呢"), context(episode("one")))
    assert only.assignment.episode_key == "one"
    assert only.assignment.quality is AssignmentQuality.UNIQUE_RECENT_FOLLOWUP

    ambiguous = segment_turn(
        turn("two", "然后呢"),
        context(
            episode("one"),
            episode(
                "two",
                topics=("晚餐地点",),
                participants=("speaker-b",),
            ),
        ),
    )
    assert ambiguous.status is SegmentationStatus.ABSTAINED
    assert ambiguous.assignment.quality is AssignmentQuality.AMBIGUOUS


def test_unique_topic_selects_interleaved_thread_and_repeated_topic_abstains():
    release = episode("release", topics=("北区发布", "回滚安排"))
    dinner = episode(
        "dinner",
        topics=("晚餐地点", "餐厅预订"),
        participants=("speaker-b",),
    )
    selected = segment_turn(
        turn("new", "北区发布的回滚安排现在确认了吗"),
        context(dinner, release),
    )
    assert selected.assignment.episode_key == "release"
    assert selected.assignment.relation is EpisodeRelation.CONTINUATION

    repeated = segment_turn(
        turn("repeat", "发布安排现在怎么样了"),
        context(
            episode("north", topics=("发布安排", "北区")),
            episode("south", topics=("发布安排", "南区")),
        ),
    )
    assert repeated.status is SegmentationStatus.ABSTAINED
    assert repeated.assignment.quality is AssignmentQuality.AMBIGUOUS


def test_markers_produce_correction_and_resolution_for_active_or_dormant():
    active = episode("active", unresolved=("回滚步骤",))
    correction = segment_turn(
        turn("correction", "更正一下，发布计划改成周六"),
        context(active),
    )
    assert correction.assignment.episode_key == "active"
    assert correction.assignment.related_episode_key == "active"
    assert correction.assignment.relation is EpisodeRelation.CORRECTION

    dormant = episode(
        "dormant",
        lifecycle=EpisodeLifecycle.DORMANT,
        opened_at=NOW - 10_000,
        last_turn_at=NOW - 5_000,
        unresolved=("回滚步骤",),
    )
    resolution = segment_turn(
        turn("resolution", "回滚步骤已经解决了"),
        context(dormant),
    )
    assert resolution.assignment.episode_key != "dormant"
    assert resolution.assignment.related_episode_key == "dormant"
    assert resolution.assignment.relation is EpisodeRelation.RESOLUTION


def test_time_gap_marks_open_episode_dormant_and_creates_callback():
    old = episode(
        "old",
        opened_at=NOW - ACTIVE_GAP_SECONDS - 500,
        last_turn_at=NOW - ACTIVE_GAP_SECONDS - 1,
    )
    decision = segment_turn(
        turn("return", "发布计划和回滚安排继续讨论"),
        context(old),
    )
    assert decision.assignment.relation is EpisodeRelation.CALLBACK
    assert decision.assignment.related_episode_key == "old"
    assert decision.dormant_episode_keys == ("old",)


def test_missing_deleted_anchor_cross_group_and_reordered_input_fail_closed():
    missing = segment_turn(
        turn("missing", "这个呢", reply_target="unknown"),
        context(),
    )
    assert missing.status is SegmentationStatus.INVALID
    assert missing.assignment.quality is AssignmentQuality.INVALID

    deleted = episode(
        "deleted",
        lifecycle=EpisodeLifecycle.DELETED,
        turns=("deleted-turn",),
    )
    blocked = segment_turn(
        turn("blocked", "这个呢", reply_target="deleted-turn"),
        context(deleted),
    )
    assert blocked.status is SegmentationStatus.INVALID

    cross_group = segment_turn(
        turn("cross", "发布计划", group_id=202),
        context(episode("one"), group_id=101),
    )
    assert cross_group.status is SegmentationStatus.INVALID

    reordered = segment_turn(
        turn("late", "发布计划", at=NOW - 100),
        context(episode("future", last_turn_at=NOW)),
    )
    assert reordered.status is SegmentationStatus.INVALID


def test_new_topic_is_deterministic_and_private():
    first = segment_turn(turn("seed", "全新旅行话题现在开始讨论"), context())
    second = segment_turn(turn("seed", "全新旅行话题现在开始讨论"), context())
    assert first == second
    assert first.assignment.relation is EpisodeRelation.SEED
    assert first.assignment.quality is AssignmentQuality.NEW_TOPIC
    assert "旅行" not in repr(first)


def test_episode_order_does_not_change_decision():
    one = episode("one", topics=("北区发布",))
    two = episode("two", topics=("晚餐地点",))
    candidate = turn("next", "北区发布进度现在怎么样")
    forward = segment_turn(candidate, context(one, two))
    reverse = segment_turn(candidate, context(two, one))
    assert forward == reverse


def test_legacy_control_cannot_recover_dormant_callback():
    dormant = episode(
        "old",
        lifecycle=EpisodeLifecycle.DORMANT,
        opened_at=NOW - 10_000,
        last_turn_at=NOW - 5_000,
    )
    candidate = turn("next", "发布计划和回滚安排继续讨论")
    control = legacy_capacity_assignment(candidate, context(dormant))
    treatment = segment_turn(candidate, context(dormant))
    assert control.relation is EpisodeRelation.SEED
    assert treatment.assignment.relation is EpisodeRelation.CALLBACK


def test_snapshot_rejects_cross_group_and_duplicate_turn_ownership():
    with pytest.raises(ValueError, match="cross-group"):
        context(episode("wrong", group_id=202))
    with pytest.raises(ValueError, match="multiple episodes"):
        context(
            episode("one", turns=("same",)),
            episode("two", turns=("same",)),
        )

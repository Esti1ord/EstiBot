"""Invented temporary stores only; no runtime import, providers or group sends."""
from __future__ import annotations

import pytest

from qq_hermes_bridge import episodic_recall
from qq_hermes_bridge.episodic_memory_contracts import (
    AssignmentQuality, EpisodeAssignment, EpisodeDirection, EpisodeItemKind,
    EpisodeLifecycle, EpisodeProjectionItem, EpisodeProjectionProposal,
    EpisodeRelation, EpisodeTurnCandidate,
)
from qq_hermes_bridge.episodic_memory_repository import EpisodicMemoryRepository


NOW = 1_800_000_000.0


def seed(repo, *, key="episode-a", text="小甲决定发布前先确认回滚步骤"):
    turn = EpisodeTurnCandidate(
        group_id=repo.group_id, turn_key=key + "-turn", speaker_key="speaker-a",
        speaker_label="小甲", text=text, observed_at=NOW,
        direction=EpisodeDirection.INBOUND, is_bot=False,
    )
    assignment = EpisodeAssignment(
        episode_key=key, relation=EpisodeRelation.SEED,
        quality=AssignmentQuality.NEW_TOPIC, reason_codes=("no_match",),
    )
    assert repo.record_assignment(turn, assignment).status == "stored"
    repo.transition_episode(key, EpisodeLifecycle.DORMANT, at=NOW + 1)
    proposal = EpisodeProjectionProposal(
        projector_version="test-v1", episode_key=key,
        topic_label="发布回滚", summary=text, source_turn_keys=(turn.turn_key,),
        items=(EpisodeProjectionItem(
            item_ref="decision", kind=EpisodeItemKind.DECISION,
            text=text, source_turn_keys=(turn.turn_key,),
        ),),
    )
    assert repo.store_projection(proposal, revision_key=key + "-revision", created_at=NOW + 2).status == "stored"


@pytest.mark.parametrize("text", [
    "还记得上次发布回滚怎么安排的吗", "谁推荐过那个键盘", "翻一下聊天记录",
    "昨天讨论的方案是什么", "What did we decide last time?",
])
def test_history_requests(text):
    assert episodic_recall.requested(text)


@pytest.mark.parametrize("text", ["今天吃什么", "看看这张图片", "帮我查最新新闻", "好耶", ""])
def test_ordinary_chat_is_not_recall(text):
    assert not episodic_recall.requested(text)


def test_local_recall_has_dates_and_no_store_identifiers(tmp_path):
    repo = EpisodicMemoryRepository(tmp_path / "101", group_id=101)
    seed(repo)
    result = episodic_recall.retrieve_context(repo, "上次发布回滚步骤怎么安排的", now=NOW + 100)
    assert "小甲决定发布前先确认回滚步骤" in result
    assert "UTC" in result
    assert "episode-a" not in result
    assert "speaker-a" not in result
    assert len(result) <= 1000


def test_missing_group_does_not_read_other_group_or_create_store(tmp_path):
    other = EpisodicMemoryRepository(tmp_path / "202", group_id=202)
    seed(other)
    repo = EpisodicMemoryRepository(tmp_path / "101", group_id=101)
    result = episodic_recall.retrieve_context(repo, "之前发布回滚步骤", now=NOW + 100)
    assert result == episodic_recall.EMPTY
    assert not (tmp_path / "101").exists()


def test_disabled_episode_disappears_immediately(tmp_path):
    repo = EpisodicMemoryRepository(tmp_path / "101", group_id=101)
    seed(repo)
    repo.set_enabled("episode-a", False)
    assert episodic_recall.retrieve_context(repo, "之前发布回滚步骤", now=NOW + 100) == episodic_recall.EMPTY


def test_competing_events_are_not_blended(tmp_path):
    repo = EpisodicMemoryRepository(tmp_path / "101", group_id=101)
    seed(repo)
    seed(repo, key="episode-b", text="小乙决定发布前先确认回滚步骤")
    result = episodic_recall.retrieve_context(repo, "之前发布回滚步骤", now=NOW + 100)
    assert result == episodic_recall.AMBIGUOUS
    assert "小甲" not in result and "小乙" not in result

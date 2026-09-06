from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import pytest

from qq_hermes_bridge.episodic_memory_contracts import (
    AssignmentQuality,
    EpisodeAssignment,
    EpisodeDirection,
    EpisodeItemKind,
    EpisodeItemLifecycle,
    EpisodeLifecycle,
    EpisodeProjectionItem,
    EpisodeProjectionProposal,
    EpisodeProjectionState,
    EpisodeQuery,
    EpisodeRelation,
    EpisodeRoute,
    EpisodeTurnCandidate,
    EvidenceBundleStatus,
)
from qq_hermes_bridge.episodic_memory_repository import (
    DATABASE_FILENAME,
    EpisodicMemoryRepository,
    freshness_for,
    lexical_tokens,
)


NOW = 1_800_000_000.0


def candidate(
    turn_key: str,
    *,
    group_id: int = 101,
    speaker_key: str = "speaker-a",
    text: str = "讨论发布计划和回滚安排",
    at: float = NOW,
    reply_target: str | None = None,
) -> EpisodeTurnCandidate:
    return EpisodeTurnCandidate(
        group_id=group_id,
        turn_key=turn_key,
        speaker_key=speaker_key,
        speaker_label="群友甲",
        text=text,
        observed_at=at,
        direction=EpisodeDirection.INBOUND,
        is_bot=False,
        reply_target_turn_key=reply_target,
        segment_types=("text",),
    )


def seed(episode_key: str) -> EpisodeAssignment:
    return EpisodeAssignment(
        episode_key=episode_key,
        relation=EpisodeRelation.SEED,
        quality=AssignmentQuality.NEW_TOPIC,
        reason_codes=("no_match",),
    )


def continuation(episode_key: str) -> EpisodeAssignment:
    return EpisodeAssignment(
        episode_key=episode_key,
        relation=EpisodeRelation.CONTINUATION,
        quality=AssignmentQuality.STRONG_TOPIC,
        reason_codes=("topic_match",),
    )


def proposal(
    episode_key: str,
    source_turn_key: str,
    *,
    topic: str = "发布计划",
    summary: str = "群里讨论了发布计划与回滚安排",
    item_text: str = "发布前需要确认回滚步骤",
    kind: EpisodeItemKind = EpisodeItemKind.OPEN_QUESTION,
) -> EpisodeProjectionProposal:
    return EpisodeProjectionProposal(
        projector_version="projector-test-v1",
        episode_key=episode_key,
        topic_label=topic,
        summary=summary,
        source_turn_keys=(source_turn_key,),
        items=(
            EpisodeProjectionItem(
                item_ref="item-1",
                kind=kind,
                text=item_text,
                source_turn_keys=(source_turn_key,),
            ),
        ),
    )


def repository(tmp_path: Path, group_id: int = 101) -> EpisodicMemoryRepository:
    return EpisodicMemoryRepository(tmp_path / str(group_id), group_id=group_id)


def close_with_projection(
    repo: EpisodicMemoryRepository,
    episode_key: str,
    turn_key: str,
    *,
    at: float = NOW,
    topic: str = "发布计划",
    summary: str = "群里讨论了发布计划与回滚安排",
    item_text: str = "发布前需要确认回滚步骤",
) -> None:
    assert repo.record_assignment(
        candidate(turn_key, group_id=repo.group_id, at=at),
        seed(episode_key),
    ).status == "stored"
    assert repo.transition_episode(
        episode_key,
        EpisodeLifecycle.DORMANT,
        at=at + 10,
    ) == EpisodeLifecycle.DORMANT.value
    stored = repo.store_projection(
        proposal(
            episode_key,
            turn_key,
            topic=topic,
            summary=summary,
            item_text=item_text,
        ),
        revision_key=f"revision-{episode_key}",
        created_at=at + 20,
    )
    assert stored.status == "stored"
    assert stored.item_count == 3


def test_contracts_are_strict_immutable_and_repr_safe():
    turn = candidate("turn-private", text="私有聊天内容")
    rendered = repr(turn)
    assert "私有聊天内容" not in rendered
    assert "speaker-a" not in rendered
    assert "turn-private" not in rendered

    assignment = EpisodeAssignment(
        episode_key="episode-private",
        relation=EpisodeRelation.CALLBACK,
        quality=AssignmentQuality.EXPLICIT_ANCHOR,
        related_episode_key="older-private",
        reason_codes=("reply_anchor",),
    )
    rendered_assignment = repr(assignment)
    assert "episode-private" not in rendered_assignment
    assert "older-private" not in rendered_assignment

    with pytest.raises(ValueError):
        candidate("bad", group_id=0)
    with pytest.raises(TypeError):
        EpisodeQuery(
            group_id=101,
            route="direct",
            text="x",
            query_time=NOW,
        )
    with pytest.raises(ValueError):
        EpisodeAssignment(
            episode_key="ambiguous",
            relation=EpisodeRelation.CONTINUATION,
            quality=AssignmentQuality.AMBIGUOUS,
            related_episode_key="must-not-link",
        )
    with pytest.raises(ValueError):
        EpisodeProjectionItem(
            item_ref="empty-source",
            kind=EpisodeItemKind.SUMMARY,
            text="有内容",
            source_turn_keys=(),
        )


def test_repository_creates_exact_private_schema_and_stores_no_raw_turn_text(
    tmp_path: Path,
):
    repo = repository(tmp_path)
    result = repo.record_assignment(
        candidate("turn-1", text="raw sentinel phrase must stay out"),
        seed("episode-1"),
    )
    assert result.status == "stored"
    assert repo.database_path.name == DATABASE_FILENAME
    assert os.stat(repo.database_path).st_mode & 0o077 == 0
    assert os.stat(repo.database_path.parent).st_mode & 0o077 == 0

    connection = sqlite3.connect(repo.database_path)
    tables = {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
        if not row[0].startswith("sqlite_")
    }
    columns = {
        row[1]
        for row in connection.execute("PRAGMA table_info(episode_turns)")
    }
    connection.close()

    assert tables == {
        "schema_meta",
        "episodes",
        "episode_turns",
        "episode_items",
        "episode_item_sources",
        "episode_links",
        "episode_tokens",
        "episode_tombstones",
        "index_state",
    }
    assert "text" not in columns
    assert "content_digest" in columns
    assert b"raw sentinel phrase must stay out" not in repo.database_path.read_bytes()
    diagnostics = repo.diagnostics()
    assert diagnostics.status == "healthy"
    assert diagnostics.episode_count == 1
    assert diagnostics.turn_count == 1


def test_assignment_idempotency_continuation_and_collision(tmp_path: Path):
    repo = repository(tmp_path)
    first_turn = candidate("turn-1")
    assert repo.record_assignment(first_turn, seed("episode-1")).status == "stored"
    duplicate = repo.record_assignment(first_turn, seed("episode-1"))
    assert duplicate.status == "duplicate"

    continued = repo.record_assignment(
        candidate("turn-2", at=NOW + 1, speaker_key="speaker-b"),
        continuation("episode-1"),
    )
    assert continued.status == "stored"
    private = repo.get_episode_private("episode-1")
    assert private is not None
    assert private["episode"]["source_turn_count"] == 2
    assert private["episode"]["participant_count"] == 2
    assert [row["ordinal"] for row in private["turns"]] == [0, 1]

    collision = repo.record_assignment(
        candidate("turn-2", at=NOW + 1, text="different payload"),
        continuation("episode-1"),
    )
    assert collision.status == "conflict"


def test_callback_creates_new_episode_and_links_without_reopening_history(
    tmp_path: Path,
):
    repo = repository(tmp_path)
    assert repo.record_assignment(
        candidate("old-turn"),
        seed("old-episode"),
    ).status == "stored"
    assert repo.transition_episode(
        "old-episode",
        EpisodeLifecycle.CLOSED,
        at=NOW + 60,
    ) == EpisodeLifecycle.CLOSED.value

    callback = EpisodeAssignment(
        episode_key="callback-episode",
        relation=EpisodeRelation.CALLBACK,
        quality=AssignmentQuality.EXPLICIT_ANCHOR,
        related_episode_key="old-episode",
        reason_codes=("reply_anchor",),
    )
    stored = repo.record_assignment(
        candidate("callback-turn", at=NOW + 86_400, reply_target="old-turn"),
        callback,
    )
    assert stored.status == "stored"
    old = repo.get_episode_private("old-episode")
    current = repo.get_episode_private("callback-episode")
    assert old["episode"]["lifecycle"] == EpisodeLifecycle.CLOSED.value
    assert len(old["turns"]) == 1
    assert current["episode"]["lifecycle"] == EpisodeLifecycle.OPEN.value
    assert current["episode"]["relation_parent_count"] == 1
    assert current["links"][0]["target_episode_key"] == "old-episode"
    assert current["links"][0]["relation"] == EpisodeRelation.CALLBACK.value


def test_ambiguous_and_invalid_assignments_abstain_without_writes(tmp_path: Path):
    repo = repository(tmp_path)
    ambiguous = EpisodeAssignment(
        episode_key="candidate-episode",
        relation=EpisodeRelation.CONTINUATION,
        quality=AssignmentQuality.AMBIGUOUS,
        reason_codes=("competing_threads",),
    )
    assert repo.record_assignment(candidate("turn-1"), ambiguous).status == "abstained"
    assert repo.diagnostics().status == "missing"


def test_projection_requires_closed_sources_and_retrieval_excludes_open_episode(
    tmp_path: Path,
):
    repo = repository(tmp_path)
    assert repo.record_assignment(
        candidate("turn-1"),
        seed("episode-1"),
    ).status == "stored"
    blocked = repo.store_projection(
        proposal("episode-1", "turn-1"),
        revision_key="revision-1",
        created_at=NOW + 1,
    )
    assert blocked.status == "episode_not_projectable"

    open_query = EpisodeQuery(
        group_id=101,
        route=EpisodeRoute.DIRECT,
        text="发布计划",
        query_time=NOW + 100,
        participant_keys=("speaker-a",),
    )
    assert repo.retrieve(open_query).status is EvidenceBundleStatus.EMPTY

    assert repo.transition_episode(
        "episode-1",
        EpisodeLifecycle.DORMANT,
        at=NOW + 2,
    ) == EpisodeLifecycle.DORMANT.value
    bad_source = repo.store_projection(
        proposal("episode-1", "foreign-turn"),
        revision_key="revision-bad",
        created_at=NOW + 3,
    )
    assert bad_source.status == "invalid_sources"

    stored = repo.store_projection(
        proposal("episode-1", "turn-1"),
        revision_key="revision-1",
        created_at=NOW + 4,
    )
    assert stored.status == "stored"
    bundle = repo.retrieve(open_query)
    assert bundle.status is EvidenceBundleStatus.SELECTED
    assert bundle.selected_episode_count == 1
    assert bundle.selected_item_count <= 6
    assert bundle.rendered_chars <= 900
    assert bundle.evidence[0].source_coverage_count == 1
    assert "发布" not in repr(bundle)


def test_retrieval_is_group_isolated_anchor_aware_and_ambiguity_safe(
    tmp_path: Path,
):
    first = repository(tmp_path, 101)
    second = repository(tmp_path, 202)
    close_with_projection(first, "first", "first-turn")
    close_with_projection(
        second,
        "second",
        "second-turn",
        topic="晚餐安排",
        summary="群里讨论了晚餐安排",
        item_text="晚餐地点尚未确认",
    )

    mismatch = first.retrieve(
        EpisodeQuery(
            group_id=202,
            route=EpisodeRoute.DIRECT,
            text="发布计划",
            query_time=NOW + 100,
        )
    )
    assert mismatch.status is EvidenceBundleStatus.INVALID
    assert second.retrieve(
        EpisodeQuery(
            group_id=202,
            route=EpisodeRoute.DIRECT,
            text="发布计划",
            query_time=NOW + 100,
        )
    ).status is EvidenceBundleStatus.EMPTY

    close_with_projection(
        first,
        "competing",
        "competing-turn",
        at=NOW + 1,
    )
    ambiguous = first.retrieve(
        EpisodeQuery(
            group_id=101,
            route=EpisodeRoute.DIRECT,
            text="发布计划和回滚安排",
            query_time=NOW + 1_000,
            participant_keys=("speaker-a",),
        )
    )
    assert ambiguous.status is EvidenceBundleStatus.AMBIGUOUS
    assert ambiguous.ambiguous

    anchored = first.retrieve(
        EpisodeQuery(
            group_id=101,
            route=EpisodeRoute.DIRECT,
            text="这个呢",
            query_time=NOW + 1_000,
            reply_target_turn_key="first-turn",
        )
    )
    assert anchored.status is EvidenceBundleStatus.SELECTED
    assert anchored.evidence[0].deletion_key == "first"


def test_projection_revision_supersedes_old_items_and_item_tombstone_blocks_replay(
    tmp_path: Path,
):
    repo = repository(tmp_path)
    close_with_projection(repo, "episode-1", "turn-1")
    private = repo.get_episode_private("episode-1")
    active = [
        item
        for item in private["items"]
        if item["kind"] == EpisodeItemKind.OPEN_QUESTION.value
    ][0]
    assert repo.delete_item(active["item_key"], at=NOW + 30) == "deleted"

    replay = repo.store_projection(
        proposal("episode-1", "turn-1"),
        revision_key="revision-2",
        created_at=NOW + 40,
    )
    assert replay.status == "tombstoned"

    replacement = repo.store_projection(
        proposal(
            "episode-1",
            "turn-1",
            item_text="发布前需要重新确认负责人",
        ),
        revision_key="revision-3",
        created_at=NOW + 50,
    )
    assert replacement.status == "stored"
    private = repo.get_episode_private("episode-1")
    active_revision = private["episode"]["active_revision_key"]
    assert active_revision == "revision-3"
    assert any(
        item["lifecycle"] == "superseded"
        for item in private["items"]
        if item["revision_key"] == "revision-episode-1"
    )


def test_episode_deletion_tombstones_turns_and_prevents_rebuild_recreation(
    tmp_path: Path,
):
    repo = repository(tmp_path)
    close_with_projection(repo, "episode-1", "turn-1")
    assert repo.delete_episode("episode-1", at=NOW + 30) == "deleted"
    assert repo.retrieve(
        EpisodeQuery(
            group_id=101,
            route=EpisodeRoute.DIRECT,
            text="发布计划",
            query_time=NOW + 100,
        )
    ).status is EvidenceBundleStatus.EMPTY

    replay = repo.record_assignment(
        candidate("turn-1", at=NOW),
        seed("episode-1"),
    )
    assert replay.status == "tombstoned"
    diagnostics = repo.diagnostics()
    assert diagnostics.deleted_count == 1
    assert diagnostics.tombstone_count >= 5


def test_participant_deletion_invalidates_source_linked_items(tmp_path: Path):
    repo = repository(tmp_path)
    close_with_projection(repo, "episode-1", "turn-1")
    assert repo.delete_participant("speaker-a", at=NOW + 30) == 1
    private = repo.get_episode_private("episode-1")
    assert private["episode"]["source_turn_count"] == 0
    assert private["episode"]["lifecycle"] == EpisodeLifecycle.DELETED.value
    assert all(turn["status"] == "deleted" for turn in private["turns"])
    assert all(item["lifecycle"] == "deleted" for item in private["items"])


def test_future_partial_and_unsafe_storage_fail_closed(tmp_path: Path):
    directory = tmp_path / "101"
    directory.mkdir(mode=0o700)
    database = directory / DATABASE_FILENAME
    connection = sqlite3.connect(database)
    connection.execute(
        "CREATE TABLE schema_meta(key TEXT PRIMARY KEY, value TEXT NOT NULL)"
    )
    connection.execute(
        "INSERT INTO schema_meta VALUES ('schema_version','2')"
    )
    connection.execute("PRAGMA user_version=2")
    connection.commit()
    connection.close()
    os.chmod(database, 0o600)

    repo = EpisodicMemoryRepository(directory, group_id=101)
    assert repo.diagnostics().status == "unhealthy"
    with pytest.raises(sqlite3.DatabaseError):
        repo.record_assignment(candidate("blocked"), seed("blocked"))

    unsafe = tmp_path / "202"
    unsafe.mkdir(mode=0o755)
    unsafe_repo = EpisodicMemoryRepository(unsafe, group_id=202)
    with pytest.raises(sqlite3.OperationalError, match="unsafe storage"):
        unsafe_repo.record_assignment(
            candidate("unsafe", group_id=202),
            seed("unsafe"),
        )


def test_backup_index_state_token_rebuild_and_reset(tmp_path: Path):
    repo = repository(tmp_path)
    close_with_projection(repo, "episode-1", "turn-1")
    repo.set_index_state(
        "archive",
        "checkpoint-1",
        "segmenter-v1",
        "projector-v1",
        "complete",
        at=NOW + 30,
    )
    assert repo.rebuild_tokens() == 1
    private = repo.export_private()
    assert private["schema_version"] == 1
    assert private["index_state"][0]["checkpoint"] == "checkpoint-1"

    backup = repo.database_path.parent / "episodic-memory.backup.sqlite3"
    repo.backup_to(backup)
    assert backup.exists()
    assert os.stat(backup).st_mode & 0o077 == 0

    assert repo.reset() == "reset"
    assert repo.diagnostics().status == "missing"



def test_projection_item_lifecycle_and_delete_owner_are_explicit(tmp_path: Path):
    repo = repository(tmp_path)
    assert repo.record_assignment(
        candidate("turn-1"),
        seed("episode-1"),
    ).status == "stored"
    assert repo.transition_episode(
        "episode-1",
        EpisodeLifecycle.DORMANT,
        at=NOW + 1,
    ) == "dormant"
    assert repo.set_projection_state(
        "episode-1",
        EpisodeProjectionState.PENDING,
        projector_version="projector-test-v1",
        at=NOW + 2,
    ) == "pending"
    assert repo.set_projection_state(
        "episode-1",
        EpisodeProjectionState.ERROR,
        projector_version="projector-test-v1",
        at=NOW + 3,
    ) == "error"
    assert repo.set_projection_state(
        "episode-1",
        EpisodeProjectionState.PENDING,
        projector_version="projector-test-v1",
        at=NOW + 4,
    ) == "pending"
    assert repo.set_projection_state(
        "episode-1",
        EpisodeProjectionState.VALIDATED,
        at=NOW + 5,
    ) == "projection_required"

    assert repo.store_projection(
        proposal("episode-1", "turn-1"),
        revision_key="revision-1",
        created_at=NOW + 6,
    ).status == "stored"
    private = repo.get_episode_private("episode-1")
    open_item = next(
        item
        for item in private["items"]
        if item["kind"] == EpisodeItemKind.OPEN_QUESTION.value
    )
    assert repo.transition_item(
        open_item["item_key"],
        EpisodeItemLifecycle.RESOLVED,
        at=NOW + 7,
    ) == "resolved"
    assert repo.transition_item(
        open_item["item_key"],
        EpisodeItemLifecycle.ACTIVE,
        at=NOW + 8,
    ) == "active"
    assert repo.transition_episode(
        "episode-1",
        EpisodeLifecycle.DELETED,
        at=NOW + 9,
    ) == "invalid_transition"
    assert repo.delete_episode("episode-1", at=NOW + 10) == "deleted"


def test_reordered_turns_and_callback_to_open_episode_fail_closed(tmp_path: Path):
    repo = repository(tmp_path)
    assert repo.record_assignment(
        candidate("turn-1", at=NOW),
        seed("episode-1"),
    ).status == "stored"
    assert repo.record_assignment(
        candidate("turn-old", at=NOW - 1),
        continuation("episode-1"),
    ).status == "reordered"
    assert repo.transition_episode(
        "episode-1",
        EpisodeLifecycle.DORMANT,
        at=NOW - 1,
    ) == "reordered"

    callback = EpisodeAssignment(
        episode_key="callback",
        relation=EpisodeRelation.CALLBACK,
        quality=AssignmentQuality.EXPLICIT_ANCHOR,
        related_episode_key="episode-1",
    )
    assert repo.record_assignment(
        candidate("callback-turn", at=NOW + 1),
        callback,
    ).status == "related_not_dormant"


def test_lexical_tokens_and_freshness_are_deterministic():
    assert lexical_tokens("发布计划") == lexical_tokens(" 发布计划 ")
    assert "发布" in lexical_tokens("发布计划")
    assert freshness_for(NOW, NOW + 60).value == "active"
    assert freshness_for(NOW, NOW + 31 * 86400).value == "aging"
    assert freshness_for(NOW, NOW + 181 * 86400).value == "archival"

from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from qq_hermes_bridge import chat_archive
from qq_hermes_bridge.episodic_memory_contracts import (
    AssignmentQuality,
    EpisodeAssignment,
    EpisodeLifecycle,
    EpisodeProjectionState,
    EpisodeRelation,
)
from qq_hermes_bridge.episodic_memory_outcome_projector import (
    OutcomeAnchoredExtractiveEpisodeProjector,
)
from qq_hermes_bridge.episodic_memory_projection_service import (
    EpisodicMemoryProjectionService,
)
from qq_hermes_bridge.episodic_memory_reconciliation import (
    RECONCILIATION_SOURCE,
    EpisodicMemoryReconciliationCoordinator,
    EpisodicMemoryReconciliationService,
    EpisodicReconciliationPolicy,
)
from qq_hermes_bridge.episodic_memory_service import EpisodicMemoryService
from qq_hermes_bridge.episodic_memory_source_reader import (
    EpisodicMemorySourceReader,
    SOURCE_CANDIDATE_VERSION,
)


GROUP_ID = 101
OTHER_GROUP_ID = 202
USER_ID = 301
SECRET = b"invented-reconciliation-secret"
NOW = datetime(2027, 2, 3, 4, 5, 6, tzinfo=timezone.utc)


def event(
    message_id: int,
    text: str,
    *,
    user_id: int = USER_ID,
    when: datetime = NOW,
) -> dict[str, object]:
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": GROUP_ID,
        "user_id": user_id,
        "self_id": 999,
        "message_id": message_id,
        "time": when.timestamp(),
        "sender": {"nickname": "Invented member"},
        "message": [{"type": "text", "data": {"text": text}}],
    }


def archive_setup(tmp_path: Path):
    root = tmp_path / "archives"
    config = chat_archive.config_from_values(
        "true",
        "jsonl",
        str(root),
        "12000",
    )
    return config, chat_archive.ChatArchive(config, now_fn=lambda: NOW), root


def source_record(current: dict[str, object]) -> chat_archive.ArchiveRecord:
    record = chat_archive.inbound_record(
        current,
        bot_id=999,
        max_text_chars=12000,
        now_fn=lambda: NOW,
    )
    assert record is not None
    return record


def assignment(episode_key: str, relation: EpisodeRelation) -> EpisodeAssignment:
    return EpisodeAssignment(
        episode_key=episode_key,
        relation=relation,
        quality=(
            AssignmentQuality.NEW_TOPIC
            if relation is EpisodeRelation.SEED
            else AssignmentQuality.STRONG_TOPIC
        ),
        reason_codes=("reconciliation_fixture",),
    )


def legacy_candidate(
    service: EpisodicMemoryService,
    current: dict[str, object],
):
    record = source_record(current)
    candidate = service.candidate(
        group_id=GROUP_ID,
        turn_id=record.message_id,
        user_id=record.user_id,
        speaker_label=record.name,
        text=record.text,
        observed_at=datetime.fromisoformat(record.ts).timestamp(),
        segment_types=record.segment_types,
    )
    assert candidate is not None
    assert candidate.candidate_version == "episode-turn-v1"
    return candidate


def test_archive_batch_checkpoint_append_partial_and_replacement(tmp_path: Path) -> None:
    config, archive, root = archive_setup(tmp_path)
    first = event(1, "Invented first topic")
    second = event(2, "Invented second topic", when=NOW + timedelta(seconds=1))
    assert archive.archive_inbound(first, bot_id=999) == "stored"
    assert archive.archive_inbound(second, bot_id=999) == "stored"

    batch1 = chat_archive.read_group_jsonl_batch(
        config,
        GROUP_ID,
        max_records=1,
    )
    assert batch1.status == "ok"
    assert len(batch1.entries) == 1
    assert batch1.complete is False
    assert "Invented" not in repr(batch1)
    batch2 = chat_archive.read_group_jsonl_batch(
        config,
        GROUP_ID,
        batch1.checkpoint,
        max_records=1,
    )
    assert len(batch2.entries) == 1
    batch3 = chat_archive.read_group_jsonl_batch(
        config,
        GROUP_ID,
        batch2.checkpoint,
    )
    assert batch3.status == "empty"
    assert batch3.complete is True

    third = event(3, "Invented appended topic", when=NOW + timedelta(seconds=2))
    assert archive.archive_inbound(third, bot_id=999) == "stored"
    appended = chat_archive.read_group_jsonl_batch(
        config,
        GROUP_ID,
        batch3.checkpoint,
    )
    assert [entry.record.message_id for entry in appended.entries] == ["3"]

    path = root / str(GROUP_ID) / "2027-02" / "2027-02-03.jsonl"
    complete_checkpoint = appended.checkpoint
    with path.open("ab") as handle:
        handle.write(b'{"ts":"partial"')
    partial = chat_archive.read_group_jsonl_batch(
        config,
        GROUP_ID,
        complete_checkpoint,
    )
    assert partial.status == "partial"
    assert partial.entries == ()
    assert partial.checkpoint == complete_checkpoint

    original = path.read_bytes().split(b'{"ts":"partial"', 1)[0]
    path.unlink()
    path.write_bytes(original)
    os.chmod(path, 0o600)
    replaced = chat_archive.read_group_jsonl_batch(
        config,
        GROUP_ID,
        complete_checkpoint,
    )
    assert replaced.status == "empty"
    assert replaced.entries == ()

    path.write_bytes(original.splitlines(keepends=True)[0])
    os.chmod(path, 0o600)
    truncated = chat_archive.read_group_jsonl_batch(
        config,
        GROUP_ID,
        complete_checkpoint,
    )
    assert len(truncated.entries) == 1


def test_archive_batch_rejects_cross_group_and_unsafe_hardlink(tmp_path: Path) -> None:
    config, archive, root = archive_setup(tmp_path)
    assert archive.archive_inbound(event(10, "Invented safe row"), bot_id=999) == "stored"
    path = root / str(GROUP_ID) / "2027-02" / "2027-02-03.jsonl"
    foreign = path.read_bytes().replace(b'"group_id":101', b'"group_id":202')
    path.write_bytes(foreign)
    os.chmod(path, 0o600)
    assert chat_archive.read_group_jsonl_batch(config, GROUP_ID).status == "malformed"

    path.unlink()
    source = tmp_path / "source.jsonl"
    source.write_bytes(foreign.replace(b'"group_id":202', b'"group_id":101'))
    os.chmod(source, 0o600)
    os.link(source, path)
    assert chat_archive.read_group_jsonl_batch(config, GROUP_ID).status == "unsafe"


def test_crash_gap_replay_converges_and_resumes_from_checkpoint(tmp_path: Path) -> None:
    config, archive, _root = archive_setup(tmp_path)
    first = event(20, "Invented release checklist")
    second = event(21, "Invented rollback checklist", when=NOW + timedelta(seconds=1))
    assert archive.archive_inbound(first, bot_id=999) == "stored"
    assert archive.archive_inbound(second, bot_id=999) == "stored"
    episodic = EpisodicMemoryService(tmp_path / "groups", key_secret=SECRET)
    policy = EpisodicReconciliationPolicy(max_records_per_batch=1)

    first_service = EpisodicMemoryReconciliationService(
        episodic,
        config,
        policy=policy,
    )
    first_result = first_service.reconcile_group(GROUP_ID)
    assert first_result.stored_count == 1
    assert first_result.more_available is True
    repository = episodic.repository_for_group(GROUP_ID)
    state = repository.get_index_state(RECONCILIATION_SOURCE)
    assert state is not None
    assert state.rebuild_state == "partial"

    restarted_episodic = EpisodicMemoryService(
        tmp_path / "groups",
        key_secret=SECRET,
    )
    restarted = EpisodicMemoryReconciliationService(
        restarted_episodic,
        config,
        policy=policy,
    )
    second_result = restarted.reconcile_group(GROUP_ID)
    assert second_result.stored_count == 1
    final = restarted.reconcile_group(GROUP_ID)
    assert final.status == "empty"
    assert final.more_available is False
    final_state = restarted_episodic.repository_for_group(
        GROUP_ID
    ).get_index_state(RECONCILIATION_SOURCE)
    assert final_state is not None
    assert final_state.rebuild_state == "complete"
    details = restarted_episodic.repository_for_group(GROUP_ID).export_private()
    assert len(details["turns"]) == 2
    assert {turn["candidate_version"] for turn in details["turns"]} == {
        SOURCE_CANDIDATE_VERSION
    }


def test_legacy_upgrade_recovers_only_source_unsupported_rejection(tmp_path: Path) -> None:
    config, archive, _root = archive_setup(tmp_path)
    first = event(30, "Invented release plan")
    second = event(31, "Invented release plan followup", when=NOW + timedelta(seconds=1))
    assert archive.archive_inbound(first, bot_id=999) == "stored"
    assert archive.archive_inbound(second, bot_id=999) == "stored"
    episodic = EpisodicMemoryService(tmp_path / "groups", key_secret=SECRET)
    repository = episodic.repository_for_group(GROUP_ID)
    episode_key = "legacy-episode"
    assert repository.record_assignment(
        legacy_candidate(episodic, first),
        assignment(episode_key, EpisodeRelation.SEED),
    ).status == "stored"
    assert repository.record_assignment(
        legacy_candidate(episodic, second),
        assignment(episode_key, EpisodeRelation.CONTINUATION),
    ).status == "stored"
    assert repository.transition_episode(
        episode_key,
        EpisodeLifecycle.DORMANT,
        at=(NOW + timedelta(seconds=2)).timestamp(),
    ) == "dormant"
    assert repository.set_projection_state(
        episode_key,
        EpisodeProjectionState.PENDING,
    ) == "pending"
    assert repository.set_projection_state(
        episode_key,
        EpisodeProjectionState.REJECTED,
    ) == "rejected"

    result = EpisodicMemoryReconciliationService(episodic, config).reconcile_group(
        GROUP_ID
    )
    assert result.upgraded_count == 2
    assert result.projection_reset_count == 1
    private = repository.get_episode_private(episode_key)
    assert private is not None
    assert private["episode"]["projection_state"] == "absent"
    assert {turn["candidate_version"] for turn in private["turns"]} == {
        SOURCE_CANDIDATE_VERSION
    }


def test_legacy_upgrade_does_not_reopen_projector_rejection_or_deleted_episode(
    tmp_path: Path,
) -> None:
    config, archive, _root = archive_setup(tmp_path)
    projected = event(40, "Invented projector rejection")
    deleted = event(41, "Invented deleted history", when=NOW + timedelta(seconds=1))
    assert archive.archive_inbound(projected, bot_id=999) == "stored"
    assert archive.archive_inbound(deleted, bot_id=999) == "stored"
    episodic = EpisodicMemoryService(tmp_path / "groups", key_secret=SECRET)
    repository = episodic.repository_for_group(GROUP_ID)
    assert repository.record_assignment(
        legacy_candidate(episodic, projected),
        assignment("semantic-rejected", EpisodeRelation.SEED),
    ).status == "stored"
    assert repository.transition_episode(
        "semantic-rejected",
        EpisodeLifecycle.DORMANT,
        at=(NOW + timedelta(seconds=2)).timestamp(),
    ) == "dormant"
    assert repository.set_projection_state(
        "semantic-rejected",
        EpisodeProjectionState.PENDING,
        projector_version="invented-projector-v1",
    ) == "pending"
    assert repository.set_projection_state(
        "semantic-rejected",
        EpisodeProjectionState.REJECTED,
        projector_version="invented-projector-v1",
    ) == "rejected"
    assert repository.record_assignment(
        legacy_candidate(episodic, deleted),
        assignment("deleted-episode", EpisodeRelation.SEED),
    ).status == "stored"
    assert repository.delete_episode("deleted-episode") == "deleted"

    result = EpisodicMemoryReconciliationService(episodic, config).reconcile_group(
        GROUP_ID
    )
    assert result.upgraded_count == 1
    semantic = repository.get_episode_private("semantic-rejected")
    removed = repository.get_episode_private("deleted-episode")
    assert semantic is not None
    assert semantic["episode"]["projection_state"] == "rejected"
    assert removed is not None
    assert removed["episode"]["lifecycle"] == "deleted"
    assert removed["turns"][0]["candidate_version"] == "episode-turn-v1"


def test_projection_leaves_legacy_unsupported_episode_recoverable(tmp_path: Path) -> None:
    config, archive, _root = archive_setup(tmp_path)
    current = event(50, "Invented legacy source")
    assert archive.archive_inbound(current, bot_id=999) == "stored"
    episodic = EpisodicMemoryService(tmp_path / "groups", key_secret=SECRET)
    repository = episodic.repository_for_group(GROUP_ID)
    assert repository.record_assignment(
        legacy_candidate(episodic, current),
        assignment("legacy-project", EpisodeRelation.SEED),
    ).status == "stored"
    assert repository.transition_episode(
        "legacy-project",
        EpisodeLifecycle.DORMANT,
        at=(NOW + timedelta(seconds=1)).timestamp(),
    ) == "dormant"
    projection = EpisodicMemoryProjectionService(
        episodic,
        EpisodicMemorySourceReader(config, keyer=episodic.opaque_key),
        OutcomeAnchoredExtractiveEpisodeProjector(),
    ).project_group(GROUP_ID)
    assert projection.rejected_count == 1
    private = repository.get_episode_private("legacy-project")
    assert private is not None
    assert private["episode"]["projection_state"] == "absent"


def test_coordinator_coalesces_converges_and_observes_aggregates(tmp_path: Path) -> None:
    config, archive, _root = archive_setup(tmp_path)
    for index in range(3):
        assert archive.archive_inbound(
            event(
                60 + index,
                f"Invented coordinator row {index}",
                when=NOW + timedelta(seconds=index),
            ),
            bot_id=999,
        ) == "stored"
    episodic = EpisodicMemoryService(tmp_path / "groups", key_secret=SECRET)
    service = EpisodicMemoryReconciliationService(
        episodic,
        config,
        policy=EpisodicReconciliationPolicy(max_records_per_batch=1),
    )
    observations: list[dict[str, object]] = []
    projection_calls: list[int] = []
    coordinator = EpisodicMemoryReconciliationCoordinator(
        service,
        enabled=True,
        allowed_group_ids=frozenset({GROUP_ID}),
        observer=observations.append,
        projection_scheduler=projection_calls.append,
    )

    async def scenario() -> None:
        assert coordinator.schedule(GROUP_ID) == "queued"
        assert coordinator.schedule(GROUP_ID) == "coalesced"
        while coordinator.health()["pending_count"]:
            await asyncio.sleep(0)
        assert coordinator.schedule(OTHER_GROUP_ID) == "queued"
        await coordinator.shutdown(timeout_seconds=1.0)

    asyncio.run(scenario())
    assert episodic.repository_for_group(GROUP_ID).diagnostics().turn_count == 3
    assert projection_calls
    assert observations
    rendered = repr(observations)
    assert "Invented coordinator" not in rendered
    assert str(GROUP_ID) not in rendered
    assert all(item["content_hidden"] is True for item in observations)
    assert all(item["identifiers_hidden"] is True for item in observations)


def test_disabled_coordinator_and_cancelled_service_do_not_initialize_or_commit(
    tmp_path: Path,
) -> None:
    config, archive, _root = archive_setup(tmp_path)
    assert archive.archive_inbound(event(70, "Invented cancellation"), bot_id=999) == "stored"
    episodic = EpisodicMemoryService(tmp_path / "groups", key_secret=SECRET)
    service = EpisodicMemoryReconciliationService(episodic, config)
    disabled = EpisodicMemoryReconciliationCoordinator(
        service,
        enabled=False,
        allowed_group_ids=frozenset({GROUP_ID}),
    )
    assert disabled.schedule(GROUP_ID) == "disabled"
    result = service.reconcile_group(GROUP_ID, commit_allowed=lambda: False)
    assert result.status == "cancelled"
    repository = episodic.repository_for_group(GROUP_ID)
    assert repository.database_path.exists() is False
    assert repository.diagnostics().turn_count == 0

from __future__ import annotations

import asyncio
import threading
from pathlib import Path

from qq_hermes_bridge import episodic_memory_runtime
from qq_hermes_bridge.episodic_memory_service import (
    EpisodeLearnBatchResult,
    EpisodicMemoryCoordinator,
    EpisodicMemoryPolicy,
    EpisodicMemoryService,
)


NOW = 1_800_000_000.0
GROUP_ID = 101


def service(root: Path, **policy: object) -> EpisodicMemoryService:
    return EpisodicMemoryService(
        root,
        key_secret=b"invented-episode-secret-value",
        policy=EpisodicMemoryPolicy(**policy),
    )


def candidate(
    owner: EpisodicMemoryService,
    turn_id: str,
    text: str,
    at: float,
    *,
    user_id: int = 201,
    reply_target_id: str | None = None,
):
    value = owner.candidate(
        group_id=GROUP_ID,
        turn_id=turn_id,
        user_id=user_id,
        speaker_label="Invented member",
        text=text,
        observed_at=at,
        reply_target_id=reply_target_id,
        segment_types=("text",),
    )
    assert value is not None
    return value


def test_runtime_settings_default_off_and_intersect_active_groups() -> None:
    defaults = episodic_memory_runtime.load_episodic_memory_settings(
        {},
        allowed_group_ids={101, 202},
    )
    assert defaults.learning_enabled is False
    assert defaults.allowed_group_ids == frozenset()
    assert defaults.max_pending_global == 64
    assert defaults.max_pending_per_group == 16
    assert defaults.max_batch_turns == 12
    assert defaults.max_batch_chars == 6000
    assert defaults.batch_window_seconds == 0.15

    enabled = episodic_memory_runtime.load_episodic_memory_settings(
        {
            "EPISODIC_MEMORY_LEARNING_ENABLED": "true",
            "EPISODIC_MEMORY_ALLOWED_GROUP_IDS": "101,303",
        },
        allowed_group_ids={101, 202},
    )
    assert enabled.learning_active(101) is True
    assert enabled.learning_active(303) is False
    assert enabled.allowed_group_ids == frozenset({101})
    assert 101 not in enabled.safe_summary().values()


def test_candidate_is_group_scoped_private_and_rejects_secrets(tmp_path: Path) -> None:
    owner = service(tmp_path)
    first = candidate(owner, "turn-1", "发布计划继续确认", NOW)
    foreign = owner.candidate(
        group_id=202,
        turn_id="turn-1",
        user_id=201,
        speaker_label="Invented member",
        text="发布计划继续确认",
        observed_at=NOW,
    )
    assert foreign is not None
    assert first.turn_key != foreign.turn_key
    assert first.speaker_key != foreign.speaker_key
    assert "发布计划" not in repr(first)
    assert "turn-1" not in repr(first)
    assert owner.candidate(
        group_id=GROUP_ID,
        turn_id="secret",
        user_id=201,
        speaker_label="Invented member",
        text="api_key=sk-invented-only-123456789",
        observed_at=NOW,
    ) is None


def test_learning_continues_one_episode_and_persists_restart_topic_sketch(
    tmp_path: Path,
) -> None:
    owner = service(tmp_path)
    result = owner.learn_batch(
        (
            candidate(owner, "turn-1", "北区发布计划和回滚安排", NOW),
            candidate(owner, "turn-2", "北区发布计划继续确认回滚安排", NOW + 30),
        )
    )
    assert result.status == "stored"
    assert result.stored_count == 2
    repository = owner.repository_for_group(GROUP_ID)
    diagnostics = repository.diagnostics()
    assert diagnostics.episode_count == 1
    assert diagnostics.turn_count == 2

    restarted = service(tmp_path).repository_for_group(GROUP_ID)
    snapshot = restarted.segmentation_context(now=NOW + 60)
    assert len(snapshot.episodes) == 1
    assert len(snapshot.episodes[0].turn_keys) == 2
    assert snapshot.episodes[0].topic_terms


def test_gap_creates_linked_callback_and_dormants_previous_episode(tmp_path: Path) -> None:
    owner = service(tmp_path)
    result = owner.learn_batch(
        (
            candidate(owner, "turn-1", "旧版迁移计划和数据校验", NOW),
            candidate(
                owner,
                "turn-2",
                "旧版迁移计划的数据校验继续处理",
                NOW + 20 * 60 + 1,
            ),
        )
    )
    assert result.stored_count == 2
    repository = owner.repository_for_group(GROUP_ID)
    rows = repository.list_private()
    assert len(rows) == 2
    assert {row["lifecycle"] for row in rows} == {"open", "dormant"}
    current = next(row for row in rows if row["lifecycle"] == "open")
    details = repository.get_episode_private(str(current["episode_key"]))
    assert details is not None
    assert len(details["links"]) == 1
    assert details["links"][0]["relation"] == "callback"


def test_reordered_candidate_is_rejected_without_extra_episode(tmp_path: Path) -> None:
    owner = service(tmp_path)
    assert owner.learn_batch(
        (candidate(owner, "newer", "发布计划和回滚安排", NOW + 60),)
    ).stored_count == 1
    result = owner.learn_batch(
        (candidate(owner, "older", "发布计划和回滚安排", NOW),)
    )
    assert result.rejected_count == 1
    assert owner.repository_for_group(GROUP_ID).diagnostics().episode_count == 1


def test_participant_deletion_removes_source_linked_structural_tokens(
    tmp_path: Path,
) -> None:
    owner = service(tmp_path)
    learned = candidate(owner, "turn-1", "唯一虚构专题标识", NOW)
    assert owner.learn_batch((learned,)).stored_count == 1
    repository = owner.repository_for_group(GROUP_ID)
    assert repository.segmentation_context(now=NOW + 1).episodes[0].topic_terms

    assert repository.delete_participant(learned.speaker_key, at=NOW + 2) == 1
    snapshot = repository.segmentation_context(now=NOW + 3)
    assert snapshot.episodes[0].topic_terms == ()
    assert snapshot.episodes[0].turn_keys == ()


def test_coordinator_capacity_is_independent_and_shutdown_clears_work(
    tmp_path: Path,
) -> None:
    async def scenario() -> None:
        owner = service(
            tmp_path,
            max_pending_global=1,
            max_pending_per_group=1,
            batch_window_seconds=0.05,
        )
        observations: list[dict[str, object]] = []
        coordinator = EpisodicMemoryCoordinator(
            owner,
            enabled=True,
            allowed_group_ids=frozenset({GROUP_ID}),
            observer=observations.append,
        )
        assert coordinator.schedule(
            candidate(owner, "turn-1", "发布计划和回滚安排", NOW)
        ) == "queued"
        assert coordinator.schedule(
            candidate(owner, "turn-2", "第二条不会进入队列", NOW + 1)
        ) == "busy"
        await coordinator.shutdown(timeout_seconds=1.0)
        health = coordinator.health()
        assert health["pending_count"] == 0
        assert health["allowlist_count"] == 1
        assert all("group" not in key for item in observations for key in item)

    asyncio.run(scenario())

def test_active_structural_batch_keeps_global_and_group_capacity_reserved(
    tmp_path: Path,
    monkeypatch,
) -> None:
    owner = service(
        tmp_path,
        max_pending_global=2,
        max_pending_per_group=2,
        batch_window_seconds=0.0,
    )
    entered = threading.Event()
    release = threading.Event()

    def blocked(candidates):
        entered.set()
        assert release.wait(2)
        return EpisodeLearnBatchResult(
            "stored",
            candidate_count=len(candidates),
            stored_count=len(candidates),
        )

    monkeypatch.setattr(owner, "learn_batch", blocked)

    async def scenario() -> None:
        coordinator = EpisodicMemoryCoordinator(
            owner,
            enabled=True,
            allowed_group_ids=frozenset({GROUP_ID}),
        )
        assert coordinator.schedule(
            candidate(owner, "turn-active", "发布计划", NOW)
        ) == "queued"
        assert await asyncio.to_thread(entered.wait, 1)
        assert coordinator.schedule(
            candidate(owner, "turn-queued", "回滚计划", NOW + 1)
        ) == "queued"
        assert coordinator.schedule(
            candidate(owner, "turn-busy", "第三个任务", NOW + 2)
        ) == "busy"
        assert coordinator.health()["pending_count"] == 2
        await coordinator.shutdown(timeout_seconds=0)
        assert coordinator.health()["counters"]["cancelled"] == 1
        release.set()

    asyncio.run(scenario())


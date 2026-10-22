from __future__ import annotations

import asyncio
import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path

import pytest

from qq_hermes_bridge import chat_archive
from qq_hermes_bridge.episodic_memory_contracts import (
    EpisodeDirection,
    EpisodeLifecycle,
    EpisodeProjectionState,
    EpisodeRelation,
)
from qq_hermes_bridge.episodic_memory_host_projector import (
    HOST_OUTPUT_SCHEMA_VERSION,
    HostSkeletonEpisodeProjector,
    build_host_projection_skeleton,
)
from qq_hermes_bridge.episodic_memory_outcome_projector import (
    OutcomeAnchoredExtractiveEpisodeProjector,
)
from qq_hermes_bridge.episodic_memory_repository import ProjectionStoreResult
from qq_hermes_bridge.episodic_memory_projection_service import (
    EpisodicMemoryProjectionCoordinator,
    EpisodicMemoryProjectionService,
    EpisodicProjectionPolicy,
    ProjectionBatchResult,
)
from qq_hermes_bridge.episodic_memory_projector import (
    PROJECTOR_SCHEMA_VERSION,
    PROJECTOR_VERSION_V1,
    PROJECTOR_VERSION_V2,
    ProjectionProviderResult,
    SemanticEpisodeProjector,
    build_projection_prompt,
    parse_projection_output,
)
from qq_hermes_bridge.episodic_memory_service import EpisodicMemoryService
from qq_hermes_bridge.episodic_memory_source_reader import (
    EpisodicMemorySourceReader,
    ProjectionSourceSnapshot,
    ProjectionSourceTurn,
    SOURCE_CANDIDATE_VERSION,
    source_digest_v2,
)


GROUP_ID = 101
USER_ID = 201
NOW = datetime(2026, 9, 5, 12, 30, tzinfo=timezone.utc)
SECRET = b"invented-episodic-projection-secret"


def event(text: str, *, message_id: int = 880001) -> dict[str, object]:
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": GROUP_ID,
        "user_id": USER_ID,
        "self_id": 999,
        "message_id": message_id,
        "time": NOW.timestamp(),
        "sender": {"nickname": "Invented member"},
        "message": [{"type": "text", "data": {"text": text}}],
    }


def prepared_episode(
    tmp_path: Path,
    *,
    source_text: str = "发布计划还需要确认回滚步骤吗？",
    candidate_text: str = "发布计划确认回滚步骤",
):
    tmp_path.mkdir(parents=True, exist_ok=True)
    os.chmod(tmp_path, 0o700)
    archive_root = tmp_path / "archives"
    archive_config = chat_archive.config_from_values(
        "true",
        "jsonl",
        str(archive_root),
        "12000",
    )
    archive = chat_archive.ChatArchive(archive_config, now_fn=lambda: NOW)
    current = event(source_text)
    record = chat_archive.inbound_record(
        current,
        bot_id=999,
        max_text_chars=archive_config.max_text_chars,
        now_fn=lambda: NOW,
    )
    assert record is not None
    assert archive.archive_inbound(current, bot_id=999) == "stored"

    episodic = EpisodicMemoryService(
        tmp_path / "groups",
        key_secret=SECRET,
    )
    observed_at = datetime.fromisoformat(record.ts).timestamp()
    candidate = episodic.candidate(
        group_id=GROUP_ID,
        turn_id=record.message_id,
        user_id=record.user_id,
        speaker_label=record.name,
        text=candidate_text,
        observed_at=observed_at,
        segment_types=record.segment_types,
        source_text=record.text,
        source_segment_types=record.segment_types,
    )
    assert candidate is not None
    assert candidate.candidate_version == SOURCE_CANDIDATE_VERSION
    assert candidate.source_digest
    learned = episodic.learn_batch((candidate,))
    assert learned.stored_count == 1
    repository = episodic.repository_for_group(GROUP_ID)
    private = repository.list_private()
    assert len(private) == 1
    episode_key = str(private[0]["episode_key"])
    assert repository.transition_episode(
        episode_key,
        EpisodeLifecycle.DORMANT,
        at=observed_at + 1,
    ) == "dormant"
    reader = EpisodicMemorySourceReader(
        archive_config,
        keyer=episodic.opaque_key,
    )
    work = repository.projection_candidates()
    assert len(work) == 1
    archive_path = (
        archive_root
        / str(GROUP_ID)
        / record.month
        / f"{record.day}.jsonl"
    )
    return episodic, repository, reader, work[0], archive_path


def valid_output(snapshot: ProjectionSourceSnapshot) -> str:
    source = snapshot.turns[0].alias
    return json.dumps(
        {
            "schema_version": PROJECTOR_SCHEMA_VERSION,
            "topic": "发布计划",
            "summary": "群里讨论了发布计划和回滚步骤。",
            "sources": [source],
            "items": [
                {
                    "ref": "i01",
                    "kind": "open_question",
                    "text": "回滚步骤仍需确认。",
                    "sources": [source],
                }
            ],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )


def test_source_digest_and_source_contracts_fail_closed() -> None:
    assert source_digest_v2(
        speaker_key="speaker",
        text="text",
        observed_at=float("inf"),
        direction="inbound",
        segment_types=("text",),
    ) == ""
    assert source_digest_v2(
        speaker_key="speaker",
        text="text",
        observed_at=10**10000,
        direction="inbound",
        segment_types=("text",),
    ) == ""
    with pytest.raises(ValueError):
        ProjectionSourceTurn(
            alias="foreign",
            turn_key="turn",
            speaker_alias="p01",
            text="private",
            observed_at=NOW.timestamp(),
            direction=EpisodeDirection.INBOUND,
            relation=EpisodeRelation.SEED,
        )


def test_source_reader_reconstructs_exact_v2_and_bounds_long_text(
    tmp_path: Path,
) -> None:
    episodic, _repository, reader, work, _path = prepared_episode(
        tmp_path,
        source_text="长" * 8500,
        candidate_text="长文本发布计划",
    )
    result = reader.read(work)
    assert result.status == "ok"
    assert result.snapshot is not None
    assert result.source_count == 1
    assert result.truncated_count == 1
    assert len(result.snapshot.turns[0].text) == 8000
    rendered = repr(result.snapshot)
    assert "长" not in rendered
    assert str(GROUP_ID) not in rendered
    assert episodic.opaque_key(GROUP_ID, "turn", "880001") not in rendered


def test_source_reader_rejects_missing_mismatch_and_legacy_v1(
    tmp_path: Path,
) -> None:
    _episodic, _repository, reader, work, archive_path = prepared_episode(tmp_path)
    original = json.loads(archive_path.read_text(encoding="utf-8"))
    original["text"] = "被修改的归档正文"
    archive_path.write_text(
        json.dumps(original, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    os.chmod(archive_path, 0o600)
    assert reader.read(work).status == "mismatch"

    missing_root = tmp_path / "missing-case"
    _e2, _r2, reader2, work2, missing_path = prepared_episode(missing_root)
    missing_path.unlink()
    assert reader2.read(work2).status in {"missing", "unsafe"}

    legacy_root = tmp_path / "legacy-case"
    legacy_root.mkdir()
    os.chmod(legacy_root, 0o700)
    archive_config = chat_archive.config_from_values(
        "true", "jsonl", str(legacy_root / "archives"), "12000"
    )
    archive = chat_archive.ChatArchive(archive_config, now_fn=lambda: NOW)
    current = event("旧结构片段", message_id=880002)
    assert archive.archive_inbound(current, bot_id=999) == "stored"
    episodic = EpisodicMemoryService(legacy_root / "groups", key_secret=SECRET)
    candidate = episodic.candidate(
        group_id=GROUP_ID,
        turn_id="880002",
        user_id=USER_ID,
        speaker_label="Invented member",
        text="旧结构片段",
        observed_at=NOW.timestamp(),
        segment_types=("text",),
    )
    assert candidate is not None
    assert candidate.candidate_version == "episode-turn-v1"
    assert episodic.learn_batch((candidate,)).stored_count == 1
    repository = episodic.repository_for_group(GROUP_ID)
    episode_key = str(repository.list_private()[0]["episode_key"])
    assert repository.transition_episode(
        episode_key, EpisodeLifecycle.DORMANT, at=NOW.timestamp() + 1
    ) == "dormant"
    legacy_work = repository.projection_candidates()[0]
    legacy_reader = EpisodicMemorySourceReader(
        archive_config, keyer=episodic.opaque_key
    )
    assert legacy_reader.read(legacy_work).status == "unsupported"


def test_projector_accepts_exact_json_and_rejects_hostile_outputs(
    tmp_path: Path,
) -> None:
    _episodic, _repository, reader, work, _path = prepared_episode(tmp_path)
    snapshot = reader.read(work).snapshot
    assert snapshot is not None
    accepted = parse_projection_output(valid_output(snapshot), snapshot=snapshot)
    assert accepted.status == "ok"
    assert accepted.proposal is not None
    assert accepted.item_count == 1
    assert "回滚步骤" not in repr(accepted)
    assert snapshot.turns[0].turn_key not in repr(accepted.proposal)

    duplicate = (
        '{"schema_version":"episode-projection-v1","topic":"a","topic":"b",'
        '"summary":"s","sources":["s01"],"items":[]}'
    )
    assert parse_projection_output(duplicate, snapshot=snapshot).status == "malformed"
    extra = json.loads(valid_output(snapshot))
    extra["confidence"] = 1
    assert parse_projection_output(
        json.dumps(extra, ensure_ascii=False), snapshot=snapshot
    ).status == "malformed"
    foreign = json.loads(valid_output(snapshot))
    foreign["sources"] = ["s99"]
    assert parse_projection_output(
        json.dumps(foreign, ensure_ascii=False), snapshot=snapshot
    ).status == "malformed"
    secret = json.loads(valid_output(snapshot))
    secret["summary"] = "api_key=sk-invented-only-123456789"
    assert parse_projection_output(
        json.dumps(secret, ensure_ascii=False), snapshot=snapshot
    ).status == "rejected_secret"
    assert parse_projection_output("{}", snapshot=object()).status == "malformed"


def test_prompt_versions_are_explicit_and_v2_freezes_strict_item_rules(
    tmp_path: Path,
) -> None:
    _episodic, _repository, reader, work, _path = prepared_episode(tmp_path)
    snapshot = reader.read(work).snapshot
    assert snapshot is not None

    v1 = build_projection_prompt(
        snapshot,
        projector_version=PROJECTOR_VERSION_V1,
    )
    v2 = build_projection_prompt(
        snapshot,
        projector_version=PROJECTOR_VERSION_V2,
    )
    assert v1 != v2
    for fragment in (
        "纯 ASCII 的 i01",
        "最小来源集合",
        "仍保留该问题并另外写 outcome",
        "summary 只突出更正后的当前状态",
        "items 必须为空",
        "排除无关插话",
    ):
        assert fragment in v2
    assert fragment not in v1

    prompts: list[str] = []

    def generator(prompt: str, _group_id: int) -> ProjectionProviderResult:
        prompts.append(prompt)
        return ProjectionProviderResult("ok", valid_output(snapshot))

    result = SemanticEpisodeProjector(
        generator,
        version=PROJECTOR_VERSION_V2,
    ).project(snapshot)
    assert result.status == "ok"
    assert prompts == [v2]
    with pytest.raises(ValueError, match="invalid projector version"):
        SemanticEpisodeProjector(generator, version="episodic-projector-v3")
    with pytest.raises(ValueError, match="invalid projector version"):
        build_projection_prompt(snapshot, projector_version="unknown")


def test_projection_service_stores_once_and_never_retries_same_revision(
    tmp_path: Path,
) -> None:
    episodic, repository, reader, work, _path = prepared_episode(tmp_path)
    snapshot = reader.read(work).snapshot
    assert snapshot is not None
    calls: list[str] = []

    def generator(prompt: str, group_id: int) -> ProjectionProviderResult:
        assert group_id == GROUP_ID
        assert "发布计划" in prompt
        calls.append(prompt)
        return ProjectionProviderResult("ok", valid_output(snapshot))

    projector = SemanticEpisodeProjector(generator)
    service = EpisodicMemoryProjectionService(episodic, reader, projector)
    first = service.project_group(GROUP_ID)
    assert first.status == "stored"
    assert first.attempted_count == 1
    assert first.stored_count == 1
    private = repository.get_episode_private(
        str(repository.list_private()[0]["episode_key"])
    )
    assert private is not None
    assert private["episode"]["projection_state"] == "validated"
    assert len(calls) == 1

    second = service.project_group(GROUP_ID)
    assert second.status == "duplicate"
    assert second.attempted_count == 0
    assert len(calls) == 1


def test_provider_error_defers_retry_for_absent_revision(
    tmp_path: Path,
) -> None:
    episodic, repository, reader, _work, _path = prepared_episode(tmp_path)
    calls = 0

    def generator(_prompt: str, _group_id: int) -> ProjectionProviderResult:
        nonlocal calls
        calls += 1
        return ProjectionProviderResult("error")

    service = EpisodicMemoryProjectionService(
        episodic,
        reader,
        SemanticEpisodeProjector(generator),
    )
    first = service.project_group(GROUP_ID)
    assert first.status == "error"
    assert first.error_count == 1
    assert calls == 1
    private = repository.get_episode_private(
        str(repository.list_private()[0]["episode_key"])
    )
    assert private is not None
    assert private["episode"]["projection_state"] == "error"
    assert service.project_group(GROUP_ID).status == "empty"
    assert calls == 1


def test_stale_initial_commit_leaves_terminal_rejected_state(
    tmp_path: Path,
    monkeypatch,
) -> None:
    episodic, repository, reader, work, _path = prepared_episode(tmp_path)
    snapshot = reader.read(work).snapshot
    assert snapshot is not None
    monkeypatch.setattr(
        repository,
        "store_projection",
        lambda *_args, **_kwargs: ProjectionStoreResult("stale_revision"),
    )
    service = EpisodicMemoryProjectionService(
        episodic,
        reader,
        SemanticEpisodeProjector(
            lambda _prompt, _group: ProjectionProviderResult(
                "ok", valid_output(snapshot)
            )
        ),
    )

    result = service.project_group(GROUP_ID)

    assert result.status == "rejected"
    assert result.rejected_count == 1
    episode_key = str(repository.list_private()[0]["episode_key"])
    private = repository.get_episode_private(episode_key)
    assert private is not None
    assert private["episode"]["projection_state"] == "rejected"
    assert private["items"] == []


def test_failed_replacement_preserves_previous_valid_revision(
    tmp_path: Path,
) -> None:
    episodic, repository, reader, work, archive_path = prepared_episode(tmp_path)
    snapshot = reader.read(work).snapshot
    assert snapshot is not None

    def generator(_prompt: str, _group_id: int) -> ProjectionProviderResult:
        return ProjectionProviderResult("ok", valid_output(snapshot))

    service = EpisodicMemoryProjectionService(
        episodic,
        reader,
        SemanticEpisodeProjector(generator),
    )
    assert service.project_group(GROUP_ID).status == "stored"
    episode_key = str(repository.list_private()[0]["episode_key"])
    before = repository.get_episode_private(episode_key)
    assert before is not None
    revision = before["episode"]["active_revision_key"]
    active_items = tuple(
        item["item_key"]
        for item in before["items"]
        if item["lifecycle"] == "active"
    )

    payload = json.loads(archive_path.read_text(encoding="utf-8"))
    payload["text"] = "归档内容被篡改"
    archive_path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    os.chmod(archive_path, 0o600)
    assert service.project_group(GROUP_ID).status == "rejected"
    after = repository.get_episode_private(episode_key)
    assert after is not None
    assert after["episode"]["active_revision_key"] == revision
    assert tuple(
        item["item_key"]
        for item in after["items"]
        if item["lifecycle"] == "active"
    ) == active_items


def test_projection_coordinator_counts_details_once_and_cancels_commit(
    tmp_path: Path,
    monkeypatch,
) -> None:
    episodic, _repository, reader, _work, _path = prepared_episode(tmp_path)
    service = EpisodicMemoryProjectionService(
        episodic,
        reader,
        SemanticEpisodeProjector(
            lambda _prompt, _group: ProjectionProviderResult("error")
        ),
        policy=EpisodicProjectionPolicy(
            max_pending_global=2,
            max_pending_per_group=2,
        ),
    )

    async def counts_scenario() -> None:
        monkeypatch.setattr(
            service,
            "project_group",
            lambda *_args, **_kwargs: ProjectionBatchResult(
                "stored",
                candidate_count=4,
                attempted_count=4,
                stored_count=2,
                duplicate_count=1,
                rejected_count=1,
                error_count=1,
            ),
        )
        coordinator = EpisodicMemoryProjectionCoordinator(
            service,
            enabled=True,
            allowed_group_ids=frozenset({GROUP_ID}),
        )
        assert coordinator.schedule(GROUP_ID) == "queued"
        await coordinator.shutdown(timeout_seconds=1)
        counters = coordinator.health()["counters"]
        assert counters["stored"] == 2
        assert counters["duplicate"] == 1
        assert counters["rejected"] == 1
        assert counters["error"] == 1

    asyncio.run(counts_scenario())

    entered = threading.Event()
    release = threading.Event()
    commit_states: list[bool] = []

    def blocked(
        _group_id: int,
        *,
        commit_allowed,
    ) -> ProjectionBatchResult:
        entered.set()
        assert release.wait(2)
        commit_states.append(commit_allowed())
        return ProjectionBatchResult("empty")

    monkeypatch.setattr(service, "project_group", blocked)

    async def cancellation_scenario() -> None:
        coordinator = EpisodicMemoryProjectionCoordinator(
            service,
            enabled=True,
            allowed_group_ids=frozenset({GROUP_ID}),
        )
        assert coordinator.schedule(GROUP_ID) == "queued"
        assert await asyncio.to_thread(entered.wait, 1)
        assert coordinator.schedule(GROUP_ID) == "queued"
        assert coordinator.schedule(GROUP_ID) == "busy"
        assert coordinator.health()["pending_count"] == 2
        shutdown = asyncio.create_task(coordinator.shutdown(timeout_seconds=0))
        await shutdown
        assert coordinator.health()["counters"]["cancelled"] == 1
        release.set()

    asyncio.run(cancellation_scenario())
    assert commit_states == [False]


def test_projection_service_accepts_exact_d11_projector_and_stores_locally(
    tmp_path: Path,
) -> None:
    episodic, repository, reader, _work, _path = prepared_episode(tmp_path)
    service = EpisodicMemoryProjectionService(
        episodic,
        reader,
        OutcomeAnchoredExtractiveEpisodeProjector(),
    )

    result = service.project_group(GROUP_ID)

    assert result.status == "stored"
    assert result.attempted_count == 1
    assert result.stored_count == 1
    assert result.error_count == 0
    private = repository.get_episode_private(
        str(repository.list_private()[0]["episode_key"])
    )
    assert private is not None
    assert private["episode"]["projection_state"] == "validated"
    assert private["episode"]["projector_version"] == (
        "episodic-projector-v5-outcome-anchored-extractive"
    )
    assert private["items"]
    assert service.project_group(GROUP_ID).status == "duplicate"


def test_projection_service_accepts_host_skeleton_and_abstention_is_terminal(
    tmp_path: Path,
) -> None:
    episodic, repository, reader, work, _path = prepared_episode(tmp_path)
    snapshot = reader.read(work).snapshot
    assert snapshot is not None
    skeleton = build_host_projection_skeleton(snapshot)
    payload = json.dumps(
        {
            "schema_version": HOST_OUTPUT_SCHEMA_VERSION,
            "topic": {"action": "abstain", "text": None},
            "summary": {"action": "emit", "text": "虚构摘要"},
            "fills": [
                {"ref": slot.ref, "action": "abstain", "text": None}
                for slot in skeleton.slots
            ],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    calls = 0

    def generator(_prompt: str, _group_id: int) -> ProjectionProviderResult:
        nonlocal calls
        calls += 1
        return ProjectionProviderResult("ok", payload)

    service = EpisodicMemoryProjectionService(
        episodic, reader, HostSkeletonEpisodeProjector(generator)
    )
    result = service.project_group(GROUP_ID)
    assert result.status == "rejected"
    assert result.rejected_count == 1
    assert calls == 1
    episode_key = str(repository.list_private()[0]["episode_key"])
    private = repository.get_episode_private(episode_key)
    assert private is not None
    assert private["episode"]["projection_state"] == "rejected"
    assert private["items"] == []
    assert service.project_group(GROUP_ID).status == "empty"
    assert calls == 1

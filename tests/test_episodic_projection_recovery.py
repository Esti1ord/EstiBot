from __future__ import annotations

import asyncio
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest

from qq_hermes_bridge import runtime_stats
from qq_hermes_bridge.episodic_memory_contracts import (
    EpisodeLifecycle,
    EpisodeProjectionState,
)
from qq_hermes_bridge.episodic_memory_projection_service import (
    RECOVERY_REPAIR_VERSION,
    EpisodicMemoryProjectionCoordinator,
    EpisodicMemoryProjectionService,
    EpisodicProjectionPolicy,
    ProjectionBatchResult,
    projection_revision_key,
)
from qq_hermes_bridge.episodic_memory_projector import (
    PROJECTOR_VERSION_V2,
    ProjectionProviderResult,
    SemanticEpisodeProjector,
    parse_projection_output,
)
from qq_hermes_bridge.episodic_memory_service import EpisodicMemoryService
from qq_hermes_bridge.episodic_memory_source_reader import SourceReadResult
from test_episodic_memory_projection import (
    GROUP_ID, NOW, SECRET, prepared_episode, valid_output,
)
from test_episodic_memory_repository import candidate, seed


def setup_recovery(tmp_path, *, responses=None, policy=None):
    episodic, repository, reader, work, _path = prepared_episode(tmp_path)
    snapshot = reader.read(work).snapshot
    assert snapshot is not None
    clock = [NOW.timestamp() + 10]
    calls = []
    outputs = list(responses or [ProjectionProviderResult("ok", valid_output(snapshot))])

    def generate(_prompt, group_id):
        calls.append(group_id)
        return outputs.pop(0) if len(outputs) > 1 else outputs[0]

    service = EpisodicMemoryProjectionService(
        episodic, reader, SemanticEpisodeProjector(generate),
        policy=policy, now_fn=lambda: clock[0],
    )
    return service, repository, snapshot, clock, calls


def test_transient_failure_recovers_after_backoff_across_service_restart(tmp_path):
    service, repo, snapshot, clock, calls = setup_recovery(tmp_path)
    original = service._projector._generator
    failures = [True]

    def generate(prompt, group_id):
        if failures:
            failures.pop()
            calls.append(group_id)
            return ProjectionProviderResult("error")
        return original(prompt, group_id)

    service._projector._generator = generate
    first = service.project_group(GROUP_ID)
    assert first.error_count == 1
    assert first.retry_after_seconds == 60
    assert service.project_group(GROUP_ID).attempted_count == 0

    restarted = EpisodicMemoryProjectionService(
        EpisodicMemoryService(tmp_path / "groups", key_secret=SECRET),
        service._source_reader, service._projector, now_fn=lambda: clock[0],
    )
    clock[0] += 59
    assert restarted.project_group(GROUP_ID).attempted_count == 0
    clock[0] += 1
    recovered = restarted.project_group(GROUP_ID)
    assert recovered.stored_count == recovered.recovered_count == 1
    assert calls == [GROUP_ID, GROUP_ID]
    assert restarted.project_group(GROUP_ID).duplicate_count == 1
    assert len(calls) == 2
    private = repo.get_episode_private(snapshot.episode_key)
    assert private["episode"]["projection_state"] == "validated"
    assert len(private["items"]) == 3


def test_retry_budget_and_exponential_delay_survive_restart(tmp_path):
    service, _repo, _snapshot, clock, calls = setup_recovery(
        tmp_path, responses=[ProjectionProviderResult("timeout")],
    )
    assert service.project_group(GROUP_ID).retry_after_seconds == 60
    clock[0] += 60
    assert service.project_group(GROUP_ID).retry_after_seconds == 120
    clock[0] += 120
    final = service.project_group(GROUP_ID)
    assert final.retry_exhausted_count == 1
    assert final.retry_after_seconds is None
    restarted = EpisodicMemoryProjectionService(
        service._episodic, service._source_reader, service._projector,
        now_fn=lambda: clock[0],
    )
    clock[0] += 10000
    assert restarted.project_group(GROUP_ID).attempted_count == 0
    assert len(calls) == 3


def test_deterministic_rejection_requires_projector_change(tmp_path):
    service, _repo, snapshot, clock, calls = setup_recovery(
        tmp_path, responses=[ProjectionProviderResult("ok", "{}")],
    )
    assert service.project_group(GROUP_ID).rejected_count == 1
    clock[0] += 10000
    assert service.project_group(GROUP_ID).attempted_count == 0
    assert len(calls) == 1
    service._projector.version = PROJECTOR_VERSION_V2
    service._projector._generator = lambda _prompt, gid: (
        calls.append(gid) or ProjectionProviderResult("ok", valid_output(snapshot))
    )
    assert service.project_group(GROUP_ID).stored_count == 1
    assert len(calls) == 2


def test_new_source_revision_reopens_known_deterministic_rejection(tmp_path):
    service, repo, snapshot, _clock, calls = setup_recovery(tmp_path)
    # Construct a legacy source row; the actual upgrade uses the repository owner.
    with sqlite3.connect(repo.database_path) as connection:
        connection.execute(
            "UPDATE episode_turns SET candidate_version='episode-turn-v1',content_digest=?",
            ("0" * 64,),
        )
    assert service.project_group(GROUP_ID).rejected_count == 1
    assert service.project_group(GROUP_ID).attempted_count == 0
    assert not calls
    upgraded = service._episodic.candidate(
        group_id=GROUP_ID, turn_id="880001", user_id="201", speaker_label="Invented member",
        text="发布计划确认回滚步骤", observed_at=NOW.timestamp(), segment_types=("text",),
        source_text=snapshot.turns[0].text, source_segment_types=("text",),
    )
    assert repo.reconcile_archive_candidate(upgraded).status == "upgraded"
    result = service.project_group(GROUP_ID)
    assert result.stored_count == 1
    assert len(calls) == 1


@pytest.mark.parametrize("state", [EpisodeProjectionState.ERROR, EpisodeProjectionState.REJECTED])
def test_legacy_unknown_rejection_is_classified_without_model_retry(tmp_path, state):
    service, repo, snapshot, clock, calls = setup_recovery(tmp_path)
    assert repo.set_projection_state(snapshot.episode_key, EpisodeProjectionState.PENDING) == "pending"
    assert repo.set_projection_state(snapshot.episode_key, state) == state.value
    result = service.project_group(GROUP_ID)
    assert result.legacy_unknown_count == 1
    assert result.attempted_count == 0
    clock[0] += 10000
    assert service.project_group(GROUP_ID).attempted_count == 0
    assert not calls
    record = repo.get_index_state(f"projection:{snapshot.episode_key}")
    assert record.rebuild_state.startswith("legacy_unknown:0:")


def test_abandoned_pending_recovers_only_after_lease_deadline(tmp_path):
    service, repo, snapshot, clock, calls = setup_recovery(tmp_path)
    repo.set_projection_state(snapshot.episode_key, EpisodeProjectionState.PENDING, at=clock[0])
    assert service.project_group(GROUP_ID).attempted_count == 0
    clock[0] += 300
    result = service.project_group(GROUP_ID)
    assert result.stored_count == result.recovered_count == 1
    assert calls == [GROUP_ID]


def claim(service, repo, work, clock):
    return repo.claim_projection_attempt(
        work, projector_version=f"{service._projector.version}:{RECOVERY_REPAIR_VERSION}",
        at=clock[0], max_attempts=service.policy.max_attempts,
        retry_delay_seconds=60, pending_timeout_seconds=300,
        commit_allowed=lambda: True,
    )


def test_expired_attempt_cannot_overwrite_new_owner_and_commit_is_once(tmp_path):
    service, repo, snapshot, clock, _calls = setup_recovery(tmp_path)
    work = repo.projection_candidates()[0]
    old = claim(service, repo, work, clock)
    assert old.status == "claimed"
    assert claim(service, repo, work, clock).status == "deferred"
    clock[0] += 300
    new = claim(service, repo, repo.projection_recovery_candidates().work_items[0], clock)
    assert new.status == "claimed" and new.token != old.token
    proposal = parse_projection_output(valid_output(snapshot), snapshot=snapshot).proposal
    assert proposal is not None
    assert repo.store_projection(
        proposal, revision_key="new-attempt", projection_attempt=new,
    ).status == "stored"
    assert repo.store_projection(
        proposal, revision_key="old-attempt", projection_attempt=old,
    ).status == "stale_revision"
    assert not repo.finish_projection_attempt(
        snapshot.episode_key, old, reason="provider_error", at=clock[0],
    )
    private = repo.get_episode_private(snapshot.episode_key)
    assert private["episode"]["active_revision_key"] == "new-attempt"
    assert len(private["items"]) == 3


def test_commit_guard_is_rechecked_at_real_transaction_boundary(tmp_path):
    service, repo, snapshot, clock, _calls = setup_recovery(tmp_path)
    attempt = claim(service, repo, repo.projection_candidates()[0], clock)
    proposal = parse_projection_output(valid_output(snapshot), snapshot=snapshot).proposal
    guards = iter((True, False))
    assert repo.store_projection(
        proposal, revision_key="cancelled-at-commit", projection_attempt=attempt,
        commit_allowed=lambda: next(guards),
    ).status == "cancelled"
    private = repo.get_episode_private(snapshot.episode_key)
    assert private["items"] == []
    assert private["episode"]["active_revision_key"] is None


def test_source_digest_change_with_same_keys_invalidates_old_commit(tmp_path):
    service, repo, snapshot, clock, _calls = setup_recovery(tmp_path)
    attempt = claim(service, repo, repo.projection_candidates()[0], clock)
    proposal = parse_projection_output(valid_output(snapshot), snapshot=snapshot).proposal
    with sqlite3.connect(repo.database_path) as connection:
        connection.execute("UPDATE episode_turns SET content_digest=?", ("f" * 64,))
    assert repo.store_projection(
        proposal, revision_key="stale-digest", projection_attempt=attempt,
        expected_active_turn_keys=snapshot.active_turn_keys,
    ).status == "stale_revision"
    assert repo.get_episode_private(snapshot.episode_key)["items"] == []


def test_old_valid_revision_is_not_reprojected_during_recovery_migration(tmp_path):
    service, repo, snapshot, _clock, calls = setup_recovery(tmp_path)
    proposal = parse_projection_output(valid_output(snapshot), snapshot=snapshot).proposal
    assert repo.store_projection(
        proposal, revision_key=projection_revision_key(
            snapshot, projector_version=service._projector.version,
        ),
    ).status == "stored"
    assert service.project_group(GROUP_ID).duplicate_count == 1
    assert service.project_group(GROUP_ID).duplicate_count == 1
    assert not calls
    service._projector.version = PROJECTOR_VERSION_V2
    assert service.project_group(GROUP_ID).stored_count == 1
    assert len(calls) == 1


def test_explicit_pending_transition_can_reset_a_classified_failure(tmp_path):
    service, repo, snapshot, clock, calls = setup_recovery(tmp_path)
    repo.set_projection_state(snapshot.episode_key, EpisodeProjectionState.PENDING, at=clock[0])
    repo.set_projection_state(snapshot.episode_key, EpisodeProjectionState.REJECTED, at=clock[0])
    assert service.project_group(GROUP_ID).legacy_unknown_count == 1
    assert repo.set_projection_state(
        snapshot.episode_key, EpisodeProjectionState.PENDING, at=clock[0],
    ) == "pending"
    clock[0] += 300
    assert service.project_group(GROUP_ID).stored_count == 1
    assert len(calls) == 1


def test_repeated_abandoned_leases_exhaust_the_persisted_budget(tmp_path):
    service, repo, snapshot, clock, calls = setup_recovery(tmp_path)
    for _ in range(3):
        work = repo.projection_recovery_candidates().work_items[0]
        assert claim(service, repo, work, clock).status == "claimed"
        clock[0] += 300
    result = service.project_group(GROUP_ID)
    assert result.retry_exhausted_count == 1
    assert result.retry_after_seconds is None
    assert repo.get_episode_private(snapshot.episode_key)["episode"]["projection_state"] == "error"
    assert not calls


@pytest.mark.parametrize("operation", ["deleted", "disabled", "item_tombstone"])
def test_deleted_disabled_and_tombstoned_records_never_recover(tmp_path, operation):
    service, repo, snapshot, clock, calls = setup_recovery(tmp_path)
    if operation == "item_tombstone":
        assert service.project_group(GROUP_ID).stored_count == 1
        private = repo.get_episode_private(snapshot.episode_key)
        repo.delete_item(private["items"][0]["item_key"], at=clock[0])
        service._projector.version = PROJECTOR_VERSION_V2
        assert service.project_group(GROUP_ID).rejected_count == 1
        before = len(calls)
    else:
        service._projector._generator = lambda _p, gid: (
            calls.append(gid) or ProjectionProviderResult("error")
        )
        assert service.project_group(GROUP_ID).error_count == 1
        if operation == "deleted":
            repo.delete_episode(snapshot.episode_key, at=clock[0])
        else:
            repo.transition_episode(snapshot.episode_key, EpisodeLifecycle.DISABLED, at=clock[0])
        before = len(calls)
    clock[0] += 10000
    service._projector.version = PROJECTOR_VERSION_V2
    assert service.project_group(GROUP_ID).attempted_count == 0
    assert len(calls) == before


def test_secret_rejection_is_not_reopened_by_version_change(tmp_path, monkeypatch):
    service, repo, snapshot, clock, calls = setup_recovery(tmp_path)
    secret = replace(snapshot, turns=(replace(
        snapshot.turns[0], text="api_key=sk-invented-recovery-only-123456789",
    ),))
    monkeypatch.setattr(service._source_reader, "read", lambda _w: SourceReadResult("ok", secret))
    assert service.project_group(GROUP_ID).rejected_count == 1
    assert not calls
    service._projector.version = PROJECTOR_VERSION_V2
    monkeypatch.setattr(service._source_reader, "read", lambda _w: SourceReadResult("ok", snapshot))
    clock[0] += 10000
    assert service.project_group(GROUP_ID).attempted_count == 0
    assert not calls
    assert repo.get_index_state(f"projection:{snapshot.episode_key}").rebuild_state.startswith("rejected_secret:")


@pytest.mark.parametrize("operation", ["delete", "disable", "cancel"])
def test_inflight_state_change_prevents_late_projection_commit(tmp_path, operation):
    service, repo, snapshot, clock, calls = setup_recovery(tmp_path)
    allowed = [True]

    def generate(_prompt, gid):
        calls.append(gid)
        if operation == "delete":
            repo.delete_episode(snapshot.episode_key, at=clock[0])
        elif operation == "disable":
            repo.transition_episode(snapshot.episode_key, EpisodeLifecycle.DISABLED, at=clock[0])
        else:
            allowed[0] = False
        return ProjectionProviderResult("ok", valid_output(snapshot))

    service._projector._generator = generate
    result = service.project_group(GROUP_ID, commit_allowed=lambda: allowed[0])
    assert result.stored_count == 0
    assert repo.get_episode_private(snapshot.episode_key)["items"] == []
    assert calls == [GROUP_ID]


def test_two_services_share_one_atomic_provider_lease(tmp_path):
    service, repo, snapshot, clock, calls = setup_recovery(tmp_path)
    entered, release = threading.Event(), threading.Event()

    def generate(_prompt, gid):
        calls.append(gid)
        entered.set()
        assert release.wait(3)
        return ProjectionProviderResult("ok", valid_output(snapshot))

    service._projector._generator = generate
    other = EpisodicMemoryProjectionService(
        EpisodicMemoryService(tmp_path / "groups", key_secret=SECRET),
        service._source_reader, service._projector, now_fn=lambda: clock[0],
    )
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(service.project_group, GROUP_ID)
        try:
            assert entered.wait(2)
            assert other.project_group(GROUP_ID).attempted_count == 0
        finally:
            release.set()
        assert future.result(timeout=3).stored_count == 1
    assert len(calls) == 1
    assert len(repo.get_episode_private(snapshot.episode_key)["items"]) == 3


def test_group_ownership_and_disabled_service_guard_precede_provider(tmp_path):
    service, repo, snapshot, clock, calls = setup_recovery(tmp_path)
    foreign = service._episodic.repository_for_group(202)
    work = repo.projection_candidates()[0]
    assert claim(service, foreign, work, clock).status == "invalid"
    assert service.project_group(202).attempted_count == 0
    assert service.project_group(GROUP_ID, commit_allowed=lambda: False).status == "cancelled"
    assert not calls
    assert repo.get_episode_private(snapshot.episode_key)["episode"]["projection_state"] == "absent"


def test_round_robin_scan_moves_past_legacy_rejections(tmp_path):
    service, repo, snapshot, _clock, calls = setup_recovery(
        tmp_path, policy=EpisodicProjectionPolicy(max_candidates_per_scan=2, max_projections_per_scan=1),
    )
    # Five older rejected records cannot keep the final good record outside LIMIT.
    for index in range(5):
        key = f"a-rejected-{index}"
        assert repo.record_assignment(candidate(key, at=NOW.timestamp()), seed(key)).status == "stored"
        assert repo.transition_episode(key, EpisodeLifecycle.DORMANT) == "dormant"
        assert repo.set_projection_state(key, EpisodeProjectionState.PENDING) == "pending"
        assert repo.set_projection_state(key, EpisodeProjectionState.REJECTED) == "rejected"
    batches = []
    for _ in range(5):
        result = service.project_group(GROUP_ID)
        batches.append(result)
        if result.retry_after_seconds is None:
            break
    assert sum(batch.legacy_unknown_count for batch in batches) == 5
    assert sum(batch.stored_count for batch in batches) == 1
    assert all(batch.candidate_count <= 2 and batch.attempted_count <= 1 for batch in batches)
    assert calls == [GROUP_ID]
    assert repo.get_episode_private(snapshot.episode_key)["episode"]["projection_state"] == "validated"


def test_coordinator_retries_automatically_and_cancels_timers_on_shutdown(tmp_path):
    policy = EpisodicProjectionPolicy(retry_delay_seconds=0.01)
    service, repo, snapshot, _clock, calls = setup_recovery(tmp_path, policy=policy)
    service._now = time.time
    complete = threading.Event()

    def generate(_prompt, gid):
        calls.append(gid)
        if len(calls) == 1:
            return ProjectionProviderResult("timeout")
        complete.set()
        return ProjectionProviderResult("ok", valid_output(snapshot))

    service._projector._generator = generate

    async def scenario():
        coordinator = EpisodicMemoryProjectionCoordinator(
            service, enabled=True, allowed_group_ids=frozenset(),
        )
        await coordinator.recover_groups([GROUP_ID])
        assert await asyncio.to_thread(complete.wait, 3)
        await coordinator.shutdown(timeout_seconds=2)
        assert coordinator.health()["retry_group_count"] == 0
        assert coordinator.schedule(GROUP_ID) == "disabled"
        assert coordinator.health()["counters"]["recovered"] == 1

    asyncio.run(scenario())
    assert calls == [GROUP_ID, GROUP_ID]
    assert len(repo.get_episode_private(snapshot.episode_key)["items"]) == 3


def test_scan_cursor_passes_a_source_oversized_episode(tmp_path):
    service, repo, snapshot, _clock, calls = setup_recovery(
        tmp_path, policy=EpisodicProjectionPolicy(max_candidates_per_scan=1),
    )
    key = "-oversized"
    assert repo.record_assignment(candidate(key, at=NOW.timestamp()), seed(key)).status == "stored"
    assert repo.transition_episode(key, EpisodeLifecycle.DORMANT) == "dormant"
    with sqlite3.connect(repo.database_path) as connection:
        connection.executemany(
            "INSERT INTO episode_turns SELECT ?,episode_key,speaker_key,observed_at,?,"
            "direction,is_bot,relation,assignment_quality,reply_target_turn_key,content_digest,"
            "candidate_version,status FROM episode_turns WHERE turn_key=?",
            ((f"oversized-{index}", index, key) for index in range(1, 513)),
        )
    first = service.project_group(GROUP_ID)
    assert first.candidate_count == first.attempted_count == 0
    assert first.retry_after_seconds == 0
    assert service.project_group(GROUP_ID).stored_count == 1
    assert calls == [GROUP_ID]
    assert repo.get_episode_private(snapshot.episode_key)["episode"]["projection_state"] == "validated"


def test_restart_recovery_shares_global_capacity_with_retry_timers(tmp_path, monkeypatch):
    service, _repo, _snapshot, _clock, _calls = setup_recovery(
        tmp_path, policy=EpisodicProjectionPolicy(max_pending_global=1),
    )
    counts = {101: 0, 202: 0}
    complete = threading.Event()

    def project(group_id, **_kwargs):
        counts[group_id] += 1
        if counts[group_id] == 1:
            return ProjectionBatchResult("error", error_count=1, retry_after_seconds=0.2)
        if min(counts.values()) >= 2:
            complete.set()
        return ProjectionBatchResult("stored", stored_count=1, recovered_count=1)

    monkeypatch.setattr(service, "project_group", project)

    async def scenario():
        coordinator = EpisodicMemoryProjectionCoordinator(
            service, enabled=True, allowed_group_ids=frozenset(),
        )
        await coordinator.recover_groups([101, 202])
        assert await asyncio.to_thread(complete.wait, 3)
        await coordinator.shutdown(timeout_seconds=2)
        assert coordinator.health()["retry_group_count"] == 0

    asyncio.run(scenario())
    assert counts == {101: 2, 202: 2}


def test_recovery_observability_is_aggregate_only():
    safe = runtime_stats.sanitize_stat_fields("episodic_memory_projection", {
        "status": "stored", "recovered_count": 1, "retry_exhausted_count": 2,
        "legacy_unknown_count": 3, "episode_key": "private-key", "reason": "private-text",
    })
    assert safe == {
        "type": "runtime_stat", "stat": "episodic_memory_projection",
        "status": "stored", "recovered_count": 1, "retry_exhausted_count": 2,
        "legacy_unknown_count": 3,
    }

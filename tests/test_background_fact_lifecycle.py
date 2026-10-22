from __future__ import annotations

import asyncio
import contextvars
import json
import threading

import pytest

from qq_hermes_bridge import runtime_stats
from qq_hermes_bridge.background_facts_extractor import SemanticFactExtractor
from qq_hermes_bridge.background_facts_service import (
    BackgroundFactCoordinator,
    BackgroundFactPolicy,
    BackgroundFactService,
    LearnBatchResult,
)
from test_background_facts import claim_payload, observation


def service_for(tmp_path, *, global_limit=2, group_limit=2, generator=None):
    return BackgroundFactService(
        tmp_path,
        SemanticFactExtractor(generator or (lambda _p, _g: json.dumps({"version": 1, "claims": []}))),
        key_secret=b"invented-lifecycle-test-secret",
        policy=BackgroundFactPolicy(
            max_pending_global=global_limit, max_pending_per_group=group_limit,
            max_batch_turns=1, batch_window_seconds=0, extraction_timeout_seconds=0.01,
        ),
    )


def turn(service, key, group=101):
    candidate = service.candidate(
        group_id=group, turn_id=key, user_id="invented-member", speaker_label="虚构成员",
        text="我喜欢清茶。", observed_at=1_800_000_000,
    )
    assert candidate is not None
    return candidate


@pytest.mark.parametrize("global_limit,group_limit", [(1, 2), (2, 1)])
def test_timeout_retains_global_and_group_admission(tmp_path, monkeypatch, global_limit, group_limit):
    service = service_for(tmp_path, global_limit=global_limit, group_limit=group_limit)
    entered, release = threading.Event(), threading.Event()

    def learn(_batch, **_kwargs):
        entered.set()
        assert release.wait(3)
        return LearnBatchResult("empty")

    monkeypatch.setattr(service, "learn_batch", learn)

    async def scenario():
        timed_out = asyncio.Event()

        def observe(fields):
            if fields["status"] == "timeout":
                timed_out.set()

        coordinator = BackgroundFactCoordinator(
            service, enabled=True, allowed_group_ids=frozenset(), observer=observe,
        )
        try:
            assert coordinator.schedule(turn(service, "first")) == "queued"
            assert await asyncio.to_thread(entered.wait, 2)
            await asyncio.wait_for(timed_out.wait(), 2)
            assert coordinator.health()["pending_count"] == 1
            assert coordinator.health()["active_job_count"] == 1
            assert coordinator.schedule(turn(service, "second")) == "busy"
            if global_limit == 1:
                assert coordinator.schedule(turn(service, "foreign", 202)) == "busy"
        finally:
            release.set()
            await coordinator.shutdown(timeout_seconds=2)
        assert coordinator.health()["pending_count"] == 0
        assert coordinator.health()["counters"]["timeout"] == 1
        assert coordinator.health()["counters"]["empty"] == 1

    asyncio.run(scenario())


def test_same_group_remains_serial_after_timeout_and_keeps_context(tmp_path, monkeypatch):
    service = service_for(tmp_path)
    entered, release, second = threading.Event(), threading.Event(), threading.Event()
    active = [0, 0]
    lock = threading.Lock()
    trace = contextvars.ContextVar("invented_trace", default="missing")

    def learn(batch, **_kwargs):
        assert trace.get() == "synthetic-context"
        with lock:
            active[0] += 1
            active[1] = max(active)
        try:
            if batch[0].turn_key == first.turn_key:
                entered.set()
                assert release.wait(3)
            else:
                second.set()
            return LearnBatchResult("empty")
        finally:
            with lock:
                active[0] -= 1

    first = turn(service, "first")
    monkeypatch.setattr(service, "learn_batch", learn)

    async def scenario():
        trace.set("synthetic-context")
        timed_out = asyncio.Event()
        observed = []

        def observe(fields):
            observed.append(fields)
            if fields["status"] == "timeout":
                timed_out.set()

        coordinator = BackgroundFactCoordinator(
            service, enabled=True, allowed_group_ids=frozenset(), observer=observe,
        )
        try:
            assert coordinator.schedule(first) == "queued"
            assert await asyncio.to_thread(entered.wait, 2)
            await asyncio.wait_for(timed_out.wait(), 2)
            assert coordinator.schedule(turn(service, "second")) == "queued"
            assert coordinator.health()["pending_count"] == 2
            assert not await asyncio.to_thread(second.wait, 0.1)
        finally:
            release.set()
        assert await asyncio.to_thread(second.wait, 2)
        await coordinator.shutdown(timeout_seconds=2)
        assert active[1] == 1
        assert coordinator.health()["counters"]["empty"] == 2
        assert coordinator.health()["pending_count"] == 0
        assert any(item["status"] == "timeout" and item["phase"] == "wait" for item in observed)
        assert sum(item["phase"] == "completion" for item in observed) == 2

    asyncio.run(scenario())


def test_late_exception_is_observed_once_and_next_batch_runs(tmp_path, monkeypatch):
    service = service_for(tmp_path)
    entered, release = threading.Event(), threading.Event()
    calls = []

    def learn(_batch, **_kwargs):
        calls.append(1)
        if len(calls) == 1:
            entered.set()
            assert release.wait(3)
            raise RuntimeError("invented-private-exception")
        return LearnBatchResult("empty")

    monkeypatch.setattr(service, "learn_batch", learn)

    async def scenario():
        timed_out = asyncio.Event()
        observed = []

        def observe(fields):
            observed.append(fields)
            if fields["status"] == "timeout":
                timed_out.set()

        coordinator = BackgroundFactCoordinator(
            service, enabled=True, allowed_group_ids=frozenset(), observer=observe,
        )
        try:
            coordinator.schedule(turn(service, "first"))
            assert await asyncio.to_thread(entered.wait, 2)
            await asyncio.wait_for(timed_out.wait(), 2)
            assert coordinator.schedule(turn(service, "second")) == "queued"
        finally:
            release.set()
        await coordinator.shutdown(timeout_seconds=2)
        assert len(calls) == 2
        assert coordinator.health()["counters"]["error"] == 1
        assert coordinator.health()["counters"]["empty"] == 1
        assert sum(fields["status"] == "error" for fields in observed) == 1
        assert "invented-private-exception" not in repr(observed)

    asyncio.run(scenario())


def test_cancelled_wrapper_keeps_job_ownership_and_resumes_queued_work(tmp_path, monkeypatch):
    service = service_for(tmp_path)
    entered, release, second = threading.Event(), threading.Event(), threading.Event()
    calls = []

    def learn(_batch, *, commit_allowed):
        calls.append(1)
        if len(calls) == 1:
            entered.set()
            assert release.wait(3)
            assert not commit_allowed()
            return LearnBatchResult("cancelled")
        second.set()
        return LearnBatchResult("empty")

    monkeypatch.setattr(service, "learn_batch", learn)

    async def scenario():
        coordinator = BackgroundFactCoordinator(service, enabled=True, allowed_group_ids=frozenset())
        try:
            coordinator.schedule(turn(service, "first"))
            assert await asyncio.to_thread(entered.wait, 2)
            worker = coordinator._workers[101]
            worker.cancel()
            await asyncio.gather(worker, return_exceptions=True)
            assert coordinator.health()["pending_count"] == 1
            assert coordinator.health()["active_group_count"] == 1
            assert coordinator.schedule(turn(service, "second")) == "queued"
            assert coordinator.health()["active_job_count"] == 1
            assert not second.is_set()
        finally:
            release.set()
        assert await asyncio.to_thread(second.wait, 2)
        await coordinator.shutdown(timeout_seconds=2)
        assert coordinator.health()["pending_count"] == 0
        assert coordinator.health()["counters"]["cancelled"] == 1

    asyncio.run(scenario())


def test_shutdown_is_bounded_and_late_provider_cannot_write(tmp_path):
    entered, release = threading.Event(), threading.Event()

    def generate(_prompt, _group):
        entered.set()
        assert release.wait(3)
        return json.dumps({"version": 1, "claims": [claim_payload()]})

    service = service_for(tmp_path, generator=generate)

    async def scenario():
        coordinator = BackgroundFactCoordinator(service, enabled=True, allowed_group_ids=frozenset())
        try:
            coordinator.schedule(turn(service, "first"))
            assert await asyncio.to_thread(entered.wait, 2)
            job = coordinator._active_jobs[101]
            await asyncio.wait_for(coordinator.shutdown(timeout_seconds=0), 1)
            assert coordinator.health()["pending_count"] == 1
            assert coordinator.health()["active_job_count"] == 1
            assert coordinator.schedule(turn(service, "second")) == "disabled"
        finally:
            release.set()
        result = await asyncio.wait_for(asyncio.shield(job), 2)
        assert result.status == "cancelled"
        assert coordinator.health()["pending_count"] == 0
        assert coordinator.health()["active_job_count"] == 0
        assert coordinator.health()["counters"]["cancelled"] == 1
        assert not service.repository_for_group(101).database_path.exists()

    asyncio.run(scenario())


def test_repository_rechecks_cancel_at_commit_without_partial_rows(tmp_path):
    service = service_for(tmp_path)
    repo = service.repository_for_group(101)
    allowed = iter((True, False))
    assert repo.store_observation(
        observation("cancel-at-commit"), commit_allowed=lambda: next(allowed),
    ).status == "cancelled"
    assert repo.list_private() == []
    assert repo.diagnostics().observation_count == 0


def test_subject_deletion_during_extraction_blocks_a_new_claim(tmp_path):
    entered, release = threading.Event(), threading.Event()
    calls = []

    def generate(_prompt, _group):
        calls.append(1)
        if len(calls) > 1:
            entered.set()
            assert release.wait(3)
        return json.dumps({"version": 1, "claims": [claim_payload(
            object="旧咖啡" if len(calls) == 1 else "新清茶",
        )]})

    service = service_for(tmp_path, generator=generate)
    first = turn(service, "first")
    assert service.learn_batch((first,)).stored_count == 1
    repo = service.repository_for_group(101)

    async def scenario():
        coordinator = BackgroundFactCoordinator(service, enabled=True, allowed_group_ids=frozenset())
        try:
            coordinator.schedule(turn(service, "second"))
            assert await asyncio.to_thread(entered.wait, 2)
            assert repo.delete_subject(first.speaker_key) >= 1
        finally:
            release.set()
        await coordinator.shutdown(timeout_seconds=2)
        facts = repo.list_private()
        assert len(facts) == 1
        assert facts[0]["lifecycle"] == "deleted"
        assert all(fact["canonical_object"] != "新清茶" for fact in facts)

    asyncio.run(scenario())


def test_different_groups_still_run_concurrently(tmp_path, monkeypatch):
    service = service_for(tmp_path, global_limit=2, group_limit=1)
    entered = {101: threading.Event(), 202: threading.Event()}
    release = threading.Event()

    def learn(batch, **_kwargs):
        entered[batch[0].group_id].set()
        assert release.wait(3)
        return LearnBatchResult("empty")

    monkeypatch.setattr(service, "learn_batch", learn)

    async def scenario():
        coordinator = BackgroundFactCoordinator(service, enabled=True, allowed_group_ids=frozenset())
        try:
            assert coordinator.schedule(turn(service, "one", 101)) == "queued"
            assert coordinator.schedule(turn(service, "two", 202)) == "queued"
            assert await asyncio.to_thread(entered[101].wait, 2)
            assert await asyncio.to_thread(entered[202].wait, 2)
            assert coordinator.health()["active_job_count"] == 2
            assert coordinator.health()["pending_count"] == 2
        finally:
            release.set()
            await coordinator.shutdown(timeout_seconds=2)
        assert coordinator.health()["counters"]["empty"] == 2

    asyncio.run(scenario())


def test_wait_and_completion_phase_stats_remain_content_safe():
    for phase in ("wait", "completion", "invented-private-phase"):
        safe = runtime_stats.sanitize_stat_fields("background_fact_learning", {
            "status": "timeout", "phase": phase, "group_id": 101,
            "text": "invented-private-body", "exception": "invented-private-error",
        })
        assert safe["phase"] == (phase if phase in {"wait", "completion"} else "unknown")
        assert not {"group_id", "text", "exception"} & safe.keys()

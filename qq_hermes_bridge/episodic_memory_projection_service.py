"""Write-only semantic projection service and independent bounded coordinator."""
from __future__ import annotations

import asyncio
import hashlib
import math
import time
from collections import Counter, deque
from dataclasses import dataclass
from threading import Event
from typing import Callable, Iterable

from .episodic_memory_host_projector import HostSkeletonEpisodeProjector
from .episodic_memory_outcome_projector import (
    OutcomeAnchoredExtractiveEpisodeProjector,
)
from .episodic_memory_projector import SemanticEpisodeProjector
from .episodic_memory_repository import PROJECTION_RETRY_REASONS
from .episodic_memory_service import EpisodicMemoryService
from .episodic_memory_source_reader import (
    EpisodicMemorySourceReader,
    ProjectionSourceSnapshot,
)


REVISION_VERSION = "episode-projection-revision-v1"
RECOVERY_REPAIR_VERSION = "bounded-sources-v1"
RECOVERY_SCAN_SOURCE = "projection-scan-v1"


@dataclass(frozen=True, slots=True)
class EpisodicProjectionPolicy:
    max_pending_global: int = 16
    max_pending_per_group: int = 4
    max_candidates_per_scan: int = 16
    max_projections_per_scan: int = 4
    max_attempts: int = 3
    retry_delay_seconds: float = 60.0
    pending_timeout_seconds: float = 300.0

    def __post_init__(self) -> None:
        for value, minimum, maximum in (
            (self.max_pending_global, 1, 256),
            (self.max_pending_per_group, 1, 32),
            (self.max_candidates_per_scan, 1, 64),
            (self.max_projections_per_scan, 1, 16),
            (self.max_attempts, 1, 8),
        ):
            if type(value) is not int or not minimum <= value <= maximum:
                raise ValueError("invalid projection policy")
        for value in (self.retry_delay_seconds, self.pending_timeout_seconds):
            if type(value) not in {int, float} or not math.isfinite(value) or not 0 < value <= 3600:
                raise ValueError("invalid projection recovery policy")


@dataclass(frozen=True, slots=True)
class ProjectionBatchResult:
    status: str
    candidate_count: int = 0
    attempted_count: int = 0
    stored_count: int = 0
    duplicate_count: int = 0
    rejected_count: int = 0
    error_count: int = 0
    source_count: int = 0
    item_count: int = 0
    recovered_count: int = 0
    retry_exhausted_count: int = 0
    legacy_unknown_count: int = 0
    retry_after_seconds: float | None = None


def projection_revision_key(
    snapshot: ProjectionSourceSnapshot,
    *,
    projector_version: str,
    input_fingerprint: str = "",
) -> str:
    if type(snapshot) is not ProjectionSourceSnapshot:
        return ""
    parts = (
        REVISION_VERSION,
        snapshot.selection_version,
        projector_version,
        snapshot.episode_key,
        *snapshot.active_turn_keys,
        *((input_fingerprint,) if input_fingerprint else ()),
    )
    return hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()


class EpisodicMemoryProjectionService:
    def __init__(
        self,
        episodic_service: EpisodicMemoryService,
        source_reader: EpisodicMemorySourceReader,
        projector: (
            SemanticEpisodeProjector
            | HostSkeletonEpisodeProjector
            | OutcomeAnchoredExtractiveEpisodeProjector
        ),
        *,
        policy: EpisodicProjectionPolicy | None = None,
        now_fn: Callable[[], float] = time.time,
    ) -> None:
        if (
            type(episodic_service) is not EpisodicMemoryService
            or type(source_reader) is not EpisodicMemorySourceReader
            or type(projector) not in {
                SemanticEpisodeProjector,
                HostSkeletonEpisodeProjector,
                OutcomeAnchoredExtractiveEpisodeProjector,
            }
        ):
            raise TypeError("invalid projection service")
        self._episodic = episodic_service
        self._source_reader = source_reader
        self._projector = projector
        self.policy = policy or EpisodicProjectionPolicy()
        self._now = now_fn

    def project_group(
        self,
        group_id: int,
        *,
        commit_allowed: Callable[[], bool] | None = None,
    ) -> ProjectionBatchResult:
        if type(group_id) is not int or group_id <= 0:
            return ProjectionBatchResult("filtered")
        may_commit = commit_allowed or (lambda: True)
        if not may_commit():
            return ProjectionBatchResult("cancelled")
        repository = self._episodic.repository_for_group(group_id)
        policy = self.policy
        version = f"{self._projector.version}:{RECOVERY_REPAIR_VERSION}"
        try:
            cursor = repository.get_index_state(RECOVERY_SCAN_SOURCE)
            after = cursor.checkpoint if cursor and cursor.rebuild_state == "scanning" else ""
            page = repository.projection_recovery_candidates(
                limit=policy.max_candidates_per_scan, after_episode_key=after,
            )
            work_items = page.work_items
        except Exception:
            return ProjectionBatchResult("error", error_count=1)

        counts: Counter[str] = Counter()
        source_count = item_count = attempted = processed = 0
        last_key = after or "start"
        for work in work_items:
            if attempted >= policy.max_projections_per_scan or not may_commit():
                break
            processed += 1
            last_key = work.episode_key
            try:
                attempt = repository.claim_projection_attempt(
                    work, projector_version=version, at=self._now(),
                    max_attempts=policy.max_attempts,
                    retry_delay_seconds=policy.retry_delay_seconds,
                    pending_timeout_seconds=policy.pending_timeout_seconds,
                    commit_allowed=may_commit,
                )
            except Exception:
                counts["error"] += 1
                continue
            if attempt.status != "claimed":
                if attempt.status == "legacy_unknown":
                    counts["legacy_unknown"] += 1
                elif attempt.status == "exhausted":
                    counts["retry_exhausted"] += 1
                continue

            def finish(reason: str) -> None:
                repository.finish_projection_attempt(
                    work.episode_key, attempt, reason=reason, at=self._now(),
                )
                if reason in PROJECTION_RETRY_REASONS and attempt.attempts >= policy.max_attempts:
                    counts["retry_exhausted"] += 1

            try:
                source = self._source_reader.read(work)
                if source.status != "ok" or source.snapshot is None:
                    reason = f"source_{source.status}"
                    finish(reason)
                    counts["error" if reason in PROJECTION_RETRY_REASONS else "rejected"] += 1
                    continue
                revision_key = projection_revision_key(
                    source.snapshot, projector_version=version,
                    input_fingerprint=attempt.fingerprint,
                )
                legacy_key = projection_revision_key(
                    source.snapshot, projector_version=self._projector.version,
                )
                if work.active_revision_key == revision_key or (
                    attempt.allow_legacy_duplicate and work.active_revision_key == legacy_key
                ):
                    finish("complete")
                    counts["duplicate"] += 1
                    continue
                if not may_commit():
                    finish("cancelled")
                    counts["error"] += 1
                    break
                attempted += 1
                projection = self._projector.project(source.snapshot)
                source_count += projection.source_count
                item_count += projection.item_count
                if projection.status != "ok" or projection.proposal is None:
                    reason = projection.status if projection.status in {
                        "malformed", "rejected_secret", "invalid", "abstained", "timeout",
                    } else "provider_error"
                    finish(reason)
                    counts["error" if reason in PROJECTION_RETRY_REASONS else "rejected"] += 1
                    continue
                if not may_commit():
                    finish("cancelled")
                    counts["error"] += 1
                    continue
                try:
                    stored = repository.store_projection(
                        projection.proposal, revision_key=revision_key,
                        expected_active_turn_keys=source.snapshot.active_turn_keys,
                        projection_attempt=attempt, commit_allowed=may_commit,
                        created_at=self._now(),
                    )
                except Exception:
                    finish("store_error")
                    counts["error"] += 1
                    continue
                if stored.status in {"stored", "duplicate"}:
                    finish("complete")
                    counts[stored.status] += 1
                    if stored.status == "stored" and attempt.recovered:
                        counts["recovered"] += 1
                else:
                    reason = stored.status if stored.status in {
                        "invalid", "invalid_sources", "tombstoned", "stale_revision", "capacity", "cancelled",
                    } else "store_error"
                    finish(reason)
                    counts["error" if reason in PROJECTION_RETRY_REASONS else "rejected"] += 1
            except Exception:
                try:
                    finish("source_error")
                except Exception:
                    pass  # The persisted lease remains recoverable after its deadline.
                counts["error"] += 1

        more = processed < len(work_items) or page.more_available
        if processed == len(work_items):
            last_key = page.last_episode_key or "start"
        retry_after = None
        try:
            repository.set_index_state(
                RECOVERY_SCAN_SOURCE, last_key, "projection-recovery-v1", version,
                "scanning" if more else "complete", at=self._now(), commit_allowed=may_commit,
            )
            retry_after = repository.projection_retry_after(
                at=self._now(), max_attempts=policy.max_attempts,
                retry_delay_seconds=policy.retry_delay_seconds,
                pending_timeout_seconds=policy.pending_timeout_seconds,
            )
            if more and may_commit():
                retry_after = 0.0
        except Exception:
            counts["error"] += 1
        status = (
            "error" if counts["error"] else "stored" if counts["stored"]
            else "duplicate" if counts["duplicate"] else "rejected" if counts["rejected"] else "empty"
        )
        return ProjectionBatchResult(
            status=status, candidate_count=len(work_items), attempted_count=attempted,
            stored_count=counts["stored"], duplicate_count=counts["duplicate"],
            rejected_count=counts["rejected"], error_count=counts["error"],
            source_count=source_count, item_count=item_count,
            recovered_count=counts["recovered"], retry_exhausted_count=counts["retry_exhausted"],
            legacy_unknown_count=counts["legacy_unknown"], retry_after_seconds=retry_after,
        )


class EpisodicMemoryProjectionCoordinator:
    _COUNTER_KEYS = (
        "queued",
        "busy",
        "filtered",
        "stored",
        "duplicate",
        "rejected",
        "empty",
        "cancelled",
        "error",
        "recovered",
        "retry_exhausted",
        "legacy_unknown",
    )

    def __init__(
        self,
        service: EpisodicMemoryProjectionService,
        *,
        enabled: bool,
        allowed_group_ids: frozenset[int],
        all_groups: bool = False,
        observer: Callable[[dict[str, object]], None] | None = None,
    ) -> None:
        if (
            type(service) is not EpisodicMemoryProjectionService
            or type(enabled) is not bool
            or type(allowed_group_ids) is not frozenset
            or any(type(item) is not int or item <= 0 for item in allowed_group_ids)
        ):
            raise TypeError("invalid projection coordinator")
        self.service = service
        self.enabled = enabled
        self.allowed_group_ids = allowed_group_ids
        self.all_groups = True  # Legacy scope arguments no longer restrict access.
        self._observer = observer
        self._queues: dict[int, deque[None]] = {}
        self._workers: dict[int, asyncio.Task[None]] = {}
        self._active_groups: set[int] = set()
        self._pending = 0
        self._retry_handles: dict[int, asyncio.TimerHandle] = {}
        self._stopping = False
        self._counters = {key: 0 for key in self._COUNTER_KEYS}

    def _count(self, status: str, amount: int = 1) -> None:
        key = status if status in self._counters else "error"
        self._counters[key] = min(
            2**31 - 1,
            self._counters[key] + max(0, amount),
        )

    def _observe(
        self,
        status: str,
        *,
        started: float,
        result: ProjectionBatchResult | None = None,
    ) -> None:
        if not callable(self._observer):
            return
        fields: dict[str, object] = {
            "status": status,
            "duration_ms": round(
                max(0.0, (time.monotonic() - started) * 1000.0),
                3,
            ),
        }
        if type(result) is ProjectionBatchResult:
            fields.update(
                {
                    "candidate_count": result.candidate_count,
                    "attempted_count": result.attempted_count,
                    "stored_count": result.stored_count,
                    "duplicate_count": result.duplicate_count,
                    "rejected_count": result.rejected_count,
                    "error_count": result.error_count,
                    "source_count": result.source_count,
                    "item_count": result.item_count,
                    "recovered_count": result.recovered_count,
                    "retry_exhausted_count": result.retry_exhausted_count,
                    "legacy_unknown_count": result.legacy_unknown_count,
                }
            )
        try:
            self._observer(fields)
        except Exception:
            return

    def schedule(self, group_id: int) -> str:
        if not self.enabled or self._stopping:
            return "disabled"
        if type(group_id) is not int or group_id <= 0:
            self._count("filtered")
            return "filtered"
        queue = self._queues.setdefault(group_id, deque())
        policy = self.service.policy
        group_pending = len(queue) + int(group_id in self._active_groups)
        reserved = self._pending + len(self._retry_handles) - int(group_id in self._retry_handles)
        if (
            reserved >= policy.max_pending_global
            or group_pending >= policy.max_pending_per_group
        ):
            self._count("busy")
            return "busy"
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            self._count("busy")
            return "busy"
        handle = self._retry_handles.pop(group_id, None)
        if handle is not None:
            handle.cancel()
        queue.append(None)
        self._pending += 1
        worker = self._workers.get(group_id)
        if worker is None or worker.done():
            task = loop.create_task(self._run_group(group_id))
            self._workers[group_id] = task
            task.add_done_callback(
                lambda done, gid=group_id: self._worker_done(gid, done)
            )
        self._count("queued")
        return "queued"

    def _arm_retry(self, group_id: int, delay: float) -> None:
        if not self.enabled or self._stopping:
            return
        loop = asyncio.get_running_loop()
        previous = self._retry_handles.get(group_id)
        if previous is not None:
            if previous.when() <= loop.time() + delay:
                return
            previous.cancel()
        elif len(self._retry_handles) >= self.service.policy.max_pending_global:
            return

        def retry() -> None:
            self._retry_handles.pop(group_id, None)
            if self.schedule(group_id) == "busy":
                self._arm_retry(group_id, 1.0)

        self._retry_handles[group_id] = loop.call_later(max(0.0, delay), retry)

    async def recover_groups(self, group_ids: Iterable[int]) -> None:
        """Feed restart recovery through the existing bounded scheduling owner."""
        for group_id in group_ids:
            while self.enabled and not self._stopping:
                if self.schedule(group_id) != "busy":
                    break
                await asyncio.sleep(0.1)

    def _worker_done(self, group_id: int, task: asyncio.Task[None]) -> None:
        if self._workers.get(group_id) is task:
            self._workers.pop(group_id, None)
        if task.cancelled():
            self._count("cancelled")
            return
        try:
            task.result()
        except BaseException:
            self._count("error")

    async def _run_group(self, group_id: int) -> None:
        while self._queues.get(group_id):
            handle = self._retry_handles.pop(group_id, None)
            if handle is not None:
                handle.cancel()
            queue = self._queues[group_id]
            queue.popleft()
            if not queue:
                self._queues.pop(group_id, None)
            commit_event = Event()
            commit_event.set()
            self._active_groups.add(group_id)
            started = time.monotonic()
            try:
                result = await asyncio.to_thread(
                    self.service.project_group,
                    group_id,
                    commit_allowed=lambda: commit_event.is_set() and self.enabled,
                )
                self._count("stored", result.stored_count)
                self._count("duplicate", result.duplicate_count)
                self._count("rejected", result.rejected_count)
                self._count("error", result.error_count)
                self._count("recovered", result.recovered_count)
                self._count("retry_exhausted", result.retry_exhausted_count)
                self._count("legacy_unknown", result.legacy_unknown_count)
                if result.status == "empty":
                    self._count("empty")
                self._observe(result.status, started=started, result=result)
                if result.retry_after_seconds is not None:
                    self._arm_retry(group_id, result.retry_after_seconds)
            except asyncio.CancelledError:
                commit_event.clear()
                self._observe("cancelled", started=started)
                raise
            except Exception:
                commit_event.clear()
                self._count("error")
                self._observe("error", started=started)
            finally:
                self._active_groups.discard(group_id)
                self._pending = max(0, self._pending - 1)

    async def shutdown(self, *, timeout_seconds: float = 5.0) -> None:
        self._stopping = True
        for handle in self._retry_handles.values():
            handle.cancel()
        self._retry_handles.clear()
        tasks = tuple(task for task in self._workers.values() if not task.done())
        if tasks:
            _done, pending = await asyncio.wait(
                tasks,
                timeout=max(0.0, min(30.0, timeout_seconds)),
            )
            for task in pending:
                task.cancel()
            if pending:
                await asyncio.gather(*pending, return_exceptions=True)
        queued = sum(len(queue) for queue in self._queues.values())
        self._queues.clear()
        self._pending = max(0, self._pending - queued)
        self._workers = {
            group_id: task
            for group_id, task in self._workers.items()
            if not task.done()
        }

    def health(self) -> dict[str, object]:
        return {
            "enabled": self.enabled,
            "all_groups": self.all_groups,
            "allowlist_count": 0,
            "pending_count": self._pending,
            "retry_group_count": len(self._retry_handles),
            "active_group_count": sum(
                not task.done()
                for task in self._workers.values()
            ),
            "counters": dict(self._counters),
        }

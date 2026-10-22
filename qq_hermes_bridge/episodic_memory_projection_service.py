"""Write-only semantic projection service and independent bounded coordinator."""
from __future__ import annotations

import asyncio
import hashlib
import time
from collections import Counter, deque
from dataclasses import dataclass
from threading import Event
from typing import Callable

from .episodic_memory_contracts import EpisodeProjectionState
from .episodic_memory_host_projector import HostSkeletonEpisodeProjector
from .episodic_memory_outcome_projector import (
    OutcomeAnchoredExtractiveEpisodeProjector,
)
from .episodic_memory_projector import SemanticEpisodeProjector
from .episodic_memory_service import EpisodicMemoryService
from .episodic_memory_source_reader import (
    EpisodicMemorySourceReader,
    ProjectionSourceSnapshot,
)


REVISION_VERSION = "episode-projection-revision-v1"


@dataclass(frozen=True, slots=True)
class EpisodicProjectionPolicy:
    max_pending_global: int = 16
    max_pending_per_group: int = 4
    max_candidates_per_scan: int = 16
    max_projections_per_scan: int = 4

    def __post_init__(self) -> None:
        for value, minimum, maximum in (
            (self.max_pending_global, 1, 256),
            (self.max_pending_per_group, 1, 32),
            (self.max_candidates_per_scan, 1, 64),
            (self.max_projections_per_scan, 1, 16),
        ):
            if type(value) is not int or not minimum <= value <= maximum:
                raise ValueError("invalid projection policy")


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


def projection_revision_key(
    snapshot: ProjectionSourceSnapshot,
    *,
    projector_version: str,
) -> str:
    if type(snapshot) is not ProjectionSourceSnapshot:
        return ""
    parts = (
        REVISION_VERSION,
        snapshot.selection_version,
        projector_version,
        snapshot.episode_key,
        *snapshot.active_turn_keys,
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

    @staticmethod
    def _mark_failure(repository, work, state: EpisodeProjectionState) -> None:
        if work.projection_state is not EpisodeProjectionState.ABSENT:
            return
        try:
            pending = repository.set_projection_state(
                work.episode_key,
                EpisodeProjectionState.PENDING,
            )
            if pending in {"pending", "unchanged"}:
                repository.set_projection_state(
                    work.episode_key,
                    state,
                )
        except Exception:
            return

    def project_group(
        self,
        group_id: int,
        *,
        commit_allowed: Callable[[], bool] | None = None,
    ) -> ProjectionBatchResult:
        if type(group_id) is not int or group_id <= 0:
            return ProjectionBatchResult("filtered")
        may_commit = commit_allowed or (lambda: True)
        repository = self._episodic.repository_for_group(group_id)
        try:
            work_items = repository.projection_candidates(
                limit=self.policy.max_candidates_per_scan,
            )
        except Exception:
            return ProjectionBatchResult("error", error_count=1)
        if not work_items:
            return ProjectionBatchResult("empty")

        counts: Counter[str] = Counter()
        source_count = 0
        item_count = 0
        attempted = 0
        for work in work_items:
            if attempted >= self.policy.max_projections_per_scan:
                break
            source = self._source_reader.read(work)
            if source.status != "ok" or source.snapshot is None:
                counts["rejected"] += 1
                if source.status != "unsupported":
                    self._mark_failure(
                        repository,
                        work,
                        EpisodeProjectionState.REJECTED,
                    )
                continue
            revision_key = projection_revision_key(
                source.snapshot,
                projector_version=self._projector.version,
            )
            if not revision_key:
                counts["rejected"] += 1
                continue
            if work.active_revision_key == revision_key:
                counts["duplicate"] += 1
                continue
            if work.projection_state is EpisodeProjectionState.ABSENT:
                try:
                    pending = repository.set_projection_state(
                        work.episode_key,
                        EpisodeProjectionState.PENDING,
                        projector_version=self._projector.version,
                    )
                except Exception:
                    counts["error"] += 1
                    continue
                if pending not in {"pending", "unchanged"}:
                    counts["error"] += 1
                    continue
            attempted += 1
            projection = self._projector.project(source.snapshot)
            source_count += projection.source_count
            item_count += projection.item_count
            if projection.status != "ok" or projection.proposal is None:
                state = (
                    EpisodeProjectionState.REJECTED
                    if projection.status in {
                        "malformed",
                        "rejected_secret",
                        "invalid",
                        "abstained",
                    }
                    else EpisodeProjectionState.ERROR
                )
                self._mark_failure(repository, work, state)
                if state is EpisodeProjectionState.REJECTED:
                    counts["rejected"] += 1
                else:
                    counts["error"] += 1
                continue
            if not may_commit():
                self._mark_failure(
                    repository,
                    work,
                    EpisodeProjectionState.ERROR,
                )
                counts["error"] += 1
                continue
            try:
                stored = repository.store_projection(
                    projection.proposal,
                    revision_key=revision_key,
                    expected_active_turn_keys=source.snapshot.active_turn_keys,
                )
            except Exception:
                counts["error"] += 1
                self._mark_failure(
                    repository,
                    work,
                    EpisodeProjectionState.ERROR,
                )
                continue
            if stored.status == "stored":
                counts["stored"] += 1
            elif stored.status == "duplicate":
                counts["duplicate"] += 1
            elif stored.status in {
                "invalid",
                "invalid_sources",
                "not_found",
                "episode_not_projectable",
                "tombstoned",
                "stale_revision",
            }:
                self._mark_failure(
                    repository,
                    work,
                    EpisodeProjectionState.REJECTED,
                )
                counts["rejected"] += 1
            else:
                self._mark_failure(
                    repository,
                    work,
                    EpisodeProjectionState.ERROR,
                )
                counts["error"] += 1

        status = (
            "error"
            if counts["error"]
            else "stored"
            if counts["stored"]
            else "duplicate"
            if counts["duplicate"]
            else "rejected"
            if counts["rejected"]
            else "empty"
        )
        return ProjectionBatchResult(
            status=status,
            candidate_count=len(work_items),
            attempted_count=attempted,
            stored_count=counts["stored"],
            duplicate_count=counts["duplicate"],
            rejected_count=counts["rejected"],
            error_count=counts["error"],
            source_count=source_count,
            item_count=item_count,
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
                }
            )
        try:
            self._observer(fields)
        except Exception:
            return

    def schedule(self, group_id: int) -> str:
        if not self.enabled:
            return "disabled"
        if type(group_id) is not int or group_id <= 0:
            self._count("filtered")
            return "filtered"
        queue = self._queues.setdefault(group_id, deque())
        policy = self.service.policy
        group_pending = len(queue) + int(group_id in self._active_groups)
        if (
            self._pending >= policy.max_pending_global
            or group_pending >= policy.max_pending_per_group
        ):
            self._count("busy")
            return "busy"
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            self._count("busy")
            return "busy"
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
                    commit_allowed=commit_event.is_set,
                )
                self._count("stored", result.stored_count)
                self._count("duplicate", result.duplicate_count)
                self._count("rejected", result.rejected_count)
                self._count("error", result.error_count)
                if result.status == "empty":
                    self._count("empty")
                self._observe(result.status, started=started, result=result)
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
            "active_group_count": sum(
                not task.done()
                for task in self._workers.values()
            ),
            "counters": dict(self._counters),
        }

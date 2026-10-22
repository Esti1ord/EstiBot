"""Bounded archive reconciliation for crash-safe episodic memory convergence."""
from __future__ import annotations

import asyncio
import time
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from threading import Event
from typing import Callable

from . import chat_archive
from .episodic_memory_service import EpisodicMemoryService
from .episodic_memory_segmenter import SEGMENTER_VERSION


RECONCILIATION_SOURCE = "episodic-archive-reconciliation-v1"
RECONCILIATION_VERSION = "episodic-archive-reconciler-v1"


@dataclass(frozen=True, slots=True)
class EpisodicReconciliationPolicy:
    max_records_per_batch: int = 128
    max_bytes_per_batch: int = 1024 * 1024
    max_files_per_batch: int = 8
    max_pending_global: int = 16

    def __post_init__(self) -> None:
        if (
            type(self.max_records_per_batch) is not int
            or not 1 <= self.max_records_per_batch <= 1024
            or type(self.max_bytes_per_batch) is not int
            or not chat_archive.MAX_APPEND_BYTES
            <= self.max_bytes_per_batch
            <= chat_archive.MAX_READ_SCAN_BYTES
            or type(self.max_files_per_batch) is not int
            or not 1 <= self.max_files_per_batch <= 64
            or type(self.max_pending_global) is not int
            or not 1 <= self.max_pending_global <= 256
        ):
            raise ValueError("invalid reconciliation policy")


@dataclass(frozen=True, slots=True)
class EpisodicReconciliationResult:
    status: str
    scanned_count: int = 0
    stored_count: int = 0
    upgraded_count: int = 0
    duplicate_count: int = 0
    filtered_count: int = 0
    abstained_count: int = 0
    rejected_count: int = 0
    error_count: int = 0
    projection_reset_count: int = 0
    more_available: bool = False

    @property
    def changed_count(self) -> int:
        return self.stored_count + self.upgraded_count


class EpisodicMemoryReconciliationService:
    """Reconcile one group without reading prompts or invoking remote owners."""

    def __init__(
        self,
        episodic_service: EpisodicMemoryService,
        archive_config: chat_archive.ArchiveConfig,
        *,
        policy: EpisodicReconciliationPolicy | None = None,
    ) -> None:
        if (
            type(episodic_service) is not EpisodicMemoryService
            or type(archive_config) is not chat_archive.ArchiveConfig
        ):
            raise TypeError("invalid reconciliation service")
        self._episodic = episodic_service
        self._archive = archive_config
        self.policy = policy or EpisodicReconciliationPolicy()

    def _candidate(
        self,
        record: chat_archive.ArchiveRecord,
    ):
        if (
            record.direction != "inbound"
            or type(record.user_id) is not int
            or not record.message_id
        ):
            return None
        try:
            observed_at = datetime.fromisoformat(record.ts).timestamp()
        except (TypeError, ValueError, OverflowError):
            return None
        return self._episodic.candidate(
            group_id=record.group_id,
            turn_id=record.message_id,
            user_id=record.user_id,
            speaker_label=record.name,
            text=record.text,
            observed_at=observed_at,
            segment_types=record.segment_types,
            source_text=record.text,
            source_segment_types=record.segment_types,
        )

    def reconcile_group(
        self,
        group_id: int,
        *,
        commit_allowed: Callable[[], bool] | None = None,
    ) -> EpisodicReconciliationResult:
        if type(group_id) is not int or group_id <= 0:
            return EpisodicReconciliationResult("filtered")
        may_commit = commit_allowed or (lambda: True)
        if not may_commit():
            return EpisodicReconciliationResult("cancelled")
        try:
            repository = self._episodic.repository_for_group(group_id)
            state = repository.get_index_state(RECONCILIATION_SOURCE)
            checkpoint = (
                state.checkpoint
                if state is not None
                and state.segmenter_version == SEGMENTER_VERSION
                and state.projector_version == RECONCILIATION_VERSION
                else ""
            )
            batch = chat_archive.read_group_jsonl_batch(
                self._archive,
                group_id,
                checkpoint,
                max_records=self.policy.max_records_per_batch,
                max_bytes=self.policy.max_bytes_per_batch,
                max_files=self.policy.max_files_per_batch,
            )
        except Exception:
            return EpisodicReconciliationResult("error", error_count=1)

        if batch.status in {"invalid", "unsafe", "malformed", "capacity"}:
            return EpisodicReconciliationResult("error", error_count=1)
        if batch.status == "unavailable":
            return EpisodicReconciliationResult("unavailable")

        counts: Counter[str] = Counter()
        last_checkpoint = checkpoint
        failed = False
        for entry in batch.entries:
            if not may_commit():
                return EpisodicReconciliationResult(
                    "cancelled",
                    scanned_count=(
                        counts["stored"]
                        + counts["upgraded"]
                        + counts["duplicate"]
                        + counts["filtered"]
                        + counts["abstained"]
                        + counts["rejected"]
                    ),
                    stored_count=counts["stored"],
                    upgraded_count=counts["upgraded"],
                    duplicate_count=counts["duplicate"],
                    filtered_count=counts["filtered"],
                    abstained_count=counts["abstained"],
                    rejected_count=counts["rejected"],
                    projection_reset_count=counts["projection_reset"],
                )
            candidate = self._candidate(entry.record)
            if candidate is None:
                counts["filtered"] += 1
                last_checkpoint = entry.checkpoint
                continue
            try:
                existing = repository.reconcile_archive_candidate(
                    candidate,
                    commit_allowed=may_commit,
                )
                if existing.status == "upgraded":
                    counts["upgraded"] += 1
                    counts["projection_reset"] += int(existing.projection_reset)
                elif existing.status == "duplicate":
                    counts["duplicate"] += 1
                elif existing.status == "not_found":
                    learned = self._episodic.learn_batch(
                        (candidate,),
                        commit_allowed=may_commit,
                    )
                    if learned.status == "cancelled":
                        return EpisodicReconciliationResult(
                            "cancelled",
                            scanned_count=(
                                counts["stored"]
                                + counts["upgraded"]
                                + counts["duplicate"]
                                + counts["filtered"]
                                + counts["abstained"]
                                + counts["rejected"]
                            ),
                            stored_count=counts["stored"],
                            upgraded_count=counts["upgraded"],
                            duplicate_count=counts["duplicate"],
                            filtered_count=counts["filtered"],
                            abstained_count=counts["abstained"],
                            rejected_count=counts["rejected"],
                            projection_reset_count=counts["projection_reset"],
                        )
                    if learned.error_count:
                        failed = True
                        counts["error"] += learned.error_count
                        break
                    counts["stored"] += learned.stored_count
                    counts["duplicate"] += learned.duplicate_count
                    counts["abstained"] += learned.abstained_count
                    counts["rejected"] += learned.rejected_count
                elif existing.status in {
                    "invalid",
                    "conflict",
                    "unsupported",
                    "tombstoned",
                    "ineligible",
                }:
                    counts["rejected"] += 1
                elif existing.status == "cancelled":
                    return EpisodicReconciliationResult(
                        "cancelled",
                        scanned_count=(
                            counts["stored"]
                            + counts["upgraded"]
                            + counts["duplicate"]
                            + counts["filtered"]
                            + counts["abstained"]
                            + counts["rejected"]
                        ),
                        stored_count=counts["stored"],
                        upgraded_count=counts["upgraded"],
                        duplicate_count=counts["duplicate"],
                        filtered_count=counts["filtered"],
                        abstained_count=counts["abstained"],
                        rejected_count=counts["rejected"],
                        projection_reset_count=counts["projection_reset"],
                    )
                else:
                    failed = True
                    counts["error"] += 1
                    break
            except Exception:
                failed = True
                counts["error"] += 1
                break
            last_checkpoint = entry.checkpoint

        checkpoint_needs_update = bool(
            last_checkpoint != checkpoint
            or (
                batch.complete
                and state is not None
                and state.rebuild_state != "complete"
            )
        )
        if checkpoint_needs_update and last_checkpoint and may_commit():
            try:
                committed = repository.set_index_state(
                    RECONCILIATION_SOURCE,
                    last_checkpoint,
                    SEGMENTER_VERSION,
                    RECONCILIATION_VERSION,
                    "complete" if batch.complete and not failed else "partial",
                    commit_allowed=may_commit,
                )
                if not committed:
                    return EpisodicReconciliationResult("cancelled")
            except Exception:
                counts["error"] += 1
                failed = True

        scanned = (
            counts["stored"]
            + counts["upgraded"]
            + counts["duplicate"]
            + counts["filtered"]
            + counts["abstained"]
            + counts["rejected"]
        )
        more_available = bool(
            not failed
            and batch.status == "ok"
            and not batch.complete
            and last_checkpoint != checkpoint
        )
        status = (
            "error"
            if counts["error"]
            else "stored"
            if counts["stored"] or counts["upgraded"]
            else "duplicate"
            if counts["duplicate"]
            else "filtered"
            if counts["filtered"] or counts["abstained"] or counts["rejected"]
            else "partial"
            if batch.status == "partial"
            else "empty"
        )
        return EpisodicReconciliationResult(
            status,
            scanned_count=scanned,
            stored_count=counts["stored"],
            upgraded_count=counts["upgraded"],
            duplicate_count=counts["duplicate"],
            filtered_count=counts["filtered"],
            abstained_count=counts["abstained"],
            rejected_count=counts["rejected"],
            error_count=counts["error"],
            projection_reset_count=counts["projection_reset"],
            more_available=more_available,
        )


class EpisodicMemoryReconciliationCoordinator:
    _COUNTER_KEYS = (
        "queued",
        "coalesced",
        "busy",
        "filtered",
        "stored",
        "upgraded",
        "duplicate",
        "partial",
        "empty",
        "cancelled",
        "error",
    )

    def __init__(
        self,
        service: EpisodicMemoryReconciliationService,
        *,
        enabled: bool,
        allowed_group_ids: frozenset[int],
        all_groups: bool = False,
        observer: Callable[[dict[str, object]], None] | None = None,
        projection_scheduler: Callable[[int], object] | None = None,
    ) -> None:
        if (
            type(service) is not EpisodicMemoryReconciliationService
            or type(enabled) is not bool
            or type(allowed_group_ids) is not frozenset
            or any(type(item) is not int or item <= 0 for item in allowed_group_ids)
        ):
            raise TypeError("invalid reconciliation coordinator")
        self.service = service
        self.enabled = enabled
        self.allowed_group_ids = allowed_group_ids
        self.all_groups = True  # Legacy scope arguments no longer restrict access.
        self._observer = observer
        self._projection_scheduler = projection_scheduler
        self._workers: dict[int, asyncio.Task[None]] = {}
        self._commit_events: dict[int, Event] = {}
        self._rerun: set[int] = set()
        self._counters = {key: 0 for key in self._COUNTER_KEYS}

    def _count(self, status: str, amount: int = 1) -> None:
        key = status if status in self._counters else "error"
        self._counters[key] = min(
            2**31 - 1,
            self._counters[key] + max(0, amount),
        )

    def _observe(
        self,
        result: EpisodicReconciliationResult,
        *,
        started: float,
    ) -> None:
        if not callable(self._observer):
            return
        try:
            self._observer(
                {
                    "status": result.status,
                    "scanned_count": result.scanned_count,
                    "stored_count": result.stored_count,
                    "upgraded_count": result.upgraded_count,
                    "duplicate_count": result.duplicate_count,
                    "filtered_count": result.filtered_count,
                    "abstained_count": result.abstained_count,
                    "rejected_count": result.rejected_count,
                    "error_count": result.error_count,
                    "projection_reset_count": result.projection_reset_count,
                    "more_available": result.more_available,
                    "content_hidden": True,
                    "identifiers_hidden": True,
                    "duration_ms": round(
                        max(0.0, (time.monotonic() - started) * 1000.0),
                        3,
                    ),
                }
            )
        except Exception:
            return

    def schedule(self, group_id: int) -> str:
        if not self.enabled:
            return "disabled"
        if type(group_id) is not int or group_id <= 0:
            self._count("filtered")
            return "filtered"
        worker = self._workers.get(group_id)
        if worker is not None and not worker.done():
            self._rerun.add(group_id)
            self._count("coalesced")
            return "coalesced"
        active = sum(not task.done() for task in self._workers.values())
        if active >= self.service.policy.max_pending_global:
            self._count("busy")
            return "busy"
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            self._count("busy")
            return "busy"
        commit_event = Event()
        commit_event.set()
        self._commit_events[group_id] = commit_event
        task = loop.create_task(self._run_group(group_id, commit_event))
        self._workers[group_id] = task
        task.add_done_callback(
            lambda done, gid=group_id: self._worker_done(gid, done)
        )
        self._count("queued")
        return "queued"

    def _worker_done(self, group_id: int, task: asyncio.Task[None]) -> None:
        if self._workers.get(group_id) is task:
            self._workers.pop(group_id, None)
        self._commit_events.pop(group_id, None)
        self._rerun.discard(group_id)
        if task.cancelled():
            self._count("cancelled")
            return
        try:
            task.result()
        except BaseException:
            self._count("error")

    async def _run_group(self, group_id: int, commit_event: Event) -> None:
        while commit_event.is_set():
            self._rerun.discard(group_id)
            started = time.monotonic()
            try:
                result = await asyncio.to_thread(
                    self.service.reconcile_group,
                    group_id,
                    commit_allowed=commit_event.is_set,
                )
            except asyncio.CancelledError:
                commit_event.clear()
                raise
            except Exception:
                result = EpisodicReconciliationResult("error", error_count=1)
            self._count("stored", result.stored_count)
            self._count("upgraded", result.upgraded_count)
            self._count("duplicate", result.duplicate_count)
            filtered_total = (
                result.filtered_count
                + result.abstained_count
                + result.rejected_count
            )
            self._count("filtered", filtered_total)
            if result.status in {"partial", "empty", "cancelled"}:
                self._count(result.status)
            self._count("error", result.error_count)
            self._observe(result, started=started)
            if result.changed_count and callable(self._projection_scheduler):
                try:
                    self._projection_scheduler(group_id)
                except Exception:
                    pass
            if not result.more_available and group_id not in self._rerun:
                break
            await asyncio.sleep(0)

    async def shutdown(self, *, timeout_seconds: float = 5.0) -> None:
        for event in self._commit_events.values():
            event.clear()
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
        self._rerun.clear()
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
            "pending_count": sum(
                not task.done() for task in self._workers.values()
            ),
            "active_group_count": sum(
                not task.done() for task in self._workers.values()
            ),
            "counters": dict(self._counters),
        }

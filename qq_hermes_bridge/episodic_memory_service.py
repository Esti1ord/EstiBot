"""Write-only episodic learning service and independent bounded coordinator."""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import time
from collections import Counter, deque
from dataclasses import dataclass
from pathlib import Path
from threading import RLock
from typing import Callable

from .background_facts_extractor import contains_authentication_secret
from .episodic_memory_contracts import EpisodeDirection, EpisodeLifecycle, EpisodeTurnCandidate
from .episodic_memory_repository import EpisodicMemoryRepository
from .episodic_memory_segmenter import SEGMENTER_VERSION, SegmentationStatus, segment_turn
from .episodic_memory_source_reader import SOURCE_CANDIDATE_VERSION, source_digest_v2


@dataclass(frozen=True, slots=True)
class EpisodicMemoryPolicy:
    max_candidate_chars: int = 1200
    max_pending_global: int = 64
    max_pending_per_group: int = 16
    max_batch_turns: int = 12
    max_batch_chars: int = 6000
    batch_window_seconds: float = 0.15

    def __post_init__(self) -> None:
        bounds = (
            (self.max_candidate_chars, 32, 4000),
            (self.max_pending_global, 1, 1024),
            (self.max_pending_per_group, 1, 128),
            (self.max_batch_turns, 1, 64),
            (self.max_batch_chars, 256, 24000),
        )
        if any(type(value) is not int or not low <= value <= high for value, low, high in bounds):
            raise ValueError("invalid episodic policy")
        if (
            type(self.batch_window_seconds) is not float
            or not 0.0 <= self.batch_window_seconds <= 5.0
        ):
            raise ValueError("invalid episodic batch window")


@dataclass(frozen=True, slots=True)
class EpisodeLearnBatchResult:
    status: str
    candidate_count: int = 0
    stored_count: int = 0
    duplicate_count: int = 0
    abstained_count: int = 0
    rejected_count: int = 0
    error_count: int = 0


class EpisodicMemoryService:
    def __init__(
        self,
        root: Path,
        *,
        key_secret: bytes,
        policy: EpisodicMemoryPolicy | None = None,
    ) -> None:
        if not isinstance(root, Path) or not root.is_absolute():
            raise ValueError("invalid episodic root")
        if type(key_secret) is not bytes or len(key_secret) < 16:
            raise ValueError("invalid episodic key secret")
        self._root = root
        self._secret = bytes(key_secret)
        self.policy = policy or EpisodicMemoryPolicy()
        self._repositories: dict[int, EpisodicMemoryRepository] = {}
        self._lock = RLock()

    def opaque_key(self, group_id: int, namespace: str, value: object) -> str:
        if type(group_id) is not int or group_id <= 0:
            return ""
        if type(namespace) is not str or namespace not in {"turn", "speaker"}:
            return ""
        if type(value) is int and 0 <= value < 10**64:
            scalar = str(value)
        elif (
            type(value) is str
            and 1 <= len(value) <= 256
            and not any(ord(character) < 32 or ord(character) == 127 for character in value)
        ):
            scalar = value
        else:
            return ""
        payload = f"qq-hermes-episode-v1\0{group_id}\0{namespace}\0{scalar}".encode(
            "utf-8"
        )
        return hmac.new(self._secret, payload, hashlib.sha256).hexdigest()

    def candidate(
        self,
        *,
        group_id: int,
        turn_id: object,
        user_id: object,
        speaker_label: object,
        text: object,
        observed_at: object,
        reply_target_id: object = None,
        segment_types: tuple[str, ...] = (),
        source_text: object = None,
        source_segment_types: tuple[str, ...] = (),
    ) -> EpisodeTurnCandidate | None:
        if type(text) is not str:
            return None
        cleaned = " ".join(text.split())
        if (
            not cleaned
            or len(cleaned) > self.policy.max_candidate_chars
            or contains_authentication_secret(cleaned)
        ):
            return None
        turn_key = self.opaque_key(group_id, "turn", turn_id)
        speaker_key = self.opaque_key(group_id, "speaker", user_id)
        reply_target_key = (
            self.opaque_key(group_id, "turn", reply_target_id)
            if reply_target_id not in (None, "")
            else None
        )
        if not turn_key or not speaker_key or (reply_target_id not in (None, "") and not reply_target_key):
            return None
        if type(speaker_label) is not str or not speaker_label.strip():
            return None
        candidate_version = "episode-turn-v1"
        source_digest = None
        candidate_segment_types = segment_types
        if source_text is not None:
            if (
                type(source_text) is not str
                or not source_text
                or type(source_segment_types) is not tuple
                or any(type(item) is not str for item in source_segment_types)
            ):
                return None
            source_digest = source_digest_v2(
                speaker_key=speaker_key,
                text=source_text,
                observed_at=observed_at,
                direction=EpisodeDirection.INBOUND.value,
                segment_types=source_segment_types,
            )
            if not source_digest:
                return None
            candidate_version = SOURCE_CANDIDATE_VERSION
            candidate_segment_types = source_segment_types
        try:
            return EpisodeTurnCandidate(
                group_id=group_id,
                turn_key=turn_key,
                speaker_key=speaker_key,
                speaker_label=speaker_label.strip(),
                text=cleaned,
                observed_at=observed_at,
                direction=EpisodeDirection.INBOUND,
                is_bot=False,
                reply_target_turn_key=reply_target_key,
                segment_types=candidate_segment_types,
                source_digest=source_digest,
                candidate_version=candidate_version,
            )
        except (TypeError, ValueError):
            return None

    def repository_for_group(self, group_id: int) -> EpisodicMemoryRepository:
        if type(group_id) is not int or group_id <= 0:
            raise ValueError("invalid episodic group")
        with self._lock:
            repository = self._repositories.get(group_id)
            if repository is None:
                repository = EpisodicMemoryRepository(
                    self._root / str(group_id),
                    group_id=group_id,
                )
                self._repositories[group_id] = repository
            return repository

    def learn_batch(
        self,
        candidates: tuple[EpisodeTurnCandidate, ...],
        *,
        commit_allowed: Callable[[], bool] | None = None,
    ) -> EpisodeLearnBatchResult:
        if type(candidates) is not tuple or not candidates:
            return EpisodeLearnBatchResult("empty")
        if len(candidates) > self.policy.max_batch_turns:
            return EpisodeLearnBatchResult("rejected", rejected_count=len(candidates))
        if any(type(candidate) is not EpisodeTurnCandidate for candidate in candidates):
            return EpisodeLearnBatchResult("rejected", rejected_count=len(candidates))
        ordered = tuple(sorted(candidates, key=lambda item: (item.observed_at, item.turn_key)))
        if sum(len(candidate.text) for candidate in ordered) > self.policy.max_batch_chars:
            return EpisodeLearnBatchResult("rejected", rejected_count=len(candidates))
        if len({candidate.group_id for candidate in ordered}) != 1:
            return EpisodeLearnBatchResult("rejected", rejected_count=len(candidates))
        repository = self.repository_for_group(ordered[0].group_id)
        may_commit = commit_allowed or (lambda: True)
        counts: Counter[str] = Counter()
        for candidate in ordered:
            try:
                if not may_commit():
                    return EpisodeLearnBatchResult(
                        "cancelled",
                        candidate_count=len(ordered),
                        stored_count=counts["stored"],
                        duplicate_count=counts["duplicate"],
                        abstained_count=counts["abstained"],
                        rejected_count=counts["rejected"],
                        error_count=counts["error"],
                    )
                context = repository.segmentation_context(now=candidate.observed_at)
                decision = segment_turn(candidate, context)
                if decision.status is SegmentationStatus.INVALID:
                    counts["rejected"] += 1
                    continue
                if decision.status is SegmentationStatus.ABSTAINED:
                    counts["abstained"] += 1
                    continue
                transition_failed = False
                for episode_key in decision.dormant_episode_keys:
                    transition = repository.transition_episode(
                        episode_key,
                        EpisodeLifecycle.DORMANT,
                        at=candidate.observed_at,
                        commit_allowed=may_commit,
                    )
                    if transition == "cancelled":
                        return EpisodeLearnBatchResult(
                            "cancelled",
                            candidate_count=len(ordered),
                            stored_count=counts["stored"],
                            duplicate_count=counts["duplicate"],
                            abstained_count=counts["abstained"],
                            rejected_count=counts["rejected"],
                            error_count=counts["error"],
                        )
                    if transition not in {"dormant", "unchanged"}:
                        transition_failed = True
                        break
                if transition_failed:
                    counts["error"] += 1
                    continue
                stored = repository.record_assignment(
                    candidate,
                    decision.assignment,
                    segmenter_version=SEGMENTER_VERSION,
                    commit_allowed=may_commit,
                )
                if stored.status == "cancelled":
                    return EpisodeLearnBatchResult(
                        "cancelled",
                        candidate_count=len(ordered),
                        stored_count=counts["stored"],
                        duplicate_count=counts["duplicate"],
                        abstained_count=counts["abstained"],
                        rejected_count=counts["rejected"],
                        error_count=counts["error"],
                    )
                if stored.status in {"stored", "duplicate", "abstained"}:
                    counts[stored.status] += 1
                elif stored.status in {"capacity"}:
                    counts["error"] += 1
                else:
                    counts["rejected"] += 1
            except Exception:
                counts["error"] += 1
        status = (
            "error"
            if counts["error"]
            else "stored"
            if counts["stored"]
            else "duplicate"
            if counts["duplicate"]
            else "abstained"
            if counts["abstained"]
            else "rejected"
        )
        return EpisodeLearnBatchResult(
            status=status,
            candidate_count=len(ordered),
            stored_count=counts["stored"],
            duplicate_count=counts["duplicate"],
            abstained_count=counts["abstained"],
            rejected_count=counts["rejected"],
            error_count=counts["error"],
        )


class EpisodicMemoryCoordinator:
    _COUNTER_KEYS = (
        "queued",
        "busy",
        "filtered",
        "stored",
        "duplicate",
        "abstained",
        "rejected",
        "cancelled",
        "error",
    )

    def __init__(
        self,
        service: EpisodicMemoryService,
        *,
        enabled: bool,
        allowed_group_ids: frozenset[int],
        all_groups: bool = False,
        observer: Callable[[dict[str, object]], None] | None = None,
        projection_scheduler: Callable[[int], object] | None = None,
    ) -> None:
        if type(service) is not EpisodicMemoryService or type(enabled) is not bool:
            raise TypeError("invalid episodic coordinator")
        if type(allowed_group_ids) is not frozenset or any(
            type(item) is not int or item <= 0 for item in allowed_group_ids
        ):
            raise TypeError("invalid episodic allowlist")
        self.service = service
        self.enabled = enabled
        self.allowed_group_ids = allowed_group_ids
        self.all_groups = True  # Legacy scope arguments no longer restrict access.
        self._observer = observer
        self._projection_scheduler = projection_scheduler
        self._queues: dict[int, deque[EpisodeTurnCandidate]] = {}
        self._workers: dict[int, asyncio.Task[None]] = {}
        self._active_counts: dict[int, int] = {}
        self._pending = 0
        self._counters = {key: 0 for key in self._COUNTER_KEYS}

    def _count(self, status: str, amount: int = 1) -> None:
        key = status if status in self._counters else "error"
        self._counters[key] = min(2**31 - 1, self._counters[key] + max(0, amount))

    def _observe(
        self,
        status: str,
        *,
        batch_size: int,
        started: float,
        result: EpisodeLearnBatchResult | None = None,
    ) -> None:
        if not callable(self._observer):
            return
        fields: dict[str, object] = {
            "status": status,
            "batch_size": batch_size,
            "duration_ms": round(max(0.0, (time.monotonic() - started) * 1000.0), 3),
        }
        if type(result) is EpisodeLearnBatchResult:
            fields.update(
                {
                    "stored_count": result.stored_count,
                    "duplicate_count": result.duplicate_count,
                    "abstained_count": result.abstained_count,
                    "rejected_count": result.rejected_count,
                    "error_count": result.error_count,
                }
            )
        try:
            self._observer(fields)
        except Exception:
            return

    def schedule(self, candidate: EpisodeTurnCandidate | None) -> str:
        if not self.enabled:
            return "disabled"
        if type(candidate) is not EpisodeTurnCandidate:
            self._count("filtered")
            return "filtered"
        queue = self._queues.setdefault(candidate.group_id, deque())
        policy = self.service.policy
        group_pending = len(queue) + self._active_counts.get(candidate.group_id, 0)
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
        queue.append(candidate)
        self._pending += 1
        worker = self._workers.get(candidate.group_id)
        if worker is None or worker.done():
            task = loop.create_task(self._run_group(candidate.group_id))
            self._workers[candidate.group_id] = task
            task.add_done_callback(
                lambda done, group_id=candidate.group_id: self._worker_done(group_id, done)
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
        policy = self.service.policy
        while self._queues.get(group_id):
            if policy.batch_window_seconds:
                await asyncio.sleep(policy.batch_window_seconds)
            queue = self._queues.get(group_id)
            if not queue:
                break
            batch: list[EpisodeTurnCandidate] = []
            chars = 0
            while queue and len(batch) < policy.max_batch_turns:
                candidate = queue[0]
                if batch and chars + len(candidate.text) > policy.max_batch_chars:
                    break
                queue.popleft()
                batch.append(candidate)
                chars += len(candidate.text)
            if not queue:
                self._queues.pop(group_id, None)
            self._active_counts[group_id] = len(batch)
            started = time.monotonic()
            try:
                result = await asyncio.to_thread(self.service.learn_batch, tuple(batch))
                self._count("stored", result.stored_count)
                self._count("duplicate", result.duplicate_count)
                self._count("abstained", result.abstained_count)
                self._count("rejected", result.rejected_count)
                self._count("error", result.error_count)
                self._observe(result.status, batch_size=len(batch), started=started, result=result)
                if result.stored_count and callable(self._projection_scheduler):
                    try:
                        self._projection_scheduler(group_id)
                    except Exception:
                        pass
            except asyncio.CancelledError:
                self._observe("cancelled", batch_size=len(batch), started=started)
                raise
            except Exception:
                self._count("error")
                self._observe("error", batch_size=len(batch), started=started)
            finally:
                self._active_counts.pop(group_id, None)
                self._pending = max(0, self._pending - len(batch))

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
            "active_group_count": sum(not task.done() for task in self._workers.values()),
            "counters": dict(self._counters),
        }

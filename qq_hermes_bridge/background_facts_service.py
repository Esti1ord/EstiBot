"""Background fact orchestration, local policy, retrieval and async admission."""
from __future__ import annotations

import asyncio
import contextvars
import functools
import hashlib
import hmac
import math
import threading
import time
from collections import Counter, deque
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .background_facts_contracts import (
    BackgroundEvidenceBundle,
    BackgroundQuery,
    ClaimPolarity,
    FactKind,
    FactLearningCandidate,
    FactObservation,
    FactProposal,
)
from .background_facts_extractor import (
    MAX_BATCH_CHARS,
    MAX_BATCH_TURNS,
    SemanticFactExtractor,
    contains_authentication_secret,
)
from .background_facts_repository import BackgroundFactRepository, RepositoryDiagnostics


_DEFAULT_TTL_DAYS: dict[FactKind, int | None] = {
    FactKind.PERSON_ATTRIBUTE: 365,
    FactKind.RELATIONSHIP: 365,
    FactKind.PREFERENCE: 730,
    FactKind.EXPERIENCE: 3650,
    FactKind.HEALTH: 90,
    FactKind.LOCATION: 180,
    FactKind.GROUP_NORM: None,
    FactKind.GROUP_EVENT: 365,
    FactKind.RECURRING_TOPIC: 730,
    FactKind.EXTERNAL_CLAIM: 90,
    FactKind.UNRESOLVED_COMMITMENT: 30,
}


@dataclass(frozen=True, slots=True)
class BackgroundFactPolicy:
    max_candidate_chars: int = 1200
    max_batch_turns: int = MAX_BATCH_TURNS
    max_batch_chars: int = MAX_BATCH_CHARS
    max_pending_global: int = 64
    max_pending_per_group: int = 16
    extraction_timeout_seconds: float = 15.0
    batch_window_seconds: float = 0.15
    retrieval_max_facts: int = 8
    retrieval_max_chars: int = 1200

    def __post_init__(self) -> None:
        integer_fields = (
            (self.max_candidate_chars, 32, 4000),
            (self.max_batch_turns, 1, MAX_BATCH_TURNS),
            (self.max_batch_chars, 128, MAX_BATCH_CHARS),
            (self.max_pending_global, 1, 1024),
            (self.max_pending_per_group, 1, 128),
            (self.retrieval_max_facts, 1, 16),
            (self.retrieval_max_chars, 100, 4000),
        )
        if any(type(value) is not int or not minimum <= value <= maximum for value, minimum, maximum in integer_fields):
            raise ValueError("invalid background fact policy")
        for value, maximum in ((self.extraction_timeout_seconds, 120.0), (self.batch_window_seconds, 5.0)):
            if type(value) not in {int, float} or type(value) is bool or not math.isfinite(float(value)):
                raise ValueError("invalid background fact timing")
            if not 0.0 <= float(value) <= maximum:
                raise ValueError("invalid background fact timing")


@dataclass(frozen=True, slots=True)
class LearnBatchResult:
    status: str
    candidate_count: int = 0
    proposal_count: int = 0
    stored_count: int = 0
    duplicate_count: int = 0
    rejected_count: int = 0
    contradicted_count: int = 0
    eligible_count: int = 0


def _bounded_label(value: object) -> str:
    if type(value) is not str:
        return "群友"
    cleaned = " ".join(value.replace("\r", " ").replace("\n", " ").split())[:80]
    return cleaned or "群友"


def render_evidence_bundle(bundle: BackgroundEvidenceBundle, *, max_chars: int = 1200) -> str:
    if type(bundle) is not BackgroundEvidenceBundle or not bundle.evidence:
        return ""
    bounded = max(100, min(4000, max_chars if type(max_chars) is int else 1200))
    lines = [
        "以下是本群自动学习且当前置信度达到 0.60 的背景事实。只在与当前话题直接相关时使用；若与当前消息冲突，以当前消息为准，不要主动暴露记忆系统。"
    ]
    for evidence in bundle.evidence:
        line = f"- {evidence.text}"
        if sum(len(item) + 1 for item in lines) + len(line) > bounded:
            break
        lines.append(line)
    return "\n".join(lines) if len(lines) > 1 else ""


class BackgroundFactService:
    def __init__(
        self,
        base_directory: Path,
        extractor: SemanticFactExtractor,
        *,
        key_secret: bytes,
        policy: BackgroundFactPolicy | None = None,
    ) -> None:
        if not isinstance(base_directory, Path) or type(extractor) is not SemanticFactExtractor:
            raise TypeError("invalid background fact service dependency")
        if type(key_secret) is not bytes or len(key_secret) < 16:
            raise ValueError("invalid key secret")
        self._base = base_directory
        self._extractor = extractor
        self._secret = bytes(key_secret)
        self.policy = policy if type(policy) is BackgroundFactPolicy else BackgroundFactPolicy()
        self._repositories: dict[int, BackgroundFactRepository] = {}
        self._lock = threading.RLock()

    def opaque_key(self, group_id: int, namespace: str, value: object = "") -> str:
        if type(group_id) is not int or group_id <= 0 or type(namespace) is not str or not namespace:
            return ""
        payload = f"{group_id}:{namespace}:{value}".encode("utf-8")
        return hmac.new(self._secret, payload, hashlib.sha256).hexdigest()[:40]

    def repository_for_group(self, group_id: int) -> BackgroundFactRepository:
        if type(group_id) is not int or group_id <= 0:
            raise ValueError("invalid group")
        with self._lock:
            repository = self._repositories.get(group_id)
            if repository is None:
                repository = BackgroundFactRepository(self._base / str(group_id))
                self._repositories[group_id] = repository
            return repository

    def candidate(
        self,
        *,
        group_id: int,
        turn_id: object,
        user_id: object,
        speaker_label: object,
        text: object,
        observed_at: float | None = None,
    ) -> FactLearningCandidate | None:
        if type(group_id) is not int or group_id <= 0 or type(text) is not str:
            return None
        cleaned = " ".join(text.replace("\r", " ").replace("\n", " ").split())
        if not cleaned or len(cleaned) > self.policy.max_candidate_chars or contains_authentication_secret(cleaned):
            return None
        speaker_key = self.opaque_key(group_id, "speaker", user_id)
        turn_key = self.opaque_key(group_id, "turn", turn_id)
        if not speaker_key or not turn_key:
            return None
        current = time.time() if observed_at is None else observed_at
        try:
            return FactLearningCandidate(
                group_id=group_id, turn_key=turn_key, speaker_key=speaker_key,
                speaker_label=_bounded_label(speaker_label), text=cleaned,
                observed_at=current,
            )
        except (TypeError, ValueError):
            return None

    def _resolve_subject(
        self,
        proposal: FactProposal,
        candidates_by_ref: dict[str, FactLearningCandidate],
        group_id: int,
    ) -> tuple[str, str] | None:
        if proposal.subject_ref in candidates_by_ref:
            candidate = candidates_by_ref[proposal.subject_ref]
            return candidate.speaker_key, candidate.speaker_label
        if proposal.subject_ref == "group":
            return self.opaque_key(group_id, "subject", "group"), "本群"
        if proposal.subject_ref == "external":
            return self.opaque_key(group_id, "external", proposal.subject_text), proposal.subject_text
        if proposal.subject_ref.startswith("named:"):
            label = proposal.subject_ref[6:].strip()
            if not label or len(label) > 80:
                return None
            return self.opaque_key(group_id, "named", label), proposal.subject_text
        return None

    def _observation_from_proposal(
        self,
        proposal: FactProposal,
        candidates: tuple[FactLearningCandidate, ...],
        index: int,
    ) -> FactObservation | None:
        refs = {f"s{position}": candidate for position, candidate in enumerate(candidates)}
        source = refs.get(proposal.source_ref)
        subject = self._resolve_subject(proposal, refs, candidates[0].group_id)
        if source is None or subject is None:
            return None
        subject_key, subject_text = subject
        self_claim = bool(proposal.self_claim and subject_key == source.speaker_key)
        correction = bool(proposal.correction or proposal.polarity is ClaimPolarity.CORRECTION)
        ttl_days = _DEFAULT_TTL_DAYS[proposal.kind]
        expires_at = None if ttl_days is None else source.observed_at + ttl_days * 86400.0
        observation_key = self.opaque_key(
            candidates[0].group_id,
            "observation",
            "|".join((
                self._extractor.version, source.turn_key, str(index), subject_key,
                proposal.predicate, proposal.object_text, proposal.polarity.value,
            )),
        )
        if not observation_key or contains_authentication_secret(
            " ".join((subject_text, proposal.predicate, proposal.object_text))
        ):
            return None
        try:
            return FactObservation(
                observation_key=observation_key, subject_key=subject_key,
                subject_text=subject_text, predicate=proposal.predicate,
                object_text=proposal.object_text, kind=proposal.kind,
                polarity=proposal.polarity, speaker_key=source.speaker_key,
                source_turn_key=source.turn_key, observed_at=source.observed_at,
                extractor_confidence=proposal.extractor_confidence,
                certainty=proposal.certainty, self_claim=self_claim,
                correction=correction, extractor_version=self._extractor.version,
                expires_at=expires_at,
            )
        except (TypeError, ValueError):
            return None

    def learn_batch(
        self, candidates: tuple[FactLearningCandidate, ...], *,
        commit_allowed: Callable[[], bool] | None = None,
    ) -> LearnBatchResult:
        if type(candidates) is not tuple or not candidates:
            return LearnBatchResult("filtered")
        group_id = candidates[0].group_id if type(candidates[0]) is FactLearningCandidate else 0
        if group_id <= 0 or any(type(item) is not FactLearningCandidate or item.group_id != group_id for item in candidates):
            return LearnBatchResult("filtered")
        may_commit = commit_allowed or (lambda: True)
        if not may_commit():
            return LearnBatchResult("cancelled", candidate_count=len(candidates))
        extraction = self._extractor.extract(candidates)
        if not may_commit():
            return LearnBatchResult("cancelled", candidate_count=len(candidates))
        if extraction.status != "ok":
            return LearnBatchResult(
                extraction.status, candidate_count=len(candidates), rejected_count=extraction.rejected_count,
            )
        repository = self.repository_for_group(group_id)
        counts: Counter[str] = Counter()
        rejected = extraction.rejected_count
        for index, proposal in enumerate(extraction.proposals):
            observation = self._observation_from_proposal(proposal, candidates, index)
            if observation is None:
                rejected += 1
                continue
            try:
                result = repository.store_observation(observation, commit_allowed=may_commit)
            except Exception:
                counts["storage_error"] += 1
                continue
            if result.status == "cancelled":
                return LearnBatchResult(
                    "cancelled", candidate_count=len(candidates),
                    proposal_count=len(extraction.proposals),
                    stored_count=counts["stored"] + counts["stored_negative"],
                )
            counts[result.status] += 1
            if result.lifecycle == "contradicted":
                counts["contradicted"] += 1
            if result.lifecycle == "eligible":
                counts["eligible"] += 1
        status = "stored" if counts["stored"] or counts["stored_negative"] else (
            "storage_error" if counts["storage_error"] else "empty"
        )
        return LearnBatchResult(
            status=status, candidate_count=len(candidates),
            proposal_count=len(extraction.proposals),
            stored_count=counts["stored"] + counts["stored_negative"],
            duplicate_count=counts["duplicate"], rejected_count=rejected,
            contradicted_count=counts["contradicted"], eligible_count=counts["eligible"],
        )

    def retrieve(self, query: BackgroundQuery, *, now: float | None = None) -> BackgroundEvidenceBundle:
        if type(query) is not BackgroundQuery:
            return BackgroundEvidenceBundle.empty("invalid", "query")
        repository = self.repository_for_group(query.group_id)
        if not repository.database_path.is_file():
            return BackgroundEvidenceBundle.empty("missing")
        try:
            return repository.retrieve(query, now=now)
        except Exception:
            return BackgroundEvidenceBundle.empty("error", "storage")

    def diagnostics(self, group_id: int) -> RepositoryDiagnostics:
        return self.repository_for_group(group_id).diagnostics()


class BackgroundFactCoordinator:
    """One worker per group with bounded global/per-group admission."""

    _COUNTER_KEYS = (
        "queued", "busy", "filtered", "stored", "empty", "duplicate",
        "rejected_secret", "malformed", "provider_error", "storage_error",
        "timeout", "cancelled", "error",
    )

    def __init__(
        self,
        service: BackgroundFactService,
        *,
        enabled: bool,
        allowed_group_ids: frozenset[int],
        all_groups: bool = False,
        observer: Callable[[dict[str, object]], None] | None = None,
    ) -> None:
        if type(service) is not BackgroundFactService or type(enabled) is not bool:
            raise TypeError("invalid coordinator")
        if type(allowed_group_ids) is not frozenset or any(type(item) is not int or item <= 0 for item in allowed_group_ids):
            raise TypeError("invalid allowlist")
        self.service = service
        self.enabled = enabled
        self.allowed_group_ids = allowed_group_ids
        self.all_groups = True  # Legacy scope arguments no longer restrict access.
        self._observer = observer
        self._queues: dict[int, deque[FactLearningCandidate]] = {}
        self._workers: dict[int, asyncio.Task[None]] = {}
        self._active_jobs: dict[int, asyncio.Future[LearnBatchResult]] = {}
        self._active_counts: dict[int, int] = {}
        self._commit_events: dict[int, threading.Event] = {}
        self._closing = False
        self._pending = 0
        self._counters = {key: 0 for key in self._COUNTER_KEYS}

    def _count(self, status: str, amount: int = 1) -> None:
        key = status if status in self._counters else "error"
        self._counters[key] = min(2**31 - 1, self._counters[key] + max(0, amount))

    def _observe(
        self, status: str, *, batch_size: int, started: float,
        result: LearnBatchResult | None = None, phase: str = "completion",
    ) -> None:
        if not callable(self._observer):
            return
        fields: dict[str, object] = {
            "status": status,
            "phase": phase,
            "batch_size": batch_size,
            "duration_ms": round(max(0.0, (time.monotonic() - started) * 1000.0), 3),
        }
        if type(result) is LearnBatchResult:
            fields.update({
                "proposal_count": result.proposal_count,
                "stored_count": result.stored_count,
                "rejected_count": result.rejected_count,
                "eligible_count": result.eligible_count,
            })
        try:
            self._observer(fields)
        except Exception:
            return

    def schedule(self, candidate: FactLearningCandidate | None) -> str:
        if not self.enabled or self._closing:
            return "disabled"
        if type(candidate) is not FactLearningCandidate:
            self._count("filtered")
            return "filtered"
        queue = self._queues.setdefault(candidate.group_id, deque())
        policy = self.service.policy
        group_pending = len(queue) + self._active_counts.get(candidate.group_id, 0)
        if self._pending >= policy.max_pending_global or group_pending >= policy.max_pending_per_group:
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
        if (worker is None or worker.done()) and candidate.group_id not in self._active_jobs:
            task = loop.create_task(self._run_group(candidate.group_id))
            self._workers[candidate.group_id] = task
            task.add_done_callback(lambda done, gid=candidate.group_id: self._worker_done(gid, done))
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

    def _job_done(
        self, group_id: int, job: asyncio.Future[LearnBatchResult], *,
        batch_size: int, started: float, commit_event: threading.Event,
    ) -> None:
        """Own the real executor result and reservation after wrapper cancellation."""
        try:
            result = job.result()
            if result.status != "cancelled" or commit_event.is_set():
                self._count(result.status)
            self._count("duplicate", result.duplicate_count)
            self._observe(result.status, batch_size=batch_size, started=started, result=result)
        except BaseException:
            self._count("error")
            self._observe("error", batch_size=batch_size, started=started)
        finally:
            self._active_jobs.pop(group_id, None)
            self._active_counts.pop(group_id, None)
            self._commit_events.pop(group_id, None)
            self._pending = max(0, self._pending - batch_size)
        worker = self._workers.get(group_id)
        if (self._queues.get(group_id) and not self._closing and self.enabled
            and (worker is None or worker.done())):
            task = asyncio.create_task(self._run_group(group_id))
            self._workers[group_id] = task
            task.add_done_callback(lambda done, gid=group_id: self._worker_done(gid, done))

    async def _run_group(self, group_id: int) -> None:
        policy = self.service.policy
        while self._queues.get(group_id):
            if policy.batch_window_seconds:
                await asyncio.sleep(policy.batch_window_seconds)
            queue = self._queues.get(group_id)
            if not queue:
                break
            batch: list[FactLearningCandidate] = []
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
            started = time.monotonic()
            commit_event = threading.Event()
            commit_event.set()
            call = functools.partial(
                self.service.learn_batch, tuple(batch),
                commit_allowed=lambda: commit_event.is_set() and self.enabled,
            )
            try:
                job = asyncio.get_running_loop().run_in_executor(
                    None, contextvars.copy_context().run, call,
                )
            except Exception:
                self._pending = max(0, self._pending - len(batch))
                self._count("error")
                self._observe("error", batch_size=len(batch), started=started)
                continue
            self._active_jobs[group_id] = job
            self._active_counts[group_id] = len(batch)
            self._commit_events[group_id] = commit_event
            job.add_done_callback(functools.partial(
                self._job_done, group_id, batch_size=len(batch),
                started=started, commit_event=commit_event,
            ))
            try:
                done, _pending = await asyncio.wait({job}, timeout=policy.extraction_timeout_seconds)
                if not done:
                    self._count("timeout")
                    self._observe("timeout", batch_size=len(batch), started=started, phase="wait")
                    # This wait never cancels the executor future or consumes
                    # its result; the completion callback is the outcome owner.
                    await asyncio.wait({job})
            except asyncio.CancelledError:
                commit_event.clear()
                self._observe("cancelled", batch_size=len(batch), started=started, phase="wait")
                raise

    async def shutdown(self, *, timeout_seconds: float = 5.0) -> None:
        self._closing = True
        tasks = tuple(task for task in self._workers.values() if not task.done())
        jobs = tuple(job for job in self._active_jobs.values() if not job.done())
        if tasks or jobs:
            _done, pending = await asyncio.wait(
                {*tasks, *jobs}, timeout=max(0.0, min(30.0, timeout_seconds)),
            )
            if pending:
                for event in self._commit_events.values():
                    event.clear()
                cancelled = [task for task in tasks if not task.done()]
                for task in cancelled:
                    task.cancel()
                await asyncio.gather(*cancelled, return_exceptions=True)
        queued = sum(len(queue) for queue in self._queues.values())
        self._queues.clear()
        self._pending = max(0, self._pending - queued)
        self._workers = {group_id: task for group_id, task in self._workers.items() if not task.done()}

    def health(self) -> dict[str, object]:
        return {
            "enabled": self.enabled,
            "closing": self._closing,
            "all_groups": self.all_groups,
            "allowlist_count": 0,
            "pending_count": self._pending,
            "active_group_count": len(set(self._active_jobs) | {
                group_id for group_id, task in self._workers.items() if not task.done()
            }),
            "active_job_count": len(self._active_jobs),
            "counters": dict(self._counters),
        }

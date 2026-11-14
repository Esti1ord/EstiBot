"""Route-aware bounded scheduling primitives for OCR/image recognition."""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
import math
import time
from typing import Generic, TypeVar


T = TypeVar("T")
Observer = Callable[[str, dict[str, object]], None]
Operation = Callable[[], Awaitable[T]]


@dataclass(frozen=True)
class OCRSchedulerConfig:
    fetch_limit: int = 4
    preprocess_limit: int = 2
    local_limit: int = 1
    background_local_limit: int = 1
    provider_limit: int = 2
    direct_reserved_preprocess_slots: int = 1
    direct_reserved_provider_slots: int = 1
    context_queue_timeout_seconds: float = 5.0
    context_result_ttl_seconds: float = 45.0

    def __post_init__(self) -> None:
        fetch_limit = _bounded_int(self.fetch_limit, minimum=1, default=4)
        preprocess_limit = _bounded_int(self.preprocess_limit, minimum=1, default=2)
        local_limit = _bounded_int(self.local_limit, minimum=1, default=1)
        background_local_limit = min(
            local_limit,
            _bounded_int(self.background_local_limit, minimum=1, default=1),
        )
        provider_limit = _bounded_int(self.provider_limit, minimum=1, default=2)
        requested_preprocess_reservation = _bounded_int(
            self.direct_reserved_preprocess_slots,
            minimum=0,
            default=1,
        )
        effective_preprocess_reservation = min(
            requested_preprocess_reservation,
            max(0, preprocess_limit - 1),
        )
        requested_provider_reservation = _bounded_int(
            self.direct_reserved_provider_slots,
            minimum=0,
            default=1,
        )
        effective_provider_reservation = min(
            requested_provider_reservation,
            max(0, provider_limit - 1),
        )
        queue_timeout = _finite_nonnegative(self.context_queue_timeout_seconds, default=5.0)
        result_ttl = _finite_nonnegative(self.context_result_ttl_seconds, default=45.0)
        object.__setattr__(self, "fetch_limit", fetch_limit)
        object.__setattr__(self, "preprocess_limit", preprocess_limit)
        object.__setattr__(self, "local_limit", local_limit)
        object.__setattr__(
            self,
            "background_local_limit",
            background_local_limit,
        )
        object.__setattr__(self, "provider_limit", provider_limit)
        object.__setattr__(
            self,
            "direct_reserved_preprocess_slots",
            effective_preprocess_reservation,
        )
        object.__setattr__(
            self,
            "direct_reserved_provider_slots",
            effective_provider_reservation,
        )
        object.__setattr__(self, "context_queue_timeout_seconds", queue_timeout)
        object.__setattr__(self, "context_result_ttl_seconds", result_ttl)

    @property
    def background_preprocess_limit(self) -> int:
        return self.preprocess_limit - self.direct_reserved_preprocess_slots

    @property
    def background_provider_limit(self) -> int:
        return self.provider_limit - self.direct_reserved_provider_slots


@dataclass(frozen=True)
class OCRStageResult(Generic[T]):
    status: str
    value: T | None
    queue_wait_ms: int


def _bounded_int(value: object, *, minimum: int, default: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError, OverflowError):
        parsed = default
    return max(minimum, min(10_000, parsed))


def _finite_nonnegative(value: object, *, default: float) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError, OverflowError):
        parsed = default
    if not math.isfinite(parsed) or parsed < 0:
        parsed = default
    return max(0.0, min(3600.0, parsed))


def normalize_route(route: object) -> str:
    return "direct" if str(route or "").strip().lower() == "direct" else "background"


class OCRScheduler:
    """Own fetch/preprocess/local/provider admission without retaining content-bearing work."""

    def __init__(
        self,
        config: OCRSchedulerConfig,
        *,
        observer: Observer | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.config = config
        self._observer = observer
        self._clock = clock
        self._fetch_slots = asyncio.Semaphore(config.fetch_limit)
        self._preprocess_slots = asyncio.Semaphore(config.preprocess_limit)
        self._background_preprocess_slots = asyncio.Semaphore(
            config.background_preprocess_limit
        )
        self._local_slots = asyncio.Semaphore(config.local_limit)
        self._background_local_slots = asyncio.Semaphore(
            config.background_local_limit
        )
        self._provider_slots = asyncio.Semaphore(config.provider_limit)
        self._background_provider_slots = asyncio.Semaphore(config.background_provider_limit)

    def context_result_expired(self, enqueued_at: float | None) -> bool:
        ttl = self.config.context_result_ttl_seconds
        if ttl <= 0:
            return False
        age = self._age_seconds(enqueued_at)
        return age is None or age > ttl

    async def run_fetch(
        self,
        route: object,
        enqueued_at: float | None,
        operation: Operation[T],
    ) -> OCRStageResult[T]:
        normalized_route = normalize_route(route)
        started = self._safe_clock()
        admitted = await self._acquire(self._fetch_slots, normalized_route, enqueued_at)
        queue_wait_ms = self._elapsed_ms(started)
        if not admitted:
            self._observe("fetch", normalized_route, "stale", queue_wait_ms)
            return OCRStageResult(status="stale", value=None, queue_wait_ms=queue_wait_ms)
        self._observe("fetch", normalized_route, "admitted", queue_wait_ms)
        try:
            return OCRStageResult(status="admitted", value=await operation(), queue_wait_ms=queue_wait_ms)
        finally:
            self._fetch_slots.release()

    async def run_preprocess(
        self,
        route: object,
        enqueued_at: float | None,
        operation: Operation[T],
    ) -> OCRStageResult[T]:
        normalized_route = normalize_route(route)
        started = self._safe_clock()
        background_acquired = False
        if normalized_route == "background":
            background_acquired = await self._acquire(
                self._background_preprocess_slots,
                normalized_route,
                enqueued_at,
                queue_started_at=started,
            )
            if not background_acquired:
                queue_wait_ms = self._elapsed_ms(started)
                self._observe("preprocess", normalized_route, "stale", queue_wait_ms)
                return OCRStageResult(status="stale", value=None, queue_wait_ms=queue_wait_ms)
        preprocess_acquired = False
        try:
            preprocess_acquired = await self._acquire(
                self._preprocess_slots,
                normalized_route,
                enqueued_at,
                queue_started_at=started,
            )
            queue_wait_ms = self._elapsed_ms(started)
            if not preprocess_acquired:
                self._observe("preprocess", normalized_route, "stale", queue_wait_ms)
                return OCRStageResult(status="stale", value=None, queue_wait_ms=queue_wait_ms)
            self._observe("preprocess", normalized_route, "admitted", queue_wait_ms)
            return OCRStageResult(status="admitted", value=await operation(), queue_wait_ms=queue_wait_ms)
        finally:
            if preprocess_acquired:
                self._preprocess_slots.release()
            if background_acquired:
                self._background_preprocess_slots.release()

    async def run_local(
        self,
        route: object,
        enqueued_at: float | None,
        operation: Operation[T],
    ) -> OCRStageResult[T]:
        normalized_route = normalize_route(route)
        started = self._safe_clock()
        background_acquired = False
        if normalized_route == "background":
            background_acquired = await self._acquire(
                self._background_local_slots,
                normalized_route,
                enqueued_at,
                queue_started_at=started,
            )
            if not background_acquired:
                queue_wait_ms = self._elapsed_ms(started)
                self._observe("local", normalized_route, "stale", queue_wait_ms)
                return OCRStageResult(
                    status="stale",
                    value=None,
                    queue_wait_ms=queue_wait_ms,
                )
        admitted = False
        try:
            admitted = await self._acquire(
                self._local_slots,
                normalized_route,
                enqueued_at,
                queue_started_at=started,
            )
            queue_wait_ms = self._elapsed_ms(started)
            if not admitted:
                self._observe("local", normalized_route, "stale", queue_wait_ms)
                return OCRStageResult(
                    status="stale",
                    value=None,
                    queue_wait_ms=queue_wait_ms,
                )
            self._observe("local", normalized_route, "admitted", queue_wait_ms)
            return OCRStageResult(
                status="admitted",
                value=await operation(),
                queue_wait_ms=queue_wait_ms,
            )
        finally:
            if admitted:
                self._local_slots.release()
            if background_acquired:
                self._background_local_slots.release()

    async def run_provider(
        self,
        route: object,
        enqueued_at: float | None,
        operation: Operation[T],
    ) -> OCRStageResult[T]:
        normalized_route = normalize_route(route)
        started = self._safe_clock()
        background_acquired = False
        if normalized_route == "background":
            background_acquired = await self._acquire(
                self._background_provider_slots,
                normalized_route,
                enqueued_at,
                queue_started_at=started,
            )
            if not background_acquired:
                queue_wait_ms = self._elapsed_ms(started)
                self._observe("provider", normalized_route, "stale", queue_wait_ms)
                return OCRStageResult(status="stale", value=None, queue_wait_ms=queue_wait_ms)
        provider_acquired = False
        try:
            provider_acquired = await self._acquire(
                self._provider_slots,
                normalized_route,
                enqueued_at,
                queue_started_at=started,
            )
            queue_wait_ms = self._elapsed_ms(started)
            if not provider_acquired:
                self._observe("provider", normalized_route, "stale", queue_wait_ms)
                return OCRStageResult(status="stale", value=None, queue_wait_ms=queue_wait_ms)
            self._observe("provider", normalized_route, "admitted", queue_wait_ms)
            return OCRStageResult(status="admitted", value=await operation(), queue_wait_ms=queue_wait_ms)
        finally:
            if provider_acquired:
                self._provider_slots.release()
            if background_acquired:
                self._background_provider_slots.release()

    async def _acquire(
        self,
        semaphore: asyncio.Semaphore,
        route: str,
        enqueued_at: float | None,
        *,
        queue_started_at: float | None = None,
    ) -> bool:
        if route == "direct" or self.config.context_queue_timeout_seconds <= 0:
            await semaphore.acquire()
            return True
        # Initial fetch admission uses the original enqueue time. Later stages
        # share their own queue deadline across reserved and total slots; active
        # download/inference time is not queue wait. Freshness still uses origin.
        remaining = self._remaining_queue_seconds(
            enqueued_at if queue_started_at is None else queue_started_at
        )
        if remaining is None or remaining <= 0:
            return False
        try:
            await asyncio.wait_for(semaphore.acquire(), timeout=remaining)
        except TimeoutError:
            return False
        return True

    def _remaining_queue_seconds(self, enqueued_at: float | None) -> float | None:
        age = self._age_seconds(enqueued_at)
        if age is None:
            return None
        return self.config.context_queue_timeout_seconds - age

    def _age_seconds(self, enqueued_at: float | None) -> float | None:
        if enqueued_at is None:
            return 0.0
        try:
            started = float(enqueued_at)
        except (TypeError, ValueError):
            return None
        current = self._safe_clock()
        if current is None or not math.isfinite(started) or started > current:
            return None
        return current - started

    def _safe_clock(self) -> float | None:
        try:
            value = float(self._clock())
        except Exception:
            return None
        return value if math.isfinite(value) else None

    def _elapsed_ms(self, started: float | None) -> int:
        current = self._safe_clock()
        if started is None or current is None or current < started:
            return 0
        return max(0, int((current - started) * 1000))

    def _observe(self, stage: str, route: str, status: str, queue_wait_ms: int) -> None:
        if self._observer is None:
            return
        try:
            self._observer(
                "ocr_scheduler_wait",
                {
                    "stage": stage,
                    "route": route,
                    "status": status,
                    "queue_wait_ms": max(0, int(queue_wait_ms)),
                },
            )
        except Exception:
            return

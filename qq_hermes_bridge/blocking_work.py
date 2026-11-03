"""Bound synchronous work without mistaking a wait timeout for a stopped thread."""
from __future__ import annotations

import asyncio
from concurrent.futures import Future
from contextvars import copy_context
import threading
import time
from typing import Callable, TypeVar

T = TypeVar("T")


class Busy(RuntimeError):
    pass


class TimedOut(TimeoutError):
    pass


class BoundedWork:
    """No queue: keep one owner per key until actual completion, even on timeout."""

    def __init__(self, capacity: int = 4):
        self.capacity = capacity
        self._active: dict[object, Future] = {}
        self._lock = threading.Lock()
        self._started: dict[object, float] = {}

    def oldest_active_age(self) -> float:
        """Age of real unfinished work, including timed-out/cancelled waiters."""
        now = time.monotonic()
        with self._lock:
            return max((max(0.0, now - self._started[key])
                        for key, future in self._active.items() if not future.done()), default=0.0)

    async def run(self, key: object, callback: Callable[[], T], *, timeout: float) -> T:
        context = copy_context()
        future = Future()
        with self._lock:
            if key in self._active or len(self._active) >= self.capacity:
                raise Busy("blocking_work_busy")
            self._active[key] = future
            self._started[key] = time.monotonic()

        def work():
            try:
                future.set_result(context.run(callback))
            except BaseException as exc:
                future.set_exception(exc)
            finally:
                with self._lock:
                    self._active.pop(key, None)
                    self._started.pop(key, None)

        try:
            # A stalled native call cannot be killed safely. Daemon ownership
            # bounds its count and allows normal process shutdown to finish.
            threading.Thread(target=work, name="bounded-local-work", daemon=True).start()
        except BaseException:
            with self._lock:
                self._active.pop(key, None)
                self._started.pop(key, None)
            raise
        wrapped = asyncio.wrap_future(future)
        # Retrieve late failures even when the waiting request was cancelled.
        wrapped.add_done_callback(lambda done: None if done.cancelled() else done.exception())
        try:
            return await asyncio.wait_for(asyncio.shield(wrapped), timeout=timeout)
        except asyncio.TimeoutError as exc:
            raise TimedOut("blocking_work_timeout") from exc

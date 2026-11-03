"""Recover indefinitely stuck local context workers via the service supervisor.

The normal 10-second reply wait remains independent. Only actual prompt worker
age can trigger this watchdog; model/API latency and queue size cannot.
"""
from __future__ import annotations

import asyncio
import faulthandler
import math
import os
import sys
from typing import Callable

from .blocking_work import BoundedWork


def terminate_stalled_context() -> None:
    # Code locations only: faulthandler prints neither locals nor source lines.
    # A native thread cannot be safely killed or its slot reused in this process.
    try:
        os.write(2, b"context_worker_stalled: local context worker exceeded recovery deadline\n")
        faulthandler.dump_traceback(file=sys.stderr, all_threads=True)
    finally:
        # Graceful executor shutdown can wait forever on the same native lock.
        # Existing systemd Restart=always restarts the complete process after 5s.
        os._exit(70)


class ContextWatchdog:
    def __init__(self, worker: BoundedWork, *, max_seconds: float = 120.0,
                 recover: Callable[[], None] = terminate_stalled_context):
        if not math.isfinite(max_seconds) or max_seconds <= 0:
            raise ValueError("invalid context recovery deadline")
        self.worker = worker
        self.max_seconds = max_seconds
        self.recover = recover
        self._loop: asyncio.AbstractEventLoop | None = None
        self._handle: asyncio.TimerHandle | None = None

    def start(self) -> None:
        if self._loop is None:
            self._loop = asyncio.get_running_loop()
            self._check()

    def stop(self) -> None:
        if self._handle is not None:
            self._handle.cancel()
            self._handle = None
        self._loop = None

    def _check(self) -> None:
        if self.worker.oldest_active_age() >= self.max_seconds:
            self.stop()
            self.recover()
            return
        self._handle = self._loop.call_later(min(5.0, self.max_seconds / 4), self._check)

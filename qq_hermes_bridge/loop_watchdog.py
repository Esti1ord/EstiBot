"""Restart a stalled event loop using CPython's GIL-independent traceback timer.

Owns the process-global faulthandler timer while the application is serving.
Tracebacks contain code locations, without locals or application payloads.
"""
from __future__ import annotations

import asyncio
import faulthandler
import math
import sys


def timeout_from_value(value: str) -> float:
    """Zero disables recovery; invalid configuration retains the 120s default."""
    try:
        seconds = float(value)
    except (TypeError, ValueError):
        return 120.0
    if not math.isfinite(seconds) or seconds < 0:
        return 120.0
    return 0.0 if seconds == 0 else max(30.0, min(3600.0, seconds))


class LoopWatchdog:
    def __init__(self, timeout_seconds: float = 120.0):
        if not math.isfinite(timeout_seconds) or timeout_seconds < 0:
            raise ValueError("invalid watchdog timeout")
        self.timeout_seconds = timeout_seconds
        self._loop: asyncio.AbstractEventLoop | None = None
        self._handle: asyncio.TimerHandle | None = None

    def start(self) -> None:
        if self.timeout_seconds == 0 or self._loop is not None:
            return
        self._loop = asyncio.get_running_loop()
        try:
            self._heartbeat()
        except BaseException:
            self.stop()
            raise

    def _heartbeat(self) -> None:
        # This timer runs in C, even when Python cannot acquire the GIL. Only
        # the main event loop can renew it; background model work cannot hide
        # a stuck loop. exit=True bypasses a potentially deadlocked shutdown.
        faulthandler.dump_traceback_later(
            self.timeout_seconds, file=sys.stderr, exit=True,
        )
        self._handle = self._loop.call_later(
            min(5.0, self.timeout_seconds / 4), self._heartbeat,
        )

    def stop(self) -> None:
        if self._loop is None:
            return
        if self._handle is not None:
            self._handle.cancel()
            self._handle = None
        faulthandler.cancel_dump_traceback_later()
        self._loop = None

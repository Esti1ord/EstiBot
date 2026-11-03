import asyncio
from contextvars import ContextVar
import threading

import pytest

from qq_hermes_bridge.blocking_work import BoundedWork, Busy, TimedOut


async def entered(event):
    async with asyncio.timeout(2):
        while not event.is_set():
            await asyncio.sleep(.001)


@pytest.mark.parametrize("cancel", [False, True])
def test_timeout_or_cancel_keeps_real_ownership_without_blocking_loop(cancel):
    worker = BoundedWork(capacity=2)
    started, release, finished = threading.Event(), threading.Event(), threading.Event()
    value = ContextVar("test_context", default="missing")
    def blocked():
        assert value.get() == "copied"
        assert threading.current_thread().daemon
        started.set()
        try:
            assert release.wait(3)
            raise ValueError("late failure")
        finally:
            finished.set()

    async def scenario():
        value.set("copied")
        task = asyncio.create_task(worker.run(1, blocked, timeout=.03))
        await entered(started)
        # A separate group can still finish while the first worker is blocked.
        assert await worker.run(2, lambda: "ready", timeout=1) == "ready"
        if cancel:
            task.cancel()
        with pytest.raises(asyncio.CancelledError if cancel else TimedOut):
            await task
        with pytest.raises(Busy):
            await worker.run(1, lambda: pytest.fail("duplicate dispatched"), timeout=1)
        release.set()
        await entered(finished)
        # Reclaim occurs on actual worker completion, not on the wait timeout.
        async with asyncio.timeout(2):
            while True:
                try:
                    assert await worker.run(1, lambda: "recovered", timeout=1) == "recovered"
                    break
                except Busy:
                    await asyncio.sleep(.001)
    try:
        asyncio.run(scenario())
    finally:
        release.set()


def test_global_capacity_has_no_hidden_queue():
    worker = BoundedWork(capacity=1)
    started, release = threading.Event(), threading.Event()
    def blocked():
        started.set()
        release.wait(3)
    async def scenario():
        task = asyncio.create_task(worker.run(1, blocked, timeout=1))
        await entered(started)
        with pytest.raises(Busy):
            await worker.run(2, lambda: pytest.fail("queued"), timeout=1)
        release.set()
        await task
    try:
        asyncio.run(scenario())
    finally:
        release.set()

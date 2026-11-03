"""Recovery must follow real local work, never merely a slow reply waiter."""
import asyncio
from pathlib import Path
import subprocess
import sys
import threading

import pytest

from qq_hermes_bridge.blocking_work import BoundedWork, TimedOut
from qq_hermes_bridge.context_watchdog import ContextWatchdog
from test_blocking_work import entered


@pytest.mark.parametrize('cancel', [False, True])
def test_stalled_real_work_recovers_once_after_waiter_ends(cancel):
    worker = BoundedWork()
    started, release = threading.Event(), threading.Event()
    def blocked():
        started.set()
        release.wait(3)
    async def scenario():
        recovered = asyncio.Event()
        calls = []
        def recover():
            calls.append(1)
            recovered.set()
        watchdog = ContextWatchdog(worker, max_seconds=.15, recover=recover)
        task = asyncio.create_task(worker.run('private group', blocked, timeout=.04))
        await entered(started)
        watchdog.start()
        try:
            if cancel:
                task.cancel()
            with pytest.raises(asyncio.CancelledError if cancel else TimedOut):
                await task
            assert not calls
            assert worker.oldest_active_age() > 0
            await asyncio.wait_for(recovered.wait(), 2)
            assert calls == [1] and watchdog._loop is None
        finally:
            release.set()
            watchdog.stop()
    try:
        asyncio.run(scenario())
    finally:
        release.set()


def test_late_completion_releases_age_and_does_not_restart():
    worker = BoundedWork()
    started, release, done = threading.Event(), threading.Event(), threading.Event()
    calls = []
    def blocked():
        started.set()
        release.wait(3)
        done.set()
    async def scenario():
        watchdog = ContextWatchdog(worker, max_seconds=.2, recover=lambda: calls.append(1))
        task = asyncio.create_task(worker.run(1, blocked, timeout=.02))
        await entered(started)
        watchdog.start()
        try:
            with pytest.raises(TimedOut):
                await task
            release.set()
            await entered(done)
            await asyncio.sleep(.25)
            assert worker.oldest_active_age() == 0 and calls == []
        finally:
            watchdog.stop()
    try:
        asyncio.run(scenario())
    finally:
        release.set()


def test_native_stall_recovery_exits_with_code_only_stack():
    code = '''
import asyncio, threading
from qq_hermes_bridge.blocking_work import BoundedWork, TimedOut
from qq_hermes_bridge.context_watchdog import ContextWatchdog
worker = BoundedWork()
def permanently_blocked():
    private_chat_text = "invented-private-chat-sentinel"
    threading.Event().wait()
async def main():
    ContextWatchdog(worker, max_seconds=.15).start()
    try:
        await worker.run("private-group-sentinel", permanently_blocked, timeout=.02)
    except TimedOut:
        pass
    await asyncio.sleep(5)
asyncio.run(main())
'''
    result = subprocess.run([sys.executable, '-c', code], cwd=Path(__file__).resolve().parents[1],
                            capture_output=True, text=True, timeout=8)
    assert result.returncode == 70
    assert 'context_worker_stalled' in result.stderr and 'permanently_blocked' in result.stderr
    assert 'invented-private-chat-sentinel' not in result.stderr
    assert 'private-group-sentinel' not in result.stderr


def test_runtime_starts_and_stops_context_recovery(monkeypatch):
    from test_persona_and_commands import load_bridge_module
    bridge = load_bridge_module()
    calls = []
    class Watchdog:
        def __init__(self, worker):
            assert worker is bridge._prompt_build_work
        def start(self):
            calls.append('start')
        def stop(self):
            calls.append('stop')
    monkeypatch.setattr(bridge.context_watchdog, 'ContextWatchdog', Watchdog)
    async def noop(*args, **kwargs):
        pass
    for name in ('warm_style_learning_cards', 'warm_local_ocr_runtime', 'wait_ocr_semantic_tasks',
                 'wait_feedback_learning_tasks'):
        monkeypatch.setattr(bridge, name, noop)
    monkeypatch.setattr(bridge, 'start_memory_organization', lambda: None)
    monkeypatch.setattr(bridge, 'schedule_episodic_memory_reconciliation', lambda group: None)
    async def scenario():
        async with bridge.app_lifespan(bridge.app):
            assert calls == ['start']
        assert calls == ['start', 'stop']
    asyncio.run(scenario())

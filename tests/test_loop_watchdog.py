"""Watchdog tests never signal the pytest process or touch live runtime state."""
import asyncio
from pathlib import Path
import subprocess
import sys
import textwrap

import pytest

from qq_hermes_bridge import loop_watchdog


@pytest.mark.parametrize("value, expected", [
    ("0", 0), ("120", 120), ("30", 30), ("1", 30), ("9999", 3600),
    ("bad", 120), ("nan", 120), ("inf", 120), ("-1", 120),
])
def test_timeout_configuration(value, expected):
    assert loop_watchdog.timeout_from_value(value) == expected


def test_heartbeat_renewal_and_idempotent_stop(monkeypatch):
    arms, cancels = [], []
    monkeypatch.setattr(loop_watchdog.faulthandler, "dump_traceback_later",
                        lambda seconds, **kw: arms.append((seconds, kw)))
    monkeypatch.setattr(loop_watchdog.faulthandler, "cancel_dump_traceback_later",
                        lambda: cancels.append(True))

    async def run():
        watchdog = loop_watchdog.LoopWatchdog(.12)
        watchdog.start()
        watchdog.start()
        assert len(arms) == 1
        await asyncio.sleep(.1)
        assert len(arms) >= 2
        watchdog.stop()
        count = len(arms)
        await asyncio.sleep(.06)
        assert len(arms) == count
        watchdog.stop()

    asyncio.run(run())
    assert cancels == [True]
    assert all(seconds == .12 and kw["exit"] is True for seconds, kw in arms)


def test_disabled_watchdog_never_arms_or_cancels_global_timer(monkeypatch):
    def unexpected(*args, **kwargs):
        raise AssertionError("disabled watchdog touched global timer")
    monkeypatch.setattr(loop_watchdog.faulthandler, "dump_traceback_later", unexpected)
    monkeypatch.setattr(loop_watchdog.faulthandler, "cancel_dump_traceback_later", unexpected)
    watchdog = loop_watchdog.LoopWatchdog(0)
    watchdog.start()
    watchdog.stop()


@pytest.mark.parametrize("blocking", [True, False])
def test_actual_timer_exits_only_for_stalled_loop(blocking):
    # A child process exercises the real C timer and os._exit without risking
    # pytest. Async wait models a slow provider; time.sleep blocks the loop.
    script = textwrap.dedent(f"""
        import asyncio, time
        from qq_hermes_bridge.loop_watchdog import LoopWatchdog
        async def main():
            watchdog = LoopWatchdog(.4)
            watchdog.start()
            {'time.sleep(1.2)' if blocking else 'await asyncio.sleep(1.2)'}
            watchdog.stop()
            # A stopped watchdog must not terminate normal shutdown.
            time.sleep(.6)
        asyncio.run(main())
    """)
    result = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True,
        timeout=10, cwd=Path(__file__).resolve().parents[1],
    )
    if blocking:
        assert result.returncode == 1
        assert "Timeout" in result.stderr
        assert "main" in result.stderr
    else:
        assert result.returncode == 0
        assert "Timeout" not in result.stderr


def test_lifespan_owns_watchdog_and_stops_before_cleanup(monkeypatch):
    from test_admin_routes import load_bridge_module
    bridge = load_bridge_module()
    calls = []

    class FakeWatchdog:
        def __init__(self, timeout):
            calls.append(("configured", timeout))
        def start(self):
            calls.append("start")
        def stop(self):
            calls.append("stop")

    async def noop(*args, **kwargs):
        pass

    async def cleanup():
        assert calls[-1] == "stop"

    monkeypatch.setenv("EVENT_LOOP_WATCHDOG_SECONDS", "120")
    monkeypatch.setattr(bridge.loop_watchdog, "LoopWatchdog", FakeWatchdog)
    monkeypatch.setattr(bridge, "start_memory_organization", lambda: None)
    for name in ("warm_style_learning_cards", "warm_local_ocr_runtime",
                 "wait_feedback_learning_tasks", "wait_style_learning_tasks"):
        monkeypatch.setattr(bridge, name, noop)
    monkeypatch.setattr(bridge, "wait_ocr_semantic_tasks", cleanup)

    async def run():
        with pytest.raises(RuntimeError, match="invented"):
            async with bridge.app_lifespan(bridge.app):
                assert calls[-1] == "start"
                raise RuntimeError("invented")

    asyncio.run(run())
    assert calls == [("configured", 120), "start", "stop"]

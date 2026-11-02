import asyncio
import sqlite3
import threading
import time

from qq_hermes_bridge.availability import AvailabilityRecorder
from test_availability import ONLINE, OFFLINE, load_bridge, owner


def test_writer_keeps_observation_time_and_order_during_disk_delay(owner, monkeypatch):
    store, clock = owner
    entered, release, complete = threading.Event(), threading.Event(), threading.Event()
    original = store.observe
    seen = []

    def delayed(status, **kwargs):
        entered.set()
        assert release.wait(3)
        original(status, **kwargs)
        seen.append((status['online'], kwargs['observed_at']))
        if len(seen) == 3:
            complete.set()

    monkeypatch.setattr(store, 'observe', delayed)
    recorder = AvailabilityRecorder(store)
    recorder.start(ONLINE)
    try:
        assert entered.wait(1)
        clock.advance(1)
        recorder.submit(OFFLINE)
        clock.advance(1)
        recorder.submit(ONLINE)
        clock.advance(60)
        release.set()
        assert complete.wait(2)
        assert seen == [(True, 100000), (False, 100001), (True, 100002)]
        with sqlite3.connect(store.path) as db:
            assert db.execute('SELECT observed FROM availability_meta').fetchone()[0] == 100002
        # Late persistence does not turn the unobserved 60 seconds into online.
        assert store.report()['current']['reason'] == 'monitoring_gap'
    finally:
        release.set()
        recorder.stop()
    assert not recorder.worker.is_alive()
    assert store.report()['current']['reason'] == 'bridge_stopped'


def test_bounded_queue_overflow_marks_unknown_and_retains_latest_state(owner, monkeypatch):
    store, clock = owner
    entered, release, complete = threading.Event(), threading.Event(), threading.Event()
    original = store.observe

    def delayed(status, **kwargs):
        entered.set()
        assert release.wait(3)
        original(status, **kwargs)
        if kwargs['observed_at'] == 100007:
            complete.set()

    monkeypatch.setattr(store, 'observe', delayed)
    recorder = AvailabilityRecorder(store)
    recorder.start(ONLINE)
    try:
        assert entered.wait(1)
        for i in range(70):
            clock.value = 100000 + (i + 1) / 10
            recorder.submit(OFFLINE if i % 2 == 0 else ONLINE)
        assert recorder.pending.qsize() <= 64
        release.set()
        assert complete.wait(2)
        report = store.report()
        assert report['current']['state'] == 'online'
        assert any(r['reason'] == 'monitoring_gap' for r in report['intervals'])
        assert report['seconds']['unknown'] >= 6.5
    finally:
        release.set()
        recorder.stop()


def test_shutdown_is_bounded_and_stop_never_overtakes_pending_write(owner, monkeypatch):
    store, _ = owner
    entered, release = threading.Event(), threading.Event()
    observed = []
    def delayed(status, **kwargs):
        entered.set()
        release.wait(3)
        observed.append('observe')
    monkeypatch.setattr(store, 'observe', delayed)
    monkeypatch.setattr(store, 'stop', lambda: observed.append('stop'))
    recorder = AvailabilityRecorder(store)
    recorder.start(ONLINE)
    try:
        assert entered.wait(1)
        started = time.monotonic()
        recorder.stop(timeout=.01)
        assert time.monotonic() - started < .5
        assert observed == []
        recorder.submit(OFFLINE)
        assert recorder.pending.empty()
    finally:
        release.set()
        recorder.worker.join(2)
    assert observed == ['observe', 'stop']
    assert recorder.worker.daemon and not recorder.worker.is_alive()


def test_actual_lifespan_and_transport_callback_stay_responsive_with_blocked_store(owner, monkeypatch):
    bridge = load_bridge()
    store, _ = owner
    entered, release = threading.Event(), threading.Event()
    calls = []
    main_thread = threading.get_ident()
    original = store.observe
    def blocked(status, **kwargs):
        calls.append(threading.get_ident())
        entered.set()
        assert release.wait(3)
        original(status, **kwargs)
    monkeypatch.setattr(store, 'observe', blocked)
    monkeypatch.setattr(bridge, 'AVAILABILITY_STORE', store)
    monkeypatch.setattr(bridge, 'ONEBOT_REVERSE_WS_ENABLED', True)
    async def noop():
        pass
    monkeypatch.setattr(bridge, 'warm_style_learning_cards', noop)
    monkeypatch.setattr(bridge, 'warm_local_ocr_runtime', noop)
    monkeypatch.setattr(bridge, 'start_memory_organization', lambda: None)
    async def run():
        async with bridge.app_lifespan(bridge.app):
            try:
                assert await asyncio.to_thread(entered.wait, 1)
                bridge.ONEBOT_REVERSE_WS.on_status(ONLINE)
                # These loop turns are possible while the writer is blocked.
                await asyncio.wait_for(asyncio.sleep(.01), timeout=.5)
                assert calls and all(t != main_thread for t in calls)
            finally:
                release.set()
        assert bridge.ONEBOT_REVERSE_WS.on_status is None
        assert store.report()['current']['reason'] == 'bridge_stopped'
    asyncio.run(run())

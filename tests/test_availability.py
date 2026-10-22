import asyncio
import importlib.util
import sqlite3
from pathlib import Path

import pytest
from fastapi import HTTPException

from qq_hermes_bridge.availability import AvailabilityStore, connection_state


ONLINE = {"enabled": True, "connected": True, "online": True, "online_confirmed": True}
OFFLINE = {**ONLINE, "online": False}


class Clock:
    def __init__(self):
        self.value = 100_000.

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += seconds


@pytest.fixture
def owner(tmp_path):
    clock = Clock()
    return AvailabilityStore(tmp_path / "availability.sqlite3", now=clock), clock


def test_pending_heartbeat_is_unknown_and_failure_reasons_are_distinct():
    assert connection_state({"connected": True, "online": False}) == ("unknown", "awaiting_status")
    assert connection_state({"connected": False}) == ("offline", "ws_disconnected")
    assert connection_state(OFFLINE) == ("offline", "qq_offline")
    assert connection_state({**ONLINE, "heartbeat_stale": True}) == ("offline", "heartbeat_timeout")
    assert connection_state({**ONLINE, "enabled": False}) == ("unknown", "transport_disabled")


def test_intervals_coalesce_and_totals_exclude_unknown(owner):
    store, clock = owner
    store.start({"connected": True})
    clock.advance(5)
    store.observe(ONLINE)
    clock.advance(5)
    store.observe(ONLINE)
    clock.advance(5)
    store.observe(OFFLINE)
    clock.advance(10)
    store.observe(ONLINE)
    report = store.report()
    assert [v["state"] for v in report["intervals"]] == ["online", "offline", "online", "unknown"]
    assert report["seconds"] == {"online": 10, "offline": 10, "unknown": 5}
    assert report["online_ratio"] == .5
    assert report["coverage_ratio"] == .8
    assert report["intervals"][1]["duration_seconds"] == 10
    assert report["current"]["end"] is None


def test_abrupt_restart_preserves_last_checkpoint_and_marks_gap(owner):
    store, clock = owner
    store.start(ONLINE)
    clock.advance(5)
    store.observe(ONLINE)
    clock.advance(300)
    reopened = AvailabilityStore(store.path, now=clock)
    reopened.start(OFFLINE)
    report = reopened.report()
    assert report["seconds"] == {"online": 5, "offline": 0, "unknown": 300}
    assert report["intervals"][1]["reason"] == "monitoring_gap"
    assert report["intervals"][2]["end"] == 100_005


def test_clean_stop_is_offline_across_restart(owner):
    store, clock = owner
    store.start(ONLINE)
    clock.advance(5)
    store.stop()
    clock.advance(100)
    reopened = AvailabilityStore(store.path, now=clock)
    reopened.start(ONLINE)
    report = reopened.report()
    assert report["seconds"] == {"online": 5, "offline": 100, "unknown": 0}
    assert report["intervals"][1]["reason"] == "bridge_stopped"
    assert report["intervals"][1]["duration_seconds"] == 100


def test_suspend_without_restart_is_unknown(owner):
    store, clock = owner
    store.start(ONLINE)
    clock.advance(5)
    store.observe(ONLINE)
    clock.advance(600)
    store.observe(ONLINE)
    report = store.report()
    assert report["seconds"] == {"online": 5, "offline": 0, "unknown": 600}


def test_stale_writer_cannot_claim_online_time_and_report_is_read_only(owner):
    store, clock = owner
    store.start(ONLINE)
    clock.advance(5)
    store.observe(ONLINE)
    original = store.path.read_bytes()
    clock.advance(60)
    report = store.report()
    assert report["current"]["state"] == "unknown"
    assert report["current"]["reason"] == "monitoring_gap"
    assert report["seconds"] == {"online": 5, "offline": 0, "unknown": 60}
    assert report["intervals"][1]["end"] == 100_005
    assert store.path.read_bytes() == original


def test_window_clipping_and_display_limit_do_not_limit_totals(owner):
    store, clock = owner
    store.start(OFFLINE)
    store.stop()  # Known stopped service stays offline for an arbitrarily long gap.
    clock.advance(4000)
    store.start(ONLINE)
    for _ in range(4):
        clock.advance(5)
        store.observe(OFFLINE)
        clock.advance(5)
        store.observe(ONLINE)
    report = store.report(hours=1, limit=2)
    assert len(report["intervals"]) == 2
    assert report["truncated"]
    assert report["seconds"] == {"online": 20, "offline": 3580, "unknown": 0}


def test_disabled_store_and_report_before_start_create_nothing(tmp_path):
    disabled = AvailabilityStore(None)
    disabled.start(ONLINE)
    disabled.observe(OFFLINE)
    disabled.stop()
    assert disabled.report()["enabled"] is False
    unused = AvailabilityStore(tmp_path / "unused.sqlite3")
    assert unused.report()["intervals"] == []
    assert not unused.path.exists()


def test_storage_errors_never_interrupt_transport_and_can_recover(tmp_path):
    path = tmp_path / "broken.sqlite3"
    path.write_text("invalid database")
    store = AvailabilityStore(path)
    store.start(ONLINE)
    store.observe(OFFLINE)
    assert not store.recording
    assert store.errors == 2
    assert store.report()["read_error"]
    path.unlink()
    store.observe(ONLINE)
    assert store.recording
    assert store.report()["current"]["state"] == "online"


def test_wall_clock_rollback_never_creates_negative_intervals(owner):
    store, clock = owner
    store.start(ONLINE)
    clock.advance(-100)
    store.observe(OFFLINE)
    assert all(v["duration_seconds"] >= 0 for v in store.report()["intervals"])


def load_bridge():
    spec = importlib.util.spec_from_file_location("availability_runtime_test", Path(__file__).parents[1] / "bridge.py")
    bridge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bridge)
    return bridge


def test_admin_report_has_existing_auth_and_window_validation(owner, monkeypatch):
    from types import SimpleNamespace
    bridge = load_bridge()
    store, clock = owner
    monkeypatch.setattr(bridge, "AVAILABILITY_STORE", store)
    store.start(ONLINE)
    request = SimpleNamespace(client=SimpleNamespace(host="127.0.0.1"), headers={})
    assert asyncio.run(bridge.admin_availability(request, hours=1))["current"]["state"] == "online"
    with pytest.raises(HTTPException) as exc:
        asyncio.run(bridge.admin_availability(request, hours=0))
    assert exc.value.status_code == 400
    request.client.host = "198.51.100.10"
    with pytest.raises(HTTPException) as exc:
        asyncio.run(bridge.admin_availability(request))
    assert exc.value.status_code == 403


def test_lifespan_records_without_dashboard_and_stops_writer(owner, monkeypatch):
    bridge = load_bridge()
    store, clock = owner
    monkeypatch.setattr(bridge, "AVAILABILITY_STORE", store)
    monkeypatch.setattr(bridge, "ONEBOT_REVERSE_WS_ENABLED", True)

    async def noop():
        pass

    monkeypatch.setattr(bridge, "warm_style_learning_cards", noop)
    monkeypatch.setattr(bridge, "warm_local_ocr_runtime", noop)
    monkeypatch.setattr(bridge, "start_memory_organization", lambda: None)

    async def run():
        async with bridge.app_lifespan(bridge.app):
            assert bridge.ONEBOT_REVERSE_WS.on_status is not None
            clock.advance(5)
            bridge.ONEBOT_REVERSE_WS.on_status(ONLINE)
            # No /admin calls; let one periodic checkpoint execute too.
            monkeypatch.setattr(bridge.ONEBOT_REVERSE_WS, "status", lambda: ONLINE)
            clock.advance(5)
            await asyncio.sleep(5.1)
            with sqlite3.connect(store.path) as db:
                assert db.execute("SELECT observed FROM availability_meta").fetchone()[0] == clock.value
        assert bridge.ONEBOT_REVERSE_WS.on_status is None
        assert store.report()["current"]["reason"] == "bridge_stopped"

    asyncio.run(run())

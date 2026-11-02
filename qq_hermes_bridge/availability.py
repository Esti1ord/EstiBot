"""Content-free, durable QQ transport availability; no active probes or model calls."""
from __future__ import annotations

import queue
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Callable


def connection_state(status: dict[str, Any]) -> tuple[str, str]:
    if not status.get("enabled", True):
        return "unknown", "transport_disabled"
    if not status.get("connected"):
        return "offline", "ws_disconnected"
    if status.get("heartbeat_stale"):
        return "offline", "heartbeat_timeout"
    if not status.get("online_confirmed", False):
        return "unknown", "awaiting_status"
    return ("online", "connected") if status.get("online") else ("offline", "qq_offline")


class AvailabilityStore:
    """One process owns writes. A five-second checkpoint bounds crash uncertainty."""

    def __init__(self, path: Path | None, *, now: Callable[[], float] = time.time):
        self.path = path.resolve() if path is not None else None
        self.now = now
        self._lock = threading.RLock()
        self._started = False
        self.errors = 0
        self.recording = False

    def _open(self):
        assert self.path is not None
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=.1)
        db.row_factory = sqlite3.Row
        db.execute("CREATE TABLE IF NOT EXISTS availability_meta "
                   "(id INTEGER PRIMARY KEY CHECK(id=1), started REAL, observed REAL, running INTEGER)")
        db.execute("CREATE TABLE IF NOT EXISTS availability_intervals "
                   "(id INTEGER PRIMARY KEY, start REAL, end REAL, state TEXT, reason TEXT)")
        return db

    @staticmethod
    def _transition(db, at: float, state: str, reason: str):
        row = db.execute("SELECT * FROM availability_intervals ORDER BY id DESC LIMIT 1").fetchone()
        if row and row["state"] == state and row["reason"] == reason and row["end"] is None:
            return
        if row and row["end"] is None:
            db.execute("UPDATE availability_intervals SET end=? WHERE id=?", (at, row["id"]))
        db.execute("INSERT INTO availability_intervals(start,state,reason) VALUES(?,?,?)", (at, state, reason))

    def start(self, status: dict[str, Any], *, observed_at: float | None = None) -> None:
        if self.path is None:
            return
        with self._lock:
            if self._started:
                return
            db = None
            try:
                db = self._open()
                with db:
                    meta = db.execute("SELECT * FROM availability_meta WHERE id=1").fetchone()
                    at = max(self.now() if observed_at is None else observed_at, meta["observed"] if meta else 0)
                    if meta:
                        # Never stretch the last online observation across a crash/power loss.
                        if meta["running"] and at > meta["observed"]:
                            self._transition(db, meta["observed"], "unknown", "monitoring_gap")
                        db.execute("UPDATE availability_meta SET observed=?,running=1 WHERE id=1", (at,))
                    else:
                        db.execute("INSERT INTO availability_meta VALUES(1,?,?,1)", (at, at))
                    self._transition(db, at, *connection_state(status))
                self._started = self.recording = True
            except (OSError, sqlite3.Error):
                self.errors += 1
                self.recording = False
            finally:
                if db is not None:
                    db.close()

    def observe(self, status: dict[str, Any], *, observed_at: float | None = None, gap: bool = False) -> None:
        if self.path is None:
            return
        with self._lock:
            if not self._started:
                self.start(status, observed_at=observed_at)
                return
            self._write(*connection_state(status), running=True, observed_at=observed_at, gap=gap)

    def _write(self, state: str, reason: str, *, running: bool, observed_at: float | None = None, gap: bool = False):
        db = None
        try:
            db = self._open()
            with db:
                meta = db.execute("SELECT observed FROM availability_meta WHERE id=1").fetchone()
                at = max(self.now() if observed_at is None else observed_at, meta["observed"])
                if gap or at - meta["observed"] > 15:
                    # Also covers laptop suspend without a process restart.
                    self._transition(db, meta["observed"], "unknown", "monitoring_gap")
                self._transition(db, at, state, reason)
                db.execute("UPDATE availability_meta SET observed=?,running=? WHERE id=1", (at, int(running)))
            self.recording = True
        except (OSError, sqlite3.Error):
            self.errors += 1
            self.recording = False
        finally:
            if db is not None:
                db.close()

    def stop(self) -> None:
        with self._lock:
            if self._started:
                self._write("offline", "bridge_stopped", running=False)
                self._started = False

    def report(self, *, hours: int = 24, limit: int = 50) -> dict[str, Any]:
        """Read only; unknown time is excluded from the observed online fraction."""
        result: dict[str, Any] = {"enabled": self.path is not None, "recording": self.recording,
                                  "errors": self.errors, "window_hours": hours, "intervals": []}
        if self.path is None:
            return result
        with self._lock:
            if not self.path.exists():
                return result
            db = None
            try:
                db = sqlite3.connect(f"{self.path.as_uri()}?mode=ro", uri=True, timeout=.1)
                db.row_factory = sqlite3.Row
                meta = db.execute("SELECT * FROM availability_meta WHERE id=1").fetchone()
                if meta is None:
                    return result
                at = max(self.now(), meta["observed"])
                since = max(at - hours * 3600, meta["started"])
                # Stale checkpoints must not claim online time if the writer stopped.
                coverage_end = meta["observed"] if meta["running"] and at - meta["observed"] > 15 else at
                totals = {"online": 0., "offline": 0., "unknown": max(0., at - max(since, coverage_end))}
                for row in db.execute(
                    "SELECT state,SUM(MAX(0,MIN(COALESCE(end,?),?)-MAX(start,?))) seconds "
                    "FROM availability_intervals WHERE start<=? AND (end IS NULL OR end>?) GROUP BY state",
                    (coverage_end, coverage_end, since, coverage_end, since),
                ):
                    totals[row["state"]] += row["seconds"]
                observed = totals["online"] + totals["offline"]
                rows = db.execute(
                    "SELECT * FROM availability_intervals WHERE start<=? AND (end IS NULL OR end>?) "
                    "ORDER BY id DESC LIMIT ?", (coverage_end, since, limit + 1)).fetchall() if coverage_end >= since else []
                intervals = []
                if coverage_end < at:
                    intervals.append({"state": "unknown", "reason": "monitoring_gap", "start": coverage_end,
                                      "end": None, "duration_seconds": at - coverage_end})
                for row in rows:
                    item = dict(row)
                    item.pop("id")
                    end = item["end"] if item["end"] is not None else coverage_end
                    if item["end"] is None and coverage_end < at:
                        item["end"] = coverage_end
                    item["duration_seconds"] = max(0., min(end, at) - item["start"])
                    intervals.append(item)
                result.update(started_at=meta["started"], observed_at=meta["observed"],
                              window_start=since, window_end=at, seconds=totals,
                              online_ratio=totals["online"] / observed if observed else None,
                              coverage_ratio=observed / (at - since) if at > since else None,
                              current=intervals[0] if intervals else None,
                              intervals=intervals[:limit], truncated=len(intervals) > limit)
            except (OSError, sqlite3.Error, ValueError):
                result.update(recording=False, read_error=True)
            finally:
                if db is not None:
                    db.close()
        return result


class AvailabilityRecorder:
    """One bounded, ordered writer; transport callbacks never perform disk I/O.

    submit/start/stop are owned by the event loop. The daemon worker only owns
    persistence, so a stalled filesystem cannot block receiving or process exit.
    """

    def __init__(self, store: AvailabilityStore):
        self.store = store
        self.pending: queue.Queue = queue.Queue(maxsize=64)
        self.closing = threading.Event()
        self.worker = threading.Thread(target=self._run, daemon=True)

    def start(self, status: dict[str, Any]) -> None:
        self.submit(status)
        self.worker.start()

    def submit(self, status: dict[str, Any]) -> None:
        if self.closing.is_set():
            return
        # Retain only the booleans used by connection_state, never payloads.
        snapshot = {key: bool(status.get(key, default)) for key, default in (
            ("enabled", True), ("connected", False), ("heartbeat_stale", False),
            ("online_confirmed", False), ("online", False))}
        record = (snapshot, self.store.now(), False)
        try:
            self.pending.put_nowait(record)
        except queue.Full:
            # Keep current state, but never pretend discarded transitions were
            # continuously online. The writer marks the lost span unknown.
            while True:
                try:
                    self.pending.get_nowait()
                except queue.Empty:
                    break
            self.pending.put_nowait((snapshot, record[1], True))

    def _run(self) -> None:
        while True:
            try:
                status, observed_at, gap = self.pending.get(timeout=.1)
            except queue.Empty:
                if self.closing.is_set():
                    self.store.stop()
                    return
                continue
            try:
                self.store.observe(status, observed_at=observed_at, gap=gap)
            except Exception:
                # Passive recording must not kill its worker or log content.
                self.store.errors += 1
                self.store.recording = False

    def stop(self, timeout: float = 5) -> None:
        self.closing.set()
        self.worker.join(timeout=max(0, timeout))

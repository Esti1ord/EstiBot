#!/usr/bin/env python3
"""Bounded invented-only reproducer for the SQLite 3.51.0 WAL deadlock.

Uses temporary databases only. No bridge imports, environment-file reads, model
calls or QQ sends. Run under the same LD_PRELOAD as the service for validation.
"""
from __future__ import annotations

import argparse
import faulthandler
import gc
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import threading
import time


def run(seconds: float, *, dump_stacks: bool = False) -> int:
    with tempfile.TemporaryDirectory(prefix="esti-sqlite-probe-") as root:
        paths = [Path(root) / f"database-{i}.sqlite3" for i in range(8)]
        for path in paths:
            db = sqlite3.connect(path)
            try:
                db.execute("PRAGMA journal_mode=WAL")
                db.execute("CREATE TABLE sample (n INTEGER, text TEXT)")
                db.execute("INSERT INTO sample VALUES (0, 'invented')")
                db.commit()
            finally:
                db.close()
        counts, busy, errors = [0] * 16, [0] * 16, [0] * 16
        stop = threading.Event()
        barrier = threading.Barrier(17)

        def work(index):
            barrier.wait()
            while not stop.is_set():
                db = None
                try:
                    path = paths[index % len(paths)]
                    db = sqlite3.connect(f"file:{path}?mode=ro" if index % 2 else path,
                                         uri=bool(index % 2), timeout=.2)
                    db.row_factory = sqlite3.Row
                    assert db.execute("SELECT text FROM sample").fetchone()[0] == "invented"
                    if not index % 2:
                        db.execute("UPDATE sample SET n=n+1")
                        db.commit()
                except sqlite3.OperationalError as exc:
                    if getattr(exc, "sqlite_errorcode", 0) & 0xff in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                        busy[index] += 1
                    else:
                        errors[index] += 1
                        stop.set()
                except Exception:
                    errors[index] += 1
                    stop.set()
                finally:
                    if db is not None:
                        db.close()
                counts[index] += 1
                if index == 0 and counts[index] % 20 == 0:
                    gc.collect()

        threads = [threading.Thread(target=work, args=(i,), daemon=True) for i in range(16)]
        for thread in threads:
            thread.start()
        barrier.wait()
        started = time.monotonic()
        last, stale = list(counts), [0] * 16
        stalled = False
        while time.monotonic() - started < seconds and not stop.is_set():
            time.sleep(.5)
            stale = [age + .5 if n == before else 0 for age, n, before in zip(stale, counts, last)]
            last = list(counts)
            if max(stale) >= 5:
                stalled = True
                break
        stop.set()
        join_deadline = time.monotonic() + 2
        for thread in threads:
            thread.join(max(0, join_deadline - time.monotonic()))
        stalled |= any(thread.is_alive() for thread in threads)
        result = {"status": "stalled" if stalled else "error" if sum(errors) or not min(counts) else "ok",
                  "sqlite": sqlite3.sqlite_version, "connections": sum(counts),
                  "busy": sum(busy), "errors": sum(errors), "workers_progressed": sum(n > 0 for n in counts)}
        if not stalled:
            for path in paths:
                db = sqlite3.connect(path)
                try:
                    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                        result["status"] = "integrity_error"
                finally:
                    db.close()
        print(json.dumps(result), flush=True)
        if stalled:
            if dump_stacks:
                faulthandler.dump_traceback()
            # Native blocked threads cannot be joined. Never wait for cleanup
            # while they still own files. The OS reclaims their handles on exit.
            os._exit(2)
        return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=10)
    parser.add_argument("--dump-stacks", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.seconds <= 300:
        parser.error("seconds must be between 1 and 300")
    raise SystemExit(run(args.seconds, dump_stacks=args.dump_stacks))

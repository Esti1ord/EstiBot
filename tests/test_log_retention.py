import gzip
import json
import os
from pathlib import Path
import threading
from datetime import date, datetime, timedelta

import pytest

from qq_hermes_bridge import log_retention as lr, logging_utils, reply_trace

TODAY = date(2026, 11, 16)


def row(day, value):
    return json.dumps({"ts": day + " 12:00:00", "event": {"value": value}}) + "\n"


def test_mixed_history_split_exact_boundary_and_idempotency(tmp_path):
    path = tmp_path / "bridge.log"
    path.write_text(row("2026-11-01", "expire") + row("2026-11-02", "boundary")
                    + row("2026-11-15", "yesterday") + row("2026-11-16", "today"))
    state = tmp_path / "recent_context.jsonl"
    state.write_text(row("2026-01-01", "memory must survive"))
    database = tmp_path / "model_usage.sqlite3"
    database.write_bytes(b"accounting must survive")
    result = lr.maintain(tmp_path, today=TODAY, migrate=True)
    assert result["expired"] == 1 and result["archived"] == 2
    assert path.read_text() == row("2026-11-16", "today")
    assert gzip.decompress((tmp_path / "bridge.log.2026-11-02.gz").read_bytes()).decode() == row("2026-11-02", "boundary")
    assert (tmp_path / "bridge.log.2026-11-02.gz").stat().st_mode & 0o777 == 0o600
    assert lr.maintain(tmp_path, today=TODAY, migrate=True)["archived"] == 0
    lr.maintain(tmp_path, today=date(2026, 11, 17), migrate=True)
    assert not (tmp_path / "bridge.log.2026-11-02.gz").exists()
    assert (tmp_path / "bridge.log.2026-11-16.gz").exists()
    assert "memory must survive" in state.read_text()
    assert database.read_bytes() == b"accounting must survive"


def test_migration_compresses_without_blocking_append_and_preserves_existing_archive(tmp_path, monkeypatch):
    today = datetime.now().date()
    previous = (today - timedelta(days=1)).isoformat()
    active = tmp_path / "bridge.log"
    active.write_text(row(previous, "legacy") + row(today.isoformat(), "current"))
    archive = tmp_path / f"bridge.log.{previous}.gz"
    archive.write_bytes(gzip.compress(row(previous, "archived earlier").encode()))
    gzip_file = lr.gzip.GzipFile
    appended = threading.Event()

    def gzip_while_writing(**kwargs):
        def write():
            lr.append_line(active, row(today.isoformat(), "concurrent").strip())
            appended.set()

        writer = threading.Thread(target=write, daemon=True)
        writer.start()
        assert appended.wait(2), "migration compression held the writer lock"
        writer.join()
        return gzip_file(**kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(lr.gzip, "GzipFile", gzip_while_writing)
        assert lr.maintain(tmp_path, today=today, migrate=True)["archived"] == 1
    assert gzip.decompress(archive.read_bytes()).decode() == row(previous, "archived earlier") + row(previous, "legacy")
    assert active.read_text() == row(today.isoformat(), "current") + row(today.isoformat(), "concurrent")
    assert not archive.with_suffix("").exists()


def test_trace_filter_preserves_layout_and_legacy_log_expiry(tmp_path):
    folder = tmp_path / "reply_traces" / "123"
    folder.mkdir(parents=True)
    for name in ["chain.jsonl", "chain.jsonl.1"]:
        (folder / name).write_text(row("2026-11-01", "old") + row("2026-11-02", "keep"))
    old = tmp_path / "old-worker.log"
    old.write_text("old undated log")
    os.utime(old, (0, 0))
    live = tmp_path / "live-worker.log"
    live.write_text("externally written")
    lr.maintain(tmp_path, today=TODAY)
    assert not old.exists() and live.read_text() == "externally written"
    assert (folder / "chain.jsonl").read_text() == row("2026-11-02", "keep")
    assert (folder / "chain.jsonl.1").read_text() == row("2026-11-02", "keep")
    assert not list(folder.glob("*.gz"))


def test_writers_wait_for_maintenance_lock(tmp_path):
    done, entered = threading.Event(), threading.Event()
    def write():
        entered.set()
        logging_utils.log({"ok": True}, log_file=tmp_path / "bridge.log", print_fn=lambda *a, **kw: None)
        done.set()
    with lr.directory_lock(tmp_path):
        thread = threading.Thread(target=write)
        thread.start()
        assert entered.wait(1) and not done.wait(.03)
    thread.join(2)
    assert done.is_set() and json.loads((tmp_path / "bridge.log").read_text())["event"] == {"ok": True}


@pytest.mark.parametrize("kind", ["symlink", "hardlink"])
def test_refuses_aliased_files_without_touching_target(tmp_path, kind):
    outside = tmp_path / "state.json"
    outside.write_text("persistent")
    path = tmp_path / "bridge.log"
    if kind == "symlink":path.symlink_to(outside)
    else:os.link(outside, path)
    with pytest.raises(ValueError):lr.maintain(tmp_path, today=TODAY)
    assert outside.read_text() == "persistent"


def test_failed_publish_keeps_source_and_removes_temporary_files(tmp_path, monkeypatch):
    source = row("2026-11-02", "keep")
    (tmp_path / "bridge.log").write_text(source)
    def fail(*args):raise OSError("synthetic disk error")
    monkeypatch.setattr(lr.os, "replace", fail)
    with pytest.raises(OSError):lr.maintain(tmp_path, today=TODAY, migrate=True)
    assert (tmp_path / "bridge.log").read_text() == source
    assert not list(tmp_path.glob(".retention-*"))


def test_trace_write_and_clear_share_retention_lock(tmp_path):
    store = reply_trace.Store(reply_trace.Config(enabled=True, root=tmp_path / "reply_traces"))
    assert store.write(123, "a" * 20, "received", {"text": "invented"})
    lr.maintain(tmp_path)
    assert store.read(123, "a" * 20)["events"]
    store.clear(123)
    assert not store.read(123, "a" * 20)["events"]


def test_daily_rename_and_compression_do_not_block_writers(tmp_path, monkeypatch):
    today = datetime.now().date()
    yesterday = today - timedelta(days=1)
    source = tmp_path / "bridge.log"
    source.write_text(row(yesterday.isoformat(), "previous"))
    stamp = datetime.combine(yesterday, datetime.min.time()).timestamp()
    os.utime(source, (stamp, stamp))
    lr.append_line(source, row(today.isoformat(), "current").strip())
    archived = tmp_path / ("bridge.log." + yesterday.isoformat())
    assert archived.exists() and "current" in source.read_text()
    copy = lr.shutil.copyfileobj
    def copy_while_writing(src, dst):
        done = threading.Event()
        thread = threading.Thread(target=lambda: (lr.append_line(source, row(today.isoformat(), "concurrent").strip()), done.set()))
        thread.start()
        assert done.wait(2), "compression held the live writer lock"
        thread.join()
        copy(src, dst)
    monkeypatch.setattr(lr.shutil, "copyfileobj", copy_while_writing)
    lr.maintain(tmp_path, today=today)
    assert not archived.exists()
    assert "previous" in gzip.decompress(archived.with_name(archived.name + ".gz").read_bytes()).decode()
    assert "concurrent" in source.read_text()

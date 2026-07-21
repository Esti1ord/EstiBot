import importlib.util
import json
import os
import runpy
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from qq_hermes_bridge import chat_archive_migration as migration

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "migrate-chat-archives-daily.py"


def archive_root(tmp_path: Path) -> Path:
    root = tmp_path / "archive"
    root.mkdir(mode=0o700)
    return root


def record(ts: str, group_id: int = 101, **changes) -> dict:
    value = {
        "ts": ts,
        "direction": "inbound",
        "group_id": group_id,
        "user_id": 202,
        "message_id": "303",
        "name": "invented-member",
        "text": "invented-text",
        "segment_types": ["text"],
    }
    value.update(changes)
    return value


def line(value: dict) -> bytes:
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def legacy(root: Path, *, group="101", month="2026-07", lines=()) -> tuple[Path, bytes]:
    group_dir = root / group
    group_dir.mkdir(mode=0o700)
    month_dir = group_dir / month
    month_dir.mkdir(mode=0o700)
    raw = b"".join(lines)
    source = month_dir / migration.LEGACY_NAME
    source.write_bytes(raw)
    source.chmod(0o600)
    return source, raw


def load_cli_module():
    spec = importlib.util.spec_from_file_location("archive_migration_cli_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_multi_day_split_preserves_exact_jsonl_bytes_and_private_modes(tmp_path):
    root = archive_root(tmp_path)
    first = line(record("2026-07-21T23:59:59+08:00", message_id="1"))
    second = line(record("2026-07-22T00:00:00+08:00", message_id="2", text="第二天"))
    third = line(record("2026-07-22T00:01:00+08:00", direction="outbound", user_id=999, message_id="3", name="Esti", text="reply"))
    source, original = legacy(root, lines=[first, second, third])

    result = migration.migrate(root)

    assert result == migration.MigrationResult("migrated", files=1, records=3, days=2)
    month = source.parent
    assert (month / "2026-07-21.jsonl").read_bytes() == first
    assert (month / "2026-07-22.jsonl").read_bytes() == second + third
    backup = month / migration.BACKUP_NAME
    assert backup.read_bytes() == original
    assert not source.exists()
    assert stat.S_IMODE((month / "2026-07-21.jsonl").stat().st_mode) == 0o600
    assert stat.S_IMODE(backup.stat().st_mode) == 0o600
    assert backup.stat().st_nlink == 1
    assert migration.migrate(root).status == "error"


def test_visible_urls_and_ordinary_brackets_migrate_byte_exactly(tmp_path):
    root = archive_root(tmp_path)
    raw = line(record(
        "2026-07-22T00:00:00+08:00",
        text="http://example.test/a ftp://example.test/b file:///tmp/example [ordinary:image,file=visible]",
    ))
    source, _ = legacy(root, lines=[raw])
    assert migration.migrate(root).status == "migrated"
    assert (source.parent / "2026-07-22.jsonl").read_bytes() == raw
    assert (source.parent / migration.BACKUP_NAME).read_bytes() == raw


def test_raw_cq_transport_code_is_rejected_without_echo_or_writes(tmp_path):
    root = archive_root(tmp_path)
    raw = line(record(
        "2026-07-22T00:00:00+08:00",
        text="prefix [CQ:image,file=SECRET_CQ_TRANSPORT] suffix",
    ))
    source, original = legacy(root, lines=[raw])
    result = migration.migrate(root)
    assert result.status == "error"
    assert source.read_bytes() == original
    assert not (source.parent / "2026-07-22.jsonl").exists()
    assert not (source.parent / migration.BACKUP_NAME).exists()
    assert "SECRET_CQ_TRANSPORT" not in repr(result)


@pytest.mark.parametrize(
    "value",
    [
        {"bad": True},
        record("2026-07-22T00:00:00+08:00", group_id=202),
        record("2026-06-22T00:00:00+08:00"),
        record("2026-02-30T00:00:00+08:00"),
        record("2026-07-22T00:00:00"),
        record("2026-07-22T00:00:00+08:00", segment_types="text"),
    ],
)
def test_malformed_or_mismatched_records_fail_without_writes(tmp_path, value):
    root = archive_root(tmp_path)
    source, original = legacy(root, lines=[line(value)])
    assert migration.migrate(root).status == "error"
    assert source.read_bytes() == original
    assert list(source.parent.glob("2026-*.jsonl")) == []
    assert not (source.parent / migration.BACKUP_NAME).exists()


def test_duplicate_json_root_key_is_rejected(tmp_path):
    root = archive_root(tmp_path)
    raw = b'{"ts":"2026-07-22T00:00:00+08:00","direction":"inbound","group_id":101,"user_id":202,"message_id":"1","name":"member","text":"first","text":"second","segment_types":["text"]}\n'
    source, original = legacy(root, lines=[raw])
    assert migration.migrate(root).status == "error"
    assert source.read_bytes() == original
    assert not (source.parent / "2026-07-22.jsonl").exists()


@pytest.mark.parametrize("kind", ["file_mode", "hardlink", "symlink", "directory_mode", "fifo"])
def test_unsafe_legacy_paths_fail_closed(tmp_path, kind):
    root = archive_root(tmp_path)
    source, _ = legacy(root, lines=[line(record("2026-07-22T00:00:00+08:00"))])
    if kind == "file_mode":
        source.chmod(0o640)
    elif kind == "hardlink":
        os.link(source, tmp_path / "second-link")
    elif kind == "symlink":
        target = tmp_path / "target"
        source.rename(target)
        source.symlink_to(target)
    elif kind == "directory_mode":
        source.parent.chmod(0o750)
    elif kind == "fifo":
        source.unlink()
        os.mkfifo(source, 0o600)
    assert migration.migrate(root).status == "error"
    assert not (source.parent / migration.BACKUP_NAME).exists()


def test_post_open_fstat_rechecks_private_mode(tmp_path, monkeypatch):
    root = archive_root(tmp_path)
    source, original = legacy(root, lines=[line(record("2026-07-22T00:00:00+08:00"))])
    real_open = migration.os.open
    changed = False

    def open_then_change(path, flags, *args, **kwargs):
        nonlocal changed
        descriptor = real_open(path, flags, *args, **kwargs)
        if Path(path) == source and not changed:
            changed = True
            source.chmod(0o640)
        return descriptor

    monkeypatch.setattr(migration.os, "open", open_then_change)
    assert migration.migrate(root).status == "error"
    assert source.read_bytes() == original


@pytest.mark.parametrize("conflict", ["daily", "backup"])
def test_existing_targets_fail_before_modifying_legacy(tmp_path, conflict):
    root = archive_root(tmp_path)
    source, original = legacy(root, lines=[line(record("2026-07-22T00:00:00+08:00"))])
    target = source.parent / ("2026-07-22.jsonl" if conflict == "daily" else migration.BACKUP_NAME)
    target.write_bytes(b"existing")
    target.chmod(0o600)
    assert migration.migrate(root).status == "error"
    assert source.read_bytes() == original
    assert target.read_bytes() == b"existing"


def test_late_backup_race_never_overwrites_conflict(tmp_path, monkeypatch):
    root = archive_root(tmp_path)
    source, original = legacy(root, lines=[line(record("2026-07-22T00:00:00+08:00"))])
    backup = source.parent / migration.BACKUP_NAME
    conflict = b"late-conflict"
    real_link = migration.os.link
    injected = False

    def inject_conflict(source_path, target_path, *args, **kwargs):
        nonlocal injected
        if Path(target_path) == backup and not injected:
            injected = True
            backup.write_bytes(conflict)
            backup.chmod(0o600)
        return real_link(source_path, target_path, *args, **kwargs)

    monkeypatch.setattr(migration.os, "link", inject_conflict)
    assert migration.migrate(root).status == "error"
    assert source.read_bytes() == original
    assert backup.read_bytes() == conflict
    assert not (source.parent / "2026-07-22.jsonl").exists()


def test_source_in_place_mutation_before_backup_commit_fails_closed(tmp_path, monkeypatch):
    root = archive_root(tmp_path)
    source, original = legacy(root, lines=[line(record("2026-07-22T00:00:00+08:00"))])
    changed = original.replace(b"invented-text", b"changed--text")
    assert len(changed) == len(original)
    real_revalidate = migration._revalidate_source
    mutated = False

    def mutate_then_revalidate(plan):
        nonlocal mutated
        if not mutated:
            mutated = True
            plan.source.write_bytes(changed)
            plan.source.chmod(0o600)
        return real_revalidate(plan)

    monkeypatch.setattr(migration, "_revalidate_source", mutate_then_revalidate)
    assert migration.migrate(root).status == "error"
    assert source.read_bytes() == changed
    assert not (source.parent / "2026-07-22.jsonl").exists()
    assert not (source.parent / migration.BACKUP_NAME).exists()


def test_swapped_daily_target_cannot_retire_legacy_source(tmp_path, monkeypatch):
    root = archive_root(tmp_path)
    source, original = legacy(root, lines=[line(record("2026-07-22T00:00:00+08:00"))])
    target = source.parent / "2026-07-22.jsonl"
    replacement = tmp_path / "replacement"
    replacement_bytes = b"late-daily-conflict"
    replacement.write_bytes(replacement_bytes)
    replacement.chmod(0o600)
    real_validate = migration._validate_created
    swapped = False

    def swap_then_validate(created):
        nonlocal swapped
        if not swapped:
            swapped = True
            os.replace(replacement, target)
        return real_validate(created)

    monkeypatch.setattr(migration, "_validate_created", swap_then_validate)
    assert migration.migrate(root).status == "error"
    assert source.read_bytes() == original
    assert target.read_bytes() == replacement_bytes
    assert not (source.parent / migration.BACKUP_NAME).exists()


def test_complete_preflight_precedes_any_write(tmp_path):
    root = archive_root(tmp_path)
    first, original = legacy(root, group="101", lines=[line(record("2026-07-22T00:00:00+08:00"))])
    legacy(root, group="202", lines=[b"not-json\n"])
    assert migration.migrate(root).status == "error"
    assert first.read_bytes() == original
    assert not (first.parent / "2026-07-22.jsonl").exists()


@pytest.mark.parametrize(
    "limits",
    [
        migration.MigrationLimits(max_files=1, max_lines=1, max_records=1, max_line_bytes=20, max_total_bytes=1000),
        migration.MigrationLimits(max_files=1, max_lines=1, max_records=1, max_line_bytes=40000, max_total_bytes=20),
        migration.MigrationLimits(max_files=1, max_lines=1, max_records=1, max_line_bytes=40000, max_total_bytes=1000),
    ],
)
def test_bounds_fail_closed(tmp_path, limits):
    root = archive_root(tmp_path)
    source, original = legacy(
        root,
        lines=[line(record("2026-07-21T00:00:00+08:00")), line(record("2026-07-22T00:00:00+08:00"))],
    )
    assert migration.migrate(root, limits=limits).status == "error"
    assert source.read_bytes() == original


def test_partial_write_failure_removes_only_created_target(tmp_path, monkeypatch):
    root = archive_root(tmp_path)
    source, original = legacy(root, lines=[line(record("2026-07-22T00:00:00+08:00"))])
    real_write = migration.os.write
    calls = 0

    def fail(descriptor, data):
        nonlocal calls
        calls += 1
        if calls == 1:
            return real_write(descriptor, data[:1])
        raise OSError("private synthetic")

    monkeypatch.setattr(migration.os, "write", fail)
    assert migration.migrate(root).status == "error"
    assert source.read_bytes() == original
    assert not (source.parent / "2026-07-22.jsonl").exists()


def test_second_backup_link_failure_restores_prior_source_and_daily_files(tmp_path, monkeypatch):
    root = archive_root(tmp_path)
    first, first_raw = legacy(root, group="101", lines=[line(record("2026-07-22T00:00:00+08:00"))])
    second, second_raw = legacy(root, group="202", lines=[line(record("2026-07-22T00:00:00+08:00", group_id=202))])
    real_link = migration.os.link
    backup_links = 0

    def fail_second_backup(source_path, target_path, *args, **kwargs):
        nonlocal backup_links
        if Path(target_path).name == migration.BACKUP_NAME:
            backup_links += 1
            if backup_links == 2:
                raise OSError("private synthetic")
        return real_link(source_path, target_path, *args, **kwargs)

    monkeypatch.setattr(migration.os, "link", fail_second_backup)
    assert migration.migrate(root).status == "error"
    assert first.read_bytes() == first_raw
    assert second.read_bytes() == second_raw
    assert not (first.parent / migration.BACKUP_NAME).exists()
    assert not (second.parent / migration.BACKUP_NAME).exists()
    assert not (first.parent / "2026-07-22.jsonl").exists()
    assert not (second.parent / "2026-07-22.jsonl").exists()


def test_directory_fsync_failure_restores_legacy_and_removes_daily(tmp_path, monkeypatch):
    root = archive_root(tmp_path)
    source, original = legacy(root, lines=[line(record("2026-07-22T00:00:00+08:00"))])

    def fail(_paths):
        raise OSError("private synthetic")

    monkeypatch.setattr(migration, "_fsync_dirs", fail)
    assert migration.migrate(root).status == "error"
    assert source.read_bytes() == original
    assert not (source.parent / "2026-07-22.jsonl").exists()
    assert not (source.parent / migration.BACKUP_NAME).exists()


def test_result_and_failure_are_aggregate_and_content_free(tmp_path):
    root = archive_root(tmp_path)
    legacy(root, lines=[b"SECRET_URL_https://private.invalid SECRET_ID\n"])
    result = migration.migrate(root)
    assert result.public() == {"status": "error", "files": 0, "records": 0, "days": 0}
    assert "SECRET" not in repr(result)
    assert "private.invalid" not in repr(result)


def test_cli_import_has_no_output(capsys):
    runpy.run_path(str(SCRIPT), run_name="archive_migration_import_test")
    captured = capsys.readouterr()
    assert captured.out == "" and captured.err == ""


def test_cli_help_is_successful_and_content_safe():
    result = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True, check=False)
    assert result.returncode == 0
    assert "ROOT" in result.stdout and "monthly JSONL" in result.stdout
    assert result.stderr == ""


def test_cli_wrong_arguments_emit_only_fixed_aggregate(capsys):
    module = load_cli_module()
    assert module.main(["one", "two"]) == 1
    captured = capsys.readouterr()
    assert captured.out == '{"days":0,"files":0,"records":0,"status":"error"}\n'
    assert captured.err == ""
    assert "one" not in captured.out and "two" not in captured.out


def test_cli_direct_temp_root_migration(tmp_path):
    root = archive_root(tmp_path)
    source, original = legacy(root, lines=[line(record("2026-07-22T00:00:00+08:00"))])
    result = subprocess.run([sys.executable, str(SCRIPT), str(root)], capture_output=True, text=True, check=False)
    assert result.returncode == 0
    assert json.loads(result.stdout) == {"days": 1, "files": 1, "records": 1, "status": "migrated"}
    assert result.stderr == ""
    assert (source.parent / "2026-07-22.jsonl").read_bytes() == original
    assert (source.parent / migration.BACKUP_NAME).read_bytes() == original


def test_final_directory_fsync_failure_restores_exact_source_and_cleans_run_outputs(tmp_path, monkeypatch):
    root = archive_root(tmp_path)
    source, original = legacy(root, lines=[line(record("2026-07-22T00:00:00+08:00"))])
    unrelated = source.parent / "unrelated.bin"
    unrelated_bytes = b"unrelated-must-survive"
    unrelated.write_bytes(unrelated_bytes)
    unrelated.chmod(0o600)
    real_fsync_dirs = migration._fsync_dirs
    calls = 0

    def fail_final(paths):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("private synthetic")
        return real_fsync_dirs(paths)

    monkeypatch.setattr(migration, "_fsync_dirs", fail_final)
    assert migration.migrate(root).status == "error"
    assert calls == 2
    assert source.read_bytes() == original
    assert not (source.parent / migration.BACKUP_NAME).exists()
    assert not (source.parent / "2026-07-22.jsonl").exists()
    assert unrelated.read_bytes() == unrelated_bytes

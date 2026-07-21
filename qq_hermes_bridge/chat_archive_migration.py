"""Bounded offline migration from legacy monthly JSONL to daily archives."""
from __future__ import annotations

import json
import os
import re
import stat
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable

from . import chat_archive

LEGACY_NAME = "messages.jsonl"
BACKUP_NAME = "messages.pre-daily.jsonl"
PUBLIC_KEYS = frozenset({"ts", "direction", "group_id", "user_id", "message_id", "name", "text", "segment_types"})
_MONTH_RE = re.compile(r"\d{4}-\d{2}\Z")


@dataclass(frozen=True)
class MigrationLimits:
    max_files: int = 256
    max_lines: int = 1_000_000
    max_records: int = 1_000_000
    max_line_bytes: int = chat_archive.MAX_APPEND_BYTES
    max_total_bytes: int = 1_000_000_000


@dataclass(frozen=True)
class MigrationResult:
    status: str
    files: int = 0
    records: int = 0
    days: int = 0

    def public(self) -> dict[str, int | str]:
        return {"status": self.status, "files": self.files, "records": self.records, "days": self.days}


@dataclass(frozen=True)
class _Identity:
    device: int
    inode: int


@dataclass(frozen=True)
class _SourceSnapshot:
    identity: _Identity
    size: int
    mtime_ns: int
    ctime_ns: int
    raw: bytes


@dataclass(frozen=True)
class _TargetState:
    identity: _Identity
    size: int


@dataclass(frozen=True)
class _LegacyPlan:
    source: Path
    backup: Path
    snapshot: _SourceSnapshot
    outputs: tuple[tuple[Path, bytes], ...]
    records: int


def _private_dir(path: Path) -> None:
    metadata = path.lstat()
    if (
        path.is_symlink()
        or not stat.S_ISDIR(metadata.st_mode)
        or metadata.st_uid != os.geteuid()
        or stat.S_IMODE(metadata.st_mode) != 0o700
    ):
        raise OSError("unsafe migration directory")


def _private_regular(metadata: os.stat_result, *, links: int) -> bool:
    return bool(
        stat.S_ISREG(metadata.st_mode)
        and metadata.st_nlink == links
        and metadata.st_uid == os.geteuid()
        and stat.S_IMODE(metadata.st_mode) == 0o600
    )


def _same_open_file(left: os.stat_result, right: os.stat_result) -> bool:
    return bool(
        left.st_dev == right.st_dev
        and left.st_ino == right.st_ino
        and left.st_size == right.st_size
        and left.st_mtime_ns == right.st_mtime_ns
        and left.st_ctime_ns == right.st_ctime_ns
    )


def _private_file(path: Path) -> tuple[os.stat_result, bytes]:
    before = path.lstat()
    if path.is_symlink() or not _private_regular(before, links=1):
        raise OSError("unsafe migration file")
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        opened = os.fstat(descriptor)
        if not _private_regular(opened, links=1) or not _same_open_file(before, opened):
            raise OSError("migration file changed")
        chunks: list[bytes] = []
        remaining = opened.st_size
        while remaining:
            chunk = os.read(descriptor, min(65_536, remaining))
            if not chunk:
                raise OSError("short migration read")
            chunks.append(chunk)
            remaining -= len(chunk)
        finished = os.fstat(descriptor)
        if not _private_regular(finished, links=1) or not _same_open_file(opened, finished):
            raise OSError("migration file changed")
        return finished, b"".join(chunks)
    finally:
        os.close(descriptor)


def _identity_matches(path: Path, identity: _Identity, *, size: int | None = None, links: int = 1) -> bool:
    try:
        metadata = path.lstat()
        return bool(
            not path.is_symlink()
            and _private_regular(metadata, links=links)
            and metadata.st_dev == identity.device
            and metadata.st_ino == identity.inode
            and (size is None or metadata.st_size == size)
        )
    except OSError:
        return False


def _linked_pair_matches(plan: _LegacyPlan) -> bool:
    try:
        source = plan.source.lstat()
        backup = plan.backup.lstat()
        identity = plan.snapshot.identity
        return bool(
            not plan.source.is_symlink()
            and not plan.backup.is_symlink()
            and _private_regular(source, links=2)
            and _private_regular(backup, links=2)
            and source.st_dev == backup.st_dev == identity.device
            and source.st_ino == backup.st_ino == identity.inode
            and source.st_size == backup.st_size == plan.snapshot.size
            and source.st_mtime_ns == backup.st_mtime_ns == plan.snapshot.mtime_ns
        )
    except OSError:
        return False


def _backup_single_matches(plan: _LegacyPlan) -> bool:
    return _identity_matches(
        plan.backup,
        plan.snapshot.identity,
        size=plan.snapshot.size,
        links=1,
    )


def _valid_limits(limits: MigrationLimits) -> bool:
    return type(limits) is MigrationLimits and all(
        type(value) is int and value > 0
        for value in (limits.max_files, limits.max_lines, limits.max_records, limits.max_line_bytes, limits.max_total_bytes)
    )


def _month_valid(value: str) -> bool:
    if not _MONTH_RE.fullmatch(value):
        return False
    try:
        return datetime.strptime(value, "%Y-%m").strftime("%Y-%m") == value
    except ValueError:
        return False


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if type(key) is not str or key in value:
            raise ValueError("invalid migration record")
        value[key] = item
    return value


def _record_day(value: object, *, group_id: int, month: str) -> str:
    if type(value) is not dict or frozenset(value) != PUBLIC_KEYS:
        raise ValueError("invalid migration record")
    if type(value.get("segment_types")) is not list:
        raise ValueError("invalid migration record")
    try:
        parsed = datetime.fromisoformat(value.get("ts"))
    except (TypeError, ValueError, OverflowError):
        raise ValueError("invalid migration record") from None
    if parsed.tzinfo is None:
        raise ValueError("invalid migration record")
    day = parsed.astimezone().strftime("%Y-%m-%d")
    record = chat_archive.ArchiveRecord(
        value.get("ts"),
        month,
        day,
        value.get("direction"),
        value.get("group_id"),
        value.get("user_id"),
        value.get("message_id"),
        value.get("name"),
        value.get("text"),
        tuple(value.get("segment_types")),
    )
    if record.group_id != group_id or not chat_archive._valid_record(record):
        raise ValueError("invalid migration record")
    if chat_archive._CQ_RE.search(record.text):
        raise ValueError("invalid migration record")
    return day


def _candidate_sources(root: Path, limits: MigrationLimits) -> list[Path]:
    _private_dir(root)
    sources: list[Path] = []
    for group_dir in sorted(root.iterdir(), key=lambda item: item.name):
        if not group_dir.name.isdigit():
            continue
        _private_dir(group_dir)
        if chat_archive._safe_numeric_id(group_dir.name) is None:
            raise ValueError("invalid migration group")
        for month_dir in sorted(group_dir.iterdir(), key=lambda item: item.name):
            legacy = month_dir / LEGACY_NAME
            backup = month_dir / BACKUP_NAME
            if backup.exists() or backup.is_symlink():
                raise FileExistsError("migration conflict")
            if not legacy.exists() and not legacy.is_symlink():
                continue
            _private_dir(month_dir)
            if not _month_valid(month_dir.name):
                raise ValueError("invalid migration month")
            sources.append(legacy)
            if len(sources) > limits.max_files:
                raise ValueError("migration limit")
    return sources


def _snapshot(metadata: os.stat_result, raw: bytes) -> _SourceSnapshot:
    return _SourceSnapshot(
        _Identity(metadata.st_dev, metadata.st_ino),
        metadata.st_size,
        metadata.st_mtime_ns,
        metadata.st_ctime_ns,
        raw,
    )


def _preflight(root: Path, limits: MigrationLimits) -> tuple[_LegacyPlan, ...]:
    plans: list[_LegacyPlan] = []
    total_bytes = total_lines = total_records = 0
    for source in _candidate_sources(root, limits):
        metadata, raw = _private_file(source)
        total_bytes += len(raw)
        if total_bytes > limits.max_total_bytes:
            raise ValueError("migration limit")
        group_id = int(source.parent.parent.name)
        month = source.parent.name
        grouped: dict[str, list[bytes]] = defaultdict(list)
        lines = raw.splitlines(keepends=True)
        total_lines += len(lines)
        if total_lines > limits.max_lines:
            raise ValueError("migration limit")
        if raw and (not lines or not lines[-1].endswith(b"\n")):
            raise ValueError("invalid migration line")
        for line in lines:
            if not line.endswith(b"\n") or len(line) > limits.max_line_bytes:
                raise ValueError("invalid migration line")
            try:
                value = json.loads(line, object_pairs_hook=_strict_object)
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
                raise ValueError("invalid migration record") from None
            day = _record_day(value, group_id=group_id, month=month)
            grouped[day].append(line)
            total_records += 1
            if total_records > limits.max_records:
                raise ValueError("migration limit")
        backup = source.parent / BACKUP_NAME
        if backup.exists() or backup.is_symlink():
            raise FileExistsError("migration conflict")
        outputs = tuple((source.parent / f"{day}.jsonl", b"".join(day_lines)) for day, day_lines in sorted(grouped.items()))
        for target, _content in outputs:
            if target.exists() or target.is_symlink():
                raise FileExistsError("migration conflict")
        plans.append(_LegacyPlan(source, backup, _snapshot(metadata, raw), outputs, len(lines)))
    return tuple(plans)


def _write_target(path: Path, raw: bytes) -> _TargetState:
    descriptor = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
        0o600,
    )
    identity: _Identity | None = None
    try:
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1 or metadata.st_uid != os.geteuid():
            raise OSError("unsafe migration target")
        identity = _Identity(metadata.st_dev, metadata.st_ino)
        os.fchmod(descriptor, 0o600)
        view = memoryview(raw)
        while view:
            written = os.write(descriptor, view)
            if written <= 0:
                raise OSError("short migration write")
            view = view[written:]
        os.fsync(descriptor)
        finished = os.fstat(descriptor)
        if not _private_regular(finished, links=1) or finished.st_size != len(raw):
            raise OSError("unsafe migration target")
        return _TargetState(identity, len(raw))
    except Exception:
        if identity is not None and _identity_matches(path, identity):
            try:
                path.unlink()
            except OSError:
                pass
        raise
    finally:
        os.close(descriptor)


def _target_matches(path: Path, state: _TargetState) -> bool:
    try:
        before = path.lstat()
        if path.is_symlink() or not _private_regular(before, links=1):
            return False
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        try:
            after = os.fstat(descriptor)
            return bool(
                _private_regular(after, links=1)
                and after.st_dev == before.st_dev == state.identity.device
                and after.st_ino == before.st_ino == state.identity.inode
                and after.st_size == before.st_size == state.size
            )
        finally:
            os.close(descriptor)
    except OSError:
        return False


def _validate_created(created: Iterable[tuple[Path, _TargetState]]) -> None:
    if not all(_target_matches(path, state) for path, state in created):
        raise OSError("migration target changed")


def _revalidate_source(plan: _LegacyPlan) -> None:
    metadata, raw = _private_file(plan.source)
    current = _snapshot(metadata, raw)
    expected = plan.snapshot
    if (
        current.identity != expected.identity
        or current.size != expected.size
        or current.mtime_ns != expected.mtime_ns
        or current.ctime_ns != expected.ctime_ns
        or current.raw != expected.raw
    ):
        raise OSError("migration source changed")


def _fsync_dirs(paths: Iterable[Path]) -> None:
    for path in dict.fromkeys(paths):
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


def _rollback_backup(plan: _LegacyPlan, *, source_unlinked: bool) -> None:
    try:
        if not source_unlinked:
            if _linked_pair_matches(plan):
                plan.backup.unlink()
            return
        if plan.source.exists() or plan.source.is_symlink() or not _backup_single_matches(plan):
            return
        os.link(plan.backup, plan.source, follow_symlinks=False)
        if _linked_pair_matches(plan):
            plan.backup.unlink()
    except OSError:
        pass


def migrate(root: object, *, limits: MigrationLimits = MigrationLimits()) -> MigrationResult:
    if type(root) is not chat_archive._PATH_TYPE or not root.is_absolute() or not _valid_limits(limits):
        return MigrationResult("error")
    created: list[tuple[Path, _TargetState]] = []
    linked: list[tuple[_LegacyPlan, bool]] = []
    try:
        plans = _preflight(root, limits)
        for plan in plans:
            for target, raw in plan.outputs:
                created.append((target, _write_target(target, raw)))
        _validate_created(created)
        _fsync_dirs(plan.source.parent for plan in plans)
        _validate_created(created)
        for plan in plans:
            _validate_created(created)
            _revalidate_source(plan)
            os.link(plan.source, plan.backup, follow_symlinks=False)
            linked.append((plan, False))
            if not _linked_pair_matches(plan):
                raise OSError("migration backup changed")
            plan.source.unlink()
            linked[-1] = (plan, True)
            if not _backup_single_matches(plan):
                raise OSError("migration backup changed")
        _validate_created(created)
        _fsync_dirs(plan.source.parent for plan in plans)
        _validate_created(created)
        return MigrationResult(
            "migrated",
            files=len(plans),
            records=sum(plan.records for plan in plans),
            days=sum(len(plan.outputs) for plan in plans),
        )
    except Exception:
        for plan, source_unlinked in reversed(linked):
            _rollback_backup(plan, source_unlinked=source_unlinked)
        for path, state in reversed(created):
            try:
                if _identity_matches(path, state.identity, size=state.size):
                    path.unlink()
            except OSError:
                pass
        return MigrationResult("error")

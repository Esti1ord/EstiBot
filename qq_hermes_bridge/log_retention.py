"""Fifteen calendar days of operational logs; never traverse business stores."""
from __future__ import annotations

from contextlib import contextmanager, ExitStack
from datetime import date, datetime, timedelta
import fcntl
import gzip
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile

DAYS = 15
STAMP = re.compile(rb'^\s*\{\s*"ts"\s*:\s*"(20\d{2}-\d{2}-\d{2})[T ]\d{2}:\d{2}:\d{2}')
ACTIVE_NAMES = {"bridge.log", "runtime_stats.jsonl", "content_analysis.jsonl"}


def rotate_current(path: Path, today: date) -> None:
    """Only rename under the writer lock; compression is maintenance work."""
    if regular(path) and path.stat().st_size:
        previous = datetime.fromtimestamp(path.stat().st_mtime).date()
        if previous < today:
            target = path.with_name(path.name + "." + previous.isoformat())
            if regular(target):
                raise ValueError("log_retention:rotation_collision")
            os.replace(path, target)


def regular(path: Path) -> bool:
    if path.is_symlink():
        raise ValueError("log_retention:symlink")
    if not path.exists():
        return False
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("log_retention:not_regular")
    return True


@contextmanager
def directory_lock(directory: Path, *, name: str = ".log-retention.lock"):
    directory = directory.absolute()
    if any(p.is_symlink() for p in (directory, *directory.parents)):
        raise ValueError("log_retention:symlink")
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = directory / name
    regular(path)
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def append_line(path: Path, line: str) -> None:
    with directory_lock(path.parent):
        regular(path)
        if path.name in ACTIVE_NAMES:
            rotate_current(path, datetime.now().date())
        fd = os.open(path, os.O_CREAT | os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as stream:
            stream.write(line + "\n")


def record_day(line: bytes, fallback: date) -> date:
    match = STAMP.search(line[:120])
    if match:
        try:
            return date.fromisoformat(match[1].decode("ascii"))
        except ValueError:
            pass
    return fallback


def compact(path: Path, today: date, *, rotate: bool) -> dict:
    """Caller holds directory lock. Streaming, secure temporary replacements."""
    result = {"scanned": 0, "expired": 0, "archived": 0}
    if not regular(path):
        return result
    cutoff = today - timedelta(days=DAYS - 1)
    fallback = datetime.fromtimestamp(path.stat().st_mtime).date()
    temporary = []
    try:
        with ExitStack() as stack:
            def output(target, compressed=False):
                regular(target)
                fd, name = tempfile.mkstemp(prefix=".retention-", dir=path.parent)
                temp = Path(name)
                temporary.append((temp, target))
                raw = stack.enter_context(os.fdopen(fd, "wb"))
                if compressed and target.exists():
                    with target.open("rb") as previous:
                        shutil.copyfileobj(previous, raw)
                return stack.enter_context(gzip.GzipFile(fileobj=raw, mode="wb")) if compressed else raw
            active = output(path)
            archives = {}
            with path.open("rb") as source:
                for line in source:
                    result["scanned"] += 1
                    fallback = record_day(line, fallback)
                    if fallback < cutoff:
                        result["expired"] += 1
                    elif rotate and fallback < today:
                        if fallback not in archives:
                            target = path.with_name(path.name + "." + fallback.isoformat() + ".gz")
                            archives[fallback] = output(target, True)
                        archives[fallback].write(line)
                        result["archived"] += 1
                    else:
                        active.write(line)
        # Streams close before publishing. Archives precede source replacement:
        # interrupted publication can duplicate retained records, never lose them.
        for temp, target in temporary[1:] + temporary[:1]:
            os.replace(temp, target)
    finally:
        for temp, _ in temporary:
            temp.unlink(missing_ok=True)
    return result


def maintain(root: Path, *, today: date | None = None, migrate: bool = False) -> dict:
    with directory_lock(root, name=".log-maintenance.lock"):
        return _maintain(root, today=today, migrate=migrate)


def _maintain(root: Path, *, today: date | None, migrate: bool) -> dict:
    today = today or datetime.now().date()
    cutoff = today - timedelta(days=DAYS - 1)
    totals = {"scanned": 0, "expired": 0, "archived": 0, "archives_deleted": 0}
    with directory_lock(root):
        paths = {root / name for name in ACTIVE_NAMES}
        for path in sorted(paths):
            if migrate:
                for key, value in compact(path, today, rotate=True).items():
                    totals[key] += value
            else:
                rotate_current(path, today)
        for path in root.iterdir():
            # Legacy/shell logs have external writers that do not share our lock.
            # Expire inactive files by age; never rewrite a potentially live one.
            if path.suffix == ".log" and path not in paths and regular(path):
                if datetime.fromtimestamp(path.stat().st_mtime).date() < cutoff:
                    path.unlink()
                    totals["archives_deleted"] += 1
                continue
            match = re.fullmatch(r'(bridge\.log|runtime_stats\.jsonl|content_analysis\.jsonl)\.(\d{4}-\d{2}-\d{2})(?:\.gz)?', path.name)
            if match and date.fromisoformat(match[2]) < cutoff and regular(path):
                path.unlink()
                totals["archives_deleted"] += 1
    # Closed daily files are immutable. Compression must not block live writers.
    for path in root.iterdir():
        if not re.fullmatch(r'(bridge\.log|runtime_stats\.jsonl|content_analysis\.jsonl)\.\d{4}-\d{2}-\d{2}', path.name):
            continue
        if not regular(path):
            continue
        target = path.with_name(path.name + ".gz")
        regular(target)
        fd, name = tempfile.mkstemp(prefix=".retention-", dir=root)
        try:
            with os.fdopen(fd, "wb") as raw:
                if target.exists():
                    with target.open("rb") as previous:
                        shutil.copyfileobj(previous, raw)
                with gzip.GzipFile(fileobj=raw, mode="wb") as archive, path.open("rb") as source:
                    shutil.copyfileobj(source, archive)
            os.replace(name, target)
            path.unlink()
        finally:
            Path(name).unlink(missing_ok=True)
    traces = root / "reply_traces"
    if traces.is_symlink():
        raise ValueError("log_retention:symlink")
    if traces.exists():
        for group in traces.iterdir():
            if not group.name.isdigit() or not group.is_dir():
                continue
            with directory_lock(group):
                for path in group.iterdir():
                    if re.fullmatch(r'chain\.jsonl(?:\.[1-8])?', path.name):
                        for key, value in compact(path, today, rotate=False).items():
                            totals[key] += value
    return totals

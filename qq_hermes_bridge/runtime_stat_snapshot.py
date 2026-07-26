"""Bounded read-only snapshots for aggregate runtime-stat evaluators."""
from __future__ import annotations

import os
from pathlib import Path
import stat as stat_module
from typing import Iterator


MAX_FILE_BYTES = 2 * 1024 * 1024 * 1024
MAX_LINE_BYTES = 64 * 1024
_REASONS = frozenset({"type", "input_state", "input_size", "read"})


class RuntimeStatSnapshotError(RuntimeError):
    def __init__(self, reason: str):
        safe = reason if reason in _REASONS else "read"
        super().__init__(safe)
        self.reason = safe


def iter_snapshot_lines(path: object) -> Iterator[bytes]:
    """Yield one fixed regular-file snapshot without following links."""

    if type(path) is not str or not path:
        raise RuntimeStatSnapshotError("type")
    if not _parent_chain_is_safe(path):
        raise RuntimeStatSnapshotError("input_state")
    try:
        before = os.lstat(path)
    except OSError:
        raise RuntimeStatSnapshotError("input_state") from None
    if (
        not stat_module.S_ISREG(before.st_mode)
        or before.st_nlink != 1
        or before.st_size < 0
    ):
        raise RuntimeStatSnapshotError("input_state")
    if before.st_size > MAX_FILE_BYTES:
        raise RuntimeStatSnapshotError("input_size")
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError:
        raise RuntimeStatSnapshotError("input_state") from None
    try:
        opened = os.fstat(descriptor)
        if (
            opened.st_dev != before.st_dev
            or opened.st_ino != before.st_ino
            or opened.st_nlink != 1
            or not stat_module.S_ISREG(opened.st_mode)
            or opened.st_size != before.st_size
        ):
            raise RuntimeStatSnapshotError("input_state")
        remaining = opened.st_size
        buffered = b""
        while remaining:
            try:
                chunk = os.read(descriptor, min(64 * 1024, remaining))
            except OSError:
                raise RuntimeStatSnapshotError("read") from None
            if not chunk:
                raise RuntimeStatSnapshotError("read")
            remaining -= len(chunk)
            buffered += chunk
            while True:
                boundary = buffered.find(b"\n")
                if boundary < 0:
                    if len(buffered) > MAX_LINE_BYTES:
                        raise RuntimeStatSnapshotError("input_size")
                    break
                line = buffered[: boundary + 1]
                buffered = buffered[boundary + 1 :]
                if len(line) > MAX_LINE_BYTES:
                    raise RuntimeStatSnapshotError("input_size")
                yield line
        if buffered:
            raise RuntimeStatSnapshotError("read")
        after = os.fstat(descriptor)
        if (
            after.st_dev != opened.st_dev
            or after.st_ino != opened.st_ino
            or after.st_nlink != 1
            or after.st_size < opened.st_size
        ):
            raise RuntimeStatSnapshotError("input_state")
    finally:
        os.close(descriptor)


def _parent_chain_is_safe(path: str) -> bool:
    try:
        parent = Path(os.path.abspath(path)).parent
        chain = tuple(reversed((parent, *parent.parents)))
        for item in chain:
            value = os.lstat(item)
            if stat_module.S_ISLNK(value.st_mode) or not stat_module.S_ISDIR(value.st_mode):
                return False
    except (OSError, RuntimeError, ValueError):
        return False
    return True

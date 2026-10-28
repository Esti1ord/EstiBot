"""In-flight read leases for repository mutations; no persisted source catalog."""
from __future__ import annotations

from functools import wraps
import threading
import weakref
import stat
import os


class _Version:
    def __init__(self):
        self.generation = self.writers = 0


_versions: weakref.WeakValueDictionary = weakref.WeakValueDictionary()
_lock = threading.RLock()


def _state(path):
    key = str(path)
    with _lock:
        value = _versions.get(key)
        if value is None:
            value = _Version()
            _versions[key] = value
        return value


def watch(path):
    state = _state(path)
    with _lock:
        version = state.generation
        initially_valid = state.writers == 0
    def available():
        with _lock:
            return initially_valid and state.writers == 0 and state.generation == version
    return available


def invalidates(method):
    """Invalidate before and after mutations, including failed/partial writes."""
    @wraps(method)
    def run(self, *args, **kwargs):
        state = _state(self.database_path)
        with _lock:
            state.generation += 1
            state.writers += 1
        try:
            return method(self, *args, **kwargs)
        finally:
            with _lock:
                state.generation += 1
                state.writers -= 1
    return run


def file_watch(path):
    """Keep an append-only source inode alive, so unlink/recreate cannot revive it."""
    handle = None
    try:
        original = path.lstat()
        if not stat.S_ISREG(original.st_mode) or original.st_nlink != 1:
            return lambda: False
        handle = os.fdopen(os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)), "rb")
        opened = os.fstat(handle.fileno())
        if (opened.st_dev, opened.st_ino) != (original.st_dev, original.st_ino):
            handle.close()
            return lambda: False
        directories = [(parent, parent.lstat()) for parent in path.parents]
    except OSError:
        if handle is not None:
            handle.close()
        return lambda: False
    invalid = False
    def available():
        nonlocal invalid
        if invalid:
            return False
        try:
            current = path.lstat()
            if (not stat.S_ISREG(current.st_mode) or current.st_nlink != 1
                    or (current.st_dev, current.st_ino) != (original.st_dev, original.st_ino)
                    or current.st_size < original.st_size
                    or (current.st_size == original.st_size and current.st_mtime_ns != original.st_mtime_ns)):
                invalid = True
            for parent, before in directories:
                after = parent.lstat()
                if not stat.S_ISDIR(after.st_mode) or (after.st_dev, after.st_ino) != (before.st_dev, before.st_ino):
                    invalid = True
        except OSError:
            invalid = True
        if invalid:
            handle.close()
        return not invalid
    # The closure owns the file; normal request GC closes it as well.
    return available

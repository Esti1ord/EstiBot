#!/usr/bin/env python3
"""Reject the SQLite WAL deadlock regression before starting bridge workers."""
import sqlite3
import sys


def check(version: tuple[int, ...]) -> bool:
    # Upstream 3.51.2 fixes the broken-POSIX-lock detection deadlock introduced
    # in 3.51.0. The local installer uses 3.51.3, also fixing WAL-reset corruption.
    return not (3, 51, 0) <= version < (3, 51, 2)


def main() -> int:
    if not check(sqlite3.sqlite_version_info):
        print("start-bridge: SQLite 3.51.0/3.51.1 has a WAL deadlock bug; "
              "run scripts/install-sqlite-runtime.py before restarting.", file=sys.stderr)
        return 1
    print("start-bridge: SQLite " + sqlite3.sqlite_version, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

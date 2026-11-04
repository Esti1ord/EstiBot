#!/usr/bin/env python3
"""Build a verified upstream SQLite patch release for this bridge only.

No imports from the bridge, configuration reads, database access or service
restart. Run with Python; requires a local C compiler and HTTPS access to SQLite.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import urllib.request
import zipfile


VERSION = "3.51.3"
ARCHIVE = "sqlite-amalgamation-3510300"
SOURCE_URL = f"https://sqlite.org/2026/{ARCHIVE}.zip"
# Published by https://sqlite.org/releaselog/3_51_3.html (sqlite3.c SHA3-256).
SOURCE_SHA3 = "32d5424f97e0a7fc5ed2f6335afbb58be4e0298bd7117a34e39d345ff13d859e"
ROOT = Path(__file__).resolve().parents[1]
DEFINES = (
    "SQLITE_THREADSAFE=1", "SQLITE_ENABLE_COLUMN_METADATA",
    "SQLITE_ENABLE_DBSTAT_VTAB", "SQLITE_ENABLE_FTS3",
    "SQLITE_ENABLE_FTS3_TOKENIZER", "SQLITE_ENABLE_FTS5", "SQLITE_ENABLE_GEOPOLY",
    "SQLITE_ENABLE_MATH_FUNCTIONS", "SQLITE_ENABLE_PERCENTILE",
    "SQLITE_ENABLE_RTREE", "SQLITE_ENABLE_UNLOCK_NOTIFY", "SQLITE_SECURE_DELETE",
    "SQLITE_MAX_VARIABLE_NUMBER=250000", "SQLITE_TEMP_STORE=1",
)


def verified_source(archive: bytes) -> bytes:
    with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
        # Extract exactly one named member, never arbitrary archive paths.
        source = bundle.read(f"{ARCHIVE}/sqlite3.c")
    if hashlib.sha3_256(source).hexdigest() != SOURCE_SHA3:
        raise ValueError("SQLite source checksum mismatch")
    return source


def install(destination: Path, *, compiler: str = "cc") -> None:
    with urllib.request.urlopen(SOURCE_URL, timeout=60) as response:
        source = verified_source(response.read())
    destination.mkdir(parents=True, exist_ok=True)
    # Stage on the target filesystem, preserving any installed library on error.
    with tempfile.TemporaryDirectory(prefix="build-", dir=destination) as temp:
        build = Path(temp)
        (build / "sqlite3.c").write_bytes(source)
        library = build / "libsqlite3.so.0"
        command = [compiler, "-O2", "-fPIC", "-shared", "-pthread",
                   "-Wl,-soname,libsqlite3.so.0", *("-D" + d for d in DEFINES),
                   str(build / "sqlite3.c"), "-o", str(library), "-lm", "-ldl"]
        subprocess.run(command, check=True, timeout=180)
        env = {**os.environ, "LD_PRELOAD": str(library)}
        subprocess.run([sys.executable, "-c",
            "import sqlite3; "
            f"assert sqlite3.sqlite_version == {VERSION!r}; "
            "c=sqlite3.connect(':memory:'); "
            "c.execute(\"create virtual table f using fts5(t, content='', contentless_delete=1)\"); "
            "assert c.execute(\"select json_valid('{}')\").fetchone()[0] == 1; "
            "c.close()"], env=env, check=True, timeout=10, capture_output=True)
        library.chmod(0o755)
        digest = hashlib.sha256(library.read_bytes()).hexdigest()
        os.replace(library, destination / "libsqlite3.so.0")
        (destination / "manifest.json").write_text(json.dumps({
            "version": VERSION, "source_sha3_256": SOURCE_SHA3,
            "library_sha256": digest, "defines": DEFINES,
        }, indent=2) + "\n")
    print(f"Installed project-local SQLite {VERSION}; service restart is separate.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=Path, default=ROOT / "deploy/sqlite/.runtime")
    parser.add_argument("--compiler", default="cc")
    args = parser.parse_args()
    install(args.destination.resolve(), compiler=args.compiler)


if __name__ == "__main__":
    main()

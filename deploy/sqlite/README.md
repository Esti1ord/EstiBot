# Bridge-local SQLite runtime

The deployed Conda Python linked SQLite 3.51.0, which can deadlock concurrent
WAL connections across otherwise unrelated databases. SQLite 3.51.2 fixes the
broken-POSIX-lock detection deadlock; this deployment pins **3.51.3**, which also
fixes the upstream WAL-reset corruption bug. No database/schema migration is
part of this dependency repair.

## Install and verify

From the repository root, with Python, a C compiler and HTTPS access to sqlite.org:

```bash
./venv/bin/python scripts/install-sqlite-runtime.py
LD_PRELOAD="$PWD/deploy/sqlite/.runtime/libsqlite3.so.0" \
  ./venv/bin/python scripts/check-sqlite-runtime.py
LD_PRELOAD="$PWD/deploy/sqlite/.runtime/libsqlite3.so.0" \
  ./venv/bin/python scripts/probe-sqlite-concurrency.py --seconds 60
```

The installer checks `sqlite3.c` against the SHA3-256 published on the upstream
3.51.3 release page before compiling. It checks the resulting Python linkage,
JSON and FTS5 contentless-delete support before atomically replacing the library.
The ignored `.runtime/manifest.json` records the version, source digest, binary
digest and compile definitions. Builds and data are not committed to Git.

`start-bridge.sh` prepends this library to `LD_PRELOAD`, then runs the version
preflight before starting uvicorn. An unpatched 3.51.0/3.51.1 fails startup with
an installation instruction. Healthy existing versions outside this regression
window can still start without the local library. The installer never restarts
services, loads private configuration or opens real databases.

Explicit `./venv/bin/python` calls bypass the launcher. Use the same `LD_PRELOAD`
for tests and administrative Python commands that must reproduce production.
Do not patch global `sqlite3`, switch the entire host's Conda environment, disable
WAL/thread safety, or replace local database contents to work around this bug.

The concurrency probe creates only temporary invented databases. Exit 0 means
all 16 workers progressed and integrity checks passed; exit 2 means native work
stalled. The latter deliberately exits without joining blocked daemon threads,
so its temporary directory may remain in the OS temporary area. Bounded SQLITE_BUSY
contention is counted separately from errors and indefinite stalls.

## Deployment and rollback

Finish tests, wait for active replies to drain, and restart the existing
`qq-bot.service`. Verify the startup SQLite version, `/proc/<pid>/maps`, health,
admin responsiveness, QQ heartbeat and subsequent error/restart counts. Never
send synthetic QQ messages for this check. Keep the existing context watchdog.

The change is limited to this service's native library selection and startup
preflight. Global Python/SQLite, private `.env`, database contents, model routing,
participation and budget policies are unchanged.

For rollback, preserve `.runtime/libsqlite3.so.0` and its manifest outside the
active filename before replacing them with another verified compatible build;
restart only after the replacement passes the same probe and storage tests.
Removing the local library exposes the Conda regression again, so the startup
preflight deliberately blocks that version. A known-good alternate interpreter
can also be selected through the existing `QQ_HERMES_PYTHON` setting after
verification. Do not delete memories or silently resume the known-bad library.

Public upstream references:

- https://sqlite.org/releaselog/3_51_2.html
- https://sqlite.org/releaselog/3_51_3.html

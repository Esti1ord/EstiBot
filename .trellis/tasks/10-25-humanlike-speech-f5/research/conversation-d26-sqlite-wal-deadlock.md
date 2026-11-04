# D26 — SQLite WAL native deadlock diagnosis and dependency repair

Date: 2026-11-04. Baseline: `b6e03e9` plus preserved unrelated workspace changes.
Scope: restore local-context availability. No dialogue, model or budget experiment.

## Incident and hypothesis

Following the earlier session/reference repair, journal metadata recorded eight
visible failures: four `context_timeout` and four `context_busy`. Four context
watchdog exits occurred. Every captured prompt stack stopped at
`background_facts_repository._open_read_only` in `sqlite3.connect`; episode,
history, style and usage stores also stalled in connect/close or associated
application locks. Only four failed request traces remained in local trace
storage; all four had zero model attempts. The journal supplies the complete
eight-failure count. Never count these as provider failures.

Baseline runtime: Python 3.13.9 (Conda), SQLite 3.51.0, serialized/thread-safe
build. Prior D24 bounded recovery but explicitly left the native root cause open.

## Isolated reproduction and upstream match

An independent process using only stdlib, invented temporary WAL databases and
16 short-lived connection workers reproduced the stall within seconds. It did
not import the bridge, use real storage, perform model calls or send QQ messages.
Connections were explicitly closed, including exceptions; no leaked-connection
assumption was needed to reproduce the failure.

A gdb-owned child reproduced the native wait without attaching to production or
weakening OS ptrace policy. Stacks include `unixOpen`, `unixShmMap`,
`unixShmBarrier`, `unixShmUnmap` and WAL read/write/close paths waiting on the
SQLite static mutex. The upstream 3.51.2 release explicitly fixes an obscure
deadlock in 3.51.0's broken-POSIX-lock detection logic. This supports a dependency
defect rather than an application query, memory budget or provider issue.

Exploratory control changed only the loaded SQLite library to the installed
3.45.1 system build: the same initial probe completed 275,813 connections over
30 seconds. It was not chosen for deployment: prefer a patch upgrade to preserve
the existing library generation and avoid a downgrade.

The committed reproducible probe then compared the broken and patched runtimes:

| Library | Condition | Result |
|---|---|---|
| 3.51.0 | Same probe, 10-second ceiling | Stalled; 150 completed connection cycles; exit 2 |
| 3.51.3 | Same probe, 60-second duration | 499,560 cycles; all 16 workers progressed; zero errors; integrity checks passed; exit 0 |

The fixed run recorded 518 bounded SQLITE_BUSY/LOCKED contentions. These are
expected transient contention outcomes, not indefinite native stalls; they are
reported separately and not hidden as completed successful writes. The longer
fixed run is a durability check, not an equal-duration throughput comparison.
The exploratory and committed probes are both retained; no negative evidence
was discarded or thresholds relaxed to produce a pass.

## Repair and boundaries

- Build upstream 3.51.3 in ignored project-local `deploy/sqlite/.runtime/` using
  the installer. Verify the independently published sqlite3.c SHA3-256 before
  compiling. Preserve required FTS5/JSON and thread-safety features. Probe linkage
  and capabilities before atomic binary replacement; record a local manifest.
- Select the library in `start-bridge.sh` before Python loads `_sqlite3`; child
  workers inherit it. No global Conda/system upgrade and no Python SQL monkeypatch.
- Reject known-bad 3.51.0/3.51.1 at startup. The selected patch also includes the
  upstream WAL-reset corruption fix. There is no database/schema migration.
- Retain the existing context isolation, 10-second wait, ownership and 120-second
  recovery watchdog. Preserve group separation, deletion, secrets, model routing,
  private/proactive settings, source handling and send behavior.

Tests and probes use invented records only. Native stack artifacts contain code
locations from the synthetic process, not production locals or chat. No private
identifiers, raw conversations, prompts, runtime URLs or credentials belong here.

## Validation

First storage/startup/regression gate: **191 passed**, 26.63 seconds, exit zero,
under the exact patched library. Includes source integrity/version/startup checks,
real concurrent WAL subprocess, connection lifetime, fact/episode/style stores,
history query/FTS, image memory, usage, availability and context recovery.

Second structured-memory/direct-path integration gate: **174 passed**, 21.56
seconds, exit zero, under the same patched library. Covers memory assertions and
organization, history runtime, conversation controller, prompt isolation, direct
inflight handling, status command, background facts and episodic integration.
Combined result: **365 passed**. Shell syntax, Python compilation and scoped
diff whitespace checks also passed.

## Deployment

Implementation commit: `61857f3` (`fix(runtime): patch SQLite WAL deadlock with
local verified library`). The unrelated dirty workspace was preserved and
excluded from that commit.

At **2026-11-04 20:56:42 CST**, restarted the existing service after checking
that its queue, active workers and direct/proactive inflight counts were all
zero. Post-restart verification confirmed:

- Startup preflight reports SQLite **3.51.3**; the live process maps only the
  project-local `libsqlite3.so.0`, not the Conda library.
- Service active, automatic restart count zero, health endpoint `ok=true` and
  admin endpoint responsive. Private configuration digest is unchanged.
- QQ connected and online confirmed by a fresh heartbeat; no pending calls or
  connection event errors. One natural incoming group event was archived during
  the initial observation, and memory reconciliation/projection events occurred.
- No `context_timeout`, `context_busy`, `context_worker_stalled`, traceback or
  ERROR markers in the post-restart journal through the initial 44-second check.

This is startup and real inbound/storage validation, not a completed natural
direct-answer trial: no direct request arrived in that short window. No synthetic
group message or provider probe was sent. Long-term recurrence remains an
observation item rather than a claim supported by a brief healthy restart.

## Rollback and follow-up

Use the scoped commit to reverse source changes without touching unrelated work.
Preserve the local library and manifest for rollback to a verified build; simply
removing them would expose the known-bad Conda dependency and is intentionally
rejected by preflight. No memory deletion or database rewrite is necessary.

Watch for renewed `context_timeout`, `context_busy` and watchdog exits after
deployment. Reproduction and tests support this root fix; they do not prove that
every possible future storage stall has been eliminated. No further behavioral
variable is introduced in this phase.

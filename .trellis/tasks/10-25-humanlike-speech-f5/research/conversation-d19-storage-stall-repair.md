# D19: local-storage stalls in the direct reply path

Date: 2026-11-03. Baseline: `177db74` and the pre-existing workspace watchdog
integration. User requested investigation and repair after a visible failure.
This phase addresses reply/transport availability, without changing participation,
persona, search, model routing, budgets, memory scope or proactive switches.

## Evidence and limits

The service was running while health/admin requests timed out. The existing
120-second watchdog exited the process; systemd recovered it at 12:41:55 and
16:15:39 local time. A subsequent automatic restart was also observed while
the fix was being tested. The corresponding main-thread stacks repeatedly
ended at `background_facts_repository._open_read_only`, through `retrieve`,
`background_fact_context_for_prompt` and synchronous `build_prompt` in the
async direct reply path. Other threads were waiting in SQLite and style locks.

Independent read-only subprocesses opened the same fact, episodic and style
stores in 0--3 ms and read schema metadata. This does not indicate damaged
databases. A 12-thread, 4800-connection invented SQLite/GC probe completed in
0.535 seconds; it did not reproduce the internal native stall. Native stack
attachment was unavailable due to OS ptrace restrictions. No permission or
security setting was changed to bypass that restriction.

Confirmed defects: synchronous context storage could stop the event loop;
style repository and usage ledger context managers exited transactions without
closing connections, including dynamic read-only paths. Explicit lifecycle
tests retain strong references and demonstrate the latter defect. These facts
do not establish the exact SQLite native mutex/GC interaction behind the stall.
Do not claim that internal root cause has been reproduced or conclusively fixed.

## Changes

- Run direct context construction in bounded daemon workers: at most four active
  groups, one actual worker per group, no backlog, 10-second wait. The callback
  retains its slot after timeout/cancellation until it truly returns. This keeps
  transport responsive and avoids replacing one stuck call with unlimited work.
- Preserve source lifetime: recall, epoch and group-admission changes invalidate
  the retrieved result before any model call. Late results are not reused.
- Map local context timeout/busy to accurate fixed failure notices for real at;
  optional opportunities remain silent. Preserve all normal prompt/model/send
  behavior and existing bounded provider budgets.
- Explicitly close all style repository connections (including setup failure,
  dynamic read-only paths and backup) and usage ledger writes/reports. Exit the
  transaction before closing so commit/rollback semantics remain intact.

No database deletion, rebuilding, schema migration, provider call, chat replay,
diagnostic QQ send or configuration change is part of this repair. The existing
watchdog changes remain outside this commit; they are preserved in the workspace.

## Validation

First focused run: 65 passed, one failure detecting an additional unclosed
dynamic style-read connector; fixed all four dynamic call sites. Focused repeat:
66 passed. Expanded run: 794 passed, four failures from an overbroad new admission
check on legacy already-admitted fixture events. Restrict that check to admission
changes across the new await, preserving the existing admission owner.

Final expanded regression: **798 passed, zero failures/errors/skips**, exit 0,
totals matched. Artifacts: `/tmp/esti-db-stall-regression-04/`; its manifest lists
the exact `scripts/verify-tests.py` command, selected paths and source hashes.
Includes blocked-thread progress, context timeout/cancellation/capacity, actual
controller dispatch, normal and optional requests, recall/deletion suppression,
style read/write/admin/migration, usage accounting, voice and source-handoff
regressions. No frozen research failure or gate was changed. This was an affected
module run, not a new all-repository green claim.

## Rollout and remaining observation

After the regression gate, commit only this phase's files and the relevant runtime
hunks; preserve all unrelated edits. Restart the authorized existing service,
check health/QQ/admin responsiveness and observe repeated status reads. Retain
fixed test-group enrollment and private/proactive settings. Save a checked inverse
patch before deployment; rollback only that patch and restart, never reset the
workspace. Exact commit and actual post-restart results are recorded below.

Long-term recurrence remains an open observation. Bounded work prevents this
context-read path from freezing the event loop, but does not kill a blocked native
thread or certify all synchronous I/O paths. If database operations still stall,
retain the evidence and investigate the SQLite/native layer separately rather
than repeatedly increasing timeouts or deleting memory.

## Implemented rollout result

Implementation commit: **`ec4e9e0`**. Service restarted at **16:36:17 CST** after
an idle preflight (all pending/active reply counts zero). Configuration digest
and all **641** Python source hashes matched the final regression manifest.
The ordinary-context inverse patch conflicted with the adjacent pre-existing
watchdog import; the zero-context inverse patch passed
`git apply --reverse --unidiff-zero --check`. Use the checked
`/tmp/esti-db-stall-rollout-20261103/rollback-u0.patch`, rechecking before applying.
No rollback was performed and the unrelated watchdog edits remain uncommitted.

Ten read-only checks between **16:37:00 and 16:41:33 CST** all passed. Each checked
health, current test-group state, an outside-group negative, and availability.
The combined per-check HTTP time ranged from **49 to 883 ms**. QQ stayed online
and connected with fresh heartbeats; service stayed active/running with zero
automatic restarts; availability recording remained healthy with zero errors.
Controller stage/context, single test-group scope, private/proactive switches,
configuration digest and source-manifest checks remained unchanged throughout.

The 1856 post-restart journal entries contained no ERROR/CRITICAL severity,
Traceback, 120-second watchdog timeout, automatic restart, context timeout or
context-busy marker. This is short-window recovery evidence, not a guarantee
against recurrence. The interim natural-request snapshot had no completed direct
request; no artificial QQ message was sent to create a success sample. Actual
model/send behavior is covered by the mocked regression suite, not asserted as
a measured natural-dialogue outcome in this window.

Local safe artifacts: `/tmp/esti-db-stall-rollout-20261103/` contains preflight,
restart time, ten samples, summary and rollback patch. Python compilation and
diff whitespace checks passed. Source data, API credentials, role prompts and
private conversation content are not copied into this report.

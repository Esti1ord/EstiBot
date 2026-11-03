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

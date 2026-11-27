# Runtime event-loop stall recovery — 2026-10-23

## Incident, scope and evidence

The user requested restoration after a status check found a live service process
whose health and administrator endpoints both timed out. Business logging had
stopped for roughly one hour. The listening socket had pending connections and
the main thread was sleeping in a futex wait. systemd still reported active:
`Restart=always` only recovers exited processes, not stalled live ones.

The final incoming-event log was followed by no candidate/routing records. This
narrows the investigation to synchronous inbound work or another loop-blocking
task, but does not prove a particular lock or repository caused the stall. The
old process could not be attached to because of OS ptrace permissions; an
unprivileged sudo attempt also failed. No usable thread traceback was captured.
HTTP failures on the primary model relay predated this incident; no causal link
to this stall is established. Do not present those failures as the root cause.

A requested service restart failed to complete gracefully. Terminating the
stalled service process allowed the queued restart to complete at 16:13:34 local
time. Health, confirmed QQ online state and fresh transport heartbeat recovered;
there were no pending reply workers or transport calls at verification time.

## Repair and hypothesis

Add a watchdog owned by the application's serving lifespan. The main event loop
renews CPython's process-global `faulthandler.dump_traceback_later` timer every
five seconds. A continuous 120-second inability to renew the timer dumps all
thread code locations to stderr and exits with status 1. The existing systemd
restart policy then restores the process. The C watchdog does not rely on a
Python monitoring thread acquiring the GIL or the frozen loop running a coroutine.

This addresses the demonstrated recovery/diagnostic gap, not the unproven source
of the original stall. Async model waits leave the event loop schedulable and do
not count as stalls. Startup warmups run before arming; shutdown first cancels the
timer. No competing faulthandler timer owner was found in the project.

`EVENT_LOOP_WATCHDOG_SECONDS` defaults to 120, zero disables, positive values
are clamped to 30–3600, and invalid/negative/non-finite input uses the default.
The test suite disables it through the public setting; focused tests use child
processes or mocked timer functions. No model request, message replay or QQ send
is added. No persona, routing, memory extraction or archive behavior is changed.

## Diagnostics, limitations and rollback

Tracebacks go to service stderr/journal, with no locals, prompts or message
payloads. No extra content log or core dump is created. This is an abrupt exit:
inflight work may be interrupted and unpersisted events are not reconstructed by
the watchdog. The existing archive and reconnect mechanisms remain authoritative.
Normal shutdown hangs, machine suspension and kernel-wide outages are outside
this serving-loop watchdog's guarantee. Do not call this a QQ login repair.

Source snapshots before this patch are in `backups/bridge-stall-20261023/`.
Rollback by setting the watchdog timeout to zero and restarting, or remove only
this repair's lifespan hook/import and new module. The tree contains unrelated
concurrent edits: do not restore entire files or reset the tree. No commit was
created. Permanent root-cause repair requires a future captured stack or a
reproducible blocker; do not rewrite repositories speculatively.

## Validation

- New watchdog tests plus existing memory-organization/episodic runtime tests:
  **30 passed in 4.21 seconds**.
- Administrator endpoints, inbound authorization, reply lifecycle and group
  isolation tests: **60 passed in 11.99 seconds**.
- Child process with a real blocked loop: timed out, emitted thread traceback,
  exited with status 1. Child process with async wait: stayed alive, cancelled
  watchdog on stop and completed a subsequent synchronous shutdown wait.
- Mocked heartbeat renewal, idempotent start/stop, disable mode, configuration
  normalization and exceptional-lifespan cleanup are covered.
- Python compilation and `git diff --check` passed.

Deployment verification is recorded below after the controlled service reload.

The controlled reload completed at 16:20:43 local time. `/health` returned
`ok=true`; administrator state confirmed connected/online with a fresh heartbeat,
zero pending calls, zero transport event errors and no pending reply workers.
Incoming transport events continued after reload. This establishes runtime and
transport recovery, not an end-to-end semantic reply evaluation. No synthetic QQ
message or paid model test was sent for this repair.

# Durable online and outage intervals — 2026-10-15

## Goal and scope

Implement the user's requested dashboard history of when Esti was offline.
Baseline exposed only a current reverse-WebSocket boolean, lost status history
on restart and treated a just-connected socket as offline before its first
heartbeat. This is an operational feature, not a participation/model experiment.
It changes no prompts, group permissions, reply decisions or model inputs.

## Implementation

- `availability.py` owns a small SQLite interval ledger. Repeated observations
  coalesce; fixed states are online/offline/unknown with fixed reason labels.
- Reverse transport emits synchronous content-free connect/status/disconnect
  observations. Status separately exposes whether QQ has actually supplied a
  boolean online value and whether the heartbeat is stale. Default expiry is
  90 seconds, increased to three advertised heartbeat intervals when necessary.
- A runtime lifespan task checkpoints every five seconds, including when the
  dashboard is closed. Observations are ordered on the same event loop as
  transport callbacks. Storage lock contention is bounded by SQLite's 100 ms
  timeout, and exceptions cannot break the receiver. Reports run in a thread.
- A graceful shutdown begins an offline interval. An abrupt restart records
  unknown time from the last persisted observation to startup; a checkpoint gap
  over 15 seconds also detects suspend/resume. A stale writer's report stops
  extrapolating online time and exposes the remaining gap as unknown.
- The existing access-controlled admin API adds a read-only availability report.
  Totals cover the selected window, online rate excludes unknown time, coverage
  remains visible, and the table caps at 50 recent intervals with explicit
  truncation. The compact dashboard panel defaults to outages/unknown periods.

## Boundaries and rollback

No QQ probes, sends, chat reads, model calls, paid requests, additional identities
or chat content are introduced. The ledger contains only timestamps and fixed
labels. Existing dashboard authorization remains authoritative. Shared pytest
disables persistence, while focused tests explicitly use temporary databases.

Set `AVAILABILITY_ENABLED=false` and restart only the bridge to disable the
worker; retained records survive. No NapCat restart is required. No commit is
created in the pre-existing mixed working tree. Scope is limited to the new
owner, reverse status metadata, lifespan/admin route, dashboard asset, config
example, tests and related documentation.

## Validation

Focused tests cover coalescing, explicit offline reasons, initial heartbeat
uncertainty, restart persistence, graceful/abrupt downtime, suspend, stale
checkpoints, read-only reports, window clipping, full totals despite a display
limit, clock rollback, disabled operation, recoverable storage failures, admin
authorization and recording without any dashboard requests.

Integration validation also covers the existing reverse transport, admin routes,
history recovery/archive, reply traces, usage accounting and startup deployment.
An offline browser fixture checks totals, state filtering, range-switch races,
failed HTTP/storage reads retaining prior data, first-heartbeat display,
text-only rendering and mobile overflow without live chats or model calls.

Validation results:

- Related regression suite: **172 passed** in 22.93 s, including the ledger,
  runtime lifecycle, history/archive, traces, usage and deployment tests.
- After adding first-heartbeat expiry, targeted transport/admin regressions:
  **54 passed** in 8.80 s. The existing Starlette/httpx deprecation warning is
  unrelated; no new warnings were introduced.
- Offline Chromium browser fixture: **18 checks passed**, zero runtime errors,
  including the availability totals/filter/races/failure preservation and
  pending-heartbeat semantics, plus a 390-pixel mobile layout. A final browser
  rerun additionally passed retained-scope labels after filter changes and
  first-heartbeat timeout display.
- `git diff --check` and changed Python module compilation passed.
- Bridge-only deployment successfully served the new panel and authenticated
  report. The ledger immediately persisted the initial disconnected interval
  and then first-heartbeat uncertainty, with zero recording errors. NapCat's
  container start time was unchanged. No active/queued reply was interrupted.
- A production checkpoint advanced while there were no admin requests; the next
  ordinary QQ heartbeat transitioned the durable interval to online. Reverse WS
  was connected and confirmed online with zero recording/transport errors and
  no queued or active replies.

## Limits and follow-up

The feature starts recording when enabled and cannot reconstruct earlier
outages. Unknown intervals honestly bound uncertainty after abrupt shutdown or
suspend, rather than claiming an exact logout time. Transport availability does
not establish the health of the language-model service. No automatic history
recovery, login automation, notification or behavior change is introduced.

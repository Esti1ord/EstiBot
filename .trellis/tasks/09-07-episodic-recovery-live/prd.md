# Complete automatic episodic recovery for live retrieval

## Goal and scope

Close the nearest incomplete full-program requirement: automatic convergence
from durable chat archives into derived episodic memory after restart, missed
scheduling or temporary failure, without blocking replies. This precedes memory
retrieval integration, not another language/prompt variable.

The user authorizes continued implementation and direct deployment; the root
goal remains the complete structural refactor, not the four recent prompt/input
improvements. Those deployed changes stay fixed in this phase.

## Current evidence

The worktree contains a recovery draft spanning archive batch reading, repository
source upgrades, a reconciliation service/coordinator and runtime wiring. It is
not enabled in production. The coordinator schedules at startup and accepted
ingress only, leaving an idle-group transient failure without automatic retry.
Its completion callback also unconditionally clears per-group cancellation and
rerun state even if a newer task has already replaced the completed task.

Review and adopt only the relevant recovery draft; preserve unrelated WIP. Never
read or modify report.txt. Old source rows missing quote anchors cannot acquire
invented links; retain that limitation rather than claiming perfect replay.

## Requirements

- Periodic bounded catch-up is lifecycle-owned, default-off, group-isolated,
  coalesced and cancelled before worker shutdown; no orphan timer/worker.
- A completed old worker cannot clear a replacement worker's state.
- Shutdown rejects new scheduling and revokes commit predicates before waiting.
- Preserve canonical strict archive reading, idempotency, tombstones, rejection
  preservation, bounded batches and monotonic checkpoint rules.
- No provider, prompt, participation, model, search/OCR or send change; existing
  background projection scheduling remains under its own switch.
- Direct deployment with syntax/config/health and temporary invented-storage
  smoke, not a new offline generated-effect or human-label gate.

## Acceptance

- [ ] Reviewed recovery draft and explicit limitations recorded.
- [ ] Periodic/lifecycle gaps repaired with maintainable regression coverage.
- [ ] Private recovery enabled and aggregate convergence/health inspected.
- [ ] Owned changes and rollback checkpoint committed.
- [ ] Retrieval integration remains the next independently scoped task.

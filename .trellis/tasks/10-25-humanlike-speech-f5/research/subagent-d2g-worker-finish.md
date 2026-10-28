# D2g: explicit worker round state (preregistered 2026-10-28)

## Reproducible execution gap

D2f's actual worker calls expose repeated reads on the third round, when only
finish_task is offered. Initial max_rounds=3 does not tell the model the current
round. Code rejects the stale read correctly but has no remaining repair round.
Do not accept unoffered tools or increase calls/budgets.

## Single variable

Append host-owned current round state immediately before each worker completion:
round number, rounds remaining including this one, whether source reads remain,
and an explicit final-round instruction to finish available findings and record
remaining gaps internally. The parent never receives this scheduling reminder.
No schema, model, evidence, persona, budget, safety validation or forced tool_choice
changes. The previous worker loop is the control, obtained by removing only these
new scheduling messages at the offline transport boundary.

## Validation and frozen comparison

First mock two source reads then a valid finish and assert the exact same three
calls/budgets, finish-only schema in round three and no worker reminder in parent
messages. Stale unoffered reads and mixed finish/read remain rejected.

Then use all 48 frozen D2 target tasks in a worker-only paired control/treatment
comparison, fixed execution in both arms, same configuration and source sessions.
These are execution protocol diagnostics, not autonomous-selection or parent
quality evidence. At most 96 workers / 288 actual model calls, two pairs concurrent.
Freeze sources, task inputs, settings and balanced order; started markers prohibit
paid retries. Record completion/partial/error, actual calls and shared ledger.

Gate: treatment completes more workers than control, treatment completion at
least 90%, no ledger/deadline violations, and no source mismatch. This new finish
protocol gate does not weaken D2 quality/resource gates or reopen previous failed
selection experiments. Keep failure evidence and stop this variable if it fails.
No runtime enablement or QQ traffic; human quality remains separate.

## Results / rollback

Pending. Disable the feature for runtime rollback; remove the round-state helper
and append for code rollback. Preserve report projection repair independently.

### Aborted scheduling implementation

The first preflight had 164 passing tests and one failure: execution order was
balanced globally, but interleaved fixture classes made some classes entirely
legacy-first. The live command was mistakenly launched before inspecting this
result. It was interrupted (exit 130), retaining 24 results and 26 started
markers plus exact private source snapshots. This run is invalid and excluded
from acceptance; it will never be resumed or relabeled as passed.

Correct the scheduler to balance within each class, as required by the test,
then rerun all affected checks before freezing a separate corrected experiment.
The new run uses the same preset 90%/strict-improvement gates and worker variable;
this is correction of an invalid design implementation, not rerunning for a
favorable quality result. All old calls and missing/interrupted work remain.

### Corrected comparison result

Within-class balanced run completed all 96 workers / 272 actual model attempts.
Legacy: 29/48 completed (60.4%), 19 partial round_budget; candidate: 47/48
completed (97.9%), one partial round_budget. P95 worker time 12.145/13.618s.
No ledger/time violations; end-of-run imported sources matched. Frozen 90% and
strict-improvement protocol gate passed; quality and autonomous selection remain
unverified, d3_eligible=false. Do not transfer worker-only latency to parent P95.

Artifacts: `reports/subagent-d2g-finish-balanced-20261028`; freeze
`05d7635d1232721ce51ac4a1c977ad03d4a29d15a7e75f8835978e7cc89d03c8`.
Corrected preflight: 165 passed, 11 modules; artifacts
`/tmp/subagent-d2g-corrected`. Python compilation and git diff --check passed.
The invalid first run remains separately retained and excluded.

Next: four final requested-worker integration checks and human inspection.
Default-off runtime configuration is unchanged; a different initial rollout
scope requires the user's decision and cannot be inferred from this protocol pass.

Implementation checkpoint: `f00f141` (consolidated final candidate). Earlier
intermediate experiment code is retained in each run's private frozen-source
snapshot; this commit does not relabel those runs as the final version. Behavior
rollback: keep `SUBAGENT_ENABLED=false`; code rollback is a selective revert of
`f00f141`, preserving unrelated work. No database migration.

# D2h: final requested-worker integration smoke (2026-10-28)

If D2g's frozen protocol gate passes, run the existing four D2a requested-worker
inputs once against the final candidate (report projection and worker round state
included), using probe-subagent.py. This confirms parent handoff and expression
after the worker-only repair. It is neither autonomous selection nor a quality
population, and does not override D2f resource failures.

Use the same configured official route, persona, fixed evidence and shared
budgets. Freeze before calls, exclusive output directory, at most four parent
requests / 44 attempts, no retries or QQ traffic. Capture imported-source audit
and safe aggregate status. Keep actual answers privately in ignored reports.

Prepare four candidate-only review entries (not an A/B efficacy study) with the
original contexts, questions and evidence, final replies, and null human fields.
They can support human inspection of real requested delegation; they cannot
waive the original full-release gates or authorize a different rollout scope.
No service restart or private configuration changes.

## Result and manual entry

Four parent requests produced four replies; three workers started and all three
completed. The fourth parent answered directly despite the explicit request.
This is a retained intent-fulfillment gap, not an execution success. Total actual
model calls: 21; imported-source audit passed. No human quality evaluated,
d3_eligible=false.

Candidate-only review: `reports/subagent-d2h-final-smoke-20261028/review.html`
(reading) and `review.json` (human/notes fields only). All four entries remain,
including the non-delegated one; ratings are null. The prior 72-pair execution
packet remains separate and is not relabeled as this repaired version.

The current rollout question is whether the first release must autonomously
select ordinary tasks or may begin with explicitly requested delegation. No
answer has been received and no scope reduction is assumed. Original full-release
gates remain unsatisfied; do not enable the feature on this smoke alone.

Implementation checkpoint: `f00f141` (consolidated final candidate). Earlier
intermediate experiment code is retained in each run's private frozen-source
snapshot; this commit does not relabel those runs as the final version. Behavior
rollback: keep `SUBAGENT_ENABLED=false`; code rollback is a selective revert of
`f00f141`, preserving unrelated work. No database migration.

# Memory protocol recovery and background route

Goal: reduce paid invalid nightly work and separate background pricing from the
visible-answer model. Baseline is the deployed working tree at task entry,
based on HEAD `df8b33e`; it includes substantial user changes outside HEAD.
No commit created for this task. Exact pre-change source copies and environment
are preserved in ignored `backups/quota-optimization-2026-10-17/`.

Nightly model protocol alone uses compact JSON, short per-request IDs, selective
extraction and an exact schema example. Storage IDs/quotes remain canonical.
Rules with assumptions weaken conclusions to hypotheses. Missing-rule/premise
inferences are counted and omitted; an all-unsupported nonempty plan fails.
Failed validation durably bisects the read limit; two identical failures at
minimum size block that fingerprint for the day, retaining its cursor. Daily
call budget/cooldown survive restart. This is failure recovery, not evidence
that any failed real batch has a single uniform cause.

The independent auxiliary route is a distinct reversible change. Empty means
primary; model-only inherits primary transport, new transport requires explicit
credentials reference. Only three background purposes use it. Configured failure
does not invoke unrelated expensive fallback; summary failure cannot turn into
remembered failure-notice text. Main/editor/vision and archival retention stay
unchanged. No topic/group permission is introduced.

Validation: memory/assertion/runtime/config focused baseline 53 passed. New tests
cover actual persisted IDs, weak hypotheses, cascading unsupported inference,
strict quote rejection, restart bisection and same-input spend suppression.
The regression script observes batch sizes 8,4,2,1,1 and then zero paid dispatch.
An invented four-message Flash smoke stored three supported assertions at
1516 input/625 output tokens without truncation. Earlier baseline output 1300
tokens failed commit; an intermediate output 605 also failed because a derived
rule was missing. Keep these negative observations; no broad quality claim.

Archives, groups, deletion and canonical transactions retain their owners. New
recovery metadata contains only day, versioned content hashes and bounded
counters. Aggregate health exposes fixed error categories and normalization
counts, never original text. Existing deletion/cancellation checks still run.
Next gate: compare useful committed nightly throughput, failures and daily cost
after the next natural scheduled run; do not reset budgets to manufacture data.

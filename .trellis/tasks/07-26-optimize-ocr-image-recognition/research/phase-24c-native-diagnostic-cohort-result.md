# Phase 24C: Native Diagnostic Cohort Implementation Result

## Goal, Protocol and Baseline

Protocol freeze: `b741d82`. Runtime baseline: `c9f6aa7`; native-score repair:
`f060077`. The sole treatment enables a fixed independent statistic on the same
already-produced OCR empty results. It does not change OCR or reply behavior.
The original cumulative failed evidence remains intact.

## Implementation Decisions

- A default-off native flag requires existing local/legacy Shadow and persistent
  perf observation prerequisites. Admin distinguishes configured from active.
- The legacy observation, aggregate, metric and return remain unchanged. Native
  emission reuses that event; observation failure/missing event becomes a fixed
  unavailable native sample. New writer failures cannot fail the reply path.
- The new strict stat reuses the legacy safe field/enum sets and does not add
  another old Prometheus count.
- The legacy public evaluator retains its target/schema. A fixed-target internal
  helper shares all record validation, arithmetic, gates and read-only snapshot
  logic with the new distinct native wrapper. No date or threshold override is
  exposed. The wrapper binds the repair anchor and disclaims old-evidence reuse.
- Existing unrelated shared-file changes were excluded with exact hunk staging.

## Verification and Evidence Limits

The protocol's five-file invented-only test command passed 93 checks; its two
exact legacy runtime nodes passed another two. Named changed modules compiled;
`git diff --check` passed. Coverage includes target isolation, all stage/gate
arithmetic parity, failed sample/span/dominance/error conditions, strict wrapper
validation, no content/path/time output, disabled prerequisites, error retention,
writer fail-open behavior, unchanged legacy result/aggregate and metric counts.
No broad suite, sealed fixture reader, model effects test, provider request or
synthetic QQ send was run.

The pre-activation new evaluator reports zero observations, zero invalid lines,
`insufficient_evidence`, `next_experiment=none`. The old cumulative gate still
has 14 observations and two errors. Neither startup readiness nor unit-test
success is a natural reliability result or a recognition improvement.

Implementation commit: `6fd8e8f`.

## Committed Artifact and Live Activation

An isolated temporary export contained only committed bridge/package source and
the exact allowlisted tests. It excluded private configuration, runtime storage,
uncommitted drafts and every sealed research fixture. The five-file suite passed
93 checks and the exact legacy nodes passed two more in that artifact. The
shared-file working-tree diffs retained exactly their original unrelated hunk
counts after the OCR commit.

The only private configuration edit enabled
`OCR_LOCAL_EMPTY_NATIVE_COHORT_ENABLED=true`. The authorized user-service restart
completed with active/running state and zero automatic restarts; bridge and
OneBot checks were healthy. Admin confirms native configured/active true, legacy
observer still active and initial observation/error counts zero.

Effective configuration checking applies code defaults for missing process-env
keys. Runtime stats and perf observation keys are absent from the explicit
environment but default true; an initial helper displayed false for those absent
keys because it used a universal false fallback. That helper was corrected and
the true effective values agree with the actual admin active result. No private
stats/perf configuration was changed in response to the reporting mistake.

Post-activation read-only evaluation keeps the legacy cohort at 14 observations,
two errors and `gate_failed`. The native cohort has zero initial observations,
zero invalid lines and `insufficient_evidence`; both select no next experiment.
These results are the start of collection, not evidence of improved recall.

The next action is a verified natural-flow wait on the live user service and
its admin observer, then read-only evaluation of this exact new cohort. No
additional diagnostic version, recognition parameter or reply change is
authorized by this checkpoint. Only the existing frozen gate can select the
matching next invented-only OCR hypothesis.

## Privacy, Rollback and Follow-Up Gate

Only fixed enums, booleans and aggregate counts are emitted. No raw text, image
data/reference, exact score, private identity, timestamp selector or exception
detail is added. Disable the native flag and restart the user service to roll
back collection; retain the repair and all old/new persisted evidence.

All frozen Phase-24 sample, seven-day, availability, dominant-stage, Wilson and
zero-error/invalid gates apply independently. Direct samples remain separate.
A passing future native gate can select only the matching invented offline
hypothesis; it cannot change production behavior. No new cohort rename/reset is
permitted merely because this one fails. Root goal and OCR task remain active.

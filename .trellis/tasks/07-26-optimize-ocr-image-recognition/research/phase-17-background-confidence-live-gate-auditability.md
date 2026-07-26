# Phase 17: Background Confidence Live-Gate Auditability

## Phase Goal

Make the deployed Phase-16 no-effect background confidence Shadow auditable
across service restarts. This phase adds persistent fixed error evidence and one
read-only aggregate evaluator over the existing content-safe runtime-stat JSONL.
It does not change OCR eligibility, provider dispatch, local or semantic results,
context, prompt, participation, language, or sends.

## Goal Alignment and Blocking Evidence

The active goal is faster and more reliable OCR/image understanding. Phase 16 is
the current path toward safely avoiding redundant slow semantic calls for a
narrow background text-only subset, but its actual-suppression gate requires at
least 100 successful treatment-only comparisons over seven days plus a Wilson
lower bound and zero control/error/pairing regressions.

The deployed service is healthy and the Phase-16 observer is enabled, active,
upstream-active and control-ready. Immediately after the latest restart it had
no post-restart background image traffic, so zero Phase-16 samples are expected
rather than evidence of a broken observer. Historical content-safe background
local-OCR aggregates contain five observations: three medium-confidence multi-
line results, one high-confidence short single-line result, and one empty result.
The context OCR deployment scope currently contains one group while the bridge
has five allowed groups; this phase does not broaden that scope.

Two auditability gaps block a reproducible future gate:

1. the admin aggregate is intentionally process-local and resets on restart;
2. candidate-owner exceptions increment only the process-local error count, so a
   later JSONL-only review cannot prove the frozen zero-observer-error condition.

The existing append-only runtime-stat JSONL survives restarts and already carries
fixed Phase-16 candidate/completion fields plus content-safe process-start records.
No repository owner currently evaluates its sample count, elapsed span, Wilson
bound, control-only count, error records, or candidate/completion balance.

## Hypothesis and Single Changed Variable

- C0 is the current manual gate: process-local admin counters plus ad hoc JSONL
  inspection, with no durable candidate-owner error record and no frozen formula.
- C1 changes only live-gate auditability: fixed Phase-16 error-stage records and a
  deterministic streaming evaluator over the existing sanitized JSONL.
- Both conditions retain the exact deployed C0 confidence 0.80 and C1 confidence
  0.60 Shadow, semantic exactly once, local-then-semantic context behavior, and
  all production outputs.

The hypothesis is that C1 can fail closed and reproduce the complete Phase-16
sample/time/Wilson/error/pairing gate across arbitrary service restarts without
retaining or emitting chat, OCR, semantic, image, route-identity or private ID
data.

## Frozen Gate Formula

The evaluator uses only records whose event stat is
`ocr_background_confidence_shadow`, plus `bridge_start` process boundaries.
It freezes these rules before implementation:

1. a candidate is one valid `status=candidate` record;
2. a completion is one valid `status=completed` record;
3. a treatment-only semantic success is a completion with
   `eligibility_pair=treatment_only` and `semantic_status=ok`;
4. agreement success is `comparison=exact|high` among those semantic successes;
5. elapsed evidence span is the difference between the earliest and latest
   treatment-only semantic-success completion, never an emitted timestamp;
6. the Wilson lower bound uses the two-sided 95 percent normal critical value
   `1.959963984540054` and the standard Wilson score formula;
7. candidate/completion order is tracked as an anonymous pending count. A
   completion without a pending candidate, a pending candidate at a process
   boundary, or a pending candidate at evaluator end is a pairing failure;
8. any valid Phase-16 `status=error`, malformed target record, malformed JSONL
   line, `control_only` candidate, nonzero pairing loss, or nonfinite/unparseable
   target timestamp keeps the gate false.

The gate passes only when all are true:

- at least 100 treatment-only semantic successes;
- elapsed span at least 604800 seconds;
- Wilson lower bound for exact/high at least 0.95;
- zero control-only candidates;
- zero Phase-16 error records and malformed evidence;
- exact anonymous candidate/completion balance with zero interrupted or excess
  completions.

A pass remains evidence only. It cannot return or mutate a runtime dispatch
choice and may authorize only a separately frozen semantic-suppression phase.

## Implementation Design

### Persistent fixed error evidence

Add one optional fixed `error_stage` field to the existing Phase-16 runtime stat.
Allowed values are `candidate_owner`, `completion_owner`, `unknown`. Error records
use `status=error`, fixed unknown/default paired fields, and a separate Prometheus
error counter; they must not be counted as semantic completions.

The Phase-16 owner gains a content-free bounded error-count accessor. Runtime
compares the count before and after candidate/completion calls so an internally
swallowed owner failure becomes one fixed JSONL error record. Observer, stat and
metric failures remain fail-open and cannot change semantic task ownership or
result/context behavior. A failure of the JSONL writer itself cannot be proven by
that same file and remains covered by service/log health and pairing imbalance.

### Streaming offline evaluator

Add a focused standard-library-only module under `qq_hermes_bridge/` with pure
line/record evaluation, bounded regular-file streaming, Wilson calculation,
aggregate result validation and a CLI. It must not import runtime, provider,
media, prompt, storage, group, outbound, OneBot/QQ, network, subprocess, threads,
environment loading, or private data owners.

The CLI accepts exactly one JSONL path, performs no write or external call, and
exits 0 for a passed gate, 1 for valid insufficient/failed evidence, and 2 for a
fixed input/evaluation error. Output is aggregate-only JSON containing schema,
status, booleans, thresholds, counts, elapsed seconds/days, Wilson numerator/
denominator/lower bound, and named gates. It never emits the input path, exact
timestamps, individual records, content, IDs, hashes, provider/model/endpoint/
credential identity, exception text, or arbitrary input values.

## Privacy, Safety, and Rollback

- Read only the existing sanitized runtime-stat JSONL; never read bridge chat
  archives, ordinary content logs, group files, images, prompts or provider data.
- Exact timestamps may be parsed transiently only to compute elapsed seconds and
  are discarded. No timestamp or per-event trace enters output or research.
- Input must be an exact regular single-link file under explicit caller control;
  symlink, hardlink, non-file, oversized line, invalid UTF-8 and malformed target
  evidence fail closed with fixed codes and no path/exception echo.
- Runtime error observation is additive and fail-open. It cannot suppress,
  duplicate, delay or replace semantic work.
- Code rollback reverts the Phase-17 implementation commit. Runtime compatibility
  rollback needs no environment change because no new flag or route exists.
- The deployed Phase-16 flag and all Phase-13/16 thresholds remain unchanged.

## Tests and Controlled Verification

Tests must prove:

- the exact Wilson formula, including 100/100 passing the 0.95 bound and 99/100
  failing it;
- fewer than 100 successes, less than seven days, low agreement, control-only,
  target errors, malformed lines/records, completion excess, restart interruption
  and final pending candidates each fail the corresponding fixed gate;
- unrelated runtime stats, including content-bearing hostile values, are ignored
  and never reproduced;
- exact timestamps and input paths never appear in repr, result, CLI stdout or
  fixed failures;
- input type, file mode/link/symlink, UTF-8, line-size and read failures are fixed
  and content-free;
- candidate-owner and completion-owner internal failures produce one persistent
  fixed Phase-16 error stat while semantic dispatch/result/context remain exact;
- Prometheus error records use a separate error family and never increment Phase-
  16 completion metrics;
- the evaluator imports no runtime/external owner and executes zero network,
  model, OCR, OneBot, QQ, send, archive or persistence calls;
- focused evaluator/runtime/stats/metrics tests, adjacent OCR regression,
  compilation, diff checks, committed-source evaluation of the live JSONL and
  service health all pass.

The live JSONL evaluation is expected to return valid insufficient evidence at
this checkpoint. That is a healthy negative result, not permission to lower the
sample, span or Wilson gate.

## Known Limitations

- Textual exact/high agreement remains a proxy for semantic visual redundancy.
- Anonymous counts cannot identify or review an individual image, by design.
- A process crash between provider completion and stat append may appear as a
  pairing loss rather than a typed owner error; either outcome keeps the gate
  false.
- Low background image volume may require much longer than seven days to reach
  100 treatment-only semantic successes.
- This phase saves zero calls and does not improve visible latency by itself; it
  only makes the evidence boundary required for a later safe latency change
  reproducible.

## Stop Rule and Next Gate

Commit this protocol before implementation. Do not broaden OCR context groups,
change thresholds, synthesize live samples, count invented smoke traffic, weaken
file/privacy validation, or enable semantic suppression. After implementation,
run the evaluator once against the live content-safe JSONL and retain the complete
aggregate result whether it passes or remains insufficient. A later dispatch
phase is forbidden until the original Phase-16 gate passes independently.

Protocol commit: `d0bc02f06e50af1b794f2f3b96ccc7013456bb24`.
Original implementation commit: `2fff8560734eba8eab7aadb8fc4a0d80d2d489be`.
Current byte-identical source checkpoint: `4937239a02ab5f717055e66b925d7660d169025c`.

## Implementation Checkpoint

The implementation added the standard-library streaming gate owner, fixed
candidate/completion owner-error persistence, a separate Prometheus error
family, deep aggregate-result validation, and the documented CLI. Error records
remain additive and fail-open; they do not enter completion, duration or
description metrics and cannot affect semantic dispatch, OCR output, context or
sends.

The implementation also records the current goal-alignment conclusion in
`AGENTS.md`: Phase 17 is a bounded auditability prerequisite for safely reducing
slow semantic OCR calls and does not materially diverge from the active OCR/image
recognition goal. The long-term group-chat behavior program remains paused as a
conflicting current priority while this user-directed OCR goal is active.

## Verification Results

- Directly affected evaluator, owner, runtime, runtime-stat, metrics and admin
  suites: `222 passed`.
- Adjacent dispatch-shadow, scheduler, local OCR, preprocessing, fetch, vision
  and configuration suites: `104 passed`.
- Python compilation of `bridge.py` and all `qq_hermes_bridge` modules passed.
- The working and staged diff checks passed, and the implementation commit
  contains only the 16 Phase-17 implementation, test, spec and documentation
  files.
- A shell quoting error during research-record editing created revert commit
  `909fb70a634b516cd1324d3296e0e79d275beefc`. It was immediately recovered
  without history rewriting by `4937239a02ab5f717055e66b925d7660d169025c`.
  A direct diff confirms the current checkpoint is byte-identical to the tested
  original implementation commit.

## Committed-Source Live Evaluation

The committed evaluator scanned the existing content-safe runtime-stat JSONL
read-only and returned CLI status 1 with `status=insufficient_evidence`, as
expected. The aggregate contained 502339 lines and 565 process-start boundaries,
with zero Phase-16 candidates, completions, owner errors, malformed lines,
malformed target records or anonymous pairing loss. Consequently the evidence-
valid, zero-error, zero-control-only and pairing gates passed, while sample,
elapsed-span and Wilson gates remained false.

This retained negative result is healthy: no post-deployment qualifying
background image sample exists yet. It does not authorize threshold relaxation,
synthetic samples or semantic suppression.

## Deployment and Rollback Verification

The user service was restarted from the implementation source and reported
active state, successful main status, zero automatic restarts and a healthy local
endpoint. The running content-safe admin aggregate retained Phase-16 enabled,
effective-active, upstream-active and control-ready state; C0 remained `0.80`, C1
remained `0.60`, observer errors remained zero, and both production-unchanged
assertions remained true.

No new environment variable, route or runtime rollout switch was introduced.
From the current history, code rollback is exactly
`git revert 4937239a02ab5f717055e66b925d7660d169025c`; the existing Phase-16
deployment flag and Phase-13/16 thresholds require no configuration rollback.
Actual semantic suppression remains forbidden until the independent frozen
Phase-16 live gate passes.

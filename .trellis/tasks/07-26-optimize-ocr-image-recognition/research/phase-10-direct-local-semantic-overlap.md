# Phase 10: Direct Local/Semantic OCR Overlap

## Phase Goal

Remove avoidable direct-path serialization by starting the unchanged semantic
image task before awaiting local OCR. The local fast signal, prompt wait,
provider count, payload, model, prompt, fallback, cache, context replacement,
participation, reply language, and send behavior remain fixed.

## Goal Alignment and Production Evidence

The active goal is OCR latency and reliability. Phase 9 is deployed but has no
post-restart image sample yet, so no live-population Phase-9 effect is claimed.
Systemd production logs for the day show:

- 28/28 image downloads succeeded;
- download P50/P90/max were 541/924/1,088 ms;
- 25/25 completed semantic image results were successful;
- the final local prewarm took 399 ms.

The direct progressive implementation still creates the semantic provider
operation only after local OCR returns. That serializes approximately one local
inference before semantic dispatch even though the two stages are independent.

Baseline commit:

`95e4b4383ea36601a7c057fde3e996fdc34e647b`.

## Hypothesis

When the direct path has a prepared image and semantic recognition is available,
starting semantic work before awaiting local OCR will reduce semantic completion
age by approximately the local OCR duration, without changing direct prompt
latency, local inclusion, provider count, output, or failure behavior.

## Single Changed Variable

- O0 control: current order is local OCR completion, then semantic task creation.
- O1 treatment: semantic task creation occurs before the local OCR await.
- `OCR_DIRECT_SEMANTIC_OVERLAP_ENABLED` selects O1 and is false by default.
- No other dispatch, scheduling, payload, cache, provider, prompt, timeout,
  fallback, local engine, direct wait, or context policy changes.

## Runtime and Ownership Design

```text
fetch + prepare once
  -> reserve semantic continuation capacity (existing)
  -> O1: create semantic task
  -> await bounded local OCR
  -> return local prompt signal
  -> transfer the exact semantic task to existing continuation worker
```

The direct progressive owner keeps a bounded list of semantic tasks started
before local completion. If the direct operation is cancelled or raises before
ownership transfers to the aggregate continuation task, every started task is
cancelled and awaited with `return_exceptions=True`. Successful return transfers
ownership exactly once to the existing continuation path.

## Privacy, Safety, Observability, and Rollback

- No image, OCR text, provider output, prompt, URL, hash, ID, endpoint, model, or
  exception content enters new observability.
- The existing `ocr_local_direct_result` aggregate gains one boolean indicating
  whether semantic work was started before local completion.
- Admin exposes only configured/effective-active booleans.
- Immediate rollback: `OCR_DIRECT_SEMANTIC_OVERLAP_ENABLED=false`.
- Broader rollback remains `OCR_LOCAL_ENABLED=false`.
- Source rollback reverts only the Phase-10 implementation checkpoint.

## Frozen Acceptance Gate

1. O0 retains the existing local-then-semantic ordering.
2. O1 starts semantic work while a fake local engine remains blocked.
3. Local text still enters the unchanged direct prompt wait.
4. Semantic recognition remains exactly once per image or joins existing
   single-flight/cache behavior.
5. Local empty/error/unavailable still preserves semantic completion.
6. Cancellation before local completion cancels/awaits every newly owned semantic
   task and leaves no continuation/inflight leak.
7. Capacity fallback remains the unchanged Phase-3 direct semantic path.
8. Runtime stats, metrics, admin, logs, and research remain content/ID-free.
9. A controlled invented no-OneBot smoke proves overlap, one provider call, local
   result availability, zero send, and zero persistence.
10. Focused, adjacent, full-suite, deployment health, and rollback checks pass.

## Tests

Primary regression files:

- `tests/test_bridge_ocr.py`;
- `tests/test_runtime_stats_module.py`;
- `tests/test_metrics_module.py`;
- `tests/test_admin_routes.py`.

Existing scheduler, local OCR, semantic-skip Shadow, cache/single-flight, direct
prompt, continuation reservation, and shutdown tests remain authoritative.

## Known Limitations

- The expected gain is bounded by local OCR duration and does not reduce provider
  compute or payload.
- Provider concurrency may cause the started task to wait in its existing direct
  queue; the phase changes creation order, not capacity.
- A controlled smoke proves ordering mechanics, not live-population latency.
- Phase 9 needs later aggregate coverage before claiming background usefulness.

## Implementation

Implementation/spec/test checkpoint:

`b74df780852828ea1f59558cf27d650fe4bbd3ff`.

The checkpoint adds the default-off overlap flag, one effective-active helper,
explicit pre-transfer semantic task ownership, cancellation/await cleanup,
unstarted-coroutine closing, a fixed overlap boolean in runtime stats/
Prometheus, and configured/effective-active admin fields.

Disabled mode retains the exact prior order. Enabled mode creates only the same
semantic operation earlier; provider, payload, prompt, fallback, cache,
single-flight, direct wait, local result, continuation and send owners are
unchanged.

## Verification Results

- final Phase-10 direct/observability/admin focused suite: `162 passed`;
- adjacent OCR/media/config/observability suite: `238 passed`;
- full repository suite: `2,942 passed, 1 skipped, 19 failed` in 433.42 seconds;
- the 19 failures are the same unrelated language-mechanics locked-state/
  missing-record cases, one loose-Git-object dependency, and the existing
  runtime-independence subprocess assertion;
- compilation and `git diff --check` passed;
- cancellation regression proves the started provider task observes cancellation
  and both reference/content inflight maps are empty afterward;
- treatment-mode direct prompt and capacity-fallback/content-single-flight
  regressions retain one provider dispatch.

The three additional Phase-10 tests account for the increase from the Phase-9
full-suite result of 2,939 to 2,942 passes.

## Controlled Timing Ablation

A fixed invented adapter used 400 ms local latency and 600 ms semantic latency:

| Condition | Direct result | Semantic total |
|---|---:|---:|
| O0 local then semantic | 401 ms | 1,003 ms |
| O1 overlap | 401 ms | 602 ms |

Direct result latency changed by 0 ms. Semantic completion improved by 401 ms,
equal to the removed serialized local stage. Each condition made one provider
call and zero OneBot/send calls.

## No-OneBot Smokes

The pure fake-adapter smoke passed with local blocked while semantic was already
running, one provider call, one local result, one semantic result, overlap metric
true, and zero OneBot/send/persistence calls.

A second smoke used an invented in-memory image, the installed local OCR engine,
and the current production semantic provider:

- direct local result: 776 ms;
- local result included: true;
- semantic total: 6,257 ms;
- provider wrapper calls: one;
- semantic status: `ok`;
- overlap metric: true;
- OneBot/send/persistence calls: zero.

This proves the configured real provider and local engine can execute the
deployed ordering. It is one invented call and not a population latency estimate.
No image, OCR/provider text, prompt, model/provider identity, endpoint, credential,
URL, hash, or private identifier is retained.

## Deployment and Rollback

The gitignored production configuration explicitly enables the Phase-10 flag.
After restart, the service is active and healthy with zero restart-loop count;
admin reports both configured and effective-active overlap booleans true.
Phase-9 background local context remains active independently.

Operational rollback is to set
`OCR_DIRECT_SEMANTIC_OVERLAP_ENABLED=false` and restart. Source rollback reverts
`b74df780852828ea1f59558cf27d650fe4bbd3ff`. The Phase-10 freeze and earlier
Phase-7/8 negative evidence remain.

## Bug Analysis: Completion Equality Did Not Prove Concurrency

### 1. Root Cause Category

- **Category D — Test coverage gap:** Phase 4 proved provider count, final
  continuation and prompt inclusion, but had no barrier assertion for provider
  start time.
- **Category E — Implicit assumption:** “semantic continues exactly once” was
  treated as if it meant “semantic runs concurrently”. The prior spec's correct
  example explicitly created semantic only after local completion.

### 2. Why the Earlier Design Missed It

1. Final outputs and exactly-once counts were correct, hiding the serialized
   399 ms local stage.
2. Prompt latency was the Phase-4 primary metric, so later semantic completion
   age was not decomposed into local plus provider ordering.
3. Starting a task earlier introduces ownership/cancellation obligations; without
   an explicit transfer model, the simpler serial implementation looked safer.

### 3. Prevention Mechanisms

| Priority | Mechanism | Specific action | Status |
|---|---|---|---|
| P0 | Timing tests | O0/O1 barrier tests assert provider start while local is blocked | Done |
| P0 | Ownership | Pre-transfer tasks are tracked, cancelled and awaited on every exceptional exit | Done |
| P0 | Regression | Treatment-mode prompt and capacity-single-flight tests prove unchanged behavior | Done |
| P1 | Observability | Fixed overlap boolean in stats/metrics and configured/active admin fields | Done |
| P1 | Spec | Direct progressive contract and correct example now create semantic before local | Done |
| P1 | Guide | Cross-layer checklist requires start-order and ownership-transfer checks | Done |

### 4. Systematic Expansion

Any pipeline described as parallel/progressive must distinguish task creation,
actual start, fast-path return, and total completion. Equality of final results,
call counts, and eventual continuation is insufficient evidence of overlap.
Starting work before an await also requires an explicit owner until transfer.

### 5. Knowledge Capture

Backend error handling, directory ownership, logging metrics, README, example
configuration, tests, and the cross-layer guide were updated in the
implementation checkpoint. No template mirror exists in this repository.

## Result, Limitations, and Next Gate

The frozen Phase-10 gate passes and O1 is deployed. It removes one local-OCR
duration from direct semantic completion without changing direct result latency
in the controlled ablation, and the real-provider invented smoke completed with
one successful semantic call.

No live-population claim is made: production overlap counters are initially
empty after restart, the real-provider smoke has one sample, and provider queue
contention can reduce the realized gain. Phase 9 also still needs real image
coverage.

This is another material OCR checkpoint. Pause new variable introduction for
review. A future phase must use a new standalone record, retain O0/O1 evidence,
and may not combine semantic suppression, payload changes, or another timing
variable.

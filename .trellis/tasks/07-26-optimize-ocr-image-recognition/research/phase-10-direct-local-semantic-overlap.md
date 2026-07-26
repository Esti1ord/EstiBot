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

## Stop Rule and Next Gate

Do not deploy if O1 duplicates provider calls, changes direct prompt latency/
content, leaks a task on cancellation, alters fallback/cache behavior, or exposes
content. After a passing checkpoint, pause for review before selecting another
single variable.

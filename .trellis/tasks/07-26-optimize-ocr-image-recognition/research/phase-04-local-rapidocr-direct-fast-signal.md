# Phase 04: Local RapidOCR Direct Fast Signal

## Phase Goal

Make visible text from the first direct-route image available inside the existing
1.2-second prompt wait, while preserving the configured semantic-VLM request as
a later context continuation.

## Hypothesis

A startup-prewarmed RapidOCR engine, fed only the bounded Phase-3 prepared image
and configured with a detector long-side cap, can usually return useful
screenshot text in a few hundred milliseconds. Direct image-context inclusion
should improve above the current zero-of-four baseline without increasing the
direct wait or changing semantic dispatch policy.

## Scope and Experimental Variable

The sole variable group is a local visible-text fast signal for direct replies.

Changed:

- focused optional RapidOCR owner with fixed config and errors;
- fail-open startup prewarm;
- independent local-OCR scheduler capacity;
- local OCR on at most the first ordered direct image;
- progressive completion: local text may finish the direct task while semantic
  recognition continues once and may enrich context later;
- aggregate local latency, availability, usable-result, and inclusion metrics.

Held constant:

- download and Phase-3 normalization/content-cache policies;
- semantic provider, fallback, prompt, deadline, parser, and configured dispatch;
- direct prompt wait remains 1200 ms;
- final prompt wording, text model, reply style, participation, and social action;
- file-ID resolution, tiling, multi-crop, and semantic intent routing.

This splits the Phase-0 combined local-OCR and dispatch-avoidance concept into two
identifiable experiments. Phase 4 adds the local signal only.

## Baseline

| Observation | Baseline |
|---|---:|
| Direct OCR prompt wait | 1200 ms |
| Sampled direct inclusions | 0 / 4 |
| Typical image download | below 1 second |
| Controlled semantic provider call | 3836 ms |
| Source-content reuse | 1 ms |

Semantic recognition is bounded and cacheable after Phase 3, but an uncached
semantic result remains too slow for the triggering reply.

## Local Dependency Evidence

The deployed environment contains rapidocr-onnxruntime 1.2.3, onnxruntime
1.27.0, opencv-python 4.13.0.92, and Pillow 12.2.0. Package model files are local,
so the selected path needs no model download.

Version 1.2.3 raises KeyError when detector parameters are overridden without
det_model_path=None. The adapter must own the exact constructor shape and never
forward arbitrary environment mappings into the third-party constructor.

## Synthetic Configuration Probe

All inputs were invented in memory and no OCR text is retained here.

| Configuration | Short image calls | 1600x1200 calls | Expected tokens |
|---|---:|---:|---:|
| Package default | 560 / 412 ms | 1308 / 913 ms | complete |
| max-side 1280, classifier off | 156 / 149 ms | 924 / 669 ms | complete |
| max-side 1280, classifier on | 171 / 200 ms | 1010 / 738 ms | complete |

All detector limits from 896 through 1280 retained 18/18 expected tokens. The
1024 limit was the most stable useful point at 591 / 565 / 514 ms. An invented
1080x2400 screenshot retained 30/30 tokens at 541 / 528 ms; package defaults took
2010 / 1490 ms.

Import was about 222 ms, engine construction 214 ms, tiny blank warmup 4 ms, and
post-warm short calls 106 / 122 / 104 ms. One engine moved maximum RSS from
about 70 MiB to 126 MiB and threads from 31 to 45. A second engine increased
resource use and two concurrent long calls took about 1315 ms.

Selected default: one engine, startup prewarm, classifier disabled, detector
max-side 1024, and local OCR on the first ordered direct image only.

## Selected Design

### Focused local owner

Create qq_hermes_bridge/local_ocr.py. It owns optional lazy import, exact
version-compatible constructor parameters, one engine and synchronous lock,
prewarm state, strict config normalization, typed output reconstruction,
confidence/line/text bounds, and fixed failures.

It imports no runtime, cache, prompt, group, archive, outbound, search, or
semantic-provider owner. Text and bytes are hidden from repr.

### Runtime flow

1. Reuse a successful semantic reference/content cache result if present.
2. Otherwise run the existing bounded fetch and preprocessing once.
3. Run local OCR through independent local admission.
4. Return usable local text to the direct task.
5. Continue the unchanged semantic provider once with the same prepared image.
6. Store semantic caches and update recent context if message identity remains.

Only the first ordered direct image enters local OCR in Phase 4. Other images
keep the existing semantic path. Local unavailable, failure, or empty output
uses the existing no-image-context direct fallback while semantic work continues.
There is no local-to-cloud retry loop or extra semantic attempt.

### Configuration

| Key | Default |
|---|---:|
| OCR_LOCAL_ENABLED | true |
| OCR_LOCAL_PREWARM | true |
| OCR_LOCAL_MAX_CONCURRENT_TASKS | 1 |
| OCR_LOCAL_MAX_IMAGES_DIRECT | 1 |
| OCR_LOCAL_DET_MAX_SIDE | 1024 |
| OCR_LOCAL_USE_ANGLE_CLS | false |
| OCR_LOCAL_MIN_CONFIDENCE | 0.50 |
| OCR_LOCAL_MAX_LINES | 64 |
| OCR_LOCAL_MAX_RESULT_CHARS | 800 |
| OCR_MAX_PENDING_SEMANTIC_TASKS | 16 |

Local result characters are also capped by the global OCR result limit.

### Result policy

Accept exact prepared bytes and bounded built-in line records only. Confidence
must be finite. Normalize whitespace/control characters, filter low confidence,
retain detector order, and cap lines and characters. Return text through the
existing MediaRecognition contract with a fixed local label and no invented
description.

A later semantic result may replace local-only recent context but never changes
an already-sent reply.

### Scheduling and lifecycle

OCRScheduler gains independent local capacity. The synchronous engine runs only
in a worker thread after admission. One engine and one slot prevent concurrent
third-party state mutation.

Startup prewarm uses asyncio.to_thread and fails open. Admin distinguishes
enabled, dependency available, and prewarmed.

Semantic continuations use an independent bounded task set. At capacity, runtime
falls back to the existing direct semantic path instead of dropping a call.

## Observability

Allowed fields are route, fixed status/error, duration, queue wait, line-count/
result-length/confidence buckets, prewarmed boolean, inclusion source
local/semantic_cache/none, and continuation status.

Forbidden fields include OCR text, boxes, per-line confidence, image bytes/hash/
reference, exact dimensions, URLs/file IDs, prompt/model output, endpoint,
credential identity/value, and private identifiers.

## Privacy and Safety

- Local inference receives only the bounded prepared image.
- It performs no network request or model download.
- Bytes and text remain in memory and use existing non-persistent OCR context.
- One engine and one admitted call bound CPU/thread pressure.
- Global, local, and semantic switches remain separate rollback controls.

## Tests and Gates

1. Config clamps invalid and non-finite values.
2. Missing dependency and constructor/call failures map to fixed errors.
3. Output shape, confidence, line, whitespace, and character bounds are enforced.
4. Engine construction is lazy, exact, single-owner, and prewarm idempotent.
5. Local scheduler capacity is independent.
6. Slow semantic work does not prevent local text entering the 1200-ms wait.
7. Semantic dispatch remains exactly one after local success.
8. Semantic completion may update context later without changing the sent reply.
9. Local unavailable/empty/error preserves fallback and semantic continuation.
10. Only the first ordered direct image runs local OCR.
11. Stats, metrics, and admin contain only declared aggregates.
12. Installed-engine synthetic integration proves bounded invented-token recovery.
13. Controlled runtime smoke uses no OneBot, archive, or QQ send.

## Rollback

- OCR_LOCAL_ENABLED=false returns direct recognition to Phase 3.
- OCR_LOCAL_PREWARM=false retains lazy local inference.
- Revert the Phase-4 implementation commit while retaining Phases 1-3.

## Results

Implementation completed with the selected single-engine design. The local owner
is optional and lazy, scheduler admission is independent, direct progressive work
uses the first ordered image only, and semantic recognition continues once on the
same prepared bytes or joins an existing content single-flight.

Verification results:

- local owner installed-engine and unit tests: 10 passed;
- Phase-4 local/scheduler/OCR target set before observability: 71 passed;
- OCR plus runtime-stats/metrics/admin target set: 162 passed;
- affected media/model/config/admin regression: 231 passed;
- full repository suite: 2893 passed, one skipped, and the same 18 unrelated
  language-mechanics/repository-state failures;
- all bridge/package modules compiled and `git diff --check` passed.

The installed dependency versions were RapidOCR 1.2.3, ONNX Runtime 1.27.0, and
Pillow 12.2.0. Production startup prewarm completed with fixed status `ok` in
414 ms. The service remained active with zero restarts, health returned success,
the no-send main-model endpoint returned online, and safe admin state reported
local dependency available, initialized, and prewarmed.

A controlled invented in-memory image smoke replaced download and semantic
transport and invoked no OneBot, archive, QQ send, or context persistence. Local
text was available after 132 ms, inside the unchanged 1200-ms wait. The semantic
task was still pending at direct return, dispatched exactly once, later completed
successfully, and released its capacity reservation. Only aggregate smoke fields
were emitted.

Content-safety tests injected text, hash, reference, endpoint, provider, message,
group, and other private sentinels. Runtime stats, Prometheus, and admin retained
only the declared fixed enums, buckets, booleans, limits, and bounded counts.

## Root-Cause Review

The latency cause was architectural rather than a slow downloader: the direct path
previously had only semantic image understanding, whose multi-second provider call
could not finish inside the 1200-ms prompt wait. Phase 3 bounded and cached that
work but did not create a fast visible-text signal.

Two implementation hazards were found and prevented during review:

1. The initial environment key name differed from the research contract. The code,
   tests, example, deployment config, and admin state now use the single canonical
   `OCR_LOCAL_MAX_CONCURRENT_TASKS` key.
2. The first continuation-cap check counted only workers registered after local OCR.
   Concurrent direct tasks could therefore all pass the check before registration.
   Runtime now reserves capacity synchronously before the first local await, then
   releases it or transfers it to the context-update worker. A burst regression
   proves a limit of one cannot be crossed; content single-flight still preserves
   one semantic provider dispatch.

The reusable prevention rule is recorded in backend error-handling, logging, module
ownership, and cross-layer specs: capacity gates must reserve before asynchronous
work, not infer admission from workers registered later.

## Known Limitations

- The deployed evidence covers startup readiness and a controlled invented-image
  smoke, not a live QQ image send or a representative multi-day inclusion rate.
- RapidOCR supplies visible text only; scene, meme, object, and tone understanding
  still depends on the semantic provider.
- Phase 4 deliberately does not suppress semantic dispatch.
- Late semantic context remains identity-bound but does not yet add the later-phase
  conversation-relevance policy described in the PRD.
- One local result within the synthetic budget does not establish P50/P90 under
  live workload; production aggregates must be observed before the next gate.

## Commit / Rollback Point

Implementation commit: `edb56195b47d29e76abbac4d7e58c1c23430c9be`.

Operational rollback is `OCR_LOCAL_ENABLED=false`, which restores the committed
Phase-3 path without changing semantic provider policy. Code rollback may revert
that implementation commit while retaining the Phase-1 through Phase-3 commits.

## Next-Phase Gate

Do not suppress semantic dispatch in Phase 4. A later policy experiment requires
measured local usable-result and direct-inclusion rates, non-text false-negative
fixtures, separate rollback, and no simultaneous prompt or language change.

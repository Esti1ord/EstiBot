# Phase 00: OCR Latency Baseline and Architecture Selection

## Phase Goal

Identify why image recognition is slow and rarely available to direct replies,
then select an architecture that improves reply usefulness without mixing
participation decisions, image-language prompting, and transport changes in one
experiment.

## Hypothesis

The dominant failure is not image download or provider correctness. It is the
combination of incorrect timeout semantics, a provider whose latency is far
outside the direct-reply budget, shared capacity between slow and urgent work,
and no local fast path. A progressive local-OCR plus bounded semantic-VLM design
should address these distinct latency classes.

## Scope

This phase is read-only diagnosis and architecture selection. It does not alter
runtime behavior, live configuration, prompts, or outbound messages.

## Baseline and Evidence

Anonymous runtime statistics since 2026-07-24 show:

| Stage | Observation |
|---|---:|
| Image download P50 | about 475 ms |
| Image download P90 | about 818 ms |
| Provider P50 | about 8.7 s |
| Provider P90 | about 280.1 s |
| Provider maximum | about 417.5 s |
| Provider eventual success | 103 / 105 |
| Direct wait budget | 1.2 s |

For the 2026-07-26 sample:

| Metric | Observation |
|---|---:|
| Provider eventual success | 17 / 17 |
| Provider P50 | about 278.1 s |
| Provider P90 | about 285.4 s |
| Direct wait completion | 0 / 4 |

The provider is frequently "eventually successful" but operationally
unavailable to direct replies. The route continues without image context after
1.2 seconds, while the recognition task may finish several minutes later.

## Root-Cause Analysis

### 1. Phase timeout mistaken for a total deadline

The vision provider uses a synchronous HTTPX client with a scalar timeout. That
value bounds individual network phases, not the total wall-clock request. A
server may continue producing enough activity to avoid a phase timeout while
the complete call exceeds the configured value. The deployed value is 180
seconds, and observed calls still reached 278-417 seconds.

### 2. Direct route and provider latency are incompatible

The direct route waits 1.2 seconds. Even the historical provider median is well
above that budget, and the current-day median is over four minutes. Increasing
the direct wait to match the provider would make the chatbot unusable; leaving
it unchanged means semantic recognition almost never informs the triggering
reply.

### 3. Fallback shares the failure domain

Primary and fallback use the same normalized endpoint, provider kind, and
credential identity, differing only by model. A transport timeout is therefore
not isolated by switching models. Retrying can consume a second full timeout
without improving transport availability.

### 4. Scheduling allows starvation

One semaphore surrounds both download and provider work. With a small
concurrency limit, slow provider calls retain every slot for minutes. There is
no direct-route priority, reserved direct capacity, bounded pending queue,
queue-age deadline, or stale context-work eviction.

### 5. Full source image is uploaded

The pipeline accepts images up to several MiB and embeds complete bytes as
base64. It does not resize, normalize, select animated frames, tile long
screenshots, or limit decoded pixels. Base64 adds roughly one-third payload
overhead. This increases upload time, provider work, and memory pressure.

### 6. Cache identity is reference-based

The cache key uses URL/file-reference data. Temporary URLs for identical image
bytes miss the cache. In the inspected window there was one cache hit, four
inflight joins, and 107 misses, so caching currently provides little relief.

### 7. OCR and semantic vision are one operation

Visible text extraction, scene description, meme interpretation, and chat
screenshot summarization all use the same cloud request. These jobs have
different latency, quality, privacy, and routing requirements.

### 8. Media resolution is incomplete

The fetcher requires an image URL already present in the segment. File-ID-only
images are skipped, and redirects are rejected rather than safely resolved
through the OneBot adapter.

## Alternatives Considered

### A. Cloud VLM only, with correct deadlines

**Method:** Keep one provider path; repair total deadlines, scheduling, image
preprocessing, cache identity, and fallback behavior.

**Advantages:** Smallest conceptual change; retains broad semantic capability.

**Limitations:** A provider whose median is far above the direct budget still
cannot reliably inform direct replies. This prevents pathological multi-minute
tasks but does not create a fast useful signal.

### B. Local OCR plus bounded cloud VLM (selected)

**Method:** Run local text extraction after safe preprocessing, then invoke a
semantic VLM only for requests requiring scene/meme/context understanding. Use
progressive results and route budgets.

**Advantages:** Best match for screenshot-heavy group chat; local text can fit
the direct budget; semantic capability is retained; avoids many cloud calls;
improves privacy for text-only images.

**Limitations:** Requires preprocessing, routing, structured result merging,
and local OCR quality measurement.

### C. Fully local image understanding

**Method:** Replace both OCR and semantic VLM with local models.

**Advantages:** Strongest privacy and predictable external-network behavior.

**Limitations:** Requires a much larger local vision-language model for scene
and meme understanding, with uncertain hardware latency and deployment cost.
It is disproportionate to the immediate direct-reply problem.

## Selected Design

Use alternative B as a multi-phase progressive pipeline:

1. Correct cloud-provider total deadlines and same-transport fallback behavior.
2. Separate fetch/provider capacity and add route priority and stale-work
   deadlines.
3. Normalize images and cache by downloaded content hash.
4. Add local RapidOCR as the direct fast path and dispatch semantic VLM by
   image/user intent.
5. Add OneBot file-ID resolution under constrained fetch policy.
6. Add structured quality metrics and controlled online validation.

The ordering deliberately makes failure bounded before adding new recognition
behavior. Each implementation phase changes one identifiable variable group.

## Experimental Conditions and Gates

### Phase 1 variable: transport deadline semantics

- **Baseline:** scalar HTTPX phase timeout; same-transport fallback may run.
- **Treatment:** cancellable total deadline; timeout suppresses same-transport
  fallback.
- **Invariant:** same image prompt, provider models, reply language, route wait,
  and participation decisions.
- **Gate:** deterministic stall test cancels within budget; independent
  fallback still works; no multi-minute provider task under the configured
  deadline.

### Phase 2 variable: scheduling policy

- **Baseline:** one shared semaphore and unbounded wait age.
- **Treatment:** separate stages, direct priority/reserved capacity, bounded
  queue, deadline from enqueue time, stale context drop.
- **Gate:** direct synthetic work begins within its queue budget while context
  work is saturated; no unbounded pending growth.

### Phase 3 variable: image normalization/cache identity

- **Baseline:** full original bytes and reference-key cache.
- **Treatment:** bounded normalized representation and content-hash cache.
- **Gate:** equivalent temporary URLs join the content cache; upload bytes and
  provider latency decrease without unacceptable fixture-quality regression.

### Phase 4 variable: local OCR routing

- **Baseline:** cloud VLM is the only recognition source.
- **Treatment:** local RapidOCR first; semantic VLM dispatched only when needed.
- **Gate:** direct inclusion materially exceeds baseline while reply latency
  stays within budget; VLM dispatch avoidance and local usable-result rates are
  reported.

## Privacy, Safety, and Observability

- Do not store source images or model payloads in research artifacts.
- Do not record raw chat content, OCR text, prompts, provider responses, URLs,
  file IDs, credentials, or private identifiers.
- Record only fixed error classes, route labels, phases, booleans, durations,
  counts, coarse size/type/dimension buckets, and opaque non-reversible hashes
  where deduplication requires them.
- Bound input bytes and decoded pixels before local or remote model use.
- Treat late results as discardable unless message relevance is explicitly
  proven.

## Rollback Boundaries

- Global OCR enable and route switches remain immediate rollback controls.
- Phase 1 can revert to the previous provider implementation and timeout value.
- Later local OCR can be independently disabled while retaining bounded VLM.
- Scheduler, normalization, local OCR, and file-ID resolution should land as
  separate commits/experiments.

## Tests and Reproduction

Baseline was derived from source inspection and anonymous
`logs/runtime_stats.jsonl` events for fetch, provider, cache, route, and direct
wait stages. No raw chat content was read into this document.

Planned Phase 1 verification:

```bash
python -m pytest tests/test_vision_module.py tests/test_bridge_ocr.py -q
python -m pytest tests -q
python -m py_compile bridge.py qq_hermes_bridge/*.py
git diff --check
```

## Known Limitations

- Current baseline measures latency and availability, not OCR semantic quality.
- Local OCR quality on real screenshots has not yet been evaluated.
- Provider-side causes of the current multi-minute latency are opaque; the
  architecture must remain safe even when that external cause persists.
- Direct inclusion cannot materially improve from deadline repair alone; it is
  a prerequisite, not the final latency solution.

## Commit / Rollback Point

Phase 1 bounded-provider work commit: `a44cc5eb40d9e9d8091e1beb590b3dae53198597`. Revert this commit to
restore the prior provider transport/fallback behavior, then restore the prior
deployment-only timeout value if an operational rollback is required.

## Follow-up Gate

Begin Phase 1 implementation only after the PRD preserves the single-variable
scope: transport deadline and failure-domain-aware timeout fallback, with no
prompt, language, participation, preprocessing, or local-OCR changes.

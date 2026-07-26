# Phase 20: Direct Local Fast-Path Inclusion Shadow Gate

## Phase Goal

Measure, on post-Phase-19 real direct image prompts, whether the existing
1200 ms local/cache fast-path wait already captures a useful image signal often
enough, or whether projecting one fixed additional 400 ms would materially
improve capture without an excessive visible delay. This phase is Shadow only:
the production wait, prompt, context, generation and send result remain exact.

The experiment changes one identifiable variable in projection only:

- C0: current `OCR_DIRECT_PROMPT_WAIT_MS=1200`;
- C1: the same already-running direct OCR task projected through 1600 ms total,
  with no new fetch, preprocessing, local OCR, semantic call or retry.

## Goal Alignment and Evidence Gap

The active goal is faster and more reliable OCR/image understanding. Phase 19
improved clean rotated local text recall and deployed the existing angle
classifier, but it did not establish a representative real direct-prompt
inclusion rate.

The current sanitized runtime evidence is insufficient for a wait decision:

- the current process has only the startup/prewarm local record and no real
  direct image prompt wait after the Phase-19 rollout;
- the historical `1/5` completed-versus-timeout direct wait sample crosses older
  runtime versions and the former 180-second semantic provider configuration;
- recent stage evidence suggests fetch and direct local OCR individually often
  complete in a few hundred milliseconds, but existing aggregate stats cannot
  pair those stages to the same prompt wait across restarts;
- file-ID-only and multiple-image cases are not the dominant observed failure:
  recent route evidence is overwhelmingly one-image and fetch failures are a
  small background-only minority;
- Phase 18 remains a separate semantic-visual question: it has no eligible real
  direct candidates and cannot justify changing the local fast-path wait.

The nearest unresolved behavior requirement is therefore the PRD architecture
gate requiring a measured direct OCR inclusion rate. Adding a bounded paired
Shadow is necessary before any visible wait change can be causally evaluated.

## Runtime Shadow Design

Add a default-off `OCR_DIRECT_LOCAL_INCLUSION_SHADOW_ENABLED` switch. Effective
active state requires:

- the new switch true;
- local OCR enabled;
- direct prompt OCR inclusion enabled;
- the exact control wait equal to 1200 ms.

When an actual direct intent reaches `wait_direct_ocr_task()` with an existing
OCR task, the Shadow records one content-safe candidate immediately before the
unchanged wait. The unchanged wait then records one prompt outcome:

- `completed`: the control finished; record only included boolean and fixed
  `local|semantic_cache|none|unknown` source;
- `timeout`: the control returns exactly as before and the Shadow attaches one
  fail-open completion observer to the already-running task;
- `error`: record a fixed bounded outcome without exception text.

For a timeout only, the completion observer records whether the unchanged task
later produced a usable local/cache signal, its total elapsed duration measured
from prompt-wait start, and whether that exact completion would have landed by
1600 ms. It never reads or emits OCR text, media references or provider output.

The lifecycle stat is `ocr_direct_local_inclusion_shadow` with fixed stages
`candidate|prompt_outcome|late_completion|error`. Runtime retains no per-event
record or identifier and exposes no return value into prompt construction.

## Frozen Cross-Restart Evaluator

Implement a standard-library offline evaluator over the existing sanitized
runtime-stat JSONL using the shared safe snapshot owner. It consumes only
`bridge_start` and the new Phase-20 stat and emits aggregate counts, elapsed
duration, rates, Wilson values, latency summaries and booleans.

Anonymous pairing is checked inside every process boundary and at evaluator end:

- each candidate must receive exactly one prompt outcome;
- each timeout must receive exactly one late completion or fixed observer error;
- a restart or evaluator end with pending work fails pairing;
- an outcome/completion without pending ownership fails pairing.

Candidate ordering is not used to infer identity; only bounded lifecycle counts
are retained.

## Frozen Decision Gate

Evidence maturity requires:

- at least 30 valid direct candidates;
- elapsed candidate span at least 604800 seconds;
- zero malformed target records, observer errors and anonymous pairing loss.

C0 capture is a prompt outcome that completed with a usable local or semantic-
cache signal inside the unchanged wait. C1 adds only timed-out tasks whose same
usable local/cache result completed after 1200 ms and at or before 1600 ms.

The mature evaluator decisions are:

1. `control_adequate`: C0 capture rate is at least 0.80. Keep 1200 ms; C1 is not
   authorized regardless of projected captures.
2. `treatment_gate_passed`: C0 is below 0.80 and all of the following hold:
   - C1 capture rate is at least 0.80;
   - C1 improves absolute capture by at least 0.15;
   - C1 has at least five treatment-only captures;
   - the two-sided 95 percent Wilson lower bound for C1 capture is at least 0.65;
   - treatment-only additional-wait median is at most 250 ms;
   - treatment-only additional-wait P90 is at most 400 ms;
   - every treatment-only source is local or semantic cache.
3. `gate_failed`: evidence is mature, C0 is inadequate and C1 misses any gate.

Before maturity the result is `insufficient_evidence`. Only
`treatment_gate_passed` may authorize a separately frozen, default-off actual
1600 ms wait experiment. The evaluator cannot set or return a runtime wait.

## Privacy, Safety and Rollback

- No chat text, OCR text, image bytes/hash/reference, URL, group/user/message ID,
  interaction ID, prompt, semantic output, provider/model/endpoint/credential,
  exact timestamp, PID, task identity, exception text or private path is emitted.
- Exact timestamps are parsed transiently only to calculate elapsed seconds and
  are discarded from output.
- Observer and stat failures are fail-open; the original wait result, task
  ownership, context update, generation and send continue unchanged.
- The Shadow creates no task, fetch, OCR, provider call, retry, cache entry,
  context mutation or persistence action.
- Rollback sets `OCR_DIRECT_LOCAL_INCLUSION_SHADOW_ENABLED=false` and restarts
  the same service. The production wait remains 1200 ms throughout this phase.

## Implementation Boundary and Tests

Use a focused pure evaluator module under `qq_hermes_bridge/`; runtime owns only
the default-off wiring and fail-open task callback. Reuse
`runtime_stat_snapshot.py` for file safety and the existing runtime-stat enum
sanitizer for every fixed field.

Tests must cover:

- disabled/control-drift inertness and exact active prerequisites;
- completed, timeout, late local/cache capture, late none/error/cancel and exact
  1200/1600 boundaries;
- unchanged wait duration, return object, prompt/context/send behavior and task
  ownership under observer exceptions;
- exact candidate/outcome/late-completion counts across concurrency and restart;
- sample/span, C0-adequate, C1 improvement, treatment-only count, Wilson,
  median/P90, error, malformed and pairing gates;
- hostile JSONL/file safety, fixed CLI exits and aggregate output privacy;
- zero runtime/provider/media/prompt/model/network/OneBot/send/archive/storage
  import or action from the evaluator.

## Stop Rule and Next Gate

Freeze and commit this document before implementation. Deploy only the no-effect
Shadow after focused/adjacent tests, controlled no-send smoke, health and rollback
pass. Retain the initial insufficient result without synthesizing traffic or
weakening gates. Do not change the actual direct wait in this phase.

Protocol commit: unavailable before protocol freeze.

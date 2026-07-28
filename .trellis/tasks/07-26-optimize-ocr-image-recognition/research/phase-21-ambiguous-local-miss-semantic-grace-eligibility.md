# Phase 21: Ambiguous Local-Miss Semantic-Grace Eligibility Expansion

## Phase Goal

Measure whether the exact six-second semantic grace frozen in Phase 18 should
remain limited to explicit visual questions or also cover direct single-image
requests classified as ambiguous after the local/cache fast path has no usable
signal. This phase is evaluator-only and no-effect: production still waits 1200
ms for the existing local/cache task and never waits for this projected semantic
grace.

## Evidence Gap and Goal Alignment

The first real Phase-20 candidate completed its full local/cache task well inside
the 1200 ms control but returned `none`; the local stage itself completed below
100 ms with fixed `empty/no_text`. The separately running semantic continuation
later succeeded in the `5-10s` latency band. The request was classified with the
fixed `ambiguous/not_local` enums, so Phase 18 excluded it even though its failure
mode was exactly “fast path has no useful image signal, semantic result arrives
later.”

One observation is not a rate estimate and cannot justify a visible wait. It is
enough to identify a missing measurement stratum. Phase 21 fills only that
measurement gap without weakening Phase 18 or Phase 20.

## Baseline, Arms and Single Variable

- G0 control: the exact Phase-18 policy, where only `request_class=visual` may
  enter the six-second projected semantic-grace population.
- G1 treatment: the same policy and the same six-second grace, plus a separate
  treatment-only `request_class=ambiguous` local-miss stratum.

The only changed variable is projected eligibility. These remain byte- and
behavior-identical:

- source `ocr_semantic_skip_shadow` candidate/completion records;
- existing semantic task, provider/model/endpoint/credential and dispatch count;
- local OCR, cache, fetch, preprocessing, scheduler and direct overlap;
- 6000 ms projected grace and its duration owner;
- capture, semantic-success, Wilson, median-wait, sample and span thresholds;
- production 1200 ms wait, prompt, context, generation and send result;
- privacy, file safety, anonymous pairing and CLI error behavior.

Visual reference results and ambiguous treatment-only results must be reported
separately. Visual records cannot satisfy, dilute or hide the ambiguous gate.

## Frozen Treatment Eligibility

An ambiguous completion is treatment-eligible only when all fields are valid and:

- `status=completed`;
- `request_class=ambiguous`;
- `decision=keep_semantic`;
- `reason` is one of `ambiguous_request`, `not_local`, `local_unusable`,
  `local_too_short`, or `local_low_confidence`;
- semantic cache and multiple-image reasons are absent;
- a bounded continuation `duration_ms` is present.

Text-only, background, explicit visual, semantic-cache and multiple-image
completions are controls or exclusions. They never enter treatment numerators.

For each treatment completion:

- projected wait is `min(duration_ms, 6000)`;
- capture succeeds only when `semantic_status=ok` and `duration_ms <= 6000`;
- semantic success is `semantic_status=ok` at any valid duration;
- a completion above 6000 ms is a projected timeout;
- `empty|error|cancelled|unavailable` is a semantic failure.

## Frozen Gate

The ambiguous treatment can pass only with:

- at least 30 eligible ambiguous completions;
- at least 604800 seconds between first and last eligible ambiguous completion;
- capture rate at least 0.80;
- two-sided 95 percent Wilson lower bound at least 0.65 using the exact Phase-18
  constant;
- semantic success rate at least 0.95;
- projected median wait at most 5000 ms;
- zero malformed target records, owner errors and anonymous candidate/completion
  pairing loss;
- zero non-ambiguous records counted as treatment outcomes.

Before evidence maturity the status is `insufficient_evidence`. Mature evidence
that misses any quality or latency conjunct is `gate_failed`. Only `passed` may
authorize a new standalone default-off actual-grace experiment for this exact
ambiguous/local-miss stratum. The evaluator cannot return a runtime decision.

## Implementation Boundary and Reuse

Add a focused standard-library Phase-21 evaluator. Reuse one canonical fixed
target-record validator and cross-restart pairing implementation from the
Phase-18 family; do not copy a second divergent parser. Mechanical extraction or
reuse must preserve Phase-18 public constants, API, CLI exits, result schema and
aggregate behavior exactly.

No runtime flag, callback, stat, metric, admin field, environment key or service
restart belongs to Phase 21. The existing deployed direct semantic Shadow already
owns the required sanitized lifecycle.

## Privacy, Safety and Rollback

Output may contain only fixed schema/status values, thresholds, counts, elapsed
duration, aggregate rates, Wilson values, projected wait aggregates and booleans.
It must not emit paths, exact timestamps, chat/OCR/semantic content, request text,
IDs, hashes, prompt, model/provider/endpoint/credential identity, exception text
or individual records.

Input remains a bounded, read-only regular-file snapshot through the shared safe
snapshot owner. Malformed target evidence, owner errors, restart interruption or
unbalanced lifecycle records fail closed. Unrelated hostile records cannot echo.

Rollback reverts only the Phase-21 evaluator implementation commit. No deployment
or configuration rollback is required because production code and configuration
do not change.

## Tests and Verification Plan

Tests must cover:

- exact ambiguous eligibility and every allowed/excluded reason;
- visual reference isolation and zero cross-stratum dilution;
- 6000/6001 ms boundary, raw/Wilson capture, semantic success and median wait;
- 30-sample and seven-day boundaries;
- semantic failure, owner error, restart interruption, unmatched completion and
  pending candidate handling;
- hostile JSONL, malformed policy combinations, file/link/size/UTF-8 safety and
  fixed content-free CLI errors;
- Phase-18 public/API/CLI/result regression;
- zero runtime/provider/media/prompt/model/network/OneBot/archive/context/send
  import or action.

After implementation, run focused and adjacent OCR tests, Python compilation and
diff checks. Then execute the committed evaluator once against the existing
sanitized live snapshot. Retain `insufficient_evidence` or a negative gate without
changing thresholds or synthesizing traffic.

## Stop Rule and Next Gate

Commit this protocol before implementation. Do not change production wait or
deploy a new flag in this phase. After the committed-source evaluation and
research record are complete, pause new variables at the checkpoint. A visible
ambiguous semantic grace remains forbidden unless the exact frozen gate passes.

Protocol commit: `54f75daaf27875b997a9da163425ef95a84e80b0`.

## Implementation and Compatibility Result

Implementation commit: `b931f4e`.

The implementation adds one standard-library evaluator and no runtime flag,
callback, stat, metric, admin field or environment key. The Phase-18 accumulator
now accepts one optional callable eligibility predicate; default construction
still selects the exact visual predicate. Phase 21 streams every input line once
and feeds the same sanitized record to two instances of that canonical Phase-18
validator/pairing owner:

- the unchanged visual-reference predicate;
- the frozen ambiguous-treatment predicate.

Both arms therefore share target validation, policy-combination checks,
candidate/completion/error ownership, restart interruption and counter bounds.
Their eligible outcomes, span, capture, semantic success, Wilson and projected
wait are calculated separately. Only the ambiguous arm can authorize treatment.

A canonical aggregate-byte regression pins the unchanged Phase-18 default result.
The new evaluator imports no runtime, provider, media, prompt, model, network,
OneBot, outbound, archive, context, storage, threading or process-control owner.

## Verification Result

All pre-open checks were run after implementation:

- Phase-18 plus Phase-21 focused tests: 51 passed;
- Phase-17/18/20/21 gate adjacency: 77 passed;
- OCR bridge, media fetch, vision, configuration and all related gate adjacency:
  206 passed;
- every bridge/package Python module compiled;
- staged and working-tree whitespace checks passed.

A full repository run was attempted but the external command session terminated
with status 143 after reaching 38 percent. It had already encountered the known
unrelated repository-state/language-mechanics failures. This incomplete run is
retained and is not represented as a pass; the complete proportional OCR gate is
the 206-test result above.

## Committed-Source Live Evaluation

The evaluator opened the existing sanitized aggregate snapshot once from
implementation commit `b931f4e`. It read 512080 lines across 574 process-start
boundaries and found one balanced direct Shadow candidate/completion pair.

Global evidence health was clean:

- malformed input lines: 0;
- malformed target records: 0;
- Shadow owner errors: 0;
- anonymous pairing loss: 0.

Arm attribution was exact:

- visual-reference eligible completions: 0;
- ambiguous-treatment eligible completions: 1;
- excluded completions: 0.

The one ambiguous completion had semantic success but completed after the fixed
6000 ms grace boundary. Its capped projected wait was 6000 ms, capture was 0/1,
and the projected median-wait gate was false against the frozen 5000 ms ceiling.
The result is therefore `status=insufficient_evidence` with
`treatment_authorized=false`. Phase 18 independently remains zero-sample, and
Phase 20 independently remains one candidate with no 1200/1600 local/cache
capture. No sample is moved between those experiments.

The service remained active with successful main status, zero automatic restart
count and healthy endpoint response. No service restart, private configuration
mutation, model call, prompt/context change or send action was performed by this
phase.

## Interpretation, Rollback and Next Gate

Phase 21 successfully closes the measurement blind spot: the first observed
ambiguous/local-miss completion is now attributed without weakening Phase 18.
Its outcome is negative for the proposed six-second grace on that sample: the
semantic result eventually succeeded but was still too late for the frozen
capture and median-wait gates. One sample cannot estimate a rate, and it cannot
authorize a visible wait.

Production remains unchanged. Code rollback is the parent of implementation
commit `b931f4e`; the Phase-18 canonical-byte regression is the immediate
compatibility check. No operational rollback drill is applicable because no
service configuration or runtime behavior changed.

Keep collecting natural sanitized evidence. Do not synthesize traffic or lower
the gate. A visible ambiguous grace remains forbidden until at least 30 eligible
completions over seven days pass every frozen conjunct. The closest separate
future variable is local detector resolution for small-text coverage, but it
must be a new standalone phase and cannot be mixed with this grace eligibility
experiment.

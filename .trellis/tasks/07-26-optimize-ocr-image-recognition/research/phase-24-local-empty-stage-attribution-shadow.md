# Phase 24: Local OCR Empty-Stage Attribution Shadow

## Phase Goal

Identify which internal stage produces the remaining local OCR `no_text`
outcomes without changing accepted OCR text, local/provider call count, prompt
timing, context, participation, generation or sends.

This phase adds a default-off, content-free observation around the existing
RapidOCR score-filter boundary. It uses the same production inference call and
may authorize only one later invented-only experiment matched to the dominant
empty stage. It cannot authorize a runtime threshold, detector, recognizer or
preprocessing change.

## Evidence Gap and Goal Alignment

The mature Phase 20 gate found 45 captures in 48 direct candidates inside the
unchanged 1200 ms wait. Phase 22 rejected a larger detector side. Phase 23
showed that two tiles improved aggregate recall inside the latency budget but
failed the frozen family-breadth gate and is closed.

A content-safe aggregate audit of the existing `ocr_local_result` records found
360 background and 3 direct `status=empty,error_type=no_text` outcomes. The
current adapter collapses detector absence, recognizer absence, engine-level
confidence filtering and post-engine sanitization into the same fixed result.
Blindly changing confidence or preprocessing would therefore mix competing
hypotheses. Stage attribution is the nearest measurement gap.

## Alternatives and Decision

Three approaches were considered:

1. lower the production confidence threshold immediately;
2. run a second diagnostic OCR call after every miss;
3. observe the existing engine's filter boundary without changing its return.

The first approach lacks causal evidence and could admit false text. The second
would consume scarce local capacity and confound latency. This phase selects the
third approach: when explicitly enabled, wrap the installed engine's existing
`filter_boxes_rec_by_score` callable, count only fixed numeric candidate states,
invoke the original callable exactly once, and preserve its returned value.

## Frozen Variable and Runtime Boundary

The only treatment variable is whether empty-stage attribution is observable.

- Control: `OCR_LOCAL_EMPTY_STAGE_SHADOW_ENABLED=false`; current local OCR and
  current `ocr_local_result` records remain exact.
- Treatment: the flag is true and local OCR is enabled. The same engine call,
  model files, source bytes, detector side 1024, angle classification true,
  confidence 0.50, result limits and scheduler path execute once. A separate
  content-safe stat is emitted only for an empty result.

The observer flag is excluded from OCR cache identity because it cannot change
the accepted OCR result. Enabling or disabling it still requires rebuilding the
process-local engine through a normal service restart.

The runtime must not import vendor internals. `local_ocr.py` owns optional probe
attachment, fixed per-call counters and result-stage classification. A focused
`ocr_local_empty_shadow.py` owner validates and aggregates fixed events. Runtime
owns only environment wiring and sanitized stat emission.

## Fixed Stage Taxonomy

An empty result maps to exactly one fixed value:

- `detector_empty`: the engine returned empty before its score-filter boundary;
- `recognizer_empty`: the score-filter boundary ran but supplied no valid scored
  recognition candidate;
- `below_confidence`: valid scored candidates existed but none met the unchanged
  0.50 engine/output threshold;
- `sanitizer_empty`: the engine returned filtered lines but the existing bounded
  sanitizer accepted no visible text;
- `diagnostic_unavailable`: the vendor boundary was absent, incompatible or the
  observer failed; OCR behavior remains unchanged.

Non-empty, unavailable and error results do not emit an empty-stage sample.
No text, coordinates, score, image identity, group/user/message identity or
dependency path may enter the result, aggregate, runtime stat, metric or admin
surface.

## Fail-Open and Compatibility Rules

- Probe attachment is attempted only when the exact default-off flag is active.
- Missing or non-callable vendor boundaries keep the original engine untouched
  and classify later empty results as `diagnostic_unavailable`.
- The wrapper must call the original bound method exactly once with the original
  arguments and return its value unchanged.
- Counter parsing accepts only finite numeric scores and bounded collection
  lengths. Invalid diagnostic data marks the diagnostic unavailable; it never
  turns an otherwise valid OCR result into an error or empty result.
- Per-call diagnostic state is reset under the existing local engine lock before
  inference and is never shared across calls.
- Existing `LocalOCRResult.status`, text, error, line count, confidence,
  initialization and prewarm semantics remain unchanged. The new fixed stage
  fields must have backward-compatible defaults.

## Persistent Evidence and Evaluator

Emit a new `ocr_local_empty_stage_shadow` runtime stat with only:

- `route=direct|background|unknown`;
- `stage` from the fixed taxonomy;
- `diagnostic_available` boolean;
- `production_result_unchanged=true`.

The stat is separate from `ocr_local_result`; existing stat schemas and gates
must not change. A standard-library, read-only evaluator streams sanitized JSONL
through the existing bounded snapshot owner and reports only route/stage counts,
sample span, availability rate, Wilson lower bound, dominant stage and gate
booleans. It must never emit an input path or exact timestamp.

The evidence gate may select only a next invented-only experiment when all are
true:

- at least 30 valid background empty-stage samples;
- at least 604800 seconds between the first and last valid background sample;
- zero observer-error records and zero invalid target records;
- diagnostic availability rate at least 0.99;
- one actionable stage among `detector_empty`, `recognizer_empty`,
  `below_confidence` or `sanitizer_empty` has rate at least 0.70;
- that dominant stage's two-sided 95 percent Wilson lower bound is at least 0.50.

Direct samples are reported independently and cannot be diluted by background
traffic. Background dominance may authorize only the matching offline phase:

- detector empty -> one detector-input preprocessing variable;
- recognizer empty -> one recognizer-input/model variable;
- below confidence -> one confidence-floor precision/recall variable;
- sanitizer empty -> sanitizer contract repair analysis.

It never authorizes direct runtime rollout. Mixed or unavailable evidence selects
`none` and requires a new independently justified measurement.

## Tests and Deployment Gate

Tests must prove:

- the flag defaults false and active state requires local OCR;
- disabled mode leaves the engine object and result contract unchanged;
- supported probes call the original filter once and preserve returned boxes and
  recognition results byte-for-byte;
- each fixed stage is reachable with invented fake engines;
- incompatible or throwing probes fail open as `diagnostic_unavailable`;
- concurrent calls cannot leak counters across the existing engine lock;
- non-empty/error/unavailable results emit no empty-stage sample;
- runtime stat sanitization, aggregate, admin and metric output are content-free;
- the evaluator enforces schema, counts, span, availability, dominance, Wilson,
  path/timestamp privacy and fixed CLI exits;
- local OCR, OCR runtime, stats, metrics, admin and bridge regressions remain
  green.

After implementation and tests are committed, enable the private flag, restart
`qq-bot.service`, verify active/healthy state and confirm one invented local-only
smoke produces no prompt/context/send/network side effect. Natural production
traffic only supplies evidence; do not synthesize chat or replay private images.

## Privacy, Safety and Rollback

- Raw chat, image bytes/references, OCR text, coordinates and confidence values
  remain transient and are never logged or persisted.
- The observer performs no additional OCR, model, provider, network, storage,
  archive, prompt, context or outbound action.
- Any observer exception is swallowed after fixed error accounting and the exact
  OCR result continues unchanged.
- Immediate rollback is `OCR_LOCAL_EMPTY_STAGE_SHADOW_ENABLED=false` plus service
  restart. The code default is false.

## Known Limitations and Next Gate

The vendor boundary is version-specific and detector absence is inferred from
the filter hook not being reached; compatibility failure must therefore remain a
first-class outcome. Background images differ from direct requests, so their
dominance can choose only an offline hypothesis, never a visible direct change.

The next phase is blocked until the fixed sample, span, availability, dominance
and Wilson gates are evaluated on natural traffic. Negative or mixed evidence is
retained without changing the taxonomy or thresholds.

Protocol commit: `ff71093`.

# Phase 16: Paired Background OCR Confidence-Expansion Shadow

## Phase Goal

Determine whether locally extracted multi-line text in the medium-confidence
range can safely expand the background images that may eventually avoid a slow
semantic provider call. This phase adds only a paired no-effect Shadow. It does
not suppress, delay or duplicate semantic dispatch and does not change context,
prompt, participation, language or sends.

## Goal Alignment and Current Evidence

The active goal is faster and more reliable OCR/image understanding. Phase 15
showed that a richer semantic prompt improved visual-proxy recall from 0.2949 to
0.8077 but made paired median provider latency 30.98 percent slower and P90 about
39.48 percent slower, so that candidate is closed.

Content-safe runtime statistics from the Phase-9 progressive background path
show three useful multi-line local results in the medium-confidence bucket: two
with 41-120 characters and 5-16 lines, and one with 121-400 characters and 17-64
lines. Their unchanged semantic completions arrived roughly three to six seconds
later and replaced the early local context. The frozen Phase-13 confidence floor
is 0.80, while the medium bucket is at least 0.60 and below 0.80, so these events
cannot become Phase-13 eligible candidates even when the length and line gates
pass. The current service process has zero Phase-13 candidates/completions after
restart; zero evidence is not permission to suppress semantic work.

Baseline checkpoints are Phase-13 implementation
`412d164db501f262ead54664fc1d811917c90d48`, Phase-13 deployment record
`307aba793ac25f1676fcb6016996e80e92c09fd4`, and the terminal Phase-15 result
`04a9a7663ceab5a1d3f42d06099ffb2af485326d`.

## Hypothesis and Single Changed Variable

- C0 is the exact Phase-13 background policy: 40 comparison characters, two
  lines, local-only inclusion, one image, confidence at least 0.80, and semantic
  similarity threshold 0.80.
- C1 changes only the confidence floor from 0.80 to 0.60.
- Both conditions consume the exact same transient local signal, image count,
  inclusion source, semantic result and semantic duration.

The hypothesis is that C1 creates a measurable treatment-only candidate set and
that its semantic-success comparisons are overwhelmingly exact or high without
admitting frozen visual, mixed, empty, short, single-line or multi-image negatives.

## Runtime Design and Isolation

A focused `ocr_background_confidence_shadow.py` owner must:

1. construct typed C0/C1 candidates through the existing background local-
   sufficiency evaluator rather than duplicating normalization or similarity;
2. classify each event as `both_keep`, `treatment_only`, `both_eligible`, or the
   defensive `control_only` state;
3. complete both conditions against the same unchanged semantic result, retaining
   the treatment-only comparison separately from baseline-eligible evidence;
4. keep transient local and semantic text repr-hidden and discard it immediately
   after comparison;
5. expose only a fixed-size process-local aggregate and never return a dispatch,
   prompt, context or send decision.

Runtime integration uses a new default-off
`OCR_BACKGROUND_CONFIDENCE_SHADOW_ENABLED` flag. Effective active state requires
Phase-9 background local OCR, Phase-13 background Shadow, and the exact frozen C0
configuration to be active. Control drift makes the treatment inactive rather
than silently changing the experiment.

The existing semantic task still starts before local OCR and runs exactly once.
The existing Phase-13 observer and final semantic context replacement remain the
production control. Phase 16 receives the same local/semantic values in parallel
and has no return path into cache, scheduling, context or outbound behavior.

## Privacy, Safety, Observability, and Rollback

- Add a separate `ocr_background_confidence_shadow` stat, Prometheus family and
  admin summary; never mix it with direct or Phase-13 aggregate counters.
- Allowed values are fixed stages, eligibility pairs, control/treatment reasons,
  local character/line/confidence buckets, semantic statuses, comparisons,
  description-present booleans, bounded duration buckets, counts and booleans.
- Output excludes chat/request/OCR/semantic text, prompt, response, image,
  reference/hash/URL, provider/model/endpoint/credential identity, group/user/
  message identifiers, path, PID, timestamp and per-event retained records.
- Candidate, completion, stat, metric or admin failures are fail-open and cannot
  change the exact semantic result or final context.
- Operational rollback sets `OCR_BACKGROUND_CONFIDENCE_SHADOW_ENABLED=false`
  and restarts the same user service. Phase-13 rollback remains independent.

## Tests and Controlled Verification

Tests must prove:

- 0.80 control versus 0.60 treatment is the only condition difference;
- a 0.60-0.799 medium-confidence, 40-character, two-line local result is
  `treatment_only`, while below-0.60 stays `both_keep` and at-least-0.80 is
  `both_eligible`;
- short, single-line, empty, cached and multi-image cases remain ineligible;
- exact/high/low/semantic-empty/error comparisons are attributed separately for
  treatment-only candidates;
- candidate/observation repr, summary, stats, metrics and admin output contain no
  transient sentinel or identifier;
- runtime starts semantic before local, calls the provider exactly once, returns
  the exact semantic object, preserves Phase-9 local-then-semantic replacement,
  and survives observer failures;
- invalid flag/config state fails closed with no treatment observation;
- a disjoint invented no-OneBot/no-send/no-persistence smoke covers
  treatment-only agreement, treatment-only disagreement, below-treatment
  confidence and multiple-image rejection.

Focused, adjacent OCR, compile, full proportional regression, diff checks,
service restart/health, rollback and content-safe admin verification are required.

## Frozen Live Evidence Gate

This phase authorizes only deployment of the no-effect paired Shadow. Actual
semantic suppression remains forbidden until a later independent phase and all
of the following hold:

1. at least 100 completed `treatment_only` semantic-success observations span at
   least seven days;
2. the Wilson 95 percent lower bound for exact or high agreement among those
   treatment-only observations is at least 0.95;
3. frozen short, single-line, empty, cached, multi-image, visual and mixed
   negatives produce zero treatment-only eligibility;
4. `control_only` remains zero and candidate/completion pairing has no unexplained
   loss or observer error;
5. provider dispatch remains exactly once, Phase-9 local and semantic context
   behavior remains byte-equivalent, and direct OCR remains unchanged;
6. no privacy, queue, cache, context, service-health, participation, language or
   send regression occurs.

Insufficient volume, a false gate or any privacy/runtime regression keeps C0 and
closes actual suppression. A positive gate may authorize only a separately
frozen dispatch-suppression phase with its own rollback.

## Known Limitations

- Medium confidence is an engine confidence proxy, not ground-truth correctness.
- Textual agreement cannot prove that semantic visual description is unnecessary.
- Background traffic volume may be too low to satisfy the sample/time gate soon.
- This phase saves zero calls by design.

## Stop Rule and Next Gate

Commit this protocol before implementation. Do not change Phase-13 thresholds,
reuse Phase-15 outputs, or enable actual suppression in this phase. Preserve all
negative and low-agreement observations. After implementation and proportional
verification, enable only the new no-effect flag and report the initial healthy
aggregate checkpoint; then wait for the frozen live sample/time gate.

## Implementation Checkpoint

Implementation commit: `3966ccfdd0765962541b72128e58fd561f44c75a`.
The protocol freeze remains `71de6958f696f6abfefac9b9b42d17ce903ed369`.

The implementation added a focused typed paired owner, dynamic upstream/control-
ready gates, treatment-only aggregates, independent runtime-stat/Prometheus/admin
surfaces, shared pytest isolation, and runtime wiring against the existing first-
background-image local and semantic values. The semantic task ownership and final
return path remain unchanged. The implementation also exposed a non-obvious
observability constraint: new fixed Prometheus dimensions must be registered in
both the runtime-stat enum allowlist and the metric registry low-cardinality
label-name allowlist, or the registry silently drops them. That rule is now an
executable logging-spec contract with hostile-value tests.

## Verification Results

- Directly affected owner/runtime/stats/metrics/admin suites: `204 passed`.
- Adjacent dispatch-shadow, scheduler, local OCR, preprocessing, fetch, vision and
  config suites: `104 passed`.
- Python compilation of the bridge and all package modules passed; staged and
  working-tree diff checks passed.
- Full repository regression: `3052 passed`, `19 failed`, `1 skipped` in 465.66
  seconds. The 19 failures exactly match the pre-existing language-mechanics,
  unavailable Git-object/research-artifact and runtime-independence baseline; no
  OCR or Phase-16 test failed.
- The committed invented no-OneBot/no-send/no-archive/no-persistence runtime smoke
  passed (`1 passed`, `74 deselected`). It proved one semantic call, unchanged
  local-then-semantic context replacement, treatment-only attribution and no
  outbound or persistence side effect.

## Deployment and Rollback Verification

Only `OCR_BACKGROUND_CONFIDENCE_SHADOW_ENABLED=true` was added to the private
runtime configuration. Phase-13 remains exactly 40 characters, two lines,
confidence 0.80 and similarity 0.80. After restart, the service was active with
successful main status, zero automatic restarts and a healthy local endpoint.
The content-safe admin summary reported enabled, effective-active, upstream-active
and control-ready all true; C0 was 0.80, C1 was 0.60, both production-unchanged
assertions were true, and the initial aggregate contained zero candidates,
completions and errors.

The rollback drill changed only the new flag to false and restarted the same
service. The admin summary then reported enabled and active false while upstream
and control readiness stayed true, with service health preserved. Restoring the
flag to true and restarting returned the same healthy active state with zero
observer errors. No Phase-13 threshold, provider, context, prompt, participation,
language or send configuration changed.

## Current Result and Remaining Gate

The no-effect Shadow is deployed and healthy, so the Phase-16 implementation gate
passes. This checkpoint saves zero semantic calls by design and does not authorize
suppression. Initial zero counts are startup health only, not rollout evidence.
The next phase remains blocked until at least 100 completed treatment-only
semantic-success observations span seven days, the Wilson 95 percent lower bound
for exact-or-high agreement is at least 0.95, all frozen negatives remain clean,
control-only and unexplained pairing loss remain zero, and service/privacy/runtime
behavior remains unchanged. A positive gate may authorize only a separately
frozen dispatch-suppression experiment.

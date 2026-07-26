# Phase 19: Local OCR Angle-Classifier Confirmation and Rollout Gate

## Phase Goal

Confirm on a disjoint invented fixture bank whether changing only RapidOCR
`use_angle_cls` from false to true materially improves local visible-text recall
for rotated images while remaining inside the existing 1200 ms direct fast-path
budget. If and only if the preregistered confirmation passes, deploy that single
configuration change with an immediate false rollback.

This phase does not change semantic provider/model/prompt/payload/deadline,
preprocessing, local confidence or size limits, scheduler capacity, direct wait,
context logic, participation, language or sends.

## Goal Alignment and Exploratory Evidence

The active goal is faster and more reliable OCR/image understanding. Current
content-safe production evidence contains one non-prewarm local empty result among
five recent local attempts, but cannot reveal image orientation. The local owner
already supports `use_angle_cls`; production currently disables it.

A non-authoritative exploratory probe used invented two-line Latin/CJK images at
0, plus/minus 15, 90, 180 and 270 degrees, two repeats per orientation. With every
other local OCR value fixed, the false control produced 8/12 full-recall results
and token recall 0.666667; 90 and 180 degrees were empty. The true treatment
produced 12/12 full recall and token recall 1.0. Control/treatment median latency
was 100/155.5 ms, P90 was 143/199 ms and treatment maximum was 212 ms.

This probe selects the angle-classifier variable only. Its images, text and
measurements are opened development evidence and cannot serve as the confirmatory
gate.

## Hypothesis and Single Variable

- A0 is the exact production local configuration with `use_angle_cls=false`.
- A1 is byte-identical except `use_angle_cls=true`.
- Both arms keep the same installed RapidOCR/ONNX versions, detector side 1024,
  confidence 0.50, line/result limits, font owner, image dimensions/format,
  fixture bytes, warmup, engine lifetime, schedule and scoring.

The hypothesis is that A1 recovers orthogonal rotated text without regressing
upright or mildly tilted text, and its latency remains far below the fixed direct
prompt budget.

## Disjoint Confirmation Design

Implement one deterministic offline benchmark module with six new fixture
families that do not reuse exploratory text:

1. upright mixed Latin/CJK;
2. positive mild tilt;
3. negative mild tilt;
4. 90-degree rotation;
5. 180-degree rotation;
6. 270-degree rotation.

Each family contains fixed invented marker tokens and is rendered once to bounded
PNG bytes. Run three repeats per arm, 36 total local inference calls, after one
warmup per arm. Alternate arm order by fixture/repeat and keep the same bytes for
both arms. The benchmark performs zero network, provider, model API, OneBot,
archive, persistence, context or send action.

Scoring normalizes whitespace/case and counts only expected invented marker
presence. Output contains aggregate arm/family counts, recall and latency only;
it never emits fixture text, OCR output, image bytes, paths, exact timestamps or
private identifiers.

## Frozen Confirmation Gate

A1 is selected only when all are true:

- all 18 A1 calls return `status=ok`;
- A1 token recall and full-recall rate are exactly 1.0;
- A1 has zero full-recall regression on upright and both mild-tilt families;
- A1 strictly improves full recall on at least two of the 90/180/270 families;
- A1 full-recall rate improves over A0 by at least 0.20 absolute;
- A1 median latency is at most 250 ms;
- A1 P90 latency is at most 400 ms;
- A1 maximum latency is below 1200 ms;
- A1 median latency overhead versus A0 is at most 100 ms;
- fixture/schedule/schema/privacy validation and all calls complete exactly once.

A failed gate selects none, preserves the result and forbids production change.
The confirmatory benchmark is run once from committed implementation source; it
must not be tuned or rerun to choose different thresholds or fixtures.

## Implementation and Rollout Boundary

The benchmark is a focused offline owner under `qq_hermes_bridge/` with
deterministic fixture generation, schedule, scoring, result validation and CLI.
Tests use fake engines for exact mechanics and retain one optional installed-engine
smoke separately from the one-shot confirmation.

If the confirmation passes, rollout changes only
`OCR_LOCAL_USE_ANGLE_CLS=false` to true in private deployment configuration and
restarts the existing user service. Verification must prove:

- service active, successful main status and zero automatic restarts;
- health endpoint true;
- admin reports local angle classification true, dependency available,
  initialized and prewarmed;
- one invented local-only smoke returns expected markers within 1200 ms;
- provider calls, semantic exactly-once behavior, scheduler limits, context and
  sends remain unchanged by code and configuration review.

No new production code branch or feature flag is added because the existing typed
configuration is already the canonical owner.

## Privacy, Safety and Rollback

- All benchmark images and markers are deterministic and invented.
- No runtime log, chat archive, group file, real image or private identifier is
  read.
- OCR text exists only transiently for invented-marker scoring and never enters
  output or research records.
- Engine/config/init/inference failures map to fixed aggregate status without
  exception or content echo.
- Rollback sets `OCR_LOCAL_USE_ANGLE_CLS=false` and restarts the same service.
- A1 cannot affect semantic suppression or authorize Phase-16/18 gates.

## Tests and Known Limitations

Tests must pin fixture determinism, disjoint markers, exact 36-call alternating
schedule, single changed config field, scoring, every confirmation gate, fixed
CLI exits, aggregate privacy and zero external action. Existing local OCR,
preprocessing, bridge OCR, configuration and admin tests must remain green.

Known limitations:

- Invented clean text cannot cover every real camera, blur, compression, font or
  occlusion condition.
- The classifier may improve direction without improving non-text scene
  understanding.
- Real local volume remains small; post-rollout content-safe status/latency
  buckets must be monitored without retaining text or image identity.

## Implementation and Verification Result

The committed owner is `qq_hermes_bridge/ocr_local_angle_benchmark.py`; its
mechanical tests are in `tests/test_ocr_local_angle_benchmark.py`. Documentation
and module ownership were synchronized in README, `docs/codegraph.md`, and the
backend directory/error-handling specs. The tracked example configuration remains
false; no runtime branch or second configuration owner was added.

Pre-confirmation verification completed before the one-shot open:

- 20 benchmark mechanics/privacy/error tests passed;
- 164 focused benchmark, local OCR, preprocessing, bridge OCR, configuration and
  admin tests passed;
- all bridge/package Python modules compiled;
- the diff whitespace check passed;
- import review found no runtime, provider, media, network, OneBot, outbound,
  archive, database or process dependency in the benchmark owner.

## Unique Confirmatory Result

The benchmark ran exactly once from implementation commit
`d153c204cea0c530556cbd7c07b4cd7fd8064d24`. It exited zero with
`status=passed` and `selected=angle_cls`.

Aggregate control A0 result:

- calls/status-ok/full-recall: `18/12/12`;
- token and full-recall rates: `0.666667/0.666667`;
- median/P90/max latency: `137.5/178/183 ms`;
- F0/F1/F2/F5 had `3/3` full recalls; F3 and F4 had `0/3`.

Aggregate treatment A1 result:

- calls/status-ok/full-recall: `18/18/18`;
- token and full-recall rates: `1.0/1.0`;
- median/P90/max latency: `158.5/195/204 ms`;
- every F0...F5 family had `3/3` full recalls.

The absolute full-recall gain was `0.333333`; median overhead was `21.0 ms`;
all three non-regression families passed and two orthogonal families strictly
improved. Every preregistered warmup, call, recall, non-regression, orthogonal-
improvement, gain and latency gate was true. Output retained only the frozen
aggregate schema and exposed no invented marker, OCR text, image, path, timestamp
or private identifier.

## Rollout, Smoke and Rollback Drill

The pass authorized the existing private configuration change only. The deployed
angle-classifier boolean changed from false to true; no tracked example default,
provider/model/prompt/payload/deadline, direct wait, scheduler, cache, context,
participation, language or send setting changed.

After rollout:

- the service was active with successful main status and zero automatic restarts;
- the public health result was true;
- safe admin state reported angle classification true, dependency available,
  engine initialized, prewarmed and last status ok;
- one separate invented in-memory 90-degree local-only smoke recovered its fixed
  marker in `134.193 ms`, below 1200 ms, with zero network/send/persistence action.

The rollback drill set the boolean to false, restarted the same service and
verified health plus admin false with dependency/initialization/prewarm still
true. It then restored true, restarted again and verified health, successful main
status, zero automatic restarts, dependency/initialization/prewarm and last status
ok. The final deployed state is true; false remains the immediate rollback.

## Result Interpretation and Next Gate

This phase confirms a direct local visible-text improvement for clean invented
rotations at small measured latency cost. It does not prove gains on blurred,
compressed, occluded, handwritten or real camera images, and it does not improve
semantic scene understanding. Post-rollout observation must remain content-safe
and aggregate-only. A later phase may analyze real local status/latency buckets,
but must not combine angle-classifier evaluation with semantic suppression,
prompt timing or reply-language changes.

Protocol commit: `677d025998be6047e8fc84406985a3157b45a8b6`.

Implementation and rollout rollback point:
`d153c204cea0c530556cbd7c07b4cd7fd8064d24` plus
`OCR_LOCAL_USE_ANGLE_CLS=false`.

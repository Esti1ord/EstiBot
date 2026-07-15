# Phase 05 — Clustered Threshold Evaluation

## Goal and hypothesis

Test whether the structural A4 challenger remains useful when its decision
threshold is chosen only on a calibration split and evaluated on held-out
synthetic groups/sessions. The hypothesis is that A4 should retain a better
precision/recall trade-off than obvious baselines without selecting against the
test labels.

## Baseline

- Pre-phase code and documentation: `554dbea0f650`.
- A0–A4 implementation: `1471614`.
- Diagnostic fixture hash before this phase:
  `352e438814cbde468e02a9e0addb550c9d1a54b17506186c32f7ccdd961ab928`.
- Verified rollback bundle: private path recorded in the task PRD; the bundle
  contains the complete pre-phase Git refs.

## Variables and conditions

- Treatment policy: A4 agent-state ablation.
- Tuned variable: risk-sensitive utility threshold only.
- Fixed feature weights and hard gates: inherited unchanged from `1471614`.
- Selection endpoint: highest calibration precision subject to declared minimum
  recall, with deterministic safety-oriented tie breaking.
- Evaluation: one held-out test result after selection.
- Uncertainty: deterministic group-cluster and nested session-cluster bootstrap.

The tracked threshold grid is `12, 16, 20, 24, 28, 32, 36, 40, 48, 56,
64`; the calibration recall floor is `0.75`; bootstrap uses 500 resamples,
seed `20260715`, and a fixed 95% percentile interval. The train split is reserved
for later model work and is not used to select or evaluate the deterministic A4
threshold in this phase.

## Implementation and design decisions

1. Added immutable `RiskPolicyConfig(threshold=28.0)` to the existing
   `participation.decide()` owner. Sweeps change only admission threshold; feature
   extraction, utility weights, hard gates, reason codes, and the default A4
   decision remain frozen.
2. Added content-free `BinaryObservation` and one shared aggregate metric helper
   in `participation_eval.py`. The schema-v1 evaluator now reuses the helper while
   preserving its prior result schema and tracked B2/A4 values.
3. Added `tests/fixtures/participation_study_assignments.json`, pinned to fixture
   SHA-256 `352e438814cbde468e02a9e0addb550c9d1a54b17506186c32f7ccdd961ab928`.
   It assigns all 43 cases exactly once to eight local synthetic groups and
   nested sessions: 17 train, 14 calibration, and 12 test cases.
4. Added `participation_study.py` as the sole study owner. It verifies the exact
   fixture bytes, strict manifest shape, complete assignments, local label form,
   label/risk/cluster coverage, and absence of group or nested-session leakage.
5. Threshold selection receives calibration cases only. It maximizes precision
   subject to recall `>= 0.75`, then prefers lower high-risk false speak, higher
   recall, and finally the higher threshold. Held-out test results cannot affect
   this function.
6. Calibration and test risk–coverage points are emitted as aggregates. The
   selected threshold is evaluated separately on held-out test cases.
7. Test uncertainty is computed by deterministic resampling of complete groups
   and complete `(group, session)` clusters. Individual windows are never sampled
   independently.
8. All failures use fixed content-free codes; successful output contains no case,
   group, session, message, path, prompt, URL, evidence, or private value.

## Privacy and safety boundary

- Only invented fixture text and local synthetic labels are accepted.
- Study output contains no case, group, session, speaker, message, path, or raw
  fixture value.
- No probability calibration claim is allowed.
- No runtime, environment, private storage, network, search, model, OCR, OneBot,
  QQ, thread, subprocess, or service interaction is allowed.
- The live service, `.env`, queues, group state, prompt rollout, and outbound
  behavior were not read, edited, restarted, or invoked.

## Rollback

- A verified pre-phase Git bundle was created outside the repository; its private
  path is intentionally omitted from tracked research records.
- Before the implementation commit exists, restore that bundle or discard only
  the paths listed in this task. After commit, revert the Phase-05 implementation
  commit recorded below.
- No database, migration, `.env`, service, or runtime-state rollback is needed.

## Tests and results

- Targeted participation plus runtime-independence/documentation suite:
  `72 passed`.
- Python compilation for all three participation modules passed.
- Calibration selection chose threshold `16.0` without consulting test cases.
- Calibration aggregate at the selected threshold: precision `1.0`, recall
  `1.0`, F0.5 `1.0`, coverage `0.4286`, high-risk false speak `0.0`.
- Held-out synthetic test aggregate: precision `1.0`, recall `1.0`, F0.5 `1.0`,
  coverage `0.5`, high-risk false speak `0.0`; confusion `tp=5`, `fp=0`,
  `tn=5`, `fn=0`. Two ambiguous cases are excluded from binary confusion and
  one is abstained.
- Group bootstrap uses 3 test clusters; nested-session bootstrap uses 6. Current
  95% intervals are degenerate at the point estimates for precision, recall, and
  high-risk false speak because every resampled synthetic cluster has the same
  perfect outcome at threshold 16. This is reported as a fixture limitation, not
  evidence of zero uncertainty in real groups.
- Schema-v1 compatibility checks preserve B2 precision/recall `0.9167/0.6111`
  and A4 precision/recall `0.9412/0.8889` at the frozen default threshold.
- Full project suite: `1602 passed in 61.23s`.
- Strict search evaluator: 64 cases, every required dimension and overall score
  `1.0`, median Tavily-equivalent cost `1.0`, p95 `2`, no failures.
- Chat naturalness evaluator preserves `good > base > bad`, with good `1.0`.
- Naturalness guard replay passes with normal acceptance and failure detection
  `1.0` and neutral repair rate `0.0`.
- Feedback learning replay passes `4/4`, score `1.0`.
- Prompt rollout validate, shadow-readiness, and rollback drill pass in an
  isolated synthetic environment; each reports `network_calls=0`.
- Full Python compilation, shell syntax, `git diff --check`, forbidden-import
  scan, aggregate CLI assertion, documentation consistency, Trellis context
  validation, and read-only service-active check pass.
- No service restart, deployment mutation, `.env` edit, live search/model/QQ
  request, or research capture occurred.

## Known limitations

- Synthetic groups and sessions do not establish real cross-group validity.
- Bootstrap intervals describe only the invented diagnostic population.
- Threshold selection is not probability calibration.
- The 43-case fixture is smaller than the protocol's eventual 200–400 synthetic
  target, and the held-out set has only three groups.
- Splits were manually frozen from an already inspected diagnostic fixture, and
  threshold behavior was explored while planning this phase. “Held-out” here
  proves implementation separation from calibration selection; it is not a
  preregistered, never-observed independent test set.
- Perfect held-out metrics and degenerate intervals show insufficient diagnostic
  diversity at threshold 16; they must not be described as significance,
  prevalence, human preference, or production performance.
- Test risk–coverage is descriptive. It must not be mined after this phase to
  revise the grid, endpoint, tie-break, features, or threshold.

## Next gate

Before semantic A5 or any real-data/runtime step, create a new standalone phase
that authors additional non-template groups/sessions without using threshold-16
outputs, freezes their assignments before evaluation, and then independently
challenges threshold 16. Any real-data capture, classifier fitting, probability
calibration, or runtime shadow still requires a separate research document,
ethics/data-governance gate, and explicit approval.

## Commit and rollback point

- Implementation and primary evidence commit:
  `4cbf26609161045e036d9512768ee3d242a40e10`.
- Code rollback: revert `4cbf26609161045e036d9512768ee3d242a40e10`
  or restore the verified private pre-phase bundle.
- Runtime deployment point: none; this phase remains offline-only.

# Expanded Rejection-discriminative Participation Challenge

## Goal

Create and freeze a new 270-case schema-v3 synthetic participation challenge
before evaluating any policy output. The challenge must materially strengthen
recent-rejection attribution while preserving role, useful-speak, ambiguous,
group, session, and split coverage.

## Baseline and backup

- Pre-phase main: `3bbaa19`.
- Previous fixed threshold: `16`.
- Previous 30-case role fixture remains immutable.
- A verified pre-phase Git bundle exists outside the repository; its private path
  must not be tracked.
- Runtime deployment point: none.

## Two-commit freeze protocol

### Commit A: preregister and freeze data

Before running A4/A5/factorial decisions on the new fixture:

- add schema-v3 support without changing schema-v1/v2 outputs;
- add a deterministic standard-library generator;
- generate the exact fixture and manifest;
- validate schema, counts, hashes, split/group/session isolation, labels,
  behavioral strata, family counts, bounded content, and generator byte parity;
- add tests that monkeypatch `participation.decide()` to fail if structural
  validation tries to inspect a policy result;
- commit the generator, fixture, manifest, schema support, preregistration, and
  structure-only tests.

After Commit A, fixture bytes, gold labels, factor families, split assignments,
and threshold are frozen. Later policy results must not edit them.

### Commit B: evaluate frozen data

Only after Commit A:

- add an expanded factorial study owner or extend the dedicated factorial owner
  through a separately versioned manifest path;
- run the four conditions and five contrasts on train/calibration/test;
- report factor-discriminative transition gates, metrics, clustered intervals,
  and exact old-study parity;
- add tests and documentation without changing Commit-A fixture/manifest bytes.

## Dataset design

- Schema version: 3.
- Total cases: 270.
- Splits: train, calibration, test; 90 cases each.
- Groups: 15 total, five disjoint groups per split.
- Sessions: three nested sessions per group; no group/session crosses splits.
- Labels per split: 30 speak, 30 silence, 30 ambiguous.
- Factor families per split:
  - 15 rejection-discriminative silence cases;
  - 15 observer-role-discriminative silence cases;
  - 10 helper speak cases;
  - 10 banter speak cases;
  - 10 companion speak cases;
  - 30 ambiguous/hard-control cases.
- Every rejection-discriminative case is authored so the intended pattern is:
  A4 speak, role-only speak, rejection-only silence, full silence.
- Every observer-role-discriminative case is authored so the intended pattern is:
  A4 speak, role-only silence, rejection-only speak, full silence.
- Intended patterns are preregistered construction targets, not guaranteed
  outcomes. If frozen evaluation contradicts them, report the failure and create
  a later dataset version rather than editing this fixture.

## Generator and privacy requirements

- Deterministic output, no random/model/search/network calls.
- `--write` writes only the two declared fixture paths.
- Default/check mode compares exact bytes and emits aggregate counts/hash only.
- Local `p1..p8|bot` labels only; no real IDs, URLs, credentials, endpoints,
  prompts, logs, or private paths in artifacts/output.
- Split-specific wording templates and disjoint group IDs; no identical semantic
  window fingerprint across the dataset.
- All existing 15 required strata remain covered.

## Schema compatibility

- Schema v1 remains 43 cases/eight arms and unchanged bytes/results.
- Schema v2 remains 30..64 cases/nine arms and unchanged bytes/results.
- Schema v3 uses the same A0-A5 arms and recent-rejection state contract as v2,
  but permits 200..400 cases.
- Evaluator output still states no probability calibration and remains
  aggregate-only.

## Evaluation requirements for Commit B

- Fixed threshold `16`; no selector or test-driven tuning.
- Four conditions and five contrasts from Phase 07.
- Train/calibration/test outputs reported separately; test cannot affect code,
  thresholds, labels, or manifests.
- Factor transition gates on calibration and held-out test:
  - rejection family must show the preregistered rejection-only/full suppression
    pattern at a declared minimum rate;
  - observer family must show the preregistered role-only/full suppression
    pattern at a declared minimum rate;
  - useful-speak recall floor and coverage floor remain enforced.
- Group/session cluster bootstrap; no message-level bootstrap.
- Explicit statement that generator/process independence is not independent
  human annotation.

## Verification

- Structure-only fixture/generator/schema tests before Commit A.
- Focused expanded-study tests after Commit B.
- Existing participation study parity.
- Full pytest, strict search, naturalness, guard, feedback, rollout, compile,
  shell, docs, diff, privacy, forbidden-import, and ignored-draft gates.
- New detailed research records for freeze and evaluation operations/data.

## Acceptance criteria

- [ ] Commit A freezes an exact 270-case dataset/manifest before any policy
  evaluation, with structure-only proof and old-schema parity.
- [ ] Commit B evaluates the frozen bytes without editing them.
- [ ] Rejection and role factors receive meaningful held-out marginal challenge,
  or any preregistered failure is reported without post-hoc fixture repair.
- [ ] All metrics, intervals, transitions, tests, limitations, and rollback are
  recorded in new task-local research documents.
- [ ] Code/docs/tests are committed and the task archived.

## Out of scope

- Independent human annotation, real-data capture, probability model fitting,
  runtime shadow, service restart, deployment, or online experiments.
- Editing the previous 30-case fixture/manifests.
- Editing the three gitignored research drafts.

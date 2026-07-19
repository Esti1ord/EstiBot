# Phase-10A Probability Benchmark Freeze

## Phase goal, hypothesis, and scope

The goal is to freeze a deterministic schema-v5 benchmark for later probability
calibration research before any model fitting, prediction, calibration, threshold
selection, or final-condition evaluation occurs. The hypothesis is that a
group-isolated, label-balanced, risk-balanced four-partition fixture can support
auditable calibration mechanics without leaking labels, opened-final evidence,
or runtime state into later model selection.

This record covers Phase-10A only. Phase-10B model training and selection and
Phase-10C untouched-final evaluation are explicitly out of scope.

## Baseline, variables, and experimental conditions

- Research rollback point: `67c4b7c`.
- Deterministic revised-role baseline: `dbb980bad09f76df874edbfa8c573b8a2da19aa6`.
- Phase-09 canonical aggregate result hash:
  `42d48d2a14a0fb6e468ec5102957c7f1187a4a96d27d84826519bc608a1a9991`.
- Authoritative strengthened Phase-10 PRD revision: `9233de5`.
- Frozen control threshold: `16`.
- Dataset variables are the bounded synthetic current/recent window, bounded
  candidate state, gold speak/silence/ambiguous label, and interruption-risk
  label on the existing one-to-five scale with high risk defined as `>=4`.
- Feature groups, model conditions C0-C7, contrasts, calibration bins, metric
  definitions, bootstrap seeds, optimizer grid, action grid, selection gates,
  and final gates are preregistered in the manifest but are not executed here.

The benchmark contains 900 invented cases in 30 groups and 90 globally unique
nested sessions. Complete groups are partitioned into train 300/10 groups/30
sessions, calibration-fit 150/5/15, selection 150/5/15, and final 300/10/30.
Each group contains 10 speak, 10 silence, and 10 ambiguous cases across the 15
frozen high-level families.

## Implementation and design decisions

- Replaced the superseded single benchmark and manifest with four separately
  stored partition files plus one assignment/configuration manifest.
- Added a deterministic standard-library-only generator and schema-v5 generic
  validation. The generic evaluator validates a partition and returns the fixed
  unopened result without running any participation arm.
- Used a closed-form partition-local group/label/family schedule. The rotating
  low-only family has two low-risk occurrences; every other family has one high
  and one low occurrence. The high-risk session-by-label matrix is exactly
  `[[2,1,1],[1,2,1],[1,1,2]]`. Consequently every session-label cell contains
  both risk strata, every session contains four high-risk cases, and both
  occurrences of a family are assigned to different sessions.
- Replaced ambiguous `s1`/`s2`/`s3` identifiers with globally unique nested IDs
  such as `g01_s1`; the Latin slot is retained separately as `session_slot`.
- Made `manifest_index` globally unique and contiguous from 0 through 899 for
  later stable equal-mass sorting.
- Restricted semantic fingerprints to normalized recent/current input windows
  and bounded state. Gold decision, risk, stratum, assignments, partition, case,
  category, and template identifiers are excluded so label changes cannot hide
  duplicated input semantics.
- Added four genuinely different wording/structure template banks. Tests remove
  the partition marker and still require four distinct rendered structures;
  normalized input fingerprints are pairwise disjoint across partitions.
- Ambiguous boundary cases remain near direct, cooldown, stale, hostile, topic,
  or media boundaries without activating the corresponding hard gate.
- Independent freeze review removed literal train/calibration/selection/final
  markers from the synthetic message text and retained only four structural
  template forms over a shared neutral stem. It also completed the manifest's
  C0-C7 candidate/social-gate split, head-specific N/A and action mappings,
  optimizer/CV/calibrator contracts, hierarchical resampling algorithm and the
  future selected-parameter artifact schema. No model path was introduced.

## Privacy, safety, observability, and rollback boundaries

All cases are invented and use only local synthetic speaker symbols `p1` through
`p8` plus `bot`. The generator does not read environment variables, runtime
state, databases, logs, network resources, model providers, prior final result
artifacts, or private group data. CLI output is aggregate-only: counts, hashes,
byte-parity booleans, and fixed zero counts for probability outputs and external
calls.

Static and dynamic tests forbid participation decisions, fit/predict/calibrate
entry points, all filesystem reads during in-memory rendering,
runtime/model/network imports, and final-study dependencies during authoring. No
runtime or production policy is modified. Rollback is deletion of the schema-v5
generator/tests/five artifacts plus restoration of the schema-v5 validator
additions, returning to `67c4b7c`. There is no migration or persistent runtime
state to undo.

## Reproduction, tests, and results

Generation and verification commands:

```bash
./venv/bin/python -m qq_hermes_bridge.participation_probability_fixture --write
./venv/bin/python -m pytest tests/test_participation_probability_fixture.py -q
./venv/bin/python -m pytest \
  tests/test_participation_probability_fixture.py \
  tests/test_participation_eval.py \
  tests/test_participation_expanded_fixture.py \
  tests/test_participation_final_fixture.py -q
./venv/bin/python -m pytest tests -q
./venv/bin/python -m compileall -q \
  bridge.py qq_hermes_bridge tests/test_participation_probability_fixture.py
./venv/bin/python -m qq_hermes_bridge.participation_probability_fixture
python3 ./.trellis/scripts/task.py validate \
  07-19-participation-probability-calibration
git diff --check
```

Verification results after the independent freeze fixes:

- fixture-focused: `13 passed`;
- focused plus schema-v1/v2/v3/v4 parity: `37 passed in 1.19s`;
- full repository: `1781 passed in 104.94s`;
- compile-all, five-file byte/hash parity, Trellis validation and whitespace
  validation passed.

Frozen artifact hashes:

- train: `171caf814aacb401f50449ffdda453d5e2a49e39f286987195d31ba29e4b295b`
- calibration-fit: `ab841f25bcb41272a399b2429e29ef74097063ad100c3bfd447db5073ef83214`
- selection: `0d6c443a08363987abd5abed82d4879ef4fe61e4fecb09996c3663315cc5c090`
- final: `ce411edb22b53a1fbbef5060ec682520b0c11c49606703568bbe628c0c44110c`
- manifest: `704c42b109022723c3267d2d4f965fed57bffe4d681d5639678f340615cb8029`

The implementation commit is not yet available because this record is written
before the required Phase-10A freeze commit. It must be added here once the exact
commit exists. No model or probability result was produced.

## Known limitations and next gate

This benchmark is synthetic, deliberately templated, and exactly balanced. It
does not estimate natural traffic prevalence, human calibration quality, or
runtime benefit, and it is not a substitute for future opt-in human-labeled
data. Partition-specific template banks reduce direct wording leakage but cannot
represent the breadth of natural group conversation. High-level families recur
by design, and the benchmark tests calibration mechanics rather than deployment
readiness.

Phase-10B may begin only after the generator, four partition files, manifest,
schema-v5 validation, structure-only tests, and this record are committed as one
Phase-10A freeze point. Before that commit, and throughout Phase-10B selection,
no final partition bytes may be opened by training or selection code. The next
phase must create a new standalone research document and must not append its
model results to this record.

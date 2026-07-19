# Phase 08A — Expanded Rejection-discriminative Challenge Freeze

## Purpose

Freeze a substantially larger synthetic challenge before inspecting any A4/A5
or factorial decision on its cases. This phase addresses the Phase-07 finding
that the prior held-out fixture contained a recent-rejection field but no
marginally discriminative rejection case.

## Separation protocol

This record belongs to Commit A of a two-commit protocol:

- Commit A: schema, deterministic generator, fixture, manifest, structure-only
  tests, specs, and preregistration;
- Commit B: policy evaluation, metrics, intervals, result tests, and result
  documentation.

Before Commit A, the new fixture was passed only to
`participation_eval.validate_dataset()`. Structure-only tests monkeypatched
`participation.decide()` to raise if any policy output was requested. The new
fixture was not passed to `evaluate_payload()`, `participation_role_study`,
`participation_factorial_study`, or any direct condition runner.

## Baseline and backup

- Pre-phase main: `3bbaa19b0a122c7527223fcea08b629133e9f48e`.
- Previous 30-case dataset remains unchanged at SHA-256
  `c3ce6197deb8455d8a319c28da099f071ed907d7b26c05175ecf80aa67be700d`.
- Frozen threshold remains `16`.
- A verified pre-phase Git bundle exists outside the repository; its private path
  is intentionally omitted.
- Runtime deployment point: none.

## Schema-v3 change

Added `EXPANDED_ROLE_SCHEMA_VERSION = 3` to the existing evaluator.

- Schema v1: unchanged `30..64` cases, A0-A4, eight arms.
- Schema v2: unchanged `30..64` cases, A0-A5, required recent-rejection field.
- Schema v3: `200..400` cases, the same A0-A5 arms and recent-rejection contract
  as schema v2.

The shared file-size bound was raised to 2 MB to admit the expanded fixture;
schema-specific case bounds still prevent v1/v2 expansion. No probability,
calibration, runtime, or output-schema field was added.

## Deterministic generator

Added `participation_expanded_fixture.py` with standard-library-only generation
and verification.

Properties:

- no random source;
- no model, search, network, environment, runtime, storage, OCR, OneBot, or QQ
  dependency;
- no import or call to `participation.decide()`;
- `--write` writes only the two declared tracked fixture paths;
- default mode regenerates bytes in memory and compares them with tracked bytes;
- output contains only counts, SHA-256 values, match booleans, and
  `external_calls=0`.

## Frozen dataset design

| Property | Value |
|---|---:|
| Schema | 3 |
| Total cases | 270 |
| Train/calibration/test | 90 / 90 / 90 |
| Groups per split | 5 |
| Sessions per group | 3 |
| Cases per group | 18 |
| Speak/silence/ambiguous per split | 30 / 30 / 30 |
| Declared factor families | 13 |
| Fixed threshold | 16 |

Every group contains six speak, six silence, and six ambiguous cases. No group
or `(group, session)` crosses splits. All 15 required behavioral strata appear
in every split.

Per split, the fixture contains:

- 10 helper speak cases;
- 10 banter speak cases;
- 10 companion speak cases;
- 15 rejection-discriminative silence cases;
- five solo-observer silence cases;
- five closed-dyad observer silence cases;
- five quote-boundary observer silence cases;
- five each of direct-priority, cooldown, stale, hostile, topic-switch, and media
  ambiguous controls.

The rejection-discriminative structural target is fixed before evaluation:

```text
A4 speak
role-only speak
rejection-only silence
full silence
```

The observer-role structural target is:

```text
A4 speak
role-only silence
rejection-only speak
full silence
```

These are preregistered intended patterns, not guaranteed outputs. Commit B must
report any contradiction without changing this fixture.

## Frozen hashes

Dataset SHA-256:

```text
8137f2cc99dc501f5040685223ac987d06971420b4c5fb2fe9d1482c74b623c7
```

Manifest SHA-256:

```text
8de9af93b6daaeca8755a02ce9cf1a7e025a21595cc7af2be9ddc19414f40d29
```

The manifest fixes:

- dataset schema/hash;
- threshold `16`;
- four Phase-07 conditions;
- five Phase-07 contrasts;
- train/calibration/test order;
- family counts per split;
- minimum factor-pattern rates `0.8`;
- useful-recall floor `0.75`;
- treatment-coverage floor `0.2`;
- 500 bootstrap samples, seed `20260721`, confidence `0.95`;
- all case/group/session/family assignments.

## Structure-only validation

The structure-only test suite verifies:

- exact generator/tracked byte equality;
- exact dataset and manifest hashes;
- schema-v3 validation with `participation.decide()` forbidden;
- 270 unique case IDs and categories;
- no duplicate semantic fingerprint;
- disjoint IDs, categories, and semantic windows from schema-v1/v2 fixtures;
- exact split, label, group, session, per-group label, and family counts;
- all required strata in every split;
- exact rejection-state structure for the rejection family;
- exact no-rejection structure for observer families;
- schema-v3 `200..400` bounds;
- unchanged schema-v2 64-case maximum;
- required recent-rejection field;
- forbidden generator imports/dependencies.

## Verification before freeze commit

- Generator byte check: passed; 270 cases; both tracked artifacts match; zero
  external calls.
- Focused expanded/evaluator/old-role/factorial/docs suite:
  `51 passed in 26.83s`.
- Full repository suite: `1690 passed in 85.88s`.
- `git diff --check`: passed.
- No new fixture policy result was computed.
- No `.env` edit, service restart, runtime import, database mutation, research
  capture, network/model/search/OCR/OneBot/QQ call, or prompt rollout advancement
  occurred.
- The three gitignored research drafts remain ignored and unmodified.
- Unrelated untracked `report.txt` remains untouched and excluded from staging.

## Independence limitation

This phase provides procedural independence between data freeze and policy
evaluation, plus split/group/session isolation. It does not provide independent
human authorship or annotation. The generator, labels, and intended patterns were
designed by the same research process. Future human-annotated evidence remains
required before publication-strength generalization claims.

## Commit and rollback

- Freeze commit: `c0ea6427a600b9300014a84e3ff15b82561e1871`.
- Commit B must verify the two hashes above before evaluation and must not modify
  the fixture or manifest.
- Roll back by reverting Commit A or restoring the verified pre-phase bundle.
- Runtime rollback: none.

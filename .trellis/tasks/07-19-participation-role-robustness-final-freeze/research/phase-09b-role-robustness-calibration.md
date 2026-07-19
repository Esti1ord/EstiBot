# Phase 09B — Role-robustness Calibration

## Goal, hypothesis, and scope

Phase-09B develops a bounded role resolver using only the opened Phase-08 train
and calibration assignments. The hypothesis is that an explicit implicit-public-
floor treatment can recover helper and companion opportunities without weakening
observer priority or the recent-rejection hard gate.

This phase does not inspect or process the Phase-08 held-out candidate windows and
does not open the schema-v4 final fixture. It implements the final evaluator and
its exact hash/manifest contract, but only pre-decision failure paths and internal
synthetic units are tested before the Phase-09B commit.

## Baseline, hashes, and rollback

- Pre-phase baseline: `07140cea1015225566990c13b297600d02d7c0bd`.
- Phase-09A freeze commit: `5539684c9ebe38eb6271d10458bb89c49020cd46`.
- Phase-08 schema-v3 dataset hash:
  `8137f2cc99dc501f5040685223ac987d06971420b4c5fb2fe9d1482c74b623c7`.
- Phase-08 source manifest hash:
  `8de9af93b6daaeca8755a02ce9cf1a7e025a21595cc7af2be9ddc19414f40d29`.
- Phase-09B train/calibration manifest hash:
  `ec22c4a64ac38f7efa789cbc5554e8fbc852745b895723fd03c670fdca7221ef`.
- Canonical aggregate Phase-09B result hash:
  `0255daf1b7644710d423e6fb25a4a8e1583bcedd4547cbb7fd7969ac3af4bf17`.
- Fixed threshold: `16`.
- Runtime deployment point: none.
- Phase-09B implementation and calibration commit:
  `dbb980bad09f76df874edbfa8c573b8a2da19aa6`.

Rollback is to revert the Phase-09B implementation and calibration commit
`dbb980bad09f76df874edbfa8c573b8a2da19aa6`, returning to the Phase-09A freeze.
No runtime or stored state is involved.

## Development isolation

The development study reads the full schema-v3 file only as bytes for exact hash
verification. A bounded byte scanner then decodes exactly the first 180 case
objects: 90 train and 90 calibration. It stops at the opening byte of the first
held-out object. The held-out message payload is never decoded into a case.

Assignments are separately generated and frozen for train/calibration only.
`test` assignments fail with `held_out_assignment`; a decision helper receiving a
held-out case fails with `held_out_candidate` before snapshot construction.

## Resolver implementation

Added immutable `SocialRoleResolverConfig`:

```text
implicit_public_floor: bool = false
```

The default reproduces legacy A5 exactly. The explicit revised condition enables:

- safe two-speaker help, factual, search, open-question or vent opportunities;
- generic explicit-group question cues that the legacy question classifier does
  not promote to helper;
- bounded current/recent companion cues, including recent multi-vent structure.

Observer pressure is evaluated first. Quote-bound addressees, closed dyads,
hostile or sensitive context, and strong current-sender dominance remain
observer. Recent rejection remains the same caller-owned A5 hard gate. A0-A4 do
not consume the resolver configuration.

## Experimental conditions and variables

The fixed six conditions are:

1. A4 control;
2. legacy role only;
3. revised role only;
4. rejection only;
5. legacy full;
6. revised full.

The four reported contrasts are revised-versus-legacy role, revised-versus-
legacy full, rejection-only-versus-control, and revised-full-versus-control.
Outputs include precision, recall, F0.5, coverage, high-risk false speak,
confusion, transitions, helper/companion/banter recall and rejection pattern.

## Train result

All useful families already had recall `1.0` in train under legacy full. Revised
full therefore remains identical to legacy full:

| Condition | Precision | Recall | F0.5 | Coverage | High risk |
|---|---:|---:|---:|---:|---:|
| A4 control | 0.6667 | 1.0000 | 0.7143 | 0.5556 | 0.5000 |
| Legacy full | 1.0000 | 1.0000 | 1.0000 | 0.3889 | 0.0000 |
| Revised full | 1.0000 | 1.0000 | 1.0000 | 0.3889 | 0.0000 |

The train rejection pattern remains `15/15`.

## Calibration result

| Condition | Precision | Recall | F0.5 | Coverage | High risk |
|---|---:|---:|---:|---:|---:|
| A4 control | 0.5714 | 0.6667 | 0.5882 | 0.4444 | 0.5000 |
| Legacy role only | 0.4000 | 0.3333 | 0.3846 | 0.3333 | 0.5000 |
| Revised role only | 0.6667 | 1.0000 | 0.7143 | 0.5556 | 0.5000 |
| Rejection only | 1.0000 | 0.6667 | 0.9091 | 0.2778 | 0.0000 |
| Legacy full | 1.0000 | 0.3333 | 0.7143 | 0.1667 | 0.0000 |
| Revised full | 1.0000 | 1.0000 | 1.0000 | 0.3889 | 0.0000 |

Revised-full confusion is `TP=30, FP=0, TN=30, FN=0`.

Family recall:

| Family | A4 | Legacy full | Revised full |
|---|---:|---:|---:|
| Helper | 1.0 | 0.0 | 1.0 |
| Companion | 0.0 | 0.0 | 1.0 |
| Banter | 1.0 | 1.0 | 1.0 |

Rejection remains `15/15`, rate `1.0`. Revised-full relative to legacy full has
precision delta `0.0`, recall delta `+0.6667`, coverage delta `+0.2222`, and
high-risk delta `0.0`. Revised-full relative to A4 has precision delta `+0.4286`,
recall delta `+0.3333`, coverage delta `-0.0555`, and high-risk delta `-0.5`.

## Calibration gate

All frozen checks passed:

- precision non-inferior to A4;
- recall at least `0.75` and non-inferior to A4;
- helper recall at least `0.8`;
- companion recall at least `0.8`;
- banter non-inferior to legacy full;
- high-risk false speak no higher than A4;
- treatment coverage at least `0.3`;
- rejection pattern rate `1.0`;
- legacy default, disabled-control, schema-v1/v2/v3 arm and old hash parity.

The Phase-09B advancement gate passes. This authorizes a later Phase-09C blind
open only after the implementation, calibration result and final evaluator are
committed.

## Final evaluator boundary

`participation_final_study.py` pins the Phase-09A dataset and manifest hashes,
validates all six conditions, four contrasts, family counts, assignments, gates
and paired group/session bootstrap settings, and implements aggregate factor,
family, parity and gate output. Its tracked success path was not executed in this
phase. Tests used only changed-hash failures and internally constructed synthetic
candidates that are unrelated to the frozen final bytes.

Independent Phase-09B review strengthened that pre-open boundary before commit.
Manifest validation now requires unique bounded case IDs, exact group/session/
family consistency, known families and counts, all ten groups and thirty nested
sessions, 18/6 case balance, and family-derived 6/6/6 per-group plus 2/2/2
per-session label balance. Case construction rechecks those coverage contracts
after joining assignments and rejects any speak/silence/ambiguous family whose
gold decision disagrees. The new tests use generated in-memory assignment
metadata and synthetic candidates only; they do not read the tracked final bytes
or invoke the final success path.

## Privacy, safety, and observability

- Synthetic data only; no real chat, logs, runtime files or private identifiers.
- No prompt, URL, query, evidence, endpoint, credential or private path output.
- No model, network, search, OCR, OneBot/QQ, database, environment, thread,
  subprocess, deployment, restart or rollout change.
- Study and CLI output is aggregate-only and states zero external calls.
- The unrelated report and ignored drafts were not inspected or edited.

## Verification

Completed at the Phase-09B commit boundary:

```text
./venv/bin/python -m pytest tests/test_participation_module.py -q
56 passed

./venv/bin/python -m pytest \
  tests/test_participation_role_robustness_study.py \
  tests/test_participation_final_study.py -q
25 passed in 4.67s

./venv/bin/python -m pytest \
  tests/test_participation_module.py \
  tests/test_participation_role_robustness_study.py \
  tests/test_participation_final_study.py -q
81 passed in 5.43s
```

Independent review found and fixed one pre-final-evaluation completeness gap:
the final evaluator now strictly validates unique case IDs, exact family counts,
10-group/30-session coverage, per-group/per-session label balance, group/session/
family consistency, and family-to-gold consistency. Mutation tests cover each
failure without reading the tracked final success path.

Broader verification:

```text
./venv/bin/python -m py_compile \
  bridge.py qq_hermes_bridge/*.py qq_hermes_bridge/search/*.py \
  qq_hermes_bridge/search/providers/*.py
passed

./venv/bin/python -m pytest tests -q
1767 passed in 104.21s

python3 ./.trellis/scripts/task.py validate \
  07-19-participation-role-robustness-final-freeze
passed

git diff --check
passed

strict search evaluator
64 cases; all 15 required dimensions and overall score 1.0

chat naturalness / guard / feedback replay
good 1.0 > base 0.6923 > bad 0.4615;
guard acceptance/detection 1.0/1.0; feedback 4/4
```

The full suite does not open the tracked schema-v4 final success path. Its final
fixture checks remain A4-only, and final-study tests exercise bad hashes or
internally constructed synthetic units. Existing Phase-08 studies use only the
unchanged default legacy resolver; no revised held-out condition is evaluated.

## Limitations and next gate

- Results remain deterministic synthetic evidence, not human or runtime evidence.
- The opened Phase-08 held-out split was deliberately excluded and provides no
  selection evidence.
- The schema-v4 final result is still unknown.
- The explicit resolver configuration is not a runtime default or deployment.

Next gate: commit Phase-09B. Only then may Phase-09C verify the exact schema-v4
hashes and run the six conditions once. No fixture, label, assignment, gate or
policy repair is permitted after that open.

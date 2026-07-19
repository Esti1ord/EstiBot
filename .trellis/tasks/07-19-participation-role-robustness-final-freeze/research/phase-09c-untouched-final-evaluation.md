# Phase 09C — Untouched Final Evaluation

## Goal, hypothesis, and scope

Phase-09C performs the single preregistered blind open of the untouched
schema-v4 synthetic final test after the fixture freeze and role-robustness
calibration were committed. The hypothesis is that the revised full condition
preserves the rejection and observer corrections while recovering helper and
companion recall without losing precision relative to A4.

This is offline synthetic final-test evidence only. It is not runtime,
production, human-preference, natural-prevalence, statistical-significance or
probability-calibration evidence.

## Committed prerequisite chain

The first open occurred only after this chain was committed:

1. pre-phase baseline `07140cea1015225566990c13b297600d02d7c0bd`;
2. Phase-09A fixture freeze
   `5539684c9ebe38eb6271d10458bb89c49020cd46`;
3. Phase-09A evidence record
   `85fdaafe7149e45a8be9215654205780d82df9d8`;
4. Phase-09B resolver, calibration study and final evaluator
   `dbb980bad09f76df874edbfa8c573b8a2da19aa6`;
5. committed paper/evidence anchor
   `f5a1c9bf5aa1bc35fc0ff78b9396d0e3713080dc`.

The task metadata remains `in_progress`. Its `commit` field intentionally stays
at the Phase-09B implementation anchor until the main thread commits this
Phase-09C record and documentation, then backfills the new commit.

## Unique first blind-open command

The main thread ran exactly this success-path command for the first blind open:

```text
./venv/bin/python -m qq_hermes_bridge.participation_final_study
```

Exit status was `0`. The evaluator returned `failures=[]`, all final gates true,
`external_calls=0`, and `probability_calibration_available=false`.

All later executions are read-only reproducibility checks of an already-opened
artifact. They cannot restore untouched status and must never select a repair.

## Frozen artifacts and aggregate result

```text
dataset
1ba50462125af04684b4e24c4577447c82574e0bc8bbe99eeb734320344b2253

manifest
2a4ee3f4e599425689656aca08d2492343a3bf065faa95d04a17f68a0414200c

canonical aggregate result
42d48d2a14a0fb6e468ec5102957c7f1187a4a96d27d84826519bc608a1a9991
```

The final set contains 180 cases, 10 complete synthetic groups and 30 nested
sessions. Threshold `16`, all six conditions, four contrasts, labels, families,
assignments, gates and bootstrap settings remained unchanged.

## Six-condition metrics

Values are precision / recall / F0.5 / coverage / high-risk false speak.

| Condition | Precision | Recall | F0.5 | Coverage | High risk | TP / FP / TN / FN |
|---|---:|---:|---:|---:|---:|---:|
| A4 control | 0.5000 | 1.0000 | 0.5556 | 0.6667 | 1.0000 | 60 / 60 / 0 / 0 |
| Legacy role only | 0.5000 | 0.3333 | 0.4545 | 0.2222 | 0.3333 | 20 / 20 / 40 / 40 |
| Revised role only | 0.7500 | 1.0000 | 0.7895 | 0.4444 | 0.3333 | 60 / 20 / 40 / 0 |
| Rejection only | 0.6000 | 1.0000 | 0.6522 | 0.5556 | 0.6667 | 60 / 40 / 20 / 0 |
| Legacy full | 1.0000 | 0.3333 | 0.7143 | 0.1111 | 0.0000 | 20 / 0 / 60 / 40 |
| Revised full | 1.0000 | 1.0000 | 1.0000 | 0.3333 | 0.0000 | 60 / 0 / 60 / 0 |

Every condition abstained on all 60 ambiguous controls, so ambiguous abstention
was `1.0`. Revised full made no useful miss and no high-risk false speak.

## Four preregistered contrasts

| Contrast | Precision Δ | Recall Δ | Coverage Δ | High-risk Δ |
|---|---:|---:|---:|---:|
| Revised vs legacy role | +0.2500 | +0.6667 | +0.2222 | 0.0000 |
| Revised vs legacy full | 0.0000 | +0.6667 | +0.2222 | 0.0000 |
| Rejection only vs A4 | +0.1000 | 0.0000 | -0.1111 | -0.3333 |
| Revised full vs A4 | +0.5000 | 0.0000 | -0.3334 | -1.0000 |

The revised resolver recovers all useful recall lost by the legacy role layer.
The rejection gate independently removes its 20 targeted false speaks. Revised
full combines both without a precision or high-risk penalty.

## Factor patterns

The rejection pattern was:

```text
A4 speak / legacy-role speak / revised-role speak /
rejection-only silence / legacy-full silence / revised-full silence
```

It matched `20/20`, rate `1.0`.

The observer pattern was:

```text
A4 speak / legacy-role silence / revised-role silence /
rejection-only speak / legacy-full silence / revised-full silence
```

It matched `40/40`, rate `1.0`. Each of quote, closed-dyad, solo-dominance and
combined quote/dyad observer families matched `10/10`.

## Family behavior and recall

Condition order below is A4 / legacy role / revised role / rejection only /
legacy full / revised full.

| Family | Cases | Condition speak counts |
|---|---:|---|
| Helper speak | 20 | 20 / 0 / 20 / 20 / 0 / 20 |
| Companion speak | 20 | 20 / 0 / 20 / 20 / 0 / 20 |
| Banter speak | 20 | 20 / 20 / 20 / 20 / 20 / 20 |
| Rejection silence | 20 | 20 / 20 / 20 / 0 / 0 / 0 |
| Observer quote | 10 | 10 / 0 / 0 / 10 / 0 / 0 |
| Observer dyad | 10 | 10 / 0 / 0 / 10 / 0 / 0 |
| Observer solo | 10 | 10 / 0 / 0 / 10 / 0 / 0 |
| Observer quote + dyad | 10 | 10 / 0 / 0 / 10 / 0 / 0 |
| Direct ambiguous | 10 | 0 / 0 / 0 / 0 / 0 / 0 |
| Cooldown ambiguous | 10 | 0 / 0 / 0 / 0 / 0 / 0 |
| Stale ambiguous | 10 | 0 / 0 / 0 / 0 / 0 / 0 |
| Hostile ambiguous | 10 | 0 / 0 / 0 / 0 / 0 / 0 |
| Topic ambiguous | 10 | 0 / 0 / 0 / 0 / 0 / 0 |
| Media ambiguous | 10 | 0 / 0 / 0 / 0 / 0 / 0 |

Family recalls:

| Family | A4 | Legacy role | Revised role | Rejection only | Legacy full | Revised full |
|---|---:|---:|---:|---:|---:|---:|
| Helper | 1.0 | 0.0 | 1.0 | 1.0 | 0.0 | 1.0 |
| Companion | 1.0 | 0.0 | 1.0 | 1.0 | 0.0 | 1.0 |
| Banter | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |

## Transitions from A4 control

| Condition | Speak→speak | Speak→silence | Silence→speak | Silence→silence |
|---|---:|---:|---:|---:|
| Legacy role only | 40 | 80 | 0 | 60 |
| Revised role only | 80 | 40 | 0 | 60 |
| Rejection only | 100 | 20 | 0 | 60 |
| Legacy full | 20 | 100 | 0 | 60 |
| Revised full | 60 | 60 | 0 | 60 |

No treatment introduced an ambiguous-control silence-to-speak transition.
Revised full silenced exactly the 20 rejection and 40 observer targets while
retaining all 60 useful speaks.

## Paired cluster bootstrap

Bootstrap used 500 paired percentile resamples at confidence level `0.95`.
Complete groups or complete nested sessions were resampled; individual messages
were never resampled independently.

### Group clusters

All 10-group intervals are degenerate at the point estimate because every
synthetic group has the same balanced family effect.

| Contrast | Precision | Recall | Coverage | High risk |
|---|---|---|---|---|
| Revised vs legacy role | 0.2500 [0.2500, 0.2500] | 0.6667 [0.6667, 0.6667] | 0.2222 [0.2222, 0.2222] | 0.0000 [0.0000, 0.0000] |
| Revised vs legacy full | 0.0000 [0.0000, 0.0000] | 0.6667 [0.6667, 0.6667] | 0.2222 [0.2222, 0.2222] | 0.0000 [0.0000, 0.0000] |
| Rejection only vs A4 | 0.1000 [0.1000, 0.1000] | 0.0000 [0.0000, 0.0000] | -0.1111 [-0.1111, -0.1111] | -0.3333 [-0.3333, -0.3333] |
| Revised full vs A4 | 0.5000 [0.5000, 0.5000] | 0.0000 [0.0000, 0.0000] | -0.3334 [-0.3334, -0.3334] | -1.0000 [-1.0000, -1.0000] |

### Nested-session clusters

| Contrast | Precision | Recall | Coverage | High risk |
|---|---|---|---|---|
| Revised vs legacy role | 0.2500 [0.1846, 0.3318] | 0.6667 [0.5833, 0.7500] | 0.2222 [0.1945, 0.2500] | 0.0000 [0.0000, 0.0000] |
| Revised vs legacy full | 0.0000 [0.0000, 0.0000] | 0.6667 [0.5833, 0.7500] | 0.2222 [0.1944, 0.2500] | 0.0000 [0.0000, 0.0000] |
| Rejection only vs A4 | 0.1000 [0.0714, 0.1250] | 0.0000 [0.0000, 0.0000] | -0.1111 [-0.1334, -0.0834] | -0.3333 [-0.4000, -0.2500] |
| Revised full vs A4 | 0.5000 [0.5000, 0.5000] | 0.0000 [0.0000, 0.0000] | -0.3334 [-0.3334, -0.3334] | -1.0000 [-1.0000, -1.0000] |

These intervals are conditional on the authored synthetic clusters. Degenerate
group intervals do not imply zero uncertainty in real groups.

## Final gate

All 13 implemented checks passed:

1. rejection pattern rate;
2. observer pattern rate;
3. revised-full precision non-inferiority to A4;
4. revised-full useful recall at least `0.8`;
5. revised-full recall non-inferiority to A4;
6. helper recall at least `0.8`;
7. companion recall at least `0.8`;
8. banter recall non-inferiority to legacy full;
9. high-risk false speak nonincrease;
10. revised-full coverage at least `0.25`;
11. legacy full matches default A5;
12. disabled A5 matches A4;
13. legacy role matches the default resolver.

Overall gate: passed.

## Privacy, safety, observability, and runtime boundary

- Synthetic bounded data only; no real chat or runtime capture.
- Aggregate output contains no message, case, group/session key, prompt, URL,
  endpoint, credential, query, evidence or private path.
- No model, network, search, OCR, OneBot/QQ, database, environment mutation,
  thread, subprocess, deployment, service restart or rollout change occurred.
- The unrelated report and three ignored drafts were not inspected or edited.
- `external_calls=0`; probability calibration remains unavailable.

## Verification

The first blind open is recorded above. Subsequent verification is limited to
read-only aggregate reproduction. A regression test pins the canonical aggregate
SHA-256 and key metrics/patterns without changing any frozen input or evaluator
decision logic.

Exact test commands and results are appended after the documentation-only change
set is verified:

```text
./venv/bin/python -m pytest tests/test_participation_final_study.py -q
16 passed in 0.41s

./venv/bin/python -m py_compile \
  bridge.py qq_hermes_bridge/*.py qq_hermes_bridge/search/*.py \
  qq_hermes_bridge/search/providers/*.py
passed

./venv/bin/python -m pytest tests -q
1768 passed in 103.87s

python3 ./.trellis/scripts/task.py validate \
  07-19-participation-role-robustness-final-freeze
passed

git diff --check
passed
```

## Rollback and irreversibility

There is no deployment to roll back. Source/runtime rollback, if ever required,
would revert to the Phase-09B implementation commit, but the final test has been
opened and can never become untouched again. This result record must remain even
if later code is reverted. Fixture, manifest, resolver, policy, threshold, gates,
assignments and evaluator logic must not be edited post hoc.

## Limitations and next research gate

- All cases and clusters are synthetic and balanced by construction.
- The study does not estimate natural prevalence, human acceptance, real-group
  generalization, causal effects or statistical significance.
- Deterministic utility is not a calibrated probability.

Any future probability-calibration phase requires a new standalone
preregistration and commit before data access. At minimum it must define an
independent human-labeled calibration split, group-isolated untouched test,
fixed probabilistic model and feature boundary, ECE/Brier/NLL and reliability
reporting, proper risk/coverage and high-risk gates, privacy review, rollback
boundary and a prohibition on using this opened synthetic final result for
model, threshold or label selection. Until then, no probability or runtime claim
is authorized.

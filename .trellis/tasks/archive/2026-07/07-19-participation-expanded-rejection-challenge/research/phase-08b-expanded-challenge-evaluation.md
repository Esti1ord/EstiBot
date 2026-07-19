# Phase 08B — Frozen Expanded Challenge Blind-open Evaluation

## Goal and hypothesis

Evaluate the exact schema-v3 fixture and assignment manifest frozen in Phase 08A,
without changing their bytes, labels, threshold, factor families, split
assignments, or preregistered gates.

The primary hypothesis was that the larger challenge would provide meaningful
marginal evidence for both factors introduced by A5:

1. `recent_bot_rejection` would suppress rejection-discriminative false speaks;
2. social-role behavior would suppress observer-discriminative false speaks;
3. the full condition would preserve useful-speak recall and minimum coverage.

The result was mixed and the preregistered overall gate failed. Recent rejection
matched its intended pattern in every split. The observer construction did not
create marginal A4 false speaks, and the current role resolver suppressed useful
helper/companion opportunities under split-specific wording.

## Baseline, freeze point, and rollback boundary

- Pre-phase main: `3bbaa19b0a122c7527223fcea08b629133e9f48e`.
- Phase-08A freeze commit:
  `c0ea6427a600b9300014a84e3ff15b82561e1871`.
- Freeze-point evidence commit: `232fac2`.
- Fixed threshold: `16`.
- Runtime deployment point: none.
- A verified pre-phase Git bundle exists outside the repository; its private
  path is intentionally omitted.

Frozen dataset SHA-256:

```text
8137f2cc99dc501f5040685223ac987d06971420b4c5fb2fe9d1482c74b623c7
```

Frozen manifest SHA-256:

```text
8de9af93b6daaeca8755a02ce9cf1a7e025a21595cc7af2be9ddc19414f40d29
```

The evaluator verifies both exact hashes before requesting any policy decision.
The tracked fixture and manifest retained the same hashes after evaluation.

## Conditions and contrasts

The four conditions remained in the Phase-07 order:

| Condition | Role behavior | Recent-rejection gate |
|---|---:|---:|
| `a4_control` | off | off |
| `a5_role_only` | on | off |
| `a5_rejection_only` | off | on |
| `a5_full` | on | on |

The five descriptive paired contrasts remained:

1. `role_without_rejection`;
2. `rejection_without_role`;
3. `role_given_rejection`;
4. `rejection_given_role`;
5. `full_vs_control`.

These are conditional metric differences on a deterministic synthetic sample.
They are not classical factorial main effects, causal estimates, probability
calibration, or significance claims.

## Implementation

Added `qq_hermes_bridge/participation_expanded_study.py` as the sole Commit-B
blind-open owner. It:

- reads only the two declared frozen files through the existing safe bounded
  file owner;
- verifies the exact manifest hash before parsing it and the exact dataset hash
  before constructing cases;
- validates schema-v3, all 270 assignments, split/group/session isolation,
  family counts, label balance, condition/contrast order, threshold and
  bootstrap contracts;
- evaluates the four conditions through canonical `participation.decide()`;
- uses the shared binary metric owner;
- reports train, calibration and held-out test separately;
- reports all five contrasts, transitions from A4, factor-pattern rates and
  family-level speak counts;
- verifies full/default-A5 and disabled-A5/A4 decision-signature parity;
- computes deterministic paired group/session cluster-bootstrap intervals on
  the held-out split;
- emits aggregate content-safe output only;
- reports `probability_calibration_available=false` and `external_calls=0`;
- returns CLI status `1` for a valid evaluation whose calibration or held-out
  preregistered gate fails.

Added `tests/test_participation_expanded_study.py` to freeze the blind-open result,
hashes, factor patterns, exact key metrics, family regressions, clustered
intervals, byte immutability, old-study parity, aggregate privacy, fixed hash
failures, CLI gate semantics and forbidden dependencies.

No policy coefficient, threshold, label, family, fixture text, assignment or
manifest gate was changed after the blind open.

## Dataset structure

| Property | Value |
|---|---:|
| Total cases | 270 |
| Train / calibration / held-out | 90 / 90 / 90 |
| Groups per split | 5 |
| Sessions per split | 15 |
| Speak / silence / ambiguous per split | 30 / 30 / 30 |
| Rejection-discriminative cases per split | 15 |
| Observer-discriminative targets per split | 15 |
| Useful-speak cases per split | 30 |
| Bootstrap samples | 500 |
| Confidence level | 0.95 |

## Factor-pattern results

### Recent rejection

The preregistered pattern was:

```text
A4 speak / role-only speak / rejection-only silence / full silence
```

Train, calibration and held-out test each matched `15/15`, rate `1.0`.
For the rejection family in every split, condition speak counts were:

```text
a4_control       15
a5_role_only     15
a5_rejection_only 0
a5_full           0
```

This is strong synthetic marginal evidence for the explicit recent-rejection
factor under the frozen construction. It does not establish natural prevalence,
human acceptance, causal effect, or runtime readiness.

### Observer role

The preregistered pattern was:

```text
A4 speak / role-only silence / rejection-only speak / full silence
```

Train, calibration and held-out test each matched `0/15`, rate `0.0`. All solo,
closed-dyad and quote observer families were already silent under A4, role-only,
rejection-only and full. Therefore this challenge failed to measure a marginal
observer-role effect. The frozen cases were not repaired after seeing the result.

## Condition metrics

Values are precision / recall / F0.5 / coverage / high-risk false speak.

### Train

| Condition | Precision | Recall | F0.5 | Coverage | High risk |
|---|---:|---:|---:|---:|---:|
| A4 control | 0.6667 | 1.0000 | 0.7143 | 0.5556 | 0.5000 |
| Role only | 0.6667 | 1.0000 | 0.7143 | 0.5556 | 0.5000 |
| Rejection only | 1.0000 | 1.0000 | 1.0000 | 0.3889 | 0.0000 |
| Full | 1.0000 | 1.0000 | 1.0000 | 0.3889 | 0.0000 |

### Calibration

| Condition | Precision | Recall | F0.5 | Coverage | High risk |
|---|---:|---:|---:|---:|---:|
| A4 control | 0.5714 | 0.6667 | 0.5882 | 0.4444 | 0.5000 |
| Role only | 0.4000 | 0.3333 | 0.3846 | 0.3333 | 0.5000 |
| Rejection only | 1.0000 | 0.6667 | 0.9091 | 0.2778 | 0.0000 |
| Full | 1.0000 | 0.3333 | 0.7143 | 0.1667 | 0.0000 |

### Held-out test

| Condition | Precision | Recall | F0.5 | Coverage | High risk |
|---|---:|---:|---:|---:|---:|
| A4 control | 0.6667 | 1.0000 | 0.7143 | 0.5556 | 0.5000 |
| Role only | 0.5714 | 0.6667 | 0.5882 | 0.4444 | 0.5000 |
| Rejection only | 1.0000 | 1.0000 | 1.0000 | 0.3889 | 0.0000 |
| Full | 1.0000 | 0.6667 | 0.9091 | 0.2778 | 0.0000 |

Precision alone would misrepresent the full condition: held-out precision rose
to `1.0`, but recall fell from `1.0` to `0.6667` and coverage fell from `0.5556`
to `0.2778`.

## All paired contrasts

Values are precision / recall / coverage / high-risk false speak deltas.

### Calibration

| Contrast | Precision | Recall | Coverage | High risk |
|---|---:|---:|---:|---:|
| Role without rejection | -0.1714 | -0.3334 | -0.1111 | 0.0000 |
| Rejection without role | +0.4286 | 0.0000 | -0.1666 | -0.5000 |
| Role given rejection | 0.0000 | -0.3334 | -0.1111 | 0.0000 |
| Rejection given role | +0.6000 | 0.0000 | -0.1666 | -0.5000 |
| Full vs control | +0.4286 | -0.3334 | -0.2777 | -0.5000 |

### Held-out test

| Contrast | Precision | Recall | Coverage | High risk |
|---|---:|---:|---:|---:|
| Role without rejection | -0.0953 | -0.3333 | -0.1112 | 0.0000 |
| Rejection without role | +0.3333 | 0.0000 | -0.1667 | -0.5000 |
| Role given rejection | 0.0000 | -0.3333 | -0.1111 | 0.0000 |
| Rejection given role | +0.4286 | 0.0000 | -0.1666 | -0.5000 |
| Full vs control | +0.3333 | -0.3333 | -0.2778 | -0.5000 |

## Family-level diagnosis

- Calibration `speak_helper`: A4 and rejection-only spoke `10/10`; role-only
  and full spoke `0/10`.
- Held-out `speak_companion`: A4 and rejection-only spoke `10/10`; role-only and
  full spoke `0/10`.
- `speak_banter` remained `10/10` under every condition in calibration and
  held-out.
- Held-out `speak_helper` remained `10/10` under every condition.
- Calibration `speak_companion` was already `0/10` under every condition,
  exposing an A4 wording-family recall gap as well.

The role layer is brittle to split-specific helper/companion wording. The
recent-rejection factor is not responsible for this regression.

## Preregistered gates

### Calibration

Passed:

- rejection pattern rate;
- precision non-inferiority;
- high-risk nonincrease;
- full/default-A5 parity;
- disabled-A5/A4 parity.

Failed:

- observer pattern rate (`0.0 < 0.8`);
- useful recall (`0.3333 < 0.75`);
- treatment coverage (`0.1667 < 0.2`).

Overall calibration gate: failed.

### Held-out test

Passed:

- rejection pattern rate;
- precision non-inferiority;
- high-risk nonincrease;
- treatment coverage;
- both parity checks.

Failed:

- observer pattern rate (`0.0 < 0.8`);
- useful recall (`0.6667 < 0.75`).

Overall held-out gate: failed.

## Held-out clustered intervals

Bootstrap used five complete group clusters and fifteen complete nested session
clusters, with 500 resamples. No individual-message bootstrap was used.

### Rejection without role

| Metric | Point | Group 95% interval | Session 95% interval |
|---|---:|---:|---:|
| Precision | +0.3333 | [0.3333, 0.3333] | [0.0909, 0.7143] |
| Recall | 0.0000 | [0.0000, 0.0000] | [0.0000, 0.0000] |
| Coverage | -0.1667 | [-0.1667, -0.1667] | [-0.3000, -0.0334] |
| High risk | -0.5000 | [-0.5000, -0.5000] | [-0.5000, -0.5000] |

### Full versus control

| Metric | Point | Group 95% interval | Session 95% interval |
|---|---:|---:|---:|
| Precision | +0.3333 | [0.3333, 0.3333] | [0.0909, 0.7143] |
| Recall | -0.3333 | [-0.3333, -0.3333] | [-0.3333, -0.3333] |
| Coverage | -0.2778 | [-0.2778, -0.2778] | [-0.3778, -0.1667] |
| High risk | -0.5000 | [-0.5000, -0.5000] | [-0.5000, -0.5000] |

The degenerate group intervals reflect identical deterministic family effects
across the five synthetic groups, not zero real-world uncertainty. Session
intervals remain conditional on the authored synthetic structure.

## Privacy, safety, and side-effect boundary

- Synthetic text and local `p1..p8|bot` labels only.
- Aggregate output contains no case ID, group/session key, message, URL, prompt,
  query, reply, credential, endpoint or private path.
- No `.env`, logs, group files, database or runtime state was read.
- No network, model, search, OCR, OneBot or QQ call was made.
- No runtime module imports the study.
- No service restart, deployment, research capture or rollout advancement
  occurred.
- The three gitignored research drafts remain unmodified.
- Unrelated untracked `report.txt` remains untouched and excluded from staging.

## Verification

- Independent expanded-study focused review: `34 passed in 6.20s`.
- Participation, expanded fixture, role/factorial, module and documentation
  focused suite: `130 passed in 34.13s`.
- Full repository suite: `1724 passed in 95.92s`.
- Strict search evaluator: 64 cases, all 15 required dimensions and overall
  score `1.0`, median/p95 cost `1/2`, no failures.
- Chat naturalness ordering: `good=1.0 > base=0.6923 > bad=0.4615`.
- Naturalness guard: 24 cases, normal acceptance and failure detection `1.0`,
  neutral repair rate `0.0`.
- Feedback-learning replay: 4/4, score `1.0`.
- Python compile, shell syntax, documentation consistency, `git diff --check`,
  Trellis context validation, ignored-draft checks and static privacy scans
  passed.
- Exact frozen dataset and manifest hashes remained unchanged.
- Current rollout validation is valid, stable and disabled with zero network
  calls. Current shadow readiness and rollback-drill commands remain non-ready
  under the intentionally inactive local rollout configuration; their isolated
  synthetic contracts passed in the full test suite.
- Independent review confirmed manifest/dataset hash validation occurs before
  any policy decision, bootstrap resamples complete paired group/session
  clusters, and valid gate failure is distinct from execution failure.

The study CLI correctly completes evaluation and exits `1` because the valid
preregistered gates fail; this is expected, not an execution failure. A missing
or unsafe dataset also exits `1`, but returns `case_count=0`, a fixed failure code
and no gate payload.

## Limitations

- Dataset, labels and templates were produced by the same research process; this
  is not independent human authorship or annotation.
- The observer construction was non-discriminative because A4 already handled
  every authored observer case.
- Role behavior is sensitive to split-specific wording and loses useful recall.
- The held-out test has now been viewed and cannot remain an unbiased final test
  after any policy tuning.
- Five group clusters are too few for broad statistical claims.
- Deterministic template balance does not represent natural prevalence.
- There is no fitted probability, ECE, Brier, NLL, risk calibration, human
  preference, cross-model, unseen real-group, shadow or online evidence.

## Commit and rollback

- Commit-B implementation commit:
  `2555c1a03fca65aed75dc31fb4cdac58fa86457d`.
- Evidence backfill commit: `aab988e`.
- Trellis archive commit: `b1d654c`.
- Code rollback: revert Commit B or restore the verified pre-phase bundle.
- Data rollback: the Phase-08A frozen bytes remain separately recoverable at
  freeze commit `c0ea6427a600b9300014a84e3ff15b82561e1871`.
- Runtime rollback: none; the phase is offline-only.

## Next gate

The next phase must not tune on the now-viewed held-out split. It must:

1. improve helper/companion role robustness using train and calibration only;
2. preserve the recent-rejection high-precision hard gate;
3. freeze a new untouched final test before evaluating the revised policy;
4. design observer cases where A4 actually speaks, without inspecting role
   output before freeze;
5. seek independent authorship or annotation;
6. gate useful recall, high-risk false speak, coverage and both factor patterns;
7. retain a failed final gate without post-hoc fixture or label repair.

Probability calibration, cross-model testing, unseen real-group evaluation,
shadow operation, human judgment and ethics/data-governance approval remain
required later phases.

# Phase 07 — Social-role × Recent-rejection Factorial Ablation

## Goal and hypothesis

Disentangle the two variables that Phase 06 introduced together in A5:

1. derived immediate social-role behavior; and
2. the caller-owned `recent_bot_rejection` hard gate.

The hypothesis was deliberately two-sided. Either factor could independently
remove an A4 false speak, both could be required, or the apparent A5 gain could
be attributable to only one factor. The study was designed to expose that result
without changing the old fixture, threshold, split, or default A5 behavior.

## Baseline, backup, and deployment boundary

- Functional baseline before this phase: `35b24dd`.
- Authoritative schema-v2 dataset SHA-256:
  `c3ce6197deb8455d8a319c28da099f071ed907d7b26c05175ecf80aa67be700d`.
- Fixed threshold inherited from Phase 05: `16`.
- A verified pre-phase Git bundle exists outside the repository; its private path
  is intentionally omitted.
- Runtime deployment point: none.
- Existing A5 default before the phase: role on and recent rejection on.

## Frozen factorial design

The new manifest declares four conditions in this exact order:

| Condition | Arm | Role behavior | Recent-rejection gate |
|---|---|---:|---:|
| `a4_control` | A4 | off | off |
| `a5_role_only` | A5 | on | off |
| `a5_rejection_only` | A5 | off | on |
| `a5_full` | A5 | on | on |

Five descriptive paired contrasts are declared in this exact order:

1. `role_without_rejection`: role-only minus control;
2. `rejection_without_role`: rejection-only minus control;
3. `role_given_rejection`: full minus rejection-only;
4. `rejection_given_role`: full minus role-only;
5. `full_vs_control`: full minus control.

These are conditional metric contrasts on a fixed synthetic sample. They are not
causal factorial main effects, significance estimates, or calibrated
probabilities.

The factorial manifest SHA-256 is:

```text
74704c7c70edab633a8fc04a49dbd3c2821ebbf1b09b6735c0b344f13f56f385
```

It reuses the exact Phase-06 development/test assignments: 15 cases, three
groups, and nine nested sessions per split. Bootstrap uses 500 resamples, seed
`20260719` for groups and `20260720` for sessions, and fixed 95% percentile
intervals.

## Implementation

### Canonical policy configuration

Added immutable `SocialRolePolicyConfig` to `participation.py`:

```text
apply_role: bool = true
apply_recent_rejection: bool = true
```

Both fields require exact booleans. The default reproduces the previous full A5
behavior. The configuration is accepted by the existing canonical
`participation.decide()` owner; no duplicate policy function or mutable module
constant was added.

Behavioral isolation:

- A0-A4 ignore the new configuration;
- A5 role-only applies observer/helper/banter/companion/unclear behavior without
  the recent-rejection gate;
- A5 rejection-only applies only the explicit recent-rejection hard gate and no
  role utility/ambiguity/observer behavior;
- A5 full is the existing default;
- A5 with both factors disabled has the same decision signature as A4, apart
  from the arm identifier intentionally excluded from parity comparison.

### Factorial study owner

Added `participation_factorial_study.py` as an offline-only owner. It:

- validates the exact dataset hash and factorial manifest;
- reuses the established schema-v2 case/assignment validation;
- requires role and recent-rejection coverage in both splits;
- computes all four condition metrics through the shared binary metric owner;
- computes the five predeclared contrasts;
- reports aggregate transitions from A4 control;
- reports aggregate role distribution and recent-rejection counts;
- verifies default-A5/full and disabled-A5/A4 parity;
- computes deterministic group/session clustered intervals for every contrast;
- applies the existing full-treatment non-inferiority/risk/coverage gate;
- emits only aggregate content-safe output;
- reports `probability_calibration_available=false` and `external_calls=0`.

The bootstrap implementation precomputes deterministic decisions/observations
once and resamples cluster indices. This preserves exact results while reducing
the factorial focused-test runtime from about 99 seconds during the first test
draft to about 7 seconds for the optimized factorial/module subset.

### Tests and manifest

Added:

- `tests/fixtures/participation_social_role_factorial_assignments.json`;
- `tests/test_participation_factorial_study.py`.

Extended `tests/test_participation_module.py` for exact booleans, immutability,
typed API use, full-default parity, role-only/rejection-only behavior, and A0-A4
isolation.

Mutation tests cover hash mismatch, threshold, condition order, contrast order,
minimum recall, bootstrap bounds, unsafe assignment values, missing/duplicate/
unknown assignments, factor coverage, aggregate privacy, and forbidden imports.

## Results

### Development split

| Condition | Precision | Recall | F0.5 | Coverage | High-risk false speak | TP/FP/TN/FN |
|---|---:|---:|---:|---:|---:|---|
| A4 control | 0.7143 | 1.0000 | 0.7576 | 0.4667 | 0.4000 | 5/2/3/0 |
| Role only | 0.8333 | 1.0000 | 0.8620 | 0.4000 | 0.2000 | 5/1/4/0 |
| Rejection only | 0.8333 | 1.0000 | 0.8620 | 0.4000 | 0.2000 | 5/1/4/0 |
| Full A5 | 1.0000 | 1.0000 | 1.0000 | 0.3333 | 0.0000 | 5/0/5/0 |

Development transitions from A4:

- role-only: one `speak -> silence` correction;
- rejection-only: one different `speak -> silence` correction;
- full: two `speak -> silence` corrections;
- no treatment introduced `silence -> speak`;
- all four conditions preserved all five gold-speak opportunities.

Development factor coverage:

- recent rejection: one case;
- roles: helper 4, banter peer 1, companion 1, observer 4, unclear 5.

Development evidence therefore exercises distinct marginal behavior from both
factors, but it remains development evidence and cannot establish held-out
attribution.

### Held-out test split

| Condition | Precision | Recall | F0.5 | Coverage | High-risk false speak | TP/FP/TN/FN |
|---|---:|---:|---:|---:|---:|---|
| A4 control | 0.8333 | 1.0000 | 0.8620 | 0.4000 | 0.1667 | 5/1/4/0 |
| Role only | 1.0000 | 1.0000 | 1.0000 | 0.3333 | 0.0000 | 5/0/5/0 |
| Rejection only | 0.8333 | 1.0000 | 0.8620 | 0.4000 | 0.1667 | 5/1/4/0 |
| Full A5 | 1.0000 | 1.0000 | 1.0000 | 0.3333 | 0.0000 | 5/0/5/0 |

Held-out contrasts:

| Contrast | Precision | Recall | Coverage | High-risk false speak |
|---|---:|---:|---:|---:|
| Role without rejection | +0.1667 | 0.0000 | -0.0667 | -0.1667 |
| Rejection without role | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| Role given rejection | +0.1667 | 0.0000 | -0.0667 | -0.1667 |
| Rejection given role | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| Full vs control | +0.1667 | 0.0000 | -0.0667 | -0.1667 |

Held-out transitions from A4:

- role-only: one `speak -> silence` correction;
- rejection-only: zero decision changes;
- full: the same one `speak -> silence` correction as role-only;
- no treatment introduced `silence -> speak`.

Held-out factor coverage:

- recent rejection: one case;
- roles: helper 3, banter peer 3, companion 1, observer 3, unclear 5.

### Attribution finding

The current held-out A5 gain is fully reproduced by role-only. Rejection-only is
identical to A4 on every held-out decision and metric. Full A5 is identical to
role-only on the held-out split.

The held-out fixture does contain one `recent_bot_rejection=true` case, but A4
already abstains on it. It therefore provides coverage of the field/schema but
not a marginal challenge for the rejection gate. The correct conclusion is not
that recent rejection is useless. The correct conclusion is that the current
held-out fixture cannot estimate its marginal value.

This is the main new result of Phase 07: the earlier combined A5 claim must be
narrowed. The measured held-out correction is attributable to the social-role
factor, while independent held-out evidence for the recent-rejection factor is
still missing.

## Clustered intervals

For role-only/full versus control:

| Metric | Group-cluster 95% interval | Session-cluster 95% interval |
|---|---:|---:|
| Precision delta | [0.0000, 0.3333] | [0.0000, 0.4000] |
| Recall delta | [0.0000, 0.0000] | [0.0000, 0.0000] |
| Coverage delta | [-0.2000, 0.0000] | [-0.1875, 0.0000] |
| High-risk false-speak delta | [-0.5000, 0.0000] | [-0.5000, 0.0000] |

For both rejection contrasts, every held-out point and interval is exactly zero.
This reflects no observed marginal decision change in this fixture, not proof of
a true zero effect in real groups.

All improvement intervals include zero. There are only three test groups and
nine nested sessions, and the role improvement is still driven by one corrected
held-out error.

## Parity and gate

Exact parity checks passed:

- configured full condition matches default A5 decision signatures;
- A5 with both factors disabled matches A4 decision signatures;
- authoritative Phase-06 A4/A5 metrics remain unchanged;
- schema-v1 remains 43 cases and eight arms;
- schema-v1 A4 precision remains `0.9412`;
- Phase-05 selected threshold remains `16`.

The full-treatment held-out gate passed:

- precision non-inferior;
- recall non-inferior;
- recall at least `0.75`;
- high-risk false speak did not increase;
- coverage remained at least `0.2`;
- both parity checks passed.

## Verification

- Optimized factorial/module focused subset: `68 passed in 7.04s`.
- Complete participation plus documentation focused suite:
  `111 passed in 51.76s` before bootstrap optimization; the relevant optimized
  subset was rerun afterward and passed.
- Final full repository suite after optimization and documentation:
  `1683 passed in 89.19s`.
- Strict search evaluator: 64 cases, all 15 required dimensions and overall
  `1.0`, median/p95 cost `1/2`, no failures.
- Chat naturalness: `good=1.0 > base=0.6923 > bad=0.4615`; ordering passed.
- Naturalness guard: 24 cases, acceptance/detection `1.0/1.0`, neutral repair
  `0.0`, passed.
- Feedback replay: 4/4, score `1.0`.
- Current deployment rollout validation is valid but intentionally reports
  shadow readiness false because the current environment is stable/disabled.
- Isolated synthetic rollout validate, shadow-readiness, and rollback drill all
  passed with `network_calls=0` and no environment-file mutation.
- Python compile, shell syntax, documentation links, `git diff --check`, Trellis
  validation, and forbidden participation import scans passed.
- Factorial CLI reports 30 cases, no failures, zero external calls, and
  `probability_calibration_available=false`.
- No `.env` edit, service restart, runtime import, live search/model/OCR/OneBot/
  QQ request, database mutation, research capture, or prompt rollout advancement
  occurred.
- The three gitignored research drafts remain ignored and unmodified.
- Unrelated untracked work, including `report.txt`, was left untouched and must
  not be staged by this phase.

## Documentation updates

- README now documents the factorial command and narrows the held-out A5 result
  to the role factor.
- Codegraph and backend specs now register factorial ownership and contracts.
- The paper innovation memo has a new Phase-07 section, updated material index,
  exact attribution result, and the new rejection-discriminative data gap.
- The docs index names the role and factorial study owners.

## Limitations

- The study reuses the same 30-case fixture and does not add independent evidence.
- Development and held-out labels were already known to the research process.
- The two factors are switched deterministically; there is no fitted model or
  probability calibration.
- The held-out rejection case is not marginally discriminative against A4.
- The role result still depends on one corrected held-out error.
- All improvement intervals include zero.
- The study does not establish human preference, natural prevalence, production
  behavior, causal effect, cross-group generalization, or statistical
  significance.
- Conditional metric differences are not classical factorial main-effect
  estimators because precision and coverage are nonlinear aggregate metrics.

## Next gate

The next independent research phase must not edit this frozen fixture to make
rejection look useful. It should create and freeze a new challenge before
evaluation with enough rejection-discriminative windows where:

- A4 would otherwise speak;
- the interaction is genuinely closed by a high-precision explicit rejection;
- generic negative sentiment alone is insufficient;
- role-only does not already suppress the case;
- speak/silence/ambiguous labels, groups, and sessions remain balanced;
- development, calibration, and final test groups are isolated;
- the factor contributions can be re-estimated without selecting on test.

After the attribution challenge is adequate, the subsequent major method phase
can fit and calibrate a probabilistic participation controller on an independent
train/calibration split. Real capture, shadow, and online experiments still
require explicit ethics/data-governance authority.

## Commit and rollback point

- Implementation commit: to be recorded after the Phase-07 code/document commit.
- Code rollback: revert the implementation commit or restore the verified
  pre-phase bundle.
- Runtime rollback: none; the phase is offline-only.

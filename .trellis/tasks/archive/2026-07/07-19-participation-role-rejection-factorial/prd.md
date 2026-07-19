# Participation Social-role × Recent-rejection Factorial Ablation

## Goal

Disentangle the two variables currently introduced together by A5: the derived
immediate social role and the caller-owned recent-bot-rejection gate. Implement a
fixed-threshold 2×2 offline factorial study without changing existing A5 default
behavior, schema-v1 compatibility, runtime behavior, or the authoritative role
challenge fixture.

## Baseline and backup

- Functional baseline: `35b24dd`.
- Frozen dataset SHA-256:
  `c3ce6197deb8455d8a319c28da099f071ed907d7b26c05175ecf80aa67be700d`.
- Frozen threshold: `16`.
- A verified pre-phase Git bundle exists outside the repository; its private path
  must not be recorded in tracked files.
- Runtime deployment point: none.

## Conditions

Evaluate the same candidate and snapshot under four declared conditions:

1. `a4_control`: A4; role off, rejection off.
2. `a5_role_only`: A5 role behavior on, recent-rejection gate off.
3. `a5_rejection_only`: A5 recent-rejection gate on, role behavior off.
4. `a5_full`: current A5 default; role and recent rejection both on.

The study must report these predeclared contrasts:

- role without rejection: `role_only - control`;
- rejection without role: `rejection_only - control`;
- role given rejection: `full - rejection_only`;
- rejection given role: `full - role_only`;
- full treatment: `full - control`.

Contrasts are descriptive paired metric deltas, not causal main effects or
probability-calibrated estimates.

## Implementation requirements

- Add an immutable, exactly typed social-role treatment configuration to the
  canonical `participation.decide()` path.
- Existing calls default to the current full A5 behavior byte-for-behavior.
- A0-A4 decisions must ignore changes in the treatment configuration.
- Do not add new runtime imports, network/model/search/OCR/OneBot/QQ/storage
  access, probability fields, ECE/Brier claims, or message-level logging.
- Add `participation_factorial_study.py` as a separate aggregate-only owner.
- Add a separately versioned manifest pinned to the authoritative schema-v2
  fixture, fixed threshold, condition order, split assignments, contrast order,
  and group/session bootstrap settings.
- Reuse the already frozen development/test groups and sessions; do not alter the
  source fixture or mine a new threshold.
- Report per-condition metrics, declared paired contrasts, aggregate transition
  counts, role/rejection coverage, deterministic group/session clustered
  intervals for every contrast, and a fail-closed full-treatment reproduction
  gate.
- Full treatment must reproduce the authoritative A5 metrics exactly; control
  must reproduce authoritative A4 metrics exactly.

## Validation requirements

- Configuration exact types, immutability, repr safety, and earlier-arm
  isolation.
- Existing A5 default parity and existing schema-v1/v2 study parity.
- Exact dataset hash and manifest pinning.
- Complete assignments with no group/session leakage.
- Fixed threshold, condition/contrast order, bootstrap bounds, rejection/role
  coverage, and aggregate-only output.
- Mutation/error tests with fixed content-safe failure codes.
- Forbidden import/side-effect scans.
- Focused participation tests, full pytest, strict search evaluator,
  naturalness/guard/feedback gates, compile, shell syntax, diff, docs, and
  ignored-draft checks.

## Research record

Write a new task-local research document containing the implementation steps,
exact conditions, manifest/hash, test commands, development and held-out values,
all clustered intervals, interpretation, limitations, rollback, and next gate.

## Acceptance criteria

- [x] The 2×2 treatment configuration is implemented without changing default
  A5, A0-A4, schema-v1, or runtime behavior.
- [x] The factorial manifest/study is hash-pinned, deterministic, aggregate-only,
  and fail-closed.
- [x] All four conditions and five declared contrasts are evaluated on the frozen
  development/test split at threshold 16.
- [x] Exact focused/full/offline gate evidence is recorded.
- [x] Results explicitly distinguish attribution from broader generalization and
  probability calibration claims.
- [x] Code, tests, specs/docs, and the new research record are committed and the
  task archived.

## Out of scope

- New or edited synthetic messages/labels.
- Threshold selection, classifier fitting, probability calibration, real-data
  capture, runtime shadow, service restart, deployment, or online experiments.
- Editing the three gitignored research drafts.

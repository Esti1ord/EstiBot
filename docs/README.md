# Documentation index

## Architecture

- [codegraph.md](codegraph.md) — canonical module ownership, data flow, trust,
  persistence, external-call and rollback graph.
- [../README.md](../README.md) — project overview, deployment, configuration and
  operator-facing commands.

## Prompt, style and rollout

- [group-chat-prompt-evolution-plan.md](group-chat-prompt-evolution-plan.md) —
  Phase 0–10 implementation manual and dependency order.
- [group-chat-prompt-evolution-implementation-audit.md](group-chat-prompt-evolution-implementation-audit.md)
  — implemented contracts, offline evidence and current Stage 0 acceptance state.
- [group-chat-style-admin-controls.md](group-chat-style-admin-controls.md) —
  authenticated style/persona administration.
- [prompt-rollout-operations.md](prompt-rollout-operations.md) — Stage 0
  deployment, inspection, promotion and rollback operations.
- [prompt-rollout-release-gates.md](prompt-rollout-release-gates.md) — tracked
  aggregate release and blind A/B thresholds.
- [chat-naturalness-human-ab-rubric.md](chat-naturalness-human-ab-rubric.md) —
  human rating rubric; synthetic fixtures are not human evidence.

## Participation research

- [paper-innovation-social-role-participation.md](paper-innovation-social-role-participation.md)
  — paper-oriented innovation memo for role-conditioned, risk-sensitive group-chat
  participation and abstention.
- `qq_hermes_bridge/participation.py` — pure candidate eligibility, A0–A5
  feature snapshots, frozen baselines and deterministic ablation arms.
- `qq_hermes_bridge/participation_eval.py` — strict aggregate-only evaluator for
  the tracked synthetic participation fixture.
- `qq_hermes_bridge/participation_role_study.py` — fixed-threshold paired A4/A5
  role challenge.
- `qq_hermes_bridge/participation_factorial_study.py` — fixed-threshold 2×2
  attribution of social-role and recent-rejection factors.
- `qq_hermes_bridge/participation_expanded_fixture.py` — deterministic byte
  generation/check for the frozen 270-case schema-v3 challenge.
- `qq_hermes_bridge/participation_expanded_study.py` — exact-hash blind-open
  evaluation with four conditions, five contrasts, factor/family diagnostics,
  failed preregistered gates and held-out group/session clustered intervals.
- `qq_hermes_bridge/participation_final_fixture.py` — deterministic generation
  and byte verification for the untouched 180-case schema-v4 final test. Its
  authoring check calls only A4 at threshold 16 for rejection/observer targets;
  the six later conditions and four contrasts remain unopened.
- `qq_hermes_bridge/participation_role_robustness_study.py` — exact-hash,
  train/calibration-only six-condition selection. Its byte-prefix loader stops
  before the Phase-08 held-out cases and fails on held-out assignments/candidates.
- `qq_hermes_bridge/participation_final_study.py` — preregistered schema-v4 hash,
  manifest, six-condition, gate and clustered-interval evaluator. Phase-09B tests
  exercise only pre-decision hash failures and internal synthetic units.
- Phase-08B found the rejection pattern at `15/15` in train, calibration and
  held-out test, while the observer pattern was `0/15` because A4 was already
  silent. Calibration failed observer/recall/coverage; held-out failed observer/
  recall. The frozen data was not repaired, and the opened held-out split is no
  longer an unbiased future final test.
- Phase-09A froze a new disjoint final fixture before revised-role development:
  10 groups, 30 nested sessions, balanced 60/60/60 labels, exact dataset hash
  `1ba50462125af04684b4e24c4577447c82574e0bc8bbe99eeb734320344b2253`
  and manifest hash
  `2a4ee3f4e599425689656aca08d2492343a3bf065faa95d04a17f68a0414200c`.
  No A5 or full-condition output has been run on these frozen bytes.
- Phase-09B selected the explicit revised resolver on old train/calibration only.
  Calibration revised-full reached precision/recall `1.0/1.0`, helper/companion/
  banter recall `1.0/1.0/1.0`, high-risk false speak `0.0`, coverage `0.3889`,
  and rejection pattern `15/15`; every frozen advancement gate passed. The old
  held-out split and schema-v4 final test remain unopened by this phase.
- Phase-09C then performed the single committed blind open. Revised full reached
  precision/recall/F0.5 `1.0/1.0/1.0`, helper/companion/banter recall `1.0`,
  rejection/observer patterns `20/20` and `40/40`, and all 13 gates passed. The
  canonical aggregate hash is
  `42d48d2a14a0fb6e468ec5102957c7f1187a4a96d27d84826519bc608a1a9991`.
  This is synthetic final evidence only, not runtime, real-group, probability or
  human-preference evidence. The opened final artifact is now read-only forever.
- Detailed implementation records live as separate documents under the active
  Trellis research task. The runtime currently does not import this research
  lane, and no real-message capture or challenger sending is enabled.

## Search

- [search-v2-final-audit-report.md](search-v2-final-audit-report.md) — final v2
  architecture and verification summary.
- [search-v2-cutover-rollback.md](search-v2-cutover-rollback.md) — deployment and
  immutable-artifact rollback procedure.
- [search-architecture-refactor-plan.md](search-architecture-refactor-plan.md) —
  historical implementation plan and design rationale.

Intermediate phase notes, the retired v1 configuration rollback, and
point-in-time canary/cutover reports are not retained here after the final audit.
The canary tool remains the canonical way to generate a fresh bounded report
when a new live verification is explicitly required.

## Maintenance and audit

- [main-delta-31cc126-to-3025017.md](main-delta-31cc126-to-3025017.md) — audited
  change report for the latest participation/direct-reply research increment.
- [improvements.md](improvements.md) — still-open deferred engineering work;
  these items remain because the repository has no tracked dependency lock and
  runtime decomposition is not complete.

Retention is based on current ownership and operational value, not file age
alone. A document may be removed when it describes only a completed intermediate
phase, has been superseded by a canonical final document or archived Trellis
record, and has no current tracked consumer. Current architecture, active
research manuals, final audits, rollback procedures, and unresolved work remain.

Major operational documents intentionally contain no live identifiers,
credentials, endpoints, prompts, replies, queries, evidence or private paths.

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

- `qq_hermes_bridge/participation.py` — pure candidate eligibility, A0–A4
  feature snapshots, frozen baselines and deterministic ablation arms.
- `qq_hermes_bridge/participation_eval.py` — strict aggregate-only evaluator for
  the tracked synthetic participation fixture.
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

Major operational documents intentionally contain no live identifiers,
credentials, endpoints, prompts, replies, queries, evidence or private paths.

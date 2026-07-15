# Phase 02 — Policy and Ablation Arms

## Goal and hypothesis

Create one deterministic policy interface for B0, B1, the frozen current
heuristic B2, and cumulative A0–A4 feature ablations. The hypothesis is that
structural and agent-state variables can reduce obvious interruption errors
without requiring a semantic model.

## Scope

- Named baseline and ablation arms.
- Frozen current-heuristic adapter using the canonical pure proactive helpers.
- Risk-sensitive helpful/interruption/ambiguity/cost decomposition.
- Fixed speak/silence reasons and social-action proposal.
- Tests proving cumulative variable isolation and hard-gate behavior.

This phase does not add calibrated probabilities, learning, threshold fitting,
runtime wiring, real data, model/search calls, or outbound behavior.

## Experimental conditions

- B0: always silent.
- B1: always speak.
- B2: current bounded activity heat plus natural-opening heuristic.
- A0: current-message signals.
- A1: A0 plus recent typed signals.
- A2: A1 plus turn-taking structure.
- A3: A2 plus addressing and continuity.
- A4: A3 plus bot occupancy, direct priority, cooldown, and candidate age.

All arms receive the same immutable Phase-01 snapshot. Later arms may read only
their declared cumulative feature groups.

## Implementation design

`ParticipationDecision` exposes fixed enums, component scores, utility,
threshold, act, and addressee. No field is named or interpreted as probability,
confidence calibration, ECE, or likelihood.

B2 delegates scoring to `proactive.activity_heat_score()` and
`proactive.natural_opening_score()` with an explicit immutable public test
configuration. It does not read `.env` or private production keywords.

The A0–A4 challenger is intentionally a transparent diagnostic rule policy. Its
weights are research scaffolding, not a trained or publishable final model.

## Privacy, safety, and rollback

- Decisions contain no input text, topic, participant key, identifier, or path.
- Keyword configuration is hidden from repr and supplied explicitly.
- No runtime observer or persistent output is introduced.
- Production behavior remains unchanged because runtime does not call this code.
- Rollback is removal of the policy additions or restoration to the Phase-01
  commit boundary once committed.

## Verification plan

- B0/B1 exact behavior.
- B2 parity with canonical heat/opening helpers.
- A2 closed-dyad suppression absent from A1.
- A3 quote/addressee suppression absent from A2.
- A4 recent-bot/direct-pending/cooldown/stale gates absent from A3.
- Social act selection for answer, banter, comfort, and generic proactive action.
- Content-safe repr and diagnostics.

## Results

- Implemented eight named arms through one immutable decision contract.
- B2 delegates to the canonical proactive heat/opening helpers and applies the
  existing direct-priority, cooldown, and queue-age gates.
- A0–A4 expose helpfulness, interruption, ambiguity, cost, utility, reason,
  reply act, and addressee without probability claims.
- Tests prove that closed-dyad information first affects A2, quote/addressee
  information first affects A3, and bot/direct/cooldown/stale state first
  affects A4.
- The combined participation module suite passes 34 tests.

## Next gate

Phase 03 may begin after policy tests prove named-arm isolation and deterministic
output. Phase 03 will create a separate evaluator/fixture research document.

## Commit and rollback point

- Implementation commit: `1471614`.
- Policy rollback: revert `1471614`; no runtime configuration or migration is
  involved.

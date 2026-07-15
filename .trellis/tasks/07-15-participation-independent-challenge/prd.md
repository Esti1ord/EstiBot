# Independent Social-role Participation Challenge

## Goal

Advance the calibrated-participation protocol by adding an offline A5 social-role
challenger and testing it at the already frozen threshold `16` on a new synthetic
schema-v2 population with group/session-isolated development and held-out splits.

## What I Already Know

- The previous main baseline is `31cc12634931d6a46aa227bff27430f3e685e5c9`.
- Phase 05 selected threshold `16` on the original 43-case diagnostic fixture.
- That result was post-hoc synthetic evidence with only three held-out groups and
  degenerate cluster intervals; it did not justify semantic A5 or runtime shadow.
- The protocol's next structural variables include emotional/continuity state,
  recent bot rejection, and an explicit separation between participation and
  social action.
- Current group-chat persona research needs the agent to act as a context-appropriate
  peer/helper/companion/observer rather than a generic always-helpful assistant.
- A verified pre-phase Git bundle exists outside the repository.

## Decision

Implement a deterministic, inspectable A5 social-role layer before any model-based
semantic classifier. A5 will classify the current social role from bounded A0–A4
features, add a recent-bot-rejection hard gate, and adjust participation utility
without generating language or changing runtime behavior.

## Requirements

- Preserve schema-v1 evaluator bytes/results and the Phase-05 A4 study.
- Add cumulative `A5_SOCIAL_ROLE` after A4 without changing A0–A4 defaults.
- Add typed content-free role features for helper, banter peer, companion,
  observer, and unclear states.
- Add caller-owned `recent_bot_rejection` only to schema v2 and A5; schema v1
  fixtures remain unchanged and hash-stable.
- Add a new invented schema-v2 fixture with 30–64 unique cases and no reused case
  IDs, categories, or semantic windows from the original diagnostic fixture.
- Freeze local synthetic group/session development/test assignments in a separately
  versioned hash-pinned manifest.
- Keep threshold `16` fixed for A4 and A5. Do not select or tune a threshold from
  the new held-out split.
- Compare A4 and A5 with aggregate metrics, paired deltas, role distribution, and
  deterministic group/session cluster-bootstrap intervals on test.
- Reject schema/hash/assignment/leakage/coverage/nonfinite/privacy mutations with
  fixed content-free failures.
- Add no runtime import/hook, environment key, storage, network/model/search/OCR/
  OneBot/QQ call, deployment, restart, or real chat capture.

## Acceptance Criteria

- [x] Schema-v1 participation evaluator and Phase-05 study outputs remain stable.
- [x] A5 is a cumulative typed ablation with no change to A0–A4 behavior.
- [x] New fixture and manifest are complete, hash-pinned, non-leaking, and
      aggregate-only at output.
- [x] Threshold remains exactly `16` for both A4 and A5.
- [x] A5 test precision and recall do not regress from A4, high-risk false speak
      does not increase, and coverage does not collapse.
- [x] Recent bot rejection and observer-role cases are suppressed; valid group
      banter/companion opportunities are not lost.
- [x] Group/session paired bootstrap is deterministic and bounded.
- [x] Focused, full, search, naturalness, feedback, guard, rollout, compile,
      shell, diff, privacy, and Trellis gates pass.
- [x] A standalone Phase-06 research record contains implementation, evidence,
      limitations, commit, rollback, and next gate.

## Technical Approach

1. Extend pure participation contracts with social-role features and A5.
2. Make `participation_eval` explicitly support legacy schema v1 and role schema
   v2 while preserving v1 declared arms/output.
3. Add a new schema-v2 synthetic challenge fixture and fixed assignment manifest.
4. Add `participation_role_study.py` for fixed-threshold paired evaluation and
   clustered delta intervals.
5. Update tests, README, codegraph, backend specs, and the Phase-06 record.

## Out of Scope

- Runtime candidate construction or live A5 decisions.
- LLM/embedding semantic judges or model fitting.
- Probability calibration, ECE, Brier, NLL, conformal methods, or AUPRC claims.
- Real data, human annotation, ethics/consent workflows, shadow, deployment, or
  Stage-1 prompt rollout.
- Changing search, prompt generation, persona text, style learning, or feedback.

## Definition of Done

- All acceptance criteria pass.
- Changes are committed on `main` for user inspection against `31cc126`.
- The Trellis task is archived and the prior prompt-evolution pointer restored.

## Research Reference

- `research/phase-06-independent-social-role-challenge.md`

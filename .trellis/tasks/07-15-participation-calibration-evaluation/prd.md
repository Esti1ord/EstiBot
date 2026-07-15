# Calibration-ready Participation Evaluation

## Goal

Strengthen the offline participation research so threshold improvements are
selected on an independent calibration split and evaluated on held-out synthetic
groups/sessions with deterministic cluster-bootstrap confidence intervals.

## What I Already Know

- The prior offline foundation is committed at `1471614` and archived under the
  July 2026 Trellis research archive.
- The current tracked diagnostic fixture has 43 invented windows and eight arms.
- A4 improves the diagnostic fixture over B2, but the current evaluator uses one
  fixed threshold and evaluates all cases together.
- The protocol requires independent calibration/test data, session/group leakage
  prevention, risk–coverage reporting, and group/session cluster bootstrap.
- Real chat capture, semantic A5, model fitting, probability calibration, and
  runtime shadow still require later governance and approval.
- A verified code rollback bundle for the current `554dbea0f650` state exists
  outside the repository.

## Requirements

- Preserve the existing schema-v1 diagnostic evaluator and results.
- Add an immutable risk-policy configuration so threshold sweeps do not mutate
  module constants or fork the A4 implementation.
- Add a separately versioned study manifest pinned to the exact diagnostic
  fixture hash.
- Assign every synthetic case to one local synthetic group, nested session, and
  exactly one train/calibration/test split.
- Reject group/session leakage, missing/duplicate assignments, unknown cases,
  hash mismatch, unsafe labels, inadequate split/group/label coverage, and
  nonfinite configuration.
- Select the A4 threshold only from the calibration split using precision at a
  declared minimum recall.
- Evaluate the selected threshold once on held-out test cases.
- Report calibration and test risk–coverage points without using test metrics to
  choose the threshold.
- Compute deterministic 95% group-cluster and session-cluster bootstrap intervals
  for test precision, recall, and high-risk false-speak rate.
- Keep output aggregate-only and free of case IDs, group/session labels, messages,
  participant labels, private paths, and fixture content.
- Keep `probability_calibration_available=false`; threshold selection is not ECE,
  Brier, NLL, reliability calibration, or a calibrated probability model.
- Add no runtime import, hook, environment key, storage, network/model/search/OCR/
  OneBot/QQ call, or service change.

## Acceptance Criteria

- [x] Existing participation evaluator results and tests remain stable.
- [x] Risk threshold is injectable through one typed immutable config.
- [x] Study manifest is hash-pinned and has complete non-leaking group/session
      train/calibration/test assignments.
- [x] Threshold selection uses calibration data only and is deterministic.
- [x] Held-out test metrics and risk–coverage are aggregate-only.
- [x] Group and session cluster bootstrap intervals are deterministic and bounded.
- [x] Schema/privacy/leakage/hash mutations fail with fixed content-free codes.
- [x] No probability-calibration metric or claim is emitted.
- [x] New focused tests, full pytest, strict search, naturalness, privacy, compile,
      shell, diff, rollout, and Trellis gates pass.
- [x] A new standalone implementation research document records work, results,
      limitations, commit, rollback, and the next gate.

## Technical Approach

1. Extend `participation.py` with `RiskPolicyConfig(threshold=28.0)` and pass it
   through the existing `decide()` owner.
2. Add a reusable content-safe binary observation/metric helper to
   `participation_eval.py` without changing schema-v1 output.
3. Add `participation_study.py` for manifest validation, split construction,
   calibration-only threshold selection, held-out test evaluation, and cluster
   bootstrap.
4. Add a tracked synthetic study manifest that references case IDs only as
   offline input; case/group/session identifiers never appear in output.
5. Add deterministic tests for split leakage, selection independence, bootstrap,
   schema privacy, no side effects, and existing-evaluator compatibility.

## Decision (ADR-lite)

**Context:** Moving directly to A5 semantics or live capture would add major
confounders before proving that A4 survives honest threshold selection and
held-out evaluation.

**Decision:** Implement calibration-ready evaluation rigor first: fixed synthetic
splits, calibration-only threshold choice, held-out test, and clustered intervals.

**Consequences:** This does not improve the live bot yet, but it makes later
model/capture decisions less likely to be driven by fixture overfitting. Synthetic
intervals remain diagnostic and cannot support production or publication claims.

## Out of Scope

- Real QQ/group capture or research storage.
- Human annotation tooling or ethics/consent workflows.
- Semantic embeddings, LLM judges, feature classifiers, or model training.
- Platt/isotonic/beta/conformal probability calibration.
- Runtime shadow or real challenger sending.
- Changes to prompt, search, generation, learning, or rollout behavior.

## Research References

- `research/phase-05-clustered-threshold-evaluation.md` — implementation record
  for this phase.
- Archived Phase 03/04 research records — current diagnostic evidence and gates.

## Definition of Done

- All acceptance criteria pass.
- The project spec and codegraph describe the new offline study owner.
- Implementation and research evidence are committed and the Trellis task is
  archived.

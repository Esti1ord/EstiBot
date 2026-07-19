# Calibrated Probabilistic Group-participation Controller

## Goal

Extend the offline group-participation research lane from a deterministic
utility threshold to an explicitly calibrated, risk-sensitive selective
prediction controller. The controller must estimate bounded probabilities for
speaking, silence, ambiguity and high interruption risk; expose reliability and
risk-coverage evidence; preserve hard social-safety gates; and remain completely
isolated from production QQ/runtime behavior.

This phase is not complete merely because a score is mapped through a sigmoid.
Completion requires a new group-isolated benchmark frozen before model fitting,
train/calibration-only selection, an untouched final open, cumulative ablations,
calibration metrics, clustered uncertainty, exact artifact hashes, negative
result retention and standalone phase records.

## Baseline, evidence, and rollback

- Deterministic revised-role implementation:
  `dbb980bad09f76df874edbfa8c573b8a2da19aa6`.
- Phase-09C synthetic final result implementation/record:
  `b582f02bcbe9eb4f5c5c13325443e0043849f842`.
- Phase-09 task archive:
  `67c4b7c`.
- Phase-09 canonical aggregate result:
  `42d48d2a14a0fb6e468ec5102957c7f1187a4a96d27d84826519bc608a1a9991`.
- Current deterministic threshold remains `16` and is the frozen control.
- The opened schema-v4 final artifact is historical evidence only and must not
  select probability features, model form, regularization, calibration method,
  thresholds, gates, labels or new fixtures.
- Runtime deployment point: none.
- Rollback point: `67c4b7c`; no persistent data or runtime migration is allowed
  in this task.

## Research questions

1. Can structural participation probabilities be measurably calibrated rather
   than merely rank useful opportunities?
2. Does a calibrated selective controller improve Brier/NLL/ECE and
   risk-coverage behavior over a raw utility-margin sigmoid?
3. Do explicit ambiguity and high-risk probabilities add value beyond a single
   `P(speak)` score?
4. Do the high-precision recent-rejection and observer hard gates remain useful
   after probabilistic modeling, or can a soft model safely replace them?
5. Does calibration preserve useful recall, precision and coverage relative to
   the deterministic revised-full control on unseen synthetic groups?

## Probability contract

The offline controller must return an immutable aggregate-safe result containing:

- `p_speak`, `p_silence`, and `p_ambiguous`, each finite in `[0, 1]` and summing
  to one within a fixed tolerance;
- `p_high_risk`, finite in `[0, 1]`;
- the calibration/model version and feature-schema version;
- the final selective action: `speak`, `silence`, or `abstain`;
- a fixed content-free reason code;
- no raw text, speaker identity, case ID, prompt, URL, embedding or model trace.

The decision order is preregistered:

1. existing candidate eligibility and direct/cooldown/stale hard gates;
2. recent-rejection and observer hard gates in the full condition;
3. calibrated probability inference;
4. ambiguity/confidence abstention;
5. high-risk cap;
6. risk-sensitive speak utility and fixed selected threshold.

The initial conceptual decision utility is:

```text
U(x) = p_speak
     - lambda_risk * p_high_risk
     - lambda_ambiguous * p_ambiguous
     - fixed_cost
```

No probability may be described as calibrated until it passes the frozen
calibration and untouched-final reporting contract.

## Model and feature boundary

The candidate implementation is a deterministic, standard-library-only model:

- multinomial logistic regression for speak/silence/ambiguous;
- a separate binary logistic head for high interruption risk;
- L2 regularization and a fully fixed optimization schedule;
- train-derived feature normalization only;
- temperature scaling for the three-class head and Platt scaling for the risk
  head, fitted on calibration only;
- no external ML dependency, stochastic service, model/API call or network.

Allowed features are bounded typed values already represented by the current
snapshot or deterministic diagnostics:

- current message opportunity categories;
- recent-signal categories;
- active-speaker and turn-taking structure;
- quote/addressee/topic-continuity structure;
- agent recency, count, cooldown and candidate age;
- instantaneous social role and bounded role booleans;
- deterministic A4/A5 component scores or margin, if explicitly ablated.

Forbidden features include raw text tokens, user/group identifiers, long-term
profiles, demographics, relationships, embeddings, LLM judgments, search/OCR,
runtime logs, environment variables, production state and the opened schema-v4
final outputs.

## Three-stage isolation protocol

### Phase-10A: freeze a new probability benchmark first

Before fitting or evaluating any probability model:

- add a deterministic schema-v5 generator and separately hash-pinned manifest;
- create exactly 900 invented cases in 30 synthetic groups and 90 nested
  sessions;
- split by complete groups into 300 train, 300 calibration and 300 untouched
  final cases, ten groups and thirty sessions per split;
- keep 100 speak, 100 silence and 100 ambiguous labels per split;
- keep family and risk strata balanced per group and session according to the
  manifest;
- include helper, companion, banter, rejection, observer, direct, cooldown,
  stale, hostile, topic-switch, media and graded-borderline families;
- include interruption-risk labels on the existing bounded scale and an exact
  high-risk threshold of `>=4`;
- prevent template families, semantic fingerprints, sessions and groups from
  crossing splits;
- allow only schema, balance, privacy, disjointness and deterministic byte/hash
  checks during authoring; no candidate probability model or calibrated
  condition may run on final bytes;
- freeze all conditions, contrasts, bins, calibration metrics, bootstrap seeds,
  thresholds and final gates in the manifest;
- commit fixture, manifest, generator and structure-only tests before Phase-10B.

The authored synthetic benchmark is a calibration-mechanics artifact, not a
substitute for future opt-in human-labeled data. Its templated and balanced
construction must be reported as a limitation.

### Phase-10B: train and select without final access

After Phase-10A is committed:

- decode train and calibration only; fail before decoding any final object;
- fit model coefficients and normalization on train only;
- fit calibration transforms and select the selective-decision thresholds on
  calibration only;
- fix every seed, iteration count, regularizer grid, tie-break and numeric
  tolerance before reading calibration results;
- if no candidate passes the calibration gates, stop without opening final;
- commit the selected parameters, calibration evidence and hash-gated final
  evaluator before Phase-10C.

Required cumulative conditions:

1. deterministic revised-full control;
2. raw deterministic-margin sigmoid;
3. uncalibrated structural multinomial/risk model;
4. calibrated structural model;
5. calibrated model without ambiguity head;
6. calibrated model without explicit high-risk head;
7. calibrated model without observer/rejection hard gates;
8. full calibrated risk-sensitive selective controller.

Required contrasts include calibrated-versus-raw-margin,
calibrated-versus-uncalibrated, full-versus-no-ambiguity,
full-versus-no-risk-head, full-versus-no-hard-gates and
full-versus-deterministic-control.

### Phase-10C: untouched-final evaluation

Only after Phase-10B implementation and evidence are committed:

- verify exact dataset and manifest hashes before decoding final;
- run the frozen conditions once on the untouched group-isolated final split;
- preserve and report pass or failure without post-hoc repair;
- pin the canonical aggregate result hash after the first open;
- never use the opened result to modify features, model, calibrator, threshold,
  labels, assignments, bins, gates or fixture;
- archive the task with a standalone Phase-10C record.

## Metrics and calibration protocol

Report per condition and relevant head:

- multiclass and one-vs-rest Brier score;
- NLL with a fixed probability floor;
- ECE using ten fixed equal-width bins;
- equal-mass ECE as a secondary diagnostic;
- maximum calibration error;
- reliability table with count, mean confidence and empirical rate;
- AUPRC for speak and high-risk targets;
- precision, recall, F0.5, coverage and ambiguous abstention;
- high-risk false speak and useful-opportunity miss rate;
- risk-coverage curves at frozen confidence/risk cut points;
- confusion and transitions relative to deterministic revised full;
- group and nested-session paired bootstrap intervals.

Calibration bins, empty-bin behavior, clipping tolerance, probability floor and
rounding must be owned by one shared implementation and mutation-tested.

## Frozen advancement gates

Exact numeric gates must be written into the Phase-10A manifest before Phase-10B
output. The initial preregistered targets are:

- full calibrated multiclass ECE `<= 0.08` on calibration and final;
- full calibrated high-risk ECE `<= 0.08`;
- Brier and NLL no worse than the uncalibrated structural model;
- Brier strictly better than the raw-margin sigmoid by at least `0.01`;
- final speak precision and recall no lower than deterministic revised full by
  more than `0.02` absolute;
- high-risk false speak no higher than deterministic revised full;
- useful recall at least `0.80`;
- coverage at least `0.25`;
- ambiguity abstention at least `0.80` on gold-ambiguous cases;
- full controller risk-coverage curve weakly dominates raw margin at the fixed
  operating points;
- hard-gate removal must not outperform full on high-risk false speak while
  preserving all other gates, otherwise the necessity claim is rejected;
- all Phase-09 canonical hashes, legacy defaults and runtime-isolation checks
  remain stable.

If synthetic construction makes a gate degenerate or trivially perfect, report
that validity threat; do not weaken the gate after observing output.

## Privacy, safety, observability, and runtime boundary

- Synthetic invented text and local `p1..pN|bot` labels only.
- No real QQ messages, logs, database rows, `.env`, API keys or private paths.
- Aggregate output only; no message or assignment payload in results.
- No runtime imports, search, OCR, network, provider, OneBot, storage, threads,
  subprocesses, service restart or deployment.
- No cross-group identity linking or long-term social inference.
- The unrelated `report.txt` and three ignored research drafts remain untouched.

## Required standalone research records

Create separate task-local documents:

1. `phase-10a-probability-benchmark-freeze.md`;
2. `phase-10b-probability-model-calibration.md`;
3. `phase-10c-untouched-probability-final.md`.

Each record must include hypothesis, exact code/data changes, commit ordering,
hashes, commands, all metrics, negative findings, privacy, rollback, limitations
and the next gate. No phase may be documented only by appending to an earlier
record.

## Verification

- deterministic generator byte/hash parity and forbidden-model authoring tests;
- split/group/session/template leakage tests;
- probability simplex, finiteness, clipping and stable-optimization tests;
- train-only normalization/fitting and calibration-only transform tests;
- final-decode failure before the Phase-10B commit;
- exact calibration metric and reliability-bin unit tests;
- cumulative ablation and hard-gate priority tests;
- aggregate privacy and forbidden-dependency inspection;
- Phase-09 canonical-result parity;
- focused participation suites, full pytest, compile, diff and Trellis checks.

## Acceptance criteria

- [ ] Phase-10A benchmark and manifest are committed before any model output.
- [ ] Final groups/templates are inaccessible during training and calibration.
- [ ] The probability contract is typed, immutable, finite and aggregate-safe.
- [ ] Train fitting and calibration fitting are reproducible and leakage-safe.
- [ ] All eight cumulative conditions and required contrasts are reported.
- [ ] Calibration/reliability and selective-decision metrics are implemented and
      independently tested.
- [ ] Calibration gates pass, or failure is committed without opening final.
- [ ] Phase-10C opens exact frozen final bytes only after Phase-10B commit.
- [ ] Final pass/failure and canonical aggregate hash are retained without repair.
- [ ] Earlier participation results and runtime behavior remain unchanged.
- [ ] Three standalone research records, docs, tests and rollback evidence exist.
- [ ] Task is committed and archived.

## Out of scope

- Real-message collection or human annotation.
- Claims about natural prevalence, real-group generalization or user preference.
- Runtime/shadow integration or production sending.
- Cross-model validation and online experimentation.
- Reusing the opened schema-v4 final as a selection or final-test dataset.

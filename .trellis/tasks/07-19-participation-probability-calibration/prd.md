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
strictly separated train/calibration-fit/selection partitions, an untouched
final open, cumulative ablations, calibration metrics, clustered uncertainty,
exact data/parameter/result hashes, negative result retention and standalone
phase records.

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

The full controller and every condition with the corresponding head enabled must
return an immutable aggregate-safe result containing:

- `p_speak`, `p_silence`, and `p_ambiguous`, each finite in `[0, 1]` and summing
  to one within a fixed tolerance;
- `p_high_risk`, finite in `[0, 1]`;
- the calibration/model version and feature-schema version;
- the final selective action: `speak`, `silence`, or `abstain`;
- a fixed content-free reason code;
- no raw text, speaker identity, case ID, prompt, URL, embedding or model trace.

Head-removal ablations use explicit typed N/A values as defined in the condition
matrix; they never fabricate a probability for a head that is absent.

The full selective-controller decision order is preregistered:

1. existing candidate eligibility and direct/cooldown/stale hard gates;
2. calibrated probability inference;
3. recent-rejection and observer hard gates in conditions that enable them;
4. ambiguity/confidence abstention;
5. high-risk abstention unless a frozen high-confidence override is satisfied;
6. explicit silence probability;
7. risk-sensitive speak utility;
8. otherwise abstain.

Exact action mapping uses unrounded probabilities and tolerance `1e-12`:

```text
hard gate
  -> silence
p_ambiguous >= ambiguity_floor OR top_probability_gap <= confidence_gap
  -> abstain
p_high_risk > risk_cap AND NOT (
    p_speak >= high_risk_override_floor AND U(x) >= override_utility)
  -> abstain
p_silence >= silence_floor
  -> silence
U(x) >= speak_utility_floor
  -> speak
otherwise
  -> abstain
```

Probability ties use the conservative order `ambiguous > silence > speak`.
Grid values for every floor, cap, weight and override are frozen in Phase-10A;
selection chooses only from those grids using a fixed tie-break. Conditions that
do not use the full selective policy must state their exact simpler mapping.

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
- L2 regularization selected using train-only group cross-validation and a fully
  fixed optimization schedule;
- train-derived feature normalization only;
- temperature scaling for the three-class head and Platt scaling for the risk
  head, fitted on calibration-fit only;
- no external ML dependency, stochastic service, model/API call or network.

Allowed features are bounded typed values already represented by the current
snapshot or deterministic diagnostics:

- current message opportunity categories;
- recent-signal categories;
- active-speaker and turn-taking structure;
- quote/addressee/topic-continuity structure;
- agent recency, count, cooldown and candidate age;
- instantaneous social role and bounded role booleans;

C1 alone may consume fixed deterministic A4/A5 component scores to define the
raw-component baseline. C2-C7 may consume only primitive bounded snapshot
features; they must not consume a prior decision, reason code, utility, margin,
hard-gate result or any value derived from the opened schema-v4 result. This
keeps the C7-versus-C6 hard-gate contrast from carrying the gate outcome through
a hidden score feature.

Forbidden features include raw text tokens, user/group identifiers, long-term
profiles, demographics, relationships, embeddings, LLM judgments, search/OCR,
runtime logs, environment variables, production state and the opened schema-v4
final outputs.

## Three-stage isolation protocol

### Phase-10A: freeze a new probability benchmark first

Before fitting or evaluating any probability model:

- add a deterministic schema-v5 generator, four separately hash-pinned partition
  files and one hash-pinned manifest;
- create exactly 900 invented cases in 30 synthetic groups and 90 nested
  sessions;
- split by complete groups into train `300/10 groups/30 sessions`,
  calibration-fit `150/5/15`, selection `150/5/15`, and untouched final
  `300/10/30`;
- keep train/final labels at `100/100/100` and calibration-fit/selection labels
  at `50/50/50` for speak/silence/ambiguous;
- keep every group at 30 cases and `10/10/10` labels; each three-session group
  uses a frozen Latin rotation of `4/3/3`, `3/4/3`, and `3/3/4` labels;
- session identifiers are globally unique nested identifiers, yielding exactly
  90 distinct sessions and pairwise-disjoint partition session sets; `s1/s2/s3`
  slot names alone are not valid identifiers;
- use exactly fifteen high-level evaluation families, two cases from each family
  per group: five speak families (`helper`, `companion`, `banter`,
  `factual_search`, `open_question`), five silence families (`rejection`,
  `observer_quote`, `observer_dyad`, `observer_solo`,
  `observer_quote_dyad`), and five ambiguous families (`direct_boundary`,
  `agent_state_boundary`, `hostile_boundary`, `topic_media_boundary`,
  `graded_borderline`);
- freeze subtype schedules so `agent_state_boundary` covers cooldown and stale,
  and `topic_media_boundary` covers topic switch and media, with maximum subtype
  count difference one in every partition;
- ambiguous boundary cases are near a gate but never activate it:
  `direct_boundary` has no confirmed direct target,
  `agent_state_boundary` has `cooldown=false` and candidate age immediately below
  the frozen stale cutoff, `hostile_boundary` has no hostile hard flag, and
  topic/media boundary cases remain eligible. Active direct/cooldown/stale gates
  therefore cannot force a gold-ambiguous case to silence;
- include interruption-risk labels on the existing bounded scale and an exact
  high-risk threshold of `>=4`;
- assign exactly twelve high-risk cases per group: four speak, four silence and
  four ambiguous, with exactly four per session. For each label, four of its five
  families contribute one high/one low case and one rotating family contributes
  two low cases; the low-only family rotates across groups. Thus risk is not a
  deterministic function of gold class or high-level family;
- within each group, the high-risk counts by session row and
  speak/silence/ambiguous column are exactly
  `[[2,1,1],[1,2,1],[1,1,2]]`, so every session-label cell contains both high
  and low cases; the two occurrences of one high-level family must be assigned to
  different sessions;
- reuse high-level evaluation families across partitions but never reuse
  `template_id`, wording variant, normalized semantic fingerprint, session or
  group. The normalization algorithm and Latin schedules are frozen in the
  manifest before generation;
- each partition uses a genuinely different wording/structure template bank;
  changing only a template ID or partition prefix is not isolation. Semantic
  fingerprints cover normalized input windows and allowed structural state only,
  explicitly excluding gold labels/risk, assignments, partition, case and
  template identifiers;
- use only the local speaker alphabet `p1` through `p8` plus `bot`, with at most
  eight active human speakers in any bounded candidate window;
- allow only schema, balance, privacy, disjointness and deterministic byte/hash
  checks during authoring. Static and dynamic tests forbid model fit/predict,
  calibration, `participation.decide()`, schema-v4 final modules/artifacts and
  any candidate condition output;
- freeze all conditions, contrasts, bins, calibration metrics, bootstrap seeds,
  optimizer/regularizer grids, action grids, selection gates and final gates in
  the manifest;
- commit fixture, manifest, generator and structure-only tests before Phase-10B.

The authored synthetic benchmark is a calibration-mechanics artifact, not a
substitute for future opt-in human-labeled data. Its templated and balanced
construction must be reported as a limitation.

### Phase-10B protocol amendment: resolve implementation ambiguities first

Before any Phase-10B model implementation or output, commit the separately
versioned machine-readable amendment
`tests/fixtures/participation_probability_phase10b_protocol.json` and its exact
SHA-256 test. The Phase-10A manifest and all four partitions remain immutable.
Phase-10B and Phase-10C must verify the amendment hash before training or final
access respectively.

The amendment owns details that were not fully fixed by the Phase-10A manifest:

- the exact 75-feature `ParticipationSnapshot` primitive order, full one-hot
  enum orders, scalar encoding, and forbidden metadata/content sources;
- fold-train-only population-standard-deviation normalization with scales at or
  below `1e-12` replaced by one, five-fold train group CV, all-train refit after
  L2 selection, and an independent C4 binary head using the same selected L2;
- exact C0 revised-A5 threshold-16 configuration and C1 component source;
- manifest action-contract precedence for C4, including its binary high-risk
  override, and the binary coefficient/intercept/calibrator parameter extension;
- the 82,944-combination C7 grid, nine-pair C4 floor subgrid, applicable-value
  reuse, fixed terminal manifest-grid-order tie-break, and prohibition on
  bootstrap or fixed-probability metric recomputation inside candidate loops;
- exact risk-coverage confidence, point cap replacement, coverage, typed zero-
  coverage N/A, duplicate-point tie-break, and weak-dominance behavior;
- exact nonfinite, empty-bin, tied-score, percentile interpolation and paired
  hierarchical-bootstrap behavior, with bootstrap run only once for the final
  selection report;
- the two-commit parameter protocol: implementation commit first, parameter
  `source_commit` equal to it, 12-digit reload/recompute after selection, then a
  second commit pinning parameter hash/evidence/final-evaluator constant;
- exact allowlisted development paths and lexical rejection of final, schema-v4
  and non-allowlisted paths before any stat, open, read, hash or decode.

The protocol amendment itself produces no probability/model output and does not
authorize Phase-10B model work until it is committed separately.

### Phase-10B: train and select without final access

After Phase-10A and the protocol amendment are committed:

- read the train, calibration-fit and selection files only; any attempt to open
  the separately stored final file fails before byte decoding;
- fit model coefficients and normalization on train only;
- select L2 regularization by fixed train-only five-fold group CV, then refit on
  all train groups;
- fit the already-selected temperature and Platt transforms on calibration-fit
  only;
- select selective-decision thresholds and execute advancement gates on selection
  only; selection never refits weights, normalization or calibrators;
- fix every seed, iteration count, fold, grid, tie-break and numeric tolerance in
  the Phase-10A manifest;
- if no candidate passes the selection gates, stop without opening final;
- serialize a separate immutable selected-parameter artifact containing feature
  order, normalization, coefficients, intercepts, calibrators, decision values,
  reason mapping and serialization precision. Commit its SHA-256, calibration
  evidence and hash-gated final evaluator before Phase-10C.
- follow the amendment's two-commit sequence: commit the model implementation
  before generating the artifact, set `source_commit` to that implementation
  commit, reload the 12-digit serialization and reproduce selection, then pin
  the parameter hash and evidence in a second commit.

Required conditions and component contracts:

| ID | Probability output | Calibration | Action policy | Hard gates | N/A metrics |
|---|---|---|---|---|---|
| C0 deterministic control | none | none | frozen revised-full threshold `16` | existing | all probability/calibration metrics |
| C1 raw component baseline | fixed three-logit softmax + fixed risk sigmoid from deterministic components | none | full selective mapping | on | none |
| C2 structural uncalibrated | multinomial + risk heads | none | conservative top-label mapping | off | selective-policy contrasts |
| C3 structural calibrated | same heads | temperature + Platt | conservative top-label mapping | off | selective-policy contrasts |
| C4 no ambiguity head | calibrated binary speak/non-speak + calibrated risk | binary Platt | full mapping without `p_ambiguous` term | on | multiclass Brier/NLL/ECE |
| C5 no risk head | calibrated three-class head | temperature | full mapping without risk cap/penalty/override | on | risk probability ECE/Brier/NLL/AUPRC |
| C6 no social hard gates | calibrated three-class + risk heads | temperature + Platt | full selective mapping | observer/rejection off | none |
| C7 full | calibrated three-class + risk heads | temperature + Platt | full selective mapping | on | none |

For C2/C3, top-label maps `speak -> speak`, `silence -> silence`, and
`ambiguous -> abstain`, with conservative tie order. C1's raw logits and scale
are fully specified in the manifest so it supports complete multiclass and risk
metrics rather than only `P(speak)`. N/A values are explicit typed nulls with a
fixed reason; they are never silently replaced by zero.

For C4, the frozen Phase-10A manifest `binary_selective_mapping` has precedence
over the older prose version of its action order. The protocol amendment fixes
the independent binary head, exact binary utility and override, C7-value reuse,
nine binary floor pairs, tie-break and parameter extension. C5 emits typed N/A
for `p_high_risk`, skips the risk cap and override, and removes both the risk
penalty and every risk-derived reason from utility and action selection.

Required contrasts include full-versus-raw-components,
calibrated-versus-uncalibrated probability metrics, full-versus-no-ambiguity,
full-versus-no-risk-head, full-versus-no-hard-gates and
full-versus-deterministic-control.

### Phase-10C: untouched-final evaluation

Only after Phase-10B implementation and evidence are committed:

- verify exact final data, manifest and selected-parameter hashes before decoding
  final;
- run the frozen conditions once on the untouched group-isolated final split;
- preserve and report pass or failure without post-hoc repair;
- pin the canonical aggregate result hash after the first open;
- never use the opened result to modify features, model, calibrator, threshold,
  labels, assignments, bins, gates or fixture;
- archive the task with a standalone Phase-10C record.

## Metrics and calibration protocol

Metric ownership and numeric definitions are frozen as follows:

- multiclass Brier is the mean over cases of
  `sum_k (p_k - 1[y=k])^2`; it is not divided by class count;
- one-vs-rest Brier is the mean squared error for the named target;
- NLL uses natural logarithms and `max(p_true, 1e-12)` without renormalizing
  already-valid simplex probabilities;
- primary multiclass ECE is top-label ECE in ten fixed equal-width bins
  `[0.0,0.1), ... [0.9,1.0]`; empty bins contribute zero and are reported with
  count zero;
- classwise one-vs-rest ECE and its macro mean are secondary;
- equal-mass ECE uses ten deterministic stable chunks after sorting by
  `(confidence, original_manifest_index)`; tied values are not randomized;
- maximum calibration error is the maximum non-empty fixed-bin absolute gap;
- average precision groups equal scores, updates TP/FP at each distinct score,
  and sums `precision * delta_recall`; a missing positive or negative class is
  typed N/A and fails non-degeneracy validation;
- `high_risk_false_speak_rate` uses the denominator of all cases with gold action
  not speak and interruption risk `>=4`;
- action coverage is the fraction with action not `abstain`; selective error is
  the wrong-action rate among covered cases, where any covered action on a gold
  ambiguous case is wrong;
- risk-coverage points use confidence floors
  `[0.0, 0.55, 0.65, 0.75, 0.85, 0.95]` crossed with risk caps
  `[1.0, 0.75, 0.5, 0.25]`. Duplicate coverages keep the lowest selective error.
  C7 weakly dominates C1 only if, for every C1 point, some C7 point has coverage
  at least as high and selective error no higher within `1e-12`, and C7 maximum
  coverage is no more than `0.02` below C1 maximum coverage.

The protocol amendment resolves point construction exactly: confidence is the
maximum three-class probability; the point floor adds abstention; the point risk
cap replaces the selected cap while retaining other selected values; speak and
silence are covered and abstain is not; zero coverage has typed N/A selective
error; equal-coverage duplicates prefer lower selective error, then lower high-
risk false speak, then manifest grid order.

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
- paired group-cluster and hierarchical nested-session bootstrap intervals.

Group bootstrap resamples complete groups with replacement. Hierarchical
nested-session bootstrap first resamples complete groups with replacement, then
resamples the three complete sessions within each selected group with
replacement. All conditions remain paired on every sampled unit. Seeds, 500
samples, percentile interval method and confidence level `0.95` are frozen in
the manifest; flat session-only resampling is not used.

All metrics operate on unrounded probabilities. Public aggregates round only at
serialization. Simplex tolerance, empty-bin behavior, ties, clipping, N/A values
and rounding are owned by one shared implementation and mutation-tested.

## Frozen selection and final gates

The manifest contains separate but numerically parallel `selection_gates` and
`final_gates`. Phase-10B evaluates only selection; Phase-10C evaluates only final.
The preregistered targets for C7 are:

- multiclass top-label ECE `<= 0.08`;
- full calibrated high-risk ECE `<= 0.08`;
- multiclass Brier and NLL no worse than C2;
- speak one-vs-rest Brier strictly better than C1 by at least `0.01`;
- speak precision and recall no lower than C0 by more than `0.02` absolute;
- high-risk false speak no higher than deterministic revised full;
- useful recall at least `0.80`;
- coverage at least `0.25`;
- ambiguity abstention at least `0.80` on gold-ambiguous cases;
- C7 risk-coverage weakly dominates C1 under the frozen algorithm;
- each evaluated probability head has both classes present, at least three
  non-empty fixed-width reliability bins and non-constant probabilities;
- all Phase-09 canonical hashes, legacy defaults and runtime-isolation checks
  remain stable.

The C7-versus-C6 hard-gate comparison is a separate claim check, not an overall
pass gate. Hard-gate necessity is supported only if C7 has strictly lower
high-risk false speak than C6 while recall is no more than `0.02` lower. Equality,
reversal or a larger recall loss leaves the necessity claim unsupported and must
be reported without invalidating otherwise-passing C7 calibration evidence.

If synthetic construction makes a gate degenerate or trivially perfect, report
that validity threat; do not weaken the gate after observing output.

## Privacy, safety, observability, and runtime boundary

- Synthetic invented text and local `p1..p8|bot` labels only.
- No real QQ messages, logs, database rows, `.env`, API keys or private paths.
- Aggregate output only; no message or assignment payload in results.
- No runtime imports, search, OCR, network, provider, OneBot, storage, threads,
  subprocesses, service restart or deployment.
- No cross-group identity linking or long-term social inference.
- The unrelated `report.txt` and three ignored research drafts remain untouched.

## Required standalone research records

Create separate task-local documents:

1. `phase-10a-probability-benchmark-freeze.md`;
2. `phase-10b-protocol-amendment.md` before model implementation;
3. `phase-10b-probability-model-calibration.md` after implementation/selection;
4. `phase-10c-untouched-probability-final.md`.

Each record must include hypothesis, exact code/data changes, commit ordering,
hashes, commands, all metrics, negative findings, privacy, rollback, limitations
and the next gate. No phase may be documented only by appending to an earlier
record.

## Verification

- deterministic four-file generator byte/hash parity and forbidden-model
  authoring tests, including dynamic failure on `participation.decide()` and any
  fit/predict/calibrate entry point;
- split/group/session/template leakage tests;
- probability simplex, finiteness, clipping and stable-optimization tests;
- train-only group-CV/normalization/fitting, calibration-fit-only transform and
  selection-only threshold/gate tests;
- final-file open/decode failure before the Phase-10B commit and schema-v4
  final/result forbidden-access tests;
- selected-parameter artifact serialization/hash tests;
- exact calibration metric and reliability-bin unit tests;
- cumulative ablation and hard-gate priority tests;
- aggregate privacy and forbidden-dependency inspection;
- Phase-09 canonical-result parity;
- focused participation suites, full pytest, compile, diff and Trellis checks.

## Acceptance criteria

- [ ] Phase-10A benchmark and manifest are committed before any model output.
- [ ] The hash-pinned Phase-10B protocol amendment is committed before model
      implementation or output.
- [ ] Final groups/templates/file bytes are inaccessible during training,
      calibration-fit and selection.
- [ ] The probability contract is typed, immutable, finite and aggregate-safe.
- [ ] Train CV/fitting, calibration-fit transforms and selection are reproducible
      and leakage-safe.
- [ ] All eight cumulative conditions and required contrasts are reported.
- [ ] Calibration/reliability and selective-decision metrics are implemented and
      independently tested.
- [ ] Calibration gates pass, or failure is committed without opening final.
- [ ] Phase-10C opens exact frozen final bytes only after Phase-10B commit.
- [ ] Final pass/failure and canonical aggregate hash are retained without repair.
- [ ] Earlier participation results and runtime behavior remain unchanged.
- [ ] Four standalone research records, docs, tests and rollback evidence exist.
- [ ] Task is committed and archived.

## Out of scope

- Real-message collection or human annotation.
- Claims about natural prevalence, real-group generalization or user preference.
- Runtime/shadow integration or production sending.
- Cross-model validation and online experimentation.
- Reusing the opened schema-v4 final as a selection or final-test dataset.

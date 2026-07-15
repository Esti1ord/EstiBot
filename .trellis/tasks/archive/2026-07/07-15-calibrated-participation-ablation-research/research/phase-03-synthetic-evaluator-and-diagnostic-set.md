# Phase 03 — Synthetic Evaluator and Diagnostic Set

## Goal and hypothesis

Create a strict, reproducible, aggregate-only evaluator over 30–50 invented
multiparty windows. The hypothesis is that the A0–A4 interfaces are sufficient
to expose where structural and agent-state variables change participation
precision, recall, interruption risk, and abstention.

## Scope

- Versioned synthetic candidate-window schema.
- Forty-three invented diagnostic windows with local participant labels only.
- B0/B1/B2/A0–A4 execution through one contract.
- Aggregate decision/action metrics, fixed failure taxonomy, and latency bucket.
- Schema, privacy, mutation, and offline-side-effect tests.

The diagnostic set is not claimed to represent natural production prevalence,
human annotation, cross-group generalization, or calibrated probability quality.

## Baseline and experimental conditions

The fixture records the pre-experiment baseline revision and an explicit public
heuristic configuration. It does not read or reproduce private `.env` values.

Each case contains at most 16 turns and 120 seconds of invented history. Gold
labels follow the protocol fields: speak/silence/ambiguous, expected utility,
interruption risk, annotation confidence, reply act, and addressee.

## Metrics

- precision, recall, F0.5, and coverage;
- high-risk false-speak rate;
- ambiguous abstention rate;
- useful-opportunity miss rate;
- end-to-end reply-act and addressee accuracy on gold-speak cases;
- fixed failure taxonomy counts;
- p95 local decision latency bucket and external call count.

ECE, Brier score, NLL, and reliability diagrams remain unavailable by design
until an independent calibration split and probabilistic model exist.

## Privacy, safety, and rollback

- Fixture validation rejects URLs, secret markers, long numeric identifiers,
  control text, unknown fields, excessive bounds, and non-local speaker labels.
- CLI output contains only schema version, counts, arm names, aggregate metrics,
  fixed failure enums, latency buckets, and booleans.
- Evaluator imports no runtime, environment, network, model, search, OneBot, QQ,
  database, thread, or subprocess modules.
- Production behavior remains unchanged; rollback removes only the offline
  evaluator, synthetic fixture, and tests.

## Verification plan

- Strict root/case/turn/state/gold schema mutation tests.
- Required stratum coverage and unique cases.
- B0 recall zero and B1 recall one sanity controls.
- A4 high-risk false-speak below B1 on the diagnostic set.
- Aggregate-only CLI output privacy scan.
- Static import/side-effect scan.
- Full project regression suite and existing strict evaluators.

## Results

- Implemented schema version 1 and a 43-case invented diagnostic fixture.
- Targeted participation module/evaluator suite passes 39 tests.
- All eight arms execute with zero external calls and fixed aggregate output.
- Synthetic diagnostic results:
  - B2 precision `0.9167`, recall `0.6111`, F0.5 `0.8334`, high-risk false
    speak `0.1176`;
  - A4 precision `0.9412`, recall `0.8889`, F0.5 `0.9303`, high-risk false
    speak `0.0588`;
  - B0 recall is `0.0`; B1 recall is `1.0` with high-risk false speak `1.0`.
- A4 therefore improves both useful-opportunity recall and interruption control
  over B2 on this diagnostic fixture. This is a design signal only, not human,
  production, prevalence, significance, or calibration evidence.
- p95 local decision latency falls in the smallest `0-0.1ms` bucket on the
  current machine for every arm.

## Next gate

After results are recorded, the next research phase must be a new standalone
document. Real opt-in capture or runtime shadow requires separate user approval
and the ethics/data-governance prerequisites from the protocol.

## Commit and rollback point

- Evaluator/fixture implementation commit: `1471614`.
- Evaluator rollback: revert `1471614`; the fixture has no private or runtime
  persistence.

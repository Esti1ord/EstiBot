# Current qq-hermes Participation Mapping

## Existing decision path

For an allowed, deduplicated group message, qq-hermes first separates commands
and direct triggers. A non-direct message is remembered, added to session rhythm,
then passed to the proactive heuristic.

The proactive heuristic currently computes:

- bounded recent activity heat;
- active speaker count and dominant-speaker penalties;
- same-speaker run penalties;
- open-question, opinion, reaction, topic, and light-keyword signals;
- night scaling, cooldown, daily/rate limit, and sensitive hard blocks.

Only a threshold-positive result enters the proactive queue. At dequeue the
score and hard blocks are recomputed. Search policy then runs if needed, followed
by `ReplyBrief`, prompt compilation, generation, naturalness checks, duplicate
suppression, and one outbound send.

## Reusable assets

- `proactive.py` already contains pure bounded structural helpers.
- `conversation_state.py` has immutable enums and typed decisions for route,
  act, addressee, stance, detail, risk, fact mode, continuity, confidence band,
  and silence reason.
- Queue age, direct-priority, recent bot turns, and session rhythm clamps already
  exist at different layers and can become explicit research features.
- Runtime stats enforce a strong content-safe field boundary.
- Prompt rollout demonstrates how to keep a live control and a side-effect-free
  local shadow, although participation experiments need separate assignment and
  counters.

## Gaps relative to the protocol

1. Candidate selection is conditional on the current heuristic, creating
   selection bias for dataset construction and policy comparison.
2. Heat/opening is a score, not a calibrated decomposition into helpfulness,
   interruption risk, and ambiguity.
3. Turn alternation, reciprocal dyad closure, addressee confidence, time since
   bot reply, same-topic bot participation, and candidate age are not represented
   together in one typed feature snapshot.
4. `ReplyBrief` sees `insertion_point=bool(reasons)`, so insertion-point evidence
   is currently inherited from heuristic reasons rather than independently
   estimated.
5. Existing renderer shadow does not compare participation policies.
6. Ordinary runtime metrics are intentionally aggregate-only; the contentful
   analysis log is not a research-governed store and includes identity-bearing
   fields.
7. There is no versioned ablation runner, natural-prevalence test contract, or
   explicit calibration split.

## Safe extension seams

- Candidate eligibility: after direct/command classification, before the
  proactive heuristic threshold.
- Pure feature extraction: beside `proactive.py`, without importing network,
  model, persistence, or outbound modules.
- Frozen heuristic adapter: wrap current score output rather than rewriting it.
- Offline evaluation: independent package/script operating on synthetic or
  explicitly supplied research fixtures.
- Runtime challenger: later, a disabled-by-default observer that receives only
  bounded input and emits aggregate disagreement metadata.

## Confounders to freeze

- prompt renderer/reply strategy;
- model/provider and generation parameters;
- search policy and providers;
- context window definition;
- proactive threshold/cooldown/rate limits;
- style learning, user learning, session adaptation, and feedback application;
- naturalness guard and outbound suppression.

The first study changes participation variables only. Language and search are
evaluated downstream but are not treatment variables.

# Initial Ablation Design

## Recommended first study

Use a synthetic/offline benchmark to compare the frozen current heuristic with
incremental, interpretable feature groups. Do not start with a large model judge:
that would make it difficult to determine whether gains come from multiparty
structure, semantic understanding, or prompt behavior.

## Candidate unit

One candidate corresponds to one allowed, deduplicated, non-command group
message that is neither a direct mention nor a reply/name-trigger routed as a
direct request. The view contains at most 16 turns and at most 120 seconds of
history. Synthetic fixtures use local participant labels only.

## Feature groups

### G0 Current message

- question/open-question/opinion/help/factual/search signals;
- joke/reaction/vent/hostile/sensitive signals;
- text length bucket and media class.

### G1 Recent turn signals

- bounded sequence of typed turn signals;
- topic continuity and short-follow-up state;
- recent group heat bucket.

### G2 Multiparty structure

- active speaker count;
- dominant speaker share;
- maximum and current same-speaker run;
- turn alternation rate;
- reciprocal dyad strength and closed-two-person-dialogue flag.

### G3 Addressing

- quote presence and quoted-target class;
- explicit group address;
- predicted addressee and confidence;
- correction/callback/continuation.

### G4 Agent state and timing

- recent bot turn count and seconds-since-bot bucket;
- proactive cooldown/daily/rate hard blocks;
- direct pending/inflight;
- candidate age bucket;
- same-topic recent bot response.

### G5 Semantic representation

Deferred until privacy, data, and model choices are separately approved.

## First challenger form

The initial challenger should be a deterministic risk-sensitive rule adapter,
not presented as calibrated:

```text
utility = helpful_score - interruption_penalty - ambiguity_penalty - cost_penalty
speak only if utility >= threshold and no hard block
```

Each component is computed from named feature groups and returned separately.
This permits exact attribution of every decision and provides a stable contract
for later logistic/boosted/semantic models.

## Ablations

- B0 always silent;
- B1 always speak;
- B2 frozen current heuristic;
- A0 G0;
- A1 G0+G1;
- A2 G0+G1+G2;
- A3 G0+G1+G2+G3;
- A4 G0+G1+G2+G3+G4.

Compare all methods on the same natural-prevalence synthetic test partition.
Training/pilot fixtures may oversample rare speak cases, but reported primary
metrics must either use natural prevalence or declared sampling weights.

## Highest-value new variables

1. **Turn alternation rate** distinguishes active multiparty exchange from one
   person posting several messages.
2. **Closed dyad strength** identifies a two-person exchange that is active but
   socially closed to the bot.
3. **Time since bot reply / recent bot occupancy** models self-restraint more
   continuously than the current fixed recent-turn count.
4. **Addressee confidence** separates open group questions from replies aimed at
   a specific person.
5. **Candidate age** prevents a good but stale decision from becoming a bad late
   interruption.

These variables should be added before semantic embeddings because they are
cheap, interpretable, easy to ablate, and less privacy-sensitive.

## Synthetic fixture strata

The first fixture set should include balanced diagnostic strata and a separate
natural-prevalence slice:

- open question with no answer;
- open question already answered by a human;
- closed two-person dialogue;
- single-person message burst;
- multiparty banter/reaction chain;
- technical/factual gap;
- emotional venting and comfort opportunity;
- argument/hostility/sensitive content;
- bot recently silent versus recently dominant;
- direct request pending;
- stale candidate;
- ambiguous quote/addressee;
- topic continuation, switch, correction, and callback.

## Metrics

- proactive precision, recall, F0.5, and coverage;
- high-risk false-speak rate;
- ambiguous abstention rate;
- useful-opportunity miss rate;
- decision latency and stale-decision rate;
- addressee/reply-act accuracy where labeled;
- failure taxonomy counts;
- later only: ECE, Brier, NLL, and risk-coverage after real calibration.

## Runtime boundary for a later shadow

The challenger observes all eligible candidates but cannot enqueue, search,
generate, mutate context, or send. Safe counters may include policy version,
feature-set name, speak/silence, reason enum, disagreement class, latency bucket,
and score bucket. It must not include raw IDs, text, topics, URLs, evidence, or
model output.

## Go/no-go sequence

1. Pure module tests and synthetic evaluator.
2. Privacy/static/network-side-effect tests.
3. Frozen baseline replay.
4. Synthetic A0-A4 report.
5. Protocol/ontology review.
6. Separate approval for opt-in real capture.
7. Offline calibration and gate.
8. Separate approval for aggregate runtime shadow.
9. Separate approval for any real challenger send.

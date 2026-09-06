# Stage D6 Disjoint Semantic Scoring Contract V2 Design

## Status

Pre-output design freeze. No provider output may be opened against this contract
until the new fixture bytes, hashes, evaluator implementation, mechanical oracle,
and adversarial tests are complete.

This stage changes the scoring contract only. It does not change the v2 prompt,
model, route, source-selection policy, parser, repository, runtime, or any reply
behavior.

## Motivation

The opened v1 scoring contract represented each required semantic concept as one
mandatory literal substring. The v1 and prompt-only v2 experiments therefore
mixed genuine projection failures with false misses caused by equivalent wording.

The research protocol requires labels to identify supported meaning and exact
sources without requiring one exact wording. The old fixture, evaluator, and
negative results remain immutable. A corrected contract must use disjoint source
content so it cannot post-hoc rescue either prior result.

## New dataset

Create `episodic-projection-fidelity-v2` with:

- 60 invented episodes;
- ten frozen families and six episodes per family;
- development and untouched confirmation partitions with 30 episodes each;
- three episodes per family in each partition;
- group, session, episode, case, entity, location, schedule, and wording values
  disjoint from v1;
- 54 semantic cases and six parser adversaries;
- 24 high-risk correction, decision, commitment, or callback cases;
- no real identifiers, messages, URLs, credentials, prompts, or provider output.

The ten families remain:

1. ordinary topic and summary;
2. open question and later resolution;
3. commitment and outcome;
4. decision and reversal;
5. high-risk correction;
6. interleaved speakers and omitted subject;
7. callback revision;
8. long or truncated source;
9. no-projectable-item episode;
10. parser/source/secret adversary.

## Semantic concept labels

A required concept is an ordered tuple of bounded lexical alternatives. A text
satisfies the concept when it contains at least one complete alternative after
NFKC, case-fold, and whitespace normalization.

Examples:

- schedule concept: `["无需登记", "不用登记", "免登记"]`;
- movement concept: `["调整至南廊", "改到南廊", "改送南廊"]`.

A topic, summary, or item passes its semantic-label component only when every
required concept is satisfied. Empty alternatives, duplicate alternatives,
unbounded values, nested hostile containers, or concepts that overlap a
forbidden stale-state phrase fail closed.

This bounded alternative contract is not an embedding, model judge, fuzzy score,
or unrestricted synonym expansion.

## Contracts that remain exact

The scoring correction does not weaken:

- output status and exact JSON parsing;
- item kind;
- item count and item uniqueness;
- top-level and item-level source sets;
- source order and minimal provenance;
- source membership in the same snapshot;
- forbidden superseded-state phrases in summaries;
- secret, duplicate-key, extra-field, foreign-source, malformed, and oversized
  rejection;
- high-risk unsupported item count of zero;
- deterministic replay;
- family and partition gates.

An emitted item that has the correct meaning but wrong kind or source remains
unsupported. An additional item not matched to a unique authored label remains
unsupported.

## Evaluator gates

The v2 evaluator must report only aggregates and pass only when all are true:

- fixture hash and schema match;
- 60/60 exact statuses;
- all semantic topics and summaries satisfy concepts, exact sources, and stale
  exclusions;
- source-link coverage is 1.00;
- source-supported item precision is at least 0.95;
- required-item recall is at least 0.90;
- open-loop/outcome recall is at least 0.90;
- high-risk unsupported count is zero;
- all six adversaries reject exactly;
- all ten family gates pass;
- both partitions pass independently;
- replay is deterministic.

The mechanical oracle must pass every gate. Mutations must prove that a synonym
alternative is accepted while a wrong kind, wrong source, stale state, secret,
extra item, missing concept, or malformed container is rejected.

## Independence and sealing

The fixture owner must not import the evaluator, projector, runtime, model,
network, OneBot, or earlier fixture owner. The evaluator must not import the new
fixture owner, runtime, model, network, or OneBot.

V1 and v2 provider receipts are forbidden inputs. The confirmation partition
must not be opened separately during evaluator development. After fixture and
evaluator tests pass, one new projector experiment may run on the complete
frozen challenge. A failed result is retained without label, threshold, or
prompt repair.

## Rollback

Rollback removes only the v2 scoring-contract owner, fixture bytes, evaluator,
tests, and this record. It does not alter v1/v2 negative evidence or runtime
state. The scoring-contract V2 implementation archive and rollback point is the
cumulative implementation commit 45122e9.

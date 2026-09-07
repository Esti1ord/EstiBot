# Contextual Group-Chat Reference Curation

## Goal and User Direction

The user explicitly deferred the OCR review for seven days and requested analysis
of accumulated group-chat records, selecting useful material for later use.
Keep production OCR collection running and its frozen gates unchanged. This is
an independent, documentation-only curation task, not a new runtime experiment.

## Requirements

- Inspect existing authorized group archives read-only, including the previously
  nominated peer bot where identity can be established from the archive.
- Review surrounding turns, not isolated witty sentences. Separate observed
  interaction from inferred quality and unknown user satisfaction.
- Save anonymized, paraphrased case cards: context, useful action, limitations,
  unsuitable contexts, and future-use tags. Include negative/control cases.
- Keep private source locators outside Git; never publish raw chats, identifiers,
  timestamps, media references, prompts or credentials in research documents.
- Do not feed cases into prompts, factual memory or style learning automatically.

## Approach and Alternatives

Choose contextual cards over a catchphrase collection (loses conditions) or
automatic prompt injection (changes production beyond this request). Preserve
future retrieval tags, but defer retrieval implementation and human-rated
evaluation. Media-only context, uncertain identity, apparent praise and absent
follow-up must not be promoted into demonstrated quality.

## Acceptance Criteria

- [x] Record archive coverage, selection method and known limitations.
- [x] Save useful positive cases and contrasting failure/exclusion cases.
- [x] Distinguish observation, interpretation and future recommendations.
- [x] Verify source linkage privately and committed-document privacy.
- [x] Preserve runtime, OCR cohort, archive content and unrelated work.

## Open Questions

None blocking; existing user direction permits local curation without deployment.

## References

- `.trellis/spec/backend/chat-archive-guidelines.md`
- `.trellis/tasks/09-07-ordered-dialogue-quality-live/research/phase-04-contextual-realization.md`
- `docs/chat-naturalness-human-ab-rubric.md`

## Boundaries

No provider calls, QQ sends, private-image replay, sealed evaluation fixtures,
runtime changes, confidence scoring of personal facts, or claims of causal gains.
The original root goal is not completed by this reference collection.

## Batch 01 Result

Inventoried 21,415 archive records; reviewed 48 contextual windows plus a peer
preview. Saved 20 component/counterexample/exclusion cards. All 120 private source
references across 13 files verified; tracked-document privacy checks passed.
See `research/phase-01-contextual-curation.md` and `research/reference-cards.md`.
Further batches are optional follow-up work, not an automatic runtime learning job.

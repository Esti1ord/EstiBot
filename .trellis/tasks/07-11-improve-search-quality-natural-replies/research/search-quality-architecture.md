# Search Quality Architecture Notes

## Current Baseline

- Deterministic `decide_search()` emits one sanitized query.
- One AnySearch provider returns up to five normalized snippets.
- Successful identical requests are coalesced and cached.
- Evidence is bounded and treated as untrusted in the prompt.
- Direct failure produces one conservative final answer; proactive failure is
  silent.

## Main Quality Limits

- A single query misses alternative terminology, official pages, foreign-language
  sources, and different interpretations of ambiguous entities.
- Provider ordering is treated as relevance ordering; freshness, authority, and
  corroboration are not scored explicitly.
- Search snippets can be stale, truncated, or detached from the source page.
- The model receives evidence but the service does not yet prove that each
  high-risk claim is supported or detect contradictory sources.
- Stronger evidence instructions can accidentally make the final reply sound
  like a citation-heavy report.

## Decision

Use a bounded staged retrieval pipeline: SearchPlan -> concurrent recall ->
normalize/dedupe -> rank -> optional top-page fetch -> claim verification ->
natural answer rendering. Keep evidence IDs internal. Treat natural QQ output as
a separate contract from evidence rigor: the service can verify extensively
while the model answers briefly and conversationally.

## Stage 1 Boundary

Introduce a provider-neutral SearchPlan with deterministic query expansion and a
bounded concurrent executor. Do not add page fetching or a second external
provider in the same commit. Add prompt/output rules proving internal evidence
labels do not become visible source-list prose.

## Stage 2 Decision

Keep AnySearch as the default primary route and support an explicitly configured
SearXNG JSON secondary. Fan out providers inside each query's remaining plan
deadline, retain partial success, then rank every query/provider candidate in one
pass. Ranking combines lexical query relevance, category-sensitive publication
freshness, structural original-source authority, source-domain independence, and
content completeness with deterministic URL deduplication and domain diversity.
Provider provenance remains internal metadata and is never rendered or logged.

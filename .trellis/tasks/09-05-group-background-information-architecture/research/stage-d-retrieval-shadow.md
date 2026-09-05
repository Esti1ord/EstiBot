# Stage D: Retrieval Shadow

## Goal and hypothesis

Retrieve a small relevant set locally with provenance and no serial remote call or prompt influence.

## Baseline and variable

The control is the existing flat recent/profile/summary path. The treatment is deterministic group-local lexical retrieval over eligible learned facts. Existing persona, people, knowledge, recent, summary, style-availability, and archive-index owners also have a read-only adapter seam; it accepts already-loaded owner values and never rewrites their stores.

## Implementation

`BackgroundQuery` carries bounded current text, participant keys, topic terms, and budgets. A pure adapter now derives production queries from the exact immutable `ConversationFrame` already built after queue coalescing: direct uses its frozen prompt projection, proactive uses its frozen current projection, the current speaker becomes a group-scoped opaque participant key, and short continuation turns receive at most sixteen lexical terms from the latest four frozen turns. It deliberately does not infer an addressee from non-empty reply-context text because that value may be a placeholder; typed planner thread/reference fields remain deferred until the independent planner gate is frozen. Retrieval filters confidence below 0.60, ineligible lifecycle, expiry, contradictions, tombstones, and other groups before ranking. The merge helper deduplicates already-ranked source bundles under one fact/character budget.

## Safety and observability

Shadow and visible consumption read the same typed bundle. Shadow emits only route, fixed status, counts, a consumed boolean, and bounded latency. It emits no group/user identity, query, fact text, prompt, model output, path, provider, or exception.

## Evidence and limitations

Tests cover group isolation, read-only current-owner adaptation, source authority/freshness, local bounds, deduplication, missing/corrupt fail-open behavior, Shadow non-consumption, immutable-frame precedence over later event mutation, and identity-preserving frame propagation through direct and proactive queue workers. The first version uses lexical relevance and may miss paraphrases.

## Next gate

Proceed to replay only when local p95 and false-retrieval checks pass.

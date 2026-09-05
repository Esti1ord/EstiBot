# Current Background Information Owner Map

## Scope

This is a repository-backed architecture inventory. It contains no production group identifiers, message content, names, prompts, URLs, or retrieved archive records.

## Current data flow

```text
admin-curated files
  persona.md ---------> full group persona bundle ---------+
  people.md ----------> sender/@/keyword section matching -+--> legacy prompt sections
  knowledge.md --------> stable-knowledge helper ----------+

runtime state
  recent messages -----> bounded flat recent context ------+
  summaries -----------> bounded flat summaries -----------+
  session rhythm ------> low-cardinality style metadata ---+
  style SQLite --------> observe/inject-mode style cards --+

private archive
  normalized inbound/outbound daily records --> write-only; no prompt consumer
```

## Existing strengths

- All principal sources are group-scoped.
- Archive append safety, normalization, permissions, and failure isolation are already strong.
- Prompt sections are bounded and distinguish stable identity from recent context.
- Style and factual sources are separate modules.
- The Phase 1 `ConversationFrame` provides an immutable retrieval-query input.

## Structural gaps

1. Background sources have no common typed contract. A markdown section, a recent turn, a summary, and a learned style card expose unrelated shapes and trust semantics.
2. Relevance is reconstructed in multiple places. Member data uses direct/mentioned/keyword matching while recent context is largely positional.
3. The archive is durable but not retrievable. It cannot currently support topic callback or episodic recall.
4. Current summaries lose per-item provenance and make observation versus inference hard to distinguish.
5. Stable facts have no uniform freshness, contradiction, confidence, or revocation semantics.
6. Prompt compilation receives strings instead of a bounded evidence object, so it cannot audit why a background item was included.
7. Existing observability can count prompt sections but cannot attribute a dialogue error to missing, stale, false, or cross-thread background retrieval.

## Recommended seam

```text
ConversationFrame
  -> BackgroundQuery
  -> source adapters
       CuratedFileAdapter
       WorkingContextAdapter
       ArchiveEpisodeAdapter
       RelationshipAdapter
       GroupCultureAdapter (observe-only initially)
  -> candidate normalization/deduplication
  -> authority + freshness + contradiction policy
  -> bounded ranking
  -> EvidenceBundle
  -> later DialogueState / ReplyPlan / PromptEnvelope consumers
```

The source adapters should initially remain read-only. Existing files and archive formats stay authoritative owners; the new layer owns normalization, provenance, ranking, and retrieval decisions only.

## Candidate typed fields

- `EvidenceKind`: stable_fact, member_profile, relationship, group_norm, recurring_topic, episode, unresolved_commitment.
- `SourceKind`: persona, people, knowledge, recent_turn, summary, archive, style_observation, admin_memory.
- `Authority`: administrator_curated, participant_observed, system_inferred.
- `Freshness`: timeless, active, aging, stale, expired.
- Bounded relative source time or age bucket rather than precise passive timestamps.
- Confidence and contradiction state.
- Group scope plus private deletion/revocation key; identifiers never enter public summaries.
- Fixed inclusion/exclusion reason codes and token-cost estimate.

## First Shadow comparison

- Control: current bounded recent context, summaries, and current people/knowledge selection.
- Treatment: the same immutable frame plus local thread/provenance-aware retrieval over read-only adapters.
- Freeze generator, participation, planner version, prompt budgets, OCR, search, and sending.
- Prefer no-send replay first. Runtime Shadow may report only fixed evidence-kind counts, inclusion reasons, source classes, latency/token buckets, missing/error states, and zero remote calls.

## Required gates

- Relevant evidence recall and critical-fact coverage improve on invented/human-labeled cases.
- False retrieval, cross-group leakage, stale assertion, and contradiction suppression do not regress.
- Deletion or withdrawal removes the item from subsequent bundles and indexes.
- Local p95 and token budgets remain bounded; normal turns add zero remote calls.
- Archive corruption, missing sources, malformed records, or index drift fail open to control.
- Phase 2 planner remains frozen; Phase 3 cannot use disagreement counts as correctness labels.

## Feasible approaches

### A. Curated-first hybrid (recommended)

Administrator-curated persona/people/knowledge remain authoritative. Recent/archive observations produce provisional episodic candidates; inferred stable facts remain observe-only until confirmed or repeatedly supported under a later gate.

Pros: strongest safety, rollback, explainability, and gradual rollout. Cons: slower automatic knowledge growth and needs an approval/reconciliation path later.

### B. Direct automatic learning

Archive events are summarized and promoted into retrievable facts automatically.

Pros: fastest adaptation. Cons: highest risk of rumor fixation, sarcasm mislearning, privacy problems, contradiction, and hard-to-audit prompt contamination.

### C. Static curated retrieval only

Improve typed retrieval over persona/people/knowledge and ignore archive-derived background.

Pros: simplest and safest. Cons: does not solve episodic callbacks or evolving group context, which are central Phase 3 goals.

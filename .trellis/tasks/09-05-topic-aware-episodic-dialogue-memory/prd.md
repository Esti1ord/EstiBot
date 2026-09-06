# Topic-Aware Episodic Dialogue Memory

## Status

Implementation is in progress. Stages A through C have focused evidence.
Stage D11 passed the frozen disjoint V5 offline gate and a controlled write-only
production smoke with zero model, send, retrieval, or prompt influence. The
retained production gap is 92 legacy source candidates with fixed unsupported
status. The next required slice is automatic archive reconciliation and recovery
hardening before Stage E retrieval Shadow.

## Goal

Implement a group-isolated episodic dialogue memory layer that improves callbacks,
topic continuity, reference handling, corrections, outcomes, and unresolved-item
recall. It must not turn learned facts into a second raw archive or add a serial
model call to the normal reply path.

## Behavioral Gap

The current memory forms are useful but structurally incomplete:

- raw archives preserve messages but are not bounded reply-time evidence;
- recent context handles the immediate thread but loses older topic structure;
- legacy summaries use capacity-driven boundaries and lack episode identity,
  source spans, correction links, open-loop lifecycle, and ambiguity abstention;
- background facts model proposition truth, not event sequence or topic return.

The fact store's `0.60` threshold remains the truth-confidence gate for stable
propositions. Episodic memory instead requires separate segmentation,
projection, freshness, and retrieval judgments.

## Frozen Architecture Decision

Add a separate event-sourced episodic-memory subsystem:

~~~text
ConversationFrame
  -> EpisodeQuery
  -> EpisodicMemoryRepository
  -> EpisodicEvidenceBundle
  -> retrieval Shadow comparator
  -> later EvidenceCoordinator / ReplyPlan
~~~

Each group owns a private `groups/<group_id>/episodic_memory.sqlite3`, separate
from `background_facts.sqlite3`.

### Ownership

- `ChatArchive`: only raw-message owner and explicit rebuild source.
- `RecentContext`: highest-priority immediate working context.
- `LegacySummary`: unchanged Phase 3 control.
- `BackgroundFacts`: stable proposition truth and the existing `0.60` gate.
- `EpisodicMemory`: bounded episodes, temporal links, projections, corrections,
  outcomes, and open-loop lifecycle.
- `DialoguePlanner`: current-turn interpretation only; no persistent memory.
- Future `DialogueEvidenceCoordinator`: budgets typed evidence without merging
  stores or weakening current-message precedence.

### ADR-lite

**Context:** Flat turns and summaries cannot reliably represent callbacks,
interleaving, correction, outcome, or unresolved state. Fact confidence does not
measure episode quality. Planner treatment is not yet authorized for use.

**Decision:** V1 uses deterministic local episode formation and frame-only local
retrieval. An optional semantic projector runs asynchronously and writes only
strictly validated, source-linked items. Retrieval abstains when weak or
ambiguous.

**Consequences:** Legacy summaries coexist with episodic memory during
evaluation. Planner hints, prompt consumption, embeddings, proactive influence,
and legacy retirement remain independent later variables.

## Architectural Invariants

1. Every read query derives from the exact immutable `ConversationFrame`.
2. Every episode object is group-scoped and transactionally validated.
3. No episode stage adds awaited remote work to reply processing.
4. Learning, projection, retrieval Shadow, and prompt use have independent
   default-off switches.
5. A callback creates a new current episode linked to the older episode.
6. Competing plausible old threads cause abstention, never arbitrary selection.
7. Open episodes remain covered by recent context and are excluded from ordinary
   episodic prompt evidence.
8. Retention is long-term; age changes freshness, not deletion.
9. Deletion writes tombstones so rebuild cannot recreate removed state.
10. Current text, quote context, and recent turns always outrank memory.
11. A successful raw archive append is eventually reconciled into derived
    memory without requiring routine operator action; reconciliation is bounded,
    asynchronous, idempotent, and never blocks replies.
12. Stored or projected chat content remains data-only and cannot acquire prompt
    role, tool, participation, or policy authority.
13. Query, selection, budgeting, and rendering for one reply use one
    version-consistent evidence snapshot or return empty evidence.

## Required Contracts and Storage

Define immutable contracts for:

- episode lifecycle, temporal relation, assignment quality, projection state,
  item kind/lifecycle, and freshness;
- bounded turn candidate, assignment, projection proposal, query, reserved
  Planner hint, evidence item, and evidence bundle values.

Sensitive fields must be hidden from representations and passive observability.

Schema v1 contains:

- `schema_meta`;
- `episodes`;
- `episode_turns`;
- `episode_items`;
- `episode_item_sources`;
- `episode_links`;
- `episode_tokens`;
- `episode_tombstones`;
- `index_state`.

The repository owns idempotency, lifecycle transitions, revision-safe writes,
same-group source validation, local retrieval, deletion, rebuild checkpoints,
backup/export/reset, and fail-closed corrupt or future schemas.

Raw message bodies are not duplicated into `episode_turns`. Eligible projected
items may contain bounded private text only when all source links belong to the
same group, episode, and revision.

## Write-Side Requirements

Learning begins only after accepted-event checks, deduplication, self-echo and
command policy, secret rejection, and the raw archive attempt. It learns valid
group turns regardless of whether the bot speaks.

A dedicated bounded per-group coordinator remains independent of background
facts, OCR, context compaction, and style learning. Pressure or failure may drop
derived work but may never delay or alter a reply.

Frozen initial bounds:

- 64 pending candidates globally and 16 per group;
- 12 turns or 6,000 characters per structural batch;
- 150 ms batch window;
- 15 second asynchronous projector timeout;
- 20 minute active continuation gap;
- 6 hour maximum uninterrupted episode span;
- 365 day ordinary callback horizon;
- no automatic age deletion or provider retry.

The pure segmenter uses explicit anchors, correction/resolution markers, one
unique recent follow-up, bounded lexical topic features, time, and ambiguity.
Ambiguous membership is not persisted.

## Projection and Retrieval

Semantic projection is separately enabled, asynchronous, and write-only. Exact
structured output must cite candidate-local sources. Unknown fields, duplicate
keys, wrappers, missing/foreign sources, oversize values, credentials, malformed
containers, or inconsistent transitions are rejected. Provider confidence never
authorizes eligibility.

V1 query derivation is frame-only and local. Retrieval selects only validated,
dormant/closed, same-group, non-tombstoned episodes with complete eligible
provenance. Ranking is a stable tuple over exact anchor, compatible relation,
topic match, participant overlap, unresolved-item match, freshness, and recency.

Frozen direct budget:

- at most two episodes;
- at most six items;
- at most 900 rendered characters.

Proactive candidates may be measured in Shadow, but initial proactive prompt
consumption is zero.

## Planner and Prompt Boundaries

Phase 3 V1 must not import or consume Planner treatment. Its real blind-human
gate and cross-date runtime gate remain pending.

After both gates pass, a standalone Shadow may compare frame-only retrieval with
the same query plus one resolved high-confidence Planner hint. Missing,
unresolved, low-confidence, or version-mismatched hints return the exact control.

Visible use is allowed only after offline, production Shadow, and blind-human
evidence gates. The first direct experiment uses an equal-budget
`MemoryContextArm`:

- control: existing legacy-summary slot;
- treatment: episodic context in the same slot, layer, position, and budget.

It must not append an extra section. Recent context, background facts, Planner
state, participation, model route, generation, OCR, search, validation, and send
remain fixed.

## Configuration, Administration, and Privacy

Required independent default-false settings:

- `EPISODIC_MEMORY_LEARNING_ENABLED`;
- `EPISODIC_MEMORY_RECONCILIATION_ENABLED`;
- `EPISODIC_MEMORY_PROJECTION_ENABLED`;
- `EPISODIC_MEMORY_RETRIEVAL_SHADOW_ENABLED`;
- `EPISODIC_MEMORY_PROMPT_ENABLED`;
- `EPISODIC_MEMORY_ALLOWED_GROUP_IDS`.

The allowlist intersects the canonical active-group registry. Effective-state
helpers distinguish configured from active.

Local authenticated administration provides aggregate diagnostics, private
inspection, enable/disable, deletion/resolution, participant-linked deletion,
explicit archive and token-index rebuild, private export/backup, and reset.

Passive output contains only fixed enums/booleans, bounded counts/durations, and
allowlisted versions. It never exposes identities, keys or hashes, topics, item
text, exact times, paths, SQL, prompts, model/provider identity, URLs,
credentials, or exception text.

## Staged Implementation

1. **Stage A — contracts and repository:** schema, validation, lifecycle,
   idempotency, links, tombstones, local query, backup/reset. No runtime/provider.
2. **Stage B — deterministic segmentation replay:** invented cases for
   interleaving, callbacks, corrections, resolution, ambiguity, gaps, restart,
   rebuild, and cross-group attempts.
3. **Stage C — write-only runtime learning:** asynchronous structural persistence
   with exact route/output/call-count equivalence.
4. **Stage D — asynchronous projection:** strict source-linked derived items,
   fail-closed validation, and no reply-path effect.
5. **Recovery hardening — automatic archive reconciliation:** a separately
   gated default-off write-only slice that closes crash/restart gaps before any
   production retrieval Shadow.
6. **Stage E — frame-only retrieval Shadow:** compare episodic retrieval with the
   unchanged flat recent/legacy control; no prompt use.
7. **Stage F — blind human evidence audit:** two annotators plus adjudication.
8. **Stage G — direct equal-budget visible experiment:** separately authorized,
   reversible memory-slot swap; pause for review at this major checkpoint.
9. **Stage H — Planner-hinted retrieval Shadow:** only after Planner gates pass.
10. **Stage I — proactive applicability:** only after direct benefit and
   participation safeguards; old relevance cannot raise speak probability.

Each stage requires a standalone research record and exact rollback commit.
Failed evidence remains frozen.

## Evaluation and Rollback

The full frozen protocol is
`research/phase-3-evaluation-and-rollout-protocol.md`. Minimum gates include:

- at least 48 invented cases with required-family coverage;
- callback/long-range Recall@1 improves by at least 20% relative and four cases;
- wrong-thread intrusion at most 2%, with zero designated high-risk intrusions;
- ambiguity abstention at least 95% and open-loop state F1 at least 0.90;
- zero cross-group, deleted, tombstoned, secret, malformed, or disabled leakage;
- local retrieval p95 at most 25 ms;
- at least 200 production Shadow candidates over at least seven operational
  dates and two active groups;
- zero added remote calls, awaited work, prompt/generation/send influence.

Rollback order is prompt use, retrieval Shadow, archive reconciliation,
projection, learning, runtime wiring, then the exact stage commit. Code rollback
never silently deletes data.

## Acceptance Criteria

### Design task

- [x] Current owners and concrete data-flow seams are documented.
- [x] Episode semantics are distinct from raw archive and fact truth.
- [x] Lifecycle, provenance, correction, deletion, rebuild, idempotency, and
  group-isolation contracts are frozen.
- [x] The first implementation slice is local, reversible, and behavior-invariant.
- [x] Controls, treatments, metrics, gates, and high-risk subsets are frozen.
- [x] Planner fallback and visible prompt boundaries are explicit.
- [x] Stages and rollback points are implementation-ready.
- [x] Automatic crash/restart reconciliation is separated from the Stage D
  semantic variable and required before production retrieval Shadow.
- [x] Memory-to-prompt authority isolation and version-consistent evidence
  snapshots are explicit contracts.
- [x] Research files contain no private identifiers, chat content, credentials,
  prompts, URLs, or provider output.

### Later implementation goal

- [x] Stage A contracts and repository pass their focused gate.
- [x] Stage B deterministic segmentation passes the frozen replay gate.
- [x] Stage C write-only runtime integration preserves behavior and call counts.
- [x] Stage D projection passes strict validation and fidelity gates.
- [ ] Recovery hardening converges after crash/restart without blocking replies,
  duplicating active sources, or resurrecting tombstoned content.
- [ ] Stage E retrieval Shadow passes offline and production health gates.
- [ ] Stage F blind-human evidence relevance gate passes.
- [ ] Stage G receives separate authorization and reaches user review.
- [ ] Stages H and I begin only after their prerequisites pass.

## Out of Scope

- Production deployment or visible activation before the corresponding gates.
- Changes to participation, social action, language realization, model routing,
  OCR, search, validation, or sending in Stages A through F.
- Planner treatment use before its independent gates pass.
- Embeddings, vector databases, knowledge graphs, microservices, or multi-agent
  orchestration in V1.
- Memory-local deletion based only on age or inferred inactivity. Registered
  groups retain memory long term; canonical group deprovisioning owns explicit
  whole-group cleanup when a group leaves the active registry.
- Migration or deletion of existing event-like background facts.

## Research References

- `research/current-context-and-memory-owner-map.md`
- `research/episodic-memory-architecture-options.md`
- `research/target-architecture-and-staged-plan.md`
- `research/phase-3-evaluation-and-rollout-protocol.md`
- `research/stage-a-contracts-and-repository-implementation.md`
- `research/stage-b-deterministic-segmentation-replay.md`
- `research/stage-c-write-only-runtime-learning.md`
- `research/stage-d-asynchronous-semantic-projection-design.md`
- `research/stage-d8-host-owned-projection-skeleton-design.md`
- `research/stage-d8-host-owned-projection-skeleton-preflight.md`
- `research/stage-d9-host-skeleton-projector-v3-negative-result.md`
- `research/stage-d10-deterministic-extractive-projection-design.md`
- `research/stage-d10-deterministic-extractive-projection-negative-result.md`
- `research/stage-d11-outcome-anchored-extractive-projection-design.md`
- `research/goal-ready-architecture-and-implementation-blueprint.md`
- `../09-04-structural-dialogue-capability-refactor/research/architecture-diagnosis-and-refactor-roadmap.md`
- `../09-04-structural-dialogue-capability-refactor/research/program-completion-matrix.md`

## Definition of Done

- Stages A through F plus the pre-Stage-E recovery hardening slice are
  implemented and pass their frozen offline, safety, privacy, latency,
  durability, and human-evidence gates.
- Stage G is implemented only after separate visible authorization and pauses at
  its required major checkpoint.
- Stages H and I remain prerequisite-gated and cannot be inferred complete from
  earlier stages.
- Every stage has a standalone research record and exact rollback commit.
- The task remains `in_progress` until the applicable implementation and
  verification evidence is complete.

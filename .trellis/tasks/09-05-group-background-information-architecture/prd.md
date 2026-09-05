# Group Chat Background Information Architecture

## Goal

Design a provenance-aware, group-isolated background information layer that helps the bot retrieve the right stable facts, member relationships, group norms, topic history, and unresolved conversational context without flattening all available text into every prompt.

This task implements the complete background-learning and retrieval architecture behind independently switchable write, retrieval, replay, and visible-consumption gates. The user authorization on 2026-09-05 is an explicit protocol override permitting this task to enter the future EvidenceBundle/topic-retrieval phase without waiting for the planner Phase 2 human and cross-time gates. Participation, social-action, language-realization, OCR, search, and model-routing variables remain frozen.

## What I already know

- Three production groups are currently enabled and have separate `persona.md`, `people.md`, `knowledge.md`, style databases, and private chat archives.
- Aggregate inventory: all three groups have persona/people/knowledge files and style databases; the restored private archives contain 50 files and about 4.1 MB in total.
- Current prompt construction reads stable files through separate helpers, extracts people information with flat section/keyword matching, and uses a bounded recent-context cache plus summaries.
- The private chat archive is deliberately write-only with respect to prompts; it currently has no retrieval adapter.
- The structural refactor already defines the target seam `ConversationFrame -> EvidenceBundle -> DialogueState` and identifies topic-thread/episodic retrieval as Phase 3.
- Runtime latency is generation-dominated, so ordinary turns should not gain another serial remote model call.
- Production planner Shadow is active for the three allowlisted groups but remains observer-only.

## Assumptions (frozen)

- The first useful architecture should be a modular-monolith component, not a new service or multi-agent subsystem.
- Existing private files and archives should remain source adapters initially; a storage migration is unnecessary for the first Shadow.
- Background observations and inferred facts must be distinct. Inferred facts cannot silently become authoritative prompt facts.
- Retrieval must be bounded, group-isolated, provenance-bearing, deletable, and fail-open to the existing prompt path.

## Open Questions

None. The user delegated remaining architecture choices to engineering judgment.

## Decision (ADR-lite)

**Context**: The background layer needs authority, storage, extraction, confidence, retention, and consumption policies for facts inferred from ordinary group-chat messages.

**Decision**:

- Use broad full automatic learning, including third-party personal claims.
- Use a dedicated asynchronous background semantic extractor so passive messages are learnable without blocking replies.
- Persist observations and consolidated facts in one private `groups/<group_id>/background_facts.sqlite3` database per group.
- Retain observations and facts indefinitely unless explicitly deleted or removed with the group.
- Recompute confidence deterministically from evidence; only lifecycle-eligible facts with confidence >= 0.60 may influence dialogue background.
- Reject authentication credentials and secrets before persistence.
- Use local deterministic indexed retrieval for version 1; no remote embeddings or serial model call in the reply path.
- Roll out through contracts/store, offline extraction, write-only Shadow, retrieval Shadow, no-send replay, and finally a separately gated visible experiment.
- Implement every stage in this task, including a reversible production consumer, while preserving independent gates and default-safe rollback switches.
- Treat the user instruction as the explicit protocol override required to implement Phase 3 background behavior; empirical gates still decide whether each production switch is enabled.

**Consequences**: The system gains durable adaptive group memory and episodic recall, while accepting additional background provider cost and the risk of incorrect personal facts. Strong contradiction, tombstone, provenance, capacity, and rollback contracts are mandatory.

## Requirements (frozen)

- Define typed background evidence kinds for stable group facts, member profiles/relationships, group norms, recurring topics, episodic events, and unresolved commitments.
- Automatically extract fact observations from eligible group-chat messages and consolidate them into confidence-scored learned facts.
- Permit broad personal and group-background fact categories, including third-party claims, without requiring self-disclosure.
- Reject authentication credentials/secrets before persistence regardless of confidence; this includes passwords, cookies, access tokens, API keys, and private keys.
- Persist learned facts under each groups/<group_id>/ directory using a private, transactional group-isolated store.
- Retain fact observations and consolidated facts indefinitely unless explicitly deleted or removed with the group; do not use age alone to delete records.
- Keep historical/superseded records distinguishable from currently eligible facts so long-term retention cannot bypass the 0.60 use threshold.
- Automatic learning must not require per-fact human approval, while fact usage remains governed by confidence, freshness, contradiction, and sensitivity policy.
- Only facts with recomputed confidence >= 0.60 may be selected into an EvidenceBundle or affect a reply; lower-confidence facts must have zero prompt influence.
- Every retrieved item must carry a source class, confidence, freshness/TTL semantics, and revocation/deletion identity; observations and inferences remain distinguishable.
- Build read-only adapters over existing `persona.md`, `people.md`, `knowledge.md`, recent context, summaries, style state, and private archives rather than duplicating their storage logic.
- Derive retrieval queries from the immutable `ConversationFrame` and, only after Phase 2 is frozen, the typed planner result.
- Produce one bounded `EvidenceBundle`; prompt compilation consumes that bundle and does not independently re-infer background relevance.
- Keep low-risk ordinary turns local and deterministic. No default serial remote parser, embedding API, or extra generator call.
- Enforce strict group isolation, content-safe aggregate observability, explicit missing/error states, and removal-only rollback.
- Evaluate flat current-context control versus thread/provenance-aware retrieval treatment in a default-off no-send or Shadow path before any visible use.
- Implement authenticated local administration for aggregate health, per-group fact inspection, disable/enable, fact/subject deletion, group reset, export, and index rebuild.
- Implement independent configuration switches for learning, retrieval Shadow, and prompt consumption, with explicit group allowlists and fail-open behavior.
- Integrate eligible EvidenceBundle facts into a bounded prompt section only when the visible-consumption gate is enabled; disabling the gate must restore the existing prompt behavior without a data migration.

## Technical Approach (frozen)

- Store automatic learned facts in one private `groups/<group_id>/background_facts.sqlite3` database per group.
- Keep immutable/bounded fact observations separate from consolidated facts.
- Reuse the existing SQLite safety model: exact schema, WAL, transactions, private modes, read-only validation, backup/reset, TTL/decay, and content-safe diagnostics.
- Keep the chat archive as the raw observation owner; do not duplicate complete message history in the fact database.
- Run extraction and consolidation asynchronously so reply latency and current output remain unchanged.
- Recompute confidence from stored support, speaker diversity, recency, contradiction, explicitness, correction, and extractor-version signals rather than trusting one model score.
- Do not automatically rewrite `knowledge.md`; authored and inferred authority remain structurally separate.

## Acceptance Criteria (frozen)

- [x] A complete owner/data-flow map identifies every current background source and prompt consumer.
- [x] Typed contracts express evidence kind, provenance, authority, confidence, freshness, scope, and deletion semantics.
- [x] Invented replay fixtures cover stable facts, member aliases/relationships, recurring group context, topic callbacks, stale facts, contradictions, and cross-group isolation.
- [x] Treatment improves relevant-evidence recall without unacceptable false retrieval, stale assertion, token, or latency regressions.
- [x] Boundary tests prove 0.599999 is excluded, 0.60 is eligible subject to all other gates, and malformed/nonfinite confidence is excluded.
- [x] Retention tests prove old and superseded records remain auditable but cannot influence replies when confidence or lifecycle state is ineligible.
- [x] Raw archive content, names, identifiers, and retrieved text never enter passive logs, metrics, or research evidence.
- [x] Sensitive-category fixtures prove broad personal facts are eligible while credential/secret fixtures are rejected before database writes.
- [x] Production prompts, model calls, decisions, and sends remain unchanged until a separately authorized visible experiment passes its gates.
- [x] Phase 2 gates are not bypassed or mixed with the new retrieval variable.
- [x] Asynchronous runtime learning is bounded, allowlisted, non-blocking, independently disableable, and demonstrably leaves the current reply event unchanged.
- [x] Retrieval Shadow produces a typed, bounded, non-consumed EvidenceBundle with content-safe comparison metrics.
- [x] The visible prompt consumer is independently gated, bounded, fail-open, and removable without changing participation, planner, model, OCR, search, language, or send logic.
- [x] Authenticated local administration supports health, inspection, lifecycle controls, deletion/reset, export, and deterministic index rebuild without passive content leakage.
- [x] Unit, integration, invented replay, no-send comparison, migration, corruption, shutdown, and configuration-boundary tests pass.

## Definition of Done

- The architecture, authority policy, data contracts, repository, extractor, service, runtime learning, retrieval Shadow, replay evaluator, visible consumer, administration, privacy/deletion model, tests, rollout gates, and rollback are implemented and documented.
- All frozen acceptance criteria have executable evidence, and every production behavior remains independently reversible.

## Implementation Plan

1. Contracts and per-group repository with invented tests.
2. Offline asynchronous extractor study with frozen fixtures.
3. Default-off write-only runtime Shadow and capacity/health observability.
4. Local retrieval Shadow producing a non-consumed EvidenceBundle.
5. Fixed-generation no-send replay and human relevance labels.
6. Separately authorized visible rollout after upstream and background gates.

## Out of Scope

- A vector database, remote embedding provider, remote memory agent, or second serial LLM call in the normal path.
- Changes to participation, social action, language realization, OCR, web search, model routing, or send behavior.
- Treating style imitation as factual background knowledge.
- Tuning participation, social role/action, language realization, OCR, search, or model routing as part of this background-memory experiment.

## Technical Notes

- Parent architecture: `.trellis/tasks/09-04-structural-dialogue-capability-refactor/research/architecture-diagnosis-and-refactor-roadmap.md`.
- Current background owners: `group_files.py`, `profiles.py`, `context_store.py`, `chat_archive.py`, `admin_memory.py`, `style_learning/`, and prompt assembly in `runtime.py`/`prompt_service.py`.
- Research: `research/current-background-information-owner-map.md`.
- Protocol override: the user explicitly authorized complete implementation on 2026-09-05 and delegated subsequent design choices to engineering judgment.
- `trellis mem` was unavailable in this environment, so historical decisions were recovered from repository-owned research and specs instead of session logs.

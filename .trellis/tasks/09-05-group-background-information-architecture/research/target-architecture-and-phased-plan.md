# Target Architecture and Phased Plan

## Outcome

Build a group-isolated automatic background-memory subsystem that converts eligible group-chat messages into durable, confidence-scored facts and later retrieves only facts with recomputed confidence at or above 0.60.

The subsystem is a modular-monolith component. It does not add a service, agent network, vector database, or serial model call to the reply path.

## Target flow

```text
accepted inbound group turn
  -> FactLearningCandidate
  -> per-group bounded queue
  -> asynchronous semantic extractor
  -> untrusted structured FactProposal
  -> deterministic validation and credential rejection
  -> FactObservation
  -> transactional consolidation
  -> ConfidenceScoredFact
  -> local indexed retrieval
  -> BackgroundEvidenceBundle
  -> future PromptEnvelope consumer
```

The write path and read path are independently switchable. Initial implementation is write-only Shadow; later retrieval Shadow still has no prompt consumer.

## Module ownership

### `background_facts_contracts.py`

Pure immutable contracts:

- `FactKind`: person_attribute, relationship, preference, experience, health, location, group_norm, group_event, recurring_topic, external_claim, unresolved_commitment.
- `ClaimPolarity`: supports, contradicts, correction, retracts.
- `FactLifecycle`: candidate, eligible, contradicted, superseded, disabled, deleted.
- `ExtractionCertainty`: explicit, implied, uncertain.
- `FactObservation`: bounded subject/predicate/object claim, speaker/source identity, source turn identity, extraction signals, and timestamps.
- `ConfidenceComponents`: support mass, contradiction mass, speaker diversity, explicitness, self-claim/correction, recency, and extractor version.
- `ConfidenceScoredFact`: canonical claim, recomputed confidence, lifecycle, and bounded provenance counts.
- `BackgroundQuery` and `BackgroundEvidenceBundle`.

Private content and identifiers are hidden from repr and all passive summaries.

### `background_facts_repository.py`

One `groups/<group_id>/background_facts.sqlite3` database per group.

Responsibilities:

- exact schema and migration;
- private directory/file validation;
- WAL, busy timeout, foreign keys, write lock, transactions;
- observation idempotency;
- canonical fact upsert;
- contradiction/supersession graph;
- confidence recomputation;
- FTS5 or deterministic lexical index;
- disable/delete/reset/export/admin operations;
- read-only diagnostics and safe backup.

It reuses the safety conventions of the existing style-learning SQLite repository but remains a separate database and domain owner.

### `background_facts_extractor.py`

Owns strict extractor input/output schemas and prompt construction. Model output is untrusted. It may propose facts but cannot set final confidence, lifecycle, deletion state, group scope, or prompt eligibility.

### `background_facts_service.py`

Coordinates prescreen, extraction, validation, consolidation, retrieval, and fixed aggregate outcomes. It has no runtime globals and receives repository, extractor, clock, and policy ports.

### Runtime adapter

Thin runtime wiring owns:

- environment parsing;
- explicit group allowlist;
- candidate scheduling after allowlist/deduplication/archive acceptance;
- global/per-group capacity;
- shutdown drain/cancel;
- runtime stats/admin aggregate callbacks;
- future EvidenceBundle attachment.

No fact-learning result returns into the current event, planner, prompt, model, or send path during Shadow.

## Storage schema

Suggested version-1 tables:

- `schema_meta(key, value)`
- `fact_observations(observation_key, subject_key, predicate, object_text, kind, polarity, speaker_key, source_turn_key, observed_at, extractor_confidence, explicitness, self_claim, correction, uncertain, extractor_version, status)`
- `facts(fact_key, subject_key, predicate, canonical_object, kind, confidence, lifecycle, support_mass, contradiction_mass, distinct_speakers, first_seen, last_seen, eligible_since, superseded_by)`
- `fact_support(fact_key, observation_key, weight)`
- `fact_contradictions(left_fact_key, right_fact_key, relation, first_seen, last_seen, resolution)`
- `fact_tombstones(tombstone_key, subject_key, predicate, object_key, created_at, reason)`
- `index_state(source, checkpoint, extractor_version, updated_at)`
- an FTS5 virtual table over the canonical retrieval text if FTS5 is available; otherwise a deterministic token table.

The database stores extracted claims and evidence links, not complete message bodies. The private chat archive remains the raw-history owner.

## Ingestion policy

Eligible:

- allowlisted inbound group messages after transport deduplication and self-echo rejection;
- normalized visible text;
- messages whether or not the bot replies;
- broad personal, relationship, health, location, experience, preference, group-event, and group-norm claims;
- third-party claims and uncertain claims, retained with weaker evidence weight.

Rejected before extraction or persistence:

- bot messages and generated echoes;
- commands and operational test traffic;
- empty/placeholder-only content;
- raw media bytes or locations;
- passwords, cookies, bearer/access tokens, API keys, private keys, and equivalent authentication secrets;
- malformed, oversized, duplicate, or wrong-group inputs.

## Extraction architecture

Use a dedicated asynchronous background semantic extractor.

- The reply path only enqueues a bounded candidate.
- One active batch per group.
- Short batching window to combine nearby turns and resolve omitted subjects/corrections.
- Separate global and per-group pending limits.
- Dedicated provider deadline and output cap.
- No first-version retry.
- Exact JSON schema with duplicate-key rejection and bounded claim counts.
- Failure drops the batch or records a fixed status; it never blocks or changes a reply.

Recommended initial bounds, subject to fixture verification:

- up to 12 turns per batch;
- up to 4,000 normalized input characters;
- up to 12 proposed claims;
- up to 4 concurrent extraction groups;
- up to 64 pending group batches;
- 15-second provider deadline;
- one extraction call per batch.

## Confidence model

A provider score is only one observation signal. Final confidence is recomputed locally from stored evidence.

Recommended interpretable form:

```text
support_mass = combine(independent positive observation weights)
contradiction_mass = combine(independent negative/correction weights)
confidence = calibrated_ratio(
    support_mass,
    contradiction_mass,
    distinct_speaker_support,
    explicitness,
    self_claim,
    correction,
    uncertainty,
    recency,
    extractor_reliability
)
```

Rules:

- exact finite built-in values only;
- confidence clamped to 0..1 and persisted with fixed precision;
- a single third-party claim cannot reach high confidence solely from provider certainty;
- an explicit self-claim or explicit correction has higher evidence weight;
- repeated copies from the same speaker have diminishing weight;
- bot-origin or echoed wording has zero learning weight;
- contradictions lower confidence and remain auditable;
- explicit correction can supersede an older fact without deleting history;
- long-term retention does not freeze confidence;
- only lifecycle `eligible` and confidence >= 0.60 may enter retrieval output;
- 0.599999 is excluded; exactly 0.60 is eligible if all other gates pass.

The exact weights must be calibrated on frozen invented and human-labeled fixtures before production consumption. They may not be tuned after viewing the final gate set.

## Retrieval architecture

Initial retrieval is local and deterministic:

1. Build `BackgroundQuery` from the immutable `ConversationFrame`: current text, named/quoted participants, planner thread/reference fields when Phase 2 is frozen, and bounded recent topic terms.
2. Search only the current group database.
3. Filter lifecycle, confidence >= 0.60, tombstones, contradictions, and configured kind policy.
4. Rank by lexical relevance, reference/addressee match, confidence, evidence diversity, and support recency.
5. Deduplicate overlapping facts and conflicting variants.
6. Return at most eight facts and a bounded character/token budget.
7. Include provenance and uncertainty instructions in the private bundle; passive telemetry sees only counts/buckets.

No remote embeddings in version 1. The interface preserves a retrieval port so a later independently evaluated local embedding or FTS improvement can be tested without changing storage contracts.

## Retention and deletion

- Observations and facts are retained indefinitely by default.
- Superseded and contradicted rows remain auditable but are not necessarily eligible.
- Explicit fact deletion writes a tombstone before deleting or disabling retrieval rows.
- Member deletion removes or disables subject-scoped observations, facts, support edges, search index rows, and cached bundles.
- Group deletion removes the complete `background_facts.sqlite3` family together with the other group-private stores.
- Archive deletion does not silently rewrite fact history; a separately authorized reconciliation job removes facts whose sole provenance was deleted.
- Backups are private, explicit, and independently removable.

## Administration

Authenticated local admin operations:

- aggregate summary;
- search/list content-bearing facts for one selected group;
- inspect support/contradiction provenance;
- disable/enable fact;
- delete fact or subject;
- reset group fact database;
- export private fact data;
- rebuild index from retained observations;
- view queue/store health.

Passive admin summary contains only counts, confidence/lifecycle/kind buckets, queue capacity, schema version, and fixed health states.

## Experimental topology

### Stage A: contracts and repository

Invented fixtures only. No runtime import, model, archive, prompt, or send.

Gate: schema, transactions, idempotency, confidence recomputation, contradiction, deletion, privacy, and hostile-path tests pass.

### Stage B: extractor offline study

Frozen invented Chinese group-chat fixtures with gold claims, corrections, jokes, uncertainty, multi-person claims, and credentials.

Gate: critical claim recall improves over deterministic control; false facts, wrong subjects, secret retention, and malformed output stay below frozen limits.

### Stage C: write-only runtime Shadow

Default off and explicitly allowlisted. Asynchronous extraction writes observations/facts but no code reads them for replies.

Gate: sample/date minimum, error/capacity/timeout rates, provider cost, database health, zero reply latency effect, zero prompt/model/send drift, and content-safe observability.

### Stage D: retrieval Shadow

Build control and treatment bundles from the same frame. Treatment is not passed to prompts.

Gate: human-labeled relevant-fact recall, false retrieval, contradiction, stale use, cross-group leakage, local p95, and token budget.

### Stage E: fixed-generation no-send replay

Freeze planner, generator, and prompt layout; compare current background sections with the new EvidenceBundle on labeled cases.

### Stage F: visible rollout

Only after Phase 2 and all background gates pass, enable a separate small allowlist with kill switch. Do not change participation, model, search, OCR, or language style in the same experiment.

## Required metrics

- candidates, filtered, queued, busy, extracted, stored, duplicate, contradicted, superseded, rejected-secret, malformed, provider-error, storage-error;
- confidence/kind/lifecycle/freshness buckets;
- extraction and local retrieval latency buckets;
- queue depth and batch size buckets;
- facts selected and prompt-budget buckets in later Shadow;
- zero content, group/user IDs, claims, hashes, prompts, model output, paths, URLs, provider/model identity, or exception strings in passive outputs.

## Rollback

- Disable extraction scheduling.
- Disable retrieval/evidence consumer independently.
- Existing prompt and reply paths remain control.
- Keep or remove each per-group database according to explicit operator choice.
- No migration of persona/people/knowledge/archive/style data is required.
- Reverting code leaves existing SQLite files inert.

## Risks accepted by product choice

Broad automatic learning and indefinite retention increase false-personal-fact and stale-fact risk. The architecture compensates with provenance, contradictions, local confidence recomputation, a 0.60 use gate, lifecycle filtering, deletion, and staged Shadow evidence. These controls reduce risk but cannot make automatically inferred personal facts perfectly correct.

## Implemented architecture note

The completed implementation keeps existing source owners unchanged and adds a read-only adapter seam over their already-loaded values. Learned facts use the dedicated per-group repository. Runtime production consumption currently attaches only the learned-fact treatment bundle, avoiding duplication of persona/people/knowledge/recent/summary sections; the adapter/merge seam is available for subsequent no-effect Shadow comparison before any consolidation of those established prompt sections.

Production retrieval now consumes the same immutable `ConversationFrame` built
after direct coalescing or proactive dequeue. The frame-to-query adapter uses the
frozen direct prompt/current proactive projection, current participant, and a
small recent-topic projection for short continuation turns. It does not guess a
quoted participant from display text; planner-provided thread/addressee fields
remain excluded until their separately governed Phase-2 result is eligible.

All three runtime switches are independent. In particular, a disabled or empty prompt consumer creates no placeholder background section, which preserves the control prompt topology exactly.

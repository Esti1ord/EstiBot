# Episodic Memory Architecture Options and Decision

## Decision criteria

The Phase 3 design is judged against the following constraints:

1. Improve callbacks, topic continuity, correction, and open-loop recall rather than merely increase context length.
2. Preserve a single generation call and add no serial remote dependency to the normal reply path.
3. Keep raw history, proposition truth, current-turn planning, retrieval, and prompt realization under distinct owners.
4. Support deterministic replay, provenance, deletion, correction, long retention, group isolation, and safe abstention.
5. Permit one-variable Shadow and visible experiments with an exact legacy control.
6. Fit the current modular-monolith and per-group private storage model without a one-shot rewrite.

## Comparable patterns

### Option A: Enrich the existing rolling summaries

Add timestamps, topic labels, and keyword search to the current summary deque.

Benefits:

- smallest implementation;
- reuses existing compaction scheduling and prompt section;
- easy immediate rollback.

Costs:

- compaction boundaries remain capacity-driven rather than topic-driven;
- source turns, correction chains, open-loop state, and deletion propagation remain weak;
- one mutable summary string conflates segmentation, projection, retrieval, and prompt consumption;
- cross-restart rebuild and idempotency are difficult;
- improving it would silently change the current control.

This is useful only as the frozen comparison arm.

### Option B: Store episodes as background facts

Represent a whole episode as `GROUP_EVENT`, `RECURRING_TOPIC`, or `UNRESOLVED_COMMITMENT` facts in the existing fact database.

Benefits:

- reuses private SQLite, retrieval, administration, and prompt rendering;
- no additional database owner.

Costs:

- proposition truth confidence is not episode segmentation or summary fidelity;
- contradictions between claims differ from a later resolution or callback;
- fact subject/predicate/object shape loses turn sequence and episode relations;
- the 0.60 threshold would incorrectly imply that a conversation episode becomes usable by accumulating speakers;
- fact retrieval cannot express safe ambiguity between two plausible historical threads.

This is rejected as a semantic ownership violation. Existing event-like fact kinds remain compatible data until a later migration, but new episodic state must not depend on their truth-confidence gate.

### Option C: Separate event-sourced episodic store with local retrieval

Create one private `episodic_memory.sqlite3` per group. Store stable episode structure, source-turn keys, temporal relations, bounded derived items, topic tokens, revisions, and tombstones. Raw source messages remain in the archive. Episode formation and semantic projection run asynchronously; retrieval is local and deterministic.

Benefits:

- clear separation from raw archive and proposition truth;
- exact idempotency, lifecycle, correction, resolution, and deletion semantics;
- safe local retrieval and abstention;
- supports independent structural, projection, retrieval, and visible-consumer experiments;
- aligns with the existing repository and bounded-worker patterns;
- later planner hints can be added as one optional query variable.

Costs:

- adds a new schema, lifecycle, administration surface, and rebuild path;
- temporarily maintains legacy summaries and episodic memory in parallel;
- requires explicit coordination to avoid duplicate prompt evidence.

This is the recommended architecture.

### Option D: Vector-first memory or a general temporal graph

Embed every message or summary and retrieve by semantic similarity, optionally with a graph of entities and events.

Benefits:

- stronger paraphrase recall;
- flexible long-range semantic search;
- possible future cross-episode clustering.

Costs:

- introduces model, embedding, index, dependency, migration, and score-calibration variables before episode correctness exists;
- semantic similarity alone does not prove temporal continuity, resolution, or correct addressee;
- difficult to preserve an exact local control and explain false retrieval;
- a general graph exceeds the current behavioral gap.

This is deferred. Embeddings may later replace only the topic-affinity component after the deterministic episode owner and evaluation protocol are frozen.

## ADR-lite

**Context:** Flat recent turns and unstructured summaries do not retain topic-thread identity or event lifecycle. The background-fact store is structurally strong but models proposition truth, not conversation episodes. Planner output is not yet authorized for consumption.

**Decision:** Implement Phase 3 as a separate per-group, event-sourced episodic-memory subsystem. V1 forms episode structure deterministically from accepted turns, uses an optional asynchronous strict semantic projector for bounded summaries and open-loop items, retrieves locally from the immutable frame, and abstains on ambiguous historical matches. Planner hints, prompt consumption, embeddings, and proactive influence are separate later variables.

**Consequences:**

- two private SQLite databases may coexist under a group directory;
- the legacy summary system remains unchanged until a visible treatment passes;
- event-like fact kinds are retained but are not the canonical episode owner;
- additional code is justified by stronger provenance, lifecycle, deletion, replay, and experimental isolation;
- storage/retrieval can proceed while Planner gates are pending because V1 imports no Planner treatment contract.

## Expansion sweep

### Future evolution

- A later evidence coordinator can combine episodic, factual, OCR, search, and quoted evidence under one typed budget without flattening their semantics.
- A planner-hinted query adapter can use high-confidence frozen thread/reference anchors after Phase 2 gates pass.
- A semantic-retrieval ablation can compare deterministic topic tokens with embeddings without changing storage or prompt behavior.

### Related scenarios

- Direct callback and omitted-subject replies need historical episode retrieval.
- Proactive speech must not be encouraged merely because an old relevant episode exists.
- Corrections and later outcomes must link episodes without rewriting raw history.
- Archive rebuild, explicit deletion, backup, export, and group removal need consistent lifecycle effects.

### Failure and edge cases

- Two equally plausible old episodes must produce an ambiguous empty bundle.
- A short turn with no unique current episode must remain unlinked rather than contaminating a topic.
- Projector timeout, malformed JSON, missing source references, secrets, or storage corruption must leave the route unchanged.
- Process restart may lose an in-memory unprojected batch; raw archive plus an explicit rebuild checkpoint remains authoritative.
- Deleting an episode or source record must create a tombstone so rebuild cannot silently recreate it.
- Open and recently active episodes must not duplicate the high-priority recent-context section.


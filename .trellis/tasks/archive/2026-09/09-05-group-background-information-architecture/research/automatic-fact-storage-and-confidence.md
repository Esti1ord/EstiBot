# Automatic Fact Storage and Confidence Policy

## Decision context

The user selected full automatic learning: eligible group-chat content should become confidence-scored facts stored inside each private group folder. This creates higher integrity requirements than the current style-learning samples because learned facts may affect factual dialogue behavior.

## Existing repository patterns

### Per-group SQLite

The style-learning repository already provides one isolated SQLite database per group with:

- private directory and file modes;
- regular-file, ownership, link-count, and schema validation;
- WAL mode, busy timeout, transactions, and process-side write locking;
- explicit schema versions and exact table-shape validation;
- confidence, sample count, first/last seen, decay, expiry, disable/reset, backup, and diagnostics;
- read-only immutable connections for passive reads.

This is the strongest reusable storage pattern in the repository.

### JSON and JSONL

- `self_learning.json` stores bounded low-weight samples and manual entries, but whole-file rewrites make concurrent fact consolidation and precise contradiction/deletion operations harder.
- The chat archive uses append-safe daily JSONL and is an authoritative observation source, but it is intentionally not a mutable fact index.
- Markdown files are human-maintained prompt sources. Automatically rewriting them would mix authored authority with inferred content and create difficult merges and rollback.

## Options

### A. Dedicated per-group SQLite (recommended)

Create `groups/<group_id>/background_facts.sqlite3`.

Suggested logical tables:

- `schema_meta`: exact schema version.
- `fact_observations`: bounded extracted claims, source speaker key, source turn key, observed time, extraction confidence, sensitivity decision, and lifecycle state.
- `facts`: canonical claim, kind, confidence, freshness, support/contradiction counts, first/last supported time, use tier, and disabled/tombstoned state.
- `fact_support`: many-to-many observation-to-fact evidence links.
- `fact_contradictions`: competing fact relation and resolution state.
- `fact_tombstones`: deletion/revocation markers preventing immediate relearning from stale archive scans.
- `index_state`: bounded archive checkpoint and extractor version.

Benefits: transactional consolidation, indexed retrieval, explicit contradictions, precise deletion, schema migration, and reuse of proven security patterns.

### B. Append-only fact JSONL plus materialized index

Keep observations in JSONL and build a separate index.

Benefits: excellent audit trail. Costs: two consistency owners, crash recovery across files, compaction, deletion complexity, and more migration work.

### C. Generated Markdown/JSON

Rewrite a human-readable learned-facts file.

Benefits: easy inspection. Costs: weak concurrency, fragile merge semantics, mixed authority, difficult contradiction graphs, and unsafe partial writes.

## Recommended separation

The archive remains the raw normalized observation owner. The new SQLite database stores extracted fact observations and consolidated facts, not a second copy of complete chat history.

```text
private archive / live eligible turn
  -> asynchronous fact extraction
  -> FactObservation
  -> sensitive/quality filter
  -> transactional consolidation
  -> ConfidenceScoredFact
  -> retrieval eligibility policy
  -> EvidenceBundle
```

Extraction and consolidation must never block the reply path. Missing database, lock timeout, schema mismatch, extraction failure, or contradiction leaves the current reply unchanged.

## Confidence is not a single model score

Recommended confidence combines bounded, independently inspectable signals:

- extraction confidence;
- explicitness of the statement;
- number of supporting observations;
- number of distinct supporting speakers;
- recency and decay;
- contradiction count and contradiction recency;
- whether the subject spoke about itself;
- whether the statement was quoted, rhetorical, joking, uncertain, or corrected;
- source and extractor version.

The database should store the component counts/bands needed to recompute confidence. It must not trust a serialized final confidence supplied by a model.

## Safety boundaries

- Reject credentials, authentication material, precise private addresses/contact data, financial identifiers, and other configured sensitive classes before persistence.
- Separate self-claims, claims about another member, group norms, events, and external-world facts.
- A single claim about another person should not become a high-confidence personal fact.
- Corrections and deletions create explicit negative evidence/tombstones.
- Learned facts remain group-local and never cross group directories.
- Passive logs expose only fixed result/status/kind/confidence/freshness buckets and counts.
- Admin inspection, export, disable, delete, and reset operations must be authenticated and content-bearing responses must remain on the private admin surface.

## Recommended first implementation boundary

The first implementation should define storage/contracts and run extraction/consolidation only on invented fixtures or a default-off no-prompt-consumer Shadow. It should not inject learned facts into production prompts while the structural dialogue Phase 2 gate is pending.

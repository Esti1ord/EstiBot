# Stage A Contracts and Repository Implementation

## Phase goal

Implement the first isolated slice of Phase 3: immutable episodic-memory domain
contracts and an exact-schema, private, per-group SQLite repository. This phase
must create no runtime wiring, provider call, prompt content, participation
change, or send behavior.

## Hypothesis

A separate repository can represent episode identity, temporal links,
provenance-complete derived items, lifecycle, deletion, and local retrieval
without reusing proposition truth confidence or duplicating raw turn text.

## Frozen baseline and variable

- Baseline: raw archive, recent context, legacy summaries, background facts, and
  Planner Shadow remain unchanged.
- Sole implementation variable: add offline episodic contracts and repository
  primitives.
- Provider calls: zero.
- Runtime consumers: zero.
- Prompt and send influence: zero.

## Implementation

Added:

- `qq_hermes_bridge/episodic_memory_contracts.py`;
- `qq_hermes_bridge/episodic_memory_repository.py`;
- `tests/test_episodic_memory_repository.py`.

The contract module defines strict immutable enums and values for episode
lifecycle, relations, assignment quality, projection state, item lifecycle,
freshness, routes, turn candidates, assignments, source-linked projection
proposals, frame-derived queries, and bounded evidence bundles.

The repository owns one `episodic_memory.sqlite3` below a private group
directory. Schema v1 contains the nine frozen tables from the design. It uses
short-lived connections, WAL, foreign keys, full synchronous writes,
parameterized SQL, an explicit per-repository write lock, exact table/column
validation, and read-only query connections.

Implemented repository behavior includes:

- idempotent turn assignment with collision and reordered-turn rejection;
- new episode creation, open continuation, and callback links to dormant or
  closed history;
- explicit abstention with no write for ambiguous or invalid assignment;
- deterministic episode and item lifecycle transitions;
- strict source-complete projection revisions;
- local bounded retrieval with exact-anchor precedence and competing-thread
  abstention;
- group mismatch rejection;
- episode, item, turn, and participant-linked tombstones;
- deletion-safe token rebuild;
- private list, inspection, export, backup, index checkpoint, diagnostics, and
  reset operations.

## Design decisions confirmed during implementation

1. Projection proposals carry a top-level bounded source-turn set. Every item
   source must be a subset of it, and every source must be an active turn in the
   same episode.
2. Topic and summary are top-level projection fields and cannot be duplicated as
   ordinary proposal items.
3. Direct query contracts enforce the frozen maximum of two episodes, six items,
   and 900 rendered characters.
4. Ordinary lifecycle transition cannot perform deletion. Tombstone-producing
   deletion methods are the only deletion owners.
5. A callback cannot target an open episode or itself. The pure segmenter must
   classify an open explicit anchor as continuation.
6. Raw candidate text is reduced to a private content digest before persistence.
   Derived projection text remains private and source-linked.

## Privacy and safety

- Sensitive text and keys are hidden from dataclass representations.
- Raw turn text is absent from the turn table and byte-scan tested.
- Database and sidecar files use mode `0600`; group directories use `0700`.
- Symlinks, hardlinks, unsafe modes, wrong ownership, malformed schemas, and
  future schemas fail closed.
- Repository diagnostics contain only counts, lifecycle totals, status, and
  schema version.
- No runtime stat, metric, log, admin route, prompt, or provider integration was
  added.

## Verification

Executed with the project virtual environment:

~~~text
python -m py_compile   qq_hermes_bridge/episodic_memory_contracts.py   qq_hermes_bridge/episodic_memory_repository.py   tests/test_episodic_memory_repository.py

python -m pytest tests/test_episodic_memory_repository.py -q
~~~

Result:

~~~text
15 passed
~~~

Coverage includes strict types and private representations, exact schema,
filesystem permissions, absence of raw turn text, idempotency, collision,
continuation, callback link semantics, ambiguity abstention, projection source
validation, open-episode exclusion, bounded retrieval, cross-group rejection,
anchor precedence, competing-thread abstention, revision supersession, item and
episode tombstones, participant deletion, future/partial/unsafe storage,
projection and item lifecycle, reordered inputs, backup, rebuild, and reset.

## Known limitations

- Stage B pure segmentation and its frozen invented replay are not implemented.
- No runtime learns turns yet.
- No semantic projector parses provider output.
- Retrieval is an offline repository primitive, not a runtime Shadow consumer.
- No visible prompt or proactive use is authorized.
- A full-suite result is deferred until the Stage A focused checks and adjacent
  storage regressions are combined in the next quality pass.

## Rollback

The Stage A rollback is removal of the two new owner modules and their focused
test. No existing runtime behavior or persisted production store depends on
them. Data deletion, once runtime storage exists in later stages, remains an
explicit separate action.

## Commit status

The cumulative Stage A-through-D implementation was committed at 45122e9.
For a Stage A-only rollback, revert the Stage A-owned paths listed above rather
than deleting later private data.

## Next gate

Stage B may begin only from these frozen contracts. It must implement a pure,
provider-free deterministic segmenter and a versioned invented replay covering
interleaving, callbacks, correction, resolution, ambiguity, short follow-up,
time gaps, repeated topics, restart, rebuild, and cross-group attempts. It must
not wire runtime or prompt consumption.

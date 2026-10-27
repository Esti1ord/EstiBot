# Local lexical RAG acceleration for archived chat

## Goal, baseline and hypothesis

The user requested inspection of historical-chat retrieval and an attempt to
accelerate it using RAG. This phase directly improves the existing memory-read
path. Baseline: `a342334`; unrelated pre-existing workspace changes are retained.

The answering model already owns a retrieval-augmented loop: `search_history`
selects group-local original records, `query_history` reads complete originals,
chronological context or replies, and the model answers from returned evidence.
`recall_events` separately retrieves admitted episodic summaries. Search currently
uses per-group SQLite time/account indexes but Python-casefold substring SQL over
joined full-text supplements. Every text search can visit most of the archive.

Initial read-only probes on the test-group index counted 71,774 messages in a
42.59 MiB database. A two-character query and an absent phrase took median
212.97/217.52 ms across three SQL executions. This is a measurable local retrieval
cost, not evidence that it dominates model or whole-reply latency.

Hypothesis: a local inverted candidate index improves selective literal searches
without changing returned evidence. The sole runtime variable is the candidate
retrieval implementation. No vector model, semantic ranking, prompt, generation,
participation, history selection, remote provider or request-budget change.

## Implementation and tradeoffs

`history_lexical.py` adds a contentless, detail-free FTS5 index of encoded Unicode
character pairs within each existing `history-index.sqlite3`. Character pairs
support common two-character Chinese queries; native trigram indexing alone would
miss this acceleration opportunity. Casefold and original substring semantics
remain identical. The encoded terms are private reversible lexical features,
not anonymized information and not an embedding model.

The index covers the selected original/supplement body, source author and each
forward node's own text. A necessary-condition expression narrows candidates;
original SQL still verifies all terms, phrases, exclusions, time, authors,
mentions, direction and same-node forward attribution. Existing source eligibility,
credential filtering, deletion and recall overlays still precede returned pages.
No top-K candidate cutoff, relevance reorder or loss of older matches is allowed.

A persistent dirty queue coalesces source/supplement updates and removals. Triggers
use only ordinary SQLite tables, keeping trusted_schema disabled. The original
archive parser and source-change detection remain the sole source authority.
Refresh uses a 0.5-second between-document scheduling slice; a single already
started long document can exceed that slice. Until all queued work is applied,
queries retain the exact scan. Readiness and queries share one read transaction,
so another process cannot expose newly changed rows against stale candidates.

SQLite below 3.43 or without FTS5 retains the scan. One-character, empty and
exclusion-only queries, or an OR branch lacking a positive multi-character term,
also scan. Schema changes are additive and leave user_version=2 intact: previous
code can run after rollback and its writes continue to invalidate derived terms.
FTS has no stored original-text copy or positions. Whole index files remain
private and rebuildable; removal of source/supplement data clears corresponding
candidate entries. Memory tombstones remain per-call read exclusions, matching
the existing archive-retention contract rather than deleting archive history.

Vector embeddings were not chosen for a latency fix: they add model/dependency,
index lifecycle and semantic-ranking variables without evidence of a synonym
recall problem. This phase does not claim semantic or paraphrase recall gains.

## Validation and negative evidence

Initial existing history/runtime regression: 16 passed, 16 failed because
column-qualified MATCH is unsupported with FTS detail=none. Corrected the SQL
owner to use table MATCH. Next run: 55 passed, one failed on a supplement UPSERT
whose conflict policy overrode a trigger's INSERT OR IGNORE. Explicit guarded
queue inserts fixed that actual incremental-ingestion error. Existing tests and
frozen fixtures were not weakened. Subsequent expanded run: 110 passed.

Final release collection: **239 passed, zero failures/errors/skips**, including
26 new cases for result/page parity, Unicode, boolean syntax, bounded catch-up,
restart, removal, revocation, exclusions, group isolation, forward nodes,
migration/old-writer updates, missing FTS and concurrent snapshot consistency.
All **609** source/test hashes match the final run manifest. Named Python
compilation and whitespace checks pass. No full-suite claim is made.

The final regression artifacts are in `/tmp/qq-history-lexical-release/`.
Reproduce the exact collection:

```sh
CONVERSATION_CANDIDATE_STAGE= ./venv/bin/python scripts/verify-tests.py \
  --output-dir /tmp/qq-history-lexical-release \
  tests/test_history_lexical.py \
  tests/test_history_query.py \
  tests/test_history_runtime.py \
  tests/test_history_recovery.py \
  tests/test_memory_tools.py \
  tests/test_chat_archive.py \
  tests/test_chat_archive_migration.py \
  tests/test_shared_message_improvements.py \
  tests/test_shared_messages.py \
  tests/test_shared_messages_runtime.py \
  tests/test_episodic_recall.py \
  tests/test_episodic_recall_runtime.py
```

## Performance experiment

`scripts/benchmark-history-lexical.py` uses invented records by default. Its
optional `--database` opens a selected existing database read-only and backs it
up into RAM; temporary storage is explicitly in memory. Only aggregate counts
and timings are printed. No original content, source handles, names, identifiers,
prompts or credentials enter this report, and nothing is sent to a provider.

Final real-snapshot comparison used **71,777** messages, five repetitions per
probe and alternating scan/index order. Both complete SQL hit sets and full
rendered first-page JSON match exactly. Each arm starts an independent equivalent
cursor session. An initial tool-page benchmark accidentally reused the same
cursor allocator between arms; its equality check failed on continuation handles.
The benchmark was corrected rather than weakening the parity assertion.

| Probe | Matches | Scan SQL ms | Indexed SQL ms | Scan page ms | Indexed page ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| two_char | 4 | 208.402 | 0.515 | 249.011 | 29.154 |
| common | 43 | 218.941 | 2.723 | 127.717 | 38.442 |
| model | 107 | 226.897 | 1.904 | 122.738 | 32.266 |
| no_match | 0 | 210.13 | 0.49 | 239.216 | 28.819 |

Median rendered-page cost fell from **122.7–249.0 ms to 28.8–38.4 ms**, roughly
3.3–8.5 times faster for these probes. Page measurements include exact filtering,
coverage statistics, eligibility/credential checks, projection and serialization,
but exclude filesystem synchronization, repository exclusion loading, model
latency and transport. They are local snapshot results, not live end-to-end SLAs.
Four selective probes do not establish a distribution across all user queries.

The in-memory initial build took **3.210 seconds** and added **16.086 MiB** to the
snapshot. A separate invented 72,000-row run also preserved results and reduced
rendered pages from roughly 122–126 ms to 12 ms. Its repetitive corpus and smaller
index growth are not substituted for real-data estimates. Negative/no-hit queries
are included; broad matches and one-character fallbacks can have smaller gains.

Reproduce invented measurements with:
`./venv/bin/python scripts/benchmark-history-lexical.py`.
For a local authorized snapshot, add `--database <group-local-index>`; never put
a private path or raw query result in a shared report.

## Privacy, rollout and rollback

No private configuration change, external embedding service, historical data
transfer, extra model call, autonomous speaking or QQ test message is introduced.
The existing global recall permission and per-group storage binding still own
access. The retrieval optimization is shared by existing groups using the tool;
new controller rollout remains confined to its original single test-group scope.
Other groups build their own index lazily, never reading another group's terms.

Test-group on-disk prewarm processed 71,777 messages in seven slices, **3.437
seconds** total, with zero new archive bytes read and lexical_ready=true. This
mutated only the disposable derived database. Operational snapshots and warm-up
aggregates are ignored local files under `reports/history-lexical-rag-20261028/`
with directory0700/files0600.

Reloaded only `qq-bot.service` at **2026-10-28 01:06:54 Asia/Shanghai** after
checking zero queued/active/direct/proactive work and platform pending calls,
with no active memory organizer job. No NapCat restart hook is present. At
01:08:58, health was OK, service active/running, NRestarts=0, and QQ was
online-confirmed with a fresh heartbeat. No history-index error counter was
recorded in this new process. Before/after snapshots match for controller stage,
scope, budget, agent limits, voice/editor/consistency flags and private/proactive
switches. This is deployment readiness, not an observed natural tool request.

Rollback is the implementation commit containing this report, located with
`git log -1 --format=%H -- qq_hermes_bridge/history_lexical.py`. Revert only that
commit and reload the idle bridge; old code ignores the additive index and queue
triggers preserve later catch-up. Do not delete source archives. The derived
SQLite index may be rebuilt under normal stopped-service maintenance if needed.

## Next checkpoint

Stop at this measured retrieval-acceleration checkpoint. Observe natural tool
latency and any index errors before adding another variable. Add semantic/hybrid
retrieval only if concrete synonym/paraphrase misses justify it, with a separate
challenge set, relevance metrics and source/deletion checks. Do not claim better
memory answers or human acceptance from mocked generation or faster SQL alone.

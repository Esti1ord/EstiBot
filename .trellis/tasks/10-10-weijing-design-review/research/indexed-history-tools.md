# Indexed local history tools — 2026-10-14

## Goal, authorization and baseline

The user approved improving `search_history` and adding `query_history` after
reviewing the archive/index/original-reading plan. This directly improves
specific historical recall and attribution. Current administrator persona is
authoritative; its file and environment configuration remain unchanged. No task
ceremony, extra provider, group permission lists, private or proactive expansion.

The previous history search first selected admitted active event-memory turns,
then scanned original daily archives with fixed recent-candidate/result ceilings.
Consequently archived but never-admitted messages and most successfully sent bot
answers could not be retrieved. Dates differed between history and image tools.

## Implementation and design decisions

- Keep original daily JSONL/TXT schemas, parsers and fingerprints compatible.
  Add source-bound daily details supplements for longer received text, actual
  mention/reply relationships and reported forward authors/timestamps/own text.
  Do not duplicate short identical text. Persist expanded forward metadata with
  the existing shared-body supplement; complete reads outrank partial attempts.
- Deduplicate identified received/successfully sent messages under the existing
  append lock, including restart. Preserve no-ID append compatibility.
- Add disposable group-local SQLite indexes with incremental source positions,
  metadata/tail verification, source removal/replacement handling and resumable
  incomplete lines. Coalesce background updates, and synchronize on queries.
- `search_history` searches all available archives with combined literal keyword,
  time, account, mention, reply, direction, type, shared-source and forward-author
  conditions before keyset pagination. Quoted operators are literal terms, and
  literal backslashes survive. Forward author and words match the same own node.
- `query_history` supports original read/find/offset, chronological neighbors,
  direct replies and coverage. Same-second order uses actual source positions;
  large neighbor pages keep the anchor and expose continuation.
- Reuse stable group account keys and global model-recall settings. Existing
  event/item/turn deletion and disable rules are reread as an exclusion overlay,
  without restricting never-admitted messages. Recalled or removed source bodies
  cannot reappear through warm read/context/reply operations.
- Native answering model owns when/how/when-to-stop retrieval. No extra planner
  request or semantic index. Existing reply trace tools capture execution and
  timings; aggregate counters expose supplement and indexing failures. The
  existing editor preserves quoted authors, timestamps, negation and corrections.

This is an implementation validation, not a single-variable behavioral A/B
experiment. There is no claim of improved human-rated naturalness or statistically
significant end-to-end response latency.

## Validation

Synthetic temporary fixtures cover full-archive admission independence, exact
local/UTC-equivalent dates, renamed/ambiguous accounts, self/mention separation,
literal AND/OR/exclusion/phrases/paths, combined queries, pagination, long text,
same-second chronology, correction context, replies, inline/fetched forward
authors, source deletion/replacement/rebuild, incremental indexing, partial lines,
warm recalls, unknown legacy fields and invalid read/cursor/foreign parameters.
Runtime integration executes real history tools through a mocked native model:
search -> original context -> final answer. QQ sends and real model calls are
absent. Background task coalescing and global switch rechecks are exercised.

Initial compatibility failures were caused by echoing query words in empty
results; eliminate the redundant query echo rather than weakening deletion
assertions. One integration assertion incorrectly used an output field from a
different API; corrected to the runtime's actual reply field.

Final regression: **476 passed in 30.51 seconds**. Command:

```sh
venv/bin/python -m pytest -q tests/test_history_query.py tests/test_history_runtime.py tests/test_chat_archive.py tests/test_chat_archive_migration.py tests/test_memory_tools.py tests/test_answer_agent.py tests/test_episode_originals.py tests/test_shared_message_improvements.py tests/test_memory_archive_backup.py tests/test_episodic_memory_repository.py tests/test_episodic_memory_service.py tests/test_episodic_memory_reconciliation.py tests/test_image_memory.py tests/test_shared_messages_runtime.py tests/test_reply_actions.py tests/test_reply_mechanism.py tests/test_reply_trace.py tests/test_reply_compression.py tests/test_contextual_tone.py tests/test_transcript_prompt.py tests/test_direct_reply_inflight.py tests/test_uniform_group_permissions.py tests/test_speaker_identity_runtime.py tests/test_memory_all_groups.py tests/test_memory_candidate_capacity.py tests/test_public_evidence_followup.py tests/test_search_answer_provenance.py
```

Python compilation and scoped `git diff --check` also pass. No raw runtime
messages, identifiers, prompts, queries, evidence, endpoints or credentials are
included here.

## Local performance evidence

Authorized local-only warm-up indexed 82,338 messages across seven groups, with
zero partial groups at measurement. Total cold build time was 8,332.67 ms across
all groups. Three first-page browse samples per group gave group-median latency
median 2.94 ms/max 15.16 ms. Original-read median was 2.27 ms/max 18.92 ms.
One keyword-hit and one synthetic no-match measurement per group gave:

| Operation | Group median (ms) | Maximum (ms) |
| --- | ---: | ---: |
| Common literal keyword | 3.71 | 28.07 |
| Synthetic no-match full scan | 4.11 | 108.09 |

These measurements exclude provider latency, use prebuilt indexes and do not
measure production model selection quality or extra tool-round latency. No real
history was transmitted to a provider. Offline probe scripts and aggregate
results are under `/tmp/esti-history-*-benchmark*`.

## Boundaries, rollback and limitations

Keep group-local ownership, actual successful-send provenance, original source
boundaries and existing effective deletion. Supplements store visible received
content and account/reply metadata, not binary media or raw RPC wrappers. Finite
storage/scan/page fuses explicitly report incomplete material and do not impose
final reply-length limits. Old missing fields and truncated originals cannot be
invented; this implementation does not download an assumed full NapCat history.

Prechange scoped sources: `/tmp/esti-history-before-454a915v`.
Exact manifest, protected-file digests and created-file list:
`/tmp/esti-history-backup.json`. Review patch: `/tmp/esti-history-review.patch`.
Restore only these scoped sources and remove newly created source modules when
rolling back; restart the bridge. Original archives and supplements remain intact;
the index is disposable. No commit was created in the extensively dirty shared
workspace, so unrelated earlier work remains untouched.

## Deployment and final verification

Deployed at 00:43 Asia/Shanghai on 2026-10-14 by restarting only `qq-bot.service`,
after queue, active-worker, direct-inflight and proactive-inflight counts were
zero. Verified service active/running, bridge healthy, reverse OneBot connected,
QQ online, zero reverse event errors and zero pending platform calls. NapCat's
container start timestamp is unchanged. Uniform group permissions remain active,
private/proactive switches remain off, and persona/environment SHA-256 digests
match the prechange snapshot. No test message was sent to QQ.

Deployment record: `/tmp/esti-history-deployment.json`; bounded deploy script:
`/tmp/esti-history-deploy.py`; content-safe status script:
`/tmp/esti-history-check.py`. Current runtime reads the existing settings and new
native schemas; indexes were prebuilt without changing original archived rows.

Future improvements should follow observed missed queries/attribution or latency
gaps; do not add vector services or mandatory model passes without evidence.

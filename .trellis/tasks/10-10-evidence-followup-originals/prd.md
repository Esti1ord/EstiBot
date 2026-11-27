# Evidence follow-up and original-event reading

## Goal
Implement the two approved mechanisms in order: reusable public evidence for follow-ups, then model-selected original reading of recalled group events.

## Phase 1
- Store bounded actual public source excerpts, retrieval times, executed public queries and honest omission metadata alongside successfully sent answers only.
- Render capsules separately from answer prose and evict them with their answer.
- Snapshot only retained records into native tools. The model selects a previous record ID for public query continuation or page re-reading; no raw chat or generated hints enter public search projection.
- Reusing old evidence does not claim fresh verification; stale/conflicting facts remain independently checkable.

## Phase 2
- Recall assigns session-local event handles; read_episode opens the current eligible original turns for that event.
- Reuse digest-verified archive reading and stable account labels; chronological output, reply targets when available, honest missing/truncated status and continuation.
- Revalidate deleted/disabled/group eligibility on each read, including cached sources. No expanded archive consent or restoration of deleted records.

## Acceptance criteria
- [x] Prior source capsules survive cache roundtrip and successful send, with group isolation and no orphaned eviction.
- [x] Model-selected follow-up queries use only actual public lookup material; current task stays last.
- [x] Old records, invalid selectors, stale sources and failed rechecks do not invent provenance.
- [x] Recall/read tool chaining returns ordered original messages and excludes deleted or foreign events.
- [x] Long original messages/events can be continued without inventing or silently discarding remaining text.
- [x] Related regression tests, compile and health checks pass.

## Boundaries
No extra compulsory model call, reply-length preset, persona edit, new database, web provider change, proactive/private enablement or unrelated refactor. No live QQ test messages. Existing dirty work is preserved; keep independent phase records and an incremental rollback patch.

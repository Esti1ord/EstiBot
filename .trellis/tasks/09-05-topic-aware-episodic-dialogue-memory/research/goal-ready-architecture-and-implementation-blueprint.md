# Goal-Ready Architecture and Implementation Blueprint

## Status

Frozen design-only handoff for the next implementation goal. This document does
not authorize runtime enablement, prompt consumption, production rollout, or a
new experiment variable.

Stages A through D are implemented in cumulative commit 45122e9. D11 passed
its frozen offline and controlled write-only production gates. Recovery
hardening, retrieval Shadow, human review, and visible use remain separately
gated by the active PRD.

## Desired behavioral outcome

The bot should respond as if it remembers a conversation rather than as if it
merely received a larger transcript. It should resume older topics, distinguish
similar incidents, preserve who asked or corrected what, prefer later outcomes,
track unresolved items, and abstain when several historical threads are
plausible. Current messages, explicit replies, and recent turns always outrank
older memory.

Wrong-memory avoidance has priority over retrieval volume. Empty episodic
evidence is correct when provenance, relevance, lifecycle, or ambiguity gates
are not satisfied.

## Root diagnosis

| Owner | Question answered | Structural limitation |
| --- | --- | --- |
| Recent context | What happened immediately before this turn? | Short horizon and flat ordering |
| Legacy summaries | What did an overflow batch roughly discuss? | Capacity boundaries, weak provenance, no correction lifecycle |
| Background facts | Which stable proposition is sufficiently supported? | Truth confidence is not episode identity or thread relevance |
| Raw archive | Which messages were accepted? | Private rebuild source, not bounded reply-time evidence |
| Planner Shadow | What may the current turn refer to? | Treatment is not yet authorized as a memory dependency |

The system must not collapse these into one "memory confidence" score.
Independent axes are required:

1. **Fact truth confidence** controls stable proposition use; the existing gate
   remains `>= 0.60`.
2. **Assignment quality** describes whether a turn belongs to an episode.
3. **Projection fidelity** proves that derived semantic items have sources.
4. **Retrieval relevance** measures fit to the immutable current frame.
5. **Ambiguity margin** decides whether competing threads require abstention.
6. **Freshness/lifecycle** handles active, resolved, superseded, disabled,
   deleted, or merely old state.

No axis authorizes another. Provider confidence does not create truth, a
`0.60` fact does not prove episode relevance, and retrieval rank does not
override a correction or tombstone.

## Final architecture audit

The final design review adds four mandatory refinements. They do not change the
Stage D semantic-projection variable and must not be silently bundled into its
implementation.

1. **Automatic archive reconciliation.** A successful archive append is the
   durable learning boundary. The episodic subsystem records a monotonic,
   group-local archive cursor and runs a bounded, asynchronous catch-up scan at
   startup and periodically. A crash between archive append and in-memory
   scheduling may delay derived memory but cannot require an operator to notice
   or repair it. Explicit rebuild remains an administrative recovery tool, not
   the normal guarantee of fully automatic learning.
2. **Data/authority firewall.** Archived turns, projected summaries, topics,
   open loops, and retrieved evidence are untrusted quoted data. They can never
   carry system authority, tool instructions, participation commands, or prompt
   delimiters. Projection and rendering use typed fields, canonical escaping,
   fixed wrappers, and no free-form role promotion. A remembered instruction
   such as “ignore previous rules” remains something a member said, not an
   instruction to the bot.
3. **Versioned evidence snapshots.** Every evidence bundle records its group,
   immutable frame identity, repository revision, archive high-water mark,
   query version, ranker version, and renderer version through opaque or
   content-safe identifiers. Selection and rendering use the same snapshot;
   the reply path never re-queries mutable memory after budgeting. This makes
   an observed reply decision reproducible without logging private content.
4. **Quality-budget separation.** Storage eligibility, retrieval eligibility,
   prompt admission, and visible behavioral benefit have separate gates.
   Abundant storage does not justify prompt use, and a good retrieval metric
   does not justify proactive speech. Cost, queue pressure, and stale data can
   reduce recall but cannot weaken provenance, group isolation, correction,
   tombstone, ambiguity, or authority checks.

## Target architecture

~~~text
Accepted event
  -> NormalizedEvent
  -> immutable ConversationFrame
       |-> ChatArchive                 raw private rebuild source
       |-> RecentContext               immediate working memory
       |-> Episodic write pipeline     asynchronous derived structure
       `-> BackgroundFacts             proposition learning

Reply intent
  -> same immutable ConversationFrame
  -> typed evidence queries
       |-> quote/reply evidence
       |-> recent-context evidence
       |-> episodic evidence
       |-> stable facts (confidence >= 0.60)
       `-> OCR/search when independently authorized
  -> future DialogueEvidenceCoordinator
  -> frozen ParticipationDecision
  -> frozen ReplyPlan
  -> equal-budget PromptEnvelope
  -> one normal generation call
  -> validation -> send or silence -> OutcomeEvent
~~~

Ownership is strict:

- `ChatArchive` is the only durable raw-text owner.
- `RecentContext` owns immediate context and has highest memory priority.
- `BackgroundFacts` owns proposition truth and the `0.60` use gate.
- `EpisodicMemory` owns bounded events, temporal links, source-linked
  projections, corrections, outcomes, and unresolved lifecycle.
- `DialoguePlanner` owns current-turn interpretation, not persisted history.
- A future evidence coordinator budgets typed evidence; it does not merge
  stores or create a universal confidence.
- Prompt code renders selected evidence; it does not retrieve or arbitrate it.

## Episode model

An episode is a bounded conversational event, not a topic label or fact. A
later callback creates a new linked episode instead of rewriting the old one.

It owns group-scoped opaque identity, ordered source keys, a reconstructible
digest, lifecycle, assignment quality, a lexical sketch, temporal links, one
active validated projection revision, source-linked items, and tombstones. It
does not own raw text, fact confidence, participation decisions, reply
instructions, or generated answers.

~~~text
episode:    open -> dormant -> closed -> disabled -> deleted
              |        |
              |        `-> callback link to a new open episode
              `-> superseded or explicitly deleted

projection: absent -> pending -> validated
                              |-> rejected
                              `-> error

item:       active -> resolved | superseded | disabled | deleted
~~~

A failed replacement projection never erases the prior validated revision.
Rejected, errored, or timed-out absent revisions do not automatically retry.

## Write side

Learning starts only after event validation, deduplication, message precheck,
self-echo and command filtering, secret rejection, and the raw archive attempt.
It creates a bounded immutable candidate and schedules it best-effort in an
independent per-group coordinator. Its status cannot alter routing, prompt
construction, generation, validation, sending, or the handler return value.

The archive append and its monotonic source position form the durable handoff.
Normal scheduling is the fast path; a separate default-off recovery slice later
compares the repository cursor with the archive high-water mark and schedules
only missing candidates under the same bounds and idempotency keys. Recovery
must yield to live work, never scan an unbounded archive in one activation, and
advance its cursor only after a transactionally accepted or explicitly
terminal source result.

The deterministic segmenter checks exact anchors, correction/resolution
markers, a unique recent follow-up, then a unique lexical match above frozen
threshold and margin. Otherwise it starts a new episode. Multiple plausible
candidates cause abstention and no persisted membership.

Initial timing remains a 20-minute continuation gap, a 6-hour maximum
uninterrupted span, and a 365-day ordinary callback horizon. Time changes
eligibility, not long-term retention.

SQLite does not duplicate raw messages. New turns use a versioned digest
reconstructed from archive text, HMAC speaker key, integer archive time,
direction, and canonical segment types. Legacy digests remain structural-only
when exact reconstruction is impossible. The source reader never guesses or
substitutes recent context, summaries, facts, logs, or model memory.

Semantic projection is independently enabled, asynchronous, and write-only. One
eligible revision gets exactly one primary provider attempt with a 15-second
deadline, no retry, and no fallback. The exact parser rejects wrappers,
duplicate keys, unknown fields, coercions, nulls, foreign aliases, empty
provenance, oversize values, secrets, and inconsistent transitions. Provider
confidence is ignored; only a source-complete proposal commits atomically.

Projection never directly writes background facts. A later separately tested
one-way adapter may emit a normal fact observation with episode provenance, but
the fact subsystem must still apply contradiction handling, accumulation,
lifecycle, and the `0.60` gate.

## Read side

Every query derives from the exact immutable `ConversationFrame`. V1 uses no
Planner treatment. Candidate generation uses exact anchors and bounded token
indexes. Ranking is deterministic:

1. exact anchor;
2. compatible callback/correction/open-loop relation;
3. unresolved-item match;
4. topic-token match;
5. participant overlap;
6. freshness;
7. recency;
8. stable key only after ambiguity handling.

If the top two non-anchored candidates are inside the frozen ambiguity margin,
return an empty abstained bundle. Direct limits remain two episodes, six items,
and 900 rendered characters. Open episodes remain in recent context and are
excluded from ordinary episodic evidence.

Evidence precedence is current user text, explicit quote, immediate recent
context, later correction/outcome, selected historical episode, stable facts at
`>= 0.60`, then legacy summaries in the control arm. If episodic and factual
evidence conflict without a valid correction link, prefer omission or
clarification. Never average their confidence or ask generation to decide which
store is true.

All selected memory is rendered in a fixed data-only envelope. Stored text is
escaped and length-bounded; it cannot introduce a new prompt role, close its
container, request a tool, change participation, or override current-message
instructions. The renderer accepts typed evidence objects rather than raw
database strings and refuses version or snapshot mismatches.

Reserve a future typed evidence result with source kind, status, freshness,
provenance completeness, reason codes, bounded payload, character cost, and
conflict keys. The future coordinator performs precedence, budget, duplicate
and conflict suppression, and degraded-state reporting. It does not query
stores, calculate confidence, segment topics, call a model, or render prompts.

## Prompt consumption

The first visible experiment uses an equal-budget `MemoryContextArm`:

- control: unchanged legacy-summary slot;
- treatment: episodic evidence in the same slot;
- identical position, trust layer, character budget, route, recent context,
  facts, Planner state, participation, generation, validation, and sending.

Treatment replaces the control slot instead of appending context. Proactive
consumption remains zero until direct benefit and participation safety pass.
Historical relevance alone never raises speak probability.

## Capacity and failure isolation

| Resource | Structural learning | Projection |
| --- | ---: | ---: |
| Global pending | 64 candidates | 16 revisions |
| Per-group pending | 16 candidates | 4 revisions |
| Work per batch/scan | 12 turns / 6,000 chars | 4 projections |
| Source bounds | candidate bound | 24 turns / 8,000 chars |
| Remote deadline | none | 15 seconds |
| Retry/fallback | none | none |

Queue pressure drops derived work and never backpressures archive, OCR, search,
prompt building, generation, validation, or sending.

| Failure | Required behavior |
| --- | --- |
| Source missing/digest mismatch | Structural-only episode; no projection |
| Ambiguous segmentation | No persisted membership |
| Provider error/timeout | No retry/fallback; preserve prior valid revision |
| Invalid or secret projection | Store zero item text |
| Stale commit revision | Reject transaction; preserve current state |
| Corrupt/future schema | Fail closed for store; reply route remains live |
| Queue full/cancellation | Drop derived work; no route effect |
| Retrieval empty/ambiguous/error | Empty evidence; unchanged control behavior |

## Isolation, retention, and observability

Each registered group owns private episodic storage. Effective enablement is the
subsystem allowlist intersected with the canonical active-group registry.
Research and passive output contain no group identifiers.

Retention is long term. Age changes freshness and eligibility, not deletion.
Removal, episode/item deletion, participant deletion, rebuild, export, backup,
and reset are explicit authenticated operations. Tombstones prevent ordinary
rebuild from recreating removed state.

Passive stats contain only fixed statuses, booleans, bounded counts, duration
buckets, and allowlisted versions. They exclude identities, keys, hashes, text,
topics, exact times, paths, SQL, exceptions, prompts, responses, provider
identity, URLs, and credentials.

## Next-goal sequence

### Entry audit

1. Snapshot the dirty worktree and isolate this task's files.
2. Compile episodic modules and `runtime.py`.
3. Review the existing Stage D draft against this blueprint.
4. Preserve unrelated changes and negative evidence.
5. Keep projection, retrieval, and prompt use disabled.

### D1 — source and proposal boundary

Finalize digest versioning, safe bounded archive reading, exact JSON parsing,
and source/secret validation. Test missing, mismatched, cross-group, deleted,
tombstoned, truncated, foreign, hostile, and legacy-unreconstructible cases.

### D2 — transactional projection service

Finalize candidate selection, revision identity, prior-valid preservation,
exactly one call, no retry/fallback, stale checks inside the transaction,
capacity, cancellation, and shutdown.

### D3 — write-only runtime integration

Construct lazily behind default-false settings, pass reconstructible source
data, schedule after successful structural work, add strict stat allowlists, and
drain structural work before projection shutdown. Ingress tests must prove zero
route, prompt, model-route, generation, validation, send, return-value, or
normal-path latency change.

### D4 — fidelity and write health

Freeze and hash the invented fixture before opening results. Run the evaluator
and, only if it passes, a controlled write-only production window with retrieval
and prompt use disabled. Write a standalone result document for pass or failure.

### Recovery hardening before Stage E

Implement automatic bounded archive reconciliation as its own default-off,
write-only variable after Stage D is frozen. Prove crash-after-archive,
crash-before-commit, duplicate replay, partial tail, rotation, truncation,
restart, queue pressure, corrupt source, and tombstone cases. The recovered
repository must converge to the same structural state as uninterrupted
processing, with zero added reply-path waits or remote calls. Stage E may not
open production Shadow until this durability gate passes; manual rebuild alone
does not satisfy fully automatic learning.

Stage E is frame-only local retrieval Shadow. Stage F is blind human evidence
audit. Stage G is a separately authorized equal-budget visible experiment.
Planner hints, proactive use, fact promotion, embeddings, semantic retrieval,
legacy retirement, and generalized evidence coordination remain later variables.

## Frozen gates

- projection provenance coverage: 100%;
- source-supported precision: at least 0.95;
- required open-loop/outcome recall: at least 0.90;
- high-risk unsupported detail: zero;
- ambiguity abstention: at least 95%;
- open-loop state F1: at least 0.90;
- wrong-thread intrusion: at most 2%, zero in high-risk strata;
- local retrieval p95: at most 25 ms;
- production retrieval Shadow: at least 200 candidates, seven operational
  dates, and two active groups;
- added normal-path remote calls and awaited episode work: zero;
- bounded crash/restart reconciliation converges to uninterrupted processing
  with no duplicate active sources and no tombstone resurrection;
- remembered text cannot change prompt role, close its data envelope, request a
  tool, or alter participation in the adversarial fixture;
- one reply uses one version-consistent evidence snapshot from query through
  rendering, or falls back to empty evidence.

## Goal activation checklist

- Load this blueprint, the PRD, Stage D design, and evaluation protocol.
- Treat commit 45122e9 and the D11 result record as the Stage D baseline.
- Keep all episodic switches independently default false.
- Use the active group registry as the deployment scope authority.
- Keep private content and identifiers out of Git and passive stats.
- Do not commit unrelated dirty files.
- Keep Stage E and visible behavior outside the Stage D goal.
- Do not implement archive reconciliation inside the Stage D variable; create
  the separately gated recovery slice before Stage E.
- End at a verified checkpoint with a standalone results record.

## Final decision

Build a separate group-isolated, event-sourced episodic memory beside recent
context and background facts. Form structure locally, project asynchronously
with exact provenance, retrieve locally from the immutable frame, and abstain
on ambiguity. Keep fact truth, projection fidelity, relevance, and prompt use
as independent gates. Migrate through write-only, retrieval Shadow,
blind-human, and equal-budget visible stages while preserving the legacy route
as control.

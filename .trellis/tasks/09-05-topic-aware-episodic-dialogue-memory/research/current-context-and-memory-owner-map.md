# Current Context and Memory Owner Map

## Scope

This document maps the current owners that Phase 3 topic-thread and episodic retrieval must preserve. It records architecture only and contains no private group identifiers, chat content, prompts, URLs, or runtime evidence.

## Current owners

| Concern | Current owner | Current contract | Phase 3 implication |
| --- | --- | --- | --- |
| Raw inbound/outbound history | `chat_archive.py` | Private append-only daily JSONL/TXT, normalized visible text, no prompt reads | Remains the only durable raw-message owner and the rebuild source |
| Immediate working context | `context_store.py` plus runtime-owned deques | Flat per-group recent turns, normally capped near twenty messages | Remains the high-priority immediate-context control |
| Lossy older context | `runtime.py` context compaction plus `context_store.py` summaries | Capacity-overflow batches become one short string; summaries have no source spans, thread identity, lifecycle, or correction links | Remains legacy control only; it is not upgraded in place into canonical episodic memory |
| Immutable processing snapshot | `dialogue_frame.py` | One bounded `ConversationFrame` with current event projections, quote context, media availability, and recent turns | All Phase 3 read queries must derive from this exact object |
| Current semantic thread experiment | `dialogue_planner_shadow.py` | Deterministic relative thread/reference/addressee plan; production consumes none of it | Phase 3 v1 cannot import or consume treatment output; a later planner-hint ablation requires both independent planner gates |
| Stable learned propositions | `background_facts_*.py` | Group-isolated SQLite facts, provenance, contradiction, lifecycle, local truth confidence, strict 0.60 use gate | Remains the owner of proposition truth; episode quality must use different dimensions |
| Prompt priority and budgets | `prompt_service.py` and `prompt_envelope.py` | Current, quote, and recent context outrank old summaries and learned background facts | Any later visible episode arm must preserve this precedence and use an equal control budget |
| Runtime orchestration | `runtime.py` | Builds direct/proactive entry frames, invokes local background retrieval, observes planner Shadow, then performs tools, prompt, generation, validation, and send | New write/read services must stay thinly wired and fail open |
| Passive evidence | `runtime_stats.py`, `metrics.py`, admin summaries | Fixed low-cardinality statuses, counts, booleans, and bounded latency only | No episode topic, source key, participant key, time, text, hash, path, or model output may enter passive surfaces |

## Current write flow

~~~text
accepted allowed group event
  -> deduplication and message precheck
  -> raw archive append
  -> recent-context append
  -> capacity overflow
       -> asynchronous model summary of an arbitrary removed batch
       -> append one unstructured summary string
  -> independent background-fact candidate scheduling
~~~

The current compactor is capacity-driven rather than dialogue-driven. It removes a batch because the deque is over capacity, not because a topic ended. Its output cannot prove which turns support the summary, whether two interleaved topics were merged, whether a correction superseded an earlier statement, or whether an open question was later resolved.

## Current read flow

~~~text
dequeued direct/proactive intent
  -> immutable ConversationFrame
  -> planner Shadow observation with no consumer
  -> background query from the same frame
  -> flat recent-context formatting
  -> all visible legacy summaries
  -> prompt compilation
~~~

Background-fact retrieval is topic-filtered, but recent history and legacy summaries remain largely flat. A callback can therefore fail when the relevant turns have left the recent deque, while unrelated old summaries still consume prompt budget.

## Structural gaps

### 1. No canonical episode identity

There is no stable group-scoped object representing one bounded conversational event. Turn order exists in the archive, but topic membership is reconstructed ad hoc and disappears after compaction.

### 2. No temporal relation between episodes

A later callback, correction, resolution, or outcome cannot link to the earlier discussion it continues. Appending it to the old episode would also be wrong because it destroys the fact that the group returned to the topic later.

### 3. No explicit open-loop lifecycle

The fact subsystem includes event-like kinds, but its confidence answers proposition truth rather than whether a question, commitment, or decision remains open. Legacy summaries can mention an open item but cannot resolve, supersede, expire, disable, or delete it deterministically.

### 4. No provenance-complete derived summary

Legacy summaries are free strings. They do not retain bounded source-turn references or a projector revision, so they cannot support exact correction, rebuild, fidelity checks, or deletion propagation.

### 5. Retrieval cannot safely abstain between competing threads

Current lexical topic matching chooses individual recent anchors. It does not compare complete historical episodes with an explicit ambiguity margin. A wrong old-thread retrieval is often worse than an empty result.

### 6. Planner dependency is not ready

Planner implementation and mechanical development scoring exist, but real blind human adjudication and the seven-date runtime gate remain pending. Consuming its treatment plan now would violate its frozen no-consumer boundary and couple Phase 2 and Phase 3.

## Required ownership split

~~~text
ChatArchive
  owns raw normalized records and explicit historical deletion

RecentContext
  owns immediate high-priority turns

LegacySummary
  remains the unchanged control during Phase 3

BackgroundFacts
  owns stable proposition truth and its 0.60 confidence gate

EpisodicMemory
  owns bounded conversation episodes, temporal relations,
  provenance-linked projections, open loops, and topic-aware retrieval

DialoguePlanner
  owns current-turn thread/reference interpretation only

EvidenceCoordinator
  eventually budgets typed evidence sources without rewriting their stores
~~~

## Recommended seam

Phase 3 should add a focused `episodic_memory_*` subsystem beside, not inside, background facts. It should reuse the repository's filesystem, transaction, exact-schema, idempotency, bounded-worker, administration, and content-safe observability patterns without sharing its database, confidence model, coordinator capacity, or evidence DTOs.

The first runtime slice should consume accepted group turns asynchronously for write-only structural episode formation. The first read slice should derive one `EpisodeQuery` from the immutable frame and emit Shadow comparison only. Prompt consumption, planner hints, and proactive behavior remain later independent variables.


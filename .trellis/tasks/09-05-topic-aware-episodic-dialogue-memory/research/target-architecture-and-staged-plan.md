# Target Architecture and Staged Implementation Plan

## Phase identity

This design owns structural dialogue refactor **Phase 3: topic-thread and episodic retrieval**. It does not complete Phase 2 Planner gates, Phase 4 ReplyPlan unification, or any visible language-realization experiment.

## Architectural invariants

1. Raw normalized messages remain owned by `ChatArchive`.
2. Immediate turns remain owned by `RecentContext` and outrank every memory source.
3. Stable proposition truth remains owned by `BackgroundFacts` and keeps its local 0.60 gate.
4. Episodic memory owns only bounded conversation-event structure, temporal relations, provenance-linked projections, and open-loop lifecycle.
5. All query derivation starts from the exact immutable `ConversationFrame`.
6. V1 retrieval is deterministic, local, group-isolated, bounded, and allowed to abstain.
7. No episode stage adds awaited remote work to direct or proactive reply processing.
8. Learning, projection, retrieval Shadow, and visible consumption use independent switches.
9. Planner treatment output is not imported or consumed until both Phase 2 gates pass and a separate planner-hint experiment is authorized.
10. Existing legacy summaries remain byte-compatible control data until a later visible experiment explicitly swaps the same budget slot.

## Target topology

~~~text
Accepted group turn
  -> ChatArchive raw append                         existing owner
  -> RecentContext immediate working memory         existing owner
  -> EpisodeTurnCandidate                           new bounded adapter
       -> per-group EpisodeCoordinator               asynchronous, best effort
       -> EpisodeSegmenter                           pure deterministic
       -> EpisodicMemoryRepository                   private SQLite
       -> optional SemanticEpisodeProjector          asynchronous, strict JSON
       -> validated revision + item provenance
       -> fixed content-safe observation

Dequeued direct/proactive intent
  -> immutable ConversationFrame                    existing owner
  -> EpisodeQueryAdapter                            pure, frame-only in V1
  -> EpisodicMemoryRepository.retrieve              local read-only SQLite
  -> EpisodicEvidenceBundle
       -> retrieval Shadow comparator                first runtime consumer
       -> future MemoryContextArm                    separate visible experiment
       -> future DialogueEvidenceCoordinator         Phase 4 preparation
~~~

## Proposed module boundaries

| Module | Responsibility | Forbidden responsibility |
| --- | --- | --- |
| `episodic_memory_contracts.py` | Immutable enums and DTOs | Runtime, filesystem, provider, prompt, or environment reads |
| `episodic_memory_segmenter.py` | Pure turn-to-episode assignment and temporal relation decisions | SQLite, archive scans, model calls, prompt rendering |
| `episodic_memory_repository.py` | Exact schema, transactions, idempotency, lifecycle, local retrieval, admin operations | Semantic extraction, runtime scheduling, prompt policy |
| `episodic_memory_projector.py` | Strict provider request/result boundary for summaries and items | Final lifecycle, group choice, retrieval eligibility |
| `episodic_memory_service.py` | Keying, candidate conversion, local validation, repository orchestration | Runtime globals or passive content logging |
| `episodic_memory_runtime.py` | Environment parsing and effective-state helpers | Storage schema or semantic decisions |
| `episodic_memory_adapters.py` | Frame query derivation and already-loaded legacy control adaptation | Mutable event re-reading when a valid frame exists |
| `episodic_memory_replay.py` | Invented fixtures, comparison metrics, strict aggregate output | Runtime, private group files, providers, or sending |
| `runtime.py` | Thin construction, scheduling, Shadow invocation, admin wiring | A second segmenter, scorer, renderer, or schema owner |

The modules should reuse small validation or lexical helpers only when ownership stays clear. Do not import fact DTOs and rename them as episodes.

## Domain contracts

### Enums

`EpisodeLifecycle`:

- `open`: currently accepting same-thread turns;
- `dormant`: inactive but resumable and awaiting or holding a projection;
- `closed`: bounded episode with a validated terminal or inactivity boundary;
- `superseded`: structurally replaced by a corrected/rebuilt episode;
- `disabled`: retained but never retrieved;
- `deleted`: tombstoned and never recreated by ordinary rebuild.

`EpisodeRelation`:

- `seed`;
- `continuation`;
- `callback`;
- `correction`;
- `resolution`;
- `supersession`.

`AssignmentQuality`:

- `explicit_anchor`;
- `strong_topic`;
- `unique_recent_followup`;
- `new_topic`;
- `ambiguous`;
- `invalid`.

This is segmentation evidence, not truth confidence.

`EpisodeProjectionState`:

- `absent`;
- `pending`;
- `validated`;
- `rejected`;
- `error`.

`EpisodeItemKind`:

- `topic`;
- `summary`;
- `open_question`;
- `commitment`;
- `decision`;
- `outcome`;
- `correction`.

`EpisodeItemLifecycle`:

- `active`;
- `resolved`;
- `superseded`;
- `disabled`;
- `deleted`.

`EpisodeFreshness`:

- `active`;
- `recent`;
- `aging`;
- `archival`.

Freshness affects ranking and ordinary eligibility, never retention.

### DTOs

`EpisodeTurnCandidate` contains:

- private positive `group_id`;
- HMAC-derived `turn_key` and `speaker_key`;
- bounded speaker label and normalized text hidden from repr;
- observed time;
- direction and bot flags;
- optional HMAC-derived reply-target turn key;
- bounded segment-type summary;
- candidate/source version.

`EpisodeAssignment` contains:

- selected or newly minted episode key;
- relation;
- assignment quality;
- optional related historical episode key;
- fixed reason codes;
- no raw text, names, IDs, score, or timestamp in repr/safe summary.

`EpisodeProjectionProposal` contains:

- exact projector version;
- episode key;
- bounded topic label and summary;
- bounded typed items;
- each item cites one or more candidate-local source references;
- no group, lifecycle, final eligibility, deletion, or provider-selected confidence.

`EpisodeQuery` contains:

- group;
- frame route;
- current bounded text;
- opaque participant keys;
- bounded topic terms;
- optional exact reply-target turn key;
- optional later planner hint object;
- maximum episodes, items, and rendered characters;
- query time supplied by the caller.

`PlannerEpisodeHint` is reserved but disabled in V1. It can contain only frozen enums, a resolved opaque anchor-turn key, confidence band, and unresolved boolean. It cannot contain text or relative offsets after adapter resolution.

`EpisodicEvidence` contains:

- episode key hidden from repr;
- relation to the current query;
- lifecycle and freshness;
- assignment/projection quality;
- bounded selected episode items;
- source coverage count;
- latest relevant time used internally but absent from passive output;
- deletion key.

`EpisodicEvidenceBundle` contains:

- fixed status;
- evidence tuple hidden from repr;
- candidate, selected episode/item, and rendered-character counts;
- ambiguous/abstained boolean;
- fixed reason code.

## SQLite schema v1

Each active group owns:

~~~text
groups/<group_id>/episodic_memory.sqlite3
~~~

The database is separate from `background_facts.sqlite3`. It follows the same private-directory, regular-file, ownership, `0600`, WAL, foreign-key, synchronous-write, exact-schema, short-lived-connection, read-only-query, and fail-closed future-version patterns.

### `schema_meta`

Exact schema version metadata.

### `episodes`

- `episode_key` primary key;
- lifecycle;
- opened, last-turn, dormant, and closed times;
- current assignment quality;
- projection state and active revision key;
- source-turn count and participant count;
- relation-parent count;
- projector and segmenter versions;
- superseded episode key;
- created and updated times.

No full source message is stored.

### `episode_turns`

- one unique turn key;
- episode key;
- opaque speaker key;
- observed time and stable ordinal;
- direction/bot flag;
- episode relation and assignment quality;
- optional reply-target turn key;
- normalized-content digest for idempotency only.

The digest is private storage metadata and never enters logs, metrics, admin summaries, prompts, or research records.

### `episode_items`

- item key;
- episode key and revision key;
- item kind and lifecycle;
- bounded private item text;
- created/resolved times;
- optional superseding item key;
- projector version.

### `episode_item_sources`

Many-to-many links from each item to source turn keys. An item with missing or foreign-group provenance is never eligible.

### `episode_links`

- source episode;
- target episode;
- relation limited to callback/correction/resolution/supersession;
- source turn key;
- created time.

A callback creates a new current episode linked to the older one. It does not append the new conversation directly into the historical episode.

### `episode_tokens`

Normalized topic tokens per episode and token source category. Tokens support local retrieval but remain private.

### `episode_tombstones`

Explicit episode/item/source deletion signatures that prevent rebuild from recreating deleted state.

### `index_state`

Archive/replay checkpoint, segmenter/projector version, and last completed rebuild state.

## Write-side design

### Admission point

Schedule an episode candidate only after the same accepted-event boundaries used by raw archive/background learning:

- allowed active group;
- transport/event deduplication complete;
- message precheck accepted;
- self-echo and command policy applied;
- authentication secrets rejected;
- raw archive attempt already has a fixed result.

Episode learning is broader than bot participation: a valid group turn may be learned whether the bot replies or remains silent.

### Coordinator

Use one bounded worker per group with separately configured global/per-group capacity. It must not share pending capacity with background facts, context compaction, OCR, or style learning. Queue pressure drops episode work and records `busy`; it never delays the event or reply.

Initial implementation bounds:

- at most 64 pending candidates globally;
- at most 16 per group;
- at most 12 turns and 6,000 characters per segmentation/projector batch;
- 0.15-second batch window;
- at most 15 seconds for an asynchronous projector call;
- bounded shutdown drain followed by cancellation;
- no automatic provider retry.

These are frozen initial defaults for the first implementation and may change only in a later preregistered variable.

### Deterministic segmentation

The segmenter evaluates candidates in observed order.

1. If an explicit reply target maps to a recent/open episode, create a continuation assignment to the active episode or a new callback episode linked to a dormant/closed episode.
2. If correction/resolution markers and one unique recent episode are present, attach or link with the corresponding relation.
3. If the turn is short/elliptical, the time gap is within the active window, and exactly one open candidate exists, assign `unique_recent_followup`.
4. Otherwise compare bounded lexical topic features against open/dormant episode token sketches.
5. A unique candidate above the frozen affinity threshold and margin receives `strong_topic`.
6. No qualifying candidate creates a `new_topic` episode.
7. Multiple plausible candidates produce `ambiguous`; the derived membership is not persisted. Raw archive retention is sufficient, and an uncertain turn must not contaminate either episode.
8. Exceeding the active gap or maximum episode span moves the prior episode to dormant and schedules projection.

Initial frozen timing candidates:

- active continuation gap: 20 minutes;
- maximum uninterrupted episode span: 6 hours;
- ordinary callback search horizon: 365 days;
- no automatic age deletion.

Timing affects segmentation/retrieval only and must be challenged before visible use.

### Projection

A semantic projector is optional and independently gated. It runs only in the background after a dormant/closed episode or a bounded revision batch exists.

Input:

- at most 24 source turns or 8,000 characters;
- candidate-local source references;
- prior validated projection marked as untrusted historical input when performing an incremental revision;
- no group/user numeric identifiers, secrets, prompt internals, or unrelated history.

Output is one exact JSON object containing topic, summary, typed items, and source references. Duplicate keys, Markdown wrappers, extra fields, unknown enums, missing sources, non-string containers, oversize values, credentials, and cross-episode references are rejected.

Local code decides lifecycle and eligibility. Provider confidence is ignored. A projection becomes `validated` only when:

- all items have existing source links;
- every item belongs to the same group/episode/revision;
- no secret detector fires;
- bounds and exact enums pass;
- correction/resolution transitions are internally consistent;
- the transaction commits completely.

On success, private temporary projection input text may be discarded. A process failure before projection loses only derived convenience state; the raw archive remains the explicit rebuild source.

## Read-side design

### V1 frame-only query

`query_from_conversation_frame()` uses:

- direct: frozen prompt projection;
- proactive: frozen current projection;
- current participant opaque key;
- exact reply target only when it can be derived from a typed event segment, never placeholder prose;
- bounded terms from recent non-pending turns;
- route-specific budgets.

A valid frame with a group mismatch returns an error/empty bundle without querying any store. The mutable-event compatibility path exists only for tests or frame construction failure and cannot replace a valid frame.

### Eligibility

An episode may be retrieved only when:

- lifecycle is dormant or closed;
- projection state is validated;
- it is not superseded, disabled, deleted, or tombstoned;
- selected items have complete source links and eligible item lifecycle;
- group matches exactly;
- assignment quality is not ambiguous/invalid;
- freshness and query relation permit use.

Open episodes stay in high-priority recent context and are excluded from ordinary episodic prompt evidence to prevent duplication.

### Deterministic ranking

Use a stable lexicographic tuple rather than a provider-like truth score:

1. exact reply/source anchor match;
2. compatible callback/continuation/open-loop relation;
3. number and ratio of non-generic topic-token matches;
4. participant overlap;
5. matching unresolved item;
6. freshness band;
7. most recent relevant activity;
8. stable episode key.

Minimum relevance is either an exact anchor or the frozen lexical/participant rule. If the top two non-anchored candidates are within the frozen ambiguity margin, return an abstained empty bundle. Never select an arbitrary old thread.

Initial budgets:

- direct: at most 2 episodes, 6 items, and 900 rendered characters;
- proactive Shadow: same retrieval measurement, zero prompt consumption;
- future proactive visible use: only one active-relevance episode under a separate participation-safe experiment.

### Rendering

The renderer distinguishes:

- prior topic;
- relevant outcome/decision;
- unresolved question/commitment;
- time/freshness in coarse natural language.

It never exposes internal keys, confidence bands, source references, storage, or memory-system terminology.

Current message, explicit quote, and immediate recent turns always override episode evidence. Corrections and outcomes override earlier episode items.

## Interaction with background facts

Do not merge episode rows into the fact database.

During Phase 3 Shadow, both bundles remain independent. A future `DialogueEvidenceCoordinator` may merge rendered candidates under source-aware budgets:

1. current message and quote;
2. immediate recent context;
3. selected episode context;
4. stable learned facts;
5. legacy old summaries only in the control arm.

Event-like existing facts remain retained. After visible episodic retrieval is proven, a separate migration may stop creating new ephemeral `GROUP_EVENT` or `UNRESOLVED_COMMITMENT` facts. It must not delete or reinterpret existing facts inside Phase 3.

For the first visible memory experiment, do not simply append a new section. Define one `MemoryContextArm`:

- control: unchanged legacy summary context;
- treatment: rendered episodic context;
- same prompt layer, same section position, same maximum characters, same recent/background facts, same planner, model, participation, and generation settings.

Keeping the prompt layer unchanged isolates retrieval content from precedence changes. Promoting proven episode state from `old_summary` to `conversation_state` would be a later variable.

## Planner dependency

Phase 3 V1 must not import `dialogue_planner_shadow` in its contracts, segmenter, repository, projector, service, or query adapter.

After Phase 2 obtains real human-adjudicated labels and the required cross-date runtime evidence, a separate planner-hint Shadow may compare:

- control: frame-only episode query;
- treatment: the same query plus high-confidence, resolved planner thread/reference anchor.

Low-confidence, unresolved, missing-anchor, or gate-unavailable plans project the exact frame-only control. This later experiment cannot silently enable visible episode consumption.

## Administration and retention

Provide local/token-authenticated operations for:

- aggregate diagnostics;
- private episode/item inspection;
- enable/disable;
- episode deletion;
- item deletion or resolution;
- participant-linked deletion;
- explicit archive rebuild;
- token-index rebuild;
- private export;
- private backup;
- reset.

Records are retained long term by default. Age changes freshness and ordinary retrieval eligibility but does not delete history. Deletion creates tombstones and requires rebuild to honor them. Group removal remains an explicit operation and is not inferred from inactivity.

## Observability

Passive fields may include only:

- fixed stage/status/relation/quality/lifecycle/freshness/route enums;
- configured/effective active booleans;
- bounded candidate, episode, item, selected, ambiguous, dropped, error, and pending counts;
- bounded duration buckets;
- schema/segmenter/projector versions from fixed allowlists;
- `content_hidden=true`, `identifiers_hidden=true`, and behavior-invariant booleans.

Never expose group/user/message/episode/source identifiers, hashes, topics, tokens, summaries, item text, exact timestamps, paths, SQL, prompts, model/provider identity, or exceptions.

## Configuration

Independent default-false settings:

- `EPISODIC_MEMORY_LEARNING_ENABLED`;
- `EPISODIC_MEMORY_PROJECTION_ENABLED`;
- `EPISODIC_MEMORY_RETRIEVAL_SHADOW_ENABLED`;
- `EPISODIC_MEMORY_PROMPT_ENABLED`;
- `EPISODIC_MEMORY_ALLOWED_GROUP_IDS`.

The allowlist is intersected with the canonical active group registry. Additional settings own the frozen bounds above. Effective-state helpers must expose configured versus active separately and include all prerequisites.

## Staged implementation

### Stage A: Contracts and repository

Add enums, DTOs, schema v1, exact validation, lifecycle, idempotency, links, tombstones, backup/reset, and local query primitives. No runtime or provider imports.

Gate: repository/property tests, exact schema, permissions, corruption/future-version failure, group isolation, deletion/rebuild prevention, and content-safe repr pass.

### Stage B: Deterministic segmentation replay

Implement the pure segmenter and an invented fixture covering interleaving, callback, correction, resolution, ambiguity, short follow-up, time gaps, repeated topics, and cross-group attempts.

Gate: exact assignment/abstention expectations pass; no provider, runtime, archive write, prompt, or send dependency exists.

### Stage C: Write-only runtime structural learning

Schedule candidates after accepted ingress. Persist episode structure and source keys only. Keep legacy summaries/background facts unchanged.

Gate: route/output/call-count equivalence, queue/timeout/cancellation behavior, restart safety, content-safe stats, and controlled production write health pass.

### Stage D: Asynchronous semantic projection

Add the strict projector and revision/item provenance. The projector remains write-only and separately enabled.

Gate: malformed/secret/cross-source fixtures fail closed; projection fidelity challenge passes; provider errors and timeouts do not affect replies.

### Stage E: Frame-only retrieval Shadow

Derive `EpisodeQuery` from the immutable frame and compare episodic retrieval with the legacy flat-summary/recent control without rendering into prompts.

Gate: frozen offline recall/false-retrieval/abstention/latency gates and cross-time production health evidence pass.

### Stage F: Human evidence relevance audit

Two independent blind annotators and adjudication label whether selected episodes/items are relevant, sufficient, stale, or wrong-thread. Model self-rating is not evidence.

Gate: human-adjudicated improvement and high-risk non-regression pass.

### Stage G: Direct visible memory-slot experiment

Swap only the equal-budget legacy-summary slot for episodic context on a small direct allowlist. Keep recent context, facts, planner, prompt layer, model, search, OCR, validation, and send constant.

Gate: blind human reply preference, correction rate, continuation rate, error budget, latency, and immediate rollback pass. Pause at this major checkpoint.

### Stage H: Planner-hinted retrieval Shadow

Allowed only after Phase 2 gates pass. Compare frame-only and planner-hinted queries with no simultaneous visible change.

### Stage I: Proactive applicability

Only after direct benefit and participation safeguards are established, evaluate whether current active episode state helps proactive decisions. Historical relevance alone can never increase speak probability.

## Rollback hierarchy

1. Disable prompt consumption: restores the exact legacy summary control.
2. Disable retrieval Shadow: stops local read work.
3. Disable projection: retains structural episodes without provider work.
4. Disable learning: leaves databases inert.
5. Remove runtime wiring: contracts/repository remain offline.
6. Code rollback uses the exact per-stage implementation commit.
7. Data deletion/reset is separate and explicit; rollback does not silently erase retained episode history.


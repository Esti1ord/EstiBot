# Stage D Asynchronous Semantic Projection Design

## Status

Design frozen. The semantic V1-through-V3 and deterministic D10 negative
evidence, plus the passing D11 implementation, are archived in cumulative
implementation commit 45122e9. D11 acceptance evidence is recorded separately.

## Phase goal

Convert eligible dormant or closed structural episodes into bounded semantic
projections with complete source provenance. Projection remains asynchronous
and write-only: no result may be retrieved, rendered, put in a prompt, or affect
participation, generation, validation, or sending during this stage.

## Behavioral gap

Stage C preserves boundaries, temporal links, participants, and lexical
sketches, but cannot represent a concise topic, summary, open question,
commitment, decision, outcome, or correction. Reading raw episode history at
reply time would recreate an unbounded archive reader and weaken deletion,
correction, evaluation, and prompt budgeting.

The projector creates a small source-linked semantic view. It does not decide
future relevance or assign truth confidence. Background facts remain the owner
of stable proposition truth and the existing `0.60` use threshold.

## Hypothesis and frozen experiment

A strict provider boundary can produce useful semantic items with complete
source coverage and zero unsupported high-risk details, while local validation
prevents malformed, secret-bearing, foreign-source, or stale output from
becoming eligible state.

- Control: Stage C structural episodes with absent projection state.
- Treatment: one frozen projector version may write a validated revision for an
  otherwise identical eligible episode.
- Sole variable: semantic projection from a frozen source snapshot.
- Fixed: segmentation, lifecycle, source selection, provider route, model,
  request schema, instruction template, timeout, parser, validators, repository
  transaction, and all reply-path behavior.
- Excluded: retrieval, embeddings, Planner hints, prompt use, visible replies,
  retries, model-routing experiments, and provider/prompt co-tuning.

Changing model, instructions, source selection, or validation creates a new
projector version and standalone experiment record. Failed versions remain
negative evidence.

## Ownership and data flow

~~~text
Stage C structural batch completes
  -> group-scoped projection scan signal
  -> repository selects bounded eligible revision
  -> source reader reconstructs exact turns from ChatArchive
  -> local digest/source validation and deterministic aliasing
  -> independent bounded projection coordinator
  -> one background provider call with a 15-second deadline
  -> duplicate-key-preserving exact JSON parser
  -> schema, source, secret, lifecycle, and stale-revision validation
  -> atomic store_projection commit
  -> aggregate-only observation
~~~

The structural coordinator never awaits projection. It emits at most a
group-scope scan signal after a successful local batch. Projection owns separate
capacity, tasks, shutdown, and counters.

| Module | Required responsibility | Forbidden responsibility |
| --- | --- | --- |
| `episodic_memory_source_reader.py` | Bounded archive reconstruction and digest/source verification | Provider calls, segmentation, projection interpretation |
| `episodic_memory_projector.py` | Frozen request, exact parser, validation, proposal construction | Lifecycle ownership, retrieval, prompt rendering, sending |
| `episodic_memory_projection_service.py` | Eligibility scan, revision identity, coordinator, timeout, repository orchestration | Route decisions or model experiments |
| `episodic_memory_repository.py` | Eligible revision selection and atomic validated storage | Archive reads or provider-confidence trust |
| `runtime.py` | Default-off construction, scan scheduling, shutdown, safe stats | Output parsing or stored-item consumption |

Reuse `EpisodeProjectionProposal` and `EpisodeProjectionItem` where possible.
Do not reuse background-fact proposal DTOs: truth confidence and projection
fidelity are different domains.

## Eligibility and revision identity

An episode is eligible only when:

1. projection is enabled and the group is in the effective active allowlist;
2. lifecycle is `dormant` or `closed`;
3. it is not disabled, superseded, deleted, or tombstoned;
4. it has active, ordered, same-group sources;
5. projection state is absent, or a validated episode has a strictly new
   source revision;
6. the archive reconstructs every selected source and verifies its digest;
7. no selected source triggers the local authentication-secret detector.

There is no automatic retry for the same revision. A rejected, errored, or
timed-out absent projection remains blocked until an explicit operator reset or
rebuild. A previously validated projection may receive one new attempt only
when its selected source revision changes. This uses the existing projection
state and active revision columns; Stage D does not add an attempt-ledger table.

The revision key derives locally from the group-scoped episode key, ordered
active source-turn keys, source-selection version, projector version, and output
schema version. The repository rejects results if source revision changed during
the call.

A new revision must not demote or erase the previous validated revision while
pending. The prior revision remains active until an atomic replacement validates
and commits. Failed replacement work leaves it intact.

## Authoritative source reconstruction

Raw text must not be copied into `episode_turns` or a pending-work table. The
source reader uses the bounded episode time span and HMAC turn keys to scan only
necessary private archive partitions. Each record is normalized with Stage C
rules, keyed with the same group secret, and compared with the stored digest.

Selection is deterministic, chronological, and capped at 24 turns and 8,000
normalized characters. Priority is:

1. the first four turns;
2. explicit reply, callback, correction, resolution, and supersession anchors;
3. turns carrying deterministic local question, commitment, decision,
   correction, or outcome markers;
4. the most recent twelve turns;
5. remaining turns in order until bounds are reached.

An oversized source gets a bounded prefix and explicit local truncation flag.
Provider items may cite only included aliases. Missing, mismatched, deleted,
tombstoned, foreign, or ambiguous reconstruction rejects the whole projection;
partial projection is forbidden.

If archiving was disabled or no authoritative source exists, the episode stays
structural-only. The projector cannot fall back to recent context, logs, legacy
summaries, background facts, content-analysis files, or model memory.

## Provider boundary

One request contains one episode snapshot:

- fixed schema/projector versions;
- local source aliases such as `s01`, never turn keys;
- local participant aliases such as `p01`, never identifiers or speaker labels;
- selected text, direction, structural relation, and coarse relative order;
- a prior projection only for declared incremental revision, marked untrusted;
- exact output requirements and allowed item kinds.

It excludes group/user identifiers, HMAC keys, paths, exact times, unrelated
conversation, other subsystem prompts, credentials, provider metadata, and
future query text.

Provider route, model, endpoint policy, instruction template, timeout, maximum
tokens, and response-size limit are pinned before opening the fidelity fixture.
There is exactly one background call per eligible revision, a 15-second
wall-clock deadline, and no retry or fallback call.

## Exact output contract

The response is one bare JSON object:

~~~json
{
  "schema_version": "episode-projection-v1",
  "topic": "...",
  "summary": "...",
  "sources": ["s01", "s02"],
  "items": [
    {
      "ref": "i01",
      "kind": "open_question",
      "text": "...",
      "sources": ["s02"]
    }
  ]
}
~~~

The parser preserves and rejects duplicate keys. Markdown wrappers, prose,
unknown or missing fields, unknown enums, coercions, nulls, non-string values,
duplicate refs, duplicate sources, unsorted or foreign aliases, empty sources,
and trailing content are invalid.

Operational bounds, stricter than DTO hard limits:

- topic: 1-120 characters;
- summary: 1-600 characters;
- at most 12 items;
- item text: 1-360 characters;
- 1-8 sources per item;
- decoded response at most 12 KiB;
- normalized stored projection text at most 3,200 characters.

Allowed item kinds are `open_question`, `commitment`, `decision`, `outcome`,
and `correction`. Topic and summary stay top-level and the top-level `sources`
set is their shared provenance, matching the existing proposal contract. New
items enter the repository as active; later lifecycle transitions remain a local
repository responsibility. Local code verifies correction and resolution
consistency. Provider output contains no
confidence, eligibility, retrieval score, TTL, participation decision,
addressee, or reply instruction.

## Validation and atomic commit

Validation order is frozen:

1. response byte and UTF-8 bounds;
2. duplicate-key-preserving JSON parse;
3. exact container and field schema;
4. string, enum, count, and character bounds;
5. secret detection over every text value;
6. source-alias resolution;
7. same-group, same-episode, active-source completeness;
8. item lifecycle and correction/resolution consistency;
9. stale-revision and tombstone recheck in the transaction;
10. atomic `store_projection` commit.

Validation failure stores no item text. A fixed rejection state may be stored for
that revision to prevent automatic retry. Provider error, timeout, cancellation,
and storage error are separate low-cardinality states. Provider success is not
validation success.

## Capacity and shutdown

Initial projection limits:

- 16 pending revisions globally;
- 4 pending revisions per group;
- 1 active provider call per group;
- 15-second timeout;
- no retry, fallback, or recursive projection;
- bounded shutdown drain followed by cancellation.

A full queue returns `busy` and never backpressures Stage C, archives, context,
background facts, OCR, search, generation, or sending. Explicit rebuild can
later recover skipped structural episodes.

## Observability and privacy

Passive data is limited to fixed statuses, bounded source/item counts,
response-size bucket, duration bucket, and validation-class booleans. It excludes
identities, keys, hashes, text, topics, values, exact times, paths, model/provider
identity, endpoint, prompt, response, URL, credential, SQL, and exception text.

Projection text is visible only through explicit authenticated private
administration. Export, backup, deletion, participant deletion, rebuild, and
reset retain Stage A tombstone rules.

## Frozen fidelity challenge

Before projection can enter retrieval Shadow, freeze and hash-pin an invented
fixture with at least 60 episodes and six cases in each required family:

- ordinary topic and summary;
- open question and resolution;
- commitment and outcome;
- decision and reversal;
- high-risk correction;
- interleaved speakers and omitted subjects;
- callback revisions;
- long or truncated sources;
- no-projectable-item episodes;
- malformed, duplicate-key, foreign/deleted source, and secret adversaries.

Labels specify required/forbidden items and exact supporting sources, not exact
wording. Metrics are source-supported precision, required-item recall,
unsupported-detail rate, source-link coverage, correction/resolution
consistency, adversarial rejection, deterministic parsing/revision identity, and
reply-path invariants.

## Pass gate

All conditions are mandatory:

- source-link coverage is 100%;
- source-supported item precision is at least 0.95;
- required open-loop/outcome recall is at least 0.90;
- unsupported-detail rate is zero in correction, decision, commitment, and
  outcome high-risk cases;
- malformed, extra-field, duplicate-key, foreign/missing/deleted source,
  tombstone, stale-revision, and secret cases store zero items;
- every required family independently meets its preregistered precision,
  recall, and zero-unsupported-detail floor;
- timeout, provider error, invalid output, pressure, shutdown, and storage error
  cause zero route, prompt, model-route, generation, validation, or send change;
- exactly one provider attempt per eligible revision and zero retries/fallbacks;
- passive output passes strict allowlist/content scans;
- a controlled write-only production window is healthy with retrieval and
  prompt use still disabled.

Mechanical labels cannot replace the Stage F blind-human audit required before
visible use.

## Test plan

1. Exact parser and duplicate-key tests.
2. Invented archive source-reader tests for missing, deleted, digest-mismatched,
   cross-group, truncated, and restart cases.
3. Proposal tests for every enum, bound, source, and secret rule.
4. Repository tests for stale revision, prior-valid preservation, idempotency,
   tombstones, capacity, and rollback.
5. Coordinator tests for capacity, ordering, timeout, cancellation, no retry,
   shutdown, and observer failure.
6. Ingress integration proving unchanged route identity and model/send counts.
7. Import-boundary and passive-stat allowlist tests.
8. Frozen invented fidelity replay.
9. Joint regression with Stage A-C, background facts, archives, context, and all
   OneBot ingress-adjacent tests.

## Rollback and implementation entry

Disable `EPISODIC_MEMORY_PROJECTION_ENABLED` first. Validated projections remain
inert because retrieval and prompt use stay disabled. Code rollback removes the
source reader, projector, projection coordinator, wiring, stats, and Stage D
tests while retaining Stage A-C state. Data deletion remains explicit.

Implementation may begin under the active Trellis goal after loading current
backend, error-handling, logging, privacy, and quality specs. The first slice
must remain default-off and write-only. Stage E cannot begin until Stage D has a
standalone results record and every gate passes or is honestly frozen as failed.

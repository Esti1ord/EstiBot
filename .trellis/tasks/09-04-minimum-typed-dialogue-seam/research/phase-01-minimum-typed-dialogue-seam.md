# Phase 01: Minimum Typed Dialogue Seam and Application Context

## Goal and hypothesis

Goal: establish the smallest immutable input seam shared by the existing direct and
proactive processing entries without allowing it to affect production behavior.

Hypothesis: building one typed frame after queue coalescing and before retrieval makes
the real turn input deterministic and reusable for Phase 2 while preserving the legacy
prompt/tool/model/send path exactly.

This is support infrastructure. It does not count as a dialogue-quality improvement.

## Current data flow evidence

~~~text
/onebot mutable event
  -> handlers direct/proactive action
  -> reply_queue enqueue and optional direct coalescing
  -> process_direct_reply_intent / process_proactive_reply_intent
  -> context/search/prompt/generation/validation/send
~~~

Relevant ownership:

- `onebot.py` owns stateless OneBot parsing helpers.
- `handlers.py` owns current route-action dictionaries.
- `reply_queue.py` owns per-group priority and direct coalescing. Coalescing replaces
  the queued event with the latest event and keeps different prompt/search projections.
- `context_store.py` and runtime group helpers own recent context storage/access.
- `conversation_state.py` owns existing deterministic social-state and reply-brief
  semantics; Phase 1 does not move or change that layer.
- `bridge.py` executes `runtime.py` into one globals namespace, so adapters must resolve
  monkeypatched runtime helpers dynamically.

## Alternatives

### A. Build at `/onebot` receipt

Rejected. It is early and convenient, but direct queue coalescing can replace the event,
current text, prompt projection and search projection. The resulting frame would not be
the input actually used by generation.

### B. Build at dequeued processing entry (selected)

Create a private immutable frame once the final queued intent is known and before search
or generation. Both direct and proactive use one pure builder and one runtime adapter.
Legacy dictionaries remain authoritative for control during this phase.

Benefits:

- exact coalesced-input parity;
- no added await, provider call or persistence;
- deterministic invented replay fixtures;
- clean handoff point for the later semantic Shadow;
- rollback is removal-only.

Cost: the frame is initially observer-only and duplicates a bounded amount of transient
content in memory for the lifetime of one processed turn.

### C. Immediately route production through typed contracts

Rejected for Phase 1. It would simultaneously change handlers, queue payloads, context,
prompt and error fallbacks, making output-equivalence failures hard to attribute.

## Proposed contracts

### ApplicationContext

An immutable port bundle injected by runtime:

~~~text
message_to_text(message, include_at) -> str
group_id_from_event(event) -> int | None
sender_name_from_event(event) -> str
message_identity_from_event(event) -> mapping[str, str]
reply_context_from_event(event) -> str
recent_messages_for_group(group_id) -> iterable[mapping]
is_at_bot(event) -> bool
is_reply_to_bot(event) -> bool
is_name_mention(event) -> bool
bot_id -> str
~~~

The focused owner validates the bundle but imports none of the concrete owners. Runtime
wrapper callables look up current globals when invoked to preserve bridge monkeypatching.

### NormalizedEvent

Private immutable fields:

- exact optional numeric group ID;
- bounded user/self/message identifiers and event time;
- bounded sender display name;
- bounded with-mention and without-mention text;
- bounded fixed segment-type tuple;
- existing at/reply/name targeting booleans.

No raw event dictionary is retained. `repr` reports only lengths/counts/booleans.

### ConversationTurn

A bounded copy of each recent context item: private speaker identity/name/text/message
identity plus bot/pending flags. Hostile mappings and excess turns are rejected with
fixed content-free errors.

### ConversationFrame

~~~text
schema_version
builder_version
route
trigger
current: NormalizedEvent
current_user_text
prompt_user_text
search_user_text
base_context_text
reply_context
initial_media_context
initial_media_state
recent_turns
~~~

The safe summary exposes only schema/builder version, route, fixed availability,
recent/segment counts and direct-target booleans. It never exposes IDs, content, lengths
precise enough to fingerprint content, hashes or timestamps.

## Runtime integration

- `runtime.py` creates a transitional `ApplicationContext` adapter from wrapper
  callables referencing current globals.
- Direct builds after `coalesced_user_text_for_prompt/search` are finalized.
- Proactive builds at processing entry from the final dequeued event and current recent
  context.
- The builder result is retained only in a local/private intent field for the current
  turn and is not passed into any control decision in Phase 1.
- Any adapter or builder exception is caught locally; no trace/status mutation is used
  to influence the reply.

## Privacy and safety

- Private content exists only in bounded immutable in-memory objects.
- No JSON serialization, content hashing, logs, runtime stats, metrics, admin output or
  persistence are added.
- Repr hides content and identifiers, including nested turns.
- Errors use fixed codes and do not interpolate hostile/private values.
- Exact built-in types prevent hostile subclass coercion.
- Existing Phase 0 trace remains content-free and unchanged.

## Equivalence and verification plan

1. Pure contract tests: exact types, bounds, tuple copies, immutability, deterministic
   equality, safe summary, repr privacy and forbidden imports.
2. Invented direct fixture: exact current/prompt/search/media/reply/recent projections.
3. Coalesced direct integration: final event plus exact legacy prompt/search strings.
4. Direct success integration: one frame attempt; unchanged search, prompt, model, send,
   outbound and returned result.
5. Proactive success/skip integration: one frame attempt and unchanged result/calls.
6. Failure injection: every port/builder may fail without changing legacy behavior.
7. Bridge compatibility: monkeypatched globals are observed through runtime wrappers.
8. Run focused, reply-queue/context/direct/proactive/OCR regressions, compilation, full
   suite when practical and diff checks.

## Expansion sweep and convergence

- Future evolution: Frame revisions and EvidenceBundle remain separate immutable types;
  Phase 1 reserves the seam but does not invent their semantics.
- Related parity: direct/proactive share the same event/recent-turn normalization; route-
  specific text projections remain explicit rather than hidden in one ambiguous field.
- Failure edges: queue coalescing, missing IDs, non-text/media events, stale/hostile recent
  items, monkeypatched ports and builder failure all require fixed behavior.

Converged scope: implement only the processing-entry frame and transitional injected
ports. Defer semantics, persistence and production consumption to separately gated
phases.

## Rollback and next gate

Rollback removes the new module, runtime adapter/build calls and tests. No stored data or
configuration migration exists.

Only after direct/proactive golden equivalence, privacy, bridge compatibility, bounded
memory and affected regressions pass may Phase 2 create a separate ambiguity/reference/
addressee/topic-continuity Shadow using this frame. A passing Phase 1 still does not
authorize visible behavior changes.

## Results

### Implementation

- Added `qq_hermes_bridge/dialogue_frame.py` as the sole schema-v1 owner for
  `DialogueRoute`, `Availability`, `SegmentTypeCount`, `NormalizedEvent`,
  `ConversationTurn`, `ApplicationContext` and `ConversationFrame`.
- Added exact-type, bounded private field normalization; deterministic segment
  ordering; maximum 128-item recent-source admission and final 24-turn immutable
  snapshot; fixed content-free errors; deep revalidation of nested frozen values;
  custom content-free reprs; and one exact-field safe summary.
- Added runtime call-time adapters for the existing message/group/sender/message-ID/
  reply-context/segment/recent-context/targeting/media owners. No environment,
  provider, storage, cache, logging or metric owner was added.
- Added exactly one observer-only construction attempt at the direct and proactive
  dequeued processing entries. Direct uses the final queued event and the existing
  prompt/search coalescing projections. Proactive constructs before existing queue
  suppression/revalidation.
- The successful frame is retained only under private `_conversation_frame` on the
  current queued intent. Every attempt removes a stale value first. Construction or
  port failure returns `None` and leaves the legacy retrieval/prompt/model/send path
  authoritative.

### Review findings fixed before verification

- Removed observer-side `str(trigger)` and `str(base_context_text)` conversions that
  could have invoked hostile conversion hooks before the fail-open boundary.
- Replaced identifier/message-ID emptiness checks that could invoke hostile
  `__eq__` with exact-type branches.
- Avoided converting arbitrarily large integers through `float()` or unbounded
  decimal string conversion.
- Rebuilt nested frozen events, turns, segment counts and application contexts so
  exact outer class checks cannot admit `object.__setattr__`-forged fields.
- Stopped the runtime recent-context adapter from eagerly materializing an
  unvalidated source; the focused owner now checks the exact container and bound
  before copying it.
- Normalized recent snapshot-copy failures to `frame:recent_source` and removed stale
  private frames even when the final event is invalid.

### Verification

Focused compile and tests:

```bash
./venv/bin/python -m py_compile \
  qq_hermes_bridge/dialogue_frame.py \
  qq_hermes_bridge/runtime.py \
  tests/test_dialogue_frame.py \
  tests/test_dialogue_frame_runtime.py
./venv/bin/python -m pytest \
  tests/test_dialogue_frame.py \
  tests/test_dialogue_frame_runtime.py -q
```

Result: `14 passed`.

Affected regression split:

```bash
./venv/bin/python -m pytest \
  tests/test_dialogue_frame.py \
  tests/test_dialogue_frame_runtime.py \
  tests/test_reply_queue_module.py \
  tests/test_context.py \
  tests/test_context_summarization.py \
  tests/test_dialogue_turn_trace.py \
  tests/test_dialogue_turn_trace_bounds.py \
  tests/test_dialogue_turn_trace_outcomes.py -q

./venv/bin/python -m pytest \
  tests/test_direct_reply_inflight.py \
  tests/test_proactive_speaking.py \
  tests/test_bridge_ocr.py -q
```

Results: `69 passed` and `172 passed`; combined affected coverage is `241 passed`.

Full compile/static gate:

```bash
./venv/bin/python -m py_compile \
  bridge.py qq_hermes_bridge/*.py \
  qq_hermes_bridge/search/*.py \
  qq_hermes_bridge/search/providers/*.py
git diff --check
```

Result: both passed. No configured project Ruff executable or repository type-check
configuration was present.

Full suite:

```bash
GROUP_IDS=975805598,781423661 \
  ./venv/bin/python -m pytest tests -q
```

Result: `3218 passed, 19 failed, 1 skipped in 474.57s`.

The failure count and identities match the frozen Phase-0 baseline. Eighteen failures
remain in unrelated language-mechanics artifact/authorization/lifecycle tests. The
remaining runtime-independence failure is still caused by the unrelated untracked
`ocr_local_det_side_benchmark.py` importing `subprocess`. No dialogue-frame,
direct/proactive, reply-queue, context, OCR or Phase-0 trace test failed.

### Privacy and equivalence evidence

- Pure tests prove no raw event/recent mapping retention, immutable tuple copies,
  deterministic equality, exact safe-summary fields, repr privacy, forbidden-import
  absence and fixed errors without hostile conversion hooks or private causes.
- Runtime golden tests prove the same search text, prompt arguments, model call count
  and arguments, outbound text/count and returned dictionary with a successful frame
  and with a forced pure-builder failure.
- Captured content-analysis calls and runtime stats contain neither the private frame
  key nor a frame object. The implementation adds no stat, metric, admin field, hash,
  serialization or persistent write.

### Known limitations

- Phase 1 is support infrastructure and produces no claimed dialogue-quality gain.
  The legacy dictionary path remains the only production control.
- The frame is a pre-evidence entry snapshot. OCR/search results are intentionally not
  reflected after construction; Phase 2 must add a separate immutable evidence layer
  rather than mutate this frame.
- Private text and identity values are bounded; very large content is truncated in the
  observer copy while the legacy path remains unchanged. Future consumers must retain
  explicit bounds and cannot assume the frame is a persistence-grade transcript.
- The successful frame remains reachable through the current queued-intent object for
  that object's lifetime. It is not added to a global cache, queue payload schema,
  persistent store or passive observability surface.

### Rollback

Remove `dialogue_frame.py`, the runtime import/adapter/two build calls, focused tests,
codegraph entries and typed-frame spec sections. The legacy dictionaries and all
retrieval/prompt/model/send owners require no migration or data cleanup.

## Commit

- Implementation and rollback checkpoint: `6563798b6310b33c69d9583b123a2b7fa1efbde2`
  (`feat: add minimum typed dialogue seam`).
- This standalone evidence record and the parent completion-matrix transition are
  committed after the implementation hash is known. No push was performed.

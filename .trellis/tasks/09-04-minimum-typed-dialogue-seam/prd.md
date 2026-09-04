# Minimum Typed Dialogue Seam and Application Context

## Goal

Implement Phase 1 of the structural dialogue refactor: introduce immutable
`NormalizedEvent`, `ConversationFrame`, bounded context-turn and transitional
`ApplicationContext` contracts at the direct/proactive processing boundary while
preserving the legacy control path byte-for-byte and call-for-call.

## Parent program

- Parent: `.trellis/tasks/09-04-structural-dialogue-capability-refactor`.
- Phase 0 is archived with implementation checkpoint `caa41d6`.
- This child completes only Phase 1 in the parent completion matrix.
- Phase 1 is support infrastructure. It must not be reported as a dialogue-quality
  improvement or completion of the full refactor.

## Baseline

- `/onebot` receives mutable OneBot dictionaries and routes through `handlers.py`.
- `reply_queue.py` may coalesce safe direct messages and replace the queued event
  with the latest event before processing.
- `process_direct_reply_intent` and `process_proactive_reply_intent` consume dynamic
  dictionaries and independently read runtime globals/helpers.
- `conversation_state.py` already owns a later typed social-state/reply-brief layer;
  this phase must not change or duplicate its participation/action decisions.
- `bridge.py` executes `runtime.py` into its globals, and tests monkeypatch those
  globals. Transitional ports must preserve that compatibility.

## Single variable

Add one immutable, private in-memory typed input seam built at each dequeued direct or
proactive processing entry. The frame is not allowed to influence any production
decision, prompt, tool/model call, output validation, sending or return value.

## Requirements

### Focused typed owner

- Add one focused module under `qq_hermes_bridge/` that owns:
  - exact fixed route and availability enums;
  - immutable `NormalizedEvent` with bounded private text/identity fields;
  - immutable bounded recent `ConversationTurn` snapshots;
  - immutable `ConversationFrame` with current, prompt/search, quote, recent-context
    and initial media-availability inputs;
  - immutable `ApplicationContext` containing only injected parsing/context ports;
  - deterministic pure builders and a content-free safe summary.
- The module must import no runtime, environment, model, search, OCR, prompt, OneBot,
  storage, network, logging or metrics owner.
- Content-bearing and identifier fields must be hidden from `repr`; the safe summary
  may contain only schema/version, route, counts, booleans and fixed enums.
- Accept exact built-in scalar/container types, bound all text/counts, copy iterable
  inputs into tuples, reject forged/hostile values with fixed content-free errors,
  and never retain the raw event dictionary.

### Transitional ApplicationContext

- Runtime owns the adapter that injects the existing canonical helpers for message
  text, group ID, sender name, message identity, reply context and recent group turns.
- Ports must resolve current runtime globals at call time so `bridge.py` exec/globals
  monkeypatch compatibility is preserved.
- Do not add environment settings, provider/store migrations or a second cache in
  this phase.

### Runtime integration

- Build the frame after dequeue/coalescing has produced the final queued direct event
  and prompt/search text, but before retrieval, prompt construction or generation.
- Cover direct and proactive processing entry points with exactly one build attempt
  per processed intent.
- Keep the frame private and in-memory. Do not persist it, hash its content, add it to
  runtime stats, Prometheus, logs, content analysis or outbound payloads.
- Frame construction failure must be fail-open and leave the legacy path unchanged.
- Do not change handlers, queue ordering/coalescing, OCR/search work, context mutation,
  conversation-state decisions, prompt bytes, model selection/count, naturalness
  behavior, send calls/text or returned dictionaries.

### Frame semantics

- `NormalizedEvent` captures the final queued event's group/user/self/message identity,
  event time, sender display name, with-mention text, without-mention text, segment
  types and existing direct-target flags using injected canonical helpers.
- `ConversationFrame` captures route, trigger, current user text, exact prompt-oriented
  coalesced text, exact search-oriented coalesced text, base context text, initial
  media context/state, reply-context text and a bounded immutable snapshot of existing
  recent context items.
- The frame represents processing-entry state. Later OCR/search completion must be
  expressed by future evidence objects, not by mutating this frame.
- Deterministic construction from identical invented inputs must produce equal frames.

### Tests and verification

- Unit-test exact types, bounds, immutability, deterministic equality, hostile inputs,
  repr/content privacy, safe summary and forbidden dependencies.
- Test direct/proactive runtime integration, one build attempt, coalesced input parity,
  builder failure fail-open behavior and bridge globals compatibility.
- Assert existing prompt/search/model/send arguments, call counts, outbound text and
  returned dictionaries remain unchanged.
- Run focused tests, direct/proactive/reply-queue/context/OCR regression suites, Python
  compilation, full tests when practical and `git diff --check`.

## Acceptance criteria

- [x] One independent immutable typed frame module exists outside `runtime.py`.
- [x] `NormalizedEvent`, `ConversationTurn`, `ConversationFrame` and
  `ApplicationContext` have exact bounded contracts and repr privacy.
- [x] Direct and proactive processing each build exactly one entry frame.
- [x] Safe direct coalescing is represented using the final event and exact current
  prompt/search projections.
- [x] No frame content or identifier enters persistent/passive observability.
- [x] Builder/port failure cannot change production behavior.
- [x] Golden runtime tests prove prompt, calls, send and results are equivalent.
- [x] Existing affected regression suites remain green.
- [x] Research record contains implementation, commands, results, limitations,
  rollback and exact commit evidence.

## Definition of done

- Phase 1 acceptance criteria are verified.
- Project code-specs capture module ownership and the private typed-frame boundary.
- Work, evidence, archive and journal commits exist without absorbing unrelated dirty
  files.
- The parent matrix marks only Phase 1 complete; Phase 2 remains the next behavior
  research stage and the root goal remains active.

## Decision (ADR-lite)

- Decision: build the frame at dequeued processing entry and keep legacy control as an
  adapter consumer of its existing dictionary inputs.
- Rejected: build at `/onebot` receipt, because safe direct coalescing can replace the
  final event/text; immediately route production through the frame, because that would
  mix structural migration with behavior changes; serialize private replay payloads,
  because Phase 1 needs deterministic in-memory equality rather than another content
  retention surface.
- Consequence: the first frame is intentionally pre-evidence and observer-only. Phase 2
  may consume it in a separate Shadow experiment after equivalence is proven.

## Out of scope

- Ambiguity/reference/topic/addressee semantic treatment.
- Participation, social action, ReplyPlan, prompt, model, search or OCR changes.
- New persistence, content hashes, runtime-stat fields, metrics or admin surfaces.
- Replacing `conversation_state.py`, `handlers.py`, `reply_queue.py` or `bridge.py`.
- Visible rollout or claims of improved dialogue quality.

## Rollback

Remove the focused typed-frame module, runtime adapter/build calls and focused tests.
The existing queued dictionaries and direct/proactive legacy functions remain the
control and require no data migration.

## Research reference

- `research/phase-01-minimum-typed-dialogue-seam.md`
- Parent `research/architecture-diagnosis-and-refactor-roadmap.md`
- Parent `research/program-completion-matrix.md`

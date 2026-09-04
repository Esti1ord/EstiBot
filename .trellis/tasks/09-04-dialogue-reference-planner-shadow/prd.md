# Dialogue Ambiguity and Reference Planner Shadow

## Goal

Implement Phase 2 of the structural dialogue refactor: compare the current flat
keyword/regex/context interpretation with one deterministic relation-aware planner on
the exact same immutable `ConversationFrame`, while leaving every production decision,
prompt, tool/model call, generated reply and send unchanged.

This is the first behavior-quality candidate in the parent program. A working Shadow
alone is not a quality claim; the treatment must pass frozen offline human-label and
cross-time runtime gates before any later visible experiment may be proposed.

## Parent program

- Parent: `.trellis/tasks/09-04-structural-dialogue-capability-refactor`.
- Phase 0 trace/replay and Phase 1 typed frame are complete and archived.
- This child owns only Phase 2 in the parent completion matrix.
- The full structural refactor remains incomplete after this child.

## Baseline

- `conversation_state.py` owns immutable social-state/reply-brief contracts but receives
  caller-classified booleans and normalized topic strings.
- `runtime.py::conversation_input_for_event` independently reconstructs recent turns,
  quote/addressee, ambiguity and callback signals from mutable event/context data.
- The current classifier relies primarily on phrase membership, regexes, exact topic
  equality and short-follow-up rules.
- Phase 1 now attaches one private immutable `ConversationFrame` at each dequeued direct
  and proactive processing entry. It is observer-only and already proves prompt/model/
  send equivalence.

## Frozen single variable

Compare two local deterministic planners derived from one exact
`dialogue_frame.ConversationFrame`:

- **Control `legacy_flat_v1`**: a frame adapter that preserves the current flat
  keyword/regex/context interpretation as the experimental baseline.
- **Treatment `relation_aware_v1`**: one structured resolver that jointly derives
  thread relation and anchor, reference kind and anchor, speech act, intent,
  addressee candidates, unresolved-intent status, confidence and fixed reason codes.

The treatment may use only bounded current/recent text and attribution already present
in the frame. It must not call a model, network, search, OCR, storage or prompt owner.
No post-result tuning of its rules, fixture, labels or gates is allowed in this phase.

## Requirements

### Focused typed owner

- Add one focused module under `qq_hermes_bridge/` for Phase 2 planner contracts,
  deterministic control/treatment projection, comparison, aggregate-only observation
  and content-free diagnostics.
- Define exact enums for thread relation, reference kind, speech act, intent,
  addressee-candidate kind, confidence and reason codes.
- Define immutable typed plans and comparisons. Private topic/reference text and user
  identifiers must not appear in repr, summaries, metrics or persisted evidence.
- Express anchors only as bounded relative turn offsets; never persist message IDs,
  user IDs, names, text, hashes or reversible content fingerprints.
- Revalidate nested frozen objects, accept exact built-in types, bound all collections,
  and use fixed content-free errors.

### Treatment semantics

- Remove only a provable duplicate of the current turn from the recent snapshot and
  ignore pending bot placeholders for semantic anchoring.
- Resolve explicit reply-to-bot as continuity with the current sender as addressee.
- Resolve an explicit quote of another participant separately from the surface current
  sender, matching a recent anchor when available.
- Resolve one or multiple explicitly named recent participants without storing their
  identities in output.
- Treat omitted-subject/deictic follow-ups as continuations only when a bounded recent
  anchor is available; otherwise mark the reference or intent unresolved.
- Distinguish correction, ordinary continuation, new topic and return to an older
  thread. An older best lexical anchor must be represented as callback, not flattened
  into the immediately preceding thread.
- Distinguish real help/information/clarification requests from rhetorical questions,
  vents, jokes, corrections, acknowledgements and ordinary statements.
- Multi-person references and competing equally plausible anchors must lower confidence
  and retain explicit ambiguity rather than selecting a private identity arbitrarily.
- Low-confidence or unresolved treatment produces an explicit projected fallback to
  the control. Runtime production remains on control regardless of confidence.

### Runtime Shadow integration

- Add a default-off config with an explicit group allowlist.
- Observe exactly once after a Phase 1 frame is successfully built at direct/proactive
  processing entry and before any search, OCR wait, prompt or generation work.
- The observer must return the exact frame/control path object it receives and cannot
  modify the queued event, frame, prompt, participation, search, model, validation,
  sending or result.
- Disabled, missing-frame, malformed, low-confidence and error paths are fail-open.
- The implementation adds no async task and no serial/parallel remote call.
- Passive output may contain only schema/planner versions, fixed enums/booleans,
  bounded counters, latency buckets and time-span buckets. It may not contain content,
  identifiers, names, timestamps precise enough to identify a turn, or hashes.
- Expose a content-free aggregate status through the existing runtime status surface.
  Per-observation runtime stats, if emitted, must also be fixed-enum/count only.

### Frozen offline challenge and human boundary

- Create an invented challenge manifest covering omitted subjects, multi-turn
  continuation, quote target differing from the current sender, multi-person
  references, corrections, rhetorical/vent/joke versus real-help boundaries, and a
  topic switch followed by return to an older thread.
- Inputs and expected labels must contain invented identities and text only.
- Freeze a mutually blinded annotation protocol before scoring: annotators see the
  dialogue input and label schema, never control/treatment predictions; arm ordering is
  irrelevant because labels are arm-independent.
- Machine-authored development labels may test the evaluator but cannot satisfy the
  human gate. Human labels require independent annotation plus adjudication, and the
  research record must state honestly when that evidence is absent.
- The scorer reports exact-match errors for thread, reference, addressee and intent,
  category strata and severe high-risk errors without exposing challenge text in its
  summary.

## Frozen gates

### Offline gate

- Human-adjudicated labels exist for the frozen challenge manifest.
- Treatment reduces total critical-field errors versus control by at least 20% relative
  and at least 3 errors absolute.
- Treatment has no additional severe error in quote-target, correction, multi-person or
  rhetorical-versus-help high-risk strata.
- No required challenge category regresses by more than one critical-field error.
- Malformed, timeout-equivalent and low-confidence fixtures select projected control
  fallback without exception or private-data leakage.

### Runtime Shadow gate

- At least 100 eligible ambiguous/reference candidates across at least 7 UTC dates.
- Error rate is at most 1%, treatment p95 local latency is at most 5 ms, and no
  observation affects production output/calls.
- At least 95% of low-confidence/unresolved treatment observations project control
  fallback; the remaining cases must be explained by frozen confidence semantics.
- Anonymous disagreement distributions exist separately for thread, reference,
  addressee and intent; counts are never interpreted as correctness without labels.
- Normal low-ambiguity turns add zero remote calls and zero awaited work.

Failure of either gate preserves the negative evidence and stops this treatment
variable. It does not authorize rule tuning, a remote parser, a prompt change or a
visible rollout inside this task.

## Acceptance criteria

- [ ] One independent typed planner/Shadow module consumes only `ConversationFrame`.
- [ ] Control and treatment are deterministic projections of the same deeply validated
  frame.
- [ ] Treatment covers every frozen ambiguity/reference/thread/intent category.
- [ ] Low-confidence, unresolved and error paths explicitly project safe control
  fallback.
- [ ] Direct and proactive entries attempt at most one local observation after frame
  construction and before retrieval/generation.
- [ ] Golden tests prove prompt/search/model/send arguments, call counts, outbound text
  and returned dictionaries are unchanged when enabled, disabled and failing.
- [ ] Repr, summary, status and stats tests prove content/identifier privacy.
- [ ] A frozen invented challenge, blinded annotation protocol and aggregate evaluator
  exist.
- [ ] Focused, affected regression, compile, full-suite and diff checks are recorded.
- [ ] Human and runtime gates are reported as passed, failed or pending without
  manufacturing evidence.
- [ ] The independent research record includes scope, implementation, fixtures,
  commands, results, limitations, rollback and exact commit evidence.

## Out of scope

- Any production consumption of the treatment plan.
- Participation, social role/action, prompt, generator model, search, OCR, final
  context, validation, naturalness or send changes.
- A remote semantic parser or any added model/provider call.
- Persistent conversational memory, topic retrieval or EvidenceBundle work (Phase 3).
- Unified ReplyPlan or plan-consistency validation (Phase 4).
- Visible rollout or claims of improved user-perceived dialogue before both gates pass.

## Rollback

Disable the Phase 2 config or remove the focused planner module, runtime observer/status
wiring, fixtures and tests. Phase 1 frames and the legacy production path require no
data migration or behavioral rollback.

## Research reference

- `research/phase-02-dialogue-reference-planner-shadow.md`
- Parent `research/architecture-diagnosis-and-refactor-roadmap.md`
- Parent `research/program-completion-matrix.md`

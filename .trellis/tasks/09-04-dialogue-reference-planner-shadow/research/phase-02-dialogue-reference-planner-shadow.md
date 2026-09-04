# Phase 02: Dialogue Ambiguity and Reference Planner Shadow

## Goal and hypothesis

Goal: test whether a single relation-aware local planner can reduce the structural
understanding errors caused by flat keyword/regex interpretation, using the immutable
Phase 1 frame and without affecting live replies.

Hypothesis: jointly resolving thread anchors, references, speech act, intent and
addressee candidates will outperform independent shallow booleans on omitted subjects,
quotes, multi-person dialogue, corrections and rhetorical/help boundaries while adding
only bounded local latency.

This is the first behavior-quality candidate in the parent refactor. Implementation or
Shadow execution alone is not evidence that dialogue quality improved.

## Current owner map

~~~text
ConversationFrame (private immutable entry snapshot)
  -> current production: mutable event/context are re-read by runtime
       -> conversation_input_for_event
       -> classify_turn_signals + phrase/regex flags
       -> ConversationInput
       -> resolve_reply
  -> Phase 2 experiment:
       -> legacy_flat_v1(frame)
       -> relation_aware_v1(frame)
       -> typed comparison + aggregate-only Shadow
       -> no production consumer
~~~

- `dialogue_frame.py` owns the bounded current event, recent turns, reply-context text
  and direct/proactive route. It imports no runtime/provider/storage owner.
- `conversation_state.py` owns existing social-state types and shallow signal/brief
  resolution. It does not own transport attribution or structured references.
- `runtime.py::conversation_input_for_event` owns current quote, callback, ambiguity and
  recent-speaker reconstruction from mutable dictionaries.
- `context_store.py` owns recent context storage/formatting, not semantic thread
  identity.
- `proactive.py` owns participation scoring and must remain unchanged.

## Alternatives

### A. Add more rules directly to `conversation_input_for_event`

Rejected. It would improve selected cases but preserve repeated inference from mutable
state, make control/treatment input drift likely, and immediately affect ReplyBrief
consumers.

### B. Local relation-aware typed planner on the Phase 1 frame (selected)

One deterministic module produces both the flat control projection and structured
treatment projection from the same deeply validated frame. It has no I/O and keeps
private anchors as relative offsets only.

Benefits:

- no network hop, token cost or provider failure variable;
- deterministic replay and exact same-frame comparison;
- joint ambiguity semantics rather than disconnected booleans;
- safe default-off runtime Shadow and removal-only rollback.

Limit: lexical/local rules still cannot solve all world knowledge or subtle pragmatics.
Failure of this treatment is retained as evidence rather than followed by in-phase
tuning.

### C. Remote semantic parser for ambiguous candidates

Deferred. Although it may understand subtle language better, it would add model,
prompt, provider, deadline and cost variables. Even asynchronous Shadow would make the
first Phase 2 result harder to attribute. A later independent task may consider it only
if the frozen local treatment fails cleanly and the user authorizes a new variable.

## Frozen contracts

The focused module will define:

- `ThreadRelation`: `new_topic`, `continuation`, `correction`, `callback`, `unknown`;
- `ReferenceKind`: `none`, `bot_reply`, `quoted_turn`, `deictic_turn`,
  `named_participant`, `multi_participant`, `ambiguous`;
- `SpeechAct`: `question`, `request`, `clarification`, `correction`, `disagreement`,
  `acknowledgement`, `vent`, `joke`, `rhetorical`, `statement`, `unknown`;
- `DialogueIntent`: `information`, `help`, `clarify`, `correct`, `disagree`, `comfort`,
  `banter`, `acknowledge`, `share`, `unknown`;
- `AddresseeKind`: `current_sender`, `quoted_sender`, `bot`, `group`,
  `recent_participant`, `unknown`;
- `PlannerConfidence`: `low`, `medium`, `high`;
- fixed `PlannerReason` codes describing only structural evidence.

`DialogueSemanticPlan` contains these enums, bounded relative anchor offsets, ordered
addressee candidates, `unresolved_intent`, confidence and reasons. It contains no raw
identifier and its repr/safe summary reveal no text or exact timing.

`PlannerComparison` records only fixed-field agreement and whether the treatment would
fall back to control. Runtime always keeps production on legacy control.

## Frozen treatment semantics

1. Deeply revalidate the Phase 1 frame and remove only an exact current-turn duplicate.
2. Treat explicit reply-to-bot and quoted-other-user as different relations and
   addressee semantics.
3. Match quoted text or a uniquely named recent participant to a relative recent-turn
   anchor when possible.
4. Resolve deictic/omitted-subject wording against recent non-pending turns only when a
   unique bounded anchor exists.
5. Score lexical topic overlap over recent turns. A best older anchor beyond the
   immediate thread becomes `callback`; a short follow-up with an immediate anchor
   becomes `continuation`.
6. Apply correction before generic question rules.
7. Apply frozen rhetorical/vent/joke patterns before real-help patterns, then
   clarification, help, information, disagreement, acknowledgement and statement.
8. Competing names/anchors or absent required context set ambiguity, lower confidence
   and project control fallback.

## Privacy, safety and observability

- The planner operates only on the already bounded private in-memory frame.
- Plans contain relative offsets but no IDs, names, text, hashes or embeddings.
- Runtime aggregates fixed enum disagreement, eligibility, fallback, errors and bounded
  latency. No raw candidate or plan is persisted.
- Status output reports only config state, counts, ratios, latency buckets and privacy/
  behavior invariants.
- Failure is caught at the observer boundary and cannot alter queued intent, trace,
  retrieval, prompt, generation, validation, send or return values.
- No async task, provider call, search, OCR or storage dependency is allowed.

## Offline challenge and blinding

The invented manifest must contain at least 28 cases and at least four examples in each
required family:

1. omitted subject/deictic continuation;
2. multi-turn continuation;
3. quote target differs from current sender;
4. multi-person reference;
5. correction;
6. rhetorical/vent/joke versus real help;
7. topic switch followed by callback.

Each case records only invented turns/current input plus a category and high-risk flag.
The annotation packet hides both planner outputs and asks for the fixed plan fields.
Two independently shuffled assignments support mutually blind labeling; adjudication is
recorded separately. Machine-authored development labels are allowed only to verify the
scorer and are never called human evidence.

Frozen offline pass rule:

- treatment critical-field errors improve by >=20% relative and >=3 absolute;
- no added severe high-risk error;
- no required category regresses by more than one critical-field error;
- fallback/privacy/error fixtures pass.

## Runtime gate

The runtime Shadow is default off and allowlisted. It observes locally at processing
entry after a valid frame exists. The cross-time evaluator requires >=100 eligible
candidates over >=7 UTC dates, <=1% errors, <=5 ms p95 treatment latency, and >=95%
projected fallback on low-confidence/unresolved plans. Disagreement counts are
descriptive only and cannot establish correctness without labels.

The treatment adds no remote call in any stratum. This is asserted structurally and by
golden runtime call-count tests.

## Expansion sweep and convergence

- Future evolution: the plan types reserve bounded anchors and confidence so Phase 3
  can attach provenance-bearing evidence without changing Phase 2 semantics.
- Related parity: direct and proactive share the same planner; route differences remain
  explicit enum inputs rather than separate implementations.
- Failure edges: missing frame, forged nested frame, empty context, duplicate current
  turn, multiple equal anchors, malformed fixture and observer/stat callback failure all
  fail open or project control fallback.

Converged scope: local relation-aware planner plus no-effect Shadow, frozen challenge
and evaluator. Remote semantics, retrieval, ReplyPlan and visible behavior are deferred.

## Results

Implemented in commit `544f31e1f86ab1151d926ea1f3af59a48a65220c`
as a default-off, observer-only Phase-2 candidate.

### Implementation

- Added `dialogue_planner_shadow.py` with immutable enum-based plans, deeply
  validated same-frame control/treatment projections, derived comparison
  invariants, relative turn anchors, explicit low-confidence fallback and a
  fixed-size aggregate.
- Added `dialogue_planner_study.py` with a strict challenge evaluator and
  mutually blind annotation-packet builder.
- Added `dialogue_planner_gate.py` with read-only runtime-stat streaming,
  exact schema validation and recomputed count/rate/gate/status invariants.
- Wired one direct and proactive runtime observation after frame construction
  and before search/OCR/prompt/generation. Added default-off environment keys,
  content-safe runtime-stat allowlisting and aggregate admin state.
- Fixed planner latency sanitization to retain three decimal places. The prior
  integer sanitizer could turn `5.999 ms` into `5 ms` and falsely pass the
  frozen p95 threshold.

### Frozen fixtures and mechanical result

- Challenge SHA-256:
  `fedfcc42c9c141b4abb7dad99d93a5a6c6c287b7538ca9dd4171110f66e5d6da`
- Assignment SHA-256:
  `da3732a74e537ec89482594b2f61a3056069cb2dce6c095caf61e84ff9cfbf72`
- 28 invented cases, four in each of seven required categories.
- Control critical errors: 46.
- Treatment critical errors: 4.
- Absolute/relative gain: 42 / `0.913043`.
- Severe high-risk regressions: 0.
- Category regressions: 0.
- Fallback cases/failures: 3 / 0.
- Mechanical gate: passed.
- Human labels: absent; offline gate remains pending. The four treatment errors
  are retained and the rules/fixtures were not tuned after observing them.

### Runtime evidence

The aggregate read-only evaluator inspected the current sanitized runtime-stat
file and found:

- 650551 total JSONL lines;
- 0 target planner records and 0 eligible observations;
- valid evidence shape, zero recorded errors and zero remote calls;
- runtime status `insufficient_evidence`.

This is expected while the Shadow remains default-off and unconfigured. It does
not satisfy the required 100 eligible observations across seven UTC dates.

### Verification

```bash
./venv/bin/python -m pytest \
  tests/test_dialogue_planner_shadow.py \
  tests/test_dialogue_planner_study.py \
  tests/test_dialogue_planner_gate.py \
  tests/test_dialogue_frame_runtime.py \
  tests/test_dialogue_turn_trace.py \
  tests/test_dialogue_turn_trace_outcomes.py \
  tests/test_direct_reply_inflight.py \
  tests/test_proactive_speaking.py \
  tests/test_runtime_stats_module.py -q
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
./venv/bin/python -m pytest tests -q
git diff --check
```

- Focused planner/study/gate/frame/runtime-stat checks passed after each change.
- Final affected direct/proactive/frame/trace/runtime-stat regression run:
  193 passed in 24.44 seconds.
- Full suite: 3259 passed, 1 skipped, 19 failed in 463.63 seconds.
- All 19 failures are outside Phase 2. They belong to existing unfinished
  language-mechanics fixed-anchor/artifact state plus the package-wide
  `subprocess` independence check, which is already affected by unrelated
  dirty `search/canary.py`, `search/release.py` and language-mechanics work.
  No Phase-2 or affected-chain test failed. Those unrelated files were not
  changed or repaired in this task.
- No project `ruff`, `mypy` or `pyright` executable is installed;
  compilation and pytest are the available executable checks.

### Limitations and next gate

- Mechanical development labels are not human correctness evidence.
- Runtime disagreement counts are descriptive and cannot identify the better
  arm without labels.
- A deterministic lexical planner still cannot resolve subtle pragmatics or
  world knowledge reliably; low-confidence cases remain on projected control
  fallback.
- Obtain two independent blind annotation packets and adjudication without
  exposing arm outputs. Then collect at least 100 allowlisted eligible
  observations spanning seven UTC dates and run the frozen gate.
- Do not start Phase 3, tune the treatment, add a remote parser or modify
  production behavior while either gate remains pending or failed.

## Human-evidence entry hardening after the initial checkpoint

### Discovered bypass

The first post-checkpoint human-adjudication draft separated development scoring
from human scoring and required two distinct packet-hash strings. That was not a
sufficient evidence boundary: it did not open the two completed annotation packet
files, prove that their hashes matched those files, or prove that their assignment,
case order and visible dialogue still matched the frozen packet generator. A caller
could therefore present structurally plausible hash strings and an attested
adjudication file without supplying the independent completed inputs those claims
were meant to bind.

This was an evaluator-design defect, not a planner-quality result. No real human gate
was claimed or persisted through the incomplete entry.

### Fix

- `evaluate_challenge()` now accepts only the frozen development label source and a
  valid pinned SHA-256. Passing `None` or relabelling a development file as human
  evidence is rejected.
- Human adjudication now takes the frozen challenge and assignment files, two actual
  completed packet paths, two caller-pinned distinct packet hashes, the completed
  adjudication path and its separately pinned hash.
- Each completed packet is regenerated from the frozen inputs. Its top-level schema,
  assignment identity, shuffled case order and every visible invented dialogue field
  must match exactly; only `labels` may differ, and all six critical labels must be
  complete and valid. Extra planner/control/treatment fields are rejected.
- The adjudication template is constructed only after both packets validate. Every
  row includes the frozen invented dialogue and both annotator label sets, while
  adjudicated gold is empty and both attestations are false.
- Final evaluation regenerates that template and permits changes only to complete
  adjudicated gold and the two true attestations. It scores only adjudicated gold;
  development gold is excluded when the scoring cases are assembled.
- The public result remains aggregate-only and adds per-field disagreement counts and
  a total count of cases with any annotator disagreement. It exposes no case ID or
  dialogue text.

### Verification and evidence boundary

The tests create completed packet and adjudication files only below pytest `tmp_path`.
Their labels are programmatically derived and deliberately include one valid intent
disagreement to exercise aggregation. This is a mechanical rehearsal of the file and
scoring contracts, not independent human annotation, and no generated test artifact is
retained as human evidence.

Verified commands after hardening:

```bash
./venv/bin/python -m pytest tests/test_dialogue_planner_study.py -q
# 11 passed

./venv/bin/python -m pytest \
  tests/test_dialogue_planner_shadow.py \
  tests/test_dialogue_planner_study.py \
  tests/test_dialogue_planner_gate.py \
  tests/test_dialogue_frame_runtime.py \
  tests/test_dialogue_turn_trace.py \
  tests/test_dialogue_turn_trace_outcomes.py \
  tests/test_direct_reply_inflight.py \
  tests/test_proactive_speaking.py \
  tests/test_runtime_stats_module.py -q
# 198 passed

./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
git diff --check
# passed with no output

./venv/bin/python -m pytest tests -q
# 3264 passed, 1 skipped, 19 failed in 453.15 seconds
```

Coverage includes stale packet hashes, recomputed hashes over altered packet content,
missing packet files, incomplete packet labels, injected planner predictions, stale
adjudication hashes, altered adjudication dialogue, altered embedded annotator labels,
false adjudication attestation, incomplete adjudicated gold and duplicate packet
hashes.

The 19 full-suite failures are the same unrelated failure count recorded before this
hardening. They are confined to unfinished language-mechanics v2/v3 fixed-anchor and
artifact states, one language-realization Git-object preflight, and the package-wide
runtime-independence check that observes an existing `subprocess` import. No planner,
study, gate, frame, trace, direct/proactive or runtime-stat test failed. Those unrelated
experiments and dirty files were not changed.

The real human gate remains pending. It still requires two people to complete the
separate blind packets independently and an independent adjudicator to complete the
derived adjudication artifact. The test rehearsal cannot satisfy or weaken that gate.

## Human-study operational entry

The frozen study now exposes one standard-library CLI so the pending human work can be
performed without importing project internals in an ad-hoc script. It does not contact
annotators, fill a label, set an attestation, enable runtime Shadow or claim evidence.

Create two different output directories and generate one packet for each annotator:

```bash
./venv/bin/python -m qq_hermes_bridge.dialogue_planner_study \
  packet \
  tests/fixtures/dialogue_planner_challenge.json \
  tests/fixtures/dialogue_planner_annotation_assignments.json \
  annotator-a \
  <annotator-a-output.json>

./venv/bin/python -m qq_hermes_bridge.dialogue_planner_study \
  packet \
  tests/fixtures/dialogue_planner_challenge.json \
  tests/fixtures/dialogue_planner_annotation_assignments.json \
  annotator-b \
  <annotator-b-output.json>
```

Give each person only their own packet. They must change only the six `labels` values
in every case. They must not consult the challenge development `gold`, planner source,
planner predictions, each other's packet or the later adjudication. After both files
are returned, calculate and freeze their SHA-256 values before generating adjudication.

```bash
sha256sum <completed-a.json> <completed-b.json>

./venv/bin/python -m qq_hermes_bridge.dialogue_planner_study \
  adjudication \
  tests/fixtures/dialogue_planner_challenge.json \
  tests/fixtures/dialogue_planner_annotation_assignments.json \
  <completed-a.json> <completed-a-sha256> \
  <completed-b.json> <completed-b-sha256> \
  <adjudication-output.json>
```

Give the resulting file to an independent adjudicator. They may inspect both label
sets and the invented dialogue, must fill every `gold` field, and may set
`independent_annotation_attested` and `adjudication_attested` to true only after
checking those process facts. Freeze the returned file hash and evaluate it:

```bash
sha256sum <completed-adjudication.json>

./venv/bin/python -m qq_hermes_bridge.dialogue_planner_study \
  evaluate \
  tests/fixtures/dialogue_planner_challenge.json \
  tests/fixtures/dialogue_planner_annotation_assignments.json \
  <completed-a.json> <completed-a-sha256> \
  <completed-b.json> <completed-b-sha256> \
  <completed-adjudication.json> <completed-adjudication-sha256>
```

Generation uses canonical JSON, mode `0600` and no-replace creation. Existing output
paths, symlinks, stale hashes, drifted visible dialogue, incomplete labels and altered
adjudication inputs fail with fixed content-free errors. CLI stdout contains only a
safe receipt or aggregate evaluation result; it never prints the output path or
invented dialogue.

Focused CLI and study verification after adding the operational entry:

```bash
./venv/bin/python -m pytest tests/test_dialogue_planner_study.py -q
# 15 passed

./venv/bin/python -m pytest \
  tests/test_dialogue_planner_shadow.py \
  tests/test_dialogue_planner_study.py \
  tests/test_dialogue_planner_gate.py \
  tests/test_dialogue_frame_runtime.py \
  tests/test_dialogue_turn_trace.py \
  tests/test_dialogue_turn_trace_outcomes.py \
  tests/test_direct_reply_inflight.py \
  tests/test_proactive_speaking.py \
  tests/test_runtime_stats_module.py -q
# 202 passed

./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
git diff --check
# passed with no output

./venv/bin/python -m pytest tests -q
# 3268 passed, 1 skipped, 19 failed in 446.31 seconds
```

The full-suite failure count and ownership are unchanged from the pre-CLI run. No
planner, study, gate, frame, trace, direct/proactive or runtime-stat test failed.

Two distributable blank packets and one answer-free shared rubric were then created
under `human-study/`:

- `annotator-a.packet.json`, initial empty-template SHA-256
  `3348c8d7b4f86af3c2999d3368e2d3d0c18f345bf91bdb0e78ae5d437a1bf083`;
- `annotator-b.packet.json`, initial empty-template SHA-256
  `f7ccf5d9ca4b546ce18034793aabcc4fb9d30f26729eda8297bfa3cdfeb4136d`;
- `ANNOTATION-RUBRIC.md`, containing only ontology, offset and process guidance.

Each packet has 28 cases, 168 null label values, hidden predictions, hidden
development gold and no control/treatment field. Both were created with mode `0600`.
These hashes identify blank templates only. They must not be passed as completed-packet
evidence; each independently completed file must receive a new frozen SHA-256 before
adjudication.

### Rollback and commit evidence

Immediate rollback is setting `DIALOGUE_PLANNER_SHADOW_ENABLED=false` or
removing the focused modules, runtime/stat/admin wiring, fixtures and tests.
The legacy reply path and Phase-1 frame require no migration. The implementation
rollback point is `544f31e1f86ab1151d926ea1f3af59a48a65220c`.

Post-checkpoint evidence commits are:

- completed-packet/adjudication binding fix:
  `a7be43e4d1274ca6303b2b730c876a068fed5421`;
- no-overwrite content-safe human-study CLI:
  `befc22b4fa88f8d334c3d6ad2d3c840e044c5cf6`;
- distributable blank packets and answer-free rubric:
  `6f3725260eb7b7c99ee8c575a277c3c771a1ec7d`.

All three are removal-only relative to runtime behavior. Reverting the CLI or blank
materials does not alter planner projections, runtime observation, prompts, provider
calls or sends. Reverting the completed-packet binding would reopen an evidence bypass
and must not be treated as an acceptable production rollback.

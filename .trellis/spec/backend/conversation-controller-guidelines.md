# Scoped conversation controller B

`conversation_controller.py` owns request-local plan shape and transitions only.
`answer_agent.run` remains the sole native model/tool loop. Runtime owns scope,
source lifetime, model routing, queue state and sending; original tool owners
retain history/search/media permissions and retrieval semantics.

- Default-off `CONVERSATION_CONTROLLER_ENABLED` requires A1's single enrolled
  group, native answering, delivery actions, transcript renderer and an actually
  rendered information view. A1 budget fallback also falls back to the legacy
  controller. No private or proactive admission is added; old F5 stays optional.
- Candidate-only `choose_delivery.turn_plan` contains point, registered focus
  refs and optional unresolved items. Existing `Targets` resolves delivery.
  No new social-action taxonomy or language style is selected in B.
- Observe may read or explicitly skip before deciding to speak. Plan, reading
  and body cannot share one assistant response. No-read speech takes two rounds;
  optional silence takes one. Real platform at cannot skip and does not dictate
  topic/addressee. Optional name invitation and existing opportunity gates remain.
- A planned response may return to reading once; invalidate plan/draft before
  execution, even when reading fails. A second read batch while still observing
  is ordinary reading, not another return. Replan before expression.
- Duplicate JSON keys, unknown refs/delivery targets, mixed calls, early bodies,
  empty results and failed output validation share one repair allowance. There
  is no extra wrap-up round; original deadline/token/tool/context fuses apply.
  Reserve two later rounds for a read (plan and expression). No partial draft
  bypasses the candidate's completion/guard boundary.
- Source aliases travel through typed `view_refs` metadata, including copying
  and naturalness attachment. Never parse model/source text to register them.
  `current`, registered `sN`, directory `message:ID`, retained tool `oN` and host
  arrival `aN` refs are local locators, not truth certificates or tool selectors.
- A tool returning text is only `returned`, never verified. Underlying empty,
  failure and partial reports remain intact; exceptions are `unavailable` without
  raw diagnostics. Host truncation is marked `partial`. Fit the serialized
  wrapper in the shared context budget; retain earlier successful evidence.
- Availability is checked before/after model and tool awaits and under the send
  lock after rate waiting, including quote rejection retry and failure notices.
  Revocation must suppress real-at fallback as well as optional content.
- Candidate plans are private request state; passive status exposes fixed flags,
  counts and error categories only. Existing opt-in traces keep their own policy.
  Mechanical tests are not semantic/human acceptance. Keep A1 and F5 negative
  evidence unchanged; no automatic C stage or deployment after passing tests.

Tests: `test_conversation_controller.py`, `test_conversation_controller_runtime.py`,
A1 projection/runtime tests and unchanged native/intent regressions.

## Selectable continuation candidates (default off)

The explicit `CONVERSATION_CANDIDATE_STAGE` enum is interpreted only after the
existing B enrollment, rendered A1 view and source checks pass. Empty or invalid
values retain B. Valid stages are cumulative: `participation`, `context`,
`language`, `unedited`, `release`, `continuity`. They select C1 social planning,
name-entry participation, C2 context, D1 wording, D2 editor bypass, D3 release
and E2 final delta as documented in `conversation-expression-guidelines.md`.
A stage change invalidates an in-flight enrolled request. No fallback to a
second controller, ordinary-group enrollment or proactive dispatch is allowed.

`allow_unaddressed` is for host-admitted name entries only: address interpretation
stays explicit but does not alone determine whether the bot may contribute.
Existing chance callbacks still apply; names remain optional and real mentions
remain obligatory. `fixed_decision` and the study's fixed social plans stay
strictly offline. Candidate stages are implemented, not semantically accepted.

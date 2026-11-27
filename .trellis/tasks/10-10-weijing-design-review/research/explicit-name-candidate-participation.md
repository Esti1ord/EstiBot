# Explicit participation for name candidates

## Goal, evidence and baseline

The user reported unsolicited replies when another participant merely mentioned
the bot in a list. Local natural history also shows third-person narration
followed by an unsolicited correction and unrelated advice. Existing native
controls allowed silence, but ordinary prose was accepted as implicit speech;
the current-turn compiler described every candidate as a question to answer.
Route logging also mislabeled name candidates as actual mentions.

The variable changed here is the explicit participation protocol for non-@ direct
candidates. Verified real outer self @ still requires speech, including bare @.
Identity, knowledge, search capability, model selection, private/proactive
switches and role policy selection remain unchanged.

## Implementation and design

- `reply_actions.OPTIONAL_REPLY` frames the candidate as a conversational-intent
  decision, beside the current turn as well as in system policy. It distinguishes
  being talked about from being addressed, using author, mentions, quotation and
  history; no server-side topic or keyword classification is added.
- Runtime activates `answer_agent.run(participation_required=True)` when a
  delivery snapshot exists. Actual required @ disables this discretionary gate.
- Existing `skip_reply({})` selects silence; `choose_delivery({})` confirms
  speech and optionally selects delivery settings. Confirmation may share a
  response with prose or retrieval calls. There is no new classifier, tool,
  provider route, compulsory extra model call or waiting state.
- A body or retrieval call without a decision is not accepted/executed. One
  bounded reminder can recover the turn. Repeated protocol omissions produce a
  distinct local failure; neither its draft nor a failure notice is sent to the
  group. Successful silence remains a separate successful outcome.
- All four compilers use the same native gate. Transcript labels are neutral
  about whether the current message is a question. Handler route results carry
  the original trigger so trace route labels reflect name/reply/real @ correctly.
- Model-round traces include fixed decision-state booleans, and missing choices
  have a separate trace stage. Hidden reasoning remains excluded from storage.

## Validation

Invented fixtures exercise third-person lists/narration, direct naming, quotes,
speech and silence in one round, speech with retrieval in the same round,
pre-decision draft/retrieval rejection, repeated omission and real-@ priority.
Runtime tests span all four compilers and verify send/edit/history boundaries.

Targeted suite: 258 passed across `test_name_participation`, `test_reply_actions`,
`test_reply_mechanism`, `test_required_at_reply`, `test_handlers_module`,
`test_transcript_prompt`, `test_name_trigger_boundaries`, `test_group_role_prompts`,
`test_role_policy_selection`, `test_reply_trace`, `test_answer_agent`, and
`test_answer_agent_budget_recovery`.

`test_direct_reply_inflight`: 47 passed. Its obsolete bare-string guard-off
assertion was updated to verify the already-required immutable persona snapshot
and preserved transport shape. The small transcript eviction fixture now leaves
room for the common mandatory policies while still requiring whole-turn eviction.
Python compilation and scoped `git diff --check` passed. Total: 305 passing tests.

Tests use mocked model decisions, so they establish protocol enforcement, not
real-model intent accuracy. Natural usage must still be checked for both
unwanted speech and missed genuine invitations. A tool-only speech confirmation
can require a subsequent body round; same-response confirmation/prose avoids it.
No production synthetic model probes or group test messages were sent.

## Boundaries, deployment and rollback

Group isolation, credentials, deletion and existing resource bounds are unchanged.
No additional history persistence or cross-group transfer is introduced. Usage
accounting continues in the existing ledger; input-cost optimization is deferred.
Deployed after all four reply-pending counters reached zero. Post-restart checks
confirmed the bridge running, reverse WebSocket connected, QQ online, no pending
replies and zero trace observation errors. No isolated commit exists in this dirty
workspace. Roll back
only this phase's gate, optional policy, handler trigger and neutral labels;
preserve earlier role, brevity and accounting changes. Review natural outcomes
before making another participation-variable change.

# Name entry: address interpretation versus participation

Date: 2026-10-27. The user requested completion of the conversation-loop work
and explicitly wants names to remain a possible entry. The reviewed development
labels distinguish being addressed from having a worthwhile contribution.

## Goal, baseline and variable

Against the C1 social-plan contract, let a host-admitted name candidate speak
with `addressed_to_me=false` when its model decides to contribute. The single
participation variable is removing the mandatory-address condition for that
entry; grammatical address remains an explicit boolean. Names do not become a
speech obligation. Real platform mentions keep their independent speech rule.

## Implementation

`conversation_candidate.build` selects `RepairController` for `participation`.
Its `allow_unaddressed` flag is true only for an enrolled name entry without a
real mention. `answer_agent` explains the distinction, and `Controller.choose`
retains the original parser, delivery validation and boolean type check.
Optional skip remains available. Existing opportunity/name chance callbacks
still decide admission where configured; there is no new trigger, lottery,
proactive dispatch or ordinary-group enrollment. Later cumulative stages retain
this name policy. This also makes C/C1 selectable under the existing B scope;
it is not evidence that their combined runtime treatment has passed evaluation.

## Tests and next question

`tests/test_conversation_expression.py` covers indirect-name speech, explicit
skip and rejection by the existing chance gate. Candidate runtime tests cover
all stages outside the enrolled group. Real mentions cannot use optional skip.
Compare participation independently of C2 and D language rules before adopting
it. The 24 reviewed scenes are overlapping development guidance, not a fresh
confirmation set; no human judgment was inferred from a parsed plan.

## Verification, privacy and release boundary

All fixtures for this implementation are invented; model and platform I/O in the
regressions are mocked. The full-tree verification and exact results are recorded
in `conversation-loop-completion-status.md`. These tests establish mechanical
contracts, not naturalness, participation quality or a passed semantic gate.
No real review material has been sent to a provider, no QQ messages were sent,
no service was restarted and no candidate flag was enabled for this phase.
The ordinary groups retain their existing path. No auxiliary model is added.

Implementation baseline is `3cd195c`. See the completion status for the eventual
implementation commits. Candidate rollback is an empty
`CONVERSATION_CANDIDATE_STAGE` (back to B within its existing scope); disabling
`CONVERSATION_CONTROLLER_ENABLED` returns to the prior controller. The existing
view scope, permission/deletion checks and request budgets remain necessary.
Do not overwrite unrelated working-tree changes during rollback. Historical
A1/B/C/C1 failures and user-reviewed development labels remain frozen.

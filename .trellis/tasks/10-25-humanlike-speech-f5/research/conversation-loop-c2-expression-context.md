# C2: resolved context for expression

Date: 2026-10-27. Directly addresses the C/C1 observation that a valid social plan
can still produce words aimed at the wrong person or neighboring topic.

## Hypothesis and fixed conditions

Resolving the accepted plan into distinct source and recipient relationships
may improve attribution. Baseline is C1 with the same participation, selected
action, recipient, point, unknowns, model and material. Only the post-plan
handoff differs. The first planning request and tool schema stay identical.

## Implementation and source contract

`ExpressionContextController.result` adds a deterministic request-local view:
current author/message, original input quotes, chosen addressee, independent
outgoing quote/mentions, and selected focus refs. `Targets` supplies identity;
no name matching, inferred quote, extra retrieval or implicit platform @ occurs.
Previews explicitly say `preview_only`; missing quotes are `unavailable`.
Other registered observations direct the model back to the original session
and are not labeled verified. Plans are expression constraints, never proof.
The handoff reiterates that a bodyless real mention should consult context and
that real mention does not fix topic/recipient. No new persistent store exists.

`conversation_social_study.run(expression_stage="context", fixed_plan=...)`
can prevalidate an identical social plan in both arms. This API is an offline
study seam; runtime never fixes the model decision. Existing CLI social/repair
studies are unchanged; the new seam is not yet a real-context evaluation runner.

## Verification and remaining evidence

`test_conversation_expression.py` checks same-name distinct accounts, current
versus quoted author, selected versus outgoing recipient, missing originals,
non-message refs, JSON source data, exact initial inputs, invalidation and source
revocation. Runtime tests confirm one loop/send and unchanged outside scope.
No provider comparison was performed for C2. Attribution quality must still be
judged against original sources, including missing-evidence cases.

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

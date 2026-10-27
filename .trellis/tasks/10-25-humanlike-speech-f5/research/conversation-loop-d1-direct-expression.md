# D1: action-aware direct expression

Date: 2026-10-27. Targets repeated advice, excessive explanations and uniform
service-like tone without turning every reply into a short fixed template.

## Baseline, hypothesis and variable

Hold C2 context, participation, social action, recipient, facts, unknowns,
current administrator persona, model and final-check condition fixed. Vary only
the post-plan realization instruction. Hypothesis: explicitly allowing complete
short social reactions and preserving character attitude improves naturalness
without losing necessary explanation or factual conditions.

## Implementation

`DirectExpressionController` appends `LANGUAGE` after C2's accepted-plan handoff.
Answers prioritize the result and needed reasons; follow-ups add the difference.
Banter, agreement, empathy and closure need not add advice or a question.
Serious problem-solving retains necessary steps, negation and uncertainty.
Mild complaint is allowed where the persona and situation fit. A mention asking
the bot to stop unsolicited intrusion may receive a short mildly complaining
acknowledgment, followed by withdrawal; future real mentions still require speech.
No administrator role text, model, style learner, facts or global prompt changes.

The offline study's `fixed_plan` preaccepts the same complete plan, rather than
merely trusting two model-selected plans to match. `expression_stage="context"`
versus `"language"` isolates this instruction; runtime does not use fixed plans.

## Tests, limitations and next gate

Expression tests establish post-plan-only placement and frozen input/plan
behavior; runtime tests verify the cumulative `language` stage. Scripted output
cannot prove naturalness, characterize a mild complaint, or show factual
non-regression. Use blinded human comparison with original context and the
integer 1–5 scale. No semantic results or winner are claimed. Compression remains
unchanged in this stage so its removal can be evaluated separately in D2.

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

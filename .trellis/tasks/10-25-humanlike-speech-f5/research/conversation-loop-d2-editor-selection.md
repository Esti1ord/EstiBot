# D2: optional removal of the compression pass

Date: 2026-10-27. Tests the possibility that an accepted action-aware draft is
more faithful when it is not rewritten by an additional model pass.

## Baseline and variable

Baseline is D1 (`language`); candidate `unedited` changes only the runtime
compression-pass selection. Same controller, expression rules, model, safety
normalization, source checks and sending remain. This is a selectable hypothesis,
not a claim that compression is harmful or that removal has won a comparison.

## Implementation

`conversation_candidate.unedited` is true for `unedited`, `release` and
`continuity`. `process_direct_reply_intent` skips `compress_direct_reply` only
for a successful result carrying that scoped private candidate marker. Ordinary
requests and the earlier candidate stages retain the configured editor.
Pure-text/safety cleanup precedes final checking; output envelopes remain owned
by delivery. `conversation_release.finalize` also exposes the independently
testable edit → normalize → review → select contract for offline comparison.

## Validation and remaining choice

Candidate runtime tests assert expected editor counts for every stage and
unchanged behavior outside scope. Release tests check callback ordering and
exact passing text. No provider timing comparison or human evaluation was run.
A paired experiment must hold the same draft/check policy fixed and compare
fact preservation, naturalness, coverage and latency before choosing this pass
for deployment. Do not interpret a lower call count as a quality result.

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

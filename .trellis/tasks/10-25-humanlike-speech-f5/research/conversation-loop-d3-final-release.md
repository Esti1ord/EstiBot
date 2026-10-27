# D3: final checked body and real-mention fallback

Date: 2026-10-27. Directly prevents sending a draft already found inconsistent
when its repair or recheck becomes unavailable, while retaining real-@ speech.

## Baseline, variable and hypothesis

Baseline is the existing F4 final-check/fallback contract. D3 changes the final
release policy; it does not change the checker schema/model, source material,
participation choice or persona. Against the unedited cumulative runtime stage,
`release` attaches this reviewer using the same answering route and remaining
request budget. No naturalness improvement is inferred from this safety policy.

## Implementation

`speech_consistency.review(strict_final=True)` preserves rejection knowledge as
`inconsistent_unavailable` and checks the original deadline/token fuse after
completion. Default calls retain the old statuses. Maximum check/repair/check
and one repair remain. The controller's resolved context and accepted plan are
review inputs, with original visible session evidence; plans are not proof.

`conversation_release.select` sends an exact passing checked body. An optional
failed check drops the body. For a real mention, a first unavailable check may
retain the already safety-accepted original as `unchecked_reply`; a known bad
or failed repaired result becomes `minimal_ack`. Source invalidation cancels
all of these, including acknowledgment. Runtime uses fixed content-free result
counters and the existing opt-in trace policy. No post-check model rewrite runs.
Platform envelopes do not change the checked body; real send success/unknown
is still recorded by the existing sender, not by the selection result.

## Verification and limits

`test_conversation_release.py` covers both legacy and strict statuses, first
unavailable versus known inconsistency, failed repair/recheck, over-budget
completions, source invalidation, empty normalization and exact ordering/text.
Actual queue-path tests cover repair failure → acknowledgment, unavailable first
check → unchecked original, and stage change → cancellation, with one send.
Acknowledgment is an obligation fallback, never scored as a substantive answer.
Checker semantic reliability, false drops and coverage require human evidence.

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

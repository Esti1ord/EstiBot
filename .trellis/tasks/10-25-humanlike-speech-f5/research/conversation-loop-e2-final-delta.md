# E2: one final conversation delta before release

Date: 2026-10-27. Directly targets stale replies when relevant conversation
changes during generation. It does not change queue scheduling or priorities.

## Baseline and independent variable

Baseline is D3 `release`. Candidate `continuity` adds one final arrivals read
after a complete accepted body. Same source directory, model, rules, request
budget, chance gates and sender apply. No changes → no extra model round.
New dialogue → invalidate the old plan/body and allow one model redecision.

## Implementation and limits

`Controller.reconsider_delta` clears the plan; `SocialController` clears its
action/recipient too. Existing repair/read counters and deadline are not reset.
The delta is registered as `final_delta` and explicitly marked source data.
The model must submit a fresh plan before expressing; optional silence remains
possible and real mentions retain the original obligation. Insufficient rounds,
context, time, source loss or unavailable arrivals cannot release a stale partial.
The original source/permission checks still run under the send lock afterward.
No model call is made while holding that lock. Further new arrivals do not start
another loop or retransmit a completed answer.

`Reader.collect(report_omitted=True)` distinguishes actual new rows that do not
fit from an empty window. Its default behavior is unchanged. Omissions and gaps
remain visible, but the initial delivery directory is not silently expanded:
new participants are context only unless the existing directory already exposes
them. The model can address the group; it cannot invent a new outgoing target.
This limitation must be retained in evaluation, not repaired by name guessing.

## Verification and next gate

`test_conversation_delta.py` exercises replan/body, optional silence, no-delta
and disabled paths, exhausted rounds, revoked sources, read error and a real
Reader's tiny-budget omission. Runtime tests assert plan/body/replan/body/check
followed by exactly the new body's one send. The one-time check is not a guarantee
that conversation stays unchanged during review or rate waiting. Evaluate actual
relevance, added latency and coverage before enabling this stage. Optional E3
queue coalescing is omitted for lack of evidence; real mentions are never merged.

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

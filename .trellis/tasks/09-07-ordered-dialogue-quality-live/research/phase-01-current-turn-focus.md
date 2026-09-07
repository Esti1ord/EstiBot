# Phase 01: explicit current-turn focus

## Baseline and variable

Baseline c263a36 has identity grounding live. Recent context is time-weighted;
proactive requests have no separate current-message section. Runtime already
builds one immutable ConversationFrame after dequeue/coalescing, but final
prompt builders reread the mutable recent deque. New arrivals can therefore
replace the apparent conversational center during generation preparation.

Only change generation context projection: use the existing matching frame,
retain the current requested content, label speaker relationships conservatively
and separate ambient turns. This is not a semantic thread classifier or a claim
that same-speaker turns necessarily share a topic. Do not activate the frozen
reference planner, change its frame schema, or modify memory/storage/search.

## Design and conditions

Opt-in group-gated focus projection, compatible with current configuration and
the previously authorized zero-percent Stage 0 compiler control. Shadow and
rollback paths remain unchanged. Deeply revalidate the frame and match group,
route, current sender/message against the event; failure preserves old inputs.
Do not build a second frame or log private fields.

Preserve sender separation using request-local participant labels (no raw account
IDs); current author, exact quoted message, prior same-author turns, bot history,
ambient chat and arrivals after the current message are distinguishable.
Pending bot turns are not finished answers. Exact quoted targets outrank temporal
adjacency; missing quote/short ambiguous followup must not invent a referent.
Keep quoted context and current turn separately bounded, not fused with summaries.
Both routes and all three compilers share the optional typed focus contract.

## Verification, safety and rollback

User authorizes direct live evaluation without an offline effects gate. Maintain
invented regression fixtures; use syntax/config/health checks for deployment,
without artificial QQ sends or provider probes. Track whether all three groups
and both routes are eligible, preserving renderer/strategy and call counts.
No private identifiers, prompts or chat in tracked records. Disable the focus
switch and restart for exact prior input behavior. Prior identity stays enabled.

## Results and limitations

Implemented `dialogue_focus.py`, optional propagation through commands and all
compilers, and a matching-frame runtime adapter. Focus uses enabled identity
scope as a prerequisite. Static compilation and diff checks passed. Six pure
compiler-route configuration smokes retained current content and the focus rule,
excluded the mutable queue marker and preserved silence contracts, with no
provider/send calls. Invented regressions added, not run as a separate pytest
phase. Mechanical patch preparation hit one ambiguous anchor and one script
syntax error; corrected before applying the wiring or restarting production.

Enabled the private focus switch and restarted the service. The new process
reported identity/focus true, subsequent phase switches false; bridge health and
OneBot online/good checks passed. No artificial QQ message or model probe.
Deployment used the current worktree, including untouched unrelated WIP, not a
clean artifact. No natural reply effectiveness claim is made at this checkpoint.

Follow-up: observe natural wrong-question/thread cases; keep subsequent evidence,
participation and realization phases independently recorded and reversible.

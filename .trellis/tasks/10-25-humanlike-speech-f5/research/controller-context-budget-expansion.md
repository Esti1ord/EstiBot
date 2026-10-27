# Scoped controller context-budget expansion

## Goal, evidence and baseline

The user requested inspection of recent failures and a reasonable budget increase.
This directly addresses reply availability in the new conversation loop; it does
not change speech policy or introduce a new language/model experiment.
Baseline: `b732f24`, preserving unrelated existing workspace edits.

The service journal window 2026-10-27 16:15:36–20:57:15 (Asia/Shanghai) showed 95 successful
answer-agent outcomes and one failed outcome at 17:26:32. The failure was
`controller_context_budget`, with zero model rounds, tools and output tokens.
Its three error log lines describe one failure, not three independent incidents.
The preceding render recorded 75,262 characters, 107 sections and an 80,000-char
view ceiling. No output-token, round or deadline exhaustion occurred in this
window. Broad bridge.log errors also contain synthetic test traffic and were
not used as live failure counts.

The exact failed serialized session is no longer present in the available trace
window. The original error conflates serialized-character and message-count
limits; do not claim a measured serialized byte/token size for this incident.
The render size and zero-round failure motivate additional serialized headroom.
Invented escaped-context tests establish the mechanism, not a replay of the
missing private snapshot. New safe diagnostics distinguish the two fuses.

## Single change and implementation

Introduce `CONVERSATION_CONTROLLER_CONTEXT_BUDGET_CHARS`, default 100000, bounded
to 100000..200000. Deployment selects **160000** for the existing single-group
controller. This provides room above the 80000-character view for JSON escaping,
catalogs, planning and tool results; these are character counts, not model tokens.
The original default and historical offline studies remain unchanged.

Runtime captures the selected budget only when the controller is instantiated.
Ordinary groups, disabled paths and projection fallback keep 100000. The same
request budget reaches the answer loop and any subsequent consistency review.
Admin state exposes the configured value. Input rejection reports only numeric
sizes/limits, a fixed phase and reserved control characters, without chat data.

Keep history selection, 128-message fuse, eight rounds, 150-second deadline,
8192 per-call output cap, 24576 shared output budget, provider attempts, model,
real-at obligation and optional-name participation unchanged. No extra model or
forced retrieval is added. Private/proactive switches and group isolation remain.
No historical chat is sent to an external provider for validation.

## Validation

Initial new regression collection: 14 passed in 1.46 seconds. It covers a
synthetic ~60k visible-character context whose JSON representation exceeds 100k:
control rejects before model calls, treatment retains all sources and completes
plan/body in two mocked calls. Mock HTTP confirms payload preservation. Raised
character limits and the unchanged message limit both still reject excess input.
Runtime tests cover eligible context/release, outside group, disabled controller,
projection fallback and shared review capacity.

Final focused collection: **348 passed in 33.781 seconds**, exit code0, no failures,
errors or skips. Same-run manifest confirms every Python source/test hash unchanged.
Includes the new 15-case capacity collection plus controller/runtime/candidate/view,
expression/release, consistency, answer/transport, context capacity/recovery, prompt
envelope/transcript, admin, reply-trace and passive-privacy regressions.

Command: `CONVERSATION_CANDIDATE_STAGE= ./venv/bin/python scripts/verify-tests.py
--output-dir /tmp/qq-hermes-controller-budget-verified` followed by the above test
modules (exact argv retained in its manifest). The explicit empty stage prevents
baseline tests from inheriting the private deployed candidate; candidate tests
set their own stage. Python compilation and staged whitespace checks also pass.
No full-suite or human-quality acceptance claim is made for this capacity change.

## Deployment, rollback and follow-up

At **2026-10-27 21:10:37 Asia/Shanghai**, reloaded only `qq-bot.service` after
confirming zero queues/workers/direct/proactive inflight/platform pending and an
inactive memory-organizer job. The unit has no pre/post NapCat restart hook.
Changed only the previously absent private budget key to 160000; the other
configuration bytes were preserved. The private record retains the old absence.

Post-restart: health ok, service active/running, NRestarts=0, primary ready, QQ
connected/online-confirmed with a fresh heartbeat. Admin reports budget160000,
context stage and exactly one eligible test-group scope; an outside-group check
is ineligible. Agent max-rounds/timeout/output settings and view configuration
match the pre-restart snapshot; private, proactive and old F5 remain off.
The first connection check preceded the heartbeat, and the subsequent check
confirmed online status; connection alone was not treated as online confirmation.
No QQ test message or external model probe was sent. This starts a new capacity
observation window, not proof of a successful natural reply under higher load.

Private operational records live
under `reports/controller-budget-20261027/` (ignored; directory0700/files0600).
No QQ smoke message or external model call is required.

Immediate capacity rollback: restore this one private setting to 100000 (or remove
it if originally absent), then reload only the bridge while idle. Code rollback
is the implementation commit containing this document; never revert unrelated
workspace files. Observe subsequent natural requests and the new numeric failure
diagnostic before changing another limit. A successful synthetic test does not
prove that all future dense conversations will fit or that human quality passed.

## Commit boundary

The implementation commit containing this report is independently reversible;
locate it with `git log -1 --format=%H -- tests/test_controller_context_budget.py`.
Shared runtime and example-env staging use only this task's pre-edit diff;
pre-existing watchdog and other workspace changes remain outside this commit.

# F2: structured group withdrawal

## Goal, authority and baseline

The user explicitly requested F2 after reviewing F1. The repair plan is
`docs/research/2026-10-24-humanlike-speech-fix-plan.md`, section 3. Exact baseline:
`8d75e97e9b798586dc4e8a16999d81ad16fa8f8a`. Incident evidence and the rolled-back
cohort remain frozen. F1's standalone participation boundary is retained.

Hypothesis: an accepted structured withdrawal can mechanically prevent later
optional participation, including name candidates, until expiry or a real @.
This addresses the incident where a withdrawal promise did not constrain the
next optional reply. Tests establish enforcement, not whether the model chooses
appropriate withdrawal decisions or durations.

## Scope and single variable

The variable is group-local temporary withdrawal, submitted through the existing
choose_delivery/skip_reply controls. No keyword inference, invitation rule,
probability tuning, persona, model, memory, queue-age or consistency-pass change.
F3 and F4 remain separate stages. There is no live activation in F2.

The existing speech-intent activation and group scope own the extension. Control
schemas add optional strict integer opt_out_minutes, range 1..60, only for active
speech-intent sessions. The default control schemas and disabled prompt remain
unchanged. Omission creates no state. The prompt provisionally suggests 10 minutes
only when the model decides to withdraw without a specific duration; this is an
F5 assumption awaiting user confirmation, not an automatic absent-field default.

## Implementation and decisions

- reply_actions owns the optional schema and strict parsing, including rejection
  of booleans, null, strings, fractions and out-of-range values. The stripped
  arguments pass through the unchanged delivery parser, so unknown fields and
  invalid targets still fail. The extension cannot weaken the real-@ contract.
- answer_agent commits withdrawal through a runtime callback only after the
  complete delivery control is accepted. Invalid/mixed/truncated opportunity
  controls cannot mutate group state. skip_reply can commit and return silence;
  choose_delivery can commit before body generation. No extra model round.
- speech_exit_state.State owns only group hashes and timestamps in process
  memory. Expired entries are purged on checks/writes; a new instance is empty.
  A per-group last-clear timestamp rejects an older in-flight commit after a
  real @. This timestamp contains no message ID, body or reason.
- Runtime checks before the ordinary/name entry lottery and again at dequeue.
  An active withdrawal suppresses thinking and sending for those candidates.
  Incoming context still follows the existing context path.
- The existing before_send callback checks after rate waiting and the send draw,
  including the rejected-quote fallback. Suppression is successful silence,
  increments speech_opt_out_skip, and does not charge a send/cooldown or write
  successful bot history. Name-addressed send-lottery exemption is not an exit
  exemption.
- A real outer platform @ clears immediately at arrival, before commands or
  queue waiting. It clears again at dequeue so an older queued task cannot leave
  a withdrawal behind before the required turn starts. Actual @ remains exempt
  at send; it may submit a new withdrawal while still speaking this turn.
  Self echoes, names, text mentions, @all and other-user @s cannot clear it.
- Any source recall clears only that group's withdrawal and invalidates source
  epochs through the existing owner, preventing recalled decisions from returning.

### Current-statement boundary

The plan explicitly constrains later candidates but does not specify whether the
current choose_delivery withdrawal statement should send. A clarification was
requested during implementation; absent a response, the stated recommended
assumption is used for this reviewable, inactive implementation: the committing
turn may still send under the existing send lottery. It carries its own expiry
from runtime callback to send checking; a different/new withdrawal revokes that
exemption. skip_reply remains silent. No other candidate inherits this exemption.
This is not user-confirmed production activation or a relaxation of later blocking.

## Privacy, observability and rollback

The state stores group hashes, expiry and last-clear timestamps only. No private
text, prompt, reason, raw identifier, model output or durable file is added.
speech_opt_out_set/skip logs contain fixed event type, group_hash and count;
the existing runtime-stat sanitizer adds its fixed type/stat envelope. Tests use
invented messages and mocked provider/send functions. No incident corpus replay,
external request, live message, service restart or configuration change occurs.

All experimental/proactive switches remain off. Restart clears transient state;
this is an explicit design limitation. Rollback is to revert only this phase's
owning commit, preserving unrelated workspace changes, or keep the experiment
disabled. The previous exact rollback anchor is the F1 baseline above.

## Test-first evidence and verification

The first new test run against F1 produced 24 failures, exposing the missing
schema, state and runtime wiring. After implementation, initial focused tests
passed 112 cases. Extended checks exposed one test expectation error: the real
stat sanitizer intentionally adds type/stat. Correcting that assertion retained
the content-safety requirement; the next focused run passed 196 tests in 14.25s.
A further real-@ dequeue regression was added before full regression began.
Review then found that unconditional recall clearing with a timestamp would
collect new group metadata while the feature was disabled. Recall now only
removes existing state; the existing source epoch still invalidates in-flight
controls. A regression covers the empty disabled state. The first full run was
interrupted for that fix and is not counted as a completed verification.
The final F2-only run passes all 41 cases in 3.48s.

A fixed-clock offline comparison with the saved pre-F2 answer_agent module found
byte-identical serialized requests/tools/budgets, observer events and Answer
results in four unaffected cases: disabled actual @, disabled candidate, legacy
understanding with no intent, and no-target direct response. Script and evidence
are local under /tmp/qq-hermes-speech-f2-parity.py and
/tmp/qq-hermes-speech-f2-before/. No model or tool IO was used.

Validation commands:

```bash
./venv/bin/python -m pytest tests/test_speech_exit_state.py tests/test_reply_actions.py tests/test_required_at_reply.py tests/test_speech_intent_agent.py tests/test_speech_opportunity.py tests/test_speech_name_mention.py tests/test_speech_send_gate.py tests/test_speech_feedback_runtime.py -q
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py qq_hermes_bridge/search/*.py qq_hermes_bridge/search/providers/*.py
./venv/bin/python scripts/verify-tests.py --output-dir /tmp/qq-hermes-speech-f2-full-v2
git diff --check
```

Compilation and diff checks pass. Full regression finished in 626.53 seconds:
5694 passed, 18 failed, 1 skipped and 0 errors. All 18 failures exactly equal
the frozen research inventory, with no unexpected failures. All 5713 reported
tests are accounted for; the actual pytest exit remains 1. All 583 source
fingerprints still match the run manifest. One dependency deprecation warning
comes from Starlette's httpx TestClient, unrelated to F2. Full regression evidence
(invocation, fingerprints, JUnit, actual exit and frozen-failure accounting) is
retained in /tmp/qq-hermes-speech-f2-full-v2/.
The full suite is evidence for the current workspace, including pre-existing
unrelated edits. The source manifest identifies that exact tree; the F2 commit
will include only its own runtime hunks, code, tests and records, not those other
edits. The saved pre-F2 runtime snapshot supports this separation.

The implementation, tests and record are committed together under
`fix(speech): enforce structured group withdrawal across turns`.
Use that phase commit for a selective revert; the exact pre-phase rollback
anchor is 8d75e97e9b798586dc4e8a16999d81ad16fa8f8a.

## Limits and next gate

Mechanical tests do not prove appropriate model withdrawal, semantic truth,
naturalness or reduced live misparticipation. State is not persisted across
restart. Missing structured submission remains missing; ordinary text is never
treated as an implicit command. F2 does not solve stale-candidate age or body
consistency. F3 can start after this independent checkpoint review. F5 requires
F1-F4 verification, a new cohort and explicit confirmation of the duration
assumptions; old incident samples and failed criteria must not be overwritten.

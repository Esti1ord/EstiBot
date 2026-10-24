# P3: deterministic opportunities and content-driven participation

## Current status (2026-10-24)

The user explicitly answered “明确允许” to mode-local content-driven participation:
opportunity winners need not first be invited. The historical blocked audit below
is retained as earlier evidence, not a current blocker. P3 now routes winners
through the P2 native loop; full regression is running. No live activation occurs.

## Goal, hypothesis and scope

Implement the unambiguous pure lottery portion of plan 30772bd P3 on the P2
baseline 40b12d7. Stable, independent opportunity/send draws should admit a
bounded fraction of ordinary events and produce reproducible silence controls.
This does not establish useful participation or live frequency/cost outcomes.

The previous goal turn made progress: P2 was committed and the full suite had
5490 passes, exactly 18 known frozen failures, and one skip. This continuation
verified that HEAD remains 40b12d7 and that no speech_gate module existed.
The user has not answered the P3 routing interpretation question. Automatic goal
continuation is not an answer. No disputed route is changed in this partial work.

## Baseline, variables and implementation

- New pure module qq_hermes_bridge/speech_gate.py exports immutable GateDecision,
  opportunity_gate and send_gate with the plan's signatures/result fields.
  It imports no runtime, model, network, archive, sender, prompt or storage owner.
- Frozen defaults remain p_engage=0.2 and p_send=0.5. A valid group override wins;
  invalid/nonfinite/out-of-range overrides fall back to the valid configured
  default, or the frozen default if that too is invalid. No probability is tuned
  from observed traffic, and invalid values are not clamped to full admission.
- Seed payload is canonical ASCII JSON of version speech-gate-v1, gate kind,
  group, normalized platform message ID and floor(event time / 60). The plan
  does not specify bucket width; 60 seconds is frozen here as an implementation
  detail. Use event time, never the receiving process clock, so delayed/retried
  events reproduce. Missing time uses bucket zero; an ID is still mandatory.
- SHA-256 replaces process-randomized Python hash. The first 53 digest bits yield
  an exactly representable sample in [0,1); this avoids a 64-bit float rounding
  to 1 at the upper boundary. Full digest hex is the audit seed. Gate kind gives
  independent opportunity/send domains; changing p retains the same sample.
- Numeric-string and integer message IDs normalize identically, including signed
  platform IDs. Invalid group/event metadata raises fixed, content-free errors.
  Only platform metadata enters the seed; text, sender names, URLs and payloads
  are ignored. Caller group/private validation remains mandatory.
- send_gate(obligation=True) returns enter=True, p=1, seed="", kind="send"
  before reading event metadata or drawing. The runtime opportunity exemption
  must later reuse the existing real-@ detector; no second detector is added.

## Tests and commands

Tests were written first. The initial run failed collection because the module
was absent (/tmp/qq-hermes-speech-p3-red.log). After implementation 43 tests
passed. Further probability-boundary tests found two integer-conversion overflow
failures; range checking before finite conversion fixed them. Their original
negative result remains /tmp/qq-hermes-speech-p3-probability-red.log.

Final targeted command:

    ./venv/bin/python -m pytest tests/test_speech_gate.py tests/test_speech_intent_agent.py tests/test_speech_intent_runtime.py tests/test_speech_intent_loop_replay.py -q

Result: **117 passed in 2.73 seconds**, including 46 new gate checks and 71 P2
loop/runtime/corpus checks. Python compilation of the module and git diff --check
also pass. Coverage includes p=0/1, overrides/defaults, invalid probabilities,
stable event-time buckets, cross-process PYTHONHASHSEED independence, fixed v1
seed vectors, content-free results/errors, signed IDs, untouched random state,
separate gate domains and obligation bypass with the draw function forbidden.

A fixed invented population of 5000 events produces 1006 opportunity passes,
2577 send passes and 507 joint passes. The test uses predeclared broad sanity
intervals; these are deterministic mechanics, not deployment frequency, cost,
semantic quality, human preference or real-chat evidence.

## Privacy, observability and rollback

No corpus/provider/archive/OneBot calls, runtime logging, deployment changes or
services are involved. GateDecision contains only enter/p/seed/kind. Future
runtime audit wiring must add only the existing module-minted group hash and
safe counts; do not log the seed payload or raw group/event IDs.

The initial pure-module step changed no runtime/configuration files. The
configuration continuation below now imports the inert module and adds settings,
but no runtime caller invokes either lottery. Removing the P3 module/tests and
only its configuration deltas restores the 40b12d7 behavior. No P3 phase commit has been made: the plan
requires one independent commit for the completed stage, not a false completion
claim for an unused lottery. Preserve the pre-existing unrelated dirty files.

## Remaining work and gates

P3 is incomplete. Outstanding items are runtime health visibility,
content-safe audit/counters, actual ordinary-message admission, disabled parity,
end-to-end tests, full prescribed regression, and the independent stage commit.
The entry/inner-invitation conflict needs the pending user interpretation before
routing changes. See P2 research/p3-route-compatibility.md for exact code seams.

P4 pre-send integration, P5 feedback observations and P6 selected-group human/live
validation remain outstanding. P6 group IDs and human acceptance thresholds are
also unanswered. Do not call this pure module an implemented speech opportunity
or mark the overall improvement document complete.


## Configuration continuation and blocked audit

A subsequent goal continuation verified unchanged HEAD 40b12d7 and the partial
module/tests before adding only the plan's unambiguous configuration keys:
SPEECH_GATE_ENABLED=false, engage/send defaults 0.2/0.5, and empty group maps.
Runtime uses config_utils.parse_bool and parse_group_float_map as prescribed.
The pure configured_probability helper accepts environment strings and rejects
invalid/nonfinite/out-of-range defaults without changing the frozen values.
Invalid group overrides continue to use the effective configured default in the
gate owner. No second parser, runtime probability tuning or route is introduced.
.env.example documents every key and explicitly notes pending routing.

Configuration tests were written first: all 13 failed before the keys/helper
existed (/tmp/qq-hermes-speech-p3-config-red.log). After implementation, the gate,
configuration and P2 loop/runtime/corpus suites total **130 passes in 3.12s**.
Required Python compilation and git diff --check also pass. No full P3 regression
or phase-acceptance claim is made while routing remains incomplete. Configuration
is tested through actual bridge imports with deployment dotenv loading disabled.

Pre-configuration runtime.py/.env.example snapshots are retained under
/tmp/qq-hermes-speech-p3-before. Preserve unrelated watchdog/user modifications
when eventually staging this phase. No P3 commit, service restart, model call,
QQ send or runtime flag activation occurred.

The same explicit P3 interpretation dependency has now persisted across three
consecutive goal turns: the P2 checkpoint question, the pure-gate continuation,
and this configuration continuation. Those turns made concrete independent
progress, but neither the automatic continuation nor elapsed time supplies an
answer. The current phase's independent implementation is now exhausted;
remaining routing/audit/integration must exercise the actual selected behavior.
Do not replace ordinary-message speech with a lottery whose winners are still
rejected, forge invitation fields, or change the old contract without resolving
the documented conflict. P4/P5 must not be introduced as a way around this stage
checkpoint, and P6 still requires explicit group/criteria and human validation.
The root goal is incomplete and is now blocked on that user interpretation.


## Authorized routing implementation

Baseline remains 40b12d7. The sole visible variable is ordinary-message admission
and its mode-local participation rule. Native agent, reply actions, intent and
gate switches must all be active. Off/incomplete dependencies retain legacy
routing, prompts and controls. Commands, group admission, private rejection,
deduplication, archive/learning and existing rate limits retain their owners.

Non-self ordinary messages, name mentions and reply candidates draw once after
normal input preparation. Losers retain context and return silently. Winners
receive a queue-owned _speech_opportunity marker and a distinct trigger that
cannot coalesce into real-@ work. Inbound underscore fields are not authority.
True platform @ bypasses the draw and retains required speech without prescribing
topic, target or stance. The old proactive generator and its switch are unchanged.

answer_agent.run(opportunity=True) requires target-bound intent. Understanding
still reports the original addressee truthfully; the mode does not invent an
invitation. It substitutes the shared invitation policy even when embedded by
the transcript compiler, and uses optional existing skip/body/delivery controls
after understanding and intent. choose_delivery/addressed_to_me retain their
existing semantics. No point ends in silence; a point permits, but does not
require, speech. All stages share P2 rounds, tokens, context and deadline.

Queued optional work rechecks its switches at dequeue, each stage and before
sending. An optional before_send callback runs inside the existing group send
lock after rate-limit waiting, including quote-rejection fallback. It prevents
sending after rollback or source-epoch revocation; failure notices are suppressed
for optional work. No send lottery is wired in P3. Source revocation, group
binding, SSRF and secrets remain under their existing owners.

The new passive audit uses only group_hash, kind, passed (0/1), p and seed. Real
sanitizer tests verify preservation without content/raw identifiers. Admin state
shows enabled/active and pass/silence counts. Shared tests force both public
speech switches off before runtime imports; unrelated watchdog changes remain
outside this phase.

## Routing verification and limitations

Tests preceded routing implementation. The initial route run failed as expected
(/tmp/qq-hermes-p3-red.log). Boundary tests then exposed missing self-echo and
send-wait rollback checks (/tmp/qq-hermes-p3-boundaries-red.log); both were fixed.
235 focused gate/loop/runtime/action/queue tests passed in 16.83 seconds. Four
additional boundary cases brought the opportunity module to 21 passing tests in
3.19 seconds. Full-suite results will be recorded below. Python compilation and
diff whitespace checks pass.

All data is invented; model completions and OneBot sends are mocked. These are
mechanical routing tests, not human point quality, latency or live frequency
measurements. No provider request, service restart or QQ send occurred. P6 still
requires the user's test group(s), human acceptance criteria and actual review.
Rollback: SPEECH_GATE_ENABLED=false, or revert the phase commit while retaining
P2. Existing queued opportunity work is cancelled by switch revalidation.

## Final P3 checkpoint

Full prescribed regression: **5570 passed, exactly 18 frozen failures, 1 skipped**
in 673.57 seconds. Pytest exit status remains 1. Same-run classification reports
zero unexpected failures/errors and matching totals; all Python source hashes
match the start-of-run manifest. Evidence is retained at
/tmp/qq-hermes-speech-p3-full.log, .xml, -result.json and -manifest.json.
Python compilation and git diff --check pass. P3 code is complete, default-off;
P4/P5 and P6 human/live acceptance remain outstanding. The independent commit
owning this record is the P3 implementation checkpoint (`git log -1 --format=%H
-- .trellis/tasks/10-24-humanlike-speech-p3/research/p3-deterministic-gates.md`).

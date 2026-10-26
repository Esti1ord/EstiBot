# B: unified controller and model-selected reading

## Frozen scope and hypothesis

Baseline: A1 commit `66ba638a6fb5b68013e2a16e046474a0df37b2c6`.
The user's next-stage request authorizes B implementation; it does not accept A1.
A1's unscored human comparison and negative development examples remain frozen.
No auxiliary model is introduced. Ordinary groups retain the existing loop.

B tests whether one model session can choose reading, explicit silence, or a
short plan without the mandatory understanding/intent/participation chain.
The single variable is controller orchestration. Existing routes, tools, persona,
admission, delivery resolution and storage remain owners of their contracts.
C's expanded social actions and D's language/fallback experiment are deferred.

## Minimal protocol

`choose_delivery` requires a standalone `turn_plan`: point (1..240 characters),
focus_refs (1..8 registered request-local locators), unresolved (0..4 short items).
The baseline action is speak with existing delivery fields. A plan is not proof
that its claims are true. `skip_reply` alone is explicit optional silence.
True outer platform at requires speech, without a topic or addressee constraint.
Optional name candidates retain the existing invitation/opportunity distinction.

Reads may precede participation. A plan and body require separate model rounds;
the minimum is one round for silence and two for no-read speech. A planned turn
may return to reading once; that invalidates the previous plan and draft.
All stages share the original deadline, rounds, tokens and context budget, plus
one protocol/output repair. No wrap-up round beyond B's configured limit.

Read tools retain their original execution and scope checks. Host observations
distinguish returned text from unavailable calls and explicit host truncation;
returned text may itself report failure or partial coverage, and is never marked
verified. No keyword classifier infers success. No second source store or
read-self-events endpoint is necessary for this stage.

## Isolation, revocation and rollback

Default-off `CONVERSATION_CONTROLLER_ENABLED` additionally requires A1's explicit
single-group enrollment, native answering, delivery actions and an actually
rendered transcript information view. A1 budget fallback retains the legacy
controller too. Immutable host `view_refs` travels through the prompt envelope,
string-compatible carrier, copying and naturalness attachment.
No private/proactive switch is enabled and no former F5 flag is a prerequisite.
Availability is checked around model/tool awaits and under the final send lock.
Deleted or revoked sources cannot be restored by the real-at fallback.
Source text, plan contents and group identifiers stay out of passive diagnostics.
Rollback is the controller switch; A1 and legacy behavior remain independently
available. No deployment or semantic acceptance is implied by structural tests.

## Validation and results

Targeted command:

```bash
./venv/bin/python -m pytest -q tests/test_conversation_controller.py tests/test_conversation_controller_runtime.py tests/test_conversation_view.py tests/test_conversation_view_runtime.py tests/test_answer_agent.py tests/test_speech_intent_agent.py tests/test_reply_actions.py --tb=short
```

Result: **197 passed**. Coverage includes two-round speech, one-round silence,
read-before-decision, post-read replanning, mixed-batch rejection without tool
execution, source membership, duplicate keys, shared repair, serialized context,
deadline and token exhaustion, partial/failed/empty observations, cancellation,
arrival locators, original name gate/opt-out ownership, legacy byte parity,
single send with F5 off, and revocation during model/rate-wait/quote-retry paths.
The existing real-at failure notice remains the baseline; D3 is not implemented.

An initial full verification was intentionally interrupted after review found
that empty tool text was incorrectly treated as context exhaustion. The boundary
was fixed and tested before restarting verification. The interrupted evidence in
`/tmp/qq-hermes-controller-b-full` reports exit 2, 624 passed, 1 skipped and
incomplete totals; it is not counted as a pass.

The subsequent complete run in `/tmp/qq-hermes-controller-b-final` retained exit
1: **5838 passed, 19 failed, 1 skipped**, with matching totals and no errors.
Eighteen failures exactly matched the frozen research inventory. The extra
failure was the legacy fallback carrier test relying on the local deployment's
fallback-enabled default. Reproduced against the clean parent `1015fda` with
`MODEL_FALLBACK_ENABLED=false`, without any B changes; it failed identically.
The test now explicitly uses its existing synthetic route fixture. No runtime
route, frozen-failure label or verification wrapper was changed to hide it.

The expanded targeted command added `tests/test_text_transport_http.py` and ran
with `MODEL_FALLBACK_ENABLED=false`: **227 passed**. The original 197 B and related
checks also passed in a clean export of the staged tree, with imports confirmed
under that export rather than the working repository.

Final verification rerun:

```bash
./venv/bin/python scripts/verify-tests.py --output-dir /tmp/qq-hermes-controller-b-verified
```

Result: **5839 passed, exactly 18 frozen failures, 1 skipped, 0 errors**, matching
totals, **0 unexpected failures**, 646.597 seconds. Pytest exit **1** is
retained, not converted to success. All **592** source fingerprints match the
start of this invocation. The staged export also passed the 30 transport tests
with fallback disabled in the environment. Syntax and whitespace checks pass.
These results remain separate from semantic acceptance.

## Actual-model development comparison

One new set of 24 invented cases across 12 families, two arms; no QQ sends,
real history, runtime persona or external tool reads. Both arms use exactly the
same A1 view, original delivery resolver, fixed invented tool observations and
official configured `deepseek-flash` primary route with reasoning off. Per-request
timeout 20 seconds, maximum 768 output tokens; loop defaults remain 150 seconds,
8 rounds, 24576 output tokens and 100000 context characters. Concurrency is two
case pairs, arm order alternates; there are no transport retries.

The comparison baseline deliberately enables the old mandatory understanding /
intent chain. It is **not** the currently deployed flag combination. This checks
the B design against that chain, not a production performance claim. Independent
model-routing commit `1015fda` appeared during this work; B does not change those
routes. First preflight stopped with zero calls because the former fallback was
disabled. Its evidence remains in `reports/conversation-b-preflight`; both actual
arms then used the enabled official primary. Production settings were untouched.

| Development outcome | Mandatory chain | B controller |
| --- | ---: | ---: |
| Completed cases | 24/24 | 24/24 |
| Speak / explicit silence | 21 / 3 | 21 / 3 |
| Actual model requests | 88 | 47 |
| Simulated read calls | 0 | 2 |
| Output tokens | 17599 | 3687 |
| Mean model rounds | 3.667 | 1.958 |
| Mean end-to-end seconds | 5.807 | 2.486 |
| Truncated requests | 0 | 0 |

Total actual requests: 135. These are development diagnostics only. The shorter
loop is mechanically functional, but fewer calls and identical silence counts do
not prove improved participation, source attribution or naturalness. Only one
candidate case actually used reads; live model evidence does not cover every
transition tested with mocks.

The old chain logged nine invalid/missing-submission events. B used its single
repair in one case after receiving body text mixed with plan submission; that
body was not accepted, and the subsequent standalone plan/body completed.
For the 21 speaking cases, the mean first accepted intent marker was 4.235 seconds
in the old chain and the mean accepted plan marker was 1.508 seconds in B. Those
markers cover different stages (B also resolves delivery), so they are not an
equivalent plan-latency measurement or a quality score.

Assistant inspection found unresolved issues, **not human scores**: the candidate
claimed personal image inspection without a read and added an unsupported image
detail; it also overclaimed archive absence without retrieval and appended
unnecessary uncertainty after separating same-name speakers. The baseline also
had source/coverage and verbosity problems. Preserve all outputs; do not rerun
these cases or weaken gates to turn this into acceptance. B has no semantic pass.

Local ignored artifacts: `reports/conversation-b-development/` contains frozen
fixtures/conditions, exact source snapshots, per-request outputs, aggregate
results, `human-review.json` and a separate blind map. All human fields remain
blank. No 120-case confirmation or natural-traffic window has started.

## Checkpoint and next gate

B candidate implementation is ready for review, with defaults off. No deployment,
service restart, C variable or auxiliary model is part of this phase. Before
visible rollout, review A1/B attribution and evidence-use failures, make any next
variable explicit, and use fresh confirmation material with the frozen semantic
criteria.

Implementation commit: `b6c5d809c8661f12f2f76279ec6e782c13800a3a`. Parent/rollback code point: `1015fda`
(with the pre-existing A1 baseline preserved). Operational rollback is to leave
`CONVERSATION_CONTROLLER_ENABLED=false`; no data migration or service restart
was performed by this phase.

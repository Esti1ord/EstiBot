# Draw tool execution repair — 2026-11-13

## Problem and hypothesis

Production replies promised a requested image without executing any tool. A
separate draw call and ordinary command both produced images successfully, so
this was not a universal image-provider, quota or queue outage. A later request
had draw available but chose an unrelated image inspection and then timed out.
No raw chats, account identifiers or prompts from those interactions are retained
in this document. Private production evidence remains separate from synthetic tests.

The controller repeatedly instructed the model to output prose immediately after
its plan was accepted. Actual operation-tool calls remained technically allowed,
but this handoff omitted the execution step. That is a plausible contributing
instruction conflict, not proof that it is the only cause of every missed call.

## Baseline and changes

Rollback baseline: `c9c2741`. This repair changes model-facing execution guidance
and supplies real current-request admission status. The user explicitly excluded
command parser compatibility: `/draw` parsing is unchanged. Provider routing,
primary/fallback deadlines, quotas, content review and image delivery are unchanged.

- Controller policy, plan description, result handoff, round reminders and
  protocol-repair feedback now distinguish planning, executing an exposed tool,
  and producing prose. No transition/participation rule is removed.
- The draw schema explicitly requires actual invocation to fulfill a request.
- A draw-only instruction explains follow-up requests, the original requester,
  actual receipts and the difference between status questions and new requests.
- Every draw-capable round receives a compact host-generated state. Plans and
  previous conversational claims cannot set it. Only a real executor receipt
  changes it; unconfirmed exceptions or malformed results do not become success.
- The existing controller input budget covers the new reminder. No keyword
  detector, forced dispatch, output rejection, extra model classifier, new queue
  or persistent status service is added.

## Validation

Commands:

```sh
./venv/bin/python -m pytest tests/test_draw_execution_grounding.py tests/test_draw_group_tools.py tests/test_draw_command.py tests/test_draw_quota.py tests/test_draw_review.py tests/test_draw_context.py tests/test_draw_transport_timeouts.py tests/test_conversation_controller.py tests/test_conversation_controller_runtime.py tests/test_controller_protocol_recovery.py tests/test_controller_context_budget.py tests/test_conversation_expression.py tests/test_conversation_social_plan.py tests/test_concise_controller_prompt.py tests/test_reply_actions.py tests/test_answer_agent.py -q
./venv/bin/python -m pytest tests/test_draw_execution_grounding.py tests/test_controller_context_budget.py -q
./venv/bin/python scripts/probe-draw-tool-execution.py --live
./venv/bin/python -m py_compile qq_hermes_bridge/answer_agent.py qq_hermes_bridge/conversation_controller.py qq_hermes_bridge/conversation_plan_repair.py scripts/probe-draw-tool-execution.py
git diff --check
```

- 372 related regression tests passed. After moving the input-budget check to
  cover the added reminder, the 31 grounding/context-budget cases passed again.
- Four synthetic live text-model cases on the configured fallback passed the
  call-count check: direct drawing 1, explicit retry 1, status-only request 0,
  busy response 1. Each case took approximately 5.2–7.8 seconds; zero real images
  were generated and zero QQ messages were sent by the probe.
- The retry case selected the original requested subject rather than the other
  participant's drawing. Busy was not represented as a waiting slot.
- Preserve the probe result at `logs/draw-execution-probe-2026-11-13.json`.
  This is a small smoke with synthetic context and stubbed tools, not a before/after
  reliability comparison or a natural-chat quality pass. Some returned prose was
  stronger than the evidence: admission was called generation, and a missing
  completion record was called not finished. Call-count success does not erase
  these limitations. Later wording cleanup of the availability reminder does not
  constitute a new live measurement.

## Deployment and follow-up

Commit only this repair's files; retain unrelated workspace changes. Wait for
reply, drawing, retained-image, speech and fun jobs to be idle, restart the existing
service, and verify health/QQ connection. No live drawing request is replayed on
users' behalf. Record the actual deployed commit and status under ignored logs.

Observe natural new requests for actual draw execution, correct subject and
truthful progress claims. Do not count a promise as execution or claim that prompt
changes mechanically prevent all false statements. Further retries or changes
should follow observed failures; do not broaden parsing or routing to mask them.
Rollback is a targeted revert of the repair commit and an idle service restart.

# Reply pipeline audit and simplification

## Objective and baseline

The operator requested a project-wide review focused on Esti's reply generation,
with general instructions and fewer unnecessary defensive boundaries. Baseline:
`289e440`. This is a scoped production cleanup, not a controlled model-quality
experiment. Historical research fixtures, scores and negative results are not
rewritten.

The inspected deployment uses the `context` conversation candidate, an eight-round
native agent with a shared 150-second deadline, 8192 output-token budget and
160000-character context ceiling. All admitted groups share functionality.
Ordinary proactive speech and private replies remain disabled.

## Audit by layer

| Layer | Owners inspected | Finding and decision |
| --- | --- | --- |
| Admission and queue | `runtime.should_trigger_direct_reply`, `_process_direct_reply_intent`, `reply_actions`, `text_sending` | Retain real-at obligation, name-address decision, source cancellation, group-local targets and receipt-based duplicate prevention. These decide whether/where an external message is sent. |
| Context compilation | `runtime.build_prompt`, `transcript_prompt.render`, `concise_controller_system`, `conversation_view` | The active compiler replaces the verbose legacy policy prefix. Simplify both policy owners rather than editing a block that the active compiler removes. Keep original source and role material. |
| Attribution and planning | `conversation_controller`, `conversation_social_plan`, `conversation_expression` | Keep one plan boundary for evidence, recipient and participation. Remove the separate one-return-to-reading cap. New reads still invalidate stale plans and use the original request budget. |
| Native tool loop | `answer_agent.run` | Data/action calls with harmless accompanying text previously consumed repair allowance. Accept schema-valid calls and retain their commentary in the private model transcript; return only final prose. Control-tool batches remain separate. |
| Live status instructions | `answer_agent.run` | Budget, send-count, action and draw reminders previously accumulated, retaining outdated states. Inject the current snapshot into each request without appending it to session history. Preserve real tool results. |
| Language | `answer_policy`, `conversation_voice`, `conversation_expression` | Shorten general directness, tone, independent-role and evidence instructions. Remove enumerated situation guidance. No new example, content classifier, mandatory disclaimer or length cutoff. |
| Legacy safeguards | `turn_understanding`, speech intent/consistency paths, compression and naturalness integration in runtime | Understanding is fallback-only; speech intent, consistency repair and compression are inactive in the inspected deployment. Naturalness is configured on but counters were zero; code still retains fallback output-artifact checks. Do not label inactive module deletion as runtime improvement. |
| Final output | `reply_output`, `runtime.deliver_generated`, send/forward helpers | Retain deterministic artifact cleanup, role/quote handling, long-message forwarding, send receipts and deduplication. No new rewriting model or semantic reviewer. |
| External services | Native completion, ordered fallback and existing tool executors | Preserve routes, timeout budgets, permissions, SSRF protection, draw review/quota and group isolation. This cleanup does not change provider behavior. |

## Changes and rationale

### One shared budget, no separate read-return cap

An accepted plan may need more evidence. Previously, after one such return,
the loop hid all data/action tools even when time and rounds remained. Removing
both the schema-hiding condition and controller rejection lets the existing
budget own this limit. Every read invalidates the prior plan, including failed
reads; final expression requires the updated plan. No extra round is added.

### Tool commentary is not an outgoing message

A native history lookup or draw call may include text such as an announcement.
The loop now executes the valid call without treating that text as a protocol
failure. Only the later final body, or an explicit `send_text` operation, is sent.
Invalid arguments, unavailable tools, truncated calls, mixed control batches and
multiple action calls retain their existing checks. An announcement is never a
substitute for a tool receipt.

### Current state replaces stale reminders

`session` holds conversation and native tool pairs; `request_messages` adds the
current round's status. Trace observation and serialized context accounting use
the latter, exactly as sent to the provider. This avoids stale "not called" draw
states coexisting with a successful receipt. Actual earlier results are kept.

### General prompts

Static block sizes, Unicode characters rather than tokens:

| Block | Baseline | Updated |
| --- | ---: | ---: |
| Active conversation policy | 747 | 396 |
| Legacy native evidence policy | 1221 | 239 |
| Default generation rules | 572 | 241 |
| Independent-role generation rules | 501 | 213 |

These blocks belong to different paths and must not be summed as per-request
savings. Role files, source records and tool schemas are unchanged. Core speech
guidance remains natural, brief peer conversation addressing the current message.

## Validation and limitations

Invented fixtures and mocked model/send I/O cover repeated reads/replans, valid
tool commentary, draw receipts/execution count, latest-only reminders, context
budgets, source revocation, real-at/name semantics, role preservation, fallback
generation and final delivery. No synthetic messages were sent to QQ.

The initial focused run passed 324 tests. A broader run found eight test cases
still asserting the removed professional-consultation phrase. Their assertion
now checks transport of the shared minimal expression requirement; role and
delivery checks remain intact. Final consolidated result is recorded below.

Final consolidated run: **525 passed in 44.27 seconds**. `git diff --check`
passed. Reproduction:

```bash
LD_PRELOAD=/home/roxy/qq-hermes/deploy/sqlite/.runtime/libsqlite3.so.0 \
venv/bin/python -m pytest -q --tb=short \
  tests/test_answer_agent.py tests/test_answer_agent_budget_recovery.py \
  tests/test_reply_output.py tests/test_reply_compression.py \
  tests/test_long_reply_forward.py tests/test_address_semantics.py \
  tests/test_group_role_prompts.py tests/test_transcript_prompt.py \
  tests/test_response_discipline.py tests/test_concise_controller_prompt.py \
  tests/test_role_policy_selection.py tests/test_expression_rule_retirement.py \
  tests/test_official_cache_optimization.py tests/test_conversation_controller.py \
  tests/test_conversation_social_plan.py tests/test_draw_execution_grounding.py \
  tests/test_conversation_voice.py tests/test_conversation_controller_runtime.py \
  tests/test_conversation_candidate_runtime.py tests/test_conversation_expression.py \
  tests/test_controller_protocol_recovery.py tests/test_controller_context_budget.py \
  tests/test_draw_group_tools.py tests/test_text_sending.py
```

These tests establish mechanics, not naturalness or comprehension quality.
The whole repository suite was not rerun; an earlier documented full run already
contained unrelated/frozen-research failures. Follow-up should examine real
tool completion, reply failures and conversational brevity without introducing
new scenario-specific prompts in response to a single example.

## Privacy, deployment and rollback

No chat content, private identifiers, prompts from real traffic, endpoints or
credentials are stored here. Group scopes, revocation, permissions and existing
spending bounds remain unchanged. No new persistent state, configuration switch,
provider call or proactive capability is added.

Commit only the scoped implementation, tests and spec/report files. Restart the
existing service when all reply/media workers are idle, then verify connection
and fresh-invocation errors. Roll back this scoped commit with a revert and idle
restart; no schema or data migration is needed. Do not reset unrelated local work.

Deployment completed on 2026-11-21 from implementation commit `bec1c5f`.
The existing service was restarted only after all reply and media workers were
idle. Post-restart admin state reported `running`, connected/confirmed-online,
a fresh heartbeat, zero pending calls and zero event errors. The new systemd
invocation contained zero ERROR, CRITICAL or Traceback records at the check.
Candidate stage remained `context`. No provider routes or group switches changed.

# Explicit addressing before optional speech (2026-10-15)

## Goal and evidence

Prevent optional name/quote candidates from joining exchanges addressed to
another participant. A reviewed live trace showed a third-person reference to
the bot while replying to another member. The model selected a quote using
`choose_delivery`, which implicitly confirmed participation under the previous
protocol. It was not misclassified as a mandatory real platform @.

No raw conversation, identifiers or credentials are retained in this record.

## Baseline and single behavior change

Baseline: every valid delivery selection counted as a participation decision.
Treatment: when optional participation is pending, `choose_delivery` requires
the strict boolean `addressed_to_me`. True permits speech and delivery selection;
false alone selects silence. Existing standalone `skip_reply` also selects
silence. A quotation/mention alone never confirms participation. The legacy
completion format cannot bypass this decision.

The same answering model interprets author, actual mentions, quotes and context.
There is no keyword veto, separate classifier, extra mandatory model pass or
waiting state. Actual outer @ remains mandatory, including an empty message.

## Implementation

- `reply_actions.py`: pending-only boolean schema and validation; explicit
  current-author/mentioned-person/quoted-author handles and @all metadata.
  Resolve bare quoted IDs through existing recent messages. Same-name accounts
  stay distinct; nested forwarded mentions do not become live invitations.
- `answer_agent.py`: gate body and retrieval on the explicit decision, preserve
  selected delivery across later provider failures, repair missing decisions
  within existing limits, emit the model's boolean decision to local traces.
- `runtime.py`: pre-decision provider or candidate-pipeline failures do not post
  unsolicited error messages. They remain failures rather than successful
  model-selected silence. Ordinary post-selection provider failures retain the
  established path.
- `transcript_prompt.py`: conditional task wording instead of unconditional
  reply instructions. Administrator persona files are unchanged.
- Dashboard: label the addressing decision and show its boolean value.

## Verification

```
venv/bin/python -m pytest tests/test_name_participation.py tests/test_reply_actions.py tests/test_required_at_reply.py tests/test_reply_mechanism.py tests/test_name_trigger_boundaries.py -q
# 158 passed
venv/bin/python -m pytest tests/test_answer_agent.py tests/test_answer_agent_budget_recovery.py tests/test_reply_trace.py tests/test_admin_routes.py tests/test_transcript_prompt.py tests/test_group_role_prompts.py tests/test_role_policy_selection.py tests/test_handlers_module.py tests/test_direct_reply_inflight.py -q
# 212 passed
git diff --check
venv/bin/python -m py_compile qq_hermes_bridge/reply_actions.py qq_hermes_bridge/answer_agent.py qq_hermes_bridge/runtime.py qq_hermes_bridge/transcript_prompt.py tests/test_name_participation.py tests/test_reply_actions.py
```

Invented fixtures cover all four prompt compilers through the actual
generation/send/history boundary, delivery-only choices, non-boolean choices,
false mixed with body/retrieval, legacy bypass, missing decisions, provider and
pipeline failures, real @, stable selections and account-attributed metadata.

Three bounded synthetic no-send calls through the currently configured free
proxy model produced: third-person exchange -> silence (1 request); explicit
direct greeting -> response (3 requests); real @ -> response (1 request).
These are small smoke checks, not an accuracy estimate. The greeting shows
protocol repair can still add latency despite no mandatory extra request.
No private history was used and no QQ message or research tool was executed.

## Boundaries and rollback

Existing group separation, deletion, credentials, deadlines, token budgets,
duplicate handling and inactive proactive/private routes remain in force.
No model, persona, NapCat or proxy changes are part of this fix. Deployment
restarts only the bridge after verifying no active or queued replies.

Deployed at 2026-10-15 19:40 CST after an empty-queue check. Health returned
success and the reverse connection confirmed QQ online with a fresh heartbeat.
NapCat and the proxy retained their previous start times.

Changes are uncommitted in an already dirty workspace; no standalone commit
exists. Rollback must reverse only the pending boolean gate, added addressing
metadata/trace display, conditional prompt tail and unresolved-candidate failure
handling described here, preserving unrelated changes. Disabling the reply-action
feature is not an equivalent rollback because it bypasses model silence.

## Limits and follow-up

An explicit boolean prevents delivery-only implicit participation, not incorrect
semantic judgments expressed as true. Observe genuine optional-candidate traces
and distinguish incorrect model intent from malformed output before changing
further variables. Do not claim universal absence of unsolicited replies from
these tests. A remaining question is how reliably the configured model produces
the boolean and body in one response; existing bounded repairs remain active.

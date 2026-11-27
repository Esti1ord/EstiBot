# Input optimization rollout — 2026-10-17

The user approved implementing the preceding review in order. Five independent
records describe each change and its baseline, validation and rollback:

1. [Configured-route editor](input-01-relay-editor.md)
2. [Compact delivery directory](input-02-compact-delivery.md)
3. [Shared rule owners](input-03-rule-owners.md)
4. [Current-turn supporting data](input-04-current-support.md)
5. [Expandable current evidence](input-05-current-evidence.md)

## Fixed synthetic comparison

Same invented 90-turn, 13-account fixture, identical original conversation,
persona and target set; source snapshots provide the pre-change implementations.
The private snapshot includes `measure-inputs.py` to reproduce the comparison.
No model request is made by the measurement.

| Content characters | Before | After |
| --- | ---: | ---: |
| Delivery directory | 8,125 | 3,261 |
| Default system | 6,511 | 4,477 |
| Custom-role system | 5,677 | 4,289 |
| Default full message content | 20,590 | 13,695 |
| Custom full message content | 20,107 | 13,951 |

The directory shrinks 59.9%; default full content shrinks 33.5%, and custom
full content shrinks 30.6%. These exclude tool-schema serialization and are
synthetic character counts, not live token, caching, latency or currency results.
Tool lookup metadata grows slightly to advertise local current-result expansion.

## Provider checks

The free upstream returned errors during editor probes. Its gateway was degraded
and logs showed upstream 403 and no healthy session; one diagnostic attempt
received 502. The original draft was preserved. This is an external availability
limitation, not a passed live free-editor check. No proxy restart or forced paid
primary switch occurred. The configured official Flash editor succeeded in
1.11 seconds, preserving the required numeric condition. Model generation stays
free-primary with official Flash fallback. Native fallback answers reuse their
successful backup for the editor in one request.

## Deployment verification

Final regression: **645 passed in 33.94 seconds**. Python compilation and
selected-file whitespace checks passed. Restarted only `qq-bot.service` after
confirming zero pending/in-flight replies and no active nightly organization.
Application health succeeded; fresh QQ heartbeat confirms connected/online with
zero event errors. The live process retains free primary and official Flash
backup, native fallback support and an active model-owned editor (eight-second
editor timeout, no character cap). Configuration readiness is distinct from the
free upstream failure observed above.

Reproduction suite:

```bash
venv/bin/python -m pytest -q \
  tests/test_input_optimization.py tests/test_reply_actions.py \
  tests/test_required_at_reply.py tests/test_name_participation.py \
  tests/test_role_policy_selection.py tests/test_reply_compression.py \
  tests/test_conversation_voice.py tests/test_transcript_prompt.py \
  tests/test_contextual_tone.py tests/test_short_followup.py \
  tests/test_group_role_prompts.py tests/test_plain_text_replies.py \
  tests/test_quota_optimization.py tests/test_answer_agent.py \
  tests/test_answer_agent_budget_recovery.py tests/test_public_evidence_followup.py \
  tests/test_search_answer_provenance.py tests/test_shared_messages_runtime.py \
  tests/test_shared_message_improvements.py tests/test_open_vision_all_groups.py \
  tests/test_vision_review.py tests/test_api_status.py \
  tests/test_account_identity.py tests/test_speaker_identity_runtime.py \
  tests/test_reply_mechanism.py tests/test_prompt_service_module.py \
  tests/test_prompt_envelope_module.py tests/test_social_prompt_compiler.py \
  tests/test_text_transport_http.py tests/test_text_thinking_override.py \
  tests/test_search_autonomous.py tests/test_model_usage.py
```
 No persona or persistent
archive/schema edits are part of this rollout. Production reply quality, cache
coverage, editor success and additional local expansion rounds require real
traffic observation after deployment.

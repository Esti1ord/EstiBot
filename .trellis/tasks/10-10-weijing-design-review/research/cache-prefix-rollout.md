# Cache-prefix rollout — 2026-10-18

The user approved continuing the preceding WeiJing cache review. Three focused
records describe the independently tested mechanisms and their limits:

1. [Stable delivery tools](cache-01-fixed-tools.md)
2. [Stable editor task/voice prefix](cache-02-editor-prefix.md)
3. [History, asynchronous summaries and transport budget](cache-03-history-prefix.md)

## Final behavior

Delivery schemas no longer change when catalog candidates change. Valid target
membership is still checked locally against the original group snapshot; actual
mentions remain mandatory and optional triggers retain explicit model choice.
Editor fields put fixed task/role before this turn's text, with the same request
and failure semantics. The rolling older-summary aggregate follows history, so
its asynchronous completion does not break the already rendered history prefix.
Same-answer notes share a transport message where their roles permit it; ordinary
assistant bodies and separate human turns keep their roles. Budget eviction uses
the existing compaction block setting and counts actual messages with two native
directory slots reserved. Raw-window size, archives, persona files and routes are
unchanged. This adds no model pass, prewarming traffic, keepalive or waiting for
summary completion.

The summary implementation deliberately uses suffix placement instead of a
second versioned summary cache: it achieves prefix stability without a new
deletion/persistence owner. Current task, quotes and the final intent reminder
remain after that explicitly older, unconfirmed background.

## Validation

Final related regression: **675 passed in 35.33 seconds**. Compilation of the
four production modules and both touched test files passed; selected tracked-file
whitespace checks passed. Expanded coverage found an older focus test expecting
the question as literal last text and an always-present empty image directory.
Those assertions conflicted with already deployed required-mention reminders and
empty-directory omission. The corrected compatibility test checks exactly one
required reminder, current question in the last user message, real support data
before it, and no invented empty image directory. No production participation
rule was changed to satisfy that test.

Reproduction command:

```bash
venv/bin/python -m pytest -q \
  tests/test_cache_prefix_optimization.py tests/test_input_optimization.py \
  tests/test_reply_actions.py tests/test_required_at_reply.py \
  tests/test_name_participation.py tests/test_role_policy_selection.py \
  tests/test_reply_compression.py tests/test_conversation_voice.py \
  tests/test_transcript_prompt.py tests/test_contextual_tone.py \
  tests/test_short_followup.py tests/test_group_role_prompts.py \
  tests/test_plain_text_replies.py tests/test_quota_optimization.py \
  tests/test_answer_agent.py tests/test_answer_agent_budget_recovery.py \
  tests/test_public_evidence_followup.py tests/test_search_answer_provenance.py \
  tests/test_shared_messages_runtime.py tests/test_shared_message_improvements.py \
  tests/test_open_vision_all_groups.py tests/test_vision_review.py \
  tests/test_api_status.py tests/test_account_identity.py \
  tests/test_speaker_identity_runtime.py tests/test_reply_mechanism.py \
  tests/test_prompt_service_module.py tests/test_prompt_envelope_module.py \
  tests/test_social_prompt_compiler.py tests/test_text_transport_http.py \
  tests/test_text_thinking_override.py tests/test_search_autonomous.py \
  tests/test_model_usage.py tests/test_context_summarization.py \
  tests/test_reply_focus.py
```

The invented source-snapshot comparison script and results live beside entry
copies in `backups/cache-prefix-20261018-122716/`. The three phase documents
report character-level results; no paid model benchmark or synthetic QQ message
was sent. Changes were deployed together, so later aggregate usage cannot
isolate each mechanism's causal effect.

## Deployment and rollback

Restarted only `qq-bot.service` at **12:36:12 Asia/Shanghai**, after the admin
snapshot showed zero queued, active, direct/proactive in-flight replies and no
active nightly organization. Health passed; fresh QQ heartbeat confirmed
connected/online, no stale heartbeat and zero event errors. Editing remains
active with its existing eight-second deadline. Free primary remains configured;
recent ledger status still reports it unavailable while official Flash backup
is available. Deployment did not attempt to repair that separate upstream issue.

No database migration or commit was created. The private phase-entry manifest
lists source/spec/test copies; restore only this phase's blocks, preserving later
edits, and restart the bot at idle. No environment restoration is required.

## Observation gate

Use real same-route/purpose provider usage: cache-report coverage, uncached input
per request and per delivered answer, total input, calls/rounds, editorial success,
latency and reconstructed costs. More original turns fit in the same message
bound, so input can grow in previously clipped cases; higher hit ratio alone is
not evidence of net saving. Inspect follow-up grounding and invalid target
recovery as well. No actual cache-rate or monetary gain is claimed at deployment.

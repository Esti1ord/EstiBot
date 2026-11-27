# Base rules and group-role composition — 2026-10-14

## Goal and authorized scope

The user approved preparing prompt structure and composition before defining
concrete characters. Hypothesis: role definition must control identity, behavior
and cognition across generation and editing, rather than acting only as a weak
style preference. This is an explicitly requested role configuration change, not
a new frozen participation/language Shadow experiment. No concrete character is
invented and the existing user-edited base persona remains unchanged.

The baseline has a complete base/group file bundle but the active transcript
compiler puts the group part in an optional user-role preference, clips at 1000
characters and may evict it. Editing also clips preferences, and non-transcript
paths previously omit the administrator snapshot. Normal-chat loading filters
lines containing search-related words. Answering defaults encourage professional
problem solving without a character knowledge model.

## Implementation and decisions

- Added pure `persona_prompt.py` with shared bundle markers, repr-hidden parts,
  parser and merge/cognition policy. Existing file paths and bundle markers remain
  compatible. Missing group configuration uses base defaults.
- Base config owns common reply behavior; equivalent group character properties
  take precedence for identity, world, personality, expression, experience and
  cognition. Platform-account grounding, evidence provenance, current-task and
  tool protocol retain their responsibilities. Tool availability remains uniform.
- Administrator bundles are full required configuration in transcript, social,
  envelope and legacy compilers. Structured compilers use trusted system content;
  transcript combines adjacent system entries into one initial system message.
  Retained roles are not limited by the old 1000-character preference cap.
- Existing input budgets reduce optional context/history. Impossible required
  configuration raises a fixed content-free error before provider dispatch,
  rather than silently amputating the role. Unbundled legacy DTO fixtures retain
  historic section-budget behavior.
- All direct renderers carry the complete immutable role into the existing
  editor, with and without the naturalness guard. Mid-turn file changes affect
  the next answer. The compatibility field `group_preferences` now contains the
  full character. Editor instructions retain unfamiliarity, learning and source
  attribution; answer policy no longer requires universal expertise.
- Removed search-keyword filtering from normal persona loading. Tools, speech
  routing, actual @ requirements, models, endpoint selection, accounting and
  stored history are unchanged. Preset fictional biography is distinguished from
  real history in prompts; no new memory writer or extraction behavior is added.
- Added administrator docs and an unfilled role template; no group file is
  overwritten. Existing expression-only template links to the full template.

## Validation

`tests/test_group_role_prompts.py` uses invented configuration and replies. It
covers complete roles longer than 1000 characters, four compilers, budget failure,
group isolation/missing configuration, search attitudes, immutable editor
snapshots, guard enabled/disabled, bare @ and native generate/edit/send counts.
Mocked success shows transport/instruction wiring, not natural model quality.
Existing voice and compiler fixtures now assert full system-owned roles instead
of preference eviction. Reply-edit fixtures use synthetic administrator settings.

Regression commands:

```bash
venv/bin/python -m pytest -q tests/test_group_role_prompts.py tests/test_conversation_voice.py tests/test_transcript_prompt.py tests/test_persona_and_commands.py tests/test_prompt_service_module.py tests/test_social_prompt_compiler.py tests/test_prompt_envelope_module.py tests/test_contextual_tone.py tests/test_required_at_reply.py tests/test_reply_focus.py tests/test_reply_compression.py tests/test_answer_agent.py tests/test_account_identity.py tests/test_plain_text_replies.py tests/test_admin_routes.py tests/test_reply_trace.py tests/test_model_usage.py tests/test_deepseek_text_policy.py tests/test_reply_actions.py tests/test_reply_mechanism.py --tb=short
venv/bin/python -m pytest -q tests/test_generation_service_module.py tests/test_model_client_module.py tests/test_speaker_identity_runtime.py tests/test_prompt_rollout_runtime.py tests/test_boot_deployment.py --tb=short
venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py qq_hermes_bridge/search/*.py qq_hermes_bridge/search/providers/*.py
git diff --check
```

Results: **410 + 87 = 497 passed**; compilation and diff hygiene passed. The
whole suite is not rerun: earlier accounting work already documented unrelated
frozen/history fixture failures. No provider call or real chat was used in tests.

Deployment: after observing an empty queue and no in-flight replies, restarted
`qq-bot.service` once. Health and authenticated admin reads recovered; reverse
WebSocket was connected with QQ online. `./check-status.sh finalcheck` returned
**OK=4, WARN=0, FAIL=0**. The ledger held 736 requests before restart and 737 after
readiness (ongoing natural traffic), with zero accounting observation errors. The
ledger was not reset and readiness made no model probe or chat send.

## Boundaries, accounting and rollback

No classifier, additional model request, fine-tuning, MoE control, topic keyword
veto, group permission or output-length quota is introduced. Existing spending,
input/output token and time bounds remain. The new role wording changes model
inputs as authorized; deferred input-cost optimization remains paused, and the
natural usage ledger is never reset. Cost comparisons spanning this deployment
must account for the prompt-composition change.

No raw private persona/chat/IDs, prompts, tool evidence or credentials appear in
this record. Existing diagnostics expose structural counts only. Shared workspace
is dirty with earlier user/work changes; no broad staging/reset/commit is done.
Rollback removes this phase's parser/merge and snapshot changes from the listed
prompt owners and restarts the bridge, preserving user files, group data and the
usage ledger. No exact phase commit exists in this shared uncommitted workspace.

Next checkpoint: the user defines concrete base/group prompts, then assess natural
unfamiliar-domain replies, multi-turn learning, retrieved facts and role-overwrite
attempts. Prompt control does not erase base-model knowledge, so consistent role
behavior cannot be claimed from synthetic regression tests alone.

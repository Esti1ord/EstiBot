# Quota rollout verification — 2026-10-17

Deployment: bridge-only restart at 00:31:11 Asia/Shanghai, after all reply queues,
direct/proactive in-flight counters and nightly active work were empty. NapCat
and the proxy were not restarted. Bridge health returned HTTP 200; reverse
WebSocket connected, online confirmed with fresh heartbeat and zero event errors.
API monitor confirms primary Pro and auxiliary Flash configured/ready. A later
natural production call marked the auxiliary route available (one observed call).
Process
configuration confirms 3000 ms extraction wait, history target 90 and batch 10.
No paid synthetic chat was sent to a QQ group.

Final regression: **612 passed in 32.99 seconds**. Command:

```sh
venv/bin/python -m pytest tests/test_quota_optimization.py tests/test_memory_organization.py tests/test_memory_organization_runtime.py tests/test_memory_assertions.py tests/test_config_utils_module.py tests/test_transcript_prompt.py tests/test_public_evidence_followup.py tests/test_reply_actions.py tests/test_answer_agent.py tests/test_answer_agent_budget_recovery.py tests/test_required_at_reply.py tests/test_short_followup.py tests/test_name_participation.py tests/test_name_trigger_boundaries.py tests/test_role_policy_selection.py tests/test_group_role_prompts.py tests/test_background_facts.py tests/test_chat_archive.py tests/test_history_query.py tests/test_history_runtime.py tests/test_episode_originals.py tests/test_shared_messages.py tests/test_shared_messages_runtime.py tests/test_vision_review.py tests/test_admin_routes.py tests/test_api_status.py tests/test_model_usage.py tests/test_answer_context_capacity.py tests/test_context_summarization.py tests/test_text_transport_http.py tests/test_deepseek_text_policy.py tests/test_text_thinking_override.py -q
venv/bin/python -m compileall -q qq_hermes_bridge
git diff --check
```

Compile and whitespace checks passed. Earlier context tests contained stale
plain-text history assertions and a pre-role-composition persona-order label;
updated assertions follow the current JSON attribution/excerpt protocol and
administrator configuration order, preserving deletion and budget checks.

Full suite was not run. No source-control commit was made because the task began
with substantial unrelated user changes. The ignored local rollback directory
contains task-entry production module copies, original environment and content-
free pre-rollout usage snapshot; reconstructed baseline copies for the two
additional DTO/agent owners also compile. Synthetic measurement/smoke scripts
and numeric measurements are retained there. Do not publish the environment or
private runtime snapshots. Roll back the modules together, preserve chat data,
and restart only the bridge after another empty-queue check.

The next natural nightly run has not yet occurred. Existing daily budget
exhaustion was preserved rather than reset for this deployment. Flash's monitor
can show unknown until a ledger-observed production call: synthetic smoke calls
intentionally bypassed usage persistence. Actual cache hits, billed amounts,
memory quality and latency need comparable post-rollout traffic. This checkpoint
does not claim a measured monetary saving or full Flash/Pro quality parity.

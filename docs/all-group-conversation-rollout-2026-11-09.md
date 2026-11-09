# All-group conversation rollout — 2026-11-09

## Scope and decision

The user approved promoting the tested reply loop to all groups. Reuse the same
information view, context-stage controller, model routing and optional model-owned
subagent. No new model or prompt policy is introduced. The expected benefit is
consistent attribution/planning in every group; this rollout does not claim new
human quality measurements.

## Implementation

- `CONVERSATION_VIEW_ALL_GROUPS=true` enrolls valid group events, including newly
  discovered groups; false restores the original single-test-group setting.
- `SUBAGENT_ALL_GROUPS=true` exposes the existing bounded worker in each group.
  The answering model still chooses whether to use it.
- Both master switches and native prerequisites remain authoritative.
- Clear the obsolete speech experiment group list; the existing speech intent,
  lottery and proactive master switches stay disabled.
- Persona and memory owners remain keyed by the original group ID. Nothing is
  copied from the test group, and private messages remain excluded.
- Voice greeting exclusion follows the information-view scope. Explicit voice
  commands and tools keep their existing per-group queues.
- Admin reports all-group enrollment and known-group counts; eligibility does
  not guarantee that a dense request avoided existing view-budget fallback.

## Validation and operations

Synthetic tests cover enrollment, rollback, invalid/private inputs, independent
personas/history, two controller runs and group-correct mocked sending. Existing
controller, candidate, subagent, speech, voice and admission regressions are run.
No paid provider probe or unsolicited QQ message is required.

Deployment waits for reply, image and voice work and retained images to clear,
then restarts the bridge. Existing unrelated working-tree edits are preserved.
Local deployment evidence records health and aggregate enrollment only.

Rollback: set `CONVERSATION_VIEW_ALL_GROUPS=false`, `SUBAGENT_ALL_GROUPS=false`,
restore the original speech experiment list from the private backup, and restart
at an idle boundary. Original single-group values remain configured. No data
migration or deletion is involved.

## Verification result

392 tests passed in 49.31 seconds. Command:

```sh
python3 -m pytest -q tests/test_all_group_conversation.py tests/test_conversation_view*.py tests/test_conversation_controller*.py tests/test_conversation_candidate_runtime.py tests/test_controller_context_budget.py tests/test_answer_flow_status.py tests/test_subagent*.py tests/test_speech_scope.py tests/test_speech_name_mention.py tests/test_all_group_admission.py tests/test_persona_service.py tests/test_voice_group_greeting.py tests/test_speak_tool.py tests/test_admin_routes.py
```

`compileall` and `git diff --check` passed. The initial new test run exposed two
fixture errors (a guessed identifier ceiling and an obsolete pre-context plan);
fixtures now use the production boundary and current context-stage plan format.
Baseline/rollback code commit: `948bd13`. Deployment commit and post-restart
health are recorded in `logs/all-group-conversation-deployment-2026-11-09.json`.

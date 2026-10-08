# Answer quality rollout

2026-10-09. The user authorized completing all diagnosed answer-quality
improvements without further intermediate approval. All four phases are now
implemented and active in the direct group-answer path. No Trellis skills/task
ceremony was introduced. No QQ test message or private-history replay was used.

## Result and checkpoints

- `4a1c3e2`: preserve direct detail, lists and paragraphs through the style guard.
- `29a6abf`: separate answer characters from output tokens and reasoning effort.
- `658a58d`: retain one answering conversation across web, memory and vision tools.
- `cbd90f4`: record the already-deployed owners needed by those tools; this is a
  dependency checkpoint, not a new behavioral experiment.
- `35b399b`: retain full questions, longer recent context and page/history evidence,
  with local page lookup, continuation and honest omission information.

The model chooses tools and completion in the enabled native path. Public searches
use a separate public-only projection; recalled history and image observations do
not enter that projection. Memory consent/group/deletion boundaries and image
ownership remain. Private messages and proactive speech remain disabled.

## Active settings

Only these quality settings were changed in the private environment file. All
other parsed settings were compared before/after and verified unchanged, including
model routes, credentials, group permissions, memory switches and OCR settings.

| Setting | Active value |
| --- | --- |
| `DIRECT_MAX_OUTPUT_CHARS` | `3000` |
| `DIRECT_MAX_OUTPUT_TOKENS` | `8192` |
| `DIRECT_REASONING_EFFORT` | `low` |
| `DIRECT_ANSWER_AGENT_ENABLED` | `true` |
| `DIRECT_AGENT_TIMEOUT_SECONDS` | `150` |
| `DIRECT_AGENT_MAX_ROUNDS` | `8` |
| `MAX_PROMPT_CHARS` | `12000` |
| `DIRECT_PROMPT_TOTAL_BUDGET_CHARS` | `48000` |
| `CONTEXT_MAX_MESSAGES` | `90` |
| `CONTEXT_MAX_CHARS_PER_MESSAGE` | `4000` |
| `WEB_SEARCH_PAGE_FETCH_MAX_EXCERPT_CHARS` | `8000` |

The agent still has a 24-dispatch bound and a 24576-completion-token session bound.
The existing per-model-request timeout remains 30 seconds. Increased context and
multi-turn tools can increase cost and delay; the public completion below measured
22.03 seconds for one complex question, not a general latency distribution. Old
already-clipped context cannot be reconstructed by increasing capacity.

## Validation and activation

The final relevant 29-module matrix passed **554 tests in 36.27 seconds**. It covers
direct/model/config, transcript/context/prompt/envelope, page/search, memory/vision,
transport/output and proactive behavior. Source whitespace checks excluding stored
patch files pass; patch context lines intentionally contain their diff prefix.
The exact phase-4 patch passes reverse-apply checking. An isolated export of the
committed package compiled and imported the new tool/transport owners successfully.

Core reproduction commands from the workspace (synthetic fixtures; no QQ sends):

```bash
./venv/bin/python -m pytest -q tests/test_answer_agent.py tests/test_answer_context_capacity.py tests/test_direct_answer_budget.py
git diff --check -- . ':!docs/*.patch'
git apply --reverse --check docs/answer-quality-phase4-rollback.patch
```

Configured-provider checks used invented/public questions only: phase-2 math
returned the correct equation/equilibrium/stability; phase-3 tool continuation
returned the correct calculation. The final public documentation question used
four rounds/four tools, 2843 output tokens and 2358 answer characters in 22.03 s,
covering all requested topic slots. Four key example behaviors were independently
checked with local Python. The earlier 1200-character-page run that missed slots
is retained as negative evidence. These checks establish compatibility and sample
completeness, not a controlled real-traffic accuracy comparison.

The whole repository is not claimed green. The exploratory full run reported
4110 passed, 43 failed, one skipped and overlapped late edits. Fresh related tests
are green. Eleven other environment/HTTP-WS/old architecture failures reproduced
in the phase-1 working baseline; 18 unchanged frozen-study checks still fail on
old assumptions or missing artifacts. Archived gates/evidence were not rewritten.

Before reload the reply queue and direct/proactive workers were empty. Only the
bridge service was restarted. Its existing post-start NapCat restart hook was
temporarily cleared by an exclusive runtime drop-in, then restored and verified.
Aggregate post-reload checks confirmed:

- service active and health OK;
- reverse OneBot connection restored;
- native agent enabled with the specified rounds, timeout and answer budgets;
- question/history settings active;
- NapCat start time unchanged;
- temporary drop-in removed and original hook restored;
- all non-target private settings unchanged;
- private messages/proactive speech disabled.

The content-safe report and mode-0600 pre-deployment environment snapshot are kept
in `/tmp/qq-hermes-answer-quality-deployment/`. They are operational artifacts,
not committed private content; temporary storage is not a durable secret backup.

## Rollback and remaining observation

Set `DIRECT_ANSWER_AGENT_ENABLED=false` to restore the independent planners. To
undo authored code changes, check and reverse the phase-4 working-tree patch,
then phase-3 integration patch, then phase-2 patch. Do not reset/revert whole
runtime files: unrelated pre-existing work remains in the workspace. Leave the
prerequisite checkpoint in place. Phase 1 has its separate rollback record.

Environment rollback restores only the eleven listed keys from the protected
snapshot, including removing keys absent before deployment; preserve all subsequent
non-target edits. Reload the bridge with the same temporary hook suppression and
health/connection checks. Never print the snapshot or restore the whole environment
indiscriminately. No persisted history is deleted or replayed by this rollout.

All identified implementation phases are complete. Subsequent natural interactions
are needed to evaluate real answer accuracy, completeness, cost and latency. Any
further tuning should address observed failures with a separate reproducible record
and consent-respecting validation rather than changing frozen research results.

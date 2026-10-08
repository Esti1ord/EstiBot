# Answer quality phase 2: direct answer and reasoning budgets

2026-10-09. Hypothesis: the 450-character derived budget (465 tokens) and disabled
thinking prevent complete multi-step answers. Phase 1 output preservation is fixed.
This phase separates direct-answer output characters (3000 default, 12000 ceiling)
from tokens (8192 default, 1024–16384), including direct fallback/retry calls.
`DIRECT_REASONING_EFFORT=low` enables low thinking only for exact official DeepSeek
Flash/V4 Pro routes with at least 4096 tokens. Other endpoints and models receive
no DeepSeek-specific options. Background work retains disabled/old small budgets.
Reasoning content is never a visible answer. Existing provider deadlines remain.

Validation: 52 focused tests passed (direct budget, model client, DeepSeek policy,
configuration, direct preservation). One invented water-tank math request to the
configured provider succeeded in 8.42 seconds and returned 1335 characters with
the equation, correct 0.25 m equilibrium and stability explanation. This establishes
request compatibility and synthetic completeness, not measured real-traffic accuracy.
No private archive replay or group message was sent. Deployment follows later phases.

Rollback: reverse `docs/answer-quality-phase2-rollback.patch` after a dry-run check.
The patch records only this phase's working-tree delta, preserving unrelated edits.
Set `DIRECT_MAX_OUTPUT_CHARS=0`, `DIRECT_MAX_OUTPUT_TOKENS=1024`, and
`DIRECT_REASONING_EFFORT=off` for configuration rollback. Commit is recorded in git.
Next: a bounded native answering conversation with actual tool observations.

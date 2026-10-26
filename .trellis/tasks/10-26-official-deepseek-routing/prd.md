# Official DeepSeek routing

## Goal

Retire the unstable OpenCode free model from this deployment and use the existing
official DeepSeek API for model work, as explicitly requested by the user.

## Requirements

- Promote the already configured official `deepseek-flash` text route to primary.
- Direct answers, tools, editing, summaries and background memory inherit the
  official destination; audit environment and per-group/direct overrides.
- Disable redundant text fallback to the identical Flash route.
- Remove the unused OpenCode credential from the bot environment and disable/stop
  its local user service after the official route passes bounded synthetic checks.
- The user explicitly clarified that image review must retain the existing GPT
  model. Ordinary vision continues using official DeepSeek. Preserve both routes.
- Preserve private/proactive and speech-experiment switches, group boundaries,
  deletion behavior, prompts and request budgets.
- Keep credentials out of output; retain a private routing-only rollback snapshot.
- Update current operator documentation and configuration examples without
  rewriting historical trial evidence or unrelated working changes.

## Acceptance criteria

- Resolved text routes and the restarted process use official DeepSeek.
- Plain completion and native tool/continuation checks pass using invented inputs.
- Relevant existing transport, configuration and background routing tests pass.
- Application health and OneBot connection recover; OpenCode is inactive/disabled.
- Record actual verification results and limitations in standalone research notes.

## Decision

Reuse current configuration owners and the known official Flash model. This is
an operational provider switch, not a new participation or factuality experiment.
No runtime refactor, provider ban, retry layer, or automatic experiment restart.

## Research references

- `docs/research/2026-10-17-free-primary-flash-backup.md` documents the old route.
- `.trellis/spec/backend/error-handling.md` defines complete transport identities.
- `model_routing.py` and runtime HTTP config functions own all route resolution.

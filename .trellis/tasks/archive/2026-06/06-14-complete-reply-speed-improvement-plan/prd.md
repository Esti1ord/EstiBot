# Complete reply speed improvement plan

## Goal

Implement the remaining improvements from `/home/roxy/.claude/plans/superpower-skill-qq-concurrent-fog.md` to make QQ Hermes direct replies faster and easier to diagnose without weakening content-safety guarantees.

## Requirements

- Preserve content-safe observability: never expose raw chat text, prompts, model output, OCR text, image URLs, provider URLs, API key env names/values, cookies, tokens, or full provider responses in logs, metrics, or admin output.
- Reuse the existing runtime stats and dependency-free Prometheus exporter patterns.
- Keep direct replies higher priority than proactive replies; proactive work must be cancellable/obsolete when direct work arrives.
- Keep normal behavior compatible by default; risky speed features should be config-gated or conservative.
- Preserve proactive prompt invariant: rendered proactive prompt contains `<SILENT>` exactly once.
- Avoid rewriting unrelated WIP already present in the working tree; continue from current changes and fill verified gaps.

## Acceptance Criteria

- [ ] `/metrics` exposes safe low-cardinality latency breakdowns for reply total, queue wait, prompt build/size/truncation, model call, OCR, send duration/wait/retry, proactive cancellation/skip, direct coalescing where implemented.
- [ ] Direct queue priority is enforced and proactive replies are revalidated/cancelled or discarded before they can delay or send over newer direct replies.
- [ ] Direct prompt profile/budget support materially reduces default direct prompt size while preserving required current-message, reply/quoted target, core persona/rules, and output contract sections.
- [ ] OCR direct prompt wait is bounded; normal direct replies can proceed when OCR misses the deadline, and safe metrics/stats record the timeout.
- [ ] Config/env documentation covers new speed and observability knobs.
- [ ] Targeted tests cover metrics safety, queue/proactive semantics, prompt budget/profile behavior, OCR deadline behavior, and config/defaults.
- [ ] Syntax and regression checks pass or failures are reported with exact commands/output.

## Definition of Done

- Implementation is complete for safe, high-value phases from the plan: observability, proactive/direct scheduling, prompt fast profile, OCR deadline, direct coalescing/config docs, and outbound send instrumentation.
- Later high-risk phase `DIRECT_INFLIGHT_PER_GROUP > 1` may remain default-disabled/config-gated if implemented; if not implemented, it is explicitly documented as a later gray-rollout item.
- `./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py` passes.
- Relevant targeted pytest files pass; full `./venv/bin/python -m pytest tests -q` is attempted if practical.
- A `trellis-check` subagent reviews and fixes issues.

## Technical Approach

Work from the existing code and current uncommitted WIP. First identify which parts of the saved plan are already implemented. Then fill gaps surgically using existing modules:

- `qq_hermes_bridge/runtime.py` for scheduler, direct/proactive processing, OCR wait, model/send instrumentation, runtime stats.
- `qq_hermes_bridge/reply_queue.py` for queue semantics and direct coalescing helpers.
- `qq_hermes_bridge/prompt_service.py` for direct fast/rich prompt profiles, total prompt budgets, and safe section metadata.
- `qq_hermes_bridge/metrics.py` for dependency-free Prometheus metrics.
- `qq_hermes_bridge/runtime_stats.py` for sanitizer coverage.
- `qq_hermes_bridge/admin_view.py` for content-safe admin summaries.
- `qq_hermes_bridge/config.py`, `qq_hermes_bridge/config_utils.py`, `.env.example`, and README for config/docs.
- `qq_hermes_bridge/outbound.py` for OneBot HTTP send instrumentation.

## Out of Scope

- Changing secret/provider values in `/home/roxy/.hermes/config.yaml` or printing it.
- Introducing new dependencies such as `prometheus-client`.
- Making Anthropic-specific SDK migration unless explicitly requested.
- Enabling unsafe direct concurrency by default.

## Technical Notes

- Source plan: `/home/roxy/.claude/plans/superpower-skill-qq-concurrent-fog.md`.
- Related prior PRD: `.trellis/tasks/06-14-improve-bot-reply-speed-latency-observability/prd.md`.
- Specs read: `.trellis/spec/backend/index.md`, `directory-structure.md`, `logging-guidelines.md`, `error-handling.md`, `quality-guidelines.md`, `.trellis/spec/guides/index.md`, cross-layer and reuse guides.

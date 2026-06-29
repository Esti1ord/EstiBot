# Reduce Live Revenue Estimation Hallucinations

## Goal

Reduce hallucinations when Esti answers questions involving联网搜索、外部事实、具体数值或指标估算。Before producing concrete numbers or definitive conclusions, the prompt must push the model to verify the target entity, user-specified scenario/scope, and available metric basis; if evidence is weak or missing, it should answer conservatively in a short QQ group-chat style.

## Requirements

- Add a domain-agnostic high-risk external metric evidence gate to direct replies.
  - Covers external facts, concrete numbers, rankings, scale,金额、流水、收入、增长率 and similar metrics.
  - Requires verifying the entity, scenario/platform/region/time/scope constraints, and whether the metric basis belongs to that same target.
  - Treats same-name entities, reposts/搬运/聚合页/二手转述/无来源截图/关键词共现, and adjacent platform/scenario data as insufficient by default.
  - If the base premise lacks reliable evidence, do not output concrete values or definitive conclusions.
  - If the base premise is plausible but metric basis is absent, say it cannot be reliably estimated or ask for links/time range/assumptions.
  - Only output hypothetical estimates when assumptions are explicit and clearly framed as assumptions, not verified facts.
- Add equivalent guardrails to proactive replies.
  - Proactive generation must not become more eager because search is available.
  - When the only possible response would require unsupported metric estimation, prefer silence unless a short uncertainty note is natural.
- Keep the rule generic; streamer/Bilibili/revenue is only a sample test scenario, not hardcoded core logic.
- Keep rendered prompts and diagnostics content-safe.
  - Do not add logging of full prompt text, search results, raw chat, model output, URLs, tokens, credentials, or provider responses.
  - Preserve existing metadata-only diagnostics behavior.
- Preserve existing output contracts.
  - Direct prompts must not contain `<SILENT>`.
  - Proactive rendered prompts must contain `<SILENT>` exactly once.
  - Replies remain natural QQ group-chat style, usually 1–3 short sentences, not long reports.

## Acceptance Criteria

- [ ] Direct prompt includes a high-risk external metric/estimation evidence gate.
- [ ] Proactive prompt includes the same evidence boundary and silence preference for unsupported proactive estimates.
- [ ] Prompt wording requires entity/scenario/scope verification before metric estimation.
- [ ] Prompt wording rejects same-name, repost/aggregation/secondhand, keyword-only, and adjacent-scenario evidence as sufficient basis.
- [ ] Prompt wording forbids concrete numbers/definitive conclusions without reliable evidence, calculation basis, or explicit hypothetical assumptions.
- [ ] Tests cover direct prompt inclusion of the new guardrail.
- [ ] Tests cover proactive prompt inclusion of the new guardrail while preserving `<SILENT>` exactly once.
- [ ] Tests cover direct prompts still excluding `<SILENT>`.
- [ ] Syntax check passes with `./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py`.
- [ ] Focused prompt-service tests pass; full regression suite is run if practical.

## Definition of Done

- Tests added or updated for prompt behavior.
- Prompt changes are scoped to `PromptService` direct/proactive prompt rules and tests.
- No raw prompt body or chat content is added to diagnostics/logs/metrics.
- No unrelated pre-existing user changes are overwritten.
- No commit is made unless explicitly requested.

## Technical Approach

Implement a lightweight prompt-layer guardrail first, matching the design recommendation. Prefer a shared rule tuple/constant in `qq_hermes_bridge/prompt_service.py` if it avoids duplicating long wording across direct and proactive rules. Add concise references from both direct and proactive strategy sections so the model applies the rule to the current generation decision, not just as a generic policy.

The guardrail should be phrased generically around external metrics and user-specified scenario/scope. Example domain language such as主播/B站/流水 may appear in tests as one representative case, but should not drive the core implementation.

## Decision (ADR-lite)

**Context**: The failure mode is not merely absent search. The model may search, find weak or adjacent evidence, and then extrapolate a concrete number from an unverified base premise.

**Decision**: Add prompt-level evidence gating before any external metric estimation, and cover both direct and proactive prompt paths. Defer structured evidence objects or crawler/statistics tooling until prompt/test changes prove insufficient.

**Consequences**: This is low-risk and easy to test, but still relies on model compliance. If failures persist, a later task can add a structured evidence object with fields such as `entity_verified`, `scenario_match_verified`, `evidence_level`, `metric_basis_available`, and `allowed_answer`.

## Out of Scope

- Building a crawler, statistics pipeline, or revenue estimation engine.
- Guaranteeing accurate estimates for all external metrics.
- Adding provider-specific Claude/Anthropic SDK integration.
- Logging or exposing prompt/search/result bodies.
- Hardcoding streamer/platform/revenue-specific logic into core prompt construction.

## Technical Notes

- Source design: [`revenue-estimation-hallucination-design.md`](revenue-estimation-hallucination-design.md).
- Likely implementation file: `qq_hermes_bridge/prompt_service.py`.
- Likely test file: `tests/test_prompt_service_module.py`.
- Existing direct/proactive search rules already say to search for real-time/external/uncertain facts and not pretend when tools fail; this task adds stricter metric-estimation evidence gating.
- Relevant specs for implementation/check context:
  - `.trellis/spec/backend/logging-guidelines.md` — metadata-only prompt diagnostics and content-safe observability.
  - `.trellis/spec/backend/error-handling.md` — keep provider/env failure output content-safe; prompt changes must not affect unrelated flows.
  - `.trellis/spec/backend/quality-guidelines.md` — maintain test coverage and regression checks.
  - `.trellis/spec/guides/code-reuse-thinking-guide.md` — reuse existing prompt infrastructure; avoid duplicate utility logic.

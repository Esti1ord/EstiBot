# Search Skill Reply Latency Coordination PRD

## Goal

Coordinate Hermes `any-search-skill` use in qq-hermes so the bot can still answer external/realtime/uncertain factual questions reliably, without making ordinary direct/proactive replies unnecessarily slow and without producing unusable interim replies such as “我先查一下，等下告诉你”.

## Problem

The current prompt policy already encourages or requires `any-search-skill` for realtime, external, or uncertain facts. That solved missed-search/hallucination risks, but it creates a tension:

- If search is required too broadly, direct replies can become slow because search runs inside Hermes generation before the single outbound message is sent.
- If search is optional or weakly worded, Hermes may either skip search when it should search, or reply with an interim promise that it is searching. qq-hermes has no reliable delayed follow-up lane for those later search results because the reply queue sends one generated outbound reply per intent and hard queue limits can drop subsequent work.

## Requirements

- Direct prompt policy must distinguish fast no-search cases from search-required cases.
  - Do not search for local context, subjective chat, banter, common stable knowledge, or cases where recent/persona/media context is enough.
  - Require `any-search-skill` for current/realtime facts, external facts not in context, volatile facts, and uncertain factual claims where a confident answer depends on verification.
- Direct prompt policy must be single-turn.
  - If search is needed, Hermes must complete the skill call before the final reply when possible.
  - The model must not send interim promises such as “查找中”, “等下告诉你”, “我去搜一下再说”.
  - If the tool is unavailable, times out, fails, or evidence is insufficient, the single final reply must either answer with clear uncertainty or briefly say it cannot verify now.
- Proactive prompt policy must preserve silence-first behavior.
  - Search capability must not increase proactive insertion frequency.
  - If the prepared proactive reply needs search and the result cannot be included in the same output, prefer `<SILENT>` unless a short uncertainty note is itself a natural, useful reply.
  - Rendered proactive prompts must keep `<SILENT>` exactly once.
- Existing external metric/evidence gates must remain in force.
  - Concrete numbers, rankings, scale, revenue, growth, and similar high-risk metrics require matching entity/scope/metric-basis evidence.
  - Weak, adjacent, secondhand, or keyword-only evidence is insufficient by default.
- Observability and diagnostics must remain content-safe.
  - Do not log full prompts, chat text, URLs, search result bodies, model output bodies, tokens, credentials, API env names, or provider responses.
  - Existing prompt diagnostics should remain metadata-only.
- MVP should be prompt/test only.
  - Do not add a separate search backend, delayed follow-up queue, provider-specific SDK path, or runtime tool orchestration in the first implementation slice.
  - Runtime fallback filtering for interim phrases may be planned as a later safety net, not part of the MVP unless prompt-only compliance fails.

## Acceptance Criteria

- [ ] `qq_hermes_bridge/prompt_service.py` has a shared search decision/single-turn contract used by direct and proactive prompt strategies.
- [ ] Direct rendered prompts include the search decision ladder: no-search fast cases, required-search cases, and single-turn fallback behavior.
- [ ] Direct rendered prompts explicitly forbid interim search/wait promises because qq-hermes cannot reliably send later tool results.
- [ ] Proactive rendered prompts include equivalent search-needed behavior while preserving silence-first wording and search-not-increasing-insertion guidance.
- [ ] Proactive rendered prompts contain `<SILENT>` exactly once.
- [ ] Direct rendered prompts do not contain `<SILENT>`.
- [ ] Tests cover direct prompt inclusion of `any-search-skill`, no-search fast cases, required-search cases, and forbidden interim promise wording.
- [ ] Tests cover proactive prompt inclusion of the single-turn search contract and `<SILENT>` count preservation.
- [ ] Existing external metric evidence gate wording remains present in direct and proactive rendered prompts.
- [ ] `./venv/bin/python -m pytest tests/test_prompt_service_module.py -q` passes.
- [ ] `./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py` passes.
- [ ] Full regression `./venv/bin/python -m pytest tests -q` is run if practical; any unrelated pre-existing failure is reported accurately.

## Definition of Done

- Prompt behavior is specified and tested without implementation scope creep.
- Prompt changes are limited to `qq_hermes_bridge/prompt_service.py` and prompt-service tests unless a test helper already needs adjustment.
- No content-sensitive logging is introduced.
- No user-owned unrelated changes are overwritten.
- No commit is made unless explicitly requested.

## Technical Approach

Use a prompt-layer “single-turn search contract” as the MVP. The contract should be concise enough to survive prompt truncation and should live in a shared constant in `qq_hermes_bridge/prompt_service.py`, near `SEARCH_SKILL_NAME` and existing evidence-gate rules. Direct and proactive strategy sections should reference this shared wording in context-specific ways:

- Direct: decide whether this user message requires search; if yes, finish search before the one outbound answer; never promise a later answer.
- Proactive: only after a natural insertion point exists, decide whether the candidate reply requires search; if yes, finish search before output or stay silent/fallback naturally.

This keeps behavior aligned with the current architecture, where Hermes generation produces one final outbound reply and the reply queue has no durable delayed-search-result delivery path.

## Decision (ADR-lite)

**Context**: The failure mode is not simply “search too much” or “search too little”. qq-hermes currently relies on Hermes/model tool use inside a single generation call. A model reply that says “I am searching, wait” is already the final outbound group message from the bridge perspective, and later search results may not be delivered due to queue limits and lack of a follow-up contract.

**Decision**: Implement a prompt-only single-turn search contract first. Keep mandatory search for truly realtime/external/uncertain factual answers, but narrow no-search fast paths for local/common/subjective chat and explicitly ban interim wait/search promises.

**Consequences**: This is low-risk, testable, and compatible with existing Hermes integration. It still depends on model compliance. If prompt-only behavior remains insufficient, a later task can add runtime output suppression for interim phrases or a structured external pre-search route with bounded wait semantics.

## Out of Scope

- Implementing actual code changes in this planning task.
- Adding a new search backend or provider-specific SDK/tool orchestration.
- Adding delayed follow-up delivery for search results.
- Logging prompt bodies, chat bodies, URLs, search bodies, model outputs, or provider responses.
- Changing proactive trigger scoring, cooldown, queue priority, or reply routing.
- Changing local secret config `/home/roxy/.hermes/config.yaml`.

## Technical Notes

- Relevant implementation file: `qq_hermes_bridge/prompt_service.py`.
- Relevant runtime constraints: `qq_hermes_bridge/runtime.py` sends one generated direct/proactive reply per queued intent; `qq_hermes_bridge/reply_queue.py` has hard max queue lengths and direct/proactive priority separation.
- Relevant Hermes integration: `qq_hermes_bridge/hermes_runtime.py` builds `hermes chat -q ... --quiet` and relies on prompt/Hermes environment for skill use.
- Relevant tests: `tests/test_prompt_service_module.py`.
- Related prior task: `.trellis/tasks/06-13-enable-proactive-any-search-skill-in-bot-conversations/prd.md` enabled direct/proactive `any-search-skill` guidance.
- Related prior task: `.trellis/tasks/06-14-improve-bot-reply-speed-latency-observability/prd.md` documented generation/OCR latency and content-safe observability.
- Related prior task: `.trellis/tasks/06-15-reduce-live-revenue-estimation-hallucinations/prd.md` added external metric/evidence gates that must remain intact.

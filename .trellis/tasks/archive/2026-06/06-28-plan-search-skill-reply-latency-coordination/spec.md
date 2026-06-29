# Search Skill Reply Latency Coordination Spec

## Overview

qq-hermes should treat `any-search-skill` as a same-turn verification tool, not as a reason to send a placeholder message. The prompt should make three decisions explicit:

1. Is search unnecessary because local context, subjective chat, stable common knowledge, or the user-provided media/context is enough?
2. Is search required because the answer depends on realtime, external, volatile, or uncertain facts?
3. If search is required but cannot produce usable evidence in the same generation, what single final answer is allowed?

This spec is planning-only. It records the recommended design; it does not implement it.

## Current Architecture Constraints

### Prompt construction

`qq_hermes_bridge/prompt_service.py` owns direct and proactive prompt construction.

- `SEARCH_SKILL_NAME = "any-search-skill"` is the canonical skill label currently used in prompt text.
- `build_direct_prompt_request()` includes a high-priority `response_strategy` section.
- `build_proactive_prompt_request()` includes a high-priority `decision_strategy` section and the proactive output contract.
- Direct profile `auto` can choose `fast` for short/simple messages, so search guidance must remain available in sections that survive the fast profile.

### Runtime delivery

`qq_hermes_bridge/runtime.py` builds a prompt, calls Hermes, finalizes one reply, and sends that reply to the group.

- `generate_direct_reply()` waits for `run_direct_hermes_raw()` and sends one finalized answer.
- `process_direct_reply_intent()` handles one queued direct intent synchronously from the user’s perspective.
- `process_proactive_reply_intent()` follows the same single-output model for proactive messages.
- OCR has a bounded pre-prompt wait pattern, but search currently happens inside Hermes/model generation, not as a separate bridge-managed task.

### Queue behavior

`qq_hermes_bridge/reply_queue.py` uses per-group direct and proactive queues with hard max lengths.

- Direct replies are prioritized over proactive replies.
- Proactive queues can replace oldest entries when full.
- Direct enqueue can fail when the direct queue is full.
- There is no durable “send the search result later” path tied to a previous interim reply.

Therefore, a model output like “我先查一下，等下告诉你” is harmful: it consumes the single outbound reply for that intent, while the later search result has no reliable bridge-level delivery contract.

## Recommended Design

### Shared policy: single-turn search contract

Add one shared prompt-policy block in `qq_hermes_bridge/prompt_service.py`, near `SEARCH_SKILL_NAME` and existing shared external metric evidence rules. Proposed name:

```python
SEARCH_SINGLE_TURN_CONTRACT_RULES = (
    f"需要实时、外部、易变或不确定事实才能给出可靠答案时，主动调用 {SEARCH_SKILL_NAME}；不需要用户明确说“搜/查”。",
    "本地上下文、主观聊天、接梗、稳定常识、用户已给出的材料足够时，不要为了搜索而搜索，优先快速自然回复。",
    "如果决定搜索，必须在同一次生成里等搜索完成后再给最终回复；不要先发“查找中/等下告诉你/我去搜一下再说”等中间态承诺。",
    "工具不可用、超时、失败或证据不足时，不要假装查过；只能给一条最终降级回复：说明无法核查/带不确定性回答/简短追问。",
)
```

Exact wording can be adjusted during implementation, but it must keep these semantics:

- required search when confidence depends on external/realtime verification;
- explicit no-search fast path;
- explicit ban on interim wait/search promises;
- single final fallback when search cannot complete usefully.

### Direct prompt behavior

The direct `response_strategy` section should apply the shared policy to the current user message.

Desired direct behavior:

- Ordinary chat, jokes, subjective opinions, local-context continuations, or user-provided material: answer quickly without search.
- Current events, live data, external claims, volatile facts, uncertain facts, or concrete external metrics: use `any-search-skill` before final answer.
- If search succeeds: answer briefly based on results.
- If search fails/is unavailable/insufficient: answer once with uncertainty or a concise inability-to-verify note; do not promise later follow-up.

Direct output contract remains:

```text
只输出要发到群里的正文。
```

Direct prompts must not contain `<SILENT>`.

### Proactive prompt behavior

The proactive `decision_strategy` section should apply the shared policy only after the model has determined that proactive insertion is natural.

Desired proactive behavior:

- Do not search merely because a trigger reason exists.
- Do not let search capability raise proactive eagerness.
- If the candidate reply needs external/realtime verification and search succeeds in the same generation: output one short natural sentence.
- If search is needed but unavailable/slow/insufficient: prefer `<SILENT>` unless a short “无法可靠核查/不确定” note is itself natural and useful.
- Never output “我查一下等下说” as proactive content.

Proactive output contract remains:

```text
只输出要发到群里的内容；如果不发言，只输出 <SILENT> 这个标记。
```

Rendered proactive prompts must contain `<SILENT>` exactly once.

### External metric evidence gate compatibility

The existing evidence gate for external concrete metrics remains stricter than ordinary search guidance. The new search contract should not dilute it.

For numbers/rankings/scale/revenue/growth and similar claims:

- Verify target entity.
- Verify platform/region/time/scope.
- Verify metric basis belongs to the same target and scenario.
- Treat adjacent-platform, same-name, secondhand, aggregation, unsourced screenshots, and keyword co-occurrence evidence as insufficient by default.
- Do not output concrete numbers or definitive conclusions without reliable evidence or explicit hypothetical assumptions.

### Prompt truncation and profiles

The single-turn contract must appear in high-priority runtime policy sections that are included in both rich and fast direct profiles. It should not be placed only in long context sections that may be truncated or removed.

### Diagnostics and privacy

No new diagnostics should include prompt text, chat text, URLs, search results, model output, tokens, credentials, provider responses, or API environment names. Existing `log_prompt_render()` style metadata is acceptable.

## Alternatives Considered

### Alternative A: Force search for all external-looking prompts

- Pros: Reduces missed-search cases.
- Cons: Causes avoidable latency and may make the bot feel slow or over-formal. It also does not by itself prevent interim “searching” replies.
- Decision: Reject as the default. Keep mandatory search only where answer confidence depends on external/realtime verification.

### Alternative B: Make search fully optional and rely on model judgment

- Pros: Faster ordinary replies.
- Cons: Reintroduces missed-search and premature-reply failures, especially for questions that imply search without saying “搜/查”.
- Decision: Reject as too weak.

### Alternative C: Prompt-level single-turn contract (recommended MVP)

- Pros: Low-risk, matches current architecture, testable with prompt-render assertions, no new runtime surface.
- Cons: Depends on model compliance.
- Decision: Use first.

### Alternative D: Runtime-managed pre-search or delayed follow-up

- Pros: Could provide stronger guarantees and clearer timeouts.
- Cons: Requires new routing/tool integration and careful queue semantics; higher complexity and risk.
- Decision: Defer. Consider only if prompt-only behavior is insufficient.

## Test Strategy

Add or update prompt-service tests only for the MVP.

Recommended tests in `tests/test_prompt_service_module.py`:

- Direct rendered prompt includes `any-search-skill`.
- Direct rendered prompt includes no-search fast-path wording such as “本地上下文/主观聊天/接梗/稳定常识” or equivalent.
- Direct rendered prompt includes required-search wording for realtime/external/uncertain facts.
- Direct rendered prompt includes forbidden interim-promise wording such as “不要先发” and representative phrases “查找中” / “等下告诉你”.
- Direct rendered prompt excludes `<SILENT>`.
- Proactive rendered prompt includes the same single-turn search contract.
- Proactive rendered prompt preserves “搜索能力不应提高主动插话积极性” semantics.
- Proactive rendered prompt contains `<SILENT>` exactly once.
- Existing external metric gate test coverage remains passing or is strengthened.

Focused verification command:

```bash
./venv/bin/python -m pytest tests/test_prompt_service_module.py -q
```

Syntax verification command:

```bash
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
```

Full regression if practical:

```bash
./venv/bin/python -m pytest tests -q
```

## Rollout and Rollback

Rollout is a prompt-only behavior change. If users report excessive latency, narrow the required-search wording and strengthen no-search fast paths. If users report missed search or interim wait replies, strengthen the single-turn contract or add a later runtime output safety net.

Rollback is to revert the prompt wording/tests from this task while retaining prior `any-search-skill` enablement and external metric evidence gates.

## Non-goals

- Implementing this spec in the planning task.
- Changing Hermes CLI arguments or toolset configuration.
- Adding a new search service.
- Adding a delayed message pipeline.
- Changing direct/proactive queue limits or priorities.
- Changing proactive trigger scoring.
- Logging sensitive content.

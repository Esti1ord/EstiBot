# Input/output redesign 04: verified explicit quotation pointers

## Goal, baseline and scope

On 2026-10-21 the user requested the next approved optimization. Phases 01–03
already provide main-model finalization, source-event history and continuity
through recaps and arrivals. Step 2 of `docs/input-optimization-plan.md` still
has one incomplete duplication reduction: delivery previews use visible-history
pointers, but explicit current quotations repeat the same original body.

The hypothesis is that exact source pointers reduce duplicate input and retain
unambiguous quotation referents. This phase changes only explicit quote input
projection and its source metadata plumbing. It does not change participation,
personas, answer organization, tool choice, models, routes, budgets, compaction,
arrivals or single-message delivery. Tests establish structural fidelity, not
model semantic quality, cache hit rates or measured currency savings.

The local WeiJing fork's `qqbot/core/prompt.py::numbered` provides the reference:
quote a numbered source rather than an approximate excerpt. Esti retains its
existing NapCat hydration for out-of-window originals instead of copying the
fork's unavailable-outside-window behavior.

## Implementation and conditions

- `runtime.reply_context_data_from_event` shares the legacy excerpt formatting
  with optional structured `TranscriptQuote` records. The legacy string helper
  remains compatible. Transcript rendering resolves the same immutable enqueue
  snapshot used by its source history, rather than later mutable live rows.
- Match a unique source message ID, the same stable account label and identical
  full original body. A known hydration name prefix may wrap the body; a shared
  display name alone never identifies an author. Reviewed self bodies must be
  unchanged before replacing an explicit original with a pointer.
- Only complete, retained history units qualify. Keep excerpts on unknown,
  contradictory, reformatted, clipped or absent sources. Multiple identical
  excerpts from different accounts are projected in order, without a global
  string replacement that might attach a pointer to the wrong quotation.
- Compose the quote suffix again after every budget eviction. When the source
  leaves the rendered window, restore the original excerpt, then continue the
  existing budget loop. Keep source numbering and attached platform notes,
  current task, continuity reminder and quoted-author attribution intact.
- Pointers contain the history number; source events already contain message
  ID and author. Repeating those metadata fields was rejected during local
  assembly comparison because it increased short-quote inputs. Diagnostics use
  final rendered quote size; deduplication alone is not reported as truncation.
- This uses no additional provider request, QQ lookup or persistent store, and
  does not parse arbitrary rendered transcript text to recover identity.

## Tests and comparison

Initial compatible compiler/runtime checks: **84 passed in 1.77 seconds**.
After adding end-to-end send coverage and compacting the pointer, the expanded
scoped suite passed **583 tests in 35.28 seconds**, without deselections. An
initial end-to-end assertion incorrectly searched Python's escaped list repr
for literal newlines; it was corrected to inspect the actual outgoing text.
No production behavior was changed to satisfy that assertion.

Invented fixtures cover default/custom personas, human/self sources, duplicate
names and words, different accounts, absent/wrong IDs, body/media mismatches,
long clipped bodies, bot format changes, duplicate source IDs, out-of-window
hydration, budget/message-limit evictions, ordered mixed fallbacks, source notes,
legacy calls, changed live buffers after enqueue and actual native send/writeback.
The latter confirms one model request and one QQ send with paragraphs, while
forbidding extra hydration or editing. Existing regression covers delivery
controls, optional participation, real mentions, source evidence, arrival/recap
continuity, history capacity, prompt compilers, context and queues.

The scoped suite does not include the three old group-policy/proactive failures
previously reproduced on the phase-03 entry baseline. This is not a claim that
the entire repository test suite passes. One attempted regression command named
nonexistent legacy test filenames and collected no tests; the final command
uses the actual test files.

Pure local comparison against the phase-entry transcript module: 60 invented
history events, one quoted source, 40 repetitions per condition, identical
request configuration. Measurements include rendering and budget assembly:

| Quote body chars | Baseline input chars | Current input chars | Chars removed | Baseline median ms | Current median ms |
| --- | --- | --- | --- | --- | --- |
| 20 | 8,259 | 8,242 | 17 | 0.880 | 0.915 |
| 300 | 8,819 | 8,522 | 297 | 0.881 | 0.856 |
| 1,500 | 11,219 | 9,722 | 1,497 | 0.855 | 0.908 |
| 3,800 | 15,819 | 12,022 | 3,797 | 0.934 | 0.979 |

These are character counts and synchronous local timings, not provider tokens,
end-to-end latency or money. Very short quotes can cost a few more characters
than their original excerpt; the exact pointer also identifies the source.
Under pressure, reclaimed space can retain more existing history. Actual input
cost consequently need not fall by the full excerpt difference. Natural usage
must confirm semantic uptake and absolute uncached input/cost per delivered
answer rather than infer success from a synthetic character reduction alone.

## Boundaries and rollback

Tests use invented data, mocked models/tools/QQ and temporary persistence. No
paid probe, synthetic QQ post, private-history replay or persona-file change.
Keep group separation, effective deletion, secret/SSRF protection, existing
private/proactive switches and cost/time fuses. Local raw archives and daily
fact extraction remain separate and unchanged.

Phase-entry source/spec/docs and SHA-256 manifest:
`backups/quote-input-20261021-132208/`. No commit is created in the existing dirty
worktree. Restore only this phase's source and documentation blocks, then remove
its new test if rolling back; preserve unrelated earlier and later user edits.
No persistent format migration is needed. Reload only the idle bridge.

## Deployment and next gate

Phase-entry backup hashes, changed Python syntax and scoped whitespace checks
passed. A fresh pre-restart gate confirmed zero queued/active/inflight replies
and RPCs, with nightly organization inactive. Only `qq-bot.service` restarted,
at **13:30:09 Asia/Shanghai on 2026-10-21**. At **13:30:28**, health was `ok`, QQ
was connected/online/confirmed with a **0.49-second-old heartbeat**, queue and
RPC counts were zero, and event/trace errors were zero. Model-route, native
answer, delivery, text-format, editor and limit configurations compared exactly
equal before/after. NapCat and the provider proxy were not restarted.

This is startup/connectivity evidence, not natural-chat semantic validation.
Observe real quotation follow-ups for correct source uptake, and compare
naturally collected usage before selecting another independent optimization.
No extra planning/editor pass or multiple-QQ-message output is introduced.

Reproduce the final scoped regression with:

```bash
./venv/bin/python -m pytest -q \
  tests/test_quote_input_projection.py tests/test_dialogue_memory_context_repair.py \
  tests/test_chat_event_input.py tests/test_transcript_prompt.py \
  tests/test_cache_prefix_optimization.py tests/test_chat_continuity.py \
  tests/test_answer_agent.py tests/test_answer_agent_budget_recovery.py \
  tests/test_answer_context_capacity.py tests/test_reply_actions.py \
  tests/test_reply_mechanism.py tests/test_bot_reply_context.py \
  tests/test_reply_to_bot.py tests/test_direct_reply_inflight.py \
  tests/test_reply_queue_module.py tests/test_reply_processing_module.py \
  tests/test_required_at_reply.py tests/test_short_followup.py \
  tests/test_name_participation.py tests/test_account_identity.py \
  tests/test_public_evidence_followup.py tests/test_plain_text_replies.py \
  tests/test_main_model_finalization.py tests/test_role_policy_selection.py \
  tests/test_group_role_prompts.py tests/test_context_summarization.py \
  tests/test_input_optimization.py tests/test_prompt_service_module.py \
  tests/test_prompt_envelope_module.py tests/test_social_prompt_compiler.py \
  tests/test_context.py
```

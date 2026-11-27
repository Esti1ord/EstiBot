# Current-turn focus through the transcript compiler — 2026-10-22

## Goal and baseline

Fix factual follow-ups that keep reopening old interpretations, adding unsolicited
advice or answering an earlier complaint. Preserve necessary detailed answers
without fixed sentence or character targets. This is a source/compiler integration
repair and scoped generation-policy change, not a participation experiment.

Read-only local inspection found 15 answer rounds in the reported discussion:
all primary relay attempts failed with HTTP status errors and official fallback
completed; all editors were disabled, all reported zero reasoning characters,
and no tool execution appeared. Six sampled inputs retained 80–98 original
history turns and roughly 25,000–29,000 characters. Existing focus/evidence/
realization switches were enabled, but the transcript compiler ignored their
typed selections. Its chronological source window and quote pointers were not
themselves missing. No private identifiers or original chat are reproduced here.

## Implementation and design

- Explicitly validate and consume focus and response-discipline DTOs. Add their
  fixed policies before administrator configuration; never promote arbitrary
  request rules or dynamic history into system policy. Preserve custom-role
  precedence and exclude the default realization rule for full custom roles.
- Preserve unprojected quotation/continuity text in a private optional request
  field. Legacy focus otherwise replaces it with a maximum-1000-character
  excerpt. Repeat projection cannot overwrite the original. Existing bounded
  quote rendering, exact identity/text matching and out-of-window fallback stay
  authoritative.
- Add compact suffix locators for the last two same-account human source events
  and latest own response. They point to complete visible ordinals only, never
  claim a common topic or truth. Do not inject legacy local participant labels
  or shortened duplicate source prose. Reproject both quote and locator data
  after every budget eviction, retaining accurate source diagnostics.
- Shared generation rules prioritize the current requested result and necessary
  support, carry forward clarified conditions and do not reopen settled branches.
  Prior complaints calibrate the current response instead of accumulating as
  pending counterattacks. Explicit current requests still control what to answer.
- Shared evidence policy distinguishes object, unit and denominator, asks for
  autonomous verification of unsupported conversion factors/contradictions, and
  prohibits treating repeated own estimates as evidence. Estimates and ranges
  require support; known conditions remain directly calculable.

Administrator persona files, raw history/archive, nightly extraction, model
routes, thinking configuration, editor switches, tools, participation gates and
single-QQ-message delivery are unchanged. This adds no per-answer model call.
Fixed policy changes can cause an initial prefix-cache miss; dynamic locators
follow existing history so they cannot invalidate its preceding prefix.

## Verification and self-review

The integrated regression suite initially passed **548 tests in 31.36 seconds**.
It covers focus, quote projection, rules, transport, cache layout, custom roles,
mentions, continuity, participation, tools, budgets, compression fallback and
single sends. Additional review fixed repeated-projection source loss and
preserved full-original diagnostic sizes when evicted quote pointers restore
their excerpts. Final verification is recorded below.

Two existing tests assumed budgets smaller than the mandatory policy/persona.
Loading the entry source snapshots reproduced both failures: the 3600-character
fixture already required 4974 characters, and the 6000-character long-role
fixture already raised the persona-budget error. Tests now derive their budget
from mandatory content plus bounded history room, retaining size/eviction and
complete-persona assertions. Production limits were not increased.

The new regression file checks exact independent feature booleans, forged DTOs,
same-name/different-account separation, no pN mixing, no arbitrary trusted
instructions, empty history, complete and absent long quotes, repeated projection,
message/character evictions without dangling pointers, cache-prefix retention,
and one native model request followed by one send. Mocked answers establish
transport/invariants, not semantic accuracy or naturalness.

## Bounded synthetic model comparison

Nine isolated official-flash requests compared the entry compiler with thinking
off, the repaired compiler with thinking off, and the repaired compiler with low
thinking. Three invented cases covered a narrowed count question, a factual
calculation after an old taunt, and missing conversion evidence. No group history
was sent, no QQ message was posted, and requested search tools were not executed.
No hidden reasoning was exported or retained; only counts and final synthetic
outputs were saved privately.

| Variant | Requests | Median seconds | Completion tokens (total) |
| --- | ---: | ---: | ---: |
| Entry, off | 3 | 1.28 | 250 |
| Repaired, off | 3 | 1.02 | 228 |
| Repaired, low | 3 | 1.92 | 573 |

All variants calculated the provided quantities and selected search for the
explicit verification request. Baseline did not reproduce every live failure.
Some extra explanation and unsupported size ranges remained in generated
answers; the estimate policy was clarified to require evidence for ranges too.
This tiny non-blind sample establishes neither a quality gain nor production
latency/cost effects. Low thinking showed no established accuracy advantage here,
while increasing completion tokens and latency, so no global thinking change
is deployed. Search execution and source correctness remain separate from a
model selecting a search call.

## Rollback and follow-up

Entry source snapshots: `backups/reply-focus-wiring-20261022-194756/manifest.json`.
The worktree was already dirty; no commit was created. Restore only this repair's
source hunks, not whole older files or administrator data, then reload the bot at
idle. No storage migration or history deletion is required. New test/docs files
are scoped to this repair.

Observe real follow-ups for current-question coverage, settled-condition reuse,
unrequested branches and verified numeric conversions. Do not infer semantic
success from test counts or deployment health. Any further thinking/editor change
should be measured separately for actual benefit, latency and billing.

## Final verification and deployment

Final integrated regression: **617 passed in 31.11 seconds**. Reproduction:

```bash
./venv/bin/python -m pytest -q --tb=short \
  tests/test_{transcript_focus_wiring,transcript_prompt,quote_input_projection,response_discipline,dialogue_focus}.py \
  tests/test_{official_cache_optimization,cache_prefix_optimization,conversation_voice,role_policy_selection,prompt_service_module,input_optimization}.py \
  tests/test_{mention_meaning,chat_event_input,chat_continuity,reply_focus,reply_compression}.py \
  tests/test_{answer_agent,answer_agent_budget_recovery,required_at_reply,reply_actions,name_participation,direct_reply_inflight}.py \
  tests/test_{plain_text_replies,search_answer_provenance,public_evidence_followup,group_role_prompts,short_followup,direct_answer_preservation}.py \
  tests/test_{prompt_envelope_module,social_prompt_compiler,model_client_module}.py
```

Changed Python files parsed successfully and scoped whitespace checks passed.
Only `qq-bot.service` restarted at **19:58:40 Asia/Shanghai** on October 22,
after an atomic pre-restart check of zero queued/active/inflight replies, no
pending RPC and no active memory organization. Post-start health is ok and QQ
is connected, online and confirmed with a fresh heartbeat, zero pending RPC and
zero event errors. Runtime feature, editor, thinking, context and proactive
settings match deployment configuration. An immediate environment check raced
startup before dotenv loading and was retried after health readiness; it did
not establish a real setting change. NapCat and the model proxy were not restarted.

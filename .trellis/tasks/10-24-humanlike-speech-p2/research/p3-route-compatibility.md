# P3 routing compatibility: read-only preparation

No P3 behavior is implemented here. This records concrete seams while the P2
full regression runs, to avoid repeating exploration after user review.

## Conflict needing interpretation

The plan asks ordinary non-invitation messages to pass an opportunity lottery
into content-driven participation, while saying downstream candidate/proactive
paths and skip_reply/choose_delivery semantics remain unchanged. Current code
has independent downstream invitation gates, so entry admission alone cannot
meet the stated ordinary-message behavior.

The pending user question proposes allowing a mode-local content-driven decision
only for lottery-admitted messages while preserving all legacy disabled paths.
No response has been inferred from elapsed time or goal continuation.

## Exact current seams

- runtime.process_onebot_event (group-message processing) runs group/private prechecks,
  command handling, learning/archive hooks and quote hydration before computing
  should_trigger_direct_reply. Its non-direct branch remembers the message and
  calls select_proactive_route_action. Direct candidates use
  select_direct_route_action -> handlers.direct_action_for_event -> existing
  per-user rate check -> enqueue_reply_intent.
- select_proactive_route_action calls update_proactive_score, existing research
  observers and handlers.proactive_action_for_non_direct_reply. The latter will
  not enqueue unless should_trigger is already true. Reusing this path without
  a distinct mode fails when legacy proactive participation is disabled.
- run_proactive_reply independently calls resolve_conversation_reply and can
  return empty before generation. It uses the legacy proactive generator, not
  the new speech-intent agent; routing lottery winners here would omit P2.
- answer_agent optional participation currently means addressed_to_me, with
  consistency against Understanding.addressed_to_bot. A worthwhile point does
  not establish invitation. Do not forge addressed_to or redefine an existing
  tool boolean to make the lottery appear functional.
- Existing Targets/control schemas also support optional skip_reply and plain
  body when participation_required=False. A future explicitly approved mode
  could use that existing capability, with mode-specific prompt guidance, while
  leaving the old candidate/invitation contract intact. No such mode is added
  in P2.
- Queue kinds normalize to direct/proactive. Direct coalescing only admits
  trigger names at/name, ordinary text and several other safeguards. A future
  opportunity trigger must not be disguised as at/name, otherwise unrelated
  optional work can merge into an obligation. Group queue/rate limits remain
  hard bounds; review obligation priority before routing ordinary messages.
- config_utils.parse_group_float_map parses floats, including nonfinite inputs.
  New probability owners must validate finite [0,1] values consistently, with
  frozen defaults 0.2/0.5 rather than silently adjusting experimental p values.
- Python hash is process-randomized. Reproducible lottery seeds need a stable
  digest of group/event/time bucket and separate opportunity/send domains;
  event content and raw identities must never be included in audit output.

## Follow-up boundary

P3 remains default-off and awaits the routing interpretation. P4 must gate only
the selected body before actual QQ send and after existing rate limits; real @
bypasses both random gates. P6 still requires explicitly confirmed test groups
and human criteria, plus group-scoped activation rather than global enabling.

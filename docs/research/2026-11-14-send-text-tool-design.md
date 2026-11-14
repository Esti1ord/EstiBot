# Model-owned text continuation grounded in group conversation

Date: 2026-11-14. Status: design only; no runtime switch or deployment change.
Code baseline: `4338dd6`, with unrelated existing working-tree changes retained.

## Purpose

Let the model decide when an already-authorized contribution benefits from a
second distinct conversational act: an immediate response followed by a useful
addition, a correction based on new evidence, or a short natural afterthought.
Sending a message and ending the answering process become separate actions.
Success means better timing and usefulness without more interruption, repetition,
misattribution or cost for ordinary one-message answers. Message count is not a
quality target. Long answers alone do not justify continuation.

This does not restore uninvited proactive speech, schedule a later unsolicited
response, or keep a model polling until a human responds. Genuine platform
mentions still require a response; name mentions retain the existing addressed-
to-me decision. Quoted mentions and forwarded speakers do not become invitations.

## Evidence and limits

Read-only local review covered available archive rows dated November 7–14 in
four active groups. The snapshot contains 8,677 inbound and 1,509 outbound rows:

| Anonymous group | Inbound rows | Outbound rows |
| --- | ---: | ---: |
| A | 2,096 | 103 |
| B | 689 | 590 |
| C | 1,877 | 734 |
| D | 4,015 | 82 |

Outbound rows include daily commands, drawing confirmations/results, voice and
other non-conversational outputs. Inbound identities may include other bots.
These are archive counts, not participation rates or human engagement metrics.
The interval crosses account/service changes and incomplete availability; it is
not a controlled or continuously healthy observation window.

The review examined 40 selected seven-row windows, allowing overlapping windows.
Twelve were selected from recent text-bearing outputs, and 28 from the broader
interval after removing several recognizable command/receipt forms. That filter
is imperfect and retained some action-related prose. Long row previews were
bounded. This is exploratory scenario sampling, not a blind quality evaluation
or an estimate of how often the tool should be used. Sampling seeds were 47+i
and 88+i for anonymous group index i in the table. Private selection scripts and
snapshots stay outside tracked documentation. No private messages, full prompts,
URLs or account identifiers are reproduced here, and no external model call or
QQ test message was made for this design.

The review also read the October 24 incident report. Its demonstrated failure
modes—speaking after agreeing to stop, delayed obsolete contributions, expansive
advice after ambiguous remarks, and changing subject relationships—remain
negative evidence. More sending freedom must not recreate them.

## Observed scenarios and intended behavior

| Observed interaction pattern, paraphrased | Useful role of continuation | What should remain one turn/message or wait for a user |
| --- | --- | --- |
| Playful role/persona exchanges with rapid human rejoinders | A brief reaction followed by an optional short punchline or personal afterthought can be natural | Do not explain the joke, escalate intimacy unprompted, or append advice to every playful response |
| Practical purchase and document-operation questions | Give an already-useful answer, then separately provide newly verified details or a copyable block | Do not send a placeholder before every lookup or split every procedural step into a message |
| Queries about prices, quantitative comparisons or historical records | State an independently supported part before a genuinely separate verification | Do not publish the central numerical conclusion before its necessary calculation, then treat correction as normal workflow |
| Group members add conditions or correct an interpretation | Reconsider the remaining contribution using the new facts; correct the bot's own sent statement if needed | A new condition is not permission to answer all adjacent speakers or transfer one person's circumstances to another |
| Several members discuss different things at once | Preserve addressee, source and quote for each part of the original admitted request | New independent questions remain separate queued requests; reading their text does not consume their response obligation |
| Drawing already emits an acknowledgement, model prose and an image | Recognize output already owned by the drawing job and end without another summary when appropriate | Do not produce another acceptance message, narrate the full prompt, or wait in the text loop for the drawing to finish |
| Clarification needed before a meaningful answer | Ask the one necessary question and end | Do not keep reasoning as if the user answered, poll the group, or emit reminders |
| Requests for less intervention / topic has moved on | End the continuation or acknowledge briefly when directly addressed | No rebuttal chain, repeated apology, closing sermon, or delayed continuation after the model has ended |

An adjacent negative remark is a contextual cue for model judgment, not proof
that every nearby reply was disliked and not a proposed keyword veto. Likewise,
a reply arriving after the bot is not evidence that the bot caused engagement.
The strongest supported requirement is sensitivity to turn boundaries, not a
particular preferred number of bubbles.

## Initial product choices

1. Keep ordinary final prose as the inexpensive one-message path. Do not require
   a tool call and another model completion for every simple answer.
2. Add `send_text` for immediate text delivery. Model-facing fields:
   `text`, optional existing `addressee`, `reply_to`, `mentions`, and boolean
   `end_turn` (default false). Reuse existing opaque group-local target tokens;
   never let the model select a group ID or invent platform identifiers.
3. `end_turn=false` sends now and returns a receipt so the model can read, revise,
   continue or stop. `end_turn=true` sends and ends on confirmed success without
   another model completion. Do not offer a batch of prewritten messages: each
   next visible message remains a separate decision.
4. Add a small `finish_reply` control for ending after actual output without more
   prose. It sends nothing. It is not the existing pre-response `skip_reply`:
   successful partial delivery must not be reported as total silence/failure.
   Keeping this explicit avoids globally treating provider `empty_answer` as
   successful completion. A bare finish cannot satisfy an unanswered genuine @.
5. Start a reversible pilot with at most **two model-authored text messages per
   original request**, counting ordinary final prose as well as `send_text`.
   This is an initial fuse, not a measured optimum or mandatory two-part format.
   Share the current turn deadline, model-round/token/tool budgets and outbound
   rate limiter. Do not add artificial typing pauses, a standing continuation
   queue, or a fresh budget for each message.
6. Drawing/voice retain their existing delivery owners. Their actual receipts
   and visible sends must be shown to the model so it can avoid duplicate prose.
   Mandatory action confirmations and media delivery are not charged as extra
   model text bubbles, and are not bypassed or silently removed by this feature.
7. Social expressiveness is an allowed use: a second message can add a joke,
   acknowledgment or shift in tone, without a new factual claim. Do not require
   evidence scores, a minimum information gain, a reason enum, or a fixed
   "answer then joke" template. Often the best result is still one short message.

Proposed synthetic example, not an archive quotation:

```text
User asks about a device and whether the current sale is worthwhile.
Model already knows the device fits the stated use:
  send_text(text="这款拿来做你说的事够用了。", end_turn=false)
Confirmed send -> current same-group arrivals -> selected price lookup
  final prose with the verified comparison
End. No repeated preliminary answer and no generic closing summary.
```

The preliminary statement is justified only if the unresolved price does not
undermine it. If the question is simply whether an unfamiliar item is genuine,
inspect the relevant evidence first; sending an unsupported verdict earlier is
not a latency improvement.

## Necessary runtime changes and owners

| Owner | Planned change |
| --- | --- |
| `answer_agent.py` | Register send/finish controls; treat send as a side effect, not a reading tool; preserve committed outputs across replanning, fallback and model failure; count actual confirmed text messages and honor end_turn |
| `reply_actions.py` | Reuse current Delivery resolution and group-local targets for each send; keep addressee, quoted source and mentioned person independent; ordinary sends can inherit resolved targets |
| `conversation_controller.py` | Distinguish an unsent draft/plan from already delivered speech; invalidate only unsent material after new evidence; continue within the admitted request |
| `runtime.py` | Extract the existing validated text delivery/finalization into a common owner used by send_text and final prose; supply runtime-bound group, interaction and deletion/recall availability |
| `chat_arrivals.py` | Reuse local delta reading between decisions; distinguish the bot's own confirmed messages from new participants; maintain the boundary that new independent questions are not extra work for this turn |
| `outbound.py` and current rate-limited sender | Reuse transport/auth, local-group routing, deduplication and rate limiting; bind retries to one immutable send operation and preserve uncertainty rather than resend blindly |
| Existing trace/archive/context owners | Record each confirmed platform message once with its ID, source turn, addressee and sequence; keep per-message outcomes separate from the aggregate turn outcome |

The current direct path validates and transforms the final prose before sending,
then maintains recent context, archives/provenance and feedback. A tool that calls
OneBot directly would bypass that path. The common sender must preserve these
steps, including existing quote-fallback policy and send-time recall/deletion
checks; merely exposing `send_group_msg` is insufficient.

`native_chat.py` currently classifies contentless/tool-less responses as
`empty_answer`. `finish_reply` avoids weakening that useful provider-error
contract. The runtime's empty-result fallback also needs an explicit successful
completed-with-receipts branch, so that successful tool speech is not followed
by a false generation-failure notice.

## Execution semantics

1. Admit the original request under existing participation rules and bind its
   group, trigger, source lifetime, target directory and shared budget.
2. Model may read or emit final prose as before. A text tool uses the same valid
   participation and delivery state; the tool cannot create an invitation.
3. Before a visible send, collect unread same-group arrivals. If new relevant
   context has not been presented to the model, return a bounded
   `context_updated` result without sending the old draft, then let the model
   reconsider. Do not force a new round when nothing arrived. Rechecks consume
   the existing round/deadline budget and must not starve genuine-@ replies;
   under a busy stream prefer one scoped final answer and abandon optional
   continuation, not an endless recheck loop.
4. Send through the shared owner with current availability checks after any
   rate-limit wait. Return `sent`, `not_sent` or `delivery_unknown` plus a stable
   platform message reference when available, confirmed text count and
   remaining allowance. The receipt describes actual delivery, never a plan.
5. On success, record the exact sent body and target in context immediately.
   Keep it immutable in subsequent prompts. If source information changes,
   retraction/deletion policies still invalidate dependent future work.
6. If not terminal, show new arrivals and already delivered text/action outputs,
   then allow one next model decision using remaining resources. Do not hold
   an outbound send lock while the model searches or thinks.
7. End through final prose, a successful end_turn send, explicit finish, source
   invalidation or budget exhaustion. Once ended, no automatic wake-up occurs.

A second send must not automatically inherit a stale @ or quote when its target
changes. New independent questions are neither acknowledged as consumed nor
removed from the existing group queue. First-version multi-addressee support
covers parts of the original admitted request and original valid target directory;
arbitrary handling of new requests needs a separate queue-ownership design.

No semantic keyword filters are proposed. The model decides relevance and
whether to yield. Genuine new direct requests cannot be swallowed by that
judgment, and human/other-bot dialogue must not become unlimited continuation
fuel. Group activity itself is not an automatic cancellation signal.

## Failure and duplicate behavior

- Confirmed text followed by model/search failure: preserve the delivered
  contribution and stop; do not replay it through the fallback model or emit a
  generic notice that incorrectly says nothing was answered.
- A visible promise of a concrete action that then fails remains a separate
  obligation: if there is room, communicate that specific failure concisely;
  otherwise record partial completion accurately. Prefer not making promises
  before an actual accepted action receipt.
- Unknown transport delivery: do not send the same message again, declare it
  definitely absent, or launch a continuation whose meaning assumes receipt.
  Stop and retain the existing delivery-status diagnosis path.
- An error before any confirmed answer retains the existing failure behavior.
- Tool-call content plus assistant prose must not cause two accidental sends.
  Each outgoing message must correspond to one explicit send operation.
- Distinct intended messages need distinct operation identities, while retrying
  the same operation must preserve identity. Existing scoped text deduplication
  remains useful; a fresh sequence must not make a repeated final summary
  automatically acceptable. Reflect committed outputs in model context.
- If a visible question requires the user's answer, end immediately after that
  question. Its eventual answer is processed through normal ingress rules.
- A semantic decision to opt out takes effect on the remaining optional sends;
  real platform mentions retain the already established exception for a brief
  response. Do not add a keyword list for detecting disengagement.

## Suggested model guidance

Keep the explanation short and place it with the tools:

> Usually answer in one message. Use send_text when sending a useful part now
> and continuing has a clear conversational purpose, or when a distinct short
> follow-up suits the exchange. After sending, consider what you have already
> said and the new group messages; continue only if there is still something
> appropriate to add. A short social afterthought is allowed. Do not repeat
> action receipts or turn a clarification into unanswered self-dialogue.
> End when finished; ending does not require another summary.

These are proposed instructions, not a replay of any private runtime prompt.
Examples should include ordinary banter and graceful stopping as well as factual
lookup; otherwise the model will learn to use the feature as a progress reporter.

## Implementation sequence and verification

1. Extract shared text delivery with unchanged single-message behavior. Verify
   exact send count/body, target isolation, CQ-safe rendering, archive/context,
   quote handling, recall/moderation, deduplication, failure and cancellation.
2. Add request-local send receipts and explicit terminal state. Verify that
   successful early delivery survives later failure, and true empty provider
   responses before any send still fail normally. Do not enable visible tools.
3. Wire send_text/finish_reply into the model loop, with the same budget and
   two-text pilot cap. Test final prose accounting, end_turn without extra
   completion, no outgoing text from finish, cancellation, duplicates, target
   resolution and per-group independent execution.
4. Test delta visibility and queue ownership: relevant correction, unrelated
   new question, a new genuine @, multiple simultaneous speakers, the bot's
   own message, and a source deletion during a rate-limit wait. No queued
   request disappears merely because the old model observed it.
5. Review synthetic counterparts of the observed scenarios, including cases
   that should remain a single message. Score appropriateness of each extra
   message, attribution, repetition, interruption, turn completion and tone.
   Do not treat splitting a long answer as evidence of improvement.
6. Propose a scoped reversible pilot after offline review. Start with one
   ordinary Esti test group; evaluate the Roxy persona separately because its
   playful interactions do not establish a universal group style. Keep a single
   feature switch rollback to ordinary final-text delivery.

Monitor extra model calls/tokens, time to first *useful* content, total occupied
turn time, percentage of turns with a second text, duplicate/uncertain sends,
queued-request handling and human review of unwanted continuation. Existing
latency includes unavailable-service periods; do not use those as a clean
baseline. No human naturalness pass or numerical quality threshold is claimed
from this exploratory review. Deployment and implementation remain future work.

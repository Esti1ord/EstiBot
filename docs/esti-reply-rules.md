# Esti reply rules

## Incoming mentions and notification meaning (2026-10-21)

The transcript prompt renders actual outer QQ mentions as neutral account
references at their original positions. This preserves who is the subject or
object of a sentence, including members known only through the received mention
display name. Plain handwritten @text remains text. The current account block
supplies the actual mention labels; the redundant legacy extra-@ header is
omitted from the current transcript message.

A self mention normally invites Esti to respond to the content; it does not
need an announcement about being called or a literal copy of the mention marker.
The corrected 2026-10-22 clarification makes a bare self mention a wake-up
invitation to participate in the current chat. Esti chooses what to say from
explicit quotations, the ongoing group conversation and its configured role;
it need not wait for a question or default to merely reporting its presence.
Do not infer additional emotion, stance or a hidden request from the mention
itself, or ask why the person mentioned the bot. This supersedes the earlier
acknowledgement-only fallback, which misunderstood the user's intent.
When the content actually discusses names or notifications, that subject remains
valid. Mentioning another member in a sentence does not ask Esti to notify that
member. Explicit requests to notify or a model-selected need for a reminder can
still use `choose_delivery.mentions`. Received and outgoing mention lists remain
independent. No extra model/classifier request or automatic outgoing @ is added.

The actual platform self mention still requires a response even without body
text. Forwarded mentions remain within their shared-record boundary. Raw stored
messages, persona files and participation/delivery choices are unchanged.

## Explicit quotations reuse visible originals (2026-10-21)

When a quoted message is fully present in this answer's numbered history, the
quote section points to that line instead of repeating its body. Platform
message ID, stable author account and complete original text must agree. A
known hydration display-name prefix is allowed; names alone cannot match people.
The numbered source already supplies its ID and author.

Quoted originals outside the window, incomplete sources and uncertain matches
keep the existing excerpt, including quotations hydrated through NapCat. If
budget eviction removes a referenced line, the excerpt returns before the next
budget check. The original archive and current-question/continuity notes stay
intact, and the quote author does not become the automatic reply recipient.

This is synchronous local input assembly with no new model or retrieval call.
Each accepted answer still produces one QQ message, with paragraphs inside it.

## Recaps and messages received during tools (2026-10-21)

Older compaction summaries retain their original text and now also carry the
actual source batch's count, first/last message IDs and known time range. A
partially timestamped batch is labeled partial; old missing time stays unknown.
These are derived summaries, separate from raw local chat archives and daily
fact organization. No historical records are rewritten.

For cache reuse, rotating summaries remain after the stable raw-history prefix.
The prompt explicitly places them in time before the raw window: their display
position and generation time do not make them a new development. Source IDs can
be checked with the existing history tool.

After a native tool round's results are complete, the next model round can see
new lines from the same group's recent buffer. Source author/time/ID use the
same six columns as history; `+N` numbers identify supplemental arrivals, not
saved public-evidence records. Each line is shown once; omissions and moved
windows are reported honestly within the existing input budget.

Relevant conditions/corrections can inform the original answer. New standalone
questions stay separate tasks. This does not consume queued messages, change
the fixed delivery snapshot, or introduce another answering/editing request.
No-tool final answers are not regenerated to catch later messages. Each answer
still sends exactly one QQ message with paragraphs inside it.

## Single-message delivery and chat event input (2026-10-21)

Each answer is one QQ message. Necessary paragraphs and plain-text lists stay
inside that message; there is no message-batch tool or transport splitting.
The user explicitly rejected multiple-message output before implementation.

Both human and historical bot posts are source data in `transcript_v1`, using
one numbered JSON event array grammar: original message ID, recorded time, stable
group account label, display name, self flag and original text. Historical bot
posts are not API assistant demonstrations. Actual assistant/tool messages
belong to the current answering session, which retains its own tool results.
Column names are defined once rather than repeated on every event.

The delivery directory reuses the same account labels and original message IDs
as chat/history tools. Display names do not identify accounts. The runtime still
validates every selection against its immutable current-group snapshot; older
pN/mN selectors remain readable for compatibility. A self mention cannot become
a mention of a different member just because display names coincide.

Recent inbound records retain the platform timestamp; successful outbound
records retain the local confirmation time. Recent-cache reload preserves those
times, source IDs and sending annotations. Missing old timestamps stay unknown,
and all displayed event times carry the +08:00 offset. The separate local chat
archive and its original records are not rewritten.

## Final answer path (2026-10-21)

The answering model produces the final body using the conversation and tool
results in its own session. Default direct delivery does not ask an independent
model to reinterpret or shorten that body. Existing output validation, local
plain-text conversion, quotation/mention controls and successful-send storage
still apply.

`DIRECT_REPLY_COMPRESSION_ENABLED=false` selects this path. Setting it to `true`
opts into the previous one-pass editor; ordinary editor failures still keep the
accepted draft. This rollback adds a sequential model request and gives that
editor only its existing question/draft/voice/delivery context.

`DIRECT_MAX_OUTPUT_CHARS=0` means no character truncation independently of the
editor switch. It no longer falls back to the shorter command/proactive limit.
An explicitly positive value opts into a hard cap when editing is disabled.
The existing output-token, request-time and tool-round budgets remain in force.
The dashboard displays the effective finalization path; reply traces mark a
disabled editor without duplicating the answer as before/after drafts.

## Answer organization (2026-10-21)

General replies no longer default to one or two sentences. The answering model
chooses the detail needed for the current request: directly answer, give the
necessary supporting information, and stop when the need is met. Related facts
can share a paragraph; separate points can use separate paragraphs. Genuine
steps, configurations, options and comparisons may use plain-text lists.
Multiple explicit questions should all be answered. Neither unnecessary essays
nor dense compound sentences are the target. Casual reactions can remain brief.

`conversation_voice.RESPONSE_ORGANIZATION_RULE` is the shared generated-code
instruction for generation and the existing editor. The administrator base file
and legacy/search contracts express the same preference without sentence quotas.
Explicit per-group role preferences and explicit user length requests still
apply; existing group persona files were not rewritten.

When explicitly enabled, the editor selects relevant content and removes repetition without re-solving
the question. For an elliptical follow-up it preserves the topic already
resolved by the draft rather than guessing a new request or inventing a joke.
It preserves needed paragraphs, requested parts, attribution and uncertainty.
The editor still receives only its existing task, voice, delivery context,
question and draft; it acquires no transcript or extra model pass.

This policy changes expression, not evidence. An answer can be short and wrong,
or long and wrong. Peer-bot answers are comparison material, not fact sources.
Real conversation observation is needed to judge improvements in completeness,
readability and follow-up continuity; mocked transport tests cannot score them.

## Current rule (2026-10-15)

A real mention of Esti in the outer QQ group message requires a response,
including an otherwise empty message. The same answering model decides what
to say and whether to quote or mention somebody; it cannot choose silence for
that message. Name mentions and replies without a real @ remain discretionary.

Discretionary messages require an explicit model participation choice before
their body can be accepted or their retrieval tools executed. Mere third-person
lists, stories, account records or recaps mentioning Esti do not invite a reply.
The answering model judges actual conversational intent from the current author,
mentions, quotation and history, without a keyword veto or separate classifier.

It uses `skip_reply({})` or `choose_delivery({"addressed_to_me":false})` for
silence, and `choose_delivery({"addressed_to_me":true})` to confirm speech.
The boolean must be explicit: choosing only a quotation or mention cannot
implicitly confirm participation. The current-author, actual outer-mention and
quoted-author pointers identify whom the incoming message addresses, preserving
separate accounts even when names coincide. The latter control may include delivery settings, and share a response with the body or
needed retrieval calls. A normal brief reply therefore still takes one answering
request. Required real @ replies may output their body directly. A missing choice
gets one bounded reminder; repeated omissions are logged as participation failure
without posting the unsolicited draft or a failure notice to the group. This is
distinct from successful model-selected silence. Route logs retain `name`, `at`
or `reply_to_bot` rather than falsely labeling every candidate as `at`.

| Input | Behavior |
| --- | --- |
| Actual @Esti with text or media | Respond to the current content |
| Actual @Esti only | Use related recent conversation; otherwise acknowledge naturally |
| Actual @Esti while discussing someone else | Respond to the summons without assuming their question is addressed to Esti |
| Name mention or quote without actual @Esti | Model decides whether to speak |
| @all alone or @ inside a forwarded message | Does not establish a direct self mention |

## Context priority

1. Current body, attachments and explicit quotation establish the request.
2. Related recent requester/self exchanges clarify omitted content.
3. The current group topic supplies context where the relationship is clear.
4. Old summaries, impressions and memories supply necessary background.

There is no fixed percentage of model attention or preset reply length. Under
prompt-budget pressure, required replies preserve the requester's last two turns,
the latest self reply and the latest four history units before unrelated older
turns. Records remain chronological and author-attributed; those anchors are
possible context, not automatically assigned tasks. Matching uses account labels
so duplicate nicknames cannot select another person's history.

A short challenge, including a lone question mark quoting Esti, first responds
to the quoted statement and its tone. It is not automatically a new greeting
or an invitation to discuss a bystander's image. Clarify, check or respond to
the specific exchange as appropriate; a question mark alone does not establish
that the previous answer was wrong. Follow an explicit topic change when given.
Default-role demonstrations in `base_persona.md` illustrate brief banter and
continuity through a quoted challenge. Full custom roles exclude those examples
while retaining this shared context rule.

The one existing editor keeps the resolved topic and useful response, removing
redundancy without erasing a response just because the current message is bare @.
No additional classifier, retrieval request or editing pass is introduced.

## Owners and verification

- `onebot.py`: actual outer-message mention parsing.
- `handlers.py`: real mentions bypass the unclear-message filter.
- `reply_actions.py`: shared rules, required-reply snapshot and control validation.
- `answer_agent.py`: omit silence controls and repair forbidden silent output.
- `transcript_prompt.py` / `runtime.py`: context priority, account-aware history
  retention, final task anchoring and editor context.

Failures before a discretionary participation decision are recorded locally and
do not post an unsolicited error notice. After selecting speech, and for real @
requests, provider/time/token/send failures retain the existing failure path;
they cannot become deliberate silence. Recall, duplicate-event handling and group
separation remain active. Persona text remains administrator-owned.

`tests/test_name_participation.py` covers same-round speech/silence, rejected
pre-decision bodies/retrieval, missing-choice failures and all four compilers
through actual generation/send/history boundaries using invented fixtures.
These tests verify the protocol; natural model judgments require observation.
`tests/test_required_at_reply.py` covers empty @, contextual and third-person calls,
mixed-control repair, @all ordering, embedded mentions, account-aware budget
eviction, final-round delivery and successful runtime send/writeback.

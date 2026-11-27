# Model-owned text sending

## QQ face rendering (2026-11-22)

### 1. Scope / Trigger
Models can reuse the transcript's `[表情：名称]` notation in final prose or
`send_text`. Render that notation at the shared reply delivery boundary.

### 2. Signatures
`outbound.text_segments(text: str) -> list[dict]` is called by
`reply_actions.segments(delivery, text)` for the body, after the resolved envelope.

### 3. Contracts
Reuse `message_content.FACE_NAMES` in reverse; known names become native
`{"type":"face","data":{"id":"182"}}` segments (example: 笑哭).
捂脸 is ID 264. Chinese/ASCII colons are accepted. Unknown names, sticker labels,
Unicode emoji and arbitrary CQ text remain literal. Do not enable generic CQ
execution from model prose. No extra model call or prompt rule is needed.
The accepted readable body remains in context and tool receipts. Quote fallback
uses the same renderer. Long-reply nodes allow faces alongside text/reply/at;
outbound dedup keys include each face ID, also inside nodes.

### 4. Validation & Error Matrix
Known label → native face; unknown label → original text; only faces → nonempty
payload and distinct dedup key; rejected quote → same faces without envelope;
long body with faces → existing single forward card. Media output is unchanged.

### 5. Good / Base / Bad Cases
Good: a short reply contains text and a native face. Base: plain prose stays one
text segment. Bad: send face labels as plain text, or parse arbitrary model CQ
strings as mentions, images or file operations.

### 6. Tests Required
`tests/test_outbound_faces.py` covers final/tool sends, short/forwarded output,
readable history, face-only dedup, quote rejection, unknown labels and literal CQ.
Retain outbound, reply-action, text-sending and long-forward regressions.

### 7. Wrong vs Correct
Wrong: wrap the whole accepted body in a single text segment.
Correct: keep resolved reply/@ segments and extend with `text_segments(body)`.

## Long replies as merged forward cards (2026-11-20)

The shared `deliver_generated` path wraps accepted text longer than
`outbound.LONG_REPLY_FORWARD_CHARS` (200 characters) in one self-authored node.
It covers final prose and `send_text` equally in every group. Short text,
failure notices and media output keep their existing presentation. This is
transport formatting, not a generation-length limit or extra model/tool call.

`forward_long_reply(message, *, text, self_id, nickname="Esti")` preserves the
original message/segments inside the node. `group_send_request(group_id, message)`
selects `send_group_forward_msg` with `{group_id, messages, news}` for that single node.
Pass a short explicit `news` preview so NapCat does not duplicate the entire
node text into the outer ARK card. The node keeps the full body;
ordinary messages retain `send_group_msg` with `{group_id, message}`. HTTP and
reverse WebSocket use the same action/payload contract. Confirmed cards require
a message ID, which remains the reply/recall anchor.

Keep existing group locking, before-send revocation, deduplication, receipt and
quote-rejection retry. Dedup keys and lengths recurse into node content instead
of treating all nodes as empty. Archive the original inner message using the
card's receipt; recent context and tool receipts keep the complete accepted body.
An explicit quote rejection may retry without quote/@, still as a forward card.
Uncertain delivery or missing receipt must not trigger a blind resend.
A failed NapCat response (observed codes 1200 and 200) with the uploaded-resource error `发送转发消息（res_id：… 失败`
is a missing card receipt. On a missing card receipt the sender delivers subsequent
long replies in that group as ordinary messages for five minutes, then tries
cards again. A real mention gets one ordinary status notice when the card receipt is missing. Its receipt confirms only the notice. Both presentations require a message ID before archiving.

Cases/tests: exactly 200 characters stays ordinary; 201 becomes one card with
unchanged text and envelope; audio/images stay ordinary; different long answers
have different dedup keys; failed or unconfirmed cards do not enter the archive.
`test_long_reply_forward.py` covers actual final/tool paths, HTTP/WS requests,
context retention and quote/uncertain-delivery behavior using mocked I/O.
Do not truncate or regenerate a long answer merely to fit a normal bubble.

> 2026-11-14: Group-chat command entrypoints are retired. See
> [Action Tools](./action-tools-guidelines.md) for the current model-selected
> interface and all-group confirmed-output completion; underlying owners remain.

## 1. Scope / Trigger

`send_text` separates delivery from completion inside an already admitted direct
request. `finish_reply` ends after confirmed output. This feature does not create
new invitations, proactive work, private messages or a continuation queue.

## 2. Signatures

```python
send_text(text: str, addressee: str = ..., reply_to: str = ...,
          mentions: list[str] = ..., end_turn: bool = False)
finish_reply()
TextTurn.send(generated: dict, research: dict, timeout: float | None) -> dict
Reader.acknowledge_sent(message_id) -> None
```

The first two signatures describe native model tools, not Python transport APIs.
`runtime._process_direct_reply_intent` owns the shared `deliver_generated` path;
`answer_agent.run` receives a request-bound callback, never a raw OneBot sender.

## 3. Contracts

- `TEXT_SEND_TOOL_ENABLED=false` by default. When enabled it applies equally to
  all admitted groups; the retired `TEXT_SEND_TOOL_GROUP_IDS` setting is ignored.
  Activation additionally requires native answers, reply actions and the live
  conversation controller. Opportunity and explicit voice-command paths remain
  outside this feature. Admin state exposes `text_send_tool` scope and cap.
- Text is nonempty, at most 10000 characters. Only existing opaque local target
  tokens are accepted. Unknown keys are rejected. The optional `end_turn` accepts
  JSON booleans or the unambiguous string spellings true/false (case and surrounding
  whitespace ignored); normalize before schema validation. Other booleans and
  arbitrary truthy strings/numbers retain their existing strict validation.
- Existing controller argument parsing stays at 8000 characters; text controls
  use `text_sending.MAX_ARGUMENT_CHARS=70000` in both the native transport parser
  and answer loop to accommodate escaped Unicode within the advertised body
  limit. Do not leave the transport's generic 6000-character cap ahead of it.
- A tool must be standalone, without parallel calls or assistant prose, and
  have an accepted delivery plan. Changing addressee clears inherited quote
  and mentions unless explicitly supplied. It cannot select a destination group.
- Prefer omitting `send_text.addressee` to inherit the accepted plan. A serialized
  JSON string containing the same `{kind, ref}` recipient shape as the plan is
  normalized by `delivery_fields` to its string ref, then validated against the
  same local directory. Duplicate keys, malformed shapes and foreign/self
  recipients remain invalid. Body text is never JSON-decoded again.
- Send rejection retains an accepted plan. `rejected_send` gives fixed,
  stage-aware feedback: retry corrected send parameters or produce final prose;
  never tell the model to resubmit an existing plan. Invalid target and invalid
  body have distinct reasons. Unknown exceptions use `text_protocol` without
  reflecting raw data. This still spends the existing shared single repair.
- At most two confirmed model texts per request, including final prose. Same
  deadline, rounds, token/tool budget, rate limiter and reviewed sender apply.
  Ordinary final prose requires no additional completion solely for this feature.
- Send receipts return `status`, `sent_count`, `remaining_messages`, and on
  success actual `message_id` and final `text`. The common sender retains target
  annotation, provenance and feedback. Aggregate completion is recorded once.
- `end_turn=true` stops after confirmed send. `finish_reply` sends nothing and
  requires confirmed text or a media job's actual visible output with an ID.
  An accepted draw/voice job alone is insufficient. Media jobs retain ownership
  of acknowledgements and results and do not spend the model-text allowance.
- Bind the outer `TextTurn.external` to the request's `Outputs.external` even if
  information-view projection falls back and no controller is instantiated. The
  inner answer loop can disable `send_text`; the outer delivery owner must still
  recognize already confirmed media or action output and avoid an empty-reply
  error. Test both explicit finish and later provider failure under this fallback.
- One context-change deferral per turn bounds pre-send reconsideration. Own
  confirmed outputs are marked seen. Other incoming requests remain queued;
  observing them does not transfer their response obligation to this turn.
- Source invalidation during transport preserves a confirmed receipt but stops
  continuation and skips context/feedback repopulation. Request-local
  `ARCHIVE_AVAILABLE` also guards the low-level archive write after transport;
  reset its ContextVar in finally so other sends retain their original behavior.
- No fallback replay of sent text; uncertainty terminates continuation. The
  repeated-body check normalizes whitespace and supplements transport dedup.

## 4. Validation & Error Matrix

| Condition | Outcome |
| --- | --- |
| Master switch disabled or controller unavailable | No text-control schema or policy; original path |
| Invalid body/target, mixed calls/prose | No send; existing single protocol repair |
| New unread arrivals at bounded recheck | `context_updated`; old draft not sent |
| Recall, deletion, permission or scope change | No future send; confirmed output remains counted |
| Clear quote rejection | Existing unquoted fallback permitted |
| Timeout, exception or missing receipt after dispatch | `delivery_unknown`; stop, no blind resend |
| Failure after confirmed text | Preserve partial result; no generic failure notice |
| Duplicate final prose | No second send |
| Bare finish before genuine-mention response | Rejected; response obligation remains |
| Second confirmed text / successful end_turn | End without another completion |

## 5. Good / Base / Bad Cases

- Good: send an independently supported answer, query a needed detail, replan
  and send one addition. A short social afterthought is also permitted.
- Base: plan and final prose, one output, unchanged completion count.
- Bad: split every paragraph, repeat drawing acceptance, wait for the human to
  answer a clarification, or answer a new independent request from the delta.

## 6. Tests Required

`tests/test_text_sending.py` covers shared sender/context writes, exact output
counts, finish/end_turn, later model failures, transport uncertainty, cancellation,
quote rejection, source invalidation, independent queue ownership, media actual
receipts, disabled behavior and release-stage consistency for each body.
`test_all_group_conversation.py` verifies actual tool sends in separate groups;
stale pilot lists cannot hide tools or affect the admin enabled state. Rollback
uses the master switch, not a per-group pilot list.
Retain related reply-action, controller, arrival, draw and voice regression tests.
`scripts/evaluate-glm-chat.py` supersedes the retired text-send probe. It exposes
the actual send_text/finish_reply schema and receipt owner, tests multi-message
lookup, and records every failed/recovered attempt; semantic labels remain
independent of protocol success.

## 7. Wrong vs Correct

Wrong: call OneBot directly from a generic model-tool executor, mark an accepted
job as a delivered message, or let each bubble start a fresh answer budget.

Correct: resolve the existing local targets, call the runtime's shared sender
under one `TextTurn`, return the confirmed transformed body/ID, then continue or
finish inside the original request's remaining budget.

## Escaped prose line breaks (2026-11-22)

`reply_output.plain_text_reply(str) -> str` also renders literal escaped paragraph
breaks as actual line breaks in unquoted prose. Single escaped breaks before
non-ASCII-letter text and escaped CRLF are supported; ambiguous single escapes
before ASCII letters/underscore (paths or LaTeX commands) stay literal.

Use the existing final/tool delivery conversion, before long-card selection,
receipts and history writes. Do not JSON-decode tool bodies again, run a general
`unicode_escape` decoder, or add a model/prompt stage. Shield inline/fenced/
indented code, quoted examples, URLs and valid JSON bodies. Other escapes remain
unchanged; actual paragraph breaks are preserved. Raw historical evidence is
not rewritten to hide a previous malformed send.

Good: escaped prose paragraphs render as paragraphs in both ordinary messages
and forwarded cards. Base: actual newlines stay unchanged. Bad: decoding a
programming example or reinterpreting JSON string contents as send instructions.
`test_plain_text_replies` and `test_long_reply_forward` check converted body,
short/card routing, final/send_text parity and exactly matching remembered text.

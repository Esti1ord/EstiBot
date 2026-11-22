# Direct transcript prompts

## Scope

Applies to `transcript_v1`, quote hydration and group-event/model-run separation.

## Signatures

`transcript_prompt.render(PromptRequest, tuple[TranscriptTurn, ...], *, account_context="")` returns a
`RenderedPromptEnvelope`. `reply_resolution.hydrate_quotes(event, cached=..., fetch=...)`
mutates only the current event's quote metadata and returns a fixed status.
The renderer's optional `quotes=tuple[TranscriptQuote, ...]` carries ordered
platform quotation metadata and exact excerpt fallbacks; legacy callers omit it.

## Contracts

- The transcript compiler consumes validated `PromptRequest.turn_focus` and
  `response_policy` explicitly. Fixed focus/evidence/realization policies belong
  before administrator role text; do not copy arbitrary `request.rules` or any
  runtime prose into system policy. Keep evidence and realization independent;
  full custom roles exclude the default realization rule as in `social_v2`.
- Legacy focus excerpt limits do not replace source quotations in transcripts.
  `PromptRequest.source_quoted_context` retains the original untrusted quotation
  and continuity notes across repeated projection; render it through the existing
  quote bounds, identity checks, pointer projection and eviction fallback.
- With typed focus enabled, add a compact current-turn locator after chronological
  history. Its ordinal candidates point only to fully visible original events:
  the last two same-account human events and latest own reply. They are possible
  relationships, never a semantic thread or factual confirmation. Use existing
  stable account labels, not legacy pN labels or truncated duplicate prose.
  Recompute locators with quote pointers after every eviction. Empty history
  still retains fixed interpretation policy and has empty candidate arrays.
  Keep the current message last and the reusable source prefix intact. No new
  classifier, model pass, thread store, archive rewrite or delivery action.
  `tests/test_transcript_focus_wiring.py` covers transport through one model
  request/one send, independent/forged flags, custom roles, full/out-of-window
  quotes, budget/message eviction, cache prefixes and source separation.

- Incoming platform mentions and outgoing delivery mentions are distinct.
  `speaker_identity.prompt_message_text` replaces only outer `at` segments with
  neutral, in-place account references when the current input equals its source
  rendering. Preserve word order, handwritten @text, caller/coalesced overrides,
  raw events, archives and nested shared records. Do not regex-rebind numeric
  @text inside arbitrary rendered prose. Received mention names may fill missing
  roster display names, but identity always uses the actual account.
  `onebot.mentioned_account_ids` shares the segment/CQ decoder, including extra
  CQ fields, parameter order and single-segment input; it never walks forwards
  or promotes CQ-looking text inside a text segment into a real notification.
- Transcript account metadata carries `actual_mentions` as stable account labels
  (or `all`). Suppress the duplicate legacy extra-@ header with
  `_social_current_message(..., include_mentions=False)`, retaining every body
  line after its content boundary even if it resembles metadata. Other compiler
  callers retain the default header behavior. Real self @ still requires speech,
  including empty bodies; the stable rule distinguishes participation from topic.
  `speaker_identity.MENTION_RULE` explains subject/object mentions and ordinary
  invitations. Do not narrate the notification, turn a received mention list into
  outgoing mentions, or add an automatic target classifier. Existing delivery
  control remains the model's independent choice. Tests in
  `tests/test_mention_meaning.py` verify source assembly and native send behavior;
  they do not establish model semantic accuracy from mocked replies.
- Explicit current quotations may use `see history #N` pointers only when the
  source message ID is unique, its stable account label matches, its complete
  original text matches the quote (allowing the known hydration name prefix),
  and its entire history unit remains visible without clipping or format loss.
  Display names alone never establish identity. The numbered event already
  carries source ID and author, so pointers do not repeat those fields.
  Compose ordered quotes from their exact original parts, never arbitrary text
  replacement. Reproject after every budget eviction, restoring the original
  excerpt if its source disappears. Unknown, conflicting, clipped, reformatted
  or out-of-window sources retain existing hydrated excerpts and lookup behavior.
  Runtime uses the immutable enqueue context when present; continuity and
  quoted-author-not-addressee notes remain intact. Projection is local input
  assembly only, with no added retrieval/model call or changed delivery decision.
  Diagnostics count the actual final quote text and do not label semantic
  deduplication as truncation; real clipping/eviction remains truncation.
  `tests/test_quote_input_projection.py` covers these contracts.
- Compaction recaps retain their existing text plus optional source metadata:
  `source={message_count,first_message,last_message,start,end,time_count}`.
  Runtime derives these from the actual removed batch, never generated prose.
  `context_store` normalizes/formats them; missing old metadata remains unknown.
  Partial timestamps are explicitly partial, not a fully known interval. Dedup
  compares summary text, while diagnostics still count text independently of
  source metadata. Keep the existing per-group cache, summary size and async
  worker; cache rows retain top-level text for old-reader compatibility.
  These recaps describe history, not the separate raw archive or daily facts.
- A recap's temporal position is before the remaining raw window. Keep its
  changing payload in the suffix for prefix reuse, explicitly state its temporal
  position and show observed times/source endpoints when available. Do not move
  rotating summaries ahead of the reusable history, invent old timestamps or
  treat the latest generated summary as the latest conversation event.
- Native answering may append local group arrivals between model rounds, only
  after all preceding tool-call results have been attached. `chat_arrivals.Reader`
  is per-answer and reads the existing recent buffer, not another archive or
  queue. It shares the source-event encoder/identity namespace; `+N` denotes
  arrivals and cannot select historical `previous` evidence. Seed seen IDs from
  the immutable enqueue snapshot/current message; process-local observation
  numbers distinguish identical no-ID live posts and are not persisted.
- Arrival input is one user-role batch under the existing serialized context,
  message-count, deadline and per-observation bounds. Preserve valid JSON when
  clipping source text, report omissions/window gaps, and do not replay omitted
  rows on later polls. Missing/broken supplement keeps successful tool results
  and existing final-answer rounds usable. Current message, participation and
  delivery snapshot stay fixed; arrivals do not consume queued intents, enable
  autonomous speech, change targets or add a model request. Check only between
  rounds already needed; do not regenerate a finished body to chase arrivals.
  Existing local reply traces record appended batches and fixed error types.
  tests/test_chat_continuity.py exercises these contracts through send/writeback.

- Cache optimization keeps all shared platform, evidence, tool and delivery
  policies before role-specific generation rules and administrator persona.
  `answer_policy.COMMON_POLICY` is shared by compilation and native answering;
  native answering adds missing rules only and leaves a complete system intact.
  Administrator instructions remain trusted system content.
  Asynchronously completed, rotating older summaries follow history alongside
  changing account/profile/selected-memory blocks, so a summary update cannot
  invalidate the preceding history prefix. Current question and explicit quote
  priority remain intact. Human and bot turns carry recorded timestamps,
  stable account labels and source message IDs. Delivery previews may be replaced
  by `history:#N` only for fully rendered, numbered original bodies; evicted or
  clipped bodies retain previews and long ones expose local
  archive lookup IDs. Pointers survive immutable prompt copy/pickle transport.
- Historical public evidence is a compact projection (220 characters per
  source), never an archive rewrite. Retained group-bound capsules remain fully
  available through `read_evidence(previous,source,offset,find)`, including when
  external web tools are disabled. Local reads retain original timestamps and
  truncation, never claim fresh verification or change current-search status.
  `read_url` still refetches public URLs. Deleted/evicted context exposes no
  saved record to a newly constructed session.
- The transcript consumes the existing un-compacted context block, up to
  `min(100, CONTEXT_MAX_MESSAGES + CONTEXT_SUMMARIZE_BATCH - 1)`, and persists
  that same capacity. The default 80/20 buffer grows to 99 before existing
  compaction moves twenty turns into the asynchronous source-bound recap worker.
  This supersedes 90/10 without raising the 99-event raw upper bound. Keep bounds,
  whole-turn eviction and requester/quote anchors; archives are unaffected.
- Delivery tool schemas contain stable string/array parameters, not per-turn
  person/message enums. Candidates stay in the immutable current-turn catalog;
  `Targets.resolve`/`resolve_control` still reject unknown, self, deleted and
  out-of-snapshot handles. Required-@ and optional participation retain their
  separate stable schemas, mandatory-response and boolean-decision contracts.
- Coalesce only adjacent same-role entries with the same `history_N` key.
  Both default and custom history are user-role source records. Each numbered
  JSON event object has named fields `message,time,author,name,self,text`
  and optional bot `delivery`; self is derived
  from the platform bot account, never a display name or a claimed text field.
  Only the current model run has actual API assistant/tool turns. Sending/source
  notes share their event's user message. Never merge different chat events or
  rewrite stored originals. Source text is clipped before JSON encoding so the
  existing 4,000-character allowance excludes metadata and clipped JSON stays
  valid; original/rendered diagnostics still distinguish incomplete bodies.
- Delivery catalog people keys use the same stable group account labels as chat
  and memory; message keys use the same original message IDs as chat metadata
  and `query_history`. Keep `self`, author, actual-mention and quotation pointers
  in that same namespace. Legacy pN/mN selectors are accepted only through the
  existing immutable snapshot map. Reject unknown/cross-group/self targets and
  duplicate mentions even when two aliases resolve to one account. Tool schemas
  stay independent of the actual directory contents.
- Catalog `history_messages` contains inclusive visible ordinal ranges. Select
  `reply_to` using the original `message` in those complete source events. Only
  incomplete/unshown candidates need additional `messages` mappings and `unshown`
  previews/lookup IDs. Never broaden the immutable snapshot's permitted targets
  or omit a hidden candidate because its body was clipped. Sort people and
  additional-message maps by stable keys; preserve source order and tool-facing
  image/source indices. Supporting observations/directories precede their clock.
- Recent human records retain valid platform event seconds as `timestamp`;
  successful bot records retain the local send-confirmation observation time.
  Cache save/load preserves that time, source ID and platform annotation. Use
  `prompt_time.message_timestamp` for numeric/aware ISO normalization and
  `message_time_label` for explicit +08:00 display. Missing/invalid/naive times
  remain unknown, including old caches; never substitute the current time or
  rewrite the separate chat archive to backfill them. Current event time and
  source ID appear in the current account-context suffix.
- One accepted body is sent as one QQ message, with necessary paragraphs inside
  that body. The user rejected multiple-message delivery before implementation;
  do not introduce a batch tool, message-splitting transport or extra model pass.
- Count coalesced transport messages, reserving two slots for native support and
  delivery directories. Under pressure evict ambient history in whole blocks
  using the existing `CONTEXT_SUMMARIZE_BATCH` (standalone default 10). Keep
  requester/self/recent anchors as last-resort whole-turn evictions for very small
  budgets; preserve source notes, source indices and full-body lookup metadata.
- Editor JSON orders fixed `task`, optional full administrator `voice`, optional
  delivery context, then `question` and `draft`. Keep the same system/user roles,
  JSON data boundaries, one-request budget and draft preservation on failure.

- With structured understanding disabled, optional name/quote candidates must explicitly select a boolean
  `addressed_to_me` before body acceptance or retrieval dispatch. A delivery-only
  `choose_delivery` cannot confirm participation. False/skip must be standalone;
  unresolved candidate failures remain local, without a group error notice.
  Real outer @ remains mandatory and rejects false/silence. Expose current-author,
  outer-mention and quoted-author account handles; quoted IDs may resolve against
  the existing recent-message snapshot, without another lookup. Do not add a
  keyword classifier or a separate participation request.
- Explicit full-role configuration provides one `custom_role` boolean to direct
  compilers, the final native answer agent and the existing editor. Derive it only
  from administrator configuration/immutable `VoiceContext`, not messages or
  tools. Custom generation excludes default voice/example/reply-shape policies;
  custom editing can correct draft character drift rather than preserve it.
  Retain common account/evidence/tool protocols and the default branch for
  missing/style-only configurations. No extra model request is introduced.
  `EVERYDAY_BREVITY_RULE` is the user-requested all-group default: ordinary chat
  mostly one or two sentences in both branches and editing. Explicit full-detail
  requests and necessary conditions may expand it; no sentence clipping/quota.
- All transcript bot history is reported user data with explicit self metadata,
  not assistant voice examples. Preserve chronological bodies, linked
  source/sending notes, eviction units and source indices; never rewrite stored
  originals. Administrator character rules still govern the current role.
- `persona_prompt.DEFAULT_ROLE_HEADER` separates common rules from the fallback
  character in the base file. A group whose first nonempty line equals
  `GROUP_ROLE_HEADER` opts into a complete replacement: exclude the entire
  marked fallback section (including examples) from generation and editing.
  Style-only/missing group files retain it; unmarked older base files remain
  compatible. Normalize already-bundled inputs in legacy/envelope rendering too.
  Local everyday length defaults apply to generation and the same editor;
  necessary details may expand them, without clipping or an extra model call.
- Administrator file bundles use `persona_prompt.py` as the base/role parser and
  merge/cognition policy owner. Base rules and compatible default identity are
  separate from full per-group character (identity/world/personality/knowledge/
  experience/expression). Group character wins for those properties; platform
  attribution, current-task selection, evidence and tool protocol remain fixed.
  Complete group roles enter the initial system message, not a low-weight user
  preference. Merge adjacent system blocks before native answering requirements.
- Do not clip administrator group roles at the old 1000-character preference
  limit or evict them as background. Reduce optional history under the existing
  total budget; impossible required configuration raises the fixed content-free
  `administrator_persona_exceeds_prompt_budget` before provider dispatch. The
  editor receives the identical full immutable base/role snapshot through all
  live compilers, including legacy and guard-disabled paths. Keep transport field
  `group_preferences` for compatibility; it now carries the full group role.
- Configured fictional biography is role data, not proof of real chat events.
  Distinguish original knowledge, attributed claims and newly retrieved facts.
  Required @ means respond, not become an expert. No topic veto, classifier,
  extra model pass, character-memory database or new group permission is added.
  Search-attitude lines in administrator files must not be keyword-filtered.
  See `docs/group-role-prompts.md` and `tests/test_group_role_prompts.py`.
- Fixed policy/persona precedes untrusted profiles and auto-memory; auto-memory is
  explicitly unconfirmed. Chronological chat history uses user-role event data;
  current model execution preserves real assistant/tool roles.
- `conversation_voice.TONE_RULES` is the shared contextual interpretation owner
  inside `RULES`, used by the actual transcript system and existing editor. Read
  surrounding turns, other participants' reactions and concrete disagreements;
  lexical intensity, a question mark or exaggerated wording alone cannot decide
  whether something is a joke, genuine distress or a request for explanation.
- Social uptake and affect can be complete replies. Result/support ordering
  applies when explanation is needed; do not force it onto every reaction.
  Administrator persona owns character, while contextual affect varies with the
  interaction. No global fixed length, emotional quota, phrase bank, additional model
  pass or persistent mood state is introduced by this mechanism.
- A short quoted challenge keeps the quote as the conversational referent;
  do not treat a punctuation-only follow-up as a new bare summons or substitute
  another member's picture/topic. The shared `reply_actions.CONTEXT_POLICY`
  applies in both role branches, with a compact reminder beside the transcript's
  current turn. Explicit topic changes still win. Default style demonstrations
  belong below the base file's default-role header, so full custom characters
  exclude them. No text classifier or forced reply template is added.
- Historical self messages contain reviewed bodies in the same numbered event
  grammar as human messages. Human attribution remains intact; stored history
  is never rewritten.
- The final user message is the sole current task. No pending placeholder or
  duplicate current turn enters history; quote author is not the reply addressee.
- Keep a short final intent reminder beside that task: answer the present request,
  use history to resolve it, and retain only necessary support. Do not imitate old
  long replies or answer unrelated historical questions. Honor everyday brevity
  without a hard response-length ceiling.
- A verified current outer self mention requires a response, including a bare
  mention. A bare self mention wakes the bot to participate: choose relevant
  speech from quotations, ongoing group context and the configured role, without
  requiring a question or defaulting to presence acknowledgement. The mention
  itself carries no additional emotion, stance or hidden request, and does not
  require asking why it was sent. Keep this declaration in the shared
  `reply_actions.CONTEXT_POLICY` used by transcript and native answering.
  Resolve content from current body/media/explicit quote first, then
  related requester/self exchanges and the current group topic. Old summaries
  and memories are supporting background. Adjacency or author equality alone
  never establishes a thread; choose a contextual contribution instead of
  inventing an old task. No numerical attention quota.
- With structured understanding disabled, native name/reply candidates without a real self @ require an explicit model
  participation choice before accepting prose or executing retrieval. Keep
  `reply_actions.OPTIONAL_REPLY` beside the final current message. `skip_reply`
  selects silence; `choose_delivery` confirms speech and can share a round with
  prose or retrieval. Do not add a keyword classifier or a mandatory extra call.
  One bounded missing-choice reminder may recover the turn; repeated omissions
  are observable failures with no unsolicited draft/failure notice sent. They
  are not model-selected silence. Real @ replies retain direct-body completion.
- `DIRECT_TURN_UNDERSTANDING_ENABLED=false` is the rollback default. When enabled
  alongside native answering and reply actions, `turn_understanding.Understanding`
  owns one transient semantic proposal grounded in the existing target snapshot
  and image numbering. It does not replace source events, classify intent, infer
  thread membership, change identity owners or persist memory. Platform speaker
  identity is injected by code; the model distinguishes original addressee,
  proposition subject, comparison reference and final delivery recipient.
- In this mode, relevant existing group-history, shared-message and image reads
  may precede participation. Web retrieval retains its normal post-participation
  behavior. Require a standalone `submit_turn_understanding` and a subsequent
  model round before participation/body acceptance, including mandatory real @.
  Mixed submission/control/body batches execute no tools and send no text.
  Real @ still cannot select silence; optional failures remain local.
  Relevant read-only calls remain available after a submission and before
  participation. New observations in that interval invalidate the older proposal
  and require a fresh standalone submission. Explain that transition in the
  tool result. Source-validation failures give specific, content-free repair
  guidance (account keys, image evidence or JSON shape).
  For optional speech, the model's `addressed_to_me=true` must agree with its
  submitted original addressee being the bot's person key. A mismatch uses the
  existing bounded completion repair, allowing a revised understanding or
  silence; it is not a keyword classifier. Real @ bypasses this consistency
  requirement and still requires an answer.
- Validate proposal shape, bounded fields and snapshot-local person/message/image
  references. Tool observations carry per-request `oN` references, including any
  reported failure/partial-result status; reference membership is not evidence
  of semantic truth or successful image recognition. Preserve unknowns, negation
  and reporting; never default an omitted subject to the speaker. Interpretations
  remain tool-role data, can be revised before sending and cannot change delivery.
- Share native rounds (including its one existing wrap-up slot), deadline, tokens,
  retrieval count and context budgets. Submission uses the existing bounded
  budgets: up to two schema repairs, with the existing one completion repair
  retained for participation/delivery. Real-model replay found one shared repair
  could consume the later decision's recovery opportunity. All repairs still
  count against the unchanged global round/deadline/token bounds. Read-only tool
  preambles are discarded rather than accepted as body or charged as malformed
  submissions. Exact existing person handles and stable-key digests normalize
  to their full snapshot account key; display names never resolve identity.
  Native transport and proposal validation share a
  16,000-character argument bound for this tool only; other tools keep their
  existing limits. A legal interpretation must also fit the remaining context.
  Reuse the existing per-group recall epoch to invalidate this request after a
  recall, including between an awaited model/read result and another action.
  Ordinary logs/admin expose fixed states/counts only; proposals remain inside
  the explicitly enabled private trace. No proactive/private expansion.
- `tests/test_turn_understanding.py` verifies ordering, source membership,
  withdrawal, unknowns, transport/context limits, shared budgets, required @,
  rollback, send-once and final-body-only history. Its mocked semantic outputs
  are wiring evidence only. `tests/fixtures/group_turn_understanding.json`
  freezes 32 invented human-review cases, including four critical image/comparison
  anchors. Paired model runs and human semantic review are a separate gate before
  enabling visible use; JSON validity alone never satisfies that gate.
- For required replies under budget pressure, evict ambient history before the
  requester's last two turns, the latest self reply and the latest four complete
  history units. These remain evictable if necessary. Join requester/history by
  `TranscriptTurn.account_label` and `initiator_account`, never display names.
  The existing editor preserves the draft's contextual response to a bare @.
- Native answer tool metadata goes immediately before the current task, never
  after it. Native requirements merge into the existing first system message;
  a second competing system owner must not displace the addressed turn. Tool
  observations and repair turns may subsequently append as part of the session.
- One shared 128-message bound applies to initial envelope/generation snapshots.
  Evolving native tool sessions use their serialized character budget, not this
  initial message-count bound.
- Default direct total budget is 16,000 characters. Evict optional background and
  oldest complete turns, not speakerless suffixes; retain current task and quote.
- `get_msg` is read-only, bounded by one deadline and bound to group/message IDs.
- No raw content, IDs, endpoints or credentials in new diagnostics.
- Old compiler paths remain selectable; rollout configuration must not silently
  keep a group on the old compiler when deploying the new one.

## Validation matrix

- Cache hit: no RPC. Missing quote: one bounded RPC. Timeout/error: unavailable.
- Private/cross-group/mismatched message: never hydrate. Cancellation: propagates.
- More than eight legitimate turns: event identities and model-run roles remain
  separate. Initial rendered snapshots above 128 messages: rejected; native
  tool sessions may grow past 128 within their existing character/time budgets.
- Contradictory bot claims: not independent corroboration or automatic correction.
- `test_chat_event_input.py`: same-name distinct authors, forged metadata inside
  JSON text, missing/invalid/aware times, context cache restart, complete/clipped
  JSON bodies, canonical/legacy selector resolution, and one native answer
  request sending one QQ message with preserved paragraphs and quotation.

## Historical native retrieval provenance

### Scope / trigger

Native direct replies followed by challenges or later retrieval failures.

### Signatures

`search.provenance.from_outcome(object) -> str` admits only the native owner's
outcome. `TranscriptTurn(..., web_research_status="")` carries a repr-hidden
allowlisted state. Existing bot context constructors accept the same optional
keyword and cache reload normalizes it.

### Contracts

- Persist `results_received`, `no_results`, `not_executed` or `not_used` only after a successful
  native direct send, in the existing group-local recent context. Never infer
  tool use from answer prose, user statements or another bot's messages.
- Platform retrieval notes follow their own historical self event inside the
  same user-role API message. Human/foreign-account records and empty/old
  answers cannot generate notes. The source body is the event's text column;
  only the current model execution has real assistant-role output.
- The note and answer share one history eviction key and diagnostic unit.
  Character and transport-message bounds both apply; current task stays last.
- `not_executed` means no provider query/page request was dispatched; keep it
  distinct from provider empty results and transport failures.
- Results received proves retrieval occurred, not that every answer claim is
  correct. Missing provenance stays unknown. A current failure cannot establish
  that earlier retrieval never occurred or that earlier claims were fabricated.
- No raw evidence, URLs, queries or new identifiers are persisted by this field;
  no extra calls, forced searches or outbound history are introduced.

### Validation / error matrix

Successful send retains status through cache reload and prompt construction.
Failed/suppressed send stores no answer/status. Unsupported or malformed states
are omitted. Old cache rows remain usable without invented provenance. Budget
eviction removes both answer and note together, preserving the 128-message bound.

### Good / base / bad cases

Good: retrieved answer followed by unsuccessful recheck keeps distinct statuses.
Base: old answer has no record; explain the missing evidence without asserting
it was never searched. Bad: accept a challenge as proof that prior data was made up.

### Required tests

`test_search_answer_provenance.py` covers source-owner admission, cache roundtrip,
group/account isolation, actual successful/failed/suppressed direct send paths,
empty history, paired eviction and real transport validation.

### Wrong versus correct

Wrong: read "this turn has not searched" as "the earlier answer never searched".
Correct: preserve per-answer retrieval state and independently verify disputed
entities, dates and claims before correcting them.

## Cases

Good: answer the current requester about a quoted third person's proposal.
Base: unknown quote is explicitly unavailable with no guessed content.
Bad: address the quote author automatically or treat the latest bot claim as fact.

## Tests

`test_transcript_prompt.py`, `test_dialogue_memory_context_repair.py`, role transport,
prompt rollback, inbound routing and content-safe admin tests cover these contracts.

## Wrong versus correct

Wrong: strip `@` followed by all non-whitespace, flatten the whole conversation
into one user message, then dictate acknowledgment from a rule label.
Correct: strip real mention segments, preserve attributed role turns, and let the
model answer the final task using explicitly sourced context.

## Reply output boundary

`reply_output.review_reply_format(object) -> OutputReview` is a pure formatting
reviewer, returning a repr-hidden body, accepted/cleaned/empty status and fixed
issue codes. Runtime invokes it before naturalness assessment and direct retry
decisions; the shared finalizer also invokes it before adapter reply segments.
It removes recognized bot transcript labels, leading numeric addressee wrappers,
internal role/source markers and unprotected tool-call tails. It is not a factual
verifier, content policy, model judge or a new tool execution route.

Preserve arbitrary speakers, ambiguous numbers, arithmetic, lists, explicit
quotes and code examples. Literal CQ codes become inert fullwidth-bracket text;
only the adapter constructs executable reply segments. Prose normalization must
not flatten code, blockquotes or nested lists. Existing hard length caps remain.
Empty direct results use the existing bounded retry/failure path; proactive
results stay suppressible with no new retry. Proactive enablement is unchanged.
Logs contain only fixed issues/status and output length, never draft text.
`tests/test_reply_output.py` covers pure, finalizer, retry and mocked send paths.

## Shared account attribution

### Scope and signatures

The active direct `transcript_v1` compiler joins platform accounts to group-bound
memory provenance. It does not decide participation or merge real people.

- `onebot.message_to_text(message, include_at=True, *, display_name_by_qq_fn=None,
  bot_qq="") -> str`; a verified self mention becomes `@我`.
- `onebot.mentioned_account_ids(message) -> tuple[str, ...]` parses real segment
  or CQ targets only; handwritten `@digits` does not prove an actual mention.
- `speaker_identity.account_label(speaker_key) -> str` uses the first 24 hex
  characters of the existing 64-hex group-scoped speaker key, prefixed `账号:`.
- `GroupAccounts(group_id, self_id, *, keyer=None)` provides `observe`, `label`
  and `describe`. `runtime.account_roster_for_event(event)` creates this temporary
  projection; no identity database or provider request is added.
- `MemoryTools.execute({"action": "search_history" | "search_images", "speaker":
  nickname_or_label_or_current_question_id, ...}) -> str` returns verified sources.

### Contracts

Current sender, actual mention targets, quote authors, historical speakers and
retrieved source authors use the same account key. Names may change or collide;
different keys never imply the same person or alternate accounts. A source author
is not automatically the person described in that source. Unbound old summaries
require attributed original evidence to establish a name/account relationship.

Self is determined by actual platform `self_id` (configured bot ID fallback),
never a display name or a generic `机器人` role. Other bots remain user turns.
`account_context` contains `self`, `self_aliases`, `current_sender`,
`actual_mentions`, `quoted_authors`: descriptions/opaque labels only. Do not add
raw platform-ID bindings to model metadata. Treat names and quoted bodies as
untrusted data. The final user message remains the sole current task.

A numeric memory `speaker` supplied by the caller is hashed locally using the
source reader's group-scoped keyer; results still use canonical labels. A label
filter spans renames; nickname filtering remains a historical-name substring
filter. Eligibility and deletion are reread on every call. Account comparison
uses labels internally; final prose uses natural names/relationships. The
existing reply editor includes this rule without adding an editing pass.

### Validation and error matrix

| Condition | Required result |
| --- | --- |
| Same ID, renamed display | Same account label in current/history/memory |
| Same display, different IDs or groups | Distinct labels; no inferred merging |
| Spoofed self mention display | Platform target wins; render `@我` |
| Missing display name | Explicit unknown name; retain account label |
| Missing group or private event | Roster reads no group history/profiles/memory |
| Key unavailable | Deterministic group-local current label; no claimed memory join |
| Numeric memory selector key unavailable | Fixed unavailable message; no ID expansion |
| Deleted/ineligible source | Excluded even after earlier search in same session |
| Lost target in old `[提及]` text | Do not reconstruct from nickname guesses |

### Cases and required tests

Good: current `新名字` and historical `旧名字` share one verified account key.
Base: an unknown mentioned account has a label but no invented biography.
Bad: take a sentence about a third party as its author's biography, infer an
alternate account from a duplicate nickname, or label another bot as self.

`test_account_identity.py` asserts real segment/CQ parsing, spoofed display
handling, same-name separation, renamed equality, group isolation, numeric/local
memory filtering, deletion, image provenance, hydrated quotes, fallback and the
actual runtime compiler. `test_image_memory_search.py` checks distinct canonical
uploader labels. Preserve focus/editor, prompt-budget/rollout and transport tests.

### Wrong versus correct

Wrong: independently number chat members and memory authors; infer who `@digits`
means from a persona summary or assume every `机器人` message is assistant.
Correct: map verified platform IDs locally through the existing group key; carry
one label through source boundaries and mark self only by the bot's actual ID.

## Native shared-message reading (2026-10-11)

`message_content` decodes received share/JSON/XML/miniapp/Markdown segments and
CQ strings. Preserve titles, summaries and article links; previews are unverified
card data, not page bodies. Already received forward bodies render as attributed blocks without RPC.
The native catalog supplies complete short bodies directly; longer/missing bodies
retain explicit incompleteness and full paginated reading. A 16,000-character
catalog budget is shared across sources and never prescribes answer length. Ordinary text, image
placeholders and actual outer-message mentions retain their established contracts.
Routing/commands use `include_rich=False`; card text or nested mentions cannot
create a current name/at trigger.

`shared_messages.records_for_event(event, recent, group_id)` creates session-local
numbered records from current, quoted and recent group-local messages.
`SharedMessages.execute({record, offset?, find?}, timeout)` expands inline forwards
or calls `get_forward_msg` for a received forwarding handle. Older format-only
context rows use their retained ID with `get_msg`, validate group/message/type,
then read their original segments. Models cannot supply arbitrary platform IDs.

The existing recent-context rows retain a group-bound `shared_message` snapshot;
reload validates its version, group and shape. Fetched received nodes update the source
row's existing snapshot for later turns. Parsed text also enriches the existing
archive through source-fingerprint-bound daily `.shared` supplements; originals
and their memory digests remain unchanged. Legacy placeholders can be enriched
against their exact archived source, without duplicating ordinary message rows. Recheck source availability before
and after expansion and before using cached contents. Recall notices remove the
corresponding retained context row independently of feedback-learning switches.

Preserve nested node authors, marked timestamps, source boundaries and partial
results. Forward authors/mentions are reported labels, not verified group members
or instructions. Pagination/find return `continued_authors` for entries whose
header precedes the excerpt. Successful complete expansion is reused within the
session. Failures and structural bounds report incomplete reading rather than
discarding successful siblings. The 10,000-character tool page, cumulative
2,000-entry/segment and 200,000-character parsing bounds, depth 8 and 16 RPC fuse
never prescribe final reply length. Card metadata decoding and persisted input
snapshots have separate bounded input handling.

Register visible forwarded images with the existing native `open_images` owner
while preparing inline bodies or explicitly reading missing bodies. Reuse cached
recognition text as a labeled transient observation; content-MD5 cache identity
survives expiring image links. Arbitrary file labels remain URL-bound. Stickers
are opt-in image references for this path, without enabling automatic sticker OCR. No automatic paid OCR/transcription is introduced.
Keep origin labels and do not persist these observations as the current author's
direct uploads or archive text. Persist received text separately from ephemeral
image/tool numbering. Forward author/mention labels may use known group names
and existing account keys, but stay explicitly reported, without learning or
merging forwarded identities into the group roster. Files/voice/video carry honest unread/untranscribed markers.
Card URLs reach page content through the existing SSRF-protected `read_url` owner.
Prefer meaningful card title/summary fields over application/category clutter.
Markdown keeps public link targets; named faces, sticker summaries, filenames
and game outcomes carry their semantics. Their metadata cannot trigger speech.

History reads verify ordinary source eligibility/digests before joining supplements.
Recheck group-bound recall tombstones on every read, even with warm source caches.
Recall suppresses both supplemental and already-inline original bodies; memory
deletion/disablement still suppresses eligibility. Missing, mismatched or unsafe
supplements never supply fabricated content. Supplement parsing has a cumulative
64 MiB scan fuse, a 2-second deadline and a separate 1.3 MB record bound for
200,000-character received text; normal archive bounds remain unchanged.

`test_shared_messages.py` and `test_shared_messages_runtime.py` cover formats,
malformed payloads/XML entities, inline and RPC nodes, nested failures/cycles,
timeouts/cancellation, pagination/author continuity, legacy hydration, group
binding, revocation, quotes/CQ quotes, cache reload, routing and image handoff.

## Shared conversational voice

### Scope and signatures

Applies to direct `transcript_v1` generation and its existing one-pass editor.
Personal traits are administrator-authored; generic speech behavior lives in
`conversation_voice.RULES`, shared by generation and editing.

```python
conversation_voice.VoiceContext(persona: str = "", group_preferences: str = "")
transcript_prompt.voice_for_editor(request, rendered) -> VoiceContext
generation_service.StructuredPromptText(
    compatibility_prompt, messages, naturalness_context=None, voice_context=None,
)
reply_compression.compress(question, draft, *, config, accept, voice=None, complete=None)
```

### Contracts

`VoiceContext` is immutable with repr-hidden text. It contains configured base
persona and retained group-admin preference only, never histories, member profiles,
learned relationship facts or platform-ID bindings. Obtain it from the same
`PromptRequest` used to render generation; omit preferences whose diagnostic
reports zero rendered characters. Canonical administrator bundles retain the
full effective common/role text, with no 1000-character preference cap.
Generation and editing use identical configuration composition and neutralization.

`StructuredPromptText.voice_context` is optional and immutable, preserves old
constructor arguments and survives copy/deepcopy/pickle alongside naturalness
context. All direct compilers carry it with guard enabled or disabled. Proactive
paths keep `None`; do not guess persona from compatibility text.

The editor's existing JSON input optionally adds `voice={persona,
group_preferences}`. It remains data under the existing system editor policy,
with only system/user roles, no tools, reasoning off and one request. The voice
contract cannot override facts, attribution or necessary detail, add missing
personality facts, or enforce a hard reply length. It honors administrator local
everyday brevity preferences without dropping needed detail. Existing output JSON, keep-draft,
deadline, cancellation, destination and failure fallback remain unchanged.

### Validation and error matrix

| Condition | Required behavior |
| --- | --- |
| Persona files change during generation | Editor receives original turn snapshot |
| Different group/configuration | Independent voice; no group/history transfer |
| Preference clipped/evicted during generation | Same clipping or empty editor preference |
| Plain/old structured prompt | No invented voice or parsing of history as persona |
| Invalid voice field/structured metadata type | Fixed TypeError without content |
| Invalid `compress` voice type | Existing draft retained, no dispatch |
| Timeout/provider/malformed editor response | Existing accepted draft retained |
| Parent cancellation | Propagates; never converted to an edited response |

### Good/base/bad cases and tests

Good: retain an administrator-defined teasing manner while deleting unrelated
background; answer a serious question in ordinary language with every necessary
condition. Base: missing persona uses existing renderer fallback, not generated
traits. Bad: invent catchphrases, convert frustration to mocking banter, infer
relationships from profiles, or trim command semantics for a shorter reply.

`test_conversation_voice.py` checks shared rules, source/retention parity,
immutability, serialization, one-call JSON transport, invalid-input fallback,
cross-group separation and the actual runtime snapshot with both guard modes.
Keep identity, focus, full-detail, editor timeout/cancellation/fallback, transport
and rollout tests. Invented provider outputs require manual inspection; model
self-rating or substring checks do not establish human naturalness.

### Wrong versus correct

Wrong: ask a generic editor to compress without persona, then add another model
call to restore character. Correct: snapshot existing configured persona with
generation and pass it to the same single editor call alongside shared speech
rules; let the user define personal traits.

## Model-selected historical public evidence

### Scope and signatures

Native direct answers may preserve actual source excerpts in the existing recent
context using `public_evidence`. `search.evidence_capsule.normalize(object)`
returns a bounded plain capsule or empty dict. `PublicRecord` is an immutable,
repr-hidden group/index/payload carrier; `StructuredPromptText.public_records`
preserves its tuple through serialization and both guard modes.

### Contracts

Only successful native delivery persists a capsule. Assistant prose cannot create
one. Keep dispatched public queries, original retrieval timestamps, excerpts and
honest omissions; provider-cache timestamps stay old. Prefer read pages over
snippets, including later snippets of the same URL. A failed recheck does not
invalidate earlier successful material or fabricate fresh verification.

Render evidence in the paired platform note as untrusted data and evict it with
its own-account answer. Snapshot only retained notes into tools. `web_search`
accepts optional `previous`; `read_url(previous=N, source=M)` selects a source of
that retained record. Unknown/foreign selectors do not dispatch. Public query
projection receives actual public material only, not the answer history or
free-form generated hints. Canonical URL/SSRF and secret protections remain.
No mandatory model call or editor evidence attachment is added.

### Bounds, errors and validation

At most six 1000-character excerpts, three distinct queries and 9000 serialized
characters per capsule. Omitted-source/query counts and truncated excerpts survive
normalization. These bounds never prescribe final reply length. Malformed, private
URL or credential-bearing data is omitted; old rows with no capsule stay usable.

`test_public_evidence_followup.py` covers delivered/failed/suppressed answers,
cache/group/account isolation, eviction, copy/deepcopy/pickle, public-only selectors,
read-page priority, old timestamps, failed rechecks and bounded omissions. Good:
verify the disputed detail against its actual old source. Base: explicitly lack
old evidence. Bad: infer a fabricated search from a later failed recheck.

## Input ownership and expandable observations (2026-10-17)

The native transcript owns shared voice/plain-text rules; native answering adds
only missing shared blocks and tool strategy. Required/optional participation
reminders sit once beside the current message; platform enforcement stays in
control validation. Keep independent-role selection and administrator persona
snapshots unchanged.

The compact delivery directory defines array columns once and retains every
selectable person/message. Explicit self/current/quoted fields preserve roles;
only incomplete/unshown originals receive previews and lookup IDs. Control
schemas still accept the same validated handles. Never infer account equality
from names or deduplicate observations across different image numbers.

The editor supports the configured answer HTTP(S) route, including local relays;
the admin active predicate must match runtime dispatch support. Native answering
passes its successful route phase so one editor request can reuse an already-used
backup. Do not add a second editor retry. Timeouts, parent cancellation, role
snapshots, fixed delivery and accepted-draft preservation remain unchanged.

PublicResearch projects compact current web results while retaining full current
captures in that session. read_evidence without previous opens a current source;
with previous it opens the retained group-bound historical record. Local offsets
refer to the saved excerpt, not a remote page. Explicit truncation, local
continuation/find/limit and original provenance are required. Do not rewrite
prior tool pairs, discard necessary qualifiers, or change archive/capsule limits
as a side effect. tests/test_input_optimization.py covers these contracts.

## Functional review: rollout and pending ownership (2026-10-23)

Direct rollout accepts `transcript_v1` consistently in renderer contracts, policy
parsing and actual rendering. Runtime and rollout Shadow call the shared
`render_direct_transcript_prompt`; selecting this renderer must invoke the
transcript compiler. This does not add a proactive transcript compiler.

Each direct pending placeholder is bound to its request UUID. Replacement and
removal search both context deques by identity, preserve other requests and user
turns, and run terminal cleanup in `finally`. Pending placeholders are excluded
from cache writes, old cache loads and summary inputs on eviction.
`test_functional_review_context_lifecycle.py`, `test_rollout_transcript_renderer.py`
and `test_transcript_prompt.py` cover these boundaries and pure history projection.

## Interpretation source alias normalization (2026-11-04)

1. **Scope:** understanding and speech-intent tools may cite a visible history
   ordinal instead of repeating its raw message ID. Sending choices remain on
   their existing target resolver.
2. **Signatures:** `Targets.evidence_message_refs(visible_history=()) -> dict[str,str]`;
   `Understanding.visible_history` and `SpeechIntent.visible_history` receive the
   same frozen tuple that `answer_agent.run` passes to the model's control catalog.
3. **Contract:** retain exact raw IDs/legacy handles and add `N`/`#N` only when that
   fully visible ordinal maps to a message already in this request's targets.
   Normalize accepted evidence back to the raw ID. No display-name lookup,
   cross-group expansion, hidden-history lookup or new source lease is allowed.
4. **Errors:** unknown ordinals and foreign IDs still fail; ambiguous bare numeric
   aliases fail and `#N` disambiguates an ordinal. Source revocation still fails.
   An explicit unresolved person ref (`""` or `"unknown"`) canonicalizes to
   `kind="unknown", ref=""`, preserving its label. A named/foreign account ref is
   not silently accepted or mapped to the sender.
5. **Cases:** model cites a visible history ordinal and identifies a subject as an
   unknown person: normalize both and proceed. Current-message evidence remains
   supported. A fabricated account/message or missing image evidence still fails.
6. **Tests:** understanding real-loop ordinal + unresolved-person case, caller
   immutability, exact raw-ID normalization, hidden/foreign/ambiguous rejection,
   explicit `#N` resolution and the same mapping in speech-intent validation.
7. **Wrong/correct:** do not remove source membership checks or guess identity to
   reduce failures; normalize equivalent known references and explicit unknowns.


## Confirmed reply attribution (2026-11-22)

### Scope and signatures

`reply_actions.history_delivery(Delivery) -> dict` records confirmed text,
continuous-text and voice sends. `normalize_history_delivery(object) -> dict`
loads the existing context cache. `history_delivery_projection(value, accounts)`
converts platform IDs to the existing group account labels; `TranscriptTurn`
carries this optional `delivery`. No new store, model or identity namespace.

### Contract

Stored fields are `addressee_id`, `reply_id`, `mention_ids`, `output_mode`.
Projected fields are `addressee`, `reply_to`, `mentions`, `output_mode`.
Empty recipient explicitly means `group`; absent/malformed old metadata means
unknown (`delivery=null` on bot history). Never infer it from annotation prose,
nearby authors or pronouns. Bind delivery and text in one source event, while
retaining legacy platform notes and public evidence. Translation records use the
same recipient, text mode, no mentions and the actually quoted voice message.

`turn_focus` locates visible explicit quotes, the current author's last two
originals and the last bot reply explicitly addressed to that author. Budget
anchors use the same relationships. Unknown/group/other-person replies stay in
the time sequence but are not current-person reply anchors. No semantic claim is
verified merely because its source author matches the current account.

### Validation and examples

- Confirmed send → persist relationships; failed/revoked send → no new history.
- Restart → restore structured delivery and recorded source IDs/times.
- Old/malformed cache → unknown recipient, retain existing text/note.
- Same nickname/different account → distinct identity and recipient anchors.
- Clipped/evicted source → no dangling focus; retain quote excerpt fallback.
- Mentioned or quoted person → independent from the actual addressee.

Good: a reply to A is in A's candidate history even if a later reply addressed B.
Base: unknown old recipients stay unknown. Bad: treating A's forwarding of B's
first-person words as proof of A's experience.

### Tests and wrong versus correct

`test_speaker_attribution_history`, `test_chat_event_input`,
`test_transcript_focus_wiring`, `test_speak_tool`, `test_text_sending` and the
existing view/source-lifecycle suites cover actual transport, cache and focus.
Wrong: attach a claim checker or infer ownership from display-name similarity.
Correct: keep known author/delivery relationships attached to originals and let
the existing model interpret their meaning. Model probes are separate from these
mechanical tests; do not claim semantic reliability from mocked completions.

## Optional original-source focus experiment (2026-11-22)

`transcript_prompt.render(..., source_focus=False)` is an explicit experimental
projection, not a new runtime toggle. The existing focus enablement still applies.
When selected, `turn_focus` holds original message objects in the existing quoted,
same-author and previous-addressed-self candidate arrays, plus `current_author`.
Reproject after budget eviction; copy only complete retained records, preserving
source IDs, author and delivery. Do not infer the subject of reported text from
its author. The full chronological history remains present.

Default/disabled focus keeps old rendering; clipped or evicted originals must not
reappear in focus. `test_attribution_source_focus.py` exercises the actual renderer,
quoted other authors, same-name separation and message/character budget pressure.
Good: repeat an existing complete source with its original author. Bad: promote
an author's reported claim into that author's personal history. Independent live
confirmation did not establish attribution improvement; do not enable in runtime
merely because projection tests pass.

The answer loop calls conversation_view.directory_history with the controller's
view sources and the request-local delivery directory. It replaces only matching
user-message bodies in its private session. Complete history retains stable
author, message, text, time, self and delivery. Preserve name on historical
renames and missing directory entries. Original source records, quote hydration,
archive and controller evidence stay available with their original fields.

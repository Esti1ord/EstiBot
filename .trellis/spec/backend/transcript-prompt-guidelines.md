# Direct transcript prompts

## Scope

Applies to `transcript_v1`, quote hydration and multi-turn role transport.

## Signatures

`transcript_prompt.render(PromptRequest, tuple[TranscriptTurn, ...], *, account_context="")` returns a
`RenderedPromptEnvelope`. `reply_resolution.hydrate_quotes(event, cached=..., fetch=...)`
mutates only the current event's quote metadata and returns a fixed status.

## Contracts

- Fixed policy/persona precedes untrusted profiles and auto-memory; auto-memory is
  explicitly unconfirmed. Chronological history uses actual user/assistant roles.
- Historical assistant messages contain reviewed bodies, not numbered speaker
  wrappers. Human attribution remains intact; stored history is never rewritten.
- The final user message is the sole current task. No pending placeholder or
  duplicate current turn enters history; quote author is not the reply addressee.
- Keep a short final intent reminder beside that task: answer the present request,
  use history to resolve it, and retain only necessary support. Do not imitate old
  long replies or answer unrelated historical questions. No preset response length.
- Native answer tool metadata goes immediately before the current task, never
  after it. Native requirements merge into the existing first system message;
  a second competing system owner must not displace the addressed turn. Tool
  observations and repair turns may subsequently append as part of the session.
- One shared 128-message bound applies through envelope, generation and HTTP.
- Default direct total budget is 16,000 characters. Evict optional background and
  oldest complete turns, not speakerless suffixes; retain current task and quote.
- `get_msg` is read-only, bounded by one deadline and bound to group/message IDs.
- No raw content, IDs, endpoints or credentials in new diagnostics.
- Old compiler paths remain selectable; rollout configuration must not silently
  keep a group on the old compiler when deploying the new one.

## Validation matrix

- Cache hit: no RPC. Missing quote: one bounded RPC. Timeout/error: unavailable.
- Private/cross-group/mismatched message: never hydrate. Cancellation: propagates.
- More than eight legitimate turns: roles preserved. More than 128: rejected.
- Contradictory bot claims: not independent corroboration or automatic correction.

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

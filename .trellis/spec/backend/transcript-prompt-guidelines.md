# Direct transcript prompts

## Scope

Applies to `transcript_v1`, quote hydration and multi-turn role transport.

## Signatures

`transcript_prompt.render(PromptRequest, tuple[TranscriptTurn, ...])` returns a
`RenderedPromptEnvelope`. `reply_resolution.hydrate_quotes(event, cached=..., fetch=...)`
mutates only the current event's quote metadata and returns a fixed status.

## Contracts

- Fixed policy/persona precedes untrusted profiles and auto-memory; auto-memory is
  explicitly unconfirmed. Chronological history uses actual user/assistant roles.
- The final user message is the sole current task. No pending placeholder or
  duplicate current turn enters history; quote author is not the reply addressee.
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

# Phase 1: Typed Prompt Envelope and Trust Boundaries

## Objective

Introduce a provider-neutral typed prompt/message envelope that separates stable
instructions, trusted administrator configuration, dynamic task state, untrusted
chat/media/search data, style, and output contracts without changing production
reply semantics yet.

## Requirements

1. Add typed prompt-envelope/message-role contracts for:
   - hard invariant policy;
   - stable identity;
   - future reply brief placeholder;
   - trusted administrator preferences;
   - untrusted current, quoted, recent, and summary chat data;
   - untrusted search and media evidence;
   - dynamic style card;
   - output contract.
2. Preserve prompt-section diagnostics as metadata, but provide a renderer that
   does not expose source/priority explanation prose to the model.
3. Extend provider-neutral generation/model request contracts to carry structured
   `system` and `user` messages where supported.
4. Keep a safe single-user-message compatibility renderer/adapter with equivalent
   precedence and semantics for providers that require it.
5. Treat every chat, summary, profile-derived dynamic value, media result, and
   search result as untrusted data. Escape/neutralize envelope boundary/control
   tokens consistently, including `<SILENT>` where it could alter behavior.
6. Encode one precedence contract in code:
   hard invariant > current task/facts > current conversation state > stable
   identity > group style > per-user preference > old summaries.
7. Keep current direct/proactive prompt builders and runtime behavior available as
   the production default. The new envelope remains compatibility-equivalent and
   is not a Phase 3 social rewrite.
8. Keep the bridge independent of Hermes and do not add provider/network/runtime
   dependencies to pure prompt contracts.
9. Diagnostics, logs, admin output, and exceptions remain metadata-only and
   content-safe.

## Tests and gates

- Typed envelope construction, ordering, role rendering, compatibility rendering,
  truncation, copy/mutation safety, and invalid-input handling.
- Boundary/control injection attempts from every untrusted source.
- Direct/proactive rendering equivalence for required factual, search, silence,
  persona, and output semantics.
- Model-client request tests for structured roles and legacy compatibility.
- Prompt naturalness baseline does not regress; production prompt tests, strict
  search evaluator, and full suite remain green.
- No live model, network, OneBot, QQ, or private runtime-data access.

## Rollback

Keep the legacy renderer/model-request path selectable until Phase 3 proves the
new compiler. Reverting the selection must not require data migration.

## Non-goals

- Do not implement `ReplyBrief` classification (Phase 2).
- Do not shorten/rewrite the social prompt policy (Phase 3).
- Do not implement learned style storage or injection (Phase 4+).


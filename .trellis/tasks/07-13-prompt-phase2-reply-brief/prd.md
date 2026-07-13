# Phase 2: Conversation State and ReplyBrief

## Objective

Add a pure deterministic conversation-state layer that decides the appropriate
social action before wording, produces a typed bounded `ReplyBrief` for direct and
proactive paths, and replaces context-blind hash-selected style hints with
reply-act-aware defaults.

## Required contracts

`ReplyBrief` must represent at least:

- `mode`: answer, acknowledge, banter, comfort, clarify, disagree, or proactive;
- `addressee`: current sender, quoted sender, group, or unknown;
- bounded normalized topic label;
- `stance`: direct, tentative, playful, empathetic, or neutral;
- `detail`: fragment, one sentence, or short explanation;
- `social_risk`: low, medium, or high;
- `fact_mode`: local context, stable knowledge, searched, or uncertain;
- `continuity`: new topic, continuation, correction, or callback;
- bounded confidence/reason metadata suitable for content-safe diagnostics.

## Requirements

1. Add a pure `conversation_state` module with typed immutable input/state/brief
   contracts and no runtime, provider, storage, network, model, or Hermes imports.
2. Reuse canonical mention/quote/author/context/search signals supplied by callers;
   do not duplicate OneBot parsing or search classification inside the module.
3. Deterministically derive active-speaker/addressee, topic continuity,
   question/statement/joke/vent/correction signals, emotional temperature, and
   recent bot participation from bounded typed inputs.
4. Direct path always yields a sendable reply mode. Proactive path yields a brief
   only for a genuine insertion point and otherwise a typed silence decision.
5. Low-confidence intent/addressee resolution must fall back to neutral/unknown or
   clarification rather than inventing a person or relationship.
6. Replace `style_hint_for()` hash randomness with reply-act-aware positive style
   guidance. Comfort must not receive teasing guidance; banter may; technical
   answers may request short explanation; simple answers should stay short.
7. Insert the typed brief into the Phase 1 prompt envelope's conversation-state
   layer. Legacy behavior must retain a rollback/config path until Phase 3.
8. Search policy remains authoritative for fact mode. Conversation state consumes
   only a typed result such as no-search/searched/uncertain and never performs or
   requests search.
9. All diagnostics are enums/counts/booleans/confidence bands only. Do not log or
   expose topic text, chat content, names, IDs, reply text, or reasons containing
   source content.
10. No additional model call is allowed in this phase.

## Required tests

- Multi-speaker attribution and quoted/current addressee precedence.
- Reply to bot, continuation, callback, correction, and topic switch.
- Simple/factual/technical questions, joking/banter, venting, comfort,
  disagreement, ambiguity/clarification, and sensitive/high-risk fallback.
- Proactive insertion and correct silence, including recent bot participation.
- Bounded hostile inputs, exact types, invalid enums, mutation/copy/pickle, and
  content-safe repr/errors/diagnostics.
- Direct/proactive shared resolver and no parallel style-hint implementation.
- Prompt envelope placement and legacy rollback behavior.
- Naturalness baseline improves or remains at gate; strict search evaluator and
  full suite stay green.

## Rollback

A runtime/config selection can restore the legacy response strategy/hash hint
without reverting stored data; this phase introduces no persistent learning data.

## Non-goals

- Do not shorten the full prompt policy beyond inserting the brief (Phase 3).
- Do not add group/user learned style storage (Phase 4+).
- Do not use an LLM classifier.


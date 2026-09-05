# Automatic Fact Extraction Architecture

## Existing execution patterns

The runtime already demonstrates two relevant patterns:

- context compaction can run as a bounded asynchronous task and call the existing text generator without delaying the incoming message path;
- style learning schedules bounded per-message background work with pending-task limits, timeouts, group isolation, fixed status counters, and fail-open callbacks.

Fact extraction should reuse those ownership patterns but must have an independent queue, budget, configuration, and storage owner. It must not share the reply queue or consume the planner Shadow result as a mutable input.

## Options

### A. Asynchronous background semantic extractor (recommended)

Every eligible non-bot group message creates a bounded extraction candidate after allowlist, deduplication, archive acceptance, and message normalization. A separate background worker batches nearby turns and asks the existing text model for strict structured candidate claims.

- Captures messages even when the bot does not reply.
- Adds no reply latency.
- Can understand relations, corrections, uncertainty, jokes, and third-party claims better than regular expressions.
- Adds provider cost and requires strict capacity, timeout, schema, privacy, and retry limits.

The model output is only an untrusted extraction proposal. Local validation, confidence recomputation, secret rejection, deduplication, contradiction handling, and transaction commit remain deterministic code.

### B. Piggyback on reply generation

Ask the normal generator to return both reply text and extracted facts.

- Avoids an extra model call on turns where the bot replies.
- Couples user-visible reply reliability to learning schema.
- Misses most passive group messages.
- Makes generation, learning, and prompt experiments inseparable.

This conflicts with the program single-variable and one-call response contracts.

### C. Local deterministic extraction only

Use patterns and parsers to extract names, preferences, relations, and explicit copular statements.

- Zero remote calls and predictable latency.
- Poor recall for natural Chinese group chat, omitted subjects, jokes, corrections, and multi-turn claims.
- Repeats the same shallow-rule limitation that motivated the dialogue planner refactor.

Local rules remain useful as high-precision prescreen and secret/sensitivity rejection, not as the only extractor.

## Recommended pipeline

```text
accepted inbound group message
  -> bounded candidate prescreen
  -> per-group background queue
  -> short batching window
  -> asynchronous semantic extraction
  -> exact structured-output validation
  -> deterministic secret rejection
  -> deterministic FactObservation construction
  -> transactional consolidation/confidence recomputation
  -> content-safe aggregate observation
```

## Isolation and capacity

- Dedicated feature flag and explicit production group allowlist.
- Separate global and per-group pending limits.
- At most one active extraction batch per group.
- Bounded messages, characters, claims, output characters, and provider deadline.
- No retry in the first Shadow; failure records a fixed reason and drops the batch without affecting replies.
- Bot messages, commands, duplicates, disallowed groups, raw media locations, and credential-like content are excluded.
- Service shutdown drains only for a bounded period and otherwise cancels without corrupting committed facts.

## First implementation boundary

The extractor should initially write only to a temporary/invented store or a default-off Shadow database that has no prompt consumer. Production fact use at confidence >= 0.60 is a later independently gated switch.

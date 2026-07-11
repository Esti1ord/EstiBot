# Use Direct API for All Bot Text Generation

## Goal

Stop using Hermes CLI as the QQ bot's text-generation agent. Every model-backed
text flow must call the configured OpenAI-compatible API directly.

## Requirements

- Add `TEXT_MODEL_TRANSPORT=http` as a strict text transport mode.
- In strict HTTP mode, primary text generation must never execute
  `hermes chat`, bootstrap/continue a Hermes session, or compact a Hermes group
  session.
- Direct replies, proactive replies, context summarization, content analysis,
  and all other callers of the shared text generation functions must use HTTP.
- A primary HTTP failure may only try the configured HTTP fallback.
- Missing primary or fallback HTTP URL/API configuration must return a safe
  low-cardinality failure reason; it must not silently fall back to CLI.
- Effective Hermes group sessions must be disabled in strict HTTP mode.
- Preserve existing model/provider/URL/API values and current visible failure
  messages.
- OCR/image provider routing is out of scope and remains independently
  configurable, including the current Hermes OCR adapter.

## Acceptance Criteria

- With `TEXT_MODEL_TRANSPORT=http`, tests prove no text path invokes
  `subprocess.run` for Hermes CLI.
- Primary, fallback, direct, proactive, and summary text paths use HTTP helpers.
- Missing HTTP configuration produces a safe error and no CLI call.
- Runtime/admin session state reflects that group sessions are disabled.
- Local `.env` enables strict HTTP mode and current primary/fallback/direct HTTP
  configs remain complete.
- Full tests pass and the restarted service is healthy.

## Definition of Done

- Focused and full tests pass.
- README and `.env.example` document strict HTTP text mode.
- No secret values enter tracked files or logs.
- Service is restarted and health verified.

## Technical Approach

Add a normalized text transport field to `ModelRoutingConfig`. Keep existing
CLI helpers for compatibility and non-text administrative/session code, but
gate text primary/fallback execution before those helpers. In strict HTTP mode,
configuration errors are structured failures rather than fallback triggers to
Hermes CLI.

## Decision (ADR-lite)

**Context**: HTTP was already preferred when fully configured, but `auto`
behavior could silently use Hermes CLI during configuration drift.

**Decision**: Use an explicit strict `http` transport in the local deployment,
while retaining an `auto` compatibility mode for other installations.

**Consequences**: Text generation can no longer recover through Hermes CLI.
Provider/API outages rely on the configured HTTP fallback and then the existing
safe user-facing failure path.

## Out of Scope

- Replacing the OCR Hermes adapter.
- Removing all Hermes CLI/session maintenance code from the repository.
- Changing prompts, reply routing, model names, URLs, or credentials.

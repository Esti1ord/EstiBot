# Categorized reply failure notices

## Goal

Replace the generic fuel metaphor with a brief, accurate explanation of the
actual failure category. The user has resolved the official API balance issue;
do not investigate billing or change model routing.

## Requirements

- Use fixed Chinese explanations for context capacity, output-token budget,
  round budget, timeout, understanding/format validation, empty model output,
  connectivity/configuration and internal errors.
- Preserve the classified reason through final send and the existing context
  annotation. Unknown errors use a safe generic message, never raw exception text.
- Continue detecting exact error-notice echoes, including the historical notice.
- Keep quote/@ envelopes, one final send, group isolation and optional-speech
  suppression unchanged. No budget, retry, model or participation policy changes.

## Acceptance

- Offline send-path tests distinguish error causes and retain history annotations.
- Unknown provider details cannot enter a notice or its annotation.
- Existing bounded retry, queue drain, cross-group and notice-echo tests pass.
- Deploy after checking idle queues; verify health and OneBot without test messages.
- Preserve unrelated working changes and record a rollback commit.

## Approach

Reuse `reply_processing.py` for fixed messages and reason normalization, with
runtime passing the final reason to the existing notice envelope function.
No new provider request or external service is needed for validation.

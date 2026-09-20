# Small-group memory recall

## Goal

Implement the user's approved memory-first, search-second, vision-third program.
This first checkpoint connects existing episodic retrieval to direct replies in
the new test group. The user also requests less defensive small-group design.

## Requirements

- Reuse the existing episode store, projection, query and prompt compiler.
- Retrieve only for a request about past conversation; do not push old episodes
  into every turn. Do not constrain recalled participants to the asker.
- Use existing EPISODIC_MEMORY_PROMPT_ENABLED and group scope; no new switches,
  model classifier, provider, vector store or tool framework.
- Render bounded dated evidence as untrusted context, distinguish missing,
  ambiguous and unavailable memory without forcing a refusal.
- Keep ordinary/direct replies working when memory fails. Preserve current
  message precedence, deletion semantics, group isolation and secret protection.
- Respect the processing-entry frame when present. Proactive speech stays off.
- Activate learning/projection/recall for the verified test group only after
  tests, without importing another group's memory or restarting NapCat.

## Acceptance

- Invented repository evidence reaches all direct prompt renderers.
- No evidence lookup when disabled, out of scope, or not a recall request.
- Deleted/disabled memory is absent; same-topic other-group records never appear.
- Ambiguous results do not become invented certainty; errors do not block chat.
- Validate actual learning/projection prerequisites separately from retrieval.
- Record unit/integration results and the exact extent of live validation.

## Decision

Use a small direct-recall adapter and one optional prompt section. Rejected for
this stage: a new autonomous tool loop (changes too many variables), replacing
storage (no demonstrated need), and general removal of safety checks. Simplify
by reusing switches/owners and avoiding per-turn remote planning or new gates.

## Scope boundaries

Search, semantic retrieval changes, vision, broad prompt relaxation and unrelated
dirty worktree changes remain separate checkpoints. Existing in-progress recovery
changes are preserved, not silently adopted into this commit. No new root goal is
created. User review follows the first meaningful checkpoint.

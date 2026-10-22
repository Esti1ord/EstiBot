# Phase 6C: one bounded runtime responsibility extraction

Move only recent-context-to-TranscriptTurn projection into transcript_prompt,
which already owns the DTO, provenance and rendering helpers. Runtime supplies
its current bounded window, current-message identity/text forms, bot identity
and group-local account roster. Port lookups, monkeypatchable globals, account
storage, quote hydration, actual compiler selection and bridge:app remain owned
by runtime. No new global namespace facade, dependency framework or routing layer.

179 regressions pass across transcript/focus/rollout, delivery actions, provider
transport, direct queue lifecycle and context. This is a pure responsibility
move; no behavioral improvement is claimed from moving code. Production, offline
and frozen research boundaries are documented in the adjacent boundary map.
Frozen source/artifact identities are untouched; nothing was deleted as dead
research code. No branches/worktrees are pruned without proven clean state.
No deployment/commit. Stage-relative patch reverse-check passed.

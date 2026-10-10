# Review WeiJing conversational voice and persona

## Goal

Implement a shared conversational-voice contract for direct generation and the
existing final editor, informed by the completed WeiJing comparison. Preserve
Esti's configured persona; new personal traits and persona content belong to the user.

## Known requirements

- The user finds current replies overly formal and lacking group-member voice
  and the bot's own characteristics.
- Earlier preferences remain: model-selected detail, no preset reply length and
  no avoidable additional provider call/latency.
- Examine persona, tone rules, final-turn instructions and output/editing paths.
- Distinguish confirmed source behavior from hypotheses about model behavior.
- Preserve the completed identity/focus fixes and unrelated worktree changes.

## Acceptance

- [x] Pin the inspected WeiJing source and identify the exact voice owners.
- [x] Describe concrete tone/persona differences in the current runtime.
- [x] Recommend a scoped change without fixed length or extra editing stages.
- [x] Store content-safe findings and present the result in Chinese.

## Scope and open questions

The user approved implementation on 2026-10-10. Improve ordinary speech behavior
and pass the configured persona snapshot to the same editor call. The user will
define personality/likes/catchphrases/relationships; retain all existing persona
files until those choices arrive. An asynchronous persona question is pending;
technical implementation can proceed independently. Reuse base/group persona
sources, with no extra planning/generation/edit stage, no fixed reply length,
no private/proactive enablement and no participation/tool/identity change.

## Implementation acceptance

- [x] Generation and editing share explicit conversational speech rules.
- [x] Editing sees only the configured persona used for this turn, not histories,
      member profiles, platform-ID bindings or a later group's configuration.
- [x] Persona remains immutable/repr-hidden in structured prompt metadata and
      survives copy/serialization; no content-bearing diagnostics are added.
- [x] Existing focus, factual qualifiers, full technical detail, account identity,
      one-call editor deadline/cancellation/fallback and transport checks pass.
- [x] Provide the actual existing editable persona paths without inventing traits.
- [x] Record controlled invented cases, human-review limits, deployment and rollback.

## Research references

- `research/conversational-voice.md` — source comparison and recommendations.

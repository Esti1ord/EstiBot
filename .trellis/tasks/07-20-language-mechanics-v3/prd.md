# Git-index-compatible language mechanics v3

## Goal

Create a new, non-retry language-mechanics evidence chain that can reach a
tracked selection evaluation in a normal Git repository containing a
structurally valid cache-tree `TREE` index extension, while preserving the
Phase-16 canonical, fixed-decision, aggregate-privacy, receipt-first, exact-once,
no-retry, and retained-negative-result principles.

## What I already know

- Phase-16 completed as a retained negative lifecycle, not a successful authored
  selection/final study.
- Its unique source-bound attempt retained one receipt and one
  `selection:source_index` failure before any selection operation.
- The real selection and final partitions were never constructed, opened, read,
  hashed, or decoded by the tracked owner.
- The failure came from rejecting a valid v2 index `TREE` extension after 953
  entries, not from canonical JSON or language mechanics.
- The Phase-16 receipt permanently forbids repairing and rerunning that owner.
- Git's official format uses an 8-byte extension header and permits uppercase-
  leading optional extensions to be ignored after structural framing.

## Assumptions

- V3 is a new versioned research question, not a bypass or retry.
- V3 will use new module/schema/artifact/receipt/result/failure identities.
- To avoid semantic reuse disguised as a new attempt, v3 authored partitions
  will use new text, tokens, fingerprints, bytes and hashes.
- The first v3 MVP will support index versions 2/3 and zero-or-one structurally
  valid `TREE` extension only; every other extension fails closed.
- The existing Unicode-preserving canonical owner may be reused only through an
  exact pinned owner/blob/conformance contract; no new serializer is introduced.

## Requirements

### New evidence identity

- Define v3 fixture, manifest, study, selection, final, receipt, failure and
  result schemas/domains.
- Create new authored development/selection/final partitions with no v2 text,
  token, fingerprint, canonical-byte, hash or Git-blob reuse.
- Preserve the six L00/L10/L01/L11/LX/LM conditions and fixed participation,
  action, addressee, fact, search, persona, privacy and silence contracts unless
  a standalone protocol preregisters a changed construct.

### Git index compatibility owner

- Implement an invented-input-only parser/conformance owner before v3 fixture
  authoring or tracked wrapper implementation.
- Accept exactly index versions 2 and 3.
- Accept no extension or exactly one correctly framed `TREE` extension after all
  entries.
- Validate checksum, full 8-byte header, unsigned declared length, payload/checksum
  boundary, multiplicity/order, entry stage/mode/path/blob and exact related scope.
- Reject unknown, duplicate, truncated, overflowing, trailing or unsupported
  structures with fixed content-free codes.
- Do not parse or expose cache-tree payload content; structural validation is
  sufficient for source cleanliness.

### Evaluation and access discipline

- Freeze fixtures before evaluator implementation.
- Ordinary tests may read development only after fixture freeze.
- Selection/final tests use invented temporary/in-memory payloads and hostile
  spies, never real future partitions.
- Publish a durable receipt before the first future-partition locator, index
  related-entry lookup, path/stat/open/read/hash/decode action.
- Reuse one authorized in-memory partition payload for all identity checks and
  deterministic evaluator replay.
- Retain pass, false-gate, or execution-error evidence exactly once; no retry.
- Final remains unauthorized unless a committed tracked selection result passes
  every preregistered gate.

### Claims and privacy

- Emit aggregate-only evidence with literal exact read-only regressions.
- Keep model/runtime/search/QQ/network/process/private-input counts zero.
- Distinguish authored mechanics, model generation, human preference and
  production effect evidence.
- Preserve the Phase-16 receipt/failure unchanged and reference it only by
  committed aggregate identities.

## Acceptance Criteria

- [x] Standalone v3 protocol freezes the new question, schemas, identities,
      parser policy, gates, seeds, access order and commit sequence.
- [x] Invented index conformance covers every required positive/hostile vector
      and is committed before fixture authoring.
- [x] New v3 fixtures are structurally isolated from v1/v2 and frozen before
      evaluator implementation.
- [x] Development evaluator and deterministic replay pass without any future-
      partition access.
- [ ] Locked selection owner is independently checked with authorization false.
- [ ] Constants-only source-freeze contains no mechanic/parser/gate change.
- [ ] One tracked selection attempt retains result or content-free failure.
- [ ] If selection passes, one separately authorized final attempt retains its
      result or failure; otherwise final remains absent and unauthorized.
- [ ] Read-only regressions pin exact artifacts and forbid active owners.
- [ ] Focused, repository-safe, compile, documentation, Trellis and diff checks
      pass with future-partition fixture tests explicitly excluded until allowed.
- [ ] Every material implementation/experiment has a standalone research record.
- [ ] Completion audit distinguishes lifecycle completion from substantive
      mechanics/human/runtime success.

## Definition of Done

- Protocol, parser conformance, fixtures, evaluator, tracked evidence, specs and
  completion audit are independently committed in the preregistered order.
- A valid retained selection outcome exists for the new v3 identity.
- Final evidence exists only if selection passes; no bypass/retry path exists.
- All negative evidence and limitations remain visible.
- No real chat, private identifiers, prompts, URLs, search evidence or production
  runtime data are consumed.

## Decision (ADR-lite)

**Context**: Phase-16 failed after receipt because its exact index parser rejected
Git's valid `TREE` extension. A broad generic extension policy would improve
compatibility but expand the preregistered capability surface.

**Decision**: V3 MVP uses a narrow exact `TREE` structural allowlist for index
versions 2/3, with complete header/length/checksum/boundary validation and hostile
invented tests before authorization.

**Consequences**: The current repository becomes compatible without silently
accepting every Git extension. A repository using another legitimate extension
will produce a retained negative outcome and require another explicitly reviewed
version; this is intentional fail-closed behavior.

## Out of Scope

- Repairing or rerunning Phase-16E.
- Reading the Phase-16 real selection/final fixtures as v3 authoring input.
- Supporting index v4, split index, sparse index, fsmonitor, untracked-cache or
  arbitrary optional extensions in the first v3 attempt.
- Model-generated candidates, human annotation, shadow/online execution, runtime
  prompt changes or production deployment.
- Treating authored mechanics as human preference or production quality.

## Research References

- [`research/git-index-extension-compatibility.md`](research/git-index-extension-compatibility.md)
  — official Git framing, alternatives and the recommended exact `TREE` policy.
- [`../archive/2026-07/07-20-language-mechanics-v2/research/phase-16f-language-mechanics-v2-completion-audit.md`](../archive/2026-07/07-20-language-mechanics-v2/research/phase-16f-language-mechanics-v2-completion-audit.md)
  — retained Phase-16 negative outcome and next authorized question.

## Technical Notes

- Installed Git documentation source: `gitformat-index(5)`, Git `2.43.0`.
- Current related owners: `language_mechanics_v2_canonical.py`,
  `language_mechanics_v2_fixture.py`, `language_mechanics_v2_study.py`, and the
  permanently spent `language_mechanics_v2_selection.py`.
- V3 module names and exact artifact paths must be frozen in the standalone
  protocol before implementation.

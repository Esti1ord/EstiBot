# Audit and Remove Obsolete Documentation

## Goal

Reduce misleading and redundant material under `docs/` while preserving current
architecture, operations, rollback, research, and independently useful design
rationale.

## Retention criteria

Keep a document when at least one of the following is true:

- it is referenced by current code, tests, README, specifications, or the docs index;
- it is the canonical description of current architecture or operator procedure;
- it records the final audit or rollback contract for a deployed subsystem;
- it remains an active research/implementation manual;
- it contains unresolved work that is not tracked elsewhere.

Remove a document only when all of the following are true:

- it describes an already completed intermediate phase or dead runtime mode;
- current canonical documents or archived Trellis evidence supersede it;
- no current tracked consumer depends on the file;
- removal does not discard credentials, user data, or required rollback material.

## Planned removals

- Four intermediate Search Runtime v2 phase notes: Phase 1, Phase 2a, Phase 2b,
  and Phase 3b.
- The dead Search v1 Phase-0 baseline and configuration rollback instructions.
- The point-in-time v2 canary report and intermediate cutover report, both
  superseded by the final audit and archived task evidence.

## Required updates

- Update `docs/README.md` with the retained canonical search set and a concise
  maintenance/audit section.
- Write a task-local research record with the audit method, deletion rationale,
  retained exceptions, validation, and rollback.
- Preserve the three gitignored research drafts unchanged and untracked.

## Acceptance criteria

- [x] Every removed file has zero current tracked references or an explicitly
  documented generated-artifact exception.
- [x] Current search architecture, rollback, and final audit documents remain.
- [x] Current prompt/personality research and rollout documents remain.
- [x] Documentation consistency and full link/reference scans pass.
- [x] Gitignored research drafts remain ignored and unmodified.
- [ ] Cleanup and its Trellis research record are committed and archived.

## Out of scope

- Product/runtime behavior changes.
- Rewriting current architecture or research manuals.
- Service restart, live search, or deployment changes.

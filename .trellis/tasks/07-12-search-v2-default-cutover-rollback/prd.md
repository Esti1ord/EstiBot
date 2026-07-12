# Search v2 default cutover and artifact rollback

## Goal

Make the complete Search Runtime v2 the production default through a reversible,
privacy-safe deployment change, while preserving a versioned previous service
artifact and compatible non-secret configuration that can be restored without
search-state migration.

## Scope

- Change code/configuration defaults and deployment documentation from v1 to v2.
- Update the real gitignored deployment environment to select v2, with canary
  disabled, without printing or copying credentials.
- Create a versioned rollback bundle or manifest for the last known-good v1
  service revision and its compatible non-secret configuration contract.
- Exercise both startup-flag rollback and previous-artifact/config rollback,
  then restore and verify the committed v2 deployment.
- Run bounded structural canaries only. Never send a QQ/OneBot message, run a
  model generation, execute a shadow search, or expose content/identity/secrets.
- Do not remove legacy v1 code in this task; deletion is a separately reviewed
  Phase 7 child after the v2 observation evidence is established.

## Requirements

- Tavily remains primary, authenticated AnySearch conditional assist, and
  loopback SearXNG fallback.
- A missing or structurally unavailable v2 stack must fail closed before any
  provider dispatch. The explicit emergency startup flag may still select v1
  until the later legacy-removal commit.
- Default mode changes consistently in the canonical config loader, examples,
  README/operations guidance, tests, evaluator fixtures, metrics allowlists, and
  deployment state. Search first; do not leave contradictory v1-default text.
- The rollback artifact identifies an immutable committed revision and contains
  only repository-tracked service files or a reproducible checkout/build
  instruction. It must never include `.env`, caches, runtime data, identifiers,
  credentials, provider responses, or chat content.
- Compatible rollback configuration is represented by a versioned allowlisted
  schema/template or sanitized manifest, not by copying the live `.env`.
- Rollback commands are bounded, non-interactive, and restore the service to a
  healthy known state even when a drill step fails.
- Reports expose only revision/tool versions, fixed status names, booleans, and
  bounded counts. No query, URL, evidence, endpoint, credential name/value,
  response body, group/user identifier, PID, prompt, or generated reply.
- Preserve `bridge.py` `exec(..., globals())`, `BASE_DIR`, root facade
  replacement, and monkeypatch compatibility.

## Acceptance Criteria

- [x] Canonical and documented defaults select v2; explicit v1 remains a
  temporary emergency rollback option.
- [x] The real deployment restarts with v2 selected, canary disabled, health OK,
  three search roles ready, both external credentials ready, and zero duplicate
  credential definitions.
- [x] A committed, versioned previous v1 artifact/config manifest exists and a
  test proves it excludes gitignored/local/sensitive paths and resolves to an
  immutable revision.
- [x] Startup v2 -> v1 -> v2 rollback is exercised with zero provider/model/QQ
  calls during selection and returns to healthy v2.
- [x] Previous artifact/config rollback is exercised against the actual service,
  proves healthy v1 selection, then restores the committed v2 artifact/config
  and proves healthy v2 selection.
- [x] Bounded committed-artifact live structural canary passes without QQ,
  OneBot, generation, shadow traffic, or sensitive output.
- [x] Full regression, strict 64-category evaluator, compile, diff, privacy scan,
  service restart, health, preflight, and admin checks pass.
- [x] Documentation clearly distinguishes emergency flag rollback from previous
  artifact/config rollback and leaves no claim that v1 is the default.
- [x] Independent `trellis-check` review passes and specs are updated.
- [ ] The child is journaled and archived before legacy deletion begins.

## Rollback and Failure Handling

Every deployment mutation records the prior selector/artifact state in memory or
a permission-restricted temporary location, uses a trap/finally path to restore a
known state, and verifies service health after restoration. A failed drill must
leave production on the last verified artifact/config rather than partially
switched. No search state migration is required because all v1/v2 search cache,
circuit, and subject state is process-local.

## Verification Notes

- Existing Phase 6c evidence remains valid and should not be repeated merely to
  spend provider credits. New live calls must be bounded to what is needed to
  prove the committed v2 artifact.
- The final state of this task is v2 selected and canary disabled. The worktree
  must be clean after commit/archive.

## Implementation Evidence

- Final focused release/config/canary/runtime/metrics tests: 236 passed.
- Full regression: 1193 passed on the exact committed code/test tree.
- Strict evaluator: 64 categories, 64 passed, all 15 dimensions at 1.0.
- Real deployment preflight: 3/3 roles, 2/2 external credentials, zero duplicate
  definitions; service health and admin selection both passed on v2 with canary
  disabled.
- Actual startup selector drill passed v2 -> v1 -> v2 with zero provider/model/
  QQ calls.
- Actual previous-artifact drill rebuilt the pinned v1 revision from tracked
  files only, selected healthy v1 from a disposable runtime copy with the
  allowlisted non-secret contract, then restored healthy v2 and removed the copy
  in the cleanup path. Independent review corrected the original implementation,
  which had allowed logs and bytecode to mutate the source artifact.
- The bounded live canary passed on committed revision
  `05c2712e36a0d3791a3c1643c6b1d50594685a2a`; the final audited revision changes
  only the committed aggregate canary report. Independent review repeated both
  actual rollback drills, found no residual runtime copy/drop-in/selector
  override, and passed. Journal and archive remain finish-phase steps.

## References

- `docs/search-architecture-refactor-plan.md`, Phase 7 cutover and rollback.
- Archived Phase 6c canary/rollback task and safe aggregate report.
- Parent task `.trellis/tasks/07-12-implement-search-runtime-v2`.

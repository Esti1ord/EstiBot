# Final Search Runtime v2 audit

## Goal

Produce the final evidence-backed audit that the approved search architecture
plan is completely implemented, the deployed service is v2-only and healthy,
rollback remains available through the previous immutable artifact/config, and
the parent Trellis task and active Goal may be closed.

## Acceptance Criteria

- [ ] Parent PRD Phase 6 rollback, all Phase 7, and all final-audit checkboxes are
  supported by committed evidence and checked.
- [ ] Clean committed HEAD passes the full regression suite, strict 64-category
  evaluator with all 15 dimensions at 1.0, compile, shell syntax, diff, Trellis,
  privacy scan, and static v2-only architecture audit.
- [ ] Bounded live canary passes on committed HEAD without QQ/OneBot/model/shadow
  traffic; Tavily/AnySearch/SearXNG structural roles and cost bounds pass.
- [ ] Service restart/public health/admin/preflight finish active on v2-only with
  three roles ready, two credentials ready, zero duplicate/obsolete definitions,
  and no group selector/canary storage.
- [x] Previous tracked artifact plus non-secret config rollback passes, restores
  current v2 in `finally`, and leaves no drop-in, temporary runtime copy, manager
  override, dirty artifact, or other residue.
- [x] Static classification finds no executable current v1/compat/search-service/
  search-provider/Tiered/Ensemble/secondary/selector/combined-cache remnant.
  Allowed matches are only historical/archived evidence, previous-release
  rollback metadata, negative assertions, external `/v1` APIs, or unrelated
  compatibility terms.
- [x] Current README/specs/operations/development notes describe only the final
  typed v2 architecture and natural Chinese/false-refusal/privacy contracts.
- [ ] Worktree is clean; the final audit report contains only fixed aggregate
  evidence and immutable revisions; child and parent tasks are journaled and
  archived; Goal is stopped only after all preceding checks pass.

## Safety

Never print or persist queries, URLs, evidence, endpoints, credential names or
values, response bodies, prompts/replies, QQ/group/user identifiers, PID, or live
environment content. Do not send QQ/OneBot/model traffic. Live provider checks
must be bounded to one final committed-artifact canary.

## References

- Parent `.trellis/tasks/07-12-implement-search-runtime-v2/prd.md`.
- `docs/search-architecture-refactor-plan.md`.
- Archived cutover and legacy-removal task evidence.

## Implement audit evidence

Committed runtime revision `584e882a2f1b4f246a41205cede596ecf2d9ba18`
passes the full 981-test suite. The strict evaluator passes 64/64 categories and
all 15 dimensions at 1.0 with median/p95 basic-equivalent attempts 1/2. Compile,
shell syntax, diff, Trellis validation, focused architecture/release/canary tests,
privacy scanning, and static v2-only classification pass.

The single bounded live all-mode canary passes 20/20 with eight provider
requests and five basic-equivalent attempts. All three canonical roles, forced
fallback, trusted cache, three usable qualified/sufficient replay runs, service
restart, health, preflight and admin checks pass; thread leaks and unbounded runs
are zero. It sends no model, OneBot, QQ, generation or shadow traffic.

The previous immutable tracked revision verifies and materializes as tracked-only.
The rollback drill proves the previous service healthy and restores healthy
current v2 in `finally`. One stale disposable runtime copy from an earlier drill
was found unused and removed; a fresh drill then leaves zero drop-ins, manager
overrides, temporary artifacts or runtime copies. Current service state is active
healthy v2 with 3/3 roles ready, 2/2 credentials ready, zero duplicate active
definitions and no group selector/canary storage.

The independent final check reproduced the 981-test suite, strict evaluator,
53 focused tests, compile/shell/diff/Trellis gates, one bounded 20/20 live all
canary, and the previous-artifact rollback. Three ignored bytecode caches for
already deleted legacy modules were found in the local checkout and removed;
the final executable-remnant count is zero.

The final aggregate report is `docs/search-v2-final-audit-report.md`. README,
`.env.example`, development/operations docs, and the last metrics-help
selector-era wording found by this audit are corrected. Because that final
wording fix touches executable source, the main session must commit it, update
the report revision, and rerun the single bounded committed-artifact canary
before journal/archive/clean-worktree/Goal-stop criteria may close.

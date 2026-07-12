# Remove legacy search v1 runtime

## Goal

Complete the strangler migration by deleting the in-process v1 search runtime,
combined-response cache, compatibility conversion layer, duplicate provider/admin
configuration, and temporary bridge forwarding seams. The running bot must use
only the independent typed Search Runtime v2. Rollback after this task is by the
already versioned previous artifact/config, not by retaining dead v1 code.

## Scope

- Delete v1 provider orchestration, fan-out, response-level caching, ranking,
  assessment, follow-up, formatting, and facade callbacks.
- Delete `search/compat.py` and every v1/v2 conversion or projection used only by
  the removed path.
- Delete `TieredSearchProvider`, `EnsembleSearchProvider`, historical provider
  wrappers/factories, and duplicate secondary/assist storage.
- Remove temporary `runtime.py` root globals, callbacks, forwarding imports, and
  admin fields that existed only to keep v1 monkeypatch tests alive.
- Preserve the required root `bridge.py` `exec(..., globals())`, `BASE_DIR`, and
  canonical `WEB_SEARCH_RUNTIME` facade replacement behavior.
- Replace old v1-facing tests with canonical v2/runtime boundary tests; do not
  weaken coverage by merely deleting assertions.
- Update README/specs/diagrams/scripts/operations guidance so the current
  architecture describes v2 only. Historical archived reports may truthfully
  retain their old results.
- Clean the real gitignored deployment config of obsolete duplicate search
  selectors/aliases while preserving the unique canonical credentials and never
  printing or committing any values.

## Requirements

- Tavily is the only primary route, authenticated AnySearch the conditional
  assist route, and literal-loopback SearXNG the fallback route.
- No production import, callback, global, factory, selector, admin field,
  evaluator mode, test helper, or metric may execute or claim an in-process v1
  engine after deletion.
- `WEB_SEARCH_ORCHESTRATOR=v1` is no longer a runtime rollback mechanism. The
  previous tracked artifact/config release drill remains the operational rollback
  and must still pass after legacy source deletion.
- Search configuration has one canonical field per role. Remove duplicate
  `secondary` storage and historical provider/env aliases unless a documented,
  bounded migration alias is demonstrably still required; no indefinite alias
  chain is allowed.
- SearchRuntime owns classification, planning, stack, orchestration, rendering,
  subject memory, admin status, observer telemetry, and execution directly.
- There is no combined final-response cache. Only the v2 per-provider
  intent-aware cache/single-flight/circuit composition remains.
- Qualified/usable evidence continues to produce a concise natural Chinese
  answer instead of false refusal. Direct failures remain one natural final
  uncertainty; proactive failures remain silent.
- Never expose or persist query, URL, evidence, endpoint, credential name/value,
  response body, prompt/reply content, group/user identifier, PID, or runtime
  artifact data.
- Do not send QQ/OneBot/model traffic during implementation or validation. Live
  provider checks must be bounded and only repeated when final committed-artifact
  evidence requires them.

## Acceptance Criteria

- [x] `qq_hermes_bridge/search/compat.py` and all production imports/usages are
  removed.
- [x] V1 provider orchestration, combined-response cache, legacy search-service
  wrappers, `TieredSearchProvider`, `EnsembleSearchProvider`, and provider v1
  adapters/factories are removed.
- [x] Runtime constructs one v2 SearchRuntime without legacy callbacks and no
  v1-only root globals remain; bridge exec/globals/BASE_DIR and facade
  replacement tests pass.
- [x] Search config/admin/preflight/metrics contain only canonical v2 role and
  status fields; duplicate secondary/assist and v1 selector storage are removed.
- [x] The real deployment config contains exactly one definition for each
  required canonical role/credential and no obsolete duplicate selector/alias;
  preflight remains 3/3 roles, 2/2 credentials, zero duplicates.
- [x] No production/test/doc/runtime reference describes v1 as selectable current
  code, except immutable historical reports, archived tasks, and the previous
  artifact rollback manifest/documentation.
- [x] Strict evaluator retains at least 64 unique categories and all 15 dimensions
  at 1.0, including natural output and false-refusal gates.
- [x] Full regression, focused architecture/privacy tests, compile, shell syntax,
  diff, static legacy-reference audit, and report leakage scans pass.
- [x] Service restart, health, v2 admin readiness, bounded live structural canary,
  and previous artifact/config rollback pass on the committed deletion artifact;
  final service is healthy v2 with canary disabled and no residual drop-ins or
  temporary runtime copies.
- [x] Independent `trellis-check`, spec update, and implementation commit pass.
- [ ] Journal and archive pass before the final parent audit.

## Deletion Audit

The checker must classify every remaining textual `v1`, `compat`, `secondary`,
legacy provider class, and old search-service reference. Allowed remnants are
limited to immutable historical/archived records, versioned previous-release
rollback metadata, generic external API paths such as `/v1`, and unrelated
non-search concepts. Any executable current-search remnant fails this task.

## Rollback

There is no source-level v1 rollback after this commit. Use
`scripts/search-release.py drill` and the pinned previous tracked artifact plus
its non-secret config contract. The drill must run the old service from a
disposable copy and restore the current v2 artifact in `finally`.

## References

- `docs/search-architecture-refactor-plan.md`, Phase 7.
- Archived default-cutover task and `docs/search-v2-cutover-rollback.md`.
- Parent task `.trellis/tasks/07-12-implement-search-runtime-v2`.

## Independent Check Evidence

Working-tree review found and fixed four defects before commit:

- empty required credential values were incorrectly considered structurally
  ready by the stack;
- unavailable-stack observer telemetry incorrectly reported `selected_v2`;
- subject-memory relative dates used an implicit host calendar and lacked the
  canonical timezone/failure regression;
- deletion removed important canonical runtime/output tests and left current
  injected specs plus phase documentation describing removed selectors,
  forwarding layers, aliases, and modules.

After fixes, focused search/runtime/output tests pass (`198`), the full suite
passes (`981`), and the strict evaluator passes all `64` categories and all `15`
dimensions at `1.0` with median/p95 Tavily basic-equivalent cost `1/2`.
Compile, shell syntax, diff, Trellis context validation, and the static
architecture/privacy classification pass.

The real gitignored deployment config has `12` canonical search definitions,
zero canonical duplicates, zero obsolete selector/alias definitions, and both
required credentials are defined and non-empty. Service restart finishes active
and healthy with fixed v2 selection and all three canonical roles ready.

A bounded live all-mode structural canary passes `18/18` checks with six provider
requests and three Tavily basic-equivalent attempts. The previous-artifact drill
passes, proves the previous service healthy, restores healthy current v2 in
`finally`, performs two restarts, and leaves no drill drop-in or temporary runtime
copy. No model, OneBot, QQ, or group-message traffic is used.

These are honest working-tree results. The committed-deletion-artifact checkbox
was subsequently closed on commit `b1df2ce`: full regression passed `981`, the
strict evaluator passed `64/64`, and the bounded live canary passed `20/20` with
eight provider requests. The previous-artifact drill passed and restored healthy
current v2; a final service-only run passed `11/11` with zero provider requests,
three roles ready, two credentials ready, canary disabled, and no rollback
residue. Journal and archive remain the atomic finish steps.

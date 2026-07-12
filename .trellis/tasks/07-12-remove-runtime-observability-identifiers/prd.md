# Remove raw identifiers from passive runtime observability

## Goal

Remove process IDs and raw group identifiers from passive startup/runtime JSONL,
health diagnostics, search performance records, and the passive runtime block of
admin state. Preserve explicit group-scoped admin controls and the separately
opt-in Prometheus group label contract, while proving direct `bridge` import emits
no PID or target group ID.

## Requirements

- `bridge_start` must not emit `pid`, `target_group_id`, allowed group IDs, or
  equivalent raw identifiers. Replace useful state with booleans/counts such as
  `target_group_configured` and `allowed_group_count`.
- Runtime JSONL sanitization must drop raw `group_id`, `target_group_id`,
  `selected_group_id`, `pid`, process/thread IDs, and identifier aliases from all
  ordinary runtime stats, including `safe_event_record` and search observations.
  Preserve content-safe booleans, buckets, counts, fixed enums, and salted
  interaction/user hashes already explicitly allowed.
- The public `/health` remains exactly `{"ok": true}`. Authenticated detailed
  health may expose `target_group_configured` and `allowed_group_count`, but not
  the target group ID, allowed IDs, endpoint, token, PID, or process identity.
- Remove `runtime.pid` and `runtime.target_group_id` from the passive `/admin/state`
  runtime summary; replace only with bounded operational status/uptime/count/
  feature booleans and `target_group_configured`.
- Do not break explicit authenticated group-scoped admin operations that require a
  requested group ID for selection, memory CRUD, or configuration. This task
  distinguishes active control input/output from passive observability summaries.
- Keep `PROMETHEUS_INCLUDE_GROUP_ID_LABEL=false` default. The existing explicit
  opt-in metrics label may remain for operators, but JSONL/runtime/admin passive
  outputs must not inherit it and tests must prove default metrics omit it.
- Content-analysis logs are a separate explicitly enabled sensitive subsystem and
  are out of scope; do not broaden or silently change their authorization policy.
- Importing `bridge`/runtime in tests must capture emitted startup records and
  prove no PID/group identifier appears in structured fields or rendered output.
- Preserve runtime behavior, admin functionality, service health, search v1/v2
  selection, metrics counts, and all non-identifier tests.

## Acceptance Criteria

- [x] `bridge_start` contains no PID/target/raw group identifier and retains only
  safe booleans/counts/fixed settings.
- [x] Runtime stat sanitizer and safe event records drop every raw group/process/
  thread identifier alias under direct, nested, hostile-case, and numeric inputs.
- [x] Search result/stage/orchestration JSONL contains no group identifier while
  preserving all approved quality/cost/stop fields.
- [x] Public and detailed health expose only the approved minimal/safe diagnostic
  shape; detailed health uses configured/count fields rather than IDs.
- [x] Admin passive runtime block has no PID/target group ID; explicit authenticated
  group selection and memory/config controls continue to work.
- [x] Default Prometheus output omits group labels; explicit opt-in behavior remains
  isolated and documented.
- [x] Direct module and bridge exec/global imports produce no identifier-bearing
  startup record or repr/log text.
- [x] Focused/full tests, evaluator, compile, diff, service restart, health,
  preflight, and admin pass with search deployed v1/canary disabled.

## Definition of Done

- Implementation and independent privacy/compatibility review complete.
- Logging/admin specs record passive-identifier prohibition and active-control
  exception.
- One privacy-only commit is recorded and task archived before live canary work.

## Technical Approach

Add an explicit identifier-field denylist to runtime stat sanitization, remove
identifier construction at source where practical, and update health/admin passive
schemas. Capture startup logging during fresh imports. Avoid pseudonymizing group
IDs because a stable pseudonym is still unnecessary passive identity here.

## Decision (ADR-lite)

**Context**: A direct bridge import emits `bridge_start` with PID and target group
ID, and passive admin/runtime fields repeat those identifiers.

**Decision**: Passive operational surfaces use booleans/counts/enums only. Raw
group IDs remain solely where an authenticated operator explicitly selects or
mutates group-scoped state.

**Consequences**: Logs/admin summaries lose per-group passive correlation but
retain useful readiness/load state; explicit control flows remain functional.

## Out of Scope

- Redesigning authenticated group admin/memory APIs, content-analysis logs, or the
  opt-in Prometheus group label feature.
- Search behavior, provider calls, evaluator expansion, or v2 cutover.

## Technical Notes

- Known deferred issue from Phases 3c–6a.
- Likely owners: `runtime_stats.py`, startup/health/admin assembly in `runtime.py`,
  focused runtime/admin/auth tests, logging/admin specs.
- Phase-entry floor: 1105 tests.

## Verification Evidence

- Final focused privacy/auth/admin/metrics/content-analysis suite: `61 passed`.
- Full regression suite: `1113 passed`.
- Search evaluator: `15/15` categories, all dimensions `1.0`.
- Independent review fixed identifier alias/case/punctuation/plural/UUID/key/
  handle/no/number/tid/worker and raw-digit-field-name bypasses, hostile mapping
  keys, arbitrary fake safe hashes, and the previously unsanitized ordinary
  bridge JSON/journal path.
- Fresh package-runtime and root bridge exec/global imports with sentinel PID and
  group values produced identifier-free `bridge_start` and rendered logs while
  retaining `target_group_configured` and `allowed_group_count`.
- Public health remains exactly minimal. Focused authenticated detailed-health
  tests prove configured/count fields replace IDs. Passive admin runtime has no
  forbidden identifiers; explicit authenticated group selection/memory/config
  controls remain green.
- Default Prometheus output omits group labels; explicit opt-in tests remain green.
  Sensitive content-analysis append behavior was not changed.
- Compile, diff check, Trellis validation, generated-cache cleanup, service
  restart/active health, search preflight `3/3` roles + `2/2` credentials + zero
  duplicates, and deployed v1/canary-off state passed.

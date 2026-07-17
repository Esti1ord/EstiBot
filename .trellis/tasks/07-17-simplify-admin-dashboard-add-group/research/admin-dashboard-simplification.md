# Research Record: Operational Dashboard Simplification and Group Registration

## Phase goal, hypothesis, and scope

Goal: reduce time-to-diagnosis on the local bridge dashboard and add a safe,
reversible group-registration action.

Hypothesis: health, reply outcomes, backlog, tool readiness, and per-group
activity are more useful for routine observation than exposing every aggregate
implementation detail. Group onboarding can be immediate and restart-free by
persisting to the supported group list and updating the in-memory allowlist only
after a successful commit.

This phase changes presentation and group configuration only. It does not change
generation, prompts, search, OCR, learning, or proactive decision behavior.

## Baseline and information audit

The baseline page duplicates connection state, renders a large proactive score
model, model/OCR internals, sixteen short-interval trend cards, memory and style
mutation panels, prompt composition, and the complete safe state JSON.

Retain:

- service state, uptime, and refresh failure;
- reply success/failure totals and non-zero failure categories;
- primary/direct/fallback readiness and selected safe model labels;
- queue, worker, and inflight counts;
- search and OCR readiness;
- bounded context occupancy;
- per-group queue/context/proactive status;
- proactive score, threshold, and current block reason.

Remove from the page:

- prompt section source, priority, budget, character count, and hidden flags;
- full `/admin/state` JSON and repeated safety booleans;
- deltas computed from adjacent five-second samples;
- repeated score-model scale/mode/window fields;
- raw counter keys where a plain-language label exists;
- memory, style, user-preference, persona, migration, export/restore, and
  synthetic-preview controls, which are management rather than observation.

The underlying APIs remain available, so the presentation change does not delete
capability or require an API migration.

## Variables and implementation conditions

- Presentation: dense all-in-one page versus concise operations-first page.
- Registration: new group, already active group, persisted-but-not-active group,
  partial group layout, invalid ID, unsafe file, and storage failure.
- Authorization: loopback, valid bearer token, and unauthorized remote.
- Refresh: manual, automatic enabled/disabled, and failed state request.

No production performance or user-study claim is made. Acceptance uses contract
tests, visual inspection, and a reduced set of rendered information categories.

## Implementation and ownership decisions

- `admin_view.py` remains a safe contract renderer and reads no private storage.
- A focused group-registration module owns validation, default content, path
  checks, rollback, and atomic persistence.
- `runtime.py` owns FastAPI authorization, request validation, same-process
  serialization, and final in-memory activation.
- `GROUP_LIST_FILE` is durable because `load_group_ids()` already reads it.
- The web process never executes `scripts/add_group.sh`.
- Existing safe group files are never overwritten.

## Safety, observability, and rollback

- All mutations use the existing admin authorization contract.
- The request is strict and bounded; group ID is the only accepted value.
- Registry and group targets reject symlinks and non-regular/multiply-linked
  files.
- Registry replacement is atomic; default files use exclusive creation.
- A failed attempt removes only artifacts it created.
- The allowlist changes only after durable persistence succeeds.
- No group ID is emitted to passive logs or metrics.
- Code rollback does not silently delete administrator-created group data.

## Planned tests and commands

- Renderer assertions for concise retained sections and removed low-value panels.
- Route and authorization tests for `POST /admin/groups`.
- Validation for bool, string, zero, negative, oversized, duplicate, and unknown
  fields.
- Persistence tests for defaults, preservation, activation, startup reload,
  duplicates, symlink/hardlink rejection, and forced-failure rollback.
- Privacy assertions for HTML and fixed error responses.
- `python -m py_compile bridge.py qq_hermes_bridge/*.py`
- `python -m pytest tests/test_admin_routes.py tests/test_group_config.py -q`
- `python -m pytest tests -q`
- `git diff --check`

## Results and limitations

Implemented the operations-first page in `admin_view.py`. The rendered page now
contains one status/refresh/add-group header, four core cards, one selected-group
summary, one group table, and concise diagnostics. It reads the existing safe
`/admin/state` contract and uses DOM `textContent` only. Prompt composition,
complete JSON, trend deltas, memory/style/persona management, rollout controls,
and synthetic preview are absent from the page while their existing API routes
remain unchanged.

Implemented `group_registration.py` as the focused registration owner and wired
it through an authenticated strict `POST /admin/groups` route. Registration
validates an exact bounded integer, rejects unsafe parent/file chains and
symlinked or multiply-linked targets, creates only missing defaults with
exclusive writes, preserves existing registry comments/entries, and atomically
replaces the registry. Registry reads use `O_NOFOLLOW`, `fstat`, bounded UTF-8
input, and inode/size/mtime/ctime checks. Runtime serializes requests with one
async lock and keeps that lock until the worker thread finishes even if the
request is cancelled; a successfully persisted cancelled request is activated
before cancellation is re-raised. The allowlist changes only after successful
persistence. Pre-commit failure removes only files and directories created by
that attempt; responses
and passive observability do not expose the submitted identifier, paths, raw
exceptions, content, URLs, credential names, or credentials.

Verification results:

- focused admin/group suite after independent follow-up: 55 passed;
- full suite: 1647 passed in 81.00 seconds;
- Python compilation, JavaScript `node --check`, unsafe DOM API search, passive-log
  leakage search, and `git diff --check`: passed.
- live restart changed the bridge PID, and the service returned active and healthy;
- live `GET /admin` rendered the new title, add-group entry, and status overview,
  while the removed prompt/JSON/management panels were absent;
- live invalid-type and duplicate-field `POST /admin/groups` probes both returned
  the fixed `422 invalid_admin_request` response and did not change configuration.

The implementation retains `/admin/state` in full for compatibility, so this
phase reduces routine visual complexity but not the size or computation cost of
that response. Registration is serialized inside one running bridge process;
atomic replace and change detection protect the file boundary, but multiple
independent bridge processes are not a supported concurrent writer topology.
The page does not provide group deletion or group-file editing. Browser-side
numeric validation intentionally accepts JavaScript safe integers, which covers
QQ group identifiers while the server keeps the broader existing bound.

This phase does not shrink the `/admin/state` schema, add a frontend framework,
provide group deletion, edit group persona through the new form, or formally
measure operator-efficiency improvements.

## Commit, rollback point, and next gate

Commit: pending; no commit was created by the implementation agent.

Rollback point: the parent revision immediately before the implementation commit.

Next gate: create the implementation commit, record its revision in this research
record, and archive the completed task.

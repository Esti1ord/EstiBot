# Simplify the Admin Dashboard and Add Group Registration

## Objective

Turn the loopback admin page on port 18765 into a concise operational dashboard
that answers whether the bridge is healthy, whether replies can be produced and
sent, whether work is backing up, and what each configured group is doing. Add a
safe administrator entry point for registering a new QQ group without running a
shell script or restarting the bridge.

## Scope

- Replace the current dense `/admin` presentation with a dependency-free,
  responsive page rendered by `qq_hermes_bridge/admin_view.py`.
- Keep `/admin/state` backward compatible in this task; simplify what the page
  consumes instead of deleting state fields that existing tests or private
  diagnostic consumers may use.
- Add an authenticated `POST /admin/groups` endpoint.
- Persist newly registered groups through the configured `GROUP_LIST_FILE`,
  create the standard group-scoped files under `GROUP_CONFIG_DIR`, and activate
  the group in the running process immediately.
- Update focused tests and the README admin documentation.

## Out of scope

- Changing model, prompt, proactive-participation, search, OCR, memory-learning,
  or style-learning behavior.
- Removing existing memory, style, persona, feedback, metrics, or admin API
  endpoints.
- Executing `scripts/add_group.sh` from the web process.
- Displaying chat content, prompts, model output, OCR text, search evidence,
  provider URLs, credential identifiers or values, private paths, or logs.
- Deleting large `/admin/state` fields before a separately reviewed API
  compatibility task.

## Information architecture

- Header: service status, uptime, last refresh, group selector, manual refresh,
  auto-refresh toggle, and compact add-group form.
- Core cards: reply outcomes, model route readiness, queued/inflight work, and
  search/OCR/context readiness.
- Selected group: context counts, direct/proactive work, proactive score versus
  threshold, and one plain-language blocking status.
- Group table: group ID/target marker, context, work, and proactive state.
- Diagnostics: non-zero reply failures and concise route/tool readiness only.

The page must not render full state JSON, prompt composition metadata, score-model
internals, repeated safety flags, five-second metric deltas, raw counter keys,
memory/style/persona mutation panels, or synthetic preview controls. Existing API
endpoints remain available.

## Add-group API contract

Request:

```json
{"group_id": 123456789}
```

- JSON object only, with no duplicate or unknown fields.
- `group_id` is an exact positive integer within the existing group-ID bound.
- The endpoint uses the current loopback-or-bearer-token admin authorization.
- Safely create missing `persona.md`, `people.md`, and `knowledge.md` files
  without overwriting existing regular files.
- Atomically add the ID to `GROUP_LIST_FILE`, preserving comments and entries.
- Add the ID to `ALLOWED_GROUP_IDS` only after persistence succeeds.
- Return active/persistent booleans, a default-file count, and
  `requires_restart=false`.

Failure behavior:

- Already active: HTTP 409, `group_already_exists`.
- Invalid request: HTTP 422, `invalid_admin_request`.
- Unsafe path, invalid registry, or storage failure: HTTP 503,
  `group_registration_failed`.
- Never echo exception text, paths, contents, environment names, or credentials.
- Before registry commit, remove only files/directories created by that attempt.

## Persistence, privacy, and concurrency

- `GROUP_LIST_FILE` is durable because startup already merges it into the
  allowlist.
- A focused Python module owns validation, default files, path checks, rollback,
  and atomic registry persistence. The web process never runs a shell script.
- Same-process serialization and atomic replace prevent concurrent lost updates.
- Reject symlinked or multiply-linked targets and unsafe parent chains.
- The dashboard uses DOM `textContent`; no remote assets or HTML interpolation.
- Do not log the registered group ID or expose chat, prompt, OCR, search, model
  output, URLs, tokens, credential names/values, cookies, or private paths.

## Acceptance criteria

- `/admin` immediately communicates service, reply, model, queue, tool,
  selected-group, and group-list state with materially fewer sections.
- Low-value fields and management panels listed above are absent from the page.
- A valid group is isolated, persisted, immediately active, and visible without a
  restart.
- Duplicate, invalid, unauthorized, unsafe-path, and failure rollback cases are
  tested with fixed safe responses.
- Existing admin APIs and privacy tests continue to pass.
- Focused tests, full pytest, Python compilation, and `git diff --check` pass.

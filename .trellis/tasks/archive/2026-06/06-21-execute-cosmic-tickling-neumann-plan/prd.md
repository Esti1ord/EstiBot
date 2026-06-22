# Execute cosmic tickling neumann plan: group reply isolation

## Goal

Implement the plan from `/home/roxy/.claude/plans/cosmic-tickling-neumann.md`: improve group-chat reply isolation with minimal runtime changes, preserving existing direct/proactive/command behavior while ensuring one group's slow send, missing/invalid group id, queue pressure, or worker failure does not block or pollute other allowlisted groups.

## What I already know

* The plan explicitly prioritizes small, Occam-style changes rather than rewriting runtime into classes/actors.
* Existing isolation is already good for reply queues keyed by `(group_id, kind)`, reply locks, workers by group, direct coalescing, context/proactive/self-learning storage, and outbound duplicate suppression.
* The highest-priority confirmed coupling is `send_group_msg_rate_limited()` in `qq_hermes_bridge/runtime.py`, which still uses global `_lock` and `_last_reply_at`; sleep/send happen inside the global lock.
* Codegraph confirmed `send_group_msg_rate_limited()` currently updates global `_last_reply_at` only on send success and emits the existing `send_group_msg_rate_limited` perf stat.
* Codegraph confirmed `onebot.group_id_from_event(event, default=None)` already exists and `onebot.is_allowed_group()` uses it safely for allowlist checks.
* Backend spec requires runtime changes to stay in `qq_hermes_bridge/runtime.py`, preserve `bridge:app` compatibility, and keep runtime globals monkeypatchable by tests.
* Logging/metrics spec requires content-safe stats only; no raw prompt, chat, OCR text, provider URLs, tokens, user identifiers, or raw provider responses.

## Requirements

### Phase 1 — Per-group send rate limiting

* Add per-group send locks and last-reply timestamps in `qq_hermes_bridge/runtime.py`.
* Make `send_group_msg_rate_limited(group_id, message, ...)` use the lock/timestamp for only that `group_id`.
* Preserve same-group serialization and `MIN_SECONDS_BETWEEN_REPLIES` behavior.
* Allow different groups to send independently; a slow/blocked/failed send in group A must not block group B.
* Update test reset helpers such as `configure_bridge()` to clear the new per-group state.
* Preserve existing `emit_perf_stat("send_group_msg_rate_limited", ...)` fields and content-safety.

### Phase 2 — Required group id for reply routing

* Add a helper equivalent to `required_group_id_from_event(event) -> int | None` that delegates to `onebot.group_id_from_event(event, default=None)`.
* Keep existing `group_id_from_event(event, default=TARGET_GROUP_ID)` behavior for admin/test/default fallback compatibility.
* In the `/onebot` reply route path, after allowlist-style precheck, use the required group id for reply side effects instead of silently falling back to `TARGET_GROUP_ID`.
* If a group event reaches reply routing with missing/invalid `group_id`, return a content-safe ignored result (for example `{"ok": True, "ignored": "missing_group_id"}`) without remembering messages, scheduling OCR, scoring proactive, enqueueing direct replies, or sending.
* Non-allowlisted groups must remain isolated from allowlisted groups.

### Phase 3 — Explicit queue/worker cross-group regression coverage

* Add regression tests proving group A direct queue pressure does not prevent group B enqueue.
* Add regression tests proving group A slow direct worker/generation does not prevent group B direct worker/send.
* Add regression tests proving group A direct backlog does not make group B proactive route skip as `direct_pending`.
* Add regression tests proving group A worker generation/send failure does not stop group B worker drain.
* Prefer tests first; change code only if these regressions expose a real coupling.

### Phase 4 — OCR task bookkeeping by group (optional follow-up)

* If earlier phases are stable, add group-indexed OCR task tracking while keeping global sets for compatibility.
* Make OCR direct/context wait helpers genuinely group-filtered.
* Do not add per-group OCR semaphores, OCR cache key changes, provider changes, prompt changes, or OCR text writeback changes in this task unless required by tests.

## Acceptance Criteria

* [ ] Same-group replies remain serialized and rate-limited.
* [ ] Cross-group replies do not wait on another group's send lock/cooldown/slow transport.
* [ ] `configure_bridge()` and relevant tests reset new per-group send state.
* [ ] Missing or invalid `group_id` on group-message reply routing is ignored without fallback-to-default reply side effects.
* [ ] Non-allowlisted group events do not affect allowlisted group reply/OCR/proactive state.
* [ ] Queue/worker/proactive isolation regression tests cover the Phase 3 scenarios.
* [ ] Existing direct/proactive/command prompt generation, queue priority, model choice, and reply style remain unchanged.
* [ ] Runtime stats and logs remain content-safe.
* [ ] Focused syntax check passes: `./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py`.
* [ ] Focused tests pass for direct inflight, group isolation, reply queue, proactive speaking, and any handler/OCR/admin tests touched.
* [ ] Full regression suite passes before final completion.

## Definition of Done

* Tests added/updated for each implemented phase.
* Focused tests and syntax checks pass after each key phase.
* Full suite passes before final wrap-up.
* Docs/spec notes updated only if a new durable convention is discovered.
* Each key implementation phase is committed separately, without bundling unrelated pre-existing working-tree changes.

## Technical Approach

Implement the external plan incrementally:

1. **Phase 1 commit:** add per-group send locks/timestamps, adjust tests for cross-group send independence, run focused tests, commit only Phase 1 files.
2. **Phase 2 commit:** add required group-id helper and route guard, test missing/invalid/non-allowlisted behavior, run focused tests, commit only Phase 2 files.
3. **Phase 3 commit:** add queue/worker/proactive isolation regression tests and minimal fixes only if failures reveal real coupling, run focused tests, commit only Phase 3 files.
4. **Optional Phase 4 commit:** if still needed, add per-group OCR task bookkeeping/wait behavior and OCR/admin tests.
5. **Final verification commit or no-op:** run full suite; if only task metadata/docs changed, commit those separately as appropriate.

## Decision (ADR-lite)

**Context:** The incident showed reply isolation leaks through shared runtime state. A large runtime rewrite would increase risk and could alter prompts/reply behavior.

**Decision:** Keep the existing runtime architecture and add only group-scoped helpers at actual coupling points: send rate limiting first, explicit required group-id routing second, then regression coverage for queues/workers/proactive behavior.

**Consequences:** This minimizes behavior drift and keeps tests/deployment compatibility, but leaves larger cleanup (runtime app context/actor model, per-group OCR semaphore/cache, broad `TARGET_GROUP_ID` fallback removal) out of scope.

## Out of Scope

* Rewriting runtime into classes, actors, or a message bus.
* Rewriting `reply_queue.py` or changing direct/proactive queue priority semantics.
* Changing prompt text, prompt composition, model selection, reply style, direct/proactive strategy, or jrrp/context command content.
* Changing OneBot HTTP transport behavior beyond preserving existing send success/failure handling.
* Broad admin UI changes.
* Removing all `TARGET_GROUP_ID` fallbacks globally.
* Introducing per-group model/env configuration.
* Logging raw prompt/chat/model/OCR/provider content.

## Technical Notes

* Source plan: `/home/roxy/.claude/plans/cosmic-tickling-neumann.md`.
* Codegraph inspected `qq_hermes_bridge/runtime.py` symbols: `send_group_msg_rate_limited`, `reply_lock_for_group`, `group_id_from_event`, route decision helpers, and worker/queue related state.
* Codegraph inspected `qq_hermes_bridge/onebot.py`: `group_id_from_event(event, default)` and `is_allowed_group()`.
* Codegraph inspected `tests/test_bridge_ocr.py::configure_bridge()` as an example reset helper already clearing reply/proactive/OCR globals.
* Relevant specs loaded:
  * `.trellis/spec/backend/index.md`
  * `.trellis/spec/backend/directory-structure.md`
  * `.trellis/spec/backend/logging-guidelines.md`
  * `.trellis/spec/backend/quality-guidelines.md`
  * `.trellis/spec/guides/index.md`
  * `.trellis/spec/guides/code-reuse-thinking-guide.md`

# Isolate Synthetic Tests from the Live Chat Archive

## Goal

Prevent ordinary pytest runs from writing invented OneBot events into the
operator's enabled private group-chat archive, while preserving explicit
`tmp_path` archive integration coverage.

## Requirements

- Shared pytest configuration must disable chat archiving before test modules
  import `bridge.py` or `qq_hermes_bridge/runtime.py`.
- Use the public `CHAT_ARCHIVE_ENABLED=false` configuration switch. Do not add a
  production branch that detects pytest or recognizes fixture content.
- Focused archive tests may exercise enabled storage only by explicitly
  replacing `CHAT_ARCHIVE_SERVICE` with a service rooted under `tmp_path`.
- Add a regression test proving the default runtime loaded by pytest has a
  disabled archive service and performs no archive write.
- Preserve production startup, archive schema, runtime inbound/outbound hooks,
  archive files, and deployment configuration unchanged.
- Record the implementation and verification in a standalone research document
  without chat content, private identifiers, archive paths, prompts, URLs, or
  other sensitive runtime data.

## Acceptance Criteria

- [x] Loading the bridge under ordinary pytest collection yields
      `CHAT_ARCHIVE_CONFIG.enabled is False`, even when the ignored deployment
      `.env` enables archiving.
- [x] Calling the default test runtime archive service returns `disabled` and
      does not create archive output.
- [x] Existing focused archive runtime tests still write only below `tmp_path`
      and pass.
- [x] The proactive tests containing the observed synthetic fingerprints pass
      without changing the authorized private archive files.
- [x] Focused tests, Python compilation, privacy/static checks, task validation,
      `git diff --check`, and the practical full suite pass or report unrelated
      pre-existing failures accurately.

## Definition of Done

- Tests and shared pytest isolation are updated.
- The stable backend quality/archive contract records the test isolation rule.
- A standalone research record contains the baseline, implementation, privacy,
  verification, rollback, limitations, and next gate.
- Existing private archives are left untouched unless the user separately
  authorizes a bounded cleanup workflow.

## Technical Approach

`config_utils.load_dotenv()` uses `os.environ.setdefault`, so process environment
values set by `tests/conftest.py` take precedence over the ignored deployment
`.env`. Set `CHAT_ARCHIVE_ENABLED=false` alongside the existing style-learning,
session-rhythm, rollout, and context-persistence test kill switches. This happens
before test-module imports and therefore before runtime creates
`CHAT_ARCHIVE_CONFIG` and `CHAT_ARCHIVE_SERVICE`.

Add a focused regression to `tests/test_chat_archive.py`. It loads the bridge in
the same way as the event-routing tests, asserts the environment-derived service
is disabled, invokes it with invented input, and verifies the disabled result.
Archive integration tests remain explicit by replacing the service with an
enabled `tmp_path` instance.

## Decision (ADR-lite)

**Context**: Runtime intentionally inherits local deployment configuration, but
synthetic tests also execute the real `onebot_event` path. Shared pytest setup
already disables other private persistent features before bridge imports, but
did not disable chat archiving.

**Decision**: Extend the shared test-environment isolation pattern with the
archive's public kill switch and regression coverage.

**Consequences**: Production behavior is unchanged; ordinary tests become
independent of local archive configuration; focused archive tests must continue
to opt in with isolated temporary storage. Existing contaminated records are not
automatically removed because reliable content-based deletion cannot distinguish
all synthetic rows from coincidentally similar real chat.

## Out of Scope

- Rewriting or deleting existing private archive rows.
- Adding fixture fingerprints, message-ID deny lists, or pytest detection to
  production runtime/archive code.
- Changing archive record schema, daily rotation, retention, export, or research
  dataset tooling.
- Modifying participation decisions, language generation, prompts, or live send
  behavior.

## Technical Notes

- Runtime loads `.env` before constructing `CHAT_ARCHIVE_CONFIG` and
  `CHAT_ARCHIVE_SERVICE`.
- Accepted group events call `archive_inbound_event()` after deduplication and
  precheck, so a test executing `onebot_event()` reaches the same archive service
  as production unless test setup disables or replaces it.
- The observed archive fingerprints map directly to invented proactive-routing
  fixtures and fixed test message identities.
- Detailed content-safe evidence is in
  `research/phase-01-pytest-chat-archive-isolation.md`.

# Phase 01: Pytest Chat-Archive Isolation

## Phase goal, hypothesis, and scope

The phase goal is to stop synthetic pytest events from entering the enabled
private runtime chat archive. The hypothesis is that shared pytest setup omitted
the archive's public disable switch, allowing test-loaded runtime modules to
inherit the operator's ignored deployment configuration. The phase changes only
test isolation and its executable contract; it does not change production
archiving or chat behavior.

This directly improves the integrity of real-chat evidence used by later
participation Shadow analysis: invented event-routing fixtures will no longer be
indistinguishable from accepted live group messages in the archive.

## Baseline and observed evidence

Authorized read-only inspection covered two active daily JSONL files and one
retained pre-daily migration backup, containing 1,138 rows in total. A bounded
scan for fingerprints already known from invented repository fixtures found 15,
23, and 228 matching rows in the three files. Matching rows appeared in repeated
tight timestamp clusters consistent with repeated pytest executions.

Repository inspection established the same source relationship without copying
any private chat into tracked artifacts:

- the matching text shapes and fixed message identities are defined in proactive
  and bot-context tests;
- those tests load `bridge.py` and invoke the real `onebot_event()` function;
- accepted synthetic group events reach `archive_inbound_event()`;
- runtime constructs its archive service at import time from process environment
  plus the ignored deployment `.env`;
- `tests/conftest.py` already sets public kill switches for other private
  persistent/runtime state before collection imports, but has no archive switch.

The evidence supports a test-environment isolation defect rather than a record
normalization, allowlist, deduplication, or archive-writer defect.

## Baseline, variable, and conditions

- Baseline: ordinary pytest inherits an enabled deployment archive service.
- Single changed variable: shared pytest process environment sets
  `CHAT_ARCHIVE_ENABLED=false` before bridge imports.
- Control: focused archive tests explicitly replace the runtime service with an
  enabled service rooted below `tmp_path`.
- Expected result: ordinary routing tests return the archive service's disabled
  status and make no private archive write; explicit archive tests retain their
  existing behavior and coverage.

No participation policy, social action, reply target, language realization,
prompt, model, network, or production archive variable changes in this phase.

## Considered approaches

### Public test-environment kill switch (selected)

Set `CHAT_ARCHIVE_ENABLED=false` in shared pytest configuration before module
collection. This matches existing project isolation for style learning, user
style, feedback learning, session rhythm, rollout, and persisted context. The
dotenv loader uses missing-only assignment, so the test process value takes
precedence over ignored deployment values.

### Production pytest detection (rejected)

Branching on pytest-specific process state inside runtime or archive code would
couple production behavior to the test framework and create an implicit mode not
represented by public configuration.

### Fixture-content or identifier filtering (rejected)

Deny lists cannot cover all synthetic tests and can discard legitimate live
messages that happen to share text or identifiers. They also place test
knowledge in the production data path.

### Automatic cleanup of existing archives (deferred)

Known fingerprints prove contamination but do not define a complete and safe
deletion predicate. Cleanup would mutate private evidence and needs a separate
dry-run, backup, exact selection, audit, and rollback design.

## Implementation changes and design decisions

Implemented:

1. Add the archive public kill switch to `tests/conftest.py` before bridge
   imports can occur.
2. Add a regression in `tests/test_chat_archive.py` proving ordinary pytest
   bridge loads have a disabled default archive service and disabled calls do
   not create output.
3. Extend stable backend test/archive guidance so future private persistent
   runtime features follow the same explicit opt-in `tmp_path` pattern.

The production archive owner and runtime hooks remain unchanged because their
behavior is correct for genuine accepted events under an enabled deployment.

## Privacy, safety, observability, and rollback boundaries

- No raw chat, names, identifiers, paths, fixture messages, prompts, URLs, or
  model/search evidence is copied into tracked records.
- Verification output is limited to aggregate counts, test status, and fixed
  configuration/state assertions.
- Existing private archive files remain read-only throughout implementation and
  verification.
- Production service configuration and process lifecycle are not modified.
- Rollback removes the shared test switch, regression assertion, and associated
  stable-spec sentence. No private archive rollback is needed because this phase
  does not write or rewrite archive data.

## Tests and verification plan

- Focused archive regression, including default-disabled and explicit `tmp_path`
  runtime integration tests.
- Proactive and bot-context tests that previously emitted the observed invented
  sequences.
- Python compilation for touched Python files.
- Static scan confirming archive enablement in tests is explicit and temporary.
- Full pytest when practical, with unrelated dirty-worktree failures reported
  rather than repaired in this task.
- `git diff --check` and Trellis task validation.

## Verification results

- Exact positive allowlist:
  `tests/test_chat_archive.py`, `tests/test_proactive_speaking.py`, and
  `tests/test_bot_reply_context.py`.
- Result: 77 passed.
- Expanded exact positive allowlist covered context, direct-reply inflight,
  inbound authentication, content-analysis bridge integration, session rhythm,
  group isolation, OCR routing, reply-to-bot, and persona/command event paths.
- Expanded result: 156 passed. The two allowlists are disjoint, for 233 passing
  tests in total.
- Named Python compilation for `tests/conftest.py` and
  `tests/test_chat_archive.py` passed.
- The two active daily archives and retained migration backup were checksum-
  compared before and after both allowlist runs. Both aggregate results were
  `private_archive_unchanged=yes`; no checksum, content, identifier, or private
  path was recorded in tracked artifacts.
- Static review confirmed ordinary pytest owns the shared disable switch and
  focused archive tests own the explicit temporary-service opt in. No archive
  production branch or fixture fingerprint was added.
- Trellis task validation and `git diff --check` passed.
- The runtime/archive production source remained unchanged.
- A broad repository test root was intentionally not executed because the
  current backend quality contract requires exact positive allowlists while
  sealed research partitions exist. This phase does not make a repository-wide
  or sealed-partition claim.

## Known limitations

- The change prevents future ordinary pytest pollution; it does not classify or
  remove historical contaminated rows.
- Non-pytest ad-hoc scripts that import production runtime while inheriting live
  configuration remain responsible for explicitly disabling side effects or
  installing temporary services.
- Other enabled private runtime outputs are outside this phase unless evidence
  shows the same test path mutates them and they block the current archive fix.

## Rollback point and next gate

Implementation commit:
`8fc8052ce0fc1943478dc95ccfb2fb4c8b72e96b`.

Code rollback parent:
`d8f2b84eee6ed8a2e62855bbd03ef6d49cf62598`.

Rollback reverts the implementation commit and does not delete or rewrite any
existing private archive. The completed gate is exact positive-allowlist evidence
that ordinary event-routing tests leave the authorized private archive
byte-identical while explicit `tmp_path` archive tests still pass. Historical
cleanup remains a separately authorized operation.

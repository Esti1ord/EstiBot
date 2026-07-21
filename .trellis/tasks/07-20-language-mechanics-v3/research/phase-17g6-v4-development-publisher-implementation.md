# Phase-17G6 V4 development publisher implementation

## Phase decision, goal, and scope

This phase implements the invented-only V4 development publication owner authorized by committed Phase-17G5E anchor
`598f62122caa4239c1caf304fe2643f68af8fab5` and anchor blob
`27c32c6f758bf3f55e2b8797079e49df5a0fbc53`.

The goal is a receipt-first, exact-once, actual-byte-bound publication lifecycle with a six-name public API and private
temporary-directory/fault seams. The public fixed entry remains unreachable while publisher implementation identities
are pending.

Created implementation paths:

```text
qq_hermes_bridge/language_mechanics_v4_development_publication.py
tests/test_language_mechanics_v4_development_publication.py
phase-17g6-v4-development-publisher-implementation.md
```

Material implementation failures are retained separately as Phase-17G6A, G6B, G6C, and G6D. No evaluator source/test,
fixture artifact, task context, backend specification, or fixed evidence file was modified.

## Frozen baseline and dual-source boundary

The publisher embeds the frozen evaluator lineage:

```text
evaluator source-freeze commit = 8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd
evaluator source Git blob = c07c885bf35108e8ac3df1bd734a511f3d049cc3
evaluator focused-test Git blob = f4b3ac449c9a204544441c1f76004c8d2287bc9c
```

The exact evaluator commit is always passed internally to `evaluate_development_bytes`; no caller or CLI field can
select the evaluator label. Public `source_commit` is the future publisher source-freeze label and binds receipt/failure
evidence only.

Publisher lifecycle constants remain:

```text
PUBLISHER_IMPLEMENTATION_COMMIT = "0" * 40
PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB = "0" * 40
PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB = "0" * 40
PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "0" * 40
FIXED_DEVELOPMENT_AUTHORIZED = False
```

Pending, mixed, malformed, uppercase, or non-false authorization states fail at `study_v4_publication:source` before
fixed target construction, fixed input access, or evaluator invocation. An invented all-nonzero lowercase state is
recognized only by private readiness tests; it does not authorize repository fixed execution.

## Exact public API and immutable outcome

The source exports exactly:

```text
LanguageMechanicsV4DevelopmentPublicationError
DevelopmentPublicationOutcome
validate_receipt_bytes
validate_failure_bytes
publish_fixed_development
main
```

Signatures and parameter kinds/defaults match G5C/G5D exactly. No public path, directory, root, output, role, seed,
threshold, fault, retry, force, overwrite, callback, reader, writer, or generic options seam exists. Python rejects
unknown/missing/duplicate/wrong-arity calls with built-in `TypeError` before domain code.

`DevelopmentPublicationOutcome` is frozen/slotted with exact field order. Receipt/result/failure bytes use `repr=False`.
It validates source first, then exact status/count/bytes types, actual receipt line count, and status-specific terminal or
incomplete invariants.

Implemented statuses:

```text
development_publication_passed
development_publication_failed
development_publication_failed_receipt_incomplete
```

Passed outcomes require a four-event success receipt and actual result bytes. Failed outcomes require one exact terminal
failure sequence and actual failure bytes. Incomplete outcomes require a valid 1..3-line nonterminal durable prefix and
at most one privately validated retained artifact. Retained result bytes are identity-bound to both nonterminal receipt
occurrences and become visible only after actual target write、fsync、readback、inode and private result validation。

## Governance maps

`PUBLISHER_PROTOCOL_IDENTITIES` has exactly fourteen keys. The normative publisher correction pair remains:

```text
24eabd518a0af31092ae9fb628c14d979f9ef18e
76fd072cd0d6ff445c9c6bcde1a66e5c632eafee
```

The corrected check pair is:

```text
8fb01ab57cbc576bdec757561d570e18c750bb38
162c08d7c565825244ea83ff677a249965cbd1ac
```

The G5E anchor pair is:

```text
598f62122caa4239c1caf304fe2643f68af8fab5
27c32c6f758bf3f55e2b8797079e49df5a0fbc53
```

The seven-key evaluator map binds evaluator freeze commit/blob/test plus G5 record and G5B check commit/blob. Both maps
require exact built-in dictionaries, exact source key tuple, exact literal equality, and lowercase-40 values. Tests
reject missing, extra, swap, wrong original/check/anchor blob, uppercase, and dictionary subclass mutations.

`attempt_started.protocol_identities_sha256` hashes the fourteen-key map. Its fixture identity digest binds the seven-key
map and literal expected manifest/development identities without adding receipt keys.

## Receipt and failure validators

Receipt events use exact root fields, canonical LF lines, event SHA-256, domain signature, previous-line SHA-256, source,
sequence, event-specific detail keys, cumulative operation counts, zero counts, and false claims.

Accepted terminal sequences are exactly:

```text
attempt_started -> evaluation_completed -> result_intent -> result_committed
attempt_started -> failure_committed
attempt_started -> evaluation_completed -> failure_committed
attempt_started -> evaluation_completed -> result_intent -> failure_committed
```

`validate_receipt_bytes` requires actual terminal result or failure bytes. Success recomputes the actual result identity
and binds all three receipt identity occurrences. Failure invokes the public failure validator with actual bytes and
checks terminal identity/stage.

`validate_failure_bytes` uses the shared private nonrecursive receipt parser, then validates exact failure schema,
publisher source, signed root, prefix event count, prefix SHA-256, stage, target states, counts, zero/false maps, and actual
failure identity. Receipt and failure validators therefore never recursively call one another.

Canonical maps are validated by exact key set and values; only explicit sequence arrays/events carry semantic order.

## Private receipt-first transaction

The private implementation-test transaction accepts only an exact platform `Path`, publisher source, and optional exact
`_FaultPlan`. It uses one stable directory fd and relative operations:

- no-follow directory/input/output opens;
- `O_EXCL` no-replace receipt/result/failure creation;
- exact mode `0644`, regular-file and single-link checks;
- exact bounded read/write loops;
- receipt append, fsync, readback, and parent-directory fsync;
- inode/device equality between written fd and reopened readback;
- actual result/failure canonical validation;
- no target delete, replace, rename, transaction retry, or overwrite.

`attempt_started` is durably appended and read back before either invented input is opened. Success records one manifest
open/read/decode, one development open/read/decode, one evaluator wrapper call, two internal cores, and one each result
create/write/fsync/readback/validation. A second call sees the existing receipt before input access and evaluator calls.

After a durable attempt, input/evaluation/result failures create at most one actual signed failure artifact and append a
terminal failure event. Receipt/failure preservation failure returns only the last verified prefix and only actual
privately validated artifact bytes. Before a verified attempt prefix, failure raises the earliest code and never
fabricates an incomplete outcome.

Bounded private fault coverage includes receipt creation, input, evaluation, result create/write/fsync/readback/inode/
validation, failure create/write/fsync/readback/validation, and terminal failure append. Short writes and one simulated
interruption continue within the same exact write loop; zero writes fail without starting a new transaction. Partial or
unverified result targets never expose intended in-memory bytes；only a fully validated target can be retained as
`committed_without_receipt`。

## CLI and content-safe observability

`main` accepts only exact built-in list/tuple argv containers containing exact strings. Import is inert. Static help writes
one fixed usage line to stdout. Invalid shape writes only `study_v4_publication:cli` to stderr. Exact CLI shape with
invalid source reaches `study_v4_publication:source`. Pending valid source also fails before path/input/evaluator.

Passed, failed, and incomplete outcomes write only the status line to stdout. Exceptions write only one fixed code to
stderr. No path, source value, receipt bytes, exception detail, errno, or input content is printed.

## Focused coverage and retained failures

The sole pytest target is:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_development_publication.py
```

Coverage includes exact API/signatures, Python binding rejection, outcome immutability/repr, all three statuses, 14/7
maps, lifecycle states, CLI streams/inertness, actual-byte success/failure binding, coherent receipt mutation, trailing/
truncated/reordered receipts, nonrecursive prefix binding, durable attempt, operation conservation, second-call zero
evaluation, symlink/hardlink/mode safety, O_EXCL/no-follow, short/EINTR/zero writes, result failure stages, incomplete
preservation, source-first collisions, privacy, and future/external capability zero.

Run history:

```text
G6A = 13 failed, 5 passed in 0.58s
G6B = 3 failed, 15 passed in 0.29s
post-G6B = 18 passed in 0.26s
G6C = 1 failed, 19 passed in 0.29s
corrected focused run = 20 passed in 0.28s
final lifecycle-expanded focused run = 20 passed in 0.29s
G6D corrected retained-result visibility run = 23 passed in 0.33s
```

G6A retains invented evaluator-envelope and canonical-map-order failures. G6B retains recovered-write fsync accounting
and durable-hardlink-failure oracle errors. G6C retains CLI monkeypatch scope contamination. G6D retains the synthetic
retained-result visibility finding and constructor-binding correction. None involved fixed reads.

## Final named checks and working identities

```text
focused invented-only pytest = pass, 23 / 23
named py_compile = pass, publisher source + focused test
named AST/import/capability scan = pass, 2 / 2 files
named source/test/G6/G6A/G6B/G6C whitespace checks = pass
Trellis implement context validation = 121 / 121
Trellis check context validation = 121 / 121
publisher source working Git blob = 4cc923b48b03a2c810d007bf8aa61ec9c1451e1b
publisher focused-test working Git blob = 804991f16333c0fa7c5bbaec97eee0aaf8a0a1d9
broad pytest/fixed publisher/fixture publisher/artifact regression/fixed readers = not run
```

The AST scan parsed only the two new executable files and rejected unexpected imports、dynamic import/eval/exec、network、
process、thread、spent V4 fixture publisher and historical artifact-regression capability tokens。These working blobs
are pre-commit identities for the exact reviewed bytes；they do not populate publisher lifecycle placeholders。

## Privacy, safety, and capability counts

```text
fixed manifest/development reads = 0 / 0
repository fixed receipt/result/failure creations = 0 / 0 / 0
future partition locator/path/stat/open/read/hash/decode/evaluate/import = 0
spent V4 fixture publisher imports/opens/calls = 0 / 0 / 0
historical artifact reader imports/calls = 0 / 0
real chat/private input reads = 0 / 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
```

Tests use invented canonical bytes and pytest temporary directories only. Source/tests/records contain no chat, QQ
identifier, nickname, prompt, URL, secret, private path, search evidence, fixed fixture leaf, model output, or bootstrap
sample index.

## Rollback, limitations, and next gate

Before commit, rollback removes only the three authorized G6 success paths while retaining the standalone negative
records if the implementation evidence is preserved. After commit, all G6/G6A/G6B/G6C identities remain immutable
history; later findings require new standalone records.

This implementation does not prove official Git/index/preflight state and does not authorize the public fixed entry.
Publisher source identities remain zero placeholders and authorization remains false. No official receipt/result/failure
exists.

The only next gate is a separate post-commit independent publisher implementation check. Only after that check and a
separate publisher implementation documentation anchor may an exact four-value publisher source freeze occur. Fixed
execution additionally requires a committed dual-source preflight.

```text
publisher implementation commit = pending
publisher source Git blob = pending
publisher focused-test Git blob = pending
publisher implementation record commit/blob = pending
publisher source freeze = unauthorized
fixed development execution = unauthorized
```

# Phase-17G8A V4 publisher lifecycle-aware focused-test protocol correction

## Correction decision

Phase-17G9A proves that the publisher source-freeze lifecycle and focused CLI test protocol were inconsistent. The test
relied on module base identities being all-zero, while the source freeze's purpose is to make those identities frozen
nonzero values. Under a valid freeze, the publisher correctly passes readiness; the test can then enter the real fixed
`Path`, which is outside invented-only focused-test authorization.

This correction freezes a non-circular replacement process: first keep the publisher source byte-identical to the
accepted all-zero blob; then commit the G9A failure and this correction; next create a separate independent correction
check and a separate correction anchor; only after those commits may the focused test be changed so every
pending/mixed/malformed/frozen lifecycle state is explicitly monkeypatched. No test may infer lifecycle from the module
base.

The corrected implementation will be test-only. It must bind unchanged publisher source plus a new focused-test blob.
After a post-commit independent check and a new corrected implementation anchor, a new exact four-value source freeze
may bind that corrected lineage. This correction does not change publisher behavior, API, governance, evaluator replay,
event order, operation accounting, filesystem conservation, privacy or future-zero capability.

## Baseline and triggering evidence

```text
corrected publisher implementation commit = fea0535c9a4c0e54cc9c1586ff449df4e5f3831b
accepted publisher source blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
accepted focused-test blob = 69bd3ed489862751685523592eaeffcfb5c9aa42
post-commit independent-check commit = 4ef96e37e9ecc8da8b57d02d50459068ccb59997
Phase-17G8 anchor commit = e7413244627bbf95660d136d27917f0817570cf6

failed uncommitted freeze source blob = 144a9387ea18c3a2a7be05a4cf9957f114baec1b
pytest during failed attempt = not run
triggering test = test_cli_streams_shape_help_and_pending_inertness
triggering valid-source transition = implicit pending base -> frozen readiness -> fixed Path
fixed development authorization = false
fixed reads = 0
```

Phase-17G9A remains standalone negative evidence. No source-freeze commit, receipt, result, failure or fixed read exists.

## Hypothesis and exact variable

Hypothesis: if every focused test explicitly installs its publisher identity lifecycle and routes frozen behavior only
through invented temporary/private seams or a monkeypatched public call, the same focused file can run safely and
deterministically against both pre-freeze and post-freeze publisher source.

Only changed executable variable in the later implementation:

```text
focused-test lifecycle setup = implicit module base -> explicit per-case monkeypatch
```

Explicit non-changes:

```text
publisher source behavior = unchanged
publisher source blob during test-only implementation = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
FIXED_DEVELOPMENT_AUTHORIZED = False
real fixed Path access = unauthorized
fixed manifest/development reads = unauthorized
publisher protocol/evaluator identity maps = unchanged
transaction, receipt/failure and filesystem semantics = unchanged
```

## Mandatory rollback before correction implementation

The failed four-value worktree attempt has already been reversed. Before any later focused-test edit, the committed and
worktree proof must remain:

```text
qq_hermes_bridge/language_mechanics_v4_development_publication.py Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
tests/test_language_mechanics_v4_development_publication.py Git blob = 69bd3ed489862751685523592eaeffcfb5c9aa42
publisher source diff from accepted implementation = empty
four publisher identity expressions = "0" * 40
FIXED_DEVELOPMENT_AUTHORIZED = False
```

The rollback is not a source implementation change. Do not commit it as a separate source commit, retain a partial
frozen state or change any publisher source line during test-only implementation.

## Lifecycle-aware focused-test contract

Every lifecycle-dependent case must explicitly install all four publisher implementation identities and exact built-in
`FIXED_DEVELOPMENT_AUTHORIZED=False`. Expected behavior must not depend on import-time or current-worktree values.

The four exact lifecycle classes are:

### Pending

```text
implementation commit = 40 zeros
owner blob = 40 zeros
test blob = 40 zeros
documentation anchor commit = 40 zeros
FIXED_DEVELOPMENT_AUTHORIZED = False
expected public fixed result = study_v4_publication:source before Path/evaluator
```

The valid-source CLI pending-inertness case must install this entire state inside its own monkeypatch context. It must
also make any real fixed `Path` construction or evaluator call fail the test immediately, proving the valid CLI source
still stops at publisher readiness.

### Mixed

At least one exact lowercase nonzero identity and at least one zero placeholder, with all four assignments and false
authorization explicit:

```text
expected public fixed result = study_v4_publication:source before Path/evaluator
```

### Malformed

All assignments are explicit, with at least one wrong-type, uppercase, non-hex or wrong-length identity and exact false
authorization:

```text
expected public fixed result = study_v4_publication:source before Path/evaluator
```

### Frozen invented state

All four identities are exact built-in, distinct, nonzero lowercase-40 invented values and authorization remains exact
false:

```text
_publisher_ready() = true
real fixed Path construction = forbidden
real fixed input/output access = forbidden
```

Frozen behavior may be proved only in one of these forms:

- call the existing private publication seam with invented inputs in a pytest temporary directory;
- monkeypatch `publish_fixed_development` when proving CLI dispatch/status-stream behavior;
- use a private invented seam that cannot resolve the repository fixed fixture path.

The actual frozen `publish_fixed_development` implementation must not be invoked in focused tests. A test must not
construct, stat, open, read, hash, decode, evaluate or write through its real fixed `Path`. Frozen CLI assertions must
monkeypatch the public call before invoking `main`, and must separately install explicit frozen identities plus false
authorization when the assertion is intended to represent frozen lifecycle behavior.

## Required focused-test behavior

The later test-only delta must preserve existing syntax, stream and transaction semantics while making lifecycle state
explicit:

- invalid CLI shape and help remain independent of publisher readiness;
- uppercase or malformed source still fails at `study_v4_publication:source` before lifecycle or path access;
- valid-source pending CLI explicitly installs four zeros plus `False` and fails at source before fixed `Path`;
- pending, mixed and malformed direct public-entry cases explicitly install all five state values and prove Path and
  evaluator inertness;
- frozen readiness explicitly installs four invented nonzero values plus `False`;
- frozen CLI success/failure stream behavior uses a monkeypatched public call and never the fixed path;
- invented transaction behavior continues through `_publish_in_directory(tmp_path, ...)` and existing private fault
  seams only;
- every monkeypatch context is self-contained so pytest order and pre-/post-freeze source state cannot affect results.

Do not weaken readiness, add an authorization bypass, catch a fixed-path error as expected evidence or change publisher
source to satisfy the old lifecycle-coupled test.

## Non-circular correction and evidence sequence

The required sequence is:

```text
1. restore publisher source to e6e28b... and retain old test 69bd3e...
2. commit Phase-17G9A failure + this Phase-17G8A correction as documentation evidence
3. create and commit a separate independent documentation correction check
4. create and commit a separate correction documentation anchor that does not prewrite its own commit/blob
5. change only tests/test_language_mechanics_v4_development_publication.py under the lifecycle contract
6. commit the test-only implementation plus a standalone implementation record
7. create a post-commit independent check binding implementation commit, unchanged source blob and new test blob
8. create a separate corrected implementation anchor that does not prewrite its own commit/blob
9. perform one new source-only four-value freeze using the corrected implementation/test/anchor lineage
10. create a separate source-freeze record and a separate independent source-freeze check
```

Every material correction, implementation, check, anchor, freeze and failure remains a standalone research document.
No later identity may be guessed or written before its owning commit exists.

## Test-only implementation boundary

The later implementation commit may change executable content only in:

```text
tests/test_language_mechanics_v4_development_publication.py
```

It may include its new standalone implementation record. It must prove:

```text
publisher source content changes = 0
publisher source Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
test lifecycle states = explicit pending + mixed + malformed + frozen
valid-source pending CLI = explicit four zeros + False + fixed-Path inertness
frozen behavior = invented tmp/private seam or monkeypatched public call only
focused pytest = pass
fixed Path/reads/writes = 0
```

No other test semantics, invented fixture topology, governance map, evaluator identity, event schema, error order,
operation-count claim, filesystem capability or future-zero checker may change. Any failure after the authorized test
delta requires another standalone record and stop.

## Corrected implementation and new source-freeze identities

The eventual new source freeze must not reuse the old Phase-17G8 four-value tuple. It must bind:

```text
PUBLISHER_IMPLEMENTATION_COMMIT
  -> new test-only corrected implementation commit

PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB
  -> e6e28b4971611b0e4d131c8423a4ef82fac2d9c6

PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB
  -> new lifecycle-aware focused-test Git blob

PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
  -> new corrected implementation anchor commit
```

The corrected implementation commit must own unchanged source blob `e6e28b...` and the new test blob. The new corrected
implementation anchor forms only after post-commit independent check. Only then may a source-only commit replace the
four zero expressions. `FIXED_DEVELOPMENT_AUTHORIZED` remains exact built-in `False`.

The old G8 anchor commit `e7413244627bbf95660d136d27917f0817570cf6` remains historical implementation evidence, but
its authorization to freeze with unchanged test blob `69bd3e...` is superseded by G9A. It cannot be used as the fourth
value of the corrected freeze.

## Privacy, safety, observability and rollback

```text
fixed Path construction = 0
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition operations = 0
fixture publisher/artifact regression imports or calls = 0 / 0
publisher source behavior changes authorized by correction = 0
```

All later focused evidence remains invented, offline and aggregate-only. Records must not include fixture leaves, chat,
QQ identifiers, nicknames, prompts, URLs, secrets, private paths, search evidence or model output.

Rollback before test-only implementation is exact source/test `e6e28b... / 69bd3e...`. After a corrected test-only
implementation commit, rollback means returning to that committed source/new-test pair. Do not resurrect attempted blob
`144a938...`, invoke the real fixed path or edit source behavior.

## Still unauthorized

This correction does not authorize:

- editing the focused test before correction independent check and correction anchor;
- changing publisher source before the new corrected source-freeze phase;
- committing or reusing attempted source blob `144a938...`;
- invoking the real fixed public publisher;
- fixed manifest/development reads or fixed receipt/result/failure creation;
- fixture publisher, artifact regression, selection/final or future access;
- evaluator modification;
- API, identity-map, event, receipt/failure, count, filesystem, privacy or CLI behavior changes.

## Named checks and next gate

This documentation phase permits only:

```text
git diff --no-index --check /dev/null -- exact new documents
git diff --check -- exact new documents and rollback source
named rollback source/test blob assertions
named four-placeholder + exact-False assertions
named no-placeholder/no-self-identity documentation assertions
named Markdown fence-parity checks
```

No pytest, py_compile, import, publisher, fixed reader, context/spec edit or artifact regression runs in this phase.

Named results for this correction-document phase:

```text
publisher source diff from HEAD = empty
publisher source/test blobs = e6e28b... / 69bd3e..., pass
publisher placeholder/authorization state = four zeros + exact false, pass
G9A/G8A untracked whitespace diagnostics = empty, pass
G9A/G8A Markdown fence count = 48 total, even, pass
named tracked diff whitespace check = pass
test/context/spec changes = 0 / 0 / 0
pytest/py_compile/import/publisher/fixed reader = not run, as required
```

After the G9A/G8A documentation commit, the only next phase is a separate independent correction check. Test-only
implementation remains unauthorized until that check and a separate correction anchor are committed.

```text
G9A root-cause classification = accepted for independent review
lifecycle-aware focused-test correction = specified
old G8 test-unchanged freeze authorization = superseded
publisher source = unchanged at e6e28b...
focused test = unchanged at 69bd3e...
fixed development execution = unauthorized
next authorized phase after commit = independent correction documentation check only
```

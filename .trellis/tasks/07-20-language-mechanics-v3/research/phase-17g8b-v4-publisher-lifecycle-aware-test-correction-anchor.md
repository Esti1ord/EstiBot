# Phase-17G8B V4 publisher lifecycle-aware test correction anchor

## Anchor decision

Phase-17G9A retained the first uncommitted publisher source-freeze focused-test lifecycle failure. Phase-17G8A then
froze a test-only, non-circular correction protocol, and Phase-17G8AA independently accepted the root-cause,
rollback, explicit five-field lifecycle contract, fixed-Path-zero boundary and future corrected freeze lineage.

The correction evidence and independent check are committed. Publisher source/test rollback identities are exact, all
four publisher implementation identities remain pending placeholders, authorization remains exact built-in `False`,
and the attempted frozen source blob was never committed.

This anchor restores and only restores authorization for the lifecycle-aware focused-test implementation described
below. Executable content may change only in
`tests/test_language_mechanics_v4_development_publication.py`. Publisher source must remain byte-identical to
`e6e28b4971611b0e4d131c8423a4ef82fac2d9c6`.

This document does not prewrite or guess its own commit/blob. Its actual Git identity exists only after commit and is
used as ancestry/authorization evidence for the later test-only implementation. It is not one of the eventual four
publisher source-freeze constants.

## Exact correction evidence identities

Original correction evidence:

```text
correction evidence commit = e2339b9bac689349b042d2d73b48f7812f5d3e4b
Phase-17G9A failure Git blob = f018a0129aa58e7e3a7e3cc2d8e0e0d92a45b26f
Phase-17G8A correction Git blob = 370041e46c9bf43695dccdadd3075ec7e83f0f6b
```

Independent correction check:

```text
independent-check commit = 4a9bc78bb294f1aae0bc008e6e5a375d878a94de
Phase-17G8AA independent-check Git blob = d91dd5bec56d2cd748c4feff8c18ab1c4f653680
G9A/G8A blobs at independent-check commit = f018a0... / 370041..., unchanged
```

The independent-check commit changes only the standalone G8AA document. It preserves G9A as separate negative
evidence and G8A as the normative correction. It does not rewrite the correction commit, failed attempt identity,
publisher source or focused test.

## Rollback source/test state

Named Git/source-state checks establish:

```text
qq_hermes_bridge/language_mechanics_v4_development_publication.py Git blob
  = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6

tests/test_language_mechanics_v4_development_publication.py Git blob
  = 69bd3ed489862751685523592eaeffcfb5c9aa42

PUBLISHER_IMPLEMENTATION_COMMIT = "0" * 40
PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB = "0" * 40
PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB = "0" * 40
PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "0" * 40
FIXED_DEVELOPMENT_AUTHORIZED = False
```

The failed uncommitted freeze source blob `144a9387ea18c3a2a7be05a4cf9957f114baec1b` is retained only in G9A historical
evidence. A committed-history `--find-object` projection is empty. The blob is not current source, an implementation
base, a rollback target or a permitted future freeze input.

The old Phase-17G8 anchor `e7413244627bbf95660d136d27917f0817570cf6` remains implementation history, but its
test-unchanged freeze authorization was superseded by G9A. It cannot authorize another source freeze with focused-test
blob `69bd3e...`.

## Exact authorized test-only implementation

The only executable path authorized after this anchor commits is:

```text
tests/test_language_mechanics_v4_development_publication.py
```

The implementation may change only lifecycle setup/assertions and a narrowly scoped test helper used solely to install
those lifecycle states. It must not change publisher source, production imports, public/private publisher behavior,
canonical fixtures, protocol/evaluator governance identities, receipt/failure schemas, event order, operation-count
claims, filesystem/inode contracts, privacy assertions or capability allowlists.

Every lifecycle-dependent test case must explicitly monkeypatch all five state values:

```text
PUBLISHER_IMPLEMENTATION_COMMIT
PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB
PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB
PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
FIXED_DEVELOPMENT_AUTHORIZED = exact built-in False
```

No test may infer pending or frozen state from the module import-time base, current source-freeze state, pytest order or
a previous monkeypatch context.

## Required explicit lifecycle cases

### Pending

All four identities are explicitly 40 zeros and authorization is explicitly false.

```text
valid public source -> study_v4_publication:source before Path/evaluator
valid-source pending CLI -> study_v4_publication:source before Path/evaluator
```

The valid-source case in `test_cli_streams_shape_help_and_pending_inertness` must install all four zero identities and
exact `False` inside its own monkeypatch context. Any real `Path` construction or evaluator call must be monkeypatched
to fail immediately. This proves pending readiness inertness instead of accepting an incidental fixed-path failure.

### Mixed

All four identities are explicitly assigned; at least one is a nonzero exact lowercase-40 value and at least one is 40
zeros. Authorization is explicitly false.

```text
valid public source -> study_v4_publication:source before Path/evaluator
```

### Malformed

All four identities are explicitly assigned; at least one is wrong type, uppercase, non-hex or wrong length.
Authorization is explicitly false.

```text
valid public source -> study_v4_publication:source before Path/evaluator
```

### Frozen invented

All four identities are explicitly assigned distinct nonzero exact built-in lowercase-40 invented values.
Authorization remains explicitly false.

```text
_publisher_ready() = true
real fixed Path construction = forbidden
real fixed input/output access = forbidden
```

Frozen CLI behavior must monkeypatch `publish_fixed_development` before calling `main`. The fake public call may return
invented status-only outcomes needed to verify stdout/stderr and exit-code behavior, but it must not call through to the
real fixed publisher.

Transaction behavior must continue to use `_publish_in_directory(tmp_path, ...)`, invented canonical input bytes and
existing private fault seams. No focused test may use the real `publish_fixed_development` while frozen or construct,
stat, open, read, hash, decode, evaluate or write through the repository fixed fixture path.

## CLI and transaction precedence retained

The test-only delta must preserve the existing boundaries:

```text
non-list/tuple argv or non-exact-string item -> study_v4_publication:cli
help shape -> usage output without publisher dispatch
invalid execution shape -> study_v4_publication:cli
malformed or uppercase source -> study_v4_publication:source before lifecycle/path
valid source + explicit pending/mixed/malformed lifecycle -> source before Path/evaluator
valid source + explicit frozen lifecycle + monkeypatched public call -> invented status stream only
invented publication transaction -> tmp/private seam only
```

No readiness bypass, authorization toggle, path-error expectation or source change may be introduced to preserve an
old module-base-dependent assertion.

## Standalone implementation and check sequence

After this anchor commit, the required sequence is:

```text
1. test-only implementation changes only tests/test_language_mechanics_v4_development_publication.py
2. create a new standalone lifecycle-aware focused-test implementation record
3. run the exact focused test target and named invented-only/static checks
4. commit test + standalone implementation record while source remains e6e28b...
5. create a post-commit independent check binding the new implementation commit, same source blob and new test blob
6. commit the independent check
7. create and commit a new corrected implementation anchor without prewriting its own commit/blob
8. only then may a new source-only four-value freeze be authorized
9. record and independently check that later source freeze in separate documents
```

Any focused run, static checker or source-identity failure requires a separate standalone failure record and stops
progression. Do not append implementation results to G9A, G8A, G8AA or this anchor.

## Test-only implementation acceptance gates

The new implementation record and post-commit check must prove:

```text
publisher source content changes = 0
publisher source blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
source four placeholders = all zero
FIXED_DEVELOPMENT_AUTHORIZED = exact built-in False
changed executable file = tests/test_language_mechanics_v4_development_publication.py only
pending/mixed/malformed/frozen five-field states = explicit and order-independent
valid-source pending CLI = four explicit zeros + False before Path/evaluator
frozen CLI = monkeypatched public call only
transaction coverage = invented tmp/private seam only
focused pytest = pass
fixed Path construction/reads/writes = 0 / 0 / 0
```

Named py_compile/AST/capability checks must remain unchanged or stronger. The test delta must not introduce new
filesystem, Git/index/repository, environment, fixture-owner, artifact-regression, runtime, network, process or
future-role capability.

## Future corrected source-freeze binding

This anchor does not authorize source freeze. A later corrected implementation anchor must independently bind the new
test-only implementation lineage. Only after that new anchor commits may a source-only freeze replace the four zero
values with:

```text
PUBLISHER_IMPLEMENTATION_COMMIT
  -> new test-only implementation commit

PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB
  -> e6e28b4971611b0e4d131c8423a4ef82fac2d9c6

PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB
  -> new lifecycle-aware focused-test Git blob

PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
  -> new corrected implementation anchor commit
```

The later source-freeze commit remains one publisher source file, exact four replacements, zero test/docs/context/spec
changes and `FIXED_DEVELOPMENT_AUTHORIZED=False`. It must reconstruct from `e6e28b...`, not attempted blob
`144a938...`, superseded G6 source or the old G8 frozen tuple.

## Privacy, safety, observability and rollback

```text
fixed Path construction = 0
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition operations = 0
fixture publisher/artifact regression imports or calls = 0 / 0
source behavior changes authorized = 0
source freeze authorized = false
```

All authorized tests remain invented, offline and aggregate-only. No record/test output may contain fixture leaves,
chat, QQ identifiers, nicknames, prompts, URLs, secrets, private paths, search evidence or model output.

Rollback before the test-only implementation commit is the accepted `e6e28b... / 69bd3e...` pair. After commit,
rollback means the new committed unchanged-source/new-test lineage. Never restore attempted source blob `144a938...`,
reuse the old G8 tuple or change publisher behavior to satisfy the prior lifecycle-coupled test.

## Still unauthorized

This anchor does not authorize:

- any publisher source change;
- publisher source freeze;
- changing `FIXED_DEVELOPMENT_AUTHORIZED`;
- invoking the real fixed publisher;
- fixed manifest/development reads;
- fixed receipt/result/failure creation;
- fixture publisher or artifact regression;
- selection/final or future access;
- evaluator modification;
- API, governance map, event, receipt/failure, count, filesystem, privacy or production CLI behavior changes.

## Trellis context routing

The following four documents must each occur exactly once in `implement.jsonl` and exactly once in `check.jsonl`, with
distinct accurate reasons:

```text
Phase-17G9A = retained first publisher freeze focused-test lifecycle failure
Phase-17G8A = normative lifecycle-aware focused-test correction
Phase-17G8AA = independent rollback/fixed-Path-zero/non-circularity check
Phase-17G8B = narrow test-only implementation authorization
```

No existing context row may be duplicated, replaced or merged into an aggregate row.

## Named checks and next gate

This anchor phase permits only:

```text
git diff --no-index --check /dev/null \
  .trellis/tasks/07-20-language-mechanics-v3/research/phase-17g8b-v4-publisher-lifecycle-aware-test-correction-anchor.md
git diff --check -- exact G8B + implement/check context files
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
named evidence identity, context uniqueness and source/test rollback-state assertions
```

No pytest, py_compile, import, source/test/spec edit, publisher, artifact regression or fixed artifact command runs in
this anchor phase.

Named check results:

```text
anchor untracked whitespace diagnostics = empty, pass
anchor Markdown fence parity = 36 fences, even, pass
named anchor/implement/check diff check = pass
G9A/G8A/G8AA Git blobs = f018a0... / 370041... / d91dd5..., pass
publisher source/test rollback blobs = e6e28b... / 69bd3e..., pass
publisher source/test worktree modifications = 0 / 0
publisher placeholder/authorization state = four zeros + exact false, pass
attempted blob 144a938... present in commit history = false, pass
G9A/G8A/G8AA/G8B implement-context uniqueness = 4 / 4
G9A/G8A/G8AA/G8B check-context uniqueness = 4 / 4
Trellis implement context validation = 129 / 129
Trellis check context validation = 129 / 129
pytest/py_compile/import/publisher/artifact regression/fixed artifact access = not run, as required
```

After this anchor commits, only the test-only implementation described above is authorized.

```text
correction evidence = committed and independently checked
rollback source/test state = accepted
test-only implementation = authorized only after this anchor commit
publisher source freeze = unauthorized
fixed development execution = unauthorized
future access = unauthorized
```

# Phase-17G9A V4 publisher source-freeze focused-test lifecycle failure

## Event and conclusion

The first Phase-17G9 constants-only publisher source-freeze attempt remained uncommitted and was stopped before pytest.
The exact four values authorized by Phase-17G8 produced source Git blob
`144a9387ea18c3a2a7be05a4cf9957f114baec1b` while the focused-test blob remained unchanged. Static review of the exact
focused allowlist then found that `test_cli_streams_shape_help_and_pending_inertness` implicitly depended on the
module-level publisher identities being all-zero.

With the source correctly frozen, its valid lowercase-source CLI case no longer stops at the pending source gate. It
passes `_publisher_ready()` and can enter the real fixed `Path` in `publish_fixed_development`. Running the focused file
under that state would therefore violate the intended invented-only/fixed-zero test boundary. Pytest was not run, the
fixed path was not constructed, and fixed manifest/development reads remained zero.

This is a focused-test lifecycle protocol failure, not a publisher implementation, source-freeze reconstruction,
governance-map, evaluator, transaction, filesystem-conservation, privacy or future-capability failure. The attempted
four-value freeze was reversed exactly and must not be committed or silently retried against the unchanged focused
test.

## Baseline and exact identities

```text
corrected publisher implementation commit = fea0535c9a4c0e54cc9c1586ff449df4e5f3831b
accepted publisher source blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
accepted focused-test blob = 69bd3ed489862751685523592eaeffcfb5c9aa42
post-commit independent-check commit = 4ef96e37e9ecc8da8b57d02d50459068ccb59997

Phase-17G8 anchor commit = e7413244627bbf95660d136d27917f0817570cf6
uncommitted attempted source blob = 144a9387ea18c3a2a7be05a4cf9957f114baec1b
worktree test blob during attempt = 69bd3ed489862751685523592eaeffcfb5c9aa42
source-freeze commit = absent
FIXED_DEVELOPMENT_AUTHORIZED = false
```

The source/test at the corrected implementation and independent-check commits are the accepted
`e6e28b... / 69bd3e...` pair. The superseded Phase-17G6 implementation remains historical evidence only and is not an
acceptable freeze or rollback identity.

## Exact attempted diff

The uncommitted publisher source changed one file and exactly four value expressions:

```text
PUBLISHER_IMPLEMENTATION_COMMIT
  "0" * 40 -> "fea0535c9a4c0e54cc9c1586ff449df4e5f3831b"

PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB
  "0" * 40 -> "e6e28b4971611b0e4d131c8423a4ef82fac2d9c6"

PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB
  "0" * 40 -> "69bd3ed489862751685523592eaeffcfb5c9aa42"

PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
  "0" * 40 -> "e7413244627bbf95660d136d27917f0817570cf6"
```

`FIXED_DEVELOPMENT_AUTHORIZED` remained exact built-in `False`. No API, governance map, evaluator identity, event,
receipt/failure schema, counter, filesystem seam, CLI branch, import, comment or formatting changed. No source-freeze
commit was created.

## Discovery and lifecycle interpretation

The focused CLI test contains a valid execution shape:

```text
main(["--execute", "--source-commit", <valid lowercase 40-hex>])
```

Its expected pending result is `study_v4_publication:source`, but the test does not explicitly install the four zero
publisher identities and exact `FIXED_DEVELOPMENT_AUTHORIZED=False`. Before freeze, the module base happened to supply
that state. After a correct freeze, the same case has a different lifecycle:

```text
CLI shape -> source syntax -> publisher readiness -> protocol/evaluator identities -> fixed Path -> publication
```

The frozen source therefore legitimately passes readiness. The test would then execute the real public fixed entry,
which constructs the repository fixture path and can proceed to fixed target/input operations. That behavior cannot be
used as invented-only focused evidence and cannot be allowed merely because the test previously passed in the pending
module base.

Therefore:

- the four-value source diff correctly made the frozen publisher lifecycle reachable;
- the valid-source CLI pending assertion coupled its expectation to module base instead of declaring pending state;
- changing publisher code to remain pending after valid freeze would be a regression;
- changing only the expected error or allowing the fixed path would violate fixed-zero evidence boundaries;
- the correct repair is lifecycle-aware focused-test setup with explicit pending/mixed/malformed/frozen monkeypatches;
- frozen behavior must be proved through invented temporary/private seams or a monkeypatched public call, never the
  real fixed `Path`.

## Commands and operation results

Only rollback/source-state and named documentation inspection occurred in this failure phase:

```text
attempted source blob supplied by stopped freeze = 144a9387ea18c3a2a7be05a4cf9957f114baec1b
post-rollback publisher source blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
post-rollback focused-test blob = 69bd3ed489862751685523592eaeffcfb5c9aa42
publisher four placeholders + exact false authorization = restored
pytest = not run
py_compile/import/publisher/fixed reader = not run
```

No broad/root pytest, publisher public entry, fixture publisher, artifact regression, development artifact test or fixed
artifact command ran.

Named documentation/rollback checks completed after the rollback and record creation:

```text
publisher source diff from HEAD = empty
publisher source/test blobs = e6e28b... / 69bd3e..., pass
publisher placeholder/authorization state = four zeros + exact false, pass
G9A/G8A untracked whitespace diagnostics = empty, pass
G9A/G8A Markdown fence count = 48 total, even, pass
named tracked diff whitespace check = pass
test/context/spec changes = 0 / 0 / 0
```

## Privacy, capability and zero-operation evidence

```text
fixed Path construction = 0
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition locator/path/stat/open/read/hash/decode/evaluate/import = 0
fixture publisher/artifact regression imports or calls = 0 / 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
pytest collection or test execution = 0
source-freeze commit created = false
```

The review used source structure and aggregate Git identities only. It did not record fixture leaves, chat, QQ
identifiers, nicknames, prompts, URLs, secrets, private paths, search evidence or model output.

## Stop, rollback and superseded authorization

The required rollback was completed without a commit:

1. exactly the four uncommitted values were returned to all-zero expressions;
2. publisher source returned byte-for-byte to `e6e28b4971611b0e4d131c8423a4ef82fac2d9c6`;
3. focused test remained `69bd3ed489862751685523592eaeffcfb5c9aa42`;
4. `FIXED_DEVELOPMENT_AUTHORIZED` remained exact built-in `False`;
5. no test, context, spec or other source file changed.

Phase-17G8 commit `e7413244627bbf95660d136d27917f0817570cf6` authorized a source freeze only while the focused test remained unchanged.
This lifecycle discovery supersedes that test-unchanged freeze authorization. G8 remains accepted historical evidence
for the corrected publisher implementation, but its exact old implementation/test/anchor tuple must not be used for
another freeze attempt.

## Next gate

Only the standalone Phase-17G8A lifecycle-aware focused-test protocol correction may proceed. It must preserve this
failure, freeze a non-circular correction/check/anchor/test-only-implementation sequence and keep source/fixed execution
unauthorized.

```text
first G9 source-freeze attempt = stopped before pytest and before commit
publisher implementation finding = false
focused-test lifecycle correction required = true
source rollback to e6e28b4971611b0e4d131c8423a4ef82fac2d9c6 = complete
old G8 test-unchanged source-freeze authorization = superseded
fixed development execution = unauthorized
```

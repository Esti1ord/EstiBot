# Phase-17F8A1 V4 artifact regression implementation failure

## Failure decision

The first focused execution of the new read-only V4 fixture artifact regression produced a valid implementation-stage
negative result:

```text
target = tests/test_language_mechanics_v4_fixture_artifacts.py
passed = 6
failed = 2
publisher imported = false
publisher called = false
fixed artifacts modified = false
```

This was a test-definition failure, not a fixed-artifact, receipt-chain, source-binding, topology, construction-isolation
or owner-replay failure. The six preceding tests had already verified the literal file identities, receipt/result binding,
deep owner validation and byte-identical pure-owner replay.

## Goal, hypothesis and scope

The Phase-17F8A regression is intended to be a permanent historical all-partition reader with no publisher or external
capability edge. The initial hypothesis was that broad source-substring and aggregate-byte deny lists would supplement
the exact canonical, identity and replay checks without creating false positives.

Only the new uncommitted regression test was under implementation. No source owner, publisher, fixed artifact, runtime,
model, search, QQ or production path changed.

## Exact failures

### Static capability false positive

The source scan rejected the pure owner's descriptive module docstring because it contains the word `runtime`. A prose
statement that the capability is absent is not an import, call edge or reachable symbol. Substring scanning therefore
did not measure the intended capability boundary.

Correction rule: use parsed imports and call targets for capability reachability. Retain exact publisher-function
definition discovery and dynamic guarded replay, but do not classify explanatory prose as executable capability.

### Aggregate privacy false positive

The byte deny list rejected the keys `cases` and `text`. In the manifest these are aggregate-safe fields: `cases` is a
topology count and `text` is an inventory-digest dimension. Neither contains a case body or candidate text.

Correction rule: reject content-bearing containers and tokens structurally, while separately collecting all sensitive
leaf values from the fixed partitions and proving none appears in manifest, receipt or result bytes. Aggregate count and
digest labels remain allowed.

## Privacy, safety, observability and rollback

The failure output contained only test names and assertion locations. It emitted no fixture literal, case, candidate,
member token, real chat, QQ identifier, prompt, URL, secret, private path, exception payload or search evidence. The
publisher module was not imported and no fixed runner, CLI, publication function, writer or network capability ran.

The implementation is still pre-commit, so the correction is limited to the new test. The fixed evidence is append-only
and must not be regenerated, overwritten or republished. If the corrected test exposes an actual identity or lifecycle
disagreement, retain that as a new failure instead of weakening the literal expectations.

## Next gate

Replace the two overbroad checks, rerun only the exact artifact-regression target, then run named `py_compile`, diff
validation and Trellis validation. Phase-17F8A remains incomplete until all literal identities, chains, signatures,
schemas, schedules, zero/false claims, isolation, privacy and publisher-unreachability checks pass together.

```text
fixed V4 evidence = unchanged
publisher lifecycle = permanently spent
artifact regression = correction pending
fixture lifecycle completion audit = unauthorized until corrected regression passes
development evaluator = unauthorized
```

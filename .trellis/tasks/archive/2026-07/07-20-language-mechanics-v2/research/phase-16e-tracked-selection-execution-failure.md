# Phase-16E tracked-selection execution failure

## Status, goal, and scope

The unique Phase-16E tracked-selection command entered its durable attempt and
then failed content-safely at the post-receipt Git-index stage. This standalone
record preserves the negative execution evidence and explains the failure
without rerunning the owner, reading the tracked selection fixture, or accessing
the sealed final fixture.

This phase adds only:

- `tests/test_language_mechanics_v2_selection_failure_result.py`;
- this execution-failure record.

It does not modify the frozen wrapper, canonical owner, fixture, evaluator,
protocol, source-freeze record, retained receipt/failure bytes, or any fixture.
It does not call the tracked runner, CLI, source HEAD owner, Git-index owner,
selection loader, or private writer.

## Unique execution and retained artifacts

The single authorized source was:

```text
5a6f7e31f2c9257db8546f62dd0a2801a5a89516
```

The unique command was:

```bash
./venv/bin/python -m qq_hermes_bridge.language_mechanics_v2_selection \
  --execute \
  --source-commit 5a6f7e31f2c9257db8546f62dd0a2801a5a89516
```

It exited `2` with the fixed status `selection:source_index`.

The result artifact is absent. The retained private artifacts are:

| Artifact | Mode | Bytes | SHA-256 | Replay signature |
|---|---:|---:|---|---|
| execution receipt | `0600` | 2216 | `d6f0497ae53232c50e40f47c42c5f4fbb14790964997169c227a4e01b6bf02a8` | `3c4443bc6c66d5bc8d1fb18a3dca6d0dfe4a609a9239cd05608bca800b9efaa7` |
| execution failure | `0600` | 2741 | `a5193bdb5298ff963e64234f3226d83613602ed14bb023a996f6242d68bfd35d` | `6325b9f6728d8e4f53d3ada28538ad45ceb10205af23f820ee1ab811dc1b1550` |

Both artifacts bind the exact source and frozen canonical, conformance,
fixture, evaluator, protocol, documentation, and wrapper implementation
anchors. Canonical parse, byte replay, SHA-256, and domain-separated signature
verification all succeed.

## Execution ordering and operation counts

The receipt has status `selection_attempt_started`, publication stage
`before_selection_locator`, selection authorization true, attempt count one,
execution count one, and all selection/final operation counts zero. Its durable
existence proves the tracked attempt was reserved before any selection locator,
Git entry, filesystem, hash, or decode operation.

The failure has status `selection_execution_failed`, stage `source_index`, and
attempt/execution counts exactly one. The retained ordinary input counts are:

| Prefix | accesses | path constructs | stats | opens | reads | hashes | decodes |
|---|---:|---:|---:|---:|---:|---:|---:|
| canonical conformance | 1 | 1 | 4 | 1 | 2 | 1 | 1 |
| manifest | 1 | 1 | 4 | 1 | 2 | 1 | 1 |
| development | 1 | 1 | 4 | 1 | 4 | 1 | 1 |
| selection | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| final | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Fixture regeneration is zero. Thus pre-receipt canonical conformance,
manifest, development validation, and development replay completed, but no
selection or final research input operation began.

## Read-only root-cause diagnosis

The retained failure is not a mechanics-gate failure. Read-only diagnosis of
the already consumed repository metadata found a structurally valid Git index:

- version: `2`;
- declared entries: `953`;
- checksum: valid;
- payload limit before checksum: `133862`;
- parsed entry end: `124652`;
- remaining extension bytes: `9210`;
- first extension signature: `TREE`.

The frozen parser intentionally accepts only an index whose padded entries end
exactly at the checksum boundary. Its final `offset != limit` guard therefore
rejects every post-entry extension, including Git's cache-tree `TREE`
extension, with `selection:source_index`.

An invented temporary regression constructs a valid version-2 index with one
entry, a correct checksum, and a length-framed `TREE` extension. The frozen
parser produces the same fixed failure. Removing only the invented extension
makes the same temporary index parse successfully. This reproduces the cause
without reading the real index or any research input.

The independent audit treats version `2`, declared count `953`, offsets
`133862`/`124652`, and first signature `TREE` as retained diagnosis statements;
it does not reopen the real index to derive them again. It independently checks
the recorded arithmetic: `133862 - 124652 = 9210` and
`124652 + 9210 = 133862`.

## Mechanics, advancement, and no-retry boundary

No selection payload was read or decoded and neither evaluator call occurred.
Consequently none of the fourteen mechanics gates executed; they are not false
gates and no mechanics conclusion exists. No result was composed or published.

The durable receipt permanently forbids another Phase-16E tracked-selection
attempt, even though the cause is an overly narrow preregistered index parser.
The failure artifact is authoritative retained evidence. It must not be deleted,
overwritten, reclassified as a mechanics negative result, or bypassed with a
new runner. Phase-16 final protocol advancement stops.

## Privacy, safety, and claim limits

Both retained artifacts report zero model, runtime, search, OCR, OneBot/QQ,
network, thread, process, subprocess, and private-input calls. Human-preference,
model-generated, runtime, and production-improvement evidence claims are all
false. Aggregate privacy verification is true.

The execution and this regression consumed no real chat, user identifier,
prompt, URL, environment value, model output, private path, selection content,
or final content. The strongest valid statement is only that the source-bound
attempt failed at the frozen Git-index compatibility boundary before selection
access.

## Tests and verification

The read-only regression pins:

- exact receipt/failure mode, size, bytes, SHA-256, canonical replay, schema,
  source, anchors, signatures, counts, claims, and privacy status;
- exact result absence;
- attempt/execution count one and failure stage `source_index`;
- all selection/final operations zero and exact ordinary-input counts;
- active runner, CLI, repository HEAD, real index, selection loader, and writer
  guards;
- literal frozen schema, signature-domain, operation-suffix, operation-count,
  artifact-root, source, anchor, byte-size, hash, and signature expectations
  that cannot self-update from mutable wrapper helpers or constants;
- explicit absence of mechanics result/gate fields and guards on development,
  selection-evaluation, composition, preflight, input-reader, artifact-probe,
  and publication entry points;
- synchronized mutation and valid re-signing rejection against the exact
  retained bytes, SHA-256, signature, and cross-domain identity;
- invented valid-v2 `TREE` extension rejection and no-extension acceptance;
- retained diagnosis arithmetic without reopening the real index;
- static absence of the sealed final basename and tracked selection input path.

Focused read-only regression:

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v2_selection_failure_result.py
```

Independent result: `5 passed in 0.07s`.

Combined Phase-16 read-only command:

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v2_canonical.py \
  tests/test_language_mechanics_v2_study.py \
  tests/test_language_mechanics_v2_selection.py \
  tests/test_language_mechanics_v2_selection_failure_result.py \
  -k 'not test_locked_constants_exact_gates_and_artifacts_absent and \
      not test_locked_preflight_fails_before_head_output_or_research and \
      not test_exact_execute_is_locked_before_head_or_artifact_probe'
```

Independent result: `92 passed, 3 deselected in 55.03s`. The three deselections are the
unchanged implementation-phase assertions that require authorization false, a
zero wrapper implementation anchor, and all execution artifacts absent. They
are inapplicable after the committed source-freeze and retained attempt, and
this failure-evidence phase does not modify the frozen wrapper test.

Repository-safe testing explicitly excludes:

```text
tests/test_language_realization_factorial_fixture.py
tests/test_language_mechanics_v2_fixture.py
```

It also applies the same three stale implementation-lock deselections. Result:
`2272 passed, 3 deselected in 170.21s`.

Additional final commands:

```bash
./venv/bin/python -m py_compile \
  tests/test_language_mechanics_v2_selection_failure_result.py
./venv/bin/python -m pytest -q tests/test_documentation_consistency.py
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v2
git diff --check
```

Independent results: compile passed without output; documentation consistency
reported `6 passed in 0.03s`; Trellis reported 14 valid implementation entries
and 14 valid check entries; no-index whitespace/diff checks passed without
output.

Final read-only artifact checks reconfirmed receipt mode/size `0600/2216` and
failure mode/size `0600/2741`, with the exact SHA-256 values recorded above.
The result path remains absent as both a normal path and symlink. Explicit
HEAD-tree-to-worktree comparisons, performed without reading the real Git index,
show no frozen-wrapper, frozen wrapper-test, or source-freeze-record
modification. This phase adds only the regression and this record. The already
retained receipt and failure remain untracked evidence with unchanged exact
identities.

## Independent checker findings

The independent checker found no artifact, wrapper, execution-order, privacy,
or interpretation blocker. It strengthened the regression before accepting the
evidence:

1. Removed expected operation counts, schemas, signature domains, operation
   suffixes, and repository root derived from mutable wrapper helpers/constants;
   every retained expectation is now a literal frozen value.
2. Expanded fail-fast guards to cover preflight, generic input reads,
   development replay, selection evaluation, outer composition, artifact
   probes, active runner/CLI, HEAD lookup, real index lookup, selection loading,
   and private publication.
3. Added explicit proof that receipt/failure contain no mechanics gates,
   condition metrics, contrasts, intervals, pass field, or evaluator-call
   evidence.
4. Added hostile synchronized re-sign checks: modified receipt/failure payloads
   can receive internally valid domain signatures, but cannot match the retained
   exact bytes, SHA-256 values, signatures, or opposite signature domains.
5. Pinned the recorded version/count/offset/extension diagnosis and verified its
   arithmetic without reopening the real index.

No runner, CLI, repository HEAD owner, writer, real index, selection loader,
selection fixture, or final fixture was called or read during the independent
audit.

## Future-v3 lesson

A future, separately preregistered owner should distinguish index entry parsing
from extension parsing. Before any future tracked attempt, it should freeze an
exact allowlist of length-framed extension signatures, validate every extension
header and declared length to the checksum boundary, reject unknown or malformed
extensions, and document whether content such as cache-tree metadata is ignored
after structural validation. This compatibility rule must be tested with
invented indexes and committed before authorization.

That lesson cannot be retrofitted into Phase-16E to justify a retry. Changing the
current parser after observing this failure would violate the exact-once source
freeze and receipt boundary.

## Rollback

The new regression and this record can be removed before their own evidence
commit without changing the retained execution state. The receipt and failure
artifacts cannot be rolled back. Code rollback may restore earlier sources but
must preserve both artifacts, their hashes/signatures/counts, the result's
absence, and the permanent no-retry decision.

## Commit anchors

Execution source commit:
`5a6f7e31f2c9257db8546f62dd0a2801a5a89516`.

Failure-evidence regression commit:
`91bb638c8c87fd3253a1bed22eb9e6781e7a87b0`.

Regression test Git blob:
`6baaf47f262f7eca10815f4ddf73aa60f4ad1adb`.

Research-record pre-anchor Git blob:
`8e12723dc35a05a7e07d446a1570716272ac3825`.

Execution receipt Git blob:
`fb21971073e0610075fa7b13c596aa964033b94d`.

Execution failure Git blob:
`d99e4dd29994d23b0c3f7def020a00aaff0d8089`.

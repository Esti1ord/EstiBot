# Phase-17A Git-index invented conformance result

## Phase decision

Phase-17A has produced and published its fixed invented Git-index conformance
artifact after the protocol, owner implementation, independent check,
documentation anchor, and constants-only provenance freeze were committed.

The retained outcome is:

```text
status = conformance_passed
positive vectors = 11/11
hostile vectors = 65/65
total vectors = 76/76
```

This is deterministic invented binary-format evidence only. It is not a real
repository-index observation, language-mechanics result, selection/final
attempt, model-generation result, human-preference result, runtime result, or
production-improvement result.

## Goal, hypothesis, and scope

The goal was to execute steps 10–12 of the frozen Phase-17A protocol without
changing the frozen parser or focused test:

1. prove that the current owner bytes equal the owner blob at the
   provenance-freeze source;
2. execute the exact invented conformance command twice;
3. validate both raw stdout byte streams through the canonical owner and the
   owner result validator with expected-byte binding;
4. require both streams to be byte-identical;
5. publish the already validated bytes once, without replacement;
6. add a separate read-only artifact regression.

The falsifiable publication hypothesis was:

- both independent CLI executions return exit `0` and no stderr;
- both stdout streams are strict canonical UTF-8 JSON with one trailing LF;
- both streams pass `validate_conformance_result` with their own exact bytes;
- both streams equal `conformance_bytes` for the frozen source;
- both streams are byte-identical;
- the no-replace publication creates one regular, single-link `0644` artifact;
- the retained artifact passes exact identity, canonical replay, owner replay,
  privacy, zero-call, and false-claim checks.

In scope were only the fixed aggregate artifact, a new read-only artifact test,
this standalone record, and one temporary publication helper removed before
handoff.

Out of scope were the real Git index, repository runtime state, all language
fixtures, all selection/final fixtures, user dirty paths, tracked wrappers,
receipt/result/failure owners, model/search/runtime/QQ/network activity, and any
language-quality conclusion.

## Authoritative provenance

| Identity | Exact value |
|---|---|
| provenance-freeze source commit | `ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2` |
| owner blob at that source | `8a0ac40aa745d628c9aa8b980a5c33f092dbd4af` |
| protocol commit | `6f8e873f6a7610cffbdf7463b304413618649997` |
| protocol pre-anchor blob | `6a5f4fbd5337e908f9e99f5798e18d9f42c93041` |
| protocol documentation anchor | `850fa25aef49f08b2221e0ec56b92666578933e4` |
| owner implementation commit | `f18fbec622881a7102f9bf962bbd3f911d5e4b9a` |
| implementation owner blob | `9b93c702a7dfbb797b0e9c18a280f9d528eb0a6f` |
| implementation focused-test blob | `2e4e1e785a460bde97ac5407cdacf22d8ac8172c` |
| implementation documentation anchor | `c583b217ff1f4c46c3f1cfad3326fdecb437f9ed` |

Before any conformance command, a temporary helper obtained the historical
owner blob through Git object storage and compared those bytes with the current
owner file. It also independently recomputed the current file's Git blob ID.
Both comparisons matched `8a0ac40aa745d628c9aa8b980a5c33f092dbd4af`.

This verification did not read the working Git index. The fixed artifact was
also proved absent through a lexical `lstat` check; it was neither an existing
file nor a symlink before publication.

## Exact double execution

The command was executed twice with the same exact argument vector:

```bash
./venv/bin/python -m qq_hermes_bridge.language_mechanics_v3_git_index \
  --conformance \
  --source-commit ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2
```

The temporary helper used direct argument-vector execution with stdout and
stderr pipes. It did not use shell redirection and did not write either raw
stream to an intermediate file.

For each execution, before comparison or publication, it required:

```text
return code == 0
stderr == empty bytes
canonical.validate_canonical_bytes(stdout) succeeds
owner.validate_conformance_result(payload,
    expected_canonical_bytes=stdout) succeeds
owner.conformance_bytes(source_commit=source) == stdout
```

The two independently captured stdout byte strings were exactly equal. The
helper retained only the validated in-memory bytes selected for publication;
no per-vector raw index bytes, paths, object IDs, or opaque `TREE` payload were
written to disk.

## Publication contract and observed helper reporting error

### Successful no-replace publication

The helper published the validated bytes to the fixed path using:

- `O_WRONLY | O_CREAT | O_EXCL`;
- `O_NOFOLLOW` where available;
- creation mode `0644`;
- one complete `os.write` equal to the full byte count;
- file `fsync`;
- descriptor inode capture;
- post-publication `lstat` checks for regular type, non-symlink type, `0644`,
  single link, exact inode, and exact size;
- one no-follow read-back comparing exact bytes;
- inode-bound cleanup only on a publication failure.

No existing target could be overwritten. The retained artifact was created
once and was not replaced or re-published.

### Transparent post-publication reporting failure

After successful validation and successful `O_EXCL` publication, the temporary
helper attempted to print aggregate metadata using the incorrect dictionary key
`positive_passed`; the frozen result uses `positive_passes`. This caused a
post-publication Python `KeyError` and helper process exit `1`.

The event ordering was:

```text
owner provenance match
  -> first CLI validation
  -> second CLI validation
  -> byte equality
  -> successful O_EXCL publication and exact read-back
  -> metadata-print key lookup
  -> KeyError / helper exit 1
```

This was not a conformance failure and did not occur inside the owner, canonical
validator, double-run comparison, writer, or artifact read-back. The artifact
already existed as the exact verified inode before the reporting-only lookup.

The command was not rerun, the artifact was not deleted, overwritten, or
re-published, and no alternate artifact was created. Instead, independent
post-publication validation loaded the retained bytes and proved all metadata,
canonical replay, signature, owner replay, file type, mode, and link identity.
The temporary helper was then deleted.

## Retained artifact identity

Path:

```text
tests/fixtures/language_mechanics_v3_git_index_conformance.json
```

| Field | Exact value |
|---|---|
| schema | `language-mechanics-v3-git-index-conformance-v1` |
| schema version | `1` |
| status | `conformance_passed` |
| evidence kind | `invented_git_index_conformance_only` |
| provenance source | `ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2` |
| byte count | `29597` |
| SHA-256 | `250e1077d9870a2d831d685e78502da8dd1af7f742efcce3b105e5de9048117a` |
| Git blob | `9f754a4b144dded086cda74367e625279500c79e` |
| replay signature | `3ad28717fd48874edafd77c63c63f8f3cab0ae5159aba5c7202ed148a8fc4931` |
| mode | `0644` |
| link count | `1` |
| type | regular, non-symlink |
| LF count | `1`, final byte is LF |

The Git blob is a Git object identity, not an authentication claim. The replay
signature is an unkeyed deterministic domain digest, not an external signature
or provenance authority.

## Aggregate conformance result

| Family | Frozen count | Passed |
|---|---:|---:|
| positive vectors | 11 | 11 |
| hostile vectors | 65 | 65 |
| total vectors | 76 | 76 |

All 56 frozen contract-branch identities are present and true:

- 31 fixed content-free error identities;
- 25 successful-path identities.

The retained records contain only vector names, input byte counts, invented
input SHA-256 values, fixed codes, version/count aggregates, boundary coverage,
and booleans. They contain no raw index bytes, pathnames, related object IDs,
stat cache, extension payload, private filesystem path, exception text, prompt,
URL, or language fixture content.

## Read-only artifact regression

New path:

```text
tests/test_language_mechanics_v3_git_index_artifact.py
```

The test reads only the retained invented aggregate artifact. It verifies:

- regular, non-symlink type;
- exact `0644` mode and single link;
- byte count, SHA-256, Git blob, and exactly one trailing LF;
- exact source, schema, status, evidence kind, and signature;
- canonical parse and byte replay;
- `validate_conformance_result(..., expected_canonical_bytes=data)`;
- `conformance_bytes(source_commit=source) == retained bytes`;
- `run_conformance(source_commit=source) == retained payload`;
- 11/11 positive, 65/65 hostile, and 76/76 total outcomes;
- exact 56-ID contract order through the frozen contract field and exact
  coverage-key set;
- exact owner/test/documentation identities;
- aggregate privacy, all zero external/private counts, and all false evidence
  claims.

The test does not modify the frozen owner test and does not call a repository,
Git index, fixture, selection/final owner, network, model, search, runtime, QQ,
thread, process, or subprocess boundary.

## Privacy, safety, and zero-call evidence

Every retained external/private field is exact integer zero:

```text
filesystem_reads
git_index_reads
repository_head_reads
fixture_reads
selection_reads
final_reads
model_calls
runtime_calls
search_calls
ocr_calls
onebot_qq_calls
network_calls
thread_calls
process_calls
subprocess_calls
private_input_reads
```

Every evidence claim is exact false:

```text
human_preference_evidence
model_generated_evidence
language_mechanics_evidence
runtime_evidence
production_improvement_evidence
```

The external helper's two Python child processes and historical Git-object
lookup are publication-orchestration operations, not owner aggregate calls.
They did not read the real index or future fixtures and are not presented as
zero process activity by the publication environment. The zero counts describe
the frozen invented owner execution itself.

## Tests and verification

The initial artifact-only regression after two assertion corrections reported:

```text
5 passed in 0.16s
```

The corrections changed only the new regression:

1. canonical JSON sorts object keys, so coverage key membership is compared as
   a set while the frozen ordered list is checked through the contract field;
2. `object_id` and extension-payload coverage labels are permitted exact
   booleans rather than raw data, matching the implementation privacy contract.

The first combined command without provenance-era deselections produced four
expected failures in the frozen implementation test: all four still assert that
the future anchors are zero and that conformance remains locked. The frozen test
was not modified. As preregistered by the provenance-freeze record, the final
evidence command deselected exactly those four obsolete zero-anchor assertions:

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v2_canonical.py \
  tests/test_language_mechanics_v3_git_index.py \
  tests/test_language_mechanics_v3_git_index_artifact.py \
  --deselect=tests/test_language_mechanics_v3_git_index.py::test_protocol_constants_locked_identity_and_exact_orders \
  --deselect=tests/test_language_mechanics_v3_git_index.py::test_locked_conformance_checks_source_then_anchor \
  --deselect=tests/test_language_mechanics_v3_git_index.py::test_cli_import_default_help_invalid_and_locked_are_inert \
  --deselect=tests/test_language_mechanics_v3_git_index.py::test_independent_contract_branch_evidence_is_complete
```

Result:

```text
29 passed, 4 deselected in 1.70s
```

The new artifact regression supplies the positive provenance-aware source,
signature, exact-byte, and owner-replay evidence that the obsolete locked tests
cannot express.

Compile:

```bash
./venv/bin/python -m py_compile \
  qq_hermes_bridge/language_mechanics_v3_git_index.py \
  tests/test_language_mechanics_v3_git_index.py \
  tests/test_language_mechanics_v3_git_index_artifact.py
```

Result: exit `0`, no output.

Documentation consistency:

```bash
./venv/bin/python -m pytest -q tests/test_documentation_consistency.py
```

Result: `6 passed in 0.04s`.

Trellis validation:

```bash
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
```

Result: `implement.jsonl` and `check.jsonl` both contain 11 valid entries; all
validations passed.

Repository-index-independent `git diff --no-index --check` reported no
whitespace finding for the artifact and new test. It initially reported one
blank line at EOF in this record; that line was removed, after which this record
also produced no whitespace finding. The expected exit code for a clean new file
comparison remains `1` because the file differs from `/dev/null`; only emitted
whitespace diagnostics are findings.

The independent checker then ran the repository-safe suite with both sealed
fixture tests ignored, the four obsolete Phase-17A zero-anchor assertions
deselected, and four retained Phase-16 selection/source-index assertions
deselected according to their existing evidence boundary. Result:

```text
2289 passed, 8 deselected in 171.26s
```

No real Git index or selection/final fixture was read by that check.

## Independent check and historical-proof boundary

The independent checker reproduced the retained artifact's exact file identity,
canonical parse, domain signature, owner replay, 11/65/76 vector totals, all 56
contract identities, privacy claims, owner provenance blob, and frozen focused-
test blob. It also confirmed that the new regression is read-only and that this
record distinguishes the successful publication from the later reporting-only
`KeyError`.

One provenance limitation remains explicit: the temporary helper and its raw
process transcripts were deleted before independent review, and no separate
durable publication receipt was created. The committed artifact and regression
can independently prove the exact retained bytes and current file state, but
they cannot retrospectively prove the historical two-process chronology,
historical `O_EXCL` syscall, or absence of an identical-byte replacement before
the checker inspected the file. Those historical details are transparent
implementation-record claims, not independently replayable facts.

This limitation does not change the conformance outcome because any retained
artifact must still equal the deterministic owner bytes for the frozen source,
but it narrows the strength of the publication-procedure provenance claim.
Future publication phases should preserve a content-safe durable receipt before
removing their helper, including command identity, return-code/stderr summaries,
the two stdout hashes, equality result, target precondition, creation flags,
post-write inode/mode/link checks, and helper outcome. Such a receipt must not
contain raw private input or future-fixture content.

## Interpretation and limitations

What this result proves:

- the frozen invented owner accepts every preregistered positive input;
- it rejects every preregistered hostile vector with its exact code;
- its aggregate result is deterministic under two independent CLI processes;
- its result is canonical, signed, privacy-minimized, and exactly replayable;
- the provenance-frozen owner can reproduce the retained artifact bytes.

What it does not prove:

- that a real repository index is clean or accepted;
- compatibility with index v4, split index, SHA-256 object format, multiple
  extensions, or any extension other than one opaque `TREE`;
- cache-tree semantic correctness;
- any language-mechanics direction or gate;
- model output quality, human preference, real-group generalization, runtime
  safety, or production improvement;
- external cryptographic authentication.

Coverage remains a frozen vector/branch matrix, not an instrumentation-derived
line or branch percentage.

## Rollback and evidence retention

Before evidence commit, rollback may remove the new aggregate artifact, new
artifact regression, and this record together. It must not modify the frozen
protocol, owner implementation, owner test, implementation record, or
provenance-freeze identities.

After evidence commit, the exact artifact bytes, identities, vector outcomes,
reporting-only helper failure, and limitations become historical evidence. A
future correction must use a new standalone protocol and new artifact identity;
it must not overwrite this artifact.

## Commit anchors

Conformance evidence commit:
`ce8533599bfaa18614a9e321949e2e55286b9824`.

Artifact Git blob from the evidence commit tree:
`9f754a4b144dded086cda74367e625279500c79e`.

Read-only regression Git blob from the evidence commit tree:
`332c1af969867a878cb0b176239997c55badd57a`.

Result-record pre-anchor Git blob from the evidence commit tree:
`e6f4167b248905c1d58003064b182cedaf457eee`.

This documentation-only backfill changes no artifact, owner, vector, parser,
test, signature, or result semantics. Its own conformance documentation anchor
is the commit that contains this backfill and must be resolved from Git history
after commit; it cannot self-name inside the same commit.

No tracked selection/final attempt or receipt exists in this phase.

## Gate for the next phase

Phase-17B fixture authoring remains blocked until:

1. focused canonical + owner + artifact regression is green;
2. compile, documentation, Trellis, static ownership, and no-index whitespace
   checks are green;
3. artifact/test/result-record changes are independently reviewed;
4. artifact, read-only regression, and this record are committed as a distinct
   evidence commit;
5. artifact byte count, SHA-256, Git blob, replay signature, source, and evidence
   commit are backfilled through a later documentation anchor;
6. backend specs are updated in a separate spec commit.

## Commit anchors

Conformance evidence commit: pending main-agent commit.

Artifact Git blob: `9f754a4b144dded086cda74367e625279500c79e`.

Read-only artifact test Git blob: pending evidence commit.

Research-record pre-anchor Git blob: pending evidence commit.

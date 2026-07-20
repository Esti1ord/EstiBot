# Phase-17A Git-index owner implementation

## Phase decision

Phase-17A implements the locked, invented-input-only Git-index contract owner
and its focused conformance tests. The owner accepts exact in-memory `bytes`,
parses Git index versions 2 and 3, validates the one allowed opaque `TREE`
extension, and projects only caller-declared related paths. The focused suite
passes all 11 positive and 65 hostile vectors.

This is an implementation phase, not an evidence-publication phase. It did not
read a real Git index, repository HEAD, a language-mechanics fixture, selection,
or final partition. It did not create a conformance artifact and did not invoke
the evidence CLI. The four future implementation/test/documentation anchors
remain the exact zero identity required by the frozen protocol.

## Goal, hypothesis, and scope

### Goal

Implement the protocol frozen in
`phase-17a-git-index-contract-and-conformance-protocol.md` without widening its
authority: one standard-library bytes parser, one exact aggregate conformance
result, one inert-by-default CLI, and tests using only invented byte vectors.

### Falsifiable implementation hypotheses

- **H17A-I1:** all 11 frozen positive vectors parse and project exactly.
- **H17A-I2:** all 65 hostile vectors fail with their frozen low-cardinality
  error code.
- **H17A-I3:** v3 extended flags are decoded exactly while v2 extended entries,
  zero/reserved v3 extended words, and nonzero stages fail closed.
- **H17A-I4:** zero or one bounded `TREE` extension is accepted as opaque bytes;
  unknown, duplicate, oversized, truncated, or trailing extensions fail closed.
- **H17A-I5:** two independent invented conformance runs produce byte-identical
  canonical results and expected-byte replay rejects a different valid canonical
  byte tree.
- **H17A-I6:** no filesystem, Git command, spent Phase-16 owner, future fixture,
  runtime, network, model, search, QQ, or process path is reachable.
- **H17A-I7:** aggregate output contains only identities, schemas, names, hashes,
  fixed codes, counts, and booleans; it contains no raw entry or extension data.

### In scope

- `qq_hermes_bridge/language_mechanics_v3_git_index.py`;
- `tests/test_language_mechanics_v3_git_index.py`;
- this standalone implementation record;
- invented version-2/version-3 byte construction, parsing, projection,
  aggregation, canonical replay, privacy, CLI, and static-ownership tests.

### Out of scope

- reading or statting `.git/index` or repository HEAD;
- opening development, selection, or final fixtures;
- importing or calling `language_mechanics_v2_selection`;
- creating the tracked owner, source freeze, receipt, result, failure, or final
  owner;
- creating or publishing a conformance artifact;
- executing the conformance CLI as evidence;
- model, human-preference, runtime, search, OCR, OneBot/QQ, network, thread, or
  production-improvement claims.

## Baseline, variables, and experimental conditions

The authoritative baseline is:

| Identity | Value |
|---|---|
| Phase-17A protocol commit | `6f8e873f6a7610cffbdf7463b304413618649997` |
| protocol pre-anchor Git blob | `6a5f4fbd5337e908f9e99f5798e18d9f42c93041` |
| protocol documentation anchor | `850fa25aef49f08b2221e0ec56b92666578933e4` |
| owner implementation commit | forty zeroes |
| owner implementation Git blob | forty zeroes |
| owner test Git blob | forty zeroes |
| implementation documentation anchor | forty zeroes |

The protocol variables are binary-format conditions rather than language
quality variables:

| Feature group | Positive conditions | Hostile conditions |
|---|---|---|
| version/header | `DIRC`, v2, v3 | bad signature, v1, v4, oversized version |
| checksum | SHA-1 over all pre-checksum bytes | one-byte header, entry, extension-header, extension-payload, or checksum mutation |
| entries | bounded count, complete base entry | count overflow, declared/base truncation |
| base flags | exact/sentinel name length, assume-valid, stage zero | v2 extended bit, nonzero stage |
| v3 extended flags | skip-worktree, intent-to-add, or both | truncated/zero/reserved extended word |
| mode/object | regular, executable, unrelated symlink/gitlink; opaque 20-byte object ID | unsupported mode; invalid public object-ID constructor input |
| path/order | strict UTF-8 lexical path, raw `(path, stage)` order | missing NUL, invalid UTF-8/lexical/length, duplicate or unsorted entries |
| padding | zero padding to the 8-byte entry boundary | missing, nonzero, or cross-boundary padding |
| projection | exact sorted related paths and exact expected fields | invalid scope, missing path, or any expected-field mismatch |
| extensions | none or one bounded opaque `TREE` | header fragments, unknown signature, duplicate/second extension, oversize, truncation, trailing bytes |
| aggregate | canonical signed replay, exact schema/counts, zero/false privacy claims | schema/signature/replay/privacy/canonical tamper |
| CLI/anchors | inert import/default; exact locked invocation shape | invalid arguments, invalid source, or zero anchor |

## Implementation and design decisions

### Bytes-only parser and public surface

The module exposes the frozen 12-name API order:

```text
ExpectedRelatedEntry
RelatedIndexEntry
GitIndexSnapshot
GitIndexConformanceCase
LanguageMechanicsV3GitIndexError
parse_index
validate_related_projection
conformance_cases
run_conformance
conformance_bytes
validate_conformance_result
main
```

All public data classes are frozen and slotted. Exact built-in types are
required at trust boundaries; bytes/list/tuple subclasses, bool-for-int, scalar
conversion hooks, malformed paths, and mutable expected containers are not
coerced.

The parser validates total size before SHA-1, then header/version/count, entries,
padding, related projection, and extensions. Entry ordering is checked on the
raw `(path_bytes, stage)` pair before the public stage-zero rejection. This
ordering is intentional: the hostile `entry_unsorted_stage` vector must map to
`index_v3:entry_order`, while an otherwise ordered nonzero-stage entry maps to
`index_v3:entry_flags`.

Only regular and executable related entries are projected. Symlink and gitlink
entries are admitted only as unrelated entries, proving suppression without
exposing their path or object ID in aggregate output.

### v3 extended flags

Version 2 rejects the base extended bit. Version 3 requires a nonzero extended
word when that bit is set and admits only skip-worktree (`0x4000`) and
intent-to-add (`0x2000`). The word is decoded but the 20-byte object name remains
opaque; intent-to-add does not require a special object identity.

### Extension boundary

After all declared entries, the parser admits zero extensions or exactly one
uppercase `TREE` extension. Its length is big-endian, bounded at 1 MiB, and must
end exactly at the checksum boundary. The payload is never decoded, retained,
or returned; only extension count and payload size are reported.

### Conformance aggregation and privacy

`conformance_cases()` creates fresh immutable cases on each call. It returns the
11 frozen positive vectors followed by the 65 frozen hostile vectors. Aggregate
records retain only case name, input size/SHA-256, fixed counts/codes, and pass
booleans. They omit raw index bytes, pathnames, object IDs, `TREE` payload,
stat fields, exceptions, URLs, prompts, and private identifiers.

The aggregate is signed through the Phase-16 canonical owner under
`language-mechanics-v3:git-index:conformance:v1`. Validation reconstructs the
entire expected result from fresh cases, verifies signature and schema, and can
bind exact expected canonical bytes. Boolean coverage labels named `path`,
`object_id`, or `tree_payload` are allowed because they carry no content; any
non-boolean value under those forbidden data-bearing names fails privacy before
schema validation.

The CLI returns without work on an empty argument list. The only accepted work
shape is exact `--conformance --source-commit <lowercase-40-hex>`, and it remains
blocked by the four zero anchors. No authorization boolean or bypass exists.

## Vector and coverage matrices

### Positive vectors: 11

1. `v2_no_extension_single_related`
2. `v3_no_extension_single_related`
3. `v2_empty_tree_extension`
4. `v2_nonempty_tree_extension`
5. `v3_nonempty_tree_extension`
6. `v3_assume_valid_base_flag`
7. `v3_skip_worktree_extended`
8. `v3_intent_to_add_opaque_object`
9. `v3_skip_and_intent_extended`
10. `v3_long_path_length_sentinel`
11. `multiple_related_with_unrelated_projection`

### Hostile vectors: 65 and per-code mapping

| Error code | Frozen hostile vectors |
|---|---|
| `index_v3:size` | `data_too_short`, `data_over_max` |
| `index_v3:related_scope` | `related_paths_empty`, `related_paths_over_max`, `related_path_duplicate`, `related_path_unsorted`, `related_path_surrogate`, `related_path_absolute`, `related_path_backslash`, `related_path_empty_segment`, `related_path_dot_segment`, `related_path_control`, `related_path_overlong` |
| `index_v3:checksum` | `checksum_header_mutation`, `checksum_entry_mutation`, `checksum_extension_header_mutation`, `checksum_extension_payload_mutation`, `checksum_byte_mutation` |
| `index_v3:header` | `header_bad_magic` |
| `index_v3:version` | `version_one`, `version_four`, `version_oversized` |
| `index_v3:entry_count` | `entry_count_over_max` |
| `index_v3:entry_truncated` | `declared_entry_truncated`, `entry_base_truncated` |
| `index_v3:entry_flags` | `entry_nonzero_stage` |
| `index_v3:entry_extended` | `entry_v2_extended_bit`, `entry_v3_extended_word_truncated`, `entry_v3_extended_word_zero`, `entry_v3_extended_reserved_bit` |
| `index_v3:entry_mode` | `entry_mode_unsupported` |
| `index_v3:entry_path` | `entry_exact_name_missing_nul`, `entry_sentinel_missing_nul`, `entry_path_invalid_utf8`, `entry_path_invalid_lexical`, `entry_path_overlong_sentinel` |
| `index_v3:entry_order` | `entry_duplicate_pair`, `entry_unsorted_path`, `entry_unsorted_stage` |
| `index_v3:entry_padding` | `entry_padding_missing`, `entry_padding_nonzero`, `entry_padding_crosses_boundary` |
| `index_v3:related_missing` | `related_requested_missing` |
| `index_v3:related_mismatch` | `expected_entries_length_mismatch`, `expected_entry_path_mismatch`, `expected_entry_mode_mismatch`, `expected_entry_object_mismatch`, `expected_entry_assume_valid_mismatch`, `expected_entry_skip_worktree_mismatch`, `expected_entry_intent_to_add_mismatch` |
| `index_v3:extension_header` | `extension_signature_fragment_1`, `extension_signature_fragment_2`, `extension_signature_fragment_3`, `extension_header_fragment_4`, `extension_header_fragment_5`, `extension_header_fragment_6`, `extension_header_fragment_7` |
| `index_v3:extension_signature` | `extension_unknown_uppercase`, `extension_unknown_lowercase` |
| `index_v3:extension_count` | `extension_duplicate_tree`, `extension_tree_then_other_header` |
| `index_v3:extension_size` | `extension_payload_over_max` |
| `index_v3:extension_boundary` | `extension_declared_beyond_boundary`, `extension_valid_tree_trailing_byte`, `extension_valid_tree_trailing_fragment` |

The remaining public error codes are reached by direct focused tests rather than
binary hostile vectors:

| Error code | Direct coverage |
|---|---|
| `index_v3:type` | bytes subclass, non-tuple projection input, forged snapshot |
| `index_v3:entry_object_id` | malformed direct expected-entry object ID |
| `index_v3:canonical` | canonical-owner failure mapping |
| `index_v3:conformance_case` | invalid direct case constructor and aggregate self-check guards |
| `index_v3:result_schema` | synchronized field mutation with a valid new signature |
| `index_v3:result_signature` | signature mutation |
| `index_v3:result_replay` | expected canonical-byte mismatch/type |
| `index_v3:privacy` | injected data-bearing private path field |
| `index_v3:invalid_arguments` | missing, duplicated, or extra CLI arguments |
| `index_v3:source_commit` | non-lowercase/nonconforming source identity |
| `index_v3:anchor_unpinned` | exact source with the four locked zero anchors |

`entry_object_id` is deliberately unreachable from binary parsing because every
20-byte Git object name is valid opaque input. It remains reachable only through
the typed expected/projection constructor boundary. No other stable public error
branch is deliberately unreachable.

### Boundary matrix

| Boundary | Lower/invalid | Exact/admitted | Upper/invalid |
|---|---|---|---|
| total input | shorter than header + checksum | an independently built exact `MAX_INDEX_BYTES` index parses | `MAX_INDEX_BYTES + 1` maps to `index_v3:size` |
| entry count | zero admitted | an independently built `MAX_ENTRY_COUNT` index parses all 100000 entries | `MAX_ENTRY_COUNT + 1` invalid |
| path bytes | empty invalid | independent 4096-byte path plus frozen 4095-byte sentinel path parse | `MAX_PATH_BYTES + 1` invalid |
| related paths | empty invalid | 64 sorted unique independent paths all project | 65 invalid |
| `TREE` payload | zero admitted | an independent exact 1 MiB opaque payload parses | max + 1 invalid |

The checksum mutation matrix covers header, entry, extension header, extension
payload, and checksum bytes. The semantic matrix covers header, version, count,
base flags, extended flags, mode, object ID expectation, path, NUL, padding,
extension signature, length, multiplicity, and final boundary.

### Contract branch matrix

`CONTRACT_BRANCH_ID_ORDER` is exactly all 31 frozen error codes followed by all
25 frozen success IDs. The aggregate coverage mirror contains every ID exactly
once and sets every value to `true`. Success IDs cover v2/v3, exact/sentinel
names, assume-valid, no/each extended-word combination, all admitted modes,
padding, single/multiple projection, unrelated suppression, no/empty/nonempty
`TREE`, exact projection, signature, expected bytes, inert CLI, and conformance
CLI shape.

Independent check does not treat that all-true mirror as evidence by itself.
The focused suite executes all 65 hostile vectors, direct public-API probes for
the remaining eleven error identities, and concrete positive/API probes for all
25 success identities. The observed union is required to equal the exact frozen
56-ID set. Symlink and gitlink suppression are each exercised with independently
built indexes rather than inferred from a shared owner vector.

## Privacy, safety, observability, and rollback

All aggregate external/private counters are exact integer zero:
filesystem, Git-index, HEAD, fixture, selection, final, model, runtime, search,
OCR, OneBot/QQ, network, thread, process, subprocess, and private-input reads.
Human-preference, model-generated, language-mechanics, runtime, and production
improvement evidence claims are exact false.

The implementation imports only standard-library parsing/hash/typing/CLI tools
and the exact canonical owner. Static AST/source tests reject filesystem/process
modules, spent/future owners, file APIs, `.git/index`, JSON policy duplication,
and path constructors. Tests construct all bytes in memory and do not use a
temporary filesystem.

Rollback before implementation commit is deletion/reversion of only the three
Phase-17A paths. After implementation commit, rollback must target that distinct
commit and must not alter the already committed protocol identities. A rollback
does not authorize artifact publication or a tracked attempt.

## Tests, commands, and results

### Focused compile and conformance suite

```bash
./venv/bin/python -m py_compile \
  qq_hermes_bridge/language_mechanics_v3_git_index.py \
  tests/test_language_mechanics_v3_git_index.py

./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v3_git_index.py
```

Result:

```text
17 passed in 1.53s
```

The focused suite covers exact constants/API orders, all 76 vector outcomes,
fresh immutable cases, v3 flags, related-mode projection, opaque `TREE`, exact
types/dataclass failures, projection validation, locked anchors, deterministic
aggregate replay, privacy zero/false fields, tamper/schema/signature/replay
failure mapping, inert/exact CLI behavior, static dependency denial, and unique
complete branch/vector orders. It also includes an independent byte oracle that
does not call the owner builders and admits the exact 4096-byte path, 64 related
paths, 100000 entries, 1 MiB `TREE` payload, and exact 16777216-byte input.
Opaque zero and nonzero object IDs are exercised both with and without
intent-to-add.

### Implementation-time correction

The first focused run reported two aggregate privacy failures because the
privacy visitor treated boolean coverage labels named `path`, `object_id`, and
`tree_payload` as though they were raw data fields. The guard was corrected to
allow those exact names only when their value is an exact boolean; data-bearing
values remain rejected. A later assertion expected canonical key sorting to
mutate the in-memory contract-branch mapping; the test was corrected to require
the frozen insertion order, while canonical serialization remains sorted by the
canonical owner. The privacy visitor was also bounded to 64 levels and given an
active-container cycle guard; a cyclic payload now maps to the fixed privacy
error instead of reaching Python recursion failure. Expected-byte tamper uses a
different valid canonical byte tree and maps exactly to `index_v3:result_replay`.

### Independent-check correction

The independent checker found two trust-boundary gaps not exposed by the first
13-test suite:

1. Direct `ExpectedRelatedEntry` and `RelatedIndexEntry` construction accepted
   a `str` subclass and later mapped it as `index_v3:entry_path`. Both owners now
   reject non-exact path scalar types first with the frozen generic
   `index_v3:type` identity.
2. Aggregate privacy rejected absolute paths under an unexpected key but allowed
   an ordinary relative string containing `/` to reach schema mismatch. String
   privacy now rejects slash, backslash, home-like and file-like path forms
   before schema validation; the relative leak maps to `index_v3:privacy`.

The checker also replaced declarative boundary and coverage confidence with
executed evidence: an independent Git-index byte oracle covers every exact
admitted maximum, and a direct branch-evidence union proves all 31 error and 25
success identities have a concrete vector or API probe. All bytes remain
invented in memory.

### Canonical compatibility and documentation checks

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v2_canonical.py \
  tests/test_language_mechanics_v3_git_index.py

./venv/bin/python -m pytest -q tests/test_documentation_consistency.py
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
```

Final results after the cycle/replay hardening:

```text
28 passed in 1.71s
6 passed in 0.03s
implement.jsonl: 11 entries, valid
check.jsonl: 11 entries, valid
```

The static AST audit reported only `__future__`, `argparse`, `dataclasses`,
`hashlib`, `re`, `struct`, `sys`, `typing`, and the relative canonical owner.
The focused static test also rejects filesystem/process and spent/future-owner
imports or calls.

Repository-index-independent whitespace checks used `git diff --no-index
--check` against `/dev/null` for the owner, focused test, and this implementation
record; all three produced no finding. The conformance artifact absence check
also verified that
`tests/fixtures/language_mechanics_v3_git_index_conformance.json` is neither a
file nor a symlink.

### Repository-safe regression

The repository-safe command excluded the two tests known to open sealed fixture
families and deselected four stale Phase-16 assertions unrelated to Phase-17A:
three tests that still require the historical v2 selection wrapper to be locked
before its completed attempt, and one test hard-coded to the task's pre-archive
research path.

```bash
./venv/bin/python -m pytest -q \
  --ignore=tests/test_language_realization_factorial_fixture.py \
  --ignore=tests/test_language_mechanics_v2_fixture.py \
  --deselect=tests/test_language_mechanics_v2_selection.py::test_locked_constants_exact_gates_and_artifacts_absent \
  --deselect=tests/test_language_mechanics_v2_selection.py::test_locked_preflight_fails_before_head_output_or_research \
  --deselect=tests/test_language_mechanics_v2_selection.py::test_exact_execute_is_locked_before_head_or_artifact_probe \
  --deselect=tests/test_language_mechanics_v2_selection_failure_result.py::test_recorded_real_index_diagnosis_arithmetic_only
```

Result:

```text
2288 passed, 4 deselected in 170.58s
```

No Phase-17A test failed. No command in this phase invoked the evidence CLI,
read a real Git index, repository HEAD, selection/final fixture, or either
excluded fixture. The canonical conformance artifact remained absent and was
not generated, published, or opened.

## Known limitations

1. The vectors are authored synthetic binary-format cases, not observations of
   a real repository index.
2. Only Git index versions 2 and 3 are supported; v4 pathname compression is
   deliberately rejected.
3. Only zero or one `TREE` extension is accepted. Other valid Git extensions are
   outside the frozen contract and fail closed.
4. `TREE` payload structure is intentionally not validated; only framing,
   multiplicity, size, checksum, and exact boundary are established.
5. SHA-1 validates Git index byte integrity and the canonical replay digest
   validates deterministic replay; neither is external provenance
   authentication.
6. Coverage is a frozen branch/vector matrix, not an instrumentation-derived
   line or branch percentage.
7. The zero implementation/test/documentation anchors deliberately prevent a
   conformance run until a later provenance-freeze phase.

## Next-phase gate

The next phase may proceed only after independent review and a distinct owner /
test implementation commit. A later documentation-anchor commit must record the
exact implementation commit, owner blob, test blob, and this record's pre-anchor
blob before any source-freeze or conformance evidence publication. Only then may
the zero constants be replaced through the separately authorized provenance
freeze. This phase itself creates no artifact and grants no tracked-owner,
selection, or final access.

## Commit anchors

Implementation commit:
`f18fbec622881a7102f9bf962bbd3f911d5e4b9a`.

Owner Git blob:
`9b93c702a7dfbb797b0e9c18a280f9d528eb0a6f`.

Test Git blob:
`2e4e1e785a460bde97ac5407cdacf22d8ac8172c`.

Research-record pre-anchor Git blob:
`fd9966e4388d07d5cec0a3bb4776736b3616b46b`.

Implementation documentation anchor: pending later documentation-anchor commit.

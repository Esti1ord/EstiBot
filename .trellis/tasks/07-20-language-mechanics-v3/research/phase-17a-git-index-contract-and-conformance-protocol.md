# Phase-17A Git-index contract and invented conformance protocol

## Status and scope

Phase-17A freezes the Git-index compatibility boundary for a new
language-mechanics v3 evidence chain before any v3 fixture authoring,
development evaluator, tracked wrapper, provenance-freeze, or future-partition
access.

This protocol authorizes only a standard-library, invented-input owner:

```text
qq_hermes_bridge/language_mechanics_v3_git_index.py
```

with focused tests:

```text
tests/test_language_mechanics_v3_git_index.py
```

and one canonical aggregate conformance artifact:

```text
tests/fixtures/language_mechanics_v3_git_index_conformance.json
```

This phase does not implement those paths. It does not inspect the real Git
index, import or call the spent Phase-16 selection owner, run a tracked owner,
or construct/read/hash/decode any v1, v2, or v3 selection/final fixture.

## New-version research question and falsifiable hypothesis

Phase-17 is a new versioned question, not a repair or retry of Phase-16:

> Can an invented-conformance-first Git-index owner accept the exact normal
> repository shape that ended Phase-16—v2/v3 padded entries followed by a
> structurally valid cache-tree `TREE` extension—while keeping source
> projection, malformed-input rejection, aggregate privacy, and later
> receipt-first exact-once evidence fail-closed?

The Phase-17A hypothesis is falsifiable:

1. every preregistered positive v2/v3 invented index parses to the exact frozen
   aggregate snapshot;
2. every hostile vector maps to one exact content-free error code;
3. no extension and exactly one correctly framed `TREE` extension are accepted;
4. every unknown, duplicate, truncated, overflowing, trailing, or out-of-order
   extension is rejected;
5. v3 extended entry flags are accepted only under the exact allowlist below;
6. exact related-path projection detects missing, staged, mode-mismatched, or
   object-mismatched entries without emitting unrelated paths;
7. the aggregate conformance artifact is canonical, signed, deterministic,
   privacy-safe, and reproducible from invented vectors only.

Any false item blocks v3 fixture authoring. It may be corrected only through a
new standalone Phase-17A protocol revision before any fixture implementation or
tracked authorization exists.

## Baseline and retained Phase-16 boundary

Phase-16 is permanently spent. Its receipt and `selection:source_index` failure
remain immutable historical evidence. The retained diagnosis showed a valid
index version 2, 953 entries, valid checksum, and a 9210-byte post-entry region
beginning with `TREE`; the old parser rejected all extensions through
`offset != limit` before selection access.

The v3 owner must not import, call, wrap, subclass, monkeypatch, inspect, or
reuse:

```text
qq_hermes_bridge.language_mechanics_v2_selection
```

It may refer to the Phase-16 failure only by committed aggregate identities in
research documentation. No Phase-16 receipt, failure, index, selection, or
final content is a v3 parser input.

## Canonical owner reuse and frozen identity

The Git-index owner introduces no JSON serializer, SHA-256 policy, or signature
implementation. Aggregate serialization, strict JSON parsing, SHA-256, unsigned
payload projection, and domain signatures delegate exclusively to:

```text
qq_hermes_bridge.language_mechanics_v2_canonical
```

The reusable canonical identity is frozen as:

| Field | Value |
|---|---|
| authoritative implementation commit | `075976bdb1198147a293fe870ead6b4ee1ac2076` |
| canonical owner Git blob | `2daf5935879491bddf8496c8828d6d407d91517b` |
| conformance owner Git blob | `1f19640e78d6e78acde81e2b38513c1feb66676a` |
| conformance artifact Git blob | `a2f7b9f44727faa315a70943cddc77ba576a06a7` |
| conformance artifact size | `638` bytes |
| conformance artifact SHA-256 | `a35288a1f0e60ab15841e6a5718cfd638cac6dff22c371847fe9e15cf00d7a60` |

Implementation and check must statically reject local `json.dumps`,
`json.loads`, alternate canonical encoders, local domain framing, or a second
aggregate SHA-256 owner. Git's required SHA-1 index checksum and Git object IDs
are binary-format operations and remain local to the index owner; they are not
canonical JSON policy. The local SHA-256 digest of each invented raw index
vector is also permitted solely as binary input identity. Aggregate canonical
JSON SHA-256 must still delegate to the canonical owner.

## Frozen module schemas, domains, and constants

The new owner freezes:

```text
INDEX_CONTRACT_SCHEMA = "language-mechanics-v3-git-index-contract-v1"
CONFORMANCE_RESULT_SCHEMA = "language-mechanics-v3-git-index-conformance-v1"
CONFORMANCE_SIGNATURE_DOMAIN = "language-mechanics-v3:git-index:conformance:v1"
```

The implementation commit must already pin the exact earlier protocol evidence:

```text
PHASE17A_PROTOCOL_COMMIT = <exact prior protocol freeze commit>
PHASE17A_PROTOCOL_PRE_ANCHOR_GIT_BLOB = <exact protocol pre-anchor blob>
PHASE17A_PROTOCOL_DOCUMENTATION_ANCHOR_COMMIT = <exact prior documentation anchor>
```

Only identities that cannot exist until the owner implementation is committed
remain locked in that implementation commit:

```text
PHASE17A_OWNER_IMPLEMENTATION_COMMIT = 0000000000000000000000000000000000000000
PHASE17A_OWNER_IMPLEMENTATION_GIT_BLOB = 0000000000000000000000000000000000000000
PHASE17A_OWNER_TEST_GIT_BLOB = 0000000000000000000000000000000000000000
PHASE17A_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = 0000000000000000000000000000000000000000
```

Those values may change only through the preregistered constants-only
conformance provenance-freeze. No authorization boolean is needed: invented
conformance is deterministic, replayable, and has no irreversible repository or
future-partition access. The nonzero anchor gate alone prevents evidence
generation before the reviewed owner/test/documentation identities exist. No
parser, vector, error, bound, schema, or result field may change in that freeze.

Binary bounds are exact:

```text
INDEX_HEADER_SIZE = 12
INDEX_CHECKSUM_SIZE = 20
ENTRY_BASE_SIZE = 62
ENTRY_EXTENDED_FLAGS_SIZE = 2
EXTENSION_HEADER_SIZE = 8
SUPPORTED_INDEX_VERSIONS = (2, 3)
MAX_INDEX_BYTES = 16777216
MAX_ENTRY_COUNT = 100000
MAX_PATH_BYTES = 4096
MAX_RELATED_PATHS = 64
MAX_EXTENSION_COUNT = 1
MAX_TREE_PAYLOAD_BYTES = 1048576
TREE_SIGNATURE = b"TREE"
POSITIVE_VECTOR_COUNT = 11
HOSTILE_VECTOR_COUNT = 65
TOTAL_VECTOR_COUNT = 76
```

The binary layout contract is SHA-1 object format only: 20-byte object IDs and a
20-byte trailing index checksum. This bytes-only invented owner cannot inspect
repository configuration or negotiate object format. A later tracked wrapper
must preregister and perform its own repository-object-format check before
passing real index bytes to this parser. SHA-256-format repositories remain
outside the v3 MVP and must fail before any future-partition receipt.

## Exact public dataclasses

All dataclasses use `@dataclass(frozen=True, slots=True)`. Their post-init
validators accept exact built-in scalar/container types only; `bool` is never
accepted as `int`, subclasses and coercion hooks are rejected, strings are not
trimmed or normalized, and integer bounds are checked before storage.

### `ExpectedRelatedEntry`

```python
class ExpectedRelatedEntry:
    path: str
    mode: int
    object_id: str
    stage: int = 0
    assume_valid: bool = False
    skip_worktree: bool = False
    intent_to_add: bool = False
```

Rules:

- `path` satisfies the lexical contract below and its UTF-8 encoding is at most
  4096 bytes;
- `mode` is exactly `0o100644` or `0o100755` for a related source/artifact;
- `object_id` is exactly 40 lowercase hex and is compared as an opaque SHA-1
  object-name field. Phase-17A does not invent a zero/nonzero semantic relation
  with `intent_to_add`; later source binding must compare the exact expected
  object ID for each related path;
- `stage` is exactly zero for a clean related projection;
- all flags are exact booleans and default false.

### `RelatedIndexEntry`

```python
class RelatedIndexEntry:
    path: str
    mode: int
    object_id: str
    stage: int
    assume_valid: bool
    skip_worktree: bool
    intent_to_add: bool
```

It contains only requested related paths. An unrelated path or object ID must
never enter this dataclass or aggregate evidence.

### `GitIndexSnapshot`

```python
class GitIndexSnapshot:
    version: int
    declared_entry_count: int
    parsed_entry_count: int
    checksum_verified: bool
    entries_end_offset: int
    extension_count: int
    tree_payload_size: int
    related_entries: tuple[RelatedIndexEntry, ...]
    unrelated_entry_count: int
    extended_entry_count: int
    skip_worktree_count: int
    intent_to_add_count: int
```

The snapshot contains no raw index bytes, full-index checksum/fingerprint, full
path list, unrelated object ID, stat metadata, extension payload, exception
text, or filesystem path. Related entries appear in the exact requested
related-path order. Checksum success is exposed only as the fixed boolean
`checksum_verified=True`; a digest derived from unrelated repository state must
not cross the projection boundary.

### `GitIndexConformanceCase`

```python
class GitIndexConformanceCase:
    name: str
    index_bytes: bytes
    related_paths: tuple[str, ...]
    expected_entries: tuple[ExpectedRelatedEntry, ...]
    expected_error: str | None
    expected_version: int | None
    expected_entry_count: int | None
    expected_extension_count: int | None
    expected_tree_payload_size: int | None
```

Cases contain invented bytes only. A positive case has `expected_error=None`
and every expected aggregate field present. A hostile case has one exact error
and all expected aggregate fields `None`. This case envelope validates exact
container/scalar types and positive-vs-hostile expectation consistency, but it
must not prevalidate parser semantics such as byte length, related-path count,
lexical validity, ordering, or projection equality; representable hostile values
must reach the public API under test. Inputs that cannot be represented without
violating the case envelope itself—non-bytes, subclasses, list-instead-of-tuple,
invalid dataclass construction, cycles, and bool/int confusion—belong to the
separate public-API hostile matrix and are not aggregate vector records.

## Exact public functions

The module public surface is exactly:

```python
class LanguageMechanicsV3GitIndexError(ValueError): ...

def parse_index(
    data: object,
    *,
    related_paths: object,
) -> GitIndexSnapshot: ...

def validate_related_projection(
    snapshot: object,
    expected_entries: object,
) -> GitIndexSnapshot: ...

def conformance_cases() -> tuple[GitIndexConformanceCase, ...]: ...

def run_conformance(
    *,
    source_commit: object,
) -> dict[str, object]: ...

def conformance_bytes(
    *,
    source_commit: object,
) -> bytes: ...

def validate_conformance_result(
    payload: object,
    *,
    expected_canonical_bytes: object | None = None,
) -> dict[str, object]: ...

def main(argv: Sequence[str] | None = None) -> int: ...
```

The exact export order is:

```python
__all__ = (
    "ExpectedRelatedEntry",
    "RelatedIndexEntry",
    "GitIndexSnapshot",
    "GitIndexConformanceCase",
    "LanguageMechanicsV3GitIndexError",
    "parse_index",
    "validate_related_projection",
    "conformance_cases",
    "run_conformance",
    "conformance_bytes",
    "validate_conformance_result",
    "main",
)
```

No public or private API accepts a repository root, `.git` path, index path,
fixture path, selection/final locator, file descriptor, reader callback, or
arbitrary extension allowlist. `parse_index` is bytes-only. `main` is inert by
default and has one exact invented-conformance form after provenance-freeze:

```text
--conformance --source-commit <40 lowercase hex>
```

It writes canonical aggregate bytes to stdout only. It has no output/path,
index, repository, extension, version, seed, force, retry, or override option.

## Input type and size admission

`parse_index` applies admission in this exact order:

1. `type(data) is bytes`;
2. `32 <= len(data) <= MAX_INDEX_BYTES`;
3. `type(related_paths) is tuple`;
4. `1 <= len(related_paths) <= MAX_RELATED_PATHS`;
5. every related path is an exact built-in string satisfying the lexical
   contract;
6. related paths are strictly increasing by UTF-8 bytes and contain no
   duplicate;
7. checksum validation;
8. header, entries, extensions, and projection.

No failure includes an input fragment, path, object ID, payload, offset from
hostile data, or exception text.

## SHA-1 checksum and header contract

The final 20 bytes are the index checksum. The checksum scope is exactly every
byte from offset 0 through `len(data)-21`:

```python
hashlib.sha1(data[:-20], usedforsecurity=False).digest() == data[-20:]
```

Checksum validation occurs before semantic header/entry/extension parsing. A
raw mutation without checksum recomputation therefore maps to the checksum
error. Hostile semantic vectors recompute the checksum so their intended branch
is exercised.

The 12-byte header is exact:

- bytes `0:4` equal `b"DIRC"`;
- bytes `4:8` are unsigned network-order version 2 or 3;
- bytes `8:12` are unsigned network-order entry count at most 100000;
- the declared count must be parsable within the checksum boundary.

Version 1, version 4, and every other value fail closed. Split-index and
alternate object-format negotiation are outside this owner.

## V2/v3 entry parsing contract

Each entry begins with the exact 62-byte base layout from `gitformat-index(5)`.
The owner reads integer fields as unsigned network-order solely to locate and
validate mode, 20-byte object ID, flags, extended flags, path, terminator, and
padding. Stat-cache fields are not emitted.

Base flags are interpreted exactly:

```text
0x8000 assume-valid
0x4000 extended
0x3000 two-bit stage
0x0fff pathname-length field
```

Rules:

- stage participates in entry sort order, then every nonzero stage is rejected
  for source cleanliness;
- version 2 rejects the extended bit;
- version 3 without the extended bit consumes no extra word;
- version 3 with the extended bit consumes exactly one 16-bit extended-flags
  word before the pathname;
- the only allowed extended bits are `0x4000` skip-worktree and `0x2000`
  intent-to-add;
- at least one allowed extended bit must be set when the base extended bit is
  set; all reserved bits are zero;
- skip-worktree, intent-to-add, or both are accepted structurally;
- the 20-byte object ID is structurally opaque at this layer; every byte pattern
  is parsed, and later related projection performs exact expected-ID equality.
  The parser must not invent an intent-to-add/object-ID rule absent from the
  frozen Git-format research.

Structurally allowed entry modes are exactly:

```text
0o100644 regular non-executable
0o100755 regular executable
0o120000 symbolic-link blob
0o160000 gitlink
```

Related entries later validate only against expected `0o100644` or `0o100755`.

## Path, terminator, padding, and ordering contract

The pathname-length field behaves exactly as follows:

- values below `0x0fff` specify the exact pathname byte length; the next byte
  must be NUL;
- `0x0fff` means scan for NUL, but scan no more than `MAX_PATH_BYTES + 1` bytes
  and never beyond the checksum boundary;
- decoded pathname bytes use strict UTF-8;
- byte length is `1..4096`.

Every decoded path must be repository-relative and lexical:

- no leading `/`;
- no backslash;
- no empty segment;
- no `.` or `..` segment;
- no NUL, C0 control, DEL, CR, LF, or Unicode surrogate;
- no normalization, case folding, path coercion, `Path`, `resolve`, stat, or
  filesystem lookup.

Entries are strictly increasing by `(raw_path_bytes, stage)`. Equal pairs,
decreasing paths, or decreasing stages for the same path fail. The parser still
rejects every nonzero stage after proving structural order.

For versions 2 and 3, the full entry—from its entry-start byte through pathname
NUL—is padded with zero bytes to the next multiple of eight relative to that
entry start. Missing, nonzero, or boundary-crossing padding fails.

## Exact related-path projection

`parse_index` compares each validated decoded path against the already validated
sorted related-path tuple without converting either side. It retains only exact
matches. It emits counts for all other entries but no unrelated name, mode,
object ID, flag, or stat field.

Each requested related path must occur exactly once at stage zero. Missing or
duplicate related entries fail. `validate_related_projection` then requires:

- `type(snapshot) is GitIndexSnapshot`;
- `type(expected_entries) is tuple`;
- exact `ExpectedRelatedEntry` instances only;
- same nonempty length and path order as `snapshot.related_entries`;
- exact path, mode, object ID, stage, assume-valid, skip-worktree, and
  intent-to-add equality.

This is the only source/index binding API. It does not accept a dict, arbitrary
mapping, callback, coercible object, or unrelated-entry expectation.

## Extension framing and exact `TREE` policy

After all padded entries, let `limit = len(data) - 20` and `offset` be the first
unconsumed byte.

### No extension

If `offset == limit`, parsing succeeds with:

```text
extension_count = 0
tree_payload_size = 0
```

### One `TREE` extension

If `offset < limit`, all of the following are required:

1. at least 8 bytes remain;
2. bytes `offset:offset+4` equal exactly `b"TREE"`;
3. bytes `offset+4:offset+8` are one unsigned 32-bit network-order length;
4. length is at most `MAX_TREE_PAYLOAD_BYTES`;
5. `payload_start = offset + 8`;
6. require `declared_length <= limit - payload_start` before addition, then set
   `payload_end = payload_start + declared_length`;
7. `payload_end` equals `limit` exactly;
8. there is no second header, second `TREE`, other extension, trailing byte, or
   trailing fragment.

Empty and nonempty `TREE` payloads are accepted. Payload bytes are opaque: they
are not decoded, parsed, hashed separately, compared, logged, emitted, or used
for related-path decisions. Only their declared and observed byte length enters
the snapshot and aggregate conformance result.

Unknown uppercase optional extensions remain rejected in v3 MVP even though Git
permits generic skipping. Unknown lowercase extensions are also rejected.
This narrowness is intentional and must be described as a project capability
limit, not a claim that other Git extensions are invalid.

Extension error precedence is exact:

| First failing condition after entries | Code |
|---|---|
| 1-7 bytes remain before any complete extension header | `index_v3:extension_header` |
| First complete signature is not exactly `TREE` | `index_v3:extension_signature` |
| Declared `TREE` payload exceeds `MAX_TREE_PAYLOAD_BYTES` | `index_v3:extension_size` |
| Declared payload does not fit inside the remaining checksum payload | `index_v3:extension_boundary` |
| A valid first `TREE` leaves at least 8 bytes, regardless of the next signature | `index_v3:extension_count` |
| A valid first `TREE` leaves 1-7 trailing bytes | `index_v3:extension_boundary` |

Because the `TREE` payload is opaque, the parser cannot infer an “observed
payload length” different from the declared length. Bytes after the declared
payload are a prohibited second extension or trailing fragment, not additional
payload to be guessed or absorbed.

## Fixed content-free error taxonomy

`LanguageMechanicsV3GitIndexError.code` is always one of:

```text
index_v3:type
index_v3:size
index_v3:related_scope
index_v3:checksum
index_v3:header
index_v3:version
index_v3:entry_count
index_v3:entry_truncated
index_v3:entry_flags
index_v3:entry_extended
index_v3:entry_mode
index_v3:entry_object_id
index_v3:entry_path
index_v3:entry_order
index_v3:entry_padding
index_v3:related_missing
index_v3:related_mismatch
index_v3:extension_header
index_v3:extension_signature
index_v3:extension_count
index_v3:extension_size
index_v3:extension_boundary
index_v3:canonical
index_v3:conformance_case
index_v3:result_schema
index_v3:result_signature
index_v3:result_replay
index_v3:privacy
index_v3:invalid_arguments
index_v3:source_commit
index_v3:anchor_unpinned
```

This listed order is the exact `ERROR_CODE_ORDER` mirrored into the result.

Exception messages equal the code. Unknown internal codes normalize to
`index_v3:type`. Raw `OSError`, `UnicodeError`, `struct.error`, canonical error,
assertion text, vector bytes, path, object ID, offset, or payload content never
crosses the public boundary.

Error precedence follows the admission and parsing order in this protocol.
Tests assert exact codes, not substring matches.

Public mapping is frozen:

- exact-type failures use `index_v3:type`, except invalid `parse_index`
  `related_paths` container/member types, which use `index_v3:related_scope`;
- invalid related-path syntax/count/order uses `index_v3:related_scope`;
- invalid direct expected/related entry mode or object-ID syntax uses
  `index_v3:entry_mode` or `index_v3:entry_object_id`; invalid direct stage/flag
  state uses `index_v3:entry_flags` or `index_v3:entry_extended`;
- `parse_index` follows admission -> checksum -> header/version/count -> each
  entry's truncation/flags/extended/mode/path/order/padding -> related presence ->
  extension order exactly;
- `parse_index` maps any requested related path absent after a valid full parse
  to `index_v3:related_missing`; `validate_related_projection` maps wrong
  outer/object types to `index_v3:type` and every length/path/field mismatch to
  `index_v3:related_mismatch`;
- malformed conformance-case construction uses `index_v3:conformance_case`;
- `validate_conformance_result` maps shape/type/order/count/contract drift to
  `index_v3:result_schema`, invalid or mismatched replay signature to
  `index_v3:result_signature`, expected-byte mismatch to
  `index_v3:result_replay`, aggregate-content leakage to `index_v3:privacy`, and
  delegated canonical-tree/encoding failures to `index_v3:canonical`.

`run_conformance` maps a malformed/non-lowercase/non-40-hex source to
`index_v3:source_commit` and any zero/malformed required anchor to
`index_v3:anchor_unpinned`, in that order. CLI shape errors map to
`index_v3:invalid_arguments` without echoing arguments.

`CONTRACT_BRANCH_ID_ORDER` is exactly `ERROR_CODE_ORDER` followed by these
successful-path IDs:

```text
success:v2
success:v3
success:name_exact_length
success:name_length_sentinel
success:assume_valid
success:no_extended_word
success:skip_worktree
success:intent_to_add
success:skip_and_intent
success:mode_regular
success:mode_executable
success:mode_symlink_unrelated
success:mode_gitlink_unrelated
success:padding
success:single_related
success:multiple_related
success:unrelated_suppressed
success:no_extension
success:tree_empty
success:tree_nonempty
success:projection_exact
success:result_signature
success:result_expected_bytes
success:cli_inert
success:cli_conformance
```

The coverage mirror is derived from observed focused-test/vector execution, not
set to true by construction. Every error-code ID and successful-path ID must be
observed at least once before fixture authoring can open.

## Invented conformance vector freeze

`conformance_cases()` returns one newly allocated tuple and newly allocated case
objects/bytes per call. Mutating one returned object through Python escape
hatches cannot affect another call or the aggregate result.

### Positive vectors

The positive suite freezes exactly these ordered names:

```text
v2_no_extension_single_related
v3_no_extension_single_related
v2_empty_tree_extension
v2_nonempty_tree_extension
v3_nonempty_tree_extension
v3_assume_valid_base_flag
v3_skip_worktree_extended
v3_intent_to_add_opaque_object
v3_skip_and_intent_extended
v3_long_path_length_sentinel
multiple_related_with_unrelated_projection
```

They cover empty/nonempty opaque payloads, both supported versions, exact
padding, `0x0fff` pathname scanning, assume-valid, v3 extended flags with opaque
object IDs, more than one related path, unrelated-entry suppression, and
structurally accepted unrelated symlink/gitlink modes.

### Hostile vectors

The hostile suite freezes mandatory families below. Its exact ordered names and
codes are also frozen here so implementation cannot add or remove aggregate
vectors after observing results:

```text
data_too_short:size
data_over_max:size
related_paths_empty:related_scope
related_paths_over_max:related_scope
related_path_duplicate:related_scope
related_path_unsorted:related_scope
related_path_surrogate:related_scope
related_path_absolute:related_scope
related_path_backslash:related_scope
related_path_empty_segment:related_scope
related_path_dot_segment:related_scope
related_path_control:related_scope
related_path_overlong:related_scope
checksum_header_mutation:checksum
checksum_entry_mutation:checksum
checksum_extension_header_mutation:checksum
checksum_extension_payload_mutation:checksum
checksum_byte_mutation:checksum
header_bad_magic:header
version_one:version
version_four:version
version_oversized:version
entry_count_over_max:entry_count
declared_entry_truncated:entry_truncated
entry_base_truncated:entry_truncated
entry_exact_name_missing_nul:entry_path
entry_sentinel_missing_nul:entry_path
entry_path_invalid_utf8:entry_path
entry_path_invalid_lexical:entry_path
entry_path_overlong_sentinel:entry_path
entry_mode_unsupported:entry_mode
entry_v2_extended_bit:entry_extended
entry_v3_extended_word_truncated:entry_extended
entry_v3_extended_word_zero:entry_extended
entry_v3_extended_reserved_bit:entry_extended
entry_nonzero_stage:entry_flags
entry_duplicate_pair:entry_order
entry_unsorted_path:entry_order
entry_unsorted_stage:entry_order
entry_padding_missing:entry_padding
entry_padding_nonzero:entry_padding
entry_padding_crosses_boundary:entry_padding
related_requested_missing:related_missing
expected_entries_length_mismatch:related_mismatch
expected_entry_path_mismatch:related_mismatch
expected_entry_mode_mismatch:related_mismatch
expected_entry_object_mismatch:related_mismatch
expected_entry_assume_valid_mismatch:related_mismatch
expected_entry_skip_worktree_mismatch:related_mismatch
expected_entry_intent_to_add_mismatch:related_mismatch
extension_signature_fragment_1:extension_header
extension_signature_fragment_2:extension_header
extension_signature_fragment_3:extension_header
extension_header_fragment_4:extension_header
extension_header_fragment_5:extension_header
extension_header_fragment_6:extension_header
extension_header_fragment_7:extension_header
extension_unknown_uppercase:extension_signature
extension_unknown_lowercase:extension_signature
extension_duplicate_tree:extension_count
extension_tree_then_other_header:extension_count
extension_payload_over_max:extension_size
extension_declared_beyond_boundary:extension_boundary
extension_valid_tree_trailing_byte:extension_boundary
extension_valid_tree_trailing_fragment:extension_boundary
```

Each suffix expands to the exact `index_v3:<suffix>` code. These aggregate
vectors cover:

- too short and over-`MAX_INDEX_BYTES` byte inputs;
- related paths as an exact tuple with empty, over-bound, duplicate, unsorted,
  invalid UTF-8 encoding boundary, absolute, backslash, dot segment, control,
  and overlong;
- bad checksum after mutations in header, entry, extension header, payload, and
  checksum bytes;
- bad `DIRC`, versions 1/4/oversized, and entry count over bound;
- truncated base entry, truncated object ID/flags, missing NUL, bad length field,
  invalid UTF-8 path, invalid lexical path, and overlong sentinel scan;
- unsupported mode and exact related object-ID mismatch;
- v2 extended bit, v3 truncated extended word, zero extended word, reserved
  extended bit, and malformed allowed-flag combinations;
- nonzero stage, duplicate `(path, stage)`, unsorted path, unsorted stage, and
  nonzero/missing/overflowing padding;
- missing related path and expected tuple/type/path/mode/object/flag mismatch;
- truncated 1-to-3-byte signature fragment, truncated 4-to-7-byte header,
  unknown uppercase signature, unknown lowercase signature, duplicate `TREE`,
  `TREE` followed by another header, declared length beyond the remaining
  boundary, over-payload-bound length, trailing byte, and trailing fragment.

Invalid direct dataclass construction, including malformed expected object-ID
syntax, is covered by the public-constructor matrix rather than by
`GitIndexConformanceCase`, because an invalid expected-entry instance cannot be
created through its public constructor and then stored as a valid case.
Non-bytes, bytes subclasses, tuple/list/string subclasses, cycles, and other
hostile exact-type inputs are likewise direct public-API tests, not aggregate
conformance vectors.

Each hostile case has exactly one preregistered expected code. A case that could
violate multiple contracts must be constructed so all earlier contracts are
valid and the intended branch is first.

## Mutation and coverage requirements

Implementation is not complete with example tests alone. The focused suite must
also provide:

1. direct positive and hostile coverage for every public error code reachable
   from invented inputs;
2. raw single-byte mutations in header, entry, extension header, extension
   payload, and checksum regions without checksum repair, all producing
   `index_v3:checksum`;
3. semantic mutations with checksum recomputed for signature, version, count,
   base flags, extended flags, mode, object ID, path, NUL, padding, extension
   signature, length, multiplicity, and trailing-boundary branches;
4. boundary matrices at size/count/path/TREE-payload limits and one below/above;
5. v2/v3 parity where formats share semantics and explicit v3-only extended
   flag cases;
6. two independent conformance runs with byte-identical canonical results;
7. result validation with expected canonical bytes to reject synchronized
   mutation and re-signing;
8. fresh-object, hostile-subclass, bool/int, cycle, and mutation-isolation tests;
9. static import/call guards proving no filesystem, Git command, subprocess,
   runtime, fixture, study, v2 selection, network, model, search, QQ, or private
   owner is reachable;
10. one frozen `CONTRACT_BRANCH_ID_ORDER` covering every reachable admission,
    checksum, header, entry, projection, extension, result, privacy, CLI, and
    anchor decision; focused tests and the aggregate coverage mirror require
    every ID true. Defensive branches not represented by a stable ID must be
    removed or added to the protocol before implementation.

The research record must publish the exact vector count, per-code coverage
matrix, boundary matrix, contract-branch-ID matrix, and any deliberately
unreachable internal guard. The current environment has no frozen coverage.py
or pytest-cov dependency, so Phase-17A must not claim an instrumentation-derived
line/branch percentage. Adding such tooling would require a prior protocol and
dependency amendment rather than an ad hoc implementation-time install.

## Aggregate conformance result contract

`run_conformance(source_commit=...)` accepts one exact lowercase 40-hex string
and requires all seven Phase-17A protocol/implementation/test/documentation
anchors above to be exact nonzero 40-hex identities. It never reads HEAD or the
filesystem. The supplied source is an evidence label bound by the external
clean-commit procedure; this invented-only owner does not claim to prove HEAD.

The unsigned result has exact root keys:

```text
schema
schema_version
status
evidence_kind
source_commit
authoritative_identities
contract
positive_vectors
hostile_vectors
coverage
aggregate_counts
external_and_private_counts
evidence_claims
aggregate_privacy_verified
```

The canonical owner appends `replay_signature_sha256` through
`canonical.signed_payload(CONFORMANCE_SIGNATURE_DOMAIN, unsigned)`.

Required values include:

```text
schema = language-mechanics-v3-git-index-conformance-v1
schema_version = 1
status = conformance_passed
evidence_kind = invented_git_index_conformance_only
aggregate_privacy_verified = true
```

`authoritative_identities` contains only:

- `canonical_implementation_commit`;
- `canonical_owner_git_blob`;
- `canonical_conformance_owner_git_blob`;
- `canonical_conformance_artifact_git_blob`;
- `canonical_conformance_artifact_size_bytes`;
- `canonical_conformance_artifact_sha256`;
- `phase17a_protocol_commit`;
- `phase17a_protocol_pre_anchor_git_blob`;
- `phase17a_protocol_documentation_anchor_commit`;
- `phase17a_owner_implementation_commit`;
- `phase17a_owner_implementation_git_blob`;
- `phase17a_owner_test_git_blob`;
- `phase17a_implementation_documentation_anchor_commit`;
- `provenance_source_commit`, equal to the supplied source commit.

`contract` has exact keys `schema`, `schema_version`, `result_schema`,
`result_signature_domain`, `supported_versions`, `base_flag_masks`,
`extended_flag_masks`, `allowed_modes`, `bounds`, `error_code_order`,
`public_api_order`, `contract_branch_id_order`, `positive_vector_order`,
`hostile_vector_order`, and `vector_counts`. Its `schema` is
`INDEX_CONTRACT_SCHEMA`, schema version is 1,
and all other fields exactly mirror the frozen constants/orders in this
protocol. `vector_counts` is exactly positive 11, hostile 65, total 76.

Each positive vector record contains only:

```text
name
input_size_bytes
input_sha256
version
declared_entry_count
extension_count
tree_payload_size
related_entry_count
unrelated_entry_count
extended_entry_count
skip_worktree_count
intent_to_add_count
passed
```

Each hostile vector record contains only:

```text
name
input_size_bytes
input_sha256
expected_error
observed_error
passed
```

The result never contains raw index bytes, raw entry/header/extension bytes,
pathnames, object IDs, `TREE` payload, stat fields, exception text, repository
identity, private path, environment value, prompt, URL, or fixture content.

`coverage` contains fixed booleans/counts for error codes, checksum mutation
regions, semantic mutation families, lower/exact/upper boundaries, v2/v3 parity,
extended flags, expected-byte replay, fresh-object isolation, and static owner
isolation. `aggregate_counts` reports vector totals and pass totals only.

`validate_conformance_result` enforces exact root/nested keys, values, vector
order, counts, contract mirrors, finite bounded integers, SHA-256 syntax,
expected code equality, all pass booleans true, zero/false claims, aggregate
privacy, signature, and optional exact canonical bytes. It reconstructs the
entire expected aggregate from `conformance_cases()`; changing vectors and
re-signing cannot create a valid result.

The fixed conformance artifact is canonical UTF-8 JSON with one trailing newline,
regular mode `0644`, single link, and exact bytes equal to
`conformance_bytes(source_commit=...)`. It is aggregate invented evidence, not a
private execution artifact.

The owner itself remains filesystem-free and writes only stdout. Evidence
publication captures two independent CLI runs for the same provenance source,
validates both in memory with `validate_conformance_result` and exact expected
bytes, requires byte-for-byte equality, then publishes the already validated
bytes to the fixed path without overwriting an existing target. The publication
record verifies mode, link count, size, SHA-256, Git blob, signature, and a
read-only replay. This is replayable conformance evidence, not an exact-once
attempt; reruns may verify the committed artifact but may not replace it.

## Privacy, zero-call, and interpretation boundary

All conformance results fix these counts to integer zero:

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

All claims are exact false:

```text
human_preference_evidence
model_generated_evidence
language_mechanics_evidence
runtime_evidence
production_improvement_evidence
```

The conformance result proves only invented binary-format compatibility and
fail-closed behavior. It does not prove repository cleanliness, v3 fixture
quality, selection/final mechanics, human preference, model generation, or
production value.

## Static ownership and forbidden dependencies

The owner may import only standard-library modules required for dataclasses,
hashing, binary decoding, regex, CLI, and typing, plus the exact canonical owner.
It must not import or dynamically load:

```text
language_mechanics_v2_selection
language_mechanics_v2_fixture
language_mechanics_v2_study
any language_mechanics_v3 fixture/study/selection/final owner
subprocess
pathlib
os filesystem APIs
socket
requests
httpx
runtime
search
OneBot/QQ owners
```

Source and tests contain no `.git/index`, selection/final fixture basename,
repository root, private path, environment lookup, file open/read/stat, or
process invocation. Tests create invented bytes in memory; even temporary-file
index parsing is unnecessary because the API is bytes-only.

## Implementation, check, commit, artifact, and spec order

The evidence order is mandatory:

1. commit this standalone protocol with pending Phase-17A anchors;
2. create a documentation-anchor commit that backfills only the protocol freeze
   commit and protocol pre-anchor blob;
3. implement the owner and focused tests with exact protocol anchors already
   pinned and the four not-yet-existing owner/test/documentation identities zero;
4. run invented-only focused tests, the frozen contract-branch/error/boundary
   matrices, compile, documentation, Trellis, diff, static import, and
   future-fixture absence checks;
5. perform an independent checker review of parser/error/result/privacy
   contracts;
6. commit owner and tests as a distinct implementation commit;
7. create a documentation-anchor commit that records implementation commit,
   owner/test/pre-anchor record blobs, vector count, coverage, and limitations;
8. create one constants-only conformance provenance-freeze commit that changes
   only owner implementation commit/blob, owner test blob, and implementation
   documentation-anchor constants from zero to their exact prior identities;
9. re-run locked/provenance-freeze tests and prove no
   parser/vector/error/bound/schema change relative to the implementation commit;
10. from the clean provenance-freeze commit, run the exact invented-only
    conformance CLI twice with that commit supplied as `--source-commit`;
11. validate both generated byte streams, require exact equality, publish the
    fixed aggregate artifact without replacement, and create a standalone
    conformance-result research record;
12. commit artifact, result record, and read-only artifact regression as a
    distinct conformance-evidence commit;
13. backfill artifact bytes/SHA-256/Git blob/signature and evidence commit in a
    documentation-anchor commit;
14. update backend directory/quality/error specs in a separate spec commit;
15. only then may a standalone Phase-17B v3 fixture-authoring protocol be
    written.

The conformance command is deterministic and may be replayed read-only after
artifact commit because it consumes invented constants only. It is not the
future exact-once tracked selection attempt.

## Tests and quality commands

Focused implementation must run at least:

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v2_canonical.py \
  tests/test_language_mechanics_v3_git_index.py

./venv/bin/python -m py_compile \
  qq_hermes_bridge/language_mechanics_v3_git_index.py \
  tests/test_language_mechanics_v3_git_index.py

./venv/bin/python -m pytest -q tests/test_documentation_consistency.py
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
git diff --check
```

Repository-safe regression must exclude every fixture test that would read any
sealed v1/v2/v3 selection/final partition at that stage. The exact exclusions
and reasons belong in the implementation record and may not be inferred after
seeing results.

No command in Phase-17A may read the real index or any selection/final fixture.

## Source/blob identity and artifact backfill contract

This protocol freezes identity fields before values exist:

| Identity | Protocol-time value |
|---|---|
| Phase-17A protocol commit | pending main-agent commit |
| protocol pre-anchor Git blob | pending protocol commit |
| protocol documentation anchor | pending documentation commit |
| owner implementation commit | forty zeroes until implementation commit exists |
| implementation owner Git blob | forty zeroes until implementation commit exists |
| focused test Git blob | pending implementation commit |
| implementation documentation anchor | pending implementation documentation commit |
| conformance provenance-freeze commit | pending provenance-freeze commit |
| conformance artifact bytes/SHA-256/Git blob/signature | pending evidence commit |

Backfills must always name a prior immutable commit/blob. No document or source
may claim its own commit or Git blob identity inside the same commit. Every
backfill is documentation-only unless the exact constants-only provenance-freeze
step above explicitly permits a source constant change.

## Rollback

Before implementation, rollback removes only this uncommitted protocol. After
protocol commit but before owner implementation, rollback returns to the
protocol freeze and preserves its commit history. Before conformance artifact
publication, owner/tests/provenance-freeze can be reverted as whole commits; no v3
fixture may exist.

After conformance artifact commit, rollback must preserve its exact bytes,
hashes, signature, source commit, vector outcomes, and limitations as historical
evidence. A hostile conformance failure requires a new standalone correction
protocol and new version/identity; it must not be silently overwritten.

Phase-16 receipt/failure evidence is immutable under every rollback.

## Gate blocking fixture authoring

Phase-17B fixture authoring remains blocked until all of the following are
committed and independently green:

1. this protocol and its documentation anchor;
2. owner/tests implementation and documentation anchor;
3. constants-only conformance provenance-freeze;
4. canonical aggregate conformance artifact and read-only regression;
5. every positive and hostile vector passes its exact expectation;
6. every reachable error code, mutation family, and lower/exact/upper bound is
   covered;
7. every frozen reachable contract branch ID is covered and true;
8. canonical replay, expected-byte binding, signature, aggregate privacy, and
   zero calls pass;
9. static checks prove the spent Phase-16 selection owner, real index,
   filesystem, runtime, and all selection/final owners are unreachable;
10. focused, compile, documentation, Trellis, diff, and repository-safe checks
    pass;
11. backend specs are updated in an independent spec commit;
12. the conformance evidence commit and artifact identities are backfilled.

Failure of any gate retains Phase-17A as a negative parser-conformance outcome
and blocks fixture authoring. It does not authorize broad optional-extension
support, real-index inspection, or a tracked attempt.

## Known limitations

1. Exact `TREE` support is intentionally narrower than Git's generic
   uppercase-optional extension rule.
2. Index v4, split index, sparse index, fsmonitor, untracked-cache, end-of-index
   entry, SHA-256 object format, and multiple extensions are unsupported.
3. `TREE` payload opacity proves framing compatibility, not cache-tree semantic
   correctness.
4. Strict UTF-8 lexical paths are narrower than Git's arbitrary-byte pathname
   model; this is acceptable only for the project's exact related source scope.
5. Invented conformance does not prove a future repository is clean; the later
   tracked wrapper must bind HEAD/tree/index/worktree identities under a
   separately frozen protocol.
6. Canonical aggregate signatures are deterministic replay digests, not
   external authentication.
7. Parser success provides no language-mechanics, human, model, runtime, or
   production evidence.

## Commit anchors

Protocol freeze commit:
`6f8e873f6a7610cffbdf7463b304413618649997`.

Protocol pre-anchor Git blob:
`6a5f4fbd5337e908f9e99f5798e18d9f42c93041`.

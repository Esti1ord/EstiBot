# Phase-17G11AX V4 development frozen-test provenance bounded-output correction

## Correction decision and committed interval

Committed G11AV remains a failed correction and committed G11AW remains its
fail-closed independent check. This document is a successor correction, not the
G11AX correction anchor anticipated by G11AV. It does not claim that the
correction has passed independent review.

```text
G11AV correction commit = de7eb6dbb05f7995549253cf86625bb8ec9f18ec
G11AV parent = 9ff6d3fe8f52c93ed598abb43af609266f6b4a58
G11AV document Git blob = ea8fbe9dc7ea3905cf89797a7a86fcaebe5c956e

G11AW independent-check commit = 324ecf3a9a7fc8f47a1a71211ca8e495e284c920
G11AW parent = de7eb6dbb05f7995549253cf86625bb8ec9f18ec
G11AW document Git blob = d7f2ef7bc8a3a30d5b26bcfca0f3aff4ef7ca71e
```

G11AV adds exactly its one research document. G11AW is the unique direct child
used by this interval and adds exactly its one independent-check document. No
source, test, eligible fixed object, claim, receipt, or runtime artifact is part
of either change.

```text
G11AW decision = fail closed
G11AX status = draft correction
independent correction check = not yet performed
worker/launcher implementation authority = false
eligible fixed metadata/content authority = false
```

## Goal, hypothesis, scope, and authority

Goal:

```text
close the remaining resource, transport, public-schema, total-mapping,
phase-ownership, HEAD-byte, and evidence-commit recovery ambiguities before any
worker or launcher implementation is authorized
```

Hypothesis:

```text
an exact metadata-independent encoded-byte budget, a pre-encoding ASCII-size
walk, a cap-enforcing streaming sink, bounded attestation projections, a
nonblocking deadline-bounded stdout owner, self-contained terminal matrices,
and unambiguous phase/evidence ownership make the protocol mechanically
implementable without consulting eligible fixed content
```

Scope is documentation-only. G11AT was read only for its committed worker code
literals and worker/launcher schema fields; G11AV and G11AW were read for the
failed boundary and findings. No implementation choice is delegated to future
source or tests.

## Correction 1: one total launcher-envelope byte cap

The exact maximum canonical launcher-envelope **data** length is:

```text
MAX_LAUNCHER_ENVELOPE_CANONICAL_BYTES = 4,194,304
```

The trailing stdout LF is framing and is not included in this number. The cap
is a fixed public protocol constant. It is independent of eligible metadata,
eligible content, either historically exposed role size, repository size,
object size, environment, pipe capacity, and host memory.

The prior recursive built-in-type checks remain required: no subclasses,
bytes, non-finite float, depth over 64, aggregate nodes over 65,536, or raw
string over 1,048,576 strict UTF-8 bytes. Every string and dict key is scanned
first and rejected if it contains any surrogate code point U+D800 through
U+DFFF; `surrogatepass`, replacement, and acceptance of lone surrogates are
forbidden. In addition, an exact non-bool integer may
produce at most 4,096 ASCII characters including a possible leading minus.
Before decimal conversion, `abs(value).bit_length()` over 13,607 is rejected;
values at or below that guard are converted once and the exact signed decimal
length is then required to be at most 4,096. This prevents a single integer
conversion from becoming an unbounded encoder chunk while resolving the guard
boundary without approximation.

### Exact pre-encoding size walk

Before `JSONEncoder.iterencode` is entered, the launcher performs a recursive
size-only walk over exact built-in values in frozen insertion order. It does
not construct escaped strings or a complete JSON string. Its saturating
accumulator retains only values from zero through `cap + 1`; once addition
would exceed the applicable cap, the value becomes exactly `cap + 1` and the
walk rejects immediately.

For `ensure_ascii=True`, every canonical output character is ASCII and therefore
one UTF-8 byte. The walk counts exactly:

| value component | canonical ASCII-byte contribution |
| --- | --- |
| dict/list punctuation | braces/brackets, one comma between items, one colon between key and value |
| string quotes | two bytes |
| `\"`, `\\`, `\b`, `\f`, `\n`, `\r`, `\t` | two bytes per encoded code point |
| other U+0000 through U+001F | six bytes as lowercase `\u00xx` |
| U+0020 through U+007E except quote/backslash | one byte |
| U+007F | six bytes as `\u007f` |
| U+0080 through U+D7FF and U+E000 through U+FFFF | six bytes as one `\uXXXX` escape |
| U+10000 through U+10FFFF | twelve bytes as one surrogate-pair escape |
| `None`, `True`, `False` | four, four, and five bytes |
| exact int | exact bounded decimal token length |
| exact finite float | exact `float.__repr__(value)` length; non-finite values rejected; maximum 24 bytes |

The same string rule applies to every dict key. Dict keys must already be exact
built-in strings in frozen schema order; implicit key coercion is forbidden.

The walk returns an exact size only when it is at most the applicable cap. Any
`cap + 1` result is an expected size rejection and encoding does not begin.
This walk is independently testable and is not allowed to call the production
encoder as its oracle.

### Bounded canonical encoder and sink

After the exact size walk succeeds, encoding uses only:

```python
json.JSONEncoder(
    ensure_ascii=True,
    allow_nan=False,
    separators=(",", ":"),
    sort_keys=False,
).iterencode(value)
```

No `json.dumps`, complete JSON `str`, or complete unbounded `bytes` object is
permitted. Exact built-in values, the precomputed total bound, and the per-int
bound ensure that no legitimate `iterencode` fragment can be larger than the
applicable total cap.

For each returned fragment, the sink:

1. requires exact built-in `str` and ASCII-only content;
2. computes the remaining allowance through `cap + 1`;
3. takes at most that many leading ASCII characters;
4. UTF-8 encodes only that bounded prefix;
5. updates SHA-256 and retained output with only the bytes through `cap + 1`;
6. rejects immediately if byte `cap + 1` is observed.

Because all admitted fragments are ASCII, character length and UTF-8 byte
length are equal. A disagreement between the size walk and streaming encoder,
a non-ASCII fragment, a fragment-type violation, an encoder exception, or an
unexpected `cap + 1` is an encoder-contract failure. The sink never retains
more than `cap + 1` bytes and never continues after overflow.

Boundary evidence must include exact max-1, max, and max+1 cases, a long key,
`ensure_ascii=True` expansion at BMP and non-BMP boundaries, escaped controls,
the largest allowed integer token, many small nested strings, and a nested pure
result that causes the complete launcher envelope to cross the cap. The tests
must independently calculate literal expected bytes and sizes.

## Correction 2: smaller canonical attestation caps

The following caps apply to canonical JSON **data** bytes, excluding any line
framing. They are fixed independently of exposed role sizes and of the total
launcher-envelope cap.

| object | exact cap in bytes |
| --- | ---: |
| bootstrap attestation | 65,536 |
| private receipt-fd attestation | 32,768 |
| sanitized public receipt projection | 4,096 |

The receipt first-event line, including its one LF, has an independent exact
maximum of 32,768 bytes. `first_event_length` always denotes that complete line
length including LF.

Each object uses the same exact pre-encoding size walk and cap-enforcing
streaming sink, with its own cap. A private object is fully validated before
its digest or sanitized projection is accepted. Boundary suites cover max-1,
max, and max+1 for all four limits, including non-ASCII expansion. No cap is
derived from eligible metadata/content or retrofitted after encoding.

## Correction 3: exact sanitized public receipt projection

The public projection is a distinct contract, never the private fd-attestation
schema. Its exact schema is:

```text
schema = phase-17g11-v2-public-receipt-projection-v1
schema_version = 1
```

Exact key order:

```text
schema
schema_version
attempt_id
first_event_length
first_event_sha256
parent_entry_fsynced
```

Exact validation matrix:

| field | exact contract |
| --- | --- |
| root | exact built-in dict with exactly the six ordered keys above |
| `schema` | exact built-in str equal to `phase-17g11-v2-public-receipt-projection-v1` |
| `schema_version` | exact non-bool built-in int equal to 1 |
| `attempt_id` | exact built-in str of 64 lowercase hexadecimal ASCII characters |
| `first_event_length` | exact non-bool built-in int in inclusive range 1 through 32,768 |
| `first_event_sha256` | exact built-in str of 64 lowercase hexadecimal ASCII characters |
| `parent_entry_fsynced` | exact built-in bool equal to `True` |

All subclasses are rejected. Extra/missing/reordered fields are rejected. The
canonical projection must be no more than 4,096 bytes. Its values must equal
the already validated private receipt attestation and first-event evidence.
The public object omits fd number, device, inode, flags, modes, offsets,
absolute paths, and the private-attestation digest.

A private receipt/grant/bootstrap failure before valid launcher entry still
produces no launcher envelope. A projection construction or self-validation
failure after valid private entry uses the launcher terminal mapping below; it
does not echo unvalidated private values.

## Correction 4: exact worker terminal matrix

The worker schema remains exact
`phase-17g11-v2-git-worker-result-v1`, version 1, with G11AT's frozen root key
order. The following literals are retained exactly; no implementation may
rename them.

Count tuple notation below is:

```text
(evaluator_requests, evaluator_successful_reads,
 publisher_requests, publisher_successful_reads)
```

The remaining `content_counts` fields—worktree-test reads, target-source reads,
artifact reads, and fixed-input reads—are exact non-bool built-in int zero in
every row.

Identity visibility tokens are exact:

```text
NONE = receipt_attestation, runtime_code_attestation, pure_owner_identities,
       worker_identities, launcher_identities, preflight_identities, and
       authorized_test_blobs are all None
RUNTIME = sanitized receipt_attestation and runtime_code_attestation visible;
          every owner/worker/launcher/preflight/authorized map is None
AUTHORIZED = sanitized receipt_attestation, runtime_code_attestation, and all
             exact validated identity/authorization maps visible
```

| terminal code | status | failed_stage | count tuple | identity visibility | pure_result |
| --- | --- | --- | --- | --- | --- |
| `G11L_GIT_WORKER_FAILED:runtime_code_identity` | `execution_failed` | `runtime_code` | `(0,0,0,0)` | `NONE` | None |
| `G11L_GIT_WORKER_FAILED:authorization` | `execution_failed` | `authorization` | `(0,0,0,0)` | `RUNTIME` | None |
| `G11L_GIT_WORKER_FAILED:metadata_identity` | `execution_failed` | `metadata` | `(0,0,0,0)` | `AUTHORIZED` | None |
| `G11L_GIT_WORKER_FAILED:evaluator_blob_read` | `execution_failed` | `evaluator_blob_read` | `(1,0,0,0)` | `AUTHORIZED` | None |
| `G11L_GIT_WORKER_FAILED:publisher_blob_read` | `execution_failed` | `publisher_blob_read` | `(1,1,1,0)` | `AUTHORIZED` | None |
| `G11L_GIT_WORKER_FAILED:pure_owner_exception` | `execution_failed` | `pure_owner` | `(1,1,1,1)` | `AUTHORIZED` | None |
| `G11L_GIT_WORKER_FAILED:pure_owner_contract` | `execution_failed` | `pure_owner` | `(1,1,1,1)` | `AUTHORIZED` | None |
| `G11L_GIT_WORKER_EXECUTION_COMPLETED` | `execution_completed` | None | `(1,1,1,1)` | `AUTHORIZED` | exact fully validated pure-result dict, whether semantic pass or semantic failure |

`G11L_GIT_WORKER_FAILED:internal` is one public terminal family with the exact
subrows below. The subrow is selected only by already reached monotonic state;
it is not guessed after an exception.

| internal subrow | status | failed_stage | count tuple | identity visibility | pure_result |
| --- | --- | --- | --- | --- | --- |
| before runtime validation | `execution_failed` | `internal` | `(0,0,0,0)` | `NONE` | None |
| after runtime, before grant validation | `execution_failed` | `internal` | `(0,0,0,0)` | `RUNTIME` | None |
| after grant, before evaluator request | `execution_failed` | `internal` | `(0,0,0,0)` | `AUTHORIZED` | None |
| during evaluator read | `execution_failed` | `internal` | `(1,0,0,0)` | `AUTHORIZED` | None |
| after evaluator success, before publisher request | `execution_failed` | `internal` | `(1,1,0,0)` | `AUTHORIZED` | None |
| during publisher read | `execution_failed` | `internal` | `(1,1,1,0)` | `AUTHORIZED` | None |
| after publisher success, before full pure-result validation | `execution_failed` | `internal` | `(1,1,1,1)` | `AUTHORIZED` | None |

No failure row exposes a partial pure result. A valid semantic-failure pure
result is still retained only in `G11L_GIT_WORKER_EXECUTION_COMPLETED`.

## Correction 5: launcher terminal matrix before T5

The launcher envelope remains
`phase-17g11-v2-runtime-bound-launcher-envelope-v1`, version 1. The first eleven
bootstrap-owned `startup_counts` values from claim creation through launcher
exec are exact 1 after valid entry. Counts are exact non-bool built-in integers
and represent attempted fixed operations; each launcher-owned count changes
from 0 to 1 immediately before its single allowed operation. No count exceeds
1 and no operation retries as a new logical attempt.

For compactness, launcher state tokens mean:

```text
L0 = all launcher-owned counts from pure_source_read through terminal_mode_fsync are 0
L1 = sandbox_create 1; other launcher-owned counts 0
L2 = L1 + pure_source_read/hash 1
L3 = L2 + worker_source_read/hash 1
L4P = L3 + pure_compile 1
L4W = L3 + pure_compile/pure_exec/worker_compile 1
L5P = L3 + pure_compile/pure_exec 1
L5W = L3 + pure_compile/pure_exec/worker_compile/worker_exec 1
L6 = L3 + pure_compile/pure_exec/worker_compile/worker_exec 1
L7 = L6 + sandbox_remove 1
```

`sandbox_create` is 1 on a sandbox-create attempt even if that attempt fails.
`sandbox_remove` is 1 on the single cleanup attempt whether it succeeds or
fails. The four terminal receipt counts are always 0 inside the launcher
envelope because the envelope is canonicalized before T0-T5. G11BM's outer
runtime counts, not the immutable envelope, record which T0-T5 operations later
completed.

Visibility tokens:

```text
ENTRY = trusted attempt/runtime/launcher/preflight identities visible, public
        receipt projection None, worker_result None
BOUND = exact sanitized public receipt projection and all trusted launcher
        identities visible, worker_result None
WORKER = BOUND plus exact fully validated worker_result; its nested pure_result
         follows the worker matrix
```

Exact terminal rows:

| condition | terminal code | status | failed_stage | launcher state | visibility | nested pure_result |
| --- | --- | --- | --- | --- | --- | --- |
| public projection contract failure after trusted entry | `G11L_LAUNCHER_FAILED:public_receipt_projection` | `execution_failed` | `receipt_projection` | `L0` | `ENTRY` | None |
| repository/object-store invalid | `G11L_LAUNCHER_FAILED:repository_identity` | `execution_failed` | `repository` | `L0` | `BOUND` | None |
| sandbox creation invalid | `G11L_LAUNCHER_FAILED:sandbox_create` | `execution_failed` | `sandbox_create` | `L1` | `BOUND` | None |
| pure source identity invalid | `G11L_LAUNCHER_FAILED:pure_source_identity` | `execution_failed` | `pure_source` | `L2` | `BOUND` | None |
| worker source identity invalid | `G11L_LAUNCHER_FAILED:worker_source_identity` | `execution_failed` | `worker_source` | `L3` | `BOUND` | None |
| pure compile fails | `G11L_LAUNCHER_FAILED:source_compile` | `execution_failed` | `source_compile` | `L4P` | `BOUND` | None |
| worker compile fails | `G11L_LAUNCHER_FAILED:source_compile` | `execution_failed` | `source_compile` | `L4W` | `BOUND` | None |
| pure execute/export fails | `G11L_LAUNCHER_FAILED:source_execute` | `execution_failed` | `source_execute` | `L5P` | `BOUND` | None |
| worker execute/export fails | `G11L_LAUNCHER_FAILED:source_execute` | `execution_failed` | `source_execute` | `L5W` | `BOUND` | None |
| worker raises or returns malformed result | `G11L_LAUNCHER_FAILED:worker_contract` | `execution_failed` | `worker` | `L6` | `BOUND` | None |
| valid worker, cleanup succeeds | `G11L_LAUNCHER_WRAPPER_READY` | `execution_completed` | None | `L7` | `WORKER` | exact nested validated value |
| valid worker, cleanup fails | `G11L_LAUNCHER_FAILED:sandbox_cleanup` | `execution_failed` | `sandbox_cleanup` | `L7` | `WORKER` | exact nested validated value |
| candidate envelope exceeds 4,194,304 bytes | `G11L_LAUNCHER_FAILED:envelope_size` | `execution_failed` | `envelope_encoding` | current exact `L0`-`L7` state | `BOUND`; worker_result is dropped | None |
| size-valid candidate violates encoder contract | `G11L_LAUNCHER_FAILED:envelope_encoding` | `execution_failed` | `envelope_encoding` | current exact `L0`-`L7` state | `BOUND`; worker_result is dropped | None |

For expected size or encoder-contract rejection, the launcher discards the
unserializable candidate and constructs a fixed-field failure envelope with no
worker result. That replacement envelope is independently proven below the cap
and is encoded once through the same bounded path. If even the replacement
cannot be encoded, or an unexpected exception occurs, no terminal code is
claimed and G11BM uses `receipt_started_launcher_aborted` or the conservative
partial-terminal state.

Every successfully encoded expected failure envelope, including projection,
size, and encoder failures, is appended and durably finalized through T0-T5.
Its receipt terminal code equals its launcher terminal code. Thus expected
encoding/public-projection failures before T5 have exact durable launcher codes;
terminal append/finalization failure itself never fabricates one.

## Correction 6: T6 nonblocking stdout state machine

T6 begins only after T5 has durably finalized the receipt terminal event. Its
payload is the exact already bounded launcher-envelope data bytes plus one LF,
so its total retained payload is at most 4,194,305 bytes.

The only stdout descriptor is exact fd `1`. Before any write, the launcher:

1. records `deadline_ns = time.monotonic_ns() + 5_000_000_000` immediately
   after T5;
2. requires fd 1 to be open through `os.fstat(1)`;
3. requires `stat.S_ISFIFO(st_mode)`; regular files, sockets, character devices,
   terminals, directories, and any other type are rejected;
4. records exact `os.get_blocking(1)` and calls `os.set_blocking(1, False)`;
5. creates exactly `selectors.PollSelector()`, registers fd 1 for
   `selectors.EVENT_WRITE`, and retains no duplicate stdout fd.

Every deadline check computes exact integer
`remaining_ns = deadline_ns - time.monotonic_ns()`. A value at or below zero is
timeout without entering the selector. Otherwise the wait is rounded upward to
milliseconds exactly as
`wait_ms = (remaining_ns + 999_999) // 1_000_000`, and the selector is called
once with `wait_ms / 1000.0`. The launcher rechecks `time.monotonic_ns()` after
every selector return and before every retry/write. Selector readiness does not
extend the absolute deadline and does not itself count as payload progress.

The write loop advances only by the exact positive byte count returned by
`os.write(1, remaining_bounded_view)`. It retries `EINTR` only while the absolute
monotonic deadline has not expired. `BlockingIOError`/`EAGAIN` enters the exact
PollSelector wait above. A returned zero is terminal. `EPIPE`, closed fd,
selector error, other write error, no-ready timeout, and deadline expiry are
terminal. Partial progress is never replayed from byte zero.

In one `finally` path the selector is unregistered if it was registered and is
always closed if it was created. If fd 1 remains open and its flag was changed,
its original blocking flag is restored. The launcher never closes fd 1.

The first validation/setup/write/deadline outcome is the **primary outcome**.
Unregister, selector-close, and blocking-flag-restore errors are secondary and
never replace an existing primary failure. If primary delivery completed, the
secondary precedence is restore error first, unregister error second, selector-
close error third; lower-precedence secondary errors are retained only as
bounded private diagnostics and do not select another G11BM variant. Cleanup is
still fully attempted in the fixed order unregister, selector close, restore.

The exact private T6 outcome tokens and their G11BM public evidence variants
are:

| mechanical outcome | private T6 token | exact G11BM evidence variant |
| --- | --- | --- |
| all bytes written before deadline | `stdout_delivered` | normal wrapper-ready semantic variant selected from worker/pure result |
| fd 1 closed at initial validation | `stdout_fd_closed` | `wrapper_ready_stdout_fd_closed` |
| fd 1 open but not FIFO/pipe | `stdout_wrong_fd_type` | `wrapper_ready_stdout_wrong_fd_type` |
| nonblocking/selector setup fails before payload progress | `stdout_setup_failed` | `wrapper_ready_stdout_setup_failed` |
| `EPIPE` before any payload byte | `stdout_epipe_zero_progress` | `wrapper_ready_stdout_epipe_zero_progress` |
| `EPIPE` after one or more but fewer than all payload bytes | `stdout_epipe_partial_progress` | `wrapper_ready_stdout_epipe_partial_progress` |
| `os.write` returns zero before any payload byte | `stdout_zero_progress` | `wrapper_ready_stdout_zero_progress` |
| `os.write` returns zero after one or more payload bytes | `stdout_partial_zero_progress` | `wrapper_ready_stdout_partial_zero_progress` |
| repeated backpressure/no-ready state reaches deadline with zero payload bytes | `stdout_backpressure_timeout` | `wrapper_ready_stdout_backpressure_timeout` |
| deadline expires with zero payload bytes and no observed backpressure/no-ready state | `stdout_zero_progress_timeout` | `wrapper_ready_stdout_zero_progress_timeout` |
| deadline/selector timeout after one or more but fewer than all bytes | `stdout_partial_timeout` | `wrapper_ready_stdout_partial_timeout` |
| non-EPIPE write/selector failure after partial progress | `stdout_partial_failure` | `wrapper_ready_stdout_partial_failure` |
| non-EPIPE write/selector failure before progress | `stdout_write_failed` | `wrapper_ready_stdout_write_failed` |
| all payload bytes written but original blocking flag cannot be restored | `stdout_restore_failed` | `wrapper_ready_stdout_restore_failed` |
| all payload bytes written, restore succeeds, unregister fails | `stdout_unregister_failed` | `wrapper_ready_stdout_unregister_failed` |
| all payload bytes written, restore/unregister succeed, selector close fails | `stdout_selector_close_failed` | `wrapper_ready_stdout_selector_close_failed` |

On success the launcher returns its exact validated envelope dict as already
specified. On a T6 failure after T5 it raises exact built-in `RuntimeError` with
exactly one `.args` item equal to the private token above. The trusted outer
bootstrap catches only that exact type/shape/token, emits no traceback or
private value, and retains the token as bounded local operator evidence. An
unknown exception/type/token is `stdout_write_failed`; it is never reflected
into the durable envelope. G11BM exclusively owns the public evidence-variant
projection.

No T6 failure appends a second receipt terminal, rewrites the T5 terminal code,
changes `G11L_LAUNCHER_WRAPPER_READY` or an expected failure code, retries the
fixed attempt, or claims stdout delivery. Missing or digest-mismatched bytes
despite a nominal success remain the inherited `wrapper_ready_stdout_missing`
and `wrapper_ready_stdout_digest_mismatch` external evidence variants.

Tests must independently force initial closed/wrong-type fds, partial writes,
EINTR, EPIPE before and after progress, zero progress, EAGAIN/backpressure,
PollSelector timeout, nanosecond absolute-deadline expiry, reader closure,
unregister/close/flag-restore errors singly and together, primary-plus-secondary
failure precedence, and successful multi-write delivery. A reader that never
drains must terminate within the fixed deadline rather than hang.

## Correction 7: total external evidence mapping

Before valid launcher entry, the inherited bootstrap variants remain no-
envelope states:

```text
claim_open_failed
claim_only
receipt_create_failed
receipt_start_write_failed
receipt_start_fsync_failed
receipt_parent_fsync_failed
launcher_source_open_failed
launcher_source_identity_failed
launcher_source_compile_failed
launcher_source_execute_failed
launcher_entry_contract_failed
launcher_grant_validation_failed
launcher_receipt_binding_failed
launcher_bootstrap_attestation_failed
```

Bootstrap/private-attestation size overflow or encoder failure maps exactly to
`launcher_bootstrap_attestation_failed` before launcher entry. A receipt first-
event line over 32,768 bytes maps to `receipt_start_write_failed` without a
partial oversized retained line. No unvalidated identity is echoed.

After valid entry and before T5, the launcher matrix is exhaustive for expected
projection, repository, sandbox, source, compile, execute, worker, cleanup,
envelope-size, and envelope-encoding outcomes. Unexpected construction or
T0-T5 failure has no durable launcher terminal and remains externally one of:

```text
receipt_started_launcher_aborted
receipt_terminal_incomplete
```

After T5, the terminal code is immutable. G11BM applies the exact selection
precedence below:

1. any exact private T6 failure token selects its T6 row, regardless of
   launcher/worker/pure semantics and regardless of captured stdout bytes;
2. only `stdout_delivered` proceeds to external stdout comparison;
3. absent captured stdout selects `wrapper_ready_stdout_missing`;
4. any length/byte/digest disagreement selects
   `wrapper_ready_stdout_digest_mismatch`;
5. only an exact byte-for-byte payload plus LF match proceeds to launcher,
   worker, and pure semantic selection.

Let `N` be the exact bounded T6 payload length, inclusive range 1 through
4,194,305. Progress categories are exact:

```text
ZERO = 0 bytes written
PARTIAL = 1 through N-1 bytes written
COMPLETE = exactly N bytes written
```

Visibility notation is also exact:

```text
E = validated terminal launcher envelope is present
W(E) = exact worker_result dict iff E.worker_result is a dict, otherwise None
P(E) = exact pure_result dict iff W(E).pure_result is a dict, otherwise None
```

No row reconstructs an omitted worker/pure result from private memory. The
complete G11BM post-T5 selection matrix is:

| selection condition | unique `evidence_variant` | terminal envelope | worker visibility | pure visibility | private progress | external stdout observation |
| --- | --- | --- | --- | --- | --- | --- |
| `stdout_delivered`, exact stdout match, launcher terminal is any `G11L_LAUNCHER_FAILED:*` | `wrapper_ready_launcher_failed` | `E` | `W(E)`; non-None only for an envelope that retained a worker, such as cleanup failure | `P(E)` | `COMPLETE` | exact N-byte match |
| `stdout_delivered`, exact stdout match, launcher ready, worker status `execution_failed` | `wrapper_ready_worker_execution_failed` | `E` | exact worker dict | None | `COMPLETE` | exact N-byte match |
| `stdout_delivered`, exact stdout match, launcher ready, worker completed, pure semantic terminal is failure | `wrapper_ready_pure_semantic_failed` | `E` | exact worker dict | exact pure dict | `COMPLETE` | exact N-byte match |
| `stdout_delivered`, exact stdout match, launcher ready, worker completed, pure semantic terminal is pass | `wrapper_ready_pure_passed` | `E` | exact worker dict | exact pure dict | `COMPLETE` | exact N-byte match |
| `stdout_fd_closed` | `wrapper_ready_stdout_fd_closed` | `E` | `W(E)` | `P(E)` | `ZERO` | non-authoritative bounded capture only |
| `stdout_wrong_fd_type` | `wrapper_ready_stdout_wrong_fd_type` | `E` | `W(E)` | `P(E)` | `ZERO` | non-authoritative bounded capture only |
| `stdout_setup_failed` | `wrapper_ready_stdout_setup_failed` | `E` | `W(E)` | `P(E)` | `ZERO` | non-authoritative bounded capture only |
| `stdout_epipe_zero_progress` | `wrapper_ready_stdout_epipe_zero_progress` | `E` | `W(E)` | `P(E)` | `ZERO` | non-authoritative bounded capture only |
| `stdout_epipe_partial_progress` | `wrapper_ready_stdout_epipe_partial_progress` | `E` | `W(E)` | `P(E)` | `PARTIAL` | non-authoritative bounded capture only |
| `stdout_zero_progress` | `wrapper_ready_stdout_zero_progress` | `E` | `W(E)` | `P(E)` | `ZERO` | non-authoritative bounded capture only |
| `stdout_partial_zero_progress` | `wrapper_ready_stdout_partial_zero_progress` | `E` | `W(E)` | `P(E)` | `PARTIAL` | non-authoritative bounded capture only |
| `stdout_backpressure_timeout` | `wrapper_ready_stdout_backpressure_timeout` | `E` | `W(E)` | `P(E)` | `ZERO` | non-authoritative bounded capture only |
| `stdout_zero_progress_timeout` | `wrapper_ready_stdout_zero_progress_timeout` | `E` | `W(E)` | `P(E)` | `ZERO` | non-authoritative bounded capture only |
| `stdout_partial_timeout` | `wrapper_ready_stdout_partial_timeout` | `E` | `W(E)` | `P(E)` | `PARTIAL` | non-authoritative bounded capture only |
| `stdout_partial_failure` | `wrapper_ready_stdout_partial_failure` | `E` | `W(E)` | `P(E)` | `PARTIAL` | non-authoritative bounded capture only |
| `stdout_write_failed` | `wrapper_ready_stdout_write_failed` | `E` | `W(E)` | `P(E)` | `ZERO` | non-authoritative bounded capture only |
| `stdout_restore_failed` | `wrapper_ready_stdout_restore_failed` | `E` | `W(E)` | `P(E)` | `COMPLETE` | bounded capture does not override cleanup failure |
| `stdout_unregister_failed` | `wrapper_ready_stdout_unregister_failed` | `E` | `W(E)` | `P(E)` | `COMPLETE` | bounded capture does not override cleanup failure |
| `stdout_selector_close_failed` | `wrapper_ready_stdout_selector_close_failed` | `E` | `W(E)` | `P(E)` | `COMPLETE` | bounded capture does not override cleanup failure |
| `stdout_delivered`, external stdout absent | `wrapper_ready_stdout_missing` | `E` | `W(E)` | `P(E)` | `COMPLETE` | absent |
| `stdout_delivered`, external stdout present but length/bytes/digest differ | `wrapper_ready_stdout_digest_mismatch` | `E` | `W(E)` | `P(E)` | `COMPLETE` | retained only through N+1 bytes, mismatch |

The external capture owner retains at most `N + 1` bytes and stops at that
boundary, so even mismatch evidence is bounded. Every G11BM row carries the
exact available launcher envelope, wrapper length/digest, worker terminal code,
content counts, runtime startup counts, private T6 token, progress category,
and external observation category; unavailable fields are exact None. It may
not infer T5 solely from terminal-looking bytes: only validated post-T5
launcher evidence supports `receipt_terminal_finalized_attested`.

## Correction 8: phase ownership and corrected token topology

Schema ownership is exclusive:

| phase | exact ownership | explicitly not owned |
| --- | --- | --- |
| G11BK | preflight-anchor document and post-commit external-command template schema only | runtime claim/receipt or result/failure schema |
| G11BL | optional immutable claim-only or claim-plus-receipt evidence commit only | preflight template and runtime result/failure schema |
| G11BM | runtime-bound result/failure research-record schema and all public evidence variants, including T6 | preflight anchor/template and evidence blob creation |

The inherited phrase `G11BK/G11BM research-record field order` is void. G11BK
is not a runtime record. Only G11BM may use
`phase-17g11-v2-runtime-bound-extraction-record-v1` or its independently
checked successor.

Exact old-token corrections:

| inherited G11AV token/phrase | corrected meaning |
| --- | --- |
| `G11AX correction anchor` | `G11AX bounded-output correction`; no anchor |
| `G11AY worker implementation` | `G11AY independent bounded-output correction check` |
| implicit next worker implementation after G11AY | `G11AZ correction anchor`, then `G11BA worker implementation` |
| `G11BK/G11BM research-record field order` | G11BK preflight template fields versus G11BM runtime result/failure fields; never shared ownership |
| inherited `G11BK evidence variant` | G11BM evidence variant |
| G11BL optional evidence commit | unchanged G11BL ownership |

Required immediate topology:

```text
G11AW fail-closed check
  -> G11AX bounded-output correction
  -> G11AY independent bounded-output correction check
  -> G11AZ correction anchor, only if G11AY passes
  -> G11BA worker implementation, only after committed G11AZ
```

Later intermediate implementation/freeze phase labels are not allocated by
this correction. They must not be renumbered by arithmetic guesswork. The
semantic endpoint ownership of G11BK preflight anchor, G11BL optional evidence,
and G11BM runtime record is reserved exactly as stated above.

## Correction 9: exact sandbox HEAD bytes

The sandbox `HEAD` file contains exact ASCII bytes for:

```text
ref: refs/heads/__phase17g11_unborn__
```

followed by exactly one byte `0x0A`. The visible line above does not contain the
two bytes backslash (`0x5C`) and lowercase `n` (`0x6E`). Equivalently, its byte
construction is ASCII encoding of
`ref: refs/heads/__phase17g11_unborn__` followed by `bytes([10])`. No CR or
second LF is present.

The mandatory invented real-`/usr/bin/git`, O_PATH, `/proc/self/fd`, bare-
sandbox integration gate from G11AV remains required. This correction does not
claim that gate has run.

## Correction 10: G11BL commit idempotence after lost command status

G11BL is created only when a claim exists. Its admitted path set is exactly one
of:

```text
{ phase-17g11bl-v4-development-frozen-test-provenance-attempt.claim }

{ phase-17g11bl-v4-development-frozen-test-provenance-attempt.claim,
  phase-17g11bl-v4-development-frozen-test-provenance-extraction-receipt.jsonl }
```

The commit command must not use `--allow-empty`. An empty admitted diff is a
stop, not a successful evidence commit.

If the first commit may have succeeded but its command status was lost, the
operator must not retry the fixed process or immediately issue another commit.
It first verifies all of the following:

1. HEAD names one commit that is the unique observed direct child of exact
   G11BK for this recovery attempt;
2. that commit has exact parent G11BK and no second parent;
3. its changed path set equals exactly one admitted set above;
4. every admitted commit blob identity equals the Git blob identity of the
   immutable bytes observed before the first commit command;
5. current worktree bytes and modes for each admitted path equal that immutable
   evidence exactly;
6. no admitted path was truncated, repaired, recreated, or normalized;
7. no other staged, tracked, untracked, dirty, or mode-changing path is present
   in the evidence operation's scope.

Only if every check passes is the existing direct child reused as G11BL, with
no new commit. Exact G11BK HEAD with still-uncommitted immutable admitted
evidence permits the one first commit. Any other HEAD, multiple candidate
children, unexpected path/blob/mode, dirty state, missing immutable comparison,
or empty diff stops externally.

If no claim exists, G11BL does not exist and G11BM is the one-path result/
failure child of G11BK. If G11BL exists, G11BM is its one-path result/failure
child. A receipt without a claim is `attempt_evidence_mismatch` and is never
staged.

## Privacy, safety, observability, and rollback

The public envelope/projection contains no private fd number, device, inode,
flags, mode, offset, absolute path, raw private attestation, repository config,
remote, eligible content, prompt, URL, secret, search evidence, chat identifier,
or runtime output beyond the frozen public schemas.

The 4 MiB cap bounds retained wrapper bytes; smaller caps bound private/public
attestations; the five-second state machine bounds T6 waiting. These are
resource and liveness controls, not same-uid adversary isolation. G11AV's
explicit real-object-store trust limitation remains unchanged.

Before commit, rollback is deletion of this one G11AX document. No source,
test, claim, receipt, artifact, fixed input, or eligible object has been changed.
G11AV and G11AW remain immutable failed-correction evidence.

## Required independent tests and known limitations

A future implementation/check pair must independently test:

- every cap at max-1, max, and max+1;
- exact ASCII size walking and intentional walker/encoder disagreement;
- long keys, escaped controls, BMP/non-BMP expansion, nested pure results, and
  the bounded integer token;
- every public projection type, range, order, subclass, relationship, and cap;
- every worker matrix row and internal monotonic subrow;
- every launcher terminal row, replacement failure envelope, T0-T5 failure,
  and retained/drop rule;
- every T6 state and five-second absolute deadline without blocking forever;
- exact HEAD bytes and hostile bare-sandbox variants;
- G11BL first commit, lost-status reuse, no-allow-empty rejection, and every
  unexpected HEAD/path/blob/worktree stop.

Production encoders, constants, validators, result builders, and state-machine
helpers remain forbidden as expected test oracles. No test or implementation
was run in this interval. The correction still depends on a future independent
review to catch contradictions, and it does not establish literal provenance
for any eligible fixed object.

## Access accounting and next gate

G11AX documentation interval accounting:

```text
eligible fixed metadata/content queries = 0 / 0
source/test reads = 0 / 0
owner/launcher execution = 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
context/spec reads = 0 / 0
stage/commit operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test modifications = 0 / 0
```

Committed G11AT/G11AV/G11AW research prose was the only protocol evidence read.
No raw eligible value or sensitive runtime data is recorded here.

Next gate:

```text
authorized after a G11AX documentation commit = independent G11AY correction check only
G11AX passing decision = not claimed
G11AZ correction anchor = unauthorized pending passing G11AY
G11BA worker implementation = unauthorized
launcher implementation = unauthorized
G11BK/G11BL/G11BM runtime preparation/evidence = unauthorized
eligible fixed metadata/content access = unauthorized
stage/commit in this interval = unauthorized and not performed
```

No later implementation phase is authorized to choose a different cap, invent
a public receipt schema, block indefinitely on stdout, rewrite a T5 terminal,
conflate G11BK with G11BM, or recover a possibly committed G11BL by issuing an
unverified second commit.

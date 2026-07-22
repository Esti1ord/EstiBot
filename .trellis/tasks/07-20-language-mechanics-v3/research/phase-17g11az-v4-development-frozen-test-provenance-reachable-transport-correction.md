# Phase-17G11AZ V4 development frozen-test provenance reachable-transport correction

## Correction decision and committed interval

Committed G11AX remains failed bounded-output correction evidence and committed
G11AY remains its fail-closed independent check. This G11AZ is a new standalone
pre-content correction, not the correction anchor anticipated before G11AY.
It does not claim to have passed independent review.

```text
G11AX correction commit = bd6ff11031361e7ec6b94185b26d0ca49b14bd91
G11AX document Git blob = 9f4cfe7b13c1eb787556e09d52372f3d0d358f4a

G11AY independent-check commit = 66a2f8c4c19da1725f558e74d00f26a932641ea5
G11AY parent = bd6ff11031361e7ec6b94185b26d0ca49b14bd91
G11AY document Git blob = 099e01a6f0b8a6b7233a1bdfac52f3e643f60aec
G11AY changed paths = exactly one added G11AY research document
```

```text
G11AY decision = fail closed
G11AZ status = draft correction
worker/launcher implementation authority = false
eligible fixed metadata/content authority = false
```

## Goal, hypothesis, scope, and authority

Goal:

```text
make every bounded launcher/T6 outcome reachable by the trusted bootstrap while
correcting import authority, source-count states, worker visibility, recursive
JSON domain, terminal-event bounds, tests, and phase topology
```

Hypothesis:

```text
an exact replacement import allowlist, one bounded private transport-result
package preserving object identity, progress-derived unknown outcomes, honest
operation states, and closed recursive schemas remove all nine G11AY gaps
without eligible fixed access
```

This interval is documentation-only. It reads committed G11AY protocol evidence
and does not implement or execute the future worker, launcher, bootstrap, tests,
or fixed extraction attempt.

## Correction 1: complete replacement launcher import allowlist

The launcher has exactly the following import statements in this exact order:

```python
import builtins as _builtins
import errno as _errno
import fcntl as _fcntl
import hashlib as _hashlib
import json as _json
import os as _os
from pathlib import Path as _Path
import selectors as _selectors
import stat as _stat
import sys as _sys
import time as _time
```

This list completely supersedes every launcher import list inherited from
G11AT, G11AV, and G11AX. It covers fixed builtins, errno classification, fd
flags, hashing, bounded JSON, filesystem/fd operations, public path handling,
PollSelector transport, fd type checks, interpreter/platform checks, and the
nanosecond deadline. No other `Import` or `ImportFrom` node is admitted.

Static AST checks require the exact module/name/alias/order above. Every imported
binding starts with underscore; `_Path` is the only admitted imported class.
Relative imports, star imports, alias omission, alternate aliases, imports in a
function/branch, `importlib`, dynamic `__import__`, and lookup of an undeclared
module through builtins/globals are rejected. The only public launcher global is
the exact frozen entry named by its one-item `__all__`; all support globals use
underscore names. The source may use only attributes required by the frozen
protocol, and independent AST mutants remove, add, reorder, or rename each
import one at a time.

## Correction 2: replacement launcher return contract

The token-only `RuntimeError` contract in G11AX is void. After T5, every T6
success, expected T6 failure, and caught unknown T6 failure returns one exact
bounded private transport-result dict to the trusted bootstrap.

Exact private schema and key order:

```text
schema = phase-17g11-v2-private-transport-result-v1
schema_version = 1

schema
schema_version
launcher_envelope
canonical_envelope_bytes
stdout_token
stdout_bytes_written
stdout_expected_length
stdout_progress_category
secondary_cleanup_errors
```

Exact field contract:

| field | exact value |
| --- | --- |
| root | exact built-in dict with exactly the ordered keys above |
| `schema` | exact built-in str literal above |
| `schema_version` | exact non-bool built-in int 1 |
| `launcher_envelope` | the same validated envelope dict object `E`, by identity `is` |
| `canonical_envelope_bytes` | the same exact built-in bytes object `B` used for wrapper length/SHA-256 and T6; `len(B) <= 4,194,304` |
| `stdout_token` | one exact frozen token from this correction |
| `stdout_bytes_written` | exact non-bool int from 0 through `stdout_expected_length` |
| `stdout_expected_length` | exact non-bool int `len(B) + 1`, at most 4,194,305 |
| `stdout_progress_category` | exact built-in str `zero`, `partial`, or `complete`, derived from the two lengths |
| `secondary_cleanup_errors` | exact built-in list, zero to three fixed strings, no duplicates, in cleanup execution order |

The launcher does not concatenate `B + b"\n"`. T6 writes a memoryview over the
same `B` object and then the fixed one-byte LF object. Receipt wrapper digest/
length, stdout, the returned package, and bootstrap validation all refer to the
same `B`; no second complete canonical-envelope bytes object is made.

The bootstrap validates exact root type/order/scalars, `E` and `B` object
identity, `len(B)`, SHA-256, receipt terminal binding, progress derivation, token
compatibility, and cleanup list. It reaches worker result `W` only through
`E.worker_result`, and pure result `P` only through `W.pure_result`. Thus every
valid package makes E/W/P mechanically reachable without stdout reconstruction.

Expected and caught unknown T6 failures return this dict normally. They do not
raise a token-only exception. A truly unrecoverable condition that prevents a
package from being constructed or returned—interpreter termination, uncaught
`BaseException`, or allocation failure during package return—maps externally to:

```text
receipt_terminal_transport_result_unavailable
```

That variant has `launcher_envelope = None`, worker/pure result None, and no
fabricated wrapper bytes. Receipt state remains the strongest conservative
byte state independently observable; it does not claim T5 attestation from an
unavailable package.

## Correction 3: total T6 unknown outcomes and cleanup precedence

T6 retains G11AX's exact fd 1 FIFO check, nonblocking mode,
`_selectors.PollSelector`, `deadline_ns = _time.monotonic_ns() +
5_000_000_000`, upward remaining-nanosecond-to-millisecond conversion, partial
writes, and bounded payload.

Every T6 operation catches ordinary `Exception` inside the launcher. An
unrecognized type/errno/state is converted from the exact current counter:

| bytes written | exact token | G11BM variant | progress |
| ---: | --- | --- | --- |
| 0 | `stdout_unknown_zero_progress` | `wrapper_ready_stdout_unknown_zero_progress` | `zero` |
| 1 through expected-1 | `stdout_unknown_partial_progress` | `wrapper_ready_stdout_unknown_partial_progress` | `partial` |
| expected | `stdout_unknown_complete_progress` | `wrapper_ready_stdout_unknown_complete_progress` | `complete` |

Unknown is never normalized to ZERO. Known fd, setup, EPIPE-zero, EPIPE-partial,
zero-return-zero, zero-return-partial, backpressure timeout, zero-progress
timeout, partial timeout, write failure, and partial failure tokens from G11AX
remain distinct and carry their exact counter-derived category.

Cleanup execution order is unregister if registered, selector close if created,
then restore the original fd blocking flag if changed and fd 1 remains open.
`secondary_cleanup_errors` records exact fixed strings in that execution order:

```text
stdout_unregister_failed
stdout_selector_close_failed
stdout_restore_failed
```

The first validation/setup/write/deadline failure is primary and is never
replaced by a cleanup error. If primary delivery completed, selected-token
precedence is restore failure, then unregister failure, then selector-close
failure, then `stdout_delivered`. All cleanup steps are attempted even when a
higher-precedence error already exists. Unknown cleanup exceptions are assigned
to the operation-specific fixed cleanup string; their complete byte counter is
not downgraded.

## Correction 4: complete honest launcher operation states

After valid launcher entry the eleven bootstrap-owned startup counts are exact
1. Launcher-owned counts change from 0 to 1 immediately before their one allowed
attempt. Source acquisition and source hashing are separate attempts. The four
T0-T5 terminal counts remain 0 inside the pre-T0 immutable envelope and are
recorded later by G11BM.

State-vector columns are:

```text
SC = sandbox_create
PR/PH = pure_source_read / pure_source_hash
WR/WH = worker_source_read / worker_source_hash
PC/PE = pure_compile / pure_exec
WC/WE = worker_compile / worker_exec
SR = sandbox_remove
```

Exact terminal state vectors, after the one cleanup attempt where a sandbox was
successfully created, are:

| outcome | SC | PR | PH | WR | WH | PC | PE | WC | WE | SR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| projection or repository failure before sandbox | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| sandbox-create failure | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| pure open/type/size/short-read/read-error | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| pure hash error or mismatch | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| worker open/type/size/short-read/read-error | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| worker hash error or mismatch | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 1 |
| pure compile failure | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 1 |
| pure execute/export failure | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 1 |
| worker compile failure | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 |
| worker execute/export failure | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| worker raises/contract failure | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| valid worker, cleanup success/failure | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |

`read = 1, hash = 0` is mandatory for every open/type/size/read failure;
`read = 1, hash = 1` is mandatory only after the hash attempt begins. No L2/L3
shortcut may assert an unattempted hash. Compile/exec counts similarly report
the exact attempted operation and never a later one.

If cleanup fails after an earlier primary launcher failure, the bounded terminal
uses `G11L_LAUNCHER_FAILED:sandbox_cleanup`, exact current source/compile/exec
counts, `failed_stage = sandbox_cleanup`, and worker result only if one had fully
validated. If sandbox-create rollback itself fails before a valid sandbox
exists, no terminal is fabricated and external evidence remains launcher
aborted. Envelope size/encoding replacement uses the exact vector reached by
its candidate, never a later normalized state.

## Correction 5: worker post-validation row and attempt identity

The G11AX nine worker code literals, statuses, stages, content-count tuples, and
identity-map visibility remain exact. Root `attempt_id` is now frozen separately:

```text
runtime-code invalid and internal-before-runtime = None
every row after successful runtime-code validation = exact validated lowercase
64-hex attempt_id, including authorization failure and later internal rows
```

One internal row is added:

| internal interval | status | failed_stage | counts | map visibility | root attempt_id | pure_result |
| --- | --- | --- | --- | --- | --- | --- |
| full pure result validated, before complete worker-result construction/return | `execution_failed` | `internal` | `(1,1,1,1)` | all authorized maps visible | exact validated value | exact same fully validated pure-result dict |

This row uses terminal code `G11L_GIT_WORKER_FAILED:internal`. It is the only
worker failure row allowed to expose a pure result. Earlier post-publisher but
pre-pure-validation internal failure retains pure result None. The completed
worker row still exposes the validated pure result normally.

## Correction 6: closed recursive canonical JSON domain

Before node counting, string sizing, or `iterencode`, the canonical validator
admits recursively **only**:

```text
exact built-in dict whose keys are exact built-in str
exact built-in list
exact built-in str with no U+D800 through U+DFFF
exact non-bool built-in int within the frozen token bound
exact finite built-in float
exact built-in bool
None
```

Tuple, set, frozenset, bytes, bytearray, memoryview, custom mapping/sequence,
enum, dataclass, generator, custom object, non-finite float, and every subclass
of an admitted built-in are rejected before the size walk and encoder. JSON's
incidental tuple acceptance is not protocol authority. Dict insertion order
must already equal the exact schema order; key coercion and sorting are
forbidden.

The private transport-result package is not canonical JSON because it holds the
same `bytes` object by design. It has its own exact private validator above and
is never passed to the canonical JSON encoder.

## Correction 7: bounded terminal receipt-event line

The exact terminal receipt-event line cap is:

```text
MAX_TERMINAL_RECEIPT_EVENT_LINE_BYTES = 65,536
```

The number includes exactly one final LF. Therefore terminal canonical JSON data
must be at most 65,535 bytes. Before T0, its exact fixed-field dict passes the
closed recursive validator and the same saturating pre-size walk with data cap
65,535. Overflow or disagreement stops before any terminal byte is appended.

T0 streams `JSONEncoder.iterencode` fragments through the cap-enforcing ASCII
sink directly to the receipt fd, updates the line digest/length incrementally,
and then writes the one LF. It never creates a complete terminal candidate JSON
string, complete terminal data-bytes copy, or complete line copy. Partial write,
EINTR, zero progress, append failure, fsync, chmod, and parent durability remain
under the frozen T0-T5 rules. A terminal-line failure cannot create a durable
launcher terminal code.

## Correction 8: required independent tests and direct topology

Future independent tests, without production helpers as expected oracles, must
cover:

- exact replacement import AST order, aliases, missing/extra/dynamic imports;
- transport-result root order/types, `E is`, `B is`, no full-byte copy, length/
  digest binding, E/W/P reachability, and every malformed package field;
- every expected T6 token, unknown zero/partial/complete, primary versus all
  cleanup combinations, and the unavailable-package E=None variant;
- every launcher vector above, especially pure/worker open/type/size/read versus
  hash mismatch, compile/exec timing, cleanup precedence, and replacement
  envelopes;
- every worker terminal's root attempt ID and the post-pure-validation internal
  row with retained pure result;
- recursive rejection of tuple/set/custom/subclass values before size walk;
- terminal line max-1/max/max+1, streamed LF framing, cap+1 retention, and proof
  that no complete candidate copy is formed;
- all inherited 4 MiB/attestation/public-projection boundaries, T0-T6, real
  invented Git sandbox, and evidence-commit recovery requirements.

Direct topology is replaced by:

```text
G11AY fail-closed independent check
  -> G11AZ reachable-transport correction
  -> G11BA independent reachable-transport correction check
  -> G11BB correction anchor, only if G11BA passes
  -> G11BC worker implementation, only after committed G11BB
```

G11BK remains exclusively the preflight anchor/template owner, G11BL the
optional claim/receipt evidence owner, and G11BM the runtime result/failure
record owner. This correction does not guess or allocate intervening phase
tokens after G11BC.

## Correction 9: total G11BM reachability replacement

For every valid returned transport package, G11BM receives exact E and B and
derives W(E)/P(E) without stdout. Selection precedence is:

1. validate the private package and T5 receipt binding;
2. select any expected or unknown T6 failure token before semantic status;
3. for `stdout_delivered`, classify bounded external missing/digest mismatch;
4. only exact stdout match selects launcher failure, worker failure, pure
   semantic failure, or pure pass.

New exact variants are:

| package condition | G11BM variant | E | W/P | progress |
| --- | --- | --- | --- | --- |
| unknown, bytes 0 | `wrapper_ready_stdout_unknown_zero_progress` | exact | from E | zero |
| unknown, bytes 1..expected-1 | `wrapper_ready_stdout_unknown_partial_progress` | exact | from E | partial |
| unknown, bytes expected | `wrapper_ready_stdout_unknown_complete_progress` | exact | from E | complete |
| package unavailable/unvalidated | `receipt_terminal_transport_result_unavailable` | None | None/None | unknown, never forced to zero |

All known G11AX T6 failure variants now obtain E/W/P from the validated package,
not from receipt or partial stdout. `stdout_bytes_written` and expected length
fix zero/partial/complete mechanically. External capture remains bounded at
expected length plus one. No receipt digest is used to reconstruct an envelope.

## Privacy, access, rollback, limitations, and next gate

The private package stays inside the trusted bootstrap/operator boundary and is
not stdout, receipt, or Git evidence. Public G11BM continues to omit private fd,
device, inode, flags, modes, offsets, paths, raw stdout, repository config,
eligible content, prompts, URLs, secrets, search evidence, and chat identifiers.
The package retains at most one canonical envelope bytes object bounded by
4,194,304 bytes plus fixed bounded metadata.

This correction does not execute the future tests, prove eligible literal
provenance, strengthen the declared same-uid object-store trust model, or claim
that BaseException/interpreter failure can always return a package.

While uncommitted, rollback is deletion of this one G11AZ document. Its exact
commit is unavailable until a later authorized documentation commit; it does
not prewrite its own identity. G11AX/G11AY remain committed failed evidence.

Observed G11AZ documentation accounting:

```text
eligible fixed metadata/content queries = 0 / 0
source/test reads = 0 / 0
owner/launcher/bootstrap execution = 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
context/spec operations = 0 / 0
stage/commit operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test modifications = 0 / 0
```

Next gate:

```text
authorized after a G11AZ documentation commit = independent G11BA correction check only
G11AZ passing decision = not claimed
G11BB correction anchor = unauthorized pending passing G11BA
G11BC worker implementation = unauthorized
launcher implementation and G11BK/G11BL/G11BM runtime work = unauthorized
eligible fixed metadata/content access = unauthorized
```

No implementation may restore an earlier import list, return only a failure
token, copy the complete canonical envelope, call unknown progress zero, assert
an unattempted hash, accept an unsupported JSON container, exceed the terminal
line cap, or fabricate E/W/P when the private package is unavailable.

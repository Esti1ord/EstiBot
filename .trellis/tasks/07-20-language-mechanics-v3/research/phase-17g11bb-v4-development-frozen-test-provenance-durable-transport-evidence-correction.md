# Phase-17G11BB V4 development frozen-test provenance durable-transport-evidence correction

## Correction decision and committed interval

Committed G11AZ remains failed reachable-transport correction evidence and
committed G11BA remains its fail-closed independent check. G11BB is a new
standalone pre-content correction, not the anchor anticipated before G11BA. It
does not claim to have passed independent review.

```text
G11AZ correction commit = 53172ff4fe9d1a4be9a917448b0dad27b0f48cca
G11AZ document Git blob = 4bc2d74ed4eea5317a89591f803cbd26bffc99b2

G11BA independent-check commit = 935982ad8aafbf9bb8853ef2049487251500e89c
G11BA parent = 53172ff4fe9d1a4be9a917448b0dad27b0f48cca
G11BA document Git blob = b9e2e2932145e22f10c484fe28d31332511114e0
G11BA changed paths = exactly one added G11BA research document
```

```text
G11BA decision = fail closed
G11BB status = draft correction
worker/launcher/bootstrap implementation authority = false
eligible fixed metadata/content authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
make the sanitized launcher envelope and T6 outcome durably reachable after the
fresh bootstrap process exits, without treating Python object identity as
runtime evidence or using public stdout as a private handoff
```

Hypothesis:

```text
moving all T6 ownership to bootstrap and durably writing one O_EXCL two-line
transport-evidence file—envelope before T6, outcome after T6—closes the process-
lifetime gap while retaining bounded memory, conservative crash states, privacy,
and idempotent evidence preservation
```

This interval is documentation-only. It reads committed G11BA protocol evidence
and does not execute future code/tests or access eligible fixed metadata/content.

## Correction 1: launcher ends at T5; bootstrap owns all T6

G11AZ's launcher-owned T6 and transport-result contract are superseded. The
launcher performs validated entry, repository/sandbox/source/worker work,
bounded envelope encoding, terminal receipt T0-T5, then returns one exact local
package to bootstrap. It never validates fd 1, imports selector/time/stat, writes
stdout, or creates transport evidence.

Launcher replacement import list, exact order and aliases:

```python
import builtins as _builtins
import errno as _errno
import fcntl as _fcntl
import hashlib as _hashlib
import json as _json
import os as _os
from pathlib import Path as _Path
import sys as _sys
```

Bootstrap replacement import list, exact order and aliases:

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

These lists supersede G11AT/G11AV/G11AX/G11AZ import authority for their
respective components. Static AST checks require exact module/name/order/alias,
top-level placement, underscore binding, and no other `Import`/`ImportFrom`.
Relative/star/function-local/dynamic imports, `importlib`, undeclared module
lookup, and alias substitution are forbidden. Each component retains one exact
public entry in one-item `__all__`; all support names are underscore-prefixed.

The launcher local package has exact schema
`phase-17g11-v2-launcher-local-package-v1`, version 1, and key order:

```text
schema
schema_version
launcher_envelope
canonical_envelope_bytes
terminal_attestation
```

`launcher_envelope` is exact validated dict E. `canonical_envelope_bytes` is
exact built-in bytes B, length at most 4,194,304, whose length/SHA-256/terminal
code are bound by the T5 receipt terminal event.

`terminal_attestation` is an exact built-in dict capped at 4,096 canonical
bytes. Its schema is `phase-17g11-v2-terminal-attestation-v1`, version 1, with
exact key order and values:

```text
schema = exact literal above
schema_version = exact non-bool int 1
attempt_id = exact validated lowercase 64-hex value
wrapper_length = exact non-bool int len(B), 1 through 4,194,304
wrapper_sha256 = exact lowercase 64-hex SHA-256(B)
terminal_code = exact launcher envelope terminal code
terminal_append_completed = exact bool True
terminal_file_fsync_completed = exact bool True
terminal_chmod_completed = exact bool True
terminal_mode_fsync_completed = exact bool True
terminal_parent_fsync_completed = exact bool True
terminal_finalized = exact bool True
```

The launcher can return this package only after its fixed T0-T5 control flow has
completed. The attestation is bounded live-process evidence, not a substitute
for the operator's later independent receipt-byte validation. The package is
local only; the durable file below, not the Python return object, is the
operator handoff.

## Correction 2: runtime E-to-B validation versus source identity invariant

Bootstrap does not claim that a post-return `is` check proves which object the
launcher previously hashed, appended, or viewed. Same-object/no-copy behavior is
only a verified-source and instrumented-test invariant:

```text
source/check invariant = digest input object, memoryview.obj, local-package B,
and launcher terminal-binding input are the same object in the executed source

runtime bootstrap evidence = exact types, canonical byte equality, length,
SHA-256, terminal receipt binding, and bounded control relationships
```

After receiving the local package, bootstrap validates its exact root/type/order
and performs a fresh bounded canonical encoding of E under the closed G11AZ JSON
domain. For each ASCII `iterencode` fragment it compares each byte in order with
one memoryview over B, advances one offset, and updates an independent SHA-256.
It retains no encoded fragment beyond the bounded fragment and never constructs
a second complete JSON string or bytes object. It rejects on first mismatch,
cap+1, premature end, extra B byte, non-ASCII fragment, encoder disagreement, or
final offset unequal to `len(B)`.

Bootstrap also checks `len(B) <= 4,194,304`, its SHA-256, attempt ID, envelope
terminal code, and every exact field/relationship in `terminal_attestation`.
The receipt fd contract remains exact write-only append:

```text
O_WRONLY | O_APPEND; no bootstrap read, pread, seek, reopen, or path lookup
```

Bootstrap therefore does not attempt to read terminal receipt bytes. Package
existence and the all-True bounded attestation are accepted only because verified
launcher control flow returns after T5. Any E/B/attestation disagreement stops
before transport-evidence creation and before T6.

After process exit, the trusted operator independently opens the runtime receipt
once under its existing bounded evidence-read contract, retains only its fixed
cap plus one, validates first/terminal lines, and cross-checks attempt ID,
terminal code, wrapper length, and wrapper SHA against transport line one and
the finalized outcome when present. This later receipt read does not alter,
weaken, or retrofit the launch-time write-only receipt-fd contract.

Independent source instrumentation, not runtime prose, must prove the launcher's
one-B-object/no-copy control flow. Runtime findings never upgrade content
equality into historical Python object identity.

## Correction 3: durable two-line transport evidence

Exact basename:

```text
phase-17g11bl-v4-development-frozen-test-provenance-transport-evidence.jsonl
```

After E/B/receipt validation and before T6, bootstrap creates the file relative
to the retained evidence-parent dirfd with exactly:

```text
O_WRONLY | O_APPEND | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC
mode 0600
```

It requires a new regular file, link count 1, exact owner, exact mode 0600, and
offset zero. Existing path, symlink, wrong type/mode/owner/link count, create
failure, or parent identity failure stops; the fixed attempt is not retried.

Transport mode states are exact:

```text
0600 = create-only, partial first line, durable envelope-only, partial outcome,
       complete outcome whose finalization chain is incomplete
0400 = complete valid outcome line and every outcome finalization step completed
all other modes = contract mismatch
```

The operator admits both 0600 and 0400 only under the byte/state relationships
above. It never treats 0600 as finalized, and it rejects 0400 unless both lines
are complete, exact, and independently receipt-bound.

### First line: durable envelope before T6

The first line is exactly B followed by one LF. Its maximum is 4,194,305 bytes
including LF. Bootstrap writes a memoryview of B and the fixed LF separately,
with complete-write/EINTR/zero-progress rules, then performs:

```text
file fsync
evidence-parent directory fsync
```

T6 is forbidden until both fsync calls return success. Failure before create
leaves no transport path. Create/partial-write/fsync/parent-fsync failure leaves
the exact negative bytes/path state and forbids T6; bootstrap never truncates,
repairs, recreates, or retries it.

### T6: bootstrap-owned bounded stdout

Only after durable first-line parent fsync does bootstrap run the inherited
T6 fd-1 FIFO/nonblocking PollSelector state machine with exact
`monotonic_ns() + 5_000_000_000`, upward nanosecond-to-millisecond wait,
bounded writes, known zero/partial outcomes, progress-derived unknown zero/
partial/complete, and primary-versus-cleanup precedence. Launcher no longer
participates in T6.

### Second line: bounded sanitized outcome

After T6, bootstrap appends one canonical outcome line capped at 4,096 bytes
including LF. Exact schema is
`phase-17g11-v2-transport-outcome-v1`, version 1. Key order:

```text
schema
schema_version
attempt_id
wrapper_length
wrapper_sha256
stdout_token
stdout_bytes_written
stdout_expected_length
stdout_progress_category
secondary_cleanup_errors
```

Exact types/ranges:

- root exact built-in dict with exactly the ordered keys;
- schema exact built-in str literal above;
- schema version exact non-bool int 1;
- attempt ID exact lowercase 64-hex built-in str equal to E/receipt;
- wrapper length exact non-bool int 1 through 4,194,304 equal to `len(B)`;
- wrapper SHA exact lowercase 64-hex built-in str equal to SHA-256(B);
- stdout token one exact inherited known/unknown/delivered token;
- expected length exact non-bool int `len(B) + 1`;
- bytes written exact non-bool int zero through expected length;
- progress exact `zero`, `partial`, or `complete` derived from the lengths;
- secondary errors exact built-in list, at most three distinct frozen cleanup
  strings in cleanup execution order.

The closed recursive JSON validator, pre-size walk, and bounded streaming
`iterencode` path apply. No complete outcome string/bytes/line copy is created.
After complete append bootstrap performs:

```text
file fsync
fchmod 0400
file fsync
evidence-parent directory fsync
```

Only completion of all four steps plus successful close/process return attests
the outcome as finalized. Partial outcome, outcome fsync failure, chmod failure,
mode fsync failure, parent fsync failure, or close/final return failure retains
the already durable first envelope line but does not claim a valid outcome.
No failure rewrites line one or fabricates token/progress.

Exact total transport-file cap is:

```text
4,194,305 + 4,096 = 4,198,401 bytes
```

## Correction 4: one bounded external read and total evidence matrix

After bootstrap exits, the trusted operator opens the transport path once with
`O_RDONLY | O_NOFOLLOW | O_CLOEXEC`, verifies regular file/link/owner/exact
allowed mode set/size,
and performs one logical bounded read stream. Multiple short `os.read` syscalls
belong to that one read; reopen is forbidden. The reader retains at most
4,198,402 bytes and rejects immediately at cap+1.

It splits only on LF. For a complete first line, it parses exact E, independently
stream-canonicalizes E, and compares byte-for-byte with the first-line B while
rechecking wrapper length/SHA/terminal receipt binding. It creates no second
complete B. A partial/invalid/oversized first line or receipt mismatch makes
E/W/P all None. A valid first line makes E and its exact nested W/P visible even
when line two is absent, partial, invalid, or not durably finalized.

The complete observable matrix is:

| transport observation | exact G11BM evidence variant | E | W/P | token/progress |
| --- | --- | --- | --- | --- |
| path absent after claim | `transport_evidence_absent` | None | None/None | unknown |
| safe-size file but wrong type/owner/link or mode outside 0600/0400 | `transport_evidence_contract_mismatch` | None | None/None | unknown |
| first line absent or partial | `transport_envelope_incomplete` | None | None/None | unknown |
| first line parses/encodes invalid | `transport_envelope_invalid` | None | None/None | unknown |
| first line disagrees with receipt length/hash/code/attempt | `transport_envelope_receipt_mismatch` | None | None/None | unknown |
| valid first line, no second-line bytes | `transport_envelope_only_outcome_absent` | exact | exact from E | unknown |
| valid first line, partial second line | `transport_envelope_only_outcome_partial` | exact | exact from E | unknown |
| valid first line, complete but invalid/extra second data | `transport_envelope_only_outcome_invalid` | exact | exact from E | unknown |
| valid first line under 0600, with any absent/partial/complete but unfinalized outcome state | matching envelope-only variant, including `transport_envelope_only_outcome_finalization_unknown` | exact | exact from E | unknown |
| valid finalized outcome with known T6 failure | corresponding exact inherited `wrapper_ready_stdout_*` failure variant | exact | exact from E | exact line-two values |
| valid finalized outcome with unknown zero/partial/complete | corresponding `wrapper_ready_stdout_unknown_*` variant | exact | exact from E | exact line-two values |
| finalized `stdout_delivered`, external stdout absent | `wrapper_ready_stdout_missing` | exact | exact from E | complete |
| finalized `stdout_delivered`, bounded stdout mismatch | `wrapper_ready_stdout_digest_mismatch` | exact | exact from E | complete |
| finalized delivered/exact stdout, launcher failed | `wrapper_ready_launcher_failed` | exact | exact if retained by E | complete |
| finalized delivered/exact stdout, worker failed | `wrapper_ready_worker_execution_failed` | exact | W exact, P per worker row | complete |
| finalized delivered/exact stdout, pure semantic failed | `wrapper_ready_pure_semantic_failed` | exact | W/P exact | complete |
| finalized delivered/exact stdout, pure passed | `wrapper_ready_pure_passed` | exact | W/P exact | complete |

For envelope-only rows, mode must be 0600. Raw second-line negative bytes remain preserved but no
public token/progress is inferred. A complete-looking second line is usable only
with exact schema/content, mode 0400, successful bootstrap completion observation,
and finalization chain. Receipt bytes alone never reconstruct E.

## Correction 5: G11BL admitted path sets and lost-status recovery

G11BL exists only if the exclusive claim exists. Exact admitted path sets are:

```text
{ claim }
{ claim, receipt }
{ claim, transport }
{ claim, receipt, transport }
```

where exact basenames are:

```text
phase-17g11bl-v4-development-frozen-test-provenance-attempt.claim
phase-17g11bl-v4-development-frozen-test-provenance-extraction-receipt.jsonl
phase-17g11bl-v4-development-frozen-test-provenance-transport-evidence.jsonl
```

Transport may be absent, create-only, partial first line, envelope-only, partial
outcome, or finalized. Any such bounded immutable negative state is preserved;
operator never repairs it. Receipt/transport without claim, duplicate/alternate
basename, unexpected mode/path, or any other combination is
`attempt_evidence_mismatch`.

The controlled bootstrap writer is mechanically capped and can never create a
file over 4,198,401 bytes. If the external operator observes an over-cap or
otherwise unsafe transport contract before content read, it must not open/read,
hash, Git-add, or stage that transport file. When and only when the exclusive
claim exists and every other path is safe, the operator may preserve claim and
an optional safe receipt in G11BL, leaving exactly the fixed unsafe transport
basename as the sole permitted untracked path. G11BM then uses exact variant:

```text
attempt_evidence_mismatch_unsafe_transport
```

Its exact content-free observation contains only built-in booleans
`exists`, `regular_file`, `allowed_mode`, and `over_cap`; it records no content,
digest, blob, exact size, private path, inode, owner ID, or timestamps. The
unsafe file is explicitly **not** preserved by G11BL. This special branch permits
the fixed unsafe basename as the only residual untracked path while staging and
committing the one G11BM document; tracked/staged unsafe transport, absent claim,
or any second dirty/untracked path stops with no G11BM commit.

The commit never uses `--allow-empty`. First commit and lost-status recovery
retain G11AX's exact rules, extended to the chosen admitted set: exact G11BK
parent, unique direct child, exact path set, exact Git blobs of pre-observed
immutable bytes, exact worktree bytes/modes, no other dirty/staged/untracked
path except the one explicitly authorized unsafe-transport branch above, and no
second commit if the first already succeeded. Lost-status verification on that
branch proves the unsafe basename was not staged and is absent from G11BL. Any
failed check stops without rerunning the fixed process.

If claim is absent, G11BL is absent and G11BM follows the no-claim branch. If
claim exists, every bounded available receipt/transport negative artifact is
included in the one G11BL evidence commit before the one-path G11BM record.

## Correction 6: retained protocol and crash-point tests

G11AZ's passing corrections remain normative: progress-derived unknown T6
outcomes, honest source read/hash/compile/exec/cleanup states, root attempt-ID
visibility, the post-pure-validation worker internal row, the closed recursive
JSON domain, and the 65,536-byte terminal receipt-line cap. Launcher worker-
contract validation explicitly accepts the one internal worker failure row that
retains a fully validated pure result.

Independent tests must add cross-process crash points:

- before transport create and at O_EXCL create;
- partial first-line B, first-line LF, file fsync, and parent fsync;
- immediately before T6, every T6 known/unknown/cleanup outcome, and after T6;
- partial outcome line, outcome fsync, chmod, mode fsync, parent fsync, close,
  and bootstrap exit;
- one-read cap/cap+1, first-line parse/canonical/receipt mismatch, absent/partial/
  invalid/finalization-unknown outcome, and all finalized G11BM rows;
- all four G11BL admitted sets, anomalous no-claim combinations, first commit,
  lost command status, and exact direct-child reuse.

The suite must demonstrate no stdout hang beyond the five-second deadline, no
loss of a durably completed first line, no inference of an unfinalized outcome,
no second full B allocation, no evidence repair, and no rerun at any crash point.
Production encoders/constants/validators/helpers are forbidden as expected
oracles; invented-only data is used.

## Topology and endpoint ownership

Exact immediate topology:

```text
G11BA fail-closed independent check
  -> G11BB durable-transport-evidence correction
  -> G11BC independent durable-transport correction check
  -> G11BD correction anchor, only if G11BC passes
  -> G11BE worker implementation, only after committed G11BD
```

G11BK remains exclusively preflight-anchor/template owner, G11BL optional
claim/receipt/transport evidence owner, and G11BM runtime result/failure record
owner. This correction does not guess intervening phase tokens after G11BE.

Bootstrap is now an independent executable component owner, not launcher glue
or an implicit part of preflight. Before G11BK can be authorized, worker,
launcher, and bootstrap must each separately complete implementation,
independent check, implementation anchor, source/test freeze, and freeze
independent check. Bootstrap's tests must own E/B/attestation validation,
transport creation/finalization, T6, and crash recovery. This correction does
not allocate phase tokens for those later component stages; later planning must
assign them explicitly without moving G11BK/G11BL/G11BM endpoint ownership.

## Privacy, access, rollback, limitations, and next gate

The transport file contains only the already sanitized launcher envelope and
the sanitized fixed-field outcome. It contains no private fd, device, inode,
flags, offset, absolute path, repository config, raw eligible content, prompt,
URL, secret, search evidence, chat identifier, or unbounded stdout. Runtime path
tokens are fixed public basenames; private dirfds/absolute paths are never
projected. Mode 0600 protects in-progress evidence and finalized mode 0400 makes
the intended immutable state visible; same-uid hostility remains outside the
declared trust model.

This correction does not execute the cross-process oracle, establish eligible
literal provenance, or prove historical Python object identity at runtime.
Verified source plus instrumented independent tests own the no-copy claim.

While uncommitted, rollback is deletion of this one G11BB document. Its exact
commit is unavailable until a later authorized documentation commit and is not
prewritten. G11AZ/G11BA remain committed failed evidence.

Observed G11BB documentation accounting:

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
authorized after a G11BB documentation commit = independent G11BC correction check only
G11BB passing decision = not claimed
G11BD correction anchor = unauthorized pending passing G11BC
G11BE worker implementation = unauthorized
launcher/bootstrap implementation and G11BK/G11BL/G11BM runtime work = unauthorized
eligible fixed metadata/content access = unauthorized
```

No implementation may run T6 in launcher, treat local `is` as historical proof,
skip E-to-B streaming comparison, perform T6 before durable line one, fabricate
an unfinalized outcome, reopen/re-read transport evidence, or omit bounded
negative transport bytes from the authorized evidence workflow.

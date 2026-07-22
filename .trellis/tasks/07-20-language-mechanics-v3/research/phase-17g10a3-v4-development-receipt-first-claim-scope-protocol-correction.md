# Phase-17G10A3 V4 development receipt-first claim-scope protocol correction

## Correction decision

This standalone correction resolves the claim-scope conflict exposed by committed Phase-17G10A1 and audited by
Phase-17G10A2. For the current V4 development lineage, the original absolute sentence
“fixed input第一次读取只能发生在durable receipt后” can no longer support a session-global or first-ever shell claim.
G10A1 supplied both fixed input paths to a worktree diff, and the resulting worktree content open/hash state is
permanently `unknown, not proven zero`.

The current manifest/development identities remain valid. The selected correction is transaction-local:

```text
first authorized publisher-controlled worktree content open/read/hash
occurs only after durable attempt_started
```

This is the only receipt-first “first” claim authorized for the current lineage. It refers to publisher-controlled
operations inside the unique publication transaction, not earlier shell, Git, authoring-session or external process
activity.

This correction does not edit the original Phase-17G protocol. It normatively supersedes the absolute claim only for
the current lineage after this correction, its independent check and a separate documentation anchor are committed.

## Committed triggering evidence

```text
Phase-17G10A1 commit prefix = a4ccc70...
Phase-17G10A2 commit prefix = 6c6d222...

G10A1 fixed input paths supplied to worktree diff = 2
G10A1 fixed content displayed/decoded = 0 / 0
G10A1 fixed worktree content open/hash = unknown, not proven zero
G10A1 publisher calls = 0
G10A1 durable receipt = absent

G10A2 identity-mismatch finding = false
G10A2 new data/version required by chosen decision = false
G10A2 session-global first-read claim = permanently unavailable
G10A2 publisher-transaction-local receipt-first claim = still attainable
```

The commit prefixes above are the externally supplied committed identities for this doc-only correction phase. This
record does not run additional Git identity commands or guess omitted suffixes.

## Retained current identities

The correction preserves every current data and frozen-source identity:

```text
manifest bytes = 10993
manifest SHA-256 = b12c407ac47d2512e2f86ee6f73a420a2ee8575e6305792b2acc1e9ad41820b0
manifest Git blob = 1be727c00487806727c1ff198ea3e2ab4a7a033b

development bytes = 701773
development SHA-256 = 5eb9ed619fd5e185833c6b5630b1be14f6447997c96dac5beaae0045645791b6
development Git blob = 369a36dd0f36bc66d674355e3e043aff4ad10bb4

evaluator source-freeze commit = 8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd
evaluator frozen source Git blob = c07c885bf35108e8ac3df1bd734a511f3d049cc3
publisher source-freeze commit = 328a29ed55ed53d7f61b8234a4c6955b5a1520f7
publisher frozen source Git blob = 99bc5312cfd22708f5ee57fe76eac182ea5114dd
```

No identity mismatch, mutation, decoding exposure or publisher transaction occurred in G10A1/G10A2. This correction
does not create, copy, rename, rehash, inspect or version new fixed inputs.

## Normative receipt-first scope

The current lineage separates three evidence surfaces:

### 1. Preflight metadata surface

Before durable `attempt_started`, fixed inputs may be bound only through committed metadata:

```text
HEAD tree object identity
raw Git-index projection through the exact index owner
literal Git object ID
literal object type
literal object size
previously committed literal SHA-256 identity
```

Preflight must not apply any of these worktree operations to fixed inputs:

```text
worktree diff
worktree stat or lstat
worktree open
worktree read
worktree hash
worktree decode
```

The SHA-256 values remain committed protocol literals; preflight does not recompute them from worktree or Git object
content.

### 2. Source/protocol verification surface

Current source, focused tests, canonical/index owners, protocol/freeze/check records, G10/G10B documents and task
context may use explicitly scoped staged/unstaged drift checks. Fixed input paths must not share that path tuple.

```text
SOURCE_PROTOCOL_PATHS -> scoped tree/index + staged/unstaged drift
FIXED_INPUT_PATHS -> tree/index/object ID/type/size metadata only
```

### 3. Publisher transaction surface

After `attempt_started` has been durably created, appended, fsynced, read back and parent-fsynced, the unique publisher
transaction may perform its first authorized publisher-controlled fixed worktree content operations.

```text
publisher-controlled manifest open/read/decode = 1 / 1 / 1
publisher-controlled development open/read/decode = 1 / 1 / 1
evaluator wrapper calls = 1
internal core evaluations = 2
```

Those counts are cumulative transaction-local receipt fields. They do not count or attest shell, Git, editor, backup,
authoring-session, external process or earlier failed verification activity.

## Stable output-absence boundary

Before publisher invocation, receipt/mechanics/failure targets may be checked only by opening the already-known parent
directory safely and querying the three exact output basenames through a stable directory descriptor:

```text
parent lstat -> open O_DIRECTORY|O_NOFOLLOW -> fstat device/inode equality
receipt target absent through stable dirfd
mechanics result target absent through stable dirfd
failure target absent through stable dirfd
```

This does not authorize listing the directory, opening either fixed input, checking selection/final paths or deriving a
future path.

## Allowed claims

After a corrected committed G10 preflight and one completed publisher transaction, evidence may state only:

```text
the current literal manifest/development identities remained the admitted committed inputs
the corrected preflight interval used only HEAD tree/raw index/object metadata for fixed inputs
the first authorized publisher-controlled worktree content open/read/hash followed durable attempt_started
the publisher transaction performed one manifest open/read/decode
the publisher transaction performed one development open/read/decode
the publisher made one evaluator wrapper call and the wrapper made two in-memory core evaluations
the receipt/result/failure evidence reflects transaction-local operations only
G10A1 fixed worktree open/hash remains unknown and excluded from zero/first claims
```

If independently verified, a later record may additionally say the corrected post-anchor/preflight interval added zero
fixed worktree diff/stat/open/read/hash operations before publisher invocation. That is an interval-bounded claim, not a
session-global one.

## Forbidden claims

The following wording is permanently forbidden for the current V4 development lineage:

```text
fixed input first-ever content read occurred after receipt
the entire shell/session/program never opened or hashed the fixed inputs before receipt
G10A1 fixed worktree open/hash was zero
the receipt proves external shell or Git exact-once access
receipt operation counts include shell, Git or authoring activity
the current lineage retains an unqualified session-global first-read guarantee
the combined fixed-input/source worktree diff was valid preflight evidence
```

Avoiding the words “first-ever” while implying the same session-global proposition is also forbidden. Every “first”
must carry the qualifier `authorized publisher-controlled` or `publisher transaction-local`.

## Publisher receipt-count interpretation

Phase-17G receipt fields remain unchanged:

```text
manifest_open_calls
manifest_read_calls
manifest_decode_calls
development_open_calls
development_read_calls
development_decode_calls
evaluator_wrapper_calls
internal_core_evaluations
```

Their normative subject is the publisher transaction. A success receipt may report the six input operations as
`1/1/1 + 1/1/1`, wrapper as `1` and internal core as `2` only when the publisher's own control flow performed exactly
those operations after durable `attempt_started`.

The receipt cannot retroactively classify G10A1, prove earlier shell behavior or convert unknown observability into
zero. Publisher-local exact-once remains an auditable lifecycle property; external/session-global exact-once is retired.

## Required disclosure in G10, G11 and G14

### Phase-17G10 preflight

G10 and its independent check must state:

```text
G10A1 fixed worktree open/hash = unknown, not proven zero
G10A1 combined worktree-diff evidence = withdrawn
session-global / first-ever read-after-receipt claim = unavailable
fixed input preflight binding = HEAD tree/raw index/object ID/type/size metadata only
corrected interval fixed worktree diff/stat/open/read/hash before publisher = exact observed count
publisher execution remains unauthorized until committed preflight/check
```

### Phase-17G11 publication result or retained failure

G11 must state:

```text
receipt counters cover publisher transaction operations only
durable attempt_started precedes first authorized publisher-controlled content operation
manifest/development publisher-local open/read/decode observed counts
wrapper/core observed counts
G10A1 unknown remains outside receipt counters and outside zero/first claims
publisher source is spent after the unique invocation and cannot retry
```

### Phase-17G14 lifecycle completion audit

G14 must retain:

```text
G10A1 failed interval and unknown worktree open/hash
the transaction-local claim-scope correction and its check/anchor
the exact corrected preflight interval boundary
publisher-local receipt-first/count conclusions
explicit retirement of session-global and first-ever claims
selection/final continued sealing unless all independent advancement gates pass
```

None of G10/G11/G14 may shorten the disclosure to “receipt-first passed” without the transaction-local qualifier.

## Selection/final and scientific-claim boundary

```text
selection paths/identities/reads = sealed and unauthorized
final paths/identities/reads = sealed and unauthorized
tracked-selection protocol = unauthorized before successful G14 completion
development identity retirement caused by G10A1 = false
mechanics/gate outcome claims before fixed result = unauthorized
```

This correction does not weaken future-zero capability, grant selection/final access or permit development evidence to
authorize a later role directly.

## Non-changes

```text
source changes = 0
focused-test changes = 0
fixed-data changes = 0
schema/domain/binding changes = 0
metric/statistic/bootstrap changes = 0
A0-A6 or 24-gate changes = 0
receipt/failure key or count-map changes = 0
publisher CLI/API changes = 0
evaluator/publisher frozen identities changes = 0
```

This is a protocol claim-scope correction only. It does not reinterpret a source branch or silently modify executable
behavior.

## Recovery sequence and gate

The required recovery sequence is:

1. commit G10A1 and G10A2 as retained failure/impact evidence;
2. commit this standalone G10A3 claim-scope correction;
3. create and commit a separate independent correction check;
4. create and commit a separate documentation anchor that does not prewrite its own commit/blob;
5. only after that anchor, draft the corrected split-allowlist Phase-17G10 preflight;
6. independently check and commit G10 before any publisher invocation;
7. invoke the exact publisher command at most once;
8. carry this correction and G10A1 unknown into G11 and G14.

This correction does not itself authorize G10 drafting, publisher invocation, fixed input content access or any output
creation. The next authorized phase after its commit is the independent correction check only.

## Alternative if first-ever is mandatory

If the research program insists that a version prove session-global first-ever content access after receipt, the
current identities cannot satisfy that stronger claim because G10A1 zero access cannot be recovered retrospectively.
That alternative requires a genuinely new versioned manifest/development lineage and a new protocol before any access.
Copying, renaming or rehashing the same bytes is insufficient.

This correction explicitly does not choose that alternative. It preserves the current identities and selects the
transaction-local claim.

## Privacy, observability and authorization

```text
fixed manifest/development accesses in G10A3 phase = 0 / 0
spent publisher/historical reader accesses in G10A3 phase = 0 / 0
publisher imports/calls = 0 / 0
receipt/result/failure writes = 0 / 0 / 0
selection/final operations = 0 / 0
source/test/context/spec changes = 0 / 0 / 0 / 0
```

This document contains only aggregate identities, claim topology and retained unknown observability. It contains no
fixed input content, fixture leaves, chat, private identifiers, prompts, URLs, secrets, search evidence or model output.

## Named documentation checks and next gate

This doc-only phase permits only whitespace, Markdown fence-parity and status checks over the exact G10A3 document.
Do not run Git worktree verification, fixed metadata/content commands, import, pytest, publisher, context validation or
source/test/spec edits.

```text
claim-scope correction = specified
current identities retained = true
session-global first-read claim retained = false
publisher transaction-local receipt-first claim retained = true
next authorized phase after G10A3 commit = independent correction check only
G10 drafting before correction check + anchor = unauthorized
fixed development execution = unauthorized
```

Named results:

```text
untracked G10A3 whitespace diagnostics = empty, pass
Markdown fence parity = 38 fences, even, pass
status inspection = pass
fixed/spent/source-directory accesses after document creation = 0
source/test/context/spec changes = 0 / 0 / 0 / 0
Git worktree/fixed/import/pytest/publisher/Trellis validation = not run, as required
```

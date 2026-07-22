# Phase-17G11AY V4 development frozen-test provenance bounded-output correction independent check

## Independent-check decision

Committed Phase-17G11AX fails this independent bounded-output correction check.
It closes the primary G11AW findings in several important respects:

- a public 4 MiB canonical launcher-envelope cap is fixed;
- an exact ASCII size walk and bounded `JSONEncoder.iterencode` sink are defined;
- bootstrap/private/public attestation caps are separated;
- the sanitized receipt projection has exact schema/version/types;
- all nine worker terminal families receive explicit rows/subrows;
- expected launcher envelope-size/encoder failures use bounded replacement
  envelopes;
- T6 uses a nonblocking `PollSelector`, an absolute deadline, partial-progress
  tokens, cleanup precedence, and bounded external capture;
- G11BK/G11BL/G11BM ownership, sandbox HEAD LF, and lost-status evidence commit
  recovery are corrected.

The protocol is still not implementable as written. G11AX uses `selectors`,
`time`, and `stat` in T6 without changing the previously exact launcher import
allowlist. More importantly, on any T6 failure the launcher raises a one-token
`RuntimeError` and does not return its validated envelope, while every G11BM T6
failure row requires that exact envelope and its nested worker/pure result. The
receipt contains only digest/length/codes/counts and cannot reconstruct the
missing object. Several internal state and JSON-domain rows also remain
under-specified.

```text
G11AX independent decision = fail closed
G11AZ correction-anchor authorization = false
worker/launcher implementation authority = false
fixed metadata/content authority = false
bootstrap/claim/receipt authority = false
```

G11AX remains committed bounded-output correction evidence. A new standalone
pre-content correction and independent check are required before any anchor.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11AX completely closes G11AW with
one exact size-walk/encoder contract, bounded intermediate and stdout behavior,
total terminal/evidence mapping, and unambiguous phase ownership
```

Hypothesis:

```text
G11AX may authorize only a G11AZ correction anchor if every canonical size,
encoder fragment, attestation, worker row, launcher replacement, T0-T6 outcome,
G11BM variant, evidence parent, sandbox byte, and lost-status transition has one
reachable and independently testable representation
```

Scope was limited to committed G11AT, G11AV, G11AW, G11AX, and exact Git
documentation identities. No eligible fixed blob content or new metadata was
queried. No other source/test, fixture, artifact, fixed input, context/spec,
spent role, or runtime evidence was accessed.

No owner, launcher, bootstrap, publisher, evaluator, pytest, compile, coverage,
or other executable was run.

## Exact committed identity and ownership

```text
G11AW fail-closed check commit =
  324ecf3a9a7fc8f47a1a71211ca8e495e284c920
G11AW document Git blob =
  d7f2ef7bc8a3a30d5b26bcfca0f3aff4ef7ca71e

G11AX bounded-output correction commit =
  bd6ff11031361e7ec6b94185b26d0ca49b14bd91
G11AX parent =
  324ecf3a9a7fc8f47a1a71211ca8e495e284c920
G11AX document Git blob =
  9f4cfe7b13c1eb787556e09d52372f3d0d358f4a
G11AX changed paths = exactly one added G11AX research document
```

G11AX is the direct one-path successor correction, not an anchor. It correctly
renames G11AY as the independent check and reserves G11AZ as the possible later
anchor. Commit and phase isolation pass.

## Canonical exact-size walk and encoder audit

The size walk correctly counts JSON punctuation, escapes, ASCII/BMP/non-BMP
strings, exact booleans/null, bounded integers, and finite float repr tokens
under `ensure_ascii=True`. Surrogates are rejected. Saturation at cap+1 avoids
unbounded accumulation, and the pre-walk prevents an admitted string fragment
from exceeding the total envelope cap before `iterencode` creates it.

The bounded sink retains at most cap+1 bytes, compares the streamed result with
the precomputed size, and rejects non-ASCII or encoder disagreement. The integer
bit-length and decimal-token guards keep integer conversion beneath the fixed
token limit. Required max-1/max/max+1 and Unicode-expansion tests are independent
from production encoding.

This direction passes, subject to one missing domain declaration: the size-walk
table handles exact dict/list/scalars, but G11AX never gives one closed list of
all recursively admitted container types. Python's JSON encoder also accepts
tuples, while the walk does not define tuple punctuation/traversal. Sets and
other exact built-ins must be rejected before encoding.

Required correction must state that the canonical JSON domain is exactly:

```text
dict with exact str keys
list
str
non-bool int
finite float
bool
None
```

or explicitly add any other admitted type to both walk and encoder equivalence.
It must not rely on an unspecified prior validator from a failed document.

## Intermediate-object and attestation cap audit

The 4 MiB envelope cap, smaller bootstrap/private/public caps, first-event line
cap, per-string bound, aggregate-node bound, bounded integer token, cap+1 sink,
and N+1 external capture substantially close G11AW's memory finding.

The replacement envelope is fixed-field and independently proven below the cap.
If the same encoder cannot encode it, the protocol produces no false terminal.
This is fail-closed.

The next correction should state an exact maximum for the terminal receipt event
line and confirm that no full candidate JSON string/bytes copy is created before
T0. The current terminal event is fixed-field and therefore inherently bounded,
so this is not by itself the decisive failure.

## Public receipt projection audit

The public receipt projection is now self-contained:

```text
schema = phase-17g11-v2-public-receipt-projection-v1
schema_version = exact non-bool int 1
exact six-key order
attempt/hash/length/parent-fsync exact types and ranges
private fd/device/inode/flag/mode/offset fields omitted
```

It is capped at 4,096 canonical bytes and must equal the validated private
attestation/first-event evidence. This correction passes.

## Nine-code worker mapping audit

G11AX gives exact status, failed stage, count tuple, identity visibility, and
pure-result visibility for eight normal terminal families plus internal
subrows. Evaluator/publisher request versus successful-read timing is coherent,
and a valid pure semantic failure remains a completed worker execution with a
retained validated pure result.

One internal interval is absent: after the pure result has fully validated but
before the worker result has been completely constructed/returned. An unexpected
exception in that interval is neither the stated pre-validation internal subrow
nor a valid completed return. The protocol must choose whether the validated
pure result remains visible and fix the exact internal row.

The exact root `attempt_id` value/visibility should likewise be frozen per row;
the current visibility tokens enumerate maps but omit this scalar root field.

## Material finding 1: T6 imports are forbidden by the retained exact launcher allowlist

G11AX T6 explicitly requires:

```text
selectors.PollSelector
time.monotonic_ns
stat.S_ISFIFO
```

Committed G11AV retained the earlier exact launcher import allowlist, which does
not contain `selectors`, `time`, or `stat`. G11AX does not normatively supersede
or replace that allowlist.

The T6 state machine therefore cannot be implemented without violating the
protocol's static import/capability oracle. Accessing equivalent functionality
through dynamic import or arbitrary builtins would violate the same boundary.

Required correction must print one complete replacement launcher import
allowlist including every module used by source loading, hashing, encoding,
sandbox management, fd validation, selector transport, timing, and cleanup. It
must state that this list supersedes the earlier exact list and update static AST
tests accordingly.

## Material finding 2: T6 failure destroys the envelope required by G11BM

Before T6, the launcher has a validated canonical envelope `E`; T0-T5 durably
bind its length/digest and terminal code. On successful stdout delivery, the
launcher returns the envelope dict.

On any T6 failure, G11AX instead requires the launcher to raise exact built-in
`RuntimeError` with exactly one argument: the private outcome token. The outer
bootstrap catches and retains only that token. The exception does not carry
`E`, and no separate private result holder or durable full-envelope file exists.

The receipt terminal event contains only envelope digest/length and selected
codes/counts. It cannot reconstruct identity maps, the worker result, or the
pure result.

Nevertheless every G11BM T6 failure row requires:

```text
terminal envelope = E
worker visibility = W(E)
pure visibility = P(E)
```

For zero-progress and partial-progress failures, stdout does not contain a full
envelope either. The exact evidence required by the table is therefore
unreachable.

Required correction must choose one mechanism:

1. launcher returns an exact bounded private transport result containing both
   validated envelope and T6 token to the trusted bootstrap, never to stdout;
2. bootstrap injects a private one-assignment bounded holder that the launcher
   fills before T0 and that survives a T6 exception;
3. or G11BM T6-failure rows set envelope/worker/pure visibility to None and rely
   only on the durable receipt digest/codes/counts.

An exception with only one token cannot simultaneously preserve `E`.

## Material finding 3: unknown T6 exception has dishonest progress mapping

G11AX says an unknown exception/type/token becomes `stdout_write_failed`.
The G11BM matrix assigns that token progress `ZERO`.

An unknown exception may occur after one or more successful partial writes or
during cleanup after complete delivery. Without an exact recognized token, the
outer bootstrap does not know the launcher's private progress counter. Mapping
every unknown to ZERO can understate emitted bytes and contradict external
capture.

Required correction must either catch every T6 operation inside the launcher
and convert it to a state-derived exact token before crossing the API boundary,
or introduce `stdout_unknown_failure` with progress exact `unknown` and no zero/
partial/complete claim. Unknown must never be normalized to zero.

## Material finding 4: launcher state tokens omit source-read failure intervals

Launcher source counters change immediately before each operation, but the
compact L-state table jumps from:

```text
L1 sandbox created
L2 pure source read and hash both 1
L3 worker source read and hash both 1
```

A pure-source open/read failure occurs after `pure_source_read` becomes 1 but
before `pure_source_hash` becomes 1. A worker-source read failure has the
analogous state. Neither state exists in L0-L7, while the terminal rows assign
all pure/worker source identity failures to L2/L3 with both hash counts already
one.

This overstates a hash operation that was not attempted and leaves the launcher
mapping non-total.

Required correction must add separate read-attempt and hash-attempt states for
pure and worker source, then map open, short read, read error, size/type error,
and hash mismatch without inventing later counts.

## Launcher replacement envelope and T0-T5 audit

Expected public-projection, envelope-size, and encoder-contract failures are
converted to fixed-field bounded replacement envelopes. Worker results are
dropped where the candidate cannot be safely encoded. If replacement encoding
fails, no terminal is claimed. This is coherent.

T0-T5 counts remain zero inside the pre-T0 immutable envelope and are owned by
outer G11BM runtime evidence. Expected failure envelopes receive their own
durable terminal codes; append/finalization failure does not fabricate one.

Subject to the missing launcher states above, this portion passes.

## T6 fd, deadline, partial-write, and cleanup audit

The absolute nanosecond deadline, FIFO-only fd validation, nonblocking mode,
PollSelector waits, partial-write continuation, EINTR/EAGAIN/EPIPE handling,
zero-progress rejection, cleanup attempts, and primary/secondary precedence are
mechanically specific. The payload is capped at envelope cap plus LF and the
launcher never closes fd 1.

The transport no longer blocks indefinitely under its declared non-hostile
kernel assumption. The decisive failures are the missing imports and lost
envelope/progress evidence, not the basic poll/write loop.

## G11BM evidence selection audit

Selection precedence correctly gives a private T6 token priority over semantic
outcomes, admits semantic selection only after `stdout_delivered` and exact
external byte/digest match, and bounds mismatch capture at N+1. Cleanup failures
after complete delivery remain higher priority than captured bytes.

The table is not realizable for T6 failure until Material finding 2 is corrected.
Before-launcher and T0-T5 variants otherwise remain fail-closed and do not infer
T5 from terminal-looking bytes.

## Phase ownership, HEAD LF, and G11BL idempotence audit

G11AX explicitly voids the ambiguous `G11BK/G11BM research-record` phrase:

- G11BK owns only the preflight anchor/template;
- G11BL owns only optional claim/receipt evidence;
- G11BM owns runtime result/failure schemas and variants.

It also correctly reassigns G11AX as correction, G11AY as independent check,
G11AZ as possible anchor, and G11BA as the first possible worker implementation.
No phase-token collision was found in the immediate topology.

Sandbox HEAD is unambiguously ASCII content plus one `0x0A`, not literal
backslash-`n`. G11BL lost-status recovery rejects allow-empty, verifies exact
parent/path/blob/mode/worktree state, and reuses a verified existing child rather
than issuing a second commit. These corrections pass.

## Independent-test audit

G11AX requires independent literal encoders/sizes, all cap boundaries, walker/
encoder disagreement, worker/launcher rows, T0-T6 failures, real sandbox Git,
and lost-status evidence branches. Production encoders/constants/validators/
helpers remain forbidden as expected oracles.

The test matrix must be extended for the new launcher import allowlist, missing
source-read states, post-pure-validation worker internal row, T6 envelope handoff,
and unknown-progress outcome.

## Required correction set

A passing successor must at minimum:

1. replace the exact launcher import allowlist with one that admits
   `selectors`, `time`, `stat`, and every other actually used module;
2. preserve the validated launcher envelope across every T6 failure or remove
   impossible E/W(E)/P(E) claims from those G11BM rows;
3. map unknown T6 exceptions to state-derived progress or exact unknown, never
   unconditional ZERO;
4. add pure/worker source read-before-hash launcher states and exact terminal
   rows;
5. add the worker internal row after full pure-result validation/before return;
6. freeze attempt-id visibility for every worker terminal;
7. state the exact recursive JSON container domain and reject unsupported tuple/
   set/custom containers before size walking;
8. freeze a terminal receipt-event line cap and bounded encoder path;
9. extend independent tests for every correction above.

These are pre-content protocol corrections. G11BA implementation cannot choose
among them later.

## Checks, decision, and named results

Allowed documentation/Git checks establish:

```text
G11AX commit/parent/blob/one-path ownership = pass
G11AW -> G11AX direct ancestry = pass
canonical ASCII size walk = pass directionally
JSONEncoder equivalence = fail, container domain not fully closed
launcher envelope total cap and bounded sink = pass
attestation/public projection caps = pass
public receipt schema/privacy = pass
nine-code worker mapping = fail, one internal interval/attempt visibility missing
launcher replacement envelope = pass directionally
T0-T5 receipt mapping = pass directionally
T6 nonblocking/deadline/partial/EPIPE mechanics = pass directionally
T6 launcher import authority = fail
T6 failure envelope retention = fail, impossible evidence row
unknown T6 progress honesty = fail
launcher source read/hash count mapping = fail
G11BM selection precedence = pass logically, unreachable for T6 failure rows
G11BK/G11BL/G11BM ownership = pass
sandbox HEAD LF = pass
G11BL lost-status idempotence = pass
immediate topology = pass
G11AX independent decision = fail closed
G11AZ authorization = false
```

Only exact Git/document and G11AY formatting checks are authorized. No runtime
execution is required to prove the import and unreachable-evidence defects.

## Privacy, access accounting, and rollback

This record contains committed document identities, public schema names,
abstract state/encoding findings, and content-free counters. It contains no
eligible fixed content or new metadata, other source/test content, fixture,
artifact/fixed-input value, private fd/path/config, raw stdout, runtime value,
chat/private identifier, prompt, URL, secret, search evidence, or model output.

Observed G11AY operations:

```text
eligible fixed content/new metadata queries = 0 / 0
other source/test reads = 0 / 0
owner/launcher/bootstrap execution = 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
context/spec operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test modifications = 0 / 0
```

While uncommitted, rollback is deletion of G11AY only. G11AX remains committed
failed bounded-output correction evidence. The accepted executable boundary
remains G11AM, with the historical exact-size metadata exposure retained as a
nonzero limitation.

## Known limitations and next gate

This is a documentation and mechanical-reachability check. It does not execute
the future independent suites or establish eligible literal provenance.

Next gate:

```text
authorized after G11AY commit = new standalone pre-content correction only
required afterward = separate independent correction check and new anchor
G11AZ correction anchor = unauthorized
G11BA worker implementation = unauthorized
launcher implementation = unauthorized
G11BK/G11BL/G11BM runtime preparation/evidence = unauthorized
eligible fixed metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may import undeclared T6 modules, discard an envelope that
later evidence claims to contain, call unknown progress zero, or report a source
hash count after the source read failed before hashing.

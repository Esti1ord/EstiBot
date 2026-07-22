# Phase-17G11BC V4 development frozen-test provenance durable-transport evidence independent check

## Independent-check decision

Committed Phase-17G11BB fails this independent durable-transport evidence check.
It resolves the central process-lifetime gap from G11BA: the sanitized launcher
envelope is durably written before T6, the bounded T6 outcome is appended later,
and the external operator can recover E/W/P from one bounded transport read
without relying on a vanished Python return value or public stdout.

It also correctly moves T6 imports/ownership to bootstrap, separates runtime
E-to-B byte validation from source-level no-copy identity, preserves negative
transport states, introduces four G11BL path sets, and gives unsafe over-cap
transport a no-read/no-stage evidence branch.

Three protocol gaps remain material:

1. observable mode 0400 does not prove outcome finalization because chmod occurs
   before the second file fsync, parent fsync, close, and successful process
   return; the matrix lacks an exact 0400-finalization-unknown branch;
2. successful bootstrap completion is required for finalized evidence but has
   no exact exit-status/lost-status contract;
3. bootstrap is newly promoted to an independent executable owner without a
   source/API/path/identity/verified-loader/grant topology, so the very control
   flow on which durable evidence relies is not yet bound to frozen runtime code.

The terminal receipt attestation also remains only in the vanished local package
and is not explicitly bound into transport bytes. Operator receipt parsing can
verify content/digests, but cannot infer historical receipt fsync/parent-fsync
success from bytes alone without a durable bootstrap-attested link.

```text
G11BB independent decision = fail closed
G11BD correction-anchor authorization = false
worker/launcher/bootstrap implementation authority = false
fixed metadata/content authority = false
claim/receipt/transport authority = false
```

G11BB remains committed durable-transport correction evidence. A new standalone
pre-content correction and independent check are required before an anchor.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11BB makes E/W/P and T6 outcome
durably recoverable after process exit with exact receipt binding, conservative
crash states, safe evidence commits, and one fully frozen bootstrap owner
```

Hypothesis:

```text
G11BB may authorize only G11BD if every local package, receipt attestation,
transport mode, fsync/close/exit outcome, bounded external read, G11BL path set,
unsafe branch, and G11BM variant has one observable and mechanically testable
interpretation owned by frozen code
```

Scope was limited to committed G11BB, G11BA, necessary earlier committed
protocol records, and exact Git documentation identities. No eligible fixed
content or new metadata was queried. No other source/test, fixture, artifact,
fixed input, context/specification, spent role, or runtime evidence was read.

No owner, launcher, bootstrap, publisher, evaluator, pytest, compile, coverage,
or other executable was run.

## Exact committed identity and ownership

```text
G11BA fail-closed check commit =
  935982ad8aafbf9bb8853ef2049487251500e89c
G11BA document Git blob =
  b9e2e2932145e22f10c484fe28d31332511114e0

G11BB durable-transport correction commit =
  1acfc4f51e68517de8434525696d6d0f071fb508
G11BB parent =
  935982ad8aafbf9bb8853ef2049487251500e89c
G11BB document Git blob =
  f6b6033b1d270f23dd58d10774a0d3ac5325e7ff
G11BB changed paths = exactly one added G11BB research document
```

G11BB is the direct one-path correction child. It correctly assigns G11BC as
this independent check and G11BD as only a possible later anchor. Commit/phase
isolation passes.

## Launcher-to-T5 and bootstrap-T6 ownership audit

Launcher now ends after validated entry, repository/sandbox/source/worker work,
bounded envelope encoding, receipt T0-T5, and one local package return. It no
longer imports selector/time/stat, validates stdout, or writes transport.

Bootstrap owns the pre-existing claim/receipt startup, launcher loading/call,
E-to-B validation, transport creation/first-line durability, all T6 operations,
outcome finalization, and process return. Its replacement import list contains
selectors/stat/time and the required filesystem/encoding support.

The component import lists are explicit and non-overlapping in purpose. This
correction passes at the protocol-operation level, subject to the missing
independent bootstrap identity topology in Material finding 3.

## Local E/B/terminal package and write-only receipt audit

The launcher local package is bounded and contains E, B, and a fixed terminal
attestation. Bootstrap performs a fresh streaming canonical encoding of E and
compares it byte-for-byte with B without constructing a second complete B. It
checks B length/SHA, terminal code, attempt ID, and bounded attestation fields.

G11BB correctly retracts runtime claims of historical Python object identity.
Same-object digest/memoryview/package use is owned only by verified source and
instrumented tests.

The launch-time receipt fd remains exact write-only append. Bootstrap performs
no receipt read, seek, pread, reopen, or path lookup. The external operator later
opens the receipt once under a separate evidence-read contract and cross-checks
its fixed lines with transport E and the outcome. This separation is coherent.

## Transport O_EXCL, first-line durability, caps, and one-read recovery audit

The transport path is created with O_EXCL/O_NOFOLLOW, mode 0600, exact owner/
link/type/offset checks, and a total cap of 4,198,401 bytes. The first line is B
plus one LF and is file-fsynced and parent-fsynced before bootstrap may execute
T6. Create/partial/write/fsync failure never permits T6 or repair.

The second line is a fixed 4,096-byte-capped canonical outcome. It binds attempt,
wrapper digest/length, exact T6 token, bytes written, expected length, derived
progress, and ordered cleanup errors. No raw stdout or private fd state enters it.

After process exit, one O_RDONLY transport open and one logical bounded read
retaining cap+1 are sufficient to locate line boundaries, parse E, stream-
canonicalize E against first-line B, recover W/P, and parse a finalized outcome.
A separate one-open bounded receipt read binds the recovered envelope to the
actual receipt terminal line. No reopen or eligible-object read is required.

This closes G11BA's cross-process reachability finding.

## Material finding 1: mode 0400 does not prove finalization

G11BB defines transport mode states as:

```text
0600 = incomplete or unfinalized
0400 = complete outcome and every finalization step completed
```

The actual finalization order is:

```text
append outcome
file fsync
fchmod 0400
file fsync for mode
parent directory fsync
close
successful process return
```

Mode becomes 0400 before the second file fsync, parent fsync, close, and process
return. A crash or error at any of those later points leaves a visible 0400 file
with complete-looking two lines but without the full finalization chain.

The document acknowledges that successful close/process return is required, but
its observable matrix provides envelope-only finalization-unknown wording only
for mode 0600. It does not assign one exact variant to:

```text
mode 0400
complete valid two-line bytes
missing, failed, or lost bootstrap completion observation
```

Required correction must stop treating mode 0400 as proof. It must add an exact
`transport_outcome_finalization_unknown` branch covering mode 0400 after chmod
but before any unobserved T3/parent/close/return success. Only mode 0400 plus
validated bytes, exact receipt binding, and an independently defined successful
bootstrap-completion attestation may select finalized T6 variants.

## Material finding 2: bootstrap completion observation has no exact contract

G11BB requires `successful bootstrap completion observation` before accepting a
complete outcome. It does not define:

```text
exact process exit code
signal versus normal exit mapping
who captures wait status
lost wait-status handling
whether outcome-file finalization failure forces nonzero exit
whether close failure occurs before the selected exit status
how the status is durably retained for later G11BM authoring
```

An operator's memory that a command appeared successful is not an exact evidence
schema. If process status is lost, a valid-looking 0400 file cannot recover it.

Required correction must freeze bootstrap exit codes/status families, the
operator wait-status owner, bounded capture, lost-status variant, and precedence
relative to transport bytes/mode. A missing or ambiguous status must remain
finalization unknown rather than pass.

## Material finding 3: the new bootstrap executable owner is not closed

G11BB correctly recognizes bootstrap as an independent executable component and
requires implementation, independent check, anchor, source/test freeze, and
freeze check before G11BK. It does not define:

- exact bootstrap source and focused-test paths;
- one public API or exact command/entry contract;
- bootstrap implementation/check/anchor/freeze identity map;
- how G11BK's external trusted template verifies and executes the frozen
  bootstrap bytes without creating another unverified outer owner;
- bootstrap source Git-blob framing/compile/namespace bindings;
- grant/runtime-code attestation fields for bootstrap identity;
- exact phase/direct-parent/path ownership for its five lifecycle records.

The durable first transport line is accepted because verified bootstrap control
flow creates it only after validating launcher T5. Without a frozen bootstrap
identity and loader, that implication is not mechanically bound to the process
the operator actually ran.

Required correction must define the bootstrap owner topology before anchoring
this boundary. If G11BK's literal template remains the external trust root, it
must load/hash/compile/execute exact frozen bootstrap source bytes and bind those
identities in the post-commit grant. If the template itself is bootstrap, the
claim of a separate source/test freeze must be removed and the template lifecycle
must be specified instead.

## Material finding 4: terminal attestation is not durably linked to transport

The local package contains an all-True terminal attestation for append, file
fsync, chmod, mode fsync, parent fsync, and finalization. Bootstrap validates it,
then writes only B as transport line one. The attestation itself, or a canonical
digest of it, is not written into the transport first or second line.

After process exit, the operator can validate receipt bytes, mode, wrapper
digest, and terminal code. It cannot infer historical receipt file/parent fsync
success from those bytes alone. The durable existence of line one is an implicit
verified-bootstrap control-flow claim, but Material finding 3 leaves that owner
unbound.

Required correction should include a bounded sanitized terminal-attestation
digest or exact public terminal-finalization projection in transport evidence,
then bind it to frozen bootstrap/launcher source identities. The operator must
still treat syscall durability as attested control-flow evidence, not derive it
from receipt bytes.

## Crash-branch and G11BM matrix audit

Claim-only, receipt-only relative to transport, partial first line, envelope-only,
partial/invalid/unfinalized outcome, finalized known/unknown T6, stdout missing/
mismatch, launcher failure, worker failure, pure failure, and pure pass are all
represented conservatively.

Valid first-line E/W/P remains available even when outcome is absent or invalid.
Raw negative second-line bytes are preserved but no token/progress is inferred.
This is sound.

The matrix must be extended for the mode-0400 finalization-unknown and lost
bootstrap-status branches above. No failure branch otherwise requires a missing
E/W/P object: E is recovered from durable line one or set to None.

## G11BL four-path sets, unsafe exception, and lost-status audit

The four admitted evidence sets are exact:

```text
claim
claim + receipt
claim + transport
claim + receipt + transport
```

Safe bounded negative receipt/transport bytes are preserved without repair.
Receipt/transport without claim is mismatch. Lost-status reuse verifies exact
G11BK parent, admitted paths, blobs, worktree bytes/modes, and no second commit.

The unsafe transport branch is implementable: operator lstat/stat-checks without
opening or hashing an over-cap/wrong-contract path, commits only safe claim and
optional receipt to G11BL, leaves the exact unsafe basename as the sole permitted
untracked exception, then commits one content-free G11BM mismatch document. It
never stages the unsafe file.

This branch will leave the workspace externally blocked until the unsafe object
is handled under later authority, but it does not require reading or committing
unsafe evidence and is appropriately fail-closed.

## Bootstrap independence and endpoint topology audit

Immediate topology is internally consistent:

```text
G11BA check
-> G11BB correction
-> G11BC independent check
-> G11BD possible anchor
-> G11BE worker implementation
```

G11BK remains preflight anchor, G11BL optional runtime evidence, and G11BM result/
failure owner. No endpoint collision was found.

The future bootstrap component lifecycle is required but unallocated. This is
acceptable only as a stopping rule; it is not enough to claim the current
transport implementation boundary is fully closed. Material finding 3 must be
resolved before any bootstrap or preflight authority.

## Retained pure-local zero versus outer counts

Moving T6/transport to bootstrap changes only outer runtime counts. Frozen pure
result target-source/import/compile/execute, artifact/fixed-input, selection/
final, network/model/runtime, and false-claim maps retain their pure-local
meaning. Launcher and bootstrap nonzero operations remain separate outer
evidence. No whole-process zero or old G11 success is restored.

## Independent-test audit

G11BB requires crash tests at transport create/write/fsync/parent, every T6
outcome, outcome append/fsync/chmod/mode fsync/parent/close/exit, one-read bounds,
receipt binding, all four G11BL sets, and lost-status reuse. Production helpers
remain forbidden as expected oracles.

Tests must add the missing mode-0400 post-chmod crash points, lost/ambiguous wait
status, durable terminal-attestation binding, and verified bootstrap-loader
identity chain.

## Required correction set

A passing successor must at minimum:

1. make mode 0400 conservative until all later fsync/close/process-status gates
   are independently attested;
2. define exact bootstrap exit/wait/lost-status schemas and G11BM variants;
3. close bootstrap source/API/path/identity/loader/grant and five-phase lifecycle;
4. durably bind a sanitized terminal-finalization attestation to transport
   evidence;
5. extend the total matrix for 0400-finalization-unknown and status-unavailable;
6. retain the one-read cap, four G11BL path sets, unsafe no-read branch, and
   pure-local/outer accounting separation unchanged.

These remain pre-content protocol requirements. G11BE implementation cannot
invent them later.

## Checks, decision, and named results

Allowed documentation/Git checks establish:

```text
G11BB commit/parent/blob/one-path ownership = pass
G11BA -> G11BB direct ancestry = pass
launcher ends T5/bootstrap owns T6 = pass directionally
replacement component imports = pass
local E/B/terminal package = pass directionally
write-only launch receipt contract = pass
stream canonical E equals B/no full copy = pass directionally
O_EXCL first-line fsync before T6 = pass
transport total cap and one-read recovery = pass
process-exit E/W/P recovery from line one = pass
receipt byte/digest cross-binding = pass directionally
mode-state finalization honesty = fail
bootstrap exit/wait-status evidence = fail
crash matrix = fail, missing 0400/status branches
G11BL four path sets = pass
unsafe over-cap no-read/no-stage branch = pass directionally
lost-status evidence commit = pass directionally
bootstrap independent owner closure = fail
durable terminal-attestation binding = fail
G11BM matrix = fail, missing finalization/status variants
endpoint topology = pass
G11BB independent decision = fail closed
G11BD authorization = false
```

Only exact Git/document and G11BC formatting checks are authorized. No runtime
execution is required to prove the ordering and missing-owner contradictions.

## Privacy, access accounting, and rollback

This record contains committed document identities, public schema names,
abstract fsync/mode/process findings, and content-free counters. It contains no
eligible fixed content or new metadata, source/test content, fixture, artifact/
fixed-input value, private fd/path/config, raw stdout, runtime value, chat/private
identifier, prompt, URL, secret, search evidence, or model output.

Observed G11BC operations:

```text
eligible fixed content/new metadata queries = 0 / 0
source/test reads = 0 / 0
owner/launcher/bootstrap execution = 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
context/spec operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test modifications = 0 / 0
```

While uncommitted, rollback is deletion of G11BC only. G11BB remains committed
failed durable-transport correction evidence. The accepted executable boundary
remains G11AM, with historical exact-size metadata exposure retained as a
nonzero limitation.

## Known limitations and next gate

This is a documentation, process-finalization, and owner-topology check. It does
not run crash tests or establish eligible literal provenance.

Next gate:

```text
authorized after G11BC commit = new standalone pre-content correction only
required afterward = separate independent correction check and new anchor
G11BD correction anchor = unauthorized
G11BE worker implementation = unauthorized
launcher/bootstrap implementation and G11BK/G11BL/G11BM runtime work = unauthorized
eligible fixed metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may treat mode 0400 as proof of later fsync/close/return,
invent a successful process-status observation, or rely on an independent
bootstrap owner whose source and loader identities were never frozen.

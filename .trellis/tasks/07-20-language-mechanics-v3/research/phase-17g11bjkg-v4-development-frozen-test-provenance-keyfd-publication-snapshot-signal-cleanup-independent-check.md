# Phase-17G11BJKG V4 development frozen-test provenance keyfd-publication-snapshot signal-cleanup independent check

## Independent-check decision

Committed Phase-17G11BJKF fails this independent keyfd-publication-snapshot and
signal-cleanup check. It closes most G11BJKE findings in the correct direction:

- every inherited pre-sign G11BL/G11BM directory/P1/P2/index/worktree/staging/
  Git snapshot is explicitly superseded from `{0,2}` to `{0,2,keyfd}`;
- every Git executable receives `pass_fds=()` under close-fds and parent keyfd
  identity is checked before/after each command;
- runtime/gate/capture/process transients must close before G11BL;
- the invented close acknowledgement is deleted and line one records only a
  prefork pending-close policy;
- all catchable signals are blocked before fork and restored through explicit
  parent/child paths;
- cleanup limitations are fixed before signing and every dynamic cleanup
  failure is an external no-G11BN gate;
- the safe-G11BL-only 26-key root, 21-frame payload, exact SPKI, wrapper,
  postcrash verifier, and topology remain intact.

Two material gaps still prevent an anchor.

First, the correction says a post-reap close-before-gate conclusion may be
projected into process lines two/three and later says both lines are parent-
written after reap. The frozen process protocol requires fork-result line two to
be written, file-fsynced, and parent-fsynced before gate release. It already
exists before child runtime and cannot carry a post-reap fact. Only line three
or a later line can carry that causal projection.

Second, blocking signals does not make `close(keyfd)` the first actual child-side
operation. CPython performs mandatory after-fork interpreter housekeeping before
`os.fork()` returns to Python child code, and native libraries may have
`pthread_atfork` callbacks that ordinary Python code cannot enumerate or prove
absent. G11BJKF says the parent proves no unreviewed Python or native callback,
but gives no implementable mechanism or pinned callback/housekeeping trust map.
The statement is safe only as “first reviewed protocol action,” not first code
executed with keyfd inherited.

An additional exactness gap remains in Git inheritance language: close-fds and
CLOEXEC prove the executed Git image lacks keyfd, but a fork-based Popen child
briefly inherits it before exec/close actions and can run native at-fork
housekeeping. The protocol must freeze the exact spawn implementation or scope
the guarantee to the exec image.

```text
G11BJKF independent decision = fail closed
G11BJKH correction-anchor authorization = false
G11BJKI bootstrap implementation authority = false
G11BK/G11BL/G11BM/G11BN runtime authority = false
eligible fixed metadata/content authority = false
```

G11BJKF remains committed failed correction evidence. A new standalone
pre-content correction and independent check are required before an anchor.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11BJKF consistently supersedes all
publication fd states, closes runtime transients, proves close-before-gate
without an ack, makes fork/signal/at-fork ordering implementable, removes signed
future cleanup facts, and preserves the signed safe chain
```

Hypothesis:

```text
G11BJKF may authorize only G11BJKH if post-reap facts appear only in causally
later process lines and the platform trust model exactly accounts for every
operation/callback that can run in a fork child before keyfd close
```

Scope was limited to committed G11BJKF, committed G11BJKE and necessary earlier
committed protocol records, plus exact Git documentation identities. No
eligible frozen content or actual size was queried. No source, test, fixture,
artifact, fixed input, context/specification, executable, OpenSSL, network,
model, or runtime evidence was read or executed.

No owner, launcher, bootstrap, publisher, evaluator, pytest, compile, coverage,
or cryptographic command was run.

## Exact committed identity and ownership

```text
G11BJKE fail-closed independent-check commit =
  265dfa241f52080b97f207dd1010eb70e0edb9d1
G11BJKE document Git blob =
  8708972e82f94e8487f3070468abfede5bd78a33

G11BJKF keyfd-publication-snapshot/signal-cleanup correction commit =
  4721b9205a1011e815d4b97a1e5a05af60fc214f
G11BJKF parent =
  265dfa241f52080b97f207dd1010eb70e0edb9d1
G11BJKF document Git blob =
  35e703e6e793b2d648077b6d83044bdfe49d03d5
G11BJKF changed paths = exactly one added G11BJKF research document
```

G11BJKF is the direct one-path correction child of G11BJKE. Commit isolation and
ancestry pass.

## Superseded G11BL/G11BM parent snapshot audit

G11BJKF explicitly supersedes every inherited pre-sign assertion in:

```text
P1 and P2
directory stages
index/worktree/dirty snapshots
staging and post-stage checks
Git runner pre/post states
post-command states
```

The stable parent set is exactly `{0,2,keyfd}`. Key identity, uniqueness, mode,
size, alias absence, and extra-fd absence are rechecked around every transient.
Directory/file fds are distinct and reverse-closed. P1/P2 never read, seek,
truncate, map, or reopen keyfd.

This is sufficiently broad to supersede the prior `{0,2}` contradiction for
G11BL/G11BM. After successful signing and mandatory cleanup, G11BN correctly
returns to the original `{0,2}` publication snapshots.

Direction passes.

## Git keyfd inheritance audit

Every pre-sign Git command uses close-fds and empty pass-fds. Parent state before
spawn is `{0,2,keyfd}` and after terminal reap returns to the same set. Popen
transients are bounded, distinct, closed, and followed by key identity/alias/
lock/HEAD/index/worktree checks.

This proves the executed Git program does not receive keyfd when the pinned
spawn implementation honors close-fds/CLOEXEC. It does not literally prove no
fork child ever holds the descriptor: a fork-based subprocess inherits the
parent fd table before child close/exec actions. Any native at-fork callback can
run in that interval.

Required correction must either freeze a spawn path whose kernel file actions
close keyfd before arbitrary child code, or state the narrower exact guarantee:
the Git exec image and its descendants never receive keyfd, while trusted pinned
runtime housekeeping may briefly inherit it. The same native-callback trust map
needed for bootstrap fork applies.

## Fork/runtime transient closure before G11BL audit

The correction separates one exact runtime interval from publication. Gate,
stdout capture, process writer, spawn/wait, selector, and other admitted fds are
closed after terminal reap and final process evidence. Parent must restore
`{0,2,keyfd}` before G11BL P1.

No runtime pipe/process writer may enter a directory walk or Git child. This
direction passes, subject to the inherited exact process-line finalization and
the line-two causality finding below.

## Ack deletion and reviewed-path causality audit

Deleting the nonexistent close-ack channel is correct. Gate remains one-way,
stdout remains exact runtime capture, and process evidence remains parent-owned.

Process line one now honestly records only:

```text
close required = True
close state = pending
```

It contains no post-fork success fact. This closes G11BJKE's prefork line-one
contradiction.

For exact reaped runtime success, a reviewed control-flow graph can prove that
close, alias absence, handler reset, and mask restoration preceded gate/runtime
if there is only one continuation edge. The inference is a source/control-flow
attestation rather than a direct close receipt. That is acceptable in principle.

## Material finding 1: post-reap close projection cannot be written into line two

The inherited process sequence is:

```text
line one spawn prepared and durable before fork
fork
line two fork succeeded and durable before gate release
gate/runtime
terminal reap
line three child result
line four post-reap selection/comparison
```

G11BJKF says the close-before-gate projection may enter lines two/three and that
lines two/three are written only after reap. Line two cannot satisfy either
statement: it must already be durable before gate and is part of the proof that
allows child runtime to start.

Append-only process evidence cannot rewrite line two after reap. Projecting the
fact there would either violate line-two-before-gate causality or require a
second/repair write forbidden by the transport contract.

Required correction must keep line two as the exact fork/gate-precondition row
and place reviewed-path/reaped-success close causality only in line three or a
later exact field. Every schema hash, process prefix, line-four binding, and
G11BM parser must be updated consistently.

## Prefork signal blocking audit

Blocking every catchable signal before fork prevents Python signal handlers
from being delivered while keyfd remains open in child protocol code. Child
close, alias check, handler reset, and runtime mask restoration while blocked is
the correct high-level sequence. Parent mask restoration failure also stops and
reaps rather than publishing.

The exact current/saved masks and parent/child restore checks are mechanically
testable on a pinned Linux interpreter. This direction passes only after the
at-fork housekeeping ownership below is closed.

## Material finding 2: native/CPython at-fork execution precedes keyfd close

`os.fork()` does not return directly from the kernel to the first user Python
statement. CPython executes its own before/after-fork housekeeping around the
fork, and registered Python `os.register_at_fork` or native `pthread_atfork`
callbacks may execute before the child branch can call `close(keyfd)`.

G11BJKF says the parent proves it is single-threaded and has no unreviewed Python
or native callback. It does not define an implementable enumeration or proof for
native at-fork registrations; POSIX provides no ordinary API to enumerate all
`pthread_atfork` callbacks. Pinned CPython also has mandatory internal child
housekeeping that cannot be truthfully described as absent.

Signals being blocked prevents signal handlers, but not at-fork callbacks or
interpreter housekeeping. Those routines execute with keyfd inherited.

Required correction must:

- explicitly treat pinned CPython/libc at-fork housekeeping as a reviewed trust
  dependency with exact binary identities and allowed operations; and
- eliminate or prevent third-party callback registration by controlling the
  interpreter process from startup, or use a fork mechanism outside CPython
  whose pre-child-close path is frozen; and
- state `close(keyfd)` is the first reviewed protocol action, not the first
  actual child operation.

Without this, private-key exclusivity before bootstrap is not mechanically
proved and implementation must choose an unstated trust assumption.

## Handler reset and mask restore audit

After close success, key alias absence, exact handler reset, and child mask
restore are required before gate. Failures exit74. Parent restore failure closes
the gate and terminally reaps the child.

This is implementable if the exact handler map, signal set, CPython main-thread
state, and at-fork trust dependency are frozen. No close acknowledgement is
required for successful-path inference after reap.

## Fixed limitations and post-sign cleanup audit

The exact two-string limitations value is known before signing and its canonical
digest remains stable. No cleanup outcome can mutate signed bytes.

After signing, zero-overwrite, truncate, close, alias absence, and fd restoration
are all external hard gates. Any failure produces no G11BN and cannot resign,
retry, or create a new key. Optional seals are removed.

This closes G11BJKE's signed-future-fact cycle. Direction passes.

## Memfd/OpenSSL and cleanup capability audit

The retained G11BJKD memfd flags/cap/mode/unique-owner checks, exact pass-fd
signing child, terminal reap, realistic no-forensic-erasure claim, and mandatory
capability close remain coherent.

Publication snapshots now track keyfd identity around all pre-sign stages. The
remaining key-exposure issue is at-fork/Popen housekeeping, not the memfd file
format or cleanup order.

## 26-key root, 21-frame payload, and safe G11BL-only chain audit

G11BJKF explicitly retains:

- safe committed claim and G11BL only;
- mandatory equal `attempt_evidence_commit == g11bl_commit`;
- exact safe `claim_sha256`;
- exact 26-key G11BN root;
- exact 21-frame signature payload;
- fixed limitations digest;
- exact SPKI grammar;
- G11BM wrapper/semantic digest;
- fresh/lost/postcrash signed verification and bare-G11BM quarantine.

No schema/frame reordering, unsafe/no-G11BL reintroduction, or signature
recursion was found. This part passes.

## Topology audit

The successor chain is internally consistent:

```text
G11BJKF correction
-> G11BJKG independent check
-> G11BJKH correction anchor
-> G11BJKI bootstrap implementation
-> G11BJKJ implementation check
-> G11BJKK implementation anchor
-> G11BJKL source/test freeze
-> G11BJKM freeze check
```

G11BJK* phases and G11BK endpoint remain exact distinct tokens/full paths. No
parent or path collision was found. Topology passes.

## Required correction set

A passing successor must at minimum:

1. keep all G11BL/G11BM snapshots at `{0,2,keyfd}` and explicitly scope Git
   noninheritance to a frozen spawn/exec path;
2. project close-before-gate reviewed-path causality only in line three or later,
   never in prefork line one or pre-gate line two;
3. update process schemas/hashes/line-four/G11BM bindings for that exact field
   placement;
4. replace the impossible native-callback absence proof with an exact pinned
   CPython/libc at-fork trust contract or a non-CPython fork owner;
5. state close is the first reviewed protocol action after mandatory runtime
   housekeeping, not the first actual child execution;
6. retain pre-fork signal blocking, handler reset/mask restoration, external
   cleanup gate, fixed limitations, safe 26/21 chain, and topology.

These are pre-content requirements. G11BJKH cannot repair them as an anchor, and
no implementation may invent them later.

## Checks, decision, and named results

Allowed committed-document/Git checks establish:

```text
G11BJKF commit/parent/blob/one-path ownership = pass
G11BJKE -> G11BJKF direct ancestry = pass
all inherited G11BL/G11BM {0,2} snapshots superseded = pass
stable pre-sign parent {0,2,keyfd} = pass
directory/P1/P2 transient closure = pass directionally
Git exec-image keyfd noninheritance = pass directionally
fork-child/pre-exec temporary keyfd ownership = fail/underspecified
runtime transient closure before G11BL = pass
ack deletion = pass
line-one pending-close honesty = pass
reviewed-path/reaped-success causal direction = pass
post-reap close projection in process line two = fail
prefork signal full block direction = pass
CPython mandatory at-fork housekeeping ownership = fail
native pthread_atfork callback absence proof = fail
close as first actual child action = fail
handler reset/child mask/parent mask direction = pass directionally
fixed pre-sign limitations = pass
post-sign cleanup external no-G11BN gate = pass
future-fact signature cycle removed = pass
26-key root/21-frame payload = pass
safe G11BL-only chain = pass
endpoint/topology = pass
G11BJKF independent decision = fail closed
G11BJKH authorization = false
```

These failures are protocol contradictions or missing platform trust bindings.
No source, test, eligible frozen object, actual-size query, executable, OpenSSL,
or runtime access is required to establish them.

## Privacy, access accounting, and rollback

This record contains only committed documentation identities, public protocol
names, abstract fd/fork/signal/causality findings, fixed public component paths,
and content-free counters. It contains no eligible frozen content or new
metadata, actual eligible size, source/test content, fixture, artifact/fixed-
input value, private key, raw fd/device/inode value, raw stdout, signal mask,
chat/private identifier, prompt, URL, secret, search evidence, or model output.

Observed G11BJKG operations:

```text
eligible frozen content/actual-size queries = 0 / 0
source/test reads = 0 / 0
fixture/artifact/fixed-input operations = 0 / 0 / 0
owner/launcher/bootstrap/OpenSSL execution = 0 / 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
context/spec operations = 0 / 0
source/test modifications = 0 / 0
stage/commit operations = 0 / 0
```

While uncommitted, rollback is deletion of this one G11BJKG document. G11BJKF
remains committed failed keyfd-publication-snapshot/signal-cleanup correction
evidence.

## Known limitations and next gate

This is a documentation, publication-fd, fork/at-fork, signal, process-causality,
signed-cleanup, schema, and topology check. It does not execute any runtime,
cryptographic, source/test, or eligible operation.

Next gate:

```text
authorized after G11BJKG documentation commit = new standalone pre-content correction only
G11BJKH correction anchor = unauthorized
G11BJKI bootstrap implementation = unauthorized
G11BK/G11BL/G11BM/G11BN runtime work = unauthorized
eligible frozen metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may put a post-reap fact into line two, claim Python can prove
all native at-fork callbacks absent, call keyfd close the first actual child
operation, let Git fork housekeeping access keyfd under an unstated trust model,
or advance while these platform/causality gaps remain unresolved.

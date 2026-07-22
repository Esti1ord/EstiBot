# Phase-17G11BJKO V4 development frozen-test provenance close/fd/manifest durable-grant independent check

## Independent-check decision

Committed G11BJKN fails this independent close/fd/manifest durable-grant check.

Unlike prior corrections, most requested platform-protocol surfaces are now
internally coherent at documentation layer:

- guardian direct close, not shutdown, causes publisher EOF before claim;
- publisher uses exact non-consuming `waitpid(pid,WNOHANG) == (0,0)`;
- parent fd1 remains absent while child fd1 is created only by file action;
- normalized parent fds use explicit non-inheritable duplication and fixed
  CLOEXEC checks;
- pidfd poll registration/result semantics are separated;
- keygen/extract required-open fd13 and listener fd11 are present, while SIGN
  fd11/fd13 are absent and omitted from CLOSE actions;
- child pipe ends are blocking, parent endpoints nonblocking, parent fd26 may
  close after spawn, and per-command close/register/cleanup/stable sets compose;
- ACK v4 is unique; packet descriptors, projection cap arithmetic, G11BK name
  mapping, safe-claim mirror whitelist, grant recomputation, actual packet
  digests, RESULT mapping, and 26/21 direction are substantially closed.

Three material documentation gaps remain:

1. the `python -c` process is required to compare original eight-element argv
   and exact argv[7] bytes without naming the observation API, while ordinary
   `sys.argv` does not expose that original vector; the text also describes the
   literal as embedding the SHA of the same exact literal bytes without a
   non-self-referential construction;
2. deterministic module/DSO capture still names “pinned loader state” rather
   than an exact capture API and leaves the extension DSO-closure digest
   preimage/ownership incomplete;
3. the revised procedure manifest never enumerates one complete root/order for
   its new literal/module/DSO fields, and its inherited 65,536-byte canonical cap
   does not compose with complete embedded module/DSO arrays admitted up to
   16,777,216 bytes.

A later implementation check may determine whether one complete candidate is
supported. It may not invent how guardian observes its entry bytes, resolve a
self-hash, select a loader-state API, insert fields into a manifest root, or
choose which conflicting cap governs.

```text
G11BJKN independent decision = fail closed
G11BJKP correction-anchor authorization = false
G11BJKQ bootstrap implementation authority = false
G11BK/G11BL/G11BM/G11BN runtime authority = false
eligible fixed metadata/content authority = false
```

G11BJKN remains committed failed correction evidence. A new standalone
pre-content correction and a later independent check are required.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11BJKN leaves no documentation-level
choice or contradiction in direct-close causality, wait/liveness, fd flags and
open sets, direct posix_spawn actions and pipe lifecycle, startup/audit/module
identity, unique packet schemas, durable grant projection, safe-claim mirrors,
actual packet digests, RESULT mapping, and retained 26/21 postcrash authority
```

Hypothesis:

```text
G11BJKN may authorize only a correction anchor if every candidate API is already
well-formed, every manifest byte has one source/root/cap, and implementation is
left only to verify support rather than choose identity capture or repair schema
```

Scope was limited to committed G11BJKN, committed G11BJKM/G11BJKJ constraints
needed for parent and inherited procedure-cap comparison, and Git documentation
identities. No platform/OpenSSL candidate was executed. No eligible frozen
content or actual size was queried. No source, test, fixture, artifact, fixed
input, executable, network, model, or runtime evidence was read or executed.

No owner, launcher, bootstrap, publisher, guardian, evaluator, socket, pidfd,
posix-spawn, pytest, compile, coverage, or cryptographic command was run.

## Exact committed identity and ownership

```text
G11BJKM fail-closed independent-check commit =
  19c9e9a036f787a4eb3943606ad9596da063537f
G11BJKM parent =
  a27fce2cd46668189cb352c56e2be47de43df8f0
G11BJKM document Git blob =
  d6913b3d63e48a79ac12c5a6b946f73223f17609

G11BJKN close/fd/manifest durable-grant correction commit =
  6d5ee07cf3a8aac2611b731314f5211e40cef37e
G11BJKN parent =
  19c9e9a036f787a4eb3943606ad9596da063537f
G11BJKN document Git blob =
  11ba7625a53691299b7db528f078d1c411c01503
G11BJKN changed paths = exactly one added G11BJKN research document
```

G11BJKN is the direct one-path correction child of G11BJKM. Commit isolation and
ancestry pass.

## Direct-close EOF causality and waitpid audit

The receiving sides in sessions 0 and 1 now prove the current connected endpoint
is their unique last local alias and call the owning Python socket object's
`close()` directly without an earlier `SHUT_WR`. Peer EOF is therefore caused by
that successful last close rather than by an earlier half-shutdown. Post-close
enumeration is explicitly local diagnosis and is no longer falsely encoded in
peer EOF.

Session 0 is deadlock-free:

```text
publisher CLOSE0 + SHUT_WR
-> guardian reads EOF
-> guardian pre-close noalias + direct close
-> publisher reads EOF
-> publisher local close/noalias
-> waitpid WNOHANG liveness
-> claim
```

`os.waitpid(guardian_pid, os.WNOHANG) == (0,0)` is a legal non-consuming result
when the exact direct child has not terminated. Retaining the sole unreaped
direct-child identity excludes PID reuse. A returned child PID or ECHILD stops
and may consume/lose status only on a no-claim failure path; the successful zero
result leaves the later terminal reap available.

Sessions 1 and 2 also have one producing half-shutdown and one direct receiving-
side close. Guardian locally proves SIGN accepted/listener absence before spawn;
publisher proves RESULT accepted/listener absence and guardian exit/reap before
G11BN. Their deadlock and local privilege gates pass.

## Material finding 1: guardian post-close enumeration cannot prohibit publisher claim

One residual prose contradiction remains. After correctly saying claim relies
only on guardian pre-close unique-alias proof plus successful direct close,
G11BJKN says any guardian post-close enumeration error means publisher creates
no claim. Publisher can receive direct-close EOF, obtain `(0,0)`, and create
claim before guardian's later local enumeration fails and guardian exits. No
remaining channel reports that future error.

This does not permit G11BN because guardian will not accept SIGN or release
RESULT, but the absolute no-claim statement is not causally implementable. A
passing correction must state that such a later guardian-local failure may leave
a consumed safe claim but remains no-sign/no-G11BN, or introduce a new causal
gate. It cannot retain both statements.

## Parent fd1, normalization, pidfd, and file-action audit

Guardian parent fd1 is explicitly absent before acquisition, at every spawn
boundary, after spawn return, and after cleanup. Raw pipe acquisition may use a
temporarily free number, but normalization removes it before the boundary. A
POSIX_SPAWN_DUP2 action creates child fd1 only in the child's independent fd
table; closing parent fd26 after spawn cannot close the child's duplicated fd0/
fd1 references. Parent/child fd1 semantics pass.

Every fixed parent target now uses:

```text
os.dup2(raw, target, inheritable=False)
```

or `os.set_inheritable(target, False)` in the raw-equals-target branch, followed
by exact F_GETFD/CLOEXEC, identity, access, and F_GETFL checks. Parent targets
therefore have one flag outcome independent of raw allocation, while child
POSIX_SPAWN_DUP2 deliberately creates usable 0/1/2/3. Normalization passes.

Pidfd registration now requests exactly `POLLIN|POLLHUP|POLLERR`, distinguishes
that requested mask from the sole live result `[]`, and rejects all event/
malformed/unknown states. Guardian's publisher pidfd checks do not conflict with
publisher's separate WNOHANG check of guardian. Pidfd polling/liveness direction
passes.

The command-specific open sets and action arrays are consistent:

```text
keygen/extract: 10,11,12,13,20-26 all open; every CLOSE source open
sign: 10,12,20-26 open; fd11/fd13 absent and omitted
```

All DUP2 sources are open. No absent-fd CLOSE/EBADF contradiction remains. The
post-DUP2 CLOSE suffix leaves child `{0,1,2,3}` only.

## Child/parent pipe, wait, signal, and stable-set audit

All pipe ends begin CLOEXEC/nonblocking, but only child sources 20/23/25 have
O_NONBLOCK cleared. Opposite pipe ends are distinct open file descriptions, so
parent 21/22/24 retain nonblocking behavior while child duplicated 0/1/2 are
blocking. This closes the former child-EAGAIN contract gap.

Per-command parent transitions are complete and coherent:

- keygen closes unused stdin/stdout pairs plus child stderr/devnull ends, drains
  fd24, and restores `{0,2,10,11,12,13}`;
- extract closes unused stdin and child write/devnull ends, drains fd22/fd24,
  and restores the same set;
- sign closes child ends/devnull, feeds fd21 while draining fd22/fd24, and
  restores `{0,2,10,12}`.

fd26 may close in parent after successful spawn because the child inherited its
own descriptor table and completed/owns the declared file-action view; the
child's duplicated fds remain valid. Spawn failure/finally cleanup, selector
register/modify/unregister, exact empty success stderr, deadlines, targeted
wait/reap, signal-mask restoration, precedence, and 20-26 absence are now named.

The `os.posix_spawn` keyword shapes remain legal documentation candidates and
the OpenSSL argv vectors are syntactically self-consistent. Actual pinned API/
OpenSSL support is correctly deferred. fd/pipe/wait/spawn structure passes at
documentation layer.

## Material finding 2: guardian entry-byte observation and literal self-binding are undefined

The external launcher can own and validate the eight-element exec argv. The
guardian process is separately required, before pre-key fork, to compare the
“actual argv element's exact bytes, length, and SHA-256” with manifest values.

Under `python -c`, ordinary `sys.argv` does not expose the original interpreter
path, flags, `-c`, and code-string vector. A platform-specific original-argv
surface such as a pinned `sys.orig_argv` contract or an exact `/proc` reader
could provide it, but G11BJKN names neither an observation API nor its field/
encoding/availability contract. “actual argv element” is therefore still an
implementation-selected source.

The text also says the substituted entry begins by comparing its embedded
authorized literal length/SHA pair with the procedure manifest, while
`guardian_entry_literal_sha256` is the SHA of those same exact substituted
literal bytes. If the pair is literally embedded in the bytes being hashed, the
SHA value participates in its own preimage. If the pair is supplied externally,
stored outside the hashed region, or represented by a placeholder/exclusion
frame, that source and framing are not defined.

The startup-shape digest avoids raw argv[7] by hashing its length/SHA pair, but
that does not construct the pair without circularity or identify how guardian
observes the original code string. A passing correction must give one non-self-
referential byte authority and exact in-process observation API.

## Module snapshot determinism audit

Sorting ASCII `sys.modules` keys and sorting DSO paths removes dependence on
dict insertion/hash-table iteration. The module-manifest preimage also carries
explicit import order separately. Consequently the fact that `-E` ignores the
`PYTHONHASHSEED` environment entry does not by itself make the canonical record
order depend on hash seed. Hash-seed/order direction passes.

Module records distinguish built-in, frozen, entry main, stdlib source,
bytecode, and extension identities with caps and hashes. Full arrays/counts,
not only a digest, are retained and re-snapshotted before fork/READY/spawns.
This is a reasonable deterministic snapshot architecture.

## Material finding 3: loader/DSO capture and closure digest remain semantic

G11BJKN says the DSO closure is “captured from the pinned loader state” at the
module checkpoint. It does not name the exact API, data source, namespace view,
path extraction, duplicate/anonymous/VDSO/deleted-object policy, or canonical
loader record used to obtain that state. The allowed-operation token
`module_manifest_capture` cannot choose among loader APIs later.

`stdlib_extension` records contain `dso_closure_sha256` with domain label
`python_dso_records_sha256`, but no standalone DSO-closure digest domain/preimage
defines whether the value hashes:

- the complete process-wide `python_dso_records` array;
- only dependencies attributable to that extension;
- a transitive closure per extension; or
- the later combined module-manifest preimage.

The document defines the combined `python_module_manifest_sha256`, not this
extension leaf digest. It also does not define the exact API that converts a
module's loader/spec/origin objects into the frozen loader/origin tokens.

Actual file hashes may remain grant-bound and actual API support may be tested
later. The identity source, closure ownership, and digest preimage must be fixed
now. This manifest still contains semantic placeholders.

## Material finding 4: the revised procedure manifest has no complete root

The inherited procedure root was an exact ordered object. G11BJKN adds at least:

```text
guardian_entry_literal_length
guardian_entry_literal_sha256
guardian_startup_argv_shape_sha256
python_module_records
python_dso_records
module and DSO counts
python_module_manifest_sha256
expanded operation/session/fd/signal arrays
```

It says the three entry fields occur “in root order”, says full module/DSO
arrays are carried, and says the procedure-v3 payload uses “the root order frozen
below”. No later section gives one complete revised procedure root or insertion
order relative to inherited schema/version/protocol/G11BK, Python/libc/loader,
startup/import/posix-spawn/OpenSSL/guardian/cleanup fields.

The same issue affects which values remain nested inside inherited startup/
import manifests and which move to procedure root. Two implementations can
serialize the listed values in different valid-looking orders while satisfying
the prose. Outer domain/u64/final-NUL framing cannot resolve a missing payload
root.

## Material finding 5: procedure and embedded module-array caps do not compose

Necessary inherited committed procedure authority caps complete procedure
canonical bytes at 65,536. G11BJKN does not explicitly supersede that outer cap.
It now requires procedure manifest to carry complete module and DSO record
arrays, permits up to 4,096 records of each type, and sets the combined capture
cap to 16,777,216 bytes.

A module/DSO capture can therefore be admitted by the new nested count/record/
combined caps while being impossible to embed in the inherited procedure cap.
The correction gives no effective minimum cap, precedence rule, raised outer
cap, or proof that the pinned actual snapshot must remain below 65,536.

This is not the durable projection's corrected 31,563-byte arithmetic; it is a
separate procedure-manifest composition problem. Implementation must not choose
whether to enforce 65,536, 16,777,216, or a hidden actual-size constraint.

## ACK, packet descriptors, and durable projection audit

ACK v4 has one exact schema/root/descriptor array. ACK v2/v3 and the old
`guardian_authority_projection_sha256` field have exact zero occurrence. Packet
field names within READY/ARM/ACK/CLOSE0/SIGN/RESULT are unique, ordered, typed,
and capped. `ready_checks_v2` names `procedure_manifest_equal` once. Packet
schema direction passes.

The durable projection has 24 unique root fields, nine nested maps, complete
leaf descriptor arrays for directory/OpenSSL/bootstrap/pure/worker/launcher/
preflight/authorized/within-cap values, and exact G11BK equality mapping:

```text
actual_preflight_anchor_commit == g11bk_commit
actual_preflight_anchor_document_blob == g11bk_document_blob
```

The nested caps sum to 29,696 and the explicitly counted root/scalar/key/
punctuation envelope is 1,867, yielding 31,563 <= 32,768 with 1,205 bytes
margin. Field count, nested sum, and arithmetic are internally consistent.

ARM carries the projection and guardian recomputes/retains its domain digest.
Safe claim commits the same bytes; guardian extracts and compares them at SIGN;
postcrash reads committed claim and recomputes projection/grant/claim digests.
No unwritten full-grant hash remains. Grant SHA architecture passes.

## Safe-claim mirror, actual packet, RESULT, and 26/21 audit

Safe claim now has a complete descriptor array and an explicit allowed direct-
mirror whitelist. Protocol, attempt, public-key digest, procedure/channel/READY,
claim/receipt paths, and grant digest have named nested/root equalities; ARM/ACK
are later actual packet facts; parent attestations are later claim facts. All
other projection leaves have exact zero direct duplication.

`private_key_fd_attestation` has exact zero public occurrence. The former broad
zero-versus-root contradiction is removed.

Guardian compares actual READY, ARM, and unique ACK v4 digests in claim and SIGN
before signing. Process line1/G11BL carry claim SHA, grant SHA, and the five
guardian digests without a second projection. RESULT maps only public-key
digest, signed-payload SHA, algorithm, and signature into existing G11BN fields.
Live session/grant/guardian fields remain zero in G11BN. Exact 26-root/21-frame,
SPKI, wrapper, ancestry, limitations/checks, and quarantine directions pass.

These passing authority surfaces do not repair the startup/procedure-manifest
findings.

## Requested-point decisions

```text
session0 direct-close EOF and no symmetric deadlock = pass
publisher waitpid WNOHANG (0,0) liveness/nonconsumption = pass
claim after guardian pre-close noalias + successful direct close = pass
claim prohibition on later guardian post-close enumeration failure = fail
session1 direct close/listener local spawn gate = pass
session2 direct close/guardian exit/publisher reap gate = pass
guardian parent fd1 absent versus child fd1 DUP2 = pass
os.dup2 inheritable=False relocation branch = pass
raw-equals-target set_inheritable(False)/CLOEXEC = pass
pidfd poll register mask versus empty live result = pass
keygen/extract session0 fd13 required-open = pass
keygen/extract listener fd11 required-open = pass
SIGN fd11/fd13 absent and omitted from actions = pass
all command CLOSE sources guaranteed open/no EBADF = pass
child ends 20/23/25 blocking = pass
parent ends 21/22/24 nonblocking = pass
parent fd26 close after spawn versus child duplicates = pass
per-command parent close/register/cleanup/stable sets = pass
signal-mask/wait/deadline/stderr precedence direction = pass
os.posix_spawn keyword/API document shape = pass directionally
OpenSSL argv syntax candidate = pass directionally
exact in-process original argv/literal byte observation API = fail
literal SHA non-self-referential construction = fail
sys.modules sorted snapshot hash-seed independence = pass
module record architecture and resnapshot direction = pass directionally
exact loader/DSO capture API = fail
stdlib-extension DSO closure digest preimage/ownership = fail
complete revised procedure manifest root/order = fail
procedure 65,536 cap versus embedded 16,777,216 capture = fail
unique ACK v4 and descriptor field uniqueness = pass
durable projection field count/nested descriptors = pass directionally
projection 29,696 + 1,867 = 31,563 cap arithmetic = pass
actual-preflight/G11BK field mapping = pass
safe-claim mirror whitelist/direct duplicate zero = pass
public private_key_fd_attestation zero = pass
grant SHA guardian/claim/postcrash recomputation = pass
actual READY/ARM/ACK v4 comparison = pass
RESULT exact four-field mapping = pass
retained exact 26-root/21-frame chain = pass
G11BJKN independent decision = fail closed
G11BJKP authorization = false
G11BJKQ authorization = false
```

## Required correction set

A passing successor must at minimum:

1. remove the impossible assertion that a guardian post-close enumeration
   failure always prevents a publisher claim, or add a new exact causal signal;
   retain direct-close EOF and WNOHANG liveness as the actual claim gate;
2. name and freeze the exact in-process API that exposes original exec argv and
   argv[7] bytes under `python -c`, including type/order/encoding/error behavior;
3. define a non-self-referential guardian-entry authority: either hash bytes
   that do not contain their own digest with an exact exclusion/domain frame, or
   deliver the expected length/SHA through a separately frozen external channel
   that is not part of the hashed literal;
4. name the exact loader/DSO enumeration API and namespace, deleted/anonymous/
   duplicate policy, canonical path/loader-token extraction, and resnapshot
   equality procedure;
5. define `dso_closure_sha256` with one exact domain/preimage and state whether
   it is process-wide or per-extension transitive authority;
6. publish one complete procedure-v3 root/descriptor order containing every new
   entry/module/DSO/count/digest and inherited identity/startup/spawn/guardian/
   cleanup field;
7. make complete procedure cap composition explicit: raise/supersede the outer
   65,536 cap or reduce embedded arrays and prove the new total, with one
   unambiguous effective cap;
8. retain the now-passing fd normalization, pidfd poll, command open/action/
   pipe/stable-set contract, ACK v4, 31,563 projection proof, G11BK mapping,
   mirror whitelist, grant recomputation, actual packet comparisons, RESULT
   mapping, and unchanged 26/21 chain.

These are standalone pre-content corrections. No implementation may select an
argv/loader observation API, solve literal self-hashing, infer procedure field
placement, or choose cap precedence.

## Privacy, access accounting, and rollback

This record contains only committed documentation identities, public protocol/
schema/fd/module field names, abstract API/manifest findings, public cap
arithmetic, and content-free counters. It contains no eligible frozen content or
new metadata, actual eligible size, source/test content, fixture, artifact/
fixed-input value, raw guardian literal, raw argv, module/DSO values, runtime fd/
pid/pidfd/address/nonce, private key, raw packet/output, chat/private identifier,
prompt, URL, secret, search evidence, or model output.

Observed G11BJKO operations:

```text
necessary committed research documents consulted = 3
Git documentation identity operations = 4
eligible frozen metadata/content/actual-size queries = 0 / 0 / 0
source/test content reads = 0 / 0
fixture/artifact/fixed-input content reads = 0 / 0 / 0
executable/OpenSSL identity or execution = 0 / 0
owner/launcher/bootstrap/publisher/guardian execution = 0 / 0 / 0 / 0 / 0
socket/pidfd/posix_spawn/runtime operations = 0 / 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
network/model/QQ operations = 0 / 0 / 0
source/test modifications = 0 / 0
new research documents = 1
stage/commit operations = 0 / 0
```

Pre-existing unrelated worktree state was not opened, modified, staged, or
included in this record.

While uncommitted, rollback is deletion of this one G11BJKO document. G11BJKN
remains committed failed close/fd/manifest durable-grant correction evidence.

## Known limitations and next gate

This is a documentation-level protocol completeness check. It did not execute
Python/OpenSSL/platform APIs or inspect implementation/source/tests/eligible
data. The check does not claim that the candidate fd/spawn/OpenSSL contract is
supported; it establishes only which parts are internally specified and where
documentation still requires choices or contains contradictions.

Next gate:

```text
authorized after a G11BJKO documentation commit = new standalone pre-content correction only
G11BJKP correction anchor = unauthorized
G11BJKQ implementation = unauthorized
G11BJKR implementation check = unauthorized
G11BJKS implementation anchor = unauthorized
G11BJKT source/test freeze = unauthorized
G11BJKU freeze check = unauthorized
G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may rely on ordinary `sys.argv` as the original `-c` exec
vector, embed an unframed literal digest inside its own preimage, choose a
loader/DSO capture or closure hash, invent procedure-v3 root placement, or choose
between incompatible procedure/module caps. It may not advance before a new
correction passes an independent check.

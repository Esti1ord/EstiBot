# Phase-17G11BJKM V4 development frozen-test provenance asymmetric-session durable-grant posix-spawn independent check

## Independent-check decision

Committed G11BJKL fails this independent asymmetric-session durable-grant
posix-spawn check.

G11BJKL closes important G11BJKK findings directionally:

- CLOSE0 chooses a publisher-first write-half shutdown and avoids the former
  symmetric EOF deadlock;
- 49/66 and 51/68 address lengths and a no-fallback `os.getrandom` loop are
  explicit;
- pidfd API/flags/checkpoints, clean-startup audit-zero intent, legal-looking
  `os.posix_spawn` keyword domains, three OpenSSL argv vectors, numeric parent
  fds, pipe I/O/deadlines, packet caps, a durable grant projection, actual
  READY/ARM/ACK comparison, RESULT mapping, and the unchanged 26/21 chain are
  substantially more concrete.

Material contradictions and implementation choices remain:

1. guardian calls `shutdown(SHUT_WR)` before its final session-0 close and
   post-close absence proof, so publisher EOF can arrive before the facts the
   document says it causally proves;
2. fixed-fd normalization does not freeze `os.dup2(..., inheritable=False)`,
   producing branch-dependent CLOEXEC state, and pidfd polling omits the exact
   registered event mask;
3. SIGN requires fd11 listener absent before spawn but the sign file-action
   suffix closes fd11, creating an exact EBADF risk; nonblocking pipe status is
   also inherited by child stdio and parent pipe cleanup remains incomplete;
4. clean-startup/import/audit and procedure/channel manifests still contain
   incomplete “actual value” surfaces, while ACK root inheritance conflicts
   with its new descriptor;
5. durable projection coverage is directionally broad, but nested value schemas
   and cap composition are incomplete and the exact-zero direct-duplicate rule
   contradicts the safe-claim root that repeats inherited fields outside the
   projection.

These are protocol-level defects. Actual platform/OpenSSL support may properly
remain for implementation checking, but API call construction, fd presence,
flags, causal gates, schemas, and authority mapping may not.

```text
G11BJKL independent decision = fail closed
G11BJKN correction-anchor authorization = false
G11BJKO bootstrap implementation authority = false
G11BK/G11BL/G11BM/G11BN runtime authority = false
eligible fixed metadata/content authority = false
```

G11BJKL remains committed failed correction evidence. A new standalone
pre-content correction and a later independent check are required.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11BJKL completely freezes asymmetric
session causality, random/pidfd semantics, clean startup and audit-zero trust,
legal direct os.posix_spawn calls, fixed fd/file-action/pipe/wait behavior,
manifest/packet/cap bytes, durable inherited grant authority, actual packet
digests, RESULT mapping, and the retained 26-root/21-frame postcrash chain
```

Hypothesis:

```text
G11BJKL may pass at documentation layer only if every close fact precedes the
EOF used as its gate, every listed file-action fd is guaranteed open, parent
normalization fixes CLOEXEC/status flags, every Python API value and nested
manifest byte is determined, and guardian/claim/postcrash reconstruct one
noncontradictory complete authority projection
```

Scope was limited to committed G11BJKL, committed G11BJKK, necessary committed
inherited grant/root/frame records, and Git documentation identities. This gate
did not test whether the pinned platform or OpenSSL actually supports the frozen
candidate. No eligible frozen content or actual size was queried. No source,
test, fixture, artifact, fixed input, executable, OpenSSL, network, model, or
runtime evidence was read or executed.

No owner, launcher, bootstrap, publisher, guardian, evaluator, socket, pidfd,
posix-spawn, pytest, compile, coverage, or cryptographic command was run.

## Exact committed identity and ownership

```text
G11BJKK fail-closed independent-check commit =
  9cbe181fe582ed88ca3b47c58fcf1f7021c2d53c
G11BJKK parent =
  e16831ad74e9623e8aa62dbeeaa32ee3c9833e7d
G11BJKK document Git blob =
  b5455aaaac3a343ee786b0f5b7b1fbe933e8f73a

G11BJKL asymmetric-session durable-grant posix-spawn correction commit =
  a27fce2cd46668189cb352c56e2be47de43df8f0
G11BJKL parent =
  9cbe181fe582ed88ca3b47c58fcf1f7021c2d53c
G11BJKL document Git blob =
  99efebbc9dc20b4ad6bd4486605e38fefeb8cd1a
G11BJKL changed paths = exactly one added G11BJKL research document
```

G11BJKL is the direct one-path correction child of G11BJKK. Commit isolation and
ancestry pass.

## CLOSE0 and asymmetric session causality audit

The session-0 direction is no longer symmetric:

```text
publisher sends CLOSE0 and SHUT_WR
-> guardian validates CLOSE0 and reads publisher EOF
-> guardian proves no other local alias
-> guardian SHUT_WR and closes
-> publisher reads guardian EOF and closes
-> claim
```

Publisher produces the first EOF, so guardian cannot deadlock waiting for an EOF
that publisher is simultaneously waiting to receive. CLOSE0 also binds attempt
and actual ACK digest before disconnect. This fixes deadlock directionally.

## Material finding 1: publisher EOF does not prove guardian's later close fact

Guardian's exact stated order after its pre-close alias enumeration is:

```text
shutdown(SHUT_WR)
close current endpoint
prove endpoint/alias absence
```

Linux may expose peer EOF as soon as guardian successfully shuts down its write
half. Publisher can therefore read EOF, close locally, observe guardian not yet
waitable, and create claim before guardian executes its subsequent close and
post-close absence proof.

The document nevertheless says publisher EOF is causally downstream of
guardian's “write shutdown/last-endpoint close” and requires both disconnected
states before claim. That statement is false for the frozen order. Pre-close
proof that no alias other than the current endpoint exists is useful, but
post-shutdown close success and post-close absence are future facts relative to
the peer EOF.

An exact causal variant must either make close of the proven-last endpoint, not
an earlier `SHUT_WR`, generate publisher EOF, or weaken the claim gate to the
facts actually established before shutdown. It must also name the publisher API
used for “guardian still live/not waitable” without consuming or losing the
later exact guardian reap status.

Session 1 is locally gated by guardian's own accepted/listener close and absence
checks before spawn, so its high-level spawn causality can be correct even
though peer EOF precedes some publisher-local cleanup. Session 2 is gated by
guardian exit and publisher reap after both EOF directions, so its high-level
RESULT/exit/G11BN order is also deadlock-free. Their generic no-alias/terminal-
fd operations still need the exact fd fixes below.

Session-0 claim causality fails independently.

## Address and getrandom audit

The raw and unpadded base64url lengths are arithmetically correct:

```text
SIGN raw/base64url = 49 / 66
RESULT raw/base64url = 51 / 68
nonce raw/base64url/hex = 16 / 22 / 32
```

`os.getrandom(remaining, 0)` with retained positive short-read progress, EINTR
retry, exact total 16 bytes, zero/error stop, and no fallback is one coherent
documentation-layer contract. Per-attempt collision stops without regenerating.
This part passes.

## Pidfd lifecycle and poll audit

`os.pidfd_open(original_publisher_pid, 0)`, fixed namespaces/credentials,
positive peercred PID, fd12 normalization, repeated pre/post protocol/spawn/
cleanup checkpoints, child file-action close, and normal/failure close ownership
are substantially explicit. Empty timeout-zero poll results as the only live
state and any returned death/error event as fail closed is directionally valid.

The exact poll registration is missing. Python poll requires an event mask; the
document says only that pidfd is registered and records
`pidfd_live_poll_mask=0`, which describes the expected returned live mask, not
the requested registration mask. Default registration may include a broader
set than an explicit `POLLIN` death watch. Implementation must currently choose
the register call and requested bits.

Pidfd fd12 also inherits the normalization/CLOEXEC contradiction below. Until
both are fixed, its child noninheritance and flag checks are not exact.

## Clean startup and audit-zero trust-boundary audit

An absolute interpreter path, isolated/no-site flags, exact environment,
forbidden dynamic registration, explicit `os.posix_spawn` audit event, and exact
zero Python/native audit-hook registration are the right trust model. At this
documentation gate, pinned binary/startup identity may be a trust dependency;
actual support can remain for implementation checking.

The claimed complete startup/import bytes are still incomplete. The “one
reviewed literal entry token” is not given as an actual argv value or domain.
The 15-token imported-module list cannot be the complete loaded-module order of
a CPython process importing `json`, `hashlib`, `socket`, and their dependencies:
startup/frozen modules plus modules such as encodings and implementation
extensions are necessarily present. G11BJKL says only manifest-listed builtins,
Python modules, extensions, and DSOs are allowed, but does not enumerate the
complete actual lists it hashes.

Actual Python/libc/loader/DSO hashes may legitimately be post-commit grant
values. Field labels saying they are actual 64-hex values do not define the
loaded-object discovery/order, literal entry identity, or complete module set
that makes audit-hook zero a closed startup fact. Unexpected-hook failure cannot
be checked “before claim” if the protocol has no complete preclaim observation
or trusted static manifest for those hooks.

The audit/startup direction passes; manifest completeness fails.

## os.posix_spawn keyword and OpenSSL argv audit

The proposed keyword value domains are documentation-layer coherent:

```text
setpgroup=None
resetids=False
setsid=False
setsigmask=()
setsigdef=ascending catchable signals
scheduler=None
```

They distinguish booleans, `None`, empty tuple, and signal tuple rather than
using one invalid disabled value. Removing SIGKILL/SIGSTOP from the default set
is directionally correct. The exact parent saved-mask restoration must also run
on spawn failure, not only after “successful spawn”; current failure wording is
not fully total, but no invalid keyword shape was found.

The three absolute OpenSSL argv vectors form a self-consistent candidate syntax
contract: keygen writes DER to `/proc/self/fd/3`, extract reads DER and emits DER
public key, and sign reads payload stdin and emits a raw signature. Environment
and argv contain no optional alternative. Whether the pinned OpenSSL build
accepts this exact Ed25519/DER/raw behavior is correctly deferred to the future
implementation check and is not a reason to fail this documentation gate.

The spawn call nevertheless fails on the fd/file-action contract below.

## Material finding 2: fd normalization leaves CLOEXEC branch-dependent

Raw key, listener, pidfd, session, pipe, and `/dev/null` fds are acquired with
CLOEXEC semantics and relocated to fixed parent targets 10-26. The relocation
is written only as:

```text
dup2(raw, target)
```

Python `os.dup2` has an explicit inheritable argument and its default does not
preserve a source fd's CLOEXEC state when creating a different target. The two
declared branches therefore differ:

```text
raw == target: original FD_CLOEXEC state retained
raw != target: target inheritable state depends on unspecified/default dup2 call
```

This contradicts one exact flag check for normalized SOCK_CLOEXEC sockets,
pidfd, memfd, pipes, and `/dev/null`. It also makes accidental exec
noninheritance depend on kernel allocation history.

The protocol must freeze `os.dup2(raw, target, inheritable=False)` or another
exact flag-setting sequence for parent targets, recheck FD_CLOEXEC after every
branch, and separately rely on POSIX_SPAWN_DUP2 to create inheritable child
0/1/2/3. Parent normalization and child file actions have different intended
flag outcomes and cannot share an unstated default.

## Material finding 3: the SIGN file-action list closes a guaranteed-absent fd

Session correction 2 requires guardian to close SIGN accepted socket and SIGN
listener, then prove both identities and aliases absent before direct sign
`os.posix_spawn`.

The sign file-action suffix nevertheless includes:

```text
(POSIX_SPAWN_CLOSE, 11)
```

where fd11 is the SIGN listener. The same correction later says fd11 is closed
by the child file action. Both cannot be true. Under the spawn gate, fd11 is
guaranteed absent when the action list is constructed; a POSIX spawn close
action on an invalid descriptor can make the spawn fail with EBADF.

Keygen/extract can guarantee fds10-13 and 20-26 open because they occur while
session0, listener, key, pidfd, all pipe pairs, and devnull are present. Sign can
guarantee keyfd10, pidfd12, and 20-26, while fd13 and the connected session are
explicitly absent. Its fd11 action is the concrete mismatch.

The correction must choose one model:

- parent closes/proves fd11 absent and sign actions omit fd11; or
- fd11 remains open until spawn and the protocol withdraws the pre-spawn local-
  absence claim.

The intended no-listener-during-sign direction favors the first. Current action
tuples are not executable as one exact contract.

## Material finding 4: nonblocking pipe flags and parent pipe lifecycle are not closed

Every pipe is created with:

```text
O_CLOEXEC | O_NONBLOCK
```

POSIX_SPAWN_DUP2 preserves open-file status flags. Child fd0/fd1/fd2 therefore
inherit O_NONBLOCK from the selected pipe ends. OpenSSL may run before parent
has fed SIGN stdin or while output pipes temporarily have no capacity; a normal
read/write can return EAGAIN to OpenSSL. The parent selector loop cannot turn
the child's nonblocking stdio into blocking stdio.

An exact design must create blocking child pipe ends and apply nonblocking mode
only to the distinct parent read/write ends, or freeze another pre-exec-safe flag
mechanism. The current tuple/flag combination is not self-consistent with an
ordinary CLI child contract.

Parent closure is also described only as “child-only pipe ends” after spawn.
Because all three pipe pairs exist for every command, keygen has unused stdin/
stdout pairs, extract has an unused stdin pair, and sign uses all three pairs.
The exact parent close list, selector registration list, EOF owners, cleanup on
spawn failure, and final fixed parent fd set are not enumerated per command.
Retaining any unused write end can suppress EOF; closing the wrong normalized
end can break the child.

Deadlines, partial I/O, WNOHANG, TERM/KILL grace, and precedence are useful, but
“sanitized stderr policy”, selector error precedence, saved signal-mask restore
on every failure, and post-command topology remain semantic without these exact
per-command parent transitions.

## Procedure/channel manifest and packet-descriptor audit

The procedure/channel outer hash frame, ordered operation/state token arrays,
49/66 and 51/68 values, random/pidfd API names, session sequences, signal/fd
manifest references, packet descriptor shape, and READY nested checks are much
more concrete than G11BJKJ.

Several actual-value surfaces remain semantic:

- the complete startup/import/extension/DSO lists and literal entry argv value;
- exact hash preimages for environment, command vectors, version text, and
  `posix_spawn_manifest_sha256` nested in `openssl_identity`;
- the pidfd poll registration mask and exact fd flag/status projections;
- per-command parent pipe transitions and the terminal guardian fd set;
- field descriptors for the safe claim and every durable-projection nested
  value, especially publication-directory identity leaves;
- an exact definition of “sanitized stderr policy”.

The allowed-operation tokens such as `fd_normalize_enumerate`, `selector_io`,
and `shutdown_eof_close` still group multiple API calls and branch values that
the manifest does not enumerate. Since those grouped operations contain the
CLOEXEC, pipe, and close-order contradictions above, hashing the category token
does not bind the missing choices.

There is also an ACK schema inconsistency. Correction 12 says READY/ACK/RESULT
roots remain G11BJKJ, whose ACK carried
`guardian_authority_projection_sha256`. The new exact ACK descriptor instead
uses `grant_sha256` and schema v3. Changing to the recomputable durable grant
digest is reasonable, but the correction must explicitly supersede the old ACK
root rather than simultaneously retain it.

The high-level digest graph remains acyclic: projection precedes ARM, ACK
precedes CLOSE0/claim, claim precedes SIGN, and RESULT follows cleanup. Missing
nested bytes and contradictory roots, rather than self-reference, fail this
part.

## Packet and nested-cap arithmetic audit

The packet arithmetic is directionally closed:

```text
ARM: 32,768 projection + <=4,096 envelope < 65,536
SIGN: 113,822 stated worst case < 131,072
safe claim: 32,768 projection + <=16,384 envelope < 65,536
```

Base64url lengths for claim and payload are correct, and removing a second
projection copy from SIGN is coherent. READY/ACK/CLOSE0/RESULT caps are ample
for their listed fixed roots. No outer packet-cap contradiction like G11BJKJ's
8,192-inside-8,192 ARM remains.

The durable projection cap itself is not fully demonstrated. Listed nested caps
sum to 29,696 bytes:

```text
directory 8192 + bootstrap 4096 + pure 2048 + worker 4096
+ launcher 4096 + preflight 2048 + OpenSSL 4096
+ authorized 512 + within-cap 512 = 29,696
```

Only 3,072 bytes remain under the 32,768 projection cap for every projection
root key, schema/protocol, commits, attempt, SPKI, digests, boolean, path tokens,
quotes, punctuation, and nested-key embedding. It may fit for the intended fixed
values, but G11BJKL gives no exact worst-case sum and does not cap/type every
nested leaf needed to establish it. “Aggregate cap remains 32,768” is an
assertion until that arithmetic and nested descriptors are complete.

Packet root/type/domain directions pass; exact manifest/cap instantiation fails.

## Durable grant-authority coverage and recomputation audit

The new projection names the major inherited committed authority groups:

```text
actual preflight anchor commit/blob
attempt
publication directory map/digest
public SPKI/digest
procedure/channel/READY digests
OpenSSL identity
bootstrap identities
pure-owner, worker, launcher, and preflight identities
authorized test blobs and within-public-cap booleans
initial target absence
claim and receipt path tokens
```

It removes public `private_key_fd_attestation`, assigns an exact domain-separated
canonical digest, carries complete projection bytes in ARM and safe claim, and
makes `grant_sha256` that digest. Guardian can retain/recompute ARM bytes; the
committed claim can let postcrash verification recompute the same digest. This
closes the former hash-of-unwritten-grant architecture directionally.

The exact nested authority is not fully frozen. Publication-directory fields
name repository/task/research identities but do not enumerate the type/order/cap
of each identity leaf. Identity maps give key names and broad commit/blob/SHA
domains without a complete projection descriptor or exact origin/equality map.
`actual_preflight_anchor_*` is said to compare with retained static G11BK, but
the byte-for-byte mapping between inherited grant field names and the later
`g11bk_commit`/`g11bk_document_blob` 21-frame names is not explicitly stated.

Because those values define what “complete inherited authority” means, future
code must not infer their nested structures or rename mappings from prose.

## Material finding 5: safe-claim direct-duplicate zero rules contradict the root

Correction 13 says direct duplicate inherited grant fields outside the nested
projection have exact zero occurrence in safe claim/process/G11BL/G11BM, with
only the required five-digest mirror segment excepted.

The exact safe-claim root nevertheless directly repeats inherited projection
values beyond that exception:

```text
protocol_identifier
attempt_id
publication_signing_public_key_sha256
claim_path_token
receipt_path_token
```

Procedure/channel/READY are part of the five-digest mirror and are an explicit
exception; ARM/ACK are later facts. The five values above are not covered by the
stated only exception. Correction 14 narrows a later zero statement to selected
identity/directory/cap groups, but it does not supersede the broader Correction
13 zero rule.

Direct mirrors may be useful for routing and equality, but the protocol must
enumerate the complete allowed duplicate set, exact relative order, and equality
checks. It cannot simultaneously require zero and list the field in an exact
root.

`private_key_fd_attestation` exact zero is unambiguous and passes. Complete
direct-duplicate/claim-schema exactness fails.

## Actual packet digests, RESULT mapping, and 26/21 audit

Guardian receives complete safe claim, extracts the durable projection,
recomputes projection/grant/claim digests, compares retained ARM projection and
actual READY/ARM/ACK packet digests, and checks exact 21-frame claim SHA before
signing. The five-digest ordering after public-key digest is preserved in claim,
process line1, and G11BL projections. This closes the actual-packet comparison
directionally.

Only public-key digest, signed-payload SHA, signature algorithm, and signature
map from RESULT to existing G11BN positions. CLOSE0, cleanup, grant/projection,
session/random/peercred/pidfd/manifests, and five guardian digests have exact
zero occurrence in G11BN. The exact safe 26-key root, 21-frame payload, SPKI,
G11BM wrapper, limitations/checks, ancestry, and quarantine are retained.

RESULT mapping and 26/21 shape pass. Complete postcrash authority passage still
depends on resolving the projection nested-schema and safe-claim contradictions.

## Requested-point decisions

```text
CLOSE0 publisher-first EOF direction/no symmetric deadlock = pass
publisher claim after guardian shutdown-write = pass directionally
publisher claim after guardian final close/post-close absence = fail
session1 guardian local endpoint/listener absence before spawn = pass directionally
session2 cleanup-before-connect and exit/reap order = pass directionally
49/66 SIGN address arithmetic = pass
51/68 RESULT address arithmetic = pass
os.getrandom short/EINTR/zero/error/no-fallback contract = pass
pidfd_open PID/flags/namespace/checkpoints/close direction = pass
pidfd poll returned-empty live semantics = pass directionally
pidfd poll registration event mask = fail/omitted
clean isolated startup and audit-zero trust direction = pass
complete literal argv/import/extension/DSO startup manifest = fail
os.posix_spawn keyword API domains = pass directionally
parent signal-mask restore totality = fail/underspecified
OpenSSL argv document syntax candidate = pass directionally
fixed fd10-26 allocation direction = pass
parent fd normalization CLOEXEC consistency = fail
keygen/extract close-action fd presence = pass directionally
sign close-action fd11 presence = fail/EBADF risk
POSIX_SPAWN_DUP2 child 0/1/2/3 target direction = pass
child stdio blocking/status-flag contract = fail
per-command parent pipe close/register/cleanup topology = fail
deadline/feed/drain/wait/reap precedence direction = pass directionally
complete stderr/status/fd-restoration semantics = fail
procedure/channel outer preimages and high-level acyclicity = pass
every nested manifest actual value/preimage = fail
ACK retained-root versus v3 descriptor consistency = fail
ARM/projection outer capacity arithmetic = pass directionally
SIGN capacity arithmetic = pass directionally
safe-claim outer capacity arithmetic = pass directionally
32KiB durable-projection nested/root composition proof = fail
major inherited durable authority groups covered = pass directionally
grant SHA guardian/claim/postcrash recomputation architecture = pass directionally
complete nested grant projection field schemas/name mappings = fail
private_key_fd_attestation public exact zero = pass
safe-claim direct-duplicate exact-zero consistency = fail
actual READY/ARM/ACK and five-digest comparison = pass
RESULT four-field mapping = pass
G11BN live/projection/guardian exact-zero direction = pass
retained exact 26-root/21-frame shape = pass
complete postcrash authority chain = fail
G11BJKL independent decision = fail closed
G11BJKN authorization = false
G11BJKO authorization = false
```

## Required correction set

A passing successor must at minimum:

1. make publisher EOF causally follow guardian's final successful local session-
   0 close fact: remove the earlier EOF-producing shutdown or narrow the claimed
   gate, and freeze the non-consuming guardian-liveness/wait API;
2. define exact pidfd poll registration events and retain the empty-result/death-
   event interpretation and every current checkpoint/close;
3. normalize every parent fd with an explicit non-inheritable/CLOEXEC-preserving
   call and recheck both descriptor and status flags in raw-equals-target and
   relocated branches;
4. remove fd11 from sign file actions if the parent closes it before spawn, and
   prove every remaining CLOSE source is open for that exact command;
5. use blocking child pipe ends with nonblocking mode only on parent endpoints,
   then enumerate per-command parent close lists, selector registrations, feed/
   drain EOF owners, spawn-failure cleanup, signal-mask restoration, stderr
   acceptance, wait precedence, and final fd sets;
6. enumerate the complete clean-startup argv entry, loaded built-in/Python/
   extension/DSO order, audit-hook boundary, and every actual nested hash
   preimage rather than grouping choices under semantic operation tokens;
7. explicitly supersede ACK v2/root fields with one exact v3 root and provide
   complete descriptors for safe claim and every durable-projection nested leaf;
8. prove 32,768 projection composition with exact worst-case root/scalar/nested
   arithmetic and retain the passing ARM/SIGN/claim packet arithmetic;
9. state exact equality/name mapping for actual-preflight/G11BK fields and every
   inherited authority leaf used by guardian and postcrash verifier;
10. replace the contradictory direct-duplicate rule with one complete allowed-
    mirror list/order/equality contract while retaining public private-key-fd
    zero, actual READY/ARM/ACK comparison, RESULT mapping, and safe 26/21.

These are documentation prerequisites. Implementation checking may later prove
or reject platform/OpenSSL support, but it may not repair fd tuples, choose
flags/events, invent nested schemas, or reinterpret contradictory zero rules.

## Privacy, access accounting, and rollback

This record contains only committed documentation identities, public protocol/
schema/fd-token names, abstract platform/API findings, public authority field
names, and content-free counters. It contains no eligible frozen content or new
metadata, actual eligible size, source/test content, fixture, artifact/fixed-
input value, raw runtime fd/pid/pidfd/event/address/nonce, private key, raw
packet/output, chat/private identifier, prompt, URL, secret, search evidence,
or model output.

Observed G11BJKM operations:

```text
necessary committed research documents consulted = 4
eligible frozen content/actual-size queries = 0 / 0
source/test content reads = 0 / 0
fixture/artifact/fixed-input content reads = 0 / 0 / 0
owner/launcher/bootstrap/publisher/guardian/OpenSSL execution = 0 / 0 / 0 / 0 / 0 / 0
socket/pidfd/posix_spawn/runtime operations = 0 / 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
network/model/QQ operations = 0 / 0 / 0
context/spec content operations = 0 / 0
source/test modifications = 0 / 0
new research documents = 1
stage/commit operations = 0 / 0
```

Pre-existing unrelated worktree state was not opened, modified, staged, or
included in this record.

While uncommitted, rollback is deletion of this one G11BJKM document. G11BJKL
remains committed failed asymmetric-session durable-grant posix-spawn evidence.

## Known limitations and next gate

This is a committed-document protocol-completeness review. It intentionally did
not execute platform, Python API, OpenSSL, implementation, source/test, eligible
data, socket, pidfd, spawn, Git publication, crash, or postcrash checks. Actual
candidate support remains for a future authorized implementation gate only
after the documentation contract passes.

Next gate:

```text
authorized after a G11BJKM documentation commit = new standalone pre-content correction only
G11BJKN correction anchor = unauthorized
G11BJKO bootstrap implementation = unauthorized
G11BK/G11BL/G11BM/G11BN runtime work = unauthorized
eligible frozen metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may treat shutdown-generated EOF as proof of later close,
choose pidfd events or dup2 inheritable state, close absent fd11 in sign spawn,
pass nonblocking pipes as ordinary OpenSSL stdio, infer parent cleanup or loaded-
module lists, keep two ACK roots, invent durable nested schemas/cap arithmetic,
or both forbid and list direct safe-claim duplicates. It may not advance before
a new correction passes an independent check.

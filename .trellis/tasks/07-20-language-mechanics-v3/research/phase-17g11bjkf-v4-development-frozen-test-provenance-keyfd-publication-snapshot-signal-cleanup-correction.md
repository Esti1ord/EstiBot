# Phase-17G11BJKF V4 development frozen-test provenance keyfd-publication-snapshot signal-cleanup correction

## Correction decision and committed interval

Committed G11BJKE fails G11BJKD on retained-keyfd publication snapshots,
unreachable child-close acknowledgement, pre-close signal safety, and post-sign
cleanup outcomes incorrectly entering signed limitations. G11BJKF is a new
standalone pre-content correction. It is not an anchor, does not claim passage,
and grants no runtime, downstream, or eligible authority.

```text
G11BJKD failed correction commit = d5e173621a11cd17d1a56056fa1a03abba6ce125
G11BJKD document Git blob = 012b34c50bdf9564b70bff0deaec9bda7374e4bb

G11BJKE fail-closed independent-check commit =
  265dfa241f52080b97f207dd1010eb70e0edb9d1
G11BJKE parent = d5e173621a11cd17d1a56056fa1a03abba6ce125
G11BJKE document Git blob = 8708972e82f94e8487f3070468abfede5bd78a33
G11BJKE changed paths = exactly one added G11BJKE research document
```

```text
G11BJKE decision = fail closed
G11BJKF status = draft correction
implementation/runtime/downstream/eligible authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
make one retained private signing fd compatible with every G11BL/G11BM
publication snapshot, prove child close without an invented acknowledgement
channel, and ensure only facts known before signing enter signed G11BN fields
```

Hypothesis:

```text
superseded parent fd schemas, empty Git fd inheritance, pre-fork signal blocking,
success-path close causality, and cleanup-as-external-gate remove the remaining
fd, timing, and signed-future-fact cycles while preserving G11BJKD authority
```

This interval is documentation-only. It reads necessary committed research and
Git documentation identities. It does not access eligible frozen content or
actual size, source, test, fixture, artifact, fixed input, executable, OpenSSL,
network, model, or runtime evidence, and executes no project or test command.

## Correction 1: one superseding retained-keyfd parent snapshot

G11BJKF supersedes every inherited G11BL/G11BM P1, P2, directory-stage,
index/worktree, dirty-state, staging, Git-runner, and post-command parent fd
assertion that previously required exact `{0,2}` while the signing key remained
live.

From successful keygen stabilization through signed-payload construction and the
single sign child terminal reap, every quiescent parent snapshot is exactly:

```text
{0, 2, keyfd}
```

`keyfd` is one private protocol fd. Its raw integer, proc-fd token, device,
inode, serialized size, offset, and identity are never public. Public evidence
may state only exact booleans/digests such as key capability present, unique,
private, noninherited-by-Git, and identity-stable.

The parent is single-threaded. At every quiescent boundary it enumerates all
open fds and requires exactly stdio 0/2 plus the same unique memfd identity.
Stdin 0 and stdout 1 retain the inherited closed/absent rules; no incidental fd
is tolerated. Before and after every directory or Git transient, the parent
rechecks:

```text
keyfd is open in parent
keyfd is the same memfd identity
keyfd has no alias in parent
keyfd mode/type/size are unchanged for that stage
no unexpected fd is open
```

Identity mismatch, alias, disappearance, size/mode mutation, fd reuse, or extra
descriptor stops without signing or publication progress.

Fork/runtime supervision is one separately frozen transient interval. Starting
from `{0,2,keyfd}`, the parent may add only the inherited exact gate ends,
stdout-capture ends, process-evidence writer, and bounded spawn/wait runner fds
at their specified substage. Their direction, owner, inheritance, close order,
and post-reap evidence writes remain exact. After terminal child reap and durable
process lines two/three, every gate/capture/process/spawn transient is closed and
the parent must re-establish `{0,2,keyfd}` before G11BL P1 begins. No runtime
pipe or process writer may leak into a directory walk or Git child.

## Correction 2: exact directory and P1/P2 transient boundaries

All G11BL/G11BM component-wise directory walks begin and end at the stable
`{0,2,keyfd}` snapshot. During a walk, the only permitted additions are the
inherited exact ordered nofollow root/component dirfds and, only at the frozen
stage that requires it, one exact target file fd. Each transient fd is distinct
from 0, 2, and keyfd, has the inherited exact type/flags/mode/identity, and is
closed in reverse ownership order.

Exact directory boundary sequence is:

```text
verify stable {0,2,keyfd} and unique key identity
-> open only the stage's frozen ordered dirfd/filefd set
-> perform the one bounded metadata/open/read/write/fsync operation
-> close every transient with exact success
-> verify restored stable {0,2,keyfd} and unchanged unique key identity
```

P1 pre-publication, P2a, P2b, G11BL artifact selection, G11BM document creation,
index/worktree comparison, and publication-directory revalidation all use this
same schema. No older `{0,2}` assertion remains authoritative before signing.
Transient close failure, ambiguous close, retained alias, reordered component,
or failure to restore the stable set is an external stop.

The private key fd attestation digest is bound into each private P1/P2 snapshot;
public projections reveal only the stable-set class and equality booleans. P1/P2
never read, map, seek, truncate, or reopen keyfd.

## Correction 3: every G11BL/G11BM Git child inherits no fd

Every Git subprocess before signing uses:

```text
close_fds = True
pass_fds = ()
```

Git stdin/stdout follow the inherited closed or bounded pipe contract; stderr is
bounded/sanitized. The private key fd is CLOEXEC and is not deliberately passed.
No `/proc/self/fd/keyfd` token appears in Git argv, environment, cwd, config,
stdin, or output.

Immediately before Git spawn, parent state is exact `{0,2,keyfd}` and the unique
memfd identity is reverified. Parent-only Popen/exec-error/capture fds may exist
only inside the frozen spawn/wait interval, must be distinct from keyfd, and are
closed before the post-command snapshot. The exact Git child is terminally
reaped before repository inspection. Immediately afterward the parent requires
restored `{0,2,keyfd}`, same key identity, no alias, no Git locks, and the
inherited stable-HEAD/index/worktree checks.

The same rules cover all read-only and mutating Git commands for G11BL/G11BM:
status/index/tree/blob checks, add, write-tree-equivalent checks, commit, lost-
status verification, and any fixed identity query. Unknown child state, ECHILD
without retained terminal status, timeout/KILL-grace failure, unexpected fd,
keyfd inheritance, lock race, or failure to restore the stable set stops. No Git
command restarts a possibly completed commit.

## Correction 4: signing-to-G11BN fd transition

The single OpenSSL sign child retains G11BJKD's exact private-key runner:
`close_fds=True`, deliberate `pass_fds=(keyfd,)`, fixed proc-fd token, exact
payload stdin, bounded 64-byte signature stdout, terminal reap, and pre/post
memfd identity/no-alias checks.

After a valid signature is retained, the parent must complete all three cleanup
gates in order:

```text
complete zero pwrite over exact serialized length
ftruncate(keyfd, 0)
close(keyfd) with unambiguous success
```

No optional seal operation exists in the success protocol. After close, the
parent proves no alias/reuse remains and exact quiescent fd set is restored to:

```text
{0, 2}
```

Only this complete transition authorizes G11BN file construction/staging/Git
publication. G11BN uses the original inherited `{0,2}` P1/P2/directory/Git
snapshots and every Git child still has `close_fds=True`, `pass_fds=()`.

Overwrite, short write, truncate, close, alias-absence, or `{0,2}` restoration
failure is a post-sign external terminal stop. It publishes no G11BN, performs
no second signing, creates no new key/attempt, and does not retry cleanup as an
authorization path.

## Correction 5: no close acknowledgement channel exists

G11BJKF deletes all G11BJKD authority based on an existing private child-close
channel or close acknowledgement. No close-ack pipe, reverse gate message,
stdout marker, hidden fd, sidecar, prefork callback, or parent-received close
attestation exists or is added.

The gate remains parent-to-child. Child stdout remains reserved for its exact
public runtime capture. Process evidence remains parent-owned. These channels
are not repurposed.

Process line one is durable before fork and therefore contains only the exact
prefork policy projection:

```text
private_signing_key_fd_close_required = True
private_signing_key_fd_close_state = pending
```

It never states or implies that close already occurred. No claim, prefork
attestation, or process line-one digest contains a post-fork close result.

## Correction 6: pre-fork signal mask makes close the first child protocol action

Before fork, the literal parent proves it is single-threaded and has no registered
Python or native at-fork callback outside the reviewed protocol. It obtains the
pinned platform's exact signal set and defines:

```text
catchable_signals = valid_signals - {SIGKILL, SIGSTOP}
```

The parent saves its exact current mask, then uses the pinned pthread signal-mask
operation to block every catchable signal. It verifies the resulting full block
before fork. Failure to enumerate, block, or verify stops before fork.

The child inherits the blocked mask. Before resetting handlers, restoring a
runtime mask, touching the gate, opening source, invoking loader/bootstrap,
writing stdout, or executing any other protocol action, the child calls exactly:

```text
close(keyfd)
```

Unambiguous close success is the sole continuation edge. Close error or
EINTR-ambiguous result immediately takes the distinct pre-bootstrap failure
branch and calls `os._exit(74)`. No handler can run while keyfd remains open
because all catchable signals are still blocked.

After close success, the child verifies keyfd/aliases absent, resets every
catchable signal handler to the exact frozen child handler map, and restores the
exact frozen child runtime mask. Any reset/mask/enumeration failure takes the
same pre-bootstrap exit-74 branch. Only after all three steps may it touch gate,
loader, source, bootstrap, stdout, worker, or launcher.

After successful fork return, the parent restores and verifies its exact saved
parent mask before normal supervision. Parent restore failure closes the gate,
terminates and terminally reaps the child under the inherited bounded policy,
then stops; it cannot publish success.

## Correction 7: close-before-gate is proved causally after reap

No runtime success path bypasses child keyfd close, alias absence, handler reset,
or child-mask restoration. The reviewed literal control-flow graph has one
continuation edge from those gates to gate/loader/runtime, and a distinct direct
exit-74 pre-bootstrap failure branch.

The parent makes no close-success claim while the child is live. It first
terminally reaps the exact child and classifies its retained status. Only exact
normal runtime success under the inherited terminal result contract may project
close-before-gate causality into post-reap process evidence lines two/three:

```text
private_signing_key_fd_close_required = True
private_signing_key_fd_close_before_gate_control_flow = verified
private_signing_key_fd_close_evidence_basis = reviewed_path_and_reaped_runtime_success
```

This projection means the successful control-flow path could not be reached
without close; it is not a child acknowledgement or direct close receipt. Exit
74, any other nonzero exit, signal, timeout, kill, unknown status, ECHILD without
retained terminal status, malformed runtime evidence, or ambiguous branch never
projects close success and cannot reach successful G11BL/G11BM/G11BN.

Line one remains unchanged and pending. Lines two/three are parent-written only
after reap and bind the exact child outcome, process evidence digest, and
attempt. They contain no raw fd number or private memfd identity.

## Correction 8: limitations are fixed before signing

G11BN `limitations` is the exact ordered value known before signed-payload
construction:

```json
["Private-key cleanup is capability disposal and does not claim forensic erasure.","G11BN publication requires complete zero-overwrite, truncate, close, alias-absence, and parent-fd restoration success."]
```

It is canonicalized with the one frozen JSON encoder and bound through the exact
`limitations_sha256` 21-frame field. No runtime cleanup outcome, errno, stage,
success/failure flag, retry count, or diagnostic may alter this value.

Because cleanup happens after signing, its result is not signed. Complete cleanup
is instead an external publication gate. Any zero-overwrite, truncate, close,
alias, or fd-restoration failure stops before G11BN file creation and therefore
cannot produce a signed document whose limitations disagree with later facts.
There is no optional-seal outcome and no dynamic signed cleanup limitation.

The protocol continues to make no forensic-erasure claim about Python/OpenSSL
internal memory, allocator remnants, or kernel history. That static limitation
is true before and after the attempt.

## Correction 9: retained G11BJKD authority

The following G11BJKD directions remain exact and are not reopened:

- one committed literal performs static-only substitution, Phase-A in-memory
  grant construction, Phase-B revalidation, safe claim, runtime, and signing;
- no dynamic attempt/directory/public-key value enters executable template
  bytes and no outer keygen/substitution owner exists;
- memfd creation uses `MFD_CLOEXEC | MFD_ALLOW_SEALING`, exact anonymous private
  ownership/cap/mode, no parent read/map, pinned OpenSSL proc-fd runner, and
  unique identity/no-alias checks;
- public SPKI is exact RFC 8410 44-byte DER prefix plus 32-byte key, canonical
  59-character unpadded base64url, and SHA-256 over all DER bytes;
- attempt ID exactly binds G11BK commit/blob, directory digest, public-key digest,
  and inherited component identities; immutable grant, safe claim, process, and
  G11BL project the same values;
- G11BN is permitted only for safe claim plus committed G11BL; unsafe/no-G11BL
  G11BM stays failure/quarantined;
- G11BN retains the exact 26-key root and exact 21-frame order, with mandatory
  equal signed `attempt_evidence_commit == g11bl_commit`, exact safe
  `claim_sha256`, checks/limitations digests, and no own commit field;
- fresh/lost G11BN publication and postcrash verifier retain exact signature,
  G11BM wrapper/semantic digest, parent/path/tree/blob/ancestry/attempt/claim/
  directory checks and bare-G11BM quarantine.

The only superseded G11BJKD text is old `{0,2}` parent publication snapshots
before signing, invented child-close acknowledgement/projection, unblocked
pre-close signal ordering, optional seal, and dynamic cleanup limitation handling.

## Correction 10: complete live order

```text
static G11BK substitution/validation
-> single-threaded Phase-A keygen/SPKI/directory/in-memory grant/attempt
-> Phase-B revalidation and safe claim/process line1 pending-close policy
-> block all catchable signals; fork
-> child close keyfd first while blocked; reset handlers; restore child mask
-> parent restore saved mask; gate/loader/runtime; terminal reap
-> post-reap process lines2/3 causal close projection
-> G11BL P1/P2/Git under stable {0,2,keyfd}
-> G11BM construction/P1/P2/Git under stable {0,2,keyfd}
-> build exact fixed-limitations signed payload; sign once; terminal reap
-> complete zero-overwrite; truncate0; close; verify {0,2}
-> G11BN construction/P1/P2/Git under original {0,2}
-> downstream/postcrash exact signed safe-chain verification
```

Every transition is one-way. Preclaim failure consumes no attempt; after claim,
no new key, attempt, runtime, signature, cleanup authorization retry, or unsigned
G11BN is allowed.

## Correction 11: superseding topology

| phase | direct parent | exact changed paths |
| --- | --- | --- |
| G11BJKF fd/signal/cleanup correction | G11BJKE | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkf-v4-development-frozen-test-provenance-keyfd-publication-snapshot-signal-cleanup-correction.md` only |
| G11BJKG independent check | G11BJKF | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkg-v4-development-frozen-test-provenance-keyfd-publication-snapshot-signal-cleanup-independent-check.md` only |
| G11BJKH correction anchor | G11BJKG, only if pass | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkh-v4-development-frozen-test-provenance-keyfd-publication-snapshot-signal-cleanup-anchor.md` only |
| G11BJKI bootstrap implementation | G11BJKH | `qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_bootstrap.py`; `tests/test_language_mechanics_v4_frozen_test_provenance_bootstrap.py`; `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjki-v4-development-frozen-test-provenance-bootstrap-owner-implementation.md` |
| G11BJKJ implementation check | G11BJKI | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkj-v4-development-frozen-test-provenance-bootstrap-owner-implementation-independent-check.md` only |
| G11BJKK implementation anchor | G11BJKJ, only if pass | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkk-v4-development-frozen-test-provenance-bootstrap-owner-implementation-anchor.md` only |
| G11BJKL source/test freeze | G11BJKK | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkl-v4-development-frozen-test-provenance-bootstrap-owner-source-test-freeze.md` only; source/test unchanged |
| G11BJKM freeze check | G11BJKL | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkm-v4-development-frozen-test-provenance-bootstrap-owner-freeze-independent-check.md` only; source/test unchanged |

G11BK remains preflight/literal procedure authority; G11BL safe runtime evidence,
G11BM runtime result/failure, and G11BN signed safe-publication verification.
Exact endpoint/phase tokens and full paths are compared, never prefixes.

## Independent test requirements

Future independent invented tests must cover at least:

- every superseded P1/P2/directory/index/worktree/staging/Git snapshot under
  stable `{0,2,keyfd}`, private attestation binding, transient additions/closure,
  exact restoration, key identity stability, alias/reuse/mode/size/fd mutants;
- all G11BL/G11BM Git commands with `close_fds=True`, `pass_fds=()`, child fd
  inspection proving no keyfd, parent Popen transient boundaries, terminal reap,
  lost-status reuse, lock/HEAD/index/worktree races, and restored parent set;
- sign-child deliberate keyfd inheritance followed by complete overwrite/
  truncate/close/alias-absence `{0,2}` transition, and G11BN original-snapshot
  publication only after complete success;
- proof no close-ack/private channel exists, no stdout/gate reuse, exact line-one
  required/pending projection, and rejection of any prefork close-success field;
- single-thread proof, valid/catchable signal enumeration, full pre-fork block,
  inherited child mask, close as first protocol action, close/EINTR exit74,
  alias absence, handler reset, child-mask restore, parent-mask restore, and all
  signal/fork/kill/unknown failure branches;
- reviewed control-flow graph mutants that bypass/reorder close, reset, mask,
  gate, or loader; post-reap line2/3 projection only for exact reaped runtime
  success; no projection for 74/nonzero/signal/timeout/kill/ECHILD/ambiguous;
- exact fixed limitations value/canonical digest before sign, and proof that
  cleanup success/failure cannot mutate signed bytes; overwrite/short-write/
  truncate/close/alias/fd-restoration failure always produces no G11BN and no
  resign/retry; optional-seal path must be absent;
- retained one-literal in-memory grant, exact memfd/OpenSSL, safe-G11BL-only
  26-root/21-frame G11BN, exact 44-byte SPKI, G11BM wrapper/semantic digest,
  fresh/lost/postcrash verification, unsafe quarantine, privacy, and all
  G11BJKG-M topology mutants.

Tests must prove the parent keeps exactly one private key capability while Git
inherits none, the child cannot reach gate with keyfd open or an inherited
handler active, no future cleanup outcome is signed, and G11BN publication is
possible only after cleanup restores exact `{0,2}`. Production helpers remain
forbidden as expected oracles.

## Privacy, safety, observability, and rollback

Public records may contain only public SPKI/signature/digests, safe claim/process
projections, public commit/blob identities, fixed limitations, bounded booleans,
sanitized endpoint tokens, and the content-free close-control-flow basis. They
contain no private key, raw keyfd, proc path, memfd identity, device/inode,
serialized private size, raw signal mask/status, raw OpenSSL/Git output, eligible
content, source/test content, fixture/artifact value, prompt, URL, secret, search
evidence, model output, raw chat content, or private identifier.

Cleanup failure is observable only as an external content-free terminal reason;
it is never inserted into signed G11BN. Signal/child failure records disclose no
raw signal set, handler, fd, pid, or wait status. Any uncertainty stops without
fallback, acknowledgement invention, key recovery, resigning, or unsigned
publication.

While uncommitted, rollback is deletion of this one G11BJKF document. Its commit
and document blob are unavailable until an authorized documentation commit and
are not prewritten. G11BJKE remains committed fail-closed evidence.

Observed G11BJKF documentation accounting:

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

## Known limitations and next gate

This correction specifies but does not execute fd enumeration, Git/Popen,
signal-mask, fork, child control-flow, cleanup, OpenSSL, signature, parser,
crash, or postcrash tests. It does not claim cleanup is forensic erasure. The
trust model still assumes the committed literal and pinned platform identities
are not compromised before safe claim.

Next gate:

```text
authorized after a G11BJKF documentation commit = G11BJKG independent correction check only
G11BJKF passing decision = not claimed
G11BJKH correction anchor = unauthorized pending passing G11BJKG
G11BJKI bootstrap implementation = unauthorized
G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may retain keyfd while asserting pre-sign parent `{0,2}`, pass
keyfd to Git, invent close acknowledgement, project close success before reap,
allow an inherited handler before child close, place cleanup outcomes in signed
limitations, publish G11BN after incomplete cleanup, reorder the 26-root/21-
frame chain, or advance before passing G11BJKG.

# Phase-17G11BJKE V4 development frozen-test provenance in-memory-grant private-key-fd independent check

## Independent-check decision

Committed Phase-17G11BJKD fails this independent in-memory-grant and private-
key-fd check. It closes several G11BJKC blockers in the correct direction:

- execution-created attempt, directory, and public-key values are no longer
  textually substituted into executable template bytes;
- one committed literal parent owns Phase-A grant construction through G11BN;
- the private memfd is explicitly admitted at fork and CLOEXEC is no longer
  mistaken for fork exclusion;
- memfd flags, cap, mode, unique ownership, OpenSSL pass-fd use, cleansing, and
  close semantics are substantially more exact;
- Ed25519 SPKI is reduced to one exact 44-byte RFC 8410 grammar;
- unsafe-claim/no-G11BL is excluded from G11BN;
- `attempt_evidence_commit == g11bl_commit` and the complete 21-frame signed
  safe-claim chain are frozen;
- G11BM wrapper, postcrash signature verification, and successor topology remain
  coherent.

Three independent contradictions remain fatal.

First, the parent must retain keyfd through G11BL and G11BM publication, but all
inherited P1/P2/Git snapshots require the parent fd set to be exactly `{0,2}`
before and after publication commands and directory stages. During those stages
the actual set necessarily includes keyfd. G11BJKD does not supersede the
publication snapshot schemas or prove Git receives no key while the parent
retains it.

Second, the bootstrap child's close result has no reachable return channel.
Existing pipes are parent-to-child gate and child-to-parent public stdout; there
is no private child-close acknowledgement pipe. More fundamentally, process
line one is durable before fork, so it cannot contain or wait for a post-fork
keyfd-close fact. The stated gate/process projection is causally impossible.

Third, dynamic cleansing failures are learned only after the one signing
attempt, but G11BJKD requires them to be retained in `limitations`, whose digest
is already part of the signed payload. Updating limitations would invalidate the
signature; signing again is forbidden and the key is then truncated/closed.
This is a post-sign fact signed too early.

An additional signal-safety gap exists: close is required before signal reset/
masking, so an inherited handler can run after fork while keyfd is still open
unless signals were blocked before fork. No such pre-fork mask gate is frozen.

```text
G11BJKD independent decision = fail closed
G11BJKF correction-anchor authorization = false
G11BJKG bootstrap implementation authority = false
G11BK/G11BL/G11BM/G11BN runtime authority = false
eligible fixed metadata/content authority = false
```

G11BJKD remains committed failed correction evidence. A new standalone
pre-content correction and independent check are required before an anchor.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11BJKD closes all six G11BJKC
blockers and gives one implementable grant/keyfd/fork/OpenSSL/signature/schema/
postcrash/topology chain without fd, causality, or signed-future-fact cycles
```

Hypothesis:

```text
G11BJKD may authorize only G11BJKF if keyfd is admitted in every parent
publication snapshot, child close is observably bound after fork without
rewriting prefork evidence, and every signed field is known before signing
```

Scope was limited to committed G11BJKD, committed G11BJKC and necessary earlier
committed protocol records, plus exact Git documentation identities. No
eligible frozen blob content was read and its actual size was not queried. No
source, test, fixture, artifact, fixed input, context/specification, executable,
OpenSSL, network, model, or runtime evidence was read or executed.

No owner, launcher, bootstrap, publisher, evaluator, pytest, compile, coverage,
or cryptographic command was run.

## Exact committed identity and ownership

```text
G11BJKC fail-closed independent-check commit =
  5da90af2d1c58775cb32b6179e1c71592e30682b
G11BJKC document Git blob =
  e136ada8edc6e101bf6d9207f644249fa89fde6c

G11BJKD in-memory-grant/private-key-fd correction commit =
  d5e173621a11cd17d1a56056fa1a03abba6ce125
G11BJKD parent =
  5da90af2d1c58775cb32b6179e1c71592e30682b
G11BJKD document Git blob =
  012b34c50bdf9564b70bff0deaec9bda7374e4bb
G11BJKD changed paths = exactly one added G11BJKD research document
```

G11BJKD is the direct one-path correction child of G11BJKC. Commit isolation and
ancestry pass.

## G11BJKC blocker 1: private memfd and fork topology

G11BJKD correctly states that fork inherits keyfd and explicitly adds it to the
parent prefork set. The child is required to close it before gate, loader,
bootstrap, stdout, worker, launcher, or any user-controlled work. This is the
right ownership direction and no longer relies on CLOEXEC.

The parent proves no aliases at fixed checkpoints; OpenSSL child aliases die at
terminal reap; child fd enumeration after close excludes keyfd. These are useful
mechanical invariants.

The fork topology is not closed because acknowledgement and publication states
remain inconsistent, as described in Material findings 1 and 2 below.

## Material finding 1: retained keyfd contradicts every inherited publication fd snapshot

Exact live order is:

```text
keygen before claim
fork/runtime
G11BL Git publication
G11BM file creation and Git publication
G11BN signing
keyfd cleanse/truncate/close
G11BN file/Git publication
```

Therefore keyfd is open during G11BL and G11BM P1/P2 work. The inherited
publication protocol requires:

```text
parent fd set = {0,2}
before/after every Git subprocess
at P2 directory-stage boundaries
before index/worktree/dirty snapshots
```

The actual set is at least `{0,2,keyfd}`. G11BJKD says Git never inherits keyfd
but does not supersede parent-set assertions, add keyfd to the admitted private
publication set, update `/proc/self/fd` checks, or bind the keyfd private
attestation into P1/P2 snapshots.

The conflict cannot be avoided by closing keyfd before G11BM commit because
G11BN's signed payload includes the final G11BM commit/blob and publication
checks. The key must survive that commit.

Required correction must redefine exact publication states as
`{0,2,keyfd}` plus documented transient Git/directory fds until signing, prove
`pass_fds=()` for every Git child, repeat unique-keyfd identity checks before and
after each publication command, and return to `{0,2}` only after mandatory
keyfd close. Every inherited P1/P2 test/schema must be superseded consistently.

## Material finding 2: child-close attestation has no channel and cannot enter process line one

G11BJKD requires the parent to receive a private child-close attestation before
gate/spawn/process evidence advances. The inherited fork topology has:

- a gate pipe from parent to child;
- stdout pipe from child to parent, reserved for exact B+LF capture;
- parent-only process-evidence writer;
- no child-to-parent private acknowledgement pipe.

Writing an acknowledgement to stdout would corrupt the exact capture. The gate
cannot carry data in the reverse direction. Process evidence is not child-owned.
No existing private control channel is defined.

There is also a temporal impossibility. Process line one `spawn_prepared` is
written, file-fsynced, and parent-fsynced before fork. A keyfd close occurs only
after fork. That fact cannot be projected into, or used to delay, the already
durable line one.

Required correction must add an exact bounded close-ack pipe to the prefork fd
set, define child write/parent read caps, deadlines, close/error states, and
process line-two/three projection, or rely only on reviewed child control flow
and attest the close after terminal wait. It may not invent an existing channel
or retroactively modify prefork evidence.

## Signal boundary before child close audit

The child close is described as the first trusted instruction and occurs before
signal reset/masking. On Python/Linux, a signal handler inherited from the
parent can run after fork at an interpreter checkpoint before or during the
close sequence. That handler would execute while keyfd is live in the child.

A passing protocol must block all catchable signals in the single-threaded
parent before fork, close keyfd in the child while the mask remains blocked,
reset handlers, then restore the exact child mask. Parent restoration and every
failure branch must be frozen. Alternatively it must prove the inherited parent
handlers are already all safe/default before fork. Current ordering does neither.

## G11BJKC blocker 2: keygen and dynamic grant owner

G11BJKD removes all execution-created placeholders and gives Phase A to the
already running committed literal. It constructs the directory map, keypair,
attempt ID, and immutable grant in memory without recompilation/re-exec or a
second template.

This closes the outer keygen/substitution owner cycle. Static substitutions are
restricted to identities knowable before execution. Direction passes.

The deep immutable tuple authority and separately materialized call projection
are coherent, provided exact canonical bytes/digest equality and no mutable
alias are tested later.

## Attempt-ID, grant, claim, and durable key binding audit

The attempt domain and NUL framing are exact. G11BK commit/blob, directory
digest, public-key digest, and ordered component identities are unambiguous.
Dynamic map/SPKI/attempt values live in one in-memory grant and safe claim/process
repeat their digests.

G11BL commits safe claim/process before G11BM/G11BN, so postcrash verification
can obtain the authorized public-key digest without template placeholders or
G11BN self-report. Direction passes for safe-claim branches.

`private_key_fd_attestation` remains private and need not be reconstructible
postcrash; its purpose is live ownership. Public projections must not imply the
impossible child-close timing identified above.

## G11BJKC blocker 3: memfd/OpenSSL lifecycle

G11BJKD freezes memfd flags, O_RDWR behavior, mode0600, regular/link0, cap4096,
offset/size, unique identity, no parent read/map, PKCS#8 DER, pass_fds, fixed
proc-fd token, stdio, terminal reap, no child mutation for extract/sign, and
both parent/child enumeration checkpoints.

This is implementable directionally. `/proc/self/fd/N` reopening under an
explicit pass-fd is compatible with a CLOEXEC parent fd because `pass_fds`
deliberately preserves that descriptor across the OpenSSL exec.

Remaining exact details include the fixed numeric alias selection and its
relationship to Popen internal/error/stdio fds, but collision rejection and
enumeration can close that in the future implementation check. It is not the
primary blocker once publication sets and child acknowledgement are corrected.

## Material finding 3: post-sign cleansing failures cannot enter the signed limitations

The G11BN signature covers `limitations_sha256`, which covers exact
`limitations`. The live order signs once, then performs overwrite, truncate,
optional seal, and close.

G11BJKD also says overwrite/truncate/seal failure is retained as a sanitized
limitation while close success may still allow downstream publication. Those
outcomes do not exist when the signed payload is constructed.

After signing:

- changing limitations changes `limitations_sha256`;
- changing that digest changes the 21-frame payload;
- the existing signature no longer verifies;
- signing again is forbidden and the key may already be truncated/closed.

Required correction must either make cleansing limitations static and
non-outcome-specific before signing, treat any dynamic cleanse/truncate failure
as an external stop with no G11BN, or move non-authority cleanup observations to
a separately authenticated mechanism that does not alter the signed payload.
It cannot sign a future result.

Mandatory keyfd close may remain an external gate: close failure correctly
prevents G11BN publication and need not appear in signed content.

## Realistic cleansing audit

Zero `pwrite`, truncate, optional post-truncate seals, mandatory close, alias
absence, no reopen, no retry, and explicit refusal to claim forensic erasure are
sound. Best-effort overwrite is correctly weaker than guaranteed erasure.

Subject to Material finding 3, the cleanup lifecycle passes directionally.

## G11BJKC blocker 4: unsafe/no-G11BL branch totality

G11BN is now restricted to committed safe-claim G11BL chains. Unsafe claim and
no-G11BL rows remain bare G11BM quarantine and cannot reach downstream success.

`g11bl_commit_or_none` becomes mandatory `g11bl_commit`;
`attempt_evidence_commit` and `g11bl_commit` are exact equal 40-hex;
`claim_sha256` comes from the safe committed claim; G11BM parent is exact G11BL.

This closes the undefined `claim_sha256`/None frame and unsafe-claim authority
gap. Direction passes.

Unsafe process/receipt/transport with a safe committed claim/G11BL may still
receive a signed failure G11BN; their key authority is the safe claim, which is
consistent.

## G11BJKC blocker 5: exact Ed25519 SPKI grammar

The literal 44-byte RFC 8410 grammar, exact prefix, 32-byte key, absent
parameters, bit-string unused-bits byte, DER lengths, total length, 59-character
base64url, and literal/OpenSSL agreement are fully specified.

This removes implementation-chosen generic ASN.1 authority. Direction passes.

## G11BJKC blocker 6: signed field equality and frame totality

The safe-claim G11BN root and 21-frame payload are exact. Mandatory equality of
`attempt_evidence_commit` and `g11bl_commit` is explicit, and unsafe/None branches
are excluded rather than ambiguously encoded.

All root fields remain directly signed, signed through canonical digests, or
verified derivatives. Signature recursion exclusions remain correct. No frame
omission or safe-branch schema ambiguity was found.

## G11BM wrapper and semantic digest audit

The exact machine wrapper, one canonical JSON line, schema/type/order checks,
cap+1 read, canonical re-encoding, and SHA over data bytes remain self-contained.
The signed G11BM blob also binds narrative outside the semantic wrapper.

This part passes.

## Historical signed and recomputed verification audit

Historical Git reap/exit/lock/HEAD/worktree checks remain signed attestations.
Parent/path/tree/blob/claim/attempt/directory/key/semantic facts are independently
recomputed postcrash. This division is sound once private-key exclusivity and
signed-payload timing are corrected.

The postcrash verifier's safe-claim chain and exact SPKI/signature checks prevent
an arbitrary author from lifting quarantine only if Material findings 1-3 are
closed.

## Fresh, lost, and postcrash G11BN audit

Fresh O_EXCL publication, same-live expected G11BN blob reuse after reaped Git
child, uncommitted postcrash no-read stop, and signed committed-child verification
remain non-self-referential.

Because G11BN is published after keyfd close, its own Git publication may use
the inherited `{0,2}` snapshots. The conflict is specifically the earlier
G11BL/G11BM publication while keyfd must remain open.

## Topology audit

The successor chain is internally consistent:

```text
G11BJKD correction
-> G11BJKE independent check
-> G11BJKF correction anchor
-> G11BJKG bootstrap implementation
-> G11BJKH implementation check
-> G11BJKI implementation anchor
-> G11BJKJ source/test freeze
-> G11BJKK freeze check
```

G11BJK* phases and G11BK endpoint remain exact distinct tokens/full paths. No
parent or path collision was found. Topology passes.

## Required correction set

A passing successor must at minimum:

1. supersede all G11BL/G11BM publication fd snapshots to admit exactly the one
   retained keyfd in the parent while forbidding inheritance by Git;
2. bind keyfd identity/alias checks before and after every P1/P2/Git command and
   restore `{0,2}` only after post-sign mandatory close;
3. add one exact child-to-parent close-ack channel or remove the impossible
   acknowledgement requirement and project close only at a causally valid
   process stage;
4. never place a post-fork close fact in prefork process line one;
5. block/reset signals so no inherited handler can run with child keyfd live;
6. remove dynamic post-sign cleansing outcomes from signed limitations, or make
   their failure an external no-G11BN stop;
7. retain one-literal Phase A/B ownership, exact attempt/grant/claim binding,
   memfd/OpenSSL lifecycle, realistic no-forensic-erasure claim, safe-claim-only
   G11BN, exact SPKI, 21 frames, wrapper, postcrash verifier, and topology.

These are pre-content requirements. G11BJKF cannot repair them as an anchor,
and no implementation may invent them later.

## Checks, decision, and named results

Allowed committed-document/Git checks establish:

```text
G11BJKD commit/parent/blob/one-path ownership = pass
G11BJKC -> G11BJKD direct ancestry = pass
dynamic textual placeholder removal = pass
one literal Phase-A/Phase-B owner = pass
attempt/grant/claim key-digest framing = pass
keyfd admitted at fork = pass directionally
CLOEXEC no longer used as fork proof = pass
child keyfd first-close direction = pass
child-close acknowledgement channel = fail
post-fork close projected into prefork line one = fail
pre-close signal safety = fail
G11BL/G11BM parent fd snapshots with retained keyfd = fail
Git no-keyfd inheritance proof under revised snapshots = fail
memfd flags/mode/cap/unique ownership = pass directionally
OpenSSL proc-fd/pass-fd runner = pass directionally
realistic no-forensic-erasure statement = pass
post-sign cleanup limitation signing order = fail
safe-claim/G11BL-only G11BN = pass
unsafe/no-G11BL exclusion = pass
exact 44-byte Ed25519 SPKI grammar = pass
attempt-evidence/G11BL equality = pass
21-frame safe-claim payload = pass
G11BM wrapper/semantic digest = pass
historical signed/recomputed split = pass directionally
fresh/lost/postcrash G11BN = pass directionally
endpoint/topology = pass
G11BJKD independent decision = fail closed
G11BJKF authorization = false
```

These failures are protocol contradictions or missing observable channels. No
source, test, eligible frozen object, actual-size query, executable, OpenSSL, or
runtime access is required to establish them.

## Privacy, access accounting, and rollback

This record contains only committed documentation identities, public protocol
names, abstract cryptographic/fd/causality findings, fixed public component
paths, and content-free counters. It contains no eligible frozen content or new
metadata, actual eligible size, source/test content, fixture, artifact/fixed-
input value, private key, raw fd/device/inode value, raw stdout, chat/private
identifier, prompt, URL, secret, search evidence, or model output.

Observed G11BJKE operations:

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

While uncommitted, rollback is deletion of this one G11BJKE document. G11BJKD
remains committed failed in-memory-grant/private-key-fd correction evidence.

## Known limitations and next gate

This is a documentation, private-fd, fork causality, signed-payload timing,
OpenSSL, postcrash-verification, and topology check. It does not execute any
runtime, cryptographic, source/test, or eligible operation.

Next gate:

```text
authorized after G11BJKE documentation commit = new standalone pre-content correction only
G11BJKF correction anchor = unauthorized
G11BJKG bootstrap implementation = unauthorized
G11BK/G11BL/G11BM/G11BN runtime work = unauthorized
eligible frozen metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may retain keyfd while still asserting parent fd `{0,2}`,
invent a child-close channel, project a post-fork fact into prefork evidence,
allow inherited signal handlers to run with child keyfd, or sign limitations
whose underlying cleanup outcomes do not yet exist.

# Phase-17G11BJKC V4 development frozen-test provenance signed-publication verification independent check

## Independent-check decision

Committed Phase-17G11BJKB fails this independent signed-publication verification
check. Ed25519 is the correct class of mechanism for preventing an arbitrary
one-path G11BN author from lifting bare-G11BM quarantine. The correction also
substantially improves payload framing, G11BM machine-wrapper extraction,
historical-versus-recomputed fact separation, safe base64url placeholders,
postcrash signature verification, and endpoint topology.

The proposed key lifecycle is not compatible with the frozen process topology.
The private key must exist before claim so its public digest can enter the
attempt/claim/process chain, and the same parent must retain the private memfd
until G11BN signing after child runtime. The parent performs `fork()` in between.
`CLOEXEC` does not prevent fd inheritance across fork, so the bootstrap child
necessarily inherits the private memfd unless it explicitly closes it. The
existing exact fork-time fd set does not include the key fd, while G11BJKB
claims bootstrap/worker/launcher never inherit it. Both claims cannot hold.

There is also an unresolved outer-owner cycle. The committed G11BK template
contains placeholders for the generated public key. Those placeholders must be
filled before the substituted literal template runs, but G11BJKB assigns key
generation to that same literal parent. Generating the key, retaining its memfd,
substituting the template, and then starting the literal parent requires a
separate pre-execution owner or a two-stage reviewed loader whose source/fd
handoff is not specified.

The signed schema is not total for the inherited unsafe-claim/no-G11BL branch:
`claim_sha256` and `attempt_evidence_commit` are required signed fields, but an
unsafe claim is never opened/hashed/staged and has no G11BL commit. Only
`g11bl_commit_or_none` is given an exact `None` encoding. The signature frames
therefore cannot represent every G11BM branch.

Finally, strict SPKI parsing is named but not frozen as an exact DER grammar/
length/parameter rule, and the downstream signature authority depends on a
claim projection even where no safe committed claim exists.

```text
G11BJKB independent decision = fail closed
G11BJKD correction-anchor authorization = false
G11BJKE bootstrap implementation authority = false
G11BK/G11BL/G11BM/G11BN runtime authority = false
eligible fixed metadata/content authority = false
```

G11BJKB remains committed failed correction evidence. A new standalone
pre-content correction and independent check are required before an anchor.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11BJKB gives one feasible one-time
Ed25519 authority, leak-free private-key fd lifecycle, branch-total signed
payload, self-contained semantic parser, safe grant substitution, and authentic
postcrash G11BN verification
```

Hypothesis:

```text
G11BJKB may authorize only G11BJKD if the private key can survive in the parent
without entering the bootstrap fork child, the public-key placeholders are
filled by an already reviewed owner, and every G11BM branch has exact signed
claim/evidence values
```

Scope was limited to committed G11BJKB, committed G11BJKA and necessary earlier
committed protocol records, plus exact Git documentation identities. No
eligible fixed content or new metadata was queried. No source, test, fixture,
artifact, fixed input, context/specification, executable, OpenSSL, or runtime
evidence was read or executed.

No owner, launcher, bootstrap, publisher, evaluator, pytest, compile, coverage,
or cryptographic command was run.

## Exact committed identity and ownership

```text
G11BJKA fail-closed independent-check commit =
  5846d583369cdc3d4f22050667fe4593262138c9
G11BJKA document Git blob =
  a67889b21c9cb0f2ccd1c63d996b954cef8cc810

G11BJKB signed-publication verification correction commit =
  c0ef152f05d774276fe5d231ff64759159bea06b
G11BJKB parent =
  5846d583369cdc3d4f22050667fe4593262138c9
G11BJKB document Git blob =
  d4ba770ddd81b14e83bf5250870d575557382e38
G11BJKB changed paths = exactly one added G11BJKB research document
```

G11BJKB is the direct one-path correction child of G11BJKA. Commit isolation and
ancestry pass.

## One-time Ed25519 authority audit

Generating a fresh key before claim, binding its public digest into attempt ID,
claim, and process line one, retaining the private capability only for the live
publisher, and signing G11BN after G11BM verification is a sound high-level
authority model.

The public key is never secret. Canonical SPKI base64url plus a signed/bound
digest gives downstream verification one stable authority token. A one-time key
also makes crash-before-G11BN permanently fail-closed without needing private
key recovery.

The authority is valid only if the exact private key that produced the bound
SPKI remains exclusively owned by the reviewed publisher. The fd/topology and
outer-owner findings below prevent that claim today.

## Material finding 1: private memfd cannot be absent from the bootstrap fork child

The lifecycle is:

```text
keygen before claim
parent retains private memfd
claim/process bind public digest
parent forks bootstrap child
child runtime completes and is reaped
parent signs G11BN using retained memfd
```

Linux fd inheritance on `fork()` copies every open descriptor into the child.
`FD_CLOEXEC` affects a later `execve`; it does nothing at fork. The bootstrap
child initially runs Python loader code without exec, so it receives the key fd.

Inherited G11BH/G11BJ* fork topology declares an exact open set containing
stdio, repository/evidence/process, stdout, and gate fds. It does not include a
private signing-key fd. G11BJKB does not supersede that set or add a child-close
step/attestation for the key fd, yet states that bootstrap, worker, and launcher
never inherit it.

Required correction must choose one implementable design:

- add the memfd to the exact parent fork set, require the child to close it as
  its first trusted instruction before any loader/bootstrap code, attest that
  close, and prove no dup/alias exists; or
- place signing authority in a separate already-reviewed process that never
  forks into bootstrap and exposes only a bounded sign-once channel with its own
  lifecycle; or
- use another OS primitive that actually prevents fork inheritance and is
  frozen/tested on the pinned platform.

Calling a fd CLOEXEC is not a solution. Until corrected, private-key exclusivity
and the exact fork fd set both fail.

## OpenSSL keygen fd and runner feasibility audit

Passing an already-open memfd through `pass_fds` to a terminally reaped OpenSSL
child and referring to it as `/proc/self/fd/N` is directionally feasible on
Linux. The child can reopen the memfd for key output/read while no pathname-
backed private file is created.

The protocol still needs exact details:

- the fixed child fd number/alias and collision rules with stdin/stdout/stderr,
  selector, exec-error, and protocol fds;
- exact memfd flags, access mode, initial size/offset, owner process, and size
  cap;
- proof every OpenSSL duplicate/reopened fd closes at terminal reap;
- keygen truncate/write/seek semantics and exact private-key format/cap;
- whether the parent ever maps/reads private bytes, and the exact mutable buffers
  eligible for cleansing;
- behavior when seals prevent overwrite, partial cleansing fails, or close is
  EINTR-ambiguous;
- child and parent fd enumerations before/after every crypto command.

Best-effort cleansing cannot be a success gate and cannot erase copies once held
inside an exited OpenSSL process, but terminal reap and final memfd close can
release the live capability. The protocol should state that secrecy relies on
process isolation and fd closure, not guaranteed forensic erasure.

## Material finding 2: key generation and public-key placeholder substitution have no single owner

The reviewed G11BK template is committed with public-key placeholders. The
actual SPKI/base64url/digest values do not exist until key generation. Therefore
key generation must occur before the final substituted template begins
execution.

G11BJKB also says the same literal parent/operator validates the crypto runner
and creates the keypair. If that parent is the substituted template process, it
cannot contain its own not-yet-generated public key values at startup.

An outer process could:

```text
load committed placeholder template
validate OpenSSL and generate key into memfd
extract public key
substitute directory/key values
compile/execute or spawn the final literal parent while retaining/passing memfd
```

But that outer loader becomes the owner of keygen, template identity,
substitution, private-fd handoff, and start of the trusted literal parent. Its
exact source/literal bytes, API, fd map, reap rules, and nonrecursive trust status
are not defined. The existing trusted external substitution operation did not
own an ephemeral private capability or start a second key-retaining stage.

Required correction must freeze one two-stage literal owner and prove exact
identity continuity from keygen through substituted parent, or remove runtime
public-key placeholders and bind the key through a separate durable preclaim
attestation that the already-running parent can create without self-modifying
its reviewed code.

## Public SPKI strict parsing audit

Canonical unpadded base64url, exact DER round-trip, digest equality, no trailing
bytes, and Ed25519 algorithm selection are correct requirements.

For an exact independent parser, the protocol should freeze the canonical
Ed25519 SPKI DER form: outer sequence, AlgorithmIdentifier OID 1.3.101.112 with
parameters absent, bit-string unused-bits byte zero, exactly 32 public-key bytes,
canonical DER lengths, exact total length, and no alternate BER/nonminimal form.
It must also state whether parsing is performed by reviewed literal code or by
the pinned OpenSSL runner and how disagreement is handled.

"Strictly parsed" without that grammar leaves authority acceptance dependent on
future implementation choice.

## Grant, attempt, and claim key binding audit

For branches with a safe committed claim, binding the public-key digest into the
grant, NUL-framed attempt ID, claim, process line one, G11BN, and decoded SPKI is
cryptographically sufficient under SHA-256 collision/preimage assumptions.

The unsafe-claim branch is not total. Unsafe claim is never opened, hashed, or
staged and has no G11BL. G11BN nonetheless requires signed fields
`claim_sha256` and `attempt_evidence_commit`. The schema defines exact `None`
only for `g11bl_commit_or_none`; it otherwise says commits/blobs are lowercase
40-hex and claim digest is lowercase 64-hex.

No exact value/frame is defined for:

```text
attempt_evidence_commit when no G11BL exists
claim_sha256 when unsafe claim content is forbidden to read/hash
```

The attempt ID may indirectly bind the public-key digest, but Correction 8
explicitly requires resolving a committed claim projection. That projection does
not exist for unsafe claim. A branch-specific public-key authority proof and
exact `None`/content-free values are required, or unsafe-claim G11BM must remain
bare/quarantined without G11BN.

## Safe placeholders and crypto-runner grant audit

Base64url-only replacement inside reviewed ASCII bytes-literal value contexts
closes raw JSON/code/shell injection. Directory JSON is encoded before
substitution, decoded once, cap-checked, canonicalized, and digest-verified.
The adjacent grant-root key segment and post-substitution template identity are
also much clearer.

This mechanism remains dependent on Material finding 2: the process that knows
the public key and performs substitution must be the same reviewed authority
that retains the private memfd. Otherwise public grant authority and signing
capability can be split or substituted.

The exact outer template cap and execution method after variable-length
substitution should also be frozen, but the replacement alphabet/context itself
passes.

## Signed G11BN schema and twenty-one-frame payload audit

The twenty-one direct frames are correctly counted and domain-separated. Root
fields omitted from direct frames are bound by signed digests or are verified
derivatives:

- SPKI bytes through signed public-key digest;
- publication checks through signed canonical digest;
- limitations through signed canonical digest;
- signed-payload SHA by recomputation;
- signature by Ed25519 verification.

G11BN commit identity is intentionally absent, avoiding self-reference. The
signature covers G11BM commit/blob/expected blob, attempt/evidence identities,
G11BK identities, directory/key/claim digests, semantic payload, check digest,
algorithm, and limitations digest.

No scalar omission or signature recursion was found in the safe-claim branch.
The no-G11BL/unsafe-claim value-domain gap above prevents total branch coverage.

Exact relationships must additionally require
`attempt_evidence_commit == g11bl_commit_or_none` for G11BL branches and exact
branch-specific None equality when absent. Both signed fields cannot vary
independently.

## G11BM machine wrapper and semantic digest audit

The wrapper is now self-contained and independently recomputable:

- exact start/fence/end bytes;
- exactly one canonical JSON line;
- cap+1 read;
- duplicate/CRLF/trailing/extra block rejection;
- exact ordered runtime root and types;
- fixed canonical encoder arguments;
- canonical re-encoding equality;
- semantic SHA over exact JSON data bytes.

Narrative Markdown is excluded from the semantic digest but the signed
`g11bm_document_blob` binds the complete committed document, so narrative cannot
be changed without signature failure. This closes G11BJKA's digest-framing
finding.

## Historical signed versus recomputed facts audit

It is correct to treat terminal reap, exit0, locks absent, HEAD stability, and
worktree consistency as signed historical attestations rather than later Git-
tree facts. Parent/path/tree/blob/ancestry/attempt/claim/directory and semantic
content are independently recomputed after restart.

This separation is sound if and only if the signing key authority was committed
before runtime and remained exclusive to the reviewed live publisher. The fd
and keygen-owner contradictions currently prevent that premise.

## Fresh, lost, and postcrash G11BN verification audit

Fresh one-path publication, same-live expected G11BN blob reuse after terminal
Git-child reap, uncommitted postcrash no-read stop, and signed committed-child
verification are conservative and non-self-referential.

An arbitrary author cannot forge a signature if the public key digest is already
authenticated and the private key remained exclusive. This directly fixes the
unsigned G11BN problem in principle.

Postcrash verifier use of pinned OpenSSL adds a local binary availability/
identity dependency. Binary updates quarantine old valid signatures by design.
No unsigned fallback is permitted. Direction passes subject to key authority and
exact SPKI parsing.

## G11BN rows and endpoint topology audit

G11BN remains the exclusive signed post-publication endpoint; bare G11BM stays
quarantined. Endpoint ownership among G11BK/G11BL/G11BM/G11BN is distinct.

The successor topology is internally consistent:

```text
G11BJKB correction
-> G11BJKC independent check
-> G11BJKD correction anchor
-> G11BJKE bootstrap implementation
-> G11BJKF implementation check
-> G11BJKG implementation anchor
-> G11BJKH source/test freeze
-> G11BJKI freeze check
```

G11BJK* phases and the later G11BK endpoint are distinct exact tokens/full
paths. No collision was found. Topology passes.

## Required correction set

A passing successor must at minimum:

1. reconcile the private signing memfd with the exact bootstrap fork-time fd set
   and prove immediate child close/no alias before untrusted loader work;
2. stop claiming CLOEXEC prevents fork inheritance;
3. freeze one reviewed two-stage owner for keygen, public-key substitution,
   private-fd continuity, and final literal-parent startup;
4. define exact memfd flags/cap/fd alias, OpenSSL reopen/seek behavior, child/
   parent enumeration, close, and realistic cleansing semantics;
5. freeze exact canonical Ed25519 SPKI DER grammar and parser authority;
6. give unsafe-claim/no-G11BL an exact signed value domain and public-key
   authority proof, or exclude it from G11BN verification;
7. require exact equality relationships between attempt-evidence and G11BL-or-
   None signed fields;
8. retain safe base64url placeholders, 21-frame domain separation, G11BM wrapper,
   signed historical/recomputed fact split, fresh/lost/postcrash verification,
   bare-G11BM quarantine, and endpoint topology.

These are pre-content requirements. G11BJKD cannot repair them as an anchor, and
no implementation may invent them later.

## Checks, decision, and named results

Allowed committed-document/Git checks establish:

```text
G11BJKB commit/parent/blob/one-path ownership = pass
G11BJKA -> G11BJKB direct ancestry = pass
one-time Ed25519 authority direction = pass
private memfd fork noninheritance claim = fail
private memfd exact fork-fd topology = fail
OpenSSL pass-fd/proc-fd feasibility = pass directionally
memfd flags/cap/close/cleansing closure = fail
keygen-to-placeholder owner continuity = fail
crypto-runner grant circularity = fail
base64url placeholder injection defense = pass
grant root/attempt key-digest direction = pass directionally
safe-claim public-key binding = pass
unsafe-claim claim/evidence signed value domain = fail
strict SPKI DER grammar/parser authority = fail
G11BN exact root direction = pass
twenty-one-frame payload closure for safe claim = pass
signature recursion exclusions = pass
attempt-evidence/G11BL equality relationship = fail
G11BM wrapper/semantic digest = pass
historical signed versus recomputed facts = pass directionally
fresh/lost/postcrash G11BN verification = pass directionally
signed arbitrary-author defense = pass only if key premise held
endpoint/topology = pass
G11BJKB independent decision = fail closed
G11BJKD authorization = false
```

These failures are protocol contradictions or missing authority bindings. No
source, test, eligible object, executable, or OpenSSL access is required to
establish them.

## Privacy, access accounting, and rollback

This record contains only committed documentation identities, public protocol
names, abstract cryptographic/fd findings, fixed public component paths, and
content-free counters. It contains no eligible fixed content or new metadata,
source/test content, fixture, artifact/fixed-input value, private key, private
runtime path, fd/device/inode value, raw stdout, chat/private identifier, prompt,
URL, secret, search evidence, or model output.

Observed G11BJKC operations:

```text
eligible fixed content/new metadata queries = 0 / 0
source/test reads = 0 / 0
owner/launcher/bootstrap/OpenSSL execution = 0 / 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
context/spec operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test modifications = 0 / 0
stage/commit operations = 0 / 0
```

While uncommitted, rollback is deletion of this one G11BJKC document. G11BJKB
remains committed failed signed-publication verification correction.

## Known limitations and next gate

This is a documentation, cryptographic-authority, private-fd, signed-payload,
semantic-parser, postcrash-verification, and topology check. It does not execute
OpenSSL, Git, path, loader, or eligible operations.

Next gate:

```text
authorized after G11BJKC documentation commit = new standalone pre-content correction only
G11BJKD correction anchor = unauthorized
G11BJKE bootstrap implementation = unauthorized
G11BK/G11BL/G11BM/G11BN runtime work = unauthorized
eligible fixed metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may rely on CLOEXEC to prevent fork inheritance, hide a
private key fd outside the exact topology, let an unfrozen outer process own
keygen/substitution, sign undefined no-G11BL values, accept an implementation-
chosen SPKI grammar, or authorize G11BN before the one-time key premise is
mechanically closed.

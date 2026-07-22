# Phase-17G11BJKD V4 development frozen-test provenance in-memory-grant private-key-fd correction

## Correction decision and committed interval

Committed G11BJKC fails G11BJKB on dynamic-placeholder ownership, private-key
fork inheritance, unsafe/no-G11BL branch totality, realistic cleansing, and exact
Ed25519 SPKI grammar. G11BJKD is a new standalone pre-content correction. It is
not an anchor, does not claim passage, and grants no runtime or eligible access.

```text
G11BJKB failed correction commit = c0ef152f05d774276fe5d231ff64759159bea06b
G11BJKB document Git blob = d4ba770ddd81b14e83bf5250870d575557382e38

G11BJKC fail-closed independent-check commit =
  5da90af2d1c58775cb32b6179e1c71592e30682b
G11BJKC parent = c0ef152f05d774276fe5d231ff64759159bea06b
G11BJKC document Git blob = e136ada8edc6e101bf6d9207f644249fa89fde6c
G11BJKC changed paths = exactly one added G11BJKC research document
```

```text
G11BJKC decision = fail closed
G11BJKD status = draft correction
implementation/runtime/downstream/eligible authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
make the committed G11BK literal itself the only owner of preclaim dynamic
grant construction while giving its retained one-time private-key fd one exact,
testable parent/child/OpenSSL lifecycle
```

Hypothesis:

```text
removing dynamic textual substitution, building an immutable grant inside the
reviewed literal, closing the inherited key fd as the bootstrap child's first
trusted action, and restricting signed G11BN to safe committed claims closes the
remaining Ed25519 authority cycle
```

This interval is documentation-only. It reads committed research/Git identities
only. It does not execute owner, launcher, bootstrap, OpenSSL, Git publication,
tests, or eligible fixed metadata/content.

## Correction 1: G11BK authorizes one procedure, not dynamic values

Post-commit textual substitution into the committed G11BK literal is restricted
to values already knowable before execution begins:

```text
actual G11BK commit
actual G11BK document blob
inherited component source/test/freeze/check identities
```

Their inherited exact ASCII placeholders, one-occurrence rules, reviewed
bytes-literal contexts, complete-template cap, and post-substitution length/
SHA-256 checks remain. No execution-created value is textually inserted.

The following old placeholders have exact occurrence count zero and no authority
in the superseding template, grant, attempt, claim, process, or runtime:

```text
ACTUAL_ATTEMPT_ID
ACTUAL_PUBLICATION_DIRECTORY_IDENTITIES_CANONICAL_JSON
ACTUAL_PUBLICATION_DIRECTORY_IDENTITIES_B64URL
ACTUAL_PUBLICATION_DIRECTORY_IDENTITIES_SHA256
ACTUAL_PUBLICATION_SIGNING_PUBLIC_KEY_SPKI_B64URL
ACTUAL_PUBLICATION_SIGNING_PUBLIC_KEY_SHA256
```

No alias, shortened token, environment variable, argv value, stdin value,
sidecar file, or second template may reintroduce them. The committed literal
authorizes the exact bounded procedure for producing dynamic values; it does
not pre-authorize particular directory, public-key, or attempt values.

After static substitution and exact template validation, one literal parent
starts and remains the owner through G11BN publication. It does not rewrite,
recompile, re-exec, or spawn a dynamically substituted second literal. This
removes the unfrozen outer keygen/substitution owner found by G11BJKC.

## Correction 2: two literal-owned phases

The running literal has two exact phases before normal publication.

### Phase A: preclaim grant-build

Before claim, the same literal parent:

1. verifies the pinned OpenSSL binary/runner identity;
2. creates the private memfd and one Ed25519 keypair;
3. extracts and validates the exact public SPKI;
4. captures the exact publication-directory identity map;
5. canonical-encodes and hashes the directory map;
6. computes the attempt ID from the collected grant-bound identities;
7. constructs the exact complete deep-immutable in-memory grant, including that
   attempt ID;
8. revalidates all constructed values without filesystem publication.

The authority representation is an exact ordered tuple of `(ASCII key,
validated immutable value)` pairs. Nested maps are likewise ordered tuples;
leaves are exact built-in bytes/str/int/bool/None values under their existing
schemas. Mutable dict/list/set, proxy with mutable children, subclass, duplicate
key, alternate order, post-freeze assignment, or rebuild with different values
stops. A call projection may be materialized only after canonical bytes/digest
equality and may not replace the frozen tuple as authority.

Exact new grant segment, after inherited `attempt_id` and before
`pure_owner_identities`, is:

```text
publication_directory_identities
publication_directory_identities_sha256
publication_signing_public_key_spki_b64url
publication_signing_public_key_sha256
openssl_identity
private_key_fd_attestation
```

These are runtime-built in memory, not template replacements. The full grant is
never written to disk, argv, environment, stdout, log, or Git.

Phase-A keygen/OpenSSL/directory failure occurs before claim and consumes no
attempt. The parent must close and discard every transient fd/value. A later
operator invocation may begin a wholly new Phase A, but it may not call a
failed partial build the same attempt.

### Phase B: claim and runtime revalidation

After attempt ID is fixed, the parent freshly revalidates OpenSSL identity,
directory identities/digest, public SPKI/digest, private-key fd attestation,
static G11BK/component identities, cwd/environment, and exact fd set. Only then
may it create the exact safe prefork claim.

Claim creation consumes the attempt. From that point onward no new keypair,
attempt ID, directory baseline, grant, or claim is allowed. Claim, process line
one, G11BL, G11BM, and G11BN must project the same immutable grant values.
Runtime/sign/Git failure after claim is terminal for that attempt.

## Correction 3: exact attempt-ID frame and durable projections

Attempt-ID input is exact:

```text
domain = b"phase-17g11-v2-inmemory-grant-attempt-id-v1\x00"
domain
|| g11bk_commit_ascii || b"\x00"
|| g11bk_document_blob_ascii || b"\x00"
|| publication_directory_identities_sha256_ascii || b"\x00"
|| publication_signing_public_key_sha256_ascii || b"\x00"
|| each inherited component-freeze identity in its frozen order,
   each exact ASCII value followed by b"\x00"
```

`attempt_id` is lowercase SHA-256 hex over those exact bytes. There is no raw
map, SPKI, variable-length unframed field, host repr, missing final NUL, or old
`ACTUAL_ATTEMPT_ID` substitution.

The exact directory map/digest and public SPKI encoding/digest live directly in
the immutable in-memory grant. Safe claim stores the attempt ID, directory
digest, public-key digest, and inherited grant digest/projection. Process line
one repeats them. G11BL commits the safe claim and process evidence, making the
authorized public-key digest durable before G11BM/G11BN.

Directory/runtime walks compare against the one Phase-A grant map; they never
construct a new accepted baseline. Postcrash verification obtains the authorized
public-key digest from the committed safe claim through exact G11BL evidence,
not from a template placeholder or G11BN alone.

## Correction 4: exact private memfd creation and parent ownership

The parent calls `os.memfd_create` exactly once per successful Phase-A build
with:

```text
name = fixed nonsecret protocol token
flags = MFD_CLOEXEC | MFD_ALLOW_SEALING
```

It requires a new exact built-in int fd at least 3, distinct from every stdio,
repository, evidence, process, gate, selector, exec-error, payload, and output
fd. The memfd is a regular anonymous file, parent-owned, opened read/write, mode
0600 after `fchmod`, size 0, offset 0, link count 0, and capped at 4,096 bytes.
Any unavailable flag, reused/colliding fd, unexpected mode/type/link/size/offset,
or alias stops before claim.

The parent is the only long-lived owner. It never maps or reads serialized
private bytes. It may use `fstat`, `lseek`, `ftruncate`, and `pwrite` only under
the exact lifecycle below. Private material is PKCS#8 DER produced into the
memfd by pinned OpenSSL and must finish at exact nonzero length at most 4,096;
the retained serialized length is private control metadata and is never
published.

The parent proves no duplicate descriptor refers to the same memfd at Phase-A
freeze, before/after every OpenSSL child, immediately before fork, after child
reap, before signing, and before cleansing. Discovery of an alias, unexpected
fd, changed file identity, size, mode, or offset stops. `/proc/self/fd/N` is only
the pinned child's fixed access token; no owner reopens it.

`private_key_fd_attestation` is private, bounded, and contains only exact fd-set
membership/type/mode/size-cap/unique-owner booleans plus sanitized identity
digests. It contains no raw fd number, device, inode, private bytes, serialized
length, or proc path when projected to public evidence.

## Correction 5: exact OpenSSL private-fd runner

The pre-frozen/grant-bound OpenSSL identity retains exact `/usr/bin/openssl`
path, nofollow executable metadata, binary SHA-256, version/capability result,
argv vectors, minimal environment, cwd, umask, timeout, signal/wait/reap rules,
and bounded public outputs.

For keygen, public extraction, and signing, subprocess construction uses
`close_fds=True` and exact `pass_fds=(keyfd,)`. No other private/protocol fd is
passed. The key fd retains the same numeric child token `N`; argv may contain
only `/proc/self/fd/N`, never private bytes. Stdio contracts are:

```text
keygen: stdin closed, stdout bounded/discarded, stderr bounded/sanitized
public extraction: stdin closed, stdout exact bounded public DER, stderr sanitized
sign: stdin exact signed payload, stdout exact bounded 64-byte signature, stderr sanitized
```

Before keygen the parent enforces size0/offset0. The child may reopen only
`/proc/self/fd/N` for the exact PKCS#8 DER output operation; keygen truncates and
writes once. After terminal reap the parent requires nonzero size at most 4,096
and resets/validates its own offset without reading bytes.

Public extraction and signing may reopen the same proc-fd token read-only. They
may not truncate, write, chmod, seal, rename, link, or retain an alias. The
parent compares size/mode/identity before and after. Every child-created alias
dies with the child and the child must be terminally reaped before validation.
Unknown/ECHILD-without-retained-status, timeout/KILL-grace failure, fd mismatch,
private stdout, size mutation, or nonzero exit stops.

Downstream verification has no private keyfd and uses its separately frozen
public-input/stdin/fd contract. It cannot invoke a keygen or sign argv.

## Correction 6: fork-time fd topology and mandatory child close

The key fd is explicitly added to the exact parent pre-fork open-fd set and
private fd attestation. No claim is made that CLOEXEC prevents fork inheritance.
Immediately after `fork()`, the bootstrap child necessarily owns the inherited
key fd.

The bootstrap child's first trusted instruction is exactly `close(keyfd)`. It
occurs before signal reset/masking, gate read/write, cwd/environment work,
source/path open, loader/bootstrap code, stdout, worker/launcher start, or any
other user-controlled action. The child has no keyfd alias. Close success is
required before continuing; close error or EINTR-ambiguous result calls
`os._exit(74)` immediately and emits no success evidence.

After successful close, child fd enumeration must equal the inherited bootstrap
set with the one key fd removed. Gate/spawn/process line one cannot advance until
the literal parent receives the inherited exact child-close attestation through
the existing private control channel. That public projection contains only
`private_signing_key_fd_closed_before_bootstrap = True`; it contains no fd
identity.

Bootstrap, worker, launcher, Git, and their descendants therefore never receive
the live key capability. The parent retains its own unique keyfd through child
runtime/reap, G11BL/G11BM publication, and G11BN signing.

## Correction 7: realistic cleansing and terminal close

Immediately after the one signing attempt, whether signing succeeds or fails,
the parent performs this exact best-effort destruction sequence using the
retained serialized length:

1. bounded complete `pwrite` loops attempt to overwrite every byte with zero;
2. `ftruncate(keyfd, 0)` is attempted;
3. optional seals may be added only after successful truncate and may never
   prevent steps 1 or 2;
4. the parent closes keyfd exactly once and never reopens `/proc/self/fd/N`.

Overwrite, truncate, or optional-seal failure is retained only as a sanitized
limitation and cannot authorize retry or a new key. Keyfd close is mandatory;
close failure/EINTR ambiguity is a terminal external stop and no downstream
success is emitted. After close, fd enumeration must prove the descriptor and
all aliases absent.

The protocol does not claim Python objects, kernel pages, allocator remnants,
or OpenSSL internal process memory are forensically erased. Secrecy relies on
bounded process isolation, no serialization outside memfd, terminal reap, no
aliases, and mandatory capability close. No `F_SEAL_WRITE` or other seal may be
applied before cleansing.

Before claim, keygen/build failure may close the incomplete memfd and a future
invocation may start a new unconsumed attempt. After claim, sign/cleanse/Git
failure may not generate another key, rerun runtime, or create G11BN.

## Correction 8: exact canonical Ed25519 SPKI

Accepted public SPKI DER is exactly 44 bytes:

```text
hex prefix = 302a300506032b6570032100
followed by exactly 32 raw Ed25519 public-key bytes
```

This is the RFC 8410 canonical structure: outer SEQUENCE length 42,
AlgorithmIdentifier SEQUENCE containing only OID 1.3.101.112, parameters absent,
BIT STRING length 33, unused-bits byte 0, and exactly 32 key bytes. Parameters,
NULL, trailing bytes, alternate OID, BER/indefinite/nonminimal length, alternate
BIT STRING, wrong unused-bits count, or any total length other than 44 stops.

Reviewed literal code performs byte-for-byte prefix/length validation; no generic
ASN.1 parser or OpenSSL parse success is authority. Unpadded base64url encoding
is therefore exactly 59 ASCII characters, decodes to those exact 44 bytes, and
its lowercase SHA-256 digest is over all 44 DER bytes. OpenSSL extraction and
literal grammar must agree.

## Correction 9: G11BN is safe-claim/G11BL only

Unsafe claim and no-G11BL branches may produce only their inherited G11BM
failure/quarantine records. They are permanently ineligible for G11BN and all
downstream success. Unsafe claim is never opened, hashed, staged, or used as
signature authority.

G11BN replaces `g11bl_commit_or_none` with exact `g11bl_commit` at the same root
and signature-frame position. It introduces no other field and reorders no
inherited field. The replacement exact root key order is:

```text
schema
schema_version
status
protocol_identifier
attempt_id
attempt_evidence_commit
g11bk_commit
g11bk_document_blob
publication_directory_identities_sha256
claim_sha256
g11bl_commit
g11bm_parent_commit
g11bm_commit
g11bm_document_blob
expected_g11bm_blob
expected_blob_equal
semantic_payload_sha256
publication_checks
publication_checks_sha256
publication_signing_public_key_spki_b64url
publication_signing_public_key_sha256
signed_payload_sha256
signature_algorithm
ed25519_signature_b64url
limitations
limitations_sha256
```

`attempt_evidence_commit` and `g11bl_commit` are mandatory lowercase 40-hex and
must be byte-equal. `claim_sha256` is mandatory lowercase 64-hex from the exact
safe claim committed by that G11BL.

The signed payload removes only the old `None` value alternative. Its complete
exact twenty-one-frame order is:

```text
schema
schema_version
status
protocol_identifier
attempt_id
attempt_evidence_commit
g11bk_commit
g11bk_document_blob
publication_directory_identities_sha256
claim_sha256
publication_signing_public_key_sha256
g11bl_commit
g11bm_parent_commit
g11bm_commit
g11bm_document_blob
expected_g11bm_blob
expected_blob_equal
semantic_payload_sha256
publication_checks_sha256
signature_algorithm
limitations_sha256
```

Thus `claim_sha256` remains before
`publication_signing_public_key_sha256`, and `g11bl_commit` occupies exactly the
former `g11bl_commit_or_none` position after that public-key digest. No
implementation may group or move the three safe-claim/G11BL fields. The payload
requires `attempt_evidence_commit == g11bl_commit`. Every accepted G11BN
therefore has exact chain:

```text
G11BK -> committed safe-claim/process G11BL -> G11BM -> signed G11BN
```

G11BM parent is exact G11BL, G11BN parent exact G11BM, and each publication is
the inherited exact path set. Bare, unsafe, no-claim, uncommitted-claim,
uncommitted-G11BN, or no-G11BL state cannot be upgraded.

## Correction 10: fresh/lost/postcrash signature authority

Fresh G11BN and same-live lost Git status inherit the exact expected-bytes/blob,
O_EXCL, one-path, terminal child reap, lock, double-HEAD, index, worktree, and no
second-commit rules. G11BN still signs its precommit document payload/G11BM chain
and contains no own commit identity.

Postcrash verifier requires exact safe G11BL ancestry and reads the authorized
public-key digest from the committed safe claim projection. It then:

1. validates claim/process/attempt/directory/key-digest equality;
2. validates exact 44-byte SPKI grammar and digest;
3. reconstructs the complete exact twenty-one-frame order above with mandatory
   equal `attempt_evidence_commit`/`g11bl_commit` and safe `claim_sha256`;
4. verifies Ed25519 with the pinned public verification runner;
5. independently recomputes G11BM wrapper/semantic digest, G11BN checks/
   limitations digests, parent/path/tree/blob/expected-blob equality, G11BK/
   G11BL ancestry, directory identities, locks, index, and stable HEAD.

Any unsafe/no-G11BL row, wrong/equal-but-uncommitted claim, forged key/signature,
SPKI grammar mutant, claim digest mismatch, attempt-evidence/G11BL inequality,
ancestry/path/blob mismatch, parser/digest ambiguity, or runner failure
quarantines the chain. Dynamic template values are never consulted.

## Correction 11: OpenSSL order and no-retry boundary

Exact live order is:

```text
static G11BK substitution/validation
-> OpenSSL identity precheck
-> key memfd creation/keygen/reap
-> public extraction/reap/SPKI validation
-> directory capture
-> immutable grant + attempt-ID construction
-> complete Phase-B revalidation
-> safe claim creation (attempt consumed)
-> fork; child keyfd close first
-> runtime/G11BL/G11BM
-> sign once/reap
-> cleanse/truncate/close keyfd
-> fresh G11BN publication
```

OpenSSL identity and exact command/environment/fd runner are static grant-bound
procedure identities; generated key/directory/attempt values are literal-built
grant data. Failure before safe claim closes transients and may be retried only
as a new invocation with no consumed attempt. Failure after safe claim permits
no new key, new attempt, repeated runtime, repeated signing, or unsigned G11BN.

## Correction 12: superseding topology

| phase | direct parent | exact changed paths |
| --- | --- | --- |
| G11BJKD in-memory-grant/private-fd correction | G11BJKC | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkd-v4-development-frozen-test-provenance-inmemory-grant-private-key-fd-correction.md` only |
| G11BJKE independent check | G11BJKD | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjke-v4-development-frozen-test-provenance-inmemory-grant-private-key-fd-independent-check.md` only |
| G11BJKF correction anchor | G11BJKE, only if pass | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkf-v4-development-frozen-test-provenance-inmemory-grant-private-key-fd-anchor.md` only |
| G11BJKG bootstrap implementation | G11BJKF | `qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_bootstrap.py`; `tests/test_language_mechanics_v4_frozen_test_provenance_bootstrap.py`; `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkg-v4-development-frozen-test-provenance-bootstrap-owner-implementation.md` |
| G11BJKH implementation check | G11BJKG | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkh-v4-development-frozen-test-provenance-bootstrap-owner-implementation-independent-check.md` only |
| G11BJKI implementation anchor | G11BJKH, only if pass | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjki-v4-development-frozen-test-provenance-bootstrap-owner-implementation-anchor.md` only |
| G11BJKJ source/test freeze | G11BJKI | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkj-v4-development-frozen-test-provenance-bootstrap-owner-source-test-freeze.md` only; source/test unchanged |
| G11BJKK freeze check | G11BJKJ | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkk-v4-development-frozen-test-provenance-bootstrap-owner-freeze-independent-check.md` only; source/test unchanged |

G11BK remains preflight/literal procedure authority; G11BL safe runtime evidence,
G11BM runtime result/failure, and G11BN signed safe-publication verification.
Exact phase/endpoint tokens and full paths are compared, never prefixes.

## Independent test requirements

Future independent invented tests must cover at least:

- zero occurrences/authority for old attempt/directory/key placeholders, static-
  only substitution, no outer loader/self-modification, Phase-A/Phase-B order,
  immutable grant mutation/alias/rebuild rejection, and exact attempt framing;
- `memfd_create` flags, O_RDWR/mode/size/cap/offset/link/type, unique parent fd,
  no alias, exact private attestation, proc-fd token, parent state checks, and
  every collision/mutation/error branch;
- OpenSSL `close_fds`/`pass_fds=(keyfd,)`, exact stdio/argv/environment, keygen
  truncate/write, public extraction, sign, child alias close/reap, timeout/
  signal/nonzero/ECHILD, size/mode/offset mutation, and private-output rejection;
- fork inheritance proof, keyfd in parent fork set, child-close as first trusted
  instruction, close/EINTR failure `_exit(74)`, post-close fd enumeration and
  attestation, plus proof bootstrap/worker/launcher/Git never receive keyfd;
- successful and failed zero-overwrite loops, truncate, optional post-truncate
  seals, mandatory close/close ambiguity, no reopen/no retry, and explicit proof
  that forensic erasure is not claimed;
- exact RFC 8410 44-byte prefix/key grammar, 32-byte key, absent parameters,
  canonical lengths, 59-char unpadded base64url, OID/NULL/trailing/BER/unused-
  bits/length/alternate-key mutants, and literal/OpenSSL disagreement;
- safe claim and committed G11BL only, complete exact 26-key root and 21-frame
  orders, name-only same-position replacement of `g11bl_commit_or_none`,
  mandatory `claim_sha256`, signed equality of
  `attempt_evidence_commit == g11bl_commit`, field reorder/grouping mutants, and
  rejection of every unsafe/None/no-G11BL/bare/uncommitted branch;
- claim/process/G11BL directory/public-key/attempt durability and postcrash key
  recovery from committed claim rather than template or G11BN self-report;
- preclaim keygen failure retry without consumed attempt versus every postclaim
  keygen/sign/runtime/Git rerun prohibition;
- inherited signed-payload/schema/checks/limitations/G11BM-wrapper, fresh/lost/
  postcrash verification, Git terminal-reap, unsafe preservation, privacy, and
  all G11BJKE-K topology mutants.

Tests must prove one literal owns keygen through signing, no dynamic value is
injected into executable bytes, the child closes the sole inherited key
capability before bootstrap work, unsafe/no-G11BL cannot reach G11BN, and a
postcrash verifier authenticates only the committed safe-claim chain. Production
helpers remain forbidden as expected oracles.

## Privacy, safety, observability, and rollback

Public records may contain only public SPKI/base64url/digest, signatures,
directory/public identity digests, safe claim/process projections, public
commit/blob identities, bounded booleans, sanitized limitations, and protocol
tokens. They contain no private bytes, raw fd number, proc-fd path, serialized
private length, device/inode, raw OpenSSL output, pid/raw wait status, eligible
content, prompt, URL, secret, search evidence, model output, raw chat content, or
private identifier.

Private-key cleanse failures are observable only as content-free limitations;
private fd close failure is a terminal stop. No log records key material or raw
crypto diagnostics. Unsafe/no-G11BL rows remain failure/quarantine and reveal no
claim content. Any uncertainty stops without fallback, key recovery, or unsigned
publication.

While uncommitted, rollback is deletion of this one G11BJKD document. Its commit
and document blob are unavailable until an authorized documentation commit and
are not prewritten. G11BJKC remains committed fail-closed evidence.

Observed G11BJKD documentation accounting:

```text
eligible fixed content/new metadata queries = 0 / 0
source/test reads = 0 / 0
owner/launcher/bootstrap/OpenSSL execution = 0 / 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
context/spec operations = 0 / 0
stage/commit operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test modifications = 0 / 0
```

## Known limitations and next gate

This correction specifies but does not execute Linux memfd/proc-fd/OpenSSL,
fork/close, signature, Git, parser, or crash tests. Best-effort overwrite is not
forensic erasure. The trust model still assumes the committed literal and pinned
platform identities are not compromised before safe claim.

Next gate:

```text
authorized after a G11BJKD documentation commit = G11BJKE independent correction check only
G11BJKD passing decision = not claimed
G11BJKF correction anchor = unauthorized pending passing G11BJKE
G11BJKG bootstrap implementation = unauthorized
G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may restore dynamic attempt/directory/key substitution, hide
an outer keygen owner, treat CLOEXEC as fork exclusion, omit keyfd from the exact
fork set, run bootstrap before child close, apply a pre-cleanse write seal,
claim forensic erasure, accept noncanonical SPKI, sign an unsafe/no-G11BL row,
generate a new postclaim key, or advance without exact signed safe G11BN.

# Phase-17G11BJKI V4 development frozen-test provenance one-time signing-guardian independent check

## Independent-check decision

Committed G11BJKH fails this independent one-time signing-guardian check.
Moving key creation and keyfd ownership out of publisher and into a guardian
forked before key or attempt authority is the correct architectural direction.
The READY -> ARM -> ACK -> claim order is acyclic, ARM compares the static G11BK
identities retained before fork, cleanup is ordered before normal RESULT release,
and the inherited safe 26-key root and 21-frame payload remain directionally
intact.

Four material gaps nevertheless prevent passage:

1. the pinned CPython/libc/import/callback trust map is described by semantic
   categories, but its exact manifest, digest preimage, startup proof, callback
   audit boundary, signal state, and per-backend ordered operation set are not
   frozen;
2. every fork child that inherits one side of the socket pair is an
   indistinguishable sender on that endpoint, while early/duplicate poison and
   parent-side no-concurrency do not prevent a holder from sending one packet
   that is valid for the current state;
3. several changed schemas and digest preimages remain incomplete, including
   the nested READY checks and the treatment of inherited
   `private_key_fd_attestation` after publisher ceases to own keyfd;
4. guardian signs a publisher-supplied `claim_sha256` without receiving the
   claim authority bytes or the five guardian digests, so it cannot prove that
   the signed claim actually contains the ACK digest guardian produced.

These are authority, sender-identity, schema, and signed-provenance gaps rather
than implementation details. G11BJKJ cannot be an anchor and G11BJKK cannot be
authorized.

```text
G11BJKH independent decision = fail closed
G11BJKJ correction-anchor authorization = false
G11BJKK bootstrap implementation authority = false
G11BK/G11BL/G11BM/G11BN runtime authority = false
eligible fixed metadata/content authority = false
```

G11BJKH remains committed failed correction evidence. A new standalone
pre-content correction and a later independent check are required before any
anchor or implementation.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11BJKH creates a one-time guardian
before key/dynamic authority, keeps publisher permanently keyless, freezes an
implementable at-fork/spawn trust boundary, authenticates the actual packet
sender, closes READY/ARM/ACK/claim ordering and schemas, constrains SIGN to the
armed safe chain, releases RESULT only after cleanup, and preserves exact
postcrash 26-root/21-frame verification
```

Hypothesis:

```text
G11BJKH may pass only if inherited channel endpoints cannot be used by any
bootstrap/Git/OpenSSL pre-exec child to issue a currently valid packet, every
runtime trust dependency and protocol byte is frozen without implementation
choice, and guardian independently verifies that the claim hash it signs binds
guardian's own READY/ARM/ACK state
```

Scope was limited to committed G11BJKH, committed G11BJKG, the necessary exact
G11BJKD grant/root/frame definitions, and Git documentation identities. No
eligible frozen content or actual size was queried. No source, test, fixture,
artifact, fixed input, executable, OpenSSL, network, model, or runtime evidence
was read or executed.

No owner, launcher, bootstrap, publisher, guardian, evaluator, pytest, compile,
coverage, or cryptographic command was run.

## Exact committed identity and ownership

```text
G11BJKG fail-closed independent-check commit =
  6e5ef588c290172dd65c0b0a590fbb905b3a1a38
G11BJKG parent =
  4721b9205a1011e815d4b97a1e5a05af60fc214f
G11BJKG document Git blob =
  ded02573a14aa95fbb133b3b00e1b9358ab9391a

G11BJKH one-time signing-guardian correction commit =
  2a89cfb98602fe3e3dce0b741700fcd19a72e13a
G11BJKH parent =
  6e5ef588c290172dd65c0b0a590fbb905b3a1a38
G11BJKH document Git blob =
  ed8a8a97e32414d90e457f87dbf0c029507abde8
G11BJKH changed paths = exactly one added G11BJKH research document

necessary inherited G11BJKD document Git blob =
  012b34c50bdf9564b70bff0deaec9bda7374e4bb
```

G11BJKH is the direct one-path correction child of G11BJKG. Commit isolation
and ancestry pass.

## Pre-key guardian fork and key ownership audit

G11BJKH explicitly orders socket-pair creation and the sole guardian fork after
static G11BK identity validation but before key generation, SPKI, directory
capture, immutable grant, attempt ID, claim, or signing request. The declared
pre-fork fd set is exactly:

```text
{0, 2, publisher_channel, guardian_channel}
```

Both branches close the peer endpoint before guardian creates keyfd. Guardian
then owns keyfd only in:

```text
guardian process
deliberate pinned guardian OpenSSL children
```

SCM_RIGHTS and private metadata in protocol packets are forbidden. Publisher,
bootstrap, Git, worker, launcher, and the executed OpenSSL image are not
declared keyfd owners. This closes the direct G11BJKG publisher-keyfd finding in
the correct direction.

This part passes as a protocol ordering statement. It does not close the later
channel-sender and callback-trust findings.

## Material finding 1: the runtime trust map is not an exact frozen mechanism

G11BJKH correctly stops claiming that CPython/libc at-fork housekeeping is
absent. It names interpreter, libc, loader, subprocess backend, import/extension
set, signal behavior, hooks, and allowed fd/exec operations as pinned trust
dependencies. It also admits that POSIX provides no enumeration proof for all
`pthread_atfork` callbacks.

The document does not define the exact bytes or ordered manifest that
`signing_guardian_procedure_sha256` hashes for those dependencies. It does not
freeze, field by field:

- startup argv, isolation flags, relevant environment and loader state;
- the exact loaded-object/import/extension manifest and how it is obtained
  without accepting an implementation-selected oracle;
- each mandatory CPython/libc callback identity and its ordered before/parent/
  child operation set;
- the boundary proving that no earlier code registered another native callback;
- exact signal dispositions, mask transitions, EINTR handling, and allowed
  Python signal behavior while a channel or keyfd exists;
- the selected fork, vfork, posix-spawn, or subprocess backend for each child
  and the precise ordered close/dup/file-action/exec behavior of that backend.

Phrases such as “no native callback registration path is allowed” and
“mandatory housekeeping may not read or write the channel” therefore remain
policy assertions. Pinning binary hashes can make a reviewed code base stable,
but G11BJKH does not define the review artifact, manifest, startup chain, or
machine-checkable operation projection that turns the assertion into authority.

The future-test list cannot repair a missing pre-content schema by inventing the
manifest or permitted operations during implementation. This finding fails the
trust-map gate.

## Material finding 2: inherited socket endpoints do not authenticate the sender

A Unix `SOCK_SEQPACKET` record preserves message boundaries, but a record sent
through a duplicated endpoint does not identify which fork descendant used
that endpoint. G11BJKH deliberately allows temporary inheritance in both
directions:

```text
publisher endpoint -> bootstrap and fork-based Git pre-exec children
guardian endpoint -> guardian OpenSSL pre-exec children
```

All holders of one inherited endpoint can send packets that look identical to
the receiver. The document keeps raw peer credentials private and defines no
per-message sender proof or non-inherited capability. Static socket peer
identity cannot distinguish publisher from a publisher fork child, or guardian
from a guardian OpenSSL fork child, because they share the same endpoint.

Early, late, duplicate, or malformed packets correctly poison the state. That
rule does not reject a packet that is canonical and valid for the receiver's
current state. No-concurrency is also only a parent scheduling statement: reap
of the expected child does not itself prove that unreviewed callback code did
not duplicate the endpoint or fork a surviving descendant.

Two exact authority windows remain:

- after ACK, a bootstrap/Git pre-exec child inherits publisher memory and
  `publisher_channel`; if the unproved callback restriction fails, it can issue
  or preserve authority for a structurally valid SIGN rather than merely cause
  an invalid early packet;
- the guardian sign child briefly inherits `guardian_channel`, keyfd, and the
  signed-payload memory before exec. An arbitrary pre-exec/at-fork callback can
  use the same endpoint and key capability to produce a RESULT-like packet
  before guardian cleanup, directly defeating cleanup-before-release.

The claimed “at most fail-closed denial” follows only after assuming the
material trust-map premise that no inherited child can perform channel I/O,
key operations, persistence duplication, or an extra fork. It is not derived
from poison, packet framing, or no-concurrency.

This finding fails sender authenticity, unauthorized SIGN/RESULT exclusion, and
cleanup-release ordering.

## READY, ARM, ACK, and claim temporal audit

The declared live sequence is coherent:

```text
pre-key fork
-> guardian READY
-> publisher grant and attempt
-> publisher ARM
-> guardian ACK
-> publisher safe claim/process
-> G11BL/G11BM
-> SIGN
-> cleanup
-> RESULT/EOF/reap
-> G11BN
```

ARM contains `g11bk_commit` and `g11bk_document_blob`. Guardian compares both
with the exact static identities retained before guardian fork, retains them,
and requires the 21-frame SIGN values to equal both ARM and the retained static
values. That direction passes.

The grant contains procedure/channel/READY bindings but not ARM/ACK. The safe
claim, post-ACK process line one, and both G11BL projections add the exact
five-field segment:

```text
signing_guardian_procedure_sha256
signing_guardian_channel_protocol_sha256
signing_guardian_ready_sha256
signing_guardian_arm_sha256
signing_guardian_ack_sha256
```

The segment is placed immediately after
`publication_signing_public_key_sha256`. Keeping ARM/ACK out of the earlier
grant and attempt avoids a future-value cycle. ACK-before-claim is explicit.
These temporal and high-level placement directions pass.

## Material finding 3: changed schemas and digest preimages are incomplete

The temporal graph does not by itself define exact bytes. G11BJKH leaves
implementation choices in changed authority surfaces:

1. `signing_guardian_procedure_sha256` and
   `signing_guardian_channel_protocol_sha256` are said to “bind” semantic
   properties, but their exact domains, frame names/order, canonical byte
   encoding, complete value list, and final delimiters are absent.
2. READY gives its root order, but `ready_checks` is only described as an
   “exact bounded ordered all-True public projection”; its nested field names,
   order, caps, and canonical representation are not enumerated.
3. Packet fields are listed, but exact type/domain/cap rules for every field and
   the identity/version of the one canonical ASCII JSON encoder are not fully
   enumerated. “Validates domains/types/caps” leaves those values to later code.
4. The inherited G11BJKD grant segment after the public-key fields contains
   `openssl_identity` and `private_key_fd_attestation`. G11BJKH inserts its new
   guardian prefix at the inherited public-key location and says it precedes
   all subsequent inherited grant fields, but never gives an exact full
   replacement order or an exact zero-occurrence rule for
   `private_key_fd_attestation` in grant, claim, process, G11BL, and G11BM.
   Retaining it contradicts publisher-never-keyfd and the new privacy boundary;
   deleting or redefining it is currently left to implementation.
5. G11BJKH removes private-key close fields from process lines, but does not
   supply complete replacement claim/process/G11BL schemas proving that every
   older private-key attestation field is absent and that the five new fields
   have one unambiguous occurrence.

Exact root-order lists for READY/ARM/ACK/SIGN/RESULT are useful, but they cannot
close missing nested schemas, digest preimages, or inherited-field replacement.
This finding independently requires fail closed.

## SIGN parser and constrained-oracle audit

G11BJKH retains the exact inherited 21-frame names/order and requires guardian
to parse domain, framing, types, caps, safe branch, static G11BK equality,
attempt, directory digest, public-key digest, fixed limitations/checks, and
`attempt_evidence_commit == g11bl_commit`. Exactly one accepted SIGN consumes
the ARMED state. Guardian does not invoke Git or accept arbitrary packet shapes.

That is narrower than a general reusable signing service. It directionally
constrains the key to one protocol-shaped payload and one attempt.

It is not enough to prove authorized use. Guardian receives only the following
SIGN root:

```text
schema
schema_version
message_type
protocol_identifier
attempt_id
arm_sha256
signed_payload_b64url
signed_payload_sha256
```

The 21 signed frames contain `claim_sha256`, but not the five guardian digest
values. Guardian does not receive the canonical safe claim or its exact guardian
projection and therefore cannot recompute `claim_sha256` from authority bytes.
In particular, it cannot compare the claim's `signing_guardian_ack_sha256` with
the complete canonical ACK packet that guardian itself sent.

Guardian consequently signs a structurally valid publisher-selected claim hash
and dynamic Git-looking hashes after checking only their domains and selected
equalities. Under the intended honest publisher this can later be checked by
publisher and postcrash verifier. Under the unresolved shared-endpoint sender
model, a different endpoint holder can consume the one signing opportunity with
a protocol-shaped payload whose claim/commit digest facts guardian did not
independently authorize.

The guardian is therefore one-shot and schema-constrained, but not proved
non-oracular for the one authority-bearing signature. The distinction does not
permit passage.

## Cleanup, RESULT, EOF, reap, and fd-restoration audit

The intended guardian order is explicit:

```text
sign once and retain signature privately
-> zero exact serialized length
-> truncate keyfd to zero
-> close keyfd
-> verify no alias and {0,2,guardian_channel}
-> send RESULT
-> close guardian channel and exit0
```

Publisher requires one canonical RESULT, exact EOF, terminal guardian exit0,
field/signature equality, publisher-channel close, and restoration to `{0,2}`
before G11BN. Lost RESULT, ambiguous reap, cleanup failure, timeout, or mismatch
cannot retry or resign. This direction is coherent and fail closed for ordinary
state-machine failures.

It is not an established release guarantee while the guardian OpenSSL pre-exec
child can inherit both channel and keyfd under the incomplete callback trust
map. That child can be an indistinguishable sender before cleanup. Endpoint
aliases in an unexpected descendant also make RESULT/EOF ownership ambiguous;
the expected guardian reap alone does not prove system-wide endpoint uniqueness.

The exact 26-key G11BN root also contains no
`cleanup_success_token`, `signing_guardian_procedure_sha256`, or
`signing_guardian_channel_protocol_sha256` field. G11BJKH says G11BN retains the
26-key root and contains RESULT values, but does not define the exact RESULT
subset projected into those 26 keys or an exact zero-occurrence rule for the
remaining RESULT fields. The implementation must not choose whether to add,
drop, or indirectly project them.

## 26-root, 21-frame, and postcrash binding audit

The inherited exact 26-key root order and exact 21-frame signature order are
not reordered by G11BJKH. Safe-only `g11bl_commit`, mandatory equality with
`attempt_evidence_commit`, exact `claim_sha256`, exact public-key digest,
limitations/checks digests, G11BM wrapper, ancestry, path/tree/blob, and bare-
G11BM quarantine remain declared. This preserves the prior signed chain
directionally.

Because `claim_sha256` is a signed frame, a postcrash verifier that opens the
exact committed safe claim can prove ordinary data-integrity binding of the
claim bytes and can compare the five guardian digest strings across claim,
process, and G11BL projections.

It cannot prove from the signature that guardian verified those five values
against the packets guardian actually processed. The ACK digest is neither an
independent signed frame nor a SIGN field supplied with canonical claim bytes.
G11BJKH explicitly assigns the missing statement to the live publisher's claim
projection. That is publisher self-attestation, not guardian-side protocol
equality and not independently reconstructable postcrash evidence.

Thus the 26/21 shape passes, and claim-byte integrity passes, but the intended
indirect READY/ARM/ACK provenance binding fails.

## Requested-point decisions

```text
guardian fork before key/SPKI/directory/grant/attempt/claim = pass
publisher direct keyfd ownership = pass
guardian-only keyfd direction = pass
exact implementable CPython/libc/import/callback trust map = fail
exact signal/spawn housekeeping operation map = fail
publisher-channel inherited-sender exclusion = fail
guardian-channel inherited-sender exclusion = fail
early/duplicate poison for malformed or wrong-state packets = pass
poison against a currently valid packet from another endpoint holder = fail
no-concurrency as parent scheduling order = pass
no-concurrency as proof of no retained child endpoint alias = fail
READY -> ARM -> ACK -> claim temporal order = pass
ARM equality with retained static G11BK identities = pass
grant excludes future ARM/ACK values = pass
five-digest claim/process/G11BL relative order = pass directionally
complete changed grant/claim/process schema replacement = fail
procedure/channel digest exact byte preimages = fail
READY nested schema exactness = fail
guardian exact structural 21-frame parser direction = pass
guardian verification of actual claim five-digest projection = fail
guardian non-reusable/general shape = pass directionally
no valid unauthorized one-shot SIGN/RESULT = fail
cleanup before guardian-authored RESULT state-machine order = pass directionally
cleanup before every indistinguishable endpoint RESULT = fail
RESULT/EOF/reap/{0,2} ordinary failure closure = pass directionally
system-wide endpoint uniqueness at EOF/reap = fail
retained exact 26-root/21-frame shape = pass
postcrash claim-byte integrity through signed claim_sha256 = pass
postcrash proof that guardian's actual ACK equals claim ACK digest = fail
G11BJKH independent decision = fail closed
G11BJKJ authorization = false
G11BJKK authorization = false
```

## Required correction set

A passing successor must at minimum:

1. define the complete domain-separated byte preimage and ordered manifest for
   procedure/channel digests, including interpreter/loader/libc identities,
   startup argv/environment, loaded objects/imports/extensions, signal state,
   callback audit boundary, subprocess backend, and exact allowed operation
   transitions;
2. replace the unprovable callback-absence assertion with a concrete startup and
   spawn mechanism whose pre-exec code/operations are closed and auditable, or
   redesign ownership so a process holding a protocol endpoint never forks a
   child that can inherit it;
3. ensure publisher and guardian receivers can accept packets only from the
   intended live owner, not from any fork descendant sharing the endpoint, and
   prove no endpoint/key alias can survive expected child reap;
4. enumerate every nested packet field, type, cap, order, canonical encoder rule,
   and digest frame; give complete replacement grant/claim/process/G11BL
   schemas and explicitly remove or redefine every inherited private-key fd
   attestation;
5. provide guardian with bounded canonical claim authority sufficient to
   recompute `claim_sha256` and compare procedure/channel/READY/ARM/ACK digests
   with guardian's own retained packet bytes before signing;
6. preserve one-shot state, ARM-before-claim, exact static G11BK equality,
   cleanup-before-release, no retry, safe-only 26-root/21-frame ordering, and
   postcrash quarantine without adding a signed future cleanup fact;
7. define exactly which RESULT fields map to the retained 26-key G11BN root and
   which have required zero occurrence, rather than leaving projection choices
   to implementation.

These corrections are pre-content protocol work. Tests may mutate a complete
contract but may not invent the missing contract.

## Privacy, access accounting, and rollback

This record contains only committed documentation identities, public protocol
names, abstract process/channel/fd/callback/schema findings, public field names,
and content-free counters. It contains no eligible frozen content or new
metadata, actual eligible size, source/test content, fixture, artifact/fixed-
input value, private key, raw fd/device/inode/socket identity, raw packet, raw
stdout, callback address, signal mask, chat/private identifier, prompt, URL,
secret, search evidence, or model output.

Observed G11BJKI operations:

```text
committed research documents read = 3
eligible frozen content/actual-size queries = 0 / 0
source/test content reads = 0 / 0
fixture/artifact/fixed-input content reads = 0 / 0 / 0
owner/launcher/bootstrap/publisher/guardian/OpenSSL execution = 0 / 0 / 0 / 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
context/spec content operations = 0 / 0
source/test modifications = 0 / 0
new research documents = 1
stage/commit operations = 0 / 0
```

Pre-existing unrelated worktree state was observed only through Git status and
was not opened, modified, staged, or included in this record.

While uncommitted, rollback is deletion of this one G11BJKI document. G11BJKH
remains committed failed one-time signing-guardian correction evidence.

## Known limitations and next gate

This is a committed-document, process-authority, channel-sender, at-fork/spawn,
schema, signed-binding, cleanup, and topology check. It does not execute or
inspect implementation, source/tests, eligible data, sockets, subprocesses,
OpenSSL, Git publication, runtime, crash, or postcrash behavior.

Next gate:

```text
authorized after a G11BJKI documentation commit = new standalone pre-content correction only
G11BJKJ correction anchor = unauthorized
G11BJKK bootstrap implementation = unauthorized
G11BK/G11BL/G11BM/G11BN runtime work = unauthorized
eligible frozen metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may invent trust-manifest fields, callback/spawn operations,
sender-authentication semantics, inherited private-key-attestation removal,
claim/ACK binding, RESULT projection, or alias recovery. It may not rely on
early poison or expected-child reap as proof that a different holder of the
same endpoint cannot issue a valid packet, and it may not advance before a new
correction passes an independent check.

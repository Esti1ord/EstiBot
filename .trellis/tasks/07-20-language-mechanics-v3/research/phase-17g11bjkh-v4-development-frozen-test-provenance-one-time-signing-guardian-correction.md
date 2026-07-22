# Phase-17G11BJKH V4 development frozen-test provenance one-time signing-guardian correction

## Correction decision and committed interval

Committed G11BJKG fails G11BJKF because publisher-held keyfd remains exposed to
mandatory CPython/libc fork housekeeping, process line two cannot contain a
post-reap close fact, and fork-based Git spawn briefly inherits publisher fds
before exec. G11BJKH replaces publisher-held signing capability with one
reviewed one-time signing guardian. It is a standalone pre-content correction,
not an anchor, does not claim passage, and grants no runtime or eligible access.

```text
G11BJKF failed correction commit = 4721b9205a1011e815d4b97a1e5a05af60fc214f
G11BJKF document Git blob = 35e703e6e793b2d648077b6d83044bdfe49d03d5

G11BJKG fail-closed independent-check commit =
  6e5ef588c290172dd65c0b0a590fbb905b3a1a38
G11BJKG parent = 4721b9205a1011e815d4b97a1e5a05af60fc214f
G11BJKG document Git blob = ded02573a14aa95fbb133b3b00e1b9358ab9391a
G11BJKG changed paths = exactly one added G11BJKG research document
```

```text
G11BJKG decision = fail closed
G11BJKH status = draft correction
implementation/runtime/downstream/eligible authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
remove private-key capability from the publisher and place keygen, sign-once,
cleanup, and signature release inside one constrained sibling guardian whose
authority is durably bound before claim
```

Hypothesis:

```text
forking the guardian before any key exists, arming it before safe claim, allowing
one exact 21-frame SIGN only, and releasing RESULT only after key destruction
closes publisher/bootstrap/Git keyfd inheritance without creating a general
signing oracle
```

This interval is documentation-only. It reads necessary committed research and
Git documentation identities. It does not access eligible frozen content or
actual size, source, test, fixture, artifact, fixed input, executable, OpenSSL,
network, model, or runtime evidence, and runs no implementation or test command.

## Correction 1: guardian channel and fork occur before private authority exists

After static G11BK substitution/identity validation but before key generation,
directory capture, grant, attempt ID, claim, or any other dynamic authority, the
same committed literal creates exactly one Unix-domain socket pair with:

```text
family = AF_UNIX
type = SOCK_SEQPACKET | SOCK_CLOEXEC
protocol = 0
```

Unavailable `SOCK_SEQPACKET`, wrong type/domain/flags, buffer/cap mismatch, or
socket setup failure stops. There is no stream fallback, pipe pair, filesystem
socket path, network socket, or second channel.

At the pre-fork boundary the publisher process is single-threaded and its exact
fd set is `{0,2,publisher_channel,guardian_channel}`. It then forks exactly once
into two fixed modes of the same reviewed G11BK literal. No private key, keyfd,
SPKI, attempt, claim, grant, directory baseline, or signing request exists at
that fork, so mandatory CPython/libc at-fork housekeeping cannot inherit private
signing capability.

After mandatory pinned runtime housekeeping returns:

- guardian mode closes `publisher_channel` and verifies exact stable
  `{0,2,guardian_channel}` before key creation;
- publisher mode closes `guardian_channel` and verifies exact stable
  `{0,2,publisher_channel}` before receiving READY;
- close error, alias, wrong endpoint, extra fd, identity mutation, or ambiguous
  state poisons the invocation and no key/claim/attempt may be used.

The raw channel fd numbers, socket inode, peer pid/credentials, buffer state, and
kernel identity remain private. Public/grant records bind only fixed procedure
and protocol digests.

## Correction 2: pinned at-fork/spawn trust scope is explicit

G11BJKH does not claim CPython/libc housekeeping is absent. The post-commit
procedure grant freezes the exact interpreter path/SHA/version, libc and dynamic
loader identities, subprocess backend/mode, mandatory CPython fork/spawn hooks,
allowed fd-close/dup/exec operations, signal-mask behavior, and the exact import/
extension set present before any fork.

The literal process starts under the inherited isolated interpreter contract:
no site/user-site/startup code, plugin discovery, ctypes/cffi, third-party native
extension, `preexec_fn`, user callback, dynamic import, or
`os.register_at_fork`/native callback registration path is allowed. POSIX offers
no callback enumeration proof, so authority rests on the pinned binary/import
trust map from process startup, not on a false runtime assertion that callbacks
can be enumerated.

Mandatory pinned housekeeping may briefly operate while channel fds are
inherited. It is authorized only for its frozen runtime bookkeeping and fd/
signal/exec actions; it may not read, write, duplicate for persistence, parse,
or issue guardian protocol packets. Identity or operation-set drift stops before
claim.

This is an explicit platform trust dependency awaiting independent tests. It is
not evidence that arbitrary native code is harmless.

## Correction 3: guardian mode is one constrained reviewed branch

Guardian mode is a fixed branch inside the committed literal. It is
single-threaded and permits only:

```text
pinned mandatory CPython/libc housekeeping
fixed guardian channel send/receive/parser/state machine
memfd creation and private-key lifecycle
pinned OpenSSL keygen/public-extract/sign children
bounded canonical hashing/encoding
cleanup, channel close, and terminal exit
```

It never loads bootstrap/source/tests, opens repository/Git objects, executes
Git, reads eligible content, runs worker/launcher, imports plugins, accepts
network connections, creates another guardian, exposes a generic callable, or
handles arbitrary messages.

Only after guardian mode has closed the publisher endpoint and established its
stable channel-only fd set may it create the exact G11BJKD private memfd. Stable
guardian state then becomes `{0,2,guardian_channel,keyfd}`. Keyfd is owned only
by guardian and deliberate pinned OpenSSL children. It never exists in publisher,
bootstrap, Git, worker, launcher, or a channel message.

## Correction 4: guardian OpenSSL spawn trust contract

Guardian retains the exact G11BJKD memfd flags, mode, cap, no-link, unique
identity/no-alias, no parent read/map, PKCS#8 DER, proc-fd token, and terminal
reap rules. Public SPKI remains the exact 44-byte RFC 8410 grammar.

For guardian keygen, public extraction, and sign, the pinned spawn path uses
`close_fds=True` and deliberate `pass_fds=(keyfd,)`. The pre-exec child may
briefly inherit guardian channel and keyfd during the frozen mandatory
CPython/libc housekeeping. This temporary inheritance is explicitly trusted
guardian-to-OpenSSL runner behavior, not bootstrap/Git behavior.

The frozen pre-exec operation map permits no guardian-channel I/O and no keyfd
operation except the exact close/dup/exec file actions needed for the declared
OpenSSL argv. The executed OpenSSL image receives keyfd only for its named
keygen/extract/sign operation and does not receive guardian channel or unrelated
fds. Child-created key aliases die at terminal reap. Before/after every child,
guardian verifies stable fd set, exact key identity/size/mode, no alias, expected
output cap, and terminal status.

No third-party Python/native callback or arbitrary code can be registered in
guardian. Drift, callback/import uncertainty, fd mutation, unexpected packet,
unknown child status, timeout/KILL ambiguity, or output mismatch permanently
poisons the guardian and yields no RESULT.

## Correction 5: exact channel framing and poison rule

Every packet is one complete `SOCK_SEQPACKET` record containing canonical ASCII
JSON produced by the one frozen encoder. The receiver uses one bounded
`recvmsg`, rejects `MSG_TRUNC`, ancillary data/SCM_RIGHTS, empty/extra packets,
duplicate keys, noncanonical encoding, wrong order/type, and cap+1.

Exact packet caps are:

```text
READY <= 4,096 bytes
ARM <= 4,096 bytes
ACK <= 4,096 bytes
SIGN <= 32,768 bytes
RESULT <= 4,096 bytes
```

Exact legal sequence is:

```text
guardian -> publisher: READY
publisher -> guardian: ARM
guardian -> publisher: ACK
publisher -> guardian: SIGN
guardian -> publisher: RESULT
guardian closes channel and exits 0
```

Exact schema literals are:

```text
READY  = phase-17g11-v2-signing-guardian-ready-v1
ARM    = phase-17g11-v2-signing-guardian-arm-v1
ACK    = phase-17g11-v2-signing-guardian-ack-v1
SIGN   = phase-17g11-v2-signing-guardian-sign-v1
RESULT = phase-17g11-v2-signing-guardian-result-v1
```

Every schema version is exact non-bool int 1 and every `message_type` is the
matching uppercase token. ACK status is exact `armed`; RESULT signature
algorithm is exact `Ed25519`. Exact durable digest definitions are:

```text
signing_guardian_ready_sha256 = SHA256(exact complete canonical READY packet bytes)
signing_guardian_arm_sha256 = SHA256(exact complete canonical ARM packet bytes)
signing_guardian_ack_sha256 = SHA256(exact complete canonical ACK packet bytes)
```

No packet contains its own digest and no host repr participates. ACK field
`arm_sha256` must equal exact `signing_guardian_arm_sha256`.

There is exactly one packet of each type and no keepalive, retry, CANCEL, status
query, second ARM, or second SIGN. EOF before the expected packet, early/late/
duplicate packet, wrong direction, malformed/unauthorized content, timeout,
short send, truncation, ancillary data, or peer ambiguity permanently poisons
the attempt. Guardian cleans up any key, closes, and exits nonzero without
RESULT. Poisoned state is not resettable and guardian is never a general signing
oracle.

Before claim, an aborted invocation may later be replaced only by a wholly new
literal invocation. After claim, no new guardian/key/attempt/runtime/signature is
allowed.

## Correction 6: READY establishes public authority without private metadata

Guardian creates one keypair only after guardian fork and endpoint closure,
extracts/validates the exact 44-byte SPKI, and sends READY with exact root order:

```text
schema
schema_version
message_type
protocol_identifier
signing_guardian_procedure_sha256
signing_guardian_channel_protocol_sha256
publication_signing_public_key_spki_b64url
publication_signing_public_key_sha256
ready_checks
```

Schema is exact `phase-17g11-v2-signing-guardian-ready-v1`, version 1, message
type `READY`. Procedure digest binds exact G11BK literal identity, guardian mode,
pinned CPython/libc/OpenSSL identities, allowed operations, and cleanup/release
ordering. Channel digest binds exact socket/framing/caps/state schemas.

`ready_checks` is an exact bounded ordered all-True public projection for SPKI
grammar/digest, procedure identity, channel identity, guardian mode, unique
private ownership, and no prior ARM/SIGN. It contains no keyfd, memfd identity,
private length/offset, pid, raw wait, proc path, key bytes, or diagnostic.

Publisher independently recomputes expected procedure/channel digests, validates
SPKI grammar/base64url/digest and READY canonical bytes, and rejects guardian
self-report unless every value equals the committed procedure contract.

## Correction 7: immutable grant, ARM, ACK, then safe claim

Only after valid READY does publisher capture directory identities, construct
the exact immutable in-memory grant, and compute attempt ID. The grant's exact
adjacent public-key/guardian prefix is:

```text
publication_signing_public_key_spki_b64url
publication_signing_public_key_sha256
signing_guardian_procedure_sha256
signing_guardian_channel_protocol_sha256
signing_guardian_ready_sha256
```

It occurs at the inherited public-key location and immediately precedes all
subsequent inherited grant fields. ARM/ACK digests do not yet exist and are not
members of grant.

The attempt-ID NUL frame retains G11BJKD order and adds the guardian procedure
and channel digests immediately after public-key digest and before inherited
component identities. No raw channel/pid/fd appears.

Publisher then sends exactly one ARM packet with root order:

```text
schema
schema_version
message_type
protocol_identifier
attempt_id
g11bk_commit
g11bk_document_blob
grant_sha256
publication_directory_identities_sha256
publication_signing_public_key_sha256
signing_guardian_procedure_sha256
signing_guardian_channel_protocol_sha256
signing_guardian_ready_sha256
```

Guardian canonical-parses ARM, requires all protocol/key/procedure/channel/READY
values equal its retained state, and requires `g11bk_commit` and
`g11bk_document_blob` byte-equal the exact static identities inherited before
guardian fork. It validates remaining attempt/grant/directory/key digest domains/
types/caps, retains G11BK/directory values for SIGN equality, computes exact
`signing_guardian_arm_sha256`, transitions READY -> ARMED, and sends exactly one
ACK:

```text
schema
schema_version
message_type
protocol_identifier
attempt_id
arm_sha256
publication_signing_public_key_sha256
signing_guardian_procedure_sha256
signing_guardian_channel_protocol_sha256
status
```

ACK `arm_sha256` is byte-equal `signing_guardian_arm_sha256`. ACK schema/status
are exact and publisher validates every retained equality, then computes exact
`signing_guardian_ack_sha256`. Only after complete canonical ACK may publisher
create safe claim. ACK-before-claim is a hard temporal gate; claim before/
missing/ambiguous ACK is forbidden.

Safe claim and process line one, which is authored only after ACK, contain this
exact adjacent segment immediately after inherited
`publication_signing_public_key_sha256` and before all subsequent inherited
fields:

```text
signing_guardian_procedure_sha256
signing_guardian_channel_protocol_sha256
signing_guardian_ready_sha256
signing_guardian_arm_sha256
signing_guardian_ack_sha256
```

G11BL safe-claim and process projections preserve the same names and order.
Procedure/channel/READY are the only guardian digests in grant; ARM/ACK digests
begin at safe claim and later evidence. Neither ARM nor ACK digest is written
back into grant or attempt ID.

ARM does not contain future claim/G11BL/G11BM values. This avoids a cycle:
guardian is armed to one grant/attempt/key before claim, while the later SIGN
supplies the exact safe-claim/G11BL/G11BM payload that did not yet exist.

## Correction 8: publisher/bootstrap/Git hold channel, never key

After READY/ACK and through G11BL/G11BM, publisher quiescent fd set is exactly:

```text
{0, 2, publisher_channel}
```

All inherited runtime, directory, P1/P2, staging, Git, capture, and process fds
are exact stage-bounded transients and close back to that set. Snapshots bind
guardian procedure/channel/public-key digests and channel-present/unique/no-
alias booleans, never raw fd identity.

Bootstrap fork may briefly inherit publisher channel during pinned mandatory
CPython/libc after-fork housekeeping. No private key exists in publisher. The
bootstrap child's first reviewed protocol action closes publisher channel and
verifies it absent before gate/loader/source/runtime. There is no private-key
close policy, ack, signal trick, or process-line projection.

All process line-one through line-four fields introduced by G11BJKF for private-
key close required/pending/success/control-flow are removed with exact occurrence
zero. Process/claim bind only public-key digest and the exact ordered guardian
five-digest segment. Bootstrap close failure takes its inherited pre-runtime path
and cannot produce successful G11BL/G11BM/G11BN; no close fact is published.

Every Git command uses `close_fds=True`, `pass_fds=()`, no `preexec_fn`, and the
pinned fork/spawn trust map. A fork-based pre-exec child may briefly inherit
publisher channel during mandatory trusted housekeeping, but the Git exec image
and descendants never receive it. Mandatory housekeeping is frozen to no
guardian-channel I/O; no third-party callback/import exists.

Guardian state machine rejects any early/invalid packet and permanently poisons
the attempt. Thus temporary channel inheritance can cause at most fail-closed
denial if the frozen trust dependency is violated; it cannot authorize a valid
SIGN. Every Git child is terminally reaped and publisher fd state restored before
continuing. No Git child may coexist with final SIGN send/receive.

## Correction 9: exact SIGN and guardian-side independent validation

After exact safe G11BL and G11BM commits/reap/locks/HEAD/blob checks, with no Git
child alive and publisher state restored to `{0,2,publisher_channel}`, publisher
constructs the inherited exact domain-separated 21-frame G11BN payload.

SIGN root order is:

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

The payload remains capped at 16,384 bytes before base64url; SIGN packet remains
within 32,768. Guardian decodes once and independently parses exact domain,
u16/u64 framing, all 21 field names/order/types/caps, schema/version/status,
protocol, attempt, ARM/retained-static G11BK byte equality plus ARM-retained
directory/public-key equality, fixed limitations digest, checks digest, expected
equality, and signature algorithm.

Payload `g11bk_commit` and `g11bk_document_blob` must each be byte-equal both the
ARM values and the retained static pre-guardian-fork identities. Domain-valid but
different values poison the attempt.

Guardian requires armed attempt/protocol/key values equal payload values,
`attempt_evidence_commit == g11bl_commit`, both lowercase 40-hex,
`claim_sha256` exact lowercase 64-hex, and safe-G11BL-only value domain. It
recomputes `signed_payload_sha256` from exact bytes. It does not access Git or
claim files; committed parent/path/blob/claim truth remains independently checked
by publisher before SIGN and by downstream postcrash verifier.

Any parse/equality/hash/order/domain/safe-branch mismatch poisons the attempt.
Exactly one valid SIGN transitions ARMED -> SIGNING; no second request can be
processed even if signing or response later fails.

## Correction 10: cleanup precedes signature release

Guardian signs the exact validated payload once but retains signature privately.
Before publisher can receive it, guardian must complete:

```text
complete zero pwrite over exact serialized private length
ftruncate(keyfd, 0)
close(keyfd) with unambiguous success
verify keyfd and all aliases absent
verify guardian state restored to {0,2,guardian_channel}
```

There is no optional seal, dynamic signed limitation, resign, or cleanup retry
that can authorize publication. Any overwrite/short-write/truncate/close/alias/
fd-restoration ambiguity discards the retained signature, sends no RESULT,
closes channel, and exits nonzero.

Only after complete cleanup does guardian send exact RESULT root:

```text
schema
schema_version
message_type
protocol_identifier
attempt_id
arm_sha256
publication_signing_public_key_sha256
signed_payload_sha256
signature_algorithm
ed25519_signature_b64url
cleanup_success_token
signing_guardian_procedure_sha256
signing_guardian_channel_protocol_sha256
```

`cleanup_success_token` is exact
`private_key_zero_truncate_close_no_alias_complete_v1`. Signature is canonical
64-byte Ed25519 base64url. Guardian then performs one channel shutdown/close and
terminal exits 0.

Publisher must receive exactly one complete canonical RESULT, then observe exact
channel EOF/closure, terminally reap the exact guardian, require WIFEXITED/exit0,
and revalidate every attempt/ARM/key/payload/signature/procedure/channel/token
field. RESULT without exit0, exit0 without RESULT, partial/duplicate RESULT,
send/receive/EOF/close ambiguity, unknown/ECHILD status, signal/timeout/kill, or
signature mismatch is no-G11BN.

Because private key is already destroyed before RESULT leaves guardian, lost
RESULT or reap ambiguity cannot be recovered or retried. This is fail-closed,
not a release/re-sign cycle.

## Correction 11: publisher returns to original G11BN publication state

After valid RESULT, guardian EOF, guardian terminal reap, and publisher channel
close, publisher proves exact quiescent fd set:

```text
{0, 2}
```

Only then may it construct/write/stage/commit G11BN using the original inherited
`{0,2}` directory/P1/P2/Git snapshots. Every Git child uses `close_fds=True`,
`pass_fds=()` and no guardian/key capability exists.

G11BN contains the exact retained 26-key root and signature RESULT values. Its
fixed limitations remain known before signing and contain no cleanup outcome.
The in-memory grant contains only procedure/channel/READY guardian bindings and
is not itself durable before claim; attempt ID directly adds procedure/channel
under its frozen frame. Safe claim, post-ACK process line one, and G11BL claim/
process projections durably add the full ordered five-digest segment including
ARM/ACK. The signed `claim_sha256` and attempt/G11BK fields bind that evidence
without adding or reordering G11BN root/frames.

Postcrash parser requires the exact five names/order immediately after
`publication_signing_public_key_sha256` in committed safe claim, process line
one, and both G11BL projections. It requires exact lowercase 64-hex equality of
all five values across those committed projections. The live publisher's
committed safe-claim projection attests that the three packet digests used exact
complete canonical bytes and that ACK `arm_sha256` equaled
`signing_guardian_arm_sha256`; restart does not invent missing packet bytes or
weaken those definitions. Signed `claim_sha256` authenticates that projection.
The verifier then validates exact 44-byte SPKI/signature, reconstructs the exact
21 frames, and independently checks G11BM wrapper, claim/G11BL equality,
ancestry, path/tree/blob, directory, checks, limitations, and endpoint rules.
Unsafe/no-G11BL/bare/uncommitted states remain quarantined.

## Correction 12: superseded and retained contracts

G11BJKH supersedes these G11BJKF/G statements completely:

- publisher owns/retains keyfd;
- publisher stable pre-sign fd set is `{0,2,keyfd}`;
- bootstrap child closes keyfd or needs signal masking for keyfd safety;
- process lines one/two/three/four mention private-key close pending/success or
  infer it from runtime outcome;
- Git fork housekeeping temporarily inherits keyfd;
- publisher performs private-key cleanup.

Publisher instead owns one bounded guardian channel and no private key. Guardian
fork happens before key creation; guardian alone owns keyfd and cleanup.

G11BJKH retains G11BJKD/F directions for one committed literal, static-only
template substitution, in-memory dynamic grant, exact attempt framing, safe
claim plus committed G11BL only, exact 44-byte SPKI, exact 26-root/21-frame
G11BN, fixed limitations, G11BM wrapper/semantic digest, fresh/lost publication,
signed historical versus recomputed facts, postcrash verifier, and bare-G11BM
quarantine.

## Correction 13: complete live order and no-concurrency rule

```text
static G11BK validation
-> create one SOCK_SEQPACKET pair; fork guardian before key/dynamic authority
-> both branches close peer endpoint and verify topology
-> guardian keygen/SPKI; READY
-> publisher directory/grant/attempt; ARM
-> guardian validate/freeze ARM; ACK
-> publisher validates ACK; only then safe claim/process
-> bootstrap/runtime with child channel close before loader; terminal reap
-> G11BL/G11BM publication under publisher {0,2,publisher_channel}
-> all Git children reaped; no Git/bootstrap child alive
-> publisher sends one exact SIGN
-> guardian validates/signs once; cleans key; RESULT; closes; exits0
-> publisher validates RESULT/EOF and terminally reaps guardian
-> publisher closes channel and verifies {0,2}
-> G11BN original publication and downstream/postcrash verification
```

Final SIGN cannot overlap any Git/bootstrap/OpenSSL child except guardian's own
single sign child. Publisher never runs another Git command between SIGN and
guardian RESULT/reap. Any unexpected packet or concurrent child poisons the
attempt. No failure after ACK permits a new guardian, ARM, claim, runtime, SIGN,
or RESULT.

## Correction 14: guardian-cycle audit

The architecture has no private-key/claim circularity under its declared trust
model:

- guardian key exists before attempt but is bound by READY, then ARM freezes one
  later attempt before safe claim;
- ACK precedes claim, so durable claim cannot name an unarmed key;
- future claim/G11BL/G11BM values enter the one SIGN only after they exist;
- guardian independently validates payload structure/bindings but does not
  falsely claim to verify Git; publisher/postcrash verifier own Git truth;
- signature cannot leave guardian until cleanup succeeds;
- publisher channel inheritance exposes only a fail-closed protocol capability,
  never keyfd; frozen mandatory housekeeping performs no protocol I/O;
- one-shot state and poison-on-invalid prevent use as a general oracle.

The remaining premise is explicit: pinned CPython/libc spawn/at-fork housekeeping
and the no-third-party-callback/import startup contract must be mechanically
verified in the future implementation/check. If that trust map cannot be frozen
or implementation permits arbitrary callbacks/preexec code, the attempt must
fail closed; G11BJKH does not claim passage in advance.

## Correction 15: superseding topology

| phase | direct parent | exact changed paths |
| --- | --- | --- |
| G11BJKH signing-guardian correction | G11BJKG | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkh-v4-development-frozen-test-provenance-one-time-signing-guardian-correction.md` only |
| G11BJKI independent check | G11BJKH | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjki-v4-development-frozen-test-provenance-one-time-signing-guardian-independent-check.md` only |
| G11BJKJ correction anchor | G11BJKI, only if pass | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkj-v4-development-frozen-test-provenance-one-time-signing-guardian-anchor.md` only |
| G11BJKK bootstrap implementation | G11BJKJ | `qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_bootstrap.py`; `tests/test_language_mechanics_v4_frozen_test_provenance_bootstrap.py`; `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkk-v4-development-frozen-test-provenance-bootstrap-owner-implementation.md` |
| G11BJKL implementation check | G11BJKK | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkl-v4-development-frozen-test-provenance-bootstrap-owner-implementation-independent-check.md` only |
| G11BJKM implementation anchor | G11BJKL, only if pass | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkm-v4-development-frozen-test-provenance-bootstrap-owner-implementation-anchor.md` only |
| G11BJKN source/test freeze | G11BJKM | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkn-v4-development-frozen-test-provenance-bootstrap-owner-source-test-freeze.md` only; source/test unchanged |
| G11BJKO freeze check | G11BJKN | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjko-v4-development-frozen-test-provenance-bootstrap-owner-freeze-independent-check.md` only; source/test unchanged |

G11BK remains preflight/literal procedure authority; G11BL safe runtime evidence,
G11BM runtime result/failure, and G11BN signed safe-publication verification.
Guardian is an internal one-attempt procedure mode, not a new endpoint.

## Independent test requirements

Future independent invented tests must cover at least:

- exact socketpair domain/type/CLOEXEC/caps, pre-key fork ordering, both endpoint
  closes, alias/extra-fd rejection, guardian/publisher stable sets, no private
  key at fork, and no second/fallback channel;
- pinned CPython/libc/loader/interpreter/spawn identities and allowed mandatory
  housekeeping operation map; isolated startup/import/callback/preexec
  prohibitions; binary/import/callback/operation drift fail-closed mutants;
- guardian fixed-mode capability restrictions proving no loader/source/Git/
  network/plugin/general-callable path and exactly one key/guardian;
- guardian OpenSSL pre-exec temporary key/channel inheritance as trusted path,
  deliberate keyfd pass, exec-image fd set, no channel I/O, alias/reap/cleanup,
  wrong child/argv/env/fd/output/status mutants;
- SOCK_SEQPACKET atomicity, recvmsg/truncation/ancillary rejection, exact packet
  caps/root orders/canonical encoding, deadlines, EOF, wrong direction, early/
  late/duplicate/malformed packets, poison permanence, and no retry/reset;
- READY SPKI/procedure/channel/checks validation and absence of private metadata;
  exact SHA-256 over complete canonical READY/ARM/ACK packets, ACK `arm_sha256`
  equality, immutable grant prefix containing procedure/channel/READY only,
  proof ARM/ACK never enter grant/attempt, and ACK-before-claim hard gate;
- ARM G11BK commit/blob byte equality with retained pre-fork static identities,
  SIGN equality with both ARM and retained identities, and domain-valid mismatch
  rejection;
- exact five-field guardian digest segment after public-key digest in safe claim,
  post-ACK process line one, both G11BL projections, and postcrash parser, with
  omission/order/rename/equality mutants;
- bootstrap fork temporary channel inheritance, first reviewed channel close
  before gate/loader, removal of every private-key-close process field, and no
  ack/signal/line2/line3 private-key inference;
- fork-based Git pre-exec temporary channel inheritance under pinned housekeeping,
  exec-image/descendant noninheritance, no channel I/O, `pass_fds=()`, restored
  publisher set, and proof no Git child overlaps final SIGN;
- SIGN exact packet and 21-frame parser/domain/order/cap/hash, armed attempt/key/
  protocol equality, safe `attempt_evidence_commit == g11bl_commit`, claim SHA,
  fixed limitations/checks, unsafe/None/reorder/duplicate/second-sign mutants;
- guardian sign-once then mandatory zero/truncate/close/no-alias before RESULT,
  signature withheld on every cleanup failure, exact cleanup token, RESULT/
  EOF/reap/exit0 combinations, lost RESULT, send failure, unknown wait, and proof
  no recovery/resign/new guardian;
- publisher channel close and exact `{0,2}` restoration before G11BN, retained
  exact 26-root/21-frame/44-byte-SPKI/G11BM-wrapper/postcrash safe chain,
  quarantine/privacy, and all G11BJKI-O topology mutants.

Tests must prove publisher never owns keyfd, guardian is armed before claim,
temporary channel inheritance cannot become a valid signing request, signature
cannot leave before cleanup, and no ambiguous guardian/channel/reap state can
publish G11BN. Production helpers remain forbidden as expected oracles.

## Privacy, safety, observability, and rollback

Public records may contain only public SPKI/signature/digests, guardian procedure/
channel/READY/ARM/ACK digests, safe claim/process projections, public commit/blob
identities, fixed limitations, bounded booleans, and protocol tokens. They
contain no private key, keyfd, raw channel fd/inode/buffer, guardian/publisher
pid, private memfd metadata, raw signal/callback state, raw OpenSSL/Git output,
eligible/source/test/fixture/artifact content, prompt, URL, secret, search
evidence, model output, raw chat content, or private identifier.

Guardian/channel/cleanup failure is externally observable only through
content-free terminal reason categories. Poison state never echoes malformed
payload. No packet carries SCM_RIGHTS or private metadata. Any uncertainty stops
without fallback, oracle reuse, key recovery, resigning, or unsigned publication.

While uncommitted, rollback is deletion of this one G11BJKH document. Its commit
and document blob are unavailable until an authorized documentation commit and
are not prewritten. G11BJKG remains committed fail-closed evidence.

Observed G11BJKH documentation accounting:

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

This correction specifies but does not execute socket/fork/spawn, pinned runtime
housekeeping, guardian state-machine, OpenSSL, cleanup, Git, parser, crash, or
postcrash tests. It does not prove the future callback/import trust map or claim
that mandatory runtime housekeeping is absent. Failure to validate that map is
itself a fail-closed result.

Next gate:

```text
authorized after a G11BJKH documentation commit = G11BJKI independent correction check only
G11BJKH passing decision = not claimed
G11BJKJ correction anchor = unauthorized pending passing G11BJKI
G11BJKK bootstrap implementation = unauthorized
G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may create key before guardian fork, let publisher own keyfd,
claim before ACK, accept early/duplicate/invalid packets, allow arbitrary
callbacks/preexec code with channel/key capability, overlap Git with final SIGN,
release signature before cleanup, retry after poison/RESULT loss, restore any
private-key-close process field, or advance before passing G11BJKI.

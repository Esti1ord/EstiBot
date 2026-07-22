# Phase-17G11BJKJ V4 development frozen-test provenance three-session peercred/posix-spawn guardian correction

## Correction decision and committed interval

Committed G11BJKI fails G11BJKH because shared connected endpoints do not
authenticate fork-descendant senders, procedure/channel digests lack complete
byte manifests, guardian does not parse the actual safe claim it signs, and
inherited public private-key-fd fields are not fully removed. G11BJKJ is a new
standalone pre-content correction. It is not an anchor, does not claim passage,
and grants no runtime, downstream, or eligible authority.

```text
G11BJKH failed correction commit = 2a89cfb98602fe3e3dce0b741700fcd19a72e13a
G11BJKH document Git blob = ed8a8a97e32414d90e457f87dbf0c029507abde8

G11BJKI fail-closed independent-check commit =
  ac2f02b824cac02b25989c7ba99d8342404f594e
G11BJKI parent = 2a89cfb98602fe3e3dce0b741700fcd19a72e13a
G11BJKI document Git blob = 1881afcb3ef62d13023257befcc0172c30ef8a82
G11BJKI changed paths = exactly one added G11BJKI research document
```

```text
G11BJKI decision = fail closed
G11BJKJ status = draft correction
implementation/runtime/downstream/eligible authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
replace shared inherited connected endpoints with three disconnected,
SO_PEERCRED-authenticated sessions and replace fork-based guardian OpenSSL spawn
with one exact direct posix_spawn trust contract
```

Hypothesis:

```text
disconnecting before bootstrap/Git, accepting SIGN only from the original live
publisher, closing SIGN before spawn, returning RESULT on a separate authenticated
session, and signing the exact parsed safe claim closes sender/oracle ambiguity
```

This interval is documentation-only. It reads necessary committed research and
Git documentation identities. It does not access eligible frozen content or
actual size, source, test, fixture, artifact, fixed input, executable, OpenSSL,
network, model, or runtime evidence, and runs no implementation/test command.

## Correction 1: exact three-session topology

G11BJKJ retains guardian fork before any key/dynamic authority but replaces the
single long-lived connected channel with exactly three sessions:

```text
session 0: initial private socketpair for READY -> ARM -> ACK only
session 1: guardian abstract listener and one publisher SIGN connection
session 2: publisher abstract listener and one guardian RESULT connection
```

Every socket is Linux `AF_UNIX`, `SOCK_SEQPACKET | SOCK_CLOEXEC`, protocol 0.
No stream/pipe/filesystem-path/network/fallback channel exists. Each packet is
one bounded sequence-packet record; ancillary data and SCM_RIGHTS are forbidden.

The initial socketpair is created before guardian fork and before private key,
SPKI, directory map, grant, attempt, claim, or dynamic authority. After fork,
guardian creates the SIGN abstract listener and key. READY privately conveys the
listener address and rendezvous nonce. Neither value enters grant, claim,
process, G11BL/G11BM/G11BN, logs, or public documents. They are non-authority
routing values; sender authority is `SO_PEERCRED`, not secrecy.

After ACK, session 0 is fully shutdown/closed by both peers and safe claim is
forbidden until EOF, no-alias, and endpoint-absence checks complete. No guardian
fd exists in publisher during bootstrap, G11BL, G11BM, or Git.

After all G11BL/G11BM children are terminally reaped, original publisher creates
the private RESULT listener, connects once to guardian's SIGN listener, and sends
SIGN including the RESULT address/nonce. Both peers completely close session 1
before guardian starts signing. Guardian starts session 2 only after sign child
reap and complete private-key cleanup: it connects to publisher's RESULT
listener, mutually validates peer credentials, sends RESULT, closes, and exits0.

## Correction 2: exact abstract addresses, nonce, and private liveness

Each rendezvous nonce is exactly 16 bytes from the pinned kernel random primitive
and is encoded as 22-character unpadded base64url. Exact abstract address bytes
are:

```text
SIGN   = b"\x00qqh-g11-sign-v1-" + lowercase_hex(sign_nonce_16_bytes)
RESULT = b"\x00qqh-g11-result-v1-" + lowercase_hex(result_nonce_16_bytes)
```

Address byte length is fixed, below `sockaddr_un.sun_path`, contains one leading
NUL and no trailing NUL/path, and is encoded in packets as canonical unpadded
base64url. Collision, pre-existing bind, wrong length/prefix/encoding, alternate
namespace, or second bind stops. Nonce/address mismatch poisons the attempt but
knowledge of them conveys no signing authority.

Linux peer credentials are exact `(pid, uid, gid)` non-bool ints from
`SO_PEERCRED`. Guardian obtains original publisher credentials from its session-0
peer. Because a socketpair created before fork reports creator credentials,
publisher does not treat its session-0 peer credential PID as guardian PID;
publisher's exact guardian PID authority is the positive child PID returned by
the one guardian `fork()`, with uid/gid fixed by the same process contract.

Guardian privately opens one pinned Linux pidfd for original publisher before
key creation. The pidfd is never public and is closed by every OpenSSL child file
action. A readable/dead/mismatched pidfd, changed publisher peer credentials, or
original publisher exit poisons the attempt. This closes PID-reuse ambiguity;
SIGN/RESULT cannot be authorized by a later process that happens to reuse a PID.

## Correction 3: exact sender authentication and disconnect gates

Session 0:

- guardian and publisher validate socket type/domain/flags and expected initial
  peer credentials;
- only READY/ARM/ACK are legal;
- after ACK publisher and guardian each call exact shutdown, drain/observe EOF,
  close, enumerate aliases, and require endpoint absence;
- safe claim creation occurs only after both control flows reach disconnected
  state. Failure is no claim/no retry in that invocation.

Session 1:

- original publisher PID alone calls connect after every runtime/Git child reap;
- guardian accepts exactly one connection and immediately requires accepted
  `SO_PEERCRED == retained original publisher (pid,uid,gid)` and publisher pidfd
  still live;
- SIGN nonce/address/session schema must equal retained READY state;
- a fork child PID, same-uid sibling, stale/reused PID, second connection, wrong
  nonce, or malformed packet permanently poisons guardian;
- after one complete validated SIGN packet, publisher shutdowns write; guardian
  requires exact EOF, then both close and prove session/listener alias absence.

Guardian retains the SIGN listener only until direct sign `posix_spawn` begins.
The listener may transiently exist in the posix-spawn child but the frozen file
actions close it before exec; guardian parent closes it immediately after spawn
returns. No connected protocol endpoint exists during sign or cleanup.

Session 2 uses the opposite exact direction:

- publisher creates/binds/listens on RESULT address before sending SIGN and does
  not fork/spawn any later child;
- SIGN carries RESULT address/nonce privately;
- only after sign child terminal reap and cleanup success does guardian connect;
- guardian requires connected peer credentials equal retained original
  publisher and pidfd live;
- publisher accepts exactly one connection and requires peer credentials equal
  retained guardian fork PID/uid/gid;
- RESULT nonce/schema/attempt match; guardian sends one RESULT, shutdowns/closes,
  exits0; publisher requires packet, EOF, close, and exact guardian reap.

The SIGN OpenSSL child is already absent before session 2 can become connected.
Any credential, liveness, connect/accept, EOF, close, alias, packet, or reap
ambiguity is no G11BN/no retry.

## Correction 4: one canonical encoder and digest framing

All procedure/channel/packet/projection/claim manifests use the one protocol
encoder with exact arguments:

```text
ensure_ascii=True
allow_nan=False
separators=(',', ':')
sort_keys=False
UTF-8 of ASCII output
no LF
```

Only exact built-in dict/list/str/non-bool-int/bool/None domains declared below
are allowed. Duplicate keys, subclasses, floats/NaN/infinity, bytes in JSON,
wrong insertion order, alternate escaping, CR/LF, or noncanonical re-encoding
stop.

Exact encoder identity token stored in channel manifest is:

```text
python-json-ensure_ascii-true-allow_nan-false-separators-comma-colon-sort_keys-false-v1
```

Manifest SHA preimage is exact:

```text
domain_ascii || b"\x00" || u64be(len(canonical_json_bytes)) ||
canonical_json_bytes || b"\x00"
```

Procedure domain is
`qq-hermes.phase17.g11.signing-guardian-procedure-manifest.v1`; channel domain is
`qq-hermes.phase17.g11.signing-guardian-channel-manifest.v1`. The final NUL is
mandatory. `signing_guardian_procedure_sha256` and
`signing_guardian_channel_protocol_sha256` are lowercase SHA-256 hex over those
exact preimages.

## Correction 5: complete procedure manifest

Procedure manifest schema is
`phase-17g11-v2-signing-guardian-procedure-manifest-v1`, version 1, exact root:

```text
schema
schema_version
protocol_identifier
g11bk_commit
g11bk_document_blob
python_identity
libc_identity
loader_identity
startup_manifest
import_manifest
posix_spawn_manifest
openssl_identity
guardian_mode_manifest
cleanup_manifest
```

`python_identity`, `libc_identity`, and `loader_identity` exact nested order:

```text
path_token
sha256
implementation_or_soname
version_or_build_id
```

`startup_manifest` exact order:

```text
isolated_flags
argv_allowlist
environment_allowlist
environment_sha256
cwd_token
umask
stdio_fd_set
site_disabled
user_site_disabled
startup_hook_disabled
```

`import_manifest` exact order:

```text
ordered_builtin_modules
ordered_python_modules
ordered_extension_modules
ordered_dso_identities
dynamic_import_disabled
plugin_discovery_disabled
ctypes_cffi_disabled
register_at_fork_disabled
preexec_fn_disabled
manifest_sha256
```

The nested `manifest_sha256` hashes the preceding exact ordered import fields
under domain `qq-hermes.phase17.g11.guardian-import-startup.v1` with the same
length/final-NUL framing. Lists are capped at 256 entries; strings at 4,096;
complete procedure canonical bytes at 65,536.

`guardian_mode_manifest` exact order:

```text
single_threaded
allowed_operations
forbidden_operations
session_state_order
one_guardian
one_key
one_sign
poison_is_terminal
```

Allowed operations are the exact tuple for peercred/pidfd/socket protocol,
canonical parsing/hashing, memfd, direct posix_spawn, wait/reap, cleanup, and
exit. Forbidden operations enumerate loader/bootstrap/Git/source/test/network/
plugin/general callable/fork-after-guardian. No semantic category is accepted
without its exact ordered token list in manifest bytes.

`cleanup_manifest` exact order:

```text
zero_pwrite_complete_required
truncate_zero_required
close_required
alias_absence_required
cleanup_before_result
no_forensic_erasure_claim
no_retry
```

All values are exact bool True.

## Correction 6: direct pinned posix_spawn manifest

Guardian OpenSSL children use only pinned `os.posix_spawn`; `subprocess`, Popen,
fork+exec wrappers, `preexec_fn`, shell, and guardian `os.fork` are forbidden.
The pinned glibc/CPython trust fact is exact: the selected direct posix_spawn
path does not invoke `pthread_atfork` handlers or user callbacks. Authority comes
from frozen binary identities/startup/import manifest and this primitive, not an
unimplementable callback enumeration claim.

`posix_spawn_manifest` exact root order:

```text
primitive
glibc_no_pthread_atfork_callbacks
no_user_callback_path
file_actions_order
spawn_attributes
argv_vectors
environment
parent_cwd_umask
pipe_caps
wait_contract
```

Exact `file_actions_order` for each keygen/extract/sign command is:

```text
dup2 declared stdin source to fd0, or close fd0 for no-input command
dup2 declared stdout sink to fd1
dup2 sanitized stderr sink to fd2
dup2 keyfd to fixed child fd3
close original stdin/stdout/stderr pipe ends distinct from 0/1/2/3
close guardian listener fd
close guardian pidfd
close every remaining declared transient fd in ascending frozen token order
```

The guardian connected session fd is already absent before sign spawn. For
keygen/extract during session 0, file actions additionally close the connected
session-0 fd before exec. No unlisted fd may be open at spawn boundary.

`spawn_attributes` exact order:

```text
setsigmask
setsigdef
resetids
setsid
setpgroup
scheduler
```

Values are the exact frozen child mask/default catchable-signal set and exact
disabled `None` tokens for unsupported attributes. `argv_vectors` lists complete
argv for keygen, public extraction, sign, and public verify; private fd path is
exact `/proc/self/fd/3`. Environment is one exact minimal ordered map. Guardian
sets/verifies inherited cwd and umask before spawn and restores/verifies after.

Pipe caps are exact: public SPKI 44 bytes, signature 64 bytes, stderr 4,096 bytes,
payload 16,384 bytes, private DER 4,096 bytes. Wait contract uses targeted PID,
bounded timeout/TERM/KILL grace, retained WIFEXITED/WIFSIGNALED status, terminal
reap before output/state use, and fail closed on ECHILD without retained status.

The kernel child may transiently inherit declared listener/key/transient fds;
G11BJKJ does not deny that. No user callback runs, ordered file actions remove
listener/pidfd/transients, and the exec image receives only 0/1/2/3. It therefore
cannot send SIGN/RESULT or retain a protocol endpoint.

## Correction 7: complete channel manifest

Channel manifest schema is
`phase-17g11-v2-signing-guardian-channel-manifest-v1`, version 1, exact root:

```text
schema
schema_version
protocol_identifier
canonical_encoder_identity
socket_manifest
address_manifest
peercred_manifest
session_manifest
packet_caps
packet_schemas
poison_manifest
disconnect_manifest
```

`socket_manifest` exact order:

```text
family
type
protocol
cloexec
seqpacket_boundary_required
ancillary_forbidden
```

`address_manifest` exact order:

```text
namespace
sign_prefix
result_prefix
nonce_bytes
nonce_b64url_length
hex_length
address_length
runtime_values_public
runtime_values_authority
```

Last two are exact False. `peercred_manifest` exact order:

```text
socket_option
credential_order
pid_domain
uid_domain
gid_domain
original_publisher_from_initial_peer
guardian_pid_from_fork_result
publisher_pidfd_required
sign_accept_exact_match
result_connect_exact_match
result_accept_exact_match
```

`session_manifest` exact order:

```text
initial_sequence
initial_disconnect_before_claim
sign_connect_after_all_reaps
sign_disconnect_before_spawn
result_listener_owner
result_connect_after_cleanup
result_disconnect_before_guardian_exit
no_session_overlap
```

Exact sequences are the three sessions from Correction 1. `packet_caps` order is
READY, ARM, ACK, SIGN, RESULT with caps 8,192; 8,192; 4,096; 131,072; 4,096.

`poison_manifest` exact order:

```text
wrong_peer
wrong_nonce
wrong_session
wrong_state
early_packet
duplicate_packet
malformed_packet
truncated_packet
ancillary_packet
timeout
eof_or_close_ambiguity
poison_terminal
```

All are exact True. `disconnect_manifest` exact order:

```text
shutdown_required
eof_required
close_required
alias_absence_required
session0_before_claim
session1_before_sign_spawn
session2_before_exit
```

All are exact True.

## Correction 8: complete packet schemas

All packet roots start `schema,schema_version,message_type,protocol_identifier`.
Every version is exact non-bool int1; message type is the matching uppercase
token. Complete roots are:

```text
READY:
schema
schema_version
message_type
protocol_identifier
sign_address_b64url
sign_nonce_b64url
signing_guardian_procedure_sha256
signing_guardian_channel_protocol_sha256
publication_signing_public_key_spki_b64url
publication_signing_public_key_sha256
ready_checks

ARM:
schema
schema_version
message_type
protocol_identifier
attempt_id
guardian_authority_projection
guardian_authority_projection_sha256
signing_guardian_ready_sha256

ACK:
schema
schema_version
message_type
protocol_identifier
attempt_id
guardian_authority_projection_sha256
arm_sha256
publication_signing_public_key_sha256
status

SIGN:
schema
schema_version
message_type
protocol_identifier
sign_nonce_b64url
attempt_id
guardian_authority_projection
guardian_authority_projection_sha256
signing_guardian_arm_sha256
signing_guardian_ack_sha256
safe_claim_b64url
claim_sha256
signed_payload_b64url
signed_payload_sha256
result_address_b64url
result_nonce_b64url

RESULT:
schema
schema_version
message_type
protocol_identifier
result_nonce_b64url
attempt_id
publication_signing_public_key_sha256
signed_payload_sha256
signature_algorithm
ed25519_signature_b64url
cleanup_success_token
```

Packet schema literals are exact
`phase-17g11-v2-signing-guardian-{ready,arm,ack,sign,result}-v2`. Status is exact
`armed`, signature algorithm exact `Ed25519`, cleanup token exact
`private_key_zero_truncate_close_no_alias_complete_v1`.

Field domains: attempts/procedure/channel/packet/projection/claim/payload digests
are lowercase 64-hex; commits/blobs lowercase 40-hex; SPKI exactly 59-character
base64url decoding to RFC8410 44 bytes; signature exactly canonical base64url of
64 bytes; nonces exactly 22-character base64url; addresses canonical base64url
of the fixed abstract bytes; canonical packet strings must round-trip exactly.

Schema/message/status/algorithm/cleanup/protocol strings are exact declared
ASCII tokens capped at 256 bytes. `guardian_authority_projection` is exact dict
and at most 8,192 canonical bytes. `safe_claim_b64url` decodes to at most 65,536
bytes and its unpadded encoded length is at most 87,382. Signed payload decodes
to at most 16,384 bytes and its encoded length is at most 21,846. Nested dicts
are exact built-in dicts; version is exact non-bool int1. No unspecified field,
extra key, optional omission, null substitution, or alternate cap exists.

`ready_checks` exact nested order:

```text
guardian_mode_exact
sign_listener_bound
original_publisher_peercred_retained
original_publisher_pidfd_live
private_key_unique
private_key_no_alias
spki_exact_rfc8410
spki_digest_equal
procedure_manifest_equal
channel_manifest_equal
no_arm_seen
no_sign_seen
```

Every value is exact bool True. No nested map exceeds 4,096 canonical bytes.

Packet digest definitions use exact full canonical packet bytes and no packet
contains its own digest:

```text
signing_guardian_ready_sha256 = SHA256(READY canonical bytes)
signing_guardian_arm_sha256 = SHA256(ARM canonical bytes)
signing_guardian_ack_sha256 = SHA256(ACK canonical bytes)
```

ACK `arm_sha256` equals `signing_guardian_arm_sha256` byte-for-byte.

## Correction 9: exact guardian-authority projection

ARM carries one independently checkable authority projection, not a vague full-
grant assertion. Schema is
`phase-17g11-v2-signing-guardian-authority-projection-v1`, version1, exact order:

```text
schema
schema_version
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

Projection cap is 8,192 canonical bytes. Digest domain is
`qq-hermes.phase17.g11.guardian-authority-projection.v1` using the exact
length/final-NUL frame. Guardian requires G11BK commit/blob byte-equal retained
static identities, procedure/channel/READY/key equal retained actual state, and
all other fields exact type/domain. It retains exact projection bytes/digest.

ACK binds projection digest. Safe claim contains exact same projection bytes and
digest; SIGN repeats them. Any byte/digest difference poisons the attempt.

## Correction 10: exact public schema replacement

G11BJKJ supersedes inherited public grant/claim/process/G11BL/G11BM occurrence
of `private_key_fd_attestation` to exact zero. Guardian may retain a private
internal fd attestation, but it is never grant, claim, process, G11BL, G11BM,
G11BN, packet, log, or public schema data.

In grant, exact replacement segment is:

```text
publication_signing_public_key_spki_b64url
publication_signing_public_key_sha256
signing_guardian_procedure_sha256
signing_guardian_channel_protocol_sha256
signing_guardian_ready_sha256
openssl_identity
pure_owner_identities
```

Thus `openssl_identity` remains immediately after the guardian prefix and all
later inherited fields retain order. Grant contains no ARM/ACK digest.

In safe claim, process line1, G11BL claim projection, and G11BL process
projection, exact segment is:

```text
publication_signing_public_key_sha256
signing_guardian_procedure_sha256
signing_guardian_channel_protocol_sha256
signing_guardian_ready_sha256
signing_guardian_arm_sha256
signing_guardian_ack_sha256
openssl_identity
```

It occurs at the same public-key location before subsequent inherited fields.
Each schema has exactly one occurrence of each name. Process lines2-4 and G11BM
reuse only their inherited digest/projection references and contain no private-
key-fd or guardian session/peer fields.

## Correction 11: complete safe-claim authority bytes

Safe claim becomes exact schema
`phase-17g11-v2-prefork-safe-guardian-claim-v1`, version1, cap 65,536 canonical
bytes, exact root:

```text
schema
schema_version
protocol_identifier
attempt_id
g11bk_commit
g11bk_document_blob
grant_sha256
guardian_authority_projection
guardian_authority_projection_sha256
publication_directory_identities_sha256
publication_signing_public_key_sha256
signing_guardian_procedure_sha256
signing_guardian_channel_protocol_sha256
signing_guardian_ready_sha256
signing_guardian_arm_sha256
signing_guardian_ack_sha256
openssl_identity
bootstrap_identities
parent_cwd_attestation_sha256
parent_environment_attestation_sha256
stdout_capture_attestation_sha256
claim_path_token
receipt_path_token
```

Nested `openssl_identity` and `bootstrap_identities` retain their exact inherited
orders/digests; complete nested values count toward cap. Claim contains no
private-key fd/session address/nonce/pid/peer credential.

Claim SHA-256 is over exact complete canonical claim bytes. Claim O_EXCL/write/
fsync/chmod/mode-fsync/parent-fsync/close remains inherited. Process line1 is
created only after claim and repeats claim SHA plus exact five-digest segment.
G11BL commits exact safe claim bytes and process evidence.

## Correction 12: SIGN proves actual claim authority

SIGN carries `safe_claim_b64url` whose decoded bytes are capped at 65,536 and
must equal publisher's durable safe claim bytes. Guardian strictly decodes and
parses the complete schema/order/types/nested projections from Correction 11,
canonical-reencodes byte-equal, and recomputes `claim_sha256`.

Guardian requires:

- SIGN claim SHA equals recomputed safe-claim SHA and the exact 21-frame
  `claim_sha256`;
- claim guardian-authority projection bytes/digest equal retained ARM projection;
- claim five guardian digests equal guardian's actual READY/ARM/ACK packet
  digests and procedure/channel manifests;
- claim public key, attempt, G11BK commit/blob, directory digest, grant digest,
  and protocol equal retained READY/ARM/static state;
- `private_key_fd_attestation` and every session/peer/address/nonce field have
  exact zero occurrence;
- signed payload retains exact safe-G11BL-only 21-frame order and
  `attempt_evidence_commit == g11bl_commit`.

Only after every claim and payload equality may guardian sign once. It does not
accept a publisher-selected 64-hex claim hash without authority bytes.

## Correction 13: exact disconnect/spawn/cleanup/RESULT order

Live order is:

```text
pre-key initial socketpair and guardian fork
-> guardian SIGN listener/keygen/SPKI; READY
-> publisher projection/grant/attempt; ARM; guardian ACK
-> shutdown/EOF/close/noalias session0 on both sides
-> only then safe claim/bootstrap/G11BL/G11BM with publisher {0,2}
-> all children terminally reaped
-> publisher creates RESULT listener; original PID opens SIGN session
-> peercred/pidfd/nonce/projection/claim/payload validation
-> shutdown/EOF/close/noalias SIGN connected socket
-> direct posix_spawn sign; listener closed by child file action and parent
-> sign child terminal reap; signature retained guardian-private
-> zero/truncate/close/noalias key cleanup
-> guardian connects RESULT session; mutual peercred/nonce validation
-> RESULT; shutdown/EOF/close; guardian exit0
-> publisher terminal reap guardian, close RESULT listener, verify {0,2}
-> G11BN original publication
```

No connected protocol endpoint exists during sign/cleanup. RESULT session cannot
be active while sign child exists. Any wrong sender/session, early connect,
packet/EOF/alias ambiguity, cleanup/reap failure, lost RESULT, or pidfd death is
no G11BN/no retry/new guardian.

## Correction 14: exact RESULT-to-G11BN mapping

Only these RESULT values map to existing G11BN fields:

```text
publication_signing_public_key_sha256
signed_payload_sha256
signature_algorithm
ed25519_signature_b64url
```

G11BN public-key digest and signed-payload SHA must already equal values derived
from its exact 21-frame payload/READY; RESULT equality is an additional live
gate. Signature algorithm/value fill their existing exact positions.

Exact zero occurrence in G11BN root/document applies to:

```text
cleanup_success_token
signing_guardian_procedure_sha256
signing_guardian_channel_protocol_sha256
signing_guardian_ready_sha256
signing_guardian_arm_sha256
signing_guardian_ack_sha256
guardian_authority_projection
guardian_authority_projection_sha256
all session/address/nonce/peercred/pidfd fields
```

Guardian binding enters G11BN indirectly and durably through the signed exact
`claim_sha256`; no field is added to or reordered in the inherited 26-key root
or 21-frame payload. Cleanup token and peer/session facts are live publication
gates only.

## Correction 15: retained signed chain and postcrash verifier

G11BJKJ retains safe committed G11BL-only G11BN, exact equal
`attempt_evidence_commit == g11bl_commit`, exact 44-byte SPKI, fixed limitations,
exact 26-root/21-frame orders, G11BM one-line wrapper/semantic digest, fresh/lost
publication, terminal Git reap, and bare/unsafe/no-G11BL quarantine.

Postcrash verifier reads exact committed safe claim bytes from G11BL, enforces the
complete claim schema and zero-occurrence rules, recomputes claim SHA and guardian
authority projection digest, validates the exact five-digest segment across
claim/process/G11BL, then verifies the signed 21-frame claim SHA, SPKI/signature,
G11BK/G11BL/G11BM ancestry, path/tree/blob, directory, checks, limitations, and
endpoint rules. Runtime rendezvous/peer/cleanup fields are not reconstructed or
mistaken for G11BN schema.

## Correction 16: superseded contracts and cycle audit

G11BJKJ supersedes G11BJKH's shared connected endpoint across bootstrap/Git,
fork/Popen OpenSSL spawn trust map, semantic-only manifest digests, hash-only
claim validation, retained public `private_key_fd_attestation`, and ambiguous
RESULT projection.

The three-session graph is acyclic under the pinned Linux contract:

- guardian forks before key; session0 disconnects before safe claim/runtime;
- original publisher identity is SO_PEERCRED plus live pidfd, not nonce secrecy;
- fork descendants cannot authenticate as original PID;
- SIGN session is closed before posix_spawn; sign child has no connected endpoint;
- direct glibc posix_spawn runs no user/pthread-atfork callbacks and file actions
  close listener/pidfd before exec;
- guardian parses actual claim bytes and compares actual packet digests before
  consuming one sign;
- cleanup completes before guardian initiates RESULT session;
- RESULT mapping does not alter 26/21 schemas.

The remaining premise is explicit and independently testable: pinned Linux
`SO_PEERCRED`, pidfd, abstract sockets, and the selected glibc `posix_spawn`
semantics must match the frozen manifests. If the platform lacks them or the
binary/startup/import/file-action manifests cannot be established exactly, the
protocol stops. G11BJKJ does not claim passage in advance.

## Correction 17: superseding topology

| phase | direct parent | exact changed paths |
| --- | --- | --- |
| G11BJKJ three-session correction | G11BJKI | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkj-v4-development-frozen-test-provenance-three-session-peercred-posix-spawn-guardian-correction.md` only |
| G11BJKK independent check | G11BJKJ | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkk-v4-development-frozen-test-provenance-three-session-peercred-posix-spawn-guardian-independent-check.md` only |
| G11BJKL correction anchor | G11BJKK, only if pass | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkl-v4-development-frozen-test-provenance-three-session-peercred-posix-spawn-guardian-anchor.md` only |
| G11BJKM bootstrap implementation | G11BJKL | `qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_bootstrap.py`; `tests/test_language_mechanics_v4_frozen_test_provenance_bootstrap.py`; `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkm-v4-development-frozen-test-provenance-bootstrap-owner-implementation.md` |
| G11BJKN implementation check | G11BJKM | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkn-v4-development-frozen-test-provenance-bootstrap-owner-implementation-independent-check.md` only |
| G11BJKO implementation anchor | G11BJKN, only if pass | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjko-v4-development-frozen-test-provenance-bootstrap-owner-implementation-anchor.md` only |
| G11BJKP source/test freeze | G11BJKO | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkp-v4-development-frozen-test-provenance-bootstrap-owner-source-test-freeze.md` only; source/test unchanged |
| G11BJKQ freeze check | G11BJKP | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkq-v4-development-frozen-test-provenance-bootstrap-owner-freeze-independent-check.md` only; source/test unchanged |

G11BK remains preflight/literal procedure authority; G11BL safe runtime evidence,
G11BM result/failure, G11BN signed safe-publication verification. Guardian and
three sessions are internal one-attempt procedure, not endpoints.

## Independent test requirements

Future independent invented tests must cover at least:

- pre-key fork, initial socketpair credentials, explicit creator-PID semantics,
  pidfd liveness/PID reuse, abstract address/nonce lengths/encoding/collision,
  nonauthority proof, and three exact session directions;
- session0 READY/ARM/ACK shutdown/EOF/close/noalias before claim; publisher exact
  `{0,2}` through bootstrap/Git; SIGN/RESULT peercred matches and fork-child/
  same-uid/wrong-pid/stale-pid/early-connect permanent rejection;
- SIGN full receive then connection/listener closure before sign spawn, RESULT
  listener direction, no connected endpoint during sign/cleanup, sign child
  absent before RESULT connect, and all EOF/reap/lost-result mutants;
- exact canonical encoder and procedure/channel domain/u64/final-NUL preimages;
  every root/nested field/order/type/cap, duplicate/subclass/float/LF/order mutant;
- complete startup/import/DSO manifests, isolated argv/env/flags, no callback/
  plugin/dynamic-import path, exact binary identity and nested manifest digest;
- direct `os.posix_spawn` only, pinned glibc no-pthread-atfork fact, no Popen/
  fork/preexec, exact ordered file actions/attributes/argv/env/cwd/umask/pipes/
  wait, listener/session/pidfd closure, exec-image fd set, and transient-inherit
  wording mutants;
- full channel manifest, READY nested checks, all packet roots/domains/caps,
  packet full-byte digests, poison/disconnect rules, ancillary/truncation tests;
- authority projection exact bytes/digest/static G11BK equality, grant prefix,
  exact zero `private_key_fd_attestation`, full five-digest segment in claim/
  process line1/G11BL and no ARM/ACK in grant/attempt;
- SIGN exact safe-claim bytes cap/base64/canonical parse/hash, all claim root/
  nested fields, actual READY/ARM/ACK/projection/key/attempt/grant/directory
  comparisons, 21-frame claim SHA equality, and hash-only/reordered/forged claim
  rejection;
- sign-once, cleanup-before-result, direct result session, exact RESULT mapping
  into four existing G11BN fields, exact zero guardian/session/cleanup fields,
  retained 26/21/SPKI/wrapper/postcrash/quarantine/privacy, and G11BJKK-Q topology
  mutants.

Tests must prove a fork descendant cannot authenticate as original publisher,
no connected endpoint exists in sign child, guardian signs only the exact durable
claim authority, and no live-only RESULT field mutates G11BN schema. Production
helpers remain forbidden as expected oracles.

## Privacy, safety, observability, and rollback

Public records may contain only public SPKI/signature/digests, exact guardian
manifest/projection digests, safe claim/process projections, public commit/blob
identities, fixed limitations, bounded booleans, and protocol tokens. Abstract
addresses/nonces, raw peer credentials, pids/pidfds, socket identities, private
fd attestations, private key metadata, raw packets, raw OpenSSL/Git output,
eligible/source/test/fixture/artifact content, prompt, URL, secret, search
evidence, model output, raw chat content, and private identifiers are forbidden.

Wrong-peer/session/callback/spawn/cleanup/reap failures use content-free terminal
reasons. Packet poison never echoes payload. No private rendezvous or credentials
enter Git. Any uncertainty stops without fallback, key recovery, resigning,
session retry, or unsigned publication.

While uncommitted, rollback is deletion of this one G11BJKJ document. Its commit
and blob are unavailable until an authorized documentation commit and are not
prewritten. G11BJKI remains committed fail-closed evidence.

Observed G11BJKJ documentation accounting:

```text
eligible frozen content/actual-size queries = 0 / 0
source/test reads = 0 / 0
fixture/artifact/fixed-input operations = 0 / 0 / 0
owner/launcher/bootstrap/publisher/guardian/OpenSSL execution = 0 / 0 / 0 / 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
context/spec operations = 0 / 0
source/test modifications = 0 / 0
stage/commit operations = 0 / 0
```

## Known limitations and next gate

This correction specifies but does not execute Linux abstract sockets,
SO_PEERCRED, pidfd, direct posix_spawn, manifests, OpenSSL, cleanup, Git, claim
parser, crash, or postcrash behavior. Platform/binary/manifest mismatch is a
fail-closed result; no cross-platform fallback is authorized.

Next gate:

```text
authorized after a G11BJKJ documentation commit = G11BJKK independent correction check only
G11BJKJ passing decision = not claimed
G11BJKL correction anchor = unauthorized pending passing G11BJKK
G11BJKM bootstrap implementation = unauthorized
G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may keep session0 connected into runtime, authenticate by
nonce secrecy, omit pidfd liveness, let fork descendants pass peer checks, use
Popen/fork/preexec for guardian OpenSSL, leave manifests or nested schemas to
implementation choice, sign a hash without exact claim bytes, retain public
private-key-fd attestation, add RESULT/session fields to G11BN, or advance before
passing G11BJKK.

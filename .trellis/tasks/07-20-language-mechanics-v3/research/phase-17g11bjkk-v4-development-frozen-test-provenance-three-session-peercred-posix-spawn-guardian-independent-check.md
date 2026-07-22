# Phase-17G11BJKK V4 development frozen-test provenance three-session peercred/posix-spawn guardian independent check

## Independent-check decision

Committed G11BJKJ fails this independent three-session peercred/posix-spawn
guardian check.

The correction closes several G11BJKI findings in the right direction:

- Linux pre-fork socketpair peer credentials are treated as creator/original-
  publisher credentials rather than guardian credentials;
- long-lived connected endpoints are removed from bootstrap/Git and from the
  OpenSSL sign interval;
- accepted abstract-socket connections use kernel peer credentials, with a
  publisher pidfd intended to reject PID reuse;
- guardian receives and parses exact safe-claim bytes and compares its actual
  READY/ARM/ACK digests before signing;
- public `private_key_fd_attestation` has exact zero occurrence;
- RESULT maps exactly four existing values into the retained 26-key root and
  gives live-only guardian/session fields an exact-zero G11BN rule.

Material platform and schema gaps remain:

1. session-0 “both disconnected before claim” has no exact asymmetric
   shutdown/EOF order that lets publisher causally know guardian completed its
   close/no-alias path; the symmetric wording can deadlock or expose a future
   peer-close fact;
2. the peercred/pidfd/address manifest omits exact pidfd open/poll/close and
   namespace/credential rules, and a single `address_length` cannot represent
   the 49-byte SIGN address and 51-byte RESULT address;
3. direct `os.posix_spawn` avoids `pthread_atfork` directionally, but the claim
   of no user callback path omits CPython audit hooks and the manifest leaves
   attribute values, per-command file actions, argv/environment, signal state,
   cwd/umask recovery, pipe I/O, and wait timing to implementation;
4. procedure/channel nested manifests still contain semantic placeholders
   rather than complete exact JSON values, and ARM permits an 8,192-byte nested
   projection inside an 8,192-byte complete packet;
5. the declared complete safe-claim root omits inherited grant authority fields
   while the full in-memory grant is never durable, leaving `grant_sha256` as an
   unreconstructable publisher assertion in live guardian and postcrash paths.

Any one is sufficient to fail closed. G11BJKL cannot be an anchor and G11BJKM
cannot be authorized.

```text
G11BJKJ independent decision = fail closed
G11BJKL correction-anchor authorization = false
G11BJKM bootstrap implementation authority = false
G11BK/G11BL/G11BM/G11BN runtime authority = false
eligible fixed metadata/content authority = false
```

G11BJKJ remains committed failed correction evidence. A new standalone
pre-content correction and a later independent check are required.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11BJKJ correctly applies Linux
SO_PEERCRED/pidfd semantics to three disconnected sessions, proves both endpoint
closures before their gates, removes all connected endpoints before signing,
uses one exact callback-free direct os.posix_spawn contract, freezes complete
manifest/packet/claim schemas, compares actual ACK authority, maps RESULT without
changing 26/21, and leaves a complete postcrash-verifiable safe chain
```

Hypothesis:

```text
G11BJKJ may pass only if every peer identity and disconnect fact is causally
observable, every posix_spawn/file-action/attribute/pipe/wait value is valid for
the pinned Python API and frozen before implementation, all manifest and packet
caps compose, and safe claim contains every durable inherited authority needed
to reconstruct rather than merely repeat grant_sha256
```

Scope was limited to committed G11BJKJ, committed G11BJKI, necessary inherited
G11BJKD grant/root/frame definitions, necessary committed grant/claim identity
records, and Git documentation identities. No eligible frozen content or actual
size was queried. No source, test, fixture, artifact, fixed input, executable,
OpenSSL, network, model, or runtime evidence was read or executed.

No owner, launcher, bootstrap, publisher, guardian, evaluator, pytest, compile,
coverage, socket, spawn, or cryptographic command was run.

## Exact committed identity and ownership

```text
G11BJKI fail-closed independent-check commit =
  ac2f02b824cac02b25989c7ba99d8342404f594e
G11BJKI parent =
  2a89cfb98602fe3e3dce0b741700fcd19a72e13a
G11BJKI document Git blob =
  1881afcb3ef62d13023257befcc0172c30ef8a82

G11BJKJ three-session peercred/posix-spawn correction commit =
  e16831ad74e9623e8aa62dbeeaa32ee3c9833e7d
G11BJKJ parent =
  ac2f02b824cac02b25989c7ba99d8342404f594e
G11BJKJ document Git blob =
  737665516013dec72e6e393d7417a2a7eb117303
G11BJKJ changed paths = exactly one added G11BJKJ research document
```

G11BJKJ is the direct one-path correction child of G11BJKI. Commit isolation and
ancestry pass.

## Linux SO_PEERCRED creator and reconnect semantics audit

For an `AF_UNIX` socketpair created before guardian fork, Linux stores peer
credentials from the creator at socketpair creation. Both endpoints therefore
report the original publisher/creator PID, UID, and GID; the publisher cannot
derive guardian PID from session-0 `SO_PEERCRED`. G11BJKJ states this correctly.
Guardian PID authority instead comes from the positive child PID returned to
the original publisher by the sole guardian `fork()`.

For an accepted abstract Unix connection, the accepted server endpoint reports
credentials of the connecting process, while the connected client endpoint
reports the listening peer's credentials established by the Linux connection/
listen contract. Under the declared no-credential-change/same-namespace process
model this supports:

```text
SIGN accept: guardian observes original publisher connector
RESULT connect: guardian observes original publisher listener owner
RESULT accept: publisher observes guardian connector
```

A publisher fork child has a different PID and therefore cannot satisfy exact
SIGN accepted credentials merely by knowing address/nonce. A guardian
posix-spawn child also has a different PID and cannot satisfy publisher's RESULT
accept check.

Guardian fork PID cannot be reused before the publisher's exact guardian reap:
if guardian exits, its unreaped child status retains the PID. The RESULT-side
guardian-PID comparison is directionally sound.

These platform directions pass. They do not close the exact pidfd lifecycle,
namespace/credential manifest, or disconnect findings below.

## Material finding 1: session-0 bilateral disconnect is not causally closed

G11BJKJ requires both session-0 peers to:

```text
shutdown
drain/observe EOF
close
enumerate aliases
prove endpoint absence
```

and forbids safe claim until both control flows have reached disconnected state.
It does not freeze which peer performs `SHUT_WR` first, which peer reads EOF
first, whether `SHUT_RD`/`SHUT_RDWR` is forbidden, or which local no-alias check
must precede the final close that causes peer EOF.

If both peers wait for peer EOF before shutting down their own write direction,
the protocol deadlocks. If both call a full local shutdown first, a local EOF
does not causally prove the peer completed its later alias enumeration. If
guardian half-closes immediately after ACK, publisher can see EOF before
guardian has observed publisher EOF and completed guardian close/no-alias.

An implementable asymmetric sequence could make publisher shut down write after
ACK, let guardian observe publisher EOF, prove guardian's last local alias,
close guardian's last endpoint to cause publisher EOF, and only then let
publisher close and claim. G11BJKJ does not choose or freeze such a sequence.

“Both control flows reached disconnected” is not observable by publisher after
the last channel disappears unless the close order itself makes the fact causal.
No later acknowledgement is available or permitted. The current wording leaves
deadlock, half-close meaning, EOF ownership, and future-fact placement to
implementation.

The same generic shutdown/EOF/no-alias wording is reused for sessions 1 and 2.
Local connected-endpoint absence before sign spawn and publisher listener close
before `{0,2}` restoration are feasible, but their exact asymmetric EOF orders
must also be enumerated rather than inherited from the ambiguous session-0 rule.

This finding independently fails the claim gate.

## Material finding 2: peercred/pidfd/address manifest is incomplete

The original-publisher pidfd is the correct kind of capability to distinguish a
live retained task from later reuse of the same numeric PID after it has been
opened against the right process. G11BJKJ does not define a complete pidfd
protocol:

- exact `pidfd_open` API/token and flags;
- the causal check that session-0 publisher is still the task bound by the new
  pidfd at open time;
- exact poll/select API, event mask, readable/HUP/error interpretation, and
  before/after-check order around SIGN and RESULT connect/accept;
- close ownership on every guardian failure and normal exit;
- fd-set/alias checks proving pidfd is retained only by guardian and is closed
  in every spawned exec image;
- PID/user namespace and credential-transition assumptions under which numeric
  PID, UID, and GID equality is interpreted.

The channel manifest has only `publisher_pidfd_required` and semantic peercred
booleans; no exact pidfd/liveness nested schema exists. “Readable/dead/
mismatched” is not an API-complete state machine.

The abstract address schema contains a concrete contradiction. Exact bytes are:

```text
SIGN   = one leading NUL + 16-byte ASCII prefix + 32 lowercase hex = 49 bytes
RESULT = one leading NUL + 18-byte ASCII prefix + 32 lowercase hex = 51 bytes
```

`address_manifest` supplies only one scalar `address_length`. It cannot equal
both lengths. Separate exact SIGN/RESULT raw and encoded lengths are required.

The pinned kernel random primitive is also not named with an exact API, flags,
failure/short-read contract, or manifest field. Address collision/bind failure
is fail closed directionally, but runtime address generation remains an
implementation choice.

## SIGN and RESULT session topology audit

G11BJKJ creates session 1 only after bootstrap/Git children are terminally
reaped. Guardian validates the accepted connector as the original publisher by
exact peer credentials and publisher pidfd liveness. SIGN carries actual claim,
projection, packet digests, and the later RESULT rendezvous. Guardian closes its
accepted connected endpoint before direct sign spawn.

This removes a connected protocol endpoint from guardian and sign child in the
right direction. The SIGN listener may be inherited transiently by the direct
posix-spawn child, but a listener is not itself a connected packet endpoint.
Under a correct callback-free file-action path it can be closed before exec.

G11BJKJ also orders session 2 after sign-child terminal reap and complete key
cleanup. Publisher creates the listener before SIGN and promises not to fork or
spawn later. Guardian checks publisher credentials and pidfd on connect;
publisher checks guardian fork PID/UID/GID on accept. This reverse direction and
the RESULT-after-cleanup state transition are coherent.

Ordinary wrong-peer, early-connect, malformed packet, lost RESULT, guardian
nonzero exit, and expected-child reap ambiguity stop. The remaining failures are
the exact disconnect/no-alias proof and the posix-spawn contract, not the
high-level three-session graph.

## Material finding 3: the direct os.posix_spawn contract is not complete

Modern pinned glibc direct `posix_spawn` can avoid `pthread_atfork` handlers,
and CPython `os.posix_spawn` has no `preexec_fn` parameter. That direction is
substantially better than fork-based Popen.

The statement “no user callback path” is still false or incomplete under the
declared Python boundary. CPython emits an `os.posix_spawn` auditing event before
the native spawn. Registered Python or native audit hooks are user/native
callbacks in the guardian parent. G11BJKJ disables imports, plugins,
`register_at_fork`, ctypes/cffi, and `preexec_fn`, but never freezes
`sys.addaudithook`/native audit-hook absence, inherited audit hooks, or the exact
audit-event behavior in the pinned interpreter.

The `spawn_attributes` schema lists names but not valid exact values. Python's
API does not use one uniform disabled `None` domain:

- `resetids` and `setsid` are booleans;
- `setsigmask` and `setsigdef` are signal iterables with omitted/empty behavior
  that must be distinguished;
- `setpgroup` is an integer-or-omitted domain;
- `scheduler` is `None` or an exact policy/parameter tuple;
- platform support and errors for `setsid`/scheduler attributes must be fixed.

“Exact frozen child mask/default catchable-signal set and exact disabled None
tokens for unsupported attributes” therefore does not define a valid call.
Parent guardian dispositions, masks, Python signal handlers, interruption, and
restoration are also absent from the procedure manifest.

The file-action list is generic rather than one exact list per keygen, extract,
and sign call. It leaves unresolved:

- actual numeric/token fd allocation and collision rules for 0/1/2/3;
- whether and when the original keyfd is closed after `dup2` to fd3;
- the `keyfd == 3` branch and same-fd `dup2` behavior;
- exact pipe-end identities and all parent/child close orders;
- session-0 versus SIGN-listener action differences as full tuple lists;
- error handling and guardian fd restoration for each failed file action/spawn.

The document says `argv_vectors` lists complete argv and environment is one
exact minimal map, but it never lists either. It gives cwd/umask and pipe cap
categories without exact values/provenance for cwd, full environment entries,
pipe creation flags/capacity, write/read/drain order, or restoration on failure.

The wait contract omits exact timeout values, TERM/KILL grace values, monotonic
clock/deadline operations, output-drain concurrency, stdin-feed order, and
status/output precedence. Waiting for terminal status before draining bounded
pipes can deadlock if actual pipe capacity and child output/feed order are not
frozen; merely naming 44/64/4,096/16,384-byte logical caps is not a pipe
lifecycle.

These are values and branches required to construct the call, not future test
mutants. The direct-posix-spawn gate fails.

## Manifest preimage, self-reference, and nested-schema audit

The outer digest framing is exact and acyclic:

```text
domain ASCII
NUL
u64be canonical-JSON length
canonical JSON bytes
final NUL
```

Procedure and channel domains are distinct. The import nested digest excludes
its own `manifest_sha256` field and hashes the preceding ordered values. Packet
digests hash complete packet bytes without placing their own digest in that
packet. ARM precedes ACK and safe claim, so the five-digest sequence has no
future-value cycle. No unavoidable cryptographic self-reference was found in
this high-level graph.

The canonical JSON arguments and built-in-type restrictions are usefully
explicit. The manifest contents are not complete enough to instantiate those
bytes:

- `isolated_flags`, argv/environment allowlists, exact environment hash
  preimage, cwd token, stdio set, and umask values are not enumerated;
- import/module/DSO lists and each identity value/source are not enumerated;
- `allowed_operations`, `forbidden_operations`, and `session_state_order` are
  called exact token lists but the tokens/order are absent;
- `argv_vectors`, the minimal spawn environment, spawn attribute values,
  per-command file actions, pipe topology, and wait values are absent;
- `peercred_manifest` names `pid_domain`, `uid_domain`, and `gid_domain` without
  exact bounds/namespace semantics or values;
- `session_manifest` refers prose back to Correction 1 rather than containing
  exact JSON tokens for every transition and half-close direction;
- `packet_schemas` has no exact nested representation mapping each packet/root/
  nested field to schema literal, type, cap, and order;
- no pidfd, random-source, audit-hook, signal-state, fd-topology, or listener-
  backlog nested manifest closes the newly trusted operations.

Consequently two implementations can satisfy the prose while hashing different
manifest bytes. The outer preimage cannot cure missing inner values.

## Packet roots, domains, ready_checks, and cap composition audit

READY/ARM/ACK/SIGN/RESULT root orders, v2 schema literals, message types,
canonical encoder, nonce/address encodings, SPKI/signature sizes, packet full-
byte digests, and ACK-to-ARM digest equality are directionally exact.

`ready_checks` now has an explicit 12-field order and all-True value domain. It
contains no raw credential/pidfd/address value. Guardian self-attests private
key/listener/pidfd checks while publisher independently checks the public SPKI
and manifest digests. This closes the former unnamed nested-map gap
directionally.

One cap relation is impossible as written:

```text
guardian_authority_projection canonical cap = 8,192 bytes
complete ARM packet cap = 8,192 bytes
```

ARM must additionally contain its root keys, schema/version/type/protocol,
attempt, projection digest, READY digest, JSON punctuation, and escaping. An
allowed 8,192-byte projection can never fit inside an 8,192-byte complete ARM.
Either the nested cap must be strictly reduced by a frozen worst-case envelope
or the packet cap increased. Runtime code may not choose which.

SIGN's large cap is directionally plausible, but no exact worst-case sum proves
that a 65,536-byte decoded claim, its base64url form, an 8,192-byte projection,
a 16,384-byte payload/base64url form, addresses, keys, and JSON overhead remain
within 131,072 for every admitted escaped value. A passing correction must give
the arithmetic rather than rely on typical short values.

Address length inconsistency and missing nested `packet_schemas` representation
remain independent packet-manifest failures.

## Guardian authority projection and actual ACK comparison audit

ARM's authority projection has an explicit schema/root/domain frame and carries
attempt, static G11BK commit/blob, grant digest, directory digest, public-key
digest, procedure/channel digests, and actual READY digest. Guardian compares
the static and retained values, retains exact projection bytes, and ACK binds
its projection digest and exact ARM digest.

SIGN repeats projection bytes/digest, actual ARM/ACK digests, complete safe
claim bytes, claim digest, and signed payload. Guardian recomputes claim SHA,
parses the five guardian digests in claim, and compares them with its own actual
READY/ARM/ACK packets before signing. This closes G11BJKI's hash-only claim and
actual-ACK gap in the correct direction.

The projection does not make the full grant independently checkable. Guardian
accepts `grant_sha256` as a lowercase digest supplied by publisher in ARM and
repeated in claim; it never receives the complete immutable grant bytes or a
complete durable projection of all inherited grant authority. That becomes
material in the complete-safe-claim audit below.

## Public private-key-fd zero and grant replacement audit

G11BJKJ gives `private_key_fd_attestation` exact zero occurrence in grant,
claim, process, G11BL, G11BM, G11BN, packets, and public evidence. A guardian-
private internal fd attestation is separated from public authority. This closes
the old publisher-owned/private-fd schema contradiction.

The replacement grant segment places public SPKI/digest and procedure/channel/
READY digests before retained `openssl_identity` and `pure_owner_identities`,
with ARM/ACK absent from grant. This relative replacement direction is coherent.

## Material finding 4: the “complete” safe-claim root omits inherited authority

G11BJKJ declares a new complete safe-claim root containing grant digest,
guardian projection/digest, directory/public-key digests, the five guardian
digests, OpenSSL/bootstrap identities, three parent attestations, and two path
tokens.

The inherited grant contract is broader. Necessary committed grant records and
G11BJKD retain, among other authority:

```text
pure_owner_identities
worker_identities
launcher_identities
preflight_identities
authorized_test_blobs
within_public_cap
initial_target_absence
publication-directory grant values/projection
later inherited component-freeze identities
```

G11BJKD inserts its dynamic directory/public-key/OpenSSL segment immediately
before inherited `pure_owner_identities` and requires claim/process/G11BL/G11BM/
G11BN to project the same immutable grant values. It also states that the full
in-memory grant is never written to disk.

G11BJKJ's complete safe-claim root includes `bootstrap_identities` but neither
lists the other inherited authority fields nor explicitly supersedes them to
zero, folds them into a named exact projection, or defines a canonical grant
projection whose bytes are durable. `grant_sha256` alone cannot repair this:

- guardian receives no full grant bytes and can only domain-check/repeat the
  publisher-supplied digest;
- postcrash verifier has no durable full grant bytes from which to recompute it;
- omitted identity/cap/absence values cannot be compared with claim/process/
  G11BL or the signed claim after restart;
- implementation must choose whether the new root deleted, indirectly hashed,
  renamed, or accidentally omitted each inherited field.

If `grant_sha256` is intended to replace direct inherited projections, the
complete canonical projection bytes, root order, durability location, and
guardian/postcrash recomputation must be specified. If direct fields remain,
they must appear in the exact safe-claim root in inherited order. Neither choice
is made.

The safe claim therefore proves actual READY/ARM/ACK equality for the fields it
contains, but it is not a complete durable authority replacement. This finding
fails safe claim and postcrash gates.

## Cleanup, RESULT mapping, 26-root, and 21-frame audit

The high-level cleanup order remains:

```text
session1 connected endpoint absent
-> direct sign child terminally reaped
-> signature retained guardian-private
-> key zero/truncate/close/noalias
-> only then guardian creates session2
-> RESULT/EOF/guardian exit0/reap
```

Subject to the failed posix-spawn and disconnect contracts, this prevents the
normal sign child from owning a connected RESULT endpoint and prevents guardian
from intentionally releasing RESULT before cleanup.

G11BJKJ now maps exactly four RESULT fields to existing G11BN positions:

```text
publication_signing_public_key_sha256
signed_payload_sha256
signature_algorithm
ed25519_signature_b64url
```

It gives cleanup token, five guardian digests, guardian projection, and every
session/address/nonce/peercred/pidfd field exact zero occurrence in G11BN. This
is consistent with retaining the exact 26-key root and 21-frame payload and
treating cleanup/session facts as live release gates rather than signed future
facts. RESULT-to-G11BN mapping passes.

The inherited exact 44-byte SPKI, safe-only G11BL chain, equal
`attempt_evidence_commit == g11bl_commit`, 26-root/21-frame order, G11BM wrapper,
fixed checks/limitations, ancestry, path/tree/blob checks, and unsafe/bare
quarantine remain directionally unchanged.

Signed `claim_sha256` can bind all bytes of a complete committed safe claim.
Because the current safe claim is not a complete/reconstructable inherited
authority projection, postcrash verification can validate its listed fields and
five packet digests but cannot reconstruct the omitted grant authority or
`grant_sha256`. The 26/21 shape passes; the claimed complete postcrash authority
chain fails.

## Requested-point decisions

```text
session0 SO_PEERCRED creator/original-publisher semantics = pass
publisher guardian PID from fork result rather than session0 peercred = pass
session0 exact bilateral EOF/noalias-before-claim causality = fail
SIGN accepted SO_PEERCRED rejects publisher fork child PID = pass directionally
publisher pidfd closes later PID reuse after correct binding = pass directionally
exact pidfd open/liveness/event/close lifecycle = fail
RESULT guardian-side publisher peercred direction = pass
RESULT publisher-side guardian fork-PID peercred direction = pass
guardian fork PID reuse before exact parent reap = excluded/pass
SIGN/RESULT abstract reconnect SO_PEERCRED Linux direction = pass
one address_length for SIGN and RESULT = fail
exact random/address generation manifest = fail
SIGN connected guardian endpoint absent before spawn = pass directionally
global bilateral session1 EOF/noalias proof = fail/underspecified
RESULT session created only after sign-child reap and cleanup = pass directionally
global bilateral session2 EOF/noalias/listener closure proof = fail/underspecified
direct glibc posix_spawn no pthread_atfork direction = pass directionally
direct os.posix_spawn no user/native callback path = fail
Python/native audit-hook boundary = fail/omitted
posix_spawn attribute API domains and exact values = fail
per-command file actions and fd collision/close rules = fail
argv/environment/cwd/umask/pipe/wait manifest completeness = fail
procedure/channel outer digest preimages = pass
manifest high-level cycle/self-reference = pass directionally
complete nested manifest bytes = fail
packet root/schema literal/full-byte digest direction = pass
ready_checks exact field order = pass
ARM complete-cap versus nested-projection cap = fail
guardian authority projection/static G11BK equality = pass directionally
safe claim actual READY/ARM/ACK comparison = pass
public private_key_fd_attestation exact zero = pass
grant replacement relative segment = pass directionally
safe claim complete inherited authority root = fail
guardian/postcrash grant_sha256 recomputation = fail
RESULT exact four-field mapping = pass
G11BN guardian/session/cleanup exact-zero rule = pass
retained exact 26-root/21-frame shape = pass
complete postcrash safe authority chain = fail
G11BJKJ independent decision = fail closed
G11BJKL authorization = false
G11BJKM authorization = false
```

## Required correction set

A passing successor must at minimum:

1. freeze one exact asymmetric session-0 half-close/EOF/last-alias sequence in
   which publisher's final observed EOF causally follows guardian's completed
   local disconnect, then give equally exact session-1/session-2 shutdown,
   listener-close, and alias orders;
2. replace the single address length with exact SIGN and RESULT raw/base64url
   lengths and add the exact random API/flags/short-read/failure contract;
3. define a complete pidfd manifest: open API/flags, original-task binding,
   poll/event/death semantics, namespace/credential assumptions, check points,
   fd sets, aliases, child file actions, and every normal/failure close;
4. include Python and native audit hooks, parent signal callbacks, and all other
   pre-native-call callback paths in the pinned startup trust boundary; a no-
   callback claim must name the exact audit event behavior and prove no hook is
   registered;
5. replace generic posix-spawn prose with three complete Python-call manifests
   containing valid API values, exact argv/environment, numeric/token fd
   allocation, ordered file-action tuples and collisions, parent/child pipe
   topology, cwd/umask set/restore/error paths, signal attrs, exact deadlines,
   feed/drain/wait/reap order, and output/status precedence;
6. enumerate the exact JSON values for every startup/import/DSO/operation/
   session/peercred/packet-schema/pidfd/random/signal/fd nested manifest so the
   declared outer digest preimages produce one byte sequence;
7. make every nested/outer packet cap compositional, including a projection cap
   strictly below complete ARM capacity and an exact worst-case SIGN calculation;
8. define the complete safe-claim inherited authority root. Either include every
   retained grant projection in exact order, or make one complete canonical
   grant projection durable and provide it to guardian and postcrash verifier so
   `grant_sha256` is independently recomputable;
9. retain actual READY/ARM/ACK comparison, public private-key-fd exact zero,
   RESULT four-field mapping, G11BN exact-zero live fields, cleanup-before-
   RESULT, and the unchanged safe 26-root/21-frame chain.

These are pre-content requirements. Future implementation/tests may instantiate
and mutate a complete contract but may not choose the missing API values,
closure ordering, manifest bytes, caps, or authority fields.

## Privacy, access accounting, and rollback

This record contains only committed documentation identities, public protocol
and schema names, abstract Linux credential/pidfd/socket/spawn semantics, public
field names, and content-free counters. It contains no eligible frozen content
or new metadata, actual eligible size, source/test content, fixture, artifact/
fixed-input value, raw pid/uid/gid/pidfd/socket/address/nonce, private key, raw
packet, raw OpenSSL/Git output, chat/private identifier, prompt, URL, secret,
search evidence, or model output.

Observed G11BJKK operations:

```text
necessary committed research documents consulted = 8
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

While uncommitted, rollback is deletion of this one G11BJKK document. G11BJKJ
remains committed failed three-session peercred/posix-spawn correction evidence.

## Known limitations and next gate

This is a committed-document and platform-contract review. It does not execute
or inspect sockets, pidfds, Python/glibc spawn behavior, implementation,
source/tests, eligible data, OpenSSL, Git publication, runtime, crash, or
postcrash behavior. Platform claims were evaluated only against the committed
protocol contract; future executable checks remain unauthorized.

Next gate:

```text
authorized after a G11BJKK documentation commit = new standalone pre-content correction only
G11BJKL correction anchor = unauthorized
G11BJKM bootstrap implementation = unauthorized
G11BK/G11BL/G11BM/G11BN runtime work = unauthorized
eligible frozen metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may invent half-close order, pidfd events, credential/
namespace semantics, address lengths, audit-hook assumptions, posix-spawn values,
file actions, pipe/wait order, nested manifest bytes, cap reductions, or omitted
safe-claim authority. It may not treat a repeated `grant_sha256` as independent
proof when neither guardian nor postcrash verifier receives recomputable grant
authority, and it may not advance before a new correction passes an independent
check.

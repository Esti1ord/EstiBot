# Phase-17G11BJKL V4 development frozen-test provenance asymmetric-session durable-grant posix-spawn correction

## Correction decision and committed interval

Committed G11BJKK fails G11BJKJ on bilateral disconnect causality, address/
random/pidfd exactness, direct-posix-spawn API completeness, manifest values and
caps, and incomplete durable grant authority. G11BJKL is a new standalone pre-
content correction. It is not an anchor, does not claim passage, and grants no
runtime, downstream, or eligible authority.

```text
G11BJKJ failed correction commit = e16831ad74e9623e8aa62dbeeaa32ee3c9833e7d
G11BJKJ document Git blob = 737665516013dec72e6e393d7417a2a7eb117303

G11BJKK fail-closed independent-check commit =
  9cbe181fe582ed88ca3b47c58fcf1f7021c2d53c
G11BJKK parent = e16831ad74e9623e8aa62dbeeaa32ee3c9833e7d
G11BJKK document Git blob = b5455aaaac3a343ee786b0f5b7b1fbe933e8f73a
G11BJKK changed paths = exactly one added G11BJKK research document
```

```text
G11BJKK decision = fail closed
G11BJKL status = draft correction
implementation/runtime/downstream/eligible authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
freeze executable asymmetric close sequences, complete Linux random/pidfd and
direct os.posix_spawn contracts, and make all inherited grant authority durable,
guardian-verifiable, and postcrash-recomputable
```

Hypothesis:

```text
CLOSE0 plus directed EOF order, exact spawn calls/manifests, and one complete
durable grant projection remove the remaining causality, cap, callback, and
unreconstructable-grant gaps without changing G11BN 26/21
```

This interval is documentation-only. It reads necessary committed research and
Git documentation identities. It does not access eligible frozen content or
actual size, source, test, fixture, artifact, fixed input, executable, OpenSSL,
network, model, or runtime evidence, and runs no implementation/test command.

## Correction 1: session-0 CLOSE0 and asymmetric disconnect

Session 0 packet sequence becomes exactly:

```text
guardian READY
publisher ARM
guardian ACK
publisher CLOSE0
EOF publisher-write -> guardian-read
EOF guardian-write/close -> publisher-read
```

CLOSE0 schema is `phase-17g11-v2-signing-guardian-close0-v1`, version1, exact
root and types:

```text
schema: exact schema token, ASCII <= 128
schema_version: exact non-bool int 1
message_type: exact ASCII CLOSE0
protocol_identifier: exact inherited protocol token <= 256
attempt_id: lowercase 64-hex
signing_guardian_ack_sha256: lowercase 64-hex
```

Publisher receives/validates ACK, recomputes exact ACK packet SHA, sends one
complete CLOSE0, and requires complete send. It then calls only
`shutdown(SHUT_WR)`; `SHUT_RD` and `SHUT_RDWR` are forbidden. Publisher retains
its read side and waits under the session deadline.

Guardian receives exactly one CLOSE0, requires attempt and ACK digest equality,
then reads exact peer EOF. Before altering its write side it enumerates process
fds and proves no alias of the current session endpoint exists. Only then it
calls `shutdown(SHUT_WR)`, closes that last endpoint unambiguously, proves local
endpoint/alias absence, and continues guardian service.

Publisher's observed EOF is causally downstream of guardian's successful
CLOSE0 parse, publisher EOF observation, local no-alias proof, and guardian
write shutdown/last-endpoint close. Publisher then closes its endpoint,
enumerates no alias, requires guardian still live/not waitable, and only then
creates safe claim.

Error branches are exact:

- publisher ACK/CLOSE0/send/shutdown failure: close local endpoint, no claim;
- guardian CLOSE0/hash/state/EOF/noalias/shutdown/close failure: poison, destroy
  key, close listener/session, exit nonzero, no RESULT;
- publisher timeout/read/error/non-EOF/guardian already waitable: no claim;
- any duplicate/extra packet: poison;
- no branch repairs, retries, reverses direction, or treats ordinary close as
  proof without exact EOF.

The order cannot deadlock: publisher produces write EOF first; guardian consumes
it before producing the EOF publisher awaits.

## Correction 2: exact SIGN-session close order

Original publisher connects after all bootstrap/Git children are terminally
reaped and sends exactly one SIGN. Publisher completes the packet send, calls
`shutdown(SHUT_WR)`, retains read side, and waits for EOF.

Guardian authenticates peer credentials/pidfd/nonce, completely receives and
validates SIGN, then reads publisher EOF. Guardian proves no alias of accepted
socket, calls `shutdown(SHUT_WR)`, closes accepted socket, closes SIGN listener,
and proves both local connected/listener identities and aliases absent.

Publisher reads guardian EOF, closes its connected socket, proves no alias, and
does not create any later child. Guardian requires its own local connected/
listener set absent before direct `os.posix_spawn`. The publisher's already
half-closed remote descriptor is keyless and cannot be inherited by guardian's
child; publisher closes it on EOF. No system-wide close acknowledgement is
claimed beyond these causal local/peer EOF facts.

Packet validation, EOF, shutdown, accepted/listener close, or noalias failure is
terminal no-sign/no-RESULT. Guardian never spawns while its accepted socket or
listener remains locally open.

## Correction 3: exact RESULT-session close order

Publisher creates RESULT listener before SIGN and forks/spawns no later child.
Guardian may connect only after sign child terminal reap and complete cleanup.
After mutual peer authentication guardian sends one RESULT and completes send,
then calls `shutdown(SHUT_WR)` and retains read side.

Publisher receives and validates exactly one RESULT and then exact guardian EOF.
Publisher calls `shutdown(SHUT_WR)`, closes accepted RESULT socket, closes RESULT
listener, proves both and all aliases absent, and retains guardian child for
targeted reap.

Guardian reads publisher EOF, closes its RESULT socket, proves no session/listener
alias exists, closes publisher pidfd and remaining private protocol fds, verifies
exact terminal fd set, and exits0. Publisher then terminally reaps exact guardian
and requires WIFEXITED/exit0 before G11BN.

RESULT/send/EOF/shutdown/close/noalias/pidfd-close/exit/reap ambiguity is no
G11BN. The order cannot deadlock: guardian produces write EOF first; publisher
consumes it and produces the EOF guardian awaits.

## Correction 4: address sizes and exact random source

Exact nonce/address values are:

```text
nonce raw bytes = 16
nonce unpadded base64url chars = 22
nonce lowercase hex chars = 32

SIGN raw address = 1 leading NUL + 16-byte ASCII prefix + 32 hex = 49 bytes
SIGN unpadded base64url chars = 66
RESULT raw address = 1 leading NUL + 18-byte ASCII prefix + 32 hex = 51 bytes
RESULT unpadded base64url chars = 68
```

The values 66 and 68 follow canonical base64url arithmetic and supersede the
single inherited `address_length` field.

Random generation uses only pinned `os.getrandom`. First call is exactly
`os.getrandom(16, 0)`. A positive short read retains bytes and repeats with
`os.getrandom(remaining, 0)` until exactly 16. EINTR retries without discarding
progress; zero bytes, any other exception, length overflow, wrong type, or extra
bytes stop. Flags are exact non-bool int0, so the call uses blocking kernel
semantics. `/dev/urandom`, `random`, secrets, OpenSSL RNG, time, PID, and fallback
are forbidden.

SIGN nonce is generated by guardian after pre-key fork and before listener bind.
RESULT nonce is generated by original publisher after G11BM/all-child reap and
before RESULT bind/SIGN construction. Address collision/EADDRINUSE/bind mismatch
poisons the attempt; no second nonce/address is generated in that invocation.

## Correction 5: exact pidfd and namespace contract

Guardian calls exactly:

```text
os.pidfd_open(original_publisher_pid, 0)
```

after session-0 peer credential capture and before key creation. PID is exact
positive non-bool int from Linux SO_PEERCRED; flags exact non-bool int0. The
process contract fixes one PID namespace and user namespace from startup through
guardian exit: no `setns`, `unshare`, clone namespace flag, setuid/setgid,
credential change, exec, or reparenting is allowed.

The returned fd is normalized to guardian protocol fd12. If raw fd is 12 it is
retained after exact flag/type checks; otherwise fd12 must be absent, `dup2`/
close relocation succeeds, and raw fd becomes absent. Collision, alias, wrong
pidfd type/flags, fd reuse, or extra alias stops. Raw PID/fd never enters public
evidence.

Liveness check uses pinned `poll` with timeout0 and only the pidfd registered.
Exact live result is an empty event list/mask. Any `POLLIN`, `POLLHUP`, `POLLERR`,
`POLLNVAL`, other bit, readability, exception, EINTR ambiguity, or changed fd
identity means dead/unknown and poisons the attempt.

Checks occur after open, before READY, before/after ARM, before CLOSE0 completion,
before SIGN accept, after SIGN parse, before each posix_spawn, after each child
reap, before cleanup, before RESULT connect, and before normal pidfd close.
Every OpenSSL child file action closes fd12 before exec. Every guardian failure
performs best-effort key cleanup then unambiguous pidfd close; pidfd close failure
forces nonzero exit. Normal close occurs only in session-2 sequence above.

## Correction 6: audit/startup authority for direct os.posix_spawn

Pinned interpreter path is exact `/usr/bin/python`. It starts in clean isolated
mode with exact flags:

```text
-I
-S
-E
-s
-B
```

Startup argv is exact interpreter path plus these flags plus the one reviewed
literal entry token. Environment allowlist order/value is:

```text
LANG = C
LC_ALL = C
PATH = /usr/bin:/bin
HOME = /nonexistent
PYTHONHASHSEED = 0
PYTHONNOUSERSITE = 1
```

No other environment key exists. Site/user-site/startup hooks, custom embedding,
native third-party extension, `ctypes`, `cffi`, plugin/import discovery, and
dynamic code registration are forbidden. Exact imported module token order is:

```text
builtins
sys
os
signal
select
socket
fcntl
hashlib
json
base64
struct
time
errno
stat
```

Only pinned built-in/stdlib implementations and their manifest-listed DSOs are
allowed. `sys.addaudithook` and native `PySys_AddAuditHook` registration paths
have exact occurrence/count zero from process startup; authority derives from
pinned Python/libc/loader/DSO/import bytes and clean startup, not an impossible
enumeration of arbitrary external hooks.

CPython emits exact audit event `os.posix_spawn` with `(path, argv, env)`. With
zero registered hooks, dispatch invokes no user callback. Procedure manifest
still allows only that exact event name and exact per-command argument values;
audit machinery may not read/write channel/key or mutate spawn arguments.
Unexpected audit hook/event/callback path is fail closed before claim.

## Correction 7: exact Python posix_spawn API values

Every guardian OpenSSL call is exactly:

```text
os.posix_spawn(
  path,
  argv,
  env,
  file_actions=exact_command_tuple,
  setpgroup=None,
  resetids=False,
  setsid=False,
  setsigmask=(),
  setsigdef=exact_sorted_catchable_signal_tuple,
  scheduler=None,
)
```

`path` is exact `/usr/bin/openssl`. `setsigmask` is exact empty tuple. The
catchable tuple is ascending numeric `signal.valid_signals() - {SIGKILL,
SIGSTOP}` captured under pinned startup and frozen in procedure manifest; set,
list, different order, missing/extra signal, or platform drift stops. Parent
guardian blocks all catchable signals around fd normalization/spawn construction,
restores its exact saved mask after successful spawn, and stops/cleans on restore
failure.

`setpgroup=None`, `scheduler=None`, and bool values above are passed explicitly;
omission, 0 substitution, unsupported setsid/scheduler request, or alternate API
domain is forbidden. Shell, subprocess, Popen, fork, vfork wrapper, preexec_fn,
and posix_spawnp are exact zero.

## Correction 8: exact OpenSSL argv and environment

Exact absolute argv vectors are:

```text
keygen:
/usr/bin/openssl
genpkey
-algorithm
ED25519
-outform
DER
-out
/proc/self/fd/3

extract:
/usr/bin/openssl
pkey
-in
/proc/self/fd/3
-inform
DER
-pubout
-outform
DER

sign:
/usr/bin/openssl
pkeyutl
-sign
-rawin
-inkey
/proc/self/fd/3
-keyform
DER
```

No optional flag, digest, provider, config, input/output filename, or trailing
argument exists. Exact minimal environment order/value is:

```text
LANG = C
LC_ALL = C
PATH = /usr/bin:/bin
HOME = /nonexistent
OPENSSL_CONF = /dev/null
```

Guardian cwd remains exact verified repository root token and umask exact 077;
it snapshots both before command, sets only if already equal, and verifies
unchanged after spawn/reap. It never chdir during child lifetime.

These vectors are the only authorized document-layer contract. Their support is
not claimed until G11BJKM independently validates the pinned OpenSSL identity;
unsupported flag/DER/raw Ed25519 behavior is fail closed, not implementation
permission to choose another argv.

## Correction 9: numeric fd normalization and exact file actions

Guardian protocol parent fds are normalized to:

```text
keyfd = 10
SIGN listener = 11
publisher pidfd = 12
session0 endpoint = 13
stdin read/write = 20/21
stdout read/write = 22/23
stderr read/write = 24/25
/dev/null O_RDWR = 26
```

Targets must be absent before acquisition. Relocation algorithm is exact: if raw
fd equals target, verify flags/identity and retain; otherwise target must be
absent, `dup2(raw,target)` succeeds, raw closes unambiguously, and enumeration
proves one target/no alias. Source==child target 0/1/2/3 is impossible because
all normalized sources are >=10; occurrence stops rather than inventing a same-
fd branch.

Pipes use `os.pipe2(O_CLOEXEC | O_NONBLOCK)` and are normalized to the fixed
pairs. `/dev/null` uses `O_RDWR | O_CLOEXEC | O_NOFOLLOW` and fd26. No unlisted
fd may be open at spawn boundary.

Exact Python file-action tuples, in order, are:

```text
keygen:
(POSIX_SPAWN_DUP2, 26, 0)
(POSIX_SPAWN_DUP2, 26, 1)
(POSIX_SPAWN_DUP2, 25, 2)
(POSIX_SPAWN_DUP2, 10, 3)

extract:
(POSIX_SPAWN_DUP2, 26, 0)
(POSIX_SPAWN_DUP2, 23, 1)
(POSIX_SPAWN_DUP2, 25, 2)
(POSIX_SPAWN_DUP2, 10, 3)

sign:
(POSIX_SPAWN_DUP2, 20, 0)
(POSIX_SPAWN_DUP2, 23, 1)
(POSIX_SPAWN_DUP2, 25, 2)
(POSIX_SPAWN_DUP2, 10, 3)
```

All pipe pairs 20-25 and devnull26 are created/normalized for every command, even
when one stream is unused, so file-action presence is not conditional. Exact
close suffixes are:

```text
keygen:
(POSIX_SPAWN_CLOSE,10)
(POSIX_SPAWN_CLOSE,11)
(POSIX_SPAWN_CLOSE,12)
(POSIX_SPAWN_CLOSE,13)
(POSIX_SPAWN_CLOSE,20)
(POSIX_SPAWN_CLOSE,21)
(POSIX_SPAWN_CLOSE,22)
(POSIX_SPAWN_CLOSE,23)
(POSIX_SPAWN_CLOSE,24)
(POSIX_SPAWN_CLOSE,25)
(POSIX_SPAWN_CLOSE,26)

extract:
(POSIX_SPAWN_CLOSE,10)
(POSIX_SPAWN_CLOSE,11)
(POSIX_SPAWN_CLOSE,12)
(POSIX_SPAWN_CLOSE,13)
(POSIX_SPAWN_CLOSE,20)
(POSIX_SPAWN_CLOSE,21)
(POSIX_SPAWN_CLOSE,22)
(POSIX_SPAWN_CLOSE,23)
(POSIX_SPAWN_CLOSE,24)
(POSIX_SPAWN_CLOSE,25)
(POSIX_SPAWN_CLOSE,26)

sign:
(POSIX_SPAWN_CLOSE,10)
(POSIX_SPAWN_CLOSE,11)
(POSIX_SPAWN_CLOSE,12)
(POSIX_SPAWN_CLOSE,20)
(POSIX_SPAWN_CLOSE,21)
(POSIX_SPAWN_CLOSE,22)
(POSIX_SPAWN_CLOSE,23)
(POSIX_SPAWN_CLOSE,24)
(POSIX_SPAWN_CLOSE,25)
(POSIX_SPAWN_CLOSE,26)
```

Closing fd10 after dup2 leaves only child fd3 key capability. For keygen/extract,
fd13 session0 is included. For sign, fd13 is required absent before action-list
construction and therefore has no close tuple; connected SIGN socket is already
absent and fd11 listener is closed by file action. Original pipe ends, listener,
pidfd, session, keyfd, and devnull are all absent from exec image. Exec image
exact fd set is `{0,1,2,3}`. File-action creation/spawn failure leaves parent fds
intact for explicit cleanup; no partial child success is inferred.

## Correction 10: nonblocking I/O, deadlines, wait, and precedence

Exact command deadline is 10,000 milliseconds from `time.monotonic_ns()` sampled
immediately before posix_spawn. Selector poll quantum is 50 milliseconds. TERM
grace is 1,000 ms and KILL grace 1,000 ms. Targeted signals/waits use exact child
PID; no process group or descendant claim exists.

Parent closes child-only pipe ends immediately after spawn. It runs one
nonblocking selector loop:

- keygen: no stdin feed; drain stderr; stdout is `/dev/null`;
- extract: no stdin feed; concurrently drain stdout and stderr;
- sign: feed exact payload bytes through fd21 while concurrently draining stdout
  and stderr; close fd21 only after all bytes, or on failure.

Partial writes/reads progress; EAGAIN waits; EINTR retries within deadline. EPIPE
before full SIGN payload, zero-progress write, read error, premature EOF,
unexpected stdout, stdout overflow, stderr overflow, or selector error marks I/O
failure and triggers termination. Caps are keygen stdout0; extract stdout44;
sign stdout64; stderr4096; SIGN input16384.

The loop performs targeted `waitpid(pid,WNOHANG)` while feeding/draining and
continues draining until both output pipes EOF after retained terminal status.
On deadline it sends TERM, continues drain/wait for 1,000ms, then KILL and
continues for 1,000ms. Failure to terminally reap after KILL grace is fatal.

Exact failure precedence is:

```text
spawn/fd/action failure
> input/output/overflow/EPIPE failure
> deadline/TERM/KILL/reap failure
> signaled/nonzero child status
> malformed or wrong-length output
> post-command fd/key/cwd/umask mismatch
```

Success requires terminal WIFEXITED/exit0, complete feeds, EOF drains, exact
output length/grammar, sanitized stderr policy, and restored parent fd topology.

## Correction 11: complete manifest actual values

Procedure manifest retains G11BJKJ root and uses these exact ordered token values:

```text
allowed_operations = [
  "socketpair", "abstract_bind_listen_accept_connect", "so_peercred",
  "pidfd_open_poll_close", "getrandom", "canonical_json", "sha256",
  "memfd_create", "fd_normalize_enumerate", "posix_spawn", "selector_io",
  "waitpid_signal_reap", "zero_truncate_close", "shutdown_eof_close", "exit"
]
forbidden_operations = [
  "loader", "bootstrap", "git", "source_read", "test_read", "eligible_read",
  "network", "plugin", "dynamic_import", "ctypes", "cffi", "audit_hook_add",
  "register_at_fork", "fork_after_guardian", "subprocess", "popen",
  "preexec_fn", "shell", "general_sign_api", "retry_after_poison"
]
session_state_order = [
  "PREKEY_FORK", "READY_SENT", "ARMED", "ACK_SENT", "CLOSE0_RECEIVED",
  "SESSION0_CLOSED", "CLAIM_ALLOWED", "SIGN_ACCEPTED", "SIGN_CLOSED",
  "SIGN_CHILD_REAPED", "KEY_CLEANED", "RESULT_CONNECTED", "RESULT_SENT",
  "RESULT_CLOSED", "EXITED"
]
```

Manifest booleans `single_threaded`, `one_guardian`, `one_key`, `one_sign`, and
`poison_is_terminal` are exact True. Startup/import lists and env/argv values are
exactly Corrections 6-8. Python/libc/loader/OpenSSL/DSO SHA values are actual
lowercase 64-hex post-commit grant values placed directly into the canonical
manifest, never token placeholders at runtime. If those actual values cannot be
captured by the authorized static identity owner, procedure digest cannot be
formed and G11BJKL stops.

Channel manifest actual values include:

```text
family="AF_UNIX"
type="SOCK_SEQPACKET|SOCK_CLOEXEC"
protocol=0
ancillary_forbidden=True
sign_raw_length=49
sign_b64url_length=66
result_raw_length=51
result_b64url_length=68
nonce_bytes=16
nonce_b64url_length=22
nonce_hex_length=32
random_api="os.getrandom"
random_flags=0
peercred_option="SO_PEERCRED"
credential_order=["pid","uid","gid"]
same_pid_namespace=True
same_user_namespace=True
credential_change_forbidden=True
pidfd_api="os.pidfd_open"
pidfd_flags=0
pidfd_live_poll_mask=0
```

Session sequence values are exactly:

```text
initial_sequence=["READY","ARM","ACK","CLOSE0","PUBLISHER_SHUT_WR",
"GUARDIAN_READ_EOF","GUARDIAN_NOALIAS","GUARDIAN_SHUT_WR_CLOSE",
"PUBLISHER_READ_EOF","PUBLISHER_CLOSE_NOALIAS","CLAIM_ALLOWED"]
sign_sequence=["CONNECT_PEERCRED","SIGN","PUBLISHER_SHUT_WR",
"GUARDIAN_READ_EOF","GUARDIAN_NOALIAS","GUARDIAN_SHUT_WR_CLOSE_ACCEPTED",
"GUARDIAN_CLOSE_LISTENER","PUBLISHER_READ_EOF","PUBLISHER_CLOSE_NOALIAS",
"POSIX_SPAWN_ALLOWED"]
result_sequence=["CLEANUP_COMPLETE","GUARDIAN_CONNECT_PEERCRED","RESULT",
"GUARDIAN_SHUT_WR","PUBLISHER_READ_EOF","PUBLISHER_SHUT_WR_CLOSE_ACCEPTED",
"PUBLISHER_CLOSE_LISTENER_NOALIAS","GUARDIAN_READ_EOF",
"GUARDIAN_CLOSE_NOALIAS_PIDFD_CLOSE","GUARDIAN_EXIT0","PUBLISHER_REAP"]
```

Signal manifest exact root/value is `parent_block_all_catchable=True`, child
`setsigmask=[]`, child `setsigdef=sorted_catchable`, restore required True. FD
manifest is the numeric map/action lists from Correction 9. Random/pidfd/peercred
manifests use the exact APIs/checkpoints above, not semantic placeholders.

`packet_schemas` is an ordered array READY, ARM, ACK, CLOSE0, SIGN, RESULT. Each
entry is an exact object with order:

```text
schema_literal
message_type
complete_cap
field_descriptors
```

Each field descriptor is exact `[name,type,domain,cap]` in packet root order.
Types are `ascii_token`, `nonbool_int`, `lower_hex40`, `lower_hex64`,
`b64url_fixed`, `b64url_bounded`, `ordered_dict`, or `bool`; domains/caps are
the literal values declared in Corrections 4, 12, and 13. `b64url_bounded` is
canonical unpadded base64url: the decoded cap is determined by the protocol
boundary named by the descriptor domain, while the encoded maximum is the
descriptor cap. Padding, alternate alphabets, whitespace, and any value that
does not survive a decode/re-encode canonical round trip unchanged are
rejected. No descriptor is generated later.

## Correction 12: packet roots and compositional caps

READY/ACK/RESULT roots remain G11BJKJ. ARM complete cap increases to 65,536 and
carries `grant_authority_projection` plus digest. CLOSE0 is Correction 1. SIGN no
longer repeats a projection dict; it extracts projection from safe claim.

Exact ARM root:

```text
schema
schema_version
message_type
protocol_identifier
attempt_id
grant_authority_projection
grant_sha256
signing_guardian_ready_sha256
```

Exact SIGN root:

```text
schema
schema_version
message_type
protocol_identifier
sign_nonce_b64url
attempt_id
signing_guardian_arm_sha256
signing_guardian_ack_sha256
safe_claim_b64url
claim_sha256
signed_payload_b64url
signed_payload_sha256
result_address_b64url
result_nonce_b64url
```

Packet caps are:

```text
READY 8192
ARM 65536
ACK 4096
CLOSE0 4096
SIGN 131072
RESULT 4096
```

Projection cap is 32,768; safe claim decoded cap 65,536; payload decoded cap
16,384. Worst-case SIGN arithmetic is:

```text
safe_claim_b64url 87,382
+ payload_b64url 21,846
+ sign address 66
+ sign nonce 22
+ result address 68
+ result nonce 22
+ five 64-hex fields 320
+ all fixed keys/schema/protocol/quotes/punctuation envelope 4,096
= 113,822 < 131,072
```

No projection dict appears separately in SIGN. ARM worst case is projection
32,768 plus fixed/digest envelope at most 4,096 = 36,864 < 65,536. Safe claim
worst case is projection32,768 plus all other authority/attestations envelope at
most16,384 =49,152 <65,536. Escaped runtime strings are prohibited or already
bounded inside these nested caps.

Exact `packet_schemas` field-descriptor arrays are below. Each descriptor is
`[name,type,domain,cap]` and order is packet root order:

```text
READY = [
["schema","ascii_token","phase-17g11-v2-signing-guardian-ready-v2",128],
["schema_version","nonbool_int","1",1],
["message_type","ascii_token","READY",16],
["protocol_identifier","ascii_token","phase-17g11-terminal-artifact-verification-v2",256],
["sign_address_b64url","b64url_fixed","abstract_sign_address",66],
["sign_nonce_b64url","b64url_fixed","nonce16",22],
["signing_guardian_procedure_sha256","lower_hex64","sha256",64],
["signing_guardian_channel_protocol_sha256","lower_hex64","sha256",64],
["publication_signing_public_key_spki_b64url","b64url_fixed","rfc8410_spki44",59],
["publication_signing_public_key_sha256","lower_hex64","sha256",64],
["ready_checks","ordered_dict","ready_checks_v2",4096]
]

ARM = [
["schema","ascii_token","phase-17g11-v2-signing-guardian-arm-v3",128],
["schema_version","nonbool_int","1",1],
["message_type","ascii_token","ARM",16],
["protocol_identifier","ascii_token","phase-17g11-terminal-artifact-verification-v2",256],
["attempt_id","lower_hex64","sha256",64],
["grant_authority_projection","ordered_dict","durable_grant_projection_v1",32768],
["grant_sha256","lower_hex64","domain_sha256",64],
["signing_guardian_ready_sha256","lower_hex64","packet_sha256",64]
]

ACK = [
["schema","ascii_token","phase-17g11-v2-signing-guardian-ack-v3",128],
["schema_version","nonbool_int","1",1],
["message_type","ascii_token","ACK",16],
["protocol_identifier","ascii_token","phase-17g11-terminal-artifact-verification-v2",256],
["attempt_id","lower_hex64","sha256",64],
["grant_sha256","lower_hex64","domain_sha256",64],
["arm_sha256","lower_hex64","packet_sha256",64],
["publication_signing_public_key_sha256","lower_hex64","sha256",64],
["status","ascii_token","armed",16]
]

CLOSE0 = [
["schema","ascii_token","phase-17g11-v2-signing-guardian-close0-v1",128],
["schema_version","nonbool_int","1",1],
["message_type","ascii_token","CLOSE0",16],
["protocol_identifier","ascii_token","phase-17g11-terminal-artifact-verification-v2",256],
["attempt_id","lower_hex64","sha256",64],
["signing_guardian_ack_sha256","lower_hex64","packet_sha256",64]
]

SIGN = [
["schema","ascii_token","phase-17g11-v2-signing-guardian-sign-v3",128],
["schema_version","nonbool_int","1",1],
["message_type","ascii_token","SIGN",16],
["protocol_identifier","ascii_token","phase-17g11-terminal-artifact-verification-v2",256],
["sign_nonce_b64url","b64url_fixed","nonce16",22],
["attempt_id","lower_hex64","sha256",64],
["signing_guardian_arm_sha256","lower_hex64","packet_sha256",64],
["signing_guardian_ack_sha256","lower_hex64","packet_sha256",64],
["safe_claim_b64url","b64url_bounded","canonical_safe_claim",87382],
["claim_sha256","lower_hex64","sha256",64],
["signed_payload_b64url","b64url_bounded","signed_payload",21846],
["signed_payload_sha256","lower_hex64","sha256",64],
["result_address_b64url","b64url_fixed","abstract_result_address",68],
["result_nonce_b64url","b64url_fixed","nonce16",22]
]

RESULT = [
["schema","ascii_token","phase-17g11-v2-signing-guardian-result-v3",128],
["schema_version","nonbool_int","1",1],
["message_type","ascii_token","RESULT",16],
["protocol_identifier","ascii_token","phase-17g11-terminal-artifact-verification-v2",256],
["result_nonce_b64url","b64url_fixed","nonce16",22],
["attempt_id","lower_hex64","sha256",64],
["publication_signing_public_key_sha256","lower_hex64","sha256",64],
["signed_payload_sha256","lower_hex64","sha256",64],
["signature_algorithm","ascii_token","Ed25519",16],
["ed25519_signature_b64url","b64url_fixed","signature64",86],
["cleanup_success_token","ascii_token","private_key_zero_truncate_close_no_alias_complete_v1",128]
]
```

`ready_checks_v2` exact nested descriptor/value order is:

```text
guardian_mode_exact=True
sign_listener_bound=True
sign_address_lengths_exact=True
random_contract_exact=True
original_publisher_peercred_retained=True
original_publisher_pidfd_live=True
pidfd_namespace_contract_exact=True
private_key_unique=True
private_key_no_alias=True
spki_exact_rfc8410=True
spki_digest_equal=True
procedure_manifest_equal=True
channel_manifest_equal=True
no_arm_seen=True
no_sign_seen=True
```

## Correction 13: complete durable grant-authority projection

Exact schema is `phase-17g11-v2-durable-grant-authority-projection-v1`, version1,
complete canonical cap32,768, root order:

```text
schema
schema_version
protocol_identifier
actual_preflight_anchor_commit
actual_preflight_anchor_document_blob
attempt_id
publication_directory_identities
publication_directory_identities_sha256
publication_signing_public_key_spki_b64url
publication_signing_public_key_sha256
signing_guardian_procedure_sha256
signing_guardian_channel_protocol_sha256
signing_guardian_ready_sha256
openssl_identity
bootstrap_identities
pure_owner_identities
worker_identities
launcher_identities
preflight_identities
authorized_test_blobs
within_public_cap
initial_target_absence
claim_path_token
receipt_path_token
```

This is the complete public authority replacement. Direct duplicate inherited
grant fields outside this nested projection have exact zero occurrence in safe
claim/process/G11BL/G11BM public schemas except the required five-digest mirror
segment named below. `private_key_fd_attestation` has exact zero everywhere
public.

Nested exact orders:

```text
publication_directory_identities:
schema, schema_version, repository_root, dot_trellis, tasks, task_directory, research

pure_owner_identities:
implementation_commit, source_git_blob, test_git_blob,
independent_check_commit, implementation_anchor_commit, source_freeze_commit,
frozen_source_git_blob, freeze_check_commit

worker_identities / launcher_identities:
implementation_commit, source_git_blob, test_git_blob,
implementation_record_git_blob, independent_check_commit,
independent_check_document_git_blob, implementation_anchor_commit,
implementation_anchor_document_git_blob, source_freeze_commit,
source_freeze_document_git_blob, frozen_source_git_blob, frozen_test_git_blob,
freeze_check_commit, freeze_check_document_git_blob

preflight_identities:
preflight_commit, preflight_document_git_blob, independent_check_commit,
independent_check_document_git_blob, anchor_parent_commit,
anchor_document_path_token

authorized_test_blobs / within_public_cap:
evaluator, publisher

bootstrap_identities:
bootstrap_implementation_commit, bootstrap_implementation_document_blob,
bootstrap_source_commit, bootstrap_source_git_blob, bootstrap_source_length,
bootstrap_source_sha256, bootstrap_test_commit, bootstrap_test_git_blob,
bootstrap_independent_check_commit, bootstrap_independent_check_document_blob,
bootstrap_implementation_anchor_commit,
bootstrap_implementation_anchor_document_blob, bootstrap_freeze_commit,
bootstrap_freeze_document_blob, bootstrap_freeze_check_commit,
bootstrap_freeze_check_document_blob
```

`openssl_identity` exact order is:

```text
path_token
binary_sha256
version_string
version_sha256
command_vectors_sha256
environment_sha256
posix_spawn_manifest_sha256
```

Publication directory nested cap is reduced/superseded to8,192; bootstrap4,096;
pure2,048; worker4,096; launcher4,096; preflight2,048; OpenSSL4,096;
authorized/within512 each. All commits/blobs are lowercase40, SHA lowercase64,
source length non-bool int1..1,048,576, map booleans exact, path tokens fixed
separator-free basenames. Aggregate projection cap remains32,768.

Projection SHA preimage domain is
`qq-hermes.phase17.g11.durable-grant-authority-projection.v1` with inherited
domain/NUL/u64/canonical/final-NUL framing. `grant_sha256` is redefined as this
exact digest; no hash of an unwritten full in-memory dict remains authoritative.

## Correction 14: ARM, safe claim, SIGN, and postcrash grant proof

ARM carries complete projection dict and `grant_sha256`. Guardian canonical-
parses, enforces every nested order/type/cap, recomputes digest, compares static
G11BK/procedure/channel/READY/public-key values with retained actual state, and
retains exact projection bytes/digest before ACK.

Safe claim exact schema is
`phase-17g11-v2-prefork-safe-guardian-claim-v2`, version2, cap65,536, root:

```text
schema
schema_version
protocol_identifier
attempt_id
grant_authority_projection
grant_sha256
publication_signing_public_key_sha256
signing_guardian_procedure_sha256
signing_guardian_channel_protocol_sha256
signing_guardian_ready_sha256
signing_guardian_arm_sha256
signing_guardian_ack_sha256
parent_cwd_attestation_sha256
parent_environment_attestation_sha256
stdout_capture_attestation_sha256
claim_path_token
receipt_path_token
```

The five guardian fields occur immediately after public-key digest. They mirror
projection procedure/channel/READY and actual ARM/ACK digests. All direct
pure/worker/launcher/preflight/bootstrap/OpenSSL/directory/cap/absence duplicates
outside nested projection are exact zero.

Process line1 and G11BL claim/process projections carry exact claim SHA,
`grant_sha256`, and the same five-field segment/order. SIGN carries complete safe
claim only, not separate projection. Guardian parses claim, extracts projection,
recomputes grant/claim SHA, compares retained ARM projection bytes/digest and
actual READY/ARM/ACK, and requires 21-frame `claim_sha256` equality before sign.

Postcrash verifier reads committed safe claim from G11BL, recomputes complete
projection/grant/claim digests, verifies five-field mirrors across process/G11BL,
then verifies signed 21 frames and inherited ancestry/path/blob/directory/SPKI/
checks/limitations. No unreconstructable in-memory-grant hash remains.

## Correction 15: retained RESULT/G11BN and cleanup rules

G11BJKL retains cleanup-before-RESULT, one-shot/poison/no retry, safe-G11BL-only,
exact44-byte SPKI, fixed limitations, G11BM wrapper, and exact26-root/21-frame.

Only RESULT public-key digest, signed-payload SHA, algorithm, and signature map
to existing G11BN fields. CLOSE0, cleanup token, projection, grant/session/random/
peercred/pidfd/manifests and five guardian digests have exact zero occurrence in
G11BN. Guardian authority enters indirectly through signed exact claim SHA. No
new root/frame or reorder is authorized.

## Correction 16: cycle/API/cap audit

The protocol is acyclic under its declared pinned contract:

- ACK exists before CLOSE0; guardian close produces publisher EOF before claim;
- complete durable projection exists before ARM and is retained in claim;
- ARM/ACK remain future-free for grant while claim mirrors their later digests;
- SIGN carries claim once, not a duplicated projection;
- SIGN connection/listener are locally absent before spawn;
- direct posix_spawn has no registered audit hook/user callback and exact file
  actions remove listener/session/pidfd before exec;
- cleanup completes before RESULT connection;
- postcrash recomputes every authority digest from committed claim.

Address/cap arithmetic is closed. Python `os.posix_spawn` argument shapes and
OpenSSL argv are frozen as the only candidate, but not claimed executable in this
documentation-only interval. If pinned Python rejects explicit arguments, audit
policy cannot be established, or pinned OpenSSL rejects the exact argv/DER/raw
contract, G11BJKM must fail closed rather than choose alternatives.

## Correction 17: superseding topology

| phase | direct parent | exact changed paths |
| --- | --- | --- |
| G11BJKL asymmetric/grant correction | G11BJKK | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkl-v4-development-frozen-test-provenance-asymmetric-session-durable-grant-posix-spawn-correction.md` only |
| G11BJKM independent check | G11BJKL | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkm-v4-development-frozen-test-provenance-asymmetric-session-durable-grant-posix-spawn-independent-check.md` only |
| G11BJKN correction anchor | G11BJKM, only if pass | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkn-v4-development-frozen-test-provenance-asymmetric-session-durable-grant-posix-spawn-anchor.md` only |
| G11BJKO bootstrap implementation | G11BJKN | `qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_bootstrap.py`; `tests/test_language_mechanics_v4_frozen_test_provenance_bootstrap.py`; `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjko-v4-development-frozen-test-provenance-bootstrap-owner-implementation.md` |
| G11BJKP implementation check | G11BJKO | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkp-v4-development-frozen-test-provenance-bootstrap-owner-implementation-independent-check.md` only |
| G11BJKQ implementation anchor | G11BJKP, only if pass | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkq-v4-development-frozen-test-provenance-bootstrap-owner-implementation-anchor.md` only |
| G11BJKR source/test freeze | G11BJKQ | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkr-v4-development-frozen-test-provenance-bootstrap-owner-source-test-freeze.md` only; source/test unchanged |
| G11BJKS freeze check | G11BJKR | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjks-v4-development-frozen-test-provenance-bootstrap-owner-freeze-independent-check.md` only; source/test unchanged |

## Independent test requirements

Future independent invented tests must cover at least:

- exact CLOSE0 root/hash/order, asymmetric session0/1/2 shutdown/EOF/close/
  listener/noalias sequences, no-deadlock scheduling, every error/race/guardian-
  exit branch, and claim/spawn/exit gates;
- 49/66 and51/68 address arithmetic, nonce22/hex32, exact getrandom short/EINTR/
  zero/error/collision contracts and no fallback;
- pidfd_open flags/namespace/credential binding, normalization/alias/poll event
  masks/checkpoints/child-close/failure/normal close and PID reuse;
- clean `/usr/bin/python` startup flags/argv/env/import/DSO manifests, audit event
  exact arguments, zero Python/native audit hooks, signal masks/defaults, and
  forbidden callback/embedding/import mutants;
- exact three `os.posix_spawn` API calls, argv/env, numeric fd normalization,
  source-target/collision branches, all file-action tuples, exec fd set, parent
  cleanup/restoration, cwd/umask, pipe caps and topology;
- nonblocking feed/drain/select/wait deadlines, partial/EAGAIN/EINTR/EPIPE/EOF/
  overflow, TERM/KILL grace, terminal reap, output/status precedence;
- exact procedure/channel manifests including actual ordered operation/session/
  packet descriptor values, domain/u64/finalNUL hashes, nested cap/order/type
  mutants and unavailable actual binary identity stop;
- packet roots READY/ARM/ACK/CLOSE0/SIGN/RESULT, complete descriptors, ARM cap,
  SIGN 113822 arithmetic, projection/claim cap mutants;
- complete durable grant projection all nested inherited authority, exact
  grant SHA recomputation in guardian/claim/postcrash, private-key-fd zero, direct
  duplicate zero, five-digest mirrors and claim SHA/21-frame equality;
- retained cleanup/RESULT four-field mapping, G11BN live fields zero, safe26/21,
  SPKI/wrapper/postcrash/quarantine/privacy and G11BJKM-S topology mutants.

Tests must prove publisher EOF causally follows guardian session0 success,
OpenSSL exec sees only0/1/2/3, guardian/postcrash recompute the same complete
grant authority, and no cap/API/manifest choice remains for implementation.
Production helpers remain forbidden as expected oracles.

## Privacy, safety, observability, and rollback

Public records may contain only public grant/claim/SPKI/signature/digests,
commits/blobs, fixed limitations/booleans/tokens. Raw addresses/nonces, PIDs/
UIDs/GIDs/pidfds, socket/fd identities, private key/fd attestation, actual
runtime masks/events, raw packets/output, eligible/source/test/fixture/artifact
content, prompt, URL, secret, search evidence, model output, raw chat content,
and private identifiers are forbidden.

Failures use content-free terminal categories. No fallback random/spawn/argv/
grant schema exists. Any uncertainty stops without retry, resign, session reuse,
or unsigned publication.

While uncommitted, rollback is deletion of this one G11BJKL document. Its commit
and blob are unavailable until authorized documentation commit and are not
prewritten. G11BJKK remains committed fail-closed evidence.

Observed G11BJKL documentation accounting:

```text
eligible frozen content/actual-size queries = 0 / 0
source/test reads = 0 / 0
fixture/artifact/fixed-input operations = 0 / 0 / 0
owner/launcher/bootstrap/publisher/guardian/OpenSSL execution = 0 / 0 / 0 / 0 / 0 / 0
socket/pidfd/posix_spawn/runtime operations = 0 / 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
network/model/QQ operations = 0 / 0 / 0
context/spec operations = 0 / 0
source/test modifications = 0 / 0
stage/commit operations = 0 / 0
```

## Known limitations and next gate

This correction freezes one candidate Python/OpenSSL/platform contract but does
not execute it. Actual binary hashes/version strings remain post-commit grant-
bound manifest values because executable access is forbidden in this interval.
If those values or exact APIs cannot be established later under authorization,
the correction fails closed; implementation may not substitute alternatives.

Next gate:

```text
authorized after a G11BJKL documentation commit = G11BJKM independent correction check only
G11BJKL passing decision = not claimed
G11BJKN correction anchor = unauthorized pending passing G11BJKM
G11BJKO bootstrap implementation = unauthorized
G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may use symmetric close, omit CLOSE0, retry getrandom/address,
weaken pidfd events/namespaces, register audit hooks, use Popen/fork/preexec,
change exact posix_spawn arguments/argv/env/fds/deadlines, hash an unwritten grant,
duplicate omitted authority outside projection, add live fields to G11BN, or
advance before passing G11BJKM.

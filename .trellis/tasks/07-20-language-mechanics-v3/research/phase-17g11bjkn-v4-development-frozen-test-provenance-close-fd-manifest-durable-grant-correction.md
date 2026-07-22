# Phase-17G11BJKN V4 development frozen-test provenance close/fd/manifest durable-grant correction

## Correction decision and committed interval

Committed G11BJKM fails G11BJKL on close causality, fixed-fd normalization,
sign file-action validity, child/parent pipe status, startup/audit actual-value
capture, ACK uniqueness, projection descriptors/cap proof, and safe-claim mirror
rules. G11BJKN is the required new standalone pre-content correction. It is not
an anchor, does not claim passage, and grants no implementation, runtime,
downstream, or eligible authority.

```text
G11BJKL correction commit = a27fce2cd46668189cb352c56e2be47de43df8f0
G11BJKM fail-closed independent-check commit =
  19c9e9a036f787a4eb3943606ad9596da063537f
G11BJKM parent = a27fce2cd46668189cb352c56e2be47de43df8f0
G11BJKM document Git blob = d6913b3d63e48a79ac12c5a6b946f73223f17609
G11BJKM changed paths = exactly one added G11BJKM research document

G11BJKM decision = fail closed
G11BJKN phase = standalone correction, not anchor
G11BJKN passing decision = not claimed
implementation/runtime/downstream/eligible authority = false
```

## Goal, hypothesis, baseline, variables, and scope

Goal:

```text
remove the remaining implementation choices and contradictions from the
three-session close protocol, fd10-26 normalization and spawn lifecycle,
clean-startup/audit manifest, unique ACK, and durable inherited grant schema
without changing the retained G11BN 26-root/21-frame publication architecture
```

Hypothesis:

```text
direct last-endpoint close, explicit non-consuming guardian liveness, exact
CLOEXEC/status transitions, command-specific open/close/register sets, one
deterministic startup/module capture, one ACK v4 root, and leaf-complete grant
descriptors make the documentation contract independently checkable while
leaving actual pinned Python/OpenSSL support to the later implementation gate
```

Baseline is committed G11BJKL as failed by committed G11BJKM. Independent
variables changed in this correction are only:

- close/shutdown API and causal gates for sessions 0, 1, and 2;
- parent fixed-fd normalization, child/parent pipe flags, file actions, pidfd
  poll registration, per-command cleanup, and signal-mask restoration;
- literal-entry and complete module/loader/DSO actual-manifest capture;
- ACK root/schema version, durable-projection leaf descriptors/cap arithmetic,
  and safe-claim direct-mirror authority.

Retained controls are one guardian, one in-memory key, one sign, poison-is-
terminal behavior, exact getrandom/address arithmetic, unique OpenSSL argv
candidate, cleanup-before-RESULT, RESULT four-field mapping, public private-key-
fd absence, and exact G11BN 26-root/21-frame shape.

This interval is documentation-only. It consults necessary committed research
and Git documentation identities. It does not query eligible frozen metadata,
content, or actual size; read source, test, fixture, artifact, or fixed-input
content; inspect executables; or execute Python guardian logic, OpenSSL, socket,
pidfd, posix-spawn, test, network, model, or runtime operations.

## Correction 1: exact close ownership and API

Every protocol socket has exactly one owning Python `socket.socket` object in
its current process. Before a terminal close, the owner records the positive
non-bool `fileno()`, enumerates process fds, proves that no other descriptor or
socket object aliases the same open file description, and verifies the expected
socket identity. The terminal close API is exactly the owning object's
`socket.socket.close()` once. Success requires `fileno() == -1` and a subsequent
fd enumeration in that same process showing the former numeric descriptor and
identity absent. `os.close` behind a live socket object, `detach`, duplicate
owners, garbage-collection close, `closefrom`, and implicit destructor proof are
forbidden.

The only shutdown API is:

```text
socket.socket.shutdown(socket.SHUT_WR)
```

and it is used only by the side that has completed its one packet send and must
produce the first directional EOF. A side whose terminal close is intended to
produce peer EOF must not call `SHUT_WR`, `SHUT_RD`, or `SHUT_RDWR` first.

Post-close enumeration is a local fail-stop diagnostic. Peer EOF proves the
successful close of a pre-proven unique last connected endpoint; it does not
claim to prove a later enumeration instruction. Safety gates below depend on
the last-close fact itself. Each process separately requires its own post-close
enumeration before its next locally controlled privileged transition.

## Correction 2: session-0 CLOSE0 and claim causality

Publisher-local order is exact:

```text
receive and validate ACK
compute exact ACK packet SHA
send exactly one complete CLOSE0
socket.shutdown(SHUT_WR)
read exact guardian EOF
socket.close()
prove publisher session0 endpoint/aliases absent
verify retained guardian direct-child identity
require os.waitpid(guardian_pid, os.WNOHANG) == (0, 0)
create safe claim
```

Guardian-local order is exact:

```text
receive and validate exactly one CLOSE0
read exact publisher EOF
prove current session0 endpoint is the unique last local alias
socket.close() directly, with no preceding guardian shutdown
prove former session0 descriptor/identity/all aliases absent
continue guardian service
```

Cross-process causality is exact:

```text
publisher SHUT_WR -> guardian read EOF
guardian direct close of pre-proven last endpoint -> publisher read EOF
publisher read EOF -> publisher local close/noalias -> non-consuming liveness
check -> claim
```

The immutable guardian child identity is the exact positive non-bool PID
returned by the one pre-key guardian fork plus the retained state that it is the
publisher's sole unreaped direct guardian child. No wait, waitid, SIGCHLD reap,
PID replacement, or child-table reassignment may occur before the liveness
check. An unreaped direct child PID cannot be reused; therefore exact retained
identity plus `(0, 0)` is the identity/liveness proof and does not consume the
later terminal status.

`ChildProcessError`/ECHILD, EINTR ambiguity, exception, a return PID other than
zero, nonzero status, wrong tuple shape/type, changed retained identity, or any
prior wait/reap stops before claim. There is no retry or substitution with
`waitid`, `kill(pid, 0)`, `/proc`, a broad child wait, or a pidfd owned by the
publisher. The later exact guardian reap remains available.

Publisher EOF is caused by guardian's direct close, not a guardian write-half
shutdown. Claim safety relies on the pre-close unique-alias proof plus successful
owning-object close. Guardian's post-close enumeration remains mandatory before
guardian accepts SIGN, but is not misrepresented as a future fact encoded in
the already observable peer EOF.

Any CLOSE0/hash/state/send/EOF/noalias/close/enumeration/waitpid/identity error
poisons the attempt. Guardian destroys the key and exits nonzero; publisher
creates no claim. No branch reverses shutdown direction, retries a session, or
treats timeout/non-EOF as disconnect proof.

## Correction 3: session-1 SIGN close and spawn gate

Publisher-local order is exact:

```text
connect and pass peer authentication
send exactly one complete SIGN
socket.shutdown(SHUT_WR)
read exact guardian EOF caused by accepted-socket close
socket.close()
prove publisher SIGN endpoint/aliases absent
create no later child
```

Guardian-local order is exact:

```text
accept and authenticate original publisher
receive and validate complete SIGN
read exact publisher EOF
prove accepted socket is the unique connected alias
accepted_socket.close() directly, with no guardian shutdown
prove former accepted descriptor/identity absent
sign_listener.close()
prove accepted and listener descriptors/identities/all aliases absent
require pidfd live
permit direct sign os.posix_spawn
```

The accepted socket closes before the listener. Publisher EOF is caused only by
direct close of the pre-proven last accepted connected endpoint. Listener close
does not produce that connected-stream EOF, and peer observation need not wait
for guardian's later listener enumeration. The spawn gate is guardian-local and
does require both accepted socket and listener post-close absence before action-
list construction. fd11 and the accepted descriptor are therefore absent at
the sign spawn boundary.

No guardian `shutdown` is permitted on the accepted SIGN socket. Any packet,
EOF, alias, close, listener, pidfd, or enumeration failure is terminal no-sign/
no-RESULT.

## Correction 4: session-2 RESULT close and exit/reap gate

Guardian-local order is exact:

```text
complete sign-child reap and private-key cleanup
connect and authenticate RESULT session
send exactly one complete RESULT
socket.shutdown(SHUT_WR)
read exact publisher EOF caused by publisher accepted-socket close
socket.close()
prove guardian RESULT endpoint/aliases absent
close publisher pidfd12 unambiguously
verify terminal guardian fd set
exit0
```

Publisher-local order is exact:

```text
accept/authenticate guardian
receive and validate exactly one RESULT
read exact guardian EOF
prove accepted RESULT socket is the unique connected alias
accepted_socket.close() directly, with no publisher shutdown
prove former accepted descriptor/identity absent
result_listener.close()
prove accepted and listener descriptors/identities/all aliases absent
terminally reap exact guardian and require WIFEXITED/exit0
permit G11BN
```

Guardian EOF is caused by publisher direct close of the pre-proven last accepted
endpoint. Publisher listener close is a later local fact and is not inferred by
guardian from EOF. Guardian may finish after its own local endpoint/pidfd checks;
publisher independently requires both local RESULT endpoints absent before the
targeted guardian reap and G11BN. No publisher `shutdown` is permitted on the
accepted RESULT socket.

## Correction 5: fixed fd10-26 normalization

Fixed parent descriptors remain:

```text
keyfd=10
SIGN_listener=11
publisher_pidfd=12
session0_endpoint=13
stdin_read=20
stdin_write=21
stdout_read=22
stdout_write=23
stderr_read=24
stderr_write=25
devnull_rdwr=26
```

Guardian parent fd1 is exact absent before pipe acquisition, at every spawn
boundary, immediately after `os.posix_spawn` returns, and after command cleanup.
Guardian parent fd0 and fd2 remain the inherited stable descriptors. Parent
normalization never creates fd1. Only the child file-action DUP2 sequence creates
child fd1; that child descriptor does not alter or reappear in the guardian
parent descriptor table.

For every raw descriptor normalized to any target 10 through 26, the algorithm
is exactly:

```text
capture raw identity, access mode, open-file status flags, and descriptor flags
require target absent unless raw == target
if raw != target:
  os.dup2(raw, target, inheritable=False)
  verify target identity/access/status equals captured raw identity/access/status
  os.close(raw)
  prove raw numeric fd and extra aliases absent
if raw == target:
  os.set_inheritable(target, False)
fcntl.fcntl(target, fcntl.F_GETFD)
require FD_CLOEXEC set and every other expected descriptor flag exact
verify one target identity and no alias
```

The explicit `inheritable=False` and raw-equals-target
`os.set_inheritable(..., False)` are mandatory. Default `os.dup2` inheritance,
`dup`, `dup3`, or later best-effort CLOEXEC repair is forbidden. Normalization
must not change socket type/peer/listener identity, pidfd identity, memfd seals/
access, pipe endpoint/access/open-file status, or `/dev/null` character-device
identity. `F_GETFD` and `F_GETFL` values are recorded in the fd manifest.

Failure recovery is exact:

- before successful relocation, close the acquired raw descriptor once and
  prove it absent;
- after target creation but before raw close proof, best-effort close both raw
  and target, enumerate both identities absent, poison even if cleanup succeeds;
- after raw close, any target identity/flag/alias failure closes target and
  poisons;
- raw-equals-target flag-setting/check failure closes target and poisons;
- collision with an existing target or ambiguous close never overwrites,
  retries, renumbers, or continues;
- cleanup may close only descriptors acquired for the current operation and
  may not disturb previously retained key/listener/pidfd/session identities.

## Correction 6: pipe open-file status and pidfd polling

Each command creates all three pipe pairs with exactly:

```text
os.pipe2(os.O_CLOEXEC | os.O_NONBLOCK)
```

and normalizes them to 20/21, 22/23, and 24/25 using Correction 5. Immediately
before spawn construction, only the child endpoints are converted to blocking:

```text
for fd in [20, 23, 25]:
  old = fcntl.fcntl(fd, fcntl.F_GETFL)
  require old & os.O_NONBLOCK
  fcntl.fcntl(fd, fcntl.F_SETFL, old & ~os.O_NONBLOCK)
  require fcntl.fcntl(fd, fcntl.F_GETFL) == (old & ~os.O_NONBLOCK)
```

Parent endpoints 21, 22, and 24 must retain their exact original `F_GETFL`
value including `O_NONBLOCK`. All 20-26 retain `FD_CLOEXEC`. No other endpoint
has `O_NONBLOCK` changed. Because opposite pipe ends are distinct open file
descriptions, child fd0/1/2 duplicated from 20/23/25 are blocking while parent
feed/drain endpoints remain nonblocking.

The pidfd poll registration is exactly:

```text
poller = select.poll()
poller.register(12, select.POLLIN | select.POLLHUP | select.POLLERR)
events = poller.poll(0)
live iff events == []
```

Only fd12 is registered. Any tuple, duplicate fd, `POLLIN`, `POLLHUP`,
`POLLERR`, `POLLNVAL`, zero-mask entry, unknown/other bit, exception, malformed
result, or EINTR ambiguity is dead/unknown and poisons. Manifest values
distinguish requested mask
`POLLIN|POLLHUP|POLLERR` from the sole live returned event list `[]`.

## Correction 7: exact file actions and open-source proofs

The DUP2 prefixes remain the unique candidate:

```text
keygen:
(POSIX_SPAWN_DUP2,26,0)
(POSIX_SPAWN_DUP2,26,1)
(POSIX_SPAWN_DUP2,25,2)
(POSIX_SPAWN_DUP2,10,3)

extract:
(POSIX_SPAWN_DUP2,26,0)
(POSIX_SPAWN_DUP2,23,1)
(POSIX_SPAWN_DUP2,25,2)
(POSIX_SPAWN_DUP2,10,3)

sign:
(POSIX_SPAWN_DUP2,20,0)
(POSIX_SPAWN_DUP2,23,1)
(POSIX_SPAWN_DUP2,25,2)
(POSIX_SPAWN_DUP2,10,3)
```

Exact CLOSE suffixes are:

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
(POSIX_SPAWN_CLOSE,12)
(POSIX_SPAWN_CLOSE,20)
(POSIX_SPAWN_CLOSE,21)
(POSIX_SPAWN_CLOSE,22)
(POSIX_SPAWN_CLOSE,23)
(POSIX_SPAWN_CLOSE,24)
(POSIX_SPAWN_CLOSE,25)
(POSIX_SPAWN_CLOSE,26)
```

At keygen and extract construction, exact open set is 10,11,12,13,20-26; every
CLOSE source above is therefore proven open. At sign construction, exact open
set is 10,12,20-26 and fd11/fd13 are proven absent; the sign tuple contains no
close for either absent fd. Every DUP2 source is open and blocking/access-
compatible. A missing source, extra descriptor, duplicate action, action reorder,
or CLOSE of an absent fd stops before `os.posix_spawn`.

After ordered DUP2 then CLOSE actions, child exec image is exactly `{0,1,2,3}`.
Child fd0/1/2 have blocking open-file status and fd3 is the only key capability.
No protocol socket, listener, pidfd, parent pipe endpoint, devnull duplicate, or
extra descriptor survives exec.

## Correction 8: per-command parent pipe and stable-fd lifecycle

On successful spawn, parent actions are exact and ordered:

```text
keygen:
  close [20,21,22,23,25,26]
  register read fd24 only
  require stdout byte count 0 and stderr byte count 0 on success
  drain fd24 to EOF, unregister, close24
  restored stable set = {0,2,10,11,12,13}

extract:
  close [20,21,23,25,26]
  register read fds [22,24]
  require stdout exactly 44 bytes and stderr byte count 0 on success
  drain both to EOF, unregister each, close [22,24]
  restored stable set = {0,2,10,11,12,13}

sign:
  close [20,23,25,26]
  register write fd21 and read fds [22,24]
  feed exact payload through fd21; after complete feed unregister and close21
  require stdout exactly 64 bytes and stderr byte count 0 on success
  drain fd22/fd24 to EOF, unregister each, close [22,24]
  restored stable set = {0,2,10,12}
```

All listed closes are owning-descriptor closes followed by absence checks. fd26
may be closed by the parent immediately after successful spawn because the child
has already applied its file actions; child fd0/1 remains independent. keyfd10,
listener11, pidfd12, and session13 are retained only where the stable set lists
them. fd11 and fd13 are already absent before sign. All 20-26 are absent after
every command, including failure cleanup.

Timing and byte bounds are exact:

```text
command_deadline_ms=10000
selector_quantum_ms=50
term_grace_ms=1000
kill_grace_ms=1000
keygen_stdout_cap=0
extract_stdout_cap=44
sign_stdout_cap=64
stderr_cap=4096
sign_input_cap=16384
success_stderr_length=0
```

Spawn construction or spawn failure creates no child success assumption. Parent
restores its exact saved signal mask in a `finally` path, closes every acquired
20-26 descriptor still open, unregisters any registered endpoint, proves the
command's pre-pipe stable set restored, and poisons. If a child PID was returned,
only the existing targeted TERM/KILL/wait terminal-reap sequence may finish it.

Selector state is exact: register once with `EVENT_WRITE` for fd21 and
`EVENT_READ` for fd22/fd24; modify only to remove completed interest; unregister
before close. EAGAIN waits, EINTR retries within the monotonic deadline, partial
I/O advances exact offsets, and zero-progress write or premature EOF fails.
Success stderr is exactly empty; the former undefined “sanitized stderr” policy
is superseded. Failure stderr is bounded to 4096 bytes, never published, and is
discarded after content-free failure classification.

Exact wait/failure precedence remains:

```text
spawn/fd/action/mask-restore failure
> feed/read/selector/overflow/EPIPE failure
> deadline/TERM/KILL/terminal-reap failure
> signaled/nonzero child status
> malformed or wrong-length output/nonempty success stderr
> post-command fd/key/cwd/umask mismatch
```

Parent saved-mask restoration uses exact
`signal.pthread_sigmask(signal.SIG_SETMASK, saved_mask)` after every successful
or failed spawn call path. The returned previous mask must equal the temporary
all-catchable blocked set, and a nonmutating empty-block query must reproduce
`saved_mask`; mismatch is terminal.

## Correction 9: exact guardian startup literal

The only guardian process entry argv shape is:

```text
/usr/bin/python -I -S -E -s -B -c <substituted_literal_bytes>
```

This denotes the exact eight-element argv array:

```text
argv[0] = /usr/bin/python
argv[1] = -I
argv[2] = -S
argv[3] = -E
argv[4] = -s
argv[5] = -B
argv[6] = -c
argv[7] = one exact substituted guardian entry literal
```

The angle-bracket notation is editorial and is never an argv value. argv[7]
must be a NUL-free ASCII string whose re-encoded bytes equal the authorized
substituted literal bytes exactly. The launcher owns those exact bytes, decodes
them with strict ASCII to construct argv[7], immediately re-encodes and compares
bytes/length/SHA, and passes that exact array without shell or wrapper. The
substituted entry begins by comparing its embedded authorized length/SHA pair
with the signed procedure manifest. Procedure manifest contains, in root order:

```text
guardian_entry_literal_length: non-bool int 1..1048576
guardian_entry_literal_sha256: lowercase 64-hex
guardian_startup_argv_shape_sha256: lowercase 64-hex
```

Raw literal bytes are not public. Before the pre-key fork, the process compares
the actual argv element's exact bytes, length, and SHA-256 with these manifest
values. `guardian_startup_argv_shape_sha256` hashes canonical ordered elements
0-6 plus `[literal_length,literal_sha256]`; it never substitutes a semantic
token for argv[7]. Extra/missing/reordered flags, another interpreter, encoding
round-trip change, raw-literal publication, or runtime-generated alternative
stops.

The environment is exactly this ordered six-key map and no other key exists:

```text
LANG=C
LC_ALL=C
PATH=/usr/bin:/bin
HOME=/nonexistent
PYTHONHASHSEED=0
PYTHONNOUSERSITE=1
```

`site`, user-site, startup files, embedding, plugin discovery, custom import
path, and post-startup argv/environment mutation remain forbidden.

## Correction 10: deterministic complete module/loader/DSO manifest

The actual guardian process starts with the exact argv/environment in Correction
9. It executes the following built-in `__import__` calls in this exact order,
without importing an import helper:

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

After the last call and before the guardian fork, it snapshots the exact built-
in `sys.modules` mapping. Module keys must be unique ASCII strings and are sorted
by raw ASCII bytes. Each value must be exact object type `builtins.module`. Each
sorted record has exact root order:

```text
module_name
module_kind
object_type_token
origin_token
loader_token
file_or_dso_identity
```

Module and DSO record descriptors are exact:

```text
python_module_record_v1=[
["module_name","ascii_bounded","ascii_dotted_module_name",256],
["module_kind","ascii_bounded","allowed_module_kind_enum",32],
["object_type_token","ascii_exact","builtins.module",32],
["origin_token","ascii_bounded","allowed_origin_token_or_path",512],
["loader_token","ascii_bounded","allowed_loader_token",128],
["file_or_dso_identity","ordered_dict","module_identity_variant_v1",1024]
]

python_dso_record_v1=[
["path_token","ascii_bounded","canonical_absolute_loader_path",512],
["file_length","nonbool_int","decimal_1_to_1073741824",10],
["file_sha256","lower_hex64","sha256",64],
["loader_identity_token","ascii_bounded","pinned_loader_identity",256]
]
```

`module_identity_variant_v1` has one kind-selected exact shape:

```text
built_in/frozen:
["identity_token","ascii_bounded","kind_colon_module",320]

entry_main:
["literal_length","nonbool_int","decimal_1_to_1048576",7]
["literal_sha256","lower_hex64","sha256",64]

stdlib_source/stdlib_bytecode:
["path_token","ascii_bounded","canonical_stdlib_relative_path",512]
["file_length","nonbool_int","decimal_1_to_1073741824",10]
["file_sha256","lower_hex64","sha256",64]

stdlib_extension:
["path_token","ascii_bounded","canonical_extension_path",512]
["file_length","nonbool_int","decimal_1_to_1073741824",10]
["file_sha256","lower_hex64","sha256",64]
["dso_closure_sha256","lower_hex64","python_dso_records_sha256",64]
```

Allowed `module_kind` values and identities are only:

```text
built_in:
  origin_token="built-in"
  loader_token="_frozen_importlib.BuiltinImporter"
  file_or_dso_identity="built-in:<module_name>"

frozen:
  origin_token="frozen"
  loader_token="_frozen_importlib.FrozenImporter"
  file_or_dso_identity="frozen:<module_name>"

entry_main:
  module_name="__main__"
  origin_token="-c"
  loader_token="none"
  file_or_dso_identity ordered pair =
    [guardian_entry_literal_length, guardian_entry_literal_sha256]

stdlib_source:
  loader_token="_frozen_importlib_external.SourceFileLoader"
  origin_token=canonical path relative to pinned stdlib root
  file_or_dso_identity=[origin_token,file_length,file_sha256]

stdlib_bytecode:
  loader_token="_frozen_importlib_external.SourcelessFileLoader"
  origin_token=canonical path relative to pinned stdlib root
  file_or_dso_identity=[origin_token,file_length,file_sha256]

stdlib_extension:
  loader_token="_frozen_importlib_external.ExtensionFileLoader"
  origin_token=canonical path under pinned standard extension roots
  file_or_dso_identity=
    [origin_token,file_length,file_sha256,dso_closure_sha256]
```

`object_type_token` is exactly `builtins.module`. Canonical paths are ASCII,
separator-normalized, contain no `.`/`..` ambiguity or private/user component,
and resolve under the pinned standard interpreter roots. Only standard-library
extension modules and their manifest-listed system DSOs are allowed. Third-
party/custom/native extensions, namespace packages, zip loaders, import hooks,
custom loaders, synthetic modules, unsupported spec/origin/loader forms, and
`site` stop.

The DSO closure is captured from the pinned loader state at the same checkpoint,
sorted by canonical absolute loader path bytes, and records for each object:

```text
path_token
file_length
file_sha256
loader_identity_token
```

The canonical module-manifest preimage is exactly:

```text
domain = qq-hermes.phase17.g11.python-module-manifest.v1
domain || NUL
u64be(guardian_entry_literal_length) || guardian_entry_literal_sha256 || NUL
u64be(import_order_canonical_length) || import_order_canonical_bytes
u64be(module_record_count)
for each sorted module record:
  u64be(record_canonical_length) || record_canonical_bytes
u64be(dso_record_count)
for each sorted DSO record:
  u64be(record_canonical_length) || record_canonical_bytes
final NUL
```

Canonical bytes are UTF-8 canonical JSON with fixed root/descriptor order,
ASCII-only values, no whitespace, no alternate escapes, and duplicate names
rejected. Procedure manifest carries both complete ordered arrays
`python_module_records` and `python_dso_records`, their counts, and
`python_module_manifest_sha256`; digest-only or semantic lists are forbidden.
Module count and DSO count are each non-bool integers 1..4096; each module record
cap is 2048, each DSO record cap is 1024, and the complete combined canonical
capture cap is 16,777,216 bytes. Count/cap overflow stops before fork.

Immediately before fork, immediately in guardian after fork before READY, and
before each `os.posix_spawn`, the process re-snapshots keys/records/DSOs and
requires byte equality with the captured full arrays and digest. Any later,
missing, replaced, dynamically loaded, or identity-changed module/DSO stops.
Guardian entry code must prebind every needed object before the first snapshot
and may not import later.

Audit-hook registry authority remains the pinned standard interpreter, isolated
startup, exact literal/module/DSO identities, no embedding, and exact-zero call
paths to `sys.addaudithook` and native `PySys_AddAuditHook`. There is no custom
audit registration path. Only the standard `os.posix_spawn` event with exact
path/argv/env arguments is permitted; any unsupported audit/startup fact fails
closed. The document does not claim an impossible runtime enumeration of hidden
third-party hooks.

## Correction 11: actual manifest hash preimages and unique candidate

The OpenSSL argv vectors below are the only candidate:

```text
keygen=["/usr/bin/openssl","genpkey","-algorithm","ED25519","-outform",
"DER","-out","/proc/self/fd/3"]
extract=["/usr/bin/openssl","pkey","-in","/proc/self/fd/3","-inform",
"DER","-pubout","-outform","DER"]
sign=["/usr/bin/openssl","pkeyutl","-sign","-rawin","-inkey",
"/proc/self/fd/3","-keyform","DER"]

openssl_env=[
["LANG","C"],
["LC_ALL","C"],
["PATH","/usr/bin:/bin"],
["HOME","/nonexistent"],
["OPENSSL_CONF","/dev/null"]
]
```

Every command uses exactly:

```text
os.posix_spawn(
  "/usr/bin/openssl",
  exact_command_argv,
  exact_openssl_env,
  file_actions=exact_command_action_tuple,
  setpgroup=None,
  resetids=False,
  setsid=False,
  setsigmask=(),
  setsigdef=ascending(signal.valid_signals()-{SIGKILL,SIGSTOP}),
  scheduler=None,
)
```

Actual support is deferred to G11BJKO's later implementation gate; unsupported
behavior fails rather than authorizing a flag/provider/API variant.

Every actual nested manifest digest uses one framing rule:

```text
domain ASCII || NUL
u64be(canonical_payload_length)
canonical_payload_bytes
final NUL
SHA-256 -> lowercase64
```

Domains and payloads are exact:

```text
qq-hermes.phase17.g11.guardian-startup-argv.v1
  payload = ordered argv[0:7] plus literal length/SHA pair

qq-hermes.phase17.g11.openssl-command-vectors.v1
  payload = ordered keygen, extract, sign argv arrays

qq-hermes.phase17.g11.openssl-environment.v1
  payload = ordered LANG,LC_ALL,PATH,HOME,OPENSSL_CONF map

qq-hermes.phase17.g11.posix-spawn-manifest.v1
  payload = exact API keyword values, sorted catchable signals, three ordered
  action arrays, required-open sets, child fd set, pipe flags, parent transition
  arrays, signal-mask restore contract, cwd, umask, deadlines, output/stderr caps

qq-hermes.phase17.g11.guardian-procedure.v3
  payload = complete startup/module/DSO, operation, signal, fd, command, wait,
  cleanup, and state arrays in the root order frozen below

qq-hermes.phase17.g11.guardian-channel.v3
  payload = complete address/random/peercred/pidfd/session/packet arrays below
```

Version strings are NUL-free ASCII bytes capped at 256 and hashed with domain
`qq-hermes.phase17.g11.openssl-version.v1`. Binary/file/DSO SHA values are exact
actual lowercase64 values captured by the authorized static identity owner.
Unavailable or unsupported actual identity stops manifest formation; every
field must contain its literal canonical value rather than a deferred-condition
or inheritance placeholder.

## Correction 12: complete procedure/channel token values

Procedure `allowed_operations` is exactly:

```text
[
"socketpair","abstract_bind","listen","accept","connect",
"so_peercred","socket_shutdown_wr","socket_owner_close","listener_close",
"fd_enumerate_identity","waitpid_wnohang","pidfd_open",
"poll_register_in_hup_err","poll_zero_empty","pidfd_close",
"getrandom_short_eintr_loop","canonical_json","sha256","memfd_create",
"dup2_noninheritable","set_inheritable_false","fcntl_getfd_cloexec",
"fcntl_getfl_setfl","pipe2_cloexec_nonblock","module_manifest_capture",
"audit_registration_zero","pthread_sigmask","posix_spawn",
"selector_register_modify_unregister","nonblocking_feed_drain",
"targeted_waitpid_signal_reap","zero_truncate_close","exit"
]
```

Procedure `forbidden_operations` is exactly:

```text
[
"loader_choice","bootstrap_after_snapshot","git","source_read","test_read",
"eligible_read","network","plugin","dynamic_import","custom_loader",
"third_party_extension","ctypes","cffi","audit_hook_add",
"native_audit_hook_add","register_at_fork","fork_after_guardian",
"subprocess","popen","preexec_fn","shell","posix_spawnp",
"general_sign_api","shutdown_on_receiving_closer","close_absent_action_fd",
"retry_after_poison"
]
```

Procedure `session_state_order` is exactly:

```text
[
"PREKEY_FORK","MODULE_SNAPSHOT_EQUAL","READY_SENT","ARMED","ACK_V4_SENT",
"CLOSE0_RECEIVED","SESSION0_LAST_ENDPOINT_CLOSED","CLAIM_ALLOWED",
"SIGN_ACCEPTED","SIGN_ENDPOINT_AND_LISTENER_CLOSED","SIGN_CHILD_REAPED",
"KEY_CLEANED","RESULT_CONNECTED","RESULT_SENT","RESULT_ENDPOINTS_CLOSED",
"PIDFD_CLOSED","EXITED"
]
```

Channel scalar actual values are:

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
pidfd_poll_register_mask="POLLIN|POLLHUP|POLLERR"
pidfd_live_events=[]
publisher_guardian_live_api="os.waitpid"
publisher_guardian_live_options="os.WNOHANG"
publisher_guardian_live_result=[0,0]
```

Session manifests are partial-order arrays, not a false single cross-process
scheduler trace:

```text
initial_publisher_order=["ACK","CLOSE0","SHUT_WR","READ_EOF",
"CLOSE_NOALIAS","GUARDIAN_IDENTITY_EQUAL","WAITPID_WNOHANG_ZERO","CLAIM"]
initial_guardian_order=["CLOSE0","READ_EOF","PRE_CLOSE_NOALIAS",
"DIRECT_CLOSE_LAST_ENDPOINT","POST_CLOSE_ABSENT","ACCEPT_SIGN_ALLOWED"]
initial_cross_edges=["PUBLISHER_SHUT_WR->GUARDIAN_READ_EOF",
"GUARDIAN_DIRECT_CLOSE->PUBLISHER_READ_EOF"]

sign_publisher_order=["CONNECT_PEERCRED","SIGN","SHUT_WR","READ_EOF",
"CLOSE_NOALIAS"]
sign_guardian_order=["ACCEPT_PEERCRED","SIGN","READ_EOF",
"ACCEPTED_PRE_CLOSE_NOALIAS","DIRECT_CLOSE_ACCEPTED",
"ACCEPTED_POST_CLOSE_ABSENT","CLOSE_LISTENER",
"SIGN_ENDPOINTS_POST_CLOSE_ABSENT","PIDFD_LIVE","POSIX_SPAWN_ALLOWED"]
sign_cross_edges=["PUBLISHER_SHUT_WR->GUARDIAN_READ_EOF",
"GUARDIAN_DIRECT_ACCEPTED_CLOSE->PUBLISHER_READ_EOF"]

result_guardian_order=["CLEANUP_COMPLETE","CONNECT_PEERCRED","RESULT",
"SHUT_WR","READ_EOF","CLOSE_NOALIAS","PIDFD_CLOSE","EXIT0"]
result_publisher_order=["ACCEPT_PEERCRED","RESULT","READ_EOF",
"ACCEPTED_PRE_CLOSE_NOALIAS","DIRECT_CLOSE_ACCEPTED",
"ACCEPTED_POST_CLOSE_ABSENT","CLOSE_LISTENER",
"RESULT_ENDPOINTS_POST_CLOSE_ABSENT","REAP_GUARDIAN","G11BN_ALLOWED"]
result_cross_edges=["GUARDIAN_SHUT_WR->PUBLISHER_READ_EOF",
"PUBLISHER_DIRECT_ACCEPTED_CLOSE->GUARDIAN_READ_EOF"]
```

Signal manifest is exact: parent saves current mask, blocks the ascending tuple
of every catchable signal, child `setsigmask=()`, child `setsigdef` equals that
ascending catchable tuple, and parent restores in every success/failure path.

FD manifest contains the numeric map, Correction 5 normalization API/branches,
exact per-fd `F_GETFD`/`F_GETFL` expectations, child-blocking transition list
`[20,23,25]`, parent-nonblocking list `[21,22,24]`, three complete action arrays,
three required-open sets, three post-spawn parent close/register arrays, three
stable sets, child exec set `[0,1,2,3]`, and spawn-failure restoration rules.
Every CLOSE source has an unconditional command-specific open proof; every pipe
cleanup and inheritance/status value is enumerated literally. It also contains
`guardian_parent_fd1_absent_before_after=True`; no parent stable set includes
fd1.

Random manifest is exactly:

```text
api="os.getrandom"
initial_request_bytes=16
flags=0
short_read_action="retain_progress_and_request_remaining"
eintr_action="retry_without_discard"
zero_or_other_error_action="poison"
fallbacks=[]
result_bytes=16
```

Pidfd checkpoints are exactly:

```text
["AFTER_OPEN","BEFORE_READY","BEFORE_ARM","AFTER_ARM",
"BEFORE_CLOSE0_COMPLETION","BEFORE_SIGN_ACCEPT","AFTER_SIGN_PARSE",
"BEFORE_KEYGEN_SPAWN","AFTER_KEYGEN_REAP","BEFORE_EXTRACT_SPAWN",
"AFTER_EXTRACT_REAP","BEFORE_SIGN_SPAWN","AFTER_SIGN_REAP",
"BEFORE_KEY_CLEANUP","BEFORE_RESULT_CONNECT","BEFORE_NORMAL_PIDFD_CLOSE"]
```

## Correction 13: unique ACK v4 and packet schemas

The only ACK schema is
`phase-17g11-v2-signing-guardian-ack-v4`, version1. Exact ACK root is:

```text
schema
schema_version
message_type
protocol_identifier
attempt_id
grant_sha256
arm_sha256
publication_signing_public_key_sha256
status
```

`status` is exact ASCII `armed`. ACK v2, ACK v3, and field
`guardian_authority_projection_sha256` have exact zero occurrence in active
packet schemas, procedure/channel manifests, claim construction, and later
verification. No statement that ACK “retains” an older root survives this
correction.

Packet order and complete caps remain:

```text
READY 8192
ARM 65536
ACK 4096
CLOSE0 4096
SIGN 131072
RESULT 4096
```

Allowed descriptor types are `ascii_exact`, `ascii_bounded`, `nonbool_int`,
`lower_hex40`, `lower_hex64`, `b64url_fixed`, `b64url_bounded`, `ordered_dict`,
and `bool`. Base64url is canonical unpadded base64url; padding, alternate
alphabet, whitespace, and noncanonical decode/re-encode round trips fail.

Exact packet descriptor arrays are:

```text
READY=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-ready-v2",128],
["schema_version","nonbool_int","exact_1",1],
["message_type","ascii_exact","READY",16],
["protocol_identifier","ascii_exact","phase-17g11-terminal-artifact-verification-v2",256],
["sign_address_b64url","b64url_fixed","abstract_sign_address_49",66],
["sign_nonce_b64url","b64url_fixed","nonce16",22],
["signing_guardian_procedure_sha256","lower_hex64","sha256",64],
["signing_guardian_channel_protocol_sha256","lower_hex64","sha256",64],
["publication_signing_public_key_spki_b64url","b64url_fixed","rfc8410_spki44",59],
["publication_signing_public_key_sha256","lower_hex64","sha256",64],
["ready_checks","ordered_dict","ready_checks_v2",4096]
]

ARM=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-arm-v3",128],
["schema_version","nonbool_int","exact_1",1],
["message_type","ascii_exact","ARM",16],
["protocol_identifier","ascii_exact","phase-17g11-terminal-artifact-verification-v2",256],
["attempt_id","lower_hex64","sha256",64],
["grant_authority_projection","ordered_dict","durable_grant_projection_v1",32768],
["grant_sha256","lower_hex64","durable_grant_projection_sha256",64],
["signing_guardian_ready_sha256","lower_hex64","actual_ready_packet_sha256",64]
]

ACK=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-ack-v4",128],
["schema_version","nonbool_int","exact_1",1],
["message_type","ascii_exact","ACK",16],
["protocol_identifier","ascii_exact","phase-17g11-terminal-artifact-verification-v2",256],
["attempt_id","lower_hex64","sha256",64],
["grant_sha256","lower_hex64","durable_grant_projection_sha256",64],
["arm_sha256","lower_hex64","actual_arm_packet_sha256",64],
["publication_signing_public_key_sha256","lower_hex64","sha256",64],
["status","ascii_exact","armed",16]
]

CLOSE0=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-close0-v1",128],
["schema_version","nonbool_int","exact_1",1],
["message_type","ascii_exact","CLOSE0",16],
["protocol_identifier","ascii_exact","phase-17g11-terminal-artifact-verification-v2",256],
["attempt_id","lower_hex64","sha256",64],
["signing_guardian_ack_sha256","lower_hex64","actual_ack_v4_packet_sha256",64]
]

SIGN=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-sign-v3",128],
["schema_version","nonbool_int","exact_1",1],
["message_type","ascii_exact","SIGN",16],
["protocol_identifier","ascii_exact","phase-17g11-terminal-artifact-verification-v2",256],
["sign_nonce_b64url","b64url_fixed","nonce16",22],
["attempt_id","lower_hex64","sha256",64],
["signing_guardian_arm_sha256","lower_hex64","actual_arm_packet_sha256",64],
["signing_guardian_ack_sha256","lower_hex64","actual_ack_v4_packet_sha256",64],
["safe_claim_b64url","b64url_bounded","canonical_safe_claim_65536",87382],
["claim_sha256","lower_hex64","canonical_safe_claim_sha256",64],
["signed_payload_b64url","b64url_bounded","signed_payload_16384",21846],
["signed_payload_sha256","lower_hex64","sha256",64],
["result_address_b64url","b64url_fixed","abstract_result_address_51",68],
["result_nonce_b64url","b64url_fixed","nonce16",22]
]

RESULT=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-result-v3",128],
["schema_version","nonbool_int","exact_1",1],
["message_type","ascii_exact","RESULT",16],
["protocol_identifier","ascii_exact","phase-17g11-terminal-artifact-verification-v2",256],
["result_nonce_b64url","b64url_fixed","nonce16",22],
["attempt_id","lower_hex64","sha256",64],
["publication_signing_public_key_sha256","lower_hex64","sha256",64],
["signed_payload_sha256","lower_hex64","sha256",64],
["signature_algorithm","ascii_exact","Ed25519",16],
["ed25519_signature_b64url","b64url_fixed","signature64",86],
["cleanup_success_token","ascii_exact","private_key_zero_truncate_close_no_alias_complete_v1",128]
]
```

`ready_checks_v2` has one exact ordered list; every name, including
`procedure_manifest_equal`, occurs once:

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

## Correction 14: complete durable projection descriptors

Projection schema remains
`phase-17g11-v2-durable-grant-authority-projection-v1`, version1, canonical cap
32768. Exact root descriptor array is:

```text
durable_grant_projection_v1=[
["schema","ascii_exact","phase-17g11-v2-durable-grant-authority-projection-v1",128],
["schema_version","nonbool_int","exact_1",1],
["protocol_identifier","ascii_exact","phase-17g11-terminal-artifact-verification-v2",256],
["actual_preflight_anchor_commit","lower_hex40","signed_g11bk_commit",40],
["actual_preflight_anchor_document_blob","lower_hex40","signed_g11bk_document_blob",40],
["attempt_id","lower_hex64","sha256",64],
["publication_directory_identities","ordered_dict","publication_directory_identities_v1",8192],
["publication_directory_identities_sha256","lower_hex64","publication_directory_identities_sha256",64],
["publication_signing_public_key_spki_b64url","b64url_fixed","rfc8410_spki44",59],
["publication_signing_public_key_sha256","lower_hex64","sha256",64],
["signing_guardian_procedure_sha256","lower_hex64","guardian_procedure_v3_sha256",64],
["signing_guardian_channel_protocol_sha256","lower_hex64","guardian_channel_v3_sha256",64],
["signing_guardian_ready_sha256","lower_hex64","actual_ready_packet_sha256",64],
["openssl_identity","ordered_dict","openssl_identity_v1",4096],
["bootstrap_identities","ordered_dict","bootstrap_identities_v1",4096],
["pure_owner_identities","ordered_dict","pure_owner_identities_v1",2048],
["worker_identities","ordered_dict","worker_identities_v1",4096],
["launcher_identities","ordered_dict","launcher_identities_v1",4096],
["preflight_identities","ordered_dict","preflight_identities_v1",2048],
["authorized_test_blobs","ordered_dict","authorized_test_blobs_v1",512],
["within_public_cap","ordered_dict","within_public_cap_v1",512],
["initial_target_absence","bool","exact_true",5],
["claim_path_token","ascii_bounded","fixed_separator_free_basename",128],
["receipt_path_token","ascii_bounded","fixed_separator_free_basename",128]
]
```

Every nested leaf descriptor is frozen below. Arrays are root order and no
unlisted leaf is permitted.

```text
publication_directory_identities_v1=[
["schema","ascii_exact","phase-17g11-v2-publication-directory-identities-v1",128],
["schema_version","nonbool_int","exact_1",1],
["repository_root","lower_hex64","canonical_directory_identity_sha256",64],
["dot_trellis","lower_hex64","canonical_directory_identity_sha256",64],
["tasks","lower_hex64","canonical_directory_identity_sha256",64],
["task_directory","lower_hex64","canonical_directory_identity_sha256",64],
["research","lower_hex64","canonical_directory_identity_sha256",64]
]

openssl_identity_v1=[
["path_token","ascii_exact","/usr/bin/openssl",128],
["binary_sha256","lower_hex64","file_sha256",64],
["version_string","ascii_bounded","nul_free_ascii",256],
["version_sha256","lower_hex64","openssl_version_domain_sha256",64],
["command_vectors_sha256","lower_hex64","openssl_command_vectors_domain_sha256",64],
["environment_sha256","lower_hex64","openssl_environment_domain_sha256",64],
["posix_spawn_manifest_sha256","lower_hex64","posix_spawn_manifest_domain_sha256",64]
]

bootstrap_identities_v1=[
["bootstrap_implementation_commit","lower_hex40","git_commit",40],
["bootstrap_implementation_document_blob","lower_hex40","git_blob",40],
["bootstrap_source_commit","lower_hex40","git_commit",40],
["bootstrap_source_git_blob","lower_hex40","git_blob",40],
["bootstrap_source_length","nonbool_int","decimal_1_to_1048576",7],
["bootstrap_source_sha256","lower_hex64","sha256",64],
["bootstrap_test_commit","lower_hex40","git_commit",40],
["bootstrap_test_git_blob","lower_hex40","git_blob",40],
["bootstrap_independent_check_commit","lower_hex40","git_commit",40],
["bootstrap_independent_check_document_blob","lower_hex40","git_blob",40],
["bootstrap_implementation_anchor_commit","lower_hex40","git_commit",40],
["bootstrap_implementation_anchor_document_blob","lower_hex40","git_blob",40],
["bootstrap_freeze_commit","lower_hex40","git_commit",40],
["bootstrap_freeze_document_blob","lower_hex40","git_blob",40],
["bootstrap_freeze_check_commit","lower_hex40","git_commit",40],
["bootstrap_freeze_check_document_blob","lower_hex40","git_blob",40]
]

pure_owner_identities_v1=[
["implementation_commit","lower_hex40","git_commit",40],
["source_git_blob","lower_hex40","git_blob",40],
["test_git_blob","lower_hex40","git_blob",40],
["independent_check_commit","lower_hex40","git_commit",40],
["implementation_anchor_commit","lower_hex40","git_commit",40],
["source_freeze_commit","lower_hex40","git_commit",40],
["frozen_source_git_blob","lower_hex40","git_blob",40],
["freeze_check_commit","lower_hex40","git_commit",40]
]

worker_identities_v1=[
["implementation_commit","lower_hex40","git_commit",40],
["source_git_blob","lower_hex40","git_blob",40],
["test_git_blob","lower_hex40","git_blob",40],
["implementation_record_git_blob","lower_hex40","git_blob",40],
["independent_check_commit","lower_hex40","git_commit",40],
["independent_check_document_git_blob","lower_hex40","git_blob",40],
["implementation_anchor_commit","lower_hex40","git_commit",40],
["implementation_anchor_document_git_blob","lower_hex40","git_blob",40],
["source_freeze_commit","lower_hex40","git_commit",40],
["source_freeze_document_git_blob","lower_hex40","git_blob",40],
["frozen_source_git_blob","lower_hex40","git_blob",40],
["frozen_test_git_blob","lower_hex40","git_blob",40],
["freeze_check_commit","lower_hex40","git_commit",40],
["freeze_check_document_git_blob","lower_hex40","git_blob",40]
]

launcher_identities_v1=[
["implementation_commit","lower_hex40","git_commit",40],
["source_git_blob","lower_hex40","git_blob",40],
["test_git_blob","lower_hex40","git_blob",40],
["implementation_record_git_blob","lower_hex40","git_blob",40],
["independent_check_commit","lower_hex40","git_commit",40],
["independent_check_document_git_blob","lower_hex40","git_blob",40],
["implementation_anchor_commit","lower_hex40","git_commit",40],
["implementation_anchor_document_git_blob","lower_hex40","git_blob",40],
["source_freeze_commit","lower_hex40","git_commit",40],
["source_freeze_document_git_blob","lower_hex40","git_blob",40],
["frozen_source_git_blob","lower_hex40","git_blob",40],
["frozen_test_git_blob","lower_hex40","git_blob",40],
["freeze_check_commit","lower_hex40","git_commit",40],
["freeze_check_document_git_blob","lower_hex40","git_blob",40]
]

preflight_identities_v1=[
["preflight_commit","lower_hex40","git_commit",40],
["preflight_document_git_blob","lower_hex40","git_blob",40],
["independent_check_commit","lower_hex40","git_commit",40],
["independent_check_document_git_blob","lower_hex40","git_blob",40],
["anchor_parent_commit","lower_hex40","git_commit",40],
["anchor_document_path_token","ascii_bounded","fixed_separator_free_basename",128]
]

authorized_test_blobs_v1=[
["evaluator","lower_hex40","git_blob",40],
["publisher","lower_hex40","git_blob",40]
]

within_public_cap_v1=[
["evaluator","bool","canonical_bool",5],
["publisher","bool","canonical_bool",5]
]
```

Directory identity SHA preimage is the inherited canonical public directory
identity record for that exact named directory, not content enumeration in this
interval. Guardian compares the signed leaf bytes and nested canonical digest;
it does not recalculate directory identities from eligible content.

## Correction 15: exact projection capacity proof

Conservative nested canonical caps sum exactly:

```text
directory 8192
+ bootstrap 4096
+ pure 2048
+ worker 4096
+ launcher 4096
+ preflight 2048
+ OpenSSL 4096
+ authorized 512
+ within-public-cap 512
= 29696
```

The 24-field projection root contains nine nested maps and fifteen scalar
values. Exact maximum nonnested canonical bytes are:

```text
scalar value bytes = 1169
root field-name bytes = 575
quotes around 24 keys = 48
24 colons = 24
23 commas + 2 braces = 25
quotes around 13 scalar string values = 26
root/scalar/key/punctuation envelope = 1867
```

All values are ASCII and escaping is forbidden, so there is no hidden escape
expansion. Therefore:

```text
29696 + 1867 = 31563 <= 32768
remaining margin = 1205
```

This supersedes the unproved “aggregate cap remains 32768” assertion. ARM is at
most 32768 projection plus a 4096 fixed envelope = 36864 < 65536. Safe claim is
at most 32768 plus its nonprojection envelope below 16384 = less than 49152 <
65536. SIGN retains the G11BJKL 113822 worst-case result <131072. No cap is
dynamic or inferred by implementation.

## Correction 16: safe-claim mirror whitelist and descriptors

Safe claim retains schema
`phase-17g11-v2-prefork-safe-guardian-claim-v2`, version2, cap65536. Exact root
is:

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

Exact descriptor array is:

```text
safe_claim_v2=[
["schema","ascii_exact","phase-17g11-v2-prefork-safe-guardian-claim-v2",128],
["schema_version","nonbool_int","exact_2",1],
["protocol_identifier","ascii_exact","phase-17g11-terminal-artifact-verification-v2",256],
["attempt_id","lower_hex64","sha256",64],
["grant_authority_projection","ordered_dict","durable_grant_projection_v1",32768],
["grant_sha256","lower_hex64","durable_grant_projection_sha256",64],
["publication_signing_public_key_sha256","lower_hex64","sha256",64],
["signing_guardian_procedure_sha256","lower_hex64","guardian_procedure_v3_sha256",64],
["signing_guardian_channel_protocol_sha256","lower_hex64","guardian_channel_v3_sha256",64],
["signing_guardian_ready_sha256","lower_hex64","actual_ready_packet_sha256",64],
["signing_guardian_arm_sha256","lower_hex64","actual_arm_packet_sha256",64],
["signing_guardian_ack_sha256","lower_hex64","actual_ack_v4_packet_sha256",64],
["parent_cwd_attestation_sha256","lower_hex64","sha256",64],
["parent_environment_attestation_sha256","lower_hex64","sha256",64],
["stdout_capture_attestation_sha256","lower_hex64","sha256",64],
["claim_path_token","ascii_bounded","fixed_separator_free_basename",128],
["receipt_path_token","ascii_bounded","fixed_separator_free_basename",128]
]
```

`grant_authority_projection` is the one nested authority container, not a direct
mirror. Outside that container, the only permitted safe-claim direct fields
that also bind or mirror projection/session authority are exactly, in this
relative order:

```text
schema
schema_version
protocol_identifier
attempt_id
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

Procedure/channel/READY values compare byte-for-byte with the nested projection;
ARM and ACK compare with actual canonical packet digests; protocol, attempt,
public-key digest, claim path, and receipt path compare byte-for-byte with the
corresponding nested/root grant values. Parent attestations are later claim
facts and are not projection leaves. All other projection authority fields,
including directory, OpenSSL, bootstrap, pure, worker, launcher, preflight,
authorized-test, within-cap, initial-absence, SPKI, and actual-preflight fields,
have exact zero direct duplicate outside the nested projection.

`private_key_fd_attestation` has exact zero occurrence in projection, ARM, ACK,
safe claim, SIGN, process records, G11BL/G11BM/G11BN, and public evidence.

## Correction 17: ARM/claim/SIGN/postcrash name mapping

The two formerly ambiguous field mappings are exact byte equality with no hash,
rename transform, or fallback:

```text
grant projection actual_preflight_anchor_commit
  == signed/packet/postcrash field g11bk_commit

grant projection actual_preflight_anchor_document_blob
  == signed/packet/postcrash field g11bk_document_blob
```

Both sides are lowercase40 canonical Git identities. Guardian ARM validation
compares these bytes with retained static G11BK authority. Claim construction
copies the already validated projection canonical bytes without reconstruction.
SIGN carries the complete safe claim once and no separate projection.

Guardian SIGN validation order is exact:

```text
canonical-parse safe claim and every descriptor
extract projection canonical bytes
recompute projection domain SHA == grant_sha256
require projection bytes == retained ARM projection bytes
require actual_preflight mappings == retained G11BK values
require procedure/channel/READY mirrors == retained actual values
require safe-claim ARM digest == actual ARM packet digest
require safe-claim ACK digest == actual ACK v4 packet digest
require SIGN ARM/ACK fields == those same actual packet digests
recompute claim SHA and require exact signed 21-frame claim_sha256
only then permit sign spawn
```

Postcrash verifier reads the committed safe claim, enforces the same complete
descriptors, recomputes projection/grant/claim digests, applies the two exact
G11BK name mappings, verifies the direct-mirror whitelist and five guardian
digests, and then verifies the retained 21 frames. No in-memory-only grant hash,
old ACK root, or inferred nested field remains.

Process line1 and G11BL claim/process projections carry exact `claim_sha256`,
`grant_sha256`, and the same five guardian digests in the safe-claim order. They
carry no direct nested projection leaf. Postcrash comparison is byte equality
against the committed safe claim before signed-frame verification.

RESULT continues to map only public-key digest, signed-payload SHA, Ed25519
algorithm, and signature to existing G11BN fields. CLOSE0, cleanup token,
projection/grant, session/random/peercred/pidfd/manifests, and five guardian
digests remain exact zero in G11BN live fields. Exact 26-root/21-frame order is
unchanged.

## Correction 18: cycle, API, fd-open, root, and cap audit

The corrected graph is acyclic:

- durable projection and manifests precede ARM;
- actual READY digest enters ARM; actual ARM digest and grant enter ACK v4;
- actual ACK v4 digest enters CLOSE0 and later claim/SIGN;
- publisher SHUT_WR creates guardian EOF, then guardian direct last close creates
  publisher EOF before claim;
- safe claim is written only after non-consuming guardian liveness and carries
  actual READY/ARM/ACK facts;
- guardian closes SIGN accepted socket/listener before sign spawn;
- child action sources are all open and child exec sees only 0/1/2/3;
- cleanup and key destruction precede RESULT;
- publisher local RESULT endpoint/listener absence plus guardian exit/reap
  precede G11BN;
- postcrash authority is recomputable from the committed safe claim.

API audit is closed at documentation layer: every shutdown, close, waitpid,
dup2, inheritable, fcntl, poll-register, pipe status, spawn keyword, action,
selector, mask-restore, and cleanup branch has one named value. Actual pinned
API/OpenSSL support remains intentionally unclaimed until authorized
implementation.

FD-open audit is exact:

```text
keygen CLOSE sources = 10,11,12,13,20,21,22,23,24,25,26; all open
extract CLOSE sources = 10,11,12,13,20,21,22,23,24,25,26; all open
sign CLOSE sources = 10,12,20,21,22,23,24,25,26; all open
sign absent sources = 11,13; neither appears in actions
```

Root audit has one READY, ARM, ACK v4, CLOSE0, SIGN, RESULT, projection, and safe
claim root. Descriptor names are unique within every array. Every descriptor
type belongs to the frozen allowed set. ACK v2/v3 and
`guardian_authority_projection_sha256` are absent.

Capacity audit is exact: projection 31563<=32768, ARM 36864<65536, safe claim
<49152<65536, SIGN 113822<131072, and fixed READY/ACK/CLOSE0/RESULT roots remain
within their caps. Base64url address/nonce/SPKI/signature lengths remain
49/66, 51/68, 16/22, 44/59, and 64/86.

## Superseding topology

| phase | direct parent | exact changed paths |
| --- | --- | --- |
| G11BJKN standalone correction | G11BJKM | this G11BJKN research document only |
| G11BJKO independent correction check | G11BJKN | one new G11BJKO research document only |
| G11BJKP correction anchor | G11BJKO, only if pass | one new G11BJKP research document only |
| G11BJKQ bootstrap implementation | G11BJKP | authorized bootstrap source/test and one new G11BJKQ implementation record |
| G11BJKR implementation check | G11BJKQ | one new G11BJKR research document only |
| G11BJKS implementation anchor | G11BJKR, only if pass | one new G11BJKS research document only |
| G11BJKT source/test freeze | G11BJKS | one new G11BJKT freeze record; source/test unchanged |
| G11BJKU freeze check | G11BJKT | one new G11BJKU research document only; source/test unchanged |

No G11BJKN anchor or G11BJKO implementation exists. Older G11BJKL topology is
superseded only by this table.

## Independent test and mutation requirements

Future G11BJKO documentation checking and later authorized invented tests must
cover at least:

- all three local close orders, only sender-side SHUT_WR, direct receiving-side
  close, last-alias proof, post-close absence, cross-edge scheduling, no-deadlock
  interleavings, and refusal to treat later enumeration as peer-EOF evidence;
- exact session0 retained guardian identity and
  `os.waitpid(pid,os.WNOHANG)==(0,0)`, including ECHILD, exception, EINTR,
  wrong PID/status/tuple, prior-reap, PID-reuse, and no-claim mutants;
- `os.dup2(...,inheritable=False)`, raw-equals-target `set_inheritable(False)`,
  F_GETFD/CLOEXEC, identity/status preservation, collision and every cleanup
  branch for targets10-26;
- exact pidfd register mask and empty-list-only live result, including NVAL,
  unknown bit, duplicate/foreign fd, malformed result, and every checkpoint;
- child-only O_NONBLOCK clearing on20/23/25, parent21/22/24 retention, every
  F_GETFL mutant, exact open sets, action arrays, fd11 removal, EBADF mutants,
  guardian parent fd1 exact absence before/after every command, child fd set
  0/1/2/3, and no parent/child fd1 confusion or capability leaks;
- keygen/extract/sign parent close/register/unregister/feed/drain/EOF/stable-set
  transitions, spawn-failure cleanup, signal-mask restore, empty success stderr,
  deadlines, partial/EAGAIN/EINTR/EPIPE/overflow/status precedence;
- exact eight-element Python argv and literal bytes/length/hash binding; clean
  environment; fixed import call order; complete sorted `sys.modules` records;
  built-in/frozen/entry/source/bytecode/stdlib-extension identities; full DSO
  closure; unsupported/custom/site/later/replaced module mutants; and canonical
  module preimage/digest;
- zero Python/native audit registration authority, exact os.posix_spawn event
  arguments, complete actual manifest hash domains, and unavailable identity
  stop without choosing another interpreter/OpenSSL vector;
- one ACK v4 root and exact-zero ACK v2/v3/old authority field; all packet roots,
  descriptor types/order/caps, duplicate/unknown/missing leaf mutants;
- every projection nested descriptor, root name mapping, 29696+1867 cap proof,
  directory/OpenSSL/bootstrap/pure/worker/launcher/preflight/authorized/within
  leaf type/domain/cap mutants, and grant SHA recomputation;
- safe-claim container versus direct-mirror whitelist, byte equality of protocol/
  attempt/public-key/paths and five guardian digests, actual ARM/ACK v4 packet
  comparisons, forbidden authority duplicates, and public private-key-fd zero;
- retained cleanup/RESULT mapping, G11BN live-field zero, exact26/21, SPKI,
  wrapper, ancestry, quarantine, privacy, and G11BJKN-through-G11BJKU topology
  mutants.

Production helpers remain forbidden as expected oracles. Documentation checking
may establish that no choice remains; only the later authorized implementation
may establish whether the pinned APIs and sole OpenSSL argv candidate work.

## Privacy, safety, observability, rollback, and accounting

Public records may contain only public schema/field/token names, canonical caps,
commits/blobs, manifest identities/digests, SPKI/signature/digests, fixed
limitations, booleans, and content-free results. They must not contain raw
guardian entry literal bytes, raw addresses/nonces, PIDs/UIDs/GIDs/pidfds,
socket/fd identities, private key/fd attestation, raw packets/output/stderr,
eligible/source/test/fixture/artifact/fixed-input content, prompts, URLs,
secrets, search evidence, model output, raw chat, or private identifiers.

Failures are content-free terminal categories. No fallback random source,
shutdown order, liveness API, fd number, file action, pipe flag, loader/module
type, ACK root, descriptor, cap, grant mapping, spawn API, argv, environment, or
signing path exists. Any uncertainty stops without retry, resign, session reuse,
or unsigned publication.

Observed G11BJKN documentation accounting:

```text
necessary committed research documents consulted = 2
Git documentation identity operations = 3
eligible frozen metadata/content/actual-size queries = 0 / 0 / 0
source/test content reads = 0 / 0
fixture/artifact/fixed-input content reads = 0 / 0 / 0
executable/OpenSSL identity or execution = 0 / 0
owner/launcher/bootstrap/publisher/guardian execution = 0 / 0 / 0 / 0 / 0
socket/pidfd/posix_spawn/runtime operations = 0 / 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
network/model/QQ operations = 0 / 0 / 0
source/test modifications = 0 / 0
new research documents = 1
stage/commit operations = 0 / 0
```

While uncommitted, rollback is deletion of this one G11BJKN document. Its
commit/blob are unavailable until a separately authorized documentation commit
and are not prewritten. Committed G11BJKM remains fail-closed evidence.

## Known limitations and next gate

This correction freezes one candidate pinned Python/OpenSSL/platform contract
but does not execute it. The deterministic capture algorithm makes actual
literal/module/DSO/binary values reproducible and grant-bound without claiming
them now. If G11BJKO finds any unsupported API, hidden choice, contradictory
root, unbounded value, incorrect open set, or uncomputable actual identity,
G11BJKN fails closed; the check may not repair it inline.

Next gate is exactly:

```text
authorized after a G11BJKN documentation commit = G11BJKO independent correction check only
G11BJKN passing decision = not claimed
G11BJKP correction anchor = unauthorized pending passing G11BJKO
G11BJKQ implementation = unauthorized pending G11BJKP
G11BJKR implementation check = unauthorized
G11BJKS implementation anchor = unauthorized
G11BJKT source/test freeze = unauthorized
G11BJKU freeze check = unauthorized
G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may advance before a committed passing G11BJKO and subsequent
G11BJKP anchor. G11BJKN itself is not an anchor.

# Phase-17G11BH V4 development frozen-test provenance literal-supervisor process-evidence correction

## Correction decision and committed interval

Committed G11BF remains failed prefork-claim/wait-evidence correction evidence
and G11BG remains its fail-closed independent check. G11BH is a new standalone
pre-content correction, not an anchor, and does not claim independent passage.

```text
G11BF correction commit = fa721e89faf66f0f15b937f84b0cbef180b3e273
G11BF document Git blob = fbe370478854d550d59915822978afc75e446646

G11BG independent-check commit = 65a3b95c2d1e180027e60d9c36fed16c2c61d0a2
G11BG parent = fa721e89faf66f0f15b937f84b0cbef180b3e273
G11BG document Git blob = 46881a3826fee1b47d75fceda4b212ab42454b3f
G11BG changed paths = exactly one added G11BG research document
```

```text
G11BG decision = fail closed
G11BH status = draft correction
implementation/runtime/eligible authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
place attempt consumption, spawn gating, stdout capture, wait, durable process
evidence, and post-wait semantic selection inside one reviewed G11BK literal
operator with no hidden supervisor, status channel, or self-referential commit
fact
```

Hypothesis:

```text
a durable spawn-prepared/fork-result/child-result JSONL plus one-byte child gate
and concurrent literal-parent supervision makes every live/recovered state
reachable, bounded, and nonrecursive
```

This interval is documentation-only. It reads committed G11BG protocol evidence
and does not execute code/tests or access eligible fixed metadata/content.

## Correction 1: one literal owner and parent-owned process evidence

The external capture supervisor and standalone wait-status file are removed.
One G11BK reviewed literal trust-root operator owns prefork claim, process-
evidence creation, stdout pipe/capture, fork/gate, child wait, post-wait evidence
reads, G11BM content selection, and later publication preparation.

Exact process-evidence basename:

```text
phase-17g11bl-v4-development-frozen-test-provenance-process-evidence.jsonl
```

Parent creates it O_WRONLY/O_APPEND/O_CREAT/O_EXCL/O_NOFOLLOW/O_CLOEXEC mode
0600 after durable claim. Each canonical line is capped at 4,096 bytes including
LF and uses the closed JSON domain/streaming encoder.

### Line one: spawn prepared

Exact schema `phase-17g11-v2-process-spawn-prepared-v1`, version 1, key order:

```text
schema
schema_version
event
attempt_id
claim_sha256
cwd_attestation_sha256
environment_attestation_sha256
fd_topology_attestation_sha256
stdout_pipe_attestation_sha256
gate_pipe_attestation_sha256
capture_retain_cap
```

`event` is exact `spawn_prepared`; hashes/attempt are lowercase 64-hex and
capture cap is exact non-bool int 4,194,306. Parent completely writes line one,
file-fsyncs process evidence, and parent-directory-fsyncs before fork. Failure
leaves claim-only and forbids fork.

Claim-only therefore means exactly:

```text
attempt consumed; spawn not durably prepared; never infer fork failure
```

Its exact G11BM variant is `attempt_consumed_spawn_not_prepared`.

### Line two: exact fork result

Line-two schemas are mutually exclusive:

```text
phase-17g11-v2-process-fork-failed-v1
phase-17g11-v2-process-fork-succeeded-v1
```

Common exact order is schema, schema_version, event, attempt_id, fork_count,
spawn_prepared_sha256. `fork_count` is exact non-bool int 1. Failed line adds
exact `fork_error_category` from `resource`, `permission`, `oserror`, or
`unknown`; succeeded line adds exact bool `child_pid_privately_bound = True` and
the gate-byte SHA-256, never pid.

After `fork()` failure, parent writes `fork_failed`, file-fsyncs, parent-fsyncs,
then finalizes/reads/selects without a child. Only a complete valid failed line
supports `bootstrap_spawn_failed`. If failed-line persistence is absent/partial,
recovery sees prepared-only and spawn outcome unknown.

After successful fork, parent writes `fork_succeeded`, file-fsyncs, and parent-
fsyncs before releasing the child gate. Prepared-only means exact
`spawn_outcome_unknown`; it never proves success/failure.

### Line three: child wait and capture result

For successful fork, line three uses exact schema
`phase-17g11-v2-process-child-result-v1`, version 1, ordered fields:

```text
schema
schema_version
event
attempt_id
gate_release_status
wait_status
stdout_capture_projection
parent_close_errors
outer_deadline_action
```

Event is exact `child_result`. Wait and capture contracts are frozen below;
parent-close errors are a bounded exact list of fixed strings. Parent writes,
file-fsyncs, fchmods 0400, file-fsyncs mode, parent-fsyncs, closes process fd,
then—while still live—continues directly into post-wait selection.

Process-evidence content states are:

```text
absent
spawn_prepared_only
fork_failed
fork_succeeded_no_result
fork_succeeded_child_result
invalid_or_partial
```

`process_evidence_durability` is separately `live_finalized` when this continuous
parent observed line-three finalization/close and is still executing selection,
or `postcrash_unknown` when complete valid content is recovered later. It never
includes or claims parent return. Complete valid content remains usable under
postcrash-unknown; bytes/mode do not infer fsync/close.

## Correction 2: one-byte gate makes child runtime depend on durable fork success

Parent creates one O_CLOEXEC pipe before fork. Exact gate byte is ASCII `G`
(`0x47`). Child performs fd/signal setup, then blocks on gate read before any
source loader, bootstrap, receipt, transport, Git, or other runtime work.

Only after complete `fork_succeeded` line-two write, process file fsync, and
evidence-parent fsync does parent write exactly one gate byte and close gate
write end. Child requires exactly that byte, then EOF/no extra byte, closes gate
read end, and begins loader work.

Exact child gate outcomes:

| observation | action |
| --- | --- |
| exact `G` | loader/bootstrap may start |
| EOF before byte | `_exit(74)`; no loader/bootstrap work |
| wrong/extra/short byte | `_exit(74)` |
| EINTR | continue same bounded read |
| other/unknown error | `_exit(74)` |

Parent crash or close before release yields EOF and exit 74 without bootstrap.
Gate write failure closes the gate, is recorded when possible, and still enters
capture/wait supervision. Every child runtime operation is therefore supported
by durable `fork_succeeded`; a claim or prepared line alone cannot start it.

## Correction 3: literal-parent concurrent stdout capture and wait

Parent itself creates a fresh O_CLOEXEC nonblocking stdout pipe. Child duplicates
the write end to fd 1; parent owns/drains the read end. No external owner or
capture transfer exists.

Parent uses exactly `_selectors.PollSelector` and one logical supervision loop.
Repeated `os.waitpid(child_pid, os.WNOHANG)` polls belong to that one logical
wait; they are not retries or new attempts. Every loop iteration drains all
currently readable bytes through a cap+1 sink, polls exact child status, and
waits only to the nearest absolute deadline using upward nanosecond-to-millisecond
conversion.

Exact deadlines/actions:

```text
outer runtime deadline = start_monotonic_ns + 30_000_000_000
on expiry with live child: send SIGTERM once to exact child_pid
TERM grace = 2_000_000_000 ns while continuing drain/wait
after grace with live child: send SIGKILL once to exact child_pid
KILL reap grace = 2_000_000_000 ns while continuing drain/wait
after reaping: EOF drain grace = 1_000_000_000 ns
```

EINTR continues the same operation. ECHILD before retained terminal status is
lost; other wait errors are unknown. After KILL reap grace without status,
status is lost and parent stops waiting; no second logical wait/fork occurs.
Parent always continues bounded drain through the applicable EOF grace.

Both signals are exactly `os.kill(child_pid, signal)` and never target pid 0,
negative pid, session, or process group. The outer supervisor claims control of
the one fork child only. It assumes the independently bounded worker/Git runner
does not leak stdout/evidence descriptors to descendants and terminates every
process it creates under its own fixed deadline/no-fd-inheritance contract. The
outer loop does not claim to discover or kill arbitrary descendants. If that
runner assumption is unacceptable at preflight, the attempt is not authorized.

Exact capture schema is
`phase-17g11-v2-stdout-capture-projection-v1`, version 1, key order:

```text
schema
schema_version
attempt_id
category
retained_length
retained_sha256
overflow
eof_observed
deadline_stage
term_sent
kill_sent
read_error_category
parent_pipe_write_close_status
```

Exact categories are `empty`, `candidate`, `overflow`, `eof_missing`,
`read_error`, `deadline_term`, and `deadline_kill`. Length is exact non-bool int
0 through 4,194,306; SHA is lowercase 64-hex over retained bytes; overflow/EOF/
signals are exact bool; deadline stage is `none`, `term`, or `kill`; read/close
error categories are exact fixed strings or None. Raw stdout never enters
process evidence or G11BM.

After transport envelope recovery, parent compares the bounded capture with
exact B+LF and selects capture-exact/missing/overflow/digest-mismatch. Because
the same literal parent owns pipe, wait, process line three, and selection, no
attestation transfer or hidden executable owner remains.

## Correction 4: exact fork-time fd topology and branch ownership

Original invocation fd 1 is closed before claim. Failure to close it—EBADF,
EINTR ambiguity, other OSError, or unknown failure—stops before claim and no
attempt is asserted. The literal operator then opens all required fds and runs a
final `/proc/self/fd` enumeration after every prefork open.

Exact fork-time open set is:

```text
0
2
repository_root_fd
evidence_parent_fd
process_evidence_fd
stdout_read_fd
stdout_write_fd
gate_read_fd
gate_write_fd
```

All seven named fds are distinct integers at least 3; fd 1 is closed. Transient
enumerator fd is admitted only during enumeration, then closed and reverified.
Claim fd and all precheck temporary fds are already closed.

Branch ownership:

| fd | child | parent |
| --- | --- | --- |
| 0, 2 | close before gate | remain owned by literal operator but never runtime evidence writers |
| repository root | retain through bootstrap return; loader closes | retain for post-wait bounded reads/publication prep |
| evidence parent | retain through bootstrap return; loader closes | retain for process file and post-wait evidence |
| process evidence | close before gate | exclusive writer/finalizer |
| stdout read | close before gate | exclusive nonblocking reader |
| stdout write | `dup2` to 1 then close original | close immediately after fork |
| gate read | retain until exact byte/EOF then close | close immediately after fork |
| gate write | close before gate read | write exact byte after durable line two, then close |

Child closes 0, 2, and every parent-only fd, performs exact `dup2`, validates fd
1 FIFO/nonblocking contract, then waits on gate. Parent closes child-only ends
before supervision. A child setup/close/dup failure exits 74. Parent branch
close errors are recorded but do not skip line-two persistence, gate close,
capture, or wait; ambiguous retained stdout writer causes EOF-missing/capture
failure and cannot authorize semantics.

Close maps exactly to succeeded, ebadf, eintr_ambiguous, oserror, or
unknown_error; EINTR close is not retried. No unlisted fd, socket, memfd, or IPC
is permitted.

## Correction 5: total Linux signal and exit boundary

Child derives exact reset targets from `_signal.valid_signals()` on the pinned
Linux interpreter. It excludes SIGKILL, SIGSTOP, and SIGPIPE; sets every other
valid signal to SIG_DFL; sets SIGPIPE to SIG_IGN; and empties the signal mask.
Failure before gate exits 74. Thus pipe closure reaches EPIPE, while all
catchable/default termination signals remain kernel WIFSIGNALED.

Bootstrap AST forbids signal import/handler/mask operations, `_os._exit`,
`_sys.exit`, exit/quit, SystemExit raise, kill, dynamic import, eval/exec/getattr
routes to termination, and aliases of forbidden attributes. Loader catches all
programmatic BaseException as 74. Only the literal loader, after validating an
exact non-bool return in `{0,70,71,72,73,74}`, calls `os._exit`. Kernel signals
are never converted into a normal code.

## Correction 6: total claim states and durability

Claim line cap is exact 4,096 bytes including LF. On O_EXCL existing-path
failure, parent first performs nofollow metadata classification.

Safe controlled claim means regular file, link count 1, allowed mode 0600/0400,
and size at most cap; parent performs one bounded read and classifies exact,
partial, or invalid bytes. These states consume the attempt, are preserved when
safe, and never authorize fork. Exact variants include
`attempt_consumed_existing_claim`, `attempt_consumed_partial_claim`, and
`attempt_consumed_invalid_claim`.

Unsafe claim means symlink, wrong type/link contract, or over-cap. It is never
opened, read, hashed, or staged. Primary variant is:

```text
attempt_evidence_mismatch_unsafe_claim
```

G11BM is a direct one-path child of G11BK with only content-free unsafe-claim
projection. The fixed unsafe claim basename may be the sole residual untracked
path. If unsafe claim and unsafe transport coexist, unsafe-claim semantic
precedence remains higher, but publication stops because two residual unsafe
paths violate the single-exception gate.

`claim_durability` is exact `live_finalized` when continuous parent observed the
claim write/fsync/chmod/mode-fsync/parent-fsync/close chain and remains live, or
`postcrash_unknown` for recovered safe bytes. Bytes/mode do not prove syscalls.

Safe G11BL evidence sets are mandatory safe claim plus every subset of receipt,
transport, and process evidence—exactly eight sets. Unsafe transport keeps its
G11BF primary no-read/no-stage branch; safe claim/receipt/process may be staged
and unsafe transport is the sole residual. Unsafe claim outranks unsafe
transport. Nested process wait/capture and durability remain bounded.

## Correction 7: exact bootstrap lifecycle and loader binding

If G11BI passes, G11BJ is the correction anchor. Bootstrap lifecycle is then:

| phase | direct parent | exact changes |
| --- | --- | --- |
| G11BJA implementation | G11BJ | bootstrap source + focused test + `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bja-v4-development-frozen-test-provenance-bootstrap-owner-implementation.md` |
| G11BJB independent check | G11BJA | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjb-v4-development-frozen-test-provenance-bootstrap-owner-implementation-independent-check.md` |
| G11BJC implementation anchor | G11BJB | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjc-v4-development-frozen-test-provenance-bootstrap-owner-implementation-anchor.md` |
| G11BJD source/test freeze | G11BJC | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjd-v4-development-frozen-test-provenance-bootstrap-owner-source-test-freeze.md`; source/test unchanged |
| G11BJE freeze check | G11BJD | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bje-v4-development-frozen-test-provenance-bootstrap-owner-freeze-independent-check.md`; source/test unchanged |

Source/test paths remain the exact G11BD paths. Bootstrap source cap is exactly
1,048,576 bytes. Grant `bootstrap_identities` includes exact ordered fields for
source/test commit/blob, source length, source SHA-256, and each lifecycle record
commit/document blob. All commit/blob values are lowercase 40-hex, SHA is
lowercase 64-hex, and source length is exact non-bool int 1..1,048,576.

Pinned interpreter identity in grant/loader attestation includes exact
`/usr/bin/python3` path token, executable SHA-256, CPython implementation name,
three-int version, cache tag, and the exact five-key prestart environment digest.
Parent verifies these before claim.

G11BH supersedes the earlier bootstrap entry API. Exact public contract is:

```python
__all__ = ("run_fixed_provenance_bootstrap",)

run_fixed_provenance_bootstrap(
    grant: dict,
    bootstrap_loader_attestation: dict,
    prefork_claim_attestation: dict,
    runtime_fds_attestation: dict,
    runtime_fds: tuple,
    /,
) -> int
```

`runtime_fds` is exact built-in tuple
`(repository_root_fd, evidence_parent_fd)`. Both elements are exact non-bool
built-in int at least 3 and distinct. Tuple subclass, extra element, closed,
reused, equal, or wrong-type fd is rejected before runtime work.

`runtime_fds_attestation` is an exact built-in dict capped at 4,096 canonical
bytes with key order:

```text
schema = phase-17g11-v2-private-runtime-fds-attestation-v1
schema_version = 1
attempt_id
spawn_prepared_sha256
fd_topology_attestation_sha256
repository_root_fd
evidence_parent_fd
repository_root_is_directory
evidence_parent_is_directory
repository_root_getfl
evidence_parent_getfl
repository_root_getfd
evidence_parent_getfd
repository_root_private_identity_sha256
evidence_parent_private_identity_sha256
```

Fd fields equal the tuple; directory bools are exact True; F_GETFL values are
exact non-bool ints matching the frozen O_PATH/O_DIRECTORY access contract and
F_GETFD values are exact non-bool ints with FD_CLOEXEC set;
private identity hashes bind fstat device/inode/mode/owner relationships without
public projection. Its digest equals process line one's fd-topology field. The
attestation and tuple exist only in fork-child memory and never enter process,
receipt, transport, G11BL, or G11BM evidence.

Loader uses the retained repository-root dirfd from the explicit fork set. It
opens source component-by-component nofollow, final O_RDONLY/O_NOFOLLOW/
O_CLOEXEC, verifies regular 0644/link1/cap, completes one read, hashes the same
bytes for SHA-256/Git blob, requires exact close success, compiles the same bytes
with the public synthetic path, and execs once. The same repository-root fd and
evidence-parent fd remain open and unchanged throughout source loading,
namespace validation, and the one bootstrap call.

Fresh namespace has exact six-key order; `__builtins__ is
_builtins.__dict__`. Post-exec globals are exactly those six, the eleven frozen
underscore imports, one-item `__all__`, and the entry; helpers/constants are
nested. Static AST and runtime validation close dynamic import/eval/exec/getattr,
signal, and process-exit routes. The G11BK literal remains the nonrecursive trust
root; capture/gate/wait/selection are now inside that same literal.

Bootstrap validates both runtime fds and their private attestation before
loading launcher or creating receipt/transport. It uses repository root only for
the frozen launcher/source identity chain and evidence parent only for runtime
receipt/transport creation. It may not close, dup, replace, renumber, inherit
onward, or return altered fds.

After bootstrap returns an exact allowed int, loader closes evidence-parent fd
then repository-root fd, each exactly once, before `_exit`. EBADF, EINTR
ambiguity, other OSError, or unknown close failure selects loader code 74; exit
0 is impossible after either close failure. Only after both closes and return
validation does loader call `os._exit(validated_code)`.

## Correction 8: replacement G11BM root and total precedence

Exact replacement root key order:

```text
schema
schema_version
status
protocol_identifier
evidence_variant
attempt_id
actual_preflight_anchor_commit
actual_preflight_anchor_document_blob
attempt_evidence_commit
claim_git_blob
receipt_git_blob
transport_git_blob
process_evidence_git_blob
claim_state
claim_durability
unsafe_claim_projection
receipt_state
transport_state
process_state
process_evidence_durability
process_wait_status
unsafe_transport_projection
stdout_capture_projection
launcher_envelope
launcher_envelope_length
launcher_envelope_sha256
pure_terminal_code
content_counts
runtime_startup_counts
target_zero_counts
false_claims
limitations
```

Claim/process states and durability are exact enums above. Unsafe claim and
transport projections are exact content-free ordered dicts of schema/version/
exists/regular-file/allowed-mode/over-cap booleans; unsafe transport may nest
exact process wait status and process durability. Capture is the exact sanitized
schema above or None. No raw pid/status/stdout/fd/path enters the record.

Exact semantic precedence:

```text
1. unsafe claim, safe claim consumption/durability, and spawn-prepared state
2. process fork result/gate-supported spawn state
3. unsafe transport contract
4. three-line transport prefix validity and receipt binding
5. process line-three wait status availability/value
6. transport mode and outcome line
7. stdout capture projection and B+LF comparison
8. launcher/worker/pure semantics
```

Claim-only never means fork failed; prepared-only never means fork succeeded.
Unsafe claim outranks all; unsafe transport outranks prefix/wait/capture/
semantics. Only durable fork-succeeded permits gate/runtime. Final semantics
require valid prefix, child exit 0, mode0400 valid outcome, and exact capture.

G11BM content is completely selected before any Git commit. G11BL/G11BM commit,
failure, or lost command status is an external publication gate, never an
`evidence_variant` input. Publication verifies exact direct parent, path set,
blob, immutable evidence, and reuses an already committed exact child without
changing G11BM content. Failed publication yields no committed success record;
it does not create a self-referential runtime variant.

## Correction 9: retained transport and independent tests

The G11BD three-line transport remains exact: terminal attestation <=4,096,
envelope <=4,194,305, prefix file+parent fsync before T6, outcome <=4,096,
total 4,202,497/read retain 4,202,498. One bounded transport read and one bounded
receipt read recover E/W/P and bind receipt. Mode0600 never finalizes; mode0400
does not replace wait/capture requirements.

Independent invented tests cover:

- claim no-path/safe exact/partial/invalid/unsafe states, claim durability, and
  all eight safe sets;
- process create/line1/fsync/parent, fork failed/succeeded line2, every partial
  line, gate byte/EOF/wrong/write failure, and proof bootstrap never runs without
  durable fork-succeeded;
- stdout pipe setup, cap/cap+1, concurrent drain, WNOHANG loop, exact deadlines,
  TERM/KILL/reap/EOF grace, read/wait errors, process line3 and recovered/live
  durability;
- exact final fork fd set, every branch close/dup ownership/error, no hidden fd/
  IPC, retained root/evidence dirfds, and original-fd1 preclaim failure;
- exact five-argument positional-only bootstrap API, runtime-fd tuple/type/
  distinctness/reuse mutants, private fd-attestation/process-line binding,
  loader keeping both fds open through the call, bootstrap role separation, and
  both post-return close failures preventing exit 0;
- TERM/KILL targeting exact child pid only, process-group/negative-pid mutants,
  and the bounded worker/Git no-descendant-fd-inheritance assumption/preflight
  rejection branch;
- `valid_signals()` resets/mask, SIGPIPE/EPIPE, every kernel signal family,
  BaseException/direct-exit/dynamic-access mutants;
- all G11BJA-E parent/path/blob/source-length/SHA/interpreter/namespace/open/read/
  hash/close/compile/exec mutants;
- G11BM root/schema/precedence, claim-only/prepared-only recovery, simultaneous
  unsafe observations, capture/semantic rows, and removal of self-commit facts;
- inherited transport/receipt/crash/lost-publication tests.

Tests prove bounded liveness, no hidden owner/channel, no rerun after claim, no
second complete B, and no eligible access. Production helpers remain forbidden
as expected oracles.

## Immediate topology and endpoint ownership

```text
G11BG fail-closed independent check
  -> G11BH literal-supervisor/process-evidence correction
  -> G11BI independent correction check
  -> G11BJ correction anchor, only if G11BI passes
  -> G11BJA bootstrap implementation, only after committed G11BJ
```

G11BK remains preflight-anchor/literal-template endpoint, G11BL optional runtime
evidence commit, and G11BM runtime result/failure record. Remaining component
implementation topology after G11BJE requires a separate passing plan.

## Privacy, access, rollback, limitations, and next gate

Claim/process/receipt/transport store bounded sanitized schemas only. Process
evidence omits child pid/raw wait status/raw stdout/private fd/device/inode/path.
Unsafe projections are booleans only. Private grant, fd identities, and cwd
attestations remain in literal-process memory.

The literal G11BK operator and pinned interpreter are explicit trust roots.
Same-uid hostile mutation remains outside the declared model. This correction
does not execute tests, establish eligible literal provenance, or claim passage.

While uncommitted, rollback is deletion of this one G11BH document. Its exact
commit is unavailable until authorized commit and is not prewritten. G11BF/G11BG
remain committed failed evidence.

Observed G11BH documentation accounting:

```text
eligible fixed metadata/content queries = 0 / 0
source/test reads = 0 / 0
owner/launcher/bootstrap execution = 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
context/spec operations = 0 / 0
stage/commit operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test modifications = 0 / 0
```

Next gate:

```text
authorized after a G11BH documentation commit = independent G11BI correction check only
G11BH passing decision = not claimed
G11BJ correction anchor = unauthorized pending passing G11BI
G11BJA bootstrap implementation = unauthorized
G11BK/G11BL/G11BM runtime and eligible fixed access = unauthorized
```

No implementation may infer fork state from claim alone, release child before
durable fork-succeeded evidence, hide capture/wait outside the literal owner,
omit retained dirfds from fork topology, accept unsafe claim/transport content,
or make G11BM depend on its own future commit.

# Phase-17G11BF V4 development frozen-test provenance prefork-claim and wait-evidence correction

## Correction decision and committed interval

Committed G11BD remains failed bootstrap-owner finalization evidence and G11BE
remains its fail-closed independent check. G11BF is a new standalone pre-content
correction, not the anchor anticipated before G11BE. It does not claim to have
passed independent review.

```text
G11BD correction commit = 5694843ff462a1638239432473c62f976cfdc9c1
G11BD document Git blob = 47625cb7b4c83338a604eb0ea984771316ca2994

G11BE independent-check commit = d98b4285e3df171db257e37bdc7984ac6a40774c
G11BE parent = 5694843ff462a1638239432473c62f976cfdc9c1
G11BE document Git blob = 761033ce4b8ab51f9582711d2be07da160d2bb84
G11BE changed paths = exactly one added G11BE research document
```

```text
G11BE decision = fail closed
G11BF status = draft correction
implementation/bootstrap/launcher authority = false
eligible fixed metadata/content authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
make attempt consumption, child wait status, stdout capture, bootstrap identity,
and evidence precedence durable and auditable across every fork/crash/recovery
boundary before any implementation is authorized
```

Hypothesis:

```text
a parent-owned durable prefork claim, parent-owned wait-status file, externally
bounded stdout supervisor, exact fd/env/signal/exit model, and fully bound
bootstrap lifecycle eliminate the remaining G11BE unobservable windows
```

This interval is documentation-only. It reads committed G11BE protocol evidence
and does not execute future code/tests or access eligible fixed metadata/content.

## Correction 1: exact-once claim is durable before fork

Claim creation moves from bootstrap child to G11BK's literal parent operator.
After post-commit grant substitution, capture/cwd/environment/fd prechecks, and
before `os.fork()`, parent creates the exact fixed claim basename with:

```text
O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC
initial mode 0600
```

It writes the inherited exact bounded canonical claim line, completes all writes,
performs file fsync, fchmod 0400, file fsync for mode, evidence-parent directory
fsync, and close. Only successful completion permits fork. Existing claim or any
post-create failure consumes the attempt and forbids fork/rerun; parent never
truncates, repairs, recreates, or retries the claim.

Parent constructs exact bounded private attestation
`phase-17g11-v2-prefork-claim-attestation-v1`, version 1, with key order:

```text
schema
schema_version
attempt_id
claim_length
claim_sha256
claim_create
claim_write
claim_file_fsync
claim_chmod
claim_mode_fsync
claim_parent_fsync
claim_close
parent_cwd_attestation_sha256
parent_environment_attestation_sha256
stdout_capture_attestation_sha256
```

All operation counts are exact non-bool int 1 and relationships equal the
grant/prechecks. This attestation and the private grant pass to the fork child
only through inherited memory. Bootstrap validates and copies parent-owned claim
counts; it never creates or writes the claim.

Fork failure now necessarily leaves a durable claim-only attempt and maps to
`bootstrap_spawn_failed`; no bootstrap attempt runs and no rerun is authorized.
Claim creation failure before a durable valid claim maps to
`prefork_claim_failed`; if any exclusive path exists it is preserved as negative
evidence and still forbids a new attempt. The successful-fork/pre-claim crash
window no longer exists.

## Correction 2: parent-owned durable wait-status evidence

Exact basename:

```text
phase-17g11bl-v4-development-frozen-test-provenance-bootstrap-wait-status.jsonl
```

Parent closes its fd-1 write copy, performs the one logical
`os.waitpid(child_pid, 0)`, derives the exact sanitized wait projection, and then
creates this file with O_WRONLY/O_CREAT/O_EXCL/O_NOFOLLOW/O_CLOEXEC mode 0600.
The one canonical line is capped at 4,096 bytes including LF and has exact key
order:

```text
schema
schema_version
attempt_id
status_kind
wifexited
exit_code
wifsignaled
signal_number
status_lost
parent_stdout_close_status
stdout_capture_supervisor_bound
stdout_capture_attestation_sha256
```

Schema is exact `phase-17g11-v2-bootstrap-wait-status-v2`, version 2. Existing
wait relationships remain exact. `parent_stdout_close_status` is one exact str:
`succeeded`, `ebadf`, `eintr_ambiguous`, `oserror`, or `unknown_error`.
`stdout_capture_supervisor_bound` is exact bool True only after prelaunch capture
attestation validation; its SHA is exact lowercase 64-hex.

Parent streams the line without a complete copy, writes LF, file-fsyncs,
fchmods 0400, file-fsyncs mode, parent-fsyncs, closes, and only then returns from
the literal operator. File finalization does not recursively determine whether
the already written child status is usable. Exact observable rows:

| wait path state | G11BM variant | usable wait status |
| --- | --- | --- |
| absent after a known child wait | `bootstrap_wait_evidence_absent` | None |
| create-only/partial line | `bootstrap_wait_evidence_partial` | None |
| complete invalid line/relationship | `bootstrap_wait_evidence_invalid` | None |
| complete exact valid line at mode 0600 | normal wait-status selection | exact projection |
| complete exact valid line at mode 0400 | normal wait-status selection | exact projection |

G11BM records a separate exact `wait_evidence_durability` value:

```text
live_finalized = the continuous live parent/operator observed line write, file
                 fsync, chmod, mode fsync, parent fsync, close, and return succeed
postcrash_unknown = status is recovered from complete exact bytes, but syscall
                    durability/close success is not inferred from bytes or mode
```

Complete exact wait bytes are usable child-status content under either durability
value and under either allowed mode. Mode 0400 proves only visible chmod; mode
0600 does not invalidate already complete exact status content. After recovery,
bytes/mode never upgrade durability to `live_finalized`. Only absent, partial, or
invalid wait bytes make status unavailable/lost. Live parent memory alone is not
used after crash, and the claim always forbids rerun. The child cannot write its
own wait status.

Parent stdout-close failure never skips wait: it records the exact close category
and still calls the one logical wait. EBADF, EINTR ambiguity, other OSError, and
unknown failure are not normalized to successful close.

## Correction 3: eight G11BL safe sets and unsafe-primary precedence

Claim is mandatory. Exact safe admitted sets are claim plus every subset of
receipt, transport, and wait-status evidence:

```text
{claim}
{claim, receipt}
{claim, transport}
{claim, wait}
{claim, receipt, transport}
{claim, receipt, wait}
{claim, transport, wait}
{claim, receipt, transport, wait}
```

All bounded absent/partial/unfinalized/finalized states are preserved without
repair. Lost Git-command status re-verifies exact G11BK parent, unique direct
child, chosen path set, blobs, modes, immutable worktree bytes, no allow-empty,
and no second commit.

Unsafe transport contract has unique primary precedence over semantic, stdout,
and wait-status variants. Exact top-level variant is:

```text
attempt_evidence_mismatch_unsafe_transport
```

The unsafe file is never opened, read, hashed, or staged. Safe claim, optional
safe receipt, and optional finalized/partial safe wait file may enter G11BL. The
fixed unsafe transport basename is the only allowed residual untracked path.
Wait status may appear only as the bounded nested projection below; it never
changes the unsafe primary variant. Tracked/staged unsafe transport, absent
claim, or another dirty path stops without G11BM.

## Correction 4: trusted external stdout-capture supervisor

One trusted external capture supervisor exists before G11BK parent startup. It
creates a fresh anonymous FIFO/pipe, installs the sole write end as parent's fd
1, retains the sole read end, and continuously drains concurrently through child
exit and EOF. It retains at most 4,194,306 bytes: expected stdout maximum
4,194,305 plus one overflow byte.

Before invocation it produces an exact private fd/capture attestation bound to
attempt ID, FIFO type, write-end fd 1, fresh device/inode identity, nonblocking/
close-on-exec expectations, retain cap, and supervisor ownership. Parent validates
its digest before claim and includes that digest in claim/wait attestations.
After fork parent closes its write copy; child is the only writer. Supervisor
provides the bounded capture result and attestation to the post-wait trusted
operator through the external invocation runtime, not through repository files,
argv, environment, grant, receipt, transport, or public stdout.

The supervisor is an explicit external runtime trust assumption, not repository
code or a component owner; it requires no recursive source lifecycle. Exact
capture variants are:

```text
stdout_capture_attestation_missing
stdout_capture_attestation_invalid
stdout_capture_attempt_mismatch
stdout_capture_missing
stdout_capture_overflow
stdout_capture_digest_mismatch
stdout_capture_exact
```

No capture/invalid binding suppresses semantic finalization even if transport and
wait files look complete. Supervisor capture cannot override unsafe transport or
an unavailable/non-success wait status.

## Correction 5: exact fd, environment, signal, exception, and exit model

### Descriptor set and close mapping

Before claim/fork, every temporary precheck/claim/cwd/evidence fd is closed.
Parent opens `/proc/self/fd` once through an O_DIRECTORY/O_NOFOLLOW/O_CLOEXEC
enumerator fd, lists that dirfd, requires the set to be exactly `{0,1,2,enum_fd}`,
closes `enum_fd`, then verifies fds 0/1/2 through F_GETFD. Exact open set at fork
is `{0,1,2}`.

Child closes fd 0 then fd 2 before loader work; parent closes fd 1 before wait.
Close is never retried after EINTR because ownership is ambiguous. Exact mapping:

```text
success -> succeeded
EBADF -> ebadf
EINTR -> eintr_ambiguous
other OSError -> oserror
non-OSError/BaseException -> unknown_error
```

Child close failure exits 74 before loader/bootstrap. Parent close failure is
persisted in wait evidence and still proceeds to wait. Neither branch opens IPC.

### Exact cwd and environment

Supervisor starts the G11BK literal process in the grant-bound repository root.
Parent creates a private cwd attestation from nofollow O_PATH/fstat identity and
grant anchor, closes the fd before fork, and passes only its digest by inherited
memory. Child verifies `os.getcwd()` token/control relationship without emitting
the private absolute path.

Before starting the G11BK parent Python interpreter, supervisor sets the process
environment to exactly:

```text
PATH=/usr/bin:/bin
LANG=C
LC_ALL=C
PYTHONHASHSEED=0
PYTHONNOUSERSITE=1
```

No HOME, PYTHONPATH, Git, locale override, proxy, network, model, or secret key
is present. In particular `PYTHONHASHSEED=0` is effective because it is set
before interpreter startup. Parent validates the exact key/value set and ordered
digest before claim. Child inherits the already initialized interpreter/hash
seed through fork; it may clear any runtime-added environment entries and reset/
revalidate the same five visible key/value pairs, but it never claims that a
post-fork assignment changes the already initialized Python hash seed. Exact
prestart environment attestation digest is grant-bound and included in the
loader attestation.

### Signals and direct exit

Before source loading, child empties its signal mask, sets SIGPIPE to SIG_IGN,
and sets SIGINT, SIGTERM, SIGHUP, and SIGQUIT to SIG_DFL. No later code may
change them. SIGPIPE therefore reaches the T6 EPIPE branch; default termination
signals remain kernel WIFSIGNALED evidence rather than Python success.

Bootstrap static AST forbids `_os._exit`, `_sys.exit`, bare `exit`/`quit`,
`raise SystemExit`, `os.kill`, `signal` import/calls, handler/mask mutation, and
indirect attribute aliases to those operations. Loader catches every
programmatic `BaseException` from source load/exec/bootstrap call—including
SystemExit, KeyboardInterrupt, and GeneratorExit—and uses code 74. Only loader,
after validating an exact non-bool int in `{0,70,71,72,73,74}`, calls
`os._exit(code)`. Kernel default signals remain WIFSIGNALED.

## Correction 6: exact bootstrap lifecycle, grant, and loader trust root

Implementation paths remain:

```text
qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_bootstrap.py
tests/test_language_mechanics_v4_frozen_test_provenance_bootstrap.py
```

Exact standalone lifecycle record basenames:

```text
phase-17g11-bootstrap-owner-implementation.md
phase-17g11-bootstrap-owner-implementation-independent-check.md
phase-17g11-bootstrap-owner-implementation-anchor.md
phase-17g11-bootstrap-owner-source-test-freeze.md
phase-17g11-bootstrap-owner-freeze-independent-check.md
```

Exact stage changes/direct parents:

| stage | direct parent | exact changed paths |
| --- | --- | --- |
| implementation | prior authorized component-topology parent | source + test + implementation record |
| independent check | implementation | independent-check record only |
| anchor | independent check | anchor record only |
| freeze | anchor | freeze record only; source/test blobs unchanged |
| freeze check | freeze | freeze-check record only; source/test blobs unchanged |

`bootstrap_identities` exact ordered grant map is:

```text
bootstrap_implementation_commit
bootstrap_implementation_document_blob
bootstrap_source_commit
bootstrap_source_git_blob
bootstrap_test_commit
bootstrap_test_git_blob
bootstrap_independent_check_commit
bootstrap_independent_check_document_blob
bootstrap_anchor_commit
bootstrap_anchor_document_blob
bootstrap_freeze_commit
bootstrap_freeze_document_blob
bootstrap_freeze_check_commit
bootstrap_freeze_check_document_blob
```

Every value is exact lowercase 40-hex. Source/test commits equal implementation
commit and exact path/blob ownership is verified. Each later commit is the unique
one-record direct child; freeze/freeze-check preserve source/test blobs.

G11BK's literal template is the nonrecursive trust root. Fork child opens the
source relative to a retained verified repository-root dirfd component-by-
component with O_NOFOLLOW; final file is O_RDONLY/O_NOFOLLOW/O_CLOEXEC, regular
0644, link count 1, bounded to the frozen source cap. Complete read, same-byte
SHA-256/Git-blob hash, exact close success, compile, and exec are mandatory;
open/read/hash/close/compile/exec failures map 74 before bootstrap call.

Fresh namespace initial key order/value contract is:

```text
__name__ = exact private module name
__file__ = exact public synthetic source path
__package__ = ""
__loader__ = None
__spec__ = None
__builtins__ = exact built-in namespace
```

Post-exec globals are exactly those six, the frozen eleven underscore import
aliases, one-item `__all__`, and `run_fixed_provenance_bootstrap`; all helpers/
constants are nested inside the entry. No other global is admitted. Loader
validates exact import AST, globals, API, BaseException/direct-exit prohibitions,
and passes the exact bounded loader attestation plus prefork parent attestation.
The G11BD loader-attestation key order is retained with exact
`prestart_environment_sha256` inserted immediately after `attempt_id`; it equals
the supervisor-created, parent-validated digest of the environment that existed
before the G11BK Python interpreter started. A digest computed only after fork
is rejected as a substitute.

## Correction 7: total G11BM schema and precedence

Replacement runtime record root key order is:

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
wait_status_git_blob
receipt_state
transport_state
wait_status
wait_evidence_durability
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

`wait_status` is exact validated wait-v2 dict or None.
`wait_evidence_durability` is exact built-in str `live_finalized` or
`postcrash_unknown` whenever wait status is present, otherwise None.
`unsafe_transport_projection`
is None or exact ordered dict:

```text
schema = phase-17g11-v2-unsafe-transport-projection-v1
schema_version = 1
exists = exact bool
regular_file = exact bool
allowed_mode = exact bool
over_cap = exact bool
wait_status = exact validated wait-v2 dict or None
```

`stdout_capture_projection` is a bounded sanitized capture category/length/SHA
projection or None; no raw stdout enters G11BM.

Exact selection precedence is:

```text
1. prefork claim creation/attempt consumption and spawn result
2. unsafe transport path contract
3. three-line transport prefix validity and receipt binding
4. wait-status file completeness/validity and exited/signal/lost value; wait
   durability is recorded separately and does not erase complete status content
5. transport mode and line-three outcome finalization
6. stdout capture attestation/result
7. launcher/worker/pure semantic result
8. G11BL/G11BM Git preservation result
```

The first matching failure owns `evidence_variant`; later evidence appears only
in its permitted nested projection. Unsafe transport always dominates wait/
stdout/semantic variants. Missing/partial/invalid wait bytes prevent finalized
outcome selection; complete valid bytes remain usable with postcrash-unknown
durability. Exit 0 plus valid 0400 three-line transport still
requires exact capture before semantics. Git preservation failure never rewrites
runtime facts but prevents a success claim.

## Correction 8: retained transport protocol and required tests

G11BD's three-line transport remains exact:

```text
line 1 terminal attestation <= 4,096 bytes including LF
line 2 canonical launcher envelope <= 4,194,305 bytes including LF
shared prefix file fsync + parent fsync before T6
line 3 outcome <= 4,096 bytes including LF
total cap 4,202,497; reader retains 4,202,498 and rejects cap+1
```

One bounded transport read and one bounded receipt read independently bind
attestation/E/B/receipt. Mode 0600 never finalizes; mode 0400 plus valid lines,
receipt, finalized wait exit 0, and exact capture is required. Unknown T6
progress, honest launcher states, worker internal row, closed JSON domain,
terminal receipt cap, and unsafe no-read branch remain inherited.

Independent invented tests add:

- every prefork claim create/write/fsync/chmod/parent/close/fork boundary and
  proof no successful fork can precede durable claim;
- wait file absent/create/partial/fsync/chmod/parent/close states, exact valid
  status bytes at both 0600 and 0400, `live_finalized` versus recovered
  `postcrash_unknown`, live-memory loss, each exit/signal/lost family, and
  no-rerun;
- all eight G11BL sets, lost Git status, unsafe transport plus nested wait,
  unique residual unsafe path, and total precedence mutants;
- supervisor fresh FIFO, fd attestation, continuous drain, EOF, cap/cap+1,
  missing/invalid/mismatch capture, parent-close failure, and child-only writer;
- exact fork open-fd enumeration, child close0/2, parent close1, EBADF/EINTR/
  OSError/unknown mappings, minimal environment/cwd mutations, supervisor
  pre-interpreter `PYTHONHASHSEED=0`, and prestart hashseed/environment mutants;
- signal mask/handler mutants, direct `_exit`/SystemExit/exit/quit/kill/signal
  AST mutants, BaseException-to-74, and kernel WIFSIGNALED;
- every lifecycle path/parent/commit/document-blob/source/test-blob mutant,
  loader open/hash/close/compile/namespace/global/import/attestation mutation;
- all inherited three-line crash/cap/binding/T6/semantic tests.

Tests prove no hang, no unstated IPC, no grant serialization, no second complete
B, no retry after claim, and no eligible fixed access. Production helpers remain
forbidden as expected oracles.

## Immediate topology and endpoint ownership

```text
G11BE fail-closed independent check
  -> G11BF prefork-claim/wait-evidence correction
  -> G11BG independent prefork-claim/wait-evidence correction check
  -> G11BH correction anchor, only if G11BG passes
  -> G11BI first component implementation, only after committed G11BH
```

G11BK remains preflight-anchor/literal-template owner, G11BL optional runtime
evidence commit owner, and G11BM runtime result/failure owner. The multi-component
implementation topology after G11BI requires a separate passing plan; G11BF does
not assign those later phase tokens.

## Privacy, access, rollback, limitations, and next gate

Claim, wait, receipt, and transport contain only bounded sanitized schemas. Wait
and capture projections omit pid/raw wait status/private fd/device/inode/path and
raw stdout. Private grant/cwd/fd/environment attestations travel only in fork
memory or trusted external runtime. No eligible content, repository config,
prompt, URL, secret, search evidence, or chat identifier is recorded.

The external capture supervisor and G11BK literal template are explicit trust
assumptions, not repository executable owners. Same-uid hostility and supervisor
compromise remain outside the declared model.

This correction does not execute crash/signal/lifecycle tests, establish eligible
literal provenance, or claim runtime proof of historical Python object identity.

While uncommitted, rollback is deletion of this one G11BF document. Its exact
commit is unavailable until a later authorized documentation commit and is not
prewritten. G11BD/G11BE remain committed failed evidence.

Observed G11BF documentation accounting:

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
authorized after a G11BF documentation commit = independent G11BG correction check only
G11BF passing decision = not claimed
G11BH correction anchor = unauthorized pending passing G11BG
G11BI first component implementation = unauthorized
G11BK/G11BL/G11BM runtime work and eligible fixed access = unauthorized
```

No implementation may fork before durable claim, keep wait status only in
memory, leave stdout capture owner implicit, bypass loader exit validation,
invent bootstrap lifecycle identities, or select semantics ahead of unsafe/
prefix/wait/mode/capture evidence.

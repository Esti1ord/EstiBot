# Phase-17G11BJ V4 development frozen-test provenance reaped-publication and capture-comparison correction

## Correction decision and committed interval

Committed G11BH remains failed literal-supervisor/process-evidence correction
evidence and G11BI remains its fail-closed independent check. G11BJ is a new
standalone pre-content correction, not an anchor, and does not claim passage.

```text
G11BH correction commit = fb4a32fc980efee894f7b15df0222e8d3054f5f8
G11BH document Git blob = 96b55bd3523b6dd4ac2bae7e79ab33ee1ab5f457

G11BI independent-check commit = 483677b09583a4c38839d1ad58b4cca5d708bb37
G11BI parent = fb4a32fc980efee894f7b15df0222e8d3054f5f8
G11BI document Git blob = 8899bcb53a85e30876bfd6dc97809d2e8f1946fb
G11BI changed paths = exactly one added G11BI research document
```

```text
G11BI decision = fail closed
G11BJ status = draft correction
implementation/runtime/eligible authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
make retained terminal child reap a hard immutability/publication gate and make
the live raw stdout-versus-envelope comparison durably recoverable without
digest-only upgrade
```

Hypothesis:

```text
a four-line parent-owned process record, exact terminal-reap stop branch,
bounded gate/supervision mechanics, and frozen final publication snapshot close
all remaining G11BI causality, recovery, and publication gaps
```

This interval is documentation-only. It reads committed G11BI protocol evidence
and does not execute code/tests or access eligible fixed metadata/content.

## Correction 1: terminal child reap is the hard publication gate

`CHILD_TERMINALLY_REAPED` is true only when parent retains one exact terminal
`waitpid(child_pid, WNOHANG)` result satisfying `WIFEXITED` or `WIFSIGNALED`.
Signal delivery, ESRCH, EOF, process-file bytes, elapsed grace, ECHILD, and belief
that the child should be dead do not substitute.

Only after this gate may parent:

- open/read/hash receipt or transport;
- construct immutable child-evidence buffers or compare stdout with B;
- inspect worktree evidence modes/bytes;
- stage or commit any G11BL path;
- construct/publish G11BM;
- claim child-writable evidence immutability.

If KILL reap grace ends without retained terminal status, or ECHILD occurs before
such status, exact external stop is:

```text
child_reap_unavailable_publication_stopped
```

Parent may append/finalize only its exclusively owned process-evidence no-reap
line, close parent-owned fds, and stop. It never opens child-writable receipt/
transport, snapshots/stages Git paths, or writes a G11BM runtime record. The stop
may be reported outside Git, but no committed G11BL immutability claim exists.

Fork failure has no child and is a separate terminal branch: parent may publish
spawn-failed G11BM using safe claim/process evidence only, without opening any
receipt/transport path.

## Correction 2: four-line process evidence and durable raw comparison

The exact process basename is retained. Every line remains <=4,096 bytes
including LF. Maximum file size is now:

```text
4 * 4,096 = 16,384 bytes
bounded reader retains 16,385 and rejects cap+1
```

Lines one/two retain exact spawn-prepared and fork-result schemas.

### Line three: terminal reap and bounded capture

Normal successful-fork line three is exact schema
`phase-17g11-v2-process-reaped-child-result-v1`, version 1. It contains exact
attempt, delivered/non-delivered gate status, terminal wait status, sanitized
capture projection, parent-close outcomes, kill/deadline outcomes, and exact
bool `child_terminally_reaped = True`.

Parent writes line three, file-fsyncs, and parent-fsyncs before opening receipt/
transport. It does not chmod/final-close process evidence yet.

No-reap uses alternative terminal third-line schema
`phase-17g11-v2-process-reap-unavailable-v1`, with exact attempt, wait/kill error
categories, capture projection, `child_terminally_reaped = False`, and exact
external stop literal above. It is parent-only evidence; after bounded
finalization parent stops and line four is forbidden.

### Line four: post-reap exact capture comparison

After terminal reap, parent performs one bounded receipt read and one bounded
transport read, recovers exact B, and compares retained raw capture byte-for-byte
against a memoryview of B followed by one LF. It creates no B+LF copy.

Exact line-four schema is
`phase-17g11-v2-post-reap-capture-comparison-v1`, version 1, key order:

```text
schema
schema_version
event
attempt_id
expected_length
expected_sha256
captured_length
captured_sha256
raw_comparison_performed
exact_bytes_equal
overflow
process_prefix_sha256
transport_prefix_sha256
```

Event is exact `capture_compared`; lengths are exact non-bool ints under frozen
caps; hashes are lowercase 64-hex; comparison/bool fields are exact. Process
prefix SHA covers complete lines one through three including LF; transport
prefix SHA covers validated terminal-attestation and envelope lines including
LF. `raw_comparison_performed` must be True. `exact_bytes_equal` is derived only
from complete byte comparison, never digest equality.

After line four parent performs process file fsync, fchmod0400, mode fsync,
parent fsync, and close, then continues live selection.

Capture evidence rules:

| available process content | comparison source | semantic success allowed |
| --- | --- | --- |
| live retained raw comparison plus exact line four | `live_raw_comparison` | yes, subject to all other gates |
| recovered complete valid line four | `persisted_exact_comparison` | yes, subject to all other gates |
| line three digest/length only | `capture_comparison_unavailable` | no |
| absent/partial/invalid line four | `capture_comparison_unavailable` | no |

Recovery may trust the frozen parent's exact line-four comparison attestation;
it may not upgrade equal SHA/length from line three into exact raw equality.

## Correction 3: exact fork-failed two-line finalization

After complete fork-failed line two, parent performs exactly:

```text
line-two file fsync
evidence-parent fsync
fchmod 0400
file fsync for mode
evidence-parent fsync
close process fd
```

No line three/four exists. `process_evidence_durability` is `live_finalized` for
the continuous parent observing this chain and selecting spawn failure, or
`postcrash_unknown` for recovered exact two-line bytes. Both preserve exact fork-
failed content; bytes/mode do not prove syscalls.

Fork-failed publication admits only safe claim/process. Receipt/transport are
not opened or staged because no child runtime was authorized.

## Correction 4: total process-path collision contract

O_EXCL collision is classified before fork. Safe process evidence is regular,
link count 1, mode0600/0400, size <=16,384. Parent performs one bounded read and
classifies exact, partial, or invalid line sequence. Every state consumes the
attempt and forbids a new fork. Exact variants include:

```text
attempt_consumed_existing_process
attempt_consumed_partial_process
attempt_consumed_invalid_process
```

Unsafe process means symlink, wrong type/link contract, disallowed mode, or
over-cap. It is never opened/read/hashed/staged. Primary variant is:

```text
attempt_evidence_mismatch_unsafe_process
```

Safe claim and any previously established safe non-child evidence may enter
G11BL; fixed unsafe process basename is the sole residual untracked exception.
Unsafe precedence is exact:

```text
unsafe claim > unsafe process > unsafe transport
```

If two unsafe residual paths coexist, semantic precedence remains as above but
publication stops because the unique-residual gate fails.

## Correction 5: bounded filesystem/gate trust and exact gate status

The literal design explicitly trusts the local non-hostile filesystem/kernel to
return each claim/process write, fsync, fchmod, directory fsync, and close within
5,000,000,000 ns. It does not claim an in-process watchdog can interrupt a hung
kernel syscall. Preflight refuses authorization if this bounded-call assumption
is unacceptable.

Gate write end is nonblocking and supervised by PollSelector with an absolute
5,000,000,000-ns deadline. Exact `gate_release_status` is one built-in str:

```text
delivered
epipe
zero_progress
timeout
write_error
close_ambiguous
```

`delivered` requires exact one-byte `G` write and unambiguous successful close.
Only child observation of exact G followed by EOF permits runtime. Every other
status closes the gate when possible; child exits74 without bootstrap. Gate
EINTR continues same operation; EAGAIN waits to remaining deadline; zero/EPIPE/
other errors select exact categories.

## Correction 6: total supervision, selector, kill, and close mechanics

In successful-fork parent branch, `start_monotonic_ns` is recorded immediately
after parent closes child-only pipe ends and before line-two write. Therefore
line-two durability and gate release consume the same 30-second outer budget.
Parent checks remaining time before/after each bounded synchronous step; expiry
prevents gate release and enters supervision.

PollSelector stdout registration is removed exactly once on EOF, permanent
read error, or final cleanup; selector closes exactly once. HUP/EOF cannot remain
registered and busy-loop. At cap+1 parent sets overflow and continues reading/
discarding until EOF/grace so the child cannot block on a full pipe.

Once terminal status is retained, no TERM/KILL is sent; parent performs only
bounded EOF drain. TERM/KILL target exact child pid. Kill result categories are
`sent`, `esrch_race`, `eperm`, `oserror`, and `unknown`. ESRCH triggers an
immediate wait poll: only retained terminal status satisfies reap; otherwise the
no-reap hard stop remains.

Primary supervision outcome is first wait/read/deadline/kill failure. Secondary
unregister/selector-close/stdout-close/gate-close errors are recorded in fixed
execution order and never replace primary. Every close uses succeeded/EBADF/
EINTR-ambiguous/other-OSError/unknown mapping.

## Correction 7: inherited runtime fd integrity and total close attempts

Bootstrap checker statically forbids fork, forkpty, dup/dup2/dup3, close/closerange,
exec family, posix_spawn family, subprocess/import escape, and any alias/dynamic
route targeting inherited runtime fds. Bootstrap may close only fds it created
itself under fixed ownership tables; it may not pass inherited root/evidence fds
to worker/Git/descendants.

Runtime wrapper records fstat, F_GETFL, and F_GETFD identities for repository
root/evidence parent immediately before and after bootstrap call; values must be
unchanged and fds open.

After any bootstrap return/exception mapping, loader attempts both closes in
exact order: evidence-parent then repository-root. A first failure remains
primary, but second close is still attempted and retained as secondary. Any
failure selects exit74; exit0 requires both successes. No exception skips the
second attempt.

## Correction 8: exact three-step publication protocol

Fd handling is a state assertion, not a second close attempt. Process-evidence
fd is already closed by successful line-four, fork-failed, or no-reap
finalization and must be observed closed. Every still-open selector, gate,
stdout, receipt, transport, repository-root, evidence-parent, or temporary fd is
closed exactly once by its owning cleanup path; an already closed fd is never
passed to `os.close` again.

Before and after every Git subprocess, `/proc/self/fd` enumeration requires exact
`{0,2,enumerator_fd}` during enumeration and `{0,2}` afterward. Git subprocess
temporary stdin/stdout/stderr pipes are created only for that command, inherited
by no unrelated process, terminally waited, and completely closed before the
post-command enumeration.

### A. Pre-stage snapshot before any Git mutation

After terminal reap, valid line-four/process finalization, evidence reads, and
protocol-fd cleanup, parent performs only read-only Git/index/worktree checks.
It requires:

- child terminally reaped and all process/capture gates satisfied;
- every protocol fd either already closed by finalization or closed exactly once
  by its owner, with final parent fd set `{0,2}`;
- index contains no staged entry for any candidate runtime-evidence path and no
  unexpected staged path;
- each safe worktree evidence path byte/mode equals its once-read retained
  immutable buffer/metadata observation;
- dirty/untracked paths equal exactly the selected admitted evidence paths plus
  at most one authorized fixed unsafe residual basename;
- no G11BM runtime document exists or is staged yet;
- expected Git blob IDs for every selected safe path are precomputed solely from
  retained buffers.

Failure is external `publication_snapshot_stopped`; no staging/commit occurs.

### B. One exact G11BL staging operation

Parent performs exactly one Git index mutation that stages exactly the selected
safe G11BL admitted paths from immutable worktree. Unsafe claim/process/
transport is never staged. G11BM document and every unrelated path are excluded.

Immediately after staging, parent reads index metadata and requires each staged
path/blob/mode to equal the precomputed retained-buffer identity. A missing,
extra, renamed, mode-changed, intent-to-add, conflict-stage, or mismatched blob
stops before commit.

### C. Post-stage snapshot, G11BL commit, then separate G11BM publication

Post-stage snapshot requires:

- staged path set equals exactly one admitted G11BL set with exact blob/mode;
- selected worktree evidence still equals retained buffers/modes and has no
  unstaged difference from the staged identity;
- all other dirty/staged/untracked rules from pre-stage still pass;
- the sole optional unsafe residual remains exact and unstaged;
- every Git subprocess again restores parent fd set to `{0,2}`.

Only then may parent commit G11BL. After exact commit success—or exact lost-
status direct-child/path/blob reuse—the operator authors and freezes complete
G11BM content. It then performs a separate one-path staging operation for only
the G11BM document and a separate commit. G11BM is never staged alongside
G11BL, and its runtime content remains independent of either commit result.

Any pre-stage, staging, post-stage, subprocess-fd, or commit-verification failure
is an external publication stop, not a G11BM runtime variant.

## Correction 9: exact bootstrap identities and corrected topology

Exact ordered `bootstrap_identities` grant keys are:

```text
bootstrap_implementation_commit
bootstrap_implementation_document_blob
bootstrap_source_commit
bootstrap_source_git_blob
bootstrap_source_length
bootstrap_source_sha256
bootstrap_test_commit
bootstrap_test_git_blob
bootstrap_independent_check_commit
bootstrap_independent_check_document_blob
bootstrap_implementation_anchor_commit
bootstrap_implementation_anchor_document_blob
bootstrap_freeze_commit
bootstrap_freeze_document_blob
bootstrap_freeze_check_commit
bootstrap_freeze_check_document_blob
```

Commit/blob are exact lowercase 40-hex, SHA lowercase 64-hex, source length exact
non-bool int 1..1,048,576. Interpreter, runtime-fd attestation/API, environment,
source cap, same-byte loader, namespace, and close contracts from G11BH remain.

Superseding topology:

| phase | direct parent | exact changes |
| --- | --- | --- |
| G11BJ correction | G11BI | this G11BJ record only |
| G11BJA independent correction check | G11BJ | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bja-v4-development-frozen-test-provenance-reaped-publication-capture-comparison-independent-check.md` |
| G11BJB correction anchor | G11BJA | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjb-v4-development-frozen-test-provenance-reaped-publication-capture-comparison-anchor.md` |
| G11BJC bootstrap implementation | G11BJB | `qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_bootstrap.py`, `tests/test_language_mechanics_v4_frozen_test_provenance_bootstrap.py`, and `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjc-v4-development-frozen-test-provenance-bootstrap-owner-implementation.md` |
| G11BJD bootstrap check | G11BJC | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjd-v4-development-frozen-test-provenance-bootstrap-owner-implementation-independent-check.md` |
| G11BJE implementation anchor | G11BJD | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bje-v4-development-frozen-test-provenance-bootstrap-owner-implementation-anchor.md` |
| G11BJF source/test freeze | G11BJE | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjf-v4-development-frozen-test-provenance-bootstrap-owner-source-test-freeze.md`; source/test unchanged |
| G11BJG freeze check | G11BJF | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjg-v4-development-frozen-test-provenance-bootstrap-owner-freeze-independent-check.md`; source/test unchanged |

## Correction 10: replacement G11BM rows and process fields

Replacement root retains G11BH order and exact
`process_evidence_git_blob`, adding/clarifying:

```text
claim_state
claim_durability
unsafe_claim_projection
process_state
process_evidence_durability
unsafe_process_projection
gate_release_status
child_reap_state
process_wait_status
stdout_capture_projection
capture_comparison_source
capture_comparison_attestation
parent_close_errors
unsafe_transport_projection
```

Unsafe-process projection is exact content-free schema/version and booleans
exists/regular-file/allowed-mode/over-cap. Capture comparison attestation is
exact line-four dict or None. Exact rows include:

| condition | evidence result |
| --- | --- |
| unsafe claim/process/transport | corresponding primary mismatch by frozen precedence |
| fork failed exact two lines | `bootstrap_spawn_failed`, with process durability live/postcrash |
| gate not delivered and child reaped | `bootstrap_gate_release_failed`, no child semantic result |
| parent branch close primary failure and child reaped | `bootstrap_parent_close_failed` unless earlier higher-priority evidence owns variant |
| reaped, process line three only/no valid line four | `capture_comparison_unavailable`, semantic success forbidden |
| live valid line four/raw bytes | comparison source `live_raw_comparison` |
| recovered valid line four | comparison source `persisted_exact_comparison` |
| no terminal reap | no committed G11BM; external process state `child_reap_unavailable_publication_stopped` only |

Semantic selection remains entirely pre-commit. Publication snapshot/Git commit/
lost-status is an external gate and cannot change `evidence_variant` or document
content. Lost successful commit is reused only after exact direct-child/path/blob
verification.

## Correction 11: G11BL sets and independent tests

Safe G11BL sets remain safe claim plus every subset of receipt, transport, and
process evidence—eight sets. Receipt/transport are eligible only after terminal
reap. Fork-failed admits claim/process only. Unsafe claim direct G11BM branch,
unsafe process/transport residual rules, path modes, immutable buffers, and lost
Git-status recovery follow the precedence/snapshot above.

Independent invented tests cover:

- every terminal reap/WIFEXITED/WIFSIGNALED/ECHILD/KILL-grace branch and proof no
  child evidence open/read/hash/Git occurs before reap;
- four process lines, every partial boundary, line-four raw comparison versus
  digest-only mutants, live/recovered comparison sources, and 16,384 cap+1;
- exact fork-failed two-line chmod/fsync/parent/close and durability;
- safe/partial/invalid/unsafe process collisions and claim>process>transport
  precedence/residual publication gates;
- 5-second local-filesystem assumption rejection, nonblocking gate states,
  line-two/gate inclusion in outer deadline;
- selector EOF/HUP/error removal, cap+1 discard drain, terminal-no-more-signals,
  kill ESRCH/error races, primary/secondary cleanup;
- both runtime-fd close attempts, forbidden process/fd escape AST/dataflow, and
  before/after fstat/F_GETFL/F_GETFD equality;
- already-closed process-fd state assertions versus exact-once remaining closes,
  pre-stage empty/unexpected-index checks, one exact G11BL stage, retained-buffer
  blob/index verification, post-stage worktree/dirty checks, G11BL commit, then
  separate one-path G11BM stage/commit;
- Git subprocess temporary-pipe lifecycle and exact parent fd `{0,2}` before/
  after every read-only, stage, verify, and commit command;
- exact bootstrap grant keys and every G11BJA-G parent/path/blob/source/test
  mutation;
- all G11BM new fields/rows, no-reap no-commit, publication self-reference
  removal, eight sets, inherited transport/receipt semantics.

Tests prove bounded liveness under stated trust assumptions, no rerun, no hidden
owner, no second complete B, and no eligible access. Production helpers remain
forbidden as expected oracles.

## Privacy, access, rollback, limitations, and next gate

Process/claim/transport/receipt evidence remains bounded and sanitized. No raw
stdout, pid/raw wait status, private fd/device/inode/path, eligible content,
prompt, URL, secret, search evidence, or chat identifier enters Git records.
Comparison line stores only bounded lengths/hashes/booleans and prefix digests.

The 5-second local syscall-return and bounded descendant-runner assumptions are
explicit trust boundaries. If unacceptable, preflight refuses authorization.
This correction does not execute tests or establish eligible provenance.

While uncommitted, rollback is deletion of this one G11BJ document. Its exact
commit is unavailable until authorized commit and is not prewritten. G11BH/G11BI
remain committed failed evidence.

Observed G11BJ documentation accounting:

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
authorized after a G11BJ documentation commit = independent G11BJA correction check only
G11BJ passing decision = not claimed
G11BJB correction anchor = unauthorized pending passing G11BJA
G11BJC bootstrap implementation = unauthorized
G11BK/G11BL/G11BM runtime and eligible fixed access = unauthorized
```

No implementation may publish before terminal reap, upgrade capture digest to
raw equality, omit line-four comparison, leave fork-failed/process collision
states implicit, block gate outside stated trust, enter Git with unfrozen fds/
dirty state, or make G11BM depend on its own future commit.

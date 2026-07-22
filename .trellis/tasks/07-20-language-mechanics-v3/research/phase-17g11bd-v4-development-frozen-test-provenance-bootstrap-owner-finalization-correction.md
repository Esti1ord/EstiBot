# Phase-17G11BD V4 development frozen-test provenance bootstrap-owner finalization correction

## Correction decision and committed interval

Committed G11BB remains failed durable-transport correction evidence and G11BC
remains its fail-closed independent check. G11BD is a new standalone pre-content
correction, not the anchor anticipated before G11BC. It does not claim to have
passed independent review.

```text
G11BB correction commit = 1acfc4f51e68517de8434525696d6d0f071fb508
G11BB document Git blob = f6b6033b1d270f23dd58d10774a0d3ac5325e7ff

G11BC independent-check commit = 0084725a0ef57eb19eb7111e34a96123a5ad57d9
G11BC parent = 1acfc4f51e68517de8434525696d6d0f071fb508
G11BC document Git blob = df9e864931f45b74b1fb67d55783ef2c5452016f
G11BC changed paths = exactly one added G11BC research document
```

```text
G11BC decision = fail closed
G11BD status = draft correction
worker/launcher/bootstrap implementation authority = false
eligible fixed metadata/content authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
bind terminal attestation, envelope, outcome, file mode, process finalization,
and one frozen bootstrap owner into evidence that remains conservatively
interpretable at every crash and wait-status boundary
```

Hypothesis:

```text
a three-line transport prefix/outcome, one external wait owner with total exit
mapping, and a separately frozen bootstrap source/loader identity chain close
the remaining G11BC finalization and ownership gaps
```

This interval is documentation-only. It reads committed G11BC protocol evidence
and does not execute future code/tests or access eligible fixed metadata/content.

## Correction 1: mode is bytes/mode evidence; wait owner attests process completion

Mode 0400 means only that complete-looking bytes and chmod are externally
visible. It never by itself proves the later file fsync, parent fsync, close, or
normal process return. Mode 0600 is always unfinalized.

G11BK's literal parent-operator template uses one exact process model. After
post-commit grant substitution and all non-runtime prechecks, it calls
`os.fork()` exactly once.

Child branch:

1. inherits the already validated private grant through fork memory; the grant
   is never serialized to a pipe, file, argv, environment variable, or stdout;
2. inherits exact fd 1 as the sole public stdout owner, plus the fixed verified
   cwd and sanitized environment required by loader/bootstrap;
3. closes fd 0, fd 2, and every non-stdio descriptor not explicitly opened by
   the child after fork; no claim/receipt/transport descriptor exists before
   fork and no additional IPC descriptor is created;
4. exclusively performs bootstrap-source read/hash/compile/exec, constructs the
   loader attestation, calls bootstrap once, and owns every claim, receipt,
   transport, T6, and cleanup operation;
5. converts an exact ordinary return with `os._exit(exact_code)`; an ordinary
   loader/bootstrap exception or malformed return uses `os._exit(74)`; an
   uncaught signal remains signal wait status rather than an invented code.

Parent branch:

1. stores exact `child_pid` only in private process memory;
2. closes its inherited fd 1 immediately and never writes public stdout;
3. never loads/calls bootstrap and never opens, owns, creates, writes, truncates,
   repairs, or finalizes claim, receipt, or transport evidence;
4. performs exactly one logical blocking `os.waitpid(child_pid, 0)` for that pid.

Kernel EINTR continuation belongs to that one logical wait. The parent never
uses `waitpid(-1, ...)`, waits for another child, issues a second logical wait,
forks again, creates replacement IPC, or reruns the child. Post-wait evidence
reading/G11BL/G11BM preservation is a later trusted-operator phase, not work of
this literal wait-parent branch.

If `os.fork()` fails while claim is absent, exact external variant
`bootstrap_spawn_failed` is recorded with no bootstrap attempt, E/W/P None, and
no claim/receipt/transport claim. If claim already exists, fork failure never
authorizes a new attempt; existing evidence is classified as the prior attempt.
After successful fork, parent crash or irretrievable child status is `lost`; if
claim exists it is unconditionally no-rerun. Even if claim is not yet visible,
a successfully forked child with lost liveness/status is fail-closed pending
external resolution and is never automatically reforked.

The wait owner records only a bounded sanitized status projection, never pid or
raw wait-status integer:

```text
schema = phase-17g11-v2-bootstrap-wait-status-v1
schema_version = 1
attempt_id = exact lowercase 64-hex
status_kind = exited | signaled | lost | unknown
wifexited = exact bool
exit_code = exact non-bool int or None
wifsignaled = exact bool
signal_number = exact positive non-bool int or None
status_lost = exact bool
```

Exact relationships reject contradictory combinations. `WIFEXITED` maps the
exact child exit code; `WIFSIGNALED` maps exact signal number; a wait-owner crash,
irretrievable command status, or ECHILD without a retained status is `lost`;
any other terminal wait representation is `unknown`. Lost/unknown/signal is
never normalized to exit 0. Once the claim exists, every status—including lost
status—means no retry.

Bootstrap exact normal exit-code map is total:

| code | exact meaning |
| ---: | --- |
| 0 | three transport lines finalized, transport close succeeded, and bootstrap returned normally; T6 failure may still be recorded inside line three |
| 70 | launcher local package, terminal attestation, E/B, or grant/loader-attestation validation failed before a trusted durable prefix |
| 71 | transport create, line-one/line-two write, prefix file fsync, or prefix parent fsync failed; T6 forbidden |
| 72 | outcome construction/append/fsync/chmod/mode-fsync/parent-fsync failed |
| 73 | transport close or final return preparation failed after prior work |
| 74 | any other caught internal bootstrap failure |

No other normal exit code is valid. Each failure code is selected once by the
first owning stage; cleanup diagnostics do not rewrite an earlier code. Exit 0
is emitted only after all close/final-return gates have succeeded.

## Correction 2: total wait/mode/G11BM finalization matrix

Let `PREFIX_VALID` mean transport lines one and two are complete, exact, mutually
bound, and independently bound to the real receipt. Only then are E and nested
W/P visible. Otherwise E/W/P are None regardless of mode or wait status.

Exact precedence and variants:

| mode/bytes/wait observation | exact G11BM variant | E/W/P | outcome token/progress |
| --- | --- | --- | --- |
| `os.fork()` failed before claim creation | `bootstrap_spawn_failed` | None | unknown; no bootstrap attempt |
| mode 0400, all three lines valid, receipt bound, `WIFEXITED`, exit 0 | select exact finalized known/unknown T6, stdout missing/mismatch, launcher/worker/pure semantic variant | exact from prefix | exact line three |
| mode 0400, complete valid three lines, wait status lost | `transport_outcome_finalization_status_unknown` | exact if `PREFIX_VALID` | unknown/not attested |
| mode 0400, complete valid three lines, wait status unknown | `transport_outcome_finalization_wait_unknown` | exact if `PREFIX_VALID` | unknown/not attested |
| any 0600 state with valid prefix | `transport_envelope_only_unfinalized` plus exact absent/partial/invalid outcome substate | exact | unknown |
| `WIFEXITED`, exit 0, but mode not 0400 or three-line/final binding invalid | `bootstrap_exit0_transport_unfinalized_or_mismatch` | exact only if `PREFIX_VALID` | unknown |
| `WIFEXITED`, exit 70 | `bootstrap_exit_70_package_or_attestation_failed` | None | unknown |
| `WIFEXITED`, exit 71 | `bootstrap_exit_71_durable_prefix_failed` | exact only if later bytes independently satisfy `PREFIX_VALID`; otherwise None | unknown |
| `WIFEXITED`, exit 72 | `bootstrap_exit_72_outcome_finalization_failed` | exact if `PREFIX_VALID` | unknown |
| `WIFEXITED`, exit 73 | `bootstrap_exit_73_close_or_return_failed` | exact if `PREFIX_VALID` | unknown |
| `WIFEXITED`, exit 74 | `bootstrap_exit_74_internal_failed` | exact if `PREFIX_VALID` | unknown |
| `WIFEXITED`, any other code | `bootstrap_unknown_exit_code` | exact if `PREFIX_VALID` | unknown |
| `WIFSIGNALED` | `bootstrap_signaled` with exact sanitized signal number | exact if `PREFIX_VALID` | unknown |
| status lost, without the exact complete-0400 row above | `bootstrap_wait_status_lost` | exact if `PREFIX_VALID` | unknown |
| status unknown, without the exact complete-0400 row above | `bootstrap_wait_status_unknown` | exact if `PREFIX_VALID` | unknown |

Status failure/loss takes precedence over readable line-three semantics. A
nonzero/signal/lost/unknown row may preserve raw bounded negative line-three
bytes in G11BL, but G11BM does not publish its token/progress as finalized.
Only complete valid three lines, mode 0400, exact receipt binding, and exit 0
attest finalization.

## Correction 3: bootstrap is a frozen independent executable owner

Exact implementation paths:

```text
qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_bootstrap.py
tests/test_language_mechanics_v4_frozen_test_provenance_bootstrap.py
```

Exact public contract:

```python
__all__ = ("run_fixed_provenance_bootstrap",)

run_fixed_provenance_bootstrap(
    grant: dict,
    bootstrap_loader_attestation: dict,
    /,
) -> int
```

The entry is an exact Python function with exact name/module/positional-only
shape. It returns one exact non-bool built-in int from `{0,70,71,72,73,74}`.
Every other public global, alternate entry, subclassed return, exception escape,
or malformed API fails closed to loader exit 74.

The post-commit grant contains an exact ordered `bootstrap_identities` map:

```text
bootstrap_source_commit
bootstrap_source_git_blob
bootstrap_test_commit
bootstrap_test_git_blob
bootstrap_independent_check_commit
bootstrap_implementation_anchor_commit
bootstrap_freeze_commit
bootstrap_freeze_check_commit
```

All values are exact lowercase 40-hex built-in strings. Source/test commits are
the exact commits owning those paths and may be equal only when both paths were
introduced together. Each commit parent/path/blob relationship is independently
verified; freeze and freeze-check require unchanged source/test blobs.

### Trusted fork-child loader without recursive ownership

G11BK's reviewed post-commit command template and exact fork split are the outer
trust root. The parent branch never executes repository bootstrap code; only the
fork child runs this loader. The template is literal reviewed code, not another
repository executable owner, so it
does not recursively require its own source/test lifecycle. After placeholder
substitution it performs exactly one bounded nofollow read of the frozen
bootstrap source, verifies regular type/mode/size, computes SHA-256 and Git blob
identity over the same bytes object, compares grant/freeze-check identities,
compiles the same bytes with the exact public synthetic filename, executes one
fresh restricted namespace, validates exact `__all__`/entry/global/import AST,
and calls the entry once.

The child loader passes an exact bounded attestation with ordered fields:

```text
schema = phase-17g11-v2-bootstrap-loader-attestation-v1
schema_version = 1
attempt_id
bootstrap_source_git_blob
bootstrap_source_sha256
bootstrap_source_length
bootstrap_source_read
bootstrap_source_hash
bootstrap_compile
bootstrap_exec
bootstrap_freeze_check_commit
```

Counts are exact non-bool int 1; digests/commits use exact lowercase hex and all
values equal the grant. Bootstrap validates this attestation before claim or
receipt work. The child loader converts the returned bootstrap code with
`os._exit` to the exact child process exit code and catches any ordinary
malformed return/exception as 74; signals and uncatchable termination remain
wait-status evidence. No loader result/package is sent to parent through IPC.

Bootstrap must complete five separately committed stages before G11BK:

```text
implementation: source + focused test + standalone record
independent implementation check: standalone record
implementation anchor: standalone one-path record
source/test freeze: standalone record, source/test blobs unchanged
freeze independent check: standalone record, source/test blobs unchanged
```

Each stage is the unique direct child of the prior stage and owns only its exact
paths. No later preflight/grant/runtime phase may absorb bootstrap implementation
or tests. Phase tokens for these future component stages are intentionally not
allocated by G11BD.

## Correction 4: three-line durable transport binding

Transport keeps the exact fixed basename and O_EXCL/O_NOFOLLOW 0600 creation
contract from G11BB, but its content is replaced by three lines.

### Line one: terminal attestation

Line one is the exact canonical JSON of the launcher's validated
`phase-17g11-v2-terminal-attestation-v1` dict plus LF, capped at 4,096 bytes
including LF. It binds attempt ID, wrapper length/SHA, terminal code, and exact
all-True T0-T5 completion/finalized fields. Bootstrap stream-encodes from the
validated package without a complete line copy.

### Line two: launcher envelope

Line two is exact B plus LF, capped at 4,194,305 bytes including LF. Bootstrap
has already independently stream-canonicalized E against B and checked line-one
relationships. It writes a memoryview over B plus the fixed LF, without a second
complete B object.

Both lines must complete, then one file fsync and one evidence-parent directory
fsync must succeed before T6. Create/line-one/line-two/fsync/parent failure exits
71 and forbids T6. Mode remains 0600.

### Line three: T6 outcome

After bootstrap-owned T6, line three is the exact canonical bounded outcome from
G11BB plus LF, capped at 4,096 bytes including LF. Outcome append/finalization
order is exact:

```text
complete line-three write
file fsync
fchmod 0400
file fsync for mode
evidence-parent directory fsync
close transport fd
normal bootstrap return / exit 0
```

Failure before close exits 72; close/final-return failure exits 73; internal
failure exits 74. Mode 0400 can become visible before later gates and therefore
requires wait exit 0 as specified above.

New exact total file cap:

```text
4,096 + 4,194,305 + 4,096 = 4,202,497 bytes
operator retain cap = 4,202,498 bytes, rejecting at cap+1
```

The operator uses one O_RDONLY/O_NOFOLLOW open and one logical bounded read,
then validates exactly three line positions. It independently canonicalizes
line-one attestation and line-two E/B, performs one separate bounded receipt
open/read, and proves:

```text
line-one attempt/length/SHA/code == line-two E/B == real receipt terminal event
```

Receipt bytes prove content relationships; line-one all-True fields remain
frozen launcher/bootstrap control-flow attestation. Historical Python object
identity remains only a verified-source/instrumented-test invariant.

Crash visibility is conservative: partial/invalid line one or two gives E/W/P
None; complete valid lines one and two make E/W/P visible; absent/partial/invalid
line three leaves outcome unknown; complete line three still requires exact mode
and wait status.

## Correction 5: G11BL, lost status, unsafe branch, and crash tests

G11BL retains exact admitted sets `{claim}`, `{claim,receipt}`, `{claim,transport}`,
and `{claim,receipt,transport}`. Transport may contain any bounded immutable
three-line crash prefix. Exact Git blob/worktree/mode checks now admit mode 0600
for every incomplete/unfinalized state and mode 0400 for complete-looking bytes
without treating that mode as process success.

Lost Git-command-status recovery still requires exact G11BK parent, unique
direct child, exact admitted paths/blobs/modes, no `--allow-empty`, no repair,
and no second commit. Lost bootstrap wait status is independent from lost Git
commit status: it selects a status-unknown G11BM variant and never authorizes
rerun after claim.

The unsafe over-cap/wrong-contract branch remains exactly G11BB's no-read/no-
stage branch: claim and optional safe receipt may be preserved, the fixed unsafe
transport basename is the sole permitted untracked exception, G11BM records only
content-free booleans, and G11BL never claims to preserve the unsafe file.

Independent invented tests must cover:

- every line-one/line-two partial boundary, shared prefix fsync, parent fsync,
  and proof T6 never starts early;
- every T6 outcome and line-three append/fsync/chmod/mode-fsync/parent/close/
  return crash point, especially mode 0400 before each later gate;
- wait exit 0, each exact 70-74 code, unknown code, every signal family, wait
  error/lost status, and one-logical-wait/no-rerun behavior;
- fork failure before claim, exact one-fork parent/child branching, parent never
  invoking bootstrap, exact child-only evidence ownership, parent fd-1 closure,
  child fd-0/fd-2/extra-fd closure, fixed cwd/environment inheritance, private
  in-memory grant inheritance, `os._exit` mapping, and absence of added IPC or
  grant serialization;
- all matrix rows with E/W/P visibility and line-three suppression;
- bootstrap source/test API, import/global AST, grant identities, loader same-byte
  read/hash/compile/exec, malformed attestation, and five lifecycle stages;
- total cap/cap+1, one transport read, one receipt read, three-line binding, all
  G11BL admitted sets, lost commit status, and unsafe residual exception.

Tests prove no stdout hang, no rerun after claim, no inferred fsync/exit from
mode, no complete B copy, and no eligible access. Production helpers remain
forbidden as expected oracles.

## Immediate topology and endpoint ownership

```text
G11BC fail-closed independent check
  -> G11BD bootstrap-owner finalization correction
  -> G11BE independent bootstrap-owner finalization correction check
  -> G11BF correction anchor, only if G11BE passes
  -> G11BG worker implementation, only after committed G11BF
```

G11BK remains exclusively the preflight-anchor/reviewed-loader-template owner,
G11BL the optional claim/receipt/transport evidence owner, and G11BM the runtime
result/failure/wait-status record owner. Later worker, launcher, and bootstrap
component lifecycle tokens require a separate topology plan; this correction
does not guess them.

## Privacy, access, rollback, limitations, and next gate

Transport contains only sanitized terminal attestation, sanitized launcher
envelope, and sanitized outcome. Wait evidence omits pid/raw status. No private
fd, device, inode, offset, absolute path, eligible content, repository config,
raw stdout, prompt, URL, secret, search evidence, or chat identifier is stored.
Fixed public basenames and source/test paths are protocol identifiers, not
runtime private paths.

This correction does not execute crash/wait/loader tests, establish eligible
literal provenance, or derive syscall durability from bytes/mode. Source/test
evidence owns historical same-object claims.

While uncommitted, rollback is deletion of this one G11BD document. Its exact
commit is unavailable until a later authorized documentation commit and is not
prewritten. G11BB/G11BC remain committed failed evidence.

Observed G11BD documentation accounting:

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
authorized after a G11BD documentation commit = independent G11BE correction check only
G11BD passing decision = not claimed
G11BF correction anchor = unauthorized pending passing G11BE
G11BG worker implementation = unauthorized
bootstrap/launcher implementation and G11BK/G11BL/G11BM runtime work = unauthorized
eligible fixed metadata/content access = unauthorized
```

No implementation may treat 0400 as finalization, invent/loss-normalize wait
success, run T6 before the two-line durable prefix, omit terminal attestation
from transport, execute an unfrozen bootstrap owner, or rerun after claim.

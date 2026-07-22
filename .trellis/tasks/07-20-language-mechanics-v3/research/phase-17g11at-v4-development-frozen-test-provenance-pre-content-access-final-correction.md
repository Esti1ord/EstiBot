# Phase-17G11AT V4 development frozen-test provenance pre-content-access final correction

## Final correction decision

Committed G11AR remains failed correction evidence and committed G11AS remains
its fail-closed check. G11AT removes every remaining dual owner, self-reference,
durability ambiguity, local-config dependency, unbounded execution seam, and
stdout/receipt causality conflict before implementation.

```text
G11AR status = retained failed correction
G11AS status = retained fail-closed check
new eligible fixed metadata/content access in G11AT = 0 / 0
worker/launcher implementation authority = false while G11AT is draft
```

## Goal, hypothesis, and correction interval

Goal:

```text
produce the final implementation-ready pre-content contract for one local,
receipt-first, runtime-source-bound, sandbox-Git extraction attempt
```

Hypothesis:

```text
moving all real-repository opening to the verified launcher, all Git processes
to the worker, and all final-commit materialization to an external operator;
using an intentionally empty claim plus separately durable receipt; running Git
against a controlled temporary bare directory and descriptor-bound real object
store; and separating wrapper-ready from stdout delivery closes G11AS
```

The G11AT interval begins after:

```text
G11AS commit = c64e72fbc7ce661a4d46c77a60ab7dc7e7ad833d
G11AS document Git blob = 953c5eeac856c129d5fd8be3b2efb48a57917d6f
```

This interval reads committed protocol records only. It makes no source/test,
fixed eligible metadata, repository config, object content, owner execution,
pytest, or compile call.

## Correction 1: exact external grant materialization

The future G11BI preflight anchor contains a UTF-8 outer-bootstrap template
with exactly one occurrence of each ASCII placeholder:

```text
ACTUAL_G11BI_COMMIT
ACTUAL_G11BI_DOCUMENT_BLOB
ACTUAL_ATTEMPT_ID
```

It contains no guessed self identity.

After G11BI commit, the trusted operator performs documentation-only Git
checks outside the fixed extraction process:

```text
HEAD = actual G11BI commit
G11BI parent = committed G11BH
G11BI fixed document path = actual G11BI document blob
G11BI diff-tree = exactly one A path at the fixed document
```

The operator computes the attempt ID exactly:

```text
sha256(
  b"phase-17g11-v2-fixed-extraction-attempt-v2\0"
  + actual_G11BI_commit_ascii
  + b"\0"
  + actual_G11BI_document_blob_ascii
  + b"\0"
  + worker_freeze_check_commit_ascii
  + b"\0"
  + launcher_freeze_check_commit_ascii
)
```

It substitutes exact lowercase ASCII values into a fresh byte copy of the
committed template. Substitution rules are exact:

1. committed template bytes must match the G11BI-recorded SHA-256;
2. each placeholder occurs exactly once before replacement and zero after;
3. replacement lengths are 40, 40, and 64 ASCII bytes;
4. no other byte changes;
5. final bootstrap bytes match the independently reconstructed expected bytes;
6. the substituted command is invoked once and is not described as committed.

The external operator is the sole owner of these post-commit Git checks. The
bootstrap, launcher, and worker do not run `diff-tree`, inspect current HEAD,
or claim to prove the operator's authority. The runtime worker verifies the
actual G11BI commit object, parent, and document path/blob from the object store
as a secondary consistency check.

Grant schema is exact `phase-17g11-v2-post-commit-extraction-grant-v2`, version
2, with root key order:

```text
schema
schema_version
protocol_identifier
actual_preflight_anchor_commit
actual_preflight_anchor_document_blob
attempt_id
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

Nested identity maps retain the exact G11AR key orders. `authorized_test_blobs`
and `within_public_cap` key order is evaluator, publisher; values are the two
pre-G11AN fixed blob IDs and exact built-in True. No exact size appears.
Path tokens are fixed basenames without separators.
`initial_target_absence` is exact built-in True and is admitted only after
G11BG/G11BH independently lstat both fixed runtime targets as absent under the
safe parent immediately before G11BI anchoring. Runtime O_EXCL remains the
authoritative concurrency check.

G11AT incorporates the identity orders directly:

```text
pure_owner_identities:
  implementation_commit
  source_git_blob
  test_git_blob
  independent_check_commit
  implementation_anchor_commit
  source_freeze_commit
  frozen_source_git_blob
  freeze_check_commit

worker_identities / launcher_identities:
  implementation_commit
  source_git_blob
  test_git_blob
  implementation_record_git_blob
  independent_check_commit
  independent_check_document_git_blob
  implementation_anchor_commit
  implementation_anchor_document_git_blob
  source_freeze_commit
  source_freeze_document_git_blob
  frozen_source_git_blob
  frozen_test_git_blob
  freeze_check_commit
  freeze_check_document_git_blob

preflight_identities:
  preflight_commit
  preflight_document_git_blob
  independent_check_commit
  independent_check_document_git_blob
  anchor_parent_commit
  anchor_document_path_token
```

The grant is authority only in the one substituted template run by the trusted
operator. A technically identical dict passed to an ordinary function call is
not research authorization.

## Correction 2: total claim/receipt durability state machine

Fixed runtime basenames are:

```text
phase-17g11bj-v4-development-frozen-test-provenance-attempt.claim
phase-17g11bj-v4-development-frozen-test-provenance-extraction-receipt.jsonl
```

The bootstrap opens the fixed research directory descriptor-by-descriptor with
`O_DIRECTORY|O_NOFOLLOW`, rejects unsafe type/owner/mode, and never accepts a
caller path.

Every retained directory must be exact directory type, owned by effective uid,
and not group/other writable (`mode & 0o022 == 0`). The final research directory
device/inode is retained through the process and rechecked before each claim or
receipt operation.

Exact startup order:

```text
S0 process started: local research authorization consumed procedurally
S1 open empty claim O_CREAT|O_EXCL|O_WRONLY|O_NOFOLLOW mode 0600
S2 fsync empty claim
S3 fsync parent directory
S4 open receipt O_CREAT|O_EXCL|O_WRONLY|O_APPEND|O_NOFOLLOW mode 0600
S5 write complete attempt_started event
S6 fsync receipt data
S7 fsync parent directory for new receipt entry
S8 fstat + fcntl(F_GETFL) receipt and form attestation
S9 only now read/verify/execute launcher source
```

No source, Git, or eligible operation occurs before S9.

Claim-open outcomes:

- `EEXIST`: prior local attempt already consumed; no receipt/source/Git work;
- any other error: this one authorized process failed before durable evidence;
  no retry under G11BI; later G11BK may use the G11BI-parent no-file branch;
- success at S1: every later visible or invisible failure remains no-retry.

Receipt state is classified by the durable claim plus exact observable bytes:

```text
claim_only
receipt_absent
receipt_zero_or_partial_start
receipt_complete_start_not_parent_durable
receipt_started
receipt_terminal_not_finalized
receipt_terminal
```

S7 is required before S9, so fixed work can begin only in `receipt_started`.
Power-loss/rollback beyond successful fsync is outside the trusted filesystem
model and is disclosed.

Receipt attestation exact key order:

```text
schema
schema_version
attempt_id
device
inode
initial_mode
status_flags
first_event_length
first_event_sha256
post_start_offset
parent_entry_fsynced
```

The bootstrap obtains `status_flags` with `fcntl(F_GETFL)` and requires
`O_APPEND` present and access mode `O_WRONLY`. `parent_entry_fsynced` is exact
True only after S7. Control schema is
`phase-17g11-v2-receipt-fd-attestation-v1`.

Receipt JSONL schema is
`phase-17g11-v2-fixed-extraction-receipt-v3`, version 3. First event exact key
order:

```text
schema
schema_version
event
protocol_identifier
attempt_id
actual_preflight_anchor_commit
actual_preflight_anchor_document_blob
launcher_source_git_blob
worker_source_git_blob
pure_owner_source_git_blob
claim_visible
evaluator_content_requests
publisher_content_requests
terminal_known
```

It uses event `attempt_started`, claim-visible True, requests 0/0, and
terminal-known False. Terminal event exact key order:

```text
schema
schema_version
event
protocol_identifier
attempt_id
launcher_terminal_code
worker_outer_terminal_code
pure_terminal_code
evaluator_content_requests
evaluator_successful_reads
publisher_content_requests
publisher_successful_reads
wrapper_length
wrapper_sha256
terminal_known
```

It uses event `terminal`, one exact launcher terminal family from Correction 8,
exact state-derived counts/digest, and terminal-known True. Every terminal event
therefore binds a sanitized launcher envelope, including a failure envelope.

The same receipt fd and attestation are passed to the launcher. Git children do
not inherit it.

Terminal finalization order:

```text
T0 append complete wrapper_ready terminal event
T1 fsync receipt data
T2 fchmod receipt 0444
T3 fsync receipt again for mode metadata
T4 close receipt fd
T5 fsync parent directory
T6 attempt stdout delivery of already bound wrapper bytes
```

The durable terminal event never claims stdout success. `wrapper_ready` means
only that exact canonical wrapper bytes and digest existed before T0. Stdout
delivery is later operator evidence owned by G11BK.

Any T0-T5 failure yields `receipt_terminal_not_finalized` or started-only
evidence; no second terminal event, repair, or rerun occurs.

## Correction 3: single owner for every descriptor and Git process

Outer bootstrap solely owns:

- safe research directory, claim, and receipt creation;
- launcher source read/hash/compile/exec;
- call to launcher with grant, receipt fd, and receipt attestation.

It opens no repository descriptor and runs no Git process.

Outer bootstrap import allowlist is exact:

```text
builtins
fcntl
hashlib
json
os
pathlib.Path
sys
```

For launcher source only, the bootstrap opens the fixed
`qq_hermes_bridge` directory and launcher basename component-by-component with
`O_DIRECTORY|O_NOFOLLOW` then `O_RDONLY|O_NOFOLLOW`, verifies a regular file and
the generic 1-byte-to-1-MiB source bound, reads it exactly once, and closes
those temporary source descriptors before launcher entry. They are never
passed onward and are not Git repository descriptors.

Launcher exact API:

```python
run_fixed_provenance_extraction(
    grant: dict,
    receipt_fd: int,
    receipt_attestation: dict,
    /,
) -> dict
```

Verified launcher solely owns:

- opening canonical current-directory root, `.git`, and `.git/objects` with
  `O_PATH|O_DIRECTORY|O_NOFOLLOW`;
- filesystem-only repository policy checks;
- controlled temporary bare Git directory creation;
- pure/worker source read/hash/compile/exec;
- worker call, wrapper canonicalization/digest, receipt terminal append, stdout.

Pure and worker sources are opened from the launcher-owned canonical root fd
component-by-component with nofollow, regular-file, and 1-MiB source checks and
are read exactly once.

Launcher runs no Git subprocess.

Launcher import allowlist is exact:

```text
builtins
errno
fcntl
hashlib
json
os
pathlib.Path
sys
```

Worker solely owns every Git subprocess. Before worker exec, launcher injects
exactly five globals:

```text
_VERIFIED_PURE_OWNER
_VERIFIED_GIT_FDS
_RUNTIME_CODE_ATTESTATION
_FIXED_GRANT
_RECEIPT_ATTESTATION
```

`_VERIFIED_GIT_FDS` is an exact two-item built-in tuple:

```text
(sandbox_git_dir_fd, real_object_dir_fd)
```

Receipt fd is never in this tuple. Worker process `pass_fds` is exactly those
two descriptors.

Worker public API remains one positional-only exact dict. Launcher validates
worker entry symbol and installs globals in its isolated namespace before one
call.

Descriptor ownership/close order is exact:

- bootstrap keeps receipt fd until launcher returns/finalizes it;
- launcher owns root/.git/objects and sandbox fds after open;
- worker borrows only sandbox/object fds and never closes them;
- each Git child inherits only sandbox/object fds;
- launcher closes/removes sandbox, then object/.git/root fds after worker;
- receipt finalization is last persistent operation before stdout.

## Correction 4: explicit G11J/G11K/G11L supersession and schemas

G11AT supersedes the G11J and G11L whole-process clauses, and G11K's acceptance
of those clauses, only where they state or imply that runtime owner source
reads, source hashing, owner compilation/execution, subprocess startup, and
receipt writes must be zero.

It does not supersede:

- eligible test read order/count;
- target test/source import/compile/execute zero;
- pure AST semantics, public schema, metadata, privacy, zero/false maps;
- artifact/fixed-input/selection/final/network/model/runtime zero;
- no retry and retained negative evidence.

Three distinct objects prevent schema conflation:

```text
pure result = frozen phase-17g11-v2-pure-extractor-result-v1
launcher envelope = phase-17g11-v2-runtime-bound-launcher-envelope-v1
G11BK research record = phase-17g11-v2-runtime-bound-extraction-record-v1
```

Launcher envelope exact root key order:

```text
schema
schema_version
status
terminal_code
failed_stage
protocol_identifier
attempt_id
receipt_attestation
runtime_code_attestation
launcher_identities
worker_result
startup_counts
target_zero_counts
false_claims
```

`startup_counts` exact key order:

```text
claim_create
claim_file_fsync
claim_parent_fsync
receipt_create
receipt_start_write
receipt_start_fsync
receipt_parent_fsync
launcher_source_read
launcher_source_hash
launcher_compile
launcher_exec
pure_source_read
pure_source_hash
pure_compile
pure_exec
worker_source_read
worker_source_hash
worker_compile
worker_exec
sandbox_create
sandbox_remove
terminal_append
terminal_fsync
terminal_chmod
terminal_mode_fsync
```

Each value is exact 0/1 derived by monotonic launcher state. Target zero and
false maps retain exact pure-local meaning.

G11BK research record exact root key order:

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
receipt_state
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

`attempt_evidence_commit`, claim/receipt blobs, and launcher envelope are exact
None when unavailable under the admitted no-file/startup branches. G11BK is an
outer runtime evidence record, never the G11L supplement. A pure pass requires
later supplement-accounting correction/check/anchor with no reread.

## Correction 5: sandbox Git without real local configuration

Launcher opens real `.git/objects` only. It rejects real object-store
alternates/http-alternates and a non-directory/symlink object store. It does
not read real `.git/config`, refs, HEAD, worktree files, local includes, or
private config digests.

Launcher creates one deterministic private mode-0700 scratch directory under a
fixed trusted temporary parent using attempt ID and `O_EXCL` semantics. It
creates a minimal bare Git directory with exact config bytes:

```text
[core]
\trepositoryformatversion = 0
\tbare = true
\tfilemode = false
```

It fsyncs sandbox files/directories before worker use. The exact sandbox config
bytes and SHA-256 are public protocol constants, not repository-private data.

The basename is exact `qq-hermes-g11-<attempt_id>` under `/tmp`, opened via a
nofollow directory fd. Preexistence, symlink, wrong owner/mode, short config
write, or fsync failure is terminal before worker Git. After worker return, the
launcher removes only the exact config and empty sandbox directory through the
retained parent/sandbox fds. Cleanup failure is reported in startup counts but
never triggers retry or deletion of claim/receipt.

Worker environment is built from empty and includes:

```text
LANG=C
LC_ALL=C
HOME=/nonexistent
XDG_CONFIG_HOME=/nonexistent
GIT_CONFIG_NOSYSTEM=1
GIT_CONFIG_SYSTEM=/dev/null
GIT_CONFIG_GLOBAL=/dev/null
GIT_CONFIG_COUNT=0
GIT_DIR=/proc/self/fd/<sandbox_git_dir_fd>
GIT_OBJECT_DIRECTORY=/proc/self/fd/<real_object_dir_fd>
GIT_NO_REPLACE_OBJECTS=1
GIT_NO_LAZY_FETCH=1
GIT_OPTIONAL_LOCKS=0
GIT_TERMINAL_PROMPT=0
GIT_PAGER=cat
PAGER=cat
```

There is no worktree, real Git config, include/includeIf, common directory,
refs, alternates, upward discovery, remote, promisor config, SSH, askpass, or
private digest. Full object IDs and commit/tree contents are resolved only from
the descriptor-bound real object directory. Missing/promisor-only objects fail
locally because sandbox config has no remote and lazy fetch is disabled.

Fixed Git commands are limited to:

```text
rev-parse <full-commit>^
rev-parse <full-commit>:<fixed-path>
rev-parse --show-object-format
rev-parse --is-bare-repository
cat-file -t <full-object>
cat-file -s <full-object>
merge-base --is-ancestor <full-commit> <full-commit>
cat-file blob <eligible-role-blob>
```

No HEAD/show-toplevel/git-dir/diff/log/ref/worktree/remote command occurs in the
fixed process.

## Correction 6: closed runner and exact testability

Worker import allowlist is exact:

```text
errno
os
selectors
signal
subprocess
time
```

Exact production runner state machine:

```text
SPAWN -> PUMP -> COMPLETE
             -> ABORT_KILL -> DRAIN -> WAIT -> COMPLETE_FAILURE
```

Rules:

1. `/usr/bin/git`, shell false, stdin DEVNULL, stdout/stderr PIPE, bufsize 0,
   close_fds true, exact sandbox/object pass_fds, start_new_session true;
2. stdout/stderr nonblocking and registered in one selector;
3. each ready read is at most 4096 bytes;
4. retain at most stream cap + 1 bytes;
5. main deadline is 5.000 monotonic seconds from immediately before spawn;
6. timeout, cap overflow, selector/process inconsistency, or descendant-held
   pipe sends one process-group SIGKILL;
7. drain/discard both pipes for at most 0.100 seconds without retaining past
   caps;
8. close selector/pipes and poll/wait at most 0.100 additional seconds;
9. no SIGTERM grace, communicate, retry, fallback, or unbounded wait;
10. EINTR retries the same operation without deadline extension;
11. ESRCH is accepted only after leader exit plus both-pipe EOF, otherwise
    internal failure.

Exact stream caps:

```text
metadata stdout = 8192
metadata stderr = 4096
content stdout = 1,048,576
content stderr = 4096
```

The guarantee is phrased honestly:

```text
code-controlled poll/drain/wait budgets are bounded under the declared
non-hostile-kernel scheduler/syscall assumption; no absolute wall-clock maximum
beyond those budgets is claimed
```

Production spawn is a separate private `_spawn_git` function with an absolute
executable and fixed argument constructor. Tests cannot supply an executable to
it.

The exact production pump is separately private `_pump_started_process`. Linux
integration tests start invented helper processes in the test module, then pass
only the already started `Popen` object and fixed caps to this pump. Thus the
production worker contains no arbitrary-executable spawn seam while the real
selector/kill/drain/wait code is exercised.

Static AST checks require every production `_spawn_git` call to receive only a
fixed command-family token and internally constructed full-hex/fixed-path
values. Transcript tests check Git semantics; real helper tests check OS bounds.

## Correction 7: exhaustive topology with no impossible commit-loss child

Every successful documentation/implementation row is the direct child of the
previous row and owns exactly the listed paths:

| phase | direct parent | exact changes |
| --- | --- | --- |
| G11AT final correction | G11AS | A G11AT doc |
| G11AU correction check | G11AT | A G11AU doc |
| G11AV correction anchor | G11AU | A G11AV doc |
| G11AW worker implementation | G11AV | A worker source, A worker test, A G11AW record |
| G11AX worker check | G11AW | A G11AX doc |
| G11AY worker anchor | G11AX | A G11AY doc |
| G11AZ worker freeze | G11AY | A G11AZ doc, source/test unchanged |
| G11BA worker freeze check | G11AZ | A G11BA doc |
| G11BB launcher implementation | G11BA | A launcher source, A launcher test, A G11BB record |
| G11BC launcher check | G11BB | A G11BC doc |
| G11BD launcher anchor | G11BC | A G11BD doc |
| G11BE launcher freeze | G11BD | A G11BE doc, source/test unchanged |
| G11BF launcher freeze check | G11BE | A G11BF doc |
| G11BG metadata preflight | G11BF | A G11BG doc |
| G11BH preflight check | G11BG | A G11BH doc |
| G11BI preflight anchor | G11BH | A G11BI doc, no self identity |

G11BG/G11BH may perform only the newly authorized metadata checks after both
owner freeze checks: exact historical path/blob lineages, object type, positive
size within the public cap, prior commit/document ancestry, safe runtime-parent
and initial target absence. They do not record exact role sizes or read object
content. G11BI only anchors the passing metadata decision and template.

After the one process, exactly one of these evidence branches applies:

```text
no claim path created:
  G11BK direct parent = G11BI; A G11BK failure doc only

claim created, receipt absent:
  G11BJ direct parent = G11BI; A claim only
  G11BK direct parent = G11BJ; A G11BK failure doc

claim and receipt paths created:
  G11BJ direct parent = G11BI; A claim + A receipt
  G11BK direct parent = G11BJ; A G11BK result/failure doc
```

No `commit-loss` document is promised. Forming G11BJ may be retried as an
evidence-preservation Git operation over the same immutable files; the fixed
process itself may never be rerun. If repository failure permanently prevents
evidence commit, the research is externally blocked rather than inventing an
impossible child.

Exact future research basenames use the phase/role strings above. Runtime files
use the two fixed G11BJ basenames. Worker/launcher source and test paths are the
four exact implementation paths frozen by this correction.

## Correction 8: causally valid terminal/evidence mapping

### Source-byte binding parameters

For launcher, pure owner, and worker source:

```text
git_blob_preimage = b"blob " + ascii_decimal(len(source_bytes)) + b"\0" + source_bytes
git_blob_id = hashlib.sha1(git_blob_preimage, usedforsecurity=False).hexdigest()
compile(source_bytes, synthetic_filename, "exec", flags=0,
        dont_inherit=True, optimize=0)
```

Synthetic filenames are the exact public relative source paths. Fresh namespace
initial key order is:

```text
__name__
__file__
__package__
__loader__
__spec__
__builtins__
```

Values are a fixed private module name, synthetic filename, empty package,
None, None, and exact built-in namespace. Post-exec checks require exact
one-item `__all__`, exact entry name, `type(entry) is type(lambda: None)`, exact
`entry.__name__` and private `entry.__module__`. New worker/launcher standard-
library imports use underscore aliases and admit no other public non-underscore
global. The frozen pure owner is checked against its frozen `__all__`/entry and
retains its already accepted `ast`/`math` globals. Static AST/import allowlists
remain separate.

The same `source_bytes` object used for the hash preimage is passed to compile;
the resulting code object is the only object executed in that namespace.

### Worker total mapping

Worker schema is exact `phase-17g11-v2-git-worker-result-v1`, version 1. Root
key order:

```text
schema
schema_version
status
terminal_code
failed_stage
protocol_identifier
attempt_id
receipt_attestation
runtime_code_attestation
pure_owner_identities
worker_identities
launcher_identities
preflight_identities
authorized_test_blobs
content_counts
pure_result
zero_counts
false_claims
```

Exact worker codes:

```text
G11L_GIT_WORKER_EXECUTION_COMPLETED
G11L_GIT_WORKER_FAILED:runtime_code_identity
G11L_GIT_WORKER_FAILED:authorization
G11L_GIT_WORKER_FAILED:metadata_identity
G11L_GIT_WORKER_FAILED:evaluator_blob_read
G11L_GIT_WORKER_FAILED:publisher_blob_read
G11L_GIT_WORKER_FAILED:pure_owner_exception
G11L_GIT_WORKER_FAILED:pure_owner_contract
G11L_GIT_WORKER_FAILED:internal
```

`content_counts` key order is evaluator requests/successful reads, publisher
requests/successful reads, worktree-test reads, target-source reads, artifact
reads, and fixed-input reads. The final four are exact int zero.

For every exception, request/read counters are derived from monotonic state.
Identity visibility is exact:

- runtime invalid: all receipt/runtime/owner/preflight maps None;
- runtime valid, grant invalid: receipt/runtime maps only;
- grant valid: all identity maps visible;
- pure result visible only after full frozen outer validation.

Exact request/read rows remain 0/0, evaluator 1/0, post-evaluator 1/0 with one
successful read, publisher 1/1 with publisher success 0/1, and pure 1/1 with
both successful.

### Launcher terminal codes and stdout separation

Launcher exact terminal families:

```text
G11L_LAUNCHER_WRAPPER_READY
G11L_LAUNCHER_FAILED:repository_identity
G11L_LAUNCHER_FAILED:sandbox
G11L_LAUNCHER_FAILED:pure_source_identity
G11L_LAUNCHER_FAILED:worker_source_identity
G11L_LAUNCHER_FAILED:source_compile
G11L_LAUNCHER_FAILED:source_execute
G11L_LAUNCHER_FAILED:worker_contract
```

Exact launcher mapping:

| terminal | status | failed_stage | worker_result |
| --- | --- | --- | --- |
| wrapper ready | execution_completed | None | exact validated worker dict |
| repository identity | execution_failed | repository | None |
| sandbox | execution_failed | sandbox | None |
| pure source identity | execution_failed | pure_source | None |
| worker source identity | execution_failed | worker_source | None |
| source compile | execution_failed | source_compile | None |
| source execute | execution_failed | source_execute | None |
| worker contract | execution_failed | worker | None or malformed result excluded |

Each failure envelope uses the exact current monotonic `startup_counts`; later
fields and identity maps are None until their complete validation point. A
worker semantic/execution failure is still launcher wrapper-ready because the
launcher successfully received and durably bound one valid worker result.

An unexpected exception during launcher-envelope construction, canonicalization,
terminal append, or finalization produces no claimed durable launcher terminal;
the receipt remains started/partial and G11BK owns the external failure variant.

`G11L_LAUNCHER_WRAPPER_READY` is written to terminal receipt before stdout and
does not claim delivery. Receipt-terminal append/fsync failure cannot be
represented as a durable terminal code; receipt state remains started or
partial-terminal and G11BK classifies it externally.

Launcher canonicalizes exact envelope bytes, computes length/SHA-256, appends
and finalizes terminal receipt, then writes those same bytes plus LF to stdout.

G11BK evidence variants are exact:

```text
claim_open_failed
claim_only
receipt_start_incomplete
receipt_started_launcher_aborted
receipt_terminal_incomplete
wrapper_ready_launcher_failed
wrapper_ready_stdout_missing
wrapper_ready_stdout_digest_mismatch
wrapper_ready_worker_execution_failed
wrapper_ready_pure_semantic_failed
wrapper_ready_pure_passed
attempt_evidence_mismatch
```

For each variant, G11BK exact parent follows Correction 7; claim/receipt blobs,
launcher envelope, digest, pure terminal, and counts are present only when
available and otherwise exact None. A terminal receipt's wrapper digest must
match the G11BK-copied envelope without eligible reread. Stdout failure changes
only the G11BK evidence variant, never the already durable wrapper-ready code.

## Independent tests and ablation

Tests/checkers must not use production constants, validators, result builders,
Git-blob helpers, receipt encoders, or process helpers as expected oracles.

Required independent suites include:

- grant placeholder occurrence/replacement/digest mutants;
- every S0-S9 and T0-T6 failure point, parent fsync, F_GETFL, fd inheritance;
- sandbox config exact bytes, real config independence, alternates rejection,
  lazy-fetch disabled, missing object local failure;
- production `_spawn_git` fixed-call AST inspection plus real `_pump_started_process`
  dual-pipe/overflow/hang/descendant/kill tests;
- source hash framing, compile arguments, namespace and same-object mutants;
- all worker identity-visibility/count rows and launcher terminal families;
- all three G11BJ/G11BK parent branches and every evidence variant;
- receipt terminal wrapper digest mutation and stdout missing/mismatch cases.

Exact ablation table:

| group removed | independent changed observation |
| --- | --- |
| A post-commit external grant | sibling/self-consistent grant reaches worker metadata |
| B exclusive claim | two concurrent launchers both reach receipt/source work |
| C receipt descriptor binding | reopened/replaced/non-append fd reaches terminal write |
| D same-byte source binding | hashed bytes differ from compiled/executed bytes |
| E sandbox Git isolation | real config/alternate/upward or lazy-fetch surface is reached |
| F bounded runner | dual-pipe helper exceeds retained-byte/deadline budgets |
| G evaluator-first one-read | publisher-first, duplicate, or reopened request appears |
| H wrapper digest binding | mutated/missing stdout is accepted as matching terminal receipt |

One-group checker-owned mutants must change the stated independent observation;
production feature flags are forbidden.

Only future focused commands:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_frozen_test_provenance_git_owner.py
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_frozen_test_provenance_launcher.py
```

## Exact path names

```text
phase-17g11au-v4-development-frozen-test-provenance-pre-content-access-final-correction-independent-check.md
phase-17g11av-v4-development-frozen-test-provenance-pre-content-access-final-correction-anchor.md
phase-17g11aw-v4-development-frozen-test-provenance-git-execution-worker-implementation.md
phase-17g11ax-v4-development-frozen-test-provenance-git-execution-worker-independent-check.md
phase-17g11ay-v4-development-frozen-test-provenance-git-execution-worker-implementation-anchor.md
phase-17g11az-v4-development-frozen-test-provenance-git-execution-worker-source-test-freeze.md
phase-17g11ba-v4-development-frozen-test-provenance-git-execution-worker-freeze-independent-check.md
phase-17g11bb-v4-development-frozen-test-provenance-trusted-launcher-implementation.md
phase-17g11bc-v4-development-frozen-test-provenance-trusted-launcher-independent-check.md
phase-17g11bd-v4-development-frozen-test-provenance-trusted-launcher-implementation-anchor.md
phase-17g11be-v4-development-frozen-test-provenance-trusted-launcher-source-test-freeze.md
phase-17g11bf-v4-development-frozen-test-provenance-trusted-launcher-freeze-independent-check.md
phase-17g11bg-v4-development-frozen-test-provenance-fixed-extraction-preflight.md
phase-17g11bh-v4-development-frozen-test-provenance-fixed-extraction-preflight-independent-check.md
phase-17g11bi-v4-development-frozen-test-provenance-fixed-extraction-preflight-anchor.md
phase-17g11bk-v4-development-frozen-test-provenance-runtime-bound-result-or-failure.md
```

Implementation paths remain:

```text
qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_git_owner.py
tests/test_language_mechanics_v4_frozen_test_provenance_git_owner.py
qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_launcher.py
tests/test_language_mechanics_v4_frozen_test_provenance_launcher.py
```

## Access, privacy, rollback, and next gate

G11AT interval accounting:

```text
new eligible fixed metadata/content queries = 0 / 0
worktree frozen-test reads = 0
source/test reads = 0 / 0
owner/launcher execution = 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
selection/final operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test modifications = 0 / 0
```

The earlier exact-size metadata exposure remains permanent nonzero history but
is not repeated or used. Future grants/receipts/evidence contain no exact role
size, config/private digest, raw content, stdout/stderr, source text, AST,
private path, identifier, prompt, URL, secret, search evidence, or model output.

Before commit, rollback is deletion of G11AT only. Any G11AU finding requires a
new correction rather than implementation guesswork.

```text
authorized after G11AT commit = independent G11AU final-correction check only
G11AV anchor = unauthorized pending passing G11AU
G11AW/G11BB implementation = unauthorized
fixed metadata/content/bootstrap/claim/receipt = unauthorized
old G11 success, protocol redraft, selection/final, and G12 = unauthorized
```

G11AT does not prewrite its own commit/blob. No source/test phase may begin
until a separately committed passing check and anchor accept this exact
correction.

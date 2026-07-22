# Phase-17G11AR V4 development frozen-test provenance pre-content-access correction

## Correction decision

Committed G11AP remains a failed recovery design and committed G11AQ remains
its independent fail-closed check. G11AR corrects all eight G11AQ findings
before any recovered worker, launcher, fixed metadata query, receipt, or
eligible content access is authorized.

```text
G11AP status = retained failed recovery design
G11AQ status = retained fail-closed evidence
new fixed metadata/content access in G11AR = 0 / 0
worker/launcher implementation authority = false while G11AR is draft
```

The useful G11AP directions are retained: the public one-mebibyte cap, no use
of disclosed exact sizes, per-call versus research-level one-shot separation,
and hash/execute binding over identical owner source bytes.

## Goal, correction hypothesis, and interval

Goal:

```text
freeze one non-circular, crash-representable, runtime-code-bound, Git-isolated,
resource-bounded, independently testable route from the accepted pure-owner
freeze to one receipt-first fixed extraction attempt
```

Hypothesis:

```text
an external post-commit operator grant, separate empty attempt sentinel and
fallible receipt, exact launcher/worker interfaces, explicit G11L accounting
supersession, descriptor-bound repository, total selector runner, exhaustive
phase table, independent mutation oracles, and receipt-to-wrapper digest can
close the G11AQ findings without observing eligible metadata/content
```

The G11AR accounting interval begins after committed G11AQ:

```text
G11AQ commit = b87369416fc96d41d410e6a23309b4eae034cec5
G11AQ document Git blob = 325cb6a641049cac619167a7fb0451c611872d44
```

Earlier same-turn AGENTS.md, task PRD, and frozen pure public-schema reads are
retained in G11AQ and are not falsely included in a G11AR-only zero claim.

## Finding 1 correction: non-circular final grant

The future preflight anchor document never contains or predicts its own commit
or document blob.

G11BG freezes:

- every prior committed identity;
- the exact outer-bootstrap source template;
- two literal placeholders named `ACTUAL_G11BG_COMMIT` and
  `ACTUAL_G11BG_DOCUMENT_BLOB`;
- the exact substitution/validation algorithm;
- the fixed claim/receipt basenames and expected command shape.

After G11BG is actually committed, a trusted operator obtains the two real
lowercase full-hex values from Git metadata and substitutes them into a fresh
in-memory copy of the committed template. The substituted command is external
post-commit grant material, not claimed to exist inside G11BG.

The trusted operator must verify before launch:

```text
current HEAD = actual G11BG commit
actual G11BG parent = committed G11BF
G11BG fixed document path resolves to actual supplied document blob
G11BG changed path = exactly one A record at the fixed anchor path
```

The bootstrap repeats HEAD, parent, and document path/blob checks before fixed
metadata. The operator is the explicit final trust root; an arbitrary caller's
self-consistent dict is not authority.

The attempt ID is materialized after G11BG as:

```text
sha256(
  b"phase-17g11-v2-fixed-extraction-attempt-v1\0"
  + actual_G11BG_commit_ascii
  + b"\0"
  + actual_G11BG_document_blob_ascii
  + b"\0"
  + worker_freeze_check_commit_ascii
  + b"\0"
  + launcher_freeze_check_commit_ascii
)
```

No self identity appears in an authored document. The actual post-commit grant
values are first made durable by the attempt claim/receipt and later by G11BH.

### External grant schema

The substituted external grant is an exact built-in dict with root key order:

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
repository_attestation
authorized_test_blobs
within_public_cap
claim_path_token
receipt_path_token
```

Control schema is `phase-17g11-v2-post-commit-extraction-grant-v1`, version 1.
All identity maps have exact frozen key order and lowercase full-hex built-in
strings. `preflight_identities` contains only already existing G11BE/G11BF
commit/document values; the two actual G11BG values live only in the external
root fields.

`pure_owner_identities` exact key order:

```text
implementation_commit
source_git_blob
test_git_blob
independent_check_commit
implementation_anchor_commit
source_freeze_commit
frozen_source_git_blob
freeze_check_commit
```

`worker_identities` and `launcher_identities` exact key order:

```text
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
```

`preflight_identities` exact key order:

```text
preflight_commit
preflight_document_git_blob
independent_check_commit
independent_check_document_git_blob
anchor_parent_commit
anchor_document_path_token
```

`repository_attestation` exact key order:

```text
config_sha256
object_format
bare_repository
git_dir_is_local_directory
common_dir_absent
shallow_absent
grafts_absent
replace_refs_absent
alternates_absent
http_alternates_absent
promisor_or_partial_clone_absent
```

The digest is lowercase 64-hex, object format exact `sha1`, bare exact False,
and every remaining predicate exact built-in True. `authorized_test_blobs`
contains only the two pre-G11AN fixed blob IDs. `within_public_cap` contains
evaluator/publisher exact True and no size integer. Path tokens must equal the
two fixed basenames and contain no separator.

The bootstrap, launcher, and worker require recursive exact built-in equality
with this one grant object. Unvalidated values are never projected into output.

## Finding 2 correction: claim versus receipt durability

Two fixed runtime paths are distinct:

```text
phase-17g11bh-v4-development-frozen-test-provenance-attempt.claim
phase-17g11bh-v4-development-frozen-test-provenance-extraction-receipt.jsonl
```

### Exclusive attempt claim

The outer bootstrap opens the claim with directory-relative
`O_CREAT|O_EXCL|O_WRONLY|O_NOFOLLOW`, mode 0600. The claim is intentionally an
empty regular file. Path existence, not claim content, means:

```text
local fixed attempt token consumed under the trusted non-rollback filesystem model
```

The bootstrap fsyncs the empty file and containing directory. If open succeeds
but any later operation fails, no retry is authorized even when power-loss
durability cannot be proved. Any later visible claim, including zero-byte or
startup-incomplete state, blocks another cooperating launch.

The protocol does not call every visible claim a valid receipt. It records one
of:

```text
claim_absent
claim_visible_startup_incomplete
claim_durable_receipt_absent_or_invalid
claim_durable_receipt_started
claim_durable_receipt_terminal
```

Only the first state is eligible before the one authorized launch. All other
states are terminal local no-retry evidence.

### Receipt creation and descriptor ownership

After claim file and parent fsync succeed, the outer bootstrap opens the
separate receipt with the same safe parent and
`O_CREAT|O_EXCL|O_WRONLY|O_APPEND|O_NOFOLLOW`, mode 0600.

It writes one canonical `attempt_started` event through a complete-write loop,
fsyncs the receipt, and creates this immutable attestation from `fstat` plus
the exact first-event bytes:

```text
schema
schema_version
attempt_id
receipt_device
receipt_inode
receipt_mode
receipt_fd
first_event_length
first_event_sha256
post_start_offset
```

The first event exact key order is:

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

Control schema is `phase-17g11-v2-fixed-extraction-receipt-v2`, version 2,
event `attempt_started`, exact `claim_visible=True`, requests 0/0, and exact
`terminal_known=False`.

The open receipt descriptor, attestation, repository descriptors, and fixed
grant are passed positionally to the verified launcher entry point. The
launcher requires exact `fstat` device/inode/mode, exact current offset, append
flag, regular-file type, and first-event digest agreement. It never reopens,
truncates, renames, replaces, deletes, or seeks before the retained offset.

Git subprocesses inherit only repository descriptors. The receipt descriptor
is explicitly absent from `pass_fds`.

On terminal append, the launcher uses the same descriptor, complete-write
loop, fsync, `fchmod(0444)`, close, and parent-directory fsync. Any failure is
recorded as far as safely possible and never permits retry.

The terminal event exact key order is:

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

It uses event `terminal` and exact `terminal_known=True`. Codes/counts/digest
are content-free and derived only from validated launcher/worker state.

Partial/missing receipt bytes are valid startup-incomplete failure evidence
when the claim exists. They are never parsed as a valid receipt or repaired.

## Finding 3 correction: exact bootstrap, launcher, and worker interfaces

Ownership is exact:

| operation | sole owner |
| --- | --- |
| claim/receipt safe-parent open and attempt-started write | outer bootstrap |
| launcher source read/hash/compile/exec | outer bootstrap |
| repository/git descriptors and repo-policy checks | verified launcher |
| pure/worker source read/hash/compile/exec | verified launcher |
| worker Git metadata/content subprocesses | verified worker |
| pure-owner call | verified worker |
| wrapper canonicalization/digest and terminal receipt append | verified launcher |
| sanitized stdout write | verified launcher |

Outer bootstrap entry is the fixed `/usr/bin/python3 -I -S -B -c` template in
G11BG. Its standard-library allowlist is exact:

```text
hashlib
json
os
pathlib.Path
sys
```

The launcher exports exactly:

```python
run_fixed_provenance_extraction(
    grant: dict,
    repository_root_fd: int,
    git_dir_fd: int,
    receipt_fd: int,
    receipt_attestation: dict,
    /,
) -> dict
```

The launcher source itself is already verified/executed by the bootstrap. It
validates every positional built-in type and descriptor via `fstat` before
reading pure/worker source.

The worker exports exactly:

```python
extract_frozen_test_provenance_from_git(authorization: dict, /) -> dict
```

Before executing verified worker bytes, the launcher injects exactly five
private globals:

```text
_VERIFIED_PURE_OWNER
_VERIFIED_REPOSITORY_FDS
_RUNTIME_CODE_ATTESTATION
_FIXED_GRANT
_RECEIPT_ATTESTATION
```

The worker rejects entry unless all five exact controls validate. The receipt
attestation must equal the launcher's already validated positional attestation.
An ordinary import/direct call can return only a content-free runtime-code or
authorization failure and cannot claim attempt consumption.

## Finding 4 correction: G11J/K/L and outer accounting

The frozen pure owner and its returned zero map remain byte-contract unchanged.
Those values describe operations performed by the pure AST transformer over
the two caller-supplied target byte strings:

```text
target source/worktree reads = 0
target imports = 0
target compile/exec/pytest = 0
artifact/fixed-input/selection/final/network/model/runtime = 0
```

G11AR explicitly supersedes only the G11L interpretation that the wider
process can start verified owner code while also reporting whole-process source
read/hash/compile/exec zero. Runtime-code startup and receipt operations are
reported in a separate outer evidence schema and are never projected into the
frozen pure zero map.

G11BI is therefore:

```text
phase-17g11-v2-runtime-bound-extraction-evidence-v1
```

It is not the exact G11L supplement. It retains the pure result unchanged and
adds truthful bootstrap/launcher/worker/receipt counts. A successful pure
result authorizes only a later standalone supplement-accounting correction,
independent check, and anchor. No old G11 success is inferred.

Outer nonzero runtime counts are exact:

```text
claim create/file fsync/parent fsync = 1 / 1 / 1 when started
receipt create/start write/start fsync = 1 / 1 / 1 when reached
launcher source read/hash/compile/exec = 1 / 1 / 1 / 1 when reached
pure source read/hash/compile/exec = 1 / 1 / 1 / 1 when reached
worker source read/hash/compile/exec = 1 / 1 / 1 / 1 when reached
terminal receipt append/fsync = 0 or 1 / 0 or 1
```

No outer record relabels these values zero.

## Finding 5 correction: closed Git repository and environment

The verified launcher, before worker execution, opens the canonical repository
root and its `.git` directory using `O_PATH|O_DIRECTORY|O_NOFOLLOW`. A `.git`
file, linked worktree, separate common directory, symlink, or non-directory is
unsupported and fails closed.

It rejects existence of these exact repository controls:

```text
.git/commondir
.git/shallow
.git/info/grafts
.git/refs/replace
.git/objects/info/alternates
.git/objects/info/http-alternates
```

It reads `.git/config` once before fixed metadata, computes a SHA-256 digest,
and requires equality with the later G11BG external grant. The preflight may
read the config only to validate a local SHA-1, non-promisor, non-partial-clone,
non-worktree repository and bind its digest; no config bytes, URLs, or private
values enter research records.

The launcher verifies:

```text
git rev-parse --show-object-format = sha1
git rev-parse --is-bare-repository = false
git rev-parse --git-dir resolves to /proc/self/fd/<git-dir-fd>
git rev-parse --show-toplevel resolves to /proc/self/fd/<root-fd>
```

Worker Git environment is built from an empty map:

```text
LANG=C
LC_ALL=C
HOME=/nonexistent
XDG_CONFIG_HOME=/nonexistent
GIT_CONFIG_NOSYSTEM=1
GIT_CONFIG_SYSTEM=/dev/null
GIT_CONFIG_GLOBAL=/dev/null
GIT_CONFIG_COUNT=0
GIT_DIR=/proc/self/fd/<git-dir-fd>
GIT_WORK_TREE=/proc/self/fd/<root-fd>
GIT_CEILING_DIRECTORIES=/proc/self/fd/<root-fd>
GIT_NO_REPLACE_OBJECTS=1
GIT_NO_LAZY_FETCH=1
GIT_OPTIONAL_LOCKS=0
GIT_TERMINAL_PROMPT=0
GIT_PAGER=cat
PAGER=cat
```

Both descriptors are the only worker `pass_fds`. No cwd/upward discovery,
alternate object environment, SSH/askpass, namespace, index, common-dir,
object-directory, replace, pager, protocol, or Python environment is inherited.

Executable prefix and runtime command families are exact:

```text
/usr/bin/git --no-pager --no-replace-objects

rev-parse HEAD
rev-parse <full-commit>^
rev-parse <full-commit>:<fixed-path>
rev-parse --show-object-format
rev-parse --is-bare-repository
rev-parse --git-dir
rev-parse --show-toplevel
cat-file -t <full-object>
cat-file -s <full-object>
merge-base --is-ancestor <full-commit> <full-commit>
cat-file blob <eligible-role-blob>
```

No branch, tag, abbreviation, range, glob, log, directory enumeration, batch
reader, worktree open, remote, fetch, helper, or caller-derived argument exists.

Local config is bound by digest and admitted only after the preflight's safe-
repository predicate. `GIT_NO_LAZY_FETCH=1` makes missing/promisor objects fail
without network. The worker imports no network library and its fixed Git forms
cannot name a remote.

## Finding 6 correction: total bounded process runner

The worker may import exactly:

```text
errno
os
selectors
signal
subprocess
time
```

The private runner state machine is exact:

```text
SPAWN -> PUMP -> COMPLETE
             -> ABORT_KILL -> DRAIN -> WAIT -> COMPLETE_FAILURE
```

Rules:

1. spawn `/usr/bin/git` with `shell=False`, `stdin=DEVNULL`, two pipes,
   `bufsize=0`, `close_fds=True`, exact repository `pass_fds`, and
   `start_new_session=True`;
2. make both pipes nonblocking and register them with one selector;
3. read at most 4096 bytes per ready event into separate buffers;
4. retain at most stdout_limit+1 and stderr_limit+1 bytes;
5. main monotonic deadline is 5.000 seconds from immediately before spawn;
6. on timeout, overflow, selector error, malformed process state, or unexpected
   descendant-held pipe, send `SIGKILL` to the stored process group once;
7. drain/discard both pipes for at most 0.100 seconds and never retain beyond
   the caps;
8. close selector/pipes, then poll/wait for at most another 0.100 seconds;
9. a failed kill, unreaped leader, or still-live group is terminal `internal`;
10. no grace SIGTERM, retry, second process, or unbounded communicate/wait.

`ESRCH` from group kill is accepted only when the stored leader has already
exited and both pipes reached EOF; in every other state it is `internal`.
`EINTR` retries only the same bounded selector/read/wait operation without
extending either deadline.

Exact caps:

```text
metadata stdout/stderr = 8192 / 4096 bytes
content stdout/stderr = 1,048,576 / 4096 bytes
maximum post-deadline runner time = 0.200 seconds plus fixed syscall overhead
maximum retained output = selected stdout cap + 1 and stderr cap + 1
```

Production call sites statically permit only the fixed Git executable/argument
families. A test-only private runner entry may launch exact invented helper
programs for OS integration tests.

Required Linux integration tests independently create helpers that:

- fill stdout and stderr simultaneously;
- cross each cap by one byte;
- hang before output and after partial output;
- fork a descendant retaining one or both pipes;
- exit at both sides of the main deadline;
- ignore ordinary termination but die on process-group SIGKILL;
- make kill/wait/selector operations fail through hostile seams.

The oracle records maximum retained bytes, elapsed bound, process-group signal,
pipe closure, and reaping. Transcript tests alone are insufficient.

## Finding 7 correction: exhaustive phase/ownership table

Every row is a required direct child of the previous row and has exactly the
listed changed paths/status. `A` means one newly added path; `M` is forbidden.

| phase | direct parent | exact changed paths |
| --- | --- | --- |
| G11AR correction | G11AQ | A G11AR document |
| G11AS correction check | G11AR | A G11AS document |
| G11AT correction anchor | G11AS | A G11AT document |
| G11AU worker implementation | G11AT | A worker source, A worker focused test, A G11AU record |
| G11AV worker check | G11AU | A G11AV document |
| G11AW worker anchor | G11AV | A G11AW document |
| G11AX worker freeze | G11AW | A G11AX document; source/test blobs unchanged |
| G11AY worker freeze check | G11AX | A G11AY document |
| G11AZ launcher implementation | G11AY | A launcher source, A launcher focused test, A G11AZ record |
| G11BA launcher check | G11AZ | A G11BA document |
| G11BB launcher anchor | G11BA | A G11BB document |
| G11BC launcher freeze | G11BB | A G11BC document; source/test blobs unchanged |
| G11BD launcher freeze check | G11BC | A G11BD document |
| G11BE fixed metadata preflight | G11BD | A G11BE document |
| G11BF preflight check | G11BE | A G11BF document |
| G11BG preflight anchor | G11BF | A G11BG document; no self identity |
| G11BH fixed attempt evidence | G11BG | A empty claim; plus A receipt JSONL iff the process created that path; no synthesized missing receipt |
| G11BI result or failure | G11BH | A G11BI document |

Exact research basenames follow the phase and role names above. Worker/launcher
source/test paths remain those frozen by G11AP. Runtime claim/receipt basenames
are the two paths frozen in this correction.

Exact future basenames are:

```text
phase-17g11as-v4-development-frozen-test-provenance-pre-content-access-correction-independent-check.md
phase-17g11at-v4-development-frozen-test-provenance-pre-content-access-correction-anchor.md
phase-17g11au-v4-development-frozen-test-provenance-git-execution-worker-implementation.md
phase-17g11av-v4-development-frozen-test-provenance-git-execution-worker-independent-check.md
phase-17g11aw-v4-development-frozen-test-provenance-git-execution-worker-implementation-anchor.md
phase-17g11ax-v4-development-frozen-test-provenance-git-execution-worker-source-test-freeze.md
phase-17g11ay-v4-development-frozen-test-provenance-git-execution-worker-freeze-independent-check.md
phase-17g11az-v4-development-frozen-test-provenance-trusted-launcher-implementation.md
phase-17g11ba-v4-development-frozen-test-provenance-trusted-launcher-independent-check.md
phase-17g11bb-v4-development-frozen-test-provenance-trusted-launcher-implementation-anchor.md
phase-17g11bc-v4-development-frozen-test-provenance-trusted-launcher-source-test-freeze.md
phase-17g11bd-v4-development-frozen-test-provenance-trusted-launcher-freeze-independent-check.md
phase-17g11be-v4-development-frozen-test-provenance-fixed-extraction-preflight.md
phase-17g11bf-v4-development-frozen-test-provenance-fixed-extraction-preflight-independent-check.md
phase-17g11bg-v4-development-frozen-test-provenance-fixed-extraction-preflight-anchor.md
phase-17g11bi-v4-development-frozen-test-provenance-runtime-bound-result-or-failure.md
```

Exact implementation paths are:

```text
qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_git_owner.py
tests/test_language_mechanics_v4_frozen_test_provenance_git_owner.py
qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_launcher.py
tests/test_language_mechanics_v4_frozen_test_provenance_launcher.py
```

G11BH is formed only after process termination and never includes G11BI. Its
changed-path set is one of two preregistered mutually exclusive outcomes:

```text
startup-before-receipt = A claim only
receipt-path-created = A claim + A receipt
```

The operator never creates a missing receipt to satisfy the second form. If
the observed claim/receipt cannot be safely staged exactly, create no commit
mutation or rerun; G11BI later records commit-loss under the trusted operator
model.

## Independent implementation, test, and ablation oracles

Production constants, schema validators, result builders, Git blob helpers,
receipt encoders, and process-runner helpers are forbidden as expected-value
oracles in focused tests and independent checks.

Tests/checkers own separate literals and implementations for:

- Git blob framing and SHA-1;
- source SHA-256 and wrapper SHA-256;
- authorization, receipt, wrapper, and pure outer schemas;
- compact JSONL bytes and field order;
- expected Git command transcript;
- request/read/identity-visibility state table;
- process elapsed/retained-byte limits.

Feature ablations and independent observations:

| group removed | independent changed observation |
| --- | --- |
| A post-commit external grant | sibling/self-consistent grant reaches metadata |
| B exclusive claim | two concurrent launchers both reach startup |
| C receipt descriptor binding | replaced/reopened receipt accepts terminal append |
| D same-byte source binding | hashed bytes differ from executed bytes |
| E repository isolation | lazy-fetch/alternate/upward-discovery helper is reached |
| F bounded runner | dual-pipe helper exceeds byte/time bound or deadlocks |
| G evaluator-first one-read | publisher/duplicate request appears in transcript |
| H wrapper digest binding | mutated stdout still matches terminal receipt |

Ablations are implemented as checker-owned mutants or hostile seams in the
test module, never as production feature flags. Each accepted baseline and one-
group mutant must produce different independent observations.

The only future focused commands are:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_frozen_test_provenance_git_owner.py
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_frozen_test_provenance_launcher.py
```

The worker command owns the real Linux helper-process runner tests as well as
transcript semantics. No broad pytest, other project test, eligible object
command, coverage, publisher/evaluator executable, or fixed bootstrap may run
in implementation/check.

## Finding 8 correction: total execution and durable evidence mapping

### Worker state projection

Worker result schema is exact
`phase-17g11-v2-git-worker-result-v1`, version 1. Root key order:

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

`status` is `execution_completed` or `execution_failed`. Exact worker codes:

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

A valid pure semantic failure and valid pure pass both use outer worker
`execution_completed`, code `G11L_GIT_WORKER_EXECUTION_COMPLETED`, and
`failed_stage=None`; the retained pure terminal decides provenance outcome.

Worker state is stored only in exact built-in counters/validation flags:

```text
runtime_valid
authorization_valid
metadata_valid
evaluator_requests
evaluator_successful_reads
publisher_requests
publisher_successful_reads
pure_result_valid
```

The sanitizer derives counts from this state for every exit; it never accepts
caller-supplied counts. Identity projection is exact:

- before runtime validation: receipt/runtime/worker/launcher/preflight maps
  are `None`;
- after runtime but before authorization validation: receipt/runtime maps only;
- after authorization validation: all validated identity/grant maps appear;
- pure result is `None` until its full frozen outer contract validates.

`content_counts` exact key order is:

```text
evaluator_requests
evaluator_successful_reads
publisher_requests
publisher_successful_reads
worktree_test_reads
target_source_reads
artifact_reads
fixed_input_reads
```

The last four are always exact int zero. Worker `zero_counts` exact target keys
are `target_source_imports`, `target_compile_calls`, `target_execute_calls`,
`pytest_calls`, `selection_final_operations`, `network_calls`, `model_calls`,
`runtime_calls`, and `QQ_calls`, all exact int zero. `false_claims` retains exact
built-in False for source/artifact/runtime provenance, old G11 success, and G12
authorization.

Worker terminal families are total:

| terminal point | requests | successful reads | pure result |
| --- | --- | --- | --- |
| runtime/authorization/metadata | 0 / 0 | 0 / 0 | `None` |
| evaluator request failure | 1 / 0 | 0 / 0 | `None` |
| after evaluator success, before publisher request | 1 / 0 | 1 / 0 | `None` |
| publisher request failure | 1 / 1 | 1 / 0 | `None` |
| after publisher success, pure exception/malformed | 1 / 1 | 1 / 1 | `None` |
| valid pure semantic failure or pass | 1 / 1 | 1 / 1 | retained dict |

Any unexpected exception uses the exact current state row, not an ambiguous
"counts reached before throw" phrase.

A valid pure semantic failure is outer `execution_completed`; execution means
the two reads and pure call completed, not that provenance passed.

### Launcher evidence envelope

The verified launcher wraps the worker result in exact schema:

```text
phase-17g11-v2-runtime-bound-extraction-evidence-v1
```

Exact launcher-envelope root key order:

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
zero_counts
false_claims
```

The launcher uses `execution_completed` only when one valid worker result was
obtained, regardless of the inner pure semantic pass/failure. Source-binding,
worker-load, worker-call, canonicalization, receipt-append, or stdout failure
uses exact content-free `execution_failed` launcher codes owned by the launcher
specification and tested independently. No launcher envelope contains its own
digest; the terminal receipt stores the digest externally.

It canonicalizes compact UTF-8 JSON with fixed key order and no bytes/subclass,
computes SHA-256 and exact length, then appends a terminal receipt event that
contains:

```text
attempt_id
launcher_terminal_code
worker_outer_terminal_code
pure_terminal_code
evaluator_requests
evaluator_successful_reads
publisher_requests
publisher_successful_reads
wrapper_length
wrapper_sha256
```

Only after terminal event fsync does it write the exact same wrapper bytes plus
one LF to stdout. The receipt therefore durably commits to the stdout evidence.

If launcher source/pure source/worker source validation fails before a wrapper
exists, the receipt is absent/partial/started-only and G11BI is a startup-
incomplete failure. If terminal receipt exists but stdout is lost, G11BI is a
stdout-loss failure carrying the committed digest only. No rerun occurs.

After process exit, trusted operator stages only claim and receipt, verifies
their inode/type/mode/bytes against retained descriptor observations, and forms
G11BH. G11BI then binds G11BH commit/blob identities and either:

- reproduces the sanitized wrapper whose digest matches terminal receipt; or
- creates one content-free startup/worker/stdout/commit/evidence-mismatch
  failure record.

G11BI performs no eligible metadata/content reread. The one-way durable binding
is receipt -> wrapper digest. A hostile post-fsync operator mutation is outside
the trusted-operator threat model and is disclosed rather than falsely solved.

## Corrected access and privacy accounting

The G11AR interval used committed research documents and Git commit/document
identities only. It performed no source/test read, owner execution, fixed
eligible metadata query, or content read.

```text
new eligible blob type/size/path/ancestry queries = 0
new eligible/superseded content reads = 0
worktree frozen-test reads = 0
source/test reads in G11AR interval = 0 / 0
owner/launcher execution = 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
selection/final operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test modifications = 0 / 0
```

The earlier eligible exact-size exposure remains nonzero retained history. No
exact role size is repeated or used by this correction.

All future wrapper/receipt records exclude source bytes, fixed content, raw Git
stdout/stderr, config bytes, paths beyond fixed public basenames, private
identifiers, prompts, URLs, secrets, search evidence, and model output.

## Verification and next authority

G11AS must independently verify every correction above, including the exact
phase table, no self-reference, claim/receipt crash states, five worker globals,
G11L accounting supersession, Git lazy-fetch/repository closure, runner OS
integration oracle, independent ablations, and receipt-wrapper digest.

```text
authorized after G11AR commit = independent G11AS correction check only
G11AT correction anchor = unauthorized pending passing G11AS
G11AU/G11AZ implementation = unauthorized pending G11AT and ordered gates
fixed metadata/content = unauthorized
claim/receipt/bootstrap = unauthorized
```

Before commit, rollback is deletion of G11AR only. Any check ambiguity requires
a separate correction; it cannot be guessed in implementation. G11AR does not
prewrite its own future commit/blob and does not authorize protocol redraft,
artifact access, selection/final, old G11 success, or G12.

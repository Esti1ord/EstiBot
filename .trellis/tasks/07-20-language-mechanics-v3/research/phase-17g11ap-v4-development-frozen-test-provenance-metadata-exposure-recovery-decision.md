# Phase-17G11AP V4 development frozen-test provenance metadata-exposure recovery decision

## Recovery decision

Committed G11AN is retained as a failed execution-owner decision. Committed
G11AO proves that G11AN used unauthorized eligible-blob metadata and left five
implementation/security boundaries unresolved. G11AP establishes a new
pre-content-access recovery route; it does not reinterpret, erase, or reuse the
observed exact sizes as an oracle.

```text
G11AN decision status = retained failed evidence
G11AO independent decision = fail closed
eligible exact-size exposure = retained study limitation
new eligible metadata/content queries in G11AP = 0 / 0
execution-owner implementation authority = false while G11AP is draft
```

The exact sizes disclosed in G11AN/G11AO are not repeated here, are not copied
into future owner constants or invented fixtures, and are excluded from every
pre-preflight pass/fail condition.

## Goal, recovery hypothesis, and scope

Goal:

```text
recover an independently preregistered Git execution-owner design after a
metadata-only exposure, while keeping eligible contents unread, binding the
actual runtime owner code to frozen source bytes, and making every remaining
guarantee mechanically implementable
```

Recovery hypothesis:

```text
the lane remains recoverable because content bytes were never requested; a
metadata-independent public size cap, externally trusted verified-byte
bootstrap, per-invocation owner contract, bounded Git command set, explicit
future-preflight trust root, and total wrapper mapping can prevent the exposed
sizes from influencing the extraction oracle
```

G11AP changes only the execution-control research protocol. It does not change
the frozen pure owner, AST/literal semantics, five groups, language-mechanics
variables, candidates, treatments, schedules, thresholds, seeds, statistics,
gates, artifacts, selection/final state, prompts, or runtime behavior.

## Committed failure and reliable boundary

```text
last clean pure-owner freeze check =
  f23c1ae1aa5f39aa9639edda2ee01e81f835c709

failed G11AN decision commit =
  8cf466fe947b18e379dfd8ab741f116bf6b55f46
failed G11AN document Git blob =
  c1c97e4b1cf4ba01ee411920b62deeec7ccc8af4

G11AO failure-check commit =
  e47a36a960a71ea6979b372a003f531da5ace144
G11AO document Git blob =
  4da183bb1a3f96bb31d98cc78dade88b430840cb
```

The G11AM-to-G11AN-to-G11AO commit chain remains immutable evidence. Recovery
starts after G11AO and may not amend those records or restore a zero-metadata-
exposure claim.

The frozen pure-owner identities remain exactly those bound by G11AM. Its
source/test files and blobs are not modified or re-frozen by this recovery.

## Exposure containment rule

The replacement owner uses one public, metadata-independent object-content
limit:

```text
maximum admitted test blob size = 1,048,576 bytes
minimum admitted test blob size = 1 byte
```

The one-mebibyte limit is a round power-of-two source-object safety budget. It
is not the disclosed evaluator/publisher size, a rounded version of either
size, or a fixture-specific threshold.

Before both recovered worker/launcher freeze checks and the later fixed metadata
preflight are committed:

- owner constants contain only the fixed eligible blob IDs and the generic
  1-byte-to-1-MiB interval;
- invented tests vary sizes independently across 0, 1, several interior
  values, 1 MiB, and 1 MiB + 1;
- no invented success fixture uses either disclosed exact size;
- no fixed `cat-file -t`, `cat-file -s`, path resolution, ancestry, or content
  command is run.

Only the future metadata preflight may transiently obtain exact role sizes. It
records and grants only exact `within_public_cap=True`, never the integers.
The frozen worker independently queries each runtime size, verifies the generic
interval, and requires the subsequent content length to equal that in-memory
runtime value. Exact sizes are not printed, committed, or returned.

## Revised ownership topology and filenames

The failed G11AN future labels are non-normative and are not reused as their
failed roles. The recovered topology is:

```text
G11AP metadata-exposure recovery decision
-> G11AQ independent recovery-decision check
-> G11AR recovery-decision anchor
-> G11AS execution-worker implementation + invented focused test
-> G11AT independent execution-worker check
-> G11AU execution-worker implementation anchor
-> G11AV execution-worker source/test freeze
-> G11AW independent execution-worker freeze check
-> G11AX trusted launcher/receipt implementation + invented tests
-> G11AY independent launcher/receipt check
-> G11AZ launcher/receipt implementation anchor
-> G11BA launcher/receipt source/test freeze
-> G11BB independent launcher/receipt freeze check
-> G11BC metadata-only fixed-test extraction preflight
-> G11BD independent preflight check
-> G11BE preflight anchor and exact bootstrap grant
-> one fresh bootstrap process creating G11BF durable receipt first
-> G11BG one sanitized supplement or terminal failure record
```

Exact future research paths are fixed by replacing the phase token and role in
the current task's `research/` directory. The new source/test paths remain:

```text
qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_git_owner.py
tests/test_language_mechanics_v4_frozen_test_provenance_git_owner.py
qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_launcher.py
tests/test_language_mechanics_v4_frozen_test_provenance_launcher.py
```

Exact research basenames are:

```text
phase-17g11aq-v4-development-frozen-test-provenance-metadata-exposure-recovery-independent-check.md
phase-17g11ar-v4-development-frozen-test-provenance-metadata-exposure-recovery-anchor.md
phase-17g11as-v4-development-frozen-test-provenance-git-execution-worker-implementation.md
phase-17g11at-v4-development-frozen-test-provenance-git-execution-worker-independent-check.md
phase-17g11au-v4-development-frozen-test-provenance-git-execution-worker-implementation-anchor.md
phase-17g11av-v4-development-frozen-test-provenance-git-execution-worker-source-test-freeze.md
phase-17g11aw-v4-development-frozen-test-provenance-git-execution-worker-freeze-independent-check.md
phase-17g11ax-v4-development-frozen-test-provenance-trusted-launcher-receipt-implementation.md
phase-17g11ay-v4-development-frozen-test-provenance-trusted-launcher-receipt-independent-check.md
phase-17g11az-v4-development-frozen-test-provenance-trusted-launcher-receipt-implementation-anchor.md
phase-17g11ba-v4-development-frozen-test-provenance-trusted-launcher-receipt-source-test-freeze.md
phase-17g11bb-v4-development-frozen-test-provenance-trusted-launcher-receipt-freeze-independent-check.md
phase-17g11bc-v4-development-frozen-test-provenance-fixed-test-extraction-preflight.md
phase-17g11bd-v4-development-frozen-test-provenance-fixed-test-extraction-preflight-independent-check.md
phase-17g11be-v4-development-frozen-test-provenance-fixed-test-extraction-preflight-anchor.md
phase-17g11bf-v4-development-frozen-test-provenance-extraction-receipt.jsonl
phase-17g11bg-v4-development-frozen-test-provenance-extraction-result-or-failure.md
```

No phase may collapse implementation/check/anchor/freeze/preflight boundaries
or rename a role after eligible metadata or content is observed.

## External trust root and exactly-once meaning

G11AO correctly found that an ordinary Python function cannot enforce a
permanent cross-process one-shot authorization. Recovery separates two claims:

```text
execution-owner guarantee = no retry, reopen, or duplicate request within one call
research authorization = exactly one fresh bootstrap process after G11BE
```

The second claim is owned by the separately frozen trusted launcher and its
durable receipt-first claim. The worker contains no false module-global or
persistent-consumption claim.

The G11BE literal bootstrap atomically creates the fixed G11BF JSONL receipt
with `O_CREAT|O_EXCL` before it reads or executes launcher/owner code. It writes
and fsyncs one canonical `attempt_started` event, fsyncs the containing
directory, and refuses to spawn/execute anything if the target already exists.
Concurrent or later launches therefore fail before fixed metadata/content.

The overall attempt is permanently consumed when that durable receipt is
created. The launcher appends and fsyncs at most one content-free terminal
event. Timeout, crash, source-binding failure, metadata failure, short read,
pure-owner failure, or missing terminal event never permits receipt deletion,
replacement, truncation, or a second process under the same G11BE anchor.

The worker still records evaluator/publisher request consumption inside the
single attempt. A stronger distributed claim across hostile filesystems,
hostile kernels, or operators who deliberately remove evidence is out of
scope.

## Verified launcher and verified-byte worker bootstrap

The future G11BE anchor freezes one literal outer bootstrap. The literal
bootstrap is the final external trust root and does only:

1. create and durably fsync the G11BF receipt-first `attempt_started` event;
2. read the frozen launcher source once;
3. compute its Git blob identity over the exact in-memory bytes;
4. compare with the G11BA/G11BB frozen launcher source blob;
5. compile and execute those same verified launcher bytes once in an isolated
   namespace with the fixed G11BE grant;
6. never import the project package or mutable worktree module.

The interpreter form is exact `/usr/bin/python3 -I -S -B -c <literal>` with a
minimal fixed environment including `PYTHONDONTWRITEBYTECODE=1`,
`PYTHONNOUSERSITE=1`, `PYTHONHASHSEED=0`, and no inherited `PYTHONPATH`, startup,
inspect, warning, or import-hook variable. G11BD verifies the interpreter path,
version policy, literal bytes, environment, working directory, and receipt
target before G11BE anchors them.

The verified launcher then:

1. opens the canonical repository directory using Linux
   `O_PATH|O_DIRECTORY|O_NOFOLLOW` and retains the descriptor for the attempt;
2. reads the frozen pure-owner and execution-worker source paths once each;
3. Git-hashes each exact in-memory byte string and compares with G11AM and
   G11AV/G11AW frozen blobs;
4. compiles and executes those same verified bytes once in fresh isolated
   namespaces, without package `__init__`, `.pyc`, import hooks, or project
   module lookup;
5. injects the verified pure callable, repository descriptor, runtime-code
   attestation, and fixed grant into the worker namespace;
6. invokes the worker public function once;
7. appends/fsyncs one terminal receipt event and emits only the sanitized
   wrapper result.

The same source bytes are hashed and executed. The launcher and worker are
separate frozen capability owners; the launcher alone owns source reads,
hashing, compilation, execution, receipt creation, and terminal append. The
worker owns only bounded Git metadata/content subprocesses and pure delegation.

The launcher source import allowlist is exact:

```text
hashlib
json
os
pathlib.Path
sys
```

It may use the built-in `compile` and `exec` only on owner source bytes whose
Git blob hashes have just matched the fixed grant. It may not compile or
execute evaluator/publisher test bytes or any other project source.

Explicit fixed-attempt accounting is:

```text
receipt exclusive-create/fsync/parent-fsync = 1 / 1 / 1
launcher source read/hash/compile/exec = 1 / 1 / 1 / 1
pure source read/hash/compile/exec = 1 / 1 / 1 / 1
worker source read/hash/compile/exec = 1 / 1 / 1 / 1
target evaluator/publisher source imports = 0 / 0
target test compile/exec calls = 0 / 0
terminal receipt appends = 0 or 1
```

G11L's zero claims remain exact for target evaluator, publisher, fixture,
study, artifact, and frozen test execution. Runtime owner startup is reported
separately and is never mislabeled zero.

The threat model trusts the exact committed G11BE bootstrap, `/usr/bin/python3`,
the standard library, OS process/file primitives, and a non-hostile kernel. It
does not claim resistance to memory injection, kernel compromise, filesystem
rollback after fsync, or an operator who runs a different command.

## Durable G11BF receipt contract

The outer bootstrap creates exactly one mode-0600 regular file at the fixed
G11BF basename using directory-relative `openat` with `O_CREAT|O_EXCL|O_WRONLY|
O_NOFOLLOW`. Parent components are opened descriptor-by-descriptor with no
symlink following. It writes UTF-8 JSONL with exactly two possible events.

`attempt_started` exact key order:

```text
schema
schema_version
event
protocol_identifier
attempt_id
preflight_anchor_commit
launcher_source_git_blob
worker_source_git_blob
pure_owner_source_git_blob
initial_target_absence
evaluator_content_requests
publisher_content_requests
terminal_known
```

Exact values include schema
`phase-17g11-v2-fixed-extraction-receipt-v1`, version 1, event
`attempt_started`, exact G11BE-bound identities, exact `True` initial absence,
0/0 requests, and exact `False` terminal-known.

The optional terminal event exact key order is:

```text
schema
schema_version
event
protocol_identifier
attempt_id
outer_terminal_code
pure_terminal_code
evaluator_content_requests
publisher_content_requests
terminal_known
```

It uses event `terminal`, exact request counts, exact `True` terminal-known,
and content-free terminal codes only. `pure_terminal_code` is exact `None`
unless a valid sanitized pure result returned.

Each event uses exact compact ASCII-compatible JSON separators, no key sort,
one trailing LF, exact built-in scalar types, and no subclasses. The launcher
uses a complete-write loop, file fsync after each event, and parent-directory
fsync after creation. It never truncates or rewrites.

After the process, G11BF is committed alone as durable attempt evidence. G11BG
is a later standalone research document binding the receipt commit/blob and
the one sanitized stdout wrapper retained in memory. Loss of that in-memory
wrapper before G11BG produces a content-free terminal failure record; it never
permits rerun.

## Recovered public API and private bootstrap bindings

The execution owner still exports exactly:

```python
extract_frozen_test_provenance_from_git(authorization: dict, /) -> dict
```

It accepts no path, command, executable, environment, reader, callback,
function, output target, timeout, retry flag, revision, blob, range, or
directory.

Before the verified worker source is executed, the launcher injects exactly
four
private globals:

```text
_VERIFIED_PURE_OWNER = exact callable from verified pure-owner bytes
_VERIFIED_REPOSITORY_FD = exact open canonical repository directory descriptor
_RUNTIME_CODE_ATTESTATION = exact built-in dict
_FIXED_GRANT = exact G11BE built-in authorization dict
```

The execution owner rejects entry unless all three have exact built-in types
and exact expected control values. Ordinary package import therefore cannot
accidentally become an authorized fixed execution path. Invented tests may
install these globals only through a named private test helper.

`_RUNTIME_CODE_ATTESTATION` exact key order:

```text
schema
schema_version
pure_owner_source_git_blob
execution_owner_source_git_blob
launcher_source_git_blob
launcher_source_reads
pure_owner_source_reads
execution_owner_source_reads
launcher_compile_calls
pure_owner_compile_calls
execution_owner_compile_calls
launcher_exec_calls
pure_owner_exec_calls
execution_owner_exec_calls
```

Control schema is
`phase-17g11-v2-runtime-code-attestation-v2`; version is exact int 2; counts
are exact built-in int 1; blob values must match frozen authorization values.
The repository descriptor must be an exact open directory descriptor retained
by the launcher and never accepted from the public argument.

## Authorization schema and non-circular trust

G11AN's hash-only caller map is replaced by an authorization map that is
trusted only when supplied literally by the verified G11BE bootstrap. Internal
self-consistency alone is never described as authority.

Root key order:

```text
schema
schema_version
protocol_identifier
execution_owner_identities
launcher_identities
preflight_identities
authorized_object_metadata
attempt_identity
```

Exact controls remain built-in, subclass-rejecting, and order-sensitive.
`execution_owner_identities` retains the detailed implementation/check/anchor/
freeze document and source/test identities needed for metadata replay.
`launcher_identities` binds G11AX/G11AY/G11AZ/G11BA/G11BB implementation,
check, anchor, freeze, source/test, and document blobs. `preflight_identities`
binds G11BC/G11BD/G11BE commit and document blobs.

`authorized_object_metadata` exact key order:

```text
evaluator
publisher
```

Each role value exact key order:

```text
blob
object_type
within_public_cap
```

`blob` must equal the role's pre-G11AN fixed eligible blob constant;
`object_type` must be exact `blob`; `within_public_cap` must be exact built-in
`True`. No exact role size occurs in the grant, owner source, wrapper, receipt,
or invented success fixture. The worker independently obtains runtime size and
requires exact built-in decimal parsing plus 1..1,048,576.

`attempt_identity` exact key order is:

```text
attempt_id
receipt_path_token
preflight_anchor_commit
```

The values are frozen by G11BE. `attempt_id` is one exact lowercase 64-hex
domain-separated digest over prior committed identities. `receipt_path_token`
is the exact fixed basename for G11BF, not an arbitrary path. The public
argument cannot replace the launcher's fixed grant because it must equal
`_FIXED_GRANT` byte-for-byte under exact built-in recursive comparison.

Non-circular authority is rooted as follows:

1. G11AR exists before G11AS and is the required direct parent of G11AS.
2. G11AS/G11AT/G11AU/G11AV/G11AW form the exact reviewed worker implementation
   and freeze chain with fixed paths and blob continuity.
3. G11AX is the direct child of G11AW; G11AX/G11AY/G11AZ/G11BA/G11BB form the
   exact launcher implementation and freeze chain.
4. G11BC/G11BD/G11BE form an exact add-only preflight chain descending from
   both owner freeze checks.
5. G11BE contains the literal grant, receipt token, and exact bootstrap command.
6. The trusted operator runs that exact committed command once at exact
   `HEAD=G11BE`.
7. The bootstrap verifies the launcher; the launcher verifies/executes the
   pure and worker source blobs named by the grant.
8. The worker replays bounded Git metadata and accepts only that
   already externally trusted literal map.

The owner does not claim that an arbitrary caller-created, self-consistent map
is authorized. Public-call technical possibility and research authority are
explicitly distinct.

## Exact Git subprocess and repository policy

The execution owner may import only:

```text
os
selectors
signal
subprocess
time
```

Repository descriptor and pure owner are injected verified bindings, so it
needs no path discovery or project import. The executable is exact
`/usr/bin/git`. The recovered worker is Linux-only; absence of `/proc/self/fd`,
required descriptor flags, selectors, or process-group signals fails before
content.

Every subprocess uses:

```text
shell = false
stdin = DEVNULL
stdout/stderr = PIPE/PIPE
bufsize = 0
close_fds = true
pass_fds = exact repository descriptor only
start_new_session = true
timeout = monotonic 5-second deadline
cwd = /proc/self/fd/<verified repository fd>
```

Exact environment map, with no inherited entries:

```text
LANG = C
LC_ALL = C
HOME = /nonexistent
XDG_CONFIG_HOME = /nonexistent
GIT_CONFIG_NOSYSTEM = 1
GIT_CONFIG_GLOBAL = /dev/null
GIT_CONFIG_COUNT = 0
GIT_OPTIONAL_LOCKS = 0
GIT_NO_REPLACE_OBJECTS = 1
GIT_PAGER = cat
GIT_TERMINAL_PROMPT = 0
PAGER = cat
```

The executable prefix is always:

```text
/usr/bin/git --no-pager --no-replace-objects -c core.hooksPath=/dev/null
```

No `GIT_DIR`, `GIT_WORK_TREE`, namespace, alternates, replace-ref, config,
pager, SSH, askpass, protocol, or object-directory variable is inherited.

Runtime commands are reduced to bounded-output forms:

```text
rev-parse HEAD
rev-parse <full-commit>^
rev-parse <full-commit>:<fixed-path>
cat-file -t <full-object>
cat-file -s <full-object>
merge-base --is-ancestor <full-commit> <full-commit>
cat-file blob <eligible-role-blob>
```

One-path/add-only/diff-tree ownership is verified in G11AQ/G11AT/G11AW,
G11AY/G11BB, and the metadata-only G11BD preflight check; it is not repeated by
the fixed worker.
Removing runtime `diff-tree` eliminates the unbounded path-list output found by
G11AO.

The private runner uses nonblocking stdout/stderr descriptors and one selector.
It reads fixed-size chunks from both pipes until process exit or deadline,
stores at most limit+1 bytes per stream, and kills the process group on timeout
or overflow. It then performs a bounded drain and wait. Sequential pipe reads
and `capture_output=True` after-the-fact buffering are forbidden.

Exact limits:

```text
metadata stdout = 8192 bytes
metadata stderr = 4096 bytes
content stdout = 1,048,576 bytes
content stderr = 4096 bytes
read chunk = 4096 bytes
```

Metadata parsers apply stricter command-specific framing after the runner
bound. Content stdout must equal the bounded size returned by the immediately
prior `cat-file -s` query and remain within the public cap. Stderr content is
never exposed.

Timeout, missing executable, signal, nonzero exit, malformed ASCII, wrong
newline/token count, wrong type/size, or over-limit stdout is terminal. No
retry or fallback command exists inside the invocation.

## Recovered per-invocation state machine

```text
0 verify injected runtime bindings and fresh counters
1 validate exact authorization type/schema/order/controls
2 verify HEAD equals supplied G11BE preflight-anchor commit
3 replay fixed G11J/K/L and frozen pure-owner metadata identities
4 verify G11AR direct parent of G11AS and worker chain/blob continuity
5 verify launcher G11AX..G11BB chain and source/test continuity
6 verify G11BC/G11BD/G11BE direct preflight chain and both freeze ancestries
7 verify fixed historical evaluator/publisher path-to-blob lineages
8 verify role object type and runtime size is within the generic cap
9 mark evaluator request and read evaluator blob once
10 mark publisher request and read publisher blob once
11 call injected verified pure owner once with frozen metadata attestation
12 validate frozen pure-result outer contract
13 build and sanitize wrapper; release byte references; return once
```

No content command occurs before Stage 9. Stage 9 failure prevents publisher;
Stage 10 failure prevents delegation. There is no loop, recursion, reopen,
second content command, correction, resume, or fallback in one call.

## Total wrapper terminal mapping

The recovered wrapper root schema remains distinct from the pure result. Exact
identity maps are included only after their containing authorization section is
fully validated; otherwise they are exact `None`.

| condition | status | failed_stage | terminal_code | pure_result | evaluator/publisher requests |
| --- | --- | --- | --- | --- | --- |
| runtime binding invalid | execution_failed | runtime_code | `G11L_GIT_EXECUTION_FAILED:runtime_code_identity` | `None` | 0 / 0 |
| authorization/grant invalid | execution_failed | authorization | `G11L_GIT_EXECUTION_FAILED:authorization` | `None` | 0 / 0 |
| metadata mismatch/error | execution_failed | metadata | `G11L_GIT_EXECUTION_FAILED:metadata_identity` | `None` | 0 / 0 |
| evaluator request/read fails | execution_failed | evaluator_blob_read | `G11L_GIT_EXECUTION_FAILED:evaluator_blob_read` | `None` | 1 / 0 |
| publisher request/read fails | execution_failed | publisher_blob_read | `G11L_GIT_EXECUTION_FAILED:publisher_blob_read` | `None` | 1 / 1 |
| pure callable raises | execution_failed | pure_owner | `G11L_GIT_EXECUTION_FAILED:pure_owner_exception` | `None` | 1 / 1 |
| pure result malformed | execution_failed | pure_owner | `G11L_GIT_EXECUTION_FAILED:pure_owner_contract` | `None` | 1 / 1 |
| valid pure semantic failure | execution_completed | `None` | `G11L_GIT_EXECUTION_COMPLETED` | retained sanitized dict | 1 / 1 |
| valid pure success | execution_completed | `None` | `G11L_GIT_EXECUTION_COMPLETED` | retained sanitized dict | 1 / 1 |
| unexpected wrapper exception | execution_failed | internal | `G11L_GIT_EXECUTION_FAILED:internal` | `None` | counts reached before throw |

For a valid pure result, outer validation requires exact built-in dict/root key
order, exact schema/version/protocol/metadata/group order, exact group key
order, exact zero/false keys and values, exact admitted status/terminal/failure
relationship, and no subclass. It does not recompute AST or group semantics.

Wrapper exact root key order:

```text
schema
schema_version
status
terminal_code
failed_stage
protocol_identifier
attempt_consumed
attempt_identity
receipt_attestation
runtime_code_attestation
pure_owner_identities
execution_owner_identities
launcher_identities
preflight_identities
authorized_object_metadata
content_request_counts
pure_result
zero_counts
false_claims
```

Exact wrapper controls are:

```text
schema = phase-17g11-v2-git-execution-result-v2
schema_version = exact built-in int 2
status = execution_completed | execution_failed
attempt_consumed = exact True only after verified G11BF receipt attestation;
                   otherwise exact False
```

`receipt_attestation` is exact `None` until the launcher supplies the validated
G11BF attempt-started identity. A worker result produced by an ordinary direct
call can only be an authorization/runtime failure and cannot claim receipt or
global consumption.

`content_request_counts` distinguishes attempted authority from successful
bytes and has exact key order:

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

The first four are 0/1 according to the table. The final four remain zero.

Wrapper `zero_counts` records target operations only:

```text
target_source_imports
target_compile_calls
target_execute_calls
pytest_calls
selection_final_operations
network_calls
model_calls
runtime_calls
QQ_calls
```

Every value is exact zero. Runtime owner source reads/hashes/compile/exec counts
are nonzero only in `runtime_code_attestation` and cannot be mislabeled zero.

`false_claims` remains exact:

```text
source_provenance_extracted = false
artifact_provenance_extracted = false
runtime_provenance_extracted = false
old_g11_success = false
g12_authorized = false
```

No raw bytes, stdout, stderr, command, source text, AST, exception text,
environment, repository-private absolute path, chat/private identifier, prompt,
URL, secret, search evidence, or model output enters the wrapper.

## Invented-only implementation and ablation matrix

Both implementation/check stacks use no real fixed metadata/content query.
Worker tests install invented verified bindings and a transcript Git runner.
Launcher tests use only temporary invented directories, invented source bytes,
and invented receipt targets.

Feature groups for ablation:

```text
A runtime verified-binding gate
B authorization exactness and external-trust marker
C fixed prior/future metadata replay
D generic size bound plus runtime Git size check
E evaluator-before-publisher one-read state machine
F verified pure-owner one-call delegation
G total wrapper validation and privacy projection
H durable receipt-first launcher and verified-byte source loading
```

Required ablations remove one group at a time and prove the corresponding
hostile case becomes detectable by the oracle; the accepted implementation
must enable A-G in the worker and H in the launcher.

Required boundaries include:

- generic sizes 0, 1, several invented interior values, 1 MiB, 1 MiB + 1;
- no test at either exposed fixed exact size;
- runtime binding missing/wrong/subclass/count/blob cases;
- G11AR-to-G11AS parent mismatch and every future document/source/test blob
  mismatch;
- clean direct-chain versus sibling/self-consistent untrusted chain;
- exact environment/argv/cwd/shell/stdin/stderr/timeout assertions;
- metadata stdout 8192/8193, stderr 4096/4097, and content runtime-size
  minus-one/equal/plus-one boundaries;
- evaluator failure prevents publisher; publisher failure prevents delegation;
- duplicate/reversed/read-again attempts and pure-owner zero/two-call attempts;
- every terminal row in the total mapping, including identity-map `None`
  timing, counter timing, subclass rejection, and raw-sentinel privacy.

Launcher hostile tests additionally cover:

- receipt target absent versus pre-existing file, symlink, directory, wrong
  parent, unsafe mode, concurrent O_EXCL contender, short write, fsync/file-
  fsync/parent-fsync failure, and crash after attempt-started;
- exact one attempt-started event, at most one terminal event, no truncate,
  replace, delete, retry, or second worker invocation;
- launcher/pure/worker source short/long/wrong Git blob, read twice, hash wrong,
  compile exception, exec exception, namespace contamination, package import,
  `.pyc` use, and executing bytes other than the bytes hashed;
- repository descriptor wrong type, symlink, closed/reused descriptor,
  `/proc/self/fd` absence, and public path injection;
- outer bootstrap command/grant/receipt token mismatch and any HEAD other than
  G11BE, all before worker fixed metadata/content.

At least one positive test uses the real frozen public pure-owner function with
locally authored invented bytes, loaded in the ordinary test process only. No
real eligible object command or worktree frozen-test read is permitted.

The only future focused commands, run in their separate implementation/check
phases, are:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_frozen_test_provenance_git_owner.py
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_frozen_test_provenance_launcher.py
```

## Recovery checks and authority sequence

G11AQ must independently challenge:

- whether the generic cap/test matrix remains independent of exposed sizes;
- whether the receipt-first bootstrap and launcher actually execute the hashed
  launcher/pure/worker bytes and make rerun impossible after O_EXCL success;
- the honesty and sufficiency of the external trust/threat model;
- per-call versus global one-shot wording;
- exact support imports, selector/process-group I/O, environment, argv,
  descriptor-root, and bounded-output reasoning;
- authorization trust root, direct-parent/add-only topology, and wrapper table;
- exact G11BF event schema, write/fsync order, concurrency, crash, and terminal
  append behavior;
- compatibility with frozen pure-owner API and G11J/K/L without modifying it.

Only a passing committed G11AQ permits one standalone G11AR recovery anchor.
Only committed G11AR may authorize fresh G11AS worker source/test creation.
Launcher implementation remains later and additionally depends on committed
G11AW worker freeze acceptance.

## Privacy, access accounting, rollback, and limitations

G11AP reads committed research and Git identities only. It performs no new
eligible fixed-object metadata or content query.

```text
new eligible blob type/size/path/ancestry queries = 0
new eligible/superseded blob content reads = 0
worktree frozen-test reads = 0
pure/worker/launcher execution = 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
selection/final operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test changes = 0 / 0
```

The earlier exact-size metadata exposure is nonzero retained history. This
recovery can contain its influence but cannot prove it never occurred.

Before commit, rollback is deletion of G11AP only while retaining G11AN/G11AO.
Any G11AQ ambiguity requires a new correction document; do not guess during
implementation. Any later implementation/check/freeze failure receives a
standalone record and returns to the latest committed no-content-read boundary.

This recovery does not authorize fixed metadata/content, a bootstrap process,
supplement, protocol redraft, artifact access, selection/final, old G11
success, or G12.

## Next gate

```text
authorized after G11AP commit = independent G11AQ recovery-decision check only
G11AR anchor = unauthorized pending passing G11AQ
G11AS execution-worker implementation = unauthorized pending G11AR
G11AX launcher/receipt implementation = unauthorized pending worker freeze
new fixed metadata/content access = unauthorized
fixed bootstrap process = unauthorized
```

G11AP does not prewrite its own future commit/blob. The independent check must
bind the actual committed decision identity and fail closed before recovery can
advance.

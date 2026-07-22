# Phase-17G11AW V4 development frozen-test provenance implementation-boundary correction independent check

## Independent-check decision

Committed Phase-17G11AV fails this independent implementation-boundary check.
The correction closes the major Git, durability, ownership, encoding, mapping,
and evidence-parent defects recorded by G11AU:

- the sandbox now contains valid bare-repository structure and requires a real
  `/usr/bin/git` O_PATH/proc-fd integration test;
- post-crash receipt states no longer infer unrecorded fsync success;
- launcher entry receives an exact bootstrap attestation;
- JSON parameters, LF framing, and digest domains are fixed;
- bootstrap, launcher, worker, and cleanup families are separated;
- the real object-store internal traversal is an explicit trust limitation;
- grant controls and G11BL commit idempotence are specified;
- no-file, claim-only, and claim-plus-receipt branches have legal direct parents.

Three implementation-boundary gaps remain material. First, launcher-envelope
canonicalization has no total encoded-byte bound: the admitted node/string limits
permit many gigabytes of output and `json.dumps` materializes it before hashing.
Second, T6 stdout delivery has no nonblocking/deadline/backpressure contract and
may hang indefinitely after the durable terminal receipt. Third, the sanitized
public receipt projection has no exact schema/version literals. A phase-token
sentence also conflates the G11BK preflight anchor with the G11BM runtime record,
and some total mappings remain dependent on ambiguous inherited fields.

```text
G11AV independent decision = fail closed
G11AX authorization = false
worker/launcher implementation authority = false
fixed metadata/content authority = false
bootstrap/claim/receipt authority = false
```

G11AV remains committed correction evidence. A new standalone pre-content
correction and separate check are required before an anchor.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11AV defines a fully bounded,
Git-feasible, byte-canonical, privacy-safe, totally mapped implementation
boundary for one local receipt-first extraction attempt
```

Hypothesis:

```text
G11AV may authorize only G11AX if the sandbox, grant, S0-S9/T0-T6 states,
bootstrap handoff, JSON encoder, receipt projection, launcher/worker outputs,
stdout transport, object-store trust, evidence commit, phase names, and pure-
local versus outer accounting each have one mechanically testable meaning
```

Scope was limited to committed G11AV, G11AU, necessary committed protocol
records, exact Git documentation metadata, and previously established frozen
pure-owner public-contract information. No eligible fixed metadata/content,
other source/test, fixture, artifact, fixed input, Trellis context/specification,
spent role, or runtime evidence was accessed.

No owner, launcher, publisher, evaluator, bootstrap, pytest, compile, coverage,
or other executable was run.

## Exact committed identity and ownership

```text
G11AU independent-check commit =
  9ff6d3fe8f52c93ed598abb43af609266f6b4a58
G11AU document Git blob =
  3e59bc8b046f9a2f0eed31748293b9b4397c69de

G11AV correction commit =
  de7eb6dbb05f7995549253cf86625bb8ec9f18ec
G11AV parent =
  9ff6d3fe8f52c93ed598abb43af609266f6b4a58
G11AV document Git blob =
  ea8fbe9dc7ea3905cf89797a7a86fcaebe5c956e
G11AV changed paths = exactly one added G11AV research document
```

G11AV is the exact direct, one-path documentation child. It does not prewrite
its own identity, repeat an exposed exact role size, modify source/test, query
eligible objects, or collapse an implementation phase. Commit isolation passes.

## Correction-by-correction audit

| Required G11AU correction | G11AV decision |
| --- | --- |
| structurally valid minimal bare sandbox | pass |
| mandatory real invented Git + O_PATH/proc-fd test | pass as required future evidence |
| conservative post-crash fsync states | pass |
| exact bootstrap attestation and four-argument launcher | pass |
| canonical JSON parameters/LF/digest domains | partial; total bytes/transport unbounded |
| total bootstrap/launcher/worker/cleanup rows | pass directionally, remaining exactness gap |
| sanitized public receipt | partial; schema controls missing |
| explicit object-store internal trust | pass |
| exact grant controls/post-commit substitution | pass directionally |
| idempotent G11BL evidence commit | pass |
| revised direct-parent branches/filenames | pass except one token ambiguity |
| pure-local zero versus outer counts | pass directionally |

## Passing correction 1: sandbox Git is now structurally feasible

The sandbox tree now includes exact `HEAD`, `config`, `objects`, `refs/heads`,
and `refs/tags` entries with fixed modes, creation order, writes, file fsyncs,
and child-to-parent directory fsyncs. The unborn symbolic ref is not queried.
`GIT_DIR` points to the sandbox fd and `GIT_OBJECT_DIRECTORY` points to the
separately retained real-object fd.

The required positive integration test uses real `/usr/bin/git`, invented
objects, actual O_PATH fds, `/proc/self/fd`, exact `pass_fds`, and every command
family. Hostile cases mutate or remove all structural components and descriptor
conditions. This is sufficient future evidence to catch Git behavior rather
than merely replaying a transcript.

One wording detail should be made byte-explicit in the next correction: the
displayed HEAD `\n` must mean one actual LF byte, not two backslash/`n` bytes.
The config already states its final LF explicitly.

## Passing correction 2: receipt evidence is appropriately conservative

G11AV no longer attempts to infer S7 or T5 merely from complete bytes/path/mode.
Only an independently validated launcher envelope observed after T5 supports
`receipt_terminal_finalized_attested`; otherwise complete start or terminal
bytes retain durability/finalization unknown. All visible claim states remain
no-retry.

This faithfully separates live-process advancement from post-crash evidence
strength and resolves G11AU's unobservable-fsync finding.

## Passing correction 3: bootstrap attestation closes launcher startup accounting

The launcher now receives grant, receipt fd, receipt attestation, and bootstrap
attestation. The bootstrap schema binds exact counts for claim/receipt durability
and launcher source read/hash/compile/exec, plus launcher source identity and
first-event/receipt-attestation digests. Launcher validates the relationships
before repository/source work and copies only verified counts.

This makes outer startup accounting constructible without hard-coded claims.
Failures before valid entry remain external G11BM variants and do not forge a
launcher envelope.

## Material finding 1: canonical JSON has no total encoded-output bound

G11AV freezes `json.dumps` parameters, exact UTF-8 encoding, insertion order,
LF framing, and digest inclusion. It validates depth, aggregate node count, and
per-string UTF-8 length.

Those limits do not bound the complete launcher envelope. The admitted maximum
allows up to 65,536 aggregate nodes and permits each string to contain up to
1,048,576 UTF-8 bytes. In the worst admitted shape, cumulative strings alone can
reach tens of gigabytes. `ensure_ascii=True` can further expand non-ASCII text,
and `json.dumps(...).encode(...)` materializes at least a full Python string and
bytes copy before the digest is known.

The pure result is nested inside the launcher envelope, so a syntactically valid
pure result can drive this path even though Git content reads themselves are
bounded. The current protocol therefore does not provide the claimed resource-
bounded launcher or sanitized wrapper.

Required correction:

1. freeze one public maximum canonical launcher-envelope byte length;
2. bound cumulative encoded string/key/value bytes, not only each individual
   string and node count;
3. define whether validation computes an independent conservative encoded-size
   bound or uses a streaming encoder with a hard sink limit;
4. reject at limit+1 before retaining an unbounded intermediate;
5. require independent exact boundary tests at max-1, max, and max+1, including
   worst-case `ensure_ascii` expansion and nested pure results;
6. give bootstrap/receipt attestation encodings their own smaller exact limits.

The output cap must be metadata-independent and must not reuse either exposed
role size.

## Material finding 2: stdout delivery remains an unbounded blocking operation

T6 writes the already receipt-bound launcher-envelope bytes plus LF to stdout.
G11AV defines complete-write behavior, but no stdout fd validation, nonblocking
mode, selector, timeout, retained-byte limit, broken-pipe rule, or close policy.

If stdout is a pipe whose reader stops consuming, a blocking `os.write` can hang
indefinitely after T5. The fixed attempt is consumed and the receipt is durable,
but the process may never terminate and the operator cannot form G11BL/G11BM.
This is not solved by classifying `wrapper_ready_stdout_missing`, because that
variant requires control to return after the failed/missing delivery.

Required correction must choose one exact transport model:

- make stdout nonblocking and use a bounded selector/deadline/write state
  machine with exact maximum envelope bytes; or
- have the launcher return canonical bytes only to the already trusted outer
  bootstrap and let a separately bounded bootstrap stdout owner perform T6; or
- explicitly trust a regular-file/always-draining stdout sink verified before
  launch, with a defensible bounded-write claim.

`EPIPE`, zero progress, partial write, EINTR, closed fd, wrong fd type, timeout,
and reader backpressure must map to exact G11BM stdout variants without changing
the durable wrapper-ready terminal code.

## Material finding 3: sanitized public receipt projection lacks control values

G11AV correctly removes private fd number, device, inode, flags, modes, offsets,
and paths from the worker/launcher projection. It freezes the public key order:

```text
schema
schema_version
attempt_id
first_event_length
first_event_sha256
parent_entry_fsynced
```

It does not state the exact public `schema` literal or `schema_version` value.
Reusing the private fd-attestation schema would be misleading because the public
projection has different fields; inventing a new schema during implementation
would violate the frozen-boundary objective.

Required correction must assign a distinct exact built-in string schema, exact
non-bool integer version, and exact types/ranges for length, hash, and boolean.
Worker and launcher validators plus G11BM must use that one public contract.

## Material finding 4: total mapping still omits bounded-output and some exact rows

The bootstrap variants and launcher table now cover normal entry, repository,
sandbox creation, pure/worker source, compile/exec, worker contract, successful
cleanup, and cleanup failure. Post-worker cleanup correctly retains the worker
dict and content counts.

The table predates the required canonical-byte and stdout transport bounds, so
it has no exact rows/codes for:

```text
launcher-envelope size rejection
canonical encoder overflow/failure
stdout partial/timeout/EPIPE/backpressure
public receipt projection contract failure
```

The worker section also lists valid `failed_stage` values without one explicit
code-to-status/stage table. `internal` may occur at every monotonic count state,
but exact attempt-id, receipt projection, identity maps, and pure-result
visibility are described by general rules rather than enumerated terminal rows.

Required correction must extend the launcher/bootstrap/evidence tables for the
new bounds and provide one exact worker row per public terminal family. General
state prose may explain derivation but cannot replace the externally testable
schema matrix.

## Material finding 5: G11BK/G11BM phase-token wording is ambiguous

The revised topology is otherwise consistent:

- G11BK is the fixed-extraction preflight anchor containing the external-command
  template;
- G11BL is the optional claim/receipt evidence commit;
- G11BM is the runtime-bound result/failure research record.

G11AV nevertheless says it re-adopts the `G11BK/G11BM research-record field
order`. G11BK is no longer a runtime research record; it is the preflight anchor.
The slash can be read as assigning runtime-record fields to both phases or as an
informal old-token/new-token substitution.

Exact phase protocols cannot leave that interpretation implicit. The correction
must state that only G11BM owns the runtime-bound extraction-record schema and
that G11BK owns only the preflight-anchor/template schema. All inherited G11AT
references must be mapped old-token to new-token in one explicit table.

## Object-store trust and privacy audit

G11AV explicitly limits O_PATH to root-directory identity and trusts Git's
internal loose/pack/info traversal under a non-hostile same-uid/operator model.
It disclaims resistance to internal symlinks, pack replacement, mutation, and
rollback. Invented tests must demonstrate rather than hide this limitation.

This resolves G11AU's overclaim. No real config, remote, private config digest,
HEAD/ref authority, or lazy fetch enters the fixed Git environment.

The public receipt projection is privacy-improving, subject to the missing
schema controls above. The private receipt-attestation digest remains internal
and is not projected as a repository-private identifier.

## Grant, substitution, and evidence-commit audit

G11BK post-commit placeholders, attempt-ID v3 framing, root controls, exact
protocol identifier, built-in subclass rejection, fixed tokens, cap booleans,
and identity-map orders are sufficiently explicit. No authored self-reference
was found.

G11BL idempotence is also coherent: exact G11BK permits the first evidence
commit; an already existing direct child is reused only after exact path/blob/
worktree verification; every other HEAD/dirty state stops. This does not rerun
the fixed process.

The next correction should state the exact idempotent outcome when the first Git
commit succeeded but command status was lost, including the no-allow-empty rule,
but no impossible parent branch remains.

## Pure-local zero versus outer counts

G11AV re-adopts the distinct frozen pure result, launcher envelope, and G11BM
record. Bootstrap/launcher/worker/receipt operations remain nonzero outer counts,
while pure-local target source/import/compile/execute, artifact, fixed-input,
selection/final, network/model/runtime, and false-claim fields retain their
accepted meaning.

No hidden restoration of whole-process zero or old G11 success was found.

## Required correction set

A passing successor must at minimum:

1. add a metadata-independent total canonical-envelope byte cap and bounded
   encoding strategy;
2. make T6 stdout transport nonblocking/deadline-bounded or move it to a clearly
   bounded trusted owner;
3. freeze the sanitized public receipt schema/version/types;
4. extend total mappings for encoding-size and stdout transport terminals and
   give every worker code one exact public row;
5. correct G11BK/G11BM old-token/new-token ownership wording;
6. state HEAD bytes as exact ASCII plus one LF and retain the mandatory real Git
   integration gate;
7. make G11BL evidence-commit retry semantics explicitly no-allow-empty and
   status-idempotent.

These remain pre-implementation protocol requirements. They cannot be selected
inside worker/launcher source or tests.

## Checks, commands, and named results

Allowed documentation/Git checks establish:

```text
G11AV commit/parent/blob/one-path ownership = pass
G11AU -> G11AV direct ancestry = pass
minimal bare sandbox structure = pass directionally
mandatory real Git/O_PATH/proc-fd integration = pass as required gate
conservative post-crash states = pass
bootstrap attestation/four-argument launcher API = pass
JSON parameter/LF/digest framing = pass
total canonical encoded-byte bound = fail
bounded stdout transport = fail
bootstrap/launcher/worker/cleanup mapping = fail, remaining rows
private receipt sanitization = pass directionally
public receipt schema controls = fail
object-store internal trust disclosure = pass
grant controls/G11BK substitution = pass
G11BL idempotent commit topology = pass directionally
direct-parent runtime branches = pass
phase-token ownership = fail, ambiguous G11BK/G11BM wording
pure-local zero versus outer counts = pass
G11AV independent decision = fail closed
G11AX authorization = false
```

Only exact Git documentation metadata and checks over this G11AW document are
authorized. No executable validation is required to establish the unbounded
encoder/stdout and missing-schema findings.

## Privacy, access accounting, and rollback

This record contains committed research identities, public schema names,
abstract Git/FD/encoding findings, and content-free counters. It contains no
exposed exact role size, eligible content, source/test content, repository
config/private digest/path, fixture/artifact/fixed-input value, runtime output,
chat/private identifier, prompt, URL, secret, search evidence, or model output.

Observed G11AW operations:

```text
new eligible fixed metadata/content queries = 0 / 0
worktree frozen-test reads = 0
other source/test reads = 0 / 0
owner/launcher execution = 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
selection/final operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test modifications = 0 / 0
```

While uncommitted, rollback is deletion of G11AW only. G11AV remains committed
failed boundary-correction evidence. G11AM remains the last accepted executable
component boundary, with later exact-size metadata exposure retained as a
nonzero limitation.

## Known limitations and next gate

This is a documentation, Git-feasibility, and resource-boundary check. It does
not read eligible objects or determine their literal provenance.

Next gate:

```text
authorized after G11AW commit = new standalone pre-content correction only
required afterward = separate independent correction check and new anchor
G11AX = unauthorized
G11AY/G11BD worker/launcher implementation = unauthorized
G11BI/G11BJ/G11BK metadata preflight/grant = unauthorized
G11BL bootstrap/claim/receipt = unauthorized
eligible metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may choose its own total wrapper cap, block forever on stdout,
invent the public receipt schema, or treat the G11BK preflight anchor as the
G11BM runtime evidence record.

# Phase-17G11AU V4 development frozen-test provenance pre-content-access final correction independent check

## Independent-check decision

Committed Phase-17G11AT fails this independent final-correction check. It
corrects most G11AS findings in a coherent direction:

- post-commit substitution removes authored self-reference;
- S7 adds the missing receipt-parent fsync before source/Git/content;
- bootstrap, launcher, and worker now have non-overlapping intended owners;
- G11J/G11K/G11L whole-process accounting is explicitly superseded;
- real repository config is removed from Git semantics;
- production spawn and selector-pump testing are separated;
- no-file, claim-only, and claim-plus-receipt evidence branches have legal
  parents;
- source hash/compile/namespace parameters are largely frozen;
- wrapper-ready is correctly separated from later stdout delivery.

The remaining gaps are mechanical, not stylistic. The proposed bare sandbox
contains only `config`, so Git does not have the required repository structural
files; the launcher must report bootstrap-owned startup counters that its API
never receives; several fsync-success states cannot be reconstructed from the
claimed observable bytes; and receipt/envelope canonical JSON bytes remain
non-unique despite being hashed as evidence. Worker/launcher mappings also omit
several exact terminal relationships.

```text
G11AT independent decision = fail closed
G11AV authorization = false
worker/launcher implementation authority = false
fixed metadata/content authority = false
bootstrap/claim/receipt authority = false
```

G11AT remains committed final-correction design evidence. A new standalone
pre-content correction and independent check are required before any anchor.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11AT supplies one implementation-
ready, non-circular, fd-safe, Git-feasible, byte-canonical, totally mapped, and
auditable route to one local receipt-first fixed extraction attempt
```

Hypothesis:

```text
G11AT may authorize only G11AV if every external grant map, S0-S9/T0-T6 state,
owner API, source open, sandbox Git path, runner, phase branch, compile binding,
worker/launcher terminal, JSON digest, and stdout evidence variant has one
mechanically testable interpretation
```

Scope was limited to committed G11AT, G11AS, earlier committed protocol records,
exact Git documentation metadata, and previously established frozen pure-owner
public-contract information. No eligible fixed metadata/content, other source/
test, fixture, artifact, fixed input, Trellis context/specification, spent role,
or runtime evidence was accessed.

No owner, launcher, publisher, evaluator, bootstrap, pytest, compile, coverage,
or other executable was run.

## Exact committed identity and ownership

```text
G11AS fail-closed check commit =
  c64e72fbc7ce661a4d46c77a60ab7dc7e7ad833d
G11AS document Git blob =
  953c5eeac856c129d5fd8be3b2efb48a57917d6f

G11AT final-correction commit =
  d846702c190b57c983875295a0a0d9bda9b040ba
G11AT parent =
  c64e72fbc7ce661a4d46c77a60ab7dc7e7ad833d
G11AT document Git blob =
  45a030fdee9c3cfcca09c24c6add1ae8589d8b38
G11AT changed paths = exactly one added G11AT research document
```

G11AT is the required direct, one-path documentation child. It contains no
guessed self identity, exact exposed role size, source/test modification, or
collapsed implementation phase. Commit isolation passes.

## Correction audit summary

| G11AS correction requirement | G11AT result |
| --- | --- |
| non-circular post-commit grant | pass directionally |
| exact grant/attempt schemas | partial; nested/root controls still incomplete |
| S0-S9 claim/receipt durability | S7 fixed; retrospective state proof incomplete |
| exact APIs and owner separation | ownership passes; bootstrap attestation handoff fails |
| G11J/K/L supersession and three schemas | pass directionally |
| no real local config/network | pass directionally |
| feasible bare Git/object-fd sandbox | fail |
| bounded runner and real helper split | pass directionally |
| exhaustive phase/evidence branches | pass directionally |
| source hash/compile parameters | pass directionally |
| total worker/launcher mapping | fail, incomplete |
| receipt digest/stdout evidence separation | causal order passes; bytes remain ambiguous |

## Passing correction 1: post-G11BI substitution is non-self-referential

G11BI contains placeholders rather than its own future identities. The trusted
operator obtains the actual commit/blob after G11BI exists, independently checks
its parent/path/one-path ownership, derives a domain-separated attempt ID, and
substitutes exactly one occurrence of each placeholder in memory. The resulting
command is explicitly external and uncommitted.

This removes the G11AP/G11AR self-reference. The worker's later commit/parent/
path/blob replay is only a secondary consistency check and does not pretend to
replace the operator trust root.

The grant schema is almost closed but still omits the exact literal
`protocol_identifier` value and does not restate exact built-in types for every
root field. Because grant equality is security-sensitive, the correction should
freeze these remaining values rather than rely on inherited failed designs.

## Passing correction 2: receipt parent durability and stdout causality are corrected

S7 now fsyncs the parent directory after the first-event file fsync and before
S9 source execution. T0-T5 finalizes the terminal event and mode before T6
stdout. The durable terminal code is `wrapper_ready`, not stdout success; later
stdout missing/mismatch is owned by G11BK. This fixes the earlier causal
contradiction.

The claim-open error branch is also explicitly no-retry, and G11BK can descend
directly from G11BI when no claim exists.

These improvements do not resolve the evidence-state ambiguity in Finding 2
below.

## Material finding 1: the config-only bare sandbox is not a valid Git repository

G11AT says the launcher creates a minimal bare Git directory with exact config
bytes and later removes only that config plus the now-empty directory. It does
not create a valid `HEAD` file or the structural `refs` directories expected by
Git repository discovery/validation.

Setting `GIT_DIR` to a directory containing only `config` does not make that
directory a valid repository. Before `rev-parse`, `cat-file`, or `merge-base`
can use the external object directory, Git validates the Git directory. A valid
HEAD reference and required repository structure are part of that check even
when `GIT_OBJECT_DIRECTORY` points elsewhere.

Thus the fixed Git commands can fail with `not a git repository` before testing
any intended metadata. This is exactly the type of Git-behavior feasibility the
protocol must settle before implementation.

Required correction:

1. freeze every sandbox entry required for a valid minimal bare repository,
   including exact HEAD bytes and required empty directory structure;
2. give each file/directory exact mode, safe-open/write/fsync order, and cleanup
   order;
3. ensure the placeholder HEAD cannot resolve or authorize an object/ref and is
   never queried;
4. require a real `/usr/bin/git` positive integration test using an invented
   object database, actual O_PATH object-directory fd, `pass_fds`, proc-fd
   environment, and every fixed command family;
5. separately test missing/closed/reused object fd, absent `/proc/self/fd`, wrong
   object format, and sandbox structural mutations.

Transcript tests and `rev-parse --is-bare-repository` expectations cannot prove
this design without the real positive sandbox test.

## Material finding 2: S7/T5 success is not derivable from exact observable bytes

G11AT says receipt state is classified from the durable claim plus exact
observable receipt bytes. The state list distinguishes:

```text
receipt_complete_start_not_parent_durable
receipt_started
receipt_terminal_not_finalized
receipt_terminal
```

The same complete first-event bytes exist both immediately before and
immediately after S7. Directory fsync success does not modify receipt bytes. If
the process crashes after S7 but before S8/S9, later inspection cannot determine
whether S7 completed. `parent_entry_fsynced=True` exists only in the in-memory
receipt attestation formed at S8 and is not durably written into the first event.

The terminal side has a similar problem. Receipt bytes and final mode may be
visible when T3 or T5 did not complete; successful fsync is an observed syscall
outcome, not a fact encoded in the file. After an abrupt process loss with no
trusted in-memory envelope, G11BK cannot mechanically distinguish every named
state from bytes/mode alone.

Required correction must either:

- collapse post-crash classification to conservative states such as
  `complete_start_parent_durability_unknown` and
  `terminal_finalization_unknown`; or
- durably append a second canonical startup-durable marker after S7, fsync the
  receipt again, and define its own ordering before S9.

No later document may infer an unrecorded successful fsync merely from path
existence or complete JSON bytes.

## Material finding 3: launcher startup counts cannot be constructed from its API

The launcher envelope requires exact `startup_counts` for bootstrap-owned
operations including:

```text
claim create/file fsync/parent fsync
receipt create/start write/start fsync/parent fsync
launcher source read/hash/compile/exec
```

Those operations happen before the launcher entry point. The launcher API
receives only:

```python
grant
receipt_fd
receipt_attestation
```

The receipt attestation contains fd/event identity and parent-entry-fsynced, but
does not carry the complete monotonic bootstrap count map or launcher-source
read/hash/compile/exec attestation. No private bootstrap attestation global is
defined for the launcher namespace.

The launcher therefore cannot truthfully derive all required startup counts.
Hard-coding them to one after entry would turn an assertion about external
operations into an unverified constant and would lose early bootstrap failures.

Required correction must define an exact bootstrap attestation schema, bind it
to the grant/receipt first event and verified launcher source bytes, pass it
positionally or through one exact private binding, and independently validate
every count before launcher envelope construction. Alternatively, bootstrap
counts must be removed from the launcher envelope and owned only by external
G11BK evidence with appropriately weaker claims.

## Material finding 4: canonical receipt and launcher-envelope bytes are not frozen

G11AT freezes event key order and says S5/T0 perform complete writes, but it does
not define one exact JSON encoding. At least these choices remain open:

```text
UTF-8 versus ASCII-escaped non-ASCII strings
compact separators versus spaces
key sorting disabled versus enabled
slash/unicode escaping policy
trailing LF count
integer/bool subclass rejection before encoding
complete-write loop and zero-progress handling
```

The launcher envelope is described as canonicalized exact bytes, but its
encoding algorithm is likewise absent. This is material because
`first_event_sha256`, `wrapper_length`, and `wrapper_sha256` are protocol
evidence. Two conforming implementations could serialize the same dict to
different bytes and produce different digests.

Required correction must freeze exact `json.dumps`-equivalent parameters,
UTF-8 encoding, no subclass values, exact LF framing, and complete-write loop
behavior for first event, terminal event, and stdout envelope. Receipt digest
tests must reconstruct expected bytes independently rather than import the
production encoder.

## Material finding 5: worker and launcher terminal mappings are still not total

The launcher table now gives its normal repository/sandbox/source/worker
families, and wrapper-ready correctly includes valid worker failures. Several
terminal paths remain without one exact public projection:

- invalid grant or receipt attestation at launcher entry;
- bootstrap launcher-source open/hash/compile/exec failure before launcher entry;
- sandbox cleanup failure after a valid worker result;
- unexpected internal error before canonical envelope construction;
- worker `internal` at each monotonic request/read state;
- exact `status`, `failed_stage`, terminal code, attempt-id visibility, receipt
  visibility, identity maps, and pure-result value for every worker code.

The table says sandbox failure has `worker_result=None`, but sandbox cleanup can
fail after a valid worker result and fixed content reads. Discarding the worker
dict without a separately frozen content-count projection makes that row
different from a pre-worker sandbox creation failure even though both share one
terminal family.

`startup_counts` also includes `sandbox_remove` in the earlier G11AT schema but
the printed key list contains it only as a general field while exact terminal
ordering and value on cleanup failure are not mapped.

Required correction must provide one row per entry-validation, source-load,
sandbox-create, worker, cleanup, canonicalization, terminal-write, finalization,
and stdout evidence point. Each row must fix status, failed stage, envelope
presence, worker-result presence, request/success counts, identity visibility,
receipt state, and G11BK evidence variant.

## Material finding 6: real object-directory isolation needs stronger fd/store assumptions

Using a sandbox Git directory plus `GIT_OBJECT_DIRECTORY` avoids real local
config, refs, HEAD, includes, remotes, and private digests. This is a strong
direction and `GIT_NO_LAZY_FETCH=1` closes promisor fetching.

The protocol still equates an O_PATH fd for the real `.git/objects` directory
with complete descriptor-bounded object access. Git receives the proc-fd path
and performs its own pathname traversal below that directory. Symlinked loose-
object fanout directories, pack/index paths, or info components could lead Git
outside the intended store unless the real object store is explicitly trusted
or checked.

G11AT checks only the object-store root and two alternate files. It does not
state a no-hostile-same-uid/object-store-internal-symlink threat assumption or a
bounded structural policy for the exact objects Git may open.

Required correction must explicitly trust the frozen repository object-store
internals under the operator/kernel threat model or define checks sufficient for
the exact Git accesses. It must not claim that O_PATH alone gives openat-style
nofollow semantics to Git's later internal path traversal.

## Phase, parent, and filename audit

The G11AT phase table corrects the G11AS commit-loss contradiction:

- no claim: G11BK descends directly from G11BI;
- claim only: G11BJ records claim, then G11BK;
- claim plus receipt: G11BJ records both, then G11BK.

Worker/launcher implementation, check, anchor, and freeze paths are distinct and
have exact direct parents. G11BJ runtime basenames do not collide with G11BK.
No filename collision or impossible required parent was found.

Retrying the G11BJ evidence-preservation commit is distinct from rerunning the
fixed process, but the later correction should freeze an idempotent status/HEAD
check so an already successful but ambiguously reported G11BJ commit cannot
produce a second evidence commit.

## Source hash/compile/namespace audit

G11AT now freezes Git blob framing, SHA-1 invocation, compile mode/flags/
`dont_inherit`/optimization, synthetic filenames, namespace key order, entry
type/name/module, one-item `__all__`, and same-byte-object use. This substantially
closes G11AS.

The remaining required evidence is implementation-time independent testing that
the exact hashed byte object is the compile input and the resulting code object
is the only executed object. No protocol-level compile-flow contradiction was
found.

## Runner and test-separation audit

The production `_spawn_git` versus `_pump_started_process` split removes an
arbitrary-executable production spawn seam while exercising the actual selector,
kill, drain, close, and wait implementation with already started invented
helpers. Code-controlled budgets are honestly scoped to a non-hostile scheduler.

This portion passes directionally. It still requires the real positive Git
sandbox/object-fd integration test in Finding 1; transcript semantics plus a
generic pipe helper do not establish Git repository feasibility.

## Required correction set

A passing successor must at minimum:

1. create and fsync a structurally valid minimal bare sandbox and test every
   fixed Git command against an invented real object store through proc fds;
2. make post-crash receipt states conservative or durably encode S7/T5 success;
3. add an exact bootstrap attestation handoff or remove unattestable bootstrap
   counts from launcher output;
4. freeze canonical JSON bytes and complete-write behavior for receipt and
   launcher envelope;
5. totalize launcher/worker mappings, including entry validation, post-worker
   cleanup, bootstrap failure, and every internal counter state;
6. state and test the real object-store internal trust/symlink boundary;
7. complete remaining grant root literal/type values;
8. make G11BJ evidence-commit retry explicitly idempotent.

These conditions are pre-implementation protocol work. G11AW or G11BB may not
choose an interpretation later.

## Checks, commands, and named results

Allowed documentation/Git checks establish:

```text
G11AT commit/parent/blob/one-path ownership = pass
G11AS -> G11AT direct ancestry = pass
post-commit self-reference removal = pass
attempt-id framing = pass
grant nested/root exactness = fail, small but material gap
S7 receipt-parent fsync before S9 = pass
S0-S9/T0-T6 ordering = pass directionally
post-crash fsync-state observability = fail
bootstrap-only receipt/launcher-source ownership = pass
launcher-only repo/pure/worker ownership = pass
worker-only Git ownership = pass
bootstrap-to-launcher startup accounting = fail
safe source open design = pass directionally
G11J/K/L supersession = pass
three-schema separation = pass directionally
real local-config/network removal = pass
config-only bare Git feasibility = fail
object-directory fd/path trust boundary = fail, incomplete
selector spawn/pump separation = pass directionally
evidence parent/path branches = pass
source hash/compile namespace = pass directionally
worker/launcher total mapping = fail
receipt-wrapper/stdout causal ordering = pass
canonical receipt/wrapper bytes = fail, unspecified
G11AT independent decision = fail closed
G11AV authorization = false
```

Only exact Git documentation metadata and checks over this G11AU document are
authorized. The failures do not require running an owner or fixed process.

## Privacy, access accounting, and rollback

This record contains committed research identities, public schema names,
abstract Git/FD/state findings, and content-free counts. It contains no exposed
exact role size, eligible content, source/test content, repository config value,
private digest/path, fixture/artifact/fixed-input value, runtime output, chat/
private identifier, prompt, URL, secret, search evidence, or model output.

Observed G11AU operations:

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

While uncommitted, rollback is deletion of G11AU only. G11AT remains committed
failed final-correction evidence. G11AM remains the last accepted executable
component boundary, with later exact-size metadata exposure retained as a
nonzero study limitation.

## Known limitations and next gate

This is a documentation and implementation-feasibility check. It does not read
eligible objects or determine their literal provenance. The Git sandbox finding
is a protocol-structure issue, not evidence from executing the forbidden fixed
process.

Next gate:

```text
authorized after G11AU commit = new standalone pre-content correction only
required afterward = separate independent correction check and new anchor
G11AV = unauthorized
G11AW/G11BB worker/launcher implementation = unauthorized
G11BG/G11BH/G11BI metadata preflight/grant = unauthorized
G11BJ bootstrap/claim/receipt = unauthorized
eligible metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may silently add sandbox HEAD/refs, invent a bootstrap count
attestation, infer an unrecorded fsync, select arbitrary JSON bytes, or collapse
pre-worker and post-worker launcher failures into one ambiguous row.

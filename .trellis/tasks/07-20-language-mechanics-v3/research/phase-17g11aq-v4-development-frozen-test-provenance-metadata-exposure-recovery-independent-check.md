# Phase-17G11AQ V4 development frozen-test provenance metadata-exposure recovery independent check

## Independent-check decision

Committed Phase-17G11AP fails this independent protocol and Git-metadata check.
The decision substantially improves on failed G11AN: it does not repeat the
exposed exact role sizes, replaces them with a public one-mebibyte cap, separates
per-call worker counts from research-level launch authority, and proposes
hash-then-compile/execute binding over the same owner bytes. Those directions are
retained as useful design candidates.

They do not yet form an implementable, non-circular, crash-safe extraction
protocol. The literal G11BE grant requires the future G11BE commit and document
blob that the same document would need to contain; the durable receipt has an
unrepresented exclusive-create-to-first-fsync crash interval; the worker has no
defined receipt-attestation input; historical source-read/compile/execute zero
claims are silently narrowed; repository and subprocess behavior is not closed;
and the post-process evidence chain cannot prove that committed G11BF bytes and
the later G11BG wrapper came from the unique process.

```text
G11AP independent decision = fail closed
metadata-exposure containment direction = conditionally acceptable
complete recovered execution protocol = false
G11AR authorization = false
execution-worker/launcher implementation authority = false
new eligible fixed metadata/content authority = false
```

G11AP must remain committed recovery-design evidence. It must not be amended or
treated as an anchor. A new standalone correction and a separate independent
check are required before any recovery anchor can be considered.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11AP contains the earlier metadata
exposure without using the exposed sizes as an oracle and defines one feasible,
non-circular, bounded, receipt-first execution route compatible with the frozen
G11J/G11K/G11L and pure-owner contracts
```

Hypothesis:

```text
G11AP may authorize only a later standalone anchor if every trust transition,
source-byte binding, durable attempt state, subprocess capability, terminal
mapping, phase parent, and evidence handoff has one mechanically testable
interpretation under the stated threat model
```

Review scope was limited to committed G11AP, G11AO, G11AN, G11AM, G11J, G11K,
G11L, other committed research records needed for the frozen public contract,
and exact Git documentation metadata. One bounded view of the frozen pure-owner
public schema was used to confirm its public API/result keys only.

This check did not query either eligible object's type, size, path resolution,
ancestry, or content. It did not read fixtures, artifacts, fixed inputs, other
source/tests, Trellis context/specification, spent roles, or runtime outputs. It
did not execute an owner, launcher, publisher, evaluator, pytest, compile, or
coverage command.

## Exact committed identity and ownership

```text
G11AN failed decision commit =
  8cf466fe947b18e379dfd8ab741f116bf6b55f46
G11AN document Git blob =
  c1c97e4b1cf4ba01ee411920b62deeec7ccc8af4

G11AO failure-check commit =
  e47a36a960a71ea6979b372a003f531da5ace144
G11AO document Git blob =
  4da183bb1a3f96bb31d98cc78dade88b430840cb

G11AP recovery-decision commit =
  4d8fe88e52d07b6ba8de56b7a8cd89e9a0404867
G11AP parent =
  e47a36a960a71ea6979b372a003f531da5ace144
G11AP document Git blob =
  0b8af0f64a15dd66fcb54e322448c754b6680f95
G11AP changed paths = exactly one added G11AP research document
```

The G11AN-to-G11AO-to-G11AP sequence is direct, documentation-only, and
non-merged. Commit isolation passes. The findings below concern protocol
sufficiency, not identity or changed-path ownership.

## Baseline, variables, and experimental conditions

Retained baseline:

```text
eligible content exposure before G11AP = 0
eligible exact-size metadata exposure before G11AP = nonzero retained history
G11AN status = failed evidence
G11AO status = fail closed
last accepted pure-owner freeze check = G11AM
fixed extraction authority = false
```

The independent variable in G11AP is the recovered execution-control topology:

```text
generic public size interval
verified-byte worker plus trusted launcher
durable exclusive-create receipt
literal future authorization grant
bounded Git subprocess runner
sanitized total wrapper
```

Controlled features are the two eligible blob identities, pure-owner API and
semantics, five provenance groups, G11J/K/L decision lineage, candidates,
treatments, schedules, thresholds, seeds, statistics, scientific gates,
artifact state, and selection/final sealing. This check changes none of them.

## Passing direction 1: exposed-size containment is appropriately conservative

G11AP does not repeat the disclosed exact role sizes. It specifies one public
interval of 1 byte through 1,048,576 bytes, identifies the upper bound as a round
power-of-two source-object budget, forbids tests at either exposed exact size,
and requires invented boundary cases at 0, 1, interior values, the public cap,
and cap plus one.

The future preflight grants only `within_public_cap=True`; the worker obtains a
runtime size, keeps it in memory, and requires returned content length to match.
This is a reasonable containment strategy. It cannot undo the historical
exposure or prove that no human design judgment was influenced by it, and G11AP
correctly retains that limitation.

This passing direction is conditional on later source/test checks independently
proving that neither exposed exact size occurs in owner constants, test literals,
fixture lengths, mutation boundaries, expected output, or pass/fail logic. It
does not compensate for the failures below.

## Passing direction 2: per-call and research-level one-shot claims are separated

G11AP correctly rejects a module-global permanent-consumption claim. It limits
the worker guarantee to no retry, reopen, or duplicate request within one call,
and assigns research-level launch uniqueness to an external launcher/receipt
protocol. That distinction resolves the core API impossibility found by G11AO.

The remaining global wording is still too broad. `O_EXCL` at one worktree path
can serialize cooperating launches in one filesystem history; it cannot prove a
global one-shot across clones, rollback, mount namespaces, deliberate deletion,
or a second operator command. G11AP excludes hostile filesystems and deliberate
evidence removal, but phrases such as `overall attempt is permanently consumed`
must be qualified as:

```text
consumed for the fixed local receipt token under the trusted-operator,
non-rollback filesystem threat model once exclusive creation succeeds
```

## Material finding 1: the G11BE literal grant is self-referential

G11AP requires all of the following:

```text
preflight_identities binds G11BC/G11BD/G11BE commit and document blobs
G11BE contains the literal fixed grant
the worker verifies HEAD equals the supplied G11BE commit
the outer bootstrap is the exact literal command frozen by G11BE
```

This cannot be constructed. A G11BE document cannot contain its own final Git
blob or commit identity: inserting either value changes the document blob and
therefore changes the commit. The literal grant cannot know those identities
before the anchor exists, while an operator-supplied post-commit substitution is
not the literal grant G11AP specifies.

The same circularity affects `attempt_identity.preflight_anchor_commit` and the
receipt event when those values are said to be frozen inside G11BE. Trusting the
operator to run a committed command is a valid external root only if the
post-commit values supplied by that operator are explicitly outside the
self-contained G11BE literal and are independently bound by a later committed
phase.

Required correction:

1. remove every G11BE self commit/blob value from content authored in G11BE;
2. define a separate post-G11BE grant-materialization phase, or explicitly
   define a trusted post-commit operator input and its exact verification rule;
3. freeze which identity is checked as runtime HEAD without requiring a document
   to predeclare its own commit;
4. give the grant materialization its own independent check before launch;
5. renumber or rename later receipt/result paths so no phase label is reused.

Until that correction exists, the claimed non-circular trust root is impossible.

## Material finding 2: the exclusive-create receipt has no valid pre-durability failure state

The outer bootstrap opens the final G11BF path with `O_CREAT|O_EXCL`, then writes
and fsyncs `attempt_started`, then fsyncs the parent. Several observable states
exist between those operations:

```text
exclusive open succeeded, zero bytes written
short first-event write
full event written but file fsync failed or did not complete
file fsync completed but parent fsync failed or did not complete
```

In every state, a concurrent or later cooperative launch sees the path and stops.
That is conservative for content access, but the file is not the exact durable
G11BF receipt schema required by G11AP. The document simultaneously says the
attempt is consumed when the durable receipt is created, forbids rerun after any
failure, and permits exactly one complete `attempt_started` event. It does not
define which claim is true after an exclusive create followed by a crash or
fsync failure.

The terminal append is also incomplete as an ownership contract. The file is
opened `O_WRONLY`; the protocol does not state whether the same descriptor and
offset are passed to the launcher, how that descriptor is authenticated, or how
the launcher is prevented from reopening/truncating the target.

Required correction must choose one exact model. A sufficient model would use a
separate exclusive attempt sentinel whose successful creation consumes local
authority, then create a complete durable receipt before any fixed metadata or
content. The protocol must admit and sanitize sentinel-only/startup-incomplete
failure, define file and directory fsync outcomes, preserve the sentinel forever,
and prohibit a retry. Alternatively, G11BF itself must explicitly admit zero or
partial startup evidence and stop calling every existing file a valid receipt.

The correction must also freeze descriptor ownership, append offset, descriptor
passing, `fstat` checks, close behavior, short-write handling, and terminal fsync.

## Material finding 3: bootstrap, launcher, worker, and receipt bindings are incomplete and contradictory

G11AP describes a worker and launcher as two new capability owners, plus an
outer literal bootstrap as the external trust root. The ownership text is not
internally consistent:

- the outer bootstrap creates and fsyncs G11BF, while a later sentence says the
  launcher alone owns receipt creation;
- the bootstrap must supply a grant and open receipt state to the launcher, but
  no launcher entry point, positional API, or private injected bindings are
  specified;
- the worker declares four injected private globals, then says it rejects entry
  unless `all three` have exact types;
- none of the four worker globals carries the validated `attempt_started`
  receipt attestation;
- the wrapper nevertheless claims `attempt_consumed=True` only after that
  attestation and says the launcher supplies it;
- the exact `receipt_attestation` schema and its equality relationship to the
  launcher's open descriptor/event bytes are absent.

The worker therefore cannot mechanically distinguish a real durable launch from
an invented in-process installation of `_FIXED_GRANT` and the other globals.
Ordinary unauthorized calls may fail, but the authorized successful path is not
fully defined either.

Required correction:

1. specify one exact outer-bootstrap-to-launcher interface and one launcher entry
   point;
2. assign source reads, receipt creation, receipt append, worker invocation, and
   stdout emission to exactly one owner each;
3. add an exact immutable receipt-attestation binding, including the retained
   descriptor identity and canonical first-event bytes, to the launcher/worker
   interface;
4. correct the four-versus-three binding count and define exact type/value checks
   for every binding;
5. define the outer bootstrap import/capability allowlist as strictly as the
   launcher and worker allowlists;
6. prove the receipt descriptor is never inherited by the Git subprocess.

## Material finding 4: G11J/K/L source-read and compile/execute zero claims are silently redefined

G11J and G11L prohibit implementation/source blob or worktree source reads in
the extraction envelope and state zero compile, bytecode-generation, execute,
and source-read fields. The frozen pure result also exposes exact zero keys named
`source_reads`, `source_imports`, `compile_calls`, and `execute_calls`.

G11AP intentionally performs nonzero launcher, pure-owner, and worker source
reads, Git-blob hashing, `compile`, and `exec`. It says the earlier zero claims
remain exact for target evaluator/publisher/test execution and reports runtime
owner startup separately. That is a useful new accounting model, but it is not
the literal scope frozen by G11J/K/L and the pure-result/supplement schemas.

The distinction between an owner's own zero claims and whole-process zero claims
is not normatively mapped. G11BG is not told how to preserve the exact G11L
supplement root while also disclosing nonzero bootstrap operations. A new wrapper
cannot silently narrow historical field subjects.

There is a second accounting defect in G11AP itself. Its statement that G11AP
`reads committed research and Git identities only` is not sufficiently
phase-scoped. Earlier in the same main turn, AGENTS.md, the task PRD, and a
bounded frozen pure-owner public source/schema were read. No new eligible fixed
metadata/content was queried after G11AO, but the exclusivity wording omits these
same-turn reads and may be understood as session-global.

Required correction:

1. explicitly state which G11J/K/L execution-control clauses are superseded and
   which pure-owner-local zero fields remain unchanged;
2. define a downstream evidence projection that preserves the exact frozen pure
   result while separately reporting bootstrap/launcher/worker source-read,
   hash, compile, and exec counts;
3. specify whether G11BG is the exact G11L supplement, an outer evidence record,
   or two separately committed records;
4. correct G11AP access accounting with an exact phase interval and disclose the
   earlier same-turn AGENTS/PRD/public-schema reads without treating them as
   eligible fixed-object access.

## Material finding 5: the repository/environment model does not close all Git capabilities

The exact non-inherited environment and absolute executables are important
improvements. They close caller-supplied commands, shell expansion, inherited
global/system config, common replace refs, pagers, and many prompt variables.
They do not prove the stronger policy G11AP claims.

Material gaps include:

- `GIT_NO_LAZY_FETCH=1` is absent, so a partial-clone/promisor repository may
  start remote object acquisition during metadata or content lookup, violating
  the exact network-zero claim;
- repository-local config and `.git/objects/info/alternates` are not inherited
  environment, but can still affect object resolution or external behavior;
- `cwd=/proc/self/fd/<repository-fd>` does not by itself prove which `.git`
  directory Git discovers or prevent upward discovery when the opened directory
  is not the expected repository root;
- the protocol does not bind the `.git` directory, common directory, object
  format, alternates/promisor state, or local config bytes to the frozen grant;
- saying no alternate/config variable is inherited is not evidence that no
  repository-local alternate or config is active.

Required correction must either close these surfaces or narrow the threat model
and claims. A closed model should add lazy-fetch prohibition, bind the repository
and Git directory through descriptors or an exact verified root relation, stop
upward discovery, reject alternate/promisor repositories unless explicitly
frozen, and state which local configuration is read or ignored. Every potential
external helper/network route must fail before eligible content.

## Material finding 6: bounded selector/process-group execution is specified but not yet testable enough

The nonblocking two-pipe selector design is feasible in principle and fixes the
obvious `capture_output=True` memory problem. G11AP nevertheless leaves critical
terminal behavior open:

```text
bounded drain byte limit after kill = unspecified
bounded drain time deadline = unspecified
pipe close order = unspecified
wait/kill escalation order = unspecified
behavior when a descendant retains a pipe = unspecified
behavior when process-group signalling itself fails = unspecified
```

The worker tests are described primarily as using a transcript Git runner. Such
a transcript can assert arguments and simulate overflow, but it cannot prove the
production `Popen`/selector/nonblocking/process-group implementation avoids
deadlock or unbounded retention. G11AO explicitly rejected transcript/static
evidence as sufficient for real resource bounds; G11AP does not add a required
OS-level invented integration oracle.

Required correction must freeze a total runner state machine and require
invented subprocess integration tests that simultaneously fill stdout/stderr,
cross each limit, hang until timeout, retain a pipe in a child, terminate before
and after the deadline, and exercise process-group kill plus bounded drain. The
tests must prove maximum retained bytes and maximum post-deadline wait. They may
not contact eligible objects.

## Material finding 7: phase parents, changed-path ownership, and test/ablation independence are incomplete

G11AP fixes useful filenames and an arrow sequence. It explicitly names only
some direct-parent rules. It does not provide one exhaustive table binding every
future phase to its exact direct parent and changed-path set. In particular, the
runtime G11BF receipt commit and G11BG result/failure commit are not explicitly
required to be direct children of the intended prior commit, and the source/test
implementation commits are not given exact three-path ownership rules.

This matters because the worker later replays topology without reading document
semantics. An arrow in prose is not enough to distinguish a direct child from a
merge, sibling, or concurrent unrelated commit.

The ablation oracle is also not independent enough. G11AP requires feature-group
removal and hostile detection, but does not prohibit tests/checkers from using
the implementation's own schema constants, hash helper, recursive validator, or
expected-result builder. Launcher tests over invented source bytes may therefore
replay the same bug on both sides. Transcript-only worker tests have the same
problem for process behavior.

Required correction:

1. provide an exhaustive phase table from the correction through terminal
   evidence with exact filename, direct parent, expected changed paths, and
   authority transition;
2. require implementation commits to own exactly source, focused test, and one
   standalone research record; require check/anchor/freeze records to own their
   exact one path unless a separately justified rule says otherwise;
3. define the receipt and result/failure commits' direct parents and one-path
   ownership;
4. require checker-owned expected literals and independently implemented Git
   blob framing/schema validation;
5. prohibit production validators/constants/builders as the expected-value
   oracle for worker and launcher hostile tests;
6. specify how each A-H ablation is produced and which independent observation
   must change when it is removed.

## Material finding 8: wrapper and G11BF/G11BG evidence mapping are not total

The wrapper table improves the pure semantic-failure ambiguity: a valid pure
failure is an outer `execution_completed` result with no failed stage and a
retained sanitized pure result. Other rows remain non-total.

Examples:

- `unexpected wrapper exception` reports `counts reached before throw`, not one
  exact request/success-read tuple for each possible throw point;
- evaluator/publisher failure rows list request counts but not the required
  successful-read counts;
- identity-map visibility is described generally rather than fixed per row;
- `receipt_attestation` has no exact schema or source binding;
- the terminal receipt event contains terminal codes and counts but no digest or
  canonical binding to the exact sanitized wrapper emitted on stdout;
- G11BF is committed after process exit, leaving a mutation window between the
  fsynced inode and the Git blob later recorded;
- G11BG combines a later committed receipt identity with a wrapper retained only
  in memory, but provides no durable process-created value that proves the
  wrapper copied into G11BG is the one produced by that attempt.

Loss of the in-memory wrapper may correctly force a failure record, but successful
evidence still needs an auditable binding. Trusting the same operator to copy two
unbound values is weaker than the mechanical evidence topology claimed.

Required correction:

1. expand the terminal matrix for every stage and exception boundary with exact
   request counts, successful-read counts, attempt-consumed value, receipt
   attestation, every identity projection, pure-result visibility, and terminal
   event code;
2. define an exact sanitized wrapper canonicalization and digest, or durably
   append the full sanitized wrapper to an authorized result record before exit;
3. bind that digest/record into the terminal receipt event before its fsync;
4. define how the exact receipt inode/bytes are verified and committed without a
   replace/truncate window, including retained descriptor identity;
5. make G11BG verify the committed receipt and durable wrapper binding without
   rereading eligible objects;
6. define separate startup-incomplete, worker-terminal, stdout-loss, commit-loss,
   and evidence-mismatch terminal records, all without rerun.

## Exact source-byte binding assessment

The intended hash/compile/exec rule is sound in one important respect: each
launcher, pure-owner, and worker source byte string is read once, its Git blob
identity is computed over those exact in-memory bytes, and those same bytes are
compiled and executed. This closes the worktree-to-frozen-blob substitution gap
that invalidated G11AN's normal import design.

The rule remains conditional on correction of Findings 1-3. The protocol must
freeze Git blob framing (`blob`, decimal byte length, NUL, exact bytes), compile
mode/flags/filename, namespace contents, builtins/import policy, launcher entry
point, and the exact verified binding passed to the next owner. It must not say
the launcher alone owns launcher-source reading when that read is actually
performed by the outer bootstrap.

## Compatibility with the frozen pure owner and G11J/K/L

The worker's proposed call target matches the frozen public pure-owner API:

```python
extract_frozen_test_provenance(
    evaluator_blob: bytes,
    publisher_blob: bytes,
    metadata_attestation: dict,
    /,
) -> dict
```

The frozen pure result has exact root keys including `status`, `terminal_code`,
`failed_group`, `classification`, metadata attestation, group order/groups,
zero counts, and false claims. G11AP's requirement to validate exact built-in
types, key order, metadata, group structure, terminal relationship, and zero/
false values is compatible with that public contract and does not require
reimplementing AST extraction.

Compatibility fails at the wider process-accounting and supplement level for
the reasons in Finding 4. The recovery adds runtime owner source reads and
compile/exec operations that G11J/K/L did not admit, and does not define how the
exact G11L supplement is produced from the outer wrapper/receipt topology.

## Required correction set before any anchor

A passing successor must, at minimum:

1. eliminate G11BE self-reference through an explicit post-commit trust/grant
   phase;
2. separate attempt exclusion from valid durable receipt evidence and specify
   every pre-durability crash state;
3. freeze the bootstrap/launcher/worker APIs, descriptor ownership, and receipt
   attestation;
4. normatively reconcile nonzero owner startup with G11J/K/L and pure-result
   zero fields;
5. close Git lazy-fetch, repository discovery, config, alternates, and network
   surfaces;
6. freeze and OS-integration-test the selector/process-group runner;
7. enumerate every phase's exact direct parent and changed-path ownership;
8. make worker/launcher test and ablation oracles independent of production
   constants/validators;
9. totalize all wrapper rows and durably bind the wrapper to G11BF/G11BG;
10. correct access accounting to distinguish the exact G11AP authoring interval
    from earlier same-turn AGENTS/PRD/pure-public-schema reads.

These corrections are protocol-level and must precede source/test creation. They
cannot be guessed during G11AS or hidden in focused tests.

## Checks, commands, and named results

Allowed documentation/Git checks established:

```text
G11AP commit identity = pass
G11AP direct parent G11AO = pass
G11AP one-path document ownership = pass
G11AP document blob identity = pass
G11AN -> G11AO -> G11AP direct lineage = pass
G11AP exact-size repetition in new decision = absent, pass
public generic cap rationale = pass as containment direction
per-call versus research-level distinction = pass with wording correction
G11BE literal grant non-circularity = fail, impossible
receipt crash/durability state machine = fail
bootstrap/launcher/worker binding topology = fail
G11J/K/L accounting compatibility = fail
Git environment/repository closure = fail
bounded process-runner evidence = fail
future direct-parent/path ownership table = fail, incomplete
worker/launcher ablation independence = fail, incomplete
wrapper and G11BF/G11BG evidence mapping = fail
G11AP independent decision = fail closed
```

Only document whitespace, Markdown fence parity, exact-path status, and allowed
Git documentation metadata checks are permitted for this G11AQ record. No owner
or test command is needed or authorized to prove these design failures.

## Privacy, access accounting, and rollback

This record contains committed identities, abstract capability/state-machine
findings, generic public bounds, and content-free schema names. It contains no
eligible exact role size, eligible content, source/test snippet beyond the
frozen public function signature, fixture/artifact/fixed-input value, raw runtime
output, chat/private identifier, prompt, URL, secret, search evidence, or model
output.

Observed G11AQ operations:

```text
new eligible blob type/size/path/ancestry queries = 0
new eligible/superseded blob content reads = 0
worktree frozen-test reads = 0
other source/test reads = 0 except bounded frozen pure-owner public schema
owner/launcher/publisher/evaluator execution = 0 / 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
selection/final operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test modifications = 0 / 0
```

Earlier in the same main turn, before or during G11AP protocol authoring, the
main thread read AGENTS.md, the active task PRD, and a bounded frozen pure-owner
public source/schema. Those operations are not eligible fixed-object metadata or
content queries, but they invalidate an unqualified same-turn claim that only
committed research and Git identities were read. No new eligible fixed metadata
or content was queried after G11AO.

While uncommitted, rollback is deletion of this G11AQ document only. G11AP
remains committed failed recovery-design evidence. The last accepted executable
component boundary remains G11AM, with the later metadata exposure retained as a
nonzero study limitation.

## Known limitations and next gate

This is a protocol feasibility and evidence-topology check, not an execution
test. It does not prove that the frozen test blobs contain complete provenance,
that a corrected launcher will pass, or that any future fixed extraction is
safe. It intentionally does not use eligible metadata/content to test G11AP.

Next gate:

```text
authorized after G11AQ commit = standalone pre-content-access correction only
required afterward = separate independent correction check and new anchor
G11AR = unauthorized
G11AS/G11AX source/test implementation = unauthorized
G11BC metadata preflight = unauthorized
G11BF bootstrap/receipt = unauthorized
eligible metadata/content access = unauthorized
G12 = unauthorized
```

No later phase may reinterpret the eight findings as implementation details.
Any recovery must correct them in committed protocol before an owner source,
launcher source, focused test, preflight, grant, receipt, or fixed process is
created.

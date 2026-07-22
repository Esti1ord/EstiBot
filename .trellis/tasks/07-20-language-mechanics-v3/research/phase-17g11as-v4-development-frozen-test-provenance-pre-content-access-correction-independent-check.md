# Phase-17G11AS V4 development frozen-test provenance pre-content-access correction independent check

## Independent-check decision

Committed Phase-17G11AR fails this independent documentation, capability, and
evidence-topology check. G11AR resolves the original authored-document
self-reference in principle, introduces a distinct attempt claim, defines five
worker bindings, adds lazy-fetch and repository controls, specifies a bounded
selector runner, and provides a much stronger phase and mutation-oracle table.

Four material execution contradictions and several incomplete contracts remain:

1. receipt creation is not parent-directory-fsynced after `attempt_started`
   before later work can begin;
2. repository descriptors and Git verification are each assigned to two
   incompatible owners;
3. the trusted bootstrap has no specified bounded mechanism for its promised
   G11BG Git checks, and the launcher cannot verify `O_APPEND` through `fstat`;
4. a terminal receipt is fsynced before stdout, so the already durable terminal
   code cannot report a later stdout failure;
5. G11BI is required to be a child of G11BH even in the `commit-loss` branch in
   which G11BH explicitly does not exist.

Repository-local configuration includes, race windows, total launcher mapping,
source-byte compilation parameters, nested grant schemas, and historical
G11J/G11K supersession are also insufficiently closed.

```text
G11AR independent decision = fail closed
G11AT authorization = false
worker/launcher implementation authority = false
fixed metadata/content authority = false
claim/receipt/bootstrap authority = false
```

G11AR remains committed correction-design evidence. A new standalone correction
and a separate independent check are required; G11AT must not anchor G11AR.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11AR corrects all eight G11AQ
findings with one non-circular, crash-representable, descriptor-safe,
resource-bounded, totally mapped, and auditable pre-content execution protocol
```

Hypothesis:

```text
G11AR may authorize only G11AT if every post-commit grant field, attempt state,
owner interface, fd transition, Git subprocess, runner terminal, phase parent,
mutation oracle, receipt event, wrapper digest, and evidence variant has one
implementable interpretation compatible with G11J/K/L and the frozen pure owner
```

Scope was limited to committed G11AR, G11AQ, G11AP, G11AO, G11L, G11AM,
necessary committed research records, exact Git documentation metadata, and the
previously established frozen pure-owner public schema. No eligible fixed
object metadata/content, other source/test, fixture, artifact, fixed input,
Trellis context/specification, spent role, or runtime evidence was read.

No owner, launcher, publisher, evaluator, pytest, compile, coverage, fixed
bootstrap, or other executable was run.

## Exact committed identity and ownership

```text
G11AQ independent-check commit =
  b87369416fc96d41d410e6a23309b4eae034cec5
G11AQ document Git blob =
  325cb6a641049cac619167a7fb0451c611872d44

G11AR correction commit =
  6db63beb13abdd65124937d5003bac5518a99ddf
G11AR parent =
  b87369416fc96d41d410e6a23309b4eae034cec5
G11AR document Git blob =
  6d5fddcba617bc62b00b327747311650c10c754b
G11AR changed paths = exactly one added G11AR research document
```

G11AR is the direct, one-path documentation child required by G11AQ. It does
not prewrite its own commit/blob, repeat either exposed exact role size, modify
source/test, or collapse an implementation phase. Commit isolation passes.

## Baseline, variables, and experimental conditions

Retained baseline:

```text
G11AP = failed recovery design
G11AQ = fail-closed independent check
eligible content exposure = zero retained history
eligible exact-size metadata exposure = nonzero retained history
accepted executable component boundary = G11AM pure-owner freeze check
fixed extraction authority = false
```

The corrected variables under review are:

```text
post-G11BG external grant substitution
attempt-id and grant schemas
empty claim plus fallible receipt state machine
outer bootstrap/launcher/worker APIs and five worker bindings
G11J/K/L accounting supersession plus G11BI outer evidence
repository descriptor/config/alternate/lazy-fetch isolation
selector/process-group state machine and real Linux helper tests
direct-parent/path ownership table and independent A-H mutations
worker/launcher terminal mapping and receipt-wrapper digest topology
```

Pure AST semantics, five groups, eligible object identities, language-mechanics
variables, candidates, treatments, schedules, thresholds, seeds, statistics,
scientific gates, artifacts, and selection/final state remain controls.

## Correction 1 review: post-G11BG grant removes authored self-reference but remains incomplete

The placeholder approach correctly removes the impossible requirement that an
authored G11BG document contain its own final commit/blob. The operator obtains
those values after commit, substitutes them into an in-memory template, checks
the committed G11BG parent/path/blob/one-path identity, and becomes the explicit
external trust root. The domain-separated attempt ID has fixed field order and
unambiguous NUL framing.

This resolves G11AQ's narrow self-reference counterexample. It does not yet
close the full bootstrap path:

- G11AR says the bootstrap repeats G11BG `HEAD`, parent, document path/blob, and
  changed-path checks, but the bootstrap allowlist has no `subprocess` and no
  bounded Git runner is assigned to it;
- direct `.git` parsing is not specified and would not implement document
  path-to-blob or changed-path checks;
- using `os.system`, `os.spawn*`, or another `os` process primitive would create
  an unbounded third Git execution path outside the worker runner;
- the root grant defines `authorized_test_blobs` and `within_public_cap`, but
  does not freeze their exact nested key order and exact built-in value schema
  in this correction;
- the substitution algorithm is deferred to future G11BG without freezing how
  duplicate placeholder occurrence, missing placeholder, extra replacement,
  encoded byte length, or post-substitution template digest is rejected.

The grant is therefore non-self-referential in concept but not yet one exact
executable contract.

Required correction:

1. assign the pre-launch G11BG Git checks to one named bounded owner and exact
   runner;
2. freeze whether they occur before or after claim/receipt creation and how a
   failure affects local authorization;
3. enumerate every nested grant key order/type/value constraint;
4. freeze exact placeholder occurrence counts, byte encoding, replacement, and
   final-template validation;
5. prohibit all unbounded `os` process-launch alternatives.

## Correction 2 review: claim separation is useful, but receipt durability is still false

The empty exclusive claim is a substantial improvement. It distinguishes local
attempt exclusion from receipt validity and admits claim-only, invalid-receipt,
started, and terminal evidence states. It also correctly scopes the claim to a
trusted, non-rollback local filesystem model.

The receipt-first durability sequence remains incomplete. After the durable
claim, G11AR opens the separate receipt, writes `attempt_started`, and fsyncs the
receipt. It does not fsync the containing directory after creating the receipt
before launcher source loading, Git metadata, or eligible content may proceed.
File fsync does not by itself make a newly created directory entry durable.

Consequently this state is possible under the stated crash model:

```text
claim durable
attempt_started file data fsynced
receipt directory entry not durable
later fixed metadata/content begins
power loss removes the receipt pathname while the claim remains
```

Calling that state `claim_durable_receipt_started` or receipt-first is not
justified. The later parent fsync after terminal append cannot repair the
receipt-first ordering for a crash before terminal.

Additional ambiguities remain:

- claim-open failure with the path still absent is not assigned a no-retry or
  retry rule, although research authorization is one bootstrap process;
- `receipt_mode` is captured before terminal `fchmod(0444)` but final G11BH
  verification does not distinguish initial and final modes;
- the terminal sequence fsyncs content, then changes mode, closes, and fsyncs
  the parent, without a file fsync after `fchmod` despite treating final mode as
  evidence;
- `recorded as far as safely possible` is not an exact outcome when terminal
  append, terminal fsync, chmod, close, or parent fsync fails;
- state names do not give exact observable predicates and precedence for a
  partial JSONL file.

Required correction must add receipt-parent fsync immediately after the durable
first-event file fsync and before source/Git/content work, define claim-open
failure authority, separate initial/final mode attestations, freeze chmod/fsync/
close ordering, and provide an exact state table for every first-event and
terminal failure point.

## Correction 3 review: five bindings exist, but fd and Git ownership contradict the API

G11AR fixes the previous four-versus-three error and adds the missing
`_RECEIPT_ATTESTATION`. It also defines positional launcher and worker APIs and
assigns receipt creation, source loading, pure delegation, wrapper digest, and
stdout to named owners.

Two direct contradictions make that topology unimplementable as written.

First, the launcher API requires both repository descriptors as positional
inputs:

```python
run_fixed_provenance_extraction(
    grant,
    repository_root_fd,
    git_dir_fd,
    receipt_fd,
    receipt_attestation,
    /,
)
```

G11AR also says the open receipt descriptor, repository descriptors, and grant
are passed to the launcher. The outer bootstrap must therefore open the root
and `.git` descriptors. The ownership table and Finding-5 text instead assign
opening the canonical repository root and `.git` directory to the verified
launcher. A function cannot receive descriptors that only it is supposed to
open later.

Second, the ownership table assigns all Git metadata/content subprocesses solely
to the worker. Finding 5 says the launcher itself verifies four `git rev-parse`
results before worker execution. The launcher import/capability contract has no
new bounded Git runner and no stated subprocess ownership for these commands.

There is also an fd-validation impossibility. G11AR says the launcher proves the
receipt descriptor has `O_APPEND` through `fstat`; `fstat` reports inode/type/
mode, not file status flags. Exact `O_APPEND` validation requires `fcntl(F_GETFL)`
or a separately frozen `/proc/self/fdinfo` read, neither of which is in the
launcher capability contract.

Required correction must:

1. choose whether bootstrap or launcher opens repository descriptors and make
   the API/ownership table agree;
2. assign every Git subprocess, including repository-policy commands, to one
   exact bounded owner;
3. add the exact capability required to validate descriptor flags;
4. define descriptor duplication/close ownership and verify the receipt fd is
   absent from every child process;
5. freeze bootstrap-to-launcher error projection before the worker exists.

## Correction 4 review: pure-local accounting is clearer, but G11J/G11K are not superseded

G11AR correctly preserves the frozen pure result unchanged and places nonzero
runtime source-read/hash/compile/exec and receipt counts in an outer schema. It
also states that G11BI is not the exact G11L supplement and prevents a pure pass
from becoming old G11 success. This is a sound separation direction.

The normative correction is incomplete. G11AR explicitly supersedes only a
G11L whole-process-zero interpretation. Committed G11J and G11K independently
forbid implementation/source reads, compile, execution, and extra process
activity in the authorized extraction envelope. The heading says G11J/K/L, but
the operative supersession sentence names G11L only.

The G11BI and launcher evidence schemas are also not fully joined:

- G11BI is named as `phase-17g11-v2-runtime-bound-extraction-evidence-v1`, the
  same schema name used for the launcher envelope, but a Markdown research
  evidence document and an in-memory JSON envelope are not the same object;
- exact G11BI root fields, receipt/G11BH identities, wrapper projection, and
  failure-only fields are not frozen;
- `startup_counts` key order and the exact count vector for each early terminal
  are omitted;
- a later `supplement-accounting correction` is required on pure success, but
  its non-reread evidence input and relation to the exact G11L supplement are
  not defined.

Required correction must explicitly supersede the exact G11J, G11K, and G11L
whole-process clauses while retaining pure-local zero fields, give the in-memory
launcher envelope and G11BI research record distinct schema names, and freeze
the exact projection between them.

## Correction 5 review: lazy fetch is closed, but local config and repository identity remain unsafe

G11AR adds important controls: explicit root and `.git` descriptors,
`GIT_NO_LAZY_FETCH=1`, explicit `GIT_DIR`/`GIT_WORK_TREE`, no common directory,
no shallow/grafts/alternates files, SHA-1 object format, and an empty inherited
environment. These close several G11AQ findings.

The repository-local configuration design is not closed:

- hashing only `.git/config` does not bind files reached through `include` or
  `includeIf`; Git may read those during every subprocess;
- the preflight's claim that config is safe has no exact parser/allowlist and
  Git config syntax is not equivalent to a simple line scan;
- the launcher validates one config read, while each Git subprocess may reopen
  changed config later; no retained descriptor or before/after identity closes
  that race;
- the raw config digest is placed in the future grant/template even though
  G11AR says no config-derived private value enters a research record; a digest
  of private repository configuration is still an environment-specific private
  identifier;
- checking `.git/refs/replace` does not prove packed replace refs are absent,
  although replacement is separately disabled by environment/argv;
- string equality between `rev-parse --show-toplevel` and
  `/proc/self/fd/<root-fd>` is not a stable inode-binding rule because Git may
  canonicalize the proc-fd symlink to the underlying pathname.

Required correction should avoid admitting arbitrary local config entirely, or
freeze an exact allowlisted config representation with includes forbidden and
prove every subprocess uses that representation without reopening mutable
private files. Repository/root checks must compare descriptor identities, not
assume proc-fd path strings remain literal. Private config digests must not be
committed in research documents.

## Correction 6 review: runner state machine is strong but not completely capability-safe

The selector runner now has explicit buffers, deadlines, kill, bounded drain,
pipe close, wait, EINTR, and ESRCH rules. Requiring real Linux helpers for
simultaneous pipes, overflow, hangs, descendants, deadlines, and group kill is a
material correction. Transcript evidence is no longer treated as sufficient.

Three issues remain:

1. `maximum post-deadline runner time = 0.200 seconds plus fixed syscall
   overhead` is not an exact wall-clock bound; blocking syscall scheduling
   overhead is not mechanically bounded by this protocol. The guarantee must be
   stated as code-controlled timeout budgets plus a non-hostile-kernel
   assumption, not a measured absolute maximum.
2. A test-only private runner entry capable of launching arbitrary helper
   programs creates a general executable seam inside production worker source.
   G11AR does not define how that seam is absent or unreachable in the frozen
   fixed worker while still testing the exact production runner.
3. The launcher-side `rev-parse` commands, if retained, bypass this worker runner
   entirely and therefore invalidate the assertion that all Git output is
   selector-bounded.

Required correction must remove the competing launcher Git path, constrain the
real-helper seam through a mechanically unavailable production token or an
equivalent exact design, and phrase elapsed guarantees honestly.

## Correction 7 review: main table and independent oracles pass, but commit-loss breaks topology

The G11AR phase table is otherwise a strong correction. It fixes exact direct
parents, separates worker and launcher implementation/check/anchor/freeze
phases, gives implementation commits exact three-path ownership, and freezes the
claim-only versus claim-plus-receipt G11BH variants. The A-H mutation table also
prohibits production constants/validators as expected-value oracles and requires
independent changed observations.

One required evidence branch contradicts the table:

```text
table: G11BI direct parent = G11BH
prose: if claim/receipt cannot be safely committed, create no G11BH mutation;
       G11BI later records commit-loss
```

In the commit-loss branch there is no G11BH commit, so G11BI cannot have G11BH
as its direct parent. This is not a cosmetic omission; the branch has no legal
commit ancestry and no exact rollback/evidence parent.

The correction must give G11BI mutually exclusive parent/changed-path variants,
for example normal evidence descending from G11BH and commit-loss evidence
descending directly from G11BG, with exact predicates that prevent choosing the
weaker variant after a valid G11BH exists. The filenames must remain collision-
free and each variant must be independently checkable.

The mutation-oracle direction passes subject to resolving the arbitrary helper
seam in Correction 6.

## Correction 8 review: worker counts improve, but launcher terminal mapping is causally impossible

The worker count table is materially better. It separates requests from
successful reads, fixes pure-result visibility, preserves valid pure semantic
failure as an outer completed execution, and derives unexpected-exception
counts from exact monotonic state.

It is still not a total public mapping because exact `failed_stage` values and
identity-map visibility are not enumerated for each individual terminal code,
and the launcher terminal codes are deferred to a future specification rather
than frozen by G11AR.

The launcher/receipt sequence contains a more serious causal contradiction:

```text
1. canonicalize wrapper and compute digest
2. append/fsync terminal receipt containing launcher_terminal_code and digest
3. only afterward write wrapper bytes to stdout
```

G11AR also says stdout failure uses an exact launcher `execution_failed` code.
The launcher cannot know that stdout will fail when it writes the already final,
durable terminal event. After stdout fails, the protocol forbids rewriting or a
second terminal event. Thus the terminal receipt cannot truthfully contain the
stdout-failure code promised by the launcher mapping.

Receipt-append/fsync failure is similarly not representable in the receipt that
failed to become durable. A later G11BI may classify external evidence loss, but
that is different from an exact launcher terminal code and must not be conflated.

Required correction must separate:

```text
process wrapper-ready terminal code committed before stdout
stdout delivery observation owned only by later evidence handling
receipt append/fsync failure with no durable terminal
```

Alternatively it needs a separately durable sanitized wrapper artifact before
the terminal event. It cannot both make receipt digest precede stdout and make
stdout success part of that same terminal event.

The exact launcher code/failed-stage/startup-count table, receipt outcome, G11BH
variant, G11BI parent, wrapper presence, and evidence failure type must be frozen
for every source-load, compile, exec, repo, worker, canonicalization, receipt,
stdout, commit, and digest mismatch point.

## Source-byte hash/compile/exec binding assessment

G11AR retains the correct invariant that the same in-memory launcher, pure, and
worker bytes are hashed and compiled/executed. The correction still does not
freeze all parameters required by G11AQ:

```text
Git blob framing over source bytes
hash algorithm invocation and lowercase encoding
compile mode
compile flags and dont_inherit setting
synthetic filename
fresh namespace exact initial keys
builtins/import policy
post-exec exported-entry validation
```

Independent tests owning a separate Git-blob helper do not define the production
algorithm. These values must be normative before implementation so the checker
can distinguish executing the verified code object from compiling equivalent or
modified bytes under different semantics.

## Filename and collision audit

The renamed G11AS-G11BI sequence avoids the G11AP phase-label collision. Worker
and launcher paths remain distinct, and claim/receipt basenames are distinct
from the G11BI research document. No direct filename collision was found.

The unresolved issue is ancestry, not naming: G11BI's commit-loss branch lacks
the table-required G11BH parent.

## Required correction set

A passing successor must at minimum:

1. define one bounded owner for bootstrap/launcher Git checks and remove the
   repository-fd ownership contradiction;
2. fsync the receipt parent directory after the first event and before any later
   source/Git/content operation;
3. define all claim-open, first-event, terminal, chmod, close, and fsync states;
4. add exact fd-flag validation capability and descriptor close/inheritance
   ownership;
5. explicitly supersede the relevant G11J and G11K whole-process clauses as well
   as G11L while preserving pure-local zero maps;
6. split launcher-envelope and G11BI research schemas and freeze their exact
   projection;
7. eliminate mutable/included private local config from Git semantics and avoid
   committing its fingerprint;
8. resolve the real-helper test seam and honest elapsed-time claim;
9. give commit-loss G11BI a legal alternative direct parent and exact admission
   predicate;
10. replace the impossible stdout-terminal mapping with a causally ordered
    receipt/wrapper/evidence state machine;
11. enumerate exact launcher terminal codes, failed stages, counts, identity
    visibility, and evidence variants;
12. freeze source Git-blob framing and compile/exec parameters.

These are pre-content protocol corrections. None may be deferred to worker or
launcher implementation.

## Checks, commands, and named results

Allowed documentation/Git checks establish:

```text
G11AR commit/parent/blob/one-path ownership = pass
G11AQ -> G11AR direct ancestry = pass
authored self-reference removal = pass in principle
grant/bootstrap executable closure = fail
attempt ID framing = pass
claim versus receipt distinction = pass directionally
receipt first-event parent durability = fail
outer/launcher repository-fd ownership = fail, contradictory
launcher/worker Git ownership = fail, contradictory
five worker globals = pass count, incomplete fd proof
G11J/K/L accounting supersession = fail, partial
repository lazy-fetch control = pass
repository local-config/private-data isolation = fail
selector runner state-machine detail = pass directionally
real OS helper requirement = pass directionally
exhaustive main phase table = pass except commit-loss branch
independent A-H mutation oracles = pass directionally
worker request/read table = pass directionally, not fully public-total
launcher terminal/stdout mapping = fail, causally impossible
G11BH/G11BI normal topology = pass
G11BH-absent commit-loss topology = fail
source-byte compile binding = fail, under-specified
G11AR independent decision = fail closed
G11AT authorization = false
```

Only exact committed documentation metadata and checks over this G11AS document
are authorized. No executable validation is required to demonstrate the
protocol contradictions above.

## Privacy, access accounting, and rollback

This record contains committed research identities, abstract capability and
state-machine findings, public schema names, and content-free counters. It does
not contain either exposed exact role size, eligible content, other source/test
content, config bytes/digest, private repository value, fixture/artifact/fixed-
input value, runtime output, chat/private identifier, prompt, URL, secret,
search evidence, or model output.

Observed G11AS operations:

```text
new eligible blob type/size/path/ancestry queries = 0
new eligible/superseded content reads = 0
worktree frozen-test reads = 0
other source/test reads = 0
owner/launcher/publisher/evaluator execution = 0 / 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
selection/final operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test modifications = 0 / 0
```

While uncommitted, rollback is deletion of G11AS only. G11AR remains committed
failed correction-design evidence. The accepted executable boundary remains
G11AM; the later exact-size metadata exposure remains a nonzero limitation.

## Known limitations and next gate

This is a pre-content protocol check, not owner implementation or fixed
extraction evidence. It does not determine the eligible blobs' provenance
contents and intentionally avoids all eligible metadata/content access.

Next gate:

```text
authorized after G11AS commit = new standalone pre-content correction only
required afterward = separate independent correction check and new anchor
G11AT = unauthorized
G11AU/G11AZ worker/launcher implementation = unauthorized
G11BE/G11BF/G11BG preflight/grant = unauthorized
G11BH claim/receipt/bootstrap = unauthorized
eligible metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may choose among the contradictory fd owners, invent a
missing parent fsync, weaken the Git/config threat model, or reinterpret stdout
failure after the terminal receipt has already become durable.

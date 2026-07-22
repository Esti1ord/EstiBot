# Phase-17G11AO V4 development frozen-test provenance Git execution-owner decision independent check

## Independent-check decision

Committed Phase-17G11AN fails this documentation and Git-metadata independent
check. The decision was created after unauthorized fixed-test metadata queries
and makes the observed exact object sizes normative. Independent design gaps
also remain in one-shot authority consumption, runtime code identity, bounded
subprocess execution, caller-supplied future-chain authority, and wrapper
terminal mapping.

```text
G11AN independent decision = fail closed
G11AN metadata-only pre-access claim = false
G11AN fixed-size oracle = tainted by unauthorized real-object metadata
G11AP decision anchor authority = false
execution-owner implementation authority = false
fixed test metadata/content authority = false
```

No correction may reinterpret the metadata queries as harmless merely because
`cat-file blob` was not run. G11L explicitly withheld both eligible test blob
metadata and content extraction.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11AN defines an authorized,
non-circular, capability-bounded, mechanically testable Git execution owner
without using fixed metadata before the frozen-owner preflight gate
```

Hypothesis:

```text
G11AN is eligible for an anchor only if its decision evidence was authorized
and every caller, repository, process, identity, one-shot, delegation, and
wrapper boundary has one implementable interpretation
```

Scope was limited to committed research documents, exact Git commit/parent/
path/blob/ancestry metadata, and previously frozen pure-owner public-contract
information. No frozen evaluator/publisher content, fixture, artifact, fixed
input, other source/test, Trellis context/specification, spent role, owner,
pytest, compile, or publisher/evaluator executable was accessed.

## Exact committed identity and ownership

```text
G11AM freeze-check commit = f23c1ae1aa5f39aa9639edda2ee01e81f835c709
G11AM parent = d241ba6bb6f106dfe8b7e9c0b909c5dc291e35a3

G11AN decision commit = 8cf466fe947b18e379dfd8ab741f116bf6b55f46
G11AN parent = f23c1ae1aa5f39aa9639edda2ee01e81f835c709
G11AN document Git blob = c1c97e4b1cf4ba01ee411920b62deeec7ccc8af4
G11AN changed paths = exactly one added execution-owner decision record
```

The direct G11AM-to-G11AN ancestry and one-path document ownership pass. The
failure concerns authority and protocol sufficiency, not commit isolation.

## Material finding 1: G11AN used fixed blob metadata without authority

Committed G11L freezes the authorization transition exactly. After G11L:

```text
authorized = pure AST literal extractor implementation and invented-only tests
not authorized = eligible test blob metadata/content extraction
```

G11L then orders the non-collapsible phases:

```text
pure-owner implementation/check/anchor/freeze/freeze-check
execution-owner implementation/check/anchor/freeze/freeze-check
metadata-only fixed-test preflight/check/anchor
one fixed extraction process
```

Committed G11AM preserves the same boundary:

```text
fixed evaluator/publisher content authority = false
Git execution owner implementation authority = false
fixed-input preflight authority = false
```

G11AN nevertheless records that the main thread queried both real eligible
objects with `git cat-file -t` and `git cat-file -s` while drafting the
decision:

```text
main-thread evaluator/publisher blob type queries = 1 / 1
main-thread evaluator/publisher blob size queries = 1 / 1
```

It publishes and makes normative:

```text
evaluator exact size = 43875 bytes
publisher exact size = 38578 bytes
```

G11AN explicitly says this exact-size rule is stronger than G11L's prior
positive-size rule. The decision therefore adapted its command, content-read,
and invented-test oracle to newly observed fixed metadata before either the
execution-owner freeze or the authorized metadata-only preflight.

This is an authority breach even though no blob bytes were requested. G11L
withheld `metadata/content extraction`, not content alone. Calling the values
`metadata, not content` does not create authority that the committed topology
reserved for G11AV and its later check/anchor.

Impact:

- the clean pre-access design claim is false;
- the exact-size constants and exact-length invented fixtures are tainted by
  observation of the real eligible objects;
- G11AN cannot be anchored as an independently precommitted oracle;
- G11AP and every later phase named by G11AN remain unauthorized.

Required recovery:

1. commit G11AO as retained breach evidence;
2. create a new standalone metadata-exposure recovery decision before any new
   execution-owner decision;
3. remove the observed exact sizes from the pre-preflight owner oracle;
4. use only a metadata-independent public maximum during implementation/tests;
5. allow exact role sizes to enter only through a later committed preflight
   attestation after both owner freeze checks, if that topology is reauthorized;
6. record the unavoidable prior size exposure as a study limitation rather
   than restoring a false zero-access claim.

The exact observed sizes must not be copied into a replacement pre-access test
fixture or hidden behind renamed constants.

## Material finding 2: permanent one-shot authority is not implementable by this API

G11AN says that once Stage 10 begins, authority is consumed permanently and
there is no retry/resume. The public API is an ordinary callable:

```python
extract_frozen_test_provenance_from_git(authorization: dict, /) -> dict
```

Nothing prevents a caller from invoking it again with the same exact dict. The
state machine starts each call with fresh zero counters, and the schema has no
nonce, process identity, committed consumption receipt, or external one-shot
coordinator.

A module-global consumed flag would not satisfy the stated guarantee:

- process restart clears it;
- concurrent calls require synchronization not in the capability model;
- a second interpreter imports a fresh module state;
- invented transcript tests cannot prove permanent cross-process consumption.

Thus two incompatible readings remain:

```text
once per invocation = implementable, but weaker than G11AN
once permanently for the authorization = stated, but not implementable
```

Required correction must either limit every count and no-retry claim explicitly
to one invocation, leaving global single-process execution to a separately
trusted launcher, or define a committed external consumption owner/receipt with
its own capability and failure protocol. The current API cannot certify both.

## Material finding 3: verified Git blobs are not bound to runtime imported code

G11AN verifies committed source/test blobs for the frozen pure owner and future
execution owner, but production delegation uses a normal static relative Python
import from the current runtime filesystem.

`HEAD` and commit/blob checks do not prove that the imported worktree modules
equal those blobs. G11AN explicitly prohibits worktree/index comparison,
source-file open, direct source hashing, and repository-wide discovery. A dirty
or substituted worktree can therefore execute different pure-owner or
execution-owner code while all committed Git metadata checks pass.

This is security-relevant because the modified imported function receives both
fixed test byte strings. The freeze proves historical Git bytes, not runtime
module identity. The same-process Python caller can also replace module globals
or the private delegation seam; the decision never states a trusted-process
boundary that would exclude such mutation.

Required correction must define one of:

- an externally attested clean immutable checkout/installed artifact whose
  runtime bytes are bound to the frozen Git blobs before the process starts;
- a separate trusted launcher and package-artifact hash topology;
- narrowly authorized runtime source identity checks with explicit source-read
  accounting.

Without such a boundary, the statement that fixed bytes are delegated to the
exact frozen public pure owner is unproved.

## Material finding 4: the subprocess output and environment bounds are not an implementable closed oracle

G11AN requires captured stdout/stderr, simultaneous 4096-byte metadata limits,
exact content lengths, and a five-second timeout, while permitting only
`pathlib.Path` and `subprocess` support and prohibiting temporary files,
threads/selectors, `os`, and file operations.

The usual `subprocess.run(..., capture_output=True)` buffers all output before
the caller can reject 4097 bytes. A hostile or malformed repository can make
`diff-tree` emit an arbitrarily large path list, so the stated limit does not
bound memory. Reading stdout and stderr sequentially with bare `Popen` can
deadlock when the unread pipe fills. The invented `_run_git` transcript seam
can simulate an overflow but cannot prove the production process is resource-
bounded.

The environment is also incomplete. G11AN says locale C, system Git config
disabled, and no inherited Git-specific variables, but does not freeze an exact
environment map or address:

- global/XDG Git configuration;
- replacement refs and object alternates;
- pager/config variables and repository-local behavior;
- exact symlink/parent algorithm for deriving the repository root.

These choices can change `rev-parse`, ancestry, object, or diff results without
caller arguments. A fixed argument tuple and `shell=False` close direct shell
injection, but they do not close repository/environment authority.

Required correction must freeze a feasible bounded-I/O implementation and its
allowed support imports, an exact environment/config/replace-ref policy, and an
exact repository-root derivation/trust rule. Static AST tests plus an invented
runner are insufficient evidence for real resource bounds.

## Material finding 5: future-chain and wrapper authority remain under-specified

### Caller-supplied future identities

All execution-owner and preflight commits/blobs are supplied by the caller
because the future owner cannot embed its own implementation/freeze identities.
G11AN checks path/topology self-consistency and current `HEAD`, but it does not
freeze an exact non-circular rule binding the running module bytes to the
supplied G11AQ chain or explicitly require G11AQ's direct parent to be the
committed G11AP decision anchor.

An arbitrary sibling chain at the same fixed paths can be self-consistent and
current-HEAD reachable. The document blobs are identity-checked but their
approval semantics are not machine-validated. The actual trust anchor is
therefore an unstated repository/process operator, not the authorization dict
alone.

The correction must state the external trust root, exact G11AP-to-G11AQ parent
binding, and how the runtime module is proven to be the source blob in that
chain. Caller attestation cannot authorize its own unrelated lineage merely by
being internally consistent.

### Wrapper terminal mapping

For a valid pure-owner result whose terminal is a semantic failure, G11AN says
the wrapper remains failed but does not uniquely set `failed_stage`. It can be
read as `pure_owner` or `null`. The public validator scope is also inconsistent:
it names exact zero/false map keys in one section, while the hostile matrix
requires exact types and zero/false values.

The correction must freeze for every terminal family:

```text
wrapper status
failed_stage
terminal_code
pure_result None versus retained result
content-read counts
identity maps allowed on failure
```

It must also define the exact outer pure-result types and zero/false values it
revalidates without reimplementing group extraction.

## Passing design areas

The following G11AN directions are useful but do not overcome the findings:

- one exact positional-only authorization object with no caller path/command;
- absolute Git executable, sequence arguments, and `shell=False`;
- fixed command-form allowlist and evaluator-before-publisher order per call;
- metadata-first stages and no content read after an earlier failure;
- exact fixed paths for future research roles;
- separate pure-owner delegation and no AST reimplementation;
- content-free wrapper failures, zero/false non-claims, and no stdout/stderr
  disclosure;
- invented transcript tests that prohibit real fixed content reads during
  implementation.

These are retained design candidates only. They do not authorize G11AP.

## Privacy, access accounting, and rollback

This record contains only committed research identities, the exact sizes
already disclosed by G11AN, abstract API/process counterexamples, and bounded
findings. It contains no frozen blob bytes, fixture content, artifact/fixed-
input value, other source/test content, runtime record, chat/private identifier,
prompt, secret, search evidence, or model output.

Observed G11AO operations:

```text
committed G11AN/G11L/G11AM research-document reads = documentation only
exact Git commit/parent/path/blob/ancestry checks = performed
new eligible blob type/size queries = 0 / 0
eligible/superseded blob content reads = 0 / 0
pure-owner/execution-owner source execution = 0 / 0
other existing source/test reads = 0 / 0
artifact/fixed-input reads = 0 / 0
receipt/result/failure-target operations = 0 / 0 / 0
Trellis context/spec reads or changes = 0 / 0
pytest/compile/coverage = 0 / 0 / 0
publisher/evaluator execution = 0 / 0
source/test changes = 0 / 0
staging/commit = 0 / 0
```

While uncommitted, rollback is deletion of G11AO only. G11AN remains committed
negative decision evidence. The last reliable untainted authorization boundary
is G11AM, subject to the newly recorded fact that exact eligible object sizes
were exposed afterward while authority remained false.

## Checks, decision, and next gate

```text
G11AN commit/parent/blob/one-path ownership = pass
G11AM -> G11AN direct ancestry = pass
G11L/G11AM fixed-metadata authority consistency = fail, actual breach
exact-size pre-access oracle independence = fail, tainted
permanent authority consumption = fail, impossible with current API
runtime imported code-to-frozen-blob binding = fail
bounded subprocess/environment/root contract = fail
caller future-chain non-circular authority = fail, under-specified
wrapper pure-failure failed_stage/validation = fail, ambiguous
G11AN independent decision = fail closed
G11AP authorization = false
```

Next gate:

```text
authorized = commit G11AO as breach/finding evidence
required next = standalone metadata-exposure recovery decision
not authorized = G11AP, execution-owner implementation/tests, further fixed
                 metadata queries, fixed content reads, or preflight
forbidden = frozen content, artifacts, fixed inputs, other source/tests,
            Trellis context/spec, owner execution, protocol redraft, and G12
```

Any recovery must preserve the observed metadata-exposure history. It must not
amend G11AN, erase the exact-size disclosure, or claim that the lane remained
fully pre-access.

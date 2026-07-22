# Phase-17G11G V4 development versioned-recovery decision independent check

## Independent-check decision

Committed Phase-17G11F passes this documentation and authorization-topology check without clarification or repair.
It preserves the consumed G11D/G11E lineage as terminal, defines a genuinely new V2 verification lineage rather than
an audit retry, and keeps every fixed artifact operation unauthorized until a complete protocol/owner/freeze/preflight
chain reaches its own committed anchor.

```text
G11F independent-check decision = pass
G11F correction required = false
material decision failure = false
old G11 lineage reopened = false
current fixed artifact access = unauthorized
```

This phase does not modify G11F. Its committed document blob remains:

```text
G11F committed/final Git blob = f98ddeb6c3e95e2705db060cbb6b8d5692569613
G11F review diff = 0
```

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether G11F permits research continuation without erasing the two consumed audit failures,
creating a disguised retry, weakening fixed-output access controls or prematurely authorizing G12
```

Hypothesis:

```text
one new verification version is defensible only if its name, protocol literals, owners, freezes, preflight, terminal
claim and failure boundary are independent of old G11 recovery, while publication/fixed-input counts and terminal
failure evidence remain unchanged
```

Scope is restricted to committed G11D, G11E and G11F documents plus their Git identities and ancestry. No runtime
artifact, fixed input, publisher/study source, spent source, selection/final path, code, test or task context is read or
modified. G11G evaluates the decision topology only; it does not implement or test V2.

## Committed identity and ancestry evidence

```text
G11D recovery-anchor commit = e205b2dacde8ff5b1e426f2fb2d771ca12878994
G11D parent = d7b11c42ce76540b08a76efc3cbb67478260af82
G11D document Git blob = a705bc911660a4fbd926ca355ead498a642ad269
G11D changed paths = anchor document plus implement/check context

G11E terminal-failure commit = 62608b8bfab6a3cacaee44b2038013ada3e51275
G11E parent = e205b2dacde8ff5b1e426f2fb2d771ca12878994
G11E document Git blob = 9d6930cda25b4fadbea9dad7c86de8e753a9c6de
G11E changed paths = exactly one added terminal-failure research document

G11F versioned-recovery decision commit = 4d2f32cf0c02a37b923eee440d89f42a5433ccb4
G11F parent = 62608b8bfab6a3cacaee44b2038013ada3e51275
G11F document Git blob = f98ddeb6c3e95e2705db060cbb6b8d5692569613
G11F changed paths = exactly one added versioned-recovery decision document

G11D -> G11E -> G11F direct lineage = pass
```

G11F is therefore committed after the terminal failure rather than inserted before it or used to rewrite its bytes.
G11G intentionally does not prewrite its own future commit or Git blob.

## Old G11D/G11E terminal preservation

G11D authorized exactly one corrected output-audit process. G11E records that authority was consumed at the process's
first output-target operation and that the process terminated within stage 11 at the bounded checker code:

```text
G11D_AUDIT_FAILED:stage11_ablation_order
```

G11F retains every material old-lineage conclusion:

```text
G11D recovery authority = consumed permanently
G11E terminal audit failure = retained permanently
old G11 success evidence = forbidden permanently
old G11D retry/resume/replacement = forbidden
G12 under the old G11 success gate = unauthorized
```

It also retains the bounded classification that the stage-11 failure was a checker-oracle overconstraint involving
bare `A0` through `A6` shorthand versus the seven registered descriptive view names. This classification does not
restore authority, complete unreached stages, validate the artifacts or convert the old process into success.

G11A/G11D read counts and the retained G11E terminal state remain historical facts for later disclosure. V2 cannot
zero, merge, rename or omit them.

## V2 is genuinely versioned

G11F defines a closed, non-compatible identity surface:

```text
old lineage identifier = phase-17g11-output-audit-recovery-v1
old lineage terminal state = consumed failure
new protocol identifier = phase-17g11-terminal-artifact-verification-v2
new claim prefix = G11V2 terminal artifact verification
pure owner = language_mechanics_v4_terminal_verification_v2
execution owner = language_mechanics_v4_terminal_verification_v2_execution
```

The new lineage must not expose a compatibility alias, old function name, generic `G11 success` field or old G11D
recovery wording. All protocol documents, constants, tests, preflight records and terminal evidence must use the V2
identifier exactly.

Permitted success wording is limited to a V2 claim under frozen V2 owner identities. Forbidden wording includes:

```text
G11 passed
G11D recovered
G11E failure was undone
the old audit completed successfully
publisher rerun passed
fixed inputs were replayed or independently revalidated
```

This naming and evidence separation makes the new variable explicit: verifier protocol/owner version changes, while
the publication, experiment, data and old audit outcomes do not.

## V2 cannot become a retry

The retained publication subject remains unchanged:

```text
publisher invocations = 1
publisher source = permanently spent
publisher-local manifest open/read/decode = 1 / 1 / 1
publisher-local development open/read/decode = 1 / 1 / 1
evaluator wrapper calls = 1
internal core evaluations = 2
```

A future V2 process is allowed to be only a separately counted read-only verification subject. It may not:

```text
invoke or import the publisher
reacquire manifest/development
call or replay the evaluator
create, rewrite, rename, replace or delete publication output
change receipt counters
create a second experimental result
claim old G11 recovery or success
```

If V2 eventually executes, its output reads become a third audit round and must be disclosed as such. They cannot be
merged with publisher operations or described as publication exact-once evidence.

The materially different mechanism is frozen before access: full-literal protocol, pure validator owner, separate
read-only execution owner, invented positive/hostile tests, independent checks, anchors, source freezes, metadata-only
preflight and one literal fixed command. No checker logic may be authored or patched after observing fixed bytes.

## Current authorization is documentation/Git only

At committed G11F, the only authorized work is this independent documentation/Git check. G11F does not authorize:

```text
V2 protocol implementation
V2 owner implementation
source/test inspection or modification
receipt/result/failure lstat/open/read/hash
manifest/development access
publisher/study/spent-source access
selection/final access
G12 bridge drafting
```

After G11G is committed, the next action is a separate G11F/G11G decision anchor. Only that committed anchor may make
V2 full-literal protocol authoring eligible. Even the decision anchor grants no fixed artifact access.

## Complete gated topology

G11F supplies the required non-collapsible sequence:

```text
G11F decision
  -> independent G11G check
  -> separate decision anchor

  -> V2 full-literal protocol
  -> independent protocol check
  -> separate protocol anchor

  -> pure V2 validator implementation + invented hostile tests
  -> independent pure-owner check
  -> pure-owner implementation anchor
  -> pure-owner source freeze + independent freeze check

  -> read-only V2 execution-owner implementation + invented filesystem tests
  -> independent execution-owner check
  -> execution-owner implementation anchor
  -> execution-owner source freeze + independent freeze check

  -> metadata-only fixed verification preflight
  -> independent preflight check
  -> separate preflight anchor

  -> exactly one V2 fixed read-only verification process
  -> standalone V2 terminal success or failure record
  -> independent V2 lifecycle and terminal-evidence audit
```

Implementation, independent check, anchor and freeze boundaries cannot be collapsed when doing so would permit oracle
changes after fixed evidence is observed. Draft, staged, tested or unanchored material authorizes no fixed operation.

## Full-literal protocol and owner separation

Before implementation, the V2 protocol must own every exact literal used by stages 1 through 16, including:

```text
receipt/result keys, order, domains and hash chain
expected-three and observed-five input shapes
evaluation_completed observed whole-map equality
replay-signature presence/type/lowercase-64 shape-only boundary
protocol and fixture governance maps and values
all metric, contrast, ablation and length orders
seven full descriptive ablation view names
availability algebra, counts and aggregate hashes
24 gate names/order/types and advancement rule
inventory/schedule literals
privacy traversal and sanitized summary surface
stable acquisition, counts and forbidden capabilities
```

The pure validator receives already admitted bytes and an in-memory acquisition attestation. It has no path,
filesystem, Git, process, network or model capability. The execution owner alone knows the exact registered output
parent and basenames, performs the single bounded acquisition, delegates once to the frozen pure owner and writes
nothing.

No owner may contain fixed-input vocabulary, path override, callback loader, environment override, resume/retry/force
flag, directory listing, publisher/study import or selection/final literal.

## Invented-byte and hostile-test gate

Before fixed access, invented-only tests must prove one complete positive traversal through all 16 stages and hostile
rejection at every stage and capability boundary. In particular they must freeze and test:

```text
the full seven descriptive ablation names, not bare A0-A6
expected-three/observed-five projection
evaluation_completed observed-map equality
replay signature shape/placement without fixed inputs
stable one-lstat/one-open/one-read acquisition
all governance, order, algebra, gate, digest, schedule and privacy literals
no local shadow tuple or ad hoc inline oracle
```

Passing invented tests is necessary but not fixed-read authority. Both owners still require implementation records,
independent checks, anchors, source-freeze records and source-freeze checks before fixed preflight drafting.

## Metadata-only preflight and unique fixed process

The later V2 preflight must bind the exact decision/check/anchor, protocol/check/anchor and both owner freeze lineages.
Before its own committed anchor it may use only Git/tree/index/source metadata over its closed allowlist and committed
literal output basenames. It must not lstat, open, read, hash or parse fixed output.

The preflight must define exactly one literal execution command and prove zero capability for manifest/development,
publisher/study, spent/historical owners and selection/final. It must disclose G11A and G11D read rounds plus G11E's
terminal failure.

Invocation authority is consumed at the first output-target operation. A startup that never performs a target
operation creates no evidence, but after the first target operation no crash, checker defect, partial pass or execution
failure restores V2 authority.

## V2 failure is terminal and no automatic V3 exists

G11F authorizes V2 only. If the unique V2 fixed process fails:

```text
preserve bounded terminal evidence
commit a V2 failure record and lifecycle audit
V2 retry/resume = forbidden
old G11 recovery = forbidden
research route = blocked
automatic V3 = unauthorized
```

A V3 would require new user authority and a materially different research design. It cannot arise from another checker
correction, document amendment or inferred permission.

This stopping rule is essential: without it, repeated verifier versioning after each observed failure would erase the
meaning of consumed authority and permit post-outcome oracle fitting.

## G12 bridge remains forbidden

Even a V2 pass creates only versioned terminal-verification evidence, not old G11 success. G12 remains unauthorized
until all of the following exist:

```text
committed V2 terminal success record
passing independent V2 lifecycle-completion audit
separate versioned G12 bridge decision admitting V2 as alternate evidence
independent bridge check
separate committed bridge anchor
```

The bridge must preserve G11A/G11E failures, all three audit-read rounds and the replay-signature shape-only limitation.
G11F/G11G neither draft nor decide the bridge outcome. Selection/final remain sealed regardless of V2 status.

## Source, data, schema, and scientific non-changes

G11F is documentation-only:

```text
source/test/data/context/spec changes = 0 / 0 / 0 / 0 / 0
publication artifact changes = 0
manifest/development identity changes = 0
treatment/candidate changes = 0
threshold/seed/bootstrap/statistic changes = 0
A0-A6 definition changes = 0
24 development-gate changes = 0
receipt/result schema or signature changes = 0
publisher/evaluator source or behavior changes = 0
selection/final sealing changes = 0
```

The independent variable is the prospective verifier version only. G11F does not claim the current artifacts will pass
V2 and does not prove that future owners can be implemented without defects.

## Allowed checks and zero-access declaration

Allowed G11G operations were limited to:

```text
Git commit/parent/path/blob identity queries for exact G11D/G11E/G11F documents
Git ancestry queries for the exact G11D -> G11E -> G11F chain
content reads of the exact committed G11D/G11E/G11F research documents
whitespace and Markdown-fence checks over this exact G11G document
exact-path status query for G11G only
```

Observed G11G capability counts:

```text
receipt/mechanics-result/failure-target lstat/open/read/hash = 0 / 0 / 0 / 0
manifest/development lstat/open/read/hash = 0 / 0 / 0 / 0
publisher/study source open/import/call = 0 / 0 / 0
spent source or historical reader access = 0 / 0
selection/final operations = 0 / 0
code/test execution = 0 / 0
source/test/data/context/spec changes = 0 / 0 / 0 / 0 / 0
context additions = 0
staging/commits = 0 / 0
```

This document contains no artifact bytes, raw JSON, fixed-input identity values, metric rows, fixture/candidate text,
chat, private identifier, prompt, URL, secret, search evidence or model output.

## Findings, limitations, and next gate

```text
G11F parent and one-path ownership = pass
G11D/G11E/G11F document identities = pass
G11D -> G11E -> G11F direct lineage = pass
old G11D/E terminal preservation = pass
V2 genuine version boundary = pass
V2 disguised-retry prohibition = pass
current doc/Git-only authority = pass
complete decision/protocol/owner/freeze/preflight/execution topology = pass
V2 failure blocks route = pass
automatic V3 prohibition = pass
G12 bridge remains forbidden = pass
source/data/schema/gate non-change = pass
clarification required = false
```

This check validates documentation and authorization topology only. It proves neither V2 implementation correctness
nor current artifact validity. No later phase may cite G11G as source, output or fixed-read authority.

Next gate after G11G is committed:

```text
authorized = create and commit a separate G11F/G11G decision anchor using documentation and Git identities only
not yet authorized = V2 protocol authoring until that anchor exists
forbidden = source implementation, tests, artifact access, fixed inputs and G12 bridge
```

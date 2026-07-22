# Phase-17G11H V4 development versioned-recovery decision anchor

## Anchor decision

This standalone documentation anchor adopts the committed Phase-17G11F versioned-recovery decision and the committed
Phase-17G11G independent check as the sole authorization baseline for the next phase.

```text
G11F decision = allow one genuinely versioned V2 verification research lineage
G11G independent-check decision = pass without clarification or repair
G11F/G11G draft or staged state = no new authority
committed G11H anchor = V2 full-literal protocol document drafting becomes eligible
```

The anchor does not reopen or repair the old G11 audit lineage. It does not authorize V2 owner source, tests, source
freeze, preflight, receipt/result/failure-target access, fixed inputs, publisher/study operations, selection/final or
G12. Its only prospective authorization is creation of the standalone V2 full-literal protocol document after G11H is
committed.

## Goal, hypothesis, and scope

Goal:

```text
create a stable post-check commit boundary from which the research may specify every V2 terminal-verification literal
before any verifier owner, test or fixed-output capability exists
```

Hypothesis:

```text
anchoring the decision separately from the protocol prevents the V2 oracle from being authored against fixed bytes,
while preserving old terminal failures and requiring protocol completeness before implementation begins
```

Scope includes only exact committed G11F/G11G research documents, their Git identities and direct ancestry, this new
anchor and the next protocol-document authorization boundary. It excludes all runtime artifacts, fixed data, executable
source, tests, task context and downstream role work.

## Committed decision lineage

```text
G11F versioned-recovery decision commit = 4d2f32cf0c02a37b923eee440d89f42a5433ccb4
G11F parent = 62608b8bfab6a3cacaee44b2038013ada3e51275
G11F document Git blob = f98ddeb6c3e95e2705db060cbb6b8d5692569613
G11F changed paths = exactly one added decision research document

G11G independent-check commit = 868da2ebdb6a8b22bd29721c1d4a1d2325037fb9
G11G parent = 4d2f32cf0c02a37b923eee440d89f42a5433ccb4
G11G document Git blob = a0f99cbe433552a817d1639ef1a51a0f3c641ea1
G11G changed paths = exactly one added independent-check research document

G11F -> G11G direct lineage = pass
G11F review diff recorded by G11G = 0
G11G clarification required = false
```

G11F is committed after the retained terminal G11E failure. G11G is its direct child and did not edit G11F. The
decision/check sequence therefore preserves the terminal evidence rather than inserting new authority before it.

G11H does not prewrite, predict or reserve its own commit or Git blob. Its future identity may be copied only after an
accepted commit containing this exact standalone document exists and Git independently reports that identity.

The G11H candidate and future anchor commit must contain exactly one changed path:

```text
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11h-v4-development-versioned-recovery-decision-anchor.md
```

No context, code, test, data, spec or unrelated worktree path may be staged with the anchor.

## Anchored old-lineage terminal state

The following G11D/G11E state is permanent and is inherited through accepted G11F/G11G:

```text
old lineage identifier = phase-17g11-output-audit-recovery-v1
G11D recovery authority = consumed permanently
G11E terminal failure = retained permanently
old G11D retry/resume/replacement = forbidden
old G11 success evidence = forbidden permanently
G12 under the old G11 success gate = unauthorized
```

The G11E checker-oracle classification does not restore authority, finish unreached stages or validate artifacts. G11H
does not claim that the old audit passed, that its failure was undone or that the immutable outputs are valid.

Historical publication and fixed-input subjects remain unchanged:

```text
publisher invocations = 1
publisher source = permanently spent
publisher-local fixed-input counts = unchanged
new manifest/development access = 0
new evaluator replay = 0
```

## Anchored V2 identity boundary

The only permitted prospective verification lineage is:

```text
protocol identifier = phase-17g11-terminal-artifact-verification-v2
claim prefix = G11V2 terminal artifact verification
pure owner name = language_mechanics_v4_terminal_verification_v2
execution owner name = language_mechanics_v4_terminal_verification_v2_execution
```

These names are reserved as future protocol literals, not current implementation authority. No compatibility alias,
generic `G11 success` field, old G11D recovery name or unversioned terminal-verification claim is permitted.

Allowed future success wording remains limited to a V2 claim under frozen V2 owner identities. Forbidden wording
remains:

```text
G11 passed
G11D recovered
G11E failure was undone
the old audit completed successfully
publisher rerun passed
fixed inputs were replayed or independently revalidated
```

## Exact authorization transition

Before the G11H anchor commit exists:

```text
V2 protocol drafting = unauthorized
V2 protocol-literal acquisition = unauthorized
V2 owner source/test work = unauthorized
fixed artifact access = unauthorized
G12 work = unauthorized
```

After the accepted G11H anchor commit exists:

```text
authorized = draft one standalone V2 full-literal protocol research document
authorized evidence inputs = committed research/protocol documents and Git document identities only
not authorized = owner source, owner tests, implementation, source freeze or preflight
not authorized = receipt/result/failure-target/fixed-input access
not authorized = publisher/study/spent-source/selection/final access
not authorized = G12 bridge or downstream advancement
```

The anchor commit creates eligibility to author protocol prose; it does not validate any protocol draft and does not
grant implementation capability. A draft or staged protocol document also grants no further authority.

## Required next-phase sequence

The only allowed next topology is:

```text
1. committed G11H decision anchor
2. draft one standalone V2 full-literal protocol document
3. commit the accepted V2 protocol document
4. independently check the committed protocol using documentation and Git identities only
5. commit the independent protocol-check record
6. create and commit a separate V2 protocol documentation anchor
```

Before step 6 is committed:

```text
pure-owner implementation = unauthorized
execution-owner implementation = unauthorized
source/test inspection or modification = unauthorized
invented-byte test implementation = unauthorized
fixed preflight drafting = unauthorized
artifact/fixed-input access = unauthorized
```

The future protocol anchor, not G11H, must decide the exact authorization boundary for pure-owner implementation. No
implementation/check/anchor/freeze phase may be collapsed into protocol drafting or protocol review.

## V2 full-literal protocol ownership requirement

The next protocol must be the single normative owner of every expected literal used by verification stages 1 through
16. It may bind existing committed research evidence, but it must not derive expected values from output artifacts,
runtime discovery, checker shorthand, source implementation or invented local aliases.

The protocol must assign each literal group a unique stable name and exact type/order contract. Later implementations
must reference that owner rather than restating shadow tuples or reconstructing values.

## Stage 1 through stage 16 literal coverage

The protocol must contain an explicit stage table in exact execution order. At minimum it must own:

### Stage 1: stable parent and failure-target state

```text
exact registered output parent semantics
exact three registered basename roles
stable no-follow parent descriptor requirements
one exact failure-basename lstat and required absence
no directory listing, neighbor discovery or future-path derivation
```

### Stage 2: receipt/result acquisition and identity

```text
regular-file, mode-0644, single-link and positive-size requirements
directory-entry/open-fd device and inode equality
pre-read/post-read mode, link, device, inode and size stability
one bounded open/read per artifact
exact admitted-length, SHA-256 and Git-blob rules
same in-memory bytes reused by every later stage
```

### Stage 3: capability absence

```text
publisher/study module absence before and after validation
canonical-owner-only project import allowance
zero fixed-input, Git, subprocess, network, model and future-role capability
```

### Stage 4: receipt canonical structure

```text
exact event count and order
exact root/detail keys for each event
canonical LF framing
sequence, previous-line hash, event hash and signature domains
```

### Stage 5: receipt/result binding

```text
exact receipt/result schemas, versions, binding and source-label rules
exact result root keys and canonical signature domain
actual mechanics-result bytes bound to every receipt result-identity occurrence
```

### Stage 6: attempt and governance claims

```text
attempt/execution counts
requested mode and flag literals
initial target-state claims
protocol and fixture governance digest rules
```

### Stage 7: lifecycle counts and summary

```text
exact cumulative publisher operation-count map
exact zero-count and false-claim maps
exact development gate-count and advancement-summary rules
publisher counts separated from audit reads
```

### Stage 8: expected-three versus observed-five binding

```text
exact manifest/development outer role set
expected role exact keys = bytes, sha256, git_blob
observed role exact keys = bytes, sha256, git_blob, schema, replay_signature_sha256
shared-field type/lexical validators
observed shared projection exact equality with expected map
schema and replay-signature extras validated separately
```

### Stage 9: observed whole-map equality

```text
evaluation_completed.input_identities uses the exact observed five-field shape
complete observed-map validation
whole observed-map equality with signed result root input_identities
no whole-map equality against the expected three-field projection
```

### Stage 10: governance maps

```text
exact protocol-governance key set, order, types and committed values
exact fixture-governance key set, order, types and committed values
missing, extra, swapped, malformed and subclass rejection
```

### Stage 11: all registered order literals

```text
full condition order
full soft-metric order
full hard-metric order
exact typed-support metric
full contrast order
full descriptive seven-item ablation order
full length-band order
exact aggregate map-key order rules
```

The ablation literal must contain all seven registered descriptive view names in exact order. Bare `A0` through `A6`,
prefix extraction, suffix removal, label slicing or reconstructed shorthand is forbidden. The next protocol document
must state the full values directly and cite their committed research provenance.

### Stage 12: availability and aggregate algebra

```text
exact A0-A6 availability envelopes
case/group/session/candidate count rules
complete-case and removed-control semantics
aggregate section key sets and SHA-256 summary rules
```

### Stage 13: development gates

```text
all 24 gate names in exact order
exact value types and truth rules
terminal advancement claim algebra
no threshold, statistic or gate change
```

### Stage 14: inventory and schedules

```text
exact inventory-digest key sets and shapes
exact frozen schedule literals and count constraints
no selection/final inventory or identity exposure
```

### Stage 15: privacy and sanitized output

```text
complete recursive privacy traversal
exact prohibited content classes
exact allowed aggregate labels and bounded identities
no raw artifact, fixture, candidate, prompt, chat, private identifier, URL, secret or search evidence
```

### Stage 16: terminal decision

```text
exact complete-pass conjunction across stages 1-15
exact bounded failure-code surface
exact sanitized success/failure summary keys
partial-pass and unreached-stage handling
no old G11 success or G12 claim
```

## Replay-signature and evidence limitation

The protocol must retain the no-fixed-input replay boundary:

```text
replay_signature_sha256 presence and exact placement = verifiable
exact built-in string and lowercase-64 lexical shape = verifiable
coverage by canonical signed result and observed-map equality = verifiable
independent replay-signature recomputation = forbidden without fixed inputs
```

No protocol wording may imply manifest/development reacquisition, evaluator replay or fixed-input revalidation.

## Capability and acquisition contract

The full-literal protocol must separately define future pure-validator and execution-owner capabilities without creating
either owner.

Pure validator future contract:

```text
bytes plus in-memory acquisition attestation input only
no path/filesystem/Git/process/network/model capability
no publisher or study/evaluator import
no fixed-input or future-role vocabulary
typed bounded terminal decision only
```

Execution owner future contract:

```text
sole artifact reader under a later committed preflight
one stable parent descriptor
one failure-basename lstat
one receipt open/read
one result open/read
one call to frozen pure validator
zero artifact writes, retries, resumes, overrides or discovery
```

The protocol must state that these are future implementation requirements, not authority granted by protocol prose.

## Privacy and sanitized-claim contract

The protocol must define exact allowable V2 evidence wording:

```text
allowed claim prefix = G11V2 terminal artifact verification
old G11 success claim = forbidden
G11D/E terminal state = always retained
publisher count = one and source spent
fixed-input replay/revalidation claim = forbidden
selection/final status = sealed
G12 status = unauthorized until a separately gated bridge
```

It must define sanitized status output and research-record fields before implementation. Raw receipt/result bytes,
artifact-contained input identities, governance leaves, metrics, fixture/candidate content, prompt/chat/private data,
URLs, secrets, search evidence and model output must never be printed or copied into research records.

## Scientific non-change boundary

The protocol may change only the verifier protocol version. It must freeze these non-changes:

```text
publication artifacts = unchanged
manifest/development data and identities = unchanged
treatments/candidates = unchanged
thresholds/seeds/bootstrap/statistics = unchanged
A0-A6 scientific definitions = unchanged
24 development gates = unchanged
receipt/result schemas and signatures = unchanged
publisher/evaluator source and behavior = unchanged
selection/final sealing = unchanged
```

The V2 protocol cannot repair an artifact, select a favorable interpretation or add a gate exception.

## Implementation changes and non-changes

Current G11H candidate change:

```text
new standalone decision-anchor research document = 1
```

Explicit current non-changes:

```text
source/test/data/context/spec changes = 0 / 0 / 0 / 0 / 0
receipt/result/failure-target operations = 0
manifest/development operations = 0
publisher/study/spent-source operations = 0
selection/final operations = 0
staging/commit operations = 0 / 0
```

## Privacy, safety, observability, and rollback

G11H uses only exact committed G11F/G11G research-document content and Git document identities. It contains no artifact
bytes, raw JSON, fixed-input identity values, metric rows, fixture/candidate text, chat, private identifier, prompt, URL,
secret, search evidence or model output.

No session-global path/stat-zero claim is made because Git metadata commands may enumerate or stat paths internally.
Direct artifact, fixed-input, source, code, test and future-role access remains zero.

Before G11H is committed, rollback is deletion or rejection of only this uncommitted anchor candidate. The exact
committed rollback point is G11G:

```text
868da2ebdb6a8b22bd29721c1d4a1d2325037fb9
```

After G11H is committed, a rejected or failed protocol draft returns to the committed anchor with no implementation or
artifact authority. Rollback never means deleting, replacing, regenerating or republishing any artifact.

## Verification and limitations

Allowed documentation/Git checks for G11H establish:

```text
G11F commit/parent/blob/one-path ownership = pass
G11G commit/parent/blob/one-path ownership = pass
G11F -> G11G direct lineage = pass
G11F review diff = 0
G11G decision = pass without clarification
G11D/E terminal and old G11-success prohibition = retained
current owner/source/test/artifact/G12 authority = false
```

This anchor does not prove protocol completeness, owner implementability or artifact validity. The future independent
protocol check must compare every stage literal to committed research provenance and reject omission, ambiguity,
shorthand, local reconstruction or unauthorized capability.

## Current status and next gate

```text
G11H anchor commit/blob = pending / pending
V2 protocol drafting now = unauthorized
V2 protocol drafting after G11H commit = authorized
V2 owner source/test work = unauthorized
artifact/fixed-input access = unauthorized
old G11 success = forbidden
G12 = unauthorized
```

After this document passes doc-only checks, the next action is review and commit of G11H as a standalone one-path
anchor. Only then may one standalone V2 full-literal protocol document be drafted. That protocol must be committed,
independently checked and separately anchored before any owner implementation becomes eligible.

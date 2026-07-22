# Phase-17G11D V4 development output-audit recovery documentation anchor

## Anchor decision

This standalone document anchors the committed Phase-17G11A retained audit failure, the committed Phase-17G11B
read-recovery protocol correction and the committed Phase-17G11C independent acceptance. The lineage is linear,
documentation-only and complete enough to authorize one corrected read-only output audit after, and only after, this
anchor itself is committed.

```text
G11A retained failure = anchored
G11B recovery correction = anchored
G11C independent-check decision = pass without clarification
anchor draft existence = no runtime authority
anchor staged existence = no runtime authority
anchor committed existence = exactly one corrected read-only audit process authorized
```

The authorization is narrow. It does not authorize another publisher invocation, fixed-input acquisition, evaluator
replay, publisher/study import, source inspection, artifact mutation or future-role access. The future audit must obey
the exact G11B/G11C capability envelope and complete validation order from its first check.

## Goal, hypothesis, and scope

Goal:

```text
create a stable post-check commit boundary from which one complete corrected audit may inspect the immutable V4
development receipt and mechanics result without weakening publication or fixed-input exact-once guarantees
```

Hypothesis:

```text
a separate documentation anchor can safely convert the independently accepted recovery protocol into one-time audit
authority while keeping the earlier failure, both audit rounds, all forbidden capabilities and downstream gates
explicitly visible
```

Scope includes only exact committed G11A/G11B/G11C documentation, their Git identities and ancestry, this new anchor,
and one context route for each G11A through G11D in each Trellis context file. It excludes receipt/result/failure
inspection, manifest/development access, publisher/evaluator execution or import, source/test review, sealed roles and
scientific-result interpretation.

## Anchored committed lineage

```text
G11A retained audit-failure commit = ff2d2f3eb2d3778004903dc3cf17282c21023037
G11A document Git blob = 3453b6288566a6a559324e36dc4386838f2ea9d3

G11B recovery-correction commit = f03cb66446b89c49af88af807494aceffb81f455
G11B parent = ff2d2f3eb2d3778004903dc3cf17282c21023037
G11B document Git blob = 2b9b85a4a67a443a25d869616245df8de71d040a
G11B changed paths = exactly one added recovery-correction research document

G11C independent-check commit = d7b11c42ce76540b08a76efc3cbb67478260af82
G11C parent = f03cb66446b89c49af88af807494aceffb81f455
G11C document Git blob = 5b240b4a2cc4f93c2ae493812ddc2638e687739d
G11C changed paths = exactly one added independent-check research document

pre-anchor HEAD = d7b11c42ce76540b08a76efc3cbb67478260af82
G11A -> G11B ancestry = pass
G11B -> G11C ancestry = pass
```

G11D does not prewrite, predict or reserve its own commit or Git blob. The future anchor identity is the first accepted
commit containing this exact document and the accepted context routing described below. A later record may copy that
identity only after the commit exists and has been independently obtained from Git.

The anchor candidate and future commit path set is exactly:

```text
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11d-v4-development-output-audit-recovery-anchor.md
.trellis/tasks/07-20-language-mechanics-v3/implement.jsonl
.trellis/tasks/07-20-language-mechanics-v3/check.jsonl
```

No unrelated tracked or untracked worktree path may be staged into the anchor commit. The post-commit check must require
those three changed paths exactly, obtain the new G11D blob from the committed tree and confirm parent
`d7b11c42ce76540b08a76efc3cbb67478260af82` before any audit operation.

## Retained G11A stop boundary

The publisher completed its unique invocation before G11A and its source is permanently spent. G11A then performed the
first bounded output audit:

```text
receipt open/read = 1 / 1
mechanics result open/read = 1 / 1
failure basename lstat = 1, absent
manifest/development open/read = 0 / 0
publisher/study import/call/source open = 0
selection/final access = 0
```

That process stopped at:

```text
G11_VALIDATION_FAILED:attempt_input_binding
```

The stop was a checker-oracle overconstraint, not an artifact finding. G11A did not complete the later governance,
order, availability, aggregate, gate, digest, schedule and privacy checks. This anchor preserves those unreached checks
as unreached and does not convert any earlier bounded pass into complete G11 success evidence.

G10A1 also remains outside publisher receipt counts:

```text
G10A1 fixed worktree content open/hash = unknown, not proven zero
session-global first-ever read-after-receipt claim = unavailable
publisher receipt counts = transaction-local only
```

## Anchored expected-three versus observed-five oracle

For each exact role `manifest` and `development`, the future corrected audit must require:

```text
expected role map exact keys = bytes, sha256, git_blob
observed role map exact keys = bytes, sha256, git_blob, schema, replay_signature_sha256
```

The closed validation rule is:

1. Require the outer role set to be exactly `manifest` and `development`.
2. Require exact built-in maps and exact three-key/five-key role shapes.
3. Validate expected and observed shared fields independently under the committed type and lexical rules.
4. Project each observed role onto `bytes/sha256/git_blob`.
5. Require that exact projection to equal the corresponding expected role map.
6. Validate observed `schema` and `replay_signature_sha256` separately.

```text
SHARED = (bytes, sha256, git_blob)
project(observed[role], SHARED) == expected[role]
whole expected-map == whole observed-map = forbidden oracle
permissive subset acceptance with unvalidated extras = forbidden oracle
```

Missing, extra, swapped or malformed roles/fields, subclass substitution, shared-field mismatch and invalid observed
extras must fail closed.

## Anchored `evaluation_completed` observed equality

`evaluation_completed.details.input_identities` is an observed five-field projection. The future audit must require it
to:

```text
have the exact observed outer roles and exact five-field role maps
pass the complete observed-map validator
equal the signed mechanics-result root input_identities as a whole observed map
```

It must not be compared as a whole dictionary to the three-field
`attempt_started.details.expected_input_identities`. The receipt summary and signed result must agree on every shared
and extra observed field.

## Anchored replay-signature boundary

Because the recovery process cannot reacquire manifest/development bytes or replay evaluation,
`replay_signature_sha256` validation is limited to:

```text
exact field presence and placement
exact built-in string type
exact lowercase 64-hex lexical shape
coverage by canonical signed-result validation
coverage by evaluation_completed observed whole-map equality
```

The corrected audit must not claim that it recomputed, reproduced or independently verified the fixed-input replay
signature. Mechanics-result artifact identity is separate: it is computed from the admitted result bytes and must bind
all three receipt result-identity occurrences.

## Commit-gated one-process authority

The authorization topology is now:

```text
committed G11A retained failure
  -> committed G11B recovery correction
  -> committed G11C independent check
  -> commit accepted G11D anchor plus context routing
  -> exactly one corrected read-only audit process from its first check
```

Before the G11D commit exists:

```text
receipt reread authorized = false
mechanics-result reread authorized = false
failure-basename recheck authorized = false
corrected audit execution authorized = false
```

After the G11D commit exists:

```text
corrected audit process count authorized = exactly 1
same-process G11A resume = forbidden
partial audit resume = forbidden
diagnostic audit retry = forbidden
checker-development reread = forbidden
```

The future process consumes its sole authority when it first performs the authorized failure-basename lstat or opens
either authorized output artifact, whichever occurs first. A process startup that performs no output target operation
does not create evidence, but any output target operation begins and consumes the recovery transaction. No exception,
crash, checker defect or partial pass restores the authority.

## Anchored capability envelope

The single corrected audit process may perform only:

```text
failure exact basename lstat = 1, required absent
receipt open/read = 1 / 1
mechanics-result open/read = 1 / 1
canonical V2 owner import = allowed only for the canonical primitives already used by G11A
standard-library in-memory validation = allowed
```

It must perform zero:

```text
publisher invocation/import/call/source open
study/evaluator import/call/source open
manifest/development stat/open/read/hash/decode
fixed-input acquisition or evaluator replay
spent fixture-publisher or historical-reader access
artifact-regression import/call/source open
receipt/result/failure write/rewrite/rename/delete/replace
directory listing, broad discovery or neighboring basename derivation
selection/final/future path construction, stat, identity lookup, open or read
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess activity
```

Publisher and study modules must be absent from `sys.modules` before artifact validation and after the terminal audit
decision. The canonical owner allowance cannot be widened to a publisher, study, historical reader, regression owner or
path-discovery helper.

## Anchored stable acquisition contract

The future process must open the already-known output parent through one stable no-follow directory descriptor. For each
of the two output files it must:

1. Query the exact known basename through the stable descriptor without following links.
2. Open the exact basename once with no-follow semantics.
3. Require regular file, mode `0644`, one link and positive size.
4. Require directory-entry and opened-fd device/inode equality.
5. Require pre-read/post-read mode, link, device, inode and size stability.
6. Perform exactly one bounded `os.read` and require exact admitted length.
7. Compute one SHA-256 and one Git blob from the same admitted in-memory bytes.
8. Reuse only those bytes and identities for every later semantic check and evidence record.

The process may not reopen either file. Any mode, link, inode, size, read-length, hash, Git-blob, receipt-binding or
failure-target mismatch stops the process, preserves bounded evidence and consumes recovery authority.

## Anchored complete validation order

The corrected audit starts from the beginning and follows the G11B/G11C order exactly:

```text
1. stable parent and exact failure-basename absence
2. stable receipt/result acquisition and in-memory identities
3. publisher/study capability-absence assertions
4. canonical receipt framing, event order, exact keys, hash chain and signatures
5. receipt/result source, schema, binding and actual mechanics-result identity
6. attempt, execution, requested-mode/flag and initial-target claims
7. cumulative operation counts, zero counts and false claims
8. expected-three/shared/observed-five input-identity binding
9. evaluation_completed observed equality with signed result root
10. exact protocol and fixture governance maps
11. condition, soft, hard, support, contrast, ablation and length orders
12. A0-A6 availability algebra and aggregate-section SHA-256 summary
13. complete exact 24-key gate map and terminal advancement claim
14. inventory-digest shape and frozen schedule literals
15. aggregate privacy traversal and sanitized output-boundary checks
16. final complete-audit decision and bounded summary
```

No G11A pass permits skipping a step. No failure point permits continuing with a second process. A partial audit cannot
create G11 success evidence or authorize a downstream role.

## Anchored two-audit accounting

Observed G11A audit:

```text
receipt open/read = 1 / 1
mechanics-result open/read = 1 / 1
failure-basename lstat = 1
```

Authorized corrected audit:

```text
receipt open/read = 1 / 1
mechanics-result open/read = 1 / 1
failure-basename lstat = 1
```

If the corrected audit executes, later lifecycle evidence must disclose:

```text
cross-audit receipt opens/reads = 2 / 2
cross-audit mechanics-result opens/reads = 2 / 2
cross-audit failure-basename lstats = 2
lifecycle-wide artifact audit read exact-once claim = false
```

These audit counts remain separate from unchanged publisher-transaction counts:

```text
publisher invocations = 1
publisher-local manifest open/read/decode = 1 / 1 / 1
publisher-local development open/read/decode = 1 / 1 / 1
evaluator wrapper calls = 1
internal core evaluations = 2
```

No record may merge the subjects, describe the outputs as read exactly once across the lifecycle, or convert G10A1
unknown into zero.

## Failure consumption and success gates

If the corrected audit fails at any step:

```text
receipt/mechanics artifacts remain unchanged
bounded sanitized failure evidence is retained in a new standalone document
recovery authority = consumed
publisher retry = forbidden
corrected-audit retry/resume = forbidden
G11 success evidence = forbidden
G12 = unauthorized
```

If all sixteen validation stages pass:

```text
create one standalone G11 success evidence document
record both audit rounds and retained G10A/G11A disclosures
commit G11 success evidence before any downstream authorization
G12 remains unauthorized until the committed success is independently admitted by the next gate
```

Publisher stdout, a partial pass, an uncommitted success draft or artifact existence cannot advance the lifecycle.
Selection and final remain sealed under both success and failure outcomes.

## Baseline, variable, feature groups, and conditions

Baseline:

```text
one completed and permanently spent publisher transaction
immutable receipt/result retained
one stopped G11A audit with incomplete downstream checks
committed G11B correction and committed G11C independent pass
```

Independent variable anchored here:

```text
commit-gated authority for one corrected output-audit process
```

Controlled feature groups:

```text
manifest/development bytes and identities
publisher/evaluator labels and frozen provenance
receipt/result schemas, domains, signatures and event order
operation-count, zero-count and false-claim maps
metrics, statistics, bootstrap and aggregate hashes
A0-A6 availability definitions and exact 24 development gates
selection/final sealing and role-advancement gates
publisher CLI/API and unique-invocation rule
```

No treatment, prompt, candidate, threshold, seed, model, search, runtime, schema or future-role condition changes.

## Context routing contract

The anchor commit must route each lifecycle document exactly once in both Trellis contexts:

```text
G11A implement/check occurrences = 1 / 1
G11B implement/check occurrences = 1 / 1
G11C implement/check occurrences = 1 / 1
G11D implement/check occurrences = 1 / 1
seed _example rows = 0 / 0
implement/check total rows = 152 / 152
```

G11A supplies retained failure and unreached-check context. G11B supplies the normative recovery contract. G11C
supplies independent acceptance and clarification-free boundaries. G11D supplies the commit gate and one-process
authorization. Context routing is for future agent instruction only and does not itself inspect or authorize artifacts
before the anchor commit.

## Implementation changes and non-changes

Changes in the G11D candidate:

```text
new standalone anchor document = 1
implement context seed removal/additions = 1 / 4
check context seed removal/additions = 1 / 4
net context rows per file = +3
```

Explicit non-changes:

```text
source/test/data changes = 0 / 0 / 0
receipt/result/failure changes = 0 / 0 / 0
schema/domain/binding changes = 0 / 0 / 0
metric/statistic/bootstrap changes = 0 / 0 / 0
A0-A6 and 24-gate changes = 0 / 0
publisher/evaluator behavior changes = 0 / 0
spec changes = 0
publisher invocations = 0
```

## Privacy, safety, observability, and rollback

This anchor phase performs no direct receipt/result/failure lstat, open, read, hash or parse; no fixed-input operation;
and no current, frozen, spent or historical publisher/study source access or import. Git status may enumerate paths or
perform metadata stat internally, so no session-global path/stat-zero claim is made.

The document contains committed document identities, bounded counts and protocol labels only. It contains no artifact
bytes, raw JSON, fixed-input identity value, metric row, fixture/candidate text, chat, private identifier, prompt, URL,
secret, search evidence or model output.

Rollback before the anchor commit is deletion or rejection of only the uncommitted G11D/context candidate while
retaining committed G11A/G11B/G11C unchanged. Rollback never means deleting, replacing, regenerating or rerunning the
publication artifacts. The exact pre-anchor rollback point is:

```text
d7b11c42ce76540b08a76efc3cbb67478260af82
```

## Verification, limitations, and next gate

Allowed Git/document/context checks for this phase must verify:

```text
G11A/G11B/G11C exact commit, parent, blob and one-path ownership
linear G11A -> G11B -> G11C ancestry
G11D does not prewrite its own identity
expected-three/observed-five projection is exact
evaluation_completed observed whole-map equality is retained
replay-signature validation remains shape/placement only
one-open/one-read stable acquisition is retained
two-audit totals and publisher counts remain separate
failure consumes recovery authority
G11 success and G12 gates remain closed
source/data/schema/gates remain unchanged
G11A/G11B/G11C/G11D context uniqueness and 152/152 totals
whitespace and Markdown fences pass
```

Limitations:

- This anchor proves documentation and authorization topology, not artifact validity.
- The future audit has no retry even if a new checker defect appears.
- Replay signatures cannot be recomputed without forbidden fixed-input reacquisition.
- The one-time recovery rule is specific to this V4 development lineage.

Current stopping status:

```text
G11D anchor commit/blob = pending / pending
corrected audit execution = unauthorized until G11D commit
publisher/fixed-input/evaluator replay authority = false / false / false
G11 success evidence = absent
G12 = unauthorized
```

After this candidate passes allowed checks, the next action is review and commit of the G11D anchor/context candidate.
Only that commit authorizes exactly one corrected read-only audit process under the full contract above.

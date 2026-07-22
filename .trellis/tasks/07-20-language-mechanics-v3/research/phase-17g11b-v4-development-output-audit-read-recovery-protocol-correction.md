# Phase-17G11B V4 development output audit read-recovery protocol correction

## Correction decision

Phase-17G11A retained the first V4 development output audit after the unique publisher invocation. That audit opened
and read the immutable receipt and mechanics result once, then stopped at:

```text
G11_VALIDATION_FAILED:attempt_input_binding
```

The failure was caused by a checker oracle that required whole-dictionary equality between a three-field expected
input-identity projection and a five-field observed input-identity projection. Committed protocol evidence assigns
different shapes and different lifecycle meanings to those maps. The assertion therefore establishes neither an
artifact mismatch nor a publisher failure.

This correction selects a bounded read-recovery protocol. It preserves the unique publisher transaction and all
fixed-input exact-once counts, while permitting one new read-only, from-the-beginning audit process only after this
correction, a separate independent check and a separate documentation anchor have all been committed.

```text
publisher invocation retry = permanently forbidden
fixed-input reacquisition = permanently forbidden
same-process continuation from the G11A stop point = forbidden
current correction direct artifact audit/content access = forbidden
post-anchor corrected audit process = conditionally authorized exactly once
```

Phase-17G11A's absolute `artifact reread = forbidden` remains correct for an immediate, uncommitted resume of its
stopped process. This document supersedes that absolute wording only for one later, independently checked and anchored
read-only audit transaction. It does not retroactively claim that G11A completed the checks it did not reach.

## Goal, hypothesis, and scope

Goal:

```text
repair the G11 audit oracle and define a reproducible evidence-recovery path without rerunning publication,
reacquiring fixed inputs, replaying evaluation or weakening artifact validation
```

Hypothesis:

```text
immutable terminal output may be audited by a new read-only process without violating publisher exact-once,
provided the recovery authority is committed in advance, artifact acquisition is tightly bounded, the complete audit
restarts from its first check, and both audit rounds are disclosed rather than collapsed into an exact-once claim
```

Scope is limited to documentation of:

- the corrected expected-versus-observed input-binding oracle;
- the distinction between publisher/fixed-input exact-once and output-evidence audit reads;
- the prerequisite correction/check/anchor sequence;
- one future corrected audit process and its exact capability/count boundary;
- failure preservation, privacy, rollback and the gate for G11 success evidence.

This phase does not directly lstat, open, read, hash, parse or otherwise audit the receipt, mechanics result, failure
target, manifest, development input, selection input or final input. Allowed authoring-session Git status metadata may
enumerate or stat paths, so this correction makes no session-wide artifact-stat-zero claim. It does not open or import
current, frozen, spent or historical publisher/study source. It changes no executable source, tests, data, schema,
gate, task context or spec.

## Committed baseline identities

The correction is based on committed documentation identities only:

```text
reviewed G10/G10B preflight commit = e79296a1b9b97ebf7bd8ca831b6971f9fea7aa75
G10 document Git blob = 6e0a0cf9d25522e4337a965e0c34c802ef565192
G10B document Git blob = 471bffaf9d2f66820e1e8c1aa6f695cd6e82ae98

G11A retained audit-failure commit = ff2d2f3eb2d3778004903dc3cf17282c21023037
G11A parent = e79296a1b9b97ebf7bd8ca831b6971f9fea7aa75
G11A document Git blob = 3453b6288566a6a559324e36dc4386838f2ea9d3
G11A changed paths = exactly one added audit-failure research document

G5C current protocol-correction owner commit = 8fb01ab57cbc576bdec757561d570e18c750bb38
G5C document Git blob = b88d05b4f949f96ae717d2bcbd8ad7524262f2ba
G7 publisher independent-check commit = 4ef96e37e9ecc8da8b57d02d50459068ccb59997
G7 document Git blob = e4da8aff0204a339f91535df8a07c6bd16fa6f98
```

G11B does not prewrite its own future commit or Git blob. Its exact identity may be recorded only after this standalone
document is committed. The later independent check and anchor must each be separate commits with independently verified
document identities.

## Retained publication and first-audit facts

The sole publisher invocation completed before G11A:

```text
publisher CLI stdout = development_publication_passed
publisher CLI exit = 0
publisher source label = 328a29ed55ed53d7f61b8234a4c6955b5a1520f7
reviewed preflight HEAD = e79296a1b9b97ebf7bd8ca831b6971f9fea7aa75
publisher source state = permanently spent
```

The first audit process performed this bounded output acquisition:

```text
receipt opens/reads = 1 / 1
mechanics result opens/reads = 1 / 1
failure basename lstat = 1, absent
manifest/development opens/reads = 0 / 0
publisher/study imports/calls/source opens = 0
fixture publisher/historical reader/artifact regression = 0
selection/final/future access = 0
```

Before stopping, G11A passed receipt framing/signature checks, actual result-identity binding, operation-count checks and
limited result input-identity shape checks described in the retained failure record. It did not reach all aggregate,
gate, availability, schedule, digest and privacy checks. Those earlier passes are retained bounded evidence, not a
substitute for the future complete audit.

The G10A1 disclosure also remains unchanged:

```text
G10A1 fixed worktree content open/hash = unknown, not proven zero
session-global first-ever read-after-receipt claim = unavailable
receipt counters describe publisher-transaction-local operations only
```

## Root cause: two projections were collapsed into one

For each exact role `manifest` and `development`, the receipt attempt event carries a pre-read expected projection:

```text
attempt_started.details.expected_input_identities[role] = {
  bytes,
  sha256,
  git_blob
}
```

The signed mechanics result carries a post-admission observed projection:

```text
result.input_identities[role] = {
  bytes,
  sha256,
  git_blob,
  schema,
  replay_signature_sha256
}
```

The expected projection binds literal committed file identity before publisher-controlled content acquisition. The
observed projection binds the bytes admitted by the evaluator after acquisition and adds the canonical input schema and
replay-signature evidence. Different exact key sets are intentional. Whole-dictionary equality is therefore an invalid
oracle.

G11A used this rejected rule:

```text
attempt_started.details.expected_input_identities == result.input_identities
```

No protocol or committed publisher evidence requires that equality.

## Corrected input-binding oracle

The corrected audit must first require the exact outer role set:

```text
roles = manifest, development
```

For each role, it must then apply all of the following checks in order:

1. Require the expected role record to be an exact built-in map with exact keys
   `bytes/sha256/git_blob`.
2. Require the signed-result observed role record to be an exact built-in map with exact keys
   `bytes/sha256/git_blob/schema/replay_signature_sha256`.
3. Validate the expected shared fields under their committed type and lexical rules: non-bool positive bytes count,
   lowercase SHA-256 and lowercase Git blob identity.
4. Validate the observed shared fields under the same rules.
5. Project the observed role record onto `bytes/sha256/git_blob` and require exact equality with the expected role
   record.
6. Validate the observed `schema` independently against the exact committed schema for that role.
7. Validate `replay_signature_sha256` independently under the committed no-fixed-input G11 surface: exact field
   placement and exact lowercase-64 shape. The audit must not claim to recompute this value without the fixed input
   bytes.

In notation:

```text
SHARED = (bytes, sha256, git_blob)
keys(expected[role]) = SHARED
keys(observed[role]) = SHARED + (schema, replay_signature_sha256)
project(observed[role], SHARED) == expected[role]
observed extras are validated separately, not discarded and not copied into expected
```

The receipt's `evaluation_completed.details.input_identities` is an observed projection, not an expected projection.
It must have the exact signed-result observed shape and must equal the signed mechanics result root
`input_identities` under the complete observed-map validator. It must not be compared to
`attempt_started.details.expected_input_identities` by whole-dictionary equality.

This correction changes only the audit oracle. It does not change receipt bytes, result bytes, publisher behavior,
evaluator behavior, schemas, signature domains, input identities or evidence meaning.

## Exact-once subject correction

The current lineage contains three distinct operation subjects:

| Subject | Exact-once rule | G11B consequence |
| --- | --- | --- |
| publisher invocation/transaction | exactly one, already spent | no retry, import, call or alternate invocation |
| publisher-controlled fixed-input acquisition | transaction-local manifest/development `1/1/1` each | no new fixed-input read, decode, hash or replay |
| read-only terminal-output audit | process-local evidence inspection | one new process may be authorized after correction/check/anchor |

Publisher uniqueness protects the causal production transaction. Fixed-input exact-once protects the experimental
input lifecycle. A read-only audit of already immutable terminal output neither invokes the publisher nor causes another
fixed-input acquisition. Treating every later forensic output read as a publisher retry would make correction of a
checker-only oracle impossible even when output bytes remain untouched.

The distinction does not create general reread authority. The only allowed exception is the single corrected audit
defined here, after all prerequisites are committed. Editor preview, shell inspection, ad hoc parsing, partial resume,
diagnostic retry, historical-reader use and repeated checker development against the artifacts remain forbidden.

## Prerequisite commit and authorization topology

The mandatory sequence is:

```text
1. commit this G11B standalone correction
2. independently check the committed G11B document using documentation and Git identities only
3. commit the independent-check record
4. create and commit a separate documentation anchor for the accepted correction/check lineage
5. run exactly one corrected read-only audit process from its first check
```

Before step 4 is committed:

```text
receipt reread authorized = false
mechanics result reread authorized = false
failure basename recheck authorized = false
corrected audit execution authorized = false
```

The independent check must verify at least:

- the G11A failure and unreached-check disclosures are complete;
- the expected/observed key sets and projection rule match committed protocol evidence;
- observed extras remain independently validated;
- `evaluation_completed.input_identities` is treated as observed evidence;
- publication and fixed-input exact-once are not weakened;
- the future process is exactly one complete audit, not a resume or evaluator replay;
- the capability, count, privacy, failure and advancement boundaries below are closed.

The anchor must name the full committed correction and check identities. It must not access artifacts and must state
that its own commit, not merely its draft existence, is the authorization boundary.

## Corrected audit capability envelope

After the prerequisite anchor commit only, one new standard-library audit process may:

```text
receipt open/read = 1 / 1
mechanics result open/read = 1 / 1
failure exact basename lstat = 1, required absent
canonical V2 owner import = permitted only for canonical parsing/rendering primitives already used by G11A
```

The process must perform zero of each forbidden operation:

```text
publisher invocation/import/call/source open
study/evaluator import/call/source open
manifest/development stat/open/read/hash/decode
fixed-input acquisition or evaluator replay
spent fixture-publisher or historical-reader access
artifact-regression import/call/source open
receipt/result/failure mutation, rewrite, rename, delete or replacement
directory listing or broad artifact discovery
selection/final/future path construction, stat, open, read or identity lookup
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess call
```

The audit must assert publisher and study modules absent from `sys.modules` before and after validation. It may use only
the exact already-known output parent and basenames; it may not derive neighboring or future artifact names.

## Stable artifact acquisition before semantic audit

The corrected process must open the already-known output parent through a stable no-follow directory descriptor. Before
using either artifact semantically, it must establish one in-memory acquisition record per file:

1. Query the exact basename through the stable directory descriptor without following links.
2. Open the exact basename once with no-follow semantics.
3. Require a regular file, mode `0644`, one link and positive size.
4. Require directory-entry and opened-fd device/inode equality.
5. Require pre-read and post-read fd mode, link, device, inode and size stability.
6. Consume the file through exactly one bounded `os.read` call and require byte length equal the admitted size.
7. Compute SHA-256 and Git blob from the admitted in-memory bytes exactly once.
8. Use only those same in-memory bytes and identities for all later checks and the success record.

The mechanics-result bytes identity must then bind all three receipt result-identity occurrences under the committed
actual-artifact validator. Receipt and mechanics-result identity values may be reported only in the later sanitized G11
success evidence after every required audit check passes.

Any mode, link, inode, size, read-length, hash, Git-blob, receipt binding or target-absence mismatch is an artifact
stability failure. The process must preserve the observed bounded evidence, stop immediately and grant no retry.

## Complete restart rule and validation order

The corrected audit is a fresh process, not continuation from `attempt_input_binding`. It must rerun every required
check from the beginning against the two newly admitted in-memory byte strings. It may not rely on a G11A pass to skip
work.

Required high-level order:

```text
1. stable parent and exact failure-basename absence
2. stable receipt/result acquisition and in-memory identities
3. publisher/study capability-absence assertions
4. canonical receipt framing, event order, exact keys, hash chain and signatures
5. receipt/result source, schema, binding and actual mechanics-result identity
6. attempt, execution, requested-mode/flag and initial-target claims
7. cumulative operation counts, zero counts and false claims
8. corrected expected/shared/observed input-identity binding
9. evaluation_completed observed input-identity equality with signed result root
10. exact protocol and fixture governance maps
11. condition, soft, hard, support, contrast, ablation and length orders
12. A0-A6 availability algebra and aggregate-section SHA-256 summary
13. complete exact 24-key gate map and the terminal advancement claim
14. inventory-digest shape and frozen schedule literals
15. aggregate privacy traversal and sanitized output-boundary checks
16. final complete-audit decision and bounded summary
```

Steps 1 through 7 include checks that G11A previously passed. Steps 9 through 15 include checks G11A did not reach. A
failure at any step ends the corrected process and cannot be resumed or rerun. No partial result may be described as a
G11 success.

## Audit-count accounting

The two audit rounds must remain visible as separate subjects.

Observed first audit:

```text
receipt open/read = 1 / 1
mechanics result open/read = 1 / 1
failure basename lstat = 1
```

Conditionally authorized corrected audit:

```text
receipt open/read = 1 / 1
mechanics result open/read = 1 / 1
failure basename lstat = 1
```

If and only if the corrected audit runs, the lifecycle record must disclose the cross-audit totals:

```text
receipt audit opens/reads across both processes = 2 / 2
mechanics-result audit opens/reads across both processes = 2 / 2
failure-basename audit lstats across both processes = 2
artifact audit read exact-once claim = false
```

These counts do not alter the unique publisher transaction's retained counts:

```text
publisher-local manifest open/read/decode = 1 / 1 / 1
publisher-local development open/read/decode = 1 / 1 / 1
evaluator wrapper calls = 1
internal core evaluations = 2
publisher invocations = 1
```

No later record may combine publisher counts and audit counts, call the artifacts “read exactly once” across the full
lifecycle, or convert G10A1 unknown into zero.

## Success, failure, and preservation rules

If the corrected audit fails:

```text
preserve receipt and mechanics result unchanged
preserve the failure basename state as observed
create a new standalone bounded failure record without raw artifact values
publisher retry = forbidden
corrected-audit retry or resume = forbidden
G11 success evidence = forbidden
G12 = unauthorized
```

If every corrected audit check passes:

```text
create one standalone G11 success evidence document
record both audit rounds and all retained G10A/G11A disclosures
commit the G11 success evidence before any downstream authorization
G12 remains unauthorized until that success commit exists and is independently admitted by the next gate
```

The success document may record exact commit/blob and sanitized artifact identities required by the protocol. It must
not contain raw receipt/result bytes, raw input identities beyond explicitly allowed evidence fields, fixture text,
candidate text, prompts, private identifiers, chat content, URLs, search evidence, secrets or model output.

## Baseline, variables, feature groups, and experimental conditions

Baseline:

```text
unique successful publisher transaction
immutable receipt/result retained
G11A stopped at a checker-only projection error
remaining G11 checks not executed
```

Independent variable introduced by this correction:

```text
audit-oracle semantics and post-anchor read-only recovery authority
```

Controlled feature groups:

```text
manifest/development bytes and committed identities
publisher/evaluator source labels and frozen provenance
receipt/result schemas, domains, signatures and event order
operation-count, zero-count and false-claim maps
metrics, statistics, bootstrap, availability algebra and aggregate hashes
A0-A6 definitions and exact 24 development gates
selection/final sealing and all advancement gates
publisher CLI/API and unique-invocation rule
```

Experimental conditions remain development-only. G11B introduces no treatment, prompt, candidate, data, threshold,
seed, model, search, runtime or future-role condition. It changes evidence validation topology only.

## Implementation changes and non-changes

Implementation change in this phase:

```text
new standalone research correction document = 1
```

Explicit non-changes:

```text
source/test/data changes = 0 / 0 / 0
receipt/result/failure changes = 0 / 0 / 0
schema/domain/binding changes = 0 / 0 / 0
metric/statistic/bootstrap changes = 0 / 0 / 0
A0-A6 or 24-gate changes = 0
publisher/evaluator behavior changes = 0 / 0
task-context/spec changes = 0 / 0
publisher invocations = 0
direct artifact audit lstats/opens/reads/hashes in G11B = 0 / 0 / 0 / 0
authoring-session Git-status metadata enumeration/stat = not claimed zero
```

## Privacy, safety, observability, and rollback boundaries

This correction uses only committed documentation, Git document identities and bounded authoring-session Git status
metadata. Git status does not authorize content acquisition, but its possible path enumeration/stat behavior remains
outside zero claims. The document contains no raw chat, private identifier, prompt, URL, secret, fixed-input identity
value, artifact bytes, candidate/fixture text, search evidence or model output.

The future corrected audit must emit only bounded status codes during execution. Raw JSON, hashes, signatures, input
identity values, metric rows and candidate text must not be printed to stdout/stderr. The later success/failure research
record must retain only protocol-authorized identities, aggregate decisions, counts and sanitized findings.

Rollback means stopping at the current documentation state. There is no artifact rollback, because receipt and result
must never be deleted, replaced or regenerated. If this correction or its independent check is rejected, the G11A
failure remains terminal and no reread occurs.

## Verification performed for this correction

Allowed documentation/Git verification established:

```text
G11A commit/blob/parent/one-path ownership = verified
G10 and G10B commit/blob ownership = verified
G5C current document owner/blob = verified
G7 document owner/blob = verified
receipt/result/fixed-input content access = 0
direct receipt/result/failure audit lstat/open/read/hash = 0
authoring-session Git-status metadata stat/enumeration = not claimed zero
spent/current publisher or study source access = 0
```

No test suite, evaluator, publisher, artifact reader, network client or model runtime was executed. Before commit, this
document requires only whitespace, Markdown-fence and scoped Git-status checks. Those checks must not open any runtime
artifact or add task context.

## Known limitations and follow-up questions

- G11A did not retain a complete success identity record, so G11B cannot claim the unreached checks passed.
- The corrected audit can validate the observed replay-signature field's schema/shape and signed placement without fixed
  input bytes; it cannot independently recompute that fixed-input signature and must not imply otherwise.
- The recovery rule is lineage-specific. It does not establish a general permission to reread one-shot experimental
  evidence in other phases.
- A corrected-audit failure consumes the sole recovery authority even when the cause is another checker defect.
- Selection and final roles remain sealed regardless of publisher stdout until the complete corrected audit and all
  subsequent advancement gates are committed.

The independent check must decide whether the no-fixed-input validation of observed extras is sufficiently explicit and
whether the one-process capability envelope is mechanically enforceable without touching source or artifacts. Any
material ambiguity requires a new standalone correction before an anchor; it must not be repaired during execution.

## Stopping rule and next gate

Current status after drafting G11B:

```text
G11B correction commit = pending
G11B document Git blob = pending
independent correction check = pending
correction/check anchor = pending
corrected audit process = unauthorized
receipt/result/failure direct audit/content access in this phase = 0
authoring-session Git-status metadata stat/enumeration = not claimed zero
publisher source = permanently spent
G11 success evidence = absent
G12 = unauthorized
```

The next allowed action after this document passes doc-only checks is committing G11B as a standalone correction. After
that commit, only the separate documentation/Git-identity independent check is authorized. No output artifact may be
accessed until the independent check and the later anchor are both committed.

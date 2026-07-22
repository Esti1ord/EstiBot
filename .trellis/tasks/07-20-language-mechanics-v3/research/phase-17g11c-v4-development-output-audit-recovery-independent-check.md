# Phase-17G11C V4 development output-audit recovery independent check

## Independent-check decision

Committed Phase-17G11B passes this documentation and authorization-topology review without clarification or amendment.
It correctly replaces the invalid whole-map oracle with a shared-field projection rule, preserves the unique publisher
transaction and fixed-input exact-once subjects, and authorizes no output reread until a separate G11C commit and a
later separate documentation anchor are both committed.

```text
G11B independent-check decision = pass
clarification required = false
material checker failure = false
additional failure document required = false
corrected audit execution now = unauthorized
```

G11B's committed bytes were not edited during this check. Its original and final document blobs are therefore
identical:

```text
G11B original committed Git blob = 2b9b85a4a67a443a25d869616245df8de71d040a
G11B final Git blob after independent review = 2b9b85a4a67a443a25d869616245df8de71d040a
G11B clarification diff = 0
```

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether G11B defines one safe and reproducible recovery audit after G11A's checker-only stop,
without accessing output artifacts, fixed inputs, executable owners or future roles
```

Hypothesis:

```text
recovery is protocol-consistent if expected and observed input projections are validated under their distinct shapes,
the complete audit restarts once from the beginning after committed check/anchor authority, and publication/fixed-input
exact-once remains separate from explicitly disclosed output-audit read counts
```

Scope is restricted to exact G11A, committed G11B, G10, G10B, G5C and G7 documents plus their Git identities and
ancestry. This phase does not lstat, open, read, hash, parse or validate receipt/result/failure bytes; access fixed
manifest/development; open current publisher/study source; import any evaluator/publisher; or inspect selection/final.

## Committed baseline identities

```text
reviewed preflight commit = e79296a1b9b97ebf7bd8ca831b6971f9fea7aa75
G10 document Git blob = 6e0a0cf9d25522e4337a965e0c34c802ef565192
G10B document Git blob = 471bffaf9d2f66820e1e8c1aa6f695cd6e82ae98

G11A retained audit-failure commit = ff2d2f3eb2d3778004903dc3cf17282c21023037
G11A parent = e79296a1b9b97ebf7bd8ca831b6971f9fea7aa75
G11A document Git blob = 3453b6288566a6a559324e36dc4386838f2ea9d3

G11B recovery-correction commit = f03cb66446b89c49af88af807494aceffb81f455
G11B parent = ff2d2f3eb2d3778004903dc3cf17282c21023037
G11B document Git blob = 2b9b85a4a67a443a25d869616245df8de71d040a
G11B changed paths = exactly one added recovery-correction research document

G5C protocol-correction owner commit = 8fb01ab57cbc576bdec757561d570e18c750bb38
G5C document Git blob = b88d05b4f949f96ae717d2bcbd8ad7524262f2ba
G7 publisher independent-check commit = 4ef96e37e9ecc8da8b57d02d50459068ccb59997
G7 document Git blob = e4da8aff0204a339f91535df8a07c6bd16fa6f98
```

The reviewed preflight is an ancestor of G11A, and G11A is the direct parent and an ancestor of G11B. The correction is
therefore committed after the retained stop evidence and does not rewrite or hide it. G11C intentionally does not
prewrite its own future commit or blob.

## G11A retained stop and evidence boundary

G11A records that the publisher had already completed its unique invocation and was permanently spent before the first
output audit. That first process performed one bounded receipt read and one bounded mechanics-result read, then stopped
at:

```text
G11_VALIDATION_FAILED:attempt_input_binding
```

The stop was caused by this rejected checker rule:

```text
attempt_started.details.expected_input_identities == signed_result.input_identities
```

G11A did not reach the remaining governance, ordering, availability, gate, digest, schedule and privacy checks. G11B
does not retroactively claim those checks passed. Earlier bounded passes remain evidence of that first process only and
cannot be used to skip work in the future recovery audit.

## Expected-three versus observed-five projection rule

G11B correctly assigns distinct exact shapes to each `manifest` and `development` role.

Pre-read expected projection:

```text
expected[role] exact keys = bytes, sha256, git_blob
```

Post-admission observed projection:

```text
observed[role] exact keys = bytes, sha256, git_blob, schema, replay_signature_sha256
```

The corrected oracle is exact and closed:

1. Require the outer role set to be exactly `manifest` and `development`.
2. Require the expected record to be an exact built-in map with exactly three shared keys.
3. Require the observed record to be an exact built-in map with exactly five keys.
4. Validate both copies of the shared fields under the committed type and lexical rules.
5. Project the observed map onto `bytes/sha256/git_blob` and require exact equality with the expected map.
6. Validate `schema` and `replay_signature_sha256` independently instead of discarding or copying them.

This is neither whole-dictionary equality nor a permissive subset comparison. Extra keys, missing keys, role drift,
subclass substitution, shared-field mismatch or malformed extras must fail.

## `evaluation_completed` observed whole-map equality

G11B explicitly classifies `evaluation_completed.details.input_identities` as observed evidence. It must:

```text
use the exact five-field observed role shape
pass the complete observed-map validator
equal the signed mechanics-result root input_identities as a whole observed map
```

It must not be compared as a whole map to the three-field `attempt_started` expected projection. This closes the G11A
oracle defect without weakening observed evidence: the receipt summary and signed result must agree on every shared and
extra observed field.

## Replay-signature validation boundary

The recovery audit has no authority to reacquire fixed inputs or replay evaluation. G11B therefore correctly limits
`replay_signature_sha256` validation to:

```text
exact field presence and placement in each observed role record
exact built-in string type
exact lowercase 64-hex lexical shape
coverage by the already validated canonical signed result and observed whole-map equality
```

The recovery audit must not claim to recompute or independently reproduce the replay signature without manifest and
development bytes. Actual mechanics-result byte identity is a different subject and remains bound to all three receipt
result-identity occurrences under the committed artifact validator.

## Exact-once subjects remain separate

G11B preserves three distinct subjects:

| Subject | Retained rule | Independent-check result |
| --- | --- | --- |
| Publisher invocation | Exactly one; source already spent | no retry or alternate invocation |
| Publisher-controlled fixed-input acquisition | Manifest/development `1/1/1` each inside the transaction | no new fixed access or evaluator replay |
| Terminal-output audit acquisition | Explicit process-local reads | one future recovery process after check and anchor |

The recovery authority does not modify these retained publisher counts:

```text
publisher invocations = 1
publisher-local manifest open/read/decode = 1 / 1 / 1
publisher-local development open/read/decode = 1 / 1 / 1
evaluator wrapper calls = 1
internal core evaluations = 2
```

No audit read may be described as a publisher retry or added to publisher receipt counters. Conversely, permitting one
bounded output audit must not be used to weaken the one-invocation/no-retry rule or G10A1's retained unknown.

## One future complete audit from the beginning

G11B authorizes no same-process continuation or partial resume. The only possible recovery is one new process after
this sequence is committed:

```text
1. committed G11B correction
2. committed standalone G11C independent check
3. committed separate correction/check documentation anchor
4. exactly one corrected read-only audit process from its first check
```

Before the anchor commit, receipt reread, result reread, failure-basename recheck and corrected audit execution are all
unauthorized. Draft existence or a staged file is not sufficient authority.

The future process must repeat the complete validation order from stable acquisition through final bounded decision.
It cannot rely on G11A passes to skip earlier checks. A stop at any point consumes the recovery authority and cannot be
resumed or rerun, including when the failure is another checker defect.

## Stable acquisition contract

For both already-known output files, the future audit must use one stable no-follow parent descriptor and one complete
in-memory acquisition record per file:

```text
exact basename query through stable dirfd
one no-follow open
regular file / mode 0644 / one link / positive size
directory-entry and opened-fd device/inode equality
pre-read and post-read fd mode/link/device/inode/size stability
one bounded os.read with exact admitted length
one SHA-256 and one Git-blob computation from the admitted in-memory bytes
all later checks reuse only those same bytes and identities
```

The failure basename receives exactly one exact-name lstat and must be absent. Directory listing, broad discovery,
neighbor derivation and future-role path construction remain forbidden. Any acquisition or identity mismatch ends the
sole recovery process without retry.

## Two-audit count disclosure

G11B keeps the first and future audit processes separately visible.

Observed G11A process:

```text
receipt open/read = 1 / 1
mechanics-result open/read = 1 / 1
failure-basename lstat = 1
```

Conditionally authorized recovery process:

```text
receipt open/read = 1 / 1
mechanics-result open/read = 1 / 1
failure-basename lstat = 1
```

If the recovery audit actually runs, later lifecycle evidence must disclose:

```text
cross-audit receipt opens/reads = 2 / 2
cross-audit mechanics-result opens/reads = 2 / 2
cross-audit failure-basename lstats = 2
artifact audit read exact-once claim = false
```

These totals must never be collapsed into publisher-local counters or described as lifecycle-wide artifact read
exact-once.

## Forbidden capability audit

The future recovery envelope explicitly forbids:

```text
publisher invocation/import/call/source open
study/evaluator import/call/source open
manifest/development stat/open/read/hash/decode
fixed-input acquisition or evaluator replay
spent fixture-publisher or historical-reader access
artifact-regression import/call/source open
receipt/result/failure mutation, replacement, rename or deletion
directory listing or broad artifact discovery
selection/final/future path or identity access
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess activity
```

The only project-code import allowed during the future process is the canonical V2 owner for the same canonical
parsing/rendering primitives already used by G11A. Publisher and study modules must be absent from `sys.modules` before
and after validation.

## Failure consumption and advancement gates

If the recovery audit fails, it must preserve bounded evidence, leave artifacts unchanged, create a standalone
sanitized failure record, and permanently forbid:

```text
publisher retry
recovery-audit retry or resume
G11 success evidence
Phase-17G12 advancement
```

If every check passes, one standalone G11 success document may be created. G12 remains unauthorized until that success
evidence is committed and independently admitted by the next gate. Publisher stdout alone, partial validation or draft
success prose cannot advance the lifecycle.

Selection and final remain sealed under either outcome. A successful development audit cannot bypass later G12/G14
and tracked-selection gates.

## Source, data, schema, and scientific non-changes

G11B is a documentation-only correction:

```text
source/test/data changes = 0 / 0 / 0
receipt/result/failure changes = 0 / 0 / 0
schema/domain/binding changes = 0 / 0 / 0
metric/statistic/bootstrap changes = 0 / 0 / 0
A0-A6 changes = 0
24-gate changes = 0
publisher/evaluator behavior changes = 0 / 0
task-context/spec changes = 0 / 0
publisher invocations in G11B/G11C = 0 / 0
```

The only changed variable is audit-oracle semantics plus strictly gated recovery authority. No treatment, prompt,
candidate, threshold, seed, model, search, runtime or future-role condition is introduced.

## Privacy, observability, and rollback

```text
receipt/result/failure direct lstat/open/read/hash in G11C = 0 / 0 / 0 / 0
fixed manifest/development operations in G11C = 0 / 0
current publisher/study source opens or imports = 0 / 0
spent publisher/historical reader access = 0 / 0
selection/final operations = 0 / 0
source/test/context/spec changes in G11C = 0 / 0 / 0 / 0
```

Git status may enumerate paths or perform metadata stat internally, so no session-global artifact-stat-zero claim is
made. No artifact content, fixed identity value, raw JSON, hash, signature, metric row, fixture text, candidate text,
chat, private identifier, prompt, URL, secret, search evidence or model output is recorded here.

Rollback means rejecting G11B/G11C recovery authority and retaining G11A as the terminal audit outcome. It never means
deleting, replacing, regenerating or rerunning publication artifacts. The last committed pre-correction rollback point
is G11A commit `ff2d2f3eb2d3778004903dc3cf17282c21023037`.

## Checks, limitations, and next gate

Allowed document/Git checks produced:

```text
G11B commit/parent/blob/one-path scope = pass
G11A commit/parent/blob = pass
G10/G10B/G5C/G7 document identities = pass
G10 -> G11A -> G11B ancestry = pass
expected-three versus observed-five projection = pass
evaluation_completed observed whole-map equality = pass
replay-signature shape/placement-only boundary = pass
publisher/fixed-input exact-once preservation = pass
one future full audit from start = pass
stable acquisition contract = pass
two-audit disclosure = pass
forbidden capability closure = pass
failure consumes recovery = pass
G11/G12 gate closure = pass
source/data/schema/gate non-change = pass
clarification required = false
```

This review proves protocol consistency, not artifact validity or future checker implementation behavior. The future
audit still must mechanically enforce every count and capability boundary in one process. A failure at execution time
cannot be repaired by reopening the outputs.

Next authorized sequence after G11C is committed:

```text
create and commit a separate G11B/G11C documentation anchor without artifact access
only after that anchor, execute one complete corrected audit process
publisher invocation remains forbidden
artifact access before anchor remains forbidden
G11 success and G12 remain unauthorized
```

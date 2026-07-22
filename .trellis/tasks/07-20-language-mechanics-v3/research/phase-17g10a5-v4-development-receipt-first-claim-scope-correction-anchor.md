# Phase-17G10A5 V4 development receipt-first claim-scope correction anchor

## Anchor decision

This standalone documentation anchor adopts the committed Phase-17G10A3 correction and its committed Phase-17G10A4
independent check as the normative baseline for the next corrected Phase-17G10 preflight.

```text
G10A3 correction decision = transaction-local receipt-first claim
G10A4 independent-check decision = pass without clarification or amendment
anchored receipt-first claim = first authorized publisher-controlled worktree content operation follows durable attempt_started
session-global / first-ever claim = permanently retired for the current lineage
```

The anchor changes no executable behavior and creates no result evidence. It does not authorize fixed-input content
access, publisher invocation, output creation, selection/final access or any scientific conclusion. Once this document
is committed as its own doc-only commit, the next authorized phase is drafting the corrected split-allowlist G10
preflight and nothing later in the lifecycle.

## Goal, hypothesis and scope

Goal:

```text
create a stable, independently checked documentation baseline after the G10A1 observability failure
so that corrected G10 can refer to committed claim boundaries without circular or retrospective assertions
```

Hypothesis:

```text
a separate post-check anchor can make the corrected claim topology durable while preserving current identities,
unknown observability, publisher exact-once constraints and all later role gates
```

Scope is limited to anchoring committed G10A3/G10A4 conclusions. The phase performs no fixed-data inspection, source or
test review, schema change, runtime execution, model evaluation, result interpretation or sealed-role operation.

## Committed baseline identities

The anchor depends on this linear documentation lineage:

```text
G10A3 correction commit = 083acea33ffa73712ba4ab27526e8e808a399605
G10A3 document Git blob = 19a078b58aa0007becb3a9dc214944be6f8cf4e1
G10A4 independent-check commit = 138180c911502741dc40c17bb05ec5962cd92da8
G10A4 parent = 083acea33ffa73712ba4ab27526e8e808a399605
G10A4 document Git blob = a8ad59a24f91d59695bc79797cee2bd90d1cbfd8
G10A4 changed paths = exactly one added independent-check research document
```

G10A4 confirms that G10A3 is doc-only, correctly ordered after G10A2 and free of a material checker failure. This
anchor does not prewrite or predict its own commit ID or Git blob. Those identities may be recorded only by a later
phase after the anchor commit exists.

## Baseline, variables and experimental conditions

Retained baseline:

```text
G10A1 fixed input paths supplied to worktree diff = 2
G10A1 fixed content displayed/decoded = 0 / 0
G10A1 fixed worktree content open/hash = unknown, not proven zero
G10A1 publisher calls = 0
G10A1 durable receipt = absent
identity mismatch or data mutation found = false
```

Independent variable selected by G10A3 is claim scope:

```text
selected = publisher-transaction-local receipt-first and exact-once claims
rejected = session-global or first-ever fixed-input access claims
```

Controlled feature groups remain unchanged:

```text
manifest/development identities
frozen evaluator/publisher identities
source and focused tests
receipt/failure schema and count map
domain/binding rules
metrics, statistics and bootstrap procedure
A0-A6 and 24-gate definitions
selection/final sealing and role advancement gates
publisher CLI/API and unique-invocation constraint
```

The anchor is a documentation condition only. It introduces no new data version, prompt condition, model condition,
search condition, experimental result or runtime variable.

## Anchored epistemic boundary

The following distinctions are normative for all subsequent current-lineage records:

| Evidence state | Anchored interpretation |
| --- | --- |
| `unknown` | G10A1 fixed worktree open/hash has no defensible numeric value. |
| observed zero | Only explicitly observed zero fields, such as displayed/decoded content and publisher calls, may remain zero. |
| publisher-local positive count | A later receipt may count only operations performed by the unique publisher transaction. |

Unknown must never be converted to zero. Absence of displayed content does not prove absence of open or hash activity.
Future publisher-local counts do not retroactively classify G10A1 and do not attest shell, Git, editor, backup,
authoring-session or external-process activity.

## Anchored fixed-input preflight boundary

Before durable `attempt_started`, corrected G10 may bind fixed inputs only through this closed metadata allowlist:

```text
HEAD tree object identity
raw Git-index projection through the exact index owner
literal Git object ID
literal object type
literal object size
previously committed literal SHA-256 identity
```

Corrected G10 must exclude fixed-input paths from:

```text
worktree diff
worktree stat or lstat
worktree open
worktree read
worktree hash
worktree decode
```

Previously committed SHA-256 values remain literals and must not be recomputed from worktree or Git-object content.
Source/protocol drift verification uses a separate source/protocol path tuple; fixed-input paths cannot be added to it.

## Anchored publisher-transaction boundary

The only permitted current-lineage `first` proposition is:

```text
first authorized publisher-controlled worktree content open/read/hash
occurs only after durable attempt_started
```

Durability means `attempt_started` has been created, appended, fsynced, read back and parent-fsynced before the unique
publisher transaction performs any authorized fixed worktree content operation. Existing receipt fields retain their
schema and have only the publisher transaction as their normative subject:

```text
manifest publisher-local open/read/decode = 1 / 1 / 1
development publisher-local open/read/decode = 1 / 1 / 1
evaluator wrapper calls = 1
internal core evaluations = 2
```

These are future expected lifecycle counts, not outcomes created by this anchor. Publisher execution remains
unauthorized until corrected G10 and its independent check are committed.

## Anchored downstream disclosure

Corrected G10 and its independent check must disclose:

```text
G10A1 fixed worktree open/hash = unknown, not proven zero
G10A1 combined worktree-diff evidence = withdrawn
session-global / first-ever read-after-receipt claim = unavailable
fixed-input preflight binding = HEAD tree/raw index/object ID/type/size metadata only
corrected interval fixed worktree diff/stat/open/read/hash before publisher = exact observed count
publisher execution remains unauthorized until committed preflight/check
```

G11 must disclose that receipt counters cover publisher transaction operations only, report publisher-local input and
wrapper/core counts, keep G10A1 unknown outside zero/first claims and treat publisher source as spent after its unique
invocation.

G14 must retain the failed G10A1 interval, G10A3 correction, G10A4 check, this anchor, the corrected preflight interval,
publisher-local conclusions and explicit retirement of all session-global/first-ever claims.

The shorthand `receipt-first passed` is not sufficient in G10, G11 or G14 without the publisher-transaction-local
qualifier.

## Stable-output, sealing and advancement boundaries

Before publisher invocation, only the three already-known receipt/mechanics/failure basenames may receive the stable
parent-directory-descriptor absence check defined by G10A3. The check does not authorize directory listing, fixed-input
content access, future-path derivation or selection/final inspection.

```text
selection paths/identities/reads = sealed and unauthorized
final paths/identities/reads = sealed and unauthorized
tracked-selection protocol = unauthorized before successful G14 completion
development identity retirement caused by G10A1 = false
mechanics/gate outcome claims in this anchor = unauthorized
```

The current development lineage is retained only under the transaction-local claim. If session-global first-ever
access becomes mandatory, genuinely new versioned manifest/development identities and a new pre-access protocol are
required. Copying, renaming or rehashing the same bytes is insufficient.

## Implementation changes and non-changes

Implementation changes in G10A5:

```text
new standalone research anchor document = 1
executable changes = 0
```

Explicit non-changes:

```text
source changes = 0
focused-test changes = 0
fixed-data changes = 0
schema/domain/binding changes = 0
metric/statistic/bootstrap changes = 0
A0-A6 or 24-gate changes = 0
receipt/failure key or count-map changes = 0
publisher CLI/API changes = 0
evaluator/publisher frozen identity changes = 0
task context/spec changes = 0 / 0
```

No earlier record is rewritten or appended as a substitute for this phase. The standalone file satisfies the research
implementation-record rule and keeps the protocol correction, independent check and anchor auditable as distinct
phases.

## Privacy, safety, observability and rollback

```text
fixed manifest/development accesses in G10A5 phase = 0 / 0
spent publisher/historical reader accesses in G10A5 phase = 0 / 0
publisher imports/calls = 0 / 0
receipt/result/failure writes = 0 / 0 / 0
selection/final operations = 0 / 0
source/test/context/spec changes = 0 / 0 / 0 / 0
```

This document records aggregate protocol identities and boundaries only. It contains no fixed-input content, fixture
leaves, raw chat, private identifiers, prompts, URLs, secrets, search evidence or model outputs.

The pre-anchor rollback point is committed G10A4:
`138180c911502741dc40c17bb05ec5962cd92da8`. Because G10A5 is doc-only, rollback removes only the anchor decision and
does not revert executable or data behavior. Existing unrelated dirty paths remain outside this phase and untouched.

## Allowed checks and named results

This phase permits only exact G10A3/G10A4 document identity and ancestry checks, checks over this exact G10A5 document,
and workspace status inspection. It does not permit fixed-input commands, spent-source access, source-directory search,
imports, pytest, pycompile, publisher execution, output creation or Trellis context mutation.

Checks to record before the anchor commit:

```text
G10A3/G10A4 identity and direct ancestry = pass
G10A4 doc-only changed-path scope = pass
G10A5 whitespace diagnostics = empty, pass
G10A5 Markdown fence parity = 36 fences, even, pass
G10A5 path status = one untracked standalone research document, pass
workspace status = only G10A5 plus three pre-existing unrelated dirty paths, pass
fixed/spent/source-directory accesses after document creation = 0
```

The anchor's exact commit and document blob identities are intentionally absent because a document cannot safely
predeclare identities that do not yet exist.

## Known limitations, follow-up questions and next gate

This anchor establishes a documentation baseline; it does not prove future corrected-preflight behavior, publisher
transaction behavior, output integrity or scientific gates. Those claims require their own later evidence.

Follow-up questions for corrected G10:

1. Does its implementation use two disjoint path tuples for source/protocol drift checks and fixed-input metadata?
2. Does every fixed-input pre-receipt command remain inside the closed metadata allowlist?
3. Does it report exact corrected-interval counts without implying session-global zero?
4. Does its independent checker preserve G10A1 unknown and all mandatory disclosures?

Next gate after the committed anchor:

```text
authorized = draft corrected split-allowlist Phase-17G10 preflight
required afterward = independent G10 check and commit before publisher invocation
publisher invocation now = unauthorized
selection/final access now = unauthorized
```

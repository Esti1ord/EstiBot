# Phase-17G10A4 V4 development receipt-first claim-scope correction independent check

## Independent-check decision

Phase-17G10A3 passes this independent documentation and claim-topology check without clarification or amendment.
The correction consistently retires the unattainable session-global/first-ever claim while preserving the narrower,
auditable publisher-transaction property:

```text
first authorized publisher-controlled worktree content open/read/hash
occurs only after durable attempt_started
```

This decision does not authorize a publisher call, fixed-input access, corrected G10 preflight drafting, selection or
final access. G10A4 is an independent check of the committed G10A3 document only. A separate committed documentation
anchor remains mandatory before corrected G10 work may begin.

## Goal, hypothesis and scope

Goal:

```text
independently determine whether committed G10A3 resolves the receipt-first claim-scope conflict
without inventing observability, changing executable behavior or weakening later lifecycle gates
```

Hypothesis:

```text
the current manifest/development identities can remain valid if and only if:
1. G10A1 fixed worktree open/hash remains unknown, not proven zero;
2. all first/count claims are publisher-transaction-local;
3. corrected preflight binds fixed inputs through committed metadata only;
4. G10, G11 and G14 retain the failure and scope correction explicitly.
```

Scope is limited to the committed G10A3 document, its commit ancestry and its document blob identity. No fixed input,
spent publisher, historical reader, source tree, test tree, runtime output or sealed role is inspected in this phase.

## Baseline and experimental condition

Baseline is the retained G10A1/G10A2 finding recorded by G10A3:

```text
G10A1 fixed input paths supplied to worktree diff = 2
G10A1 fixed content displayed/decoded = 0 / 0
G10A1 fixed worktree content open/hash = unknown, not proven zero
G10A1 publisher calls = 0
G10A1 durable receipt = absent
identity mismatch = false
session-global first-read claim = unavailable
publisher-transaction-local receipt-first claim = attainable
```

The only variable under review is claim scope. Data identities, frozen source identities, source behavior, receipt
schema, operation counters, metrics, gates and role authorization are controls and must remain unchanged. The reviewed
condition is the committed transaction-local correction; the rejected alternative is a retrospective session-global
zero/first claim over the same identities.

## Committed identity and ancestry check

Allowed Git identity checks produced:

```text
G10A3 commit = 083acea33ffa73712ba4ab27526e8e808a399605
G10A3 parent = 6c6d222842aefa7e554400b05bf7f03a23f3898a
G10A3 document Git blob = 19a078b58aa0007becb3a9dc214944be6f8cf4e1
G10A1 resolved commit = a4ccc70e11233591932963b192d61da4cbf4de4d
G10A2 resolved commit = 6c6d222842aefa7e554400b05bf7f03a23f3898a
G10A2 is an ancestor and the direct parent of G10A3 = true
G10A3 changed paths = exactly one added G10A3 research document
```

The reviewed evidence is therefore committed, doc-only, correctly ordered after G10A2 and non-circular. G10A4's own
commit identity is pending until a later authorized committer creates the independent-check commit.

## Unknown, zero and positive-read audit

G10A3 keeps the three epistemic states separate:

| State | Authorized conclusion |
| --- | --- |
| Unknown | G10A1 fixed worktree open/hash may not be assigned a numeric count. |
| Observed zero | G10A1 displayed/decoded content and publisher calls remain `0 / 0` and `0`. |
| Positive publisher count | Future receipt counts may describe only operations performed inside the unique publisher transaction. |

The correction never normalizes unknown to zero, never infers a positive G10A1 read, and never uses the absence of
displayed/decoded bytes as proof that the worktree diff did not open or hash fixed content. This resolves the material
checker failure identified by G10A1 without manufacturing retrospective evidence.

## Retained-identity rationale

Retaining the current manifest/development and frozen-source identities is justified because the failed preflight
created no demonstrated identity mismatch, fixed-data mutation, decoded-content exposure or publisher transaction.
The loss is limited to the stronger session-global observability claim. Identity validity and claim strength are not
conflated.

G10A3 also correctly states the boundary of this decision: if session-global first-ever access after receipt becomes
mandatory, the present lineage cannot meet it. That alternative requires genuinely new versioned manifest and
development identities under a new protocol before any access; copying, renaming or rehashing identical bytes is not
a new evidentiary lineage.

## Transaction-local versus session-global boundary

The phrase `first authorized publisher-controlled` is sufficiently explicit and is made normative throughout G10A3.
It excludes shell, Git, editor, backup, authoring-session, external-process and failed-verification activity from the
publisher receipt's subject.

The following current-lineage claims are correctly forbidden:

```text
fixed input first-ever content read occurred after receipt
the whole shell/session/program had zero earlier fixed-input opens or hashes
G10A1 fixed worktree open/hash was zero
receipt counters cover shell, Git or authoring activity
the current lineage has an unqualified session-global first-read guarantee
```

Merely omitting the words `first-ever` does not make an equivalent session-global implication acceptable. Every future
use of `first` must carry a publisher-controlled or publisher-transaction-local qualifier.

## Fixed-input preflight metadata allowlist

G10A3 defines a closed pre-receipt metadata surface:

```text
HEAD tree object identity
raw Git-index projection through the exact index owner
literal Git object ID
literal object type
literal object size
previously committed literal SHA-256 identity
```

It separately forbids fixed-input worktree diff, stat/lstat, open, read, hash and decode. It does not permit recomputing
SHA-256 from worktree or Git-object content. Source/protocol drift checks use a distinct path tuple and cannot absorb
fixed-input paths. This split allowlist is coherent with the corrected transaction boundary and closes the specific
G10A1 failure mode.

## Receipt-count subject and stable-output boundary

The existing receipt counters are unchanged. Their normative subject is only the publisher's unique transaction after
durable `attempt_started` creation, append, fsync, readback and parent fsync. Future success evidence may report:

```text
manifest publisher-local open/read/decode = 1 / 1 / 1
development publisher-local open/read/decode = 1 / 1 / 1
evaluator wrapper calls = 1
internal core evaluations = 2
```

Those values cannot classify G10A1 or attest external activity. G10A3 also retains the stable-directory-descriptor
output-absence method for the three exact known output basenames and does not broaden it into directory listing,
fixed-input access, future-path derivation or selection/final inspection.

## Required downstream disclosure

The correction makes disclosure mandatory rather than optional:

- G10 and its independent check must retain the G10A1 unknown, withdraw the combined worktree-diff evidence, state
  that session-global/first-ever receipt claims are unavailable, name the metadata-only fixed-input preflight surface,
  and report the exact corrected-interval worktree operation count.
- G11 must state that receipt counters are publisher-transaction-local, report publisher-local input and evaluator
  counts, keep G10A1 unknown outside all zero/first claims, and treat the publisher source as spent after invocation.
- G14 must preserve the failed interval, correction/check/anchor, corrected interval boundary, transaction-local
  conclusions and explicit retirement of session-global/first-ever claims.

The shorthand `receipt-first passed` is insufficient in all three phases without the transaction-local qualifier.

## Non-change and sealing audit

G10A3 makes no executable or scientific change:

```text
source changes = 0
focused-test changes = 0
fixed-data changes = 0
schema/domain/binding changes = 0
metric/statistic/bootstrap changes = 0
A0-A6 or 24-gate changes = 0
receipt/failure key or count-map changes = 0
publisher CLI/API changes = 0
frozen evaluator/publisher identity changes = 0
```

Selection and final paths, identities and reads remain sealed. The correction does not authorize tracked selection,
retire the current development identity, create mechanics/gate outcomes or allow development evidence to advance a
later role directly.

## Privacy, safety, observability and rollback boundaries

```text
fixed manifest/development accesses in G10A4 phase = 0 / 0
spent publisher/historical reader accesses in G10A4 phase = 0 / 0
publisher imports/calls = 0 / 0
receipt/result/failure writes = 0 / 0 / 0
selection/final operations = 0 / 0
source/test/context/spec changes = 0 / 0 / 0 / 0
```

No private identifiers, raw chat, prompts, search evidence, URLs, secrets, fixed-input content, fixture leaves or model
outputs are recorded. The rollback point before G10A3 is its parent
`6c6d222842aefa7e554400b05bf7f03a23f3898a`; rollback is documentary only because G10A3 changed no executable or
data surface. Existing unrelated dirty paths are not part of this phase and remain untouched.

## Checks, commands and results

The independent check used only these allowed Git identity operations over the committed correction:

```text
git rev-parse 083acea33ffa73712ba4ab27526e8e808a399605
git rev-parse 083acea33ffa73712ba4ab27526e8e808a399605^
git rev-parse 083acea33ffa73712ba4ab27526e8e808a399605:<G10A3-document-path>
git diff-tree --no-commit-id --name-status -r 083acea33ffa73712ba4ab27526e8e808a399605
git rev-parse a4ccc70
git rev-parse 6c6d222
git merge-base --is-ancestor 6c6d222842aefa7e554400b05bf7f03a23f3898a 083acea33ffa73712ba4ab27526e8e808a399605
```

Results:

```text
commit identity = pass
parent and ancestry = pass
doc-only changed-path scope = pass
document blob identity = pass
claim-scope consistency = pass
unknown/zero separation = pass
retained-identity rationale = pass
metadata allowlist closure = pass
receipt-count subject = pass
mandatory downstream disclosure = pass
non-change and sealing boundary = pass
clarification required = false
material checker failure found = false
```

Named document checks:

```text
G10A4 whitespace diagnostics = empty, pass
Markdown fence parity = 28 fences, even, pass
G10A4 path status = one untracked standalone research document, pass
workspace status = only G10A4 plus three pre-existing unrelated dirty paths, pass
fixed/spent/source-directory accesses after document creation = 0
```

Import, pytest, pycompile, publisher execution, fixed-input commands, worktree verification over fixed inputs, Trellis
context validation and source/test/spec inspection were not run, as required by this phase.

## Known limitations and next gate

This is a documentation and protocol-claim audit, not an execution test. It proves neither future implementation
behavior nor an earlier session-global absence of access. The future corrected G10 and publisher transaction still
must independently demonstrate their own interval- and transaction-local properties.

Required recovery sequence after this check:

1. commit this G10A4 independent check as its own documentation-only commit;
2. create and commit a separate documentation anchor without prewriting its own commit or blob identity;
3. only after the anchor, draft the corrected split-allowlist G10 preflight;
4. independently check and commit corrected G10 before any publisher invocation;
5. invoke the exact publisher at most once and carry the correction into G11 and G14.

```text
G10A3 independent-check decision = pass
next authorized phase after committed G10A4 = separate documentation anchor only
G10 drafting before committed check + anchor = unauthorized
fixed development execution = unauthorized
```

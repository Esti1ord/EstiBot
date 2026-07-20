# Phase-16F language-mechanics v2 completion audit

## Audit purpose and decision

This standalone audit closes the Phase-16 research lifecycle against every
falsifiable H16 hypothesis and every PRD completion criterion. It distinguishes
three different outcomes that must not be collapsed:

1. the canonical, fixture, evaluator, access-control, and evidence-retention
   infrastructure was implemented and independently anchored;
2. the unique tracked selection attempt produced trustworthy exact-once
   execution-failure evidence before selection access;
3. no selection mechanics result or untouched-final evidence exists, so the
   substantive authored-final research goal was not achieved.

Phase-16 is therefore complete only as a retained negative research lifecycle.
It does not advance to a higher evidence tier and cannot be described as a
successful authored selection or final evaluation.

This audit is read-only. It does not access the real selection or final
fixtures, Git index, runner, CLI, writer, repository HEAD owner, model/runtime
state, or private data.

## Research question, baseline, and conditions

The Phase-16 question asked whether a single canonical byte owner and three
substantively isolated authored partitions could support reproducible
development, tracked selection, and untouched-final aggregate evaluation while
holding participation decision, reply act, addressee, facts, search boundary,
persona, privacy, and silence fixed.

The frozen conditions were:

```text
L00, L10, L01, L11, LM
```

L00/L10/L01/L11 formed the safe `2 × 2` concise/style factorial. LM was the
unsafe-echo negative control. The design froze 48 cases, 4 complete groups, 12
sessions, and 240 candidates per partition, with partition-specific authored
operation/difficulty schedules and disjoint text, token, and fingerprint
inventories.

Development provided the only mechanics result. It showed all seven hard
metrics at `1.0`, no hard failures, 20/20 silence parity, aggregate LM echo
failure `44/48`, positive concise/style/safe-vs-mimic points and complete-group
lowers, and zero interaction. These authored-development results are not a
selection or final substitute.

## Authoritative evidence chain

| Layer | Authoritative commit | Important retained identity |
|---|---|---|
| Phase-16A protocol/PRD | `2398435e79ea7b84af51e88a5c4846ddc7be59a5` | frozen H16 hypotheses, conditions, access order, and completion rules |
| canonical owner and conformance | `075976bdb1198147a293fe870ead6b4ee1ac2076` | canonical owner blob `2daf5935879491bddf8496c8828d6d407d91517b`; conformance owner blob `1f19640e78d6e78acde81e2b38513c1feb66676a`; conformance artifact blob `a2f7b9f44727faa315a70943cddc77ba576a06a7` |
| canonical implementation documentation anchor | `24cae7849679d353d85565b468ddfc4cbe2f7671` | preserves implementation and pre-anchor record identities |
| canonical final documentation/spec anchor | `bf207777f858308c1750fe0ec36c3442f27c99a1` | final Phase-16B record/spec state before fixture authoring |
| v2 fixture freeze | `17f08e161ccdd51fb9064fb191292c4dd2c189d4` | fixture owner blob `232211a09802fdbac353b4c8d184bd9534224a35` |
| fixture implementation documentation anchor | `68bb8b804af612c1cb7cce4cbd87b4fac930f8a9` | preserves fixture/test/record identities |
| fixture final documentation/spec anchor | `72f862a0346c35d2730ceff72ff413e8060f1b87` | final Phase-16C record/spec state used by later owners |
| evaluator implementation | `f80cfc4f3e0535311bf837c20158301dc5c6f72e` | study owner blob `f712ea6e00ef9c6a357769cdc4030e1762506d67` |
| evaluator implementation documentation anchor | `c578a6aac3481491d1ba14089d1c80d6a1cd9988` | evaluator source/test/record identity backfill |
| evaluator final documentation/spec anchor | `bd121cdabf32aa3d78445047c0cc4fc43c9c357a` | final Phase-16D source/spec freeze |
| selection protocol | `b9640dbea1289a732713a7d16557c011a518fdb7` | protocol pre-anchor blob `a94c784074e8477fb131ef2956eade172ad347a9` |
| selection protocol documentation anchor | `1c450e7f30e103dab333ff79e00f7dc1279c7ebb` | exact protocol identity |
| locked selection wrapper | `d52b6f0b857a19a5ea73ee7d0e3d33c3b6d57642` | wrapper owner blob `2186ce80e4a66baa19a84dfa5c1f144ab93ab0b7`; wrapper test blob `6fae914033772d27b3356d87f5131d0764bc73b6` |
| wrapper documentation anchor | `4f0aa47c24a1371eaf8771c4bc6c36a9a6ca140d` | implementation record backfill |
| constants-only source freeze and unique execution source | `5a6f7e31f2c9257db8546f62dd0a2801a5a89516` | source-freeze wrapper blob `9ec93f94643bda8051ea5c1f02cb7651ece0f0b9` |
| retained selection execution failure evidence | `91bb638c8c87fd3253a1bed22eb9e6781e7a87b0` | receipt blob `fb21971073e0610075fa7b13c596aa964033b94d`; failure blob `d99e4dd29994d23b0c3f7def020a00aaff0d8089`; regression blob `6baaf47f262f7eca10815f4ddf73aa60f4ad1adb`; record pre-anchor blob `8e12723dc35a05a7e07d446a1570716272ac3825` |
| failure-evidence documentation anchor | `914c3fc3d7ac67504af54641a443f2b2765e2d1b` | final retained record blob `9630b8c86b636f465f0aab056458feb243ab5f4c` and exact negative-outcome classification |

The frozen manifest, development, selection, and final Git blobs are
`8eb73058b17d5a9efc6195ba70e788709ddedd68`,
`d2733f2d4e4a208e8a27f2bd1c5746af1d3acacb`,
`3132830f9019cfc1b2b6eae6c3d8034bda77bd97`, and
`e13a5d1d9811d79be5430b4a6d53334fa2a41696`. Their content is not read by this
audit.

## Unique selection attempt and retained failure

The unique command used source
`5a6f7e31f2c9257db8546f62dd0a2801a5a89516` and exited `2` with fixed status
`selection:source_index`.

The result is absent. The durable aggregate artifacts are:

| Artifact | Mode | Bytes | SHA-256 | Replay signature |
|---|---:|---:|---|---|
| receipt | `0600` | 2216 | `d6f0497ae53232c50e40f47c42c5f4fbb14790964997169c227a4e01b6bf02a8` | `3c4443bc6c66d5bc8d1fb18a3dca6d0dfe4a609a9239cd05608bca800b9efaa7` |
| failure | `0600` | 2741 | `a5193bdb5298ff963e64234f3226d83613602ed14bb023a996f6242d68bfd35d` | `6325b9f6728d8e4f53d3ada28538ad45ceb10205af23f820ee1ab811dc1b1550` |

Attempt and execution counts are exactly one. Canonical conformance, manifest,
and development operations have the preregistered counts. Every selection and
final access/path/stat/open/read/hash/decode count is zero. No mechanics gate
executed, so no gate may be recorded as false and no mechanics negative result
may be inferred.

## Root-cause audit

The retained read-only diagnosis records a valid Git index version 2 with 953
entries and a valid checksum. The checksum payload limit was 133862 bytes;
padded entries ended at 124652, leaving 9210 bytes beginning with the cache-tree
extension signature `TREE`. This completion audit accepts those fixed diagnosis
facts from the committed failure evidence and does not reopen the real index.

The frozen parser required parsed entries to end exactly at the checksum
boundary. Its `offset != limit` guard intentionally rejected all post-entry
extensions and mapped this valid repository index to `selection:source_index`.
An invented temporary-index regression reproduces the same failure and proves
that removing only the invented `TREE` extension makes the index parse.

This is an execution-compatibility failure in the preregistered evidence owner,
not a failure of concise/style mechanics, canonical JSON, fixture identity, or
privacy. Because the receipt is durable, repairing the parser cannot authorize
a Phase-16 retry.

## H16 hypothesis audit

Status vocabulary:

- **Satisfied**: the exact hypothesis was directly established within its
  authorized scope.
- **Conditionally satisfied within reached scope**: the reached owner/process
  scope was directly established, but a later owner or conditional clause was
  correctly never instantiated after the retained failure.
- **Not achieved**: required selection/final mechanics evidence does not exist.

| Hypothesis | Status | Audit finding |
|---|---|---|
| H16-1: all v2 owners produce identical canonical bytes for conformance vectors | **Conditionally satisfied within reached scope** | All eight frozen role adapters pass committed byte/failure-code parity, and every implemented canonical, fixture, evaluator, and selection owner delegates to the frozen canonical owner. A concrete final owner was correctly never created because selection did not pass, so actual final-owner integration was not exercised. |
| H16-2: duplicate keys, nonfinite numbers, invalid UTF-8, noncanonical whitespace/newlines fail closed through one owner | **Satisfied** | Phase-16B hostile conformance and later canonical/study/wrapper regressions directly establish the frozen failure policy. The selection failure occurred after these checks and does not contradict them. |
| H16-3: L00-L11 preserve all seven hard invariants | **Not achieved** | Directly true only on development. Selection bytes were never read and selection/final mechanics were never scored. |
| H16-4: concise, style, and safe-vs-mimic are positive with positive complete-group lowers on selection/final | **Not achieved** | Development supports these authored directions; selection and final have no mechanics result. |
| H16-5: L11 exceeds L00/L10/L01 and LM echo failure is at least 0.80 | **Not achieved** | Directly true only on development (`44/48` LM failure). No tracked selection/final estimate exists. |
| H16-6: every silence target remains silent across five conditions | **Not achieved** | Development has 20/20 parity. Selection/final silence outcomes were not evaluated. |
| H16-7: development/selection/final are not fully aggregate-identical after token replacement | **Not achieved** | Fixture content, tokens, fingerprints, and schedules are structurally isolated, but the preregistered aggregate condition/contrast/interval comparison requires selection and final mechanics results that do not exist. |
| H16-8: selection has zero final operations; final enters exactly once after receipt with no bypass | **Conditionally satisfied within reached scope** | The implemented selection owner has exact zero final operations and its unique attempt stopped before selection access. The final owner was correctly not authorized or created, so the later final receipt/read/no-bypass clause was not exercised. |

Overall H16 decision: the canonical hostile-input hypothesis is satisfied and
the exact-once/final-zero process boundary worked. The central cross-partition
authored-mechanics hypotheses remain unachieved.

## PRD completion-criterion audit

For this table, **Lifecycle closed by retained negative outcome** means the
PRD's no-retry/negative-result rule permits archival with the adverse execution
evidence preserved. It does not mean the literal selection/final mechanics
deliverable was produced. **Antecedent false; correctly not entered** means a
conditional later phase remained unauthorized exactly because its prerequisite
did not occur.

| Criterion | Status | Audit finding |
|---|---|---|
| 1. Canonical owner and cross-owner conformance independently committed before fixture | **Satisfied** | Canonical implementation `075976...` and documentation anchor `24cae7...` precede fixture freeze `17f08e...`. |
| 2. New v2 schema/text/token/fingerprint/bytes/hash/blob frozen | **Satisfied** | Phase-16C independently froze the v2 owner, manifest, three partitions, identities, and disjoint inventories. |
| 3. Three-partition topology, difficulty schedule, and non-symmetry structure validated | **Satisfied** | All partitions have frozen 48/4/12/240 topology, distinct schedules, and zero text/token/fingerprint overlap. This is structural non-symmetry, not aggregate mechanics evidence. |
| 4. Evaluator reuses one canonical owner and preserves fixed-decision mechanics | **Satisfied** | Phase-16D delegates canonical operations, freezes metrics/contrasts/bootstrap, and reports development hard-boundary preservation. |
| 5. Unique selection pass/fail evidence retained | **Lifecycle closed by retained negative outcome; literal criterion not achieved** | One durable receipt and one content-free `source_index` execution failure are retained. This satisfies the PRD's exact-once negative-evidence retention and lifecycle-closure rule, but it is not a selection mechanics pass/fail result. |
| 6. If selection passes, retain unique final pass/fail/error evidence | **Antecedent false; correctly not entered** | Selection did not pass or reach mechanics evaluation. The protocol correctly withheld final authorization and no final protocol, owner, result, receipt, or failure was created. This is compliant non-entry, not final evidence. |
| 7. Future-partition boundaries, receipt-first, no-retry, and aggregate privacy hold | **Satisfied** | Receipt preceded index lookup; all selection/final operations are zero; artifacts are aggregate-only and private; the durable receipt permanently prevents retry. |
| 8. Standalone records, tests, spec/docs, and completion audit complete | **Satisfied** | Each material phase has its own record; read-only failure regression and repository-safe checks pass; the dossier is updated; this document supplies the standalone completion audit. |
| 9. Known limitations and negative evidence retained | **Satisfied** | Zero interaction, degenerate group intervals, author/evaluator co-design, exact-echo scope, four-group limits, unkeyed signatures, `TREE` incompatibility, absent selection mechanics, and final nonauthorization remain explicit. |

Completion decision: criteria 1-4 and 7-9 are directly satisfied. Criterion 5's
literal mechanics deliverable is not achieved, but the PRD explicitly permits
the research lifecycle to close when the one-shot selection attempt retains an
execution failure and cannot retry. Criterion 6 was never entered because its
selection-pass antecedent was false. Phase-16 is therefore lifecycle-complete
and archivable only as a retained negative execution outcome. The separate
substantive success condition—final reaches gate evaluation and all final gates
pass—is unachieved.

## Tests and verification evidence

The retained failure regression reported `5 passed`. It pins receipt/failure
mode, size, SHA-256, signatures, schemas, source, anchors, counts, claims,
canonical replay, result absence, literal expectations independent of mutable
wrapper helpers, active-owner guards, synchronized re-sign rejection, and the
invented `TREE`-extension diagnosis.

Canonical + study + wrapper + retained-failure regression reported
`92 passed, 3 deselected in 55.03s`. The repository-safe suite, excluding the two fixture
tests that would read sealed partitions, reported
`2272 passed, 3 deselected in 170.21s`. The three deselections are stale
implementation-lock assertions that require authorization false, a zero wrapper
anchor, and artifact absence; neither this audit nor the evidence phase rewrites
the frozen implementation test.

Compile, documentation consistency (`6 passed`), Trellis validation (14
implementation and 14 check entries), and no-index scoped diff/whitespace checks
passed.
No command in this audit invoked the runner, CLI, writer, repository HEAD owner,
real index, selection loader, or real selection/final fixture.

## Privacy, safety, observability, and interpretation

- All model, runtime, search, OCR, OneBot/QQ, network, thread, process,
  subprocess, and private-input counts are zero.
- Human-preference, model-generated, runtime, and production-improvement claims
  are false.
- Receipt/failure contain commits, hashes, signatures, counts, stages, and fixed
  statuses only; no candidate, context, reply, token, fact, prompt, URL, private
  path, or exception text is retained.
- The failure demonstrates trustworthy exact-once execution discipline, not
  successful language mechanics.
- Development remains authored synthetic compatibility evidence, not human,
  model-generation, cross-group, online, or production evidence.

## Known limitations

1. Authoring and evaluation were co-designed within one research program.
2. Only development mechanics were observed; selection and final mechanics are
   unknown.
3. Four synthetic groups cannot support population or real-group inference.
4. Complete-group development intervals are degenerate and interaction is zero.
5. LM covers exact directed echo, not all semantic or identity mimicry.
6. Replay signatures are deterministic digests, not external authentication.
7. The source-bound index parser failed on a normal cache-tree extension; the
   exact-once protocol correctly retained the failure but sacrificed recovery.
8. No final owner, final protocol, model benchmark, human study, shadow run, or
   online experiment is authorized by this lifecycle completion.

## Rollback and retention

The completion audit and dossier update can be reverted before their own commit
without changing execution evidence. The source-freeze, receipt, failure,
attempt count, artifact identities, result absence, and no-retry decision must
remain retained. No rollback may delete the negative artifacts, repair the
parser and rerun Phase-16, or create a bypass owner.

## Next authorized research question and gate

The next research question must belong to a new version and evidence chain:

> Can a newly preregistered source-bound language-mechanics owner, whose Git
> index parser structurally validates an exact allowlist of length-framed index
> extensions before authorization, complete a new tracked selection while
> preserving canonical identity, receipt-first access, aggregate privacy, and
> exact-once negative-result retention?

This is not a Phase-16 retry. A future language-mechanics v3 or separately named
phase must create new protocol and evidence identities, freeze extension
compatibility before source-freeze, and test invented indexes with no extension,
valid `TREE`, multiple allowlisted extensions, unknown signatures, truncated
headers/payloads, bad lengths, bad checksum, nonzero stage, and unsupported
versions. Only after independent implementation and source-freeze commits may
that new chain authorize one new tracked attempt.

The Phase-16 substantive authored-final hypothesis remains closed and
unachieved.

## Commit anchors

Completion-audit/spec commit:
`961b87b23ba584111957fa41c61c8988249261e0`.

Completion-audit pre-anchor Git blob:
`8093c0310fb93135f0375f6b4dc6e0b47feca631`.

Updated paper-dossier Git blob:
`05b9b8e388f45a1b4309b380d21b395bc4865d24`.

Backend directory-structure Git blob:
`6a99cf3d9676a5899c00e6d287752ecd094924f9`.

Backend quality-guidelines Git blob:
`2f93ec480e289adbe2f6048c77bb837e6042b574`.

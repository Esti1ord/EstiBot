# Phase-17G11BJD V4 development frozen-test provenance branch-total publication-recovery correction

## Correction decision and committed interval

Committed G11BJB remains failed total post-reap selection/publication evidence
and G11BJC remains its fail-closed independent check. G11BJD is a new standalone
pre-content correction, not an anchor, and does not claim passage.

```text
G11BJB correction commit = 103b18ec5473d84679dbf5c14dced11109e3f7d1
G11BJB document Git blob = 861b3c2f6a48be457367fe9d7eaa4907dee8db47

G11BJC independent-check commit = b724bcf0fe3d7bb83f40ef0d685147c9cc90e3b6
G11BJC parent = 103b18ec5473d84679dbf5c14dced11109e3f7d1
G11BJC document Git blob = 19d31dbad6d707454234950e1e01e25b200780e2
G11BJC changed paths = exactly one added G11BJC research document
```

```text
G11BJC decision = fail closed
G11BJD status = draft correction
implementation/runtime/eligible authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
make schema-B reason selection, branch-specific G11BL entry, G11BM file creation,
crash recovery, and lost-commit reuse deterministic for every safe/unsafe/live/
recovered branch
```

Hypothesis:

```text
one ordered no-comparison reason table plus separately snapshotted P1/P2 file and
Git lifecycles closes every remaining G11BJC publication contradiction
```

This interval is documentation-only. It reads committed G11BJC protocol evidence
and does not execute code/tests or access eligible fixed metadata/content.

## Correction 1: total first-matching schema-B reason precedence

Schema B is selected only when schema-A comparison cannot validly run. Parent
evaluates the following order once; the first matching observation owns
`selection_unavailable_reason`. Later observations may appear only in bounded
nested diagnostics and never replace the reason.

| priority | reason | exact trigger | allowed reads | E/B visibility |
| ---: | --- | --- | --- | --- |
| 1 | `gate_not_delivered` | gate status not exact delivered | no receipt/transport content read | None/None |
| 2 | `child_exit_70` | terminal exited code 70 | no receipt/transport content read | None/None |
| 3 | `child_exit_71` | terminal exited code 71 | bounded safe metadata/content reads allowed only for negative preservation | None/None |
| 4 | `child_exit_74` | terminal exited code 74 and comparison unavailable | bounded safe reads allowed | None/None |
| 5 | `child_signaled` | WIFSIGNALED and comparison unavailable | bounded safe reads allowed | None/None |
| 6 | `child_nonzero_other` | exited nonzero other than 70/71/74 and comparison unavailable | bounded safe reads allowed | None/None |
| 7 | `parent_close_failure` | frozen parent/runtime close failure prevents trusted selection | bounded safe reads allowed | None/None |
| 8 | `receipt_unsafe` | receipt symlink/wrong type/link/mode/over-cap | receipt and later transport content reads forbidden | None/None |
| 9 | `receipt_absent` | safe no-path observation | no receipt read; bounded safe transport read allowed only for preservation | None/None |
| 10 | `receipt_partial` | bounded receipt line incomplete | bounded receipt/transport reads allowed | None/None |
| 11 | `receipt_invalid` | complete receipt schema/framing invalid or bounded read error | bounded safe reads allowed | None/None |
| 12 | `receipt_binding_mismatch` | receipt attempt/code/length/SHA conflicts | already bounded safe reads allowed | None/None |
| 13 | `transport_unsafe` | transport symlink/wrong type/link/mode/over-cap | transport content read forbidden; safe receipt may be retained | None/None |
| 14 | `transport_absent` | safe no-path observation | safe receipt read allowed; no transport read | None/None |
| 15 | `transport_partial` | bounded prefix incomplete | bounded safe transport read allowed | None/None |
| 16 | `transport_invalid` | complete transport schema/framing invalid or bounded read error | bounded safe read allowed | None/None |
| 17 | `transport_prefix_invalid` | terminal-attestation/envelope prefix relationships invalid | bounded safe read already complete | None/None |
| 18 | `wrapper_unavailable` | final catch-all after all prior checks, exact B still unavailable | only already authorized bounded reads | None/None |

Exit72/73 or unknown nonzero with a valid receipt-bound B remains comparison-
capable and may use schema A; without B it selects `child_nonzero_other`. Unsafe
paths are never opened/read. Schema B never exposes E or B and all wrapper/
expected fields remain None.

## Correction 2: exact line-four schemas and framing

Schema A is exactly
`phase-17g11-v2-post-reap-capture-comparison-v1`, version 1, key order:

```text
schema
schema_version
event
attempt_id
expected_length
expected_sha256
captured_length
captured_sha256
raw_comparison_performed
exact_bytes_equal
overflow
process_prefix_sha256
transport_prefix_sha256
```

Field name is normatively `raw_comparison_performed`; every earlier
`comparison_performed` spelling is superseded. It is exact True. All G11BJB
length/SHA/raw/framing/end-position/overflow relationships remain exact.

Schema B retains its exact order and False comparison field. Its
`capture_projection_sha256` is SHA-256 over the canonical JSON **data bytes** of
the exact line-three `stdout_capture_projection` dict, excluding any LF. Its
`process_prefix_sha256` is SHA-256 over exact process lines one, two, and three,
including exactly one LF after each line and no line four. Attempt/terminal and
capture relationships must match line three. No unsafe/absent transport value
enters either digest.

## Correction 3: branch-specific P1 entry gates

P1 selects exactly one entry gate:

| branch | mandatory P1 entry |
| --- | --- |
| successful fork | retained terminal reap, exact process mode0400, complete valid line three, and valid line four A or B |
| live fork failed/no child | exact finalized fork-failed two-line process mode0400; no reap/line four required |
| recovered existing fork-failed | exact mode0400 complete valid finalized two-line process |
| recovered existing successful fork | exact mode0400 reaped line three plus valid line four A/B |
| unsafe claim direct | no P1/G11BL; specialized P2 only |
| authorized unsafe process/transport | only branch-specific safe claim/evidence snapshot; unsafe residual rules apply |

Any existing process mode0600 maps to
`existing_process_parent_quiescence_unknown_publication_stopped`, even when bytes
look complete. Prepared/partial/invalid/fork-succeeded-no-terminal/no-reap states
retain the liveness-unknown stop. They do not read child artifacts or enter Git.

Fork-failed P1 stages only safe claim/process and never opens receipt/transport.
Successful-fork P1 uses the exact terminal-reap/evidence rules. One successful-
fork snapshot is not reused for no-child branches.

## Correction 4: exact G11BM file creation and crash recovery

Exact path remains the one G11BM runtime-result research document. Maximum file
size is 1,048,576 bytes.

### P2a pre-create snapshot

P2a requires expected HEAD (G11BL or authorized G11BK direct branch), clean
index, fd `{0,2}`, safe evidence unchanged, exact dirty/untracked set, authorized
unsafe residual only, and G11BM path absent.

Creation is exact:

```text
O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC
initial mode 0600
complete bounded write
file fsync
fchmod 0400
file fsync for mode
parent directory fsync
close
```

### P2b post-create/pre-stage snapshot

P2b supersedes the path-absence rule. It permits exactly the complete frozen
G11BM path as the sole newly created untracked safe path, plus the one authorized
unsafe residual. Index remains clean; HEAD/evidence/fd/dirty rules otherwise
equal P2a. Only then may exact one-path staging begin.

### Existing-path crash recovery

If G11BM path already exists, parent does not recreate or rewrite it. Safe
candidate means regular/link1/mode0600 or0400/size <=1,048,576. Parent performs
one bounded read, independently reconstructs expected complete G11BM bytes from
committed G11BL (or authorized G11BK branch), frozen semantic payload, and safe
evidence, then requires byte equality.

Complete exact mode0600/0400 is reusable with effective
`g11bm_document_durability = postcrash_unknown`; bytes/mode do not infer file/
parent fsync or close. Partial, invalid, mismatched, over-cap, symlink, wrong-
type/link/mode is stop with no repair/delete/recreate. Live successful creation
uses `g11bm_document_durability = live_finalized` only after the complete chain
returns; this durability excludes G11BM's own future Git commit.

## Correction 5: lost G11BM commit status and no second commit

Commit command never uses `--allow-empty`. Expected parent is exact G11BL or
authorized G11BK no-G11BL branch.

If HEAD equals expected parent, parent performs the exact one-path stage,
post-stage snapshot, and one commit. If command status is lost and HEAD is
already one direct child of expected parent, parent verifies:

- exactly one parent and exact expected parent;
- changed path set exactly the G11BM path;
- commit blob equals frozen G11BM bytes;
- worktree bytes/mode equal frozen file;
- index clean and no unrelated dirty/untracked path;
- authorized unsafe residual rule still exact.

Only then is the existing commit reused. No second commit is issued. Any other
HEAD/parent/path/blob/index/worktree state stops externally without modifying
G11BM content.

## Correction 6: exact P1/P2 snapshots and unsafe direct branch

P1 pre-stage requires candidate evidence absent from index; P1 post-stage
requires exactly one admitted G11BL set; post-commit requires exact HEAD G11BL
and clean index. Every Git subprocess restores fd `{0,2}`.

P2a requires G11BM absent; P2b requires it present as the exact sole new safe
untracked path. P2 post-stage requires exactly one staged G11BM path/blob/mode,
safe worktree unchanged, no unrelated state, and optional unsafe residual
unstaged. Post-commit requires exact one-path child HEAD and clean index.

Unsafe-claim direct branch has no G11BL, expected parent G11BK,
`attempt_evidence_commit = None`, unsafe claim as sole residual, no other safe/
unsafe unexpected path, and the same P2a/P2b/one-path stage/commit checks. Unsafe
process/transport branches follow their selected P1/no-P1 topology and may never
stage unsafe content.

## Correction 7: extended bounded local-call trust boundary

The inherited 5,000,000,000-ns non-hostile local-call assumption now explicitly
covers post-reap receipt/transport nofollow metadata, open, bounded read, and
close; line-four write/fsync/fchmod/directory-fsync/close; G11BM metadata/open/
create/write/fsync/fchmod/directory-fsync/close; and non-Git worktree evidence
reads. Git subprocesses retain their separate deadlines/capture/fd contract.

No in-process watchdog claim is made for a hung kernel syscall. If preflight
cannot accept this assumption, the attempt is unauthorized.

## Correction 8: G11BM durability fields and total rows

G11BM root adds exact field:

```text
g11bm_document_durability = live_finalized | postcrash_unknown
```

It describes the strongest effective file-creation evidence available before
Git publication and never includes the G11BM commit result. Recovered complete
bytes are always postcrash unknown even when mode0400.

Total rows include:

| condition | result |
| --- | --- |
| schema A exact comparison | comparison semantic branch subject to exit/outcome gates |
| schema B | exact first-matching unavailable reason, no E/B |
| fork-failed mode0400 two-line | committed `bootstrap_spawn_failed` through no-child P1 |
| existing process mode0600 | external `existing_process_parent_quiescence_unknown_publication_stopped`, no Git |
| existing process liveness/terminal invalid | external stop, no Git |
| unsafe claim/process/transport | exact primary mismatch branch; unsafe bytes never staged |
| G11BM complete recovered file | exact frozen content with postcrash-unknown file durability |
| partial/invalid/unsafe G11BM file | external stop, no repair/publication |
| P1/P2 snapshot/stage/commit failure | external publication stop, not runtime success |

Line4 kind/reason, process evidence blob, reap state, attempt-evidence commit,
and capture source fields remain exact. Publication stops never fabricate a
runtime success record.

## Correction 9: superseding topology

| phase | direct parent | exact changes |
| --- | --- | --- |
| G11BJD correction | G11BJC | this G11BJD document only |
| G11BJE independent check | G11BJD | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bje-v4-development-frozen-test-provenance-branch-total-publication-recovery-independent-check.md` |
| G11BJF correction anchor | G11BJE | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjf-v4-development-frozen-test-provenance-branch-total-publication-recovery-anchor.md` |
| G11BJG bootstrap implementation | G11BJF | bootstrap source + focused test + `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjg-v4-development-frozen-test-provenance-bootstrap-owner-implementation.md` |
| G11BJH bootstrap check | G11BJG | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjh-v4-development-frozen-test-provenance-bootstrap-owner-implementation-independent-check.md` |
| G11BJI implementation anchor | G11BJH | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bji-v4-development-frozen-test-provenance-bootstrap-owner-implementation-anchor.md` |
| G11BJJ source/test freeze | G11BJI | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjj-v4-development-frozen-test-provenance-bootstrap-owner-source-test-freeze.md`; source/test unchanged |
| G11BJK freeze check | G11BJJ | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjk-v4-development-frozen-test-provenance-bootstrap-owner-freeze-independent-check.md`; source/test unchanged |

G11BK remains the later preflight/literal-operator endpoint. Bootstrap grant,
source cap, interpreter, runtime-fd, namespace, and loader contracts remain.

## Correction 10: independent tests

Independent invented tests cover:

- every schema-B overlapping observation and first-match mutant, allowed/
  forbidden read probe, unsafe no-read, child exit/signal and catch-all;
- exact schema-A key/name/order and schema-B capture-projection/process-prefix
  digest framing;
- successful-fork, live/recovered fork-failed, unsafe direct, existing mode0400
  accepted and every mode0600/liveness-unknown P1 stop;
- G11BM O_EXCL mode/write/fsync/chmod/parent/close, every crash byte boundary,
  complete mode0600/0400 recovery, independent reconstruction, and no-recreate;
- P2a absent versus P2b exact-present snapshots, unsafe direct rules, staged/
  dirty/index/HEAD/fd checks;
- lost G11BM commit exact direct-child/path/blob reuse, unexpected HEAD and
  no-allow-empty/no-second-commit;
- every extended 5-second local operation assumption rejection;
- G11BM durability/row/publication-stop fields and all G11BJE-K topology mutants;
- inherited line4/no-reap/process/Popen/runtime-fd/transport/receipt/G11BL tests.

Tests prove deterministic reason selection, branch-total P1/P2 reachability,
crash-safe no-rewrite behavior, no self-commit field, and no eligible access.
Production helpers remain forbidden as expected oracles.

## Privacy, access, rollback, limitations, and next gate

All schemas remain bounded/sanitized. Recovery compares safe bounded G11BM bytes
without raw eligible content. Unsafe paths are never opened. No pid/raw wait,
raw stdout, private fd/device/inode/path, prompt, URL, secret, search evidence,
or chat identifier enters records.

This correction does not execute tests, establish prior-parent quiescence for
mode0600, or establish eligible provenance. Local bounded-call trust remains
explicit.

While uncommitted, rollback is deletion of this one G11BJD document. Its exact
commit is unavailable until authorized commit and is not prewritten. G11BJB/
G11BJC remain committed failed evidence.

Observed G11BJD documentation accounting:

```text
eligible fixed metadata/content queries = 0 / 0
source/test reads = 0 / 0
owner/launcher/bootstrap execution = 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
context/spec operations = 0 / 0
stage/commit operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test modifications = 0 / 0
```

Next gate:

```text
authorized after a G11BJD documentation commit = independent G11BJE correction check only
G11BJD passing decision = not claimed
G11BJF correction anchor = unauthorized pending passing G11BJE
G11BJG bootstrap implementation = unauthorized
G11BK/G11BL/G11BM runtime and eligible fixed access = unauthorized
```

No implementation may choose overlapping reasons nondeterministically, publish
mode0600 existing process evidence, recreate/repair an existing G11BM file,
skip P2a/P2b snapshots, issue a second lost-status commit, or derive runtime
success from publication failure.

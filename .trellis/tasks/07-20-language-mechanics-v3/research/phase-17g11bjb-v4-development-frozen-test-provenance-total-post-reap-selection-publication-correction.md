# Phase-17G11BJB V4 development frozen-test provenance total post-reap selection/publication correction

## Correction decision and committed interval

Committed G11BJ remains failed reaped-publication/capture-comparison correction
evidence and G11BJA remains its fail-closed independent check. G11BJB is a new
standalone pre-content correction, not an anchor, and does not claim passage.

```text
G11BJ correction commit = f7895e8e58c35ee18931e00091b991707a618a94
G11BJ document Git blob = 7986e8c9e7fbcdae7852e0f73c52aa30228a88a1

G11BJA independent-check commit = 3d99b4b0220eda088b6347f26978712348edef0a
G11BJA parent = f7895e8e58c35ee18931e00091b991707a618a94
G11BJA document Git blob = d5a3a10c3d3ccdd4688cdc66e187c91cf4c71caf
G11BJA changed paths = exactly one added G11BJA research document
```

```text
G11BJA decision = fail closed
G11BJB status = draft correction
implementation/runtime/eligible authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
give every terminally reaped success/failure branch one finalized process line
four, stop nonquiescent recovery, and split G11BL/G11BM publication into two
complete independently snapshotted phases
```

Hypothesis:

```text
mutually exclusive compared/unavailable line-four schemas plus exact P1/P2 Git
protocols make all negative rows reachable without fabricating B, comparison,
immutability, or pre-G11BL commit identity
```

This interval is documentation-only. It reads committed G11BJA protocol evidence
and does not execute code/tests or access eligible fixed metadata/content.

## Correction 1: two mutually exclusive post-reap line-four schemas

For successful fork, terminal reap remains mandatory. After exact reaped line
three, parent always writes exactly one of two line-four schemas and finalizes
the process file. No reaped branch remains line-three-only.

### A. Capture-compared line four

Exact schema remains
`phase-17g11-v2-post-reap-capture-comparison-v1`, version 1. It is permitted only
when valid receipt plus valid transport terminal-attestation/envelope prefix
provide exact B. Parent performs the raw comparison and records exact
`comparison_performed = True`.

### B. Post-reap selection-unavailable line four

Exact schema is
`phase-17g11-v2-post-reap-selection-unavailable-v1`, version 1, key order:

```text
schema
schema_version
event
attempt_id
selection_unavailable_reason
child_terminal_kind
child_exit_code
child_signal_number
capture_projection_sha256
process_prefix_sha256
comparison_performed
wrapper_length
wrapper_sha256
expected_length
expected_sha256
```

Event is exact `post_reap_selection_unavailable`. Reason is one exact built-in
str from:

```text
gate_not_delivered
child_exit_70
child_exit_71
receipt_absent
receipt_partial
receipt_invalid
receipt_binding_mismatch
transport_absent
transport_partial
transport_invalid
transport_prefix_invalid
transport_unsafe
wrapper_unavailable
parent_close_failure
```

Terminal kind is exact `exited` or `signaled`; exit/signal fields obey exact
mutually exclusive wait relationships. Capture/process-prefix hashes are exact
lowercase 64-hex bound to line three/lines one-three. `comparison_performed` is
exact False. Wrapper length/SHA and expected length/SHA are exact None. No
reason may supply invented B fields.

This schema is used for gate failure, exit70/71, receipt/transport absent/
partial/invalid, unsafe transport, missing B, and other listed pre-comparison
failures. Parent may inspect no unsafe transport content. Both line-four schemas
share the exact process fsync/fchmod0400/mode-fsync/parent-fsync/close chain and
live/postcrash durability. Semantic success requires schema A plus exact raw
equality; schema B is always a finalized negative selection.

## Correction 2: exact no-reap third-line finalization

No-reap line three uses exact schema
`phase-17g11-v2-process-reap-unavailable-v1`, version 1, key order:

```text
schema
schema_version
event
attempt_id
gate_release_status
child_terminally_reaped
wait_unavailable_reason
stdout_capture_projection
parent_close_errors
outer_deadline_action
publication_stop
```

Event is `reap_unavailable`; terminally reaped is exact False; wait reason is
`kill_grace_expired`, `echild_without_status`, `wait_error`, or `unknown`; stop
is exact `child_reap_unavailable_publication_stopped`. Other nested fields retain
their exact bounded schemas/types.

Parent performs complete line write, file fsync, parent fsync, fchmod0400, mode
fsync, parent fsync, and process-fd close. Durability is `live_finalized` for the
continuous parent observing this chain, otherwise `postcrash_unknown` for exact
recovered bytes. Any partial/finalization failure still hard-stops. Line four,
receipt/transport read, worktree snapshot, G11BL, and G11BM remain forbidden.

## Correction 3: existing safe process requires terminal-state proof

O_EXCL collision never assumes immutability merely from regular type/mode/cap.
After one bounded read, only these complete states permit later safe preservation:

```text
exact fork-failed two-line terminal file
exact successful-fork reaped line three plus one valid line four A or B
```

Those frozen schemas prove either no child existed or the prior literal parent
retained terminal reap before closing process evidence. Durability may be
postcrash unknown; terminal-state content remains usable.

Every claim+prepared-only, partial/invalid, fork-succeeded-without-terminal-
line-three, no-reap, or reaped-line-three-without-valid-line-four collision maps
externally to:

```text
existing_process_liveness_unknown_publication_stopped
```

It consumes the attempt, permits no child receipt/transport read, and produces
no G11BL/G11BM. Unsafe process remains no-read/no-stage under its higher mismatch
branch.

## Correction 4: exact comparison framing and cross-line relationships

For line-four schema A:

- `expected_length = len(B) + 1` exactly;
- expected SHA-256 is updated over exact B bytes then exactly one LF, without a
  concatenated B+LF object;
- captured length/SHA/category/overflow equal line-three capture projection;
- process-prefix SHA covers exact process lines one, two, and three, each
  including its LF and no line four;
- transport-prefix SHA covers exact terminal-attestation and envelope transport
  lines, each including LF;
- attempt IDs agree across claim/process/receipt/transport/envelope;
- terminal code, wrapper length, and wrapper SHA agree across terminal
  attestation, B, envelope, and receipt terminal event;
- raw comparison reaches both end positions with every byte equal;
- capture overflow forces `exact_bytes_equal = False`;
- exact equality is True iff no overflow, lengths equal expected, all raw bytes
  compare equal, and EOF framing is exact.

Schema B binds attempt/terminal/capture/process-prefix relationships but has no
transport-prefix/B relationship and keeps all B-derived fields None.

## Correction 5: two complete publication phases

Runtime semantic payload—including variant, E/W/P, process/capture/line-four
facts, counts, and limitations—is frozen before Git. Publication identity fields
are bound later without changing that semantic payload.

### Phase P1: publish G11BL evidence

P1 performs the exact G11BJ pre-stage snapshot, one exact staging operation for
the selected safe G11BL set, post-stage blob/mode/worktree/dirty/fd snapshot, and
G11BL commit. Exact commit success or exact lost-status direct-child/path/blob
reuse yields one `attempt_evidence_commit` identity.

If the branch has no G11BL by protocol, `attempt_evidence_commit` is exact None.
No G11BM path exists or is staged during P1.

### Phase P2: bind and publish G11BM

After G11BL commit/reuse, P2 independently requires:

- HEAD equals exact G11BL; for an authorized no-G11BL branch HEAD equals G11BK;
- index is clean;
- every safe evidence worktree path still equals retained bytes/modes and the
  G11BL commit blobs;
- final parent fd set is `{0,2}` before/after every Git subprocess;
- only the one authorized unsafe residual exists;
- no unrelated dirty/staged/untracked/mode-changing path;
- exact G11BM path is absent.

Only then is complete G11BM content constructed by combining frozen runtime
semantic payload with exact `attempt_evidence_commit` (G11BL commit or None).
This binding may not change evidence variant/status/counts/E/W/P/limitations.

Exact G11BM path is created O_WRONLY/O_CREAT/O_EXCL/O_NOFOLLOW/O_CLOEXEC,
written/fsynced/closed once, and its bytes become frozen. Parent performs one
separate one-path stage for G11BM only, verifies exact staged path/blob/mode and
all P2 dirty/fd rules, then commits. G11BM's own commit identity/result never
appears in its content.

Unsafe-claim direct branch uses its own P2 snapshot with HEAD G11BK,
`attempt_evidence_commit = None`, unsafe claim as sole residual, no G11BL, and
one-path G11BM publication. Any P1/P2 snapshot/stage/commit-verification failure
is external publication stop, not a runtime-success variant.

## Correction 6: exact Git subprocess transient-fd contract

Before and after every Git subprocess parent fd set is exact `{0,2}`. During one
subprocess, only these bounded transient categories are admitted:

```text
DEVNULL stdin fd
stdout pipe parent-read/child-write ends
stderr pipe parent-read/child-write ends
PollSelector backend fd
Popen internal CLOEXEC exec-error/control pipe while spawn handshake is active
```

`close_fds=True`, `pass_fds=()`, fixed cwd/environment, and no shell apply.
Parent drains stdout/stderr concurrently under fixed byte/deadline caps, retains
terminal child status, unregisters/closes selector, closes every pipe/DEVNULL/
internal handle, and verifies `{0,2}`. An unexpected/transient leak is external
publication stop. Popen internal fds are explicitly admitted only during the
documented spawn handshake; they are never protocol evidence fds.

## Correction 7: replacement G11BM fields and rows

G11BM root retains `process_evidence_git_blob` and adds exact ordered fields:

```text
line4_kind
selection_unavailable_reason
capture_comparison_source
capture_comparison_attestation
process_state
process_evidence_durability
child_reap_state
```

`line4_kind` is exact `capture_compared`, `selection_unavailable`, or None.
Reason is one frozen enum above only for selection-unavailable. Comparison
source is `live_raw_comparison`, `persisted_exact_comparison`, or None.

Exact total rows include:

| condition | record/publication result |
| --- | --- |
| unsafe claim/process/transport | exact primary mismatch row by precedence |
| fork-failed exact two-line state | committed `bootstrap_spawn_failed`, with durability |
| reaped schema-A equality | semantic selection may proceed |
| reaped schema-A inequality/overflow | exact stdout mismatch/overflow failure |
| reaped schema-B | exact negative reason row, never semantic success |
| existing process liveness unknown | external stop, no G11BL/G11BM |
| no terminal reap | external stop, no G11BL/G11BM |
| publication snapshot/stage/commit failure | external publication stop, never runtime success |

Publication stops do not fabricate G11BM rows. Complete committed G11BM always
contains the post-P1 attempt-evidence identity required by its branch.

## Correction 8: corrected bootstrap topology

Superseding exact topology:

| phase | direct parent | exact changes |
| --- | --- | --- |
| G11BJB correction | G11BJA | this G11BJB document only |
| G11BJC independent check | G11BJB | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjc-v4-development-frozen-test-provenance-total-post-reap-selection-publication-independent-check.md` |
| G11BJD correction anchor | G11BJC | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjd-v4-development-frozen-test-provenance-total-post-reap-selection-publication-anchor.md` |
| G11BJE bootstrap implementation | G11BJD | bootstrap source + focused test + `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bje-v4-development-frozen-test-provenance-bootstrap-owner-implementation.md` |
| G11BJF bootstrap check | G11BJE | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjf-v4-development-frozen-test-provenance-bootstrap-owner-implementation-independent-check.md` |
| G11BJG implementation anchor | G11BJF | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjg-v4-development-frozen-test-provenance-bootstrap-owner-implementation-anchor.md` |
| G11BJH source/test freeze | G11BJG | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjh-v4-development-frozen-test-provenance-bootstrap-owner-source-test-freeze.md`; source/test unchanged |
| G11BJI freeze check | G11BJH | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bji-v4-development-frozen-test-provenance-bootstrap-owner-freeze-independent-check.md`; source/test unchanged |

G11BK remains the preflight/literal-operator endpoint. Source cap, exact grant
map, interpreter/environment, runtime-fd API/attestation, loader namespace, and
close contracts remain inherited.

## Correction 9: G11BL paths and independent tests

Safe G11BL sets remain mandatory safe claim plus every subset of receipt,
transport, and process evidence—eight sets. A finalized schema-B process file is
safe evidence even when transport is absent/unsafe; unsafe content itself is
never staged. Existing-process stop/no-reap stop produce no set/commit.

Independent invented tests cover:

- every schema-A/schema-B reason and mutual-exclusion/type/B-None rule;
- no-reap exact write/fsync/chmod/mode-fsync/parent/close, every partial failure,
  durability, and proof of no Git;
- existing process exact fork-failed/reaped+line4 acceptance versus all
  liveness-unknown stopped states;
- every line-four framing/hash/cross-line/attempt/terminal/capture/overflow
  relationship mutant;
- full P1 commit/lost-status reuse, exact P2 re-snapshot, semantic-payload freeze,
  post-G11BL identity binding, O_EXCL G11BM write, one-path stage/commit;
- unsafe-claim direct P2 and no-G11BL attempt identity None;
- Popen DEVNULL/pipes/selector/internal-error-fd lifecycle, caps/deadlines,
  close_fds/pass_fds and pre/post `{0,2}` leak mutants;
- every G11BM new field/row/publication stop and all G11BJC-I path/parent/blob
  topology mutants;
- inherited claim/process/gate/reap/runtime-fd/transport/receipt/unsafe tests.

Tests prove no semantic success without schema-A exact equality, no publication
from nonquiescent process evidence, no G11BM construction before P1 identity,
no self-commit field, and no eligible access. Production helpers remain
forbidden as expected oracles.

## Privacy, access, rollback, limitations, and next gate

Process line four stores bounded schemas, hashes, lengths, enums, and booleans,
not raw capture/B/private identifiers. Git subprocess output is bounded private
operator evidence and never copied into research/runtime records. Existing/
unsafe stops preserve no unbounded content.

This correction does not execute tests, prove prior-owner liveness outside the
accepted terminal schemas, or establish eligible provenance. Same-uid and local
filesystem trust limits remain inherited.

While uncommitted, rollback is deletion of this one G11BJB document. Its exact
commit is unavailable until authorized commit and is not prewritten. G11BJ/
G11BJA remain committed failed evidence.

Observed G11BJB documentation accounting:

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
authorized after a G11BJB documentation commit = independent G11BJC correction check only
G11BJB passing decision = not claimed
G11BJD correction anchor = unauthorized pending passing G11BJC
G11BJE bootstrap implementation = unauthorized
G11BK/G11BL/G11BM runtime and eligible fixed access = unauthorized
```

No implementation may require B where unavailable, publish no-reap/nonquiescent
process evidence, omit line-four framing relationships, construct complete
G11BM before G11BL identity, leak Git subprocess fds, or conflate publication
failure with runtime success.

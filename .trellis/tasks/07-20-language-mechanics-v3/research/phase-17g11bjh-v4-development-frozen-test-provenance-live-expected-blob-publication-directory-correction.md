# Phase-17G11BJH V4 development frozen-test provenance live-expected-blob and publication-directory correction

## Correction decision and committed interval

Committed G11BJF remains failed nonrecoverable-document/unsafe-prepass evidence
and G11BJG remains its fail-closed independent check. G11BJH is a new standalone
pre-content correction, not an anchor, and does not claim passage.

```text
G11BJF correction commit = a640fb85b471a5c9e5941e64ef4566578e22dc44
G11BJF document Git blob = 65a362d8e8747433cd439be47f72f0eb8f0c31d8

G11BJG independent-check commit = fcf5f1bccad2479c96c8e1f0d79a4cd9760f6a22
G11BJG parent = a640fb85b471a5c9e5941e64ef4566578e22dc44
G11BJG document Git blob = cda9b973d3f03f17238069f1eda772072d509a4c
G11BJG changed paths = exactly one added G11BJG research document
```

```text
G11BJG decision = fail closed
G11BJH status = draft correction
implementation/runtime/eligible authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
bind lost G11BM commit reuse to the exact live expected blob, make P2 directory
ownership/fd transitions reachable from {0,2}, and make every unsafe branch's
nested reason, safe set, parent, and attempt identity mechanically consistent
```

Hypothesis:

```text
live-memory expected-blob equality plus a grant-bound fresh directory walk and
exact unsafe branch topology close all remaining G11BJG trust gaps
```

This interval is documentation-only. It reads committed G11BJG protocol evidence
and does not execute code/tests or access eligible fixed metadata/content.

## Correction 1: lost G11BM commit reuse requires live expected bytes/blob

Before the one G11BM commit command, the continuous live publisher retains the
exact frozen G11BM bytes object and its precomputed Git blob ID. If the command
status is lost while that same process remains live, reuse is permitted only if:

- HEAD is exactly one direct child of expected G11BL/G11BK parent;
- the child has one parent and changes exactly the G11BM path;
- committed G11BM blob equals the retained precomputed expected blob;
- expected bytes/blob still belong to the same frozen P2 payload;
- index/worktree/dirty/fd/unsafe-residual checks pass.

Optional bounded worktree comparison may confirm local consistency but never
replaces expected-blob equality. No second commit is issued.

A postcrash/new invocation has no retained live expected bytes/blob. Even if HEAD
is a structurally correct one-path child, exact external stop is:

```text
committed_g11bm_semantic_verification_unavailable_stopped
```

It does not treat arbitrary commit-tree bytes as semantic authority, does not
reconstruct vanished payload, and does not issue another commit. This is an
external publication-verification stop, not a G11BM runtime variant.

## Correction 2: exact P2 directory/fd lifecycle

P2a and P2b are separate directory stages. Each begins with exact parent fd set
`{0,2}` and ends at `{0,2}`. The set is not claimed during the directory walk.

Each stage performs:

1. fresh open `.` as repository root with O_PATH/O_DIRECTORY/O_NOFOLLOW/
   O_CLOEXEC;
2. fstat/grant verification against the root identity entry below;
3. component-wise open `.trellis`, `tasks`,
   `07-20-language-mechanics-v3`, and `research`, each O_RDONLY/O_DIRECTORY/
   O_NOFOLLOW/O_CLOEXEC relative to the prior fd;
4. owner/mode/private-identity relationship verification at every component;
5. basename metadata check and, only in fresh P2a, relative O_EXCL creation;
6. required research-directory fsync;
7. reverse close file if open, research, task, tasks, `.trellis`, and root;
8. final `/proc/self/fd` verification back to `{0,2}`.

Allowed transient parent fd set grows only by the exact ordered root/component
fds and optional G11BM file fd. All are distinct ints >=3. No symlink, alternate
component, absolute path, `..`, retained runtime root fd, or unlisted fd is
admitted. P2b repeats a fresh verified walk; it does not reuse P2a dirfds.

## Correction 3: publication-directory grant identities

Grant adds exact ordered `publication_directory_identities` map:

```text
schema
schema_version
repository_root
dot_trellis
tasks
task_directory
research
```

Schema is `phase-17g11-v2-publication-directory-identities-v1`, version 1. Each
nested entry is an exact built-in dict with key order:

```text
token
expected_parent_token
expected_owner_relation
allowed_mode
private_identity_attestation_sha256
```

Exact token values are `repository_root`, `dot_trellis`, `tasks`,
`task_07_20_language_mechanics_v3`, and `research`. Parent token is None for root
and the immediately preceding token for every child. Owner relation is exact
`same_trusted_operator_uid`. Allowed mode is an exact non-bool built-in int
frozen by preflight, permission bits 0..0777, with group/world write forbidden.
Private identity attestation SHA is exact lowercase 64-hex over private
device/inode/type/owner/mode/parent relationships; those private values are not
publicly projected.

Parent validates root cwd/grant relation and every child-parent identity. Any
token/order/type/mode/owner/hash/relationship disagreement stops before final
basename metadata or creation.

## Correction 4: unsafe top-level and nested line-four binding

Metadata-only prepass selects exact top-level primary first:

```text
unsafe claim > unsafe process > unsafe receipt > unsafe transport
```

For terminally reaped unsafe receipt, line-four schema B nested reason is exactly
`unsafe_receipt`; top-level G11BM variant must be
`attempt_evidence_mismatch_unsafe_receipt`. For unsafe transport, nested reason
is exactly `unsafe_transport` and top-level variant is the corresponding unsafe-
transport mismatch. Child exit/nonzero/signal/parent-close reasons cannot replace
these nested values. A mismatch between nested/top-level pair invalidates G11BM.

Unsafe receipt timing is exact:

1. metadata prepass identifies unsafe receipt and independently metadata-safe
   transport without opening either content;
2. parent writes/finalizes schema-B line four with `unsafe_receipt`;
3. only after line-four finalization may P1 perform one bounded preservation-
   only read of independently safe transport;
4. transport bytes are never parsed as envelope, never validated for B, never
   fed back into line-four reason, and never expose E/W/P;
5. transport read count is outer preservation evidence only; semantic content/
   E/B visibility remains None.

Unsafe transport content is never read. If receipt and transport are both unsafe,
two-residual stop applies with no Git.

## Correction 5: exact unsafe branch parents, sets, and attempt identity

| branch | G11BL parent/change | G11BM parent | `attempt_evidence_commit` | residual |
| --- | --- | --- | --- | --- |
| unsafe claim | no G11BL | G11BK | None | unsafe claim only |
| unsafe process pre-fork | G11BL direct child of G11BK, exact set `{claim}` | exact G11BL | G11BL commit | unsafe process only |
| unsafe receipt post-reap | G11BL direct child of G11BK, exact set `{claim,process}` or `{claim,transport,process}` when preservation-only transport is independently safe | exact G11BL | G11BL commit | unsafe receipt only |
| unsafe transport post-reap | G11BL direct child of G11BK, exact set `{claim,receipt,process}` | exact G11BL | G11BL commit | unsafe transport only |

Every set is one inherited mandatory-claim powerset set. Unsafe bytes are never
staged. Exact G11BL commit/lost-status rules apply before P2 content binding.
Unexpected receipt/transport under unsafe-process/no-child, missing required safe
process after reaped unsafe branches, a second residual, or unrelated dirty path
stops publication.

## Correction 6: G11BM rows, projections, and visibility

Exact rows/projections enforce:

- lost live commit reuse requires expected blob equality;
- postcrash committed-child verification unavailable is external stop;
- unsafe receipt/transport top-level and nested reasons match exactly;
- preservation-only transport under unsafe receipt has read count but E/B/W/P
  all None and cannot alter semantic reason;
- unsafe claim has no process/line4/G11BL and attempt commit None;
- unsafe process has claim-only G11BL and no child evidence;
- unsafe transport retains safe claim/receipt/process only;
- valid safe B under nonzero/signal still selects schema A and retains E/B,
  while later terminal-status gate prevents semantic success.

No committed child blob is accepted merely from path shape. Publication stops
remain external and never fabricate runtime success.

## Correction 7: superseding topology

| phase | direct parent | exact changes |
| --- | --- | --- |
| G11BJH correction | G11BJG | this G11BJH document only |
| G11BJI independent check | G11BJH | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bji-v4-development-frozen-test-provenance-live-expected-blob-publication-directory-independent-check.md` |
| G11BJJ correction anchor | G11BJI | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjj-v4-development-frozen-test-provenance-live-expected-blob-publication-directory-anchor.md` |
| G11BJKA bootstrap implementation | G11BJJ | bootstrap source + focused test + `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjka-v4-development-frozen-test-provenance-bootstrap-owner-implementation.md` |
| G11BJKB bootstrap check | G11BJKA | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkb-v4-development-frozen-test-provenance-bootstrap-owner-implementation-independent-check.md` |
| G11BJKC implementation anchor | G11BJKB | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkc-v4-development-frozen-test-provenance-bootstrap-owner-implementation-anchor.md` |
| G11BJKD source/test freeze | G11BJKC | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkd-v4-development-frozen-test-provenance-bootstrap-owner-source-test-freeze.md`; source/test unchanged |
| G11BJKE freeze check | G11BJKD | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjke-v4-development-frozen-test-provenance-bootstrap-owner-freeze-independent-check.md`; source/test unchanged |

G11BK remains the later preflight/literal-operator endpoint. Earlier source cap,
grant, interpreter, runtime-fd, namespace, loader, process, transport, and Git
contracts remain inherited unless explicitly superseded.

## Correction 8: independent tests

Independent invented tests cover:

- same-live retained expected bytes/blob lost-status reuse, blob mismatch,
  postcrash committed-child stop, arbitrary one-path child rejection, and no
  second commit;
- P2a/P2b `{0,2}` before/after, fresh root O_PATH open, every component fd/mode/
  owner/private-attestation mutation, exact transient sets, reverse close, and
  no retained runtime root assumption;
- every publication-directory map key/order/type/token/parent/mode/owner/hash
  mutation;
- unsafe top-level/nested pair mutants, child-exit preemption attempts,
  line4-before-preservation timing, transport preservation read with parse/E/B
  feedback probes, and two-unsafe stop;
- exact unsafe claim/process/receipt/transport parent/set/attempt/residual rows,
  G11BL direct-child/lost-status identities, and unrelated-path stops;
- G11BM visibility/count/projection rows and all G11BJI-E topology mutants;
- inherited fresh-live P2, line4, reap, process, Popen, runtime-fd, transport,
  receipt, and G11BL tests.

Tests prove committed content is tied to live expected bytes, directory trust is
reachable from `{0,2}`, unsafe preservation cannot influence semantics, and no
eligible access occurs. Production helpers remain forbidden as expected oracles.

## Privacy, access, rollback, limitations, and next gate

Publication-directory identities expose only fixed public tokens, owner
relationship, mode, and private attestation hashes—not private device/inode or
absolute paths. Expected G11BM bytes/blob remain live private publication state.
Unsafe evidence remains metadata-only; preservation-only transport never enters
semantic projections.

This correction intentionally stops postcrash semantic verification when live
expected bytes are unavailable. It does not execute tests or establish eligible
provenance.

While uncommitted, rollback is deletion of this one G11BJH document. Its exact
commit is unavailable until authorized commit and is not prewritten. G11BJF/
G11BJG remain committed failed evidence.

Observed G11BJH documentation accounting:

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
authorized after a G11BJH documentation commit = independent G11BJI correction check only
G11BJH passing decision = not claimed
G11BJJ correction anchor = unauthorized pending passing G11BJI
G11BJKA bootstrap implementation = unauthorized
G11BK/G11BL/G11BM runtime and eligible fixed access = unauthorized
```

No implementation may reuse a committed child without live expected-blob
equality, claim `{0,2}` while publication dirfds are open, validate directories
against unstated grant identities, let child exit override unsafe nested reason,
or feed preservation-only transport into E/B semantics.

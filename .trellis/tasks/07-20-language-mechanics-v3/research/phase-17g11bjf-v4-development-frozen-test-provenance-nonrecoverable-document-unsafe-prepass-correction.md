# Phase-17G11BJF V4 development frozen-test provenance nonrecoverable-document and unsafe-prepass correction

## Correction decision and committed interval

Committed G11BJD remains failed branch-total publication-recovery evidence and
G11BJE remains its fail-closed independent check. G11BJF is a new standalone
pre-content correction, not an anchor, and does not claim passage.

```text
G11BJD correction commit = 3e57ee2d0434dcfb095f487c5d3cd6e8618a44b3
G11BJD document Git blob = 0e8804494708f1dd7ae3125141aa346e88180366

G11BJE independent-check commit = 0ae0be220f21d17b4a15b9d5ad2d97e501fa9345
G11BJE parent = 3e57ee2d0434dcfb095f487c5d3cd6e8618a44b3
G11BJE document Git blob = 44d5635e7997e065b69a8d59845c68cf4ca4bf2b
G11BJE changed paths = exactly one added G11BJE research document
```

```text
G11BJE decision = fail closed
G11BJF status = draft correction
implementation/runtime/eligible authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
remove every self-file-finalization claim from G11BM, eliminate concurrent
uncommitted-file recovery, and make unsafe metadata precedence occur before any
content read or A/B comparison decision
```

Hypothesis:

```text
fresh-live-only G11BM creation plus commit-tree-only lost-status reuse and one
metadata capability prepass close the remaining G11BJE circularity and race
findings
```

This interval is documentation-only. It reads committed G11BJE protocol evidence
and does not execute code/tests or access eligible fixed metadata/content.

## Correction 1: G11BM contains no self-file finalization facts

`g11bm_document_durability` is removed completely from G11BM root, schemas,
builders, validators, tests, and rows. No replacement field may describe G11BM's
own write, fsync, chmod, directory fsync, close, staging, or commit.

Frozen G11BM bytes contain only runtime/evidence facts, selected semantic or
failure result, bounded projections, limitations, and exact
`attempt_evidence_commit` (G11BL commit or None). The live publisher's successful
file-creation chain is an external publication gate. A failure yields no valid
published record; it is never serialized into the document being finalized.

## Correction 2: uncommitted existing G11BM is nonrecoverable

P2 is fresh-live-only. If expected HEAD is still exact G11BL or authorized G11BK
and the G11BM path already exists, parent performs only safe nofollow metadata
classification, then stops with:

```text
existing_uncommitted_g11bm_publication_stopped
```

This applies regardless of mode0600/0400, complete/partial-looking bytes, size
within cap, or apparent schema validity. Parent does not open/read/reconstruct/
compare/rewrite/stage/delete/chmod the file. O_EXCL is never retried. The rule
avoids racing an original creator/publisher and avoids rebuilding vanished live
semantic payload.

The only lost-status reuse is when HEAD is already one exact one-path direct
child of expected parent. Parent verifies commit tree parent/path/blob directly;
the committed blob is authority. A bounded worktree read may check local
consistency but is not required to derive committed content. Index/worktree/
dirty/unsafe-residual rules must pass before reuse; no second commit is issued.

## Correction 3: unsafe metadata prepass before Schema A/B

Before receipt/transport content read or line-four choice, parent performs exact
nofollow metadata-only classification in this primary order:

```text
unsafe claim > unsafe process > unsafe receipt > unsafe transport
```

Unsafe means symlink, wrong type/link/mode/owner contract, or over-cap. Unsafe
objects are never opened/read/hashed/staged. Two unsafe residuals stop without
Git even though precedence remains deterministic.

Post-reap selection then follows:

1. If unsafe receipt, write Schema-B nested reason `unsafe_receipt`; top-level
   G11BM variant is `attempt_evidence_mismatch_unsafe_receipt`.
2. Else if unsafe transport, write nested reason `unsafe_transport`; top-level
   variant is `attempt_evidence_mismatch_unsafe_transport`.
3. Else perform the authorized bounded safe receipt/transport reads.
4. If valid receipt-bound transport prefix provides exact B, always use Schema A
   and raw compare, regardless of exit71/72/73/74, unknown nonzero, signal, or
   parent-close failure. E/B remain visible; later status/semantic gates still
   force failure where required.
5. Only when B is unavailable select Schema B's safe first-matching child/
   receipt/transport reason.

Thus child-exit reasons are subordinate to comparison capability. Exit71 no
longer discards independently valid E/W/P. Nested Schema-B unsafe reason never
replaces its higher-priority top-level unsafe mismatch and requires no unsafe
content.

Metadata prepass uses only fstatat/lstat-equivalent nofollow type/link/mode/
owner/size booleans and fixed basenames. No private inode/path/size is publicly
projected.

## Correction 4: exact unsafe-branch P1 topology

Unsafe branch sets are exact:

| branch | child/reap context | exact P1 safe staged set | residual |
| --- | --- | --- | --- |
| unsafe claim | pre-process; no authorized fork | no P1/G11BL; direct G11BM branch | unsafe claim only |
| unsafe process | pre-fork process collision; no child | safe claim only | unsafe process only |
| unsafe receipt | terminally reaped | safe claim + safe finalized process + safe transport, where transport metadata/read independently passes; transport is preservation-only and does not expose E/B | unsafe receipt only |
| unsafe transport | terminally reaped | safe claim + safe receipt + safe finalized process | unsafe transport only |

If receipt is unsafe and transport is absent/unsafe/not independently safe, it
is not staged; a second unsafe/unexpected residual stops publication. Unsafe
bytes never enter blob calculations. All staged sets must be one of the inherited
eight claim-plus-subset admitted sets.

## Correction 5: exact nofollow G11BM parent-directory ownership

Fresh P2 opens from the verified repository-root dirfd, component-by-component:

```text
.trellis
tasks
07-20-language-mechanics-v3
research
```

Each component is opened relative to the previous dirfd with
O_RDONLY/O_DIRECTORY/O_NOFOLLOW/O_CLOEXEC, then fstat-verified as trusted-owner
directory with the exact grant-bound mode/identity and no group/world write.
Every intermediate fd is closed exactly once; final research dirfd is retained
only through basename creation and directory fsync.

Exact basename is fixed and contains no slash. Final create is relative to the
research dirfd with O_WRONLY/O_CREAT/O_EXCL/O_NOFOLLOW/O_CLOEXEC mode0600,
regular/link1/owner checked. Parent performs complete bounded write, file fsync,
fchmod0400, mode fsync, research-dir fsync, close file, close research/intermediate
dirfds, then restores exact fd `{0,2}` before Git.

No absolute-path traversal, symlink component, `..`, alternate task/research
directory, or umask-derived mode is admitted.

## Correction 6: fresh-live P2 only and commit-tree lost reuse

P2a requires exact expected parent, clean index, safe evidence snapshot, exact
unsafe residual, fd `{0,2}`, and absent G11BM basename under the verified parent
dirfd. Only this branch may create G11BM.

After the live create/finalization chain succeeds, P2b admits exactly the new
complete G11BM path plus authorized unsafe residual, performs one-path stage,
post-stage snapshot, and one commit. Crash anywhere before committed success
leaves nonrecoverable local publication evidence; a later invocation stops under
Correction 2.

If commit status is lost but HEAD already contains the exact one-path child,
commit-tree verification/reuse applies. There is no semantic-payload
reconstruction requirement and no uncommitted-file recovery path. G11BM's own
commit identity remains absent from content.

## Correction 7: G11BM root and row updates

Replacement root removes every self-finalization field. It retains exact runtime
facts including attempt-evidence commit, process/receipt/transport/capture/line4,
unsafe projections, E/W/P, counts, zero/false maps, and limitations.

Exact rows include:

| observation | result |
| --- | --- |
| valid safe B under any child terminal status | Schema A retains E/B/raw comparison; later status gate selects failure/success |
| B unavailable under safe metadata | Schema B safe reason, E/B None |
| unsafe receipt/transport | nested unsafe reason plus corresponding top-level mismatch |
| unsafe claim/process | corresponding primary mismatch branch without unsafe read |
| existing uncommitted G11BM with HEAD expected parent | external `existing_uncommitted_g11bm_publication_stopped`; no runtime variant/file read |
| HEAD exact committed one-path child after lost status | external commit-tree reuse; document content unchanged |
| fresh create/stage/commit failure | external publication stop, not runtime variant |

No row claims G11BM file durability or original-publisher quiescence from local
bytes/mode.

## Correction 8: retained publication snapshots and bounded-call scope

P1/P2a/P2b/post-stage/commit snapshots from G11BJD remain exact, including
branch-specific HEAD/index/worktree/dirty/fd and unsafe-residual rules. For
existing uncommitted G11BM, snapshot stops before content open/stage. For lost
committed child, commit-tree parent/path/blob is checked before optional
worktree consistency.

The inherited 5-second local non-hostile-call assumption includes each
component-directory open/fstat/close, final nofollow metadata check, G11BM
create/write/fsync/fchmod/research-dir-fsync/close, and all post-reap safe reads.
If unacceptable, preflight refuses authorization. Git subprocesses retain their
separate bounded drain/wait/fd contract.

## Correction 9: superseding topology

| phase | direct parent | exact changes |
| --- | --- | --- |
| G11BJF correction | G11BJE | this G11BJF document only |
| G11BJG independent check | G11BJF | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjg-v4-development-frozen-test-provenance-nonrecoverable-document-unsafe-prepass-independent-check.md` |
| G11BJH correction anchor | G11BJG | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjh-v4-development-frozen-test-provenance-nonrecoverable-document-unsafe-prepass-anchor.md` |
| G11BJI bootstrap implementation | G11BJH | bootstrap source + focused test + `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bji-v4-development-frozen-test-provenance-bootstrap-owner-implementation.md` |
| G11BJJ bootstrap check | G11BJI | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjj-v4-development-frozen-test-provenance-bootstrap-owner-implementation-independent-check.md` |
| G11BJK implementation anchor | G11BJJ | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjk-v4-development-frozen-test-provenance-bootstrap-owner-implementation-anchor.md` |
| G11BJKA source/test freeze | G11BJK | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjka-v4-development-frozen-test-provenance-bootstrap-owner-source-test-freeze.md`; source/test unchanged |
| G11BJKB freeze check | G11BJKA | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkb-v4-development-frozen-test-provenance-bootstrap-owner-freeze-independent-check.md`; source/test unchanged |

G11BK remains the later preflight/literal-operator endpoint. Source cap, grant,
interpreter, runtime-fd, namespace, loader, transport, and publication contracts
remain inherited unless explicitly superseded here.

## Correction 10: independent tests

Independent invented tests cover:

- absence of every G11BM self-write/fsync/close/durability field and mutant;
- existing uncommitted mode0600/0400/complete/partial G11BM always metadata-only
  stop, no open/read/rewrite/stage/delete, and committed-tree-only lost reuse;
- unsafe metadata prepass ordering claim>process>receipt>transport, no-read probes,
  two-unsafe stop, nested reason versus top-level variant;
- valid-B Schema A retention for exit71/72/73/74/signal/unknown and later
  semantic failure; Schema B only when B unavailable;
- exact unsafe-claim/process/receipt/transport P1 sets/residuals and preservation-
  only safe transport under unsafe receipt;
- component-wise G11BM parent open, every symlink/mode/owner/identity mutant,
  relative basename O_EXCL and complete fd restoration;
- fresh-live P2 crashes leaving nonrecoverable file, no recreation, one-path
  commit, lost-status commit-tree reuse, unexpected HEAD/index/worktree stops;
- G11BM root/rows without self-finalization and all G11BJG-K/BJKA-B topology
  mutants;
- inherited line4/reap/process/Git/Popen/runtime-fd/transport/receipt tests.

Tests prove no uncommitted G11BM recovery race, no unsafe read, no loss of valid
E/B due solely to nonzero status, no path traversal, and no eligible access.
Production helpers remain forbidden as expected oracles.

## Privacy, access, rollback, limitations, and next gate

G11BM contains runtime/evidence facts only and no self-file operational claims.
Existing uncommitted files are not read. Unsafe paths are metadata-only and
never projected with private inode/path/size. No raw stdout, pid/status, private
fd/device/path, eligible content, prompt, URL, secret, search evidence, or chat
identifier enters records.

This correction intentionally sacrifices recovery of uncommitted G11BM files to
avoid publisher races and vanished semantic state. It does not execute tests or
establish eligible provenance.

While uncommitted, rollback is deletion of this one G11BJF document. Its exact
commit is unavailable until authorized commit and is not prewritten. G11BJD/
G11BJE remain committed failed evidence.

Observed G11BJF documentation accounting:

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
authorized after a G11BJF documentation commit = independent G11BJG correction check only
G11BJF passing decision = not claimed
G11BJH correction anchor = unauthorized pending passing G11BJG
G11BJI bootstrap implementation = unauthorized
G11BK/G11BL/G11BM runtime and eligible fixed access = unauthorized
```

No implementation may put self-finalization facts in G11BM, recover or repair an
uncommitted existing G11BM file, select Schema B before safe B capability is
known, read unsafe evidence, traverse an unverified parent directory, or retry a
fresh P2 after a crash-created local file.

# Phase-17G11BJJ V4 development frozen-test provenance reaped-Git verification-anchor correction

## Correction decision and committed interval

Committed G11BJH remains failed live-expected-blob/publication-directory
evidence and G11BJI remains its fail-closed independent check. G11BJJ is a new
standalone pre-content correction, not an anchor, and does not claim passage.

```text
G11BJH correction commit = 61c515fd58c4ea04f8529267f6250c71e2517fae
G11BJH document Git blob = 9e394507df3db82162c91b414e695fabfea14d58

G11BJI independent-check commit = 97549481d4bf364c9669ab5a66a43c2447d194d6
G11BJI parent = 61c515fd58c4ea04f8529267f6250c71e2517fae
G11BJI document Git blob = 39116193523421f064c558c208eac3f7dfcdb4ee
G11BJI changed paths = exactly one added G11BJI research document
```

```text
G11BJI decision = fail closed
G11BJJ status = draft correction
implementation/runtime/downstream/eligible authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
make Git-child terminal reap mandatory before repository verification and add
one committed post-publication G11BN verification chain as the only downstream
success discriminator
```

Hypothesis:

```text
reaped fixed Git runners, same-live expected-blob equality, a fresh one-path
G11BN record, and externally grant-bound directory identities close all G11BJI
quiescence and authorization gaps
```

This interval is documentation-only. It reads committed G11BJI protocol evidence
and does not execute code/tests or access eligible fixed metadata/content.

## Correction 1: every Git subprocess has a terminal-reap hard gate

All Git commands use one fixed bounded runner. No caller may inspect HEAD,
index, tree, refs, worktree, Git locks, or start another Git command until that
exact Git child has a retained terminal `waitpid` status satisfying WIFEXITED or
WIFSIGNALED and has been reaped.

Same-live “lost command status” means only:

```text
the fixed runner retained terminal/reaped OS status for the exact Git child,
but return propagation or higher-level command classification was lost while
the same publisher still retains expected bytes/blob
```

ECHILD without retained terminal status, wait error, KILL grace expiry, or any
unreaped/unknown child state maps externally to:

```text
git_child_reap_unavailable_publication_stopped
```

Parent does not inspect HEAD/index/locks, start verification Git, or restart the
commit. No HEAD observation is made while the original child may advance it.

After terminal reap, same-live lost-status verification first requires absence
of `.git/index.lock`, `.git/HEAD.lock`, and the exact target-ref lock, then reads
HEAD before and after tree/index/worktree verification and requires the same
commit both times. Under the fixed non-hostile single-publisher model, exact
parent/path and retained expected-blob equality may then reuse the child. Any
lock, HEAD change, index race, or expected-blob mismatch stops without a second
commit.

## Correction 2: G11BN is the only downstream publication verifier

G11BM commit existence never authorizes G12 or later success. Exact verification
endpoint is G11BN with path:

```text
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bn-v4-development-frozen-test-provenance-post-publication-verification.md
```

After same-live G11BM commit/reuse passes every reap/lock/HEAD/expected-blob
check, the same publisher retains exact G11BM bytes/blob and creates one G11BN
document. Runtime schema is
`phase-17g11-v2-post-publication-verification-record-v1`, version 1, key order:

```text
schema
schema_version
status
protocol_identifier
attempt_id
attempt_evidence_commit
g11bm_parent_commit
g11bm_commit
g11bm_document_blob
expected_g11bm_blob
expected_blob_equal
semantic_payload_sha256
publication_checks
limitations
```

Status is exact `publication_verified`. Commits/blobs are lowercase 40-hex,
attempt/digest lowercase 64-hex, expected equality exact True. Semantic payload
SHA is over the frozen G11BM runtime/evidence payload excluding publication-
verification facts, with exact canonical framing.

`publication_checks` exact ordered dict contains:

```text
git_commit_child_terminally_reaped
git_commit_wifexited
git_commit_exit_code
head_exact_direct_child
one_path_only
g11bm_blob_equals_expected
index_clean
locks_absent
head_stable_across_verification
worktree_consistent
```

All are exact bool True except exit code exact non-bool int 0. G11BN parent is
exact G11BM commit. G11BN contains publication verification only and cannot
change G11BM runtime semantics.

Downstream automation accepts only an exact committed G11BN chain. Same-live
verification is sufficient but not required for later consumption: an exact
committed G11BN is the durable publication attestation and may be independently
verified after restart. A bare committed G11BM without G11BN is permanently
`unverified_publication` and quarantined from G12/later selection.

## Correction 3: G11BN fresh publication and conservative recovery

G11BN contains no own commit identity. Its document bytes are frozen and
precomputed with an expected Git blob before publication.

Fresh publication requires HEAD exact G11BM, clean index, fd `{0,2}`, stable
G11BM tree/blob, no locks/unrelated dirty paths, absent G11BN path, and the exact
grant-bound publication directory walk. Parent creates G11BN O_EXCL mode0600,
writes/fsyncs, fchmod0400, mode-fsyncs, parent-fsyncs, closes, restores `{0,2}`,
stages exactly one G11BN path, verifies expected blob/mode, and commits with the
fixed terminal-reap Git runner.

Lost G11BN commit status may be reused only by the same continuous publisher
that retains exact frozen G11BN bytes/blob and a terminally reaped original Git
child. HEAD must be exact one-path child of G11BM and committed blob must equal
expected blob. No second commit is issued.

Postcrash/new invocation with HEAD exact G11BM and an existing uncommitted G11BN
path stops without reading, recovering, repairing, or recreating the path. It
cannot publish or advance downstream, matching the G11BM conservative-recovery
rule.

If HEAD is already an exact committed one-path G11BN child, a downstream
verifier may instead validate that durable attestation after restart without
live expected bytes. It requires all of the following:

- parent is exact G11BM and the commit changes exactly the G11BN path;
- committed G11BN blob and exact schema/key/order/types are valid;
- `g11bm_commit` equals the parent and `g11bm_document_blob` equals the G11BM
  tree blob;
- `expected_g11bm_blob` equals `g11bm_document_blob`, expected equality is exact
  True, and every `publication_checks` value is exact;
- `semantic_payload_sha256` independently recomputes from the committed G11BM
  canonical semantic payload;
- G11BL/G11BK ancestry, attempt identity, and evidence bindings are consistent
  across the committed chain.

Any schema, blob, digest, ancestry, attempt, publication-check, or path mismatch
quarantines the chain and stops downstream use. Same-live expected G11BN bytes/
blob are required only to create G11BN or reuse a lost G11BN commit status; they
are not a later consumption prerequisite. G11BN contains no own commit field,
so the downstream verifier checks a committed attestation rather than accepting
a self-referential verification claim.

## Correction 4: publication-directory identities are post-commit grant authority

G11BK reviewed template contains exactly one occurrence each of:

```text
ACTUAL_PUBLICATION_DIRECTORY_IDENTITIES_CANONICAL_JSON
ACTUAL_PUBLICATION_DIRECTORY_IDENTITIES_SHA256
```

After G11BK commit and before claim, trusted external operator performs one
component-wise nofollow metadata capture of repository root, `.trellis`,
`tasks`, task directory, and `research`. It constructs the exact bounded
`publication_directory_identities` map from G11BJH, canonical-encodes at a
65,536-byte cap, and computes SHA-256 over canonical data bytes.

Under the inherited exact occurrence/substitution/template-digest rules, the
operator supplies both complete map and digest to the post-commit grant. Grant
root adds exact field order:

```text
publication_directory_identities
publication_directory_identities_sha256
```

The digest is lowercase 64-hex and equals canonical map bytes. Attempt-ID domain
adds NUL-framed directory digest after actual G11BK commit/blob and before the
component freeze identities. Prefork claim attestation and process line one each
bind exact same digest.

Runtime P2/G11BN directory walks compare current identities against that one
externally captured grant map/digest. They never construct a new accepted
baseline. Directory change, map/digest/order/type mismatch, or template
placeholder occurrence/digest failure stops before claim or publication.

## Correction 5: unsafe-receipt transport preservation is total

After terminal reap and finalized line-four B `unsafe_receipt`:

- if transport is absent, exact G11BL safe set is `{claim,process}`;
- if transport is metadata-safe and present, parent performs one bounded
  preservation-only read and close;
- only complete successful read plus close and stable metadata permits exact set
  `{claim,process,transport}`;
- read error, close error, partial bytes, metadata mutation, or retained-buffer/
  worktree disagreement stops with
  `unsafe_receipt_transport_preservation_stopped` and no Git;
- present transport may never be silently omitted while publication continues.

Transport bytes remain unparsed and cannot affect line-four reason/E/B/W/P.
Unsafe transport is a second unsafe residual and stops under the inherited rule.

## Correction 6: G11BM/G11BN rows and endpoint topology

G11BM rows now distinguish:

- committed but bare G11BM = retained negative/quarantined
  `unverified_publication`;
- Git child unreaped/status unavailable = external publication stop, no HEAD
  inspection;
- same-live expected-blob verified G11BM followed by committed G11BN = publication
  verified;
- postcrash HEAD exact G11BM with an existing uncommitted G11BN path = stopped
  without read/recovery/recreation;
- postcrash exact committed one-path G11BN child whose schema, blobs, semantic
  digest, checks, ancestry, and attempt bindings independently verify = durable
  publication verified;
- malformed or inconsistent committed G11BN = quarantined, never downstream
  success;
- unsafe-receipt preservation failure = external no-Git stop.

G11BN is the exclusive post-publication verification endpoint. Its commit is a
direct child of G11BM; G11BM remains direct child of G11BL or authorized G11BK.
G11BL owns runtime artifacts, G11BM runtime result/failure, G11BN publication
verification, and G11BK preflight/literal grant.

## Correction 7: superseding documentation/component topology

| phase | direct parent | exact changes |
| --- | --- | --- |
| G11BJJ correction | G11BJI | this G11BJJ document only |
| G11BJKA independent check | G11BJJ | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjka-v4-development-frozen-test-provenance-reaped-git-verification-anchor-independent-check.md` |
| G11BJKB correction anchor | G11BJKA | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkb-v4-development-frozen-test-provenance-reaped-git-verification-anchor.md` |
| G11BJKC bootstrap implementation | G11BJKB | bootstrap source + focused test + `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkc-v4-development-frozen-test-provenance-bootstrap-owner-implementation.md` |
| G11BJKD bootstrap check | G11BJKC | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkd-v4-development-frozen-test-provenance-bootstrap-owner-implementation-independent-check.md` |
| G11BJKE implementation anchor | G11BJKD | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjke-v4-development-frozen-test-provenance-bootstrap-owner-implementation-anchor.md` |
| G11BJKF source/test freeze | G11BJKE | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkf-v4-development-frozen-test-provenance-bootstrap-owner-source-test-freeze.md`; source/test unchanged |
| G11BJKG freeze check | G11BJKF | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkg-v4-development-frozen-test-provenance-bootstrap-owner-freeze-independent-check.md`; source/test unchanged |

G11BK remains preflight endpoint; G11BL/G11BM/G11BN are exact runtime evidence,
result, and verification endpoints. Exact token equality—not prefix matching—is
mandatory.

## Correction 8: independent tests

Independent invented tests cover:

- every Git command terminal-reap/WIFEXITED/WIFSIGNALED/ECHILD/wait-error/KILL-
  grace branch, proof no HEAD/index/locks/verification command before reap, and
  no commit restart;
- same-live lost return propagation with stable expected blob, index/ref lock
  races, double HEAD stability check, and expected-blob mismatch;
- G11BN exact schema/key/order/types/semantic digest/publication checks, parent/
  path/blob binding, no own commit, fresh O_EXCL one-path publication;
- G11BN lost-status same-live reuse, unreaped Git stop, postcrash uncommitted-path
  no-read/no-recovery stop, and bare G11BM downstream rejection;
- committed G11BN postcrash downstream verification without live expected bytes,
  plus forged schema/blob/semantic-digest rejection and chain quarantine;
- publication-directory placeholders/occurrences/canonical cap/digest/NUL attempt
  framing/grant order, prefork/process bindings, and runtime directory changes;
- unsafe-receipt absent transport, complete preservation read, partial/read/
  close/mutation failure stop, no omission, and no semantic parse;
- G11BM/G11BN endpoint/row/quarantine rules and all G11BJKA-G topology mutants;
- inherited P1/P2, unsafe, line4, process, Git-fd, runtime-fd, transport/receipt
  tests.

Tests prove no repository inspection before Git-child reap, no arbitrary G11BM
authority, no bare-G11BM downstream success, no unverified or forged G11BN
authority, and no eligible access. Production helpers remain forbidden as
expected oracles.

## Privacy, access, rollback, limitations, and next gate

G11BN stores public commits/blobs, hashes, booleans, semantic digest, and bounded
checks only. It contains no own commit, raw G11BM bytes, raw stdout, pid/raw wait,
private fd/device/inode/path, eligible content, prompt, URL, secret, search
evidence, or chat identifier. Directory map exposes only prior sanitized tokens/
hashes.

This correction intentionally leaves postcrash bare G11BM permanently
unverified and stops on an uncommitted existing G11BN path. An exact committed
G11BN may be consumed after restart only through independent durable-chain
verification; live expected identities are not required for that downstream
check. It does not execute tests or establish eligible provenance.

While uncommitted, rollback is deletion of this one G11BJJ document. Its exact
commit is unavailable until authorized commit and is not prewritten. G11BJH/
G11BJI remain committed failed evidence.

Observed G11BJJ documentation accounting:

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
authorized after a G11BJJ documentation commit = independent G11BJKA correction check only
G11BJJ passing decision = not claimed
G11BJKB correction anchor = unauthorized pending passing G11BJKA
G11BJKC bootstrap implementation = unauthorized
G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
```

No implementation may inspect Git state before terminal reap, accept bare G11BM
as downstream success, write G11BN after a postcrash gap, self-approve a freshly
captured directory map, or silently omit a present unreadable transport under
unsafe receipt.

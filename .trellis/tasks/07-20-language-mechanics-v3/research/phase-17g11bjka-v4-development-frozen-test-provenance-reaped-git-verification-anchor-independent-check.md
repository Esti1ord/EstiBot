# Phase-17G11BJKA V4 development frozen-test provenance reaped-Git verification-anchor independent check

## Independent-check decision

Committed Phase-17G11BJJ fails this independent reaped-Git verification-anchor
check. It correctly makes terminal reap mandatory before any repository
inspection, narrows same-live lost status to a reaped Git child, checks locks and
stable HEAD, adds an exclusive G11BN downstream endpoint, binds publication
directory identities into the post-commit grant, and closes unsafe-receipt
preservation failure.

The new G11BN endpoint nevertheless reintroduces the same authenticity gap that
the preceding corrections removed from G11BM. After restart, a downstream
verifier accepts any one-path G11BN child whose public fields, G11BM blob
reference, semantic digest, and self-reported publication checks are internally
consistent. Those values are all computable by an arbitrary author. Nothing in
the committed chain proves that the G11BN bytes came from the same live literal
publisher that retained expected G11BM/G11BN blobs and actually observed the Git
child terminally reaped, locks absent, and HEAD stable.

The booleans `git_commit_child_terminally_reaped`, `locks_absent`, and
`head_stable_across_verification` are historical control-flow attestations. A
restart verifier cannot independently recompute them from Git objects. Schema
validity and a recomputable semantic digest verify consistency, not provenance.

The semantic-payload digest is also underspecified for independent restart
recomputation: the exact extraction from the committed Markdown/runtime record,
included/excluded fields, canonical byte framing, cap, and failure handling are
not fully enumerated. Finally, the variable-length canonical directory JSON
placeholder is added under rules originally designed for fixed substitutions,
without freezing its literal quoting/encoding context and exact position in the
grant root.

```text
G11BJJ independent decision = fail closed
G11BJKB correction-anchor authorization = false
G11BJKC bootstrap implementation authority = false
G11BK/G11BL/G11BM/G11BN runtime authority = false
eligible fixed metadata/content authority = false
```

G11BJJ remains committed failed correction evidence. A new standalone
pre-content correction and independent check are required before an anchor.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11BJJ makes reaped Git verification,
G11BN creation/recovery/downstream use, semantic digest recomputation,
publication grant substitution, unsafe preservation, and endpoint topology
authentic rather than merely self-consistent
```

Hypothesis:

```text
G11BJJ may authorize only G11BJKB if a postcrash verifier can prove G11BN was
authorized by the same live expected-blob publisher without trusting historical
booleans authored inside G11BN itself
```

Scope was limited to committed G11BJJ, committed G11BJI and necessary earlier
committed protocol records, plus exact Git documentation identities. No
eligible fixed content or new metadata was queried. No source, test, fixture,
artifact, fixed input, context/specification, executable, or runtime evidence
was read.

No owner, launcher, bootstrap, publisher, evaluator, pytest, compile, coverage,
or other executable was run.

## Exact committed identity and ownership

```text
G11BJI fail-closed independent-check commit =
  97549481d4bf364c9669ab5a66a43c2447d194d6
G11BJI document Git blob =
  39116193523421f064c558c208eac3f7dfcdb4ee

G11BJJ reaped-Git verification-anchor correction commit =
  764eb9edfaf7015fbe8812f782ff85f20e1d9eec
G11BJJ parent =
  97549481d4bf364c9669ab5a66a43c2447d194d6
G11BJJ document Git blob =
  6b8aecf983b222e85550a304c379fa1dff7381c9
G11BJJ changed paths = exactly one added G11BJJ research document
```

G11BJJ is the direct one-path correction child of G11BJI. Commit isolation and
ancestry pass.

## Git child reap, locks, and stable-HEAD audit

The fixed runner now has the required hard gate. No HEAD/index/tree/ref/lock/
worktree inspection and no second Git command can occur until the exact Git
child has a retained terminal WIFEXITED/WIFSIGNALED status and is reaped.

ECHILD without retained status, wait error, KILL-grace expiry, and unknown child
state stop without inspection or restart. This closes G11BJI's live Git-child
race.

Same-live lost status is narrowly defined as lost higher-level propagation after
terminal OS status was retained. Lock absence, double HEAD read, exact direct
child/path, expected blob, clean index, and worktree checks are then made in a
stable single-publisher interval. Direction passes.

`publication_checks` later requires WIFEXITED and exit0. A commit that updated
HEAD but ended signaled/nonzero remains bare unverified G11BM, which is
conservative.

## G11BN fresh publication and same-live lost reuse audit

Fresh G11BN creation has the correct external shape:

- HEAD exact G11BM;
- clean index, no locks/unrelated dirty paths, stable G11BM tree/blob;
- absent fixed G11BN path under the verified publication directory;
- O_EXCL 0600 write/fsync/chmod0400/mode-fsync/parent-fsync/close;
- restored fd set, exact one-path stage, expected blob verification, and fixed
  reaped Git runner;
- no G11BN own commit identity in content.

Lost G11BN commit status requires the same live publisher, retained expected
G11BN bytes/blob, reaped original Git child, exact parent/path/blob, and no
second commit. This direction passes.

Postcrash uncommitted G11BN is no-read/no-recovery/no-recreate, matching G11BM's
conservative local-file rule.

## Material finding 1: committed G11BN is a forgeable self-attestation

After restart, G11BJJ accepts a committed G11BN child by validating:

```text
exact parent/path/schema/key/types
G11BM tree blob references
expected blob equality fields
semantic payload digest
publication_checks all true/exit0
G11BL/G11BK ancestry and attempt/evidence relationships
```

Every accepted value is public and deterministically computable from the
committed G11BM/G11BL/G11BK chain. An arbitrary author can create a one-path
G11BN child containing the correct G11BM blob, recomputed semantic digest, and
all historical booleans set to their required values.

The verifier cannot recover historical facts such as:

- the G11BM Git child was terminally reaped by the literal publisher;
- that child exited 0 rather than a forged field saying so;
- locks were absent at the verification instant;
- HEAD remained stable across the two live reads;
- worktree consistency was observed before G11BN construction;
- the author retained the live expected G11BM/G11BN objects.

Those are attestations, not derivable Git-tree facts. G11BN contains no signature,
MAC, precommitted expected-G11BN blob, one-time public key, or other authority
that distinguishes the literal publisher from an arbitrary committer.

This repeats the arbitrary one-path-child problem rejected for G11BM. Adding a
new record does not solve provenance when the new record authenticates itself.

Required correction must bind G11BN to authority established before its content
is authored—for example a grant-bound verification public key with a signature
over the exact G11BM/G11BN payload, or another non-self-referential expected-
attestation mechanism. A further unsigned verification document would only
repeat the regress.

## Bare G11BM quarantine audit

Declaring bare G11BM permanently `unverified_publication` and requiring exact
G11BN for downstream progress is the correct fail-closed direction. Postcrash
G11BM existence alone cannot authorize G12.

The quarantine is reliable only if arbitrary G11BN cannot lift it. Material
finding 1 currently permits exactly that. Downstream automation must also use
exact endpoint/token checks and never infer success from consecutive filenames
or commit depth.

## Semantic-payload digest recomputation audit

The digest intends to bind frozen G11BM runtime/evidence semantics while
excluding publication-verification facts. Independent restart verification
requires a closed byte algorithm.

G11BJJ does not fully state:

- whether input is the canonical JSON root embedded in G11BM, the full Markdown
  document, or a selected ordered field sequence;
- the exact included/excluded field list;
- length/NUL/LF framing between schema fields or document sections;
- maximum retained bytes and cap+1 behavior;
- treatment of optional None fields, nested dict/list order, strings, and line
  endings;
- whether the verifier must validate G11BM schema first and reject duplicate or
  noncanonical representations before hashing;
- how limitations/narrative text participates.

Saying "exact canonical framing" without the framing is insufficient for an
independent implementation. Even a perfect digest would prove only G11BM
content consistency, not G11BN author provenance.

## Publication-check exit/status audit

The live publisher can truthfully populate terminally reaped, WIFEXITED,
exit-code0, locks, HEAD stability, index, path, blob, and worktree checks because
it directly observed them. Exact types and all-true requirements are coherent.

After restart, the verifier can independently check parent/path/blob/ancestry and
current schema, but not the historical wait, lock, or double-HEAD observations.
It must treat those fields as signed/authorized attestations, not independently
verified booleans. No such authorization exists today.

## G11BN own commit lost/recovery audit

Same-live lost status is closed by expected G11BN blob equality and terminal
reap. No second commit is issued. This passes.

If the publisher crashes after the G11BN commit, restart verification switches
to the durable-chain path. That path is precisely where Material finding 1
applies. The committed blob is internally valid but its author/control-flow
origin is unproved.

An uncommitted G11BN path correctly stops without read/recovery. No self-file or
self-commit fact is introduced.

## Publication-directory grant substitution audit

G11BJJ assigns the dynamic directory capture to a trusted external operator
after G11BK commit and before claim. It adds exact map/digest placeholders,
65,536-byte canonical cap, NUL-framed attempt binding, and prefork/process digest
projection. Runtime walks compare against that one map and never self-approve a
fresh baseline. This closes G11BJI's grant-owner ambiguity directionally.

Two exact substitution details remain:

1. The canonical JSON replacement is variable-length and contains quotes,
   braces, backslashes, and possibly escape sequences. The reviewed G11BK
   template must specify whether the placeholder is a length-delimited byte
   payload, encoded string, Python literal, shell argument, or another safe
   context. Direct textual insertion can change program syntax or create an
   injection seam.
2. The grant root is said to add the two fields in exact order, but their exact
   position relative to every inherited grant key is not enumerated. The full
   root key order and template digest computation after variable-length
   substitution must be frozen.

The directory map/attempt digest has no intrinsic self-reference: it is captured
after the committed placeholder template exists and does not include G11BM or
G11BN content. The remaining issue is exact safe substitution framing.

## Unsafe-receipt transport preservation audit

The preservation branch is now total:

- absent transport selects `{claim,process}`;
- independently metadata-safe present transport is read once solely for
  preservation;
- full read, close, stable metadata, retained/worktree equality are all required
  for `{claim,process,transport}`;
- partial/read/close/mutation failure stops with no Git;
- present transport cannot be silently omitted;
- transport is never parsed or fed into reason/E/B/W/P;
- unsafe transport is a second residual and stops.

This is consistent with bounded negative-evidence preservation under the
declared controlled-writer/same-uid trust model. Direction passes.

## G11BN endpoint and topology audit

Endpoint ownership is clearly separated:

```text
G11BK preflight/literal grant
G11BL runtime artifact evidence
G11BM runtime result/failure
G11BN post-publication verification
```

The documentation/component topology is:

```text
G11BJJ correction
-> G11BJKA independent check
-> G11BJKB correction anchor
-> G11BJKC bootstrap implementation
-> G11BJKD bootstrap check
-> G11BJKE implementation anchor
-> G11BJKF source/test freeze
-> G11BJKG freeze check
```

G11BJK* phase tokens and G11BK endpoint are distinct exact strings and paths.
Exact-token comparison avoids prefix ambiguity. No direct-parent/path collision
was found. Topology passes.

## Required correction set

A passing successor must at minimum:

1. give G11BN a non-self-referential authenticity proof established before or
   independently of G11BN authorship;
2. prevent an arbitrary one-path child with recomputed public fields from
   lifting bare-G11BM quarantine;
3. define the exact self-contained G11BM semantic-payload extraction, canonical
   framing, caps, schema validation, and digest algorithm;
4. treat historical `publication_checks` as authenticated attestations rather
   than facts independently recoverable from Git trees;
5. retain terminal Git-child reap before all repository inspection and same-live
   expected-blob reuse;
6. freeze safe variable-length publication-directory placeholder encoding,
   full grant-root insertion order, and post-substitution template digest;
7. retain unsafe-receipt preservation stop rules, bare-G11BM quarantine,
   uncommitted G11BN no-read stop, endpoint separation, and exact-token topology.

These are pre-content requirements. G11BJKB cannot repair them as an anchor, and
no implementation may invent them later.

## Checks, decision, and named results

Allowed committed-document/Git checks establish:

```text
G11BJJ commit/parent/blob/one-path ownership = pass
G11BJI -> G11BJJ direct ancestry = pass
Git child terminal-reap hard gate = pass
lock absence/double-HEAD/expected-blob live reuse = pass directionally
bare G11BM quarantine = pass directionally
G11BN schema/fresh publication direction = pass
G11BN same-live lost reuse = pass
G11BN uncommitted postcrash stop = pass
G11BN postcrash schema/blob/chain consistency = pass directionally
G11BN arbitrary-author provenance defense = fail
publication_checks historical authenticity = fail
semantic payload digest self-contained framing = fail
G11BN no-self-field direction = pass
publication-directory external grant owner = pass directionally
directory placeholder safe substitution framing = fail
full grant-root insertion order = fail
unsafe-receipt preservation branch = pass
G11BM/G11BN endpoint separation = pass
bootstrap topology/token collision = pass
G11BJJ independent decision = fail closed
G11BJKB authorization = false
```

These failures are protocol contradictions or missing authenticity bindings. No
source, test, eligible object, or executable access is required to establish
them.

## Privacy, access accounting, and rollback

This record contains only committed documentation identities, public protocol
names, abstract verification/authenticity findings, fixed public component
paths, and content-free counters. It contains no eligible fixed content or new
metadata, source/test content, fixture, artifact/fixed-input value, private
runtime path, fd/device/inode value, raw stdout, chat/private identifier, prompt,
URL, secret, search evidence, or model output.

Observed G11BJKA operations:

```text
eligible fixed content/new metadata queries = 0 / 0
source/test reads = 0 / 0
owner/launcher/bootstrap execution = 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
context/spec operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test modifications = 0 / 0
stage/commit operations = 0 / 0
```

While uncommitted, rollback is deletion of this one G11BJKA document. G11BJJ
remains committed failed reaped-Git verification-anchor correction.

## Known limitations and next gate

This is a documentation, Git-reap, post-publication authenticity, semantic-
digest, grant-substitution, unsafe-preservation, and topology check. It does not
execute Git/path/loader tests or establish eligible provenance.

Next gate:

```text
authorized after G11BJKA documentation commit = new standalone pre-content correction only
G11BJKB correction anchor = unauthorized
G11BJKC bootstrap implementation = unauthorized
G11BK/G11BL/G11BM/G11BN runtime work = unauthorized
eligible fixed metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may accept G11BN historical booleans as proof of their own
truth, let an unsigned one-path child lift bare-G11BM quarantine, hash an
undefined semantic payload, inject variable canonical JSON into an unspecified
template context, or advance downstream before exact authenticated G11BN
verification.

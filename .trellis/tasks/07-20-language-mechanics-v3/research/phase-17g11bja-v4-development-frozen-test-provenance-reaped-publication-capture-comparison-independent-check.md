# Phase-17G11BJA V4 development frozen-test provenance reaped-publication and capture-comparison independent check

## Independent-check decision

Committed Phase-17G11BJ fails this independent reaped-publication and capture-
comparison check. It corrects the most important G11BI findings in the right
direction:

- retained terminal `waitpid` status is a hard gate before child-writable
  receipt/transport reads or Git publication;
- no-reap stops without G11BL/G11BM;
- live raw stdout comparison is projected into a fourth process line instead of
  being reconstructed from digest equality;
- fork-failed receives an explicit two-line finalization chain;
- unsafe process receives primary no-read/no-stage treatment;
- line-two/gate work shares the outer deadline under an explicit bounded local
  syscall trust assumption;
- fd integrity, publication snapshots, separate G11BL/G11BM commits, bootstrap
  topology, exact grant keys, and no-self-commit direction are substantially
  clearer.

The correction is still not total. Line four is defined only after a valid
transport prefix yields exact B and raw comparison can run. Several normal
failure branches—gate failure, bootstrap exit before transport, missing/invalid
receipt or transport prefix, and unsafe transport—cannot produce line four.
Yet the publication protocol requires a valid line-four/process finalization
before staging, while G11BM explicitly promises committed rows for those
branches. Their process fd/finalization/publication path is therefore
unreachable.

The no-reap branch has the same local finalization omission: it permits a third
line and bounded finalization but never freezes the write/fsync/chmod/mode-
fsync/parent-fsync/close sequence. It correctly forbids Git publication, but its
own parent-owned process evidence is not mechanically closed.

Safe pre-existing process evidence also cannot be assumed immutable. An O_EXCL
collision may observe a prior live parent still appending the same process file
or a prior child still running. Bounded bytes/mode do not prove quiescence, and
the new parent cannot terminally reap a child it did not spawn.

Finally, the three-step Git protocol is exact through the G11BL commit but does
not repeat the full index/worktree/dirty snapshot after that commit and before
creating/staging G11BM. It also states that G11BM content is independent of the
G11BL commit result while the retained root contains `attempt_evidence_commit`,
which is knowable only after G11BL commit success or lost-status reuse.

```text
G11BJ independent decision = fail closed
G11BJB correction-anchor authorization = false
G11BJC bootstrap implementation authority = false
G11BK/G11BL/G11BM runtime authority = false
eligible fixed metadata/content authority = false
```

G11BJ remains committed failed correction evidence. A new standalone
pre-content correction and separate independent check are required before an
anchor.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11BJ makes terminal reap,
four-line process evidence, raw capture comparison, failure finalization,
unsafe paths, fd cleanup, publication snapshots, bootstrap identities, and
G11BM rows total and reachable without opening or staging mutable evidence
```

Hypothesis:

```text
G11BJ may authorize only G11BJB if every terminally reaped success or failure
branch can close process evidence, every collision is proven quiescent before
preservation, and both Git commits have exact independent snapshots with no
runtime/publication identity contradiction
```

Scope was limited to committed G11BJ, committed G11BI and necessary earlier
committed protocol records, plus exact Git documentation identities. No
eligible fixed content or new metadata was queried. No source, test, fixture,
artifact, fixed input, context/specification, executable, or runtime evidence
was read.

No owner, launcher, bootstrap, publisher, evaluator, pytest, compile, coverage,
or other executable was run.

## Exact committed identity and ownership

```text
G11BI fail-closed independent-check commit =
  483677b09583a4c38839d1ad58b4cca5d708bb37
G11BI document Git blob =
  8899bcb53a85e30876bfd6dc97809d2e8f1946fb

G11BJ reaped-publication/capture-comparison correction commit =
  f7895e8e58c35ee18931e00091b991707a618a94
G11BJ parent =
  483677b09583a4c38839d1ad58b4cca5d708bb37
G11BJ document Git blob =
  7986e8c9e7fbcdae7852e0f73c52aa30228a88a1
G11BJ changed paths = exactly one added G11BJ research document
```

G11BJ is the direct one-path correction child of G11BI. Commit isolation and
ancestry pass.

## Terminal-reap hard-gate audit

The hard gate is correctly defined:

```text
CHILD_TERMINALLY_REAPED = retained exact waitpid result with
WIFEXITED or WIFSIGNALED
```

Signal delivery, ESRCH, EOF, elapsed grace, ECHILD, or belief that the process
should be dead do not substitute. Before the gate, parent cannot open/read/hash
receipt or transport, construct immutable child evidence, stage G11BL, or write
G11BM. This closes G11BI's mutable-child publication contradiction.

The no-reap external stop is also conservative: only parent-owned process
evidence may be appended/finalized, all child-writable evidence remains
unopened, and no committed G11BL/G11BM is produced.

The no-reap local process finalization is not exact. The alternative third-line
schema is named, but "bounded finalization" does not specify complete write,
file fsync, fchmod0400, mode fsync, parent fsync, process-fd close, failure
precedence, or live/postcrash durability. Line four is forbidden, so it cannot
inherit normal four-line finalization.

Required correction must give no-reap its own exact terminal three-line
finalization and ensure every finalization failure still stops without Git.

## Four-line process evidence and raw-comparison audit

The normal four-line direction is strong:

- line three proves terminal reap and persists bounded capture projection before
  child evidence is opened;
- parent then reads receipt/transport once, recovers exact B, and compares raw
  capture byte-for-byte against B followed by LF;
- line four binds the process prefix and transport prefix and records that raw
  comparison actually occurred;
- recovery trusts the frozen literal parent's comparison attestation instead of
  upgrading equal digest/length to exact bytes;
- the four-line cap 16,384 and retain cap 16,385 are arithmetically correct.

The line-four relationship set is not fully enumerated. A valid attestation must
require at least:

```text
captured_length/SHA/overflow == line-three capture projection
expected_length == len(B) + 1
expected_sha256 == SHA-256(B + LF) under exact framing
transport_prefix_sha256 == exact validated transport lines one/two including LF
process_prefix_sha256 == exact process lines one/three including all LFs
exact_bytes_equal iff the complete raw comparison reached equal end positions
attempt IDs and capture categories agree across all lines
```

G11BJ implies several of these but does not state the complete equality and
derivation rules, especially the exact meaning of `expected_sha256`.

The more serious issue is reachability: exact B does not exist for every reaped
branch. Gate failure, child exit 70/71 before a valid prefix, absent/invalid
receipt, absent/partial/invalid transport prefix, or unsafe transport prevents
raw comparison and therefore prevents the defined line four.

Those are expected failure rows, not exceptional protocol corruption. They need
one alternate terminal process line/finalization path. Without it the process
fd remains open/mode0600 after line three and publication snapshot A cannot
begin.

## Material finding 1: valid-line-four publication makes normal failure rows unreachable

Publication step A begins only after:

```text
terminal reap
valid line-four/process finalization
evidence reads
protocol-fd cleanup
```

G11BM simultaneously defines committed rows for:

```text
bootstrap_gate_release_failed
bootstrap_parent_close_failed
capture_comparison_unavailable
unsafe transport mismatch
transport prefix/receipt failures inherited from earlier matrices
```

Many of these cannot recover B or perform raw comparison. They can have a valid
reaped line three but no valid line four. The table explicitly says line-three-
only means `capture_comparison_unavailable`, yet the publication protocol bars
that state from reaching G11BL/G11BM.

Unsafe transport is the clearest contradiction: it must never be opened, so no
transport prefix SHA or B can be supplied to line four, while the unsafe branch
still promises safe claim/process preservation and a mismatch G11BM record.

Required correction must add an exact terminal no-comparison process schema or
allow a precisely finalized three-line process state for higher-priority
failure branches. It must define its mode/fsync/close order, durability, G11BL
admission, and G11BM variant. A success-capable line four must remain mandatory
only where exact B/raw comparison is actually available.

## Fork-failed and process-path audit

The fork-failed two-line finalization order is now exact and conservative. It
correctly permits only safe claim/process publication and never opens
receipt/transport.

Unsafe process receives a content-free no-read/no-stage branch and fixed
precedence:

```text
unsafe claim > unsafe process > unsafe transport
```

Two unsafe residual paths correctly stop publication.

Safe O_EXCL-collision handling is still unsafe from an immutability standpoint.
A regular bounded mode0600/0400 process file may belong to a prior operator that
is still appending line two, three, or four. Its child may also still be live.
The new parent did not fork that child and cannot satisfy
`CHILD_TERMINALLY_REAPED` for it. One bounded read and matching mode do not prove
the bytes will remain unchanged.

Therefore `attempt_consumed_existing_process`, partial, and invalid safe-process
collisions may consume the attempt and stop retry, but cannot automatically be
staged into G11BL. They need an external quiescence/ownership proof or an exact
publication-stopped branch. Re-reading later would also violate the promised
one-read immutable-buffer model unless separately authorized.

## Filesystem trust, gate, selector, and supervision audit

G11BJ explicitly states the local bounded-syscall trust assumption instead of
claiming an in-process watchdog can interrupt hung fsync. It includes line-two
and gate work in the outer budget, makes the gate nonblocking, and freezes gate
status categories. This is an acceptable declared trust boundary if preflight
is explicitly configured to accept it.

Selector/supervision corrections are directionally sound:

- EOF/error unregister happens once;
- overflow continues drain/discard;
- terminal status prevents later TERM/KILL;
- ESRCH triggers an immediate wait poll but never substitutes for reap;
- primary and secondary cleanup precedence is separated;
- kill and close categories are bounded.

Remaining exactness issues are limited but real:

- the relationship between the 5-second per-syscall assumption and the single
  30-second absolute budget must state which expiry owns the primary outcome;
- `delivered` gate status is a parent write/close observation, not proof that the
  child observed G+EOF; line three must keep those meanings separate;
- no-reap finalization must close selector/stdout/gate fds even if process-file
  finalization itself fails, without entering Git;
- descendant fd noninheritance remains a required independent preflight
  assumption; terminal reap of the direct child alone does not prove arbitrary
  descendants cannot hold pipe/file fds unless that assumption is verified.

No gate deadlock remains under the stated bounded-call assumption and exact
nonblocking release rules.

## Runtime-fd close and checker audit

Attempting both runtime-fd closes in fixed order after bootstrap, retaining
first failure as primary and second as secondary, closes G11BI's loader cleanup
gap. Before/after fstat/F_GETFL/F_GETFD identity checks also strengthen the
private runtime-fd contract.

The static checker direction now explicitly forbids fork, dup, close, exec,
posix_spawn, subprocess/import escapes, and alias/dynamic routes targeting
inherited fds. The exact accepted AST/dataflow algorithm is still deferred to
future frozen source/tests, but the protocol surface is sufficiently named for
a later component implementation check; it does not independently authorize
implementation now.

Publication-time fd assertions are improved to exact `{0,2}` before/after each
Git subprocess. One implementation detail remains: Python `Popen` may create
transient internal error/control fds in addition to declared stdin/stdout/stderr
pipes. If `Popen` remains the literal mechanism, tests and ownership prose must
admit those bounded internal fds during spawn rather than claiming only the
three user-facing pipes exist. Pre/post `{0,2}` checks alone do not describe the
transient set.

## Publication A/B/C and Git-state audit

Pre-stage snapshot A is strong: terminal reap, closed protocol fds, empty
candidate index, exact retained worktree bytes/modes, exact dirty/untracked set,
no G11BM document, and precomputed blob IDs are all required before mutation.

Stage B and post-stage snapshot C also correctly verify exact path/blob/mode,
no conflict/intent-to-add, no unstaged drift, sole unsafe residual, and restored
fd set. G11BL and G11BM are separate commits, and G11BM never shares the G11BL
index mutation.

Two gaps remain after G11BL commit:

1. Before authoring/staging G11BM, the protocol does not repeat the full
   index/worktree/dirty/untracked snapshot. A commit hook, unexpected tool, or
   unrelated local change between commits could introduce paths that the later
   one-path `git add` does not stage but that still violate the evidence
   operation's clean-state contract.
2. Lost-status G11BL reuse verifies direct child/path/blob, but the exact
   post-reuse worktree/index/unsafe-residual state must also be revalidated
   before creating G11BM.

A distinct pre-G11BM snapshot must require exact G11BL HEAD, clean index,
expected tracked evidence, only the authorized unsafe residual, no unrelated
dirty/untracked path, final fd `{0,2}`, and absence of the G11BM path. A matching
post-stage snapshot is required before its commit.

Unsafe-claim direct-G11BM publication also bypasses the mandatory G11BL stage;
it needs its own explicit A/C snapshot rather than relying on the normal
three-step wording.

## Material finding 2: complete G11BM content conflicts with G11BL commit independence

G11BJ says semantic selection is pre-commit and publication cannot change
`evidence_variant` or document content. It later says complete G11BM content is
authored only after G11BL commit success or exact lost-status reuse.

The inherited G11BM root includes:

```text
attempt_evidence_commit
```

That value is unavailable before the G11BL commit exists. Therefore complete
document content cannot be independent of the G11BL commit result. Only the
runtime semantic payload and `evidence_variant` can be frozen pre-commit; the
publication envelope containing the exact G11BL identity is necessarily bound
after commit/reuse.

This is not G11BM self-reference, but the protocol must state the two-stage
construction explicitly and prove that adding the G11BL identity cannot alter
runtime semantics. As written, the pre-commit/no-content-change and post-G11BL
authoring statements conflict.

## Bootstrap identities and topology audit

The ordered bootstrap grant key list is now exact. Commit/blob/SHA/length types,
1,048,576-byte cap, interpreter, environment, runtime-fd API, same-byte loader,
namespace, and close contracts remain bound.

The superseding topology is internally consistent:

```text
G11BJ correction
-> G11BJA independent check
-> G11BJB correction anchor
-> G11BJC bootstrap implementation
-> G11BJD implementation check
-> G11BJE implementation anchor
-> G11BJF source/test freeze
-> G11BJG freeze check
```

G11BJA no longer denotes the bootstrap implementation from the superseded G11BH
plan; G11BJ explicitly reallocates it to this independent check. No live parent
token or exact path collision remains after that supersession. G11BJB may be
authorized only if this check passes; it does not.

## G11BM fields and row audit

The new fields cover unsafe process, gate release, child reap, capture source,
line-four attestation, and parent close errors. No-reap correctly has no
committed G11BM. Unsafe precedence and fork-failed durability are represented.

The rows are not reachable until Material finding 1 is corrected. In
particular, these require a finalized process state without valid comparison:

- `bootstrap_gate_release_failed`;
- `bootstrap_parent_close_failed` when it precedes runtime B recovery;
- `capture_comparison_unavailable`;
- unsafe transport and invalid transport-prefix variants;
- bootstrap failure before durable transport prefix.

G11BM also needs exact fields for the alternate no-comparison process
attestation/durability and a publication-stop result for nonquiescent existing
process collisions. Publication snapshot failure remains external and must not
become a runtime variant.

## Retained transport integration audit

The inherited transport remains sound:

```text
terminal attestation <= 4,096 bytes including LF
canonical envelope <= 4,194,305 bytes including LF
prefix file fsync + parent fsync before T6
outcome <= 4,096 bytes including LF
total cap 4,202,497; retain cap 4,202,498
```

Terminal reap correctly precedes receipt/transport reads. A valid prefix can
bind line four to exact B and the receipt. Mode0400 still requires exit0 and
capture comparison; mode0600 never finalizes semantics.

Transport failure must remain publishable as negative evidence after reap,
which is why an alternate finalized no-comparison process state is mandatory.

## Required correction set

A passing successor must at minimum:

1. define exact no-reap third-line write/fsync/chmod/mode-fsync/parent-fsync/
   close and durability semantics with no Git publication;
2. add an exact terminal no-comparison process state for reaped branches where
   B/raw comparison is unavailable, including gate, bootstrap, receipt,
   transport, and unsafe-transport failures;
3. make valid line four mandatory only for comparison-capable branches and keep
   semantic success impossible without it;
4. enumerate every line-four cross-line equality and exact SHA framing rule;
5. stop publication of safe existing-process collisions until prior owner/child
   quiescence and immutability are independently established;
6. freeze the per-syscall-versus-outer-deadline precedence and complete no-reap
   cleanup without Git;
7. account for bounded transient `Popen` internal fds or use a literal spawn
   mechanism with an exact fd set;
8. add a full post-G11BL/pre-G11BM and post-G11BM-stage index/worktree/dirty/fd
   snapshot, including lost-status reuse and unsafe direct-G11BM branches;
9. split pre-commit runtime semantic freezing from post-G11BL binding of
   `attempt_evidence_commit` without allowing semantic mutation;
10. add G11BM fields/rows for finalized no-comparison process evidence and
    nonquiescent collision publication stop;
11. retain terminal reap as a hard gate, exact fork-failed finalization, unsafe
    precedence, separate G11BL/G11BM commits, bootstrap grant/topology, and the
    three-line transport contract.

These are pre-content requirements. G11BJB cannot repair them as an anchor, and
no implementation may invent them later.

## Checks, decision, and named results

Allowed committed-document/Git checks establish:

```text
G11BJ commit/parent/blob/one-path ownership = pass
G11BI -> G11BJ direct ancestry = pass
terminal reap hard gate = pass
no-reap no-Git stop = pass
no-reap local process finalization = fail
live raw comparison and line-four direction = pass
recovered line-four attestation direction = pass
line-four cross-line exact relationships = fail
four-line cap/read bound = pass
failure branch process finalization without B = fail
fork-failed two-line finalization = pass
unsafe-process primary branch = pass directionally
safe existing-process immutability = fail
filesystem bounded-call trust statement = pass
gate/supervision/selector direction = pass directionally
runtime-fd two-close integrity = pass
publication final fd assertions = pass directionally
Popen transient-fd accounting = fail
pre-stage G11BL snapshot = pass
G11BL exact stage/post-stage snapshot = pass
post-G11BL pre-G11BM snapshot = fail
unsafe direct-G11BM publication snapshot = fail
separate G11BL/G11BM commits = pass
G11BM pre-commit semantics versus attempt_evidence_commit = fail
bootstrap grant key order = pass
G11BJA-G topology/full paths = pass
G11BM field direction = pass
G11BM failure-row reachability = fail
transport integration = pass directionally
G11BJ independent decision = fail closed
G11BJB authorization = false
```

These failures are protocol contradictions or missing observable branches. No
source, test, eligible object, or executable access is required to establish
them.

## Privacy, access accounting, and rollback

This record contains only committed documentation identities, public protocol
names, abstract process/publication findings, fixed public component paths, and
content-free counters. It contains no eligible fixed content or new metadata,
source/test content, fixture, artifact/fixed-input value, private runtime path,
fd/device/inode value, raw stdout, chat/private identifier, prompt, URL, secret,
search evidence, or model output.

Observed G11BJA operations:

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

While uncommitted, rollback is deletion of this one G11BJA document. G11BJ
remains committed failed reaped-publication/capture-comparison correction.

## Known limitations and next gate

This is a documentation, process-finalization, collision, publication, recovery,
and topology check. It does not execute fork/gate/selector/Git/loader tests or
establish eligible provenance.

Next gate:

```text
authorized after G11BJA documentation commit = new standalone pre-content correction only
G11BJB correction anchor = unauthorized
G11BJC bootstrap implementation = unauthorized
G11BK/G11BL/G11BM runtime work = unauthorized
eligible fixed metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may require line four where B cannot exist, publish a
line-three-only process file without exact finalization, stage a colliding
process path whose owner may still be live, reuse digest equality as raw
comparison, skip the post-G11BL dirty snapshot, or claim complete G11BM content
was frozen before its G11BL identity existed.

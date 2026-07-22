# Phase-17G11BJE V4 development frozen-test provenance branch-total publication-recovery independent check

## Independent-check decision

Committed Phase-17G11BJD fails this independent branch-total publication-
recovery check. It resolves many G11BJC findings in the right direction:

- schema-B reasons now have an explicit first-match table and read permissions;
- line-four A restores the exact `raw_comparison_performed` field and schema-B
  digest framing is specified;
- successful-fork, fork-failed, unsafe, and recovered P1 entry gates are split;
- complete mode0600 existing process evidence is stopped;
- G11BM has explicit P2a/P2b creation snapshots, fixed 0600-to-0400 creation,
  bounded existing-file recovery, and lost-commit direct-child reuse;
- unsafe-claim direct P2, extended local-call trust, durability rows, and the
  G11BJE-K topology are explicit.

One decisive self-attestation problem remains. G11BM contains
`g11bm_document_durability`, but `live_finalized` becomes true only after the
G11BM bytes have already been written, fsynced, chmodded, parent-fsynced, and
closed. Writing `live_finalized` beforehand makes a crash-recovered complete
file falsely claim a chain that may not have completed. Writing
`postcrash_unknown` beforehand makes a genuinely live-finalized file unable to
record its stronger state. The field cannot attest its own file finalization.

Recovery also admits complete mode0600/0400 G11BM without proving the original
creator/publisher is quiescent. A live prior parent may still fchmod, stage, or
commit while recovery performs the same P2 operations. O_EXCL prevents a second
writer, not a second publisher.

Additional material gaps remain: schema-B priority can suppress the inherited
valid-prefix E/W/P visibility for exit71 and can diverge from unsafe primary
precedence; fork-failed P1 is named but the exact inherited snapshot clauses it
replaces are not fully restated; unsafe-process P1/no-P1 topology remains
implicit; and G11BM recovery says it reconstructs bytes using a "frozen semantic
payload" that may have existed only in vanished live memory unless a complete
deterministic derivation from committed evidence is frozen.

```text
G11BJD independent decision = fail closed
G11BJF correction-anchor authorization = false
G11BJG bootstrap implementation authority = false
G11BK/G11BL/G11BM runtime authority = false
eligible fixed metadata/content authority = false
```

G11BJD remains committed failed correction evidence. A new standalone
pre-content correction and separate independent check are required before an
anchor.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11BJD makes reason selection,
branch-specific P1, G11BM O_EXCL creation/recovery, P2 snapshots, lost commit,
unsafe branches, durability, and topology exact without circular or concurrent
publication claims
```

Hypothesis:

```text
G11BJD may authorize only G11BJF if every recovered G11BM byte is derivable from
durable prior evidence, no field attests finalization of the file containing
that field, and no recovery publisher can race a still-live original publisher
```

Scope was limited to committed G11BJD, committed G11BJC and necessary earlier
committed protocol records, plus exact Git documentation identities. No
eligible fixed content or new metadata was queried. No source, test, fixture,
artifact, fixed input, context/specification, executable, or runtime evidence
was read.

No owner, launcher, bootstrap, publisher, evaluator, pytest, compile, coverage,
or other executable was run.

## Exact committed identity and ownership

```text
G11BJC fail-closed independent-check commit =
  b724bcf0fe3d7bb83f40ef0d685147c9cc90e3b6
G11BJC document Git blob =
  19d31dbad6d707454234950e1e01e25b200780e2

G11BJD branch-total publication-recovery correction commit =
  3e57ee2d0434dcfb095f487c5d3cd6e8618a44b3
G11BJD parent =
  b724bcf0fe3d7bb83f40ef0d685147c9cc90e3b6
G11BJD document Git blob =
  0e8804494708f1dd7ae3125141aa346e88180366
G11BJD changed paths = exactly one added G11BJD research document
```

G11BJD is the direct one-path correction child of G11BJC. Commit isolation and
ancestry pass.

## Schema-B first-match and read-permission audit

The table now gives a deterministic first-match mechanism, exact trigger
families, and allowed-read boundaries. Gate failure and exit70 avoid receipt/
transport content reads; unsafe paths remain unread; safe negative reads are
bounded. `wrapper_unavailable` is an explicit final catch-all.

Two cross-protocol conflicts remain.

First, `child_exit_71` always selects schema B with E/B None. Earlier durable-
prefix rules explicitly permitted E/W/P recovery when later bytes independently
satisfy the valid receipt-bound prefix even though prefix durability failed and
T6 was forbidden. G11BJD expressly allows schema A for exit72/73 and other
nonzero exits with valid B but excludes exit71. That silently retracts valid
negative E/W/P evidence without stating a supersession rationale.

Second, child exit/signaled and parent-close reasons precede
`transport_unsafe`. G11BM still says unsafe transport is the primary mismatch.
Thus one attempt can have line-four reason `child_exit_74` while its top-level
variant is unsafe transport. Nested reason versus primary variant may differ,
but the document must explicitly bind that relationship and prove no unsafe
content was needed to decide comparison unavailable.

The trigger "comparison unavailable" for exit74/signal/other nonzero also
requires a preliminary safe metadata/read capability pass before the first-
match loop. That prepass, its stop conditions, and its relationship to the
listed allowed reads are not separately frozen.

Required correction must preserve or explicitly supersede valid-prefix E/W/P,
define unsafe-primary versus nested-reason semantics, and freeze the capability
prepass before first-match selection.

## Line-four framing audit

Schema A's exact key order and `raw_comparison_performed` name are restored.
Expected B+LF framing, captured relationships, process-prefix and transport-
prefix digests, attempt/terminal binding, overflow, and end-position equality
remain inherited.

Schema B now defines `capture_projection_sha256` over canonical nested capture
data bytes excluding LF and process-prefix SHA over exact lines one-three with
LF. It keeps B-derived fields None and does not hash unsafe/absent transport.

These framing corrections pass directionally. A future checker must still use
independent expected bytes rather than production encoders, as inherited.

## No-reap and branch-specific P1 audit

No-reap retains exact third-line finalization and no-Git stop. This passes.

G11BJD correctly stops every existing process mode0600 state and accepts only
mode0400 terminal content for collision preservation. This removes the known
mode-change race after complete process bytes.

Fork-failed/no-child now has its own entry gate and no longer requires reap or
line four. It stages only safe claim/process and never opens receipt/transport.
The direction is correct, but the branch table does not fully restate which
common P1 conditions remain mandatory: exact HEAD/parent, clean index, retained
buffer/blob/mode checks, final fd set, unrelated dirty exclusions, and lost-
status reuse. Saying "branch-specific gate" while inheriting a previously
successful-fork snapshot leaves room for implementation divergence.

Unsafe process/transport likewise says only branch-specific safe evidence may
enter P1 but does not give one exact P1/no-P1 choice. Unsafe process occurs at
pre-fork process O_EXCL collision and cannot justify reading prior receipt/
transport. Its exact safe set should normally be claim-only, while unsafe
transport after a reaped child may admit safe claim/receipt/process. These must
not share an implicit topology.

## Material finding 1: G11BM file durability is self-attesting

G11BM root contains:

```text
g11bm_document_durability = live_finalized | postcrash_unknown
```

Live finalization is defined by the result of:

```text
write complete G11BM bytes
file fsync
fchmod0400
file fsync for mode
parent directory fsync
close
```

The field is part of the bytes written before those operations complete.
Therefore:

1. If bytes contain `live_finalized`, a crash after complete write but before
   any later gate leaves a recoverable file that falsely claims finalization.
2. If bytes contain `postcrash_unknown`, successful completion cannot update the
   field without rewriting the frozen O_EXCL file.
3. Recovery cannot simply treat the value as "effective" postcrash while also
   requiring byte equality to independently reconstructed expected content.
   Expected bytes would differ depending on whether the field is normalized.

This is the same self-reference class avoided for G11BM's own commit identity.
File durability must be external evidence—operator memory for the live run, a
later publication record, or a recovery classification—not a field inside the
file whose finalization it describes.

Required correction must remove this field from frozen G11BM bytes or redefine
it as a non-self-attesting planned state that never claims the later chain. Live
versus recovered file durability may be reported outside G11BM content.

## Material finding 2: existing G11BM recovery lacks original-publisher quiescence

G11BJD accepts a complete exact mode0600 or mode0400 G11BM file for recovery.
Mode0600 can be observed while the original creator is between write, fsync,
chmod, or a failure path. Mode0400 can be observed while it is between mode
fsync, parent fsync, close, P2b staging, or commit.

Content is no longer supposed to change after complete write, but Git index and
HEAD can still change. A recovery operator can race the original operator:

- both can enter P2b;
- both can stage the same path;
- one can commit while the other evaluates expected parent/index state;
- lost-status logic can misclassify an actively progressing first commit as a
  recovery case.

O_EXCL proves one file creator, not one active publisher. G11BJD applies a
quiescence stop to existing process mode0600 but not to the G11BM file that is
closer to Git mutation.

Required correction must require an exact external original-command terminal/
lost-status observation before existing-file recovery, or use a durable
publication-owner lock/phase record with its own no-retry semantics. At minimum,
mode0600 must not be treated as publisher-quiescent.

## Existing-file reconstruction audit

Recovery requires one bounded read and byte equality against independently
reconstructed complete G11BM content. This is sound only if every input is
durable and deterministic.

Committed G11BL identity, safe evidence blobs, process line4, fixed schemas, and
unsafe content-free metadata can reconstruct much of the runtime record. The
phrase "frozen semantic payload" is insufficient after parent crash if that
payload existed only in private memory. Exact derivation of status, variant,
E/W/P, counts, limitations, ordering, whitespace, and Markdown/schema framing
must be specified from committed evidence or another durable bounded record.

The self-attesting durability field makes reconstruction circular even if all
other semantic fields are deterministic. Unsafe-claim no-G11BL recovery also
must derive the same content-free projection without opening the unsafe path.

Required correction must freeze a canonical deterministic G11BM byte builder
whose complete inputs are all recoverable and which excludes self-derived file
finalization facts.

## P2a/P2b, G11BM path, and dirty-state audit

P2a and P2b now correctly distinguish absent pre-create from exact-present
post-create state. Initial mode0600, final0400, file/mode fsync, parent fsync,
close, exact one-path stage, and post-stage dirty/index/fd checks are named.

The exact G11BM parent directory is described only as the inherited runtime-
result research path. The literal operator had closed protocol dirfds and fd set
`{0,2}` before publication. It must open the repository/task/research parent
component-by-component nofollow, verify exact directory identity/mode/owner,
create relative to that dirfd, fsync it, close it, and restore `{0,2}`. O_NOFOLLOW
on only the final file does not bind intermediate components.

Existing-path recovery also needs a branch-specific P2 snapshot before reading:
expected HEAD, clean index, exact safe evidence, only authorized residuals, and
no unrelated user dirty path. P2b after a recovered file must require exact
present bytes/mode and no creator fd, not assume the live-creation chain.

User or tool dirty changes between P2a and P2b are correctly caught only if P2b
explicitly repeats the whole dirty/untracked set after creation. G11BJD states
that direction; it should remain a literal snapshot, not merely inherited prose.

## Lost commit and self-reference audit

Lost G11BM commit status now has the correct exact direct-child, one-parent,
one-path, blob, worktree, clean-index, unrelated-dirty, and unsafe-residual reuse
checks. No second commit is issued. G11BM's own commit identity is absent from
content, so commit self-reference is closed.

Lost G11BL status is resolved before G11BM byte construction and supplies exact
`attempt_evidence_commit`. This direction passes.

The remaining circularity is file durability, not commit identity. A recovered
G11BM commit whose blob contains `live_finalized` would preserve the false
self-attestation permanently.

## Unsafe direct branches audit

Unsafe claim direct P2 with HEAD G11BK, no G11BL, None attempt-evidence identity,
one unsafe residual, and one-path G11BM is directionally coherent.

Unsafe process must not read prior child receipt/transport and needs exact
claim-only P1 or explicit no-G11BL selection. Unsafe transport after terminal
reap may preserve safe claim/receipt/process while schema B does not read unsafe
transport. G11BJD leaves these two branches under one generic selected topology.

Unsafe priority also needs explicit relationship to schema-B reason priority:
an unsafe transport observed with child_exit74 may yield child-exit line-four
reason but unsafe-transport top-level G11BM variant. That is acceptable only if
the record explicitly treats the reason as subordinate diagnostic and the
unsafe primary determines the branch/P1 residual rules.

## Extended 5-second trust audit

The bounded local-call assumption now covers post-reap metadata/open/read/close,
line-four operations, G11BM metadata/create/finalization, and non-Git worktree
reads. Git subprocesses retain separate deadlines. This closes G11BJC's trust-
scope finding directionally.

The exact nofollow parent-directory walk for G11BM is not yet named and should be
included in that bounded-call set when corrected.

## G11BM rows and topology audit

G11BM rows cover schema A, schema B, fork-failed, mode0600 existing-process stop,
unsafe branches, recovered G11BM, invalid G11BM, and publication stops. Their
direction is conservative.

Rows cannot be anchored while file durability is self-attesting, recovery
quiescence is absent, and schema-B/unsafe precedence can diverge without a
binding rule. Exit71 also loses inherited valid-prefix E/W/P.

The superseding topology is internally consistent:

```text
G11BJD correction
-> G11BJE independent check
-> G11BJF correction anchor
-> G11BJG bootstrap implementation
-> G11BJH bootstrap check
-> G11BJI implementation anchor
-> G11BJJ source/test freeze
-> G11BJK freeze check
```

G11BJI and earlier G11BI are distinct exact tokens; G11BJK and later G11BK are
also distinct. Full paths/direct parents remove semantic collision. Topology
passes.

## Required correction set

A passing successor must at minimum:

1. remove G11BM self-file durability from frozen content or move it to external
   live/recovery evidence;
2. require original creator/publisher quiescence before existing G11BM recovery,
   especially mode0600 and pre-commit mode0400;
3. freeze a deterministic G11BM byte builder using only durable recoverable
   inputs, with no vanished-memory semantic payload;
4. preserve or explicitly supersede exit71 valid-prefix E/W/P visibility;
5. bind schema-B first-match reason as subordinate to unsafe primary precedence
   and freeze the comparison-capability prepass;
6. fully restate common P1 snapshot rules for fork-failed and exact topology for
   unsafe process versus unsafe transport;
7. open and verify the exact G11BM parent directory component-by-component and
   bind its mode/identity/fsync/close to P2a/P2b;
8. keep separate live-create versus existing-file P2b snapshots and reject all
   unrelated dirty/index/fd states;
9. retain no-reap finalization, line-four framing, lost-commit reuse, unsafe
   no-read, extended local-call trust, G11BM no-self-commit, and topology.

These are pre-content requirements. G11BJF cannot repair them as an anchor, and
no implementation may invent them later.

## Checks, decision, and named results

Allowed committed-document/Git checks establish:

```text
G11BJD commit/parent/blob/one-path ownership = pass
G11BJC -> G11BJD direct ancestry = pass
schema-B first-match table = pass directionally
schema-B read permissions/unsafe no-read = pass directionally
exit71 valid-prefix E/W/P retention = fail
schema-B reason versus unsafe-primary binding = fail
line-four A/B framing = pass
no-reap finalization = pass
existing process mode0600 stop = pass
fork-failed branch P1 direction = pass directionally
unsafe process/transport P1 topology = fail
G11BM P2a/P2b path-state split = pass
G11BM create mode/fsync/parent/close = pass directionally
G11BM self-file durability = fail
existing G11BM publisher quiescence = fail
G11BM deterministic crash reconstruction = fail
G11BM parent-directory path/identity binding = fail
P2 dirty/index/fd direction = pass directionally
lost G11BL/G11BM commit reuse = pass
G11BM commit self-reference = pass
unsafe direct branch = pass directionally
extended local-call trust = pass directionally
G11BM row direction = pass
G11BM total reliable rows = fail
bootstrap topology = pass
G11BJD independent decision = fail closed
G11BJF authorization = false
```

These failures are protocol contradictions or missing observable bindings. No
source, test, eligible object, or executable access is required to establish
them.

## Privacy, access accounting, and rollback

This record contains only committed documentation identities, public protocol
names, abstract recovery/publication findings, fixed public component paths, and
content-free counters. It contains no eligible fixed content or new metadata,
source/test content, fixture, artifact/fixed-input value, private runtime path,
fd/device/inode value, raw stdout, chat/private identifier, prompt, URL, secret,
search evidence, or model output.

Observed G11BJE operations:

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

While uncommitted, rollback is deletion of this one G11BJE document. G11BJD
remains committed failed branch-total publication-recovery correction.

## Known limitations and next gate

This is a documentation, reason-selection, crash-recovery, publication,
durability, and topology check. It does not execute fork/Git/loader tests or
establish eligible provenance.

Next gate:

```text
authorized after G11BJE documentation commit = new standalone pre-content correction only
G11BJF correction anchor = unauthorized
G11BJG bootstrap implementation = unauthorized
G11BK/G11BL/G11BM runtime work = unauthorized
eligible fixed metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may put a file's own completed-finalization claim inside the
bytes finalized by that chain, recover an existing G11BM while its original
publisher may still be active, rebuild G11BM from vanished private payload, drop
valid-prefix exit71 evidence silently, or open the G11BM path through an
unverified parent directory.

# Phase-17G11BJI V4 development frozen-test provenance live-expected-blob and publication-directory independent check

## Independent-check decision

Committed Phase-17G11BJH fails this independent live-expected-blob and
publication-directory check. It corrects the principal G11BJG findings in the
right direction:

- lost G11BM commit reuse now requires equality with the exact precomputed blob
  retained by the same live publisher;
- postcrash/new invocation never accepts a structurally plausible committed
  child without that live expected identity;
- P2 opens a fresh repository root and gives explicit transient directory-fd
  states rather than claiming `{0,2}` throughout;
- publication-directory tokens, parent relationships, modes, owner relation,
  and private identity hashes are named;
- unsafe top-level/nested line-four pairs, unsafe-receipt preservation timing,
  four exact unsafe P1 branches, valid-B schema A visibility, G11BM rows, and the
  G11BJI-E topology are substantially clearer.

Two ownership gaps remain material.

First, "the same publisher process remains live" does not prove that the Git
commit subprocess whose status was lost has terminally exited. If wait status is
unknown rather than retained terminal, that child may still update HEAD/index or
hold Git locks while the publisher launches verification commands. HEAD/blob
equality is necessary but not sufficient to make the verification snapshot
race-free. The protocol needs an exact Git-child terminal/lost-liveness gate.

Second, the dynamic publication-directory map is called grant-bound and frozen
by preflight, but G11BJH does not define how its runtime mode/private identity
hash values enter the inherited G11BK post-commit grant template, placeholder
occurrence/digest rules, and attempt binding. If the same literal parent simply
computes the values and then validates against its own freshly created map, the
check is a useful change detector but not an independently bound authorization.

Further gaps remain around postcrash committed-success observability, exact
unsafe-receipt transport preservation fields, and the distinction between the
G11BJK* bootstrap phases and the later G11BK endpoint in every machine parser.

```text
G11BJH independent decision = fail closed
G11BJJ correction-anchor authorization = false
G11BJKA bootstrap implementation authority = false
G11BK/G11BL/G11BM runtime authority = false
eligible fixed metadata/content authority = false
```

G11BJH remains committed failed correction evidence. A new standalone
pre-content correction and independent check are required before an anchor.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11BJH binds lost commit reuse,
fresh P2 directory ownership, unsafe reason/topology, valid-B visibility,
publication rows, and future topology without a live-subprocess race or
self-created grant identity
```

Hypothesis:

```text
G11BJH may authorize only G11BJJ if same-live reuse proves both exact expected
blob and terminal Git-child state, and publication directory identities are
bound through one exact pre-existing grant/placeholder authority
```

Scope was limited to committed G11BJH, committed G11BJG and necessary earlier
committed protocol records, plus exact Git documentation identities. No
eligible fixed content or new metadata was queried. No source, test, fixture,
artifact, fixed input, context/specification, executable, or runtime evidence
was read.

No owner, launcher, bootstrap, publisher, evaluator, pytest, compile, coverage,
or other executable was run.

## Exact committed identity and ownership

```text
G11BJG fail-closed independent-check commit =
  fcf5f1bccad2479c96c8e1f0d79a4cd9760f6a22
G11BJG document Git blob =
  cda9b973d3f03f17238069f1eda772072d509a4c

G11BJH live-expected-blob/publication-directory correction commit =
  61c515fd58c4ea04f8529267f6250c71e2517fae
G11BJH parent =
  fcf5f1bccad2479c96c8e1f0d79a4cd9760f6a22
G11BJH document Git blob =
  9e394507df3db82162c91b414e695fabfea14d58
G11BJH changed paths = exactly one added G11BJH research document
```

G11BJH is the direct one-path correction child of G11BJG. Commit isolation and
ancestry pass.

## Live expected bytes/blob reuse audit

Retaining exact G11BM bytes and the precomputed Git blob before the commit
command closes G11BJG's arbitrary-content acceptance gap. Reuse now requires
the direct child blob to equal the publisher's expected blob, plus exact parent,
path, payload ownership, index/worktree/dirty/fd, and unsafe residual checks.

Postcrash/new invocation correctly stops because it lacks the private expected
bytes/blob. It does not reconstruct, trust path shape, or issue a second commit.
This is conservative.

The phrase "same process remains live" needs a mechanically testable definition:

- exact publisher process/control-frame continuity;
- the same immutable expected bytes object and blob computation;
- no serialization/reload/substitution of expected identity;
- no exception path that can replace the expected payload before verification.

Those properties are directionally stated and can be tested in the future
literal template.

## Material finding 1: lost commit status does not prove Git child quiescence

The commit runner may lose command status because of ECHILD, wait error,
exception, or another status-retention failure. G11BJH requires the publisher
parent to remain live, but does not require a retained terminal result for the
Git commit subprocess before launching HEAD/tree/index/worktree verification.

If that Git child is still alive, it may:

- update HEAD after an earlier verification read;
- finish index refresh/lock release after the snapshot;
- run remaining cleanup while another Git verification command begins;
- make a HEAD-parent observation become HEAD-child later;
- race the no-second-commit decision and dirty/index checks.

Expected-blob equality prevents accepting wrong content once the exact child is
visible, but it does not make a snapshot stable while the original Git process
may still advance.

Required correction must classify lost Git status into exact terminal-liveness
families. Reuse may proceed only when the original Git subprocess is known
terminal/reaped or when another exact OS-level observation proves it cannot
change repository/index state. Otherwise the external result is
publication-status/liveness unavailable and verification must stop without
starting another Git process.

ECHILD without retained status can imply the child was reaped elsewhere, but
that relationship must be frozen rather than merged with arbitrary wait error.

## Postcrash committed-child stop audit

Stopping a new invocation without expected blob is fail-closed and prevents
arbitrary semantic acceptance. It can leave a committed G11BM in HEAD that the
protocol refuses to verify. The next operator must therefore treat the exact
postcrash stop as a hard endpoint and must not advance to any later success
phase merely because the G11BM commit exists.

This stopping rule needs one durable workflow discriminator outside G11BM or an
exact operator rule keyed to absence of same-live expected state. Otherwise a
repository consumer that sees only HEAD cannot distinguish live-verified from
postcrash-unverified success. G11BJH states the operator rule but does not assign
any later committed verification owner; the fail-closed stop is acceptable only
if no downstream automation consumes G11BM by existence alone.

## Fresh P2 root/component fd lifecycle audit

G11BJH resolves the former fd contradiction. P2a and P2b begin/end at `{0,2}`
but explicitly admit root/component/file dirfds during the walk. A fresh `.`
O_PATH root replaces the already closed runtime root. Components are relative,
nofollow, owner/mode/identity checked, reverse-closed, and P2b repeats the walk.

The exact transient sequence is implementable:

```text
{0,2}
root
root + .trellis
+ tasks
+ task_directory
+ research
+ optional G11BM file
reverse closes
{0,2}
```

No absolute path, `..`, alternate component, or retained runtime root is used.
This direction passes subject to the grant-binding finding below.

## Material finding 2: dynamic directory identities lack an exact grant owner

The new map contains allowed modes and private identity hashes that depend on
the live checkout's device/inode/owner/mode relationships. G11BJH says they are
frozen by preflight and grant-bound, but does not state:

- which trusted process reads the initial directory metadata;
- whether the values are fields in the reviewed G11BK command template or are
  appended dynamically;
- exact placeholder names, occurrence counts, canonical encoding, caps, and
  template digest substitution rules;
- how they bind to actual G11BK commit/document blob and attempt ID;
- whether the literal parent is validating an external value or a map it just
  constructed itself;
- how P2a and P2b prove they use the same pre-runtime map.

The inherited post-commit grant mechanism previously had exact placeholders and
digest rules. Adding a runtime filesystem identity map without updating that
mechanism leaves the grant schema/owner incomplete.

If an external trusted operator captures the map before command start, its exact
bounded attestation and substitution must be frozen. If the literal parent
captures it at startup, it should be named a private baseline attestation, not
an independently authorized grant identity, and its creation must occur before
claim with one exact digest carried to P2.

Allowed mode may be dynamic within the no-group/world-write domain, but the
accepted exact mode must be captured by that same non-self-referential owner.

## Unsafe top-level/nested/timing audit

Unsafe primary order and nested pair binding are now exact. Child exit, signal,
and parent-close cannot replace `unsafe_receipt` or `unsafe_transport` in line
four. A mismatched nested/top-level pair invalidates G11BM.

Unsafe receipt timing is conservative:

1. metadata-only classify receipt and transport;
2. finalize line4 B unsafe_receipt;
3. only then bounded-read independently safe transport for preservation;
4. never parse it as envelope/B or feed it back into semantics;
5. keep E/B/W/P None.

Reading safe transport while receipt is unsafe is acceptable for immutable
negative preservation after terminal reap. The G11BM projection must record
only its preservation read/count/blob/state, never decoded fields. If the read
cannot complete under the safe bounded contract, publication must stop or omit
the path according to one exact rule; it cannot silently stage partially trusted
bytes.

Unsafe transport remains unread. Two unsafe residuals stop. Direction passes
subject to the exact negative-read failure rule above.

## Four unsafe-branch P1 audit

The table now closes parent, set, G11BM parent, attempt identity, and residual:

- unsafe claim: no G11BL, G11BM parent G11BK, attempt identity None;
- unsafe process: G11BL `{claim}`, then G11BM;
- unsafe receipt: G11BL `{claim,process}` or
  `{claim,transport,process}` when transport is independently safe;
- unsafe transport: G11BL `{claim,receipt,process}`.

Unexpected child artifacts under unsafe process, missing finalized process for
post-reap branches, second residual, and unrelated dirty paths stop. All sets
belong to the inherited eight-set powerset. This passes directionally.

The conditional unsafe-receipt transport set needs an exact choice on bounded
read failure: omission is allowed only if the remaining path is not another
unexpected residual; otherwise publication stops.

## G11BM rows and visibility audit

Rows correctly enforce expected-blob equality for live lost reuse, postcrash
stop, exact unsafe nested/top-level pairs, preservation-only transport with no
semantic visibility, unsafe claim/process branch shapes, unsafe transport safe
set, and schema A under nonzero/signal.

No row accepts committed content from path shape alone. No G11BM self-write or
self-commit fact is restored.

Rows remain unreliable until Git-child liveness and directory-map authority are
closed. A postcrash committed G11BM must not be consumed by downstream logic as
verified success.

## Publication-directory mode and identity audit

Nested map key order, tokens, parent tokens, owner relation, exact mode type and
permission domain, and private attestation digest are specified. Component
verification and no-group/world-write rules are conservative.

The map's hash over private device/inode/type/owner/mode/parent relationships is
appropriate as a nonpublic binding once its capture owner is fixed. P2a/P2b must
compare against the identical frozen map, not recalculate an accepted baseline.

No directory identity should include G11BK's own future runtime result or G11BM
file, so no intrinsic content self-reference exists. The current gap is grant
construction/placeholder ownership, not hash framing.

## Topology and phase-token audit

The superseding topology is:

```text
G11BJH correction
-> G11BJI independent check
-> G11BJJ correction anchor
-> G11BJKA bootstrap implementation
-> G11BJKB bootstrap check
-> G11BJKC implementation anchor
-> G11BJKD source/test freeze
-> G11BJKE freeze check
```

G11BJKC/D/E and later G11BK are distinct exact strings and full filenames. They
must never be parsed by prefix truncation; exact-token equality is mandatory.
No direct-parent or path collision appears in the table itself. Topology passes
subject to exact-token parser tests.

## Required correction set

A passing successor must at minimum:

1. define exact Git commit-subprocess terminal/liveness states before any lost-
   status HEAD/index verification subprocess is started;
2. forbid reuse and further Git commands while the original commit child may
   still advance repository state;
3. bind postcrash committed-child stop as a hard downstream non-success rule;
4. define one owner for initial publication-directory metadata and bind its
   exact map through updated G11BK grant/placeholder/digest/attempt rules, or
   rename it a parent-created baseline with an exact preclaim attestation;
5. require P2a/P2b to use the same frozen directory map and never self-accept a
   newly calculated identity;
6. freeze unsafe-receipt preservation read failure/omission/residual behavior;
7. retain expected-blob equality, postcrash no-semantic-reuse, fresh P2 fd
   lifecycle, unsafe nested/top-level binding, exact unsafe branch sets, valid-B
   schema A, no self facts, and exact-token topology.

These are pre-content requirements. G11BJJ cannot repair them as an anchor, and
no implementation may invent them later.

## Checks, decision, and named results

Allowed committed-document/Git checks establish:

```text
G11BJH commit/parent/blob/one-path ownership = pass
G11BJG -> G11BJH direct ancestry = pass
same-live expected bytes/blob equality = pass directionally
postcrash arbitrary-child rejection = pass
Git commit-child terminal/liveness gate = fail
lost-status HEAD/index race closure = fail
postcrash committed-success downstream stop = fail directionally
fresh P2 root/component fd lifecycle = pass
P2 transient fd map and reverse close = pass
publication-directory map schema = pass
directory map grant/placeholder owner = fail
dynamic allowed-mode non-self binding = fail
unsafe top-level/nested pair = pass
unsafe-receipt line4-before-preservation timing = pass
unsafe transport semantic invisibility = pass directionally
unsafe receipt preservation-read failure rule = fail
four unsafe branch parent/set/attempt topology = pass
valid-B schema A under nonzero/signal = pass
G11BM row direction = pass
G11BM total reliable rows = fail
bootstrap topology exact-token collision = pass
G11BJH independent decision = fail closed
G11BJJ authorization = false
```

These failures are protocol contradictions or missing observable bindings. No
source, test, eligible object, or executable access is required to establish
them.

## Privacy, access accounting, and rollback

This record contains only committed documentation identities, public protocol
names, abstract publication/path findings, fixed public component paths, and
content-free counters. It contains no eligible fixed content or new metadata,
source/test content, fixture, artifact/fixed-input value, private runtime path,
fd/device/inode value, raw stdout, chat/private identifier, prompt, URL, secret,
search evidence, or model output.

Observed G11BJI operations:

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

While uncommitted, rollback is deletion of this one G11BJI document. G11BJH
remains committed failed live-expected-blob/publication-directory correction.

## Known limitations and next gate

This is a documentation, lost-status liveness, grant ownership, directory,
unsafe preservation, publication, and topology check. It does not execute Git/
path/loader tests or establish eligible provenance.

Next gate:

```text
authorized after G11BJI documentation commit = new standalone pre-content correction only
G11BJJ correction anchor = unauthorized
G11BJKA bootstrap implementation = unauthorized
G11BK/G11BL/G11BM runtime work = unauthorized
eligible fixed metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may verify HEAD while a status-unknown Git child may still
advance it, call a freshly self-computed directory map grant authorization,
consume a postcrash committed G11BM as verified success without live expected
identity, let preservation-only transport influence semantics, or compare phase
tokens by prefix instead of exact equality.

# Phase-17G11BI V4 development frozen-test provenance literal-supervisor process-evidence independent check

## Independent-check decision

Committed Phase-17G11BH fails this independent literal-supervisor and
process-evidence check. It resolves the central hidden-owner problem from G11BG
in the correct direction: one reviewed G11BK literal parent now owns claim,
process evidence, pipe capture, fork/gate, child wait, post-wait evidence reads,
semantic selection, and publication preparation. It also makes fork success
durable before child runtime, restores an explicit fork-time fd set, allocates
the G11BJA-E bootstrap lifecycle, removes G11BM self-commit facts, and retains
the conservative three-line transport gate.

Three gaps prevent an anchor.

First, the supervision loop permits KILL reap grace to expire without a retained
terminal child status, then stops waiting and proceeds toward evidence reads and
publication. That child may still be alive or unkillable and still own runtime
dirfds or mutate receipt/transport. No immutable G11BL snapshot is possible
while the only writer's termination is unproved.

Second, process line three stores only bounded stdout length/SHA. The live
parent can compare retained raw capture byte-for-byte with B+LF after reading
transport, but that later comparison is not persisted. After parent crash,
recovery has only digest equality, which cannot satisfy G11BH's own exact raw
capture requirement.

Third, process-evidence finalization is incomplete outside the successful
three-line case. Fork-failed uses two lines and says the parent "finalizes"
without an exact chmod/mode-fsync/parent-fsync/close sequence. Existing or
unsafe process-evidence paths are not classified. The synchronous line-two
fsync and gate-release path also occurs before the supervision deadline and can
leave the child blocked outside the claimed bounded-liveness mechanism.

```text
G11BH independent decision = fail closed
G11BJ correction-anchor authorization = false
G11BJA bootstrap implementation authority = false
G11BK/G11BL/G11BM runtime authority = false
eligible fixed metadata/content authority = false
```

G11BH remains committed failed correction evidence. A new standalone
pre-content correction and independent check are required before an anchor.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11BH gives one bounded literal owner
and one durable causal chain from claim through process line one, fork, durable
line two, gate release, child runtime, capture/wait, line three, post-wait
selection, G11BL preservation, and G11BM publication
```

Hypothesis:

```text
G11BH may authorize only G11BJ if no child can run before durable fork success,
no parent can publish while a child may mutate evidence, and every live fact
required for success remains exactly recoverable after parent crash
```

Scope was limited to committed G11BH, committed G11BG and necessary earlier
committed protocol records, plus exact Git documentation identities. No
eligible fixed content or new metadata was queried. No source, test, fixture,
artifact, fixed input, context/specification, executable, or runtime evidence
was read.

No owner, launcher, bootstrap, supervisor, publisher, evaluator, pytest,
compile, coverage, or other executable was run.

## Exact committed identity and ownership

```text
G11BG fail-closed independent-check commit =
  65a3b95c2d1e180027e60d9c36fed16c2c61d0a2
G11BG document Git blob =
  46881a3826fee1b47d75fceda4b212ab42454b3f

G11BH literal-supervisor/process-evidence correction commit =
  fb4a32fc980efee894f7b15df0222e8d3054f5f8
G11BH parent =
  65a3b95c2d1e180027e60d9c36fed16c2c61d0a2
G11BH document Git blob =
  96b55bd3523b6dd4ac2bae7e79ab33ee1ab5f457
G11BH changed paths = exactly one added G11BH research document
```

G11BH is the direct one-path correction child of G11BG. Commit isolation and
ancestry pass.

## Claim-to-runtime causality audit

The intended successful chain is strong:

```text
durable finalized claim
spawn-prepared line one write + file fsync + parent fsync
fork exactly once
child performs only fd/signal setup and blocks on gate
fork-succeeded line two write + file fsync + parent fsync
parent writes exact G and closes gate write end
child observes exact G followed by EOF
loader/bootstrap/receipt/transport/runtime may start
```

This proves directionally that child runtime cannot precede durable
fork-succeeded evidence. Parent crash before line-two durability closes the
gate and yields child exit 74 without loader work. Claim-only and prepared-only
also have conservative meanings: they never invent fork failure or success.

The pre-runtime path is not fully bounded. The 30-second deadline belongs to the
later supervision loop, while line-two write, file fsync, parent fsync, gate
write, and gate close are synchronous operations before that loop. If one does
not return under the execution assumptions, the child remains gate-blocked and
the deadline never drives TERM/KILL. The document must either state the exact
bounded syscall/filesystem assumption for this interval or put it under an
independent watchdog.

`gate_release_status` is present in line three but its exact type, values, and
mapping from write versus close outcomes are not enumerated. Gate-close
ambiguity is directionally fail-closed because EOF is withheld, but it is not a
complete testable schema.

## Process-evidence finalization audit

For a successful fork, line-three finalization is conservative:

```text
complete line-three write
file fsync
fchmod 0400
file fsync for mode
evidence-parent fsync
close process fd
continue in the same live parent into selection
```

Separating content from `live_finalized` versus `postcrash_unknown` avoids
deriving syscall success from bytes or mode.

The fork-failed path is incomplete. It writes and fsyncs line two, then says the
parent finalizes and selects without a child, but does not specify chmod 0400,
mode fsync, second parent fsync, close, or durability selection for the two-line
file.

Process-evidence creation also lacks a total path contract. An O_EXCL collision,
symlink, wrong type/link/mode, or over-cap pre-existing process path after a
valid claim is neither a safe process set nor an unsafe primary projection.
Saying line-one failure leaves claim-only is false when a colliding process path
remains in the workspace.

Required correction must define safe/unsafe process classification, exact
two-line fork-failed finalization, and all create/partial/collision modes.

## Literal-parent capture and WNOHANG loop audit

Moving pipe creation, raw capture, `waitpid(..., WNOHANG)`, deadline actions,
and selection into one literal parent removes G11BG's inaccessible supervisor
channel. The static cap, TERM/KILL/grace sequence, exact-child targeting, and
continued drain direction are appropriate.

The loop still needs exact closure rules:

- after EOF or permanent read error, unregister and close stdout exactly once;
- after terminal child status, perform only the bounded EOF-drain phase and send
  no later signal;
- define kill errors, ESRCH races, selector errors, unregister/close errors, and
  first-owner precedence;
- define the exact instant of `start_monotonic_ns`;
- after cap+1, continue draining and discarding so overflow cannot block child;
- avoid a persistent HUP/error busy loop after EOF.

These gaps are secondary to the unreaped-child publication contradiction.

## Material finding 1: lost reap leaves a possible live evidence writer

G11BH allows this sequence:

```text
SIGKILL sent
KILL reap grace expires without retained terminal status
status becomes lost and parent stops waiting
parent finishes bounded drain and line three
parent continues into evidence reads and publication preparation
```

No terminal wait status means the parent has not proved that the child exited.
SIGKILL can fail or the child can remain in an uninterruptible kernel state. It
may still hold repository/evidence dirfds and later create or append receipt or
transport.

The parent therefore cannot safely treat those bytes as immutable, hash or
stage them into G11BL, prove a stable dirty set, or commit a final G11BM record.
Suppressing semantic success for lost status is insufficient: G11BL itself is
an immutability claim.

Required correction must make terminal reap a prerequisite for every read,
hash, stage, or publication of child-writable evidence. If reaping cannot be
established, the literal owner must stop without publishing artifacts the child
may still mutate, or preserve only artifacts independently proven unwritable by
that child under a separate exact branch.

## Material finding 2: recovered capture is digest-only

The live parent retains bounded raw stdout and can compare it directly with
exact B+LF after transport recovery. That is a valid exact observation.

Process line three is finalized before the comparison and stores only:

```text
retained_length
retained_sha256
overflow/eof/deadline/error projections
```

It stores neither raw capture nor a later attestation that byte-for-byte
equality was performed. If the parent crashes after line three but before G11BM
publication, recovery can compare only length and SHA-256 with B+LF. Digest
equality is not the exact raw-byte comparison claimed by G11BH.

The precedence table has no recovery-only capture variant. It must either
persist a bounded post-comparison attestation with its own crash/finalization
states, or explicitly suppress semantic success for every recovered
digest-only capture. Hash equality must not be silently upgraded to raw
equality.

## Fork fd set, runtime_fds API, and close audit

G11BH correctly resolves the previous retained-root contradiction by listing
repository root and evidence parent in the fork set. Parent/child ownership,
stdout `dup2`, gate ends, process writer, and private runtime tuple are separated
coherently.

Passing directions include:

- original fd 1 closes before claim;
- final enumeration occurs after prefork opens;
- all named fds are distinct and unlisted fds are forbidden;
- bootstrap receives exactly `(repository_root_fd, evidence_parent_fd)` plus a
  bounded private attestation;
- loader retains both through bootstrap and closes both before `_exit`;
- any post-return close failure prevents exit 0.

Remaining gaps:

- the exact fixed parent-close error list and line-three mapping are absent;
- loader must attempt both runtime-fd closes after a first failure, but primary
  versus secondary close precedence is not stated;
- the parent fd set at publication is not frozen: repository/evidence roots,
  stdout reader, gate ends, selector, and evidence-read fds need exact close or
  admitted retention rules before Git work;
- bootstrap is forbidden from dup/close/replace/inherit-onward, but the exact
  checker for `fork`, `dup*`, `close`, `exec*`, `posix_spawn`, and subprocess
  escape is not enumerated.

The no-hidden-fd claim therefore covers fork better than publication.

## Claim, unsafe paths, G11BL, and dirty-state audit

Safe exact/partial/invalid claim handling, unsafe-claim no-read/no-stage,
unsafe-claim precedence, unsafe-transport precedence, and the eight safe G11BL
sets are directionally coherent.

The path system is not total without an unsafe-process branch. Material finding
1 also means receipt and transport cannot enter any safe set until terminal
child reap proves their only writer is gone.

Before publication the literal owner must prove one exact snapshot:

```text
child terminally reaped
all writer/read/selector/gate/runtime fds in exact final states
safe evidence immutable and equal to selected bytes/modes
staged paths equal one admitted set
only the one authorized unsafe residual exists
no other dirty/staged/untracked or mode-changing path exists
```

G11BH does not freeze this full post-selection/prepublication snapshot.

## Signals, BaseException, and direct exit audit

Resetting every valid catchable signal to default, excluding SIGKILL/SIGSTOP and
special-casing SIGPIPE to ignore, is materially stronger than G11BF. Emptying
the mask and loader-only `_exit` support the intended WIFSIGNALED versus
0/70-74 map.

The checker remains underspecified. Bootstrap receives full builtins plus
imported `os`/`sys`. The document says dynamic import/eval/exec/getattr and
aliases are closed, but does not enumerate the total forbidden AST/dataflow set
for process creation, fd mutation, builtins indexing, module `__dict__`, or
equivalent indirect calls. These operations can violate sole-child/fd ownership
without directly calling `_exit`.

Future frozen source may be safe, but G11BJ cannot anchor an unspecified
checker.

## Bootstrap G11BJA-E topology and loader audit

G11BH closes most earlier bootstrap gaps:

- G11BJA through G11BJE have exact direct parents and full record paths;
- implementation owns source/test/record and later stages are one-record
  children;
- source/test paths, 1,048,576-byte cap, source length/SHA/Git blob direction,
  document blobs, pinned interpreter, environment digest, API, runtime fds,
  namespace, same-byte loader, and post-return closes are named;
- the literal G11BK operator remains the nonrecursive trust root.

One grant issue remains: `bootstrap_identities` is described as an exact ordered
map, but the literal field names and insertion order for source length, source
SHA, source/test identities, and all lifecycle document identities are not
listed as a closed key sequence.

The namespace identity `__builtins__ is _builtins.__dict__` is exact, but it
exposes the full dynamic builtins surface and therefore depends on the
underspecified total checker above.

Subject to those findings, lifecycle ancestry, full paths, cap, runtime-fds API,
and loader close-before-exit direction pass.

## G11BM schema, precedence, and no-self-commit audit

G11BH correctly removes self-reference: G11BM content is selected before Git,
while G11BL/G11BM commit success or lost status is an external publication gate.
Claim-only and prepared-only do not invent fork results; unsafe claim/transport
precedence and the final prefix/exit0/mode0400/capture gate are conservative.

The total map still lacks rows for:

- unsafe process evidence;
- unreaped/liveness-unknown child publication stop;
- live raw capture exact versus recovered digest-only capture;
- gate release and parent-close failures;
- fork-failed two-line durability;
- final publication fd/dirty snapshot failure.

No self-commit fact remains, but these missing branches prevent a total schema.

## Three-line transport integration audit

The inherited transport remains internally consistent:

```text
terminal attestation line <= 4,096 bytes including LF
canonical envelope line <= 4,194,305 bytes including LF
prefix file fsync + parent fsync before T6
outcome line <= 4,096 bytes including LF
total cap 4,202,497 bytes
retain cap 4,202,498 bytes; cap+1 rejects
```

One bounded transport read and one bounded receipt read recover E/W/P and bind
the actual receipt. Mode 0600 never finalizes and mode 0400 never replaces child
exit or capture evidence. The intended full order is coherent:

```text
durable process fork success -> gate -> launcher T0-T5 -> durable transport
prefix -> T6 -> transport outcome -> child exit -> process result
```

Transport integration passes directionally, but publication still requires
terminal reap and an exact live/recovered capture rule.

## Required correction set

A passing successor must at minimum:

1. make terminal child reap mandatory before reading, hashing, staging, or
   publishing child-writable receipt/transport;
2. make the no-reap branch a publication stop unless each retained artifact is
   independently proven immutable;
3. distinguish live raw stdout comparison from recovered digest-only evidence
   and forbid recovered success without a durable exact-comparison attestation;
4. define fork-failed two-line process finalization and every safe/unsafe
   process-evidence path state;
5. put line-two fsync/gate release under an exact bounded-call assumption or
   watchdog and enumerate `gate_release_status`;
6. close selector EOF/error unregister, overflow discard, kill error,
   deadline-start, and close precedence;
7. freeze both runtime-fd close attempts and the parent's final publication fd
   snapshot;
8. require a terminal-reap/immutable-bytes/dirty-path snapshot before G11BL;
9. enumerate the full bootstrap grant key order and total process/fd/exit escape
   checker;
10. add G11BM rows for unsafe process, no-reap stop, live/recovered capture,
    gate/close failure, and two-line process durability;
11. retain claim-before-process, line-one-before-fork, line-two fsync-before-gate,
    literal ownership, runtime_fds, G11BJA-E topology, no-self-commit, and the
    three-line transport gate.

These are pre-content protocol requirements. G11BJ cannot repair them as an
anchor, and no implementation may invent them later.

## Checks, decision, and named results

Allowed committed-document/Git checks establish:

```text
G11BH commit/parent/blob/one-path ownership = pass
G11BG -> G11BH direct ancestry = pass
durable claim before process/fork = pass
durable line one before fork = pass
durable fork-succeeded line two before gate = pass
gate-supported runtime causality = pass directionally
pre-supervision gate/fsync bounded liveness = fail
fork-failed process finalization = fail
unsafe/existing process path contract = fail
literal parent capture/wait ownership = pass
WNOHANG deadline/drain direction = pass directionally
selector/kill/error totality = fail
terminal reap before publication = fail
live raw capture comparison = pass directionally
recovered digest-only exact capture = fail
fork fd set/runtime_fds direction = pass
loader close-before-exit0 direction = pass
parent final publication fd snapshot = fail
claim and unsafe transport direction = pass
eight G11BL set arithmetic = pass
terminal-child immutability gate for G11BL = fail
signal reset/BaseException/loader-only exit direction = pass directionally
total process/fd escape checker = fail
G11BJA-E topology/full paths/cap direction = pass
bootstrap exact grant key list = fail
G11BM no-self-commit = pass
G11BM precedence direction = pass directionally
G11BM total missing rows = fail
three-line transport caps/order/binding = pass
G11BH independent decision = fail closed
G11BJ authorization = false
```

These failures are protocol contradictions or missing observable branches. No
source, test, eligible object, or executable access is needed to establish them.

## Privacy, access accounting, and rollback

This record contains only committed documentation identities, public protocol
names, abstract process/durability findings, fixed public component paths, and
content-free counters. It contains no eligible fixed content or new metadata,
source/test content, fixture, artifact/fixed-input value, private runtime path,
fd/device/inode value, raw stdout, chat/private identifier, prompt, URL, secret,
search evidence, or model output.

Observed G11BI operations:

```text
eligible fixed content/new metadata queries = 0 / 0
source/test reads = 0 / 0
owner/launcher/bootstrap/supervisor execution = 0 / 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
context/spec operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test modifications = 0 / 0
stage/commit operations = 0 / 0
```

While uncommitted, rollback is deletion of this one G11BI document. G11BH
remains committed failed literal-supervisor/process-evidence correction.

## Known limitations and next gate

This is a documentation, process-causality, liveness, evidence-immutability,
recovery, and topology check. It does not execute fork/gate/selector/signal/
loader/publication tests or establish eligible provenance.

Next gate:

```text
authorized after G11BI documentation commit = new standalone pre-content correction only
G11BJ correction anchor = unauthorized
G11BJA bootstrap implementation = unauthorized
G11BK/G11BL/G11BM runtime work = unauthorized
eligible fixed metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may publish child-writable evidence without terminal reap,
upgrade digest equality to raw capture equality, leave fork-failed process
finalization implicit, ignore unsafe process paths, place a blocking gate path
outside its liveness assumptions, or enter Git publication with an unfrozen fd
and dirty-state snapshot.

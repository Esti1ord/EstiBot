# Phase-17G11BG V4 development frozen-test provenance prefork-claim and wait-evidence independent check

## Independent-check decision

Committed Phase-17G11BF fails this independent prefork-claim and wait-evidence
check. It makes substantial corrections in the right direction:

- the exclusive attempt claim is finalized before fork;
- the fork parent, rather than the child, owns a bounded wait-status file;
- wait-status content and wait-file durability are separated;
- G11BL expands to all eight claim-plus-subset safe evidence sets;
- unsafe transport receives primary precedence and remains unread/unstaged;
- the intended fd, environment, signal, exception, bootstrap lifecycle, loader,
  G11BM, and three-line transport contracts are much more explicit.

The correction remains unimplementable at two decisive ownership boundaries.
First, the external stdout supervisor must provide a private capture attestation
to the parent before claim, and later provide capture bytes/result to a
post-wait operator, while every possible transfer channel is forbidden: no
repository file, argv, environment, grant field containing the attestation,
extra inherited fd, IPC, or public stdout is permitted. A digest alone cannot
let the parent validate supervisor ownership, retained read end, cap, or capture
state. The external invocation runtime is therefore an unnamed data channel and
an executable owner, not a mechanically testable trust assumption.

Second, the durable claim closes the old successful-fork-before-claim window but
does not durably classify what happens after claim finalization. Claim-only is
compatible with parent crash before fork, actual `fork()` failure, successful
fork followed by early parent/child loss, or live fork failure whose result was
never persisted. G11BF assigns `bootstrap_spawn_failed` without defining any
durable spawn-result evidence or exact live handoff. Recovery cannot select that
variant.

The wait file preserves child status content, but `live_finalized` additionally
requires observing the literal parent return successfully. The parent cannot
observe its own return, the wait line does not attest its write/fsync/close
chain, and the external supervisor-to-operator handoff is undefined. Parent
stdout-close failures also remain recorded but have no exact effect on semantic
finalization or the claimed child-only-writer property.

Additional material gaps remain in unsafe claim handling, fd/root-dirfd
topology, complete signal/direct-exit closure, exact bootstrap lifecycle path
allocation and source cap/grant fields, and G11BM precedence. In particular,
making the G11BM variant depend on G11BM Git preservation reintroduces a
self-referential post-commit fact.

```text
G11BF independent decision = fail closed
G11BH correction-anchor authorization = false
G11BI component implementation authority = false
bootstrap/launcher/runtime authority = false
eligible fixed metadata/content authority = false
```

G11BF remains committed failed correction evidence. A new standalone
pre-content correction and separate independent check are required before an
anchor.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11BF makes prefork attempt
consumption, fork/spawn classification, child wait status, external stdout
capture, bootstrap identity, evidence preservation, and final G11BM selection
observable and nonrecursive across every live and recovered state
```

Hypothesis:

```text
G11BF may authorize only G11BH if every value needed after parent return has one
exact reachable channel, every claim/fork/wait crash state has one durable
classification, and no external supervisor or Git result silently becomes an
unfrozen semantic owner
```

Scope was limited to committed G11BF, committed G11BE and necessary earlier
committed protocol records, plus exact Git documentation identities. No
eligible fixed content or new metadata was queried. No source, test, fixture,
artifact, fixed input, context/specification, executable, or runtime evidence
was read.

No owner, launcher, bootstrap, supervisor, publisher, evaluator, pytest,
compile, coverage, or other executable was run.

## Exact committed identity and ownership

```text
G11BE fail-closed independent-check commit =
  d98b4285e3df171db257e37bdc7984ac6a40774c
G11BE document Git blob =
  761033ce4b8ab51f9582711d2be07da160d2bb84

G11BF prefork-claim/wait-evidence correction commit =
  fa721e89faf66f0f15b937f84b0cbef180b3e273
G11BF parent =
  d98b4285e3df171db257e37bdc7984ac6a40774c
G11BF document Git blob =
  fbe370478854d550d59915822978afc75e446646
G11BF changed paths = exactly one added G11BF research document
```

G11BF is the direct one-path correction child of G11BE. It correctly names
G11BG as the independent check and does not claim that G11BF passed. Commit
isolation and ancestry pass.

## Prefork claim ordering audit

The intended success order is conservative:

```text
capture/cwd/environment/fd prechecks
O_EXCL claim create at 0600
complete bounded claim write
claim file fsync
fchmod 0400
claim mode fsync
evidence-parent fsync
claim close
construct private prefork attestation
fork exactly once
```

No successful fork can occur before the parent has observed the complete claim
finalization chain. Any post-create claim failure consumes the attempt and
forbids truncation, repair, recreation, or retry. Moving ownership to the parent
therefore closes G11BE's exact fork-before-claim crash interval.

The correction does not give a total claim failure contract:

- `O_EXCL` failure because an existing path is present is not separated into a
  safe bounded prior claim, partial current evidence, wrong type/symlink,
  over-cap object, or other unsafe claim contract;
- the unsafe no-read branch is defined only for transport, while every G11BL
  set requires claim;
- claim creation failure with no path and failure after an exclusive path was
  created have different preservation topologies, but exact G11BL/G11BM parent
  and variant rows are not stated;
- complete claim bytes after close/fsync failure cannot prove the private live
  operation attestation after recovery, yet no live-versus-recovered claim
  durability field exists.

Thus `prefork_claim_failed` is a useful family name but not one unique observable
classification for every creation boundary.

## Material finding 1: claim-only cannot durably classify spawn result

After claim finalization, these distinct executions can leave the same durable
set `{claim}`:

```text
parent crashes immediately before fork
fork returns failure and parent crashes before any later projection
fork succeeds, then parent and child are lost before receipt/transport/wait
child exits before runtime evidence and parent is lost before wait evidence
live fork failure whose in-memory result is never handed to G11BM
```

G11BF states that fork failure maps to `bootstrap_spawn_failed`, but the wait
file is created only after a successful fork and `waitpid`. The immutable claim
was written before fork and therefore cannot contain the spawn result. No other
spawn-status file, bounded parent return schema, or permitted runtime handoff is
defined.

A recovered operator can safely conclude only:

```text
attempt consumed; no retry; spawn outcome unavailable
```

It cannot conclude `fork()` failed or that no bootstrap attempt ran. The current
precedence step "claim creation/attempt consumption and spawn result" therefore
depends on a non-durable live fact.

Required correction must either add a bounded parent-owned spawn/wait outcome
record whose absent and partial states are integrated into G11BL, or split live
and recovered claim-only variants so recovery never invents
`bootstrap_spawn_failed`. The immutable prefork claim must remain a consumption
marker, not be retroactively treated as spawn evidence.

## Parent-owned wait evidence audit

Writing wait status only after the exact child wait is the correct ownership
direction. The wait-v2 line is bounded, excludes pid/raw wait status, binds the
attempt and capture digest, and preserves exited/signaled/lost/unknown content.
Absent, partial, invalid, complete-0600, and complete-0400 states are all
represented.

Separating status content from file durability is also sound in principle. A
complete exact line written only by verified parent control flow can preserve
the child status even when later wait-file fsync/chmod/parent-fsync/close success
is unknown. `postcrash_unknown` correctly prevents bytes/mode from claiming
those later syscalls.

Two required bindings are missing:

1. `live_finalized` includes successful return from the literal parent. The
   parent cannot observe its own return. The wait line contains no wait-file
   write/fsync/chmod/mode-fsync/parent-fsync/close attestation, and no exact
   parent exit-code/status map is defined for an external observer. Therefore
   neither the post-wait operator nor the file bytes can select
   `live_finalized` mechanically.
2. If the parent crashes after `waitpid` and before a complete line, absent or
   partial wait evidence correctly makes child status unavailable, but no
   separate owner can know that a child wait was "known". The row "absent after
   a known child wait" is a live-memory condition, not a recovered observation.

A passing protocol may use exact complete wait content with
`postcrash_unknown`, but it must define one observable live-finalization channel
or remove `live_finalized` from post-parent-return selection.

## Material finding 2: external capture supervisor data is unreachable

The supervisor is required to perform all of the following:

```text
create the fresh pipe and retain the sole read end
install the write end as parent fd 1
construct a private fd/capture attestation before parent invocation
give that attestation to the parent for validation before claim
drain concurrently through child exit and EOF under the cap
give capture result and attestation to the post-wait trusted operator
```

G11BF simultaneously forbids every concrete transfer mechanism:

```text
no repository file
no argv
no environment
no grant serialization of the attestation/result
no receipt or transport field carrying the result
no public stdout handoff
no additional inherited fd or IPC; exact fork-time fd set is {0,1,2}
```

Installing fd 1 gives the parent only the pipe write end. From that fd it can
observe type and local descriptor metadata, but it cannot prove who retains the
read end, the supervisor's retain cap, continuous drain state, or supervisor
ownership. A grant-bound digest is not validation unless the parent receives
the exact attestation bytes from which that digest is computed.

Likewise, after parent return, the capture result exists only in supervisor
memory. The phrase "through the external invocation runtime" does not define an
API, process identity, lifetime, cap-preserving transfer, or post-wait operator.
It is the same hidden handoff class that G11BE rejected for child wait status.

The supervisor also makes semantic decisions—overflow, missing, digest mismatch,
exact capture—and supplies the observation required for final success. It is
therefore an executable evidence owner. Calling it an external trust assumption
does not remove the need to freeze either its exact literal invocation template
or a precise pre-existing supervisor API and attestation channel.

Required correction must place capture supervision and post-wait evidence
selection in one exact reviewed literal owner, or define one bounded inherited
control fd/API with explicit descriptor-set, privacy, close, crash, and lifecycle
rules. The current no-channel supervisor cannot be independently tested.

## Parent/child fd close and external EOF audit

The target fork-time descriptor set `{0,1,2}` and `/proc/self/fd` enumeration
are useful improvements. Child close-0/close-2 failure maps to exit 74; parent
close-1 failure is retained in wait evidence and wait is still attempted.
EINTR is correctly not retried blindly.

The semantic effect of parent close failure is not total. G11BF both says the
child is the only writer and admits `ebadf`, `eintr_ambiguous`, `oserror`, and
`unknown_error` without assigning them precedence. If fd 1 remains open after an
ambiguous/error close, the parent still owns a write-capable copy until process
exit, EOF may occur only after parent return, and the "child-only writer"
attestation is false even though the parent promises not to call write.

The G11BM precedence permits normal wait-status and later capture selection
without requiring `parent_stdout_close_status = succeeded`. No unique variant
states whether exact capture after delayed EOF may still authorize semantics.

There is also an internal fd/root conflict:

```text
exact open set at fork = {0,1,2}
fork child opens bootstrap source relative to a retained verified
repository-root dirfd
```

No repository-root dirfd can be retained across fork under that exact set. The
child may open and verify a new root fd from cwd after fork, or the fork set may
include one retained root fd, but both cannot be true. The source-open and close
model must choose one exact topology.

Finally, the ordering text places fd prechecks before claim while the claim
itself opens and closes a descriptor later. Successful claim close directionally
restores the set, but a passing template should explicitly perform the final
fork-boundary enumeration after every prefork file operation or prove the exact
close chain and state transition in one literal sequence.

## Environment, signal, BaseException, and direct-exit audit

The exact five-key pre-interpreter environment and acknowledgment that
post-fork `PYTHONHASHSEED` assignment is ineffective are correct. Resetting
SIGPIPE to ignore and common termination signals to default also closes the
specific EPIPE/SIGINT ambiguity identified in G11BE. Loader-only `_exit` and
catching programmatic `BaseException` are sound goals.

The model is not fully closed:

- only SIGINT, SIGTERM, SIGHUP, SIGQUIT, and SIGPIPE are specified; other
  catchable termination signals and inherited handlers/masks can still yield
  ignored or Python-level behavior rather than the claimed total
  `WIFSIGNALED` family;
- the bootstrap namespace receives the full built-in namespace, including
  dynamic access mechanisms, while the AST prohibition lists only direct spellings;
- indirect forms through `getattr`, `__builtins__`, `__import__`, `eval`,
  `exec`, or imported module objects are not prohibited by the stated rules;
- the exact parent Python executable/flags and system-site initialization are
  not stated, so the supposedly exact built-in/import namespace can vary before
  the loader executes;
- non-OSError/BaseException during descriptor close is classified, but the
  exact catch boundary and guarantee that wait still executes after every
  parent exception are not frozen as literal control flow.

Frozen exact source identity will later reduce accidental behavior, but the
protocol must still define the static/runtime checker that proves only loader
can terminate normally and only the admitted signals can terminate by kernel
status.

## Bootstrap lifecycle, grant, and loader audit

G11BF improves the lifecycle substantially. It provides source/test paths,
standalone record basenames, document blob fields for all five records, exact
source/test blob ownership, direct-child ordering, a positional API, import/
global direction, loader same-byte verification, and a nonrecursive literal
trust-root model.

The remaining identity contract is not exact enough for an anchor:

- record basenames are not full repository paths;
- the implementation direct parent is the placeholder "prior authorized
  component-topology parent", and the actual phase tokens/topology are deferred;
- the first component after G11BH is not identified as bootstrap, launcher, or
  worker, so the five commits cannot yet be bound to exact ancestry;
- the frozen source cap is named but no exact numeric cap or grant field for
  source length/SHA-256 is declared;
- the retained G11BD loader attestation contains source SHA/length values, but
  the new `bootstrap_identities` map contains Git blobs and document blobs only;
- "exact built-in namespace" is not an exact bounded identity/content contract;
- the retained-root-dirfd contradiction prevents executing the otherwise useful
  component-by-component nofollow source open.

The literal G11BK template can be a nonrecursive trust root only for operations
actually contained in that exact literal. G11BF leaves capture supervision,
attestation transfer, parent-return observation, and post-wait G11BM selection
outside the literal while those operations determine success. Those are hidden
owners rather than mere environmental assumptions.

Required correction must give full paths, exact first parent/phase allocation,
source cap/SHA/length bindings, one executable root-dirfd model, and one literal
owner for supervisor-to-parent-to-operator transfer.

## Eight G11BL sets, unsafe precedence, and lost status audit

The eight safe sets are the complete powerset of receipt, transport, and wait
under mandatory claim:

```text
{claim}
{claim, receipt}
{claim, transport}
{claim, wait}
{claim, receipt, transport}
{claim, receipt, wait}
{claim, transport, wait}
{claim, receipt, transport, wait}
```

Safe bounded negative states remain immutable and unrepaired. Lost Git-command
status retains the exact parent/direct-child/path/blob/mode/no-second-commit
requirements. Unsafe transport correctly dominates semantic/stdout/wait
variants, remains unread/unhashed/unstaged, and is the only residual untracked
exception.

Three gaps remain:

1. An unsafe or wrong-contract claim has no analogous no-read/no-stage branch,
   although claim is mandatory and may pre-exist before `O_EXCL`.
2. Under unsafe transport, wait status may appear only inside
   `unsafe_transport_projection`, but that nested schema omits
   `wait_evidence_durability`. The record cannot distinguish live-finalized from
   recovered status even though G11BF makes that distinction normative.
3. If a new supervisor/status-transfer artifact is required to repair Material
   finding 2, it belongs to none of the eight sets and cannot be silently added
   alongside the sole unsafe residual exception.

The safe-set arithmetic passes; the total anomalous-path contract does not.

## Material finding 3: G11BM schema and precedence contain unresolved owners

The replacement root usefully adds wait blob/status/durability, unsafe
projection, and stdout capture projection. The high-level precedence orders
claim/spawn, unsafe path, prefix, wait, mode/outcome, capture, semantics, and Git
preservation conservatively.

It is not yet a total exact schema:

- `stdout_capture_projection` has no exact schema literal, key order, type/range
  rules, or mapping from the seven capture variants;
- no exact live-versus-recovered spawn projection exists for precedence step 1;
- parent stdout-close category has no failure precedence;
- unsafe nested wait omits durability as described above;
- absent/partial/invalid claim and unsafe claim do not have exact root rows;
- the same external runtime that owns capture handoff is implicitly expected to
  author the root, but its API and identity are absent.

Most importantly, precedence step 8 includes "G11BL/G11BM Git preservation
result" and says the first matching failure owns `evidence_variant`. G11BM
cannot select its own variant based on whether the commit containing G11BM later
succeeds. A lost or failed G11BM commit is an external preservation result; it
cannot be written into the pre-commit document without self-reference or a
second correction commit.

Required correction must end semantic selection before G11BM commit, treat
G11BM commit/lost-status verification as an external publication gate, and
define all missing root sub-schemas and precedence rows.

## Three-line transport and semantic-finalization audit

The inherited transport remains coherent:

```text
line one terminal attestation <= 4,096 bytes including LF
line two launcher envelope <= 4,194,305 bytes including LF
prefix file fsync + parent fsync before T6
line three outcome <= 4,096 bytes including LF
total cap 4,202,497 bytes
retain cap 4,202,498 bytes; cap+1 rejects
```

One bounded transport read and one bounded receipt read can recover and bind the
attestation, E/B, receipt, nested W/P, and outcome. Mode 0600 never finalizes.
Mode 0400 plus valid three lines, receipt binding, exact child exit 0, and exact
stdout capture remains the correct conservative semantic gate.

Line-three suppression under absent/partial/invalid/non-success wait evidence
is retained. Wait-file durability need not recursively determine child-status
content, provided the exact parent writer and status-transfer ownership are
closed. The transport design itself introduces no new contradiction in G11BF.

## Required correction set

A passing successor must at minimum:

1. define one reachable bounded channel by which the supervisor attestation
   reaches the preclaim parent and capture result reaches the post-wait owner;
2. either freeze that supervisor/post-wait code as part of the literal trust
   root or give it an exact independently reviewed component lifecycle;
3. distinguish recovered claim-only state from proven live fork failure and
   never infer `bootstrap_spawn_failed` from claim alone;
4. provide exact no-path, partial, finalized, pre-existing, and unsafe claim
   classifications and preservation rules;
5. define how `live_finalized` observes parent wait-file finalization and parent
   return without relying on the parent's vanished memory;
6. give parent stdout-close failures exact precedence and remove or qualify the
   child-only-writer claim when the write copy may remain open;
7. resolve `{0,1,2}` at fork versus retained repository-root dirfd and freeze the
   final prefork descriptor enumeration/close sequence;
8. close all admitted signal handlers/masks and dynamic/direct process-exit
   routes under an exact loader namespace and interpreter-start contract;
9. bind full bootstrap record paths, exact first parent/phase topology, source
   cap/SHA/length, and loader attestation fields into the grant;
10. complete G11BM sub-schemas and precedence, remove self-reference to G11BM's
    own future commit, and retain Git preservation as an external gate;
11. retain the eight safe sets, unsafe transport primary no-read/no-stage rule,
    one transport/receipt read, three-line caps, prefix durability, and exact
    0400 + receipt + exit-0 + capture semantic gate.

These are pre-content protocol requirements. G11BH cannot repair them as an
anchor, and no implementation may invent them.

## Checks, decision, and named results

Allowed committed-document/Git checks establish:

```text
G11BF commit/parent/blob/one-path ownership = pass
G11BE -> G11BF direct ancestry = pass
prefork claim before successful fork = pass directionally
claim write/fsync/chmod/mode-fsync/parent-fsync/close order = pass
claim failure and unsafe-claim totality = fail
claim-only recovered spawn classification = fail
parent-owned wait-status file direction = pass
complete wait content versus file durability separation = pass directionally
live_finalized parent-return observation = fail
eight G11BL safe sets = pass
unsafe transport primary/no-read/no-stage rule = pass directionally
unsafe nested wait durability = fail
lost G11BL Git-status recovery = pass directionally
external capture cap and variant direction = pass
supervisor attestation/capture transfer reachability = fail
external supervisor owner closure = fail
fork-time exact fd-set direction = pass
parent/child close failure semantic precedence = fail
fork fd set versus retained root dirfd = fail
exact five-key prestart environment = pass directionally
common signal reset and BaseException/direct-exit direction = pass directionally
total signal/dynamic-exit closure = fail
bootstrap source/test/API/import/global direction = pass directionally
bootstrap lifecycle document blob map = pass directionally
bootstrap full paths/first parent/source cap/grant binding = fail
G11BM root extension = pass directionally
G11BM total precedence = fail
G11BM self-commit preservation dependency = fail
three-line transport caps/prefix/order = pass
one transport read + one receipt read = pass directionally
0400 + receipt + exit0 + exact capture semantic gate = pass directionally
line-three suppression = pass
endpoint naming = pass
G11BF independent decision = fail closed
G11BH authorization = false
```

These failures are visible protocol contradictions and missing ownership/data
paths. No source, test, eligible object, or executable access is needed to
establish them.

## Privacy, access accounting, and rollback

This record contains only committed documentation identities, public protocol
names, abstract process/durability findings, fixed public component paths, and
content-free counters. It contains no eligible fixed content or new metadata,
source/test content, fixture, artifact/fixed-input value, private runtime path,
fd/device/inode value, raw stdout, chat/private identifier, prompt, URL, secret,
search evidence, or model output.

Observed G11BG operations:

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

While uncommitted, rollback is deletion of this one G11BG document. G11BF
remains committed failed prefork-claim/wait-evidence correction evidence.

## Known limitations and next gate

This is a documentation, process-ownership, evidence-reachability, finalization,
and topology check. It does not execute fork/crash/signal/supervisor/loader tests
or establish eligible literal provenance.

Next gate:

```text
authorized after G11BG documentation commit = new standalone pre-content correction only
G11BH correction anchor = unauthorized
G11BI component implementation = unauthorized
G11BK/G11BL/G11BM runtime work = unauthorized
eligible fixed metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may infer spawn failure from claim-only evidence, pass a
capture attestation through an unnamed channel, treat parent return as observed
by the returning parent, keep an unfrozen supervisor as a semantic owner, retain
a root dirfd outside the exact fd set, or make G11BM depend on its own future
commit result.

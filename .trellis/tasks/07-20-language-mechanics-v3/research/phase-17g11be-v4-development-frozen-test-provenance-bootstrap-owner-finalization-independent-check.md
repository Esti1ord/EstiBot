# Phase-17G11BE V4 development frozen-test provenance bootstrap-owner finalization independent check

## Independent-check decision

Committed Phase-17G11BD fails this independent bootstrap-owner and finalization
check. It corrects several important G11BC findings in the right direction:

- mode 0400 is no longer treated as finalization by itself;
- the transport now durably carries the bounded terminal attestation, launcher
  envelope, and T6 outcome as three separately interpretable lines;
- exact child exit codes 0 and 70 through 74, signal, lost, and unknown status
  families are distinguished;
- a frozen bootstrap source/test/API and fork-child loader direction are named;
- line-three semantics are suppressed whenever process finalization is not
  independently known;
- the one transport read, one receipt read, G11BL path sets, and unsafe
  no-read/no-stage branch are retained.

The correction nevertheless does not close the process-status ownership chain
on which its only finalized row depends. The fork parent is the sole owner of
the child wait status, but it closes public stdout, creates no IPC, is forbidden
from opening runtime evidence, and hands post-wait preservation to a later
trusted-operator phase without defining any transfer or durable projection.
The later phase therefore cannot distinguish child exit 0 from a lost parent
observation. If the same process is intended to continue into that phase, the
document's absolute parent prohibition is contradictory.

A second crash window is also unclosed: after successful fork but before the
child creates the exclusive claim, parent and child loss leaves no durable
attempt marker. A later operator cannot mechanically distinguish that consumed
attempt from a pre-spawn state, so the stated no-refork rule cannot be audited
or enforced.

The bootstrap lifecycle and loader are directionally useful but not yet exact.
The five stages lack exact standalone record paths and document blob bindings;
the grant map cannot prove the promised per-stage path/blob relationships. The
loader also lacks a closed rule for direct process exit, `SystemExit` and other
`BaseException` escape, Python signal conversion, descriptor-close failures,
and the exact restricted namespace/global set. Those gaps permit an apparent
normal exit outside the stated return-validation path or make the required
signal map platform/runtime dependent.

```text
G11BD independent decision = fail closed
G11BF correction-anchor authorization = false
G11BG worker implementation authority = false
bootstrap/launcher implementation authority = false
eligible fixed metadata/content authority = false
```

G11BD remains committed failed correction evidence. A new standalone
pre-content correction and a separate independent check are required before
any correction anchor.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11BD gives one implementable and
durably auditable mapping from exact fork/spawn/wait behavior, bootstrap code
identity, transport bytes/mode, receipt binding, and process completion to every
G11BM finalization variant without recursive or ambiguous ownership
```

Hypothesis:

```text
G11BD may authorize only G11BF if the child/parent fd and wait topology, total
exit/status map, three-line transport, bootstrap loader/lifecycle identities,
G11BL recovery, and G11BM precedence remain exact across every crash boundary
without new eligible access or an unstated status-transfer channel
```

Scope was limited to committed G11BD, committed G11BC/G11BB and necessary
earlier committed protocol records, plus exact Git documentation identities.
No eligible fixed content or new metadata was queried. No source, test, fixture,
artifact, fixed input, context/specification, executable, or runtime evidence
was read.

No owner, launcher, bootstrap, publisher, evaluator, pytest, compile, coverage,
or other executable was run.

## Exact committed identity and ownership

```text
G11BC fail-closed independent-check commit =
  0084725a0ef57eb19eb7111e34a96123a5ad57d9
G11BC document Git blob =
  df9e864931f45b74b1fb67d55783ef2c5452016f

G11BD bootstrap-owner finalization correction commit =
  5694843ff462a1638239432473c62f976cfdc9c1
G11BD parent =
  0084725a0ef57eb19eb7111e34a96123a5ad57d9
G11BD document Git blob =
  47625cb7b4c83338a604eb0ea984771316ca2994
G11BD changed paths = exactly one added G11BD research document
```

G11BD is the unique one-path direct correction child of G11BC. Its immediate
documentation topology correctly names G11BE as the independent check and does
not claim that G11BD already passed. Commit isolation and ancestry pass.

## Fork child/parent descriptor and environment audit

The one-fork direction is coherent:

- the validated grant is inherited only through fork memory;
- the child alone loads and calls bootstrap and owns claim, receipt, transport,
  T6, finalization, and cleanup;
- the parent stores only the exact child pid in private memory and performs one
  logical `waitpid(child_pid, 0)`;
- the parent closes its own fd 1 copy and never writes public stdout;
- the child retains fd 1 for T6 and closes it at process termination through the
  loader's eventual `_exit`;
- no result/package or grant is serialized through new IPC.

This solves the basic duplicate-stdout-owner problem: the external read end can
observe EOF after the child terminates even while the parent waits, provided the
external capture already exists and the parent really closes its write copy.

The model is not exact enough to freeze, however:

1. The external stdout-capture owner, creation point, bounded read, EOF/status
   join, and binding to this exact `child_pid` are not stated in G11BD. The
   inherited G11AX/G11BB capture semantics classify stdout bytes, but the new
   fork layer does not specify which process retains those bytes while the
   internal parent owns `waitpid`.
2. Child closure of fd 0, fd 2, and every extra descriptor has no exact bounded
   enumeration/close algorithm or close-failure mapping. Parent fd-1 close also
   has no failure branch. A prose requirement that every descriptor closes is
   not an implementable syscall/error contract.
3. The exact inherited signal mask/handlers, cwd identity, environment key/value
   set, and their attestation relationship to the grant are not frozen here.
   Calling them fixed and sanitized does not let the independent tests construct
   the exact accepted and rejected states.
4. If the parent retains any non-stdout descriptor from prechecks, the document
   does not give its allowed set or close point. The child rule alone does not
   establish total descriptor ownership for the whole fork pair.

These are correction requirements, not authority to inspect or implement the
future template now.

## Material finding 1: child wait status has no transfer or persistence path

Only the fork parent can receive the exact wait status for `child_pid`. G11BD
then imposes all of the following:

```text
parent closes fd 1 and never writes public stdout
no additional IPC descriptor is created
grant/result/status is not serialized through argv, env, file, or stdout
parent never opens or owns claim, receipt, or transport evidence
post-wait evidence reading and G11BL/G11BM preservation belong to a later phase
```

The bounded wait-status projection is defined as a schema, but no owner/path/API
transfers it to the later phase and no existing evidence file can contain it:

- the child cannot write its own kernel wait status;
- line three is finalized before the child exits;
- the parent is forbidden from writing transport or receipt;
- G11BL admits only claim/receipt/transport sets;
- fd 1 is already reserved for child public stdout and closed by the parent;
- new IPC, argv, environment, and grant serialization are forbidden.

There are only two possible readings, and both fail:

1. A separate later operator performs evidence preservation. It cannot recover
   the child's exact wait status, `bootstrap_spawn_failed`, or the parent's
   `lost` classification from the channels G11BD permits.
2. The same fork parent retains the status in memory and continues into G11BL/
   G11BM work. It then opens and reads runtime evidence despite the absolute
   statement that the parent branch never does so; the phase transition and
   exact code/API boundary are not defined.

Parent crash is even less observable: an external process can observe only the
parent command's status, not the already reparented or reaped child's exact
status. A crashed wait owner cannot itself write `status_kind = lost`.

Consequently the decisive finalized row:

```text
mode 0400 + valid three lines + receipt binding + exact child exit 0
```

cannot be supplied to G11BM by the stated process topology. Mode/bytes remain
conservative evidence, but exit-0 finalization is not durably auditable.

Required correction must choose and freeze one owner model. For example, either
the same exact parent-operator continues after wait under a scoped read-only
evidence API and directly authors the bounded G11BM projection, or one separate
status channel is added with its own cap, durability, ownership, crash matrix,
G11BL path implications, and independent tests. The current document may not
claim both parent nonparticipation and later status availability.

## Material finding 2: successful fork before claim has no durable no-rerun marker

G11BD correctly states that a successfully forked child with lost liveness or
status must never be automatically reforked, even when the exclusive claim is
not yet visible. That rule is not mechanically recoverable.

Exact crash interval:

```text
fork succeeds
parent has child_pid only in private memory
child has not yet created the exclusive claim
parent crashes
child crashes or becomes irretrievable before claim creation
```

The repository and evidence directory are indistinguishable from the state
before the fork. No claim, receipt, transport, status record, pid, or permitted
content-free attempt marker exists. A later trusted operator cannot decide
whether fork never happened, fork failed, or a child already consumed the one
attempt.

This also prevents exact recovery of `bootstrap_spawn_failed`: fork failure is
known only to the live parent, while successful-fork/lost-before-claim leaves the
same durable path set.

Required correction must close the interval without exposing private pid/raw
status and without allowing retry. A pre-fork durable attempt-consumption marker,
or an equivalent externally owned one-shot process record, would change G11BL
path sets and therefore needs an explicit protocol, cap, mode, preservation, and
rollback design. Merely saying that the command is run once does not make a
post-crash audit distinguish these states.

## Exit code and wait-status total-map audit

The numeric map itself is usefully separated:

```text
0 = bootstrap returned normally only after three-line finalization and close
70 = package/terminal/E-B/grant/loader-attestation failure before trusted prefix
71 = create/prefix-write/prefix-fsync failure; T6 forbidden
72 = outcome append or pre-close finalization failure
73 = transport close or final-return preparation failure
74 = other caught internal bootstrap/loader failure
signal = WIFSIGNALED, never normalized to success
lost/unknown = separate non-success status families
```

The G11BM table correctly suppresses line-three token/progress for every
nonzero, signal, lost, and unknown status. Unknown normal exit codes also fail
closed. The bool/code relationships in the proposed status schema are
directionally sound.

The execution boundary is not closed enough to guarantee that total map:

- the loader says it converts an ordinary function return with `_exit`, but the
  bootstrap source is not explicitly forbidden from calling `_exit` directly;
- `SystemExit`, `KeyboardInterrupt`, `GeneratorExit`, and other
  `BaseException` paths are not mapped exactly relative to the phrase
  "ordinary exception";
- Python's default SIGINT handling can convert a signal into
  `KeyboardInterrupt` and a normal interpreter exit rather than a kernel
  `WIFSIGNALED` result, while no exact child signal-handler reset/mask contract
  is defined;
- loader failure after bootstrap returns but before the exact `_exit(code)` call
  has no separately testable stage other than the broad 74 prose;
- fd-close and parent-wait exceptions lack exact first-owner status mapping.

Therefore the table is total as an abstract classification table but not yet a
total executable mapping. Independent tests cannot prove every signal family
or prove that exit 0 is reachable only through the validated return path.

Required correction must freeze forbidden direct-exit AST/call behavior, exact
`BaseException` handling, signal mask/handler inheritance or reset, and the
loader's final `_exit` boundary. Uncatchable termination must remain kernel
status; catchable language exceptions must map to one exact nonzero code.

## Mode, three-line transport, receipt, and finalization audit

Subject to Material finding 1, G11BD correctly fixes G11BC's mode gap.

Exact durable ordering is now:

```text
line one terminal attestation
line two launcher envelope
file fsync
evidence-parent fsync
T6
line three outcome
file fsync
fchmod 0400
file fsync for mode
evidence-parent fsync
close transport
bootstrap return
loader _exit(0)
parent wait observes exact exit 0
```

This ordering has the required conservative implications:

- T6 cannot begin before the attestation/envelope prefix is file- and
  parent-fsynced;
- visible 0400 before mode fsync, parent fsync, close, return, or wait success is
  not sufficient;
- complete-looking line three under nonzero/signal/lost/unknown status remains
  negative raw evidence and does not publish token/progress;
- exact complete bytes, receipt binding, mode 0400, and exit 0 are all required
  for a finalized semantic variant.

The three caps are arithmetically consistent:

```text
line one cap = 4,096 bytes including LF
line two cap = 4,194,305 bytes including LF
line three cap = 4,096 bytes including LF
total file cap = 4,202,497 bytes
retain cap = 4,202,498 bytes; cap+1 observation rejects
```

The one O_RDONLY/O_NOFOLLOW transport open with one logical bounded read and one
separate bounded receipt open/read are sufficient to recover and cross-bind
line-one attestation, E/B, nested W/P, line-three outcome, and the real receipt
without a second full B object. Partial/invalid prefix states correctly hide
E/W/P; a valid receipt-bound prefix makes E/W/P visible while outcome remains
unknown.

Line one also closes G11BC's missing durable terminal-attestation projection in
the intended direction. Its all-True fields remain control-flow attestation,
not proof derived from receipt bytes. Their authenticity still depends on the
future launcher and bootstrap frozen-code chain and the missing status handoff;
G11BD does not independently establish that chain now.

## Material finding 3: bootstrap lifecycle identity map is not mechanically complete

G11BD supplies exact bootstrap source/test paths and one positional-only public
API. It inherits the exact bootstrap import allowlist from G11BB and separates
bootstrap from launcher and worker ownership. Those are meaningful corrections.

It then requires five unique direct-child stages:

```text
implementation: source + test + standalone record
independent implementation check: standalone record
implementation anchor: standalone record
source/test freeze: standalone record, source/test unchanged
freeze independent check: standalone record, source/test unchanged
```

The promised verification is not implementable from the declared grant map.
Only the source/test paths are exact. The four later standalone record paths and
the implementation record path are not named, their document blobs are not
present in `bootstrap_identities`, and phase tokens are expressly left
unallocated. Yet the document says every commit parent/path/blob relationship
is independently verified.

The map contains commit values for check/anchor/freeze/freeze-check but no exact
document path or document blob values for those commits. A unique direct child
and unchanged source/test blobs do not prove that the child owns exactly the
required standalone record rather than another path or payload.

The loader description is also underspecified at its trust boundary:

- "fresh restricted namespace" has no exact builtins/import binding;
- "exact global" validation has no enumerated global-name set or derivation
  rule beyond public names being forbidden and support names being prefixed;
- exact source-open root/component rules and close/error mapping are not stated;
- the relationship between inherited environment/module state and imported
  standard-library objects is not frozen;
- the loader attestation is validated by bootstrap but is not durably projected,
  so its later truth depends entirely on the unresolved exit-status chain.

Calling the literal G11BK template the outer trust root avoids an infinite
source-lifecycle recursion only if that literal template itself fully specifies
these operations and the operator runs those exact reviewed bytes. G11BD gives a
reasonable nonrecursive direction, but not yet an exact implementable template.

Required correction must allocate or otherwise deterministically derive every
stage record path, add the exact record blob identities needed by the grant,
state the five exact changed-path sets and parents, and freeze the complete
loader namespace/import/open/close/exit contract.

## G11BM matrix and precedence audit

The principal byte/mode/status rows are conservative and nearly total:

- spawn failed, finalized exit 0, complete-0400 lost, complete-0400 unknown,
  0600 prefix, exit-0 mismatch, exits 70 through 74, unknown exit, signal,
  generic lost, and generic unknown all have named variants;
- `PREFIX_VALID` consistently gates E/W/P visibility;
- status failure/loss takes precedence over line-three semantics;
- exit 0 without exact bytes/mode/receipt binding cannot finalize.

The matrix cannot be implemented until findings 1 and 2 are fixed. It also does
not state exact precedence between an unsafe transport contract and a child
exit/signal/lost row. G11BB's unsafe branch requires
`attempt_evidence_mismatch_unsafe_transport` with only content-free file
observations, while G11BD's status table selects exit/signal/lost variants. A
single attempt can have both observations, but no unique variant or nested
projection rule is stated.

Required correction must define one total precedence across:

```text
spawn/claim state
unsafe path contract
prefix validity
mode and line-three state
child wait status
Git preservation status
```

It must also specify where the wait-status projection appears in the exact
G11BM schema without adding private pid/raw status or contradicting the unsafe
content-free observation contract.

## G11BL, unsafe transport, and lost Git-status audit

The inherited four admitted safe path sets remain coherent:

```text
{claim}
{claim, receipt}
{claim, transport}
{claim, receipt, transport}
```

Mode 0600 preserves incomplete/unfinalized transport and mode 0400 preserves
complete-looking bytes without itself asserting success. Safe immutable
negative bytes are not repaired. Receipt/transport without claim remains a
mismatch.

The over-cap/wrong-contract branch correctly keeps the unsafe transport out of
all reads, hashes, Git additions, and G11BL blobs. It permits only the fixed
unsafe basename as a residual untracked exception while safe claim and optional
receipt are preserved, then allows one content-free G11BM mismatch record.

Lost Git-command-status recovery remains directionally correct: verify exact
G11BK parent, unique direct child, admitted path set, blobs, modes, immutable
worktree state, and absence of a second commit. It does not authorize rerunning
the fixed process.

No internal contradiction was found in the safe G11BL or Git lost-status rules
alone. The conflict arises when G11BD also needs durable bootstrap wait status:
no wait-status artifact belongs to any admitted set, and the one residual dirty
exception is already reserved for unsafe transport. Adding a status file later
would therefore require an explicit G11BL redesign rather than an implementation
choice.

## Bootstrap source/API/import and attestation audit

Passing directions retained for a future correction:

- exact source path:
  `qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_bootstrap.py`;
- exact focused-test path:
  `tests/test_language_mechanics_v4_frozen_test_provenance_bootstrap.py`;
- exact one-item `__all__` public entry
  `run_fixed_provenance_bootstrap`;
- exact positional-only `(grant, bootstrap_loader_attestation, /)` shape;
- exact built-in non-bool return domain `{0,70,71,72,73,74}`;
- inherited explicit bootstrap import allowlist and no dynamic/relative/star
  imports;
- same-byte bounded read, SHA/Git-blob verification, compile, fresh namespace,
  one call, and bounded loader attestation direction;
- loader/worker/launcher/bootstrap ownership remains non-overlapping in intent.

These clauses prevent an implementation from treating bootstrap as anonymous
launcher glue. They do not override the lifecycle, namespace, direct-exit, and
status-transfer findings above.

## Endpoint topology audit

The immediate documentation topology is collision-free:

```text
G11BC fail-closed check
  -> G11BD correction
  -> G11BE independent correction check
  -> G11BF possible correction anchor
  -> G11BG possible worker implementation
```

G11BK remains preflight-anchor/template owner, G11BL optional runtime-evidence
commit owner, and G11BM result/failure record owner. G11BD does not steal those
endpoints.

Because this check fails, G11BF is not authorized. The bootstrap component's
five lifecycle stages must be allocated in a later passing protocol before
G11BK; they cannot be improvised by implementation. The next authorized action
is only a new standalone pre-content correction followed by its own independent
check.

## Independent-test audit

G11BD requests the right broad test families: every fork branch, descriptor
ownership, prefix and line-three crash point, exact exit/status family,
mode-0400 late crash, E/W/P visibility, one-read caps, receipt binding, lifecycle
identity, G11BL sets, unsafe residual state, and lost Git status.

Additional mandatory tests after protocol correction are:

- parent status retained into the exact G11BM authoring API without an unstated
  channel or prohibited evidence open;
- parent crash after fork and before child claim, with a durable no-refork
  observation;
- external stdout capture joined to the exact fork child and bounded EOF;
- every child and parent descriptor-close failure branch;
- direct bootstrap `_exit`, `SystemExit(0)`, `KeyboardInterrupt`, and other
  `BaseException` mutants never producing finalized exit 0;
- exact signal-handler/mask cases proving the promised exited-versus-signaled
  classification;
- exact implementation/check/anchor/freeze/freeze-check path/blob/parent
  mutants;
- simultaneous unsafe transport plus exit/signal/lost status selecting one
  exact G11BM representation;
- loss/restart during G11BL commit downgrading unavailable bootstrap status
  conservatively without rerunning the process.

Production helpers remain forbidden as expected oracles. None of these tests is
authorized to run in this documentation-only check.

## Required correction set

A passing successor must at minimum:

1. choose one exact wait-status owner and define how its bounded projection
   reaches G11BM after the child exits;
2. remove the contradiction between parent-never-opens-evidence and same-parent
   post-wait evidence processing, or define a durable bounded status channel;
3. make successful fork durably distinguishable before child claim creation so
   lost parent/child state cannot authorize refork;
4. freeze external stdout-capture ownership and the complete parent/child
   descriptor close/error model;
5. freeze exact exception, direct-exit, signal-handler/mask, return, and `_exit`
   semantics for the total 0/70-74/signal/unknown map;
6. allocate exact bootstrap lifecycle record paths, changed-path sets, parents,
   and document blob identities in the grant/loader verification chain;
7. define the complete restricted namespace/global/import/open/close trust-root
   contract without recursive executable ownership;
8. give one total G11BM precedence for unsafe transport plus exit/signal/lost
   status and specify the exact status projection fields;
9. retain the current three-line caps, prefix durability before T6, 0400 plus
   receipt plus exit-0 finalization rule, line-three suppression, one transport
   read, one receipt read, G11BL safe sets, and unsafe no-read/no-stage branch.

These remain pre-content protocol requirements. G11BF cannot repair them as an
anchor, and no implementation phase may invent them later.

## Checks, decision, and named results

Allowed committed-document/Git checks establish:

```text
G11BD commit/parent/blob/one-path ownership = pass
G11BC -> G11BD direct ancestry = pass
exact one-fork child/parent ownership direction = pass directionally
grant inherited only through fork memory = pass directionally
parent closes fd1/child owns public stdout = pass directionally
external stdout capture and fd close/error totality = fail
one logical waitpid(child_pid, 0) = pass directionally
wait-status schema and numeric families = pass directionally
wait-status transfer/persistence to G11BM = fail
successful-fork/pre-claim no-rerun recovery = fail
0/70-74/signal/lost/unknown abstract classification = pass directionally
loader direct-exit/BaseException/signal executable map = fail
0400 + three lines + receipt + exit0 finalization logic = pass directionally
terminal-attestation transport projection = pass directionally
prefix file/parent fsync before T6 = pass
three-line caps and total retain cap = pass
one transport read + one receipt read = pass directionally
E/W/P prefix visibility and line-three suppression = pass
bootstrap source/test paths and public API = pass
bootstrap import allowlist = pass by committed inheritance
bootstrap five-stage direct-child direction = pass directionally
bootstrap exact stage paths/blob/grant binding = fail
loader restricted namespace/trust-root closure = fail
G11BL safe path sets = pass
unsafe no-read/no-stage residual branch = pass directionally
lost Git-command-status recovery = pass directionally
unsafe-versus-wait-status G11BM precedence = fail
endpoint ownership = pass
G11BD independent decision = fail closed
G11BF authorization = false
```

The failures are protocol contradictions or missing observable bindings. They do
not require source, test, fixed input, or executable access to establish.

## Privacy, access accounting, and rollback

This record contains only committed document identities, public protocol names,
abstract process/status/durability findings, fixed public component paths, and
content-free counters. It contains no eligible fixed content or new metadata,
source/test content, fixture, artifact/fixed-input value, private fd/path/config,
raw stdout, runtime value, chat/private identifier, prompt, URL, secret, search
evidence, or model output.

Observed G11BE operations:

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

While uncommitted, rollback is deletion of this one G11BE document. G11BD
remains committed failed bootstrap-owner finalization correction evidence.

## Known limitations and next gate

This is a documentation, process-ownership, finalization, and topology check. It
does not execute crash/signal/loader tests or establish eligible literal
provenance.

Next gate:

```text
authorized after G11BE documentation commit = new standalone pre-content correction only
G11BF correction anchor = unauthorized
G11BG worker implementation = unauthorized
bootstrap/launcher implementation and G11BK/G11BL/G11BM runtime work = unauthorized
eligible fixed metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may infer child exit 0 from transport bytes/mode, lose the
wait owner between fork and G11BM, refork after an unmarked successful spawn,
permit direct exit to bypass loader return validation, or invent bootstrap
lifecycle paths and identities that the committed grant never froze.

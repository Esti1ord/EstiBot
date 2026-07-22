# Phase-17G11BA V4 development frozen-test provenance reachable-transport correction independent check

## Independent-check decision

Committed Phase-17G11AZ fails this independent reachable-transport correction
check. It closes most of G11AY's local in-process gaps:

- the launcher import allowlist now explicitly admits selector/time/stat support;
- T6 returns a bounded private package rather than throwing a token-only
  exception;
- unknown progress is derived from exact bytes written;
- cleanup errors have fixed order and precedence;
- source read and source hash attempts have separate honest states;
- the worker post-pure-validation internal row and root attempt ID are frozen;
- the canonical JSON domain is closed;
- terminal receipt lines are streaming and capped;
- G11BM includes an unavailable-package fallback;
- immediate phase and endpoint ownership is consistent.

The central evidence problem remains. The launcher returns the private package
to the outer bootstrap inside the fresh Python process, but G11AZ defines no
bounded channel that transfers that package from the bootstrap process to the
external trusted operator after process termination. The package is explicitly
not stdout, receipt, or Git evidence. Consequently the later G11BM author cannot
obtain E/B/W/P for T6 failure rows. A receipt digest cannot reconstruct them.

G11AZ also overstates what bootstrap validation can prove about Python object
identity: a returned package cannot retrospectively prove that its bytes object
was the same object previously hashed and written by launcher internals. That is
a verified-source/control-flow invariant requiring independent instrumentation,
not a post-return identity check available from the package alone.

```text
G11AZ independent decision = fail closed
G11BB correction-anchor authorization = false
worker/launcher implementation authority = false
fixed metadata/content authority = false
bootstrap/claim/receipt authority = false
```

G11AZ remains committed reachable-transport design evidence. A new standalone
pre-content correction and independent check are required before any anchor.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11AZ makes every bounded launcher,
T6, and cleanup result mechanically reachable by G11BM while preserving exact
capability, count, JSON, receipt, privacy, and phase boundaries
```

Hypothesis:

```text
G11AZ may authorize only G11BB if the private transport package survives the
fresh-process boundary through one bounded authorized channel, its E/B/W/P/T5
claims are mechanically verifiable, and every failure branch requires only
evidence that actually exists
```

Scope was limited to committed G11AY, G11AZ, necessary earlier committed
protocol records, and exact Git documentation identities. No eligible fixed
blob content or new metadata was queried. No source/test, fixture, artifact,
fixed input, context/specification, spent role, or runtime evidence was read.

No owner, launcher, bootstrap, publisher, evaluator, pytest, compile, coverage,
or other executable was run.

## Exact committed identity and ownership

```text
G11AY fail-closed check commit =
  66a2f8c4c19da1725f558e74d00f26a932641ea5
G11AY document Git blob =
  099e01a6f0b8a6b7233a1bdfac52f3e643f60aec

G11AZ reachable-transport correction commit =
  53172ff4fe9d1a4be9a917448b0dad27b0f48cca
G11AZ parent =
  66a2f8c4c19da1725f558e74d00f26a932641ea5
G11AZ document Git blob =
  4bc2d74ed4eea5317a89591f803cbd26bffc99b2
G11AZ changed paths = exactly one added G11AZ research document
```

G11AZ is the direct, one-path correction child required by G11AY. It correctly
identifies G11BA as this independent check and G11BB as only a possible later
anchor. Commit/phase isolation passes.

## G11AY correction audit

| G11AY required correction | G11AZ result |
| --- | --- |
| replacement launcher import allowlist | pass |
| preserve envelope across T6 failure | pass only launcher-to-bootstrap, fail across process/operator boundary |
| unknown progress never normalized to zero | pass |
| pure/worker read-before-hash states | pass |
| worker post-validation internal row | pass directionally |
| root attempt-ID visibility | pass |
| closed recursive JSON container domain | pass |
| terminal line cap/streaming encoder | pass |
| independent tests for corrections | pass as required future gate |

## Replacement import allowlist and capability audit

The replacement list explicitly and exclusively includes builtins, errno,
fcntl, hashlib, json, os, Path, selectors, stat, sys, and time under fixed
underscore aliases and order. It supersedes the earlier exact lists and rejects
dynamic/relative/function-local imports. This supplies every named T6 and
filesystem capability without opening a generic import seam.

This correction passes. Future static checks must additionally verify only the
frozen attributes of these modules are used, as G11AZ requires.

## Private transport package: local reachability passes

Within the same Python process, launcher can return one exact built-in dict to
bootstrap containing:

```text
validated launcher envelope E
bounded canonical bytes B
T6 token
bytes-written and expected-length counters
derived progress category
bounded cleanup-error list
```

The package is bounded: B is at most 4 MiB, E is the already validated object,
and remaining metadata is fixed. T6 uses memoryviews over B and a separate LF,
so no second full B+LF object is required. Expected and caught unknown T6
failures can return normally with exact progress rather than throwing away E.

This resolves the narrow launcher-function-to-bootstrap-function reachability
failure in G11AY.

## Material finding 1: no package channel exists across the fresh-process boundary

The fixed bootstrap is executed as one fresh `/usr/bin/python3 -c` process. The
trusted operator that later preserves G11BL and authors G11BM is outside that
process.

G11AZ explicitly says the private package is:

```text
not stdout
not receipt
not Git evidence
```

It defines no inherited private pipe, dedicated fd, socketpair, memfd, bounded
temporary result file, shared memory, or keep-alive/operator handshake. When the
bootstrap process exits, its Python return value and package object disappear.

For T6 success, external stdout may independently contain B. For zero/partial/
failed T6, stdout does not contain a complete envelope. The receipt contains
only wrapper digest/length, terminal codes, and counts; it deliberately cannot
reconstruct E, worker result W, or pure result P.

Nevertheless G11AZ requires later G11BM T6 rows to receive exact E/B and derive
W(E)/P(E) from the private package. No actor that survives process exit possesses
that package. Describing a `trusted bootstrap/operator boundary` does not create
an IPC mechanism or shared lifetime.

Required correction must add one exact bounded cross-process handoff. Viable
designs include:

1. a dedicated operator-created pipe fd, distinct from public stdout and the
   receipt, with exact framing/cap/deadline and inherited only by bootstrap;
2. an operator-owned anonymous memfd with exact seal/fsync/readback rules;
3. a fixed sanitized transport-result file durably written before exit and
   explicitly incorporated into G11BL ownership;
4. a defined keep-alive protocol in which bootstrap remains running while the
   operator receives and acknowledges the bounded package.

The correction must state owner, fd/path creation, capability inheritance,
canonical framing, total byte cap, write/read deadline, partial/error states,
privacy projection, cleanup, and G11BL/G11BM parent/path consequences. It must
not reuse public stdout as an undocumented private channel.

Without this, rich T6 variants must conservatively collapse to
`receipt_terminal_transport_result_unavailable`.

## Material finding 2: bootstrap cannot retrospectively validate prior object identity

G11AZ states that bootstrap validates:

```text
E and B object identity
B was the same object used for wrapper digest/length, T6, and returned package
```

Bootstrap receives only the final package. It has no independent reference to
the launcher's former local E/B variables or the memoryview objects used by T6.
Assigning local names from the package and testing them with `is` is tautological.
The receipt supplies content digest/length, not Python object identity.

Bootstrap can mechanically validate:

- E and B exact types;
- canonical re-encoding of E equals B, using bounded streaming comparison;
- B length/SHA equals the terminal receipt;
- progress/token/cleanup consistency.

It cannot prove post hoc that no second equal bytes object was used earlier.
Same-object/no-copy behavior must be a verified launcher-source control-flow
invariant, demonstrated by independent tests that instrument the digest input,
memoryview `.obj`, package field, and receipt binding.

Required correction must separate these claims explicitly:

```text
runtime bootstrap validation = byte/content/digest relationships
source/check evidence = prior Python object-identity/no-copy relationships
```

The protocol must not report the latter as runtime bootstrap attestation.

## Material finding 3: E-to-B canonical equality is not explicitly validated

The package field table binds E by identity and B to receipt length/SHA, but it
does not explicitly require bootstrap to stream-canonicalize E and compare every
byte with B. Without that check, a buggy launcher could return one validated
envelope E while returning unrelated B whose digest matches the receipt.

Object identity does not relate a dict to a bytes object. Receipt binding alone
authenticates B, not the semantic envelope E.

Required correction must require bounded canonical encoding of E under the
closed JSON domain, byte-for-byte streaming equality with B, exact end-of-stream,
and the same 4 MiB cap. The bootstrap comparison must not create a second full
encoded bytes object.

## Unknown progress and cleanup precedence audit

G11AZ derives unknown outcomes from the exact bytes-written counter:

```text
zero
partial
complete
```

Unknown is never normalized to zero. Cleanup errors are collected in execution
order, all cleanup steps are attempted, primary delivery failure remains
primary, and completed delivery selects restore/unregister/close precedence as
specified. This correction passes.

The unavailable-package variant correctly uses progress unknown rather than
inventing a numeric state.

## Honest launcher operation-state audit

The state-vector table distinguishes read attempts from hash attempts for both
pure and worker source. Open/type/size/short-read/read errors have read=1,
hash=0; hash error/mismatch has both 1. Compile/exec and cleanup attempts are
likewise monotonic and never assert later operations.

Cleanup failure intentionally becomes the public primary terminal after a
sandbox existed, while the exact vector retains the earlier reached point.
Sandbox-create rollback failure before a valid sandbox produces no fabricated
terminal. This correction passes directionally.

## Worker post-validation and attempt-ID audit

G11AZ adds the missing internal row after full pure-result validation and before
complete worker-result return. It fixes attempt ID as None before runtime
validation and the exact validated 64-hex value afterward, including
authorization failure and later internal rows.

The retained pure result in the new internal row is fully validated and is the
only worker failure allowed to expose it. The launcher validator must explicitly
accept this one exception to the earlier failure-implies-pure-None relationship;
G11AZ implies this update but the later implementation specification should
state it in its worker-contract table.

## Closed JSON domain and terminal-line audit

The recursive domain is now exactly dict-with-str-keys, list, str, bounded
non-bool int, finite float, bool, and None. Tuple/set/custom/subclass values are
rejected before size walking. This closes walker/JSONEncoder equivalence.

The terminal receipt line has an exact 65,536-byte cap including one LF, uses the
same saturating size walk and streaming ASCII encoder, and never creates a full
terminal JSON copy. Partial/zero/EINTR/fsync/chmod/parent outcomes remain under
T0-T5. This correction passes.

## G11BM total-variant audit

Within one surviving valid package, G11BM precedence is coherent:

1. validate package/T5 binding;
2. select exact known/unknown T6 token;
3. on delivered token, compare bounded external stdout;
4. only exact match reaches launcher/worker/pure semantics.

The unavailable-package row correctly requires E/W/P None and progress unknown.
No receipt digest reconstructs an omitted envelope.

The rich T6 rows are unreachable outside the process until Material finding 1
adds a package handoff. If no handoff is added, every T6 failure after process
exit must select the unavailable-package row rather than claim E/W/P.

## Topology and endpoint ownership audit

Immediate topology is exact:

```text
G11AY fail-closed check
-> G11AZ correction
-> G11BA independent check
-> G11BB correction anchor only after pass
-> G11BC worker implementation only after committed anchor
```

G11BK remains preflight anchor/template, G11BL optional claim/receipt evidence,
and G11BM runtime result/failure record. No phase-token collision or endpoint
ownership conflict was found.

Any new private transport file or fd introduced to correct Material finding 1
must receive explicit phase/path ownership without silently broadening G11BL.

## Independent-test audit

G11AZ requires independent tests for import AST, package fields, E/B identity
instrumentation, all T6/cleanup combinations, all launcher vectors, worker rows,
JSON rejection, terminal caps, sandbox Git, and evidence recovery. Production
helpers remain forbidden as expected oracles.

Tests can prove the launcher source uses one B object by instrumenting internal
inputs. They cannot substitute for the missing production cross-process handoff
or make bootstrap post-return identity validation possible.

## Required correction set

A passing successor must at minimum:

1. define a bounded authorized bootstrap-to-operator package handoff that
   survives process termination;
2. update G11BL/G11BM path, parent, privacy, and failure variants for that handoff;
3. require runtime bootstrap to canonical-stream E and compare it byte-for-byte
   with B under the 4 MiB cap;
4. separate runtime byte/digest validation from source/test proof of same-object
   no-copy behavior;
5. define every handoff partial/write/read/timeout/cleanup/unavailable state and
   exact selection precedence;
6. explicitly update the launcher worker-contract validator for the one internal
   row that retains a pure result;
7. extend independent tests across the process boundary, not only the launcher
   function return.

These remain pre-content protocol requirements. G11BC implementation cannot
invent the transport later.

## Checks, decision, and named results

Allowed documentation/Git checks establish:

```text
G11AZ commit/parent/blob/one-path ownership = pass
G11AY -> G11AZ direct ancestry = pass
replacement launcher import allowlist = pass
launcher-to-bootstrap private package reachability = pass
bootstrap-to-external-operator package reachability = fail
package E/B/W/P field bounds = pass directionally
runtime proof of prior same-object use = fail, impossible post hoc
runtime canonical E-to-B equality = fail, omitted
unknown progress honesty = pass
cleanup precedence = pass
launcher every-operation state vectors = pass directionally
worker post-validation/attempt-ID rows = pass directionally
closed JSON domain = pass
terminal event bounded streaming = pass
G11BM logical selection = pass within a package
G11BM rich T6 evidence reachability after process exit = fail
G11BK/G11BL/G11BM endpoint ownership = pass
immediate topology = pass
G11AZ independent decision = fail closed
G11BB authorization = false
```

Only exact Git/document and G11BA formatting checks are authorized. No runtime
execution is required to prove that an in-process return value disappears when
the fresh process exits without IPC or durable storage.

## Privacy, access accounting, and rollback

This record contains committed document identities, public/private schema names,
abstract process-boundary findings, and content-free counters. It contains no
eligible fixed content or new metadata, source/test content, fixture, artifact/
fixed-input value, private fd/path/config, raw stdout, runtime value, chat/private
identifier, prompt, URL, secret, search evidence, or model output.

Observed G11BA operations:

```text
eligible fixed content/new metadata queries = 0 / 0
source/test reads = 0 / 0
owner/launcher/bootstrap execution = 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
context/spec operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test modifications = 0 / 0
```

While uncommitted, rollback is deletion of G11BA only. G11AZ remains committed
failed reachable-transport correction evidence. The accepted executable boundary
remains G11AM, with historical exact-size metadata exposure retained as a
nonzero limitation.

## Known limitations and next gate

This is a documentation and process-lifetime reachability check. It does not run
the future cross-process integration oracle or establish eligible provenance.

Next gate:

```text
authorized after G11BA commit = new standalone pre-content correction only
required afterward = separate independent correction check and new anchor
G11BB correction anchor = unauthorized
G11BC worker implementation = unauthorized
launcher implementation and G11BK/G11BL/G11BM runtime work = unauthorized
eligible fixed metadata/content access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may treat an in-process return as operator-visible evidence,
claim prior Python object identity from a returned package alone, or populate
G11BM E/W/P from a receipt digest when the package vanished with the process.

# Phase-17G11BJKQ V4 development frozen-test provenance startup/module/procedure-manifest independent check

## Independent-check decision

Committed G11BJKP fails this independent startup/module/procedure-manifest
check.

The correction closes most G11BJKO findings in the right direction:

- guardian post-close enumeration is no longer claimed as a publisher claim
  precondition;
- pinned CPython `sys.orig_argv` is correctly selected instead of `sys.argv`
  for the original `-c` vector and code string;
- entry literal length/SHA are computed after execution begins and are forbidden
  from the rendered literal, removing the direct self-hash cycle;
- `sys.modules` capture has exact container/key/value rules, `__main__` special
  handling, sorted record order, ModuleSpec/loader classes, nofollow standard-
  file identities, bounded proc-maps/DSO records, independent DSO/module digests,
  and DSO-before-module-before-procedure ordering;
- procedure v4 has one 27-field root, old versions are zero, and
  16,000,000 + 777,216 = 16,777,216 cap composition is internally coherent;
- previously passing close/wait/fd/pidfd/spawn/ACK/projection/mirror/grant/
  actual-packet/RESULT/26×21 contracts are retained.

Four material gaps still prevent an anchor:

1. a guardian post-close enumeration race may leave a committed claim, but the
   exact guardian wait/reap observation and G11BM failure/quarantine schema,
   reason, projections, and branch precedence are not frozen;
2. no committed evidence path/root contains complete procedure-v4 bytes or its
   module/DSO arrays, so postcrash cannot reconstruct the historical procedure
   digest from G11BK template/replacements and a claim that stores only the
   digest;
3. DSO-kind classification can overlap, especially the exact dynamic-loader
   path inside a standard-system DSO root, and procedure Python/libc/loader
   identities are not bound to unique DSO record index/digest values;
4. some newly authoritative digest/parser bytes remain incomplete, including
   `orig_argv_shape_sha256` framing and the precise proc-maps pathname separator/
   replacement-record reconstruction contract.

These are documentation choices and postcrash authority gaps. Actual CPython,
Linux, or OpenSSL support can remain for later implementation testing, but an
implementation may not invent durable evidence, branch schemas, kind priority,
or digest framing.

```text
G11BJKP independent decision = fail closed
G11BJKR correction-anchor authorization = false
G11BJKS bootstrap implementation authority = false
G11BK/G11BL/G11BM/G11BN runtime authority = false
eligible fixed metadata/content authority = false
```

G11BJKP remains committed failed correction evidence. A new standalone
pre-content correction and a later independent check are required.

## Goal, hypothesis, and scope

Goal:

```text
independently determine whether committed G11BJKP completely closes the consumed-
claim guardian-failure branch, CPython original argv/literal authority, module/
ModuleSpec/loader/file capture, Linux proc-maps and DSO identity graph, procedure
v4 root/digest/caps/durability, old-version zero, and retained READY/projection/
claim/RESULT/26/21 authority without leaving implementation choices
```

Hypothesis:

```text
G11BJKP may authorize only G11BJKR anchor if a restart can reconstruct every
historical procedure byte from committed evidence and each session/module/DSO/
digest branch has one nonoverlapping schema and exact failure projection
```

Scope was limited to committed G11BJKP, committed G11BJKO and necessary inherited
G11BJKD/G11BJKN procedure/template constraints, plus Git documentation
identities. No eligible frozen content or actual size was queried. No project
source/test, fixture, artifact, fixed input, standard-library/DSO/proc content,
executable, OpenSSL, network, model, or runtime evidence was read or executed.

No owner, launcher, bootstrap, publisher, guardian, evaluator, socket, pidfd,
posix-spawn, pytest, compile, coverage, or cryptographic command was run.

## Exact committed identity and ownership

```text
G11BJKO fail-closed independent-check commit =
  5be0209c7f60d3bb43042b387009aef01c8ef931
G11BJKO parent =
  6d5ee07cf3a8aac2611b731314f5211e40cef37e
G11BJKO document Git blob =
  99ba3d7ab7be6f7de6948148d6c541853aecb90e

G11BJKP startup/module/procedure-manifest correction commit =
  49c0bd127b6398397fa7ab5f1fd8e26179dfcf35
G11BJKP parent =
  5be0209c7f60d3bb43042b387009aef01c8ef931
G11BJKP document Git blob =
  dcefad6f1bc0f720cf5e5aa48030b6f4a2e4727a
G11BJKP changed paths = exactly one added G11BJKP research document
```

G11BJKP is the direct one-path correction child of G11BJKO. Commit isolation and
ancestry pass.

## Session-0 race interpretation and retained close/fd audit

G11BJKP correctly narrows publisher claim authorization to guardian pre-close
unique-alias proof, guardian owning direct close, publisher EOF/local close, and
publisher WNOHANG liveness. Guardian post-close enumeration is explicitly a
guardian-local gate before SIGN and no longer a fact publisher must know.

The race statement is honest:

```text
publisher may already create/commit safe claim
guardian post-close enumeration may then fail
guardian poisons, accepts no SIGN, spawns no signer, emits no RESULT, exits nonzero
```

Direct-close EOF, no-deadlock ordering, waitpid WNOHANG, parent fd1, fd10-26
normalization, pidfd poll, command open/CLOSE sets, blocking child/nonblocking
parent pipe flags, parent close/register/cleanup stable sets, mask restore, and
spawn fd topology are retained without reopening their prior contradictions.

## Material finding 1: consumed-claim failure/quarantine is not an exact branch

The correction says the only downstream result of guardian post-close
enumeration failure is “G11BM failure/quarantine”. It does not define:

- how publisher observes the guardian's exact nonzero exit after it may already
  have created claim;
- the targeted wait/reap owner, retained status projection, and precedence with
  later SIGN connect/accept failure;
- the exact G11BM status/reason token and schema fields for this pre-runtime,
  post-claim guardian failure;
- whether a G11BL commit of claim/process evidence is required before that
  G11BM, its exact parent/path set, or which existing safe-claim failure branch
  it supersedes;
- process-line and postcrash quarantine projections proving no SIGN/RESULT/
  G11BN while preserving the consumed claim.

“No G11BN” is directionally safe, but total G11BM publication/restart behavior
cannot be delegated to implementation. The former false no-claim statement is
removed; the replacement branch is not yet a complete protocol.

## sys.orig_argv and literal self-reference audit

Pinned CPython `sys.orig_argv` is the correct API family: unlike `sys.argv`, it
retains the original interpreter executable, options, `-c`, and command string.
The exact list[str], length-eight, prefix/order/type, NUL/surrogate, strict ASCII/
UTF-8 identity, and 1,048,576-byte cap rules form a coherent candidate. Actual
pinned-version support may be checked later.

The literal no longer includes its own length, SHA, procedure digest, or packet
digest. Static G11BK template/replacements produce code first; runtime observes
that code through `sys.orig_argv[7]`; only then are length/SHA placed in procedure
v4. The dependency direction is acyclic.

The runtime self-reference finding is closed. Postcrash reconstruction remains
incomplete for different reasons below.

## sys.modules, ModuleSpec, loader, and standard-file audit

Exact built-in dict/module types, ASCII nonempty keys, raw-byte sorting, sole
`__main__` exclusion with `__spec__ is None`, and count equality remove hashseed
and dict-iteration ambiguity. Under `python -c`, the `__main__` rule is a
coherent candidate.

For other entries, exact `_frozen_importlib.ModuleSpec`, BuiltinImporter/
FrozenImporter singleton identity, exact SourceFileLoader/ExtensionFileLoader
types, loader name/path equality, and four allowed kinds are implementable
document-layer tests. Unsupported pinned CPython behavior properly fails later.

Standard file capture uses canonical root containment, `realpath` equality,
`O_NOFOLLOW`, regular fstat, bounded reads, before/after dev/inode/mode/size/
mtime/ctime equality, SHA, and close/noalias. It does not authorize project
source/test reads. This direction passes.

## Linux proc-maps parser and DSO graph audit

The maps reader has an exact path, flags, 8 MiB cap, ASCII/LF requirements,
five mandatory fields, permissions/address/offset/device/inode grammar, selected
file rules, nofollow file identity, dedupe/sort, per-record/global digests, and
DSO-before-module ordering. Extension records reference one finalized DSO
record by zero-based index and independent record digest. The module-to-DSO
graph has no digest cycle.

Several remaining classification/framing gaps prevent passage.

## Material finding 2: DSO kind selection can overlap and static identities are unbound

Every selected DSO path must match exactly one of:

```text
python_executable_paths
dynamic_loader_paths
standard_system_dso_roots
stdlib_extension_roots
```

and exactly one identity kind. A normal dynamic loader path is commonly inside
the same standard system library directory admitted by
`standard_system_dso_roots`. It then matches both an exact loader path and a
system DSO root. The correction defines no priority, explicit exclusion, or
required non-overlap proof for path sets. Similar overlap is possible for
extension roots nested under a broader system root.

Procedure v4 separately contains Python executable, libc, and loader paths/
hashes. It does not bind those fields to unique DSO record indexes and record
digests:

- which `python_executable` record equals `python_executable_path/sha256`;
- which `standard_dynamic_loader` record equals `loader_path_token/sha256`;
- which `standard_system_dso` record is libc and equals
  `libc_path_token/libc_sha256`.

Without those exact references/equalities, procedure static identity fields and
the process-wide DSO array can be individually valid but mutually inconsistent.
Implementation must not choose kind priority or identity association.

## Material finding 3: proc-maps pathname and startup-shape framing remain incomplete

Linux proc-maps uses whitespace-delimited mandatory columns and may pad the
pathname column with multiple spaces. G11BJKP says the optional pathname
remainder follows “exactly one field separator” while also saying fields are
whitespace-delimited and internal spaces are preserved. It does not specify
whether a run of separator whitespace is collapsed, retained as pathname data,
or rejected. Those choices produce different path bytes on ordinary maps lines.

The startup manifest also carries `orig_argv_shape_sha256` and says it hashes
the seven-string prefix plus literal length/SHA. It does not give a unique
domain, NUL/u64 framing, canonical payload descriptor, or whether the SHA value
is lowercase-hex ASCII versus raw bytes in that preimage. Other new digests have
such definitions; this one does not.

Static replacement records have a digest frame, but the active placeholder
names/order and exact placeholder-to-durable-projection field mapping are not
enumerated in G11BJKP. Referring to records “authorized by G11BK” may retain an
earlier template contract, but postcrash reconstruction needs one exact active
record array or an explicit inherited identifier, not a newly named digest with
an unstated reconstruction map.

## Procedure-v4 root, digest, and capacity audit

Procedure v4 has exactly 27 unique fields in one explicit descriptor order.
Literal length/SHA occur once at procedure root; module/DSO arrays, counts, and
independent digests occur once; startup/import/spawn/OpenSSL/guardian/cleanup
manifests each occupy one position. Procedure v1-v3 have exact zero active
authority.

The digest domain/NUL/u64/canonical/final-NUL frame is exact. V4 semantic
propagation through READY, ready checks, durable projection, safe claim,
process/G11BL five-digest segment, SIGN comparison, and postcrash is explicitly
declared without changing packet roots.

Capacity arithmetic is coherent:

```text
module array <= 8,000,000
DSO array <= 8,000,000
combined arrays <= 16,000,000
non-array envelope <= 777,216
complete procedure <= 16,777,216
```

The six nested caps sum to 462,848; adding 32,768 fixed/root bytes and 281,600
reserved margin yields 777,216. Validation precedence keeps record/count/array/
nested/outer limits distinct. Old 65,536 authority is explicitly superseded.

Root field count, old-version zero, digest graph, and cap composition pass.

## Material finding 4: complete procedure v4 is not durable for postcrash recomputation

The live guardian/publisher can form procedure v4 in memory. The committed safe
chain stores only `signing_guardian_procedure_sha256` in READY/projection/claim/
process/G11BL. G11BN intentionally has no procedure field. G11BJKP defines no
new committed path/root containing:

```text
the 27-field procedure-v4 canonical object
entry_literal_length and entry_literal_sha256
complete python_module_records and python_dso_records arrays
their counts/digests
startup_manifest and import_policy_manifest actual values
Python/libc/loader hashes and the retained nested manifests
```

Committed G11BK template plus static replacement records can reconstruct the
literal bytes. They cannot reconstruct historical runtime `sys.modules`,
ModuleSpec/file identities, `/proc/self/maps`, selected DSO records, or their
counts after crash. Re-reading current standard files or current proc maps would
recompute present state, not the signed historical procedure.

The privacy section says canonical module/DSO records may be public evidence,
but no file basename, schema projection, O_EXCL/fsync/mode lifecycle, G11BL path
set, claim embedding, or other durable owner is defined. An allowed content
class is not a durable authority channel.

Therefore postcrash cannot recompute procedure v4 or verify that its digest
corresponds to the claimed literal/module/DSO authority. It can only compare the
same 64-hex digest across committed projections. This directly contradicts the
postcrash render/recompute claim and independently fails the gate.

## Retained READY/projection/claim/RESULT/26×21 audit

No regression was found in unique ACK v4, packet descriptor order, durable
projection 31,563-byte proof, actual-preflight/G11BK mapping, safe-claim mirror
whitelist, public private-key-fd zero, grant SHA live/claim recomputation,
actual READY/ARM/ACK comparison, RESULT four-field mapping, or exact 26-root/
21-frame shape.

Those live and committed digest equalities pass directionally. Complete
postcrash procedure verification fails because the procedure preimage is absent.

## Requested-point decisions

```text
session0 post-close enumeration as guardian-local SIGN gate = pass
publisher may already claim before later guardian enumeration failure = pass
exact consumed-claim guardian failure G11BM/quarantine branch = fail
sys.orig_argv list[str] length8 and -c code-string direction = pass
literal ASCII/UTF-8 byte identity and cap direction = pass
runtime literal SHA non-self-reference = pass
postcrash render_v1 static-literal direction = pass directionally
active replacement-record reconstruction mapping = fail/underspecified
sys.modules exact dict/key/module types and ASCII sorting = pass directionally
__main__ under -c spec None/single exclusion = pass directionally
ModuleSpec and exact loader kind rules = pass directionally
hashseed-independent canonical record order = pass
stdlib realpath/nofollow/fstat/hash identity = pass directionally
proc-maps 8 MiB bounded reader = pass directionally
proc-maps mandatory field grammar = pass directionally
proc-maps pathname separator interpretation = fail/ambiguous
DSO record dedupe/order/per-record/global digest = pass directionally
module-to-DSO index/record-digest no-cycle graph = pass
DSO kind non-overlap/priority = fail
procedure Python/libc/loader equality to unique DSO records = fail
orig_argv_shape_sha256 exact domain/preimage = fail
procedure v4 unique 27-field root = pass
procedure v1-v3/old closure field exact zero = pass
procedure digest v4 propagation = pass directionally
module/DSO 16,000,000 + envelope 777,216 cap composition = pass
complete historical procedure-v4 durable evidence = fail
postcrash procedure digest recomputation = fail
unique ACK v4 and packet descriptors retained = pass
projection leaf descriptors/31,563 cap retained = pass
G11BK field mapping retained = pass
safe-claim mirror whitelist/direct duplicate zero retained = pass
grant SHA live/claim recomputation retained = pass
actual READY/ARM/ACK comparison retained = pass
RESULT four-field mapping retained = pass
exact 26-root/21-frame retained = pass
G11BJKP independent decision = fail closed
G11BJKR authorization = false
G11BJKS authorization = false
```

## Required correction set

A passing successor must at minimum:

1. define the exact post-claim guardian-local failure path: targeted guardian
   wait/reap, process evidence, G11BL requirement/path set, G11BM schema/status/
   reason/projection/parent, precedence, restart quarantine, and no-G11BN proof;
2. define one exact `orig_argv_shape_sha256` domain and byte framing, including
   prefix encoding, literal length encoding, and literal SHA representation;
3. enumerate or bind by exact committed identity the active static replacement
   record array and placeholder-to-durable-authority mapping used by live and
   postcrash `render_v1`;
4. define proc-maps separator consumption so padded standard pathname columns
   produce one canonical pathname byte string;
5. require DSO classification path sets to be disjoint or give one exact
   priority/exclusion algorithm, especially for loader/system and extension/
   system overlaps;
6. bind procedure Python executable, dynamic loader, and libc path/hash fields
   to unique DSO record indexes and per-record digests;
7. make complete procedure-v4 canonical bytes durable before/with claim under an
   exact public schema/path/mode/fsync/G11BL lifecycle, or embed an equivalent
   complete recomputable projection; postcrash must not depend on current proc/
   stdlib state or digest-only equality;
8. retain the passing `sys.orig_argv`/non-self-referential literal, module/file
   capture, independent DSO/module digest order, 27-field root, cap arithmetic,
   ACK/projection/mirror/grant/actual packet/RESULT/26×21 contracts.

These are pre-content protocol corrections. Implementation may later test the
sole pinned platform candidate but may not create missing durability, choose DSO
kind priority, invent a failure record, or fill digest/parser framing.

## Privacy, access accounting, and rollback

This record contains only committed documentation identities, public protocol/
schema/module/DSO field names, abstract Linux/CPython findings, public cap
arithmetic, and content-free counters. It contains no eligible frozen content or
new metadata, actual eligible size, project source/test content, fixture,
artifact/fixed-input value, raw guardian literal/argv/proc maps/module/DSO bytes,
runtime fd/PID/address/nonce, private key, raw packet/output, chat/private
identifier, prompt, URL, secret, search evidence, or model output.

Observed G11BJKQ operations:

```text
necessary committed research documents consulted = 4
Git documentation identity operations = 4
eligible frozen metadata/content/actual-size queries = 0 / 0 / 0
project source/test content reads = 0 / 0
fixture/artifact/fixed-input content reads = 0 / 0 / 0
standard-library/DSO/proc content reads = 0 / 0 / 0
executable/OpenSSL identity or execution = 0 / 0
owner/launcher/bootstrap/publisher/guardian execution = 0 / 0 / 0 / 0 / 0
socket/pidfd/posix_spawn/runtime operations = 0 / 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
network/model/QQ operations = 0 / 0 / 0
source/test modifications = 0 / 0
new research documents = 1
stage/commit operations = 0 / 0
```

Pre-existing unrelated worktree state was not opened, modified, staged, or
included in this record.

While uncommitted, rollback is deletion of this one G11BJKQ document. G11BJKP
remains committed failed startup/module/procedure-manifest correction evidence.

## Known limitations and next gate

This is a documentation-level protocol and platform-semantics check. It did not
execute CPython/Linux/OpenSSL APIs or inspect project implementation/source/
tests/eligible data. Actual support remains a later implementation question;
the current failure arises from missing historical durability and incomplete
schemas/mappings, not lack of runtime experimentation.

Next gate:

```text
authorized after a G11BJKQ documentation commit = new standalone pre-content correction only
G11BJKR correction anchor = unauthorized
G11BJKS implementation = unauthorized
G11BJKT implementation check = unauthorized
G11BJKU implementation anchor = unauthorized
G11BJKV source/test freeze = unauthorized
G11BJKW freeze check = unauthorized
G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may publish a generic guardian failure row, recompute a
historical procedure from current proc/stdlib state, infer replacement records,
choose whitespace parsing or overlapping DSO kinds, leave Python/libc/loader
unbound to DSO records, or compare only a procedure digest with no committed
preimage. It may not advance before a new correction passes an independent
check.

# Phase-17G11BJKY V4 development frozen-test provenance close-observation/path-rebinding/zero-catalog independent check

## Independent-check decision

Committed G11BJKX fails this independent pre-anchor check.

G11BJKX closes most G11BJKW schema and catalog findings directionally:

- close applicability and close observation are separate complete roots;
- runtime projection v4 and quarantine v4 bind those roots without self-reference;
- PRE_FILE and POST_FILE perform original-name openat identity checks;
- mapped files receive pre-read/post-read name checks, final identity checks,
  freeze ordering, exact close ordering, and final-fd-set poisoning;
- thirteen third-party relative components are rejected before open/record/digest;
- the active-zero catalog contains 114 unique literal strings and no wildcard,
  range, prefix, suffix, regex, or inferred-family matching;
- neutral wrapper v4, F v3, symbolic-HEAD G11BM-R, procedure v6, and normal 26/21
  are retained.

Two material gaps remain:

1. the exact close-applicability branch table marks no_process and unsafe_process
   as having zero applicable operations even though a consumed safe claim and
   subsequent failure publication still retain at least evidence_parent_fd and
   repository_root_fd, whose close/final-fd-set outcomes are authoritative;
2. the root and relative name-reopen algorithms are sequential scans. They prove
   each component at its check instant but do not prove the claimed single
   simultaneous pathname-binding linearization point under rename/rebind between
   checks; no namespace-quiescence assumption or lock excludes that schedule.

These are branch-total authority and pathname-identity gaps. G11BJKZ is not
authorized and implementation remains false.

    G11BJKX independent decision = fail closed
    G11BJKZ correction-anchor authorization = false
    G11BJKAA bootstrap implementation authority = false
    G11BK/G11BL/G11BM/G11BN runtime authority = false
    eligible fixed metadata/content authority = false

Committed G11BJKX remains failed correction evidence. A new standalone
pre-content correction and later independent check are required.

## Goal, hypothesis, baseline, variables, and scope

Goal:

    independently determine whether committed G11BJKX gives branch-total close
    applicability/observation, complete runtime-v4/quarantine-v4 semantics,
    rename-safe original-name binding with one exact freeze point, complete
    third-party rejection, a literal 114-item zero catalog, and no regression to
    neutral base, revocation, procedure v6, or normal 26-by-21

Hypothesis:

    G11BJKX may authorize only G11BJKZ if every branch lists every fd close that
    actually exists, every observed result has one reconstructible meaning, the
    PRE/POST scans establish the exact pathname authority they claim, all 114 old
    literals are finite and path-scoped, and retained normal surfaces are
    unchanged

Baseline is committed G11BJKW and its required correction set. Variables checked
are parent-close branch semantics, runtime projection v4, quarantine v4,
PRE_FILE/POST_FILE root rebinding, mapped-file final checks and close order,
stdlib-relative component rejection, the 114-literal active-zero catalog,
neutral wrapper/F/R authority, procedure v6, and G11BN 26/21.

Scope was documentation-only. It read only committed G11BJKX, committed G11BJKW,
and necessary inherited G11BH/G11BJ fd/process records plus Git documentation
identities. It did not read project source/test, eligible content or actual size,
fixtures, artifacts, fixed inputs, standard-library/DSO/proc content,
executables, OpenSSL identities, network, model, QQ, or runtime data. No owner,
launcher, bootstrap, publisher, guardian, evaluator, statx/openat experiment,
socket, pidfd, posix-spawn, Git publication, pytest, compile, coverage, or
cryptographic command was executed.

## Exact committed identity and one-path ownership

    G11BJKW fail-closed independent-check commit =
      151eda434e000e21ccf54986a54a8c925b02c478
    G11BJKW parent =
      8b7c250c646fe9ebee693bd5751ef28027ac30d3
    G11BJKW document Git blob =
      6f82d34dd1a526320fd8732aa62a9bc0f15fc0ca

    G11BJKX correction commit =
      cfd80ff329f5b4b7d41101b3dde9d6540ae89119
    G11BJKX parent =
      151eda434e000e21ccf54986a54a8c925b02c478
    G11BJKX document Git blob =
      d0eca33140ae5fb9edc04e11ab9d3938d35e00e8
    G11BJKX changed paths =
      exactly one added G11BJKX research document

G11BJKX is the direct one-path documentation child of G11BJKW. Parentage,
commit isolation, changed-path ownership, and document blob identity pass.
G11BJKX is not an anchor.

## Parent-close applicability and observation schema audit

parent_close_applicability_v1 is a complete five-field root. It binds one of
five branch tokens, an ordered subset of nine exact operation tokens, and a
0..9 count equal to array length. Duplicate, reorder, or count mismatch is
invalid.

parent_close_observation_v1 is a complete five-field root. It binds:

    observation_state = not_applicable | durably_observed
    ordered unique error strings
    error_count equal to array length

Each error operation must belong to the applicability set. For applicability
count zero, state is not_applicable and errors are empty. For positive count,
state is durably_observed and errors contain exactly the retained failures;
empty means every applicable close was durably classified as successful.
Unknown, partial, inferred, and missing observation are unencodable and stop.

This separation closes the previous same-empty-value schema contradiction. The
objects and cross-check are acyclic and caps 4,096/8,192 are coherent.

The exact branch operation table does not pass, as described below.

## Material finding 1: no-process and unsafe-process applicability omit live root fds

The global operation set includes:

    evidence_parent_fd
    repository_root_fd

Those fds exist before a safe claim can be created and remain parent-owned
through evidence/publication preparation. The early exit75 topology itself
requires a consumed safe claim and then creates/reuses neutral G11BL-B, F v3,
and quarantine v4 under the verified evidence/repository hierarchy.

A reachable no-process schedule is:

    repository/evidence parent fds are retained
    safe claim is durably consumed
    guardian exit75 is reaped before process evidence/fork setup
    no process path is admitted
    parent must close retained root/evidence fds and restore final fd set
    failure publication may proceed only if those closes are unambiguous

G11BJKX instead assigns no_process an exact empty applicability array and
not_applicable observation. It therefore makes evidence_parent_fd and
repository_root_fd close success/failure unrecordable and can claim “no close
applied” while the protocol still owns both fds.

unsafe_process has the same minimum problem. Unsafe process precedence prevents
opening/staging the unsafe path, but a safe claim and nofollow metadata
classification still use retained evidence/repository authority. At least the
two parent root fds must be closed or final-fd-set verification cannot pass.
Depending on the exact prepass point, stdout/gate fds may or may not also exist;
G11BJKX does not freeze that lifecycle boundary.

The error is not repaired by final-fd-set checking. A final set mismatch can
stop, but successful versus failed closes are part of the explicitly introduced
durable observation authority, and the applicability object currently asserts
the operations never applied.

A passing successor must:

- enumerate exact fd existence at entry to every branch;
- include evidence_parent_fd and repository_root_fd for no_process and
  unsafe_process whenever the safe-claim publication topology owns them;
- freeze whether stdout/gate/process fds have been created at each unsafe/early
  checkpoint;
- require positive applicability and durably_observed state for every owned
  close, with final-fd-set as an additional gate rather than a substitute.

Decision: fail.

## Runtime projection v4 audit

g11bm_inherited_runtime_projection_v4 is a complete 34-field replacement. It
retains every v3 claim/receipt/transport/process/gate/wait/capture/launcher/
count/selection/unsafe field and replaces the standalone parent_close_errors
array at the same semantic position with:

    parent_close_applicability
    parent_close_observation

Recovered values must byte-match process evidence. Structurally unused closes
use count-zero/not-applicable; applicable closes require durable observation.
There is no old empty-array sentinel elsewhere in the active runtime root.

The complete cap remains 196,608. Replacing one 4,096-byte array with
4,096-byte applicability plus 8,192-byte observation remains under the outer cap.
No runtime object contains its own commit or quarantine digest.

Root shape, order, descriptors, and cap pass directionally. Branch authority is
invalid for no_process/unsafe_process because it embeds the flawed applicability
table.

## Early quarantine v4 audit

g11bm_postclose_quarantine_v4 is a complete 26-field replacement. Only the
runtime projection identity changes from v3 to v4. It retains exact:

- schema/version/status/failure/protocol/attempt;
- G11BK, neutral G11BL-B, terminal F-v3 and wrapper/failure blobs;
- claim and procedure-v6 digest;
- early normal-absence selection v2;
- guardian failure v2 and bootstrap terminal v2;
- cleanup policy, publication precedence, false SIGN/RESULT, permanent no-G11BN;
- postclose limitations v2 and its exact digest.

Canonical wrapper/encoder, semantic payload hash outside the root, O_EXCL/fsync/
0400, exact F-v3 parent, one-path mode100644 publication, 1 MiB cap, clean
snapshots, and postcrash equality remain unchanged. No semantic self-reference
or future commit field was found.

Decision: pass directionally, blocked by the nested close-applicability error.

## Root original-name rebind audit

rebind_root_names has explicit PRE_FILE and POST_FILE phases. For each retained
root component, it:

- opens the original component name from the retained parent with
  O_PATH/O_DIRECTORY/O_NOFOLLOW/O_CLOEXEC;
- compares exact type/dev/inode/mode/uid/gid/mount identity;
- retains a complete forward-pass C-fd set;
- performs a reverse D pass and compares against both retained root and C fds;
- closes all check fds exactly once and requires retained roots unchanged.

A retained-fd-only fstat is expressly insufficient. Open/type/name/identity/
mount/close mismatch rejects. Original component buffers remain private and
public bytes retain only the approved canonical literal.

This closes the simple rename/rebind schedule found by G11BJKW: a replacement
left in place when the second name open occurs is detected.

## Complete mapped-file traversal and final order audit

For every module/DSO record, G11BJKX orders:

    root validation and PRE_FILE
    complete relative-token validation
    retained nofollow relative directory traversal
    nofollow final-file open and type/owner/mode/statx/size validation
    pre-read original-name equality
    bounded read/hash from retained final fd
    final retained-fd identity/length/hash checks
    post-read reverse/forward relative-name equality
    POST_FILE root-name equality with all mapped fds open
    record/digest freeze
    final file, mapped dirs, root dirs, and slash fd closes
    inherited final-fd-set check before procedure usability

Check fds are retained for each complete pass and closed deepest-to-root. Any
failure before freeze creates no public record. A close/final-fd-set failure
after freeze poisons the procedure before READY. No realpath, proc-fd text,
absolute reopen, symlink, retry, or alternate-root fallback exists.

The final file recheck, freeze/close order, and poisoning semantics pass
directionally.

## Material finding 2: sequential scans do not prove the claimed single linearization point

G11BJKX defines the “unique pathname-binding linearization point” as successful
POST_FILE completion. The checks are nevertheless sequential.

For a two-component root R1/R2, a namespace writer can schedule:

    C1 verifies name1 -> R1
    C2 verifies name2 under retained R1 -> R2
    D2 verifies name2 -> R2, then D2 closes
    name2 is rebound after D2
    D1 verifies name1 -> R1
    POST_FILE pass completes and record freezes

All stated fd identity checks pass. At POST_FILE completion, name2 no longer
binds R2. The C2 fd remaining open proves object identity, not current name
binding. A corresponding schedule exists between relative reverse/forward checks,
between the final relative check and POST_FILE, or immediately after an earlier
component's last check.

Root ownership and absence of group/other write reduce who may mutate but do not
state that privileged/root namespace mutation is outside the threat model.
Owner-write is explicitly allowed. No publication lock covers /usr or /lib
namespace entries. Consequently the correction must either:

- declare and preflight one exact trusted namespace-quiescence assumption covering
  all admitted root and relative names from PRE_FILE through freeze; or
- use a mechanism that provides an actual stable namespace snapshot/lock and
  specify its complete semantics.

Repeated openat scans alone cannot establish simultaneous atomic binding of
multiple mutable names. If the intended authority is retained-object identity
rather than “the public path resolves to this object at POST_FILE completion,”
the document must say so and weaken/remove the false linearization claim.

Decision: fail.

## Stdlib third-party relative-component audit

Relative tokens remain ASCII, nonempty, normalized, at most 192 bytes, with no
absolute prefix, empty, dot, or dot-dot component. Before open/record/digest,
each ASCII-lowercased component is compared by exact equality against thirteen
finite literals:

    site-packages
    site_packages
    dist-packages
    dist_packages
    vendor
    vendors
    .vendor
    .vendors
    vendor-packages
    vendor_packages
    third-party
    third_party
    thirdparty

For stdlib_source and stdlib_extension roots, a match at any depth stops without
opening the component or constructing module/DSO evidence. The rule also applies
to a DSO reference reached from a stdlib module. Root ownership cannot override
it. Other root kinds retain their existing grammar and precedence.

The set is finite, case-insensitive over ASCII by exact lowercasing, applies at
all depths, and runs before file access. The specific G11BJKW site/dist/vendor
component gap is closed.

Decision: pass.

## 114-literal active-zero catalog audit

The committed catalog contains exactly 114 quoted literal entries. A
documentation-only count found 114 unique values and no duplicates. Matching is
explicitly exact string equality at the named parser path, with no prefix,
suffix, range, wildcard, regex, inferred domain, or family expansion.

The catalog explicitly includes:

- quarantine v1-v3 and runtime projection v2/v3;
- old parent_close_errors runtime authority;
- guardian failure v1;
- all named old limitation, wrapper-limit and cleanup-result literals;
- wrapper v1-v3, their schemas/versions, wrapper failure/cleanup fields, and old
  variant values;
- failure v1/v2 schemas/versions;
- procedure v1-v5 roots/schemas/versions/domains/digest tokens and old fields;
- import v1-v3 roots/schemas/versions and old fields;
- bootstrap_stop_projection_v1, bootstrap_gate_state,
  active_child_terminal_state, and their failure-path forms.

bootstrap_gate_state is present. The earlier open-ended “every v1 domain” and
“domains naming it” phrases are gone. Active wrapper v4, F v3, runtime v4,
quarantine v4, guardian failure v2, bootstrap terminal v2, limitations v2,
procedure v6, import v4, mapping v1, R v1, failure/quarantine/R
cleanup_observation, and normal cleanup_success_token remain allowed by path
scoping.

Decision: pass at documentation level.

## Retained neutral base, revocation, procedure, and 26-by-21 audit

Neutral G11BL-B wrapper v4 remains a 19-field, 2 MiB, outcome-independent base.
G11BL-F v3 remains 24 fields, one path, 65,536-byte process projection and
131,072-byte document cap. Normal/early/child-reaped-absent reuse remains
byte-identical for the same retained evidence tuple. No committed base mutation
or second base is introduced.

G11BM-R retains current-symbolic-HEAD-only CREATE/REUSE/STOP authority, exact
lost-status reuse, other-ref/object/reflog nonauthority, double-HEAD stability,
one direct child/path, and 131,072-byte cap. No global object search is restored.

public_root_mapping_record_v1, import_policy_manifest_v4, and procedure v6 retain
their roots/order/domains and exact envelope arithmetic. The active procedure
digest remains guardian_procedure_v6_sha256 throughout READY/projection/claim/
process/G11BL/SIGN/postcrash.

ACK v4, READY/ARM/ACK, grant, mirror whitelist, RESULT four-field mapping,
G11BN 26-key order, and 21 signed frames remain unchanged. Runtime/quarantine
version substitutions add no normal G11BN key or signed frame.

Decision: pass directionally.

## Requested-point decisions

    G11BJKX commit/parent/blob/one-path = pass
    parent_close_applicability root/order/count = pass
    parent_close_observation root/state/error rules = pass
    count0/not-applicable vs positive/durably-observed = pass in schema
    no_process applicable operation array = fail
    unsafe_process applicable operation array = fail
    fork_failed_no_child seven-operation array = pass directionally
    successful_fork nine-operation array = pass
    recovered_safe_process mapping = pass directionally
    runtime projection v4 34-field root/cap = pass directionally
    runtime v4 close authority branch totality = fail
    quarantine v4 26-field root = pass directionally
    quarantine v4 semantic/limitations/no-G11BN = pass
    PRE_FILE original-name openat identity = pass directionally
    POST_FILE original-name openat identity = pass directionally
    simple persistent rename/rebind mutant = rejected
    simultaneous pathname linearization claim = fail/unproven
    relative final file open/type/owner/mode/statx/hash = pass
    post-read final retained-fd recheck = pass
    record freeze then close/final-fd-set poisoning = pass
    mapped traversal versus close order = pass
    thirteen stdlib third-party components = pass
    rejection before open/record/digest = pass
    zero catalog literal count = pass/exact 114
    zero catalog unique count = pass/exact 114
    zero catalog wildcard/range/prefix expansion = pass/absent
    bootstrap_gate_state catalog entry = pass/present
    active cleanup path scoping = pass directionally
    neutral wrapper v4/F v3 = pass/no regression found
    G11BM-R symbolic-HEAD/lost/other-ref authority = pass/no regression found
    procedure v6/import v4/mapping v1 = pass/no regression found
    normal RESULT/26-key/21-frame = pass/no regression found
    G11BJKX independent decision = fail closed
    G11BJKZ authorization = false
    G11BJKAA implementation authority = false

## Required correction set and next gate

A passing successor must at minimum:

1. Correct no_process and unsafe_process applicability from the actual fd
   lifecycle. At least evidence_parent_fd and repository_root_fd must be owned,
   closed, durably observed, and cross-checked whenever safe-claim/failure
   publication retains them. Freeze any stdout/gate/process fd differences by
   exact checkpoint.
2. Replace or qualify the unsupported simultaneous pathname linearization claim.
   Either freeze an exact trusted namespace-quiescence assumption from PRE_FILE
   through record freeze, or specify an actual namespace snapshot/lock mechanism.
   If authority is retained-object identity rather than current-name identity,
   define that explicitly and adjust public path claims.
3. Retain runtime-v4/quarantine-v4 roots, mapped-file final identity and close
   order, thirteen-component rejection, all 114 exact zero literals, neutral
   wrapper/F/R authority, procedure v6, and unchanged normal 26/21.

These are pre-content documentation corrections. G11BJKY does not choose or
implement a repair.

Next gate:

    authorized after a G11BJKY documentation commit =
      new standalone pre-content correction only
    G11BJKZ correction anchor = unauthorized
    G11BJKAA bootstrap implementation = unauthorized
    G11BJKAB implementation check = unauthorized
    G11BJKAC implementation anchor = unauthorized
    G11BJKAD source/test freeze = unauthorized
    G11BJKAE freeze check = unauthorized
    G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
    old G11 success and G12 = unauthorized

No implementation may omit owned root/evidence fd closes or infer an atomic
pathname snapshot from sequential name scans.

## Privacy, accounting, observability, and rollback

This record contains only committed documentation identities, public
schema/path/operation tokens, abstract fd/Git/path findings, caps, and
content-free counters. It contains no eligible content/metadata/actual size,
project source/test content, fixture, artifact/fixed-input value,
standard-library/DSO/proc bytes, raw literal/maps/dev/inode/PID/wait status/
private path, private key, raw packet/output, prompt, URL, secret, search
evidence, model output, chat, or private identifier.

The zero-catalog count used only quoted committed documentation literals. No
runtime path, file identity, rejected token, or actual filesystem state was
observed.

Observed G11BJKY operations:

    necessary committed research documents consulted = 4
    Git documentation identity/read commands before final checks = 11
    eligible frozen metadata/content/actual-size queries = 0 / 0 / 0
    project source/test reads = 0 / 0
    fixture/artifact/fixed-input reads = 0 / 0 / 0
    standard-library/DSO/proc reads = 0 / 0 / 0
    executable/OpenSSL identity or execution = 0 / 0
    owner/launcher/bootstrap/publisher/guardian execution = 0 / 0 / 0 / 0 / 0
    statx/openat/runtime/Git-publication = 0 / 0 / 0 / 0
    socket/pidfd/posix_spawn = 0 / 0 / 0
    pytest/compile/coverage = 0 / 0 / 0
    network/model/QQ = 0 / 0 / 0
    source/test modifications = 0 / 0
    new research documents = 1
    stage/commit operations = 0 / 0

Pre-existing unrelated worktree state was not opened, modified, staged, or
included. While uncommitted, rollback is deletion of this one G11BJKY document.
Committed G11BJKX remains failed correction evidence.

## Known limitations

This was a documentation-level Git/schema/fd/path check. It did not execute
Linux statx/openat, Git publication, CPython, OpenSSL, or runtime behavior and
did not inspect implementation/source/tests/eligible data. Findings arise from
the documented fd lifecycle and the claimed pathname linearization semantics;
they do not depend on runtime experimentation.

If a later correction closes these findings, only a new independent check may
authorize G11BJKZ. Passage is not claimed here.

# Phase-17G11BJKAA V4 development frozen-test provenance close-base/inotify-quiescence independent check

## Independent-check decision

Committed G11BJKZ fails this independent pre-anchor check.

G11BJKZ closes the G11BJKY base-close omission directionally:

- every safe-claim branch now owns evidence_parent_fd and repository_root_fd;
- six exact branch arrays cover unsafe, existing, fork-failed, successful, and
  recovered process states;
- close observation v2 contains one explicit outcome for every applicable close;
- runtime projection v5 and quarantine v5 bind the new close roots;
- the active-zero catalog contains 126 unique exact literals;
- neutral wrapper v4, F v3, symbolic-HEAD R, procedure v6, and normal 26/21 remain.

The inotify design also closes simple persistent rename/rebind schedules:
watches are installed before PRE_FILE, an empty initial drain starts a historical
interval, all root/relative checks and candidate construction occur inside it,
and a final drain, watch teardown, fd close, and final-fd-set gate precede
procedure authority.

Four material gaps remain:

1. PRE relative final-name “equality” occurs before the retained final file is
   opened and no prior final-file identity is defined, so the comparison has no
   exact right-hand authority;
2. the event mask omits IN_MODIFY and IN_CLOSE_WRITE, while the final-file
   protocol performs no second complete rehash; same-name in-place writes can
   change bytes during hashing without a watched event;
3. OVERLAYFS is admitted solely by fstatfs magic even though modifications made
   directly through another upper/lower backing mount need not be reported to a
   watch on the overlay path;
4. private mount namespace and “no untracked process” are predicates without an
   exact race-free creation, membership, capability-drop, and revalidation
   algorithm.

These are watch-domain and mapped-file authority gaps. G11BJKAB is not
authorized and implementation remains false.

    G11BJKZ independent decision = fail closed
    G11BJKAB correction-anchor authorization = false
    G11BJKAC bootstrap implementation authority = false
    G11BK/G11BL/G11BM/G11BN runtime authority = false
    eligible fixed metadata/content authority = false

Committed G11BJKZ remains failed correction evidence. A new standalone
pre-content correction and later independent check are required.

## Goal, hypothesis, baseline, variables, and scope

Goal:

    independently determine whether committed G11BJKZ gives six branch-total
    close arrays with per-operation observation, complete runtime-v5/quarantine-v5
    authority, one race-free inotify-observed namespace interval covering every
    mapped path/file operation, a complete 126-literal zero catalog, and no
    neutral/R/procedure/26-by-21 regression

Hypothesis:

    G11BJKZ may authorize only G11BJKAB if every owned close has an exact outcome,
    watch setup precedes all authoritative name/file observations, the event mask
    covers every mutation capable of invalidating candidate bytes, every supported
    filesystem propagates those events, mount isolation is reconstructible, and
    teardown leaves no unobserved authority gap

Baseline is committed G11BJKY and its required correction set. Variables checked
are close applicability v2, close outcome/observation v2, runtime v5, quarantine
v5, watch setup/domain/mask/parser/caps/drains, PRE/POST/final mapped checks,
teardown/close, mount/filesystem fail-closed rules, catalog count126, neutral
base/F/R, procedure v6, and normal 26/21.

Scope was documentation-only. It read only committed G11BJKZ, committed
G11BJKY/G11BJKX identities and catalog text, and Git documentation identities.
It did not read project source/test, eligible content or actual size, fixtures,
artifacts, fixed inputs, standard-library/DSO/proc content, executables, OpenSSL
identities, network, model, QQ, or runtime data. No inotify/statx/openat/fstatfs,
mount namespace, capability, owner, launcher, bootstrap, publisher, guardian,
socket, pidfd, posix-spawn, Git publication, pytest, compile, coverage, or
cryptographic command was executed.

## Exact committed identity and one-path ownership

    G11BJKY fail-closed independent-check commit =
      aa61019d58ef6c7547d070a6598bf502338fc982
    G11BJKY parent =
      cfd80ff329f5b4b7d41101b3dde9d6540ae89119
    G11BJKY document Git blob =
      f259fafb39aba92062bafbcd42b771a55631f56e

    G11BJKZ correction commit =
      cddb82f6c0b58b5665584101420c77dd02c6defe
    G11BJKZ parent =
      aa61019d58ef6c7547d070a6598bf502338fc982
    G11BJKZ document Git blob =
      5bb8eb6c19108a1a2e99fdf42d47ed24abc60664
    G11BJKZ changed paths =
      exactly one added G11BJKZ research document

G11BJKZ is the direct one-path documentation child of G11BJKY. Parentage,
commit isolation, changed-path ownership, and document blob identity pass.
G11BJKZ is not an anchor.

## Always-base close applicability audit

parent_close_applicability_v2 is a complete five-field root with six exact
branches and applicability count 2..9. Every branch ends with the base suffix:

    evidence_parent_fd
    repository_root_fd

The exact arrays are:

| branch | additional operations before base suffix | count |
| --- | --- | ---: |
| no_process | none | 2 |
| unsafe_process | none | 2 |
| safe_existing_process | process_evidence_fd | 3 |
| fork_failed_no_child | stdout_write_fd, gate_read_fd, gate_write_fd, stdout_read_fd, process_evidence_fd | 7 |
| successful_fork | stdout_write_fd, gate_read_fd, gate_write_fd, selector_unregister_stdout, selector_close, stdout_read_fd, process_evidence_fd | 9 |
| recovered_safe_process | process_evidence_fd | 3 |

Unsafe process is classified before process/stdout/gate creation. Safe-existing
and recovered branches open one process fd for bounded read/close. Fork failure
owns prefork pipe/process fds without selector registration. Successful fork owns
all nine. Arrays follow the global operation order; other subset/order/count is
invalid.

This corrects the prior no_process/unsafe_process omission. The branch arrays are
total at documentation level.

Decision: pass directionally.

## Per-operation close observation audit

parent_close_outcome_record_v1 binds one exact operation and one of:

    succeeded
    ebadf
    eintr_ambiguous
    oserror
    unknown_error

parent_close_observation_v2 is a complete seven-field root. Outcomes occur once
for every applicability token, in identical order. observed_count equals
applicable_count. Errors are the exact ordered projection of every nonsucceeded
outcome as operation:outcome, and error_count equals its length.

There is no zero-applicability/not-applicable branch, missing outcome, implicit
success, extra error, or partial observation. Final-fd-set equality remains an
independent mandatory gate. Record/object caps 256/12,288 are coherent.

Decision: pass.

## Runtime projection v5 and quarantine v5 audit

g11bm_inherited_runtime_projection_v5 is a complete 34-field root. It retains all
claim/receipt/transport/process/unsafe/gate/wait/capture/launcher/count/selection
fields and replaces the v4 close objects with applicability v2 and observation
v2 at the same semantic positions. Outer cap remains 196,608 and every early
quarantine branch has applicability count 2..9.

g11bm_postclose_quarantine_v5 is a complete 26-field root. It binds neutral
wrapper v4, F v3, runtime v5, early selection v2, guardian failure v2, bootstrap
terminal v2, cleanup policy, postclose limitations v2/digest, false SIGN/RESULT,
and permanent no-G11BN. Parent/path/mode/blob/one-path publication, 1 MiB cap,
semantic hash outside the root, and postcrash equality remain unchanged.

No close/watch object contains its own commit or quarantine digest. Runtime
nested cap accounting remains below 196,608. No schema/digest cycle was found.

Decision: pass directionally.

## Watch domain and setup-before-PRE audit

One private watch interval is created per module/DSO record. Before watch setup,
the operator validates the relative token and opens/retains root directories and
relative parent directories, but not the final file.

The watched set contains every unique retained directory that parents one
controlled original name:

- every root-component parent;
- the mapped root for the first relative component;
- every retained relative directory for its next component/final filename.

Parents deduplicate by exact live identity. Watch records bind positive unique wd,
parent role/identity digest, sorted controlled names, exact requested mask, and
IN_ONLYDIR. Counts/caps are explicit: 1..128 watches, 1..256 names, names 1..255,
mapping 65,536, record 32,768, contract 131,072.

The inotify fd is created with IN_NONBLOCK|IN_CLOEXEC. Watches are added through
/proc/self/fd/<parent-fd> in ascending mapping order. The interval does not start
until all watches exist and the initial nonblocking read reports EAGAIN with no
queued event. Events during partial watch installation on already watched
parents are therefore rejected by initial drain; changes before a parent is
watched are nonauthoritative and PRE checks current state.

Setup ordering closes the simple add-watch/PRE race directionally.

## Material finding 1: PRE final-name equality has no defined baseline

G11BJKZ states explicitly that before watch setup it retains every root and
relative parent directory “but not the final file.”

Its interval order then requires:

    step 5: PRE relative-parent/final-name reopen/equality
    step 6: open retained final file

At step5 there is no retained final-file fd and no frozen final-file identity
tuple defined by this correction. The inherited G11BJKX equality pass compared a
name-reopened check fd against an already retained final fd; that right-hand
identity does not yet exist in the reordered protocol.

Possible implementations differ materially:

- retain the step5 check fd until step6 and treat it as the final fd;
- retain only its identity tuple and compare a separately opened step6 fd;
- perform a metadata-only lookup before setup;
- omit final-name equality at step5 and rely on the watch plus step6.

None is authorized. The first changes fd ownership/order, the second needs exact
tuple lifetime/close rules, the third creates a pre-watch observation, and the
fourth contradicts the exact step list.

A passing successor must define the PRE final-name baseline, exact fd/tuple
retention, comparison, and close order. A watch catches changes after setup but
does not supply an identity against which “equality” is evaluated.

Decision: fail.

## Event mask, parser, caps, overflow, and ignored audit

The requested directory mask is:

    IN_CREATE
    IN_DELETE
    IN_MOVED_FROM
    IN_MOVED_TO
    IN_ATTRIB
    IN_DELETE_SELF
    IN_MOVE_SELF
    IN_UNMOUNT

IN_ONLYDIR is an add-watch constraint. IN_Q_OVERFLOW and IN_IGNORED are explicit
failure even though auxiliary. Every parsed event fails regardless of controlled
name, so unrelated activity cannot be filtered into success.

The parser uses complete native inotify_event headers, bounded len/name/padding,
known wd, 65,536-byte chunks, 1 MiB aggregate drain, 4,096 events, 256-byte name
length, and one 30-second monotonic deadline from inotify-fd creation. EINTR
continues; EAGAIN terminates a drain. Zero/short/malformed/overflowing alignment,
unknown wd, cap/deadline breach, other error, and fd alias fail.

Initial drain requires immediate empty EAGAIN. Final drain repeatedly reads to
EAGAIN under caps/deadline. Queue overflow and premature ignored cannot be
mistaken for quiescence. Parser/cap/overflow/ignored direction passes.

## Material finding 2: final-file content mutation is outside the watch mask

The interval constructs a public file length/SHA from the retained final fd.
However, the requested mask excludes both IN_MODIFY and IN_CLOSE_WRITE.

An allowed same-name schedule is:

    final file remains the same inode and directory entry
    another writer modifies bytes in place while the bounded hash read runs
    file length remains unchanged
    writer completes without create/delete/move/attribute operation

The watched parent need not emit any requested event for an ordinary content
write. Root/relative name checks all pass because the pathname and inode are
unchanged.

G11BJKZ step7 says to re-fstat/statx the retained final file and require final
identity/length/hash identity, but it does not require a second complete read and
SHA comparison. The named identity tuple is type/dev/inode/mode/uid/gid/mount-id;
same-length content changes are not represented. A SHA just computed from a
racing stream is not a pre/post equality check.

If content stability is intentionally inherited outside namespace quiescence,
the successor must restate the exact pre/post stat time/version fields or full
second-hash rule that closes this schedule. Otherwise the watch mask must include
the exact file-content events needed, while acknowledging filesystem/mmap event
semantics. Current mask proves at most selected namespace quiescence, not stable
mapped-file bytes.

Decision: fail.

## Interval, final drain, teardown, and close audit

The declared order includes PRE_FILE, relative checks, retained final open/read/
hash, final identities, post-read relative reverse/forward checks, POST_FILE,
candidate construction, repeated final drain to EAGAIN, zero-event requirement,
descending watch removal, immediate inotify close, mapped/root close, and final
fd-set equality.

The historical watched interval begins after empty initial drain and ends at the
final EAGAIN. An event after final EAGAIN is outside the historical claim; watch
teardown/fd close is a later usability gate. Candidate bytes become procedure
authority only after successful teardown and final fd set. Every later
privileged recapture must create a fresh interval.

Expected rm_watch-generated IN_IGNORED is deliberately not read: all watches are
removed, the inotify fd is closed immediately, and any remove/close ambiguity
poisons authority. Premature IN_IGNORED encountered by either drain fails.

Within the declared historical-boundary semantics, final drain, teardown, and
close order pass directionally. They do not cure the missing PRE baseline or
content-event domain.

## Material finding 3: OVERLAYFS magic does not guarantee watched-event completeness

The supported fstatfs list includes OVERLAYFS_SUPER_MAGIC.

A private mount namespace prevents untracked mount operations inside that
namespace once CAP_SYS_ADMIN is dropped. It does not prevent another process in
another namespace from accessing and modifying the same overlay upper or lower
backing filesystem through a different mount/path.

Inotify watches attached to the overlay directory are not a general proof that
direct backing-layer modifications are reported through the overlay watch.
A backing entry may change while:

- the overlay parent watch queues no corresponding child event;
- retained overlay fds and mount-id remain valid;
- statfs magic remains OVERLAYFS;
- final drain reaches EAGAIN.

The correction supplies no overlay upper/lower discovery, watches, event
correlation, or rule that all writers must use the watched overlay mount.
fstatfs magic alone is not an event-delivery proof.

A passing successor must remove overlayfs from the supported set or define and
justify a complete backing-layer observation contract. Unsupported semantics
must stop as the document already requires.

Decision: fail.

## Material finding 4: mount-namespace membership and capability proof is not executable

The correction requires:

- an exact private mount namespace created before tracked children;
- recursive-private propagation;
- no untracked process in that namespace;
- CAP_SYS_ADMIN absent from effective, permitted, inheritable, ambient, and
  bounding sets for every tracked process before watch setup;
- namespace identity unchanged through teardown.

These are appropriate fail-closed goals, but no exact authority mechanism is
defined for:

- creating the namespace and making propagation private before child creation;
- enumerating the complete tracked process set;
- proving no untracked process joined between enumeration and teardown;
- binding each process to the namespace identity without raw/public leakage;
- proving all five capability sets and preventing later setns/fork/clone;
- rechecking membership/capabilities at final drain and teardown.

Different implementations can use proc enumeration, pidfds, cgroups, pid
namespaces, launcher attestations, or inherited process tables with different
race and trust boundaries. The phrase “no untracked process” is not itself a
reconstructible predicate.

A successor must freeze one exact setup and membership/capability attestation
protocol, its bounded reads/APIs, ordering, race closure, private lifetime, and
failure precedence. Alternatively it must narrow the claim to a pre-existing
trusted namespace contract identified by exact committed/live authority.

Decision: fail.

## Namespace interval and sequential-name race audit

If all watched filesystem operations generate the requested events, an empty
initial drain plus zero-event final drain closes the earlier sequential
forward/reverse scan gap for namespace names. A rebind after one component's last
name check but before final EAGAIN queues an event and prevents authority.
Candidate construction occurs before final drain and does not become authoritative
until teardown/fd-set success.

Thus G11BJKZ no longer relies solely on a fictitious simultaneous scan
linearization. The interval is historical, not a claim that names stay unchanged
after final EAGAIN. This design passes directionally subject to complete event
coverage and mount assumptions, which fail above.

## Catalog 126 audit

G11BJKZ retains the committed 114 G11BJKX literals and appends twelve exact unique
strings covering applicability v1, observation v1, count-zero/not-applicable,
runtime projection v4, and quarantine v4.

A documentation-only comparison found:

    prior unique literals = 114
    appended unique literals = 12
    overlap = 0
    active catalog unique total = 126

Matching remains exact path-scoped string equality with no range, wildcard,
prefix, suffix, regex, inferred domain, or family expansion. Active close v2,
runtime v5, quarantine v5, live-only watch roots, wrapper v4, F v3, R v1,
guardian/bootstrap/limitations v2, procedure v6, import v4, and normal cleanup
authority remain allowed.

Decision: pass.

## Retained neutral base, revocation, procedure, and 26-by-21 audit

Neutral G11BL-B wrapper v4 remains 19 fields, outcome-independent, byte-identical
for the same retained evidence tuple, and capped at 2 MiB. F v3 remains 24
fields, one path, process cap65,536 and document cap131,072. No base rewrite,
second base, or failure-schema regression is introduced.

G11BM-R retains current-symbolic-HEAD-only CREATE/REUSE/STOP, exact lost-status
reuse, other-ref/object/reflog nonauthority, stable double-HEAD, one direct child,
and cap131,072. No global object search returns.

mapping v1, import v4, and procedure v6 retain their complete roots/order/domains
and exact envelope arithmetic. Watch roots are private live gates with zero
procedure/claim/wrapper/G11BM/R/G11BN/Git occurrence.

ACK v4, READY/ARM/ACK, grant, mirror whitelist, RESULT four-field mapping,
G11BN 26-key order, and 21 signed frames remain unchanged. Runtime/quarantine
version changes add no normal key or frame.

Decision: pass directionally.

## Requested-point decisions

    G11BJKZ commit/parent/blob/one-path = pass
    applicability v2 six exact branch arrays = pass
    always-base close suffix in all branches = pass
    per-operation close outcome/observation v2 = pass
    independent final-fd-set gate = pass
    runtime projection v5 34-field root/cap = pass
    quarantine v5 26-field root/cap/semantics = pass directionally
    watch setup before PRE_FILE = pass
    watch-domain dedup/wd/name/count caps = pass directionally
    proc-fd add-watch and IN_ONLYDIR = pass directionally
    requested namespace event mask = fail/incomplete for mapped file authority
    inotify parser/chunk/aggregate/event/name caps = pass directionally
    IN_Q_OVERFLOW and premature IN_IGNORED = pass/fail closed
    initial drain empty requirement = pass
    PRE final-name equality authority = fail/missing baseline
    mapped retained-file open/read/hash = pass directionally
    post-read identity/name/root checks = pass directionally
    second full content-stability proof = fail/absent
    final drain to EAGAIN = pass directionally
    watch removal/generated ignored nonread/inotify close = pass directionally
    mapped/root close and final fd set = pass
    historical interval boundary after final EAGAIN = pass directionally
    sequential-name race under complete event delivery = pass directionally
    EXT4/XFS/BTRFS/TMPFS/SQUASHFS/EROFS admission = pass directionally
    OVERLAYFS event-completeness authority = fail
    private mount namespace goal = pass directionally
    no-untracked-process/capability proof algorithm = fail/absent
    stdlib thirteen-component rejection retained = pass
    zero catalog count = pass/exact 126 unique
    zero catalog wildcard/family logic = pass/absent
    neutral wrapper v4/F v3 = pass/no regression found
    symbolic-HEAD R = pass/no regression found
    mapping/import v4/procedure v6 = pass/no regression found
    normal RESULT/26-key/21-frame = pass/no regression found
    G11BJKZ independent decision = fail closed
    G11BJKAB authorization = false
    G11BJKAC implementation authority = false

## Required correction set and next gate

A passing successor must at minimum:

1. Define PRE final-name identity before equality: exact fd/tuple creation,
   retention, comparison to the retained read fd, and close/noalias order.
2. Close final-file content races. Add an exact event/rehash/stat-version contract
   sufficient for in-place writes and state which filesystem/mmap semantics are
   trusted or unsupported.
3. Remove OVERLAYFS from the supported set or define complete upper/lower backing
   observation and writer-routing authority.
4. Freeze one exact private-mount-namespace setup, tracked-process membership,
   capability-drop, no-join/no-fork revalidation, API/read/cap/deadline, and
   teardown protocol.
5. Retain six close branches, per-operation outcomes, runtime-v5/quarantine-v5,
   parser/caps/overflow/ignored handling, historical interval/teardown, thirteen
   component rejection, catalog126, neutral/F/R, procedure v6, and normal 26/21.

These are pre-content documentation requirements. G11BJKAA does not select or
implement a repair.

Next gate:

    authorized after a G11BJKAA documentation commit =
      new standalone pre-content correction only
    G11BJKAB correction anchor = unauthorized
    G11BJKAC bootstrap implementation = unauthorized
    G11BJKAD implementation check = unauthorized
    G11BJKAE implementation anchor = unauthorized
    G11BJKAF source/test freeze = unauthorized
    G11BJKAG freeze check = unauthorized
    G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
    old G11 success and G12 = unauthorized

No implementation may invent a PRE final-file baseline, treat namespace events as
file-content stability, assume overlay backing changes are watched, or choose a
mount-membership proof.

## Privacy, accounting, observability, and rollback

This record contains only committed documentation identities, public
schema/operation/path tokens, abstract inotify/fd/filesystem findings, caps, and
content-free counters. It contains no eligible content/metadata/actual size,
project source/test content, fixture, artifact/fixed-input value,
standard-library/DSO/proc bytes, raw inotify event/wd/cookie/name, raw
uid/gid/dev/inode/mount/capability state, private path, private key, packet/output,
prompt, URL, secret, search evidence, model output, chat, or private identifier.

The catalog count used only committed quoted documentation literals. No runtime
watch, filesystem, mount, process, or path state was observed.

Observed G11BJKAA operations:

    necessary committed research documents consulted = 3
    Git documentation identity/read commands before final checks = 7
    eligible frozen metadata/content/actual-size queries = 0 / 0 / 0
    project source/test reads = 0 / 0
    fixture/artifact/fixed-input reads = 0 / 0 / 0
    standard-library/DSO/proc reads = 0 / 0 / 0
    executable/OpenSSL identity or execution = 0 / 0
    owner/launcher/bootstrap/publisher/guardian execution = 0 / 0 / 0 / 0 / 0
    inotify/statx/openat/fstatfs/runtime/Git-publication = 0 / 0 / 0 / 0 / 0 / 0
    mount-namespace/capability operations = 0 / 0
    socket/pidfd/posix_spawn = 0 / 0 / 0
    pytest/compile/coverage = 0 / 0 / 0
    network/model/QQ = 0 / 0 / 0
    source/test modifications = 0 / 0
    new research documents = 1
    stage/commit operations = 0 / 0

Pre-existing unrelated worktree state was not opened, modified, staged, or
included. While uncommitted, rollback is deletion of this one G11BJKAA document.
Committed G11BJKZ remains failed correction evidence.

## Known limitations

This was a documentation-level inotify/filesystem/schema check. It did not
execute Linux inotify/statx/openat/fstatfs/mount/capability behavior, Git
publication, CPython, OpenSSL, or runtime work and did not inspect
implementation/source/tests/eligible data. Findings arise from the documented
fd identity ordering, event mask, supported filesystem set, and mount-process
authority; they do not depend on runtime experimentation.

If a later correction closes these findings, only a new independent check may
authorize G11BJKAB. Passage is not claimed here.

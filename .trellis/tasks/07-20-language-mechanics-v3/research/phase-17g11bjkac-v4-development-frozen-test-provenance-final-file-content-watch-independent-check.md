# Phase-17G11BJKAC V4 development frozen-test provenance final-file content-watch independent check

## Independent-check decision

Committed G11BJKAB fails this independent pre-anchor check.

G11BJKAB closes the concrete G11BJKAA file-watch findings directionally:

- the retained final file is opened before watch setup and supplies the exact
  final-name equality baseline;
- parent-directory and mapped-file watches are separate roles;
- parent and file masks include IN_MODIFY and IN_CLOSE_WRITE;
- two complete offset-zero bounded reads, hashes, lengths, and identity-v2
  snapshots must match;
- the corrected interval includes baseline, every name check, both hashes, final
  drain, teardown, closes, and final-fd-set poisoning;
- overlay, FUSE, network, stacked, userspace, pseudo, dax, and unknown filesystem
  semantics are rejected;
- private mount namespace, process-membership, and CAP_SYS_ADMIN claims are
  removed rather than inferred;
- runtime v6, quarantine v6, and a 142-literal zero catalog supersede old
  authority without changing close v2, neutral base, R, procedure v6, or 26/21.

Three material gaps remain:

1. after private mount-namespace authority is removed, before/after mount equality
   plus file/directory inotify watches do not detect a mount-over/move/change-and-
   restore ABA schedule; IN_UNMOUNT does not cover every mount-tree mutation;
2. mount_options_sha256 and superblock_identity_sha256 have no exact canonical
   preimage/domain/field order/cap, so mount equality still requires implementation
   to invent authority;
3. “unsupported” direct-device/shared-mmap/backing-layer mutation is not connected
   to an exact preflight predicate. A supported filesystem magic/options tuple can
   still coexist with an unobservable writer, so the declared stop is not
   selectable from the documented state.

These are mount/event-model authority gaps. G11BJKAD is not authorized and
implementation remains false.

    G11BJKAB independent decision = fail closed
    G11BJKAD correction-anchor authorization = false
    G11BJKAE bootstrap implementation authority = false
    G11BK/G11BL/G11BM/G11BN runtime authority = false
    eligible fixed metadata/content authority = false

Committed G11BJKAB remains failed correction evidence. A new standalone
pre-content correction and later independent check are required.

## Goal, hypothesis, baseline, variables, and scope

Goal:

    independently determine whether committed G11BJKAB gives one exact retained
    final-file baseline, parent-plus-file watch authority, two complete equal
    hashes, total drain/teardown semantics, a closed local-filesystem and mount
    boundary without private-namespace inference, complete runtime-v6/quarantine-
    v6/catalog142 authority, and no close/neutral/R/procedure/26-by-21 regression

Hypothesis:

    G11BJKAB may authorize only G11BJKAD if final-name and content identity are
    bound before PRE, every relevant mutation is either observed or selected as
    unsupported by an exact predicate, mount equality cannot be bypassed by ABA,
    all private mount digests are reproducible, and retained protocol surfaces
    remain unchanged

Baseline is committed G11BJKAA and its required correction set. Variables checked
are retained final baseline/open/name binding, parent/file watch roles and masks,
full double rehash, event parser/drains/teardown, filesystem allowlist and explicit
rejections, mount stability without private namespace assumptions, runtime v6,
quarantine v6, catalog142, close v2, neutral wrapper/F, symbolic-HEAD R,
procedure v6, and normal 26/21.

Scope was documentation-only. It read only committed G11BJKAB, committed
G11BJKAA/G11BJKZ/G11BJKX catalog identities/text, and Git documentation
identities. It did not read project source/test, eligible content or actual size,
fixtures, artifacts, fixed inputs, standard-library/DSO/proc content,
executables, OpenSSL identities, network, model, QQ, or runtime data. No
inotify/statx/openat/statmount/fstatfs, mount, mmap, capability, owner, launcher,
bootstrap, publisher, guardian, socket, pidfd, posix-spawn, Git publication,
pytest, compile, coverage, or cryptographic command was executed.

## Exact committed identity and one-path ownership

    G11BJKAA fail-closed independent-check commit =
      8c69948c4636bee226e510ab6a28d9a3f5219003
    G11BJKAA parent =
      cddb82f6c0b58b5665584101420c77dd02c6defe
    G11BJKAA document Git blob =
      a5321ccdef6011e7e41e23ccf34703952f83ce80

    G11BJKAB correction commit =
      062827f999c0e7df0218e1e3c1bc57414adb3963
    G11BJKAB parent =
      8c69948c4636bee226e510ab6a28d9a3f5219003
    G11BJKAB document Git blob =
      69b899dc7861380976b8d88094e0f9f6c5de386c
    G11BJKAB changed paths =
      exactly one added G11BJKAB research document

G11BJKAB is the direct one-path documentation child of G11BJKAA. Parentage,
commit isolation, changed-path ownership, and document blob identity pass.
G11BJKAB is not an anchor.

## Retained final-file identity and baseline audit

mapped_file_identity_v2 is a complete 15-field private tuple. It includes:

- regular type, device major/minor, inode and mode;
- exact uid0/gid0 and mount id;
- bounded size;
- mtime and ctime seconds/nanoseconds;
- statx attributes and attributes mask.

Every snapshot requires the complete inherited statx mask. Equality is
field-for-field, not a digest substitute. Missing identity/time/ownership/mount
fields stop. The 4,096-byte cap is coherent.

Exactly one final fd is opened from the retained relative parent by the original
component bytes with O_RDONLY|O_NOFOLLOW|O_CLOEXEC. It must be regular,
root-owned, not group/other writable, and under the inherited size cap. The same
fd owns both complete reads and is never replaced by a name-check fd.

mapped_file_content_observation_v1 is a complete 16-field private root. It binds
baseline identity/hash/read length, final-name reopen identity, post-name
identity, recheck hash/length, exact equality booleans, file watch index, and
private-only status. The 32,768-byte cap is coherent.

Baseline order is exact:

    initial drain is empty
    snapshot retained final identity
    seek zero and read/hash through exact EOF
    require read length equals baseline size
    snapshot identity again and require exact equality
    reopen original final name with O_PATH|O_NOFOLLOW
    compare exact identity to retained final fd
    retain check fd through that name pass and close it once

The prior PRE equality-without-baseline defect is closed. The retained final fd
exists before watch setup, and final-name equality occurs only after baseline
identity/hash are established.

Decision: pass.

## Parent and mapped-file watch-domain audit

namespace_watch_record_v2 is a complete seven-field private root. It distinguishes
parent_directory and mapped_file roles.

Parent watches bind sorted controlled names and request:

    IN_CREATE
    IN_DELETE
    IN_MOVED_FROM
    IN_MOVED_TO
    IN_ATTRIB
    IN_MODIFY
    IN_CLOSE_WRITE
    IN_DELETE_SELF
    IN_MOVE_SELF
    IN_UNMOUNT
    plus IN_ONLYDIR

The exact mapped-file watch has an empty child-name array and requests:

    IN_ATTRIB
    IN_MODIFY
    IN_CLOSE_WRITE
    IN_DELETE_SELF
    IN_MOVE_SELF
    IN_UNMOUNT
    with no IN_ONLYDIR constraint

There are 1..128 parent watches and exactly one file watch, total 2..129. Parent
names total 1..256 and each is 1..255 bytes. Watch descriptors are positive,
unique, role-safe, and private. Parent/file descriptor alias is forbidden.

Watches are added through retained /proc/self/fd targets: parent watches first in
ascending index, file watch last. Initial drain occurs only after every watch
exists. Any add-watch alias/replacement/role/mask/cap mismatch stops.

Decision: pass directionally.

## Double complete hash and final identity audit

After every relative/final/root POST name pass, the retained final fd is sought
to zero and read completely a second time under the same chunk, size, EOF, and
deadline caps. Final identity-v2, read length, and SHA must equal baseline
exactly.

The second read is not a sample or stat-only check. Same-inode same-length writes
that alter either read produce an event, an identity/time difference, a hash
difference, or more than one. Final-name rebind is independently checked against
the retained fd. Seek, short/extra read, EOF, size, identity, timestamp,
attribute, hash, and fd-substitution mismatches stop.

Candidate bytes are constructed only after both reads and all name/identity
checks. They remain nonauthoritative until final drain, mount recheck, watch
teardown, fd closes, and final-fd-set equality pass.

Decision: pass directionally under the supported event/mount model.

## Event parser, drain, and teardown audit

namespace_quiescence_contract_v2 is a complete 19-field private root. It binds
watch records/counts, one content observation, mount startup binding, parser caps,
30-second interval deadline, empty initial/final drains, all-event failure,
second-hash requirement, and private-only status. Its declared maxima remain
under the 524,288-byte cap.

The native inotify_event parser, 65,536-byte chunks, 1 MiB aggregate cap,
4,096-event cap, 256-byte name cap, EINTR continuation, EAGAIN completion,
alignment/padding validation, and zero/short/malformed/unknown-wd failures are
retained. Every event fails regardless of role/name. IN_Q_OVERFLOW and premature
IN_IGNORED are explicit failures.

Corrected order is:

    validate syntax/components
    retain root/relative dirs and final fd
    build parent+file watch mapping and mount binding
    add all watches
    require empty initial drain
    run PRE_ROOT
    build baseline identity/hash
    compare final name to retained baseline fd
    run relative/final/root name passes
    perform second full hash and all final identities
    construct candidate bytes
    final drain repeatedly to EAGAIN
    repeat mount equality
    remove watches and close inotify
    close final/mapped/root fds and require final fd set
    only then allow procedure authority

The historical interval begins after initial EAGAIN and ends at final EAGAIN.
Expected rm_watch-generated IN_IGNORED is not read; watches are removed in
descending order and the inotify fd closes immediately. Remove/close ambiguity
poisons authority. Any premature ignored event is observed by a drain and fails.
Every later privileged transition creates a fresh interval.

Drain, teardown, and close semantics pass directionally.

## Filesystem allowlist and explicit rejection audit

The positive filesystem set is exactly:

    ext4
    xfs
    btrfs
    tmpfs
    squashfs
    erofs

The record cross-binds exact type and magic. dax or another option said to bypass
required content events is unsupported.

The negative set explicitly rejects:

    overlay/overlayfs
    FUSE and fuse.*
    NFS and nfs*
    CIFS/SMB
    9p
    proc
    sysfs
    autofs
    network, remote, stacked, userspace, pseudo, unknown, unclassified types

Overlayfs and its unproved upper/lower event model are removed. Squashfs/erofs
are read-only under their admitted semantics. The earlier overlay finding is
closed.

Decision: pass directionally.

## Mount startup binding root audit

mount_startup_binding_record_v1 binds mount id, filesystem type/magic, mount
options digest, superblock identity digest, and startup/post-drain equality.
mount_startup_binding_v1 binds 1..129 records plus required statx mount-id,
fstatfs type, statmount options, unsupported-stop, and private-only status.

The correction requires the same mount-id/type/magic/options/superblock identity
immediately before watch creation and again after final EAGAIN. IN_UNMOUNT is an
event failure. Unavailable, truncated, changing, ambiguous, or aliasing statmount
data stops. Private mount namespace/process/CAP authority is expressly removed.

These are appropriate fields but the mount authority is not complete, as
described next.

## Material finding 1: mount equality cannot detect external mount ABA

Without a private mount namespace or another exclusion mechanism, an external
privileged actor may mutate the current mount tree.

A reachable schedule is:

    initial mount binding records mount M at a controlled component
    watches are attached to retained directories/files on M
    another process mounts a different filesystem over the pathname
    it later restores the original mount M before post-drain statmount equality
    existing retained fds and watches remain attached to original objects on M
    parent/file inotify queues no required event for the mount-over/restore pair
    final mount id/type/options/superblock values equal the initial record

IN_UNMOUNT does not cover every mount-over, bind-mount, move-mount, or
change-and-restore operation affecting a pathname while the watched filesystem
itself remains mounted and retained fds remain valid.

All documented equality and event checks can pass even though the public pathname
resolved through a different mount during the claimed interval. The correction
states that change-and-restore without an event is unauthorized, but it provides
no mechanism that makes the schedule fail.

A passing successor must define one of:

- an exact mount-namespace quiescence/exclusion authority with race-free setup and
  membership semantics;
- an exact mount event source/lock whose domain covers mount-over, bind, move and
  ABA transitions at every controlled path;
- a narrower authority explicitly based only on retained object fds, removing any
  claim that the public pathname remained mount-stable throughout the interval.

Before/after statmount equality is not sufficient.

Decision: fail.

## Material finding 2: mount digest preimages are undefined

The record uses:

    mount_options_sha256 = canonical_statmount_options_sha256
    superblock_identity_sha256 = private_fstatfs_identity_sha256

G11BJKAB does not define either digest's exact:

- domain bytes and separators;
- statmount/fstatfs fields included;
- integer signedness, width and byte order;
- ordering and canonical encoding;
- option normalization, duplicate handling and unknown fields;
- bounded read/record cap before hashing;
- equality relation across startup/post-drain snapshots.

The prose says “canonical” and “bounded,” but two implementations can hash
different statmount option sets or fstatfs fields and still claim conformance.
Because these digests are the only stored private mount preimages inside the
binding record, the equality predicate is not reconstructible from the schema.

A passing successor must enumerate complete private snapshot roots and
domain-separated digest framing, or store and compare the exact private tuples
directly. No implementation may choose its own statmount/fstatfs projection.

Decision: fail.

## Material finding 3: unsupported unobservable-writer state has no selector

G11BJKAB says direct block-device writes, kernel memory modification, writable
shared mappings whose mutations are not delivered as required events, and
backing-layer mutation outside the watched mount are exact unsupported-stop
states.

It does not define how the publisher determines that such a state is present or
absent. Filesystem type, magic and mount options do not enumerate:

- writable MAP_SHARED mappings held by other processes;
- raw block-device writers;
- alternate paths to the same local superblock;
- filesystem-specific mutation routes that bypass the watched VFS objects.

External writers are explicitly not claimed absent. Therefore a record can match
an allowed ext4/xfs/btrfs/tmpfs mount while an unobservable writer exists. The
protocol has no exact preflight API/read/cap/race rule that selects
namespace_quiescence_unsupported_stopped.

Double hashing and timestamps detect many actual mutations, but not the declared
environmental predicate itself; a change-and-restore or mutation outside both
read windows can leave equal candidate bytes while violating the claimed
quiescent interval.

A passing successor must either define an exact observable eligibility predicate
for the supported writer model or narrow the success claim to the two equal
retained-fd snapshots plus observed inotify interval, without asserting absence
of unobservable mutation mechanisms.

Decision: fail.

## Runtime projection v6 and quarantine v6 audit

g11bm_inherited_runtime_projection_v6 remains a complete 34-field root. Its
descriptor shape is unchanged from v5 and continues to bind close applicability
v2 and close observation v2. The version advance prevents a v5 runtime from
attesting the corrected file-content protocol. Cap remains 196,608 and declared
field maxima remain below it.

g11bm_postclose_quarantine_v6 remains a complete 26-field root. It binds runtime
v6, neutral wrapper v4, F v3, selection v2, guardian failure v2, bootstrap
terminal v2, cleanup/limitations, false SIGN/RESULT, and permanent no-G11BN.
Parent/path/mode/one-path publication, semantic hash outside the root, postcrash
equality, and 1 MiB cap remain unchanged.

The live content/watch/mount roots have zero procedure/claim/wrapper/G11BM/R/
G11BN/Git occurrence. No cycle or future-commit self-reference was found.

Decision: pass directionally.

## Active-zero catalog 142 audit

Catalog v4 retains the exact prior 126 literals and appends sixteen new exact
unique values revoking watch/contract v1, runtime v5, quarantine v5, old overlay
admission, and deleted private-namespace/CAP authority.

A documentation-only comparison found:

    inherited unique literals = 126
    appended unique literals = 16
    overlap = 0
    active unique catalog total = 142

Matching remains exact path-scoped UTF-8/ASCII equality with no prefix, suffix,
regex, range, wildcard, inferred domain, or family expansion. Active watch v2,
content observation v1, mount binding v1, runtime v6, quarantine v6, close v2,
wrapper v4, F v3, R v1, procedure v6, import v4, mapping v1, and normal cleanup
tokens remain allowed.

Decision: pass.

## Close, neutral-base, revocation, procedure, and 26-by-21 audit

The six close branches and always-base suffix remain unchanged. Every applicable
operation has one ordered outcome; error projection and independent final-fd-set
gate remain exact.

Neutral G11BL-B wrapper v4 remains a 19-field outcome-independent base and F v3
remains a 24-field one-path failure child with aligned process cap. No base
rewrite or second base is introduced.

G11BM-R retains current-symbolic-HEAD-only CREATE/REUSE/STOP, exact lost-status
reuse, other-ref/object/reflog nonauthority, stable double-HEAD, one direct child,
and cap131,072.

mapping v1, import v4, and procedure v6 retain their roots/order/domains and
envelope arithmetic. The procedure digest remains guardian_procedure_v6_sha256
through READY/projection/claim/process/G11BL/SIGN/postcrash.

ACK v4, READY/ARM/ACK, grant, mirror whitelist, RESULT four-field mapping,
G11BN 26-key order, and 21 signed frames remain unchanged. No normal key/frame
regression was found.

Decision: pass directionally.

## Requested-point decisions

    G11BJKAB commit/parent/blob/one-path = pass
    mapped_file_identity_v2 15-field root/cap = pass
    final fd open before watches/baseline = pass
    final-name equality against retained baseline fd = pass
    mapped_file_content_observation_v1 16-field root/cap = pass
    first complete offset-zero read/hash = pass
    second complete offset-zero read/hash = pass
    identity/size/length/SHA equality = pass
    parent watch role/mask/IN_ONLYDIR = pass
    mapped-file watch role/mask/no-constraint = pass
    IN_MODIFY and IN_CLOSE_WRITE = pass/present
    parent/file descriptor alias rejection = pass
    parser/caps/overflow/premature ignored = pass directionally
    initial/final drain to EAGAIN = pass directionally
    candidate-before-drain but authority-after-teardown = pass
    watch removal/inotify close/mapped close/final fd set = pass
    ext4/xfs/btrfs/tmpfs/squashfs/erofs allowlist = pass directionally
    overlay/FUSE/network/pseudo/dax rejection = pass
    private mount namespace/CAP inference removal = pass
    mount id/type/magic before/after equality = pass directionally
    external mount-over/change-restore ABA = fail
    mount options digest exact preimage = fail/undefined
    superblock identity digest exact preimage = fail/undefined
    unsupported unobservable-writer selection = fail/absent
    runtime projection v6 34-field root/cap = pass
    quarantine v6 26-field root/cap/semantics = pass
    active-zero catalog = pass/exact 142 unique
    close v2 = pass/no regression found
    neutral wrapper v4/F v3 = pass/no regression found
    symbolic-HEAD R = pass/no regression found
    mapping/import v4/procedure v6 = pass/no regression found
    normal RESULT/26-key/21-frame = pass/no regression found
    G11BJKAB independent decision = fail closed
    G11BJKAD authorization = false
    G11BJKAE implementation authority = false

## Required correction set and next gate

A passing successor must at minimum:

1. Close mount-tree ABA or narrow the authority. Define an exact mount-event/
   exclusion mechanism for mount-over, bind, move and restore, or state that only
   retained object identity is historical authority and remove pathname-wide
   mount-stability claims.
2. Define exact canonical private roots and domain-separated hashes for statmount
   options and fstatfs/superblock identity, including fields/order/types/caps and
   startup/post-drain equality.
3. Replace the descriptive unsupported-writer assertion with an exact observable
   eligibility predicate, or narrow success to what double hashes, identities,
   and watched VFS events actually prove.
4. Retain the final baseline, parent/file watches, MODIFY/CLOSE_WRITE, two full
   hashes, drain/teardown order, conservative filesystem allowlist, runtime-v6/
   quarantine-v6, catalog142, close/neutral/R/procedure, and normal 26/21.

These are pre-content documentation requirements. G11BJKAC does not select or
implement a repair.

Next gate:

    authorized after a G11BJKAC documentation commit =
      new standalone pre-content correction only
    G11BJKAD correction anchor = unauthorized
    G11BJKAE bootstrap implementation = unauthorized
    G11BJKAF implementation check = unauthorized
    G11BJKAG implementation anchor = unauthorized
    G11BJKAH source/test freeze = unauthorized
    G11BJKAI freeze check = unauthorized
    G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
    old G11 success and G12 = unauthorized

No implementation may infer mount quiescence from two equal snapshots, invent
private mount digest preimages, or claim unsupported writer mechanisms absent
without an exact selector.

## Privacy, accounting, observability, and rollback

This record contains only committed documentation identities, public schema/
operation/path tokens, abstract inotify/mount/file findings, caps, and
content-free counters. It contains no eligible content/metadata/actual size,
project source/test content, fixture, artifact/fixed-input value,
standard-library/DSO/proc bytes, raw file hashes/identity tuples, raw
statmount/fstatfs/mount options, inotify wd/event/cookie/name, private path,
capability/process state, private key, packet/output, prompt, URL, secret,
search evidence, model output, chat, or private identifier.

Catalog counting used only quoted committed documentation literals. No runtime
file/watch/mount state was inspected.

Observed G11BJKAC operations:

    necessary committed research documents consulted = 4
    Git documentation identity/read commands before final checks = 8
    eligible frozen metadata/content/actual-size queries = 0 / 0 / 0
    project source/test reads = 0 / 0
    fixture/artifact/fixed-input reads = 0 / 0 / 0
    standard-library/DSO/proc reads = 0 / 0 / 0
    executable/OpenSSL identity or execution = 0 / 0
    owner/launcher/bootstrap/publisher/guardian execution = 0 / 0 / 0 / 0 / 0
    inotify/statx/openat/statmount/fstatfs/runtime/Git-publication = 0 / 0 / 0 / 0 / 0 / 0 / 0
    mount/mmap/capability operations = 0 / 0 / 0
    socket/pidfd/posix_spawn = 0 / 0 / 0
    pytest/compile/coverage = 0 / 0 / 0
    network/model/QQ = 0 / 0 / 0
    source/test modifications = 0 / 0
    new research documents = 1
    stage/commit operations = 0 / 0

Pre-existing unrelated worktree state was not opened, modified, staged, or
included. While uncommitted, rollback is deletion of this one G11BJKAC document.
Committed G11BJKAB remains failed correction evidence.

## Known limitations

This was a documentation-level inotify/file/mount/schema check. It did not
execute Linux inotify/statx/openat/statmount/fstatfs/mount/mmap behavior, Git
publication, CPython, OpenSSL, or runtime work and did not inspect
implementation/source/tests/eligible data. Findings arise from the documented
mount authority and unsupported-event selector; they do not depend on runtime
experimentation.

If a later correction closes these findings, only a new independent check may
authorize G11BJKAD. Passage is not claimed here.

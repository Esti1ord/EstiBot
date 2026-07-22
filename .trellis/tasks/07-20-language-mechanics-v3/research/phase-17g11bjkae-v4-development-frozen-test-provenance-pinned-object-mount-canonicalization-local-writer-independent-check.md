# Phase-17G11BJKAE V4 development frozen-test provenance pinned-object/mount-canonicalization/local-writer independent check

## Independent-check decision

Committed G11BJKAD fails this independent pre-anchor check.

G11BJKAD closes the main G11BJKAC mount-claim findings directionally:

- authority is narrowed to pre-open pinned objects, discrete constrained lookups,
  two equal pinned-fd reads, requested ordinary events, endpoint mount equality,
  a local self selector, and an explicit platform TCB assumption;
- continuous pathname stability, global mount quiescence, and mount-ABA exclusion
  are explicitly false rather than inferred;
- openat2 uses BENEATH, NO_SYMLINKS, NO_MAGICLINKS and NO_XDEV;
- mount option and superblock digest preimages are now byte-exact;
- self task/fd/maps/status scans bound the locally observable writer state;
- hostile privileged raw/backing writers are named unsupported;
- runtime v7, quarantine v7, and catalog160 supersede old authority without
  changing close v2, watch v2, neutral/F/R, procedure v6, or normal 26/21.

Four material gaps remain:

1. the initial selector runs before inotify creation and the repeated selector
   runs before inotify removal, yet fd_entry_count and all content-free counts
   must agree; the second complete fd scan necessarily contains the inotify fd;
2. authority-bearing pinned identity and component hashes have no exact
   canonical preimage/domain/framing despite being required by lookup and object
   records;
3. STATX_MNT_ID_UNIQUE is required semantically but its exact request mask,
   returned-mask bit, flags and field-selection check are not frozen;
4. research_threat_model is a freely populated private enum with no committed or
   otherwise immutable authority selecting ordinary versus hostile. An
   implementation can always choose ordinary and bypass hostile unsupported-stop.

These are selector reachability, identity-canonicalization, ABI, and TCB
downgrade gaps. G11BJKAF is not authorized and implementation remains false.

    G11BJKAD independent decision = fail closed
    G11BJKAF correction-anchor authorization = false
    G11BJKAG bootstrap implementation authority = false
    G11BK/G11BL/G11BM/G11BN runtime authority = false
    eligible fixed metadata/content authority = false

Committed G11BJKAD remains failed correction evidence. A new standalone
pre-content correction and later independent check are required.

## Goal, hypothesis, baseline, variables, and scope

Goal:

    independently determine whether committed G11BJKAD gives a complete pinned-
    object/openat2 authority model, exact unique mount-id and mount digest
    canonicalization, reachable self-fd/maps/status/capability selector, a
    non-downgradable platform-TCB boundary, complete runtime-v7/quarantine-v7/
    catalog160 authority, and no watch/close/neutral/R/procedure/26-by-21
    regression

Hypothesis:

    G11BJKAD may authorize only G11BJKAF if every private digest has one frozen
    preimage, every selector scan can satisfy its own equality rules, unique mount
    id is tied to exact Linux ABI bits, ordinary-versus-hostile threat selection
    has immutable authority, and retained protocol roots remain unchanged

Baseline is committed G11BJKAC and its required correction set. Variables checked
are pinned identity v3, constrained openat2 lookup, narrowed pinned-path claim,
content observation v2, ordinary-event observation v3, mount options/superblock
canonical preimages, pinned mount binding v2, self task/fd/maps/status/cap scans,
platform writer TCB, interval/failure order, runtime v7, quarantine v7,
catalog160, close/watch/neutral/F/R/procedure, and normal 26/21.

Scope was documentation-only. It read only committed G11BJKAD, committed
G11BJKAC/G11BJKAB/G11BJKZ/G11BJKX identities or catalog text, and Git
documentation identities. It did not read project source/test, eligible content
or actual size, fixtures, artifacts, fixed inputs, standard-library/DSO/proc
content, executables, OpenSSL identities, network, model, QQ, or runtime data.
No openat2/inotify/statx/statmount/fstatfs/getdents/proc scan, mount, mmap,
capability, owner, launcher, bootstrap, publisher, guardian, socket, pidfd,
posix-spawn, Git publication, pytest, compile, coverage, or cryptographic command
was executed.

## Exact committed identity and one-path ownership

    G11BJKAC fail-closed independent-check commit =
      533a5c15218ac1646db233ac16e3ca4fff390cf7
    G11BJKAC parent =
      062827f999c0e7df0218e1e3c1bc57414adb3963
    G11BJKAC document Git blob =
      bd9fc2bd471322143d680a95317824416b202d18

    G11BJKAD correction commit =
      9d524da66a0a7feff8fd3c1fb6a0cc0e96822816
    G11BJKAD parent =
      533a5c15218ac1646db233ac16e3ca4fff390cf7
    G11BJKAD document Git blob =
      aed3c2261ad26be26c77ed2ca053727905f9d03a
    G11BJKAD changed paths =
      exactly one added G11BJKAD research document

G11BJKAD is the direct one-path documentation child of G11BJKAC. Parentage,
commit isolation, changed-path ownership, and document blob identity pass.
G11BJKAD is not an anchor.

## Pinned object and narrowed authority audit

Every root, root component, relative directory and final file fd is pre-opened
and retained. File identity v3 has 15 fields and directory identity v3 has 14.
They bind type, device, inode, mode, uid/gid, unique mount id, timestamps,
attributes/mask, and file size where applicable. Equality is field-for-field.

pinned_object_record_v1 binds role, identity digest, fd ownership and close order.
pinned_path_authority_v1 binds all pinned objects, constrained lookup records,
content observation, ordinary event observation, mount binding, local selector,
and explicit false booleans for continuous path stability and global mount
quiescence.

The authority claim is correctly narrowed:

- exact objects pinned before baseline work;
- discrete successful identity lookups;
- two equal full reads from the same final fd;
- absence of requested ordinary VFS events;
- endpoint mount snapshot equality;
- local selector and external-writer TCB disposition.

A temporary mount/path ABA that does not affect a lookup or pinned object is
outside the claim. Mount equality is endpoint consistency only. This resolves
the prior false global mount-quiescence claim directionally.

Decision: pass directionally.

## Constrained openat2 audit

Every recheck starts from a retained parent directory fd and one original
single-component token. It does not start from cwd, path text, proc-fd text,
absolute reconstruction, or a newly discovered mount.

The exact openat2 contract sets:

    open flags = O_PATH|O_NOFOLLOW|O_CLOEXEC
    resolve flags =
      RESOLVE_BENEATH|
      RESOLVE_NO_SYMLINKS|
      RESOLVE_NO_MAGICLINKS|
      RESOLVE_NO_XDEV
    zero-filled struct open_how
    open_how size = 24

Components cannot contain slash, NUL, empty, dot or dot-dot forms. EXDEV,
symlink/magic-link resolution, escape, identity mismatch, mount crossing, missing
unique mount id, short ABI or close ambiguity fails. Check fds remain through
their complete pass and close once.

The openat2 flags and narrowed discrete-lookup semantics pass directionally.

## Material finding 1: pinned identity/component digest preimages are undefined

The constrained and pinned roots require these authority-bearing digests:

    pinned_directory_identity_v3_sha256
    private_component_name_sha256
    pinned_child_identity_v3_sha256
    openat2_child_identity_v3_sha256
    pinned_object_identity_v3_sha256

G11BJKAD defines the underlying identity tuples and says a lower-hex SHA may be
used, but it never defines the exact domain, canonical serialization, length
framing or relation among these five named digest domains.

The lookup record contains only parent/expected/returned identity digests plus an
identity_equal boolean. The pinned object record likewise contains only an
identity digest. Two implementations can choose compact JSON, the mount-snapshot
U64BE style, or direct struct bytes and still claim conformance.

Field-for-field live tuple comparison does not repair the schema: the stored
private records still have named digest descriptors whose bytes and equality are
part of pinned_path_authority_v1.

A passing successor must define exact private digest roots/preimages for:

- file identity and directory identity;
- role-tagged child/object identity;
- private component name, including raw byte length;
- parent, expected child and returned child domain separation.

It must specify domain bytes, NUL/length framing, field order/types/caps and
whether semantically identical tuples in different roles intentionally hash
differently.

Decision: fail.

## STATX_MNT_ID_UNIQUE audit

G11BJKAD correctly rejects ordinary reusable mount ids and requires
STATX_MNT_ID_UNIQUE for every pinned file/directory identity. statmount is keyed
by that unique id, and endpoint snapshots use the same pinned fd.

This is the right direction, but the exact statx ABI authority remains incomplete.

## Material finding 2: unique mount-id request/result bits are not frozen

The document does not provide the exact numeric statx request mask or call flags
used for pinned fd snapshots. It does not state the exact returned stx_mask bit
that proves the kernel supplied unique rather than ordinary mount-id semantics.

A field named mount_id_unique and prose rejecting reused ids do not let an
independent parser distinguish:

- a call requesting ordinary STATX_MNT_ID;
- a call requesting STATX_MNT_ID_UNIQUE;
- a kernel returning only the ordinary mount-id result bit;
- an implementation reusing an inherited older statx mask.

The successor must freeze the numeric request bit/mask, AT_EMPTY_PATH/
AT_SYMLINK_NOFOLLOW flags for fd-based snapshots, required returned-mask bits,
stx_mnt_id field interpretation, and unsupported behavior on older kernels.
There must be no fallback from unique to ordinary mount id.

Decision: fail.

## Mount-options canonical preimage audit

mount_options_snapshot_v1 is a complete nine-field private root. statmount is
queried for the exact unique id with request mask 0x82, exactly
STATMOUNT_MNT_BASIC|STATMOUNT_MNT_OPTS. Returned mask must equal 0x82, and
pathname-bearing root/point fields are not requested.

Option buffer authority is exact:

- cap 16,385 including terminal NUL;
- exactly one terminal NUL and no embedded NUL;
- payload length 0..16,384;
- raw kernel-returned order;
- no split, sort, dedupe, case/space rewrite, escaping or unknown-option removal.

The digest domain, one separator NUL, U64BE integer order, option length/bytes,
absence of trailing NUL and 16,512 preimage cap are exact.

Decision: pass.

## Superblock canonical preimage audit

superblock_identity_snapshot_v1 is a complete ten-field root. It intentionally
excludes dynamic free-block/inode counters and includes unique mount id,
device major/minor, raw filesystem type, two raw fsid words, max name length,
fragment size and filesystem flags.

Signed native f_type/fsid words are converted to fixed raw two's-complement
patterns and then U64BE. The domain, one NUL, field order, integer encoding,
256-byte preimage cap and exact SHA are frozen.

Decision: pass.

## Pinned mount binding audit

pinned_mount_binding_record_v2 stores full startup option/superblock roots and
hashes, plus prewatch/postdrain hashes and exact equality. The root binds 1..129
records, unique mount-id requirement, snapshot equality, false mount-ABA claim,
and private-only status.

Startup, immediate-prewatch and post-final-drain snapshots come from the same
pinned fd. Missing syscall/field, duplicate binding, unique-id mismatch, cap or
hash mismatch and unsupported filesystem stop. The ext4/xfs/btrfs/tmpfs/
squashfs/erofs allowlist and overlay/FUSE/network/stacked/pseudo/dax/unknown
rejections remain.

Under the narrowed endpoint-only claim, mount binding passes directionally once
the unique-id ABI issue is corrected.

## Local task/fd/maps/status selector audit

The selector runs after pinned fds exist and again after final drain before watch
removal.

Task scan requires exactly one decimal tid plus dot entries under bounded
getdents. The fd scan bounds bytes/entries, validates decimal names and records,
keeps its own directory fd visible, applies F_GETFL and fd-statx, rejects target
O_WRONLY/O_RDWR fds and writable block-device fds matching target devices.
Publisher read/check/watch fds remain allowed.

The maps parser bounds bytes/lines/time, validates Linux fields and rejects
writable shared mappings whose device/inode matches a pinned target. Path text is
ignored. Status parsing requires exact lowercase 16-hex CapEff/CapPrm/CapBnd and
checks each named capability bit plus the correct combined mask
000000c0092b03ce.

Parser syntax, caps and selected bit set pass directionally.

## Material finding 3: pre/post fd-count equality is unreachable

The corrected interval order is:

    initial selector
    construct mount snapshots
    create inotify fd and add watches
    perform pinned work and final drain
    repeated selector before watch removal
    remove watches and close inotify

The first complete /proc/self/fd scan occurs before the inotify fd exists. The
second occurs while that fd still exists. Both scans also include their own scan
directory fd, so that transient category cancels, but the inotify fd is an
additional persistent entry only in the second scan.

local_writer_selector_v1 contains one fd_entry_count and requires
pre_post_selector_equal=True. Its prose requires content-free counts/states to
agree. Therefore a conforming interval necessarily produces:

    final fd entry count = initial fd entry count + at least 1

unless an unrelated fd is closed between scans, which would itself violate the
frozen ownership/close order.

The selector cannot pass its own success path. A successor must either:

- create the inotify fd before the initial selector and retain it through both;
- run the final selector after inotify teardown while preserving all other target
  authority needed for the scan; or
- store separate pre/post counts and define an exact expected protocol-fd delta.

It must also enumerate which known protocol fds are included/excluded rather than
using an undifferentiated equality claim.

Decision: fail.

## Selector temporal scope audit

Pre/post task scans prove single-threaded state at two endpoints only. Fd/maps/
capability scans similarly prove self state at their scan instants, not continuous
absence. G11BJKAD appropriately narrows ordinary event scope and does not claim
global external writer absence.

The local selector root nevertheless needs the count correction above before its
stated endpoint proof is reachable.

## External-writer TCB manifest audit

platform_writer_tcb_manifest_v1 accurately states that local scans do not prove
absence of privileged raw-device, kernel-memory or direct-backing writers. It
distinguishes ordinary_vfs_writer_model from
hostile_privileged_raw_backing_writer_model; hostile disposition is
unsupported_stop. It does not label the TCB assumption as a local fact.

This is conceptually self-consistent, but the threat-model selection lacks
authority.

## Material finding 4: threat-model selection is downgradeable

research_threat_model is a private enum inside a live-only manifest that has zero
procedure/claim/Git occurrence. G11BJKAD does not identify:

- a committed protocol field/path/blob selecting the active research model;
- a command-line/config input with immutable digest and preflight binding;
- a fixed rule that this protocol always uses ordinary_vfs_writer_model;
- an operator authorization surface that cannot be changed after observing host
  state.

Only ordinary can proceed, but implementation can always populate the ordinary
token even when the requested research question requires hostile-writer
resistance. The instruction “no hostile-TCB downgrade” has no source against
which downgrade is detected.

A passing successor must make the model a fixed protocol constant or bind it to
one exact committed/configured authority before any host observation. Hostile
selection must deterministically stop and the model cannot be rewritten during
or after preflight.

Decision: fail.

## TCB and unsupported boundary audit

Once model selection is bound, the remaining boundary is appropriately narrow:

- local selector proves only self fds/maps and Eff/Prm/Bnd at its scan instants;
- external ordinary VFS events are observed and fail;
- continuous pathname/mount stability is not claimed;
- external privileged raw/backing mutation remains a named platform TCB
  assumption;
- research requiring resistance to that actor is unsupported.

No local hash/watch/mount result upgrades hostile support. This part passes
directionally, subject to threat-model binding.

## Runtime projection v7 and quarantine v7 audit

g11bm_inherited_runtime_projection_v7 remains a complete 34-field root and binds
close applicability/observation v2. The version advance prevents v6 runtime from
attesting the pinned-object/canonical-mount/local-selector protocol. Cap remains
196,608 and declared/nested maxima remain below it.

g11bm_postclose_quarantine_v7 remains a complete 26-field root. It binds runtime
v7, neutral wrapper v4, F v3, early selection v2, guardian failure v2, bootstrap
terminal v2, cleanup/limitations, false SIGN/RESULT and permanent no-G11BN.
Parent/path/mode/one-path publication, semantic hash outside the root, postcrash
equality and 1 MiB cap remain unchanged.

All pinned/watch/mount/writer roots are private live gates with zero public/Git
occurrence. No cycle or future-commit self-reference was found.

Decision: pass directionally.

## Active-zero catalog 160 audit

Catalog v5 retains the exact 142 prior literals and appends eighteen exact
path-scoped values revoking identity v2, content v1, namespace contract v2,
mount startup binding v1 and old digest descriptors, runtime v6, quarantine v6,
old global-quiescence/mount-event/ABA/unobservable-writer claims.

A documentation-only comparison found:

    inherited unique literals = 142
    appended unique literals = 18
    overlap = 0
    active catalog unique total = 160

Matching remains exact string equality at the named parser path with no prefix,
suffix, regex, range, wildcard, family or inferred expansion. Active identity v3,
content v2, ordinary-event v3, pinned lookup/authority, canonical mount snapshots/
binding v2, selector/TCB manifest, runtime v7, quarantine v7, close v2, wrapper
v4, F v3, R, procedure v6, import v4, mapping v1 and normal cleanup remain allowed.

Decision: pass.

## Watch, close, neutral, revocation, procedure and 26-by-21 audit

Parent/file watch masks, parser, initial/final drains, overflow/ignored handling,
two complete hashes, teardown and fd-close poisoning remain unchanged. Authority
is narrowed but no watch safety gate is removed.

The six close branches and one ordered outcome per applicable operation remain.
Final-fd-set is still independent.

Neutral G11BL-B wrapper v4 remains an outcome-independent 19-field base. F v3
remains a 24-field one-path failure child with aligned process cap. No base
rewrite or second base is introduced.

G11BM-R retains current-symbolic-HEAD-only CREATE/REUSE/STOP, lost-status reuse,
other-ref/object/reflog nonauthority, stable double-HEAD, one direct child and
cap131,072.

mapping v1, import v4 and procedure v6 retain roots/order/domains and envelope
arithmetic. The active procedure digest remains guardian_procedure_v6_sha256
through READY/projection/claim/process/G11BL/SIGN/postcrash.

ACK v4, READY/ARM/ACK, grant, mirror whitelist, RESULT four-field mapping,
G11BN 26-key order and 21 signed frames remain unchanged.

Decision: pass directionally.

## Requested-point decisions

    G11BJKAD commit/parent/blob/one-path = pass
    mapped file identity v3 = pass directionally
    pinned directory identity v3 = pass directionally
    STATX_MNT_ID_UNIQUE semantic requirement = pass directionally
    exact statx unique request/returned ABI = fail/omitted
    constrained openat2 flags/size/no-xdev = pass
    discrete pinned-object authority = pass
    continuous path/global mount claims false = pass
    pinned identity/component digest preimages = fail/undefined
    content observation v2/two full hashes = pass
    ordinary event observation v3 narrowed scope = pass
    mount options snapshot/preimage/domain = pass
    superblock snapshot/preimage/domain = pass
    pinned mount endpoint binding = pass directionally
    single-thread task parser/caps = pass directionally
    self fd parser/target-writer checks = pass directionally
    pre/post self fd count equality = fail/unreachable
    maps parser/shared-writable check = pass directionally
    status parser/capability bit mask = pass
    local selector continuous absence claim = not claimed/pass
    external writer TCB limitation = pass directionally
    ordinary/hostile threat-model selector authority = fail/unbound
    runtime projection v7 34-field root/cap = pass
    quarantine v7 26-field root/cap/semantics = pass
    active-zero catalog = pass/exact 160 unique
    prior watch/close = pass/no regression found
    neutral wrapper v4/F v3 = pass/no regression found
    symbolic-HEAD R = pass/no regression found
    mapping/import v4/procedure v6 = pass/no regression found
    normal RESULT/26-key/21-frame = pass/no regression found
    G11BJKAD independent decision = fail closed
    G11BJKAF authorization = false
    G11BJKAG implementation authority = false

## Required correction set and next gate

A passing successor must at minimum:

1. Make local selector fd counts reachable: align scan timing or define exact
   pre/post protocol-fd deltas and separate counts.
2. Define every pinned identity/component/object digest preimage and domain,
   including exact role separation, raw component bytes and lengths.
3. Freeze exact STATX_MNT_ID_UNIQUE request/returned masks, fd-statx flags and
   older-kernel unsupported behavior.
4. Bind research_threat_model to one immutable pre-host-observation authority or
   make ordinary_vfs_writer_model a fixed protocol constant.
5. Retain narrowed pinned-object/openat2 authority, exact mount option/superblock
   preimages, local parsers and capability mask, runtime-v7/quarantine-v7,
   catalog160, watch/close/neutral/R/procedure and normal 26/21.

These are pre-content documentation requirements. G11BJKAE does not select or
implement a repair.

Next gate:

    authorized after a G11BJKAE documentation commit =
      new standalone pre-content correction only
    G11BJKAF correction anchor = unauthorized
    G11BJKAG bootstrap implementation = unauthorized
    G11BJKAH implementation check = unauthorized
    G11BJKAI implementation anchor = unauthorized
    G11BJKAJ source/test freeze = unauthorized
    G11BJKAK freeze check = unauthorized
    G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
    old G11 success and G12 = unauthorized

No implementation may normalize away the fd-count delta, invent pinned identity
hashes, treat an ordinary mount id as unique, or choose the weaker threat model
after observing platform state.

## Privacy, accounting, observability and rollback

This record contains only committed documentation identities, public schema/
operation tokens, abstract pinned-fd/mount/proc/TCB findings, caps and content-
free counters. It contains no eligible content/metadata/actual size, project
source/test content, fixture, artifact/fixed-input value, standard-library/DSO/
proc bytes, raw fd/maps/status/task data, raw mount options/fsid/identity tuples,
component names, capability masks, private path, private key, packet/output,
prompt, URL, secret, search evidence, model output, chat or private identifier.

Catalog counting used only quoted committed documentation literals. No runtime
proc, file, mount, watch or capability state was inspected.

Observed G11BJKAE operations:

    necessary committed research documents consulted = 5
    Git documentation identity/read commands before final checks = 8
    eligible frozen metadata/content/actual-size queries = 0 / 0 / 0
    project source/test reads = 0 / 0
    fixture/artifact/fixed-input reads = 0 / 0 / 0
    standard-library/DSO/proc reads = 0 / 0 / 0
    executable/OpenSSL identity or execution = 0 / 0
    owner/launcher/bootstrap/publisher/guardian execution = 0 / 0 / 0 / 0 / 0
    openat2/inotify/statx/statmount/fstatfs/getdents/runtime/Git-publication = 0 / 0 / 0 / 0 / 0 / 0 / 0 / 0
    mount/mmap/capability/proc-scan operations = 0 / 0 / 0 / 0
    socket/pidfd/posix_spawn = 0 / 0 / 0
    pytest/compile/coverage = 0 / 0 / 0
    network/model/QQ = 0 / 0 / 0
    source/test modifications = 0 / 0
    new research documents = 1
    stage/commit operations = 0 / 0

Pre-existing unrelated worktree state was not opened, modified, staged, or
included. While uncommitted, rollback is deletion of this one G11BJKAE document.
Committed G11BJKAD remains failed correction evidence.

## Known limitations

This was a documentation-level pinned-fd/openat2/mount/proc/TCB/schema check. It
did not execute Linux openat2/statx/statmount/fstatfs/getdents/proc/inotify,
Git publication, CPython, OpenSSL or runtime work and did not inspect
implementation/source/tests/eligible data. Findings arise from the documented
selector timing, digest descriptors, unique-mount ABI and threat-model authority;
they do not depend on runtime experimentation.

If a later correction closes these findings, only a new independent check may
authorize G11BJKAF. Passage is not claimed here.

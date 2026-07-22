# Phase-17G11BJKAB V4 development frozen-test provenance final-file content-watch correction

## Correction decision and committed interval

Committed G11BJKAA fails G11BJKZ on four material points: the PRE final-name
comparison has no retained final-file baseline, the watch mask and single hash do
not cover in-place content writes, overlayfs is admitted without backing-layer
event authority, and private-mount/no-untracked-process/capability predicates have
no reconstructible race-free proof. G11BJKAB is the required new standalone
pre-content correction. It is not an anchor and claims no passage.

```text
G11BJKZ failed correction commit =
  cddb82f6c0b58b5665584101420c77dd02c6defe
G11BJKZ document Git blob =
  5bb8eb6c19108a1a2e99fdf42d47ed24abc60664

G11BJKAA fail-closed independent-check commit =
  8c69948c4636bee226e510ab6a28d9a3f5219003
G11BJKAA parent =
  cddb82f6c0b58b5665584101420c77dd02c6defe
G11BJKAA document Git blob =
  a5321ccdef6011e7e41e23ccf34703952f83ce80
G11BJKAA changed paths = exactly one added G11BJKAA research document

G11BJKAA decision = fail closed
G11BJKAB phase = standalone correction, not anchor
G11BJKAB passing decision = not claimed
implementation/runtime/downstream/eligible authority = false
```

## Goal, hypothesis, variables, and scope

Goal:

```text
bind every mapped final file to one retained fd before final-name equality,
observe both controlled parent names and the retained file, compare two complete
bounded hashes around all name checks, and admit only mounts whose local event
semantics are explicitly supported and stable
```

Hypothesis:

```text
an exact retained-fd baseline, parent-and-file inotify domain, MODIFY/CLOSE_WRITE
failure events, complete post-name rehash, and conservative mount binding close
the four G11BJKAA findings without inventing private-namespace/process authority
```

Variables changed are exactly:

- mapped-final identity/content baseline and recheck authority;
- watch record and namespace/content-quiescence contract versions;
- mount startup binding and supported-filesystem boundary;
- runtime/quarantine protocol provenance versions;
- finite active-zero catalog and superseding topology.

The six close branches, parent-close applicability v2, close outcome record v1,
close observation v2, neutral wrapper v4, F v3, symbolic-HEAD R, mapping v1,
import v4, procedure v6, stdlib thirteen-component rejection, guardian/bootstrap/
limitations v2, and normal RESULT/26-key/21-frame authority remain unchanged.

This interval is documentation-only. It reads only necessary committed research
and Git documentation identities. It does not query eligible metadata/content/
actual size; read project source/test, fixtures, artifacts, fixed inputs,
standard-library/DSO/proc content, executable identity, or runtime state; and
executes no inotify/statx/openat/statmount/fstatfs, mount, capability, Python,
OpenSSL, Git publication, test, network, model, QQ, owner, launcher, bootstrap,
publisher, guardian, socket, pidfd, or posix-spawn operation.

## Correction 1: retained mapped-file identity v2

`mapped_file_identity_v2` is a private live-only canonical tuple. Decimal values
are non-negative non-bool integers and are never serialized into public or Git
evidence.

```text
mapped_file_identity_v2=[
["file_type","ascii_exact","regular",16],
["device_major","nonbool_int","decimal_0_to_uint32",10],
["device_minor","nonbool_int","decimal_0_to_uint32",10],
["inode","nonbool_int","decimal_1_to_uint64",20],
["mode","nonbool_int","decimal_0_to_4095",4],
["uid","nonbool_int","exact_0",1],
["gid","nonbool_int","exact_0",1],
["mount_id","nonbool_int","decimal_1_to_uint64",20],
["size","nonbool_int","inherited_bounded_file_size",20],
["mtime_seconds","signed_nonbool_int","signed_int64",20],
["mtime_nanoseconds","nonbool_int","decimal_0_to_999999999",9],
["ctime_seconds","signed_nonbool_int","signed_int64",20],
["ctime_nanoseconds","nonbool_int","decimal_0_to_999999999",9],
["statx_attributes","nonbool_int","uint64",20],
["statx_attributes_mask","nonbool_int","uint64",20]
]
```

Complete cap is4,096. Every snapshot requires the inherited exact statx mask;
missing mount id, timestamps, ownership, mode, type, size, or attribute fields is
unsupported and stops. Equality is field-for-field canonical equality, not digest
comparison alone. A lower-hex SHA-256 of the canonical private tuple may be used
inside other live-only roots, but the tuple remains the authority.

## Correction 2: complete final-file baseline and recheck root

Exactly one retained final fd is opened from the retained relative parent using
the original final component bytes and:

```text
O_RDONLY|O_NOFOLLOW|O_CLOEXEC
```

It must be a regular uid0/gid0 file, satisfy `(mode & 0o022)==0`, satisfy the
inherited file-size cap, and have the complete identity v2 tuple. This fd is the
only fd used for both full reads. It is never replaced by a name-check fd.

```text
mapped_file_content_observation_v1=[
["schema","ascii_exact","phase-17g11-v2-mapped-file-content-observation-v1",128],
["schema_version","nonbool_int","exact_1",1],
["mapping_index","nonbool_int","decimal_0_to_255",3],
["retained_fd_role","ascii_exact","mapped_final_file_fd",64],
["baseline_identity","ordered_dict","mapped_file_identity_v2",4096],
["baseline_sha256","lower_hex64","first_complete_bounded_sha256",64],
["baseline_read_length","nonbool_int","equal_baseline_identity_size",20],
["final_name_reopen_identity","ordered_dict","mapped_file_identity_v2",4096],
["post_name_identity","ordered_dict","mapped_file_identity_v2",4096],
["recheck_sha256","lower_hex64","second_complete_bounded_sha256",64],
["recheck_read_length","nonbool_int","equal_baseline_identity_size",20],
["identity_equal","bool","exact_true",5],
["size_equal","bool","exact_true",5],
["sha256_equal","bool","exact_true",5],
["file_watch_index","nonbool_int","decimal_1_to_128",3],
["public_projection_forbidden","bool","exact_true",5]
]
```

Complete cap is32,768. Baseline construction is exact:

1. after the empty initial drain, snapshot `baseline_identity` from the retained
   final fd;
2. seek the retained fd to offset zero and perform one complete inherited bounded
   chunked read through exact EOF;
3. require bytes read equal baseline size and record the first SHA-256;
4. snapshot the fd again and require exact identity-v2 equality before any
   final-name equality is claimed;
5. reopen the original final component from its retained parent with
   `O_PATH|O_NOFOLLOW|O_CLOEXEC`, require exact identity-v2 equality with the
   retained fd, retain it until that whole name pass succeeds, then close it once.

After all POST relative/root name passes, the retained final fd is sought to zero
and read completely a second time under the same chunk, size, EOF, and deadline
caps. A final identity-v2 snapshot, read length, and SHA-256 must equal baseline
exactly. Any seek/read/EOF/size/identity/hash mismatch or close ambiguity stops.
The final-name check fd never becomes the read fd and cannot change ownership or
close order.

## Correction 3: parent-and-file watch record v2

The watch domain contains every unique controlled parent directory from G11BJKZ
and the retained mapped final file itself. Parent directories deduplicate only by
exact live identity. The final-file watch never deduplicates with a directory.

```text
namespace_watch_record_v2=[
["watch_index","nonbool_int","decimal_0_to_128",3],
["watch_descriptor","nonbool_int","decimal_1_to_2147483647",10],
["watch_role","ascii_exact_enum","parent_directory|mapped_file",32],
["watched_identity_sha256","lower_hex64","live_watched_identity_v2_sha256",64],
["controlled_child_names","ordered_array","private_component_name_v1",16384],
["requested_event_mask","ascii_exact_enum","parent_content_namespace_v2|mapped_file_content_v2",128],
["add_constraint","ascii_exact_enum","IN_ONLYDIR|NONE",16]
]
```

Record cap is32,768. Role-dependent values are exact:

| role | controlled names | requested mask | constraint |
| --- | --- | --- | --- |
| `parent_directory` | sorted unique nonempty child-name byte array | `IN_CREATE\|IN_DELETE\|IN_MOVED_FROM\|IN_MOVED_TO\|IN_ATTRIB\|IN_MODIFY\|IN_CLOSE_WRITE\|IN_DELETE_SELF\|IN_MOVE_SELF\|IN_UNMOUNT` | `IN_ONLYDIR` |
| `mapped_file` | exact empty array | `IN_ATTRIB\|IN_MODIFY\|IN_CLOSE_WRITE\|IN_DELETE_SELF\|IN_MOVE_SELF\|IN_UNMOUNT` | `NONE` |

There are1..128 parent watches and exactly one mapped-file watch, so total watch
count is2..129. Parent controlled-name count is1..256 total; each name is1..255
bytes. Watch descriptors are positive unique non-bool ints. A repeated descriptor
is permitted only for one exact deduplicated parent identity and identical mask/
name set; it is forbidden across roles. Raw fd/wd/name/identity mapping is private.

## Correction 4: namespace/content-quiescence contract v2

```text
namespace_quiescence_contract_v2=[
["schema","ascii_exact","phase-17g11-v2-namespace-quiescence-contract-v2",128],
["schema_version","nonbool_int","exact_2",1],
["inotify_init_flags","ascii_exact","IN_NONBLOCK|IN_CLOEXEC",64],
["watch_records","ordered_array","namespace_watch_record_v2",131072],
["watch_count","nonbool_int","decimal_2_to_129",3],
["parent_watch_count","nonbool_int","decimal_1_to_128",3],
["mapped_file_watch_count","nonbool_int","exact_1",1],
["content_observation","ordered_dict","mapped_file_content_observation_v1",32768],
["mount_startup_binding","ordered_dict","mount_startup_binding_v1",131072],
["read_chunk_cap","nonbool_int","exact_65536",5],
["aggregate_drain_cap","nonbool_int","exact_1048576",7],
["event_count_cap","nonbool_int","exact_4096",4],
["name_length_cap","nonbool_int","exact_256",3],
["interval_deadline_ns","nonbool_int","exact_30000000000",11],
["initial_drain_empty","bool","exact_true",5],
["final_drain_empty","bool","exact_true",5],
["all_events_fail","bool","exact_true",5],
["second_complete_hash_required","bool","exact_true",5],
["public_projection_forbidden","bool","exact_true",5]
]
```

Complete cap is524,288. The sum of declared field maxima is295,167 and remains
below the complete cap. Create exactly one inotify fd with
`inotify_init1(IN_NONBLOCK|IN_CLOEXEC)`. Add parent watches through exact private
`/proc/self/fd/<parent_fd_decimal>` paths in ascending watch index, then add the
mapped-file watch through `/proc/self/fd/<mapped_final_fd_decimal>`. `/proc` link
text is never read or reconstructed. Any add-watch alias, replacement, unknown
descriptor, wrong role/mask/constraint, or cap breach fails.

The parser, native `struct inotify_event` grammar, 65,536-byte read chunk,
1,048,576-byte aggregate drain, 4,096-event cap, 256-byte name cap, one 30-second
monotonic deadline, EINTR continuation, EAGAIN drain completion, alignment/
padding checks, and zero/short/malformed/unknown-wd failure remain exactly as in
G11BJKZ. Every parsed event fails regardless of name or role. `IN_Q_OVERFLOW` and
premature `IN_IGNORED` fail explicitly. No event is repair/retry/actor evidence.

## Correction 5: exact mount startup binding v1

G11BJKAB removes private mount namespace, recursive-private propagation,
no-untracked-process, tracked-process enumeration, and CAP_SYS_ADMIN-drop claims
from success authority. They are neither required nor inferred. External writers
are not claimed absent; mutations in the supported writer model are detected by
the parent/file watches and cause failure.

For each unique watched-object mount, retain this private live-only record:

```text
mount_startup_binding_record_v1=[
["binding_index","nonbool_int","decimal_0_to_128",3],
["mount_id","nonbool_int","decimal_1_to_uint64",20],
["filesystem_type","ascii_exact_enum","ext4|xfs|btrfs|tmpfs|squashfs|erofs",16],
["filesystem_magic","ascii_exact_enum","0x0000EF53|0x58465342|0x9123683E|0x01021994|0x73717368|0xE0F5E1E2",16],
["mount_options_sha256","lower_hex64","canonical_statmount_options_sha256",64],
["superblock_identity_sha256","lower_hex64","private_fstatfs_identity_sha256",64],
["startup_recheck_equal","bool","exact_true",5],
["post_drain_recheck_equal","bool","exact_true",5]
]

mount_startup_binding_v1=[
["schema","ascii_exact","phase-17g11-v2-mount-startup-binding-v1",128],
["schema_version","nonbool_int","exact_1",1],
["records","ordered_array","mount_startup_binding_record_v1",65536],
["record_count","nonbool_int","decimal_1_to_129",3],
["statx_mount_id_required","bool","exact_true",5],
["fstatfs_type_required","bool","exact_true",5],
["statmount_options_required","bool","exact_true",5],
["unsupported_filesystem_stops","bool","exact_true",5],
["public_projection_forbidden","bool","exact_true",5]
]
```

Record cap is4,096; root cap is131,072. The root field-maxima sum is65,693 and
remains below its complete cap. Mount id and filesystem type are obtained
from the retained object fd. Canonical mount options require bounded `statmount`
support keyed by the same mount id; unavailable, truncated, changing, ambiguous,
or aliasing data is unsupported and stops. Exact mount-id, filesystem-type,
filesystem-magic, options digest, and superblock-identity equality is required
immediately before watch creation and again after final EAGAIN. `IN_UNMOUNT` is
also an event failure. A change-and-restore schedule that is not reported by the
supported local event mechanism is not authorized by mount equality alone.

The supported set is exactly EXT4, XFS, BTRFS, TMPFS, SQUASHFS, and EROFS under
ordinary local VFS mutation semantics. `dax` or any option that bypasses required
inotify content events is unsupported. The following are explicitly rejected:

```text
overlay
overlayfs
FUSE and all fuse.* types
NFS and all nfs* types
CIFS and SMB
9p
proc
sysfs
autofs
network, remote, stacked, userspace, pseudo, unknown, or unclassified types
```

Direct block-device writes, kernel memory modification, writable shared mappings
whose mutations are not delivered as required events, and filesystem-specific
backing-layer mutation outside the watched mount are outside the supported event
model and therefore exact `namespace_quiescence_unsupported_stopped`, never a
successful weaker claim. Overlayfs is removed rather than assigned an unproved
upper/lower observation contract.

## Correction 6: exact corrected interval order

`PRE_ROOT` checks only retained root-component names. No PRE final-name equality
is attempted before the retained final fd and its baseline exist.

```text
1 validate root/relative syntax and third-party component rejection
2 open and retain root and nonfinal relative directory fds
3 open and retain the final mapped file fd by its original relative name
4 build complete parent-directory plus mapped-file watch mapping
5 build initial mount startup binding and repeat it for equality
6 create the inotify fd and add all parent watches, then the mapped-file watch
7 initial drain: first successful non-EINTR read result must be EAGAIN
8 run PRE_ROOT forward/reverse root original-name reopen/equality
9 snapshot baseline final identity, full bounded read/hash, and post-read identity
10 run forward final-name reopen/equality against the retained baseline fd
11 run reverse then forward relative component/final-name reopen/equality passes
12 run POST_ROOT reverse then forward root original-name reopen/equality
13 seek retained final fd to zero; perform second full bounded read/hash
14 snapshot all retained final/directory identities; require exact baseline
   identity, size, read length, and SHA equality
15 construct candidate canonical record/digest bytes, not yet authoritative
16 final drain repeatedly to EAGAIN under aggregate/event/deadline caps
17 require zero events and repeat exact mount startup binding equality
18 remove watches in descending watch index; close inotify fd once/noalias
19 close mapped final fd, mapped directories deepest-to-root, and root fds in
   inherited order; require every close unambiguous and final fd set exact
20 only then may candidate bytes become procedure authority
```

The historical interval begins after successful empty initial drain and ends at
the final EAGAIN. It covers PRE_ROOT, both complete content reads, every relative/
final/root name check, all identity snapshots, and candidate construction. The
success predicate is the conjunction of exact fd/name identities, equal complete
hashes, zero queued events, stable supported mount bindings, teardown, close,
and final-fd-set gates. It is not described as one unwatched instantaneous
linearization and does not claim the path stays unchanged after final EAGAIN.

Expected teardown-generated `IN_IGNORED` is not read: after successful descending
removal, the inotify fd closes immediately. Any premature ignored event or remove/
close ambiguity poisons authority. Every later privileged transition performs a
fresh complete interval; no prior baseline, event queue, or mount binding is
reused.

## Correction 7: failure precedence

```text
root/relative syntax or third-party component failure
-> retained root/relative/final open or provisional identity failure
-> watch-domain or mount-startup-binding construction failure
-> inotify create/add-watch/mapping failure
-> nonempty or malformed initial drain
-> PRE_ROOT binding failure
-> baseline identity/read/hash/post-read identity failure
-> final-name/relative/POST_ROOT binding failure
-> second complete read/hash/final identity or equality failure
-> candidate construction failure
-> any final-drain event/overflow/ignored/malformed/cap/deadline failure
-> post-drain mount-binding mismatch or unsupported disposition
-> watch-remove/inotify-close failure
-> mapped/root close or final-fd-set failure
-> procedure authority
```

No failure authorizes fallback, realpath, absolute reopen, alternate root,
event filtering, retry, repair, actor identification, namespace inference, or a
single-hash result. Unsupported mount/event semantics stop before any public
mapping/record/procedure authority.

## Correction 8: runtime projection v6 and quarantine v6

The runtime descriptor shape remains 34 fields. Its identity advances to v6 so
no v5 runtime can attest the corrected final-file protocol.

```text
g11bm_inherited_runtime_projection_v6=[
["evidence_variant","ascii_bounded","retained_evidence_variant",128],
["actual_preflight_anchor_commit","lower_hex40","git_commit",40],
["actual_preflight_anchor_document_blob","lower_hex40","git_blob",40],
["claim_git_blob","lower_hex40","git_blob",40],
["receipt_git_blob_or_none","lower_hex40_or_none","git_blob",40],
["transport_git_blob_or_none","lower_hex40_or_none","git_blob",40],
["process_evidence_git_blob_or_none","lower_hex40_or_none","git_blob",40],
["claim_state","ascii_bounded","retained_claim_state",64],
["claim_durability","ascii_bounded","retained_claim_durability",64],
["unsafe_claim_projection","ordered_dict_or_none","retained_unsafe_claim_projection",4096],
["receipt_state","ascii_bounded","not_created_or_retained_state",64],
["transport_state","ascii_bounded","not_created_or_retained_state",64],
["process_state","ascii_bounded","not_created_or_retained_state",64],
["process_evidence_durability","ascii_bounded_or_none","retained_process_durability",64],
["unsafe_process_projection","ordered_dict_or_none","unsafe_process_projection_v1",4096],
["gate_release_status","ascii_bounded_or_none","exact_gate_release_status",32],
["child_reap_state","ascii_bounded","no_child_or_retained_reap_state",64],
["process_wait_status","ordered_dict_or_none","retained_content_free_wait_projection",4096],
["stdout_capture_projection","ordered_dict_or_none","retained_stdout_capture_projection",8192],
["launcher_envelope","ordered_dict_or_none","retained_launcher_envelope",65536],
["launcher_envelope_length","nonbool_int","zero_or_retained_length",10],
["launcher_envelope_sha256_or_none","lower_hex64_or_none","sha256",64],
["pure_terminal_code_or_none","nonbool_int_or_none","retained_terminal_code",4],
["content_counts","ordered_dict","retained_content_counts",4096],
["runtime_startup_counts","ordered_dict","retained_runtime_startup_counts",4096],
["target_zero_counts","ordered_dict","retained_target_zero_counts",4096],
["false_claims","ordered_dict","retained_false_claims",4096],
["line4_kind_or_none","ascii_bounded_or_none","retained_line4_kind",64],
["selection_unavailable_reason_or_none","ascii_bounded_or_none","retained_selection_reason",128],
["capture_comparison_source_or_none","ascii_bounded_or_none","retained_comparison_source",64],
["capture_comparison_attestation","ordered_dict_or_none","retained_capture_attestation",4096],
["parent_close_applicability","ordered_dict","parent_close_applicability_v2",4096],
["parent_close_observation","ordered_dict","parent_close_observation_v2",12288],
["unsafe_transport_projection","ordered_dict_or_none","retained_unsafe_transport_projection",4096]
]
```

Complete cap remains196,608; nested object/array descriptor caps total126,976
and all declared field maxima total128,158. Every active early-quarantine branch
retains applicability count2..9 and exact close outcomes.

```text
g11bm_postclose_quarantine_v6=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-postclose-quarantine-v6",128],
["schema_version","nonbool_int","exact_6",1],
["status","ascii_exact","attempt_quarantined",64],
["failure","ascii_exact","signing_guardian_postclose_enumeration_failed",128],
["protocol_identifier","ascii_exact","phase-17g11-terminal-artifact-verification-v2",256],
["attempt_id","lower_hex64","sha256",64],
["g11bk_commit","lower_hex40","git_commit",40],
["g11bk_document_blob","lower_hex40","git_blob",40],
["g11bl_base_commit","lower_hex40","git_commit",40],
["attempt_evidence_commit","lower_hex40","g11bl_failure_commit",40],
["g11bl_wrapper_git_blob","lower_hex40","g11bl_wrapper_v4_blob",40],
["g11bl_failure_evidence_git_blob","lower_hex40","g11bl_failure_v3_blob",40],
["claim_sha256","lower_hex64","safe_claim_sha256",64],
["signing_guardian_procedure_sha256","lower_hex64","guardian_procedure_v6_sha256",64],
["inherited_runtime_projection","ordered_dict","g11bm_inherited_runtime_projection_v6",196608],
["normal_g11bm_selection","ordered_dict","normal_g11bm_early_absence_selection_v2",4096],
["guardian_reap_projection","ordered_dict","guardian_failure_projection_v2",4096],
["bootstrap_projection","ordered_dict","bootstrap_terminal_projection_v2",4096],
["cleanup_observation","ascii_exact","unobserved_best_effort_only",64],
["publication_precedence","ascii_exact","neutral_base_then_exit75_before_later_semantics",128],
["sign_seen","bool","exact_false",5],
["result_seen","bool","exact_false",5],
["g11bn_forbidden","bool","exact_true",5],
["quarantine_permanent","bool","exact_true",5],
["limitations","ordered_array","postclose_public_limitations_v2",4096],
["limitations_sha256","lower_hex64","postclose_public_limitations_v2_sha256",64]
]
```

Complete cap remains1,048,576. Wrapper v4/F v3, parent/path/mode/one-path Git
publication, semantic hash outside the root, selection/guardian/bootstrap,
cleanup/limitations, postcrash equality, false SIGN/RESULT, and permanent no-G11BN
remain unchanged.

## Correction 9: exhaustive active-zero catalog v4

Matching is exact UTF-8/ASCII equality at the named parser path. There is no
prefix, suffix, regex, range, wildcard, inferred domain, or family expansion.
Catalog v4 contains the committed 126 unique v3 literals plus exactly these
sixteen new unique literals:

```text
active_zero_catalog_v4_delta=[
"namespace_watch_record_v1",
"namespace_quiescence_contract_v1",
"phase-17g11-v2-namespace-quiescence-contract-v1",
"create_delete_move_attrib_self_unmount_v1",
"namespace_watch_record_v1.parent_role=root",
"namespace_watch_record_v1.parent_role=relative",
"g11bm_inherited_runtime_projection_v5",
"g11bm_postclose_quarantine_v5",
"phase-17g11-v2-signing-guardian-postclose-quarantine-v5",
"g11bm_postclose_quarantine_v5.schema_version=5",
"namespace_quiescence.private_mount_namespace_required",
"namespace_quiescence.recursive_private_propagation_required",
"namespace_quiescence.no_untracked_process_required",
"namespace_quiescence.cap_sys_admin_absent_all_sets",
"namespace_quiescence.namespace_identity_unchanged",
"OVERLAYFS_SUPER_MAGIC=0x794C7630"
]
```

Exact catalog count is142 and all values are unique. The first126 literals are
the exact finite committed G11BJKX catalog-v2 lists plus the exact twelve-literal
G11BJKZ catalog-v3 delta; they are inherited byte-for-byte, not regenerated by
family logic. The sixteen literals above revoke old watch/contract, runtime-v5,
quarantine-v5, overlay admission, and deleted private-namespace/capability
authority. Active watch v2, content observation v1, mount binding v1, runtime v6,
quarantine v6, close v2, wrapper v4, F v3, R v1, procedure v6, import v4,
mapping v1, and normal cleanup tokens remain allowed at their exact paths.

## Correction 10: retained roots, caps, and cycle audit

```text
parent_close_applicability_v2 <=4096
parent_close_outcome_record_v1 <=256
parent_close_observation_v2 <=12288
mapped_file_identity_v2 <=4096
mapped_file_content_observation_v1 <=32768
namespace_watch_record_v2 <=32768
mount_startup_binding_record_v1 <=4096
mount_startup_binding_v1 <=131072
namespace_quiescence_contract_v2 <=524288
g11bm_inherited_runtime_projection_v6 <=196608
g11bm_postclose_quarantine_v6 <=1048576
```

The content/watch/mount roots are private live gates with exact zero procedure,
claim, wrapper, G11BM, R, G11BN, or Git occurrence. Runtime v6 contains no live
watch object and remains below its cap. Quarantine v6 contains exactly one runtime
projection. No live root contains its own future commit, public quarantine digest,
or procedure digest. Neutral base/F/R/procedure and normal 26/21 dependency cycles
remain unchanged.

## Superseding topology

| phase | direct parent | exact changed paths |
| --- | --- | --- |
| G11BJKAB standalone correction | G11BJKAA | this G11BJKAB document only |
| G11BJKAC independent correction check | G11BJKAB | one new G11BJKAC document only |
| G11BJKAD correction anchor | G11BJKAC, only if pass | one new G11BJKAD document only |
| G11BJKAE bootstrap implementation | G11BJKAD | authorized source/test plus one implementation record |
| G11BJKAF implementation check | G11BJKAE | one new G11BJKAF document only |
| G11BJKAG implementation anchor | G11BJKAF, only if pass | one new G11BJKAG document only |
| G11BJKAH source/test freeze | G11BJKAG | one freeze record; source/test unchanged |
| G11BJKAI freeze check | G11BJKAH | one new check document; source/test unchanged |

G11BJKAB is not an anchor. G11BJKAC is not implementation. The old
G11BJKZ-derived AB-anchor/AC-implementation topology is superseded by this table.

## Independent-check and future mutation requirements

G11BJKAC must independently verify at minimum:

- exact G11BJKAA commit/parent/blob/one-path identity and all four findings;
- complete15-field identity v2 and16-field content-observation roots, caps,
  retained-fd ownership, two offset-zero full reads, exact EOF/length/hash/
  identity equality, and final-name check only after baseline exists;
- mutants for same-inode same-length write during either hash, write between
  hashes, final-name rebind before/after checks, identity/size/time/attribute
  change, short read, extra data, seek failure, hash mismatch, and fd substitution;
- complete7-field watch-record v2 and19-field contract v2 roots, role-dependent
  masks/constraints/name arrays, exactly one mapped-file watch, parent/file alias
  rejection, counts/caps, parser, overflow, ignored, and all-event failure;
- empty initial drain, exact corrected order, candidate before final drain but no
  authority before teardown/final fd set, and fresh interval before reuse;
- complete mount binding record/root, exact six-type allowlist, stable mount id/
  type/magic/options/superblock binding, overlay/FUSE/NFS/CIFS/9p/proc/sysfs/
  autofs/dax/unknown rejection, and no private-namespace/CAP inference;
- explicit unsupported outcome for unobservable mmap/direct-device/backing-layer
  mutation rather than a weaker success claim;
- complete34-field runtime v6 and26-field quarantine v6 roots, caps, close-v2
  preservation, wrapper/F/R/procedure/normal 26/21 non-regression;
- exact catalog count142, literal uniqueness, path scoping, and zero family/
  wildcard expansion;
- failure precedence, privacy, accounting, rollback, and exact AB-through-AI
  topology with no premature implementation/runtime/eligible authority.

Future invented implementation tests after a passing G11BJKAC and G11BJKAD must
cover every boundary above, including content writes through ordinary write,
pwrite, truncate, rename-over, unlink-open, metadata change, and close-write;
queue overflow, watch removal, mount mismatch, unsupported filesystems, every
close branch/outcome, and absence of public raw watch/mount/content observations.

## Privacy, safety, observability, accounting, and rollback

Public evidence may contain content-free close branch/operation/outcome tokens,
approved canonical paths, module/DSO/procedure/Git/digest identities, cleanup
policy, limitations, and content-free `namespace_quiescence_failed` or
`namespace_quiescence_unsupported_stopped`. It must not contain raw fd/wd/event/
cookie/name/errno, queue bytes, identity tuples, actual size, baseline/recheck
hashes, timestamps, uid/gid/dev/inode/mount/statfs/statmount values, mount options,
private path/component bytes, proc content, capability/process membership, output/
wait/PID, eligible/fixture/artifact/fixed input, project source/test, private key/
packet, prompt, URL, secret, search evidence, model output, chat, or identifier.

All watch mappings, identity/content roots, hashes, mount bindings, component
buffers, event bytes, and check fds are transient live-only and are destroyed on
success or failure. Failure never emits the event name, content digest, mount
detail, writer identity, or rejected private path.

Observed G11BJKAB documentation operations before final mechanical checks:

```text
necessary committed research documents consulted = 3
Git documentation identity/read commands before final checks = 15
eligible frozen metadata/content/actual-size queries = 0 / 0 / 0
project source/test reads = 0 / 0
fixture/artifact/fixed-input reads = 0 / 0 / 0
standard-library/DSO/proc reads = 0 / 0 / 0
executable/OpenSSL identity or execution = 0 / 0
owner/launcher/bootstrap/publisher/guardian execution = 0 / 0 / 0 / 0 / 0
inotify/statx/openat/statmount/fstatfs/runtime/Git-publication = 0 / 0 / 0 / 0 / 0 / 0 / 0
mount-namespace/capability operations = 0 / 0
socket/pidfd/posix_spawn = 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
network/model/QQ = 0 / 0 / 0
source/test modifications = 0 / 0
new research documents = 1
stage/commit operations = 0 / 0
```

Pre-existing unrelated worktree state is not opened, modified, staged, or
included. While uncommitted, rollback is deletion of this one G11BJKAB document.
Committed G11BJKAA and G11BJKZ remain fail-closed evidence. After a separately
authorized documentation commit, rollback is return to G11BJKAA commit
`8c69948c4636bee226e510ab6a28d9a3f5219003`; no source/test rollback exists because
this phase changes no source or test.

## Known limitations and next gate

This is a documentation-level correction. It does not demonstrate Linux inotify,
statx/statmount/fstatfs, filesystem, mmap, mount, close, CPython, OpenSSL, or
runtime behavior. Double hashing and file watches are not advertised as universal
snapshot isolation: any environment that cannot guarantee the declared local
event model is unsupported and must stop. G11BJKAC must decide whether that
boundary is exact and implementable; G11BJKAB claims no pass.

```text
authorized after a G11BJKAB documentation commit =
  G11BJKAC independent correction check only
G11BJKAD correction anchor = unauthorized pending passing G11BJKAC
G11BJKAE bootstrap implementation = unauthorized pending G11BJKAD
G11BJKAF implementation check = unauthorized
G11BJKAG implementation anchor = unauthorized
G11BJKAH source/test freeze = unauthorized
G11BJKAI freeze check = unauthorized
G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may replace the retained baseline fd, omit either complete
hash, treat mount equality as event completeness, admit overlay/backing-layer
semantics, restore private-namespace/CAP authority, or advance before a committed
passing G11BJKAC and subsequent G11BJKAD anchor.

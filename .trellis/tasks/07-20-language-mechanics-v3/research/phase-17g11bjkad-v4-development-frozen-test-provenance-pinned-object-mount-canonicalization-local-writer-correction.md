# Phase-17G11BJKAD V4 development frozen-test provenance pinned-object/mount-canonicalization/local-writer correction

## Correction decision and committed interval

Committed G11BJKAC fails G11BJKAB on mount-ABA authority, undefined mount digest
preimages, and an unselectable unobservable-writer stop. G11BJKAD is a new
standalone pre-content correction, not an anchor. It claims no passage and grants
no implementation, runtime, downstream, or eligible authority.

```text
G11BJKAB failed correction commit =
  062827f999c0e7df0218e1e3c1bc57414adb3963
G11BJKAB document Git blob =
  69b899dc7861380976b8d88094e0f9f6c5de386c

G11BJKAC fail-closed independent-check commit =
  533a5c15218ac1646db233ac16e3ca4fff390cf7
G11BJKAC parent =
  062827f999c0e7df0218e1e3c1bc57414adb3963
G11BJKAC document Git blob =
  bd9fc2bd471322143d680a95317824416b202d18
G11BJKAC changed paths = exactly one added G11BJKAC research document

G11BJKAC decision = fail closed
G11BJKAD phase = standalone correction, not anchor
G11BJKAD passing decision = not claimed
implementation/runtime/downstream/eligible authority = false
```

## Goal, hypothesis, variables, and scope

Goal:

```text
narrow path authority to pre-open pinned objects and discrete constrained lookups,
define byte-exact mount snapshot preimages, and select locally observable writer
risks without claiming global mount or privileged-writer quiescence
```

Hypothesis:

```text
pinned fds plus openat2 NO_XDEV identity checks make mount ABA irrelevant unless
it affects an actual lookup; exact framed mount roots remove digest invention;
self fd/maps/capability scans make the local unsupported state selectable while
external privileged raw/backing mutation remains an explicit platform-TCB bound
```

Variables changed are exactly pinned-object/path authority, mapped identity and
content-observation versions, ordinary-event observation scope, mount snapshot/
binding roots, local-writer/TCB eligibility, runtime/quarantine versions, catalog,
and topology. Parent/file watch masks, parser/drain/teardown, two complete hashes,
six close branches, close observation v2, neutral wrapper v4, F v3, symbolic-HEAD
R, mapping v1, import v4, procedure v6, thirteen-component rejection, and normal
RESULT/26-key/21-frame authority remain unchanged.

This interval reads only necessary committed research and Git identities. It does
not access eligible metadata/content/actual size, source/test, fixture, artifact,
fixed input, standard-library/DSO/proc content, executable identity, or runtime;
and executes no openat2/inotify/statx/statmount/fstatfs/getdents/proc scan, mount,
mmap, capability, Python, OpenSSL, Git publication, test, network, model, QQ,
owner, launcher, bootstrap, publisher, guardian, socket, pidfd, or posix-spawn.

## Correction 1: pinned mapped-object identity v3

Every pre-open root, component directory, and final file fd is retained. Identity
v3 requires Linux `STATX_MNT_ID_UNIQUE`; ordinary reused mount ids do not satisfy
the field. If the kernel/filesystem cannot return the unique id, the environment
is unsupported and stops before candidate authority.

```text
mapped_file_identity_v3=[
["file_type","ascii_exact","regular",16],
["device_major","nonbool_int","decimal_0_to_uint32",10],
["device_minor","nonbool_int","decimal_0_to_uint32",10],
["inode","nonbool_int","decimal_1_to_uint64",20],
["mode","nonbool_int","decimal_0_to_4095",4],
["uid","nonbool_int","exact_0",1],
["gid","nonbool_int","exact_0",1],
["mount_id_unique","nonbool_int","statx_mnt_id_unique_uint64",20],
["size","nonbool_int","inherited_bounded_file_size",20],
["mtime_seconds","signed_nonbool_int","signed_int64",20],
["mtime_nanoseconds","nonbool_int","decimal_0_to_999999999",9],
["ctime_seconds","signed_nonbool_int","signed_int64",20],
["ctime_nanoseconds","nonbool_int","decimal_0_to_999999999",9],
["statx_attributes","nonbool_int","uint64",20],
["statx_attributes_mask","nonbool_int","uint64",20]
]
```

Complete cap is4,096. Directory identities use the same exact tuple except
the following complete root. All tuples are private live-only.

```text
pinned_directory_identity_v3=[
["file_type","ascii_exact","directory",16],
["device_major","nonbool_int","decimal_0_to_uint32",10],
["device_minor","nonbool_int","decimal_0_to_uint32",10],
["inode","nonbool_int","decimal_1_to_uint64",20],
["mode","nonbool_int","decimal_0_to_4095",4],
["uid","nonbool_int","exact_0",1],
["gid","nonbool_int","exact_0",1],
["mount_id_unique","nonbool_int","statx_mnt_id_unique_uint64",20],
["mtime_seconds","signed_nonbool_int","signed_int64",20],
["mtime_nanoseconds","nonbool_int","decimal_0_to_999999999",9],
["ctime_seconds","signed_nonbool_int","signed_int64",20],
["ctime_nanoseconds","nonbool_int","decimal_0_to_999999999",9],
["statx_attributes","nonbool_int","uint64",20],
["statx_attributes_mask","nonbool_int","uint64",20]
]
```

Directory cap is4,096. Equality is field-for-field over all fourteen fields.

## Correction 2: exact constrained openat2 lookup

All lookups after initial pre-open use one retained parent directory fd and one
original single-component byte token. No later lookup begins from a pathname,
cwd, proc-fd text, reconstructed absolute path, or newly discovered mount.

```text
pinned_lookup_record_v1=[
["lookup_index","nonbool_int","decimal_0_to_1023",4],
["phase","ascii_exact_enum","PRE_ROOT|PRE_FINAL|POST_RELATIVE_REVERSE|POST_RELATIVE_FORWARD|POST_ROOT_REVERSE|POST_ROOT_FORWARD",128],
["parent_identity_sha256","lower_hex64","pinned_directory_identity_v3_sha256",64],
["component_name_sha256","lower_hex64","private_component_name_sha256",64],
["component_length","nonbool_int","decimal_1_to_255",3],
["expected_child_identity_sha256","lower_hex64","pinned_child_identity_v3_sha256",64],
["open_flags","ascii_exact","O_PATH|O_NOFOLLOW|O_CLOEXEC",64],
["resolve_flags","ascii_exact","RESOLVE_BENEATH|RESOLVE_NO_SYMLINKS|RESOLVE_NO_MAGICLINKS|RESOLVE_NO_XDEV",128],
["open_how_size","nonbool_int","exact_24",2],
["returned_child_identity_sha256","lower_hex64","openat2_child_identity_v3_sha256",64],
["identity_equal","bool","exact_true",5],
["mount_crossing_observed","bool","exact_false",5]
]
```

Record cap is4,096. `struct open_how` is zero-filled before setting the exact
flags/resolve fields and passed with size24. The component has no slash, NUL,
empty, dot, or dot-dot form. `EXDEV`, symlink/magic-link resolution, escape,
unexpected mount crossing, identity mismatch, missing unique mount id, short ABI,
or close ambiguity fails. Check fds remain open through their whole pass and then
close deepest-to-root exactly once.

Initial pre-open may traverse the already approved root production to acquire the
mount/root/component/final fds. Once pinned, no authority-bearing operation uses
that traversal again. A platform whose required recheck crosses a mount boundary
under `RESOLVE_NO_XDEV` is unsupported; the implementation may not relax flags.

## Correction 3: pinned-object authority v1 and narrowed claim

```text
pinned_object_record_v1=[
["object_index","nonbool_int","decimal_0_to_255",3],
["role","ascii_exact_enum","mount_root|root_component|relative_directory|mapped_final_file",64],
["identity_sha256","lower_hex64","pinned_object_identity_v3_sha256",64],
["fd_owned","bool","exact_true",5],
["close_order_index","nonbool_int","decimal_0_to_255",3]
]

pinned_path_authority_v1=[
["schema","ascii_exact","phase-17g11-v2-pinned-path-authority-v1",128],
["schema_version","nonbool_int","exact_1",1],
["pinned_objects","ordered_array","pinned_object_record_v1",65536],
["pinned_object_count","nonbool_int","decimal_2_to_256",3],
["lookup_records","ordered_array","pinned_lookup_record_v1",262144],
["lookup_count","nonbool_int","decimal_1_to_1024",4],
["content_observation","ordered_dict","mapped_file_content_observation_v2",32768],
["ordinary_event_observation","ordered_dict","ordinary_event_observation_v3",262144],
["mount_binding","ordered_dict","pinned_mount_binding_v2",262144],
["local_writer_selector","ordered_dict","local_writer_selector_v1",131072],
["continuous_path_stability_claimed","bool","exact_false",5],
["global_mount_quiescence_claimed","bool","exact_false",5],
["public_projection_forbidden","bool","exact_true",5]
]
```

Record cap is256; authority-root cap is1,048,576. Public canonical path bytes are
the inherited approved production, but historical authority is only:

- the exact objects pinned before baseline work;
- the discrete successful constrained identity lookups;
- two equal complete reads from the same pinned final fd;
- absence of requested ordinary VFS events during the watched interval;
- exact mount snapshot equality at the required endpoints;
- local selector and platform-TCB disposition.

There is no claim that a public pathname or mount tree remained continuously
unchanged between lookup points. A temporary mount-over/move/restore that does not
alter pinned fds and is absent at all authority-bearing openat2 lookups is outside
the claim and does not invalidate it. If it affects a lookup, `NO_XDEV`, identity,
or mount binding fails. Mount snapshot equality is endpoint consistency, not an
ABA-exclusion proof.

## Correction 4: content observation v2

```text
mapped_file_content_observation_v2=[
["schema","ascii_exact","phase-17g11-v2-mapped-file-content-observation-v2",128],
["schema_version","nonbool_int","exact_2",1],
["mapping_index","nonbool_int","decimal_0_to_255",3],
["retained_fd_role","ascii_exact","mapped_final_file_fd",64],
["baseline_identity","ordered_dict","mapped_file_identity_v3",4096],
["baseline_sha256","lower_hex64","first_complete_bounded_sha256",64],
["baseline_read_length","nonbool_int","equal_baseline_identity_size",20],
["final_name_reopen_identity","ordered_dict","mapped_file_identity_v3",4096],
["post_name_identity","ordered_dict","mapped_file_identity_v3",4096],
["recheck_sha256","lower_hex64","second_complete_bounded_sha256",64],
["recheck_read_length","nonbool_int","equal_baseline_identity_size",20],
["identity_equal","bool","exact_true",5],
["size_equal","bool","exact_true",5],
["sha256_equal","bool","exact_true",5],
["file_watch_index","nonbool_int","decimal_1_to_128",3],
["public_projection_forbidden","bool","exact_true",5]
]
```

Complete cap remains32,768. Baseline and recheck ordering, same retained fd,
offset-zero complete bounded reads, exact EOF/length/SHA/identity equality, and
check-fd close rules remain G11BJKAB-exact. Identity v3 replaces v2 solely to bind
the required unique mount id.

## Correction 5: ordinary-event observation v3

Parent-directory and mapped-file watch records retain the exact G11BJKAB v2 role,
mask, constraint, count, descriptor, controlled-name, parser, overflow, ignored,
drain, teardown, and close rules. Their authority is renamed and narrowed.

```text
ordinary_event_observation_v3=[
["schema","ascii_exact","phase-17g11-v2-ordinary-event-observation-v3",128],
["schema_version","nonbool_int","exact_3",1],
["inotify_init_flags","ascii_exact","IN_NONBLOCK|IN_CLOEXEC",64],
["watch_records","ordered_array","namespace_watch_record_v2",131072],
["watch_count","nonbool_int","decimal_2_to_129",3],
["parent_watch_count","nonbool_int","decimal_1_to_128",3],
["mapped_file_watch_count","nonbool_int","exact_1",1],
["read_chunk_cap","nonbool_int","exact_65536",5],
["aggregate_drain_cap","nonbool_int","exact_1048576",7],
["event_count_cap","nonbool_int","exact_4096",4],
["name_length_cap","nonbool_int","exact_256",3],
["interval_deadline_ns","nonbool_int","exact_30000000000",11],
["initial_drain_empty","bool","exact_true",5],
["final_drain_empty","bool","exact_true",5],
["all_parsed_events_fail","bool","exact_true",5],
["proof_scope","ascii_exact","requested_ordinary_local_vfs_events_absent",128],
["mount_event_completeness_claimed","bool","exact_false",5],
["global_quiescence_claimed","bool","exact_false",5],
["public_projection_forbidden","bool","exact_true",5]
]
```

Complete cap is262,144. `IN_UNMOUNT` remains a failure if delivered, but absence
of `IN_UNMOUNT` proves no mount-wide fact. Events do not prove, repair, identify,
or exclude mount ABA. The interval is used only as an ordinary namespace/content
event observation around the pinned-fd work.

## Correction 6: exact mount-options snapshot and SHA-256

`statx` on the pinned fd must return `STATX_MNT_ID_UNIQUE`. `statmount` is queried
for that exact unique id with the frozen numeric mask `0x0000000000000082`, which
is exactly `STATMOUNT_MNT_BASIC|STATMOUNT_MNT_OPTS`. Returned mask must equal
`0x82` exactly; missing or extra fields fail closed. No pathname-bearing
`STATMOUNT_MNT_ROOT` or `STATMOUNT_MNT_POINT` field is requested.

```text
mount_options_snapshot_v1=[
["schema_version","nonbool_int","exact_1",1],
["mount_id_unique","nonbool_int","statx_mnt_id_unique_uint64",20],
["statmount_request_mask","nonbool_int","exact_0x0000000000000082",20],
["statmount_returned_mask","nonbool_int","exact_0x0000000000000082",20],
["mount_attributes","nonbool_int","uint64",20],
["propagation_flags","nonbool_int","uint64",20],
["peer_group_id","nonbool_int","uint64",20],
["master_group_id","nonbool_int","uint64",20],
["option_bytes","byte_string","statmount_raw_options_without_terminal_nul",16384],
["option_length","nonbool_int","decimal_0_to_16384",5]
]
```

Complete cap is32,768. The statmount option buffer cap is16,385 bytes. The API
result must contain exactly one terminal NUL, no embedded NUL, and payload length
0..16,384; the terminal NUL is removed. Payload bytes remain in kernel-returned
order. There is no token split, whitespace rewrite, case fold, sorting,
deduplication, escape interpretation, or unknown-option rejection.

Exact digest preimage is:

```text
ASCII("qq-hermes.phase17.g11.mount-options-snapshot.v1")
|| 0x00
|| U64BE(schema_version)
|| U64BE(mount_id_unique)
|| U64BE(statmount_request_mask)
|| U64BE(statmount_returned_mask)
|| U64BE(mount_attributes)
|| U64BE(propagation_flags)
|| U64BE(peer_group_id)
|| U64BE(master_group_id)
|| U64BE(option_length)
|| option_bytes
```

Every integer is range-checked then encoded as exactly eight unsigned big-endian
bytes. The domain contains no NUL and is followed by exactly one separator NUL.
There is no trailing NUL after option bytes. Preimage cap is16,512 bytes. SHA-256
of exactly this preimage is `mount_options_sha256_v1`.

## Correction 7: exact superblock-identity snapshot and SHA-256

Dynamic free-block/inode counters are intentionally excluded because they are not
identity. The exact private root is:

```text
superblock_identity_snapshot_v1=[
["schema_version","nonbool_int","exact_1",1],
["mount_id_unique","nonbool_int","statx_mnt_id_unique_uint64",20],
["device_major","nonbool_int","decimal_0_to_uint32",10],
["device_minor","nonbool_int","decimal_0_to_uint32",10],
["filesystem_type_raw","nonbool_int","f_type_raw_uint64",20],
["filesystem_id_word0","nonbool_int","f_fsid_word0_raw_uint32",10],
["filesystem_id_word1","nonbool_int","f_fsid_word1_raw_uint32",10],
["maximum_name_length","nonbool_int","uint64",20],
["fragment_size","nonbool_int","uint64",20],
["filesystem_flags","nonbool_int","uint64",20]
]
```

Complete cap is4,096. Signed native `f_type` and `f_fsid` words are converted to
their exact two's-complement raw 64- or 32-bit pattern before zero-extension to
U64BE. Device major/minor come from the same pinned object identity. Exact digest
preimage is:

```text
ASCII("qq-hermes.phase17.g11.superblock-identity-snapshot.v1")
|| 0x00
|| U64BE(schema_version)
|| U64BE(mount_id_unique)
|| U64BE(device_major)
|| U64BE(device_minor)
|| U64BE(filesystem_type_raw)
|| U64BE(filesystem_id_word0)
|| U64BE(filesystem_id_word1)
|| U64BE(maximum_name_length)
|| U64BE(fragment_size)
|| U64BE(filesystem_flags)
```

The exact one-NUL domain and U64BE rules above apply. Preimage cap is256 bytes.
SHA-256 of exactly this preimage is `superblock_identity_sha256_v1`.

## Correction 8: pinned mount binding v2

```text
pinned_mount_binding_record_v2=[
["binding_index","nonbool_int","decimal_0_to_128",3],
["startup_mount_options","ordered_dict","mount_options_snapshot_v1",32768],
["startup_mount_options_sha256","lower_hex64","mount_options_sha256_v1",64],
["startup_superblock_identity","ordered_dict","superblock_identity_snapshot_v1",4096],
["startup_superblock_identity_sha256","lower_hex64","superblock_identity_sha256_v1",64],
["prewatch_mount_options_sha256","lower_hex64","mount_options_sha256_v1",64],
["prewatch_superblock_identity_sha256","lower_hex64","superblock_identity_sha256_v1",64],
["postdrain_mount_options_sha256","lower_hex64","mount_options_sha256_v1",64],
["postdrain_superblock_identity_sha256","lower_hex64","superblock_identity_sha256_v1",64],
["all_endpoint_snapshots_equal","bool","exact_true",5],
["mount_aba_exclusion_claimed","bool","exact_false",5]
]

pinned_mount_binding_v2=[
["schema","ascii_exact","phase-17g11-v2-pinned-mount-binding-v2",128],
["schema_version","nonbool_int","exact_2",1],
["records","ordered_array","pinned_mount_binding_record_v2",131072],
["record_count","nonbool_int","decimal_1_to_129",3],
["statx_mnt_id_unique_required","bool","exact_true",5],
["snapshot_equality_required","bool","exact_true",5],
["mount_aba_exclusion_claimed","bool","exact_false",5],
["public_projection_forbidden","bool","exact_true",5]
]
```

Record cap is65,536; root cap is262,144. Startup, immediately-prewatch, and
post-final-drain snapshots are computed from the same pinned fd for that binding.
Both full roots and their exact hashes must agree. Equality establishes endpoint
consistency only. An unavailable syscall/field, duplicate binding, unique-id
mismatch, cap breach, hash mismatch, or unsupported filesystem stops.

The G11BJKAB filesystem allowlist/rejections remain. Overlay/FUSE/network/stacked/
pseudo/dax/unknown types remain unsupported. Their exclusion is an admission rule,
not a claim that admitted mounts are globally immutable.

## Correction 9: exact local-writer selector v1

The selector runs after all pinned fds exist and again after final drain, before
watch removal. The publisher must be single-threaded at both scans: bounded
`getdents64` of `/proc/self/task` must return exactly dot, dot-dot, and its own
decimal tid. More than one task, malformed entry, truncation, race, or cap breach
stops.

Self-fd scan is exact:

1. open `/proc/self/fd` read-only/directory/no-follow/cloexec;
2. bounded `getdents64`, at most1,048,576 bytes and4,096 unique decimal fd names;
3. reject non-dot nondigital names, duplicates, out-of-range fds, short records,
   or any disappearing entry; the held scan-directory fd must remain present;
4. use `fcntl(F_GETFL)` and fd-based statx with unique mount id;
5. reject any fd matching a pinned target dev/inode/mount-id with access mode
   `O_WRONLY` or `O_RDWR`;
6. reject any writable block-device fd whose device identity equals a target
   filesystem device; publisher-owned read-only/check/watch fds remain allowed.

Self-maps scan reads `/proc/self/maps` once under a1,048,576-byte,65,536-line,
30-second cap. It accepts the exact Linux fields address range, four permission
bytes, hex offset, hex device major:minor, decimal inode, and optional ignored path
suffix. Permission byte1 is `r|-`, byte2 `w|-`, byte3 `x|-`, and byte4 `p|s`.
Any malformed/truncated/duplicate-overlap line stops. A mapping with byte2=`w`
and byte4=`s` whose device/inode matches a pinned target is exact unsupported.
Path text has zero authority and is not kept.

Self-status scan reads `/proc/self/status` under65,536 bytes and1,024 lines. It
requires exactly one each of `CapEff`, `CapPrm`, and `CapBnd`, each one colon,
horizontal whitespace, and exactly16 lowercase hexadecimal digits. Duplicate,
missing, uppercase, wider, malformed, or truncated fields stop. The following
capability bits must be zero in all three sets:

```text
1 CAP_DAC_OVERRIDE
2 CAP_DAC_READ_SEARCH
3 CAP_FOWNER
6 CAP_SETGID
7 CAP_SETUID
8 CAP_SETPCAP
9 CAP_LINUX_IMMUTABLE
16 CAP_SYS_MODULE
17 CAP_SYS_RAWIO
19 CAP_SYS_PTRACE
21 CAP_SYS_ADMIN
24 CAP_SYS_RESOURCE
27 CAP_MKNOD
38 CAP_PERFMON
39 CAP_BPF
```

Their exact combined 64-bit mask is lowercase hex `000000c0092b03ce`.
`CapEff & mask`, `CapPrm & mask`, and `CapBnd & mask` must each equal zero; named
bits and the combined mask are cross-checked before selector success.

```text
local_writer_selector_v1=[
["schema","ascii_exact","phase-17g11-v2-local-writer-selector-v1",128],
["schema_version","nonbool_int","exact_1",1],
["task_scan_state","ascii_exact","single_thread_exact",32],
["fd_scan_state","ascii_exact","complete_no_target_writer",64],
["fd_entry_count","nonbool_int","decimal_1_to_4096",4],
["maps_scan_state","ascii_exact","complete_no_target_shared_writable_mapping",64],
["maps_line_count","nonbool_int","decimal_0_to_65536",5],
["capability_scan_state","ascii_exact","required_bits_absent_eff_prm_bnd",64],
["forbidden_capability_bits","ordered_array","forbidden_capability_bit_v1",4096],
["external_writer_manifest","ordered_dict","platform_writer_tcb_manifest_v1",4096],
["pre_post_selector_equal","bool","exact_true",5],
["public_projection_forbidden","bool","exact_true",5]
]
```

Complete cap is131,072. Both scans use the same target identities and exact parser
versions; content-free counts/states must agree. Raw fd/maps/status bytes, paths,
addresses, masks, and identities are destroyed and never public.

## Correction 10: external-writer platform TCB boundary

The local selector does not prove absence of an external privileged raw-device,
kernel-memory, direct-backing, or equivalent writer. G11BJKAD does not describe
that absence as a local fact.

```text
platform_writer_tcb_manifest_v1=[
["schema","ascii_exact","phase-17g11-v2-platform-writer-tcb-manifest-v1",128],
["schema_version","nonbool_int","exact_1",1],
["manifest_token","ascii_exact","qq-hermes.phase17.g11.external-privileged-writer-platform-tcb.v1",128],
["local_selector_scope","ascii_exact","self_fds_maps_and_eff_prm_bnd_only",64],
["external_privileged_raw_writer_state","ascii_exact","platform_tcb_assumption_not_locally_proven",64],
["external_backing_writer_state","ascii_exact","platform_tcb_assumption_not_locally_proven",64],
["research_threat_model","ascii_exact_enum","ordinary_vfs_writer_model|hostile_privileged_raw_backing_writer_model",128],
["hostile_model_disposition","ascii_exact","unsupported_stop",32],
["public_projection_forbidden","bool","exact_true",5]
]
```

Complete cap is4,096. Only `ordinary_vfs_writer_model` can proceed, and only with
the exact manifest token. If the active research question requires resistance to
hostile privileged raw/backing writers, the platform is exact unsupported-stop;
no hash/watch/mount equality can upgrade it. External ordinary VFS mutations may
occur but requested events fail the attempt. Mutation outside read windows is not
called continuously quiescent; the claim remains the two equal pinned-fd content
observations plus the stated event window.

## Correction 11: corrected interval and failure precedence

```text
1 validate syntax, root production, relative token, and third-party rejection
2 pre-open and retain mount/root/component/final fds; freeze identity v3 tuples
3 run initial local-writer selector and admit exact platform TCB manifest/model
4 construct startup and prewatch canonical mount snapshots; require equality
5 add parent/file watches and require empty initial drain
6 run PRE_ROOT and PRE_FINAL using only constrained openat2 from pinned parents
7 perform first complete retained-final-fd identity/read/hash observation
8 run all reverse/forward relative and POST_ROOT constrained openat2 checks
9 perform second complete retained-final-fd identity/read/hash observation
10 construct candidate bytes from approved public production and pinned results
11 final drain to EAGAIN; any ordinary parsed event fails
12 compute postdrain canonical mount snapshots and require endpoint equality
13 repeat local-writer selector and require equal content-free disposition
14 remove watches, close inotify, close pinned/check fds in exact inherited order
15 require final fd set; only then may candidate bytes become procedure authority
```

Failure precedence is:

```text
syntax/production/third-party rejection
-> pinned pre-open or identity-v3/unique-mount-id failure
-> local-writer selector or platform-TCB/threat-model unsupported failure
-> canonical mount snapshot/hash/equality failure
-> watch setup or nonempty/malformed initial drain
-> constrained PRE lookup failure
-> first full read/hash/identity failure
-> constrained relative/POST lookup failure
-> second full read/hash/equality failure
-> candidate construction failure
-> final event drain failure
-> postdrain mount snapshot or repeated selector failure
-> watch/inotify/pinned-fd close or final-fd-set failure
-> procedure authority
```

No mount ABA/global-quiescence inference, relaxed openat2 fallback, pathname reopen,
realpath, proc-fd text use, alternate root, digest projection invention, selector
retry, event repair/filtering, or hostile-TCB downgrade is authorized.

## Correction 12: runtime projection v7 and quarantine v7

The complete runtime root remains 34 fields and advances solely so v6 cannot
attest the narrowed pinned-object/canonical-mount/local-selector protocol.

```text
g11bm_inherited_runtime_projection_v7=[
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

Complete cap remains196,608; all declared maxima total128,158 and nested object/
array maxima total126,976.

```text
g11bm_postclose_quarantine_v7=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-postclose-quarantine-v7",128],
["schema_version","nonbool_int","exact_7",1],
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
["inherited_runtime_projection","ordered_dict","g11bm_inherited_runtime_projection_v7",196608],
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

Complete cap remains1,048,576. Wrapper v4/F v3, selection/guardian/bootstrap,
cleanup/limitations, semantic hash, one-path publication, postcrash equality,
false SIGN/RESULT, and permanent no-G11BN remain unchanged.

## Correction 13: active-zero catalog v5 delta

The exact committed 142 literals in G11BJKAB catalog v4 remain. Catalog v5 adds
exactly these eighteen unique path-scoped literals:

```text
active_zero_catalog_v5_delta=[
"mapped_file_identity_v2",
"mapped_file_content_observation_v1",
"phase-17g11-v2-mapped-file-content-observation-v1",
"namespace_quiescence_contract_v2",
"phase-17g11-v2-namespace-quiescence-contract-v2",
"mount_startup_binding_record_v1",
"mount_startup_binding_v1",
"phase-17g11-v2-mount-startup-binding-v1",
"canonical_statmount_options_sha256",
"private_fstatfs_identity_sha256",
"g11bm_inherited_runtime_projection_v6",
"g11bm_postclose_quarantine_v6",
"phase-17g11-v2-signing-guardian-postclose-quarantine-v6",
"g11bm_postclose_quarantine_v6.schema_version=6",
"namespace_quiescence_contract_v2.global_quiescence_claimed",
"namespace_quiescence_contract_v2.mount_event_completeness_claimed",
"mount_startup_binding_v1.mount_aba_excluded",
"mount_startup_binding_v1.unobservable_writer_absent"
]
```

Exact total is160 unique literals. Matching remains exact string equality at the
named parser path with no prefix, suffix, regex, range, wildcard, family, or
inferred expansion. Active identity v3, content v2, ordinary-event v3, pinned
authority/lookup, canonical snapshot/binding v2, local selector/TCB manifest,
runtime v7, quarantine v7, close v2, wrapper v4, F v3, R, procedure v6, import v4,
mapping v1, and normal cleanup tokens remain allowed.

## Correction 14: caps and cycle audit

```text
mapped_file_identity_v3 <=4096
pinned_directory_identity_v3 <=4096
pinned_lookup_record_v1 <=4096
pinned_object_record_v1 <=256
mapped_file_content_observation_v2 <=32768
ordinary_event_observation_v3 <=262144
mount_options_snapshot_v1 <=32768
superblock_identity_snapshot_v1 <=4096
pinned_mount_binding_record_v2 <=65536
pinned_mount_binding_v2 <=262144
platform_writer_tcb_manifest_v1 <=4096
local_writer_selector_v1 <=131072
pinned_path_authority_v1 <=1048576
g11bm_inherited_runtime_projection_v7 <=196608
g11bm_postclose_quarantine_v7 <=1048576
```

All pinned/watch/mount/writer roots are private live gates with zero procedure,
claim, wrapper, G11BM, R, G11BN, or Git occurrence. Runtime v7 contains no live
root. Quarantine v7 contains one runtime projection. No root contains its own
future commit/quarantine/procedure digest. Neutral/F/R/procedure and normal 26/21
cycles remain unchanged.

## Superseding topology

| phase | direct parent | exact changed paths |
| --- | --- | --- |
| G11BJKAD standalone correction | G11BJKAC | this G11BJKAD document only |
| G11BJKAE independent correction check | G11BJKAD | one new G11BJKAE document only |
| G11BJKAF correction anchor | G11BJKAE, only if pass | one new G11BJKAF document only |
| G11BJKAG bootstrap implementation | G11BJKAF | authorized source/test plus one implementation record |
| G11BJKAH implementation check | G11BJKAG | one new G11BJKAH document only |
| G11BJKAI implementation anchor | G11BJKAH, only if pass | one new G11BJKAI document only |
| G11BJKAJ source/test freeze | G11BJKAI | one freeze record; source/test unchanged |
| G11BJKAK freeze check | G11BJKAJ | one new check document; source/test unchanged |

Canonical phase tokens are uppercase `G11BJKAD` through `G11BJKAK`. G11BJKAD is
not an anchor and G11BJKAE is not an
implementation phase. Prior AD-anchor/AE-implementation topology is superseded.

## Independent-check and mutation requirements

G11BJKAE must independently verify:

- AD commit/parent/blob/one-path identity and all three AC findings;
- complete file/directory identity-v3, constrained-openat2 lookup, pinned-object/content-v2/
  ordinary-event-v3 roots, counts, caps, exact flags, unique mount id, fd ownership,
  check-fd lifetime, two complete hashes, and absence of continuous path/mount claim;
- mount-over/bind/move/restore mutants before, during, and after lookup, showing
  pinned-fd unaffected schedules are outside the claim and affected lookups fail;
- exact mount-options/superblock roots, raw option/NUL behavior, U64BE field order,
  domain separators, preimage caps, digest equality, unknown/duplicate option
  preservation, missing/extra field rejection, and no dynamic free-space fields;
- self task/fd/maps/status parsers, byte/line/entry/deadline caps, target writable
  fd/block fd/shared-writable-map mutants, CapEff/CapPrm/CapBnd exact parsing and
  every forbidden capability bit;
- exact platform manifest token, ordinary-versus-hostile threat-model selection,
  external privileged writer TCB limitation, and hostile-model unsupported stop;
- complete runtime-v7/quarantine-v7 roots, catalog160 uniqueness/scoping, close/
  neutral/R/procedure/normal 26/21 non-regression, privacy, rollback, and AD-AK
  topology without premature authority.

Later invented implementation tests are unauthorized until a passing G11BJKAE
and G11BJKAF anchor. They must cover every failure boundary, not execute in this
documentation phase.

## Privacy, accounting, observability, and rollback

Public evidence may contain only inherited approved content-free tokens and Git/
digest/path/procedure identities. It must not contain raw fd/wd/event/cookie/name,
identity tuples, actual size or content hashes, component bytes, mount ids/options/
fsid/flags, proc fd/maps/status/task bytes, addresses, capability masks, TCB host
details, private path, eligible/fixture/artifact/fixed input, source/test, key/
packet/output/PID, prompt, URL, secret, search evidence, model output, chat, or
private identifier. External failure is only content-free failed/unsupported.

All live roots, parser buffers, hashes, scan data, check fds, and mount snapshots
are destroyed on success/failure and have exact zero Git/public occurrence.

```text
necessary committed research documents consulted = 2
Git documentation identity/read commands before final checks = 8
eligible frozen metadata/content/actual-size queries = 0 / 0 / 0
project source/test reads = 0 / 0
fixture/artifact/fixed-input reads = 0 / 0 / 0
standard-library/DSO/proc reads = 0 / 0 / 0
executable/OpenSSL identity or execution = 0 / 0
owner/launcher/bootstrap/publisher/guardian execution = 0 / 0 / 0 / 0 / 0
openat2/inotify/statx/statmount/fstatfs/getdents/runtime/Git-publication = 0 / 0 / 0 / 0 / 0 / 0 / 0 / 0
mount/mmap/capability/proc-scan operations = 0 / 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
network/model/QQ = 0 / 0 / 0
source/test modifications = 0 / 0
new research documents = 1
stage/commit operations = 0 / 0
```

Pre-existing unrelated worktree state is untouched. While uncommitted, rollback
is deletion of this one G11BJKAD document. After separately authorized commit,
rollback is G11BJKAC commit `533a5c15218ac1646db233ac16e3ca4fff390cf7`.

## Known limitations and next gate

This correction does not execute or prove Linux ABI/filesystem/proc behavior.
Pinned-fd authority intentionally does not prove continuous pathname or mount-tree
stability. The local selector proves only self state under its single-thread rule;
external privileged raw/backing mutation is a named platform-TCB assumption. A
research threat model requiring resistance to that actor is unsupported.

```text
authorized after a G11BJKAD documentation commit =
  G11BJKAE independent correction check only
G11BJKAF correction anchor = unauthorized pending passing G11BJKAE
G11BJKAG bootstrap implementation = unauthorized pending G11BJKAF
G11BJKAH implementation check = unauthorized
G11BJKAI implementation anchor = unauthorized
G11BJKAJ source/test freeze = unauthorized
G11BJKAK freeze check = unauthorized
G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may infer mount ABA exclusion, relax openat2 resolution, invent
mount digest preimages, skip local selector fields, treat the platform TCB as a
local proof, or advance before passing G11BJKAE and subsequent G11BJKAF anchor.

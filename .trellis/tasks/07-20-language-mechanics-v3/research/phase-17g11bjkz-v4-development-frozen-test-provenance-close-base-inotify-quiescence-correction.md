# Phase-17G11BJKZ V4 development frozen-test provenance close-base/inotify-quiescence correction

## Correction decision and committed interval

Committed G11BJKY fails G11BJKX on owned base-fd close applicability and the
unsupported atomic pathname-linearization claim. G11BJKZ is a standalone
pre-content correction, not an anchor. It claims no passage and grants no
implementation, runtime, downstream, or eligible authority.

```text
G11BJKX failed correction commit =
  cfd80ff329f5b4b7d41101b3dde9d6540ae89119
G11BJKX document Git blob = d0eca33140ae5fb9edc04e11ab9d3938d35e00e8

G11BJKY fail-closed independent-check commit =
  aa61019d58ef6c7547d070a6598bf502338fc982
G11BJKY parent = cfd80ff329f5b4b7d41101b3dde9d6540ae89119
G11BJKY document Git blob = f259fafb39aba92062bafbcd42b771a55631f56e
G11BJKY changed paths = exactly one added G11BJKY research document

G11BJKY decision = fail closed
G11BJKZ phase = standalone correction, not anchor
G11BJKZ passing decision = not claimed
implementation/runtime/downstream/eligible authority = false
```

## Goal, variables, and scope

Goal:

```text
make every publisher-owned close applicable and individually observed in every
branch, and make public pathname authority depend on one exact inotify-observed
namespace-quiescent interval covering PRE_FILE through all final name checks
```

Variables changed are exactly parent-close applicability/observation versions,
runtime/quarantine projection versions, and namespace-quiescence authority.
Neutral wrapper v4, F v3, stdlib third-party rejection, the 114-literal catalog,
symbolic-HEAD G11BM-R, mapping/import v4/procedure v6, and normal 26/21 remain.

This interval reads only necessary committed research/Git identities. It does
not access eligible metadata/content/actual size, source/test, fixture, artifact,
fixed input, standard-library/DSO/proc content, executable identity, or runtime;
and executes no inotify/statx/openat, Python, OpenSSL, Git publication, test,
network, model, QQ, owner, launcher, publisher, or guardian operation.

## Correction 1: always-applicable close base

The global close order remains:

```text
stdout_write_fd
gate_read_fd
gate_write_fd
selector_unregister_stdout
selector_close
stdout_read_fd
process_evidence_fd
evidence_parent_fd
repository_root_fd
```

The exact always-applicable suffix for every safe-claim publication branch is:

```text
["evidence_parent_fd","repository_root_fd"]
```

Both fds exist before safe claim, remain parent-owned through publication prep,
must be closed in that order, and are additional to—not replaced by—the final
fd-set gate.

## Correction 2: complete parent-close applicability v2

```text
parent_close_applicability_v2=[
["schema","ascii_exact","phase-17g11-v2-parent-close-applicability-v2",128],
["schema_version","nonbool_int","exact_2",1],
["branch","ascii_exact_enum","no_process|unsafe_process|safe_existing_process|fork_failed_no_child|successful_fork|recovered_safe_process",128],
["applicable_operations","ordered_array","parent_close_operation_token_v1",1024],
["applicable_count","nonbool_int","decimal_2_to_9",1]
]
```

Complete cap is4,096. Arrays are exact:

| branch | exact applicable operation array | count |
| --- | --- | ---: |
| `no_process` | `evidence_parent_fd`, `repository_root_fd` | 2 |
| `unsafe_process` | `evidence_parent_fd`, `repository_root_fd` | 2 |
| `safe_existing_process` | `process_evidence_fd`, `evidence_parent_fd`, `repository_root_fd` | 3 |
| `fork_failed_no_child` | `stdout_write_fd`, `gate_read_fd`, `gate_write_fd`, `stdout_read_fd`, `process_evidence_fd`, `evidence_parent_fd`, `repository_root_fd` | 7 |
| `successful_fork` | `stdout_write_fd`, `gate_read_fd`, `gate_write_fd`, `selector_unregister_stdout`, `selector_close`, `stdout_read_fd`, `process_evidence_fd`, `evidence_parent_fd`, `repository_root_fd` | 9 |
| `recovered_safe_process` | `process_evidence_fd`, `evidence_parent_fd`, `repository_root_fd` | 3 |

Unsafe process collision is classified before opening process content or
creating stdout/gate/process fds, so only the base applies. Safe existing and
recovered process classification performs one bounded process-fd read/close and
adds that token. Fork-failed owns prefork pipe/process fds but never registers a
selector. Successful fork owns all nine. Any other subset/order/count stops.

## Correction 3: per-operation close outcome

```text
parent_close_outcome_record_v1=[
["operation","ascii_exact_enum","parent_close_operation_token_v1",64],
["outcome","ascii_exact_enum","succeeded|ebadf|eintr_ambiguous|oserror|unknown_error",64]
]
```

Record cap is256. `parent_close_observation_v2` exact root is:

```text
parent_close_observation_v2=[
["schema","ascii_exact","phase-17g11-v2-parent-close-observation-v2",128],
["schema_version","nonbool_int","exact_2",1],
["observation_state","ascii_exact","durably_observed",64],
["outcomes","ordered_array","parent_close_outcome_record_v1",4096],
["observed_count","nonbool_int","decimal_2_to_9",1],
["errors","ordered_array","parent_close_error_string_v1",4096],
["error_count","nonbool_int","decimal_0_to_9",1]
]
```

Complete cap is12,288. Outcomes occur exactly once for every applicability token,
in identical order; `observed_count == applicable_count`. Errors are the exact
ordered projection of non-`succeeded` outcomes as `<operation>:<outcome>`;
`error_count` equals that array length. No zero-applicability/not-applicable,
missing outcome, extra error, inference, or partial observation is encodable.
Final fd-set equality remains an independent mandatory gate.

## Correction 4: runtime projection v5 and quarantine v5

Exact complete runtime root is:

```text
g11bm_inherited_runtime_projection_v5=[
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

Cap remains196,608; every active early-quarantine branch has count2..9.

```text
g11bm_postclose_quarantine_v5=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-postclose-quarantine-v5",128],
["schema_version","nonbool_int","exact_5",1],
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
["inherited_runtime_projection","ordered_dict","g11bm_inherited_runtime_projection_v5",196608],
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

Cap remains1,048,576. Wrapper v4/F v3, selection/guardian/bootstrap, cleanup,
limitations, semantic hash, parent/mode/one-path, and no-G11BN remain unchanged.

## Correction 5: exact inotify watch domain

One watch interval is created separately for each module/DSO mapped-file record.
Before setup, the operator validates the relative token and opens/retains every
root directory and every relative parent directory, but not the final file.

The watched set is every unique retained directory that is a parent of one
controlled original component name:

```text
root parents R0..R(n-1) for root component names
mapped root Rn for the first relative component
each retained relative directory for its next component or final filename
```

Directories deduplicate only by exact live identity tuple. One live-only record
maps each watch descriptor to exact parent identity, role `root|relative`, and a
sorted unique set of controlled child-name bytes. Watch count is1..128, child
name count1..256 total, each name1..255 bytes, and complete mapping cap65,536.
Watch descriptors are positive unique non-bool ints. Raw wd/fd/name/identity
mapping is never public.

Exact live-only roots are:

```text
namespace_watch_record_v1=[
["watch_index","nonbool_int","decimal_0_to_127",3],
["watch_descriptor","nonbool_int","decimal_1_to_2147483647",10],
["parent_role","ascii_exact_enum","root|relative",16],
["parent_identity_sha256","lower_hex64","live_parent_identity_v1_sha256",64],
["controlled_child_names","ordered_array","private_component_name_v1",16384],
["requested_event_mask","ascii_exact","create_delete_move_attrib_self_unmount_v1",128],
["add_constraint","ascii_exact","IN_ONLYDIR",32]
]

namespace_quiescence_contract_v1=[
["schema","ascii_exact","phase-17g11-v2-namespace-quiescence-contract-v1",128],
["schema_version","nonbool_int","exact_1",1],
["inotify_init_flags","ascii_exact","IN_NONBLOCK|IN_CLOEXEC",64],
["watch_records","ordered_array","namespace_watch_record_v1",65536],
["watch_count","nonbool_int","decimal_1_to_128",3],
["read_chunk_cap","nonbool_int","exact_65536",5],
["aggregate_drain_cap","nonbool_int","exact_1048576",7],
["event_count_cap","nonbool_int","exact_4096",4],
["name_length_cap","nonbool_int","exact_256",3],
["interval_deadline_ns","nonbool_int","exact_30000000000",11],
["initial_drain_empty","bool","exact_true",5],
["final_drain_empty","bool","exact_true",5],
["mount_filesystem_preconditions_exact","bool","exact_true",5],
["public_projection_forbidden","bool","exact_true",5]
]
```

Record cap is32,768; contract cap is131,072. The objects are retained only in
private live memory until teardown and have exact zero public/Git occurrence.

## Correction 6: exact inotify setup and event grammar

Create exactly one fd with:

```text
inotify_init1(IN_NONBLOCK|IN_CLOEXEC)
```

For each unique watched parent in ascending mapping index, call
`inotify_add_watch` on exact private path `/proc/self/fd/<parent_fd_decimal>`.
The API follows that proc-fd link to the retained directory. Exact requested
event mask is:

```text
IN_CREATE|IN_DELETE|IN_MOVED_FROM|IN_MOVED_TO|IN_ATTRIB|
IN_DELETE_SELF|IN_MOVE_SELF|IN_UNMOUNT
```

`IN_ONLYDIR` is additionally required as an add-watch constraint. Returned wd
must match exactly one mapping record; repeated wd is allowed only for an exact
deduplicated parent identity and must not replace a different mask/name set.

The parser accepts only complete native Linux `struct inotify_event` records:

```text
wd:int32, mask:uint32, cookie:uint32, len:uint32, name[len]
```

Read chunk cap is65,536, aggregate drain cap1,048,576, event-count cap4,096,
name length cap256 including NUL/padding, and interval deadline is exactly
30,000,000,000 monotonic ns from successful inotify fd creation. EINTR continues
the same read; EAGAIN ends that drain. Zero-length read, short header/body,
overflowing len/alignment, unknown wd, invalid name padding, cap/deadline breach,
other error, or fd alias is failure.

Any parsed event is failure, regardless of whether its name is one controlled
name. `IN_Q_OVERFLOW` and `IN_IGNORED` are explicit failure even though they are
kernel-generated auxiliary masks. No event is logged or projected publicly.

## Correction 7: namespace-quiescence interval order

Exact order is:

```text
1 establish retained root/relative-parent fds and complete watch mapping
2 create inotify fd and add all watches
3 initial drain: first successful non-EINTR read result must be EAGAIN;
  any event/bytes is failure
4 run PRE_FILE root original-name reopen/equality
5 run PRE relative-parent/final-name reopen/equality
6 open retained final file; validate/read/hash under inherited caps
7 recheck final file and retained directory identities
8 run post-read relative reverse+forward final-name reopen/equality
9 run POST_FILE root reverse+forward original-name reopen/equality
10 construct candidate canonical record/digest bytes, not yet authoritative
11 final drain repeatedly to EAGAIN under aggregate cap/deadline
12 require zero events for the entire watched interval
13 remove watches in descending mapping index
14 close inotify fd once/noalias, then close mapped/root fds in inherited order
15 require final fd set; only then may candidate bytes become procedure authority
```

The interval begins after successful empty initial drain and includes PRE_FILE,
all mapped operations, every relative final check, POST_FILE, and candidate-byte
construction through the final EAGAIN. The authority is exact absence of any
queued watched namespace event across that interval plus all retained-fd/name
identity checks. G11BJKZ does not claim an atomic instantaneous pathname
linearization without watches.

Namespace-quiescence authority is historical and ends exactly at final EAGAIN.
Watch teardown/fd-set success is a later usability gate; it does not extend the
watched interval or claim the pathname remains unchanged afterward. Every later
privileged transition repeats a fresh interval before using current path state.

Watch removal uses `inotify_rm_watch(fd,wd)` once for every record. An
`IN_IGNORED` observed before teardown is failure. Expected teardown-generated
`IN_IGNORED` is not read: after all successful removals the inotify fd is closed
immediately. Remove/close ambiguity poisons before procedure authority.

## Correction 8: mount/filesystem support is fail-closed

Inotify directory events do not by themselves prove arbitrary mount-namespace
quiescence. Authorization additionally requires an exact private mount namespace
created before tracked children, recursive-private propagation, no untracked
process in that namespace, and CAP_SYS_ADMIN absent from effective, permitted,
inheritable, ambient, and bounding sets for every tracked process before watch
setup. Namespace identity remains unchanged through teardown.

Each watched parent must have `fstatfs` magic in this exact local supported set:

```text
EXT4_SUPER_MAGIC=0x0000EF53
XFS_SUPER_MAGIC=0x58465342
BTRFS_SUPER_MAGIC=0x9123683E
TMPFS_MAGIC=0x01021994
OVERLAYFS_SUPER_MAGIC=0x794C7630
SQUASHFS_MAGIC=0x73717368
EROFS_SUPER_MAGIC_V1=0xE0F5E1E2
```

Statfs type and statx mount-id are captured before watch setup and after final
drain and must be unchanged. `IN_UNMOUNT` is failure. Network, FUSE, automount,
unknown filesystem, shared mount namespace, retained mount capability, missing
mount-id/statfs support, or an environment whose mount/filesystem semantics are
not covered by this contract is exact `namespace_quiescence_unsupported_stopped`.
No root mapping/record/procedure authority is produced.

## Correction 9: event and failure precedence

```text
mount-namespace/filesystem precondition failure
-> retained parent/watch-domain construction failure
-> inotify create/add-watch/mapping failure
-> nonempty or malformed initial drain
-> PRE_FILE/relative binding failure
-> mapped open/read/hash/final identity failure
-> post-read relative/POST_FILE binding failure
-> candidate construction failure
-> any final-drain event/overflow/ignored/malformed/cap/deadline failure
-> watch-remove/inotify-close failure
-> mapped/root close or final-fd-set failure
-> procedure authority
```

An event is content-free authority to fail, never evidence to repair, retry,
identify an actor, or select a different root. Every later inherited module/DSO
recapture creates a fresh watch interval; prior quiescence is not reusable.

## Correction 10: active-zero catalog v3 delta

The exact committed 114 literals in G11BJKX catalog v2 remain unchanged. Catalog
v3 appends exactly these twelve unique literal strings and no other expansion:

```text
[
"parent_close_applicability_v1",
"phase-17g11-v2-parent-close-applicability-v1",
"parent_close_applicability_v1.schema_version=1",
"parent_close_applicability_v1.applicable_count=0",
"parent_close_observation_v1",
"phase-17g11-v2-parent-close-observation-v1",
"parent_close_observation_v1.schema_version=1",
"parent_close_observation_v1.observation_state=not_applicable",
"g11bm_inherited_runtime_projection_v4",
"g11bm_postclose_quarantine_v4",
"phase-17g11-v2-signing-guardian-postclose-quarantine-v4",
"g11bm_postclose_quarantine_v4.schema_version=4"
]
```

Exact catalog count is126, all unique. Matching remains exact path-scoped string
equality with no range/wildcard/family logic. Active close v2, runtime v5,
quarantine v5, inotify live roots, wrapper v4, F v3, R v1, guardian/bootstrap/
limitations v2, procedure v6, import v4, and normal cleanup token remain allowed.

## Correction 11: retained authority, caps, and cycle audit

```text
parent_close_applicability_v2 <=4096
parent_close_outcome_record_v1 <=256
parent_close_observation_v2 <=12288
g11bm_inherited_runtime_projection_v5 <=196608
g11bm_postclose_quarantine_v5 <=1048576
namespace_watch_record_v1 <=32768
namespace_quiescence_contract_v1 <=131072
```

Runtime nested descriptor caps total126,976, below196,608. Quarantine contains
one runtime projection. Watch roots are private live gates and enter no procedure,
claim, wrapper, G11BM, R, G11BN, or Git bytes. No close/watch object contains its
own commit or quarantine digest. Neutral base/F/R/procedure and 26/21 cycles stay
unchanged.

## Superseding topology

| phase | direct parent | exact changed paths |
| --- | --- | --- |
| G11BJKZ standalone correction | G11BJKY | this G11BJKZ document only |
| G11BJKAA independent correction check | G11BJKZ | one new G11BJKAA document only |
| G11BJKAB correction anchor | G11BJKAA, only if pass | one new G11BJKAB document only |
| G11BJKAC bootstrap implementation | G11BJKAB | authorized source/test plus one implementation record |
| G11BJKAD implementation check | G11BJKAC | one new G11BJKAD document only |
| G11BJKAE implementation anchor | G11BJKAD, only if pass | one new G11BJKAE document only |
| G11BJKAF source/test freeze | G11BJKAE | one freeze record; source/test unchanged |
| G11BJKAG freeze check | G11BJKAF | one new check document; source/test unchanged |

G11BJKZ is not an anchor. G11BJKAA is not an implementation phase.

## Independent check and mutation requirements

Future G11BJKAA and later authorized invented tests must cover:

- exact base `[evidence_parent_fd,repository_root_fd]` ownership in all six rows,
  unsafe/safe/fork/success/recovery additions, global order/count, and no zero
  applicability branch;
- complete applicability v2, outcome record, observation v2 roots; one outcome
  per applicable token; success/error derivation; duplicate/missing/reordered/
  extra/error-count mutants; and independent final-fd-set gate;
- complete34-field runtime v5 and26-field quarantine v5 roots/caps/domains,
  postcrash equality, semantic hash, cleanup/limitations, and no-G11BN;
- exact watch-domain dedup, wd/identity/name mapping, watch/child-name/table caps,
  proc-fd add-watch path, masks, IN_ONLYDIR, and private-only lifetime;
- inotify event parser header/len/alignment/name/wd/cookie behavior, EINTR/EAGAIN,
  short/zero/malformed, unknown wd, count/byte/deadline caps, all watched events,
  IN_Q_OVERFLOW, and premature IN_IGNORED;
- empty initial drain, PRE_FILE, relative/mapped/final checks, candidate freeze,
  final drain-to-EAGAIN, watch removal, generated ignored-event nonread, inotify
  close/noalias, mapped/root close, and final fd-set exact order;
- namespace interval mutation at every boundary, including create/delete/rename/
  attribute/self-delete/self-move/unmount, and proof that any event prevents
  procedure authority without repair/retry;
- private mount namespace/CAP_SYS_ADMIN/propagation identity, exact filesystem
  magic allowlist, statfs/mount-id stability, and unsupported mount/filesystem
  fail-closed behavior;
- retained stdlib thirteen-component rejection, literal catalog126 uniqueness/
  path scoping, neutral wrapper/F/R, procedure v6, and normal 26/21 mutants;
- exact G11BJKZ, G11BJKAA, G11BJKAB, G11BJKAC, G11BJKAD, G11BJKAE, G11BJKAF,
  and G11BJKAG topology, privacy, rollback, and no premature authority.

## Privacy, accounting, rollback, and next gate

Public evidence may contain content-free close branch/operation/outcome tokens,
approved path/module/DSO/procedure/Git/digest identities, cleanup policy, and
limitations. It must not contain raw fd/wd/event/cookie/name/errno, inotify queue
bytes, uid/gid/dev/inode/mount/statfs tuples, namespace ids/capability state,
private paths, proc content, output/wait/PID, eligible/fixture/artifact/fixed
input, project source/test, private key/packet, prompt, URL, secret, search
evidence, model output, chat, or private identifier.

Watch mapping, component buffers, event bytes, filesystem/mount observations,
and namespace capability checks are transient live-only. Failure emits only
content-free `namespace_quiescence_failed` or
`namespace_quiescence_unsupported_stopped` externally.

```text
necessary committed research documents consulted = 4
Git documentation identity/read commands before final checks = 13
eligible frozen metadata/content/actual-size queries = 0 / 0 / 0
project source/test reads = 0 / 0
fixture/artifact/fixed-input reads = 0 / 0 / 0
standard-library/DSO/proc reads = 0 / 0 / 0
executable/OpenSSL identity or execution = 0 / 0
owner/launcher/bootstrap/publisher/guardian execution = 0 / 0 / 0 / 0 / 0
inotify/statx/openat/runtime/Git-publication = 0 / 0 / 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
network/model/QQ = 0 / 0 / 0
source/test modifications = 0 / 0
new research documents = 1
stage/commit operations = 0 / 0
```

Pre-existing unrelated worktree state is untouched. While uncommitted, rollback
is deletion of this document. Its commit/blob are unavailable until separately
authorized documentation commit. G11BJKY remains fail-closed evidence.

This correction is documentation-only. If exact inotify, filesystem, private
mount namespace, capability-drop, queue, or teardown semantics are unavailable,
the path is unsupported and stops; no weaker sequential-scan authority exists.

```text
authorized after a G11BJKZ documentation commit = G11BJKAA independent check only
G11BJKZ passing decision = not claimed
G11BJKAB correction anchor = unauthorized pending passing G11BJKAA
G11BJKAC implementation = unauthorized pending G11BJKAB
G11BJKAD implementation check = unauthorized
G11BJKAE implementation anchor = unauthorized
G11BJKAF source/test freeze = unauthorized
G11BJKAG freeze check = unauthorized
G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may advance before a committed passing G11BJKAA and subsequent
G11BJKAB anchor. G11BJKZ itself is not an anchor.

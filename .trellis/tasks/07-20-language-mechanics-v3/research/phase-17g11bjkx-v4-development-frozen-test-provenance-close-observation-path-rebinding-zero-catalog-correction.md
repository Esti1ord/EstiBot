# Phase-17G11BJKX V4 development frozen-test provenance close-observation/path-rebinding/zero-catalog correction

## Correction decision and committed interval

Committed G11BJKW fails G11BJKV on parent-close meaning, pathname rebinding,
stdlib-relative third-party admission, and literal active-zero closure. G11BJKX
is the required standalone pre-content correction. It is not an anchor, claims
no passage, and grants no implementation, runtime, downstream, or eligible
authority.

```text
G11BJKV failed correction commit =
  8b7c250c646fe9ebee693bd5751ef28027ac30d3
G11BJKV document Git blob = 9df0663c9c310d3fbf90d633278875f63ec18212

G11BJKW fail-closed independent-check commit =
  151eda434e000e21ccf54986a54a8c925b02c478
G11BJKW parent = 8b7c250c646fe9ebee693bd5751ef28027ac30d3
G11BJKW document Git blob = 6f82d34dd1a526320fd8732aa62a9bc0f15fc0ca
G11BJKW changed paths = exactly one added G11BJKW research document

G11BJKW decision = fail closed
G11BJKX phase = standalone correction, not anchor
G11BJKX passing decision = not claimed
implementation/runtime/downstream/eligible authority = false
```

## Goal, hypothesis, variables, and scope

Goal:

```text
separate close applicability from durable observation, bind every public root
and mapped file to its original component names at one exact linearization point,
reject third-party stdlib-relative components, and replace every old-token family
description with a finite literal parser-zero set
```

Hypothesis:

```text
two explicit parent-close projections, PRE_FILE and POST_FILE name reopens,
relative-component filtering before record construction, and one literal zero
catalog close the remaining G11BJKW choices without changing G11BJKV topology
```

Variables changed are exactly:

- parent-close applicability/observation schemas, runtime projection v4, and
  quarantine v4 binding;
- root and mapped-file component re-open/equality/final-recheck/close order;
- stdlib module/DSO relative-component admission;
- literal active-zero catalog v2.

Neutral wrapper v4, G11BL-F v3, G11BM-R content and symbolic-HEAD authority,
guardian failure v2, bootstrap terminal v2, postclose limitations v2, public
root productions, mapping record v1, import policy v4, procedure v6, and normal
fd/spawn/session/pidfd/ACK/grant/mirror/RESULT/26/21 remain unchanged.

This interval is documentation-only. It reads only necessary committed research
and Git identities. It does not query eligible metadata/content/actual size;
read project source/test, fixture, artifact, fixed input, standard-library/DSO/
proc content; inspect executables; or execute statx/openat, Python, OpenSSL, Git
publication, tests, network, model, QQ, owner, launcher, publisher, guardian, or
runtime work.

## Correction 1: parent-close applicability is separate authority

The exact operation order remains:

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

`parent_close_applicability_v1` exact root is:

```text
parent_close_applicability_v1=[
["schema","ascii_exact","phase-17g11-v2-parent-close-applicability-v1",128],
["schema_version","nonbool_int","exact_1",1],
["branch","ascii_exact_enum","no_process|unsafe_process|fork_failed_no_child|successful_fork|recovered_safe_process",128],
["applicable_operations","ordered_array","parent_close_operation_token_v1",1024],
["applicable_count","nonbool_int","decimal_0_to_9",1]
]
```

Array order is the global order above, with no duplicate. Count equals length.
Exact branch mapping is:

| branch | applicable operations |
| --- | --- |
| `no_process` | exact empty array |
| `unsafe_process` | exact empty array |
| `fork_failed_no_child` | `stdout_write_fd`, `gate_read_fd`, `gate_write_fd`, `stdout_read_fd`, `process_evidence_fd`, `evidence_parent_fd`, `repository_root_fd` |
| `successful_fork` | all nine operations in global order |
| `recovered_safe_process` | all nine historical operations in global order |

Complete cap is4,096. A different subset/order/count is invalid.

## Correction 2: parent-close observation has one meaning

`parent_close_observation_v1` exact root is:

```text
parent_close_observation_v1=[
["schema","ascii_exact","phase-17g11-v2-parent-close-observation-v1",128],
["schema_version","nonbool_int","exact_1",1],
["observation_state","ascii_exact_enum","not_applicable|durably_observed",64],
["errors","ordered_array","parent_close_error_string_v1",4096],
["error_count","nonbool_int","decimal_0_to_9",1]
]
```

Error strings retain exact `<operation>:<category>` grammar and execution order.
Each error operation must occur in applicability and at most once; count equals
array length. Exact cross-object mapping is:

| applicability count | observation state | errors |
| ---: | --- | --- |
| 0 | `not_applicable` | exact empty array |
| 1..9 | `durably_observed` | exact retained array, empty iff every applicable close was durably observed without failure |

No `unobserved`, unknown, inferred, partial, or missing state is encodable. If
one applicable operation lacks durable success/error classification, publication
stops before G11BL/G11BM. Empty now has one meaning within each explicit state:
inapplicable when count0, observed zero failures when count is positive.

## Correction 3: complete inherited runtime projection v4

Runtime projection v4 replaces the old single error array with the two complete
objects at the same semantic position. Exact root/order is:

```text
g11bm_inherited_runtime_projection_v4=[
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
["parent_close_applicability","ordered_dict","parent_close_applicability_v1",4096],
["parent_close_observation","ordered_dict","parent_close_observation_v1",8192],
["unsafe_transport_projection","ordered_dict_or_none","retained_unsafe_transport_projection",4096]
]
```

Complete cap remains196,608. It has34 fields. All G11BJKV gate/process/unsafe
branch mappings remain, with the additional exact applicability/observation
cross-check. Recovered values byte-match process evidence. Structurally unused
closes use count0/not-applicable; applicable closes require durable observation.
There is no empty-array sentinel outside these objects.

## Correction 4: complete early quarantine G11BM v4

Only the runtime projection identity changes. Exact root is:

```text
g11bm_postclose_quarantine_v4=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-postclose-quarantine-v4",128],
["schema_version","nonbool_int","exact_4",1],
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
["inherited_runtime_projection","ordered_dict","g11bm_inherited_runtime_projection_v4",196608],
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

Canonical wrapper/encoder, semantic-payload out-of-root hash, O_EXCL/fsync/0400,
parent F v3, one-path Git publication, mode100644, cap1,048,576, cleanup/
limitations, permanent no-G11BN, and postcrash byte equality remain unchanged.

## Correction 5: exact root-name rebind primitive

Let retained root fds be `R0..Rn`, where R0 is `/`, each `name[i]` is the exact
original component byte string, and identity `I(fd)` is the exact fstat/statx
tuple `(type,dev,inode,mode,uid,gid,mount_id)`. Initial G11BJKV traversal and
double identity snapshot run first.

`rebind_root_names(phase)` is exact for `phase=PRE_FILE|POST_FILE`:

```text
for i=1..n:
  C[i]=openat(R[i-1],name[i],O_PATH|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)
  require I(C[i]) == I(R[i])
retain every C[i] until the full pass succeeds
for i=n..1:
  D[i]=openat(R[i-1],name[i],O_PATH|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)
  require I(D[i]) == I(R[i]) == I(C[i])
  close D[i] exactly once
close C[n]..C[1] exactly once
require all closes unambiguous and R0..Rn unchanged
```

Any open/type/identity/mount/name/close mismatch rejects the mapping. Rechecking
only retained R fds is insufficient and grants no authority. Exact original
component bytes are retained privately only until both rebind phases complete;
public path bytes remain the already approved canonical literal.

## Correction 6: complete mapped-file traversal and linearization

For each module/DSO public record, order is exact:

1. Validate root mapping and run `rebind_root_names(PRE_FILE)`.
2. Validate the complete relative token before any relative open.
3. Starting from retained Rn, open every nonfinal relative component with
   `O_PATH|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC`; retain each directory fd.
4. Open the final component with `O_RDONLY|O_NOFOLLOW|O_CLOEXEC`; require regular
   file, uid0, gid0, `(mode & 0o022)==0`, inherited size cap, and exact statx mask.
5. Reopen each original relative component name from its retained parent with
   `O_PATH|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC` for a directory and
   `O_PATH|O_NOFOLLOW|O_CLOEXEC` for the final file; compare exact identity/mount
   tuple and close each check fd.
6. Hash/read only from the retained final fd under inherited chunk/file caps.
7. Re-fstat/statx the retained final fd and every relative directory fd; require
   exact equality with pre-read tuples and unchanged file length/hash identity.
8. Repeat the same exact-flag relative name-reopen/equality pass in reverse then
   forward order.
9. Run `rebind_root_names(POST_FILE)` while R0..Rn and all mapped fds remain open.
10. At successful POST_FILE completion, freeze canonical mapping/relative record
    bytes and digests. This is the unique pathname-binding linearization point.
11. Close final file fd, then mapped directory fds deepest-to-root, then retained
    Rn..R1, then R0; every close is once/noalias/unambiguous.
12. Require the inherited final fd set before procedure bytes become usable.

Each relative name pass retains all of its check fds until that whole pass
succeeds, then closes check fds deepest-to-root before the next numbered step.
Any check-fd close ambiguity stops at that step.

No canonical record/digest is frozen before step10. A rename/rebind detected at
either phase or relative pass stops before READY. Every later inherited module/
DSO recapture before a privileged transition repeats this complete algorithm;
an earlier successful snapshot does not authorize a later pathname state.

## Correction 7: exact stdlib relative-component rejection

Relative token remains ASCII, nonempty, separator-normalized, at most192 bytes,
with no absolute prefix, empty component, `.` or `..`. Before any open, record,
or digest, every component is ASCII-lowercased and compared by exact equality to
this finite forbidden set:

```text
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
```

For root kinds `stdlib_source` and `stdlib_extension`, one match at any depth is
`third_party_relative_component_forbidden` and stops without opening that
component or constructing a module/DSO record. The same rule applies to a DSO
reference reached from a stdlib module. Root ownership/mode cannot override it.
Other root kinds retain their exact G11BJKV relative grammar and kind precedence.

## Correction 8: exact mapped-path failure precedence

```text
root syntax/production failure
-> initial root open/identity failure
-> PRE_FILE root-name rebind failure
-> relative syntax/third-party component failure
-> relative directory/final-file open or identity failure
-> pre-read relative-name binding failure
-> bounded read/hash failure
-> final retained-fd identity failure
-> post-read relative-name binding failure
-> POST_FILE root-name rebind failure
-> canonical record/digest freeze
-> close/final-fd-set failure
```

Every failure before freeze creates no public record. Close/fd-set failure after
freeze poisons the procedure before READY; frozen bytes do not become authority.
No path fallback, realpath, proc-fd text reconstruction, reopen-by-absolute-path,
symlink resolution, retry, or alternate root is authorized.

## Correction 9: exhaustive literal active-zero catalog v2

Matching uses exact UTF-8/ASCII string equality at the named parser path. There
is no prefix, suffix, version range, wildcard, regex, inferred domain, or family
expansion. The following finite lists are complete.

```text
forbidden_quarantine_literals_v2=[
"g11bm_postclose_quarantine_v1",
"phase-17g11-v2-signing-guardian-postclose-quarantine-v1",
"g11bm_postclose_quarantine_v1.schema_version=1",
"g11bm_postclose_quarantine_v1.reason",
"g11bm_postclose_quarantine_v2",
"phase-17g11-v2-signing-guardian-postclose-quarantine-v2",
"g11bm_postclose_quarantine_v2.schema_version=2",
"g11bm_postclose_quarantine_v3",
"phase-17g11-v2-signing-guardian-postclose-quarantine-v3",
"g11bm_postclose_quarantine_v3.schema_version=3",
"g11bm_inherited_runtime_projection_v2",
"g11bm_inherited_runtime_projection_v3",
"g11bm_inherited_runtime_projection_v3.parent_close_errors",
"parent_close_errors"
]

forbidden_guardian_failure_literals_v2=[
"guardian_failure_projection_v1"
]

forbidden_limitation_literals_v2=[
"postclose_quarantine_limitations_v1",
"postclose_quarantine_limitations_v1_sha256",
"qq-hermes.phase17.g11.postclose-quarantine-limitations.v1",
"retained_attempt_evidence_limitations",
"canonical_limitations_sha256",
"attempt_evidence_limitations_by_variant_v3",
"attempt_evidence_limitations_by_variant_v3_sha256"
]

forbidden_postclose_cleanup_literals_v2=[
"cleanup_status",
"cleanup_result",
"cleanup_success",
"cleanup_failure",
"subordinate_cleanup_status"
]

forbidden_wrapper_literals_v2=[
"g11bl_machine_wrapper_v1",
"phase-17g11-v2-attempt-evidence-wrapper-v1",
"g11bl_machine_wrapper_v1.schema_version=1",
"g11bl_machine_wrapper_v2",
"phase-17g11-v2-attempt-evidence-wrapper-v2",
"g11bl_machine_wrapper_v2.schema_version=2",
"g11bl_machine_wrapper_v3",
"phase-17g11-v2-attempt-evidence-wrapper-v3",
"g11bl_machine_wrapper_v3.schema_version=3",
"g11bl_machine_wrapper.guardian_failure_projection_or_none",
"g11bl_machine_wrapper.cleanup_observation",
"g11bl_machine_wrapper.evidence_variant=normal",
"g11bl_machine_wrapper.evidence_variant=postclose_failure_base"
]

forbidden_failure_literals_v2=[
"g11bl_postclose_failure_v1",
"phase-17g11-v2-signing-guardian-postclose-failure-v1",
"g11bl_postclose_failure_v1.schema_version=1",
"g11bl_postclose_failure_v2",
"phase-17g11-v2-signing-guardian-postclose-failure-v2",
"g11bl_postclose_failure_v2.schema_version=2"
]

forbidden_procedure_literals_v2=[
"signing_guardian_procedure_v1",
"signing_guardian_procedure_v2",
"signing_guardian_procedure_v3",
"signing_guardian_procedure_v4",
"signing_guardian_procedure_v5",
"phase-17g11-v2-signing-guardian-procedure-v1",
"phase-17g11-v2-signing-guardian-procedure-v2",
"phase-17g11-v2-signing-guardian-procedure-v3",
"phase-17g11-v2-signing-guardian-procedure-v4",
"phase-17g11-v2-signing-guardian-procedure-v5",
"signing_guardian_procedure_v1.schema_version=1",
"signing_guardian_procedure_v2.schema_version=2",
"signing_guardian_procedure_v3.schema_version=3",
"signing_guardian_procedure_v4.schema_version=4",
"signing_guardian_procedure_v5.schema_version=5",
"qq-hermes.phase17.g11.guardian-procedure.v1",
"qq-hermes.phase17.g11.guardian-procedure.v2",
"qq-hermes.phase17.g11.guardian-procedure.v3",
"qq-hermes.phase17.g11.guardian-procedure.v4",
"qq-hermes.phase17.g11.guardian-procedure.v5",
"guardian_procedure_v1_sha256",
"guardian_procedure_v2_sha256",
"guardian_procedure_v3_sha256",
"guardian_procedure_v4_sha256",
"guardian_procedure_v5_sha256",
"signing_guardian_procedure.python_executable_path",
"signing_guardian_procedure.python_executable_sha256",
"signing_guardian_procedure.python_version_string",
"signing_guardian_procedure.python_version_sha256",
"signing_guardian_procedure.libc_path_token",
"signing_guardian_procedure.libc_sha256",
"signing_guardian_procedure.loader_path_token",
"signing_guardian_procedure.loader_sha256"
]

forbidden_import_literals_v2=[
"import_policy_manifest_v1",
"import_policy_manifest_v2",
"import_policy_manifest_v3",
"phase-17g11-v2-signing-guardian-import-policy-v1",
"phase-17g11-v2-signing-guardian-import-policy-v2",
"phase-17g11-v2-signing-guardian-import-policy-v3",
"import_policy_manifest_v1.schema_version=1",
"import_policy_manifest_v2.schema_version=2",
"import_policy_manifest_v3.schema_version=3",
"import_policy_manifest.sys_modules_api",
"import_policy_manifest.sys_modules_container_type",
"import_policy_manifest.module_record_schema",
"import_policy_manifest.main_module_special_rule",
"import_policy_manifest.stdlib_source_roots",
"import_policy_manifest.stdlib_extension_roots",
"import_policy_manifest.python_executable_paths",
"import_policy_manifest.dynamic_loader_paths",
"import_policy_manifest.standard_system_dso_roots",
"import_policy_manifest.proc_maps_parser_version",
"import_policy_manifest.kernel_pseudo_vdso_allowed",
"import_policy_manifest.kernel_pseudo_vsyscall_allowed",
"import_policy_manifest.project_roots_forbidden",
"import_policy_manifest.site_forbidden",
"import_policy_manifest.custom_loader_forbidden",
"import_policy_manifest.third_party_extension_forbidden",
"import_policy_manifest.audit_python_add_hook_forbidden",
"import_policy_manifest.audit_native_add_hook_forbidden",
"import_policy_manifest.public_root_tokens",
"import_policy_manifest.g11bk_static_root_policy_sha256"
]

forbidden_bootstrap_literals_v2=[
"bootstrap_stop_projection_v1",
"bootstrap_stop_projection_v1.version=1",
"bootstrap_gate_state",
"active_child_terminal_state",
"g11bl_postclose_failure.bootstrap_gate_state",
"g11bl_postclose_failure.active_child_terminal_state"
]
```

Active parser occurrence count for every literal above is exact zero. The old
`bootstrap_gate_state` omission is closed. Path scoping preserves active
`cleanup_observation` in F v3/quarantine v4/G11BM-R and active normal
`cleanup_success_token`. Active wrapper v4, failure v3, runtime projection v4,
quarantine v4, guardian failure v2, bootstrap terminal v2, limitations v2,
procedure v6, import v4, mapping v1, and G11BM-R v1 remain allowed.

## Correction 10: retained authority, caps, and cycle audit

Neutral G11BL-B wrapper v4 remains19 fields and2,097,152 bytes. G11BL-F v3
remains24 fields, process cap65,536, and document cap131,072. G11BM-R retains
G11BJKV current-symbolic-HEAD CREATE/REUSE/STOP authority and cap131,072.
Procedure v6/import v4/mapping v1 roots, domains, and arithmetic remain exact.

```text
parent_close_applicability_v1 <=4096
parent_close_observation_v1 <=8192
g11bm_inherited_runtime_projection_v4 <=196608
g11bm_postclose_quarantine_v4 <=1048576
procedure v6 <=1048576
```

Runtime nested value caps remain below196,608 after replacing one4,096 error
array with4,096 applicability plus8,192 observation. Quarantine v4 contains one
runtime projection only. Neither close object contains quarantine digest or its
own future commit. Public path admission precedes procedure digest. No cycle or
normal G11BN root/frame addition is introduced.

## Superseding topology

| phase | direct parent | exact changed paths |
| --- | --- | --- |
| G11BJKX standalone correction | G11BJKW | this G11BJKX document only |
| G11BJKY independent correction check | G11BJKX | one new G11BJKY document only |
| G11BJKZ correction anchor | G11BJKY, only if pass | one new G11BJKZ document only |
| G11BJKAA bootstrap implementation | G11BJKZ | authorized source/test plus one implementation record |
| G11BJKAB implementation check | G11BJKAA | one new G11BJKAB document only |
| G11BJKAC implementation anchor | G11BJKAB, only if pass | one new G11BJKAC document only |
| G11BJKAD source/test freeze | G11BJKAC | one freeze record; source/test unchanged |
| G11BJKAE freeze check | G11BJKAD | one new check document; source/test unchanged |

G11BJKX is not an anchor. G11BJKY is not an implementation phase.

## Independent check and mutation requirements

Future G11BJKY and later authorized invented tests must cover:

- complete applicability/observation roots, all five branch operation arrays,
  order/count mutants, count0/not-applicable, positive-count/durably-observed,
  observed-empty, error membership, duplicate, unavailable, and partial states;
- complete34-field runtime projection v4, 196,608 cap, exact replacement position,
  recovered byte equality, and no standalone parent-close error sentinel;
- complete26-field quarantine v4, runtime-v4 binding, semantic out-of-root hash,
  F-v3 parent, cleanup/limitations, and permanent no-G11BN;
- root PRE_FILE/POST_FILE forward/reverse original-name openat checks, identity/
  mount equality, check-fd retention/close, rename/unlink/rebind mutants, and
  rejection when retained-fd fstat alone would pass;
- complete mapped relative traversal, final-file flags/type/owner/mode/statx/
  size/hash, pre-read/post-read name checks, freeze linearization, exact close
  order, final fd set, and repetition before later privileged transitions;
- relative syntax and ASCII-lower exact rejection of all thirteen third-party
  components at every depth for stdlib module and DSO records, before open/digest;
- failure precedence at every traversal step and absence of realpath/proc/path/
  symlink/retry/alternate-root fallback;
- literal equality against every zero-catalog v2 string, especially
  `bootstrap_gate_state`, and tests proving no prefix/range/wildcard expansion;
- path-scoped preservation of active cleanup observation and cleanup success,
  plus retained wrapper v4/F v3/R authority/procedure v6/normal 26/21 mutants;
- exact G11BJKX, G11BJKY, G11BJKZ, G11BJKAA, G11BJKAB, G11BJKAC, G11BJKAD,
  and G11BJKAE topology, privacy, rollback, and no premature access.

## Privacy, safety, accounting, rollback, and next gate

Public evidence may contain applicability branch/operation tokens, content-free
close categories, approved canonical paths, relative tokens, module/DSO/procedure
and Git/digest identities. It must not contain raw fd/errno, output/wait/PID,
uid/gid/dev/inode/mount tuples, rejected private paths, proc bytes, eligible/
fixture/artifact/fixed input, project source/test, private key/packet, prompt,
URL, secret, search evidence, model output, chat, or private identifier.

Root/mapped identity tuples, original component buffers, and name-check fds are
transient live validation only. Forbidden relative tokens yield one content-free
failure category and do not expose the rejected full path.

```text
necessary committed research documents consulted = 2
Git documentation identity/read commands before final checks = 7
eligible frozen metadata/content/actual-size queries = 0 / 0 / 0
project source/test reads = 0 / 0
fixture/artifact/fixed-input reads = 0 / 0 / 0
standard-library/DSO/proc reads = 0 / 0 / 0
executable/OpenSSL identity or execution = 0 / 0
owner/launcher/bootstrap/publisher/guardian execution = 0 / 0 / 0 / 0 / 0
statx/openat/runtime/Git-publication = 0 / 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
network/model/QQ = 0 / 0 / 0
source/test modifications = 0 / 0
new research documents = 1
stage/commit operations = 0 / 0
```

Pre-existing unrelated worktree state is untouched. While uncommitted, rollback
is deletion of this document. Its commit/blob are unavailable until separately
authorized documentation commit. G11BJKW remains fail-closed evidence.

This correction is documentation-only. Unsupported close observation, pathname
binding, relative component, or literal-catalog state stops rather than being
inferred or broadened.

```text
authorized after a G11BJKX documentation commit = G11BJKY independent check only
G11BJKX passing decision = not claimed
G11BJKZ correction anchor = unauthorized pending passing G11BJKY
G11BJKAA implementation = unauthorized pending G11BJKZ
G11BJKAB implementation check = unauthorized
G11BJKAC implementation anchor = unauthorized
G11BJKAD source/test freeze = unauthorized
G11BJKAE freeze check = unauthorized
G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may advance before a committed passing G11BJKY and subsequent
G11BJKZ anchor. G11BJKX itself is not an anchor.

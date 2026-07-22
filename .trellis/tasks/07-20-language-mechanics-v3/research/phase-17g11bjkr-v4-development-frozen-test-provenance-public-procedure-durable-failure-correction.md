# Phase-17G11BJKR V4 development frozen-test provenance public-procedure durable-failure correction

## Correction decision and committed interval

Committed G11BJKQ fails G11BJKP on the exact consumed-claim guardian-failure
branch, durable/public procedure bytes, DSO classification/binding, and two
remaining argv/maps framing choices. G11BJKR is a new standalone pre-content
correction. It is not an anchor, claims no passage, and grants no implementation,
runtime, downstream, or eligible authority.

```text
G11BJKP correction commit = 49c0bd127b6398397fa7ab5f1fd8e26179dfcf35
G11BJKP document Git blob = dcefad6f1bc0f720cf5e5aa48030b6f4a2e4727a

G11BJKQ fail-closed independent-check commit =
  328b0d27c140ffa7c9b415d758115b9e26714a87
G11BJKQ parent = 49c0bd127b6398397fa7ab5f1fd8e26179dfcf35
G11BJKQ document Git blob = 6be0070344ca285f9d9e0ebc8c5bad3e396be6d4
G11BJKQ changed paths = exactly one added G11BJKQ research document

G11BJKQ decision = fail closed
G11BJKR phase = standalone correction, not anchor
G11BJKR passing decision = not claimed
implementation/runtime/downstream/eligible authority = false
```

## Goal, hypothesis, baseline, variables, and scope

Goal:

```text
make the complete historical signing-guardian procedure public, privacy-safe,
bounded, and committed in G11BL; make guardian post-close exit75 a branch-total
G11BL/G11BM quarantine path; and remove remaining DSO/argv/maps choices without
changing any already-passing fd/session/packet/grant/RESULT/26-by-21 surface
```

Hypothesis:

```text
an append-only G11BL base/failure topology, one public procedure v5, root-token
relative identities, exact DSO precedence and interpreter binding, and durable
replacement records let postcrash verify historical bytes without re-running
sys.modules or proc maps and without publishing private live metadata
```

Baseline is committed G11BJKP as failed by committed G11BJKQ. Variables changed
are exactly:

- guardian exit75 observation, reap, G11BL failure evidence, G11BM quarantine,
  and publication precedence;
- procedure v5 privacy projection, cap, pre-fork sharing, and G11BL durability;
- DSO kind precedence and Python/libc/loader/extension index-digest binding;
- `/proc/self/exe`, proc-maps separator grammar, orig-argv-shape digest framing,
  and full static replacement records.

All G11BJKN/P passing direct-close, fd1/fd10-26, pidfd, posix-spawn, pipe, wait,
signal, ACK v4, projection 31,563-byte proof, mirror whitelist, grant digest,
actual READY/ARM/ACK, RESULT, cleanup, and exact 26-root/21-frame contracts are
retained unchanged. G11BJKR adds no G11BN field or signature frame.

This interval is documentation-only. It reads necessary committed research and
Git documentation identities. It does not query eligible metadata/content or
actual size; read project source/test, fixture, artifact, fixed input, standard-
library/DSO/proc runtime content; inspect executables; or execute Python,
OpenSSL, socket, pidfd, posix-spawn, test, network, model, or runtime operations.

## Correction 1: dedicated guardian post-close exit code

Guardian session-0 post-close enumeration has one dedicated terminal code:

```text
SIGNING_GUARDIAN_POSTCLOSE_ENUMERATION_FAILED_EXIT = 75
```

Exit75 is exact positive non-bool int75. It is distinct from inherited loader/
parent close failure exit74 and from every existing child/runtime semantic code.
Only failure of guardian's own enumeration after the successful owning close of
the pre-proven unique session0 endpoint may produce75.

On that failure guardian:

```text
sets poison terminal
accepts no SIGN
performs no OpenSSL spawn
best-effort zero/truncate/close private key and protocol resources
emits no RESULT
calls os._exit(75)
```

No other error maps to75. Cleanup failure does not replace75 in public reason;
it appears only as bounded subordinate cleanup status. If guardian cannot reach
the exact `_exit(75)` call, publisher's later observation is unknown/non-75 and
does not fabricate this branch.

## Correction 2: exact publisher liveness checkpoints and reap classification

After safe claim exists, publisher uses only:

```text
os.waitpid(guardian_pid, os.WNOHANG)
```

at these exact checkpoints:

```text
POST_CLAIM_PRE_BOOTSTRAP_GATE
PRE_EACH_BOOTSTRAP_OR_GIT_CHILD_CREATE
POST_EACH_BOOTSTRAP_OR_GIT_CHILD_REAP
PRE_G11BL_BASE_SNAPSHOT
POST_G11BL_BASE_COMMIT_OR_REUSE
PRE_G11BM_CONSTRUCTION
PRE_SIGN_CONNECT
PRE_SIGN_SEND
```

At every checkpoint:

- exact `(0,0)` means retained guardian direct child is not waitable and permits
  only the next named transition;
- exact `(guardian_pid,status)` is the targeted terminal reap and consumes the
  guardian status once; no second guardian wait is permitted;
- ECHILD, wrong PID/tuple/type, exception, EINTR ambiguity, or another result is
  external unknown-state stop with no success publication.

The checkpoint sequence applies only while guardian status is unconsumed. An
exact terminal reap ends guardian liveness polling permanently. Git children
used afterward solely to commit G11BL-B/G11BL-F/G11BM failure evidence follow
the inherited publication child protocol but perform no second guardian wait.

For a returned status, post-close failure classification requires
`os.WIFEXITED(status) is True` and `os.WEXITSTATUS(status) == 75`. Public
evidence records only `reap_kind="exited"`, `exit_code=75`, and checkpoint token;
raw wait status, PID, timing, and signal internals are forbidden. A different
terminal status follows its already inherited content-free guardian-failure
classification and may not use the post-close reason token.

If exit75 is observed before bootstrap gate release, publisher permanently
closes the gate without release. If a later checkpoint detects75 after a child
transition began, publisher closes any unreleased gate, creates no new child,
and applies the inherited targeted terminal stop/reap protocol to the one active
bootstrap/Git child before evidence publication. It does not parse that child's
output as success. No SIGN connection/send is attempted after waitability.

## Correction 3: append-only G11BL base and failure topology

Necessary committed protocol shows G11BL is a multi-path attempt-evidence commit
whose 0400 evidence files are not rewritten. A late exit75 may occur after a
normal G11BL commit. Therefore G11BJKR uses one append-only topology rather than
modifying a committed wrapper.

Every safe-claim branch first has one G11BL-B base attempt-evidence commit,
direct child of exact G11BK. Its admitted set is the inherited branch-specific
safe evidence set plus one mandatory public procedure wrapper path. For an early
post-close failure with no process, the exact set is:

```text
{safe_claim, g11bl_public_procedure_wrapper}
```

For a normal/reaped branch, inherited claim/process/receipt/transport powerset
rules remain and the wrapper is added once. Unsafe claim still has no G11BL and
cannot enter this correction.

After exit75 is terminally reaped, publisher creates G11BL-F, an exact one-path
direct child of G11BL-B that adds only the fixed post-close failure evidence
document. The wrapper and all prior evidence blobs remain byte-identical in the
G11BL-F tree.

Thus both early and late detection use exactly:

```text
G11BK
-> G11BL-B base attempt evidence containing full public procedure
-> G11BL-F one-path postclose failure evidence
-> G11BM permanent quarantine
```

If a normal G11BL-B already exists, it is reused only after exact direct-parent,
changed-path-set, tree/blob/mode, claim, wrapper, index, worktree, and lost-status
checks. If absent, publisher creates the minimal safe base above using inherited
P1 staging/commit rules. No branch rewrites G11BL-B or publishes G11BM directly
from G11BK.

For normal success, inherited `attempt_evidence_commit` remains the single
G11BL-B commit and must equal signed `g11bl_commit`. For this permanently
ineligible failure branch only, `g11bl_base_commit` names G11BL-B and terminal
`attempt_evidence_commit` names G11BL-F. G11BM parent equals that terminal
attempt-evidence commit. Because G11BN is exact forbidden, this branch does not
alter or weaken the successful-chain equality rule.

## Correction 4: public procedure v5 identity model

Descriptor types retain G11BJKP canonical semantics. New optional forms are
exact: `ascii_bounded_or_none` is either exact None or one bounded built-in ASCII
str; `lower_hex40_or_none` is either exact None or one canonical lowercase40
built-in str. `ordered_dict_or_none` is exact None or the named canonical object.
No string token spelling `None`, subclass, or other union value is accepted.

Procedure v5 public bytes contain no raw live `st_dev`, `st_ino`, PID, proc-maps
line, mapped virtual address, or absolute private runtime path. Those values are
used transiently only to validate live alias/file/map identity and are discarded
before canonical public construction.

Pinned public root tokens are exact ASCII enums:

```text
PYTHON_EXECUTABLE_ROOT
DYNAMIC_LOADER_ROOT
LIBC_ROOT
STDLIB_SOURCE_ROOT_<nonnegative decimal index>
STDLIB_EXTENSION_ROOT_<nonnegative decimal index>
STANDARD_SYSTEM_DSO_ROOT_<nonnegative decimal index>
```

Each token maps inside `import_policy_manifest` to one pinned canonical absolute
root used live but not copied into public module/DSO records. Public relative
path tokens are ASCII, separator-normalized, nonempty, contain no leading slash,
empty component, `.` or `..`, and are capped at192 bytes.

`public_file_identity_v1` exact root is:

```text
public_file_identity_v1=[
["root_token","ascii_bounded","pinned_public_root_token",64],
["relative_path_token","ascii_bounded","canonical_relative_path",192],
["file_length","nonbool_int","decimal_1_to_1073741824",10],
["file_sha256","lower_hex64","sha256",64]
]
```

Live capture must map exactly one validated absolute file to exactly one root
token plus relative token. Ambiguous root mapping, root escape, or inability to
remove the private absolute prefix stops. Public bytes never contain the live
absolute path.

## Correction 5: public DSO records and exact classification precedence

Live raw map/file validation retains G11BJKP nofollow/fstat/hash rules. After
dedupe by live `(st_dev,st_ino,absolute_path)`, each selected object is classified
by this first-match precedence:

```text
1 exact bound Python executable identity
2 exact registered dynamic-loader identity
3 exact registered libc identity
4 registered stdlib-extension path
5 other allowed standard-system DSO root
```

After an earlier match, that object is excluded from every later class. Each of
the first three exact identities must match one object. A stdlib extension must
match exactly one registered extension root after exclusion. Remaining standard
objects must match exactly one allowed system root. No-match, same-priority
multi-match, duplicate exact identity, or path/identity disagreement stops.
Overlapping loader/system and extension/system roots are therefore deterministic
and not required to be textually disjoint.

`python_dso_public_record_v2` exact root is:

```text
python_dso_public_record_v2=[
["record_index","nonbool_int","zero_based_index",3],
["root_token","ascii_bounded","pinned_public_root_token",64],
["relative_path_token","ascii_bounded","canonical_relative_path",192],
["identity_kind","ascii_exact_enum","python_executable|dynamic_loader|libc|stdlib_extension|standard_system_dso",64],
["file_length","nonbool_int","decimal_1_to_1073741824",10],
["file_sha256","lower_hex64","sha256",64]
]
```

Records sort by public `(root_token ASCII bytes, relative_path ASCII bytes,
identity_kind)` and then receive contiguous zero-based indexes. Per-record digest
uses domain `qq-hermes.phase17.g11.python-dso-public-record.v2` with
domain/NUL/u64 canonical record/final NUL. Complete-array digest uses independent
domain `qq-hermes.phase17.g11.python-dso-public-records.v2`, count, each
u64-length canonical record, and final NUL.

No public record contains dev/inode or absolute live path. The transient live
record and public record must agree on validated file length/SHA and the exact
root-relative mapping before raw metadata is discarded.

Public DSO count is1..512, each complete record cap is512 bytes, and the complete
array cap is262,144 bytes. Field/count/record/array overflow stops before module
references or procedure construction.

## Correction 6: actual interpreter binding through /proc/self/exe

Invocation token `/usr/bin/python` remains only the exact `sys.orig_argv[0]`
startup token. It is not assumed to be the mapped executable identity.

Actual interpreter binding is exactly:

```text
target = os.readlink("/proc/self/exe")
require type(target) is str, absolute canonical ASCII, no " (deleted)"
fd = os.open(target, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
target_stat = os.fstat(fd)
proc_exe_stat = os.stat("/proc/self/exe", follow_symlinks=True)
require both are the same regular [st_dev,st_ino,st_size]
bounded hash target fd under inherited file cap
repeat fstat and require stable identity/size/time fields
close fd and prove no alias
```

The validated target must equal the unique first-precedence live maps identity,
which becomes public DSO kind `python_executable`. Symlink ambiguity at the
resolved target, deleted target, nonregular file, maps mismatch, multiple
executable records, or invocation-token equality used as a substitute stops.

## Correction 7: Python/libc/loader and extension record bindings

Procedure public identities use one exact binding object:

```text
procedure_dso_binding_v1=[
["public_file_identity","ordered_dict","public_file_identity_v1",8192],
["dso_record_index","nonbool_int","zero_based_index",3],
["dso_record_sha256","lower_hex64","python_dso_public_record_v2_sha256",64]
]
```

Procedure `python_executable_identity`, `dynamic_loader_identity`, and
`libc_identity` each contain this object. The referenced DSO record kind must be
respectively `python_executable`, `dynamic_loader`, and `libc`; public root/
relative path, length, and SHA must be byte-equal between binding and record.
Indexes/digests must be unique and different across the three identities.

Every stdlib-extension module uses the same index/digest reference and requires
the referenced `stdlib_extension` DSO record to match its public file identity
byte-for-byte. Builtin/frozen/source modules use exact None. No identity can be
validated only by a separate path/SHA scalar detached from the DSO array.

`module_dso_public_reference_v2` exact root is:

```text
module_dso_public_reference_v2=[
["dso_record_index","nonbool_int","zero_based_index",3],
["dso_record_sha256","lower_hex64","python_dso_public_record_v2_sha256",64]
]
```

`python_module_public_record_v3` exact six-position root is:

```text
python_module_public_record_v3=[
["name","ascii_bounded","ascii_dotted_module_name",128],
["module_kind","ascii_exact_enum","builtin|frozen|stdlib_source|stdlib_extension",32],
["spec_origin_token","ascii_exact_enum","built-in|frozen|public_file_identity",32],
["loader_kind","ascii_bounded","exact_pinned_loader_token",128],
["file_identity_or_none","ordered_dict_or_none","public_file_identity_v1",512],
["dso_identity_or_none","ordered_dict_or_none","module_dso_public_reference_v2",128]
]
```

Builtin/frozen use their exact origin token and both identity positions None.
Source/extension use `spec_origin_token="public_file_identity"`; their validated
live `spec.origin` absolute path must project exactly to the nested public file
identity. Source DSO reference is None; extension reference is mandatory.
Complete module record cap is1024 bytes.

## Correction 8: exact proc-maps pathname grammar

The bounded `/proc/self/maps` reader remains G11BJKP. Each nonempty LF-terminated
ASCII line must match this one grammar:

```text
^(?<start>[0-9a-f]+)-(?<end>[0-9a-f]+)[ ]+
(?<perms>[r-][w-][x-][ps])[ ]+
(?<offset>[0-9a-f]+)[ ]+
(?<devmaj>[0-9a-f]+):(?<devmin>[0-9a-f]+)[ ]+
(?<inode>0|[1-9][0-9]*)
(?:[ ]+(?<pathname>.*))?$
```

The displayed line breaks are editorial; actual regex is the concatenation with
no LF inside. Field separators consume one-or-more ASCII space bytes. If a
pathname group exists, the entire separator run is consumed and the remainder
after it is pathname bytes exactly; internal/leading-after-separator spaces are
not reconstructed or collapsed. Empty pathname group is forbidden.

Tab, CR, NUL, non-ASCII, uppercase hex, malformed permissions, noncanonical
inode, invalid range, or unmatched line stops. Selected file pathname must be
absolute and contain no backslash escape, ` (deleted)` suffix, bracket token, or
NUL. Exact `[vdso]` and `[vsyscall]` are the only separately pinned executable
bracket exceptions; other executable anonymous/bracket/deleted/custom mappings
stop. Nonexecuting anonymous data mappings are ignored and never become public
records.

## Correction 9: orig argv shape digest and durable replacement records

`orig_argv_shape_sha256` canonical object exact root is:

```text
orig_argv_shape_v1=[
["schema","ascii_exact","phase-17g11-v2-orig-argv-shape-v1",128],
["schema_version","nonbool_int","exact_1",1],
["first7","ordered_array","exact_python_isolated_c_prefix",512],
["entry_literal_length","nonbool_int","decimal_1_to_1048576",7],
["entry_literal_sha256","lower_hex64","sha256",64]
]
```

`first7` is exactly `[/usr/bin/python,-I,-S,-E,-s,-B,-c]` as seven built-in
strings. Digest preimage is:

```text
domain="qq-hermes.phase17.g11.orig-argv-shape.v1"
domain || NUL
u64be(canonical_object_length)
canonical_object_bytes
final NUL
```

The SHA field inside the canonical object is lowercase64 ASCII, not raw digest
bytes. `orig_argv_shape_sha256` is lowercase64 SHA-256 of the complete preimage.

Static replacement records are exact two-element arrays:

```text
static_replacement_record_v1=[
["placeholder_ascii","ascii_bounded","template_placeholder",128],
["replacement_ascii","ascii_bounded","static_identity_ascii",4096]
]
```

Records are ordered by first placeholder occurrence in committed G11BK template
bytes. Placeholder names are unique; each appears exactly once; every template
placeholder is consumed; replacement values contain no placeholder opener and
no literal/procedure/packet-derived value. Count is1..256, per-record cap4352,
and complete array cap65,536.

Durable replacement values are restricted to public static ASCII authority:
canonical commits/blobs/SHA, fixed protocol/schema/root/path tokens, bounded
nonsecret integers, and canonical booleans. Absolute private runtime paths, raw
dev/inode/PID/fd, secrets, raw eligible/source/test content, and runtime-derived
module/DSO values are forbidden.

`render_v1` performs one left-to-right, nonrecursive byte replacement using that
ordered array. Startup manifest carries template blob/SHA, record count, complete
records, records digest, and orig-argv-shape digest. Procedure v5 carries that
startup object once at its exact root position. Canonical
records digest uses domain
`qq-hermes.phase17.g11.guardian-static-replacements.v1` with count, each
u64-length canonical record, and final NUL.

Postcrash reads the committed G11BK template blob and the durable records from
G11BL procedure v5, re-runs `render_v1`, and requires reconstructed length/SHA
equal procedure entry fields and startup orig-argv-shape digest. It never infers
replacement values from current environment or private memory.

## Correction 10: privacy-safe procedure manifest v5

Procedure v5 supersedes v4 as the unique active public procedure. Exact schema
is `phase-17g11-v2-signing-guardian-procedure-v5`, version5. Procedure v1-v4
schemas/digests/domain tokens have exact zero active authority.

Exact root descriptor order is:

```text
signing_guardian_procedure_v5=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-procedure-v5",128],
["schema_version","nonbool_int","exact_5",1],
["protocol_identifier","ascii_exact","phase-17g11-terminal-artifact-verification-v2",256],
["g11bk_commit","lower_hex40","signed_g11bk_commit",40],
["g11bk_document_blob","lower_hex40","signed_g11bk_document_blob",40],
["python_executable_identity","ordered_dict","procedure_dso_binding_v1",8192],
["dynamic_loader_identity","ordered_dict","procedure_dso_binding_v1",8192],
["libc_identity","ordered_dict","procedure_dso_binding_v1",8192],
["startup_manifest","ordered_dict","startup_manifest_v3",131072],
["entry_literal_length","nonbool_int","decimal_1_to_1048576",7],
["entry_literal_sha256","lower_hex64","sha256",64],
["python_module_records","ordered_array","python_module_public_record_v3",524288],
["python_module_records_count","nonbool_int","decimal_1_to_512",3],
["python_module_records_sha256","lower_hex64","python_module_public_records_v3_sha256",64],
["python_dso_records","ordered_array","python_dso_public_record_v2",262144],
["python_dso_records_count","nonbool_int","decimal_1_to_512",3],
["python_dso_records_sha256","lower_hex64","python_dso_public_records_v2_sha256",64],
["import_policy_manifest","ordered_dict","import_policy_manifest_v3",32768],
["posix_spawn_manifest","ordered_dict","retained_g11bjkn_posix_spawn_manifest",32768],
["openssl_identity","ordered_dict","retained_g11bjkn_openssl_identity",4096],
["guardian_mode_manifest","ordered_dict","retained_g11bjkn_guardian_mode_manifest",16384],
["cleanup_manifest","ordered_dict","retained_g11bjkn_cleanup_manifest",8192]
]
```

`startup_manifest_v3` exact complete root is:

```text
startup_manifest_v3=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-startup-manifest-v3",128],
["schema_version","nonbool_int","exact_3",1],
["interpreter_invocation_token","ascii_exact","/usr/bin/python",128],
["orig_argv_api","ascii_exact","sys.orig_argv",64],
["orig_argv_container_type","ascii_exact","builtins.list",32],
["orig_argv_element_type","ascii_exact","builtins.str",32],
["orig_argv_length","nonbool_int","exact_8",1],
["orig_argv_prefix","ordered_array","exact_python_isolated_c_prefix",512],
["literal_encoding","ascii_exact","ascii_utf8_byte_identity",64],
["guardian_entry_template_git_blob","lower_hex40","g11bk_authorized_git_blob",40],
["guardian_entry_template_sha256","lower_hex64","sha256",64],
["static_replacement_records","ordered_array","static_replacement_record_v1",65536],
["static_replacement_records_count","nonbool_int","decimal_1_to_256",3],
["static_replacement_manifest_sha256","lower_hex64","static_replacements_v1_sha256",64],
["orig_argv_shape_sha256","lower_hex64","orig_argv_shape_v1_sha256",64],
["environment","ordered_dict","guardian_startup_environment_v1",4096]
]
```

The complete replacement array/count/digest occur exactly once, inside
`startup_manifest_v3`; because startup is a procedure root field, procedure v5
durably contains the full replacement authority without duplicate serialization.

`python_module_public_record_v3` retains G11BJKP module name/kind/loader order,
but replaces live path/dev/inode identity with `public_file_identity_v1` and
uses only DSO index/record-digest reference. It contains no raw live metadata.

`import_policy_manifest_v3` exact root is:

```text
import_policy_manifest_v3=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-import-policy-v3",128],
["schema_version","nonbool_int","exact_3",1],
["fixed_import_order","ordered_array","retained_fixed_import_order",4096],
["public_root_tokens","ordered_array","unique_public_root_token_set",4096],
["g11bk_public_root_policy_sha256","lower_hex64","g11bk_static_root_policy_sha256",64],
["dso_classification_precedence","ordered_array","python_loader_libc_extension_system",512],
["module_allowed_kinds","ordered_array","builtin_frozen_source_extension",256],
["proc_maps_path","ascii_exact","/proc/self/maps",128],
["proc_maps_cap","nonbool_int","exact_8388608",7],
["proc_maps_parser","ascii_exact","linux_proc_maps_ascii_regex_v2",128],
["proc_self_exe_api","ascii_exact","os.readlink:/proc/self/exe",128],
["file_open_flags","ordered_array","O_RDONLY|O_CLOEXEC|O_NOFOLLOW",256],
["file_hash_chunk_cap","nonbool_int","exact_65536",5],
["file_identity_cap","nonbool_int","exact_1073741824",10],
["raw_dev_inode_public_forbidden","bool","exact_true",5],
["absolute_runtime_path_public_forbidden","bool","exact_true",5],
["custom_or_third_party_mapping_forbidden","bool","exact_true",5],
["audit_python_native_add_hook_forbidden","bool","exact_true",5]
]
```

Procedure v5 digest framing is:

```text
domain="qq-hermes.phase17.g11.guardian-procedure.v5"
domain || NUL
u64be(procedure_canonical_length)
procedure_canonical_bytes
final NUL
```

Every active `signing_guardian_procedure_sha256` descriptor domain becomes
`guardian_procedure_v5_sha256` in READY, durable projection, safe claim, process
and G11BL projections. Old v1-v4 domains are rejected.

## Correction 11: procedure v5 public caps and pre-fork sharing

Complete procedure v5 canonical cap is exactly1,048,576 bytes:

```text
python_module_records <= 524288
python_dso_records <= 262144
all remaining procedure bytes <= 262144
524288 + 262144 + 262144 = 1048576
```

Public record/count bounds are:

```text
module count 1..512; each module record <=1024
DSO count 1..512; each DSO record <=512
replacement count 1..256; each replacement record <=4352;
replacement array <=65536
```

Envelope partition is exact:

```text
startup_manifest <=131072
import_policy_manifest <=32768
posix_spawn_manifest <=32768
openssl_identity <=4096
guardian_mode_manifest <=16384
cleanup_manifest <=8192
three procedure DSO bindings <=24576
fixed scalars/counts/digests/root keys/punctuation <=12288
total envelope <=262144
```

The partition sums exactly:
`131072+32768+32768+4096+16384+8192+24576+12288=262144`.

Validation priority is record field -> record cap -> count -> individual array
cap -> envelope component cap -> aggregate envelope -> complete procedure. A
larger later cap never overrides an earlier one. Actual runtime size is not an
authority; any cap overflow fails closed.

Before the pre-key guardian fork, original publisher constructs one canonical
public procedure v5 object, verifies privacy projection and caps, and freezes
exact immutable bytes/digest. Fork occurs only after this point. Publisher and
guardian therefore retain byte-identical inherited memory copies. Guardian
recomputes digest before READY; publisher compares exact READY digest with its
own bytes. No post-fork module/DSO capture changes procedure bytes.

Live raw dev/inode/maps/absolute-path capture is separately discarded after the
public projection equality check. It is never written to claim, process, G11BL,
G11BM, Git, logs, or public procedure bytes.

## Correction 12: durable G11BL public procedure wrapper

Fixed wrapper path token is:

```text
phase-17g11bl-v4-development-frozen-test-provenance-attempt-evidence.md
```

It is under the already verified task research directory. Creation uses inherited
component-wise parent verification, O_EXCL nofollow mode0600, complete write,
file fsync, fchmod0400, mode fsync, research-directory fsync, close/noalias, and
bounded retained bytes. It is staged in every safe G11BL-B commit and never
rewritten.

The document contains exactly one machine wrapper:

````text
<!-- QQ-HERMES:G11BL-MACHINE:BEGIN -->
```json
<one canonical JSON object line>
```
<!-- QQ-HERMES:G11BL-MACHINE:END -->
````

Every displayed line, including the final end marker, terminates with one LF.
No narrative or second JSON line is allowed. Complete document cap is2,097,152:

```text
signing_guardian_procedure_manifest <=1048576
all other wrapper fields/projections/keys/punctuation/framing <=1048576
total <=2097152
```

Exact machine object root is:

```text
g11bl_machine_wrapper_v2=[
["schema","ascii_exact","phase-17g11-v2-attempt-evidence-wrapper-v2",128],
["schema_version","nonbool_int","exact_2",1],
["status","ascii_exact","attempt_evidence_frozen",64],
["protocol_identifier","ascii_exact","phase-17g11-terminal-artifact-verification-v2",256],
["attempt_id","lower_hex64","sha256",64],
["g11bk_commit","lower_hex40","git_commit",40],
["g11bk_document_blob","lower_hex40","git_blob",40],
["evidence_variant","ascii_exact_enum","normal|postclose_failure_base",64],
["claim_path_token","ascii_bounded","fixed_claim_basename",128],
["claim_git_blob","lower_hex40","git_blob",40],
["claim_sha256","lower_hex64","safe_claim_sha256",64],
["claim_projection","ordered_dict","retained_safe_claim_projection",65536],
["process_path_token_or_none","ascii_bounded_or_none","fixed_process_basename",128],
["process_git_blob_or_none","lower_hex40_or_none","git_blob",40],
["process_projection_or_none","ordered_dict_or_none","retained_process_projection",65536],
["signing_guardian_procedure_manifest","ordered_dict","signing_guardian_procedure_v5",1048576],
["signing_guardian_procedure_sha256","lower_hex64","guardian_procedure_v5_sha256",64],
["guardian_failure_projection_or_none","ordered_dict_or_none","guardian_failure_projection_v1",4096],
["limitations","ordered_array","retained_attempt_evidence_limitations",65536],
["limitations_sha256","lower_hex64","canonical_limitations_sha256",64]
]
```

Procedure object canonical re-encoding must equal publisher's pre-fork immutable
bytes and digest. Claim/process projections carry the same procedure digest and
five guardian digests. For early exit75, process fields are exact None and
failure projection records reason/reap checkpoint. For normal base, failure is
None and inherited process projection applies.

G11BL-B commit verification requires exact parent G11BK, admitted path set plus
this one wrapper, wrapper path/mode/blob, claim blob/SHA/projection, full
procedure canonical bytes/digest, no extra path, clean index/worktree, and exact
lost-status direct-child reuse. The wrapper path occurs once and its Git blob is
recomputed from exact retained document bytes before staging.

## Correction 13: exact G11BL-F post-close failure evidence

Fixed one-path addition token is:

```text
phase-17g11bl-v4-development-frozen-test-provenance-signing-guardian-postclose-failure.md
```

It uses the same O_EXCL/fsync/0400/parent-fsync/close discipline and cap65,536.
File bytes are exactly one canonical JSON object followed by one LF, with no
Markdown or second line. Exact canonical machine root is:

```text
g11bl_postclose_failure_v1=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-postclose-failure-v1",128],
["schema_version","nonbool_int","exact_1",1],
["status","ascii_exact","failure_evidence_frozen",64],
["reason","ascii_exact","signing_guardian_postclose_enumeration_failed",128],
["protocol_identifier","ascii_exact","phase-17g11-terminal-artifact-verification-v2",256],
["attempt_id","lower_hex64","sha256",64],
["g11bk_commit","lower_hex40","git_commit",40],
["g11bl_base_commit","lower_hex40","git_commit",40],
["claim_sha256","lower_hex64","safe_claim_sha256",64],
["signing_guardian_procedure_sha256","lower_hex64","guardian_procedure_v5_sha256",64],
["g11bl_wrapper_path_token","ascii_exact","phase-17g11bl-v4-development-frozen-test-provenance-attempt-evidence.md",256],
["g11bl_wrapper_git_blob","lower_hex40","git_blob",40],
["guardian_reap_kind","ascii_exact","exited",32],
["guardian_exit_code","nonbool_int","exact_75",2],
["guardian_reap_checkpoint","ascii_exact_enum","guardian_liveness_checkpoint",128],
["bootstrap_gate_state","ascii_exact_enum","never_released|closed_before_child|active_child_stopped",64],
["active_child_terminal_state","ascii_exact_enum","none|terminally_reaped_failure",64],
["process_evidence_git_blob_or_none","lower_hex40_or_none","git_blob",40],
["process_projection_or_none","ordered_dict_or_none","retained_process_projection",4096],
["sign_seen","bool","exact_false",5],
["result_seen","bool","exact_false",5],
["g11bn_forbidden","bool","exact_true",5]
]
```

G11BL-F parent is exact G11BL-B. Changed path set is exactly this one new file;
all G11BL-B tree entries, especially claim and wrapper blobs, are unchanged.
The file contains no final G11BL-F commit identity, so no self-reference exists.
Commit success/lost-status reuse requires exact parent, one path, mode0400, blob,
tree preservation, index/worktree cleanliness, and no second commit.

## Correction 14: exact G11BM post-close quarantine record

G11BM uses its inherited one-machine-wrapper document and one-path publication
lifecycle. For this branch the unique machine schema is
`phase-17g11-v2-signing-guardian-postclose-quarantine-v1`, version1, with root:

```text
g11bm_postclose_quarantine_v1=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-postclose-quarantine-v1",128],
["schema_version","nonbool_int","exact_1",1],
["status","ascii_exact","attempt_quarantined",64],
["reason","ascii_exact","signing_guardian_postclose_enumeration_failed",128],
["protocol_identifier","ascii_exact","phase-17g11-terminal-artifact-verification-v2",256],
["attempt_id","lower_hex64","sha256",64],
["g11bk_commit","lower_hex40","git_commit",40],
["g11bk_document_blob","lower_hex40","git_blob",40],
["g11bl_base_commit","lower_hex40","git_commit",40],
["attempt_evidence_commit","lower_hex40","g11bl_failure_commit",40],
["g11bl_wrapper_git_blob","lower_hex40","git_blob",40],
["g11bl_failure_evidence_git_blob","lower_hex40","git_blob",40],
["claim_sha256","lower_hex64","safe_claim_sha256",64],
["signing_guardian_procedure_sha256","lower_hex64","guardian_procedure_v5_sha256",64],
["guardian_reap_projection","ordered_dict","guardian_failure_projection_v1",4096],
["bootstrap_projection","ordered_dict","bootstrap_stop_projection_v1",4096],
["process_projection_or_none","ordered_dict_or_none","retained_process_projection",4096],
["publication_precedence","ascii_exact","safe_claim_then_postclose_exit75_before_later_semantics",128],
["sign_seen","bool","exact_false",5],
["result_seen","bool","exact_false",5],
["g11bn_forbidden","bool","exact_true",5],
["quarantine_permanent","bool","exact_true",5],
["limitations","ordered_array","postclose_quarantine_limitations_v1",65536]
]
```

G11BM parent is exact G11BL-F and
`attempt_evidence_commit == G11BL-F`. `g11bl_base_commit` is its direct parent.
Claim/procedure/wrapper/failure blobs must match the G11BL-F tree exactly.
Guardian reap projection contains only exited/75/checkpoint; bootstrap projection
contains gate/active-child terminal tokens; no raw PID/status/output enters.

Nested projections are exact:

```text
guardian_failure_projection_v1=[
["reason","ascii_exact","signing_guardian_postclose_enumeration_failed",128],
["reap_kind","ascii_exact","exited",32],
["exit_code","nonbool_int","exact_75",2],
["reap_checkpoint","ascii_exact_enum","guardian_liveness_checkpoint",128]
]

bootstrap_stop_projection_v1=[
["gate_state","ascii_exact_enum","never_released|closed_before_child|active_child_stopped",64],
["active_child_terminal_state","ascii_exact_enum","none|terminally_reaped_failure",64]
]
```

Publication precedence is:

```text
unsafe claim or unsafe required G11BL path -> inherited unsafe/external stop
safe claim + exact guardian exit75 -> this postclose quarantine reason
all bootstrap/process/receipt/transport observations -> subordinate diagnostics
G11BL-B/G11BL-F/G11BM Git publication failure -> external publication stop
never runtime success and never G11BN
```

This G11BM is permanently quarantined on fresh and restart paths. No later
guardian, signature, result, clean repository, or operator action upgrades it.

## Correction 15: process/G11BL projections and postcrash parser

Process line1, when it exists, retains the exact procedure v5 digest and five
guardian digests; it does not embed the full manifest. G11BL wrapper process
projection must byte-match that line. If exit75 is detected before a process
exists, process path/blob/projection are exact None in wrapper, failure evidence,
and G11BM.

Postcrash parser for a purported post-close branch requires:

1. exact G11BM one-path child of G11BL-F and exact quarantine schema/reason;
2. exact G11BL-F one-path child of G11BL-B, containing only the fixed failure
   file addition and preserving every base blob;
3. exact G11BL-B ancestry from G11BK and branch-admitted claim/process set plus
   one wrapper path;
4. bounded cap+1 read and exact wrapper markers/one JSON line;
5. extraction of the unique `signing_guardian_procedure_manifest` object and
   adjacent digest;
6. canonical re-encode under procedure v5 descriptors/caps, recompute v5
   domain digest, and compare wrapper/claim/process/failure/G11BM digests;
7. validate full replacement records, G11BK template render, entry digest,
   public module/DSO record digests/index references, procedure DSO bindings,
   startup/import/spawn/OpenSSL/guardian/cleanup objects;
8. validate exit75 reap/gate/process projections and exact false SIGN/RESULT/
   true no-G11BN/permanent-quarantine values.

Postcrash never re-runs historical `sys.modules`, `/proc/self/maps`, file hashes,
or current loader classification. The committed public manifest is the
historical preimage; current runtime state is irrelevant.

For a normal success chain, the same G11BL-B wrapper extraction/re-encoding and
procedure digest checks run before the inherited signed G11BN checks. SIGN live
guardian compares claim procedure digest with its immutable in-memory manifest;
the signature continues to bind the claim SHA and committed `g11bl_commit`
indirectly through the unchanged 21 frames.

## Correction 16: no G11BN root/frame addition

The full manifest is committed only in G11BL wrapper. READY, projection, safe
claim, process, and SIGN carry its digest according to inherited fields. G11BN
retains exact 26-key root and exact21 signed frames; no procedure object, module/
DSO record, failure token, or new digest field is added.

Successful G11BN already signs `claim_sha256` and `g11bl_commit`. The claim binds
procedure v5 digest; the committed G11BL tree supplies the full manifest preimage.
Thus the existing signature indirectly binds full procedure bytes without a new
root/frame. Failure G11BL-F/G11BM branches are never signable.

## Correction 17: cycle, privacy, cap, and failure-precedence audit

Dependency graph is acyclic:

```text
G11BK template + durable replacement records
-> rendered literal/orig argv shape
-> live raw module/DSO validation
-> privacy-safe public records and procedure v5 bytes/digest
-> pre-key fork shared publisher/guardian copies
-> READY/ARM/ACK/claim
-> G11BL-B wrapper committing full procedure
-> optional G11BL-F exit75 evidence
-> G11BM quarantine or normal SIGN/RESULT/G11BN path
```

Neither procedure, wrapper, nor failure document contains its own future commit
identity. G11BL-F references only its parent G11BL-B. G11BM references already
committed parents/blobs and contains no own commit. No self-reference exists.

Privacy audit: public procedure and wrapper contain only pinned root tokens,
relative path tokens, lengths, hashes, kinds, indexes/digests, static replacement
ASCII, schemas, and content-free booleans/tokens. Raw dev/inode/PID/wait status/
maps lines/virtual addresses/absolute private runtime paths and file bytes have
exact zero occurrence in public bytes.

Cap audit:

```text
procedure v5 <=1048576
G11BL wrapper procedure <=1048576
G11BL wrapper remaining bytes <=1048576
G11BL wrapper document <=2097152
G11BL-F failure document <=65536
G11BM inherited document <=1048576
```

Failure precedence is total: unsafe authority prevents this branch; exact safe
claim plus terminal exit75 selects it; later runtime observations are subordinate;
publication failures remain external; no row can become G11BN.

Retained audit: guardian parent fd1, fd10-26, pidfd, spawn actions/pipes, ACK v4,
projection cap, safe mirrors, private-key-fd zero, actual packet digests, RESULT
four-field mapping, and 26/21 are unchanged.

## Superseding topology

| phase | direct parent | exact changed paths |
| --- | --- | --- |
| G11BJKR standalone correction | G11BJKQ | this G11BJKR research document only |
| G11BJKS independent correction check | G11BJKR | one new G11BJKS research document only |
| G11BJKT correction anchor | G11BJKS, only if pass | one new G11BJKT research document only |
| G11BJKU bootstrap implementation | G11BJKT | authorized bootstrap source/test and one new G11BJKU implementation record |
| G11BJKV implementation check | G11BJKU | one new G11BJKV research document only |
| G11BJKW implementation anchor | G11BJKV, only if pass | one new G11BJKW research document only |
| G11BJKX source/test freeze | G11BJKW | one new G11BJKX freeze record; source/test unchanged |
| G11BJKY freeze check | G11BJKX | one new G11BJKY research document only; source/test unchanged |

G11BJKR is not an anchor. G11BJKS is not an implementation phase.

## Independent check and mutation requirements

Future G11BJKS documentation checking and later authorized invented tests must
cover at least:

- guardian-only exit75 versus inherited exit74/other statuses, cleanup secondary
  failures, every exact WNOHANG checkpoint, `(0,0)`/targeted reap/ECHILD/wrong
  PID/status, gate never-release, active-child stop/reap, and no SIGN/RESULT;
- early and late exit75 with absent/existing G11BL-B, minimal base creation,
  exact base reuse, one-path G11BL-F addition, immutable wrapper/claim blobs,
  lost-status reuse, G11BM parentage, and no rewrite/no second commit;
- exact G11BL wrapper/failure/G11BM schemas, fields/order/types/caps, process None
  and process-present projections, reason/status/reap/claim/procedure equality,
  precedence, permanent quarantine, and G11BN exact forbidden;
- public-file root/relative tokens, private-prefix removal, no raw dev/ino/
  absolute path, live-to-public length/SHA equality, ambiguous root mutants;
- DSO first-match precedence/exclusion, overlap at loader/libc/extension/system
  roots, same-priority ambiguity, public record sort/index/digest, Python/libc/
  loader and extension reference equality;
- exact `/proc/self/exe` readlink/resolved nofollow/fstat/maps/hash binding and
  refusal to use invocation `/usr/bin/python` as mapped executable identity;
- exact proc-maps regex with one-or-more ASCII spaces, pathname remainder,
  deleted/bracket/escape/anonymous/custom rules and kernel exceptions;
- orig-argv-shape canonical object/domain/NUL/u64/finalNUL, lowercase-hex SHA,
  static replacement positional schema/order/caps/render, startup/root equality,
  and postcrash G11BK reconstruction;
- procedure v5 22-field root, v1-v4 exact zero, module524288/DSO262144/envelope
  262144/outer1048576 arithmetic, record/count caps, pre-fork shared byte
  equality, and raw-live metadata disposal;
- wrapper cap2097152 and exact marker/one-line extraction, full manifest durable
  canonical re-encoding, blob/path/mode/ancestry checks, and no current sys.modules
  or proc-maps replay;
- v5 digest propagation through READY/projection/claim/process/G11BL/SIGN/
  postcrash while retaining exact G11BN26/21 and all passing fd/pidfd/spawn/ACK/
  grant/mirror/RESULT mutations;
- G11BJKR-through-G11BJKY topology, privacy, accounting, rollback, and no
  premature implementation authority.

## Privacy, safety, observability, rollback, and accounting

Public records may contain fixed root/relative path tokens, public file/module/
DSO identities, entry length/SHA, static replacement ASCII identities, procedure
objects/digests, claim/process projections, standard Git identities, SPKI/
signature/digests, and content-free failure/reap/gate booleans/tokens. They must
not contain raw literal bytes, raw proc maps, raw dev/inode/PID/wait status,
virtual addresses, absolute private runtime paths, project source/test content,
eligible/fixture/artifact/fixed input, standard file bytes, private key/fd,
packet/output, prompt, URL, secret, search evidence, model output, raw chat, or
private identifier.

Raw live identity is retained only until public projection equality and is then
discarded before claim/Git. Logs and errors use content-free categories. No
fallback failure reason, G11BL topology, identity classification, path mapping,
manifest version/cap, parser, replacement rule, or postcrash current-state
reconstruction exists.

Observed G11BJKR documentation accounting:

```text
necessary committed research documents consulted = 6
Git documentation identity operations = 5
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

While uncommitted, rollback is deletion of this one G11BJKR document. Its
commit/blob are unavailable until separately authorized documentation commit
and are not prewritten. Committed G11BJKQ remains fail-closed evidence.

## Known limitations and next gate

This correction specifies documentation/API/schema behavior only. It does not
execute pinned CPython/Linux/OpenSSL/Git behavior or establish actual module/
DSO sizes. G11BJKS must fail closed if any exact path, cap, parser, durable
branch, public identity, or postcrash authority remains ambiguous; it may not
repair this correction inline.

Next gate is exactly:

```text
authorized after a G11BJKR documentation commit = G11BJKS independent correction check only
G11BJKR passing decision = not claimed
G11BJKT correction anchor = unauthorized pending passing G11BJKS
G11BJKU implementation = unauthorized pending G11BJKT
G11BJKV implementation check = unauthorized
G11BJKW implementation anchor = unauthorized
G11BJKX source/test freeze = unauthorized
G11BJKY freeze check = unauthorized
G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may advance before a committed passing G11BJKS and subsequent
G11BJKT anchor. G11BJKR itself is not an anchor.

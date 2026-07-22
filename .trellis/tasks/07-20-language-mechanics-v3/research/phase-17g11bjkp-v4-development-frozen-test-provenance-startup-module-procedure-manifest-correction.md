# Phase-17G11BJKP V4 development frozen-test provenance startup/module/procedure-manifest correction

## Correction decision and committed interval

Committed G11BJKO fails G11BJKN only on session-0 post-close prose causality,
original `-c` argv observation and literal self-binding, deterministic module/
DSO identity capture, complete procedure-manifest root/cap, and the associated
startup/audit boundary. G11BJKP is the required standalone pre-content
correction. It is not an anchor, claims no passage, and grants no implementation,
runtime, downstream, or eligible authority.

```text
G11BJKN correction commit = 6d5ee07cf3a8aac2611b731314f5211e40cef37e
G11BJKN document Git blob = 11ba7625a53691299b7db528f078d1c411c01503

G11BJKO fail-closed independent-check commit =
  5be0209c7f60d3bb43042b387009aef01c8ef931
G11BJKO parent = 6d5ee07cf3a8aac2611b731314f5211e40cef37e
G11BJKO document Git blob = 99ba3d7ab7be6f7de6948148d6c541853aecb90e
G11BJKO changed paths = exactly one added G11BJKO research document

G11BJKO decision = fail closed
G11BJKP phase = standalone correction, not anchor
G11BJKP passing decision = not claimed
implementation/runtime/downstream/eligible authority = false
```

## Goal, hypothesis, baseline, variables, and scope

Goal:

```text
close the five remaining documentation choices without changing the already
passing G11BJKN close direction, waitpid, fd, pidfd, spawn, ACK v4, durable grant,
safe-claim mirror, RESULT, or exact 26-root/21-frame contracts
```

Hypothesis:

```text
one sys.orig_argv observation rule, a non-self-referential literal authority,
one bounded sys.modules/proc-maps identity algorithm, and one complete procedure
v4 root with a compositional 16MiB cap leave implementation only to test pinned
support rather than choose APIs, schemas, field placement, or cap precedence
```

Baseline is committed G11BJKN as failed by committed G11BJKO. Variables changed
are exactly:

- interpretation of guardian session-0 post-close enumeration failure;
- original eight-element argv observation and literal length/SHA authority;
- module/spec/loader/file and process-wide DSO capture schemas/APIs;
- complete procedure-manifest v4 root, descriptors, propagation, and cap;
- startup/import/audit actual-manifest boundary.

All G11BJKN fd normalization, guardian-parent-fd1 absence, pidfd polling,
command open/action/pipe/stable sets, signal/wait/deadline behavior, unique ACK
v4, projection 31,563-byte proof, G11BK mapping, mirror whitelist, grant
recomputation, actual READY/ARM/ACK comparison, RESULT mapping, cleanup, and
26/21 behavior are retained byte-for-byte unless this document explicitly
changes a procedure-digest domain reference.

This interval is documentation-only. It consults necessary committed research
and Git documentation identities. It does not query eligible frozen metadata,
content, or actual size; read project source/test, fixture, artifact, or fixed-
input content; inspect executables or standard-library/DSO files; read
`/proc/self/maps`; or execute Python, OpenSSL, socket, pidfd, posix-spawn, test,
network, model, or runtime operations.

## Correction 1: session-0 post-close enumeration is guardian-local

Publisher claim authorization depends only on these causally available facts,
in order:

```text
guardian pre-close proof that the session0 endpoint is its unique local alias
guardian owning socket.close() of that last endpoint causes publisher EOF
publisher reads EOF, closes its local endpoint, and proves local noalias
publisher retained child identity is exact and
os.waitpid(guardian_pid, os.WNOHANG) == (0, 0)
```

Guardian's enumeration after its owning close is not observable by publisher
and is not a claim-precondition fact. It is a guardian-local gate before the
guardian may continue ARMED service, accept SIGN, or perform any later
privileged action.

Exact race semantics are:

```text
guardian direct close may cause publisher EOF
publisher may complete its local checks and create safe claim
guardian then performs its own post-close enumeration
```

If that guardian enumeration succeeds, ARMED service may continue. If it fails,
guardian poisons the attempt, performs best-effort private-key/protocol cleanup,
accepts no SIGN, performs no sign spawn, emits no RESULT, and exits nonzero.
Publisher may already have committed a safe claim; that consumed claim is
retained as failed-attempt evidence. The only permitted downstream result is
G11BM failure/quarantine. G11BN is impossible.

Therefore a guardian post-close enumeration failure is no-sign/no-RESULT/no-
G11BN, but is not asserted to prevent an already racing publisher claim. Earlier
guardian errors that occur before the owning close/peer EOF still prevent the
publisher from satisfying the claim gate. G11BJKP supersedes every broader
G11BJKN sentence that grouped later guardian post-close enumeration with errors
that necessarily prevent claim.

## Correction 2: exact original argv observation API

The only runtime original-exec-argv authority is pinned CPython
`sys.orig_argv`. `sys.argv`, `/proc/self/cmdline`, environment reconstruction,
launcher logs, a copied constant, or another API is not authority.

Immediately after the fixed import sequence and before module/DSO capture or
guardian fork, exact checks are:

```text
type(sys.orig_argv) is list
len(sys.orig_argv) == 8
for every element: type(element) is str
sys.orig_argv[0] == "/usr/bin/python"
sys.orig_argv[1] == "-I"
sys.orig_argv[2] == "-S"
sys.orig_argv[3] == "-E"
sys.orig_argv[4] == "-s"
sys.orig_argv[5] == "-B"
sys.orig_argv[6] == "-c"
literal_text = sys.orig_argv[7]
```

`literal_text` is an exact built-in `str`, contains no NUL and no Unicode
surrogate code point, and is bounded by the inherited guardian entry template
cap of 1,048,576 encoded bytes. The static substitution contract produces exact
ASCII bytes. Runtime requires:

```text
literal_utf8 = literal_text.encode("utf-8", "strict")
literal_ascii = literal_text.encode("ascii", "strict")
literal_utf8 == literal_ascii == actual_substituted_literal_bytes
1 <= len(literal_utf8) <= 1048576
```

Missing `sys.orig_argv`, subclassed container/elements, different length,
changed prefix/flags, encoding error, surrogate, NUL, cap overflow, or byte
mismatch stops before procedure-manifest formation. `sys.argv` may exist for
ordinary interpreter behavior but is ignored for authority and never hashed as
the original vector.

## Correction 3: non-self-referential literal authority and postcrash mapping

The exact substituted guardian literal does not contain, embed, interpolate,
or compare its own length, its own SHA-256, the procedure-manifest SHA, READY
SHA, or any later packet/grant/claim digest. Those names are forbidden static
substitution keys.

Before execution, the static owner validates one committed G11BK guardian entry
template and one deterministic replacement manifest. Exact construction is:

```text
template_bytes = committed G11BK guardian-entry template blob bytes
replacement_manifest = ordered static identity replacement records authorized
  by the committed G11BK record
actual_substituted_literal_bytes = render_v1(template_bytes,replacement_manifest)
```

`render_v1` scans template bytes once from left to right, replaces every exact
ASCII placeholder token exactly once with its corresponding exact ASCII static
identity value, rejects unknown/missing/duplicate/unconsumed placeholders, and
performs no recursive replacement. Replacement values are fixed before
execution and may not depend on literal length/SHA or procedure/runtime/packet
digests.

Runtime observes only `literal_text` through `sys.orig_argv`, obtains the byte-
equal encoded literal, and computes:

```text
entry_literal_length = len(literal_utf8)
entry_literal_sha256 = sha256(literal_utf8).hexdigest()
```

The two values are inserted into procedure manifest v4 after computation. They
are not present in literal source and are never written back into argv, so no
self-reference exists.

Exact authority mapping is:

```text
procedure.g11bk_commit
  == durable_projection.actual_preflight_anchor_commit
  == signed/postcrash g11bk_commit

procedure.g11bk_document_blob
  == durable_projection.actual_preflight_anchor_document_blob
  == signed/postcrash g11bk_document_blob

startup_manifest.guardian_entry_template_git_blob
  == template blob authorized by that committed G11BK record

startup_manifest.static_replacement_manifest_sha256
  == domain hash of the ordered replacement records authorized by G11BK

render_v1(G11BK template bytes, reconstructed replacement records)
  == postcrash reconstructed literal bytes

len(reconstructed literal)
  == procedure.entry_literal_length

sha256(reconstructed literal)
  == procedure.entry_literal_sha256
```

Postcrash verification obtains the committed G11BK template and static identity
replacement rules through the already signed authority chain, re-runs
`render_v1`, compares length/SHA with procedure v4, recomputes the procedure
digest, and then verifies existing READY/projection/claim mirrors. Raw literal
bytes are not added to public packet or claim roots.

## Correction 4: startup manifest exact schema

All descriptors in this correction use one type grammar:

```text
ascii_exact = exact built-in ASCII str named by domain
ascii_bounded = built-in NUL-free ASCII str with encoded length <= cap
ascii_exact_enum = one exact built-in ASCII str from the domain-delimited set
nonbool_int = exact built-in int, bool forbidden, within domain range and cap digits
lower_hex40/lower_hex64 = canonical lowercase hexadecimal built-in str
ordered_array = canonical array with the named positional schema and complete cap
ordered_dict = canonical object with the named descriptor order and complete cap
ordered_dict_or_none = exact None or the one named ordered object; no other union
bool = exact built-in bool
```

Canonical objects/arrays reject duplicate names, unknown/missing fields,
alternate order, subclasses, noncanonical numbers/escapes, and whitespace.

`startup_manifest` schema is
`phase-17g11-v2-signing-guardian-startup-manifest-v2`, version2, cap65,536.
Exact descriptor order is:

```text
startup_manifest_v2=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-startup-manifest-v2",128],
["schema_version","nonbool_int","exact_2",1],
["interpreter_path","ascii_exact","/usr/bin/python",128],
["orig_argv_api","ascii_exact","sys.orig_argv",64],
["orig_argv_container_type","ascii_exact","builtins.list",32],
["orig_argv_element_type","ascii_exact","builtins.str",32],
["orig_argv_length","nonbool_int","exact_8",1],
["orig_argv_prefix","ordered_array","python_isolated_c_prefix_v1",512],
["literal_encoding","ascii_exact","ascii_utf8_byte_identity",64],
["guardian_entry_template_git_blob","lower_hex40","g11bk_authorized_git_blob",40],
["guardian_entry_template_sha256","lower_hex64","sha256",64],
["static_replacement_manifest_sha256","lower_hex64","static_replacement_manifest_v1_sha256",64],
["orig_argv_shape_sha256","lower_hex64","orig_argv_shape_v2_sha256",64],
["environment","ordered_dict","guardian_startup_environment_v1",4096]
]
```

`orig_argv_prefix` is exactly the first seven strings listed in Correction 2.
`orig_argv_shape_sha256` hashes that prefix plus the separately observed
`entry_literal_length` and `entry_literal_sha256`; it does not contain literal
bytes and those two scalar values occur only at procedure root.

`guardian_startup_environment_v1` exact order is:

```text
guardian_startup_environment_v1=[
["LANG","ascii_exact","C",1],
["LC_ALL","ascii_exact","C",1],
["PATH","ascii_exact","/usr/bin:/bin",64],
["HOME","ascii_exact","/nonexistent",64],
["PYTHONHASHSEED","ascii_exact","0",1],
["PYTHONNOUSERSITE","ascii_exact","1",1]
]
```

Static replacement manifest hash domain is
`qq-hermes.phase17.g11.guardian-static-replacements.v1`. Payload is the exact
ordered array of `[placeholder_ascii, replacement_ascii]` records with duplicate
names and recursive placeholders forbidden. Framing is domain/NUL/u64 canonical
payload/final NUL.

## Correction 5: deterministic sys.modules capture

The fixed import call order from G11BJKN is unchanged. After its final import and
the `sys.orig_argv` check, but before guardian fork, capture uses only the built-
in `sys.modules` object:

```text
type(sys.modules) is dict
keys_snapshot = list(sys.modules.keys())
for every key: type(key) is str, key is ASCII and nonempty
no duplicate key bytes
sorted_keys = sorted(keys_snapshot, key=lambda key: key.encode("ascii"))
```

Every value must have exact type `builtins.module`. The exact `__main__` mapping
is handled once by startup/literal authority rather than being misclassified as
a loader-backed module: key `__main__` must exist exactly once, its value must be
the currently executing built-in module object, and its `__spec__` must be
`None`. It is excluded from `python_module_records`; no other key may be
excluded. Thus:

```text
python_module_records_count == len(sorted_keys) - 1
```

For every other sorted module, `module.__spec__` must have exact type
`_frozen_importlib.ModuleSpec`; `spec.origin` and `spec.loader` must be non-None
and satisfy exactly one allowed kind. The only allowed module kinds are:

```text
builtin
frozen
stdlib_source
stdlib_extension
```

Namespace packages, bytecode-only loaders, zip import, custom loaders, synthetic
modules, `site`, third-party modules, a second None spec/origin/loader, or an
unsupported loader stops.

Each module record is an exact six-element ordered array:

```text
[name,module_kind,spec_origin,loader_kind,
 file_identity_or_none,dso_identity_or_none]
```

Exact positional descriptors are:

```text
python_module_record_v2=[
["name","ascii_bounded","ascii_dotted_module_name",256],
["module_kind","ascii_exact_enum","builtin|frozen|stdlib_source|stdlib_extension",32],
["spec_origin","ascii_bounded","kind_specific_origin",4096],
["loader_kind","ascii_bounded","kind_specific_loader_token",128],
["file_identity_or_none","ordered_dict_or_none","module_file_identity_v1",1024],
["dso_identity_or_none","ordered_dict_or_none","module_dso_reference_v1",256]
]
```

Kind rules are exact:

```text
builtin:
  spec.origin == "built-in"
  spec.loader is exact object _frozen_importlib.BuiltinImporter
  loader_kind == "_frozen_importlib.BuiltinImporter"
  file_identity_or_none == None
  dso_identity_or_none == None

frozen:
  spec.origin == "frozen"
  spec.loader is exact object _frozen_importlib.FrozenImporter
  loader_kind == "_frozen_importlib.FrozenImporter"
  file_identity_or_none == None
  dso_identity_or_none == None

stdlib_source:
  type(spec.origin) is str and it is an absolute canonical ASCII path
  type(spec.loader) is exact _frozen_importlib_external.SourceFileLoader
  spec.loader.name == module name
  spec.loader.path == spec.origin
  loader_kind == "_frozen_importlib_external.SourceFileLoader"
  file_identity_or_none == exact file identity below
  dso_identity_or_none == None

stdlib_extension:
  type(spec.origin) is str and it is an absolute canonical ASCII path
  type(spec.loader) is exact _frozen_importlib_external.ExtensionFileLoader
  spec.loader.name == module name
  spec.loader.path == spec.origin
  loader_kind == "_frozen_importlib_external.ExtensionFileLoader"
  file_identity_or_none == exact file identity below
  dso_identity_or_none == exact DSO index/digest reference below
```

No `getattr` fallback, class-name-only comparison, loader subclass, origin
normalization choice, or None substitution is permitted.

## Correction 6: standard-library file identity API

Pinned `stdlib_source` and `stdlib_extension` roots are exact canonical absolute
ASCII paths carried by `import_policy_manifest`. A candidate module path must
equal its own `os.path.realpath` result, be strictly beneath exactly one pinned
root, and be outside repository/project/source/test/task roots.

File capture is exactly:

```text
fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
before = os.fstat(fd)
require stat.S_ISREG(before.st_mode)
require 1 <= before.st_size <= 1073741824
read from offset0 in chunks of at most65536 until exact EOF
require total bytes == before.st_size
after = os.fstat(fd)
require before and after equal on
  [st_dev,st_ino,st_mode,st_size,st_mtime_ns,st_ctime_ns]
close fd and prove no alias
```

Symlink, root escape, nonregular file, short/extra/change race, cap overflow,
open/read/fstat/close ambiguity, or path/fstat identity mismatch stops. Project
source/test paths are forbidden even if they happen to be importable.

`module_file_identity_v1` exact descriptor order is:

```text
module_file_identity_v1=[
["path_token","ascii_bounded","canonical_absolute_standard_path",4096],
["st_dev","nonbool_int","decimal_device",20],
["st_ino","nonbool_int","decimal_inode",20],
["file_length","nonbool_int","decimal_1_to_1073741824",10],
["file_sha256","lower_hex64","sha256",64]
]
```

## Correction 7: exact process-wide DSO capture

At the same pre-fork checkpoint, process DSO closure is observed only through a
bounded read of `/proc/self/maps`:

```text
fd = os.open("/proc/self/maps", os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
read chunks <=65536 through exact EOF
total cap = 8388608 bytes
close and prove fd absent
```

Raw bytes must be ASCII, contain no NUL or CR, end in exactly one LF, and contain
no empty line. Each line is parsed as exactly five ASCII whitespace-delimited
fields plus an optional pathname remainder:

```text
address-range permissions offset device inode [pathname]
```

`address-range` is two lowercase hexadecimal integers separated by one hyphen,
strictly increasing. `permissions` is exactly four characters matching
`[r-][w-][x-][ps]`. `offset` is lowercase hexadecimal. `device` is lowercase
hexadecimal major/minor separated by one colon. `inode` is canonical decimal.
The pathname remainder preserves internal ASCII spaces after exactly one field
separator.

Candidate DSO records are absolute, file-backed mappings with inode>0 and at
least one executable mapping for that exact file identity. A pathname ending
` (deleted)`, relative path, non-ASCII path, ambiguous escape, or path under a
project/custom/third-party root stops. Anonymous executable mappings stop except
the exact pinned kernel pseudo mappings `[vdso]` and `[vsyscall]`, which are
recorded only as fixed presence booleans in `import_policy_manifest` and never
treated as DSO files. Other bracketed executable mappings stop.

For each candidate absolute path, use the nofollow regular-file bounded-hash
algorithm from Correction 6. Maps device major/minor and inode must equal
`os.major(st_dev)`, `os.minor(st_dev)`, and `st_ino`. Deduplicate by exact
`(st_dev,st_ino,path)`; the same path with different identity or same identity
with conflicting canonical path stops. Final records sort by raw ASCII path
bytes, then device major, device minor, and inode.

Allowed DSO identity kinds are exactly:

```text
python_executable
standard_dynamic_loader
standard_system_dso
stdlib_extension
```

Every selected path must match one pinned path/root and one kind in
`import_policy_manifest`; custom/unclassified mappings stop.

`python_dso_record_v1` is an exact seven-element ordered array:

```text
[path_token,identity_kind,device_major,device_minor,inode,file_length,file_sha256]
```

Descriptors are:

```text
python_dso_record_v1=[
["path_token","ascii_bounded","canonical_absolute_standard_path",4096],
["identity_kind","ascii_exact_enum","python_executable|standard_dynamic_loader|standard_system_dso|stdlib_extension",64],
["device_major","nonbool_int","canonical_decimal",10],
["device_minor","nonbool_int","canonical_decimal",10],
["inode","nonbool_int","canonical_decimal",20],
["file_length","nonbool_int","decimal_1_to_1073741824",10],
["file_sha256","lower_hex64","sha256",64]
]
```

Each record digest is independent:

```text
domain="qq-hermes.phase17.g11.python-dso-record.v1"
domain || NUL || u64be(record_canonical_length) || record_canonical_bytes || NUL
```

The complete `python_dso_records` digest is also independent:

```text
domain="qq-hermes.phase17.g11.python-dso-records.v1"
domain || NUL
u64be(record_count)
for each sorted record:
  u64be(record_canonical_length) || record_canonical_bytes
final NUL
```

`python_dso_records_sha256` is the lowercase64 SHA-256 of that complete
preimage. No combined module digest or undefined closure label substitutes for
it.

DSO record count is a non-bool integer 1..4096. Each canonical DSO record cap is
2048 bytes and the complete `python_dso_records` array cap is 8,000,000 bytes.
Record/count/array overflow stops before module-record construction.

For `stdlib_extension`, `module_dso_reference_v1` is exactly:

```text
module_dso_reference_v1=[
["dso_record_index","nonbool_int","zero_based_index",4],
["dso_record_sha256","lower_hex64","python_dso_record_v1_sha256",64]
]
```

The referenced record must be `stdlib_extension` kind and must equal the module
file identity on path, device, inode, length, and SHA. Builtin/frozen/source
modules use exact None. Per-extension records never carry a process-wide or
transitive `dso_closure_sha256` field.

## Correction 8: independent module-record digest

`python_module_records` contains records in `sorted_keys` order excluding only
the exact `__main__` rule. Count is non-bool integer 1..4096; each record cap is
2048 bytes. Complete array cap is 8,000,000 bytes.

Digest preimage is exactly:

```text
domain="qq-hermes.phase17.g11.python-module-records.v1"
domain || NUL
u64be(entry_literal_length) || entry_literal_sha256 || NUL
u64be(fixed_import_order_canonical_length) || fixed_import_order_canonical_bytes
u64be(module_record_count)
for each sorted module record:
  u64be(record_canonical_length) || record_canonical_bytes
final NUL
```

`python_module_records_sha256` is the lowercase64 digest. It references DSO
records only by per-record index/digest and does not embed the complete DSO array
or global DSO digest. DSO records are finalized first; module records second;
procedure manifest last.

At immediately-before-fork, guardian-before-READY, and before every OpenSSL
spawn, the process repeats `sys.modules`, module file, `/proc/self/maps`, and DSO
file capture using these same APIs. Exact canonical arrays, counts, and digests
must equal procedure v4. Any later/missing/replaced module/DSO or file identity
change poisons before the next privileged transition.

## Correction 9: import-policy manifest

`import_policy_manifest` schema is
`phase-17g11-v2-signing-guardian-import-policy-v2`, version2, cap65,536. Exact
descriptor order is:

```text
import_policy_manifest_v2=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-import-policy-v2",128],
["schema_version","nonbool_int","exact_2",1],
["fixed_import_order","ordered_array","fixed_import_order_v1",4096],
["sys_modules_api","ascii_exact","sys.modules",64],
["sys_modules_container_type","ascii_exact","builtins.dict",32],
["module_record_schema","ascii_exact","python_module_record_v2",64],
["module_allowed_kinds","ordered_array","builtin_frozen_source_extension",256],
["main_module_special_rule","ordered_dict","main_module_special_rule_v1",1024],
["stdlib_source_roots","ordered_array","canonical_ascii_path_set",8192],
["stdlib_extension_roots","ordered_array","canonical_ascii_path_set",8192],
["python_executable_paths","ordered_array","canonical_ascii_path_set",4096],
["dynamic_loader_paths","ordered_array","canonical_ascii_path_set",4096],
["standard_system_dso_roots","ordered_array","canonical_ascii_path_set",8192],
["proc_maps_path","ascii_exact","/proc/self/maps",128],
["proc_maps_cap","nonbool_int","exact_8388608",7],
["proc_maps_parser_version","ascii_exact","linux_proc_maps_ascii_v1",128],
["kernel_pseudo_vdso_allowed","bool","exact_pinned_presence",5],
["kernel_pseudo_vsyscall_allowed","bool","exact_pinned_presence",5],
["file_open_flags","ordered_array","O_RDONLY|O_CLOEXEC|O_NOFOLLOW",256],
["file_hash_chunk_cap","nonbool_int","exact_65536",5],
["file_identity_cap","nonbool_int","exact_1073741824",10],
["project_roots_forbidden","ordered_array","canonical_ascii_path_set",8192],
["site_forbidden","bool","exact_true",5],
["custom_loader_forbidden","bool","exact_true",5],
["third_party_extension_forbidden","bool","exact_true",5],
["audit_python_add_hook_forbidden","bool","exact_true",5],
["audit_native_add_hook_forbidden","bool","exact_true",5]
]
```

`main_module_special_rule_v1` exact descriptor order is:

```text
main_module_special_rule_v1=[
["required_key","ascii_exact","__main__",32],
["required_value_type","ascii_exact","builtins.module",32],
["required_spec","ascii_exact","None",16],
["exclude_from_module_records","bool","exact_true",5],
["module_count_delta","nonbool_int","exact_1",1]
]
```

Every path/root array is ASCII, canonical, unique, and sorted. Actual pinned
values are placed directly in the manifest before procedure digest formation;
empty required roots, unsupported platform state, or an unclassified selected
module/DSO stops.

## Correction 10: complete procedure manifest v4

The unique procedure schema is
`phase-17g11-v2-signing-guardian-procedure-v4`, version4. Procedure v1, v2, and
v3 schemas/digests have exact zero occurrence in active READY, projection,
claim, process, and postcrash authority.

Exact root descriptor order is:

```text
signing_guardian_procedure_v4=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-procedure-v4",128],
["schema_version","nonbool_int","exact_4",1],
["protocol_identifier","ascii_exact","phase-17g11-terminal-artifact-verification-v2",256],
["g11bk_commit","lower_hex40","signed_g11bk_commit",40],
["g11bk_document_blob","lower_hex40","signed_g11bk_document_blob",40],
["python_executable_path","ascii_exact","/usr/bin/python",128],
["python_executable_sha256","lower_hex64","file_sha256",64],
["python_version_string","ascii_bounded","nul_free_ascii",256],
["python_version_sha256","lower_hex64","python_version_v1_sha256",64],
["libc_path_token","ascii_bounded","canonical_absolute_standard_path",4096],
["libc_sha256","lower_hex64","file_sha256",64],
["loader_path_token","ascii_bounded","canonical_absolute_standard_path",4096],
["loader_sha256","lower_hex64","file_sha256",64],
["startup_manifest","ordered_dict","startup_manifest_v2",65536],
["entry_literal_length","nonbool_int","decimal_1_to_1048576",7],
["entry_literal_sha256","lower_hex64","sha256",64],
["python_module_records","ordered_array","python_module_record_v2",8000000],
["python_module_records_count","nonbool_int","decimal_1_to_4096",4],
["python_module_records_sha256","lower_hex64","python_module_records_v1_sha256",64],
["python_dso_records","ordered_array","python_dso_record_v1",8000000],
["python_dso_records_count","nonbool_int","decimal_1_to_4096",4],
["python_dso_records_sha256","lower_hex64","python_dso_records_v1_sha256",64],
["import_policy_manifest","ordered_dict","import_policy_manifest_v2",65536],
["posix_spawn_manifest","ordered_dict","retained_g11bjkn_posix_spawn_manifest",131072],
["openssl_identity","ordered_dict","retained_g11bjkn_openssl_identity",4096],
["guardian_mode_manifest","ordered_dict","retained_g11bjkn_guardian_mode_manifest",131072],
["cleanup_manifest","ordered_dict","retained_g11bjkn_cleanup_manifest",65536]
]
```

This is a complete replacement root, not an insertion hint. Every field occurs
once. `startup_manifest` contains observation/template policy but not literal
length/SHA; those occur once at procedure root. Module/DSO counts and complete-
array digests occur once at procedure root and not inside their arrays.

The retained nested posix-spawn, OpenSSL, guardian-mode, and cleanup manifests
are the exact already-passing G11BJKN canonical values and orders. Their names
above bind those bytes into one explicit procedure-root position; they do not
authorize reinterpretation or reopening.

Procedure digest framing is exactly:

```text
domain="qq-hermes.phase17.g11.guardian-procedure.v4"
domain || NUL
u64be(procedure_canonical_length)
procedure_canonical_bytes
final NUL
```

`signing_guardian_procedure_sha256` is the lowercase64 digest of that preimage.

## Correction 11: procedure cap composition and precedence

The complete procedure canonical outer cap is superseded from 65,536 to exactly
16,777,216 bytes.

Embedded complete-array limits are:

```text
python_module_records <= 8000000
python_dso_records <= 8000000
combined module+DSO arrays <= 16000000
```

All other procedure bytes have a combined cap of 777,216, partitioned as:

```text
startup_manifest <= 65536
import_policy_manifest <= 65536
posix_spawn_manifest <= 131072
openssl_identity <= 4096
guardian_mode_manifest <= 131072
cleanup_manifest <= 65536
fixed identities/scalars/root keys/punctuation <= 32768
reserved canonical-envelope margin <= 281600
total non-module/DSO envelope <= 777216
```

The six named nested-manifest caps sum to 462,848; therefore
`462848 + 32768 + 281600 = 777216` exactly.

Therefore:

```text
16000000 + 777216 = 16777216
```

Validation priority is exact:

```text
record field/type/cap
-> per-record 2048 cap
-> count 1..4096
-> each complete array 8000000 cap
-> combined arrays 16000000 cap
-> each named nested manifest cap
-> aggregate non-array envelope 777216 cap
-> complete procedure 16777216 cap
```

Any earlier overflow stops; a later larger cap never overrides a narrower one.
The inherited procedure 65,536 cap and the G11BJKN combined 16,777,216 capture
cap have exact zero active authority after this supersession. There is one
effective outer cap and no actual-size-dependent choice.

## Correction 12: v4 digest propagation without packet/root change

Every active `signing_guardian_procedure_sha256` now means exactly the procedure
v4 domain digest. This semantic replacement is synchronized in:

```text
READY signing_guardian_procedure_sha256
READY ready_checks_v2 procedure_manifest_equal
durable projection signing_guardian_procedure_sha256
safe claim signing_guardian_procedure_sha256
process line1 and G11BL five-guardian-digest segment
SIGN-time retained READY/projection/claim comparisons
postcrash procedure/READY/projection/claim recomputation
```

Where a descriptor domain labels this field, its exact active domain token is
`guardian_procedure_v4_sha256`. The former
`guardian_procedure_v3_sha256` domain token has exact zero active occurrence.

Field names and packet/root orders do not change. READY/ARM/ACK v4/CLOSE0/SIGN/
RESULT schemas, durable-projection schema/cap, safe-claim schema/mirror whitelist,
and G11BN 26/21 remain exactly G11BJKN. No procedure v1-v3 digest is accepted as
an alternate.

## Correction 13: startup and audit-zero boundary

The clean startup boundary is now the conjunction of:

```text
exact isolated /usr/bin/python -I -S -E -s -B -c launch
exact sys.orig_argv observation and literal byte identity
committed G11BK template plus deterministic static replacements
complete startup_manifest v2
fixed import order
complete sys.modules module records
complete process-wide DSO records from bounded /proc/self/maps
pinned Python/libc/loader/file hashes
no site/custom/third-party/dynamic loader path
exact-zero sys.addaudithook and PySys_AddAuditHook registration paths
```

Authority does not depend on `sys.argv`, a hidden loader query, a self-embedded
literal digest, or an unrecorded native object. The pinned standard interpreter
and complete selected DSO closure are the static trust base. Any unsupported
`sys.orig_argv`, module spec/loader, proc-maps grammar, anonymous/custom
executable mapping, standard-file identity, resnapshot, or actual manifest
capture stops before the next privileged transition.

Only the exact standard `os.posix_spawn` audit event and retained G11BJKN path/
argv/env values are allowed. Addition of Python/native audit hooks, custom
embedding, dynamic import, `ctypes`, `cffi`, plugin loading, or later module/DSO
change is terminal.

## Correction 14: cycle, schema, cap, and retained-contract audit

The corrected dependency graph is acyclic:

```text
committed G11BK template/static replacements
-> substituted literal bytes
-> exact exec argv
-> sys.orig_argv observed literal bytes
-> runtime entry length/SHA
-> independent process DSO records/digests
-> module records/digest referencing only finalized DSO record index/digest
-> complete procedure v4 canonical bytes/digest
-> READY
-> durable projection/ARM/ACK v4/CLOSE0/claim/SIGN/RESULT/postcrash
```

The literal contains no derived length/SHA or procedure/packet digest. DSO
records do not reference modules. Module records reference finalized DSO records
but not the global procedure. Procedure contains all prior values once. No edge
points backward.

Schema audit has one startup v2, import-policy v2, module-record v2, DSO-record
v1, and procedure v4 root. Descriptor names are unique within every object;
array positions are unique by definition. Procedure v1-v3 and undefined
`dso_closure_sha256` have exact zero active occurrence.

Cap audit is closed by 8,000,000+8,000,000+777,216=16,777,216. Literal cap is
1,048,576, maps cap8,388,608, standard file cap1,073,741,824 per identity, record
count cap4096, and per-record canonical cap2048. These observation/file caps do
not authorize larger embedded arrays than the procedure subcaps.

Retained-contract audit: guardian parent fd1 remains absent; child exec remains
`{0,1,2,3}`; fd10-26 normalization, pidfd mask, command-specific CLOSE/open
sets, blocking child/nonblocking parent pipes, stable parent sets, mask restore,
ACK v4, projection 31,563<=32,768, safe mirrors, private-key-fd public zero,
actual packet comparisons, RESULT four-field mapping, and exact26/21 are not
changed.

## Superseding topology

| phase | direct parent | exact changed paths |
| --- | --- | --- |
| G11BJKP standalone correction | G11BJKO | this G11BJKP research document only |
| G11BJKQ independent correction check | G11BJKP | one new G11BJKQ research document only |
| G11BJKR correction anchor | G11BJKQ, only if pass | one new G11BJKR research document only |
| G11BJKS bootstrap implementation | G11BJKR | authorized bootstrap source/test and one new G11BJKS implementation record |
| G11BJKT implementation check | G11BJKS | one new G11BJKT research document only |
| G11BJKU implementation anchor | G11BJKT, only if pass | one new G11BJKU research document only |
| G11BJKV source/test freeze | G11BJKU | one new G11BJKV freeze record; source/test unchanged |
| G11BJKW freeze check | G11BJKV | one new G11BJKW research document only; source/test unchanged |

G11BJKP is not an anchor. G11BJKQ is not an implementation phase.

## Independent check and mutation requirements

Future G11BJKQ documentation checking and later authorized invented tests must
cover at least:

- scheduling where publisher creates claim before guardian post-close
  enumeration fails; guardian poison/cleanup/nonzero exit; consumed claim;
  G11BM quarantine; exact no-sign/no-RESULT/no-G11BN without false no-claim;
- exact built-in `sys.orig_argv` list[str] length8, prefix/order/types,
  `sys.argv` nonauthority, literal NUL/surrogate/encoding/cap/byte mismatch, and
  unavailable-API mutants;
- static one-pass replacement, duplicate/missing/recursive placeholders,
  forbidden derived substitutions, runtime-only literal length/SHA, absence of
  self-reference, and postcrash G11BK template reconstruction/equality;
- exact `sys.modules` dict/key/value types, ASCII sorting, sole `__main__`
  exclusion, count equality, four allowed kinds, ModuleSpec origin/loader object
  identity, None/namespace/bytecode/zip/custom/site/third-party mutants;
- standard root containment, nofollow regular open, fstat-before/after equality,
  bounded chunk hash, symlink/root escape/project source/test/change-race/close
  mutants without production helpers as expected oracles;
- bounded `/proc/self/maps` read, exact LF/six-field parser, address/perms/offset/
  device/inode/path grammar, deleted/anonymous/custom mappings, pinned kernel
  pseudo exceptions, fstat device/inode equality, tuple dedupe/path conflict,
  ASCII sort, kinds, records, per-record and global DSO digests;
- extension DSO index/record-digest reference equality and exact absence of the
  former undefined closure field;
- independent module-record digest, DSO-before-module-before-procedure order,
  resnapshot equality at fork/READY/spawn gates, and later module/DSO mutants;
- complete procedure v4 root order/descriptors/zero duplicates, startup/import/
  spawn/OpenSSL/guardian/cleanup placement, procedure v1-v3 exact zero, and v4
  digest propagation through READY/projection/claim/five mirrors/postcrash;
- record/count/array/nested/envelope/outer cap priority, exact
  16,000,000+777,216 arithmetic, old65,536 rejection, and no hidden actual-size
  policy;
- all retained G11BJKN fd/pidfd/spawn/ACK/grant/mirror/RESULT/26/21 mutants to
  prove this correction did not reopen passing surfaces;
- G11BJKP-through-G11BJKW topology, privacy, rollback, and no premature runtime
  authority.

## Privacy, safety, observability, rollback, and accounting

Public evidence may contain committed identities, standard interpreter/library
path tokens, canonical module/DSO records and hashes, entry literal length/SHA,
schema/field/cap tokens, SPKI/signature/digests, and content-free outcomes. It
must not contain raw guardian literal or raw original argv[7], raw proc-maps
bytes, project source/test content, eligible/fixture/artifact/fixed input, raw
runtime fd/PID/address/nonce, private key/fd attestation, raw packet/output,
prompt, URL, secret, search evidence, model output, raw chat, or private
identifier.

Standard-library/DSO file bytes are hashed and discarded only in a later
authorized runtime phase; they are not copied into public evidence. Project
roots are excluded before file open. Raw `/proc/self/maps` is bounded, parsed,
and discarded; only canonical selected standard identities may enter procedure
manifest.

Failures are content-free terminal categories. No fallback argv API, template
render, loader kind, module/DSO source, proc parser, path identity, audit policy,
procedure version/root/cap, or digest domain exists. A guardian post-close
enumeration race may leave failed claim evidence, but never authorizes signing
or G11BN.

Observed G11BJKP documentation accounting:

```text
necessary committed research documents consulted = 2
Git documentation identity operations = 3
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

While uncommitted, rollback is deletion of this one G11BJKP document. Its
commit/blob are unavailable until separately authorized documentation commit
and are not prewritten. Committed G11BJKO remains fail-closed evidence.

## Known limitations and next gate

This correction specifies exact APIs/schemas/caps but does not execute them.
Actual pinned CPython `sys.orig_argv`, ModuleSpec/loader objects, standard paths,
proc-maps grammar, DSO closure, file identities, audit boundary, or OpenSSL
support remains unclaimed. G11BJKQ must fail closed if the specification still
contains a choice or contradiction; it may not repair the document inline.

Next gate is exactly:

```text
authorized after a G11BJKP documentation commit = G11BJKQ independent correction check only
G11BJKP passing decision = not claimed
G11BJKR correction anchor = unauthorized pending passing G11BJKQ
G11BJKS implementation = unauthorized pending G11BJKR
G11BJKT implementation check = unauthorized
G11BJKU implementation anchor = unauthorized
G11BJKV source/test freeze = unauthorized
G11BJKW freeze check = unauthorized
G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may advance before a committed passing G11BJKQ and subsequent
G11BJKR anchor. G11BJKP itself is not an anchor.

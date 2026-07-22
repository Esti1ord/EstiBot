# Phase-17G11BJKT V4 development frozen-test provenance normal-result revocation/root-policy correction

## Correction decision and committed interval

Committed G11BJKS fails G11BJKR on a reachable exit75-after-normal-G11BM race,
incomplete quarantine/cleanup/limitations semantics, and an opaque public-root
policy digest. G11BJKT is the required standalone pre-content correction. It is
not an anchor, claims no passage, and grants no implementation, runtime,
downstream, or eligible authority.

```text
G11BJKR correction commit = ed38350f4a080a383af073aaa8ac31cdd3b386fb
G11BJKR document Git blob = aa1aceafd70d5faa95bbe97cf5a833690b6df20c

G11BJKS fail-closed independent-check commit =
  34b14f7c7214d43ba15d10563b404074253fbf4a
G11BJKS parent = ed38350f4a080a383af073aaa8ac31cdd3b386fb
G11BJKS document Git blob = 381401ed1c261f85547bb515509df2a8ed85e9c5
G11BJKS changed paths = exactly one added G11BJKS research document

G11BJKS decision = fail closed
G11BJKT phase = standalone correction, not anchor
G11BJKT passing decision = not claimed
implementation/runtime/downstream/eligible authority = false
```

## Goal, hypothesis, baseline, variables, and scope

Goal:

```text
make exit75 publication total both before and after an exact normal G11BM commit,
replace early quarantine/revocation semantics completely, and persist the exact
public root-token mapping needed to verify privacy-safe procedure paths
```

Hypothesis:

```text
Git-state selection before guardian reap, an append-only G11BM-R child for late
revocation, complete v2 quarantine semantics with unobserved cleanup policy, and
one durable import-policy v4 mapping remove the remaining history/schema/hash
choices without changing successful attempt evidence or G11BN 26/21
```

Baseline is committed G11BJKR as failed by committed G11BJKS. Variables changed
are exactly:

- normal G11BM post-child selection and late exit75 revocation topology;
- complete early-quarantine and late-revocation semantics, limitations, cleanup
  observation, and inherited G11BM field ownership;
- durable public root mapping in import policy v4, procedure v6 propagation, and
  the exact envelope-cap reallocation required to keep the procedure at1MiB.

G11BJKR procedure durability, public module/DSO records, DSO precedence and
bindings, `/proc/self/exe`, maps parser, orig argv/replacements, G11BL wrapper,
fd/session/pidfd/spawn/ACK/grant/mirror/RESULT, and exact26/21 remain unchanged
in schema, fields, and order except for the explicit procedure/import/wrapper
version substitutions and procedure-container cap reallocation below.

This interval is documentation-only. It reads necessary committed research and
Git documentation identities. It does not query eligible metadata/content or
actual size; read project source/test, fixture, artifact, fixed input, standard-
library/DSO/proc content; inspect executables; or execute Python, OpenSSL, Git
publication, socket, pidfd, posix-spawn, test, network, model, or runtime work.

Descriptor types retain inherited canonical built-in-type semantics. Optional
forms are exact: `ascii_bounded_or_none` is exact None or one bounded built-in
ASCII str; `lower_hex40_or_none` and `lower_hex64_or_none` are exact None or one
canonical lowercase40/lowercase64 built-in str; `nonbool_int_or_none` is exact
None or one built-in int that is not bool and satisfies the named integer
domain; and `ordered_dict_or_none` is exact None or the named canonical object.
The canonical None encoding is `null`; every `nonbool_int_or_none` descriptor
therefore has cap at least4. A string token spelling `None`, subclass, bool-as-
int, or any other union value is forbidden.

## Correction 1: exact normal G11BM terminal selection before guardian check

After the normal G11BM Git child is terminally reaped, publisher does not trust
child stdout or issue a second normal commit. It first resolves Git state using
retained exact normal G11BM document bytes, expected Git blob,
`semantic_payload_sha256`, expected fixed path, Git mode100644, expected parent
G11BL-B, and retained lock/index/worktree observations.

Selection order is exact:

```text
1 require normal G11BM Git child terminally reaped and all its fds closed
2 reacquire inherited publication locks and require exact ownership/identity
3 read exact HEAD, parent list, changed paths, tree entry blob/mode, index, and
  bounded fixed-path worktree metadata/bytes only under inherited safe rules
4 compare with retained expected bytes/blob/semantic digest
5 classify exactly one of NORMAL_G11BM_EXACT_EXISTS,
  NORMAL_G11BM_EXACT_ABSENT, or AMBIGUOUS_EXTERNAL_STOP
6 only after classification call targeted guardian WNOHANG checkpoint
```

`NORMAL_G11BM_EXACT_EXISTS` requires:

```text
HEAD is one direct child of G11BL-B
HEAD has exactly one parent == G11BL-B
changed path set == {fixed normal G11BM path}
tree entry Git mode == 100644
tree blob == retained expected normal G11BM blob
committed blob bytes == retained expected document bytes
extracted canonical machine root digest == retained semantic_payload_sha256
index clean; worktree exact or absent under inherited postcommit rule
all publication locks exact and no unrelated dirty/staged/untracked path
```

This includes normal commit success and exact lost-status reuse. No second normal
commit is issued.

`NORMAL_G11BM_EXACT_ABSENT` requires:

```text
HEAD == exact G11BL-B
no normal G11BM path in HEAD tree, index, or worktree
index clean; locks exact; no unrelated dirty/staged/untracked path
```

An uncommitted file, staged entry, unexpected HEAD/parent/path/blob/mode,
multiple candidate child, lock ambiguity, mismatched bytes, or incomplete read
is `AMBIGUOUS_EXTERNAL_STOP`. It performs no guardian-success publication,
revocation, history reset, deletion, repair, or second normal commit.

## Correction 2: selection projection

`normal_g11bm_commit_selection_v1` exact root is:

```text
normal_g11bm_commit_selection_v1=[
["selection_state","ascii_exact_enum","exact_exists|exact_absent",32],
["expected_parent_commit","lower_hex40","g11bl_base_commit",40],
["normal_g11bm_path_token","ascii_bounded","fixed_normal_g11bm_basename",256],
["expected_document_blob","lower_hex40","git_blob",40],
["expected_semantic_payload_sha256","lower_hex64","sha256",64],
["observed_head_commit","lower_hex40","git_commit",40],
["observed_parent_commit_or_none","lower_hex40_or_none","git_commit",40],
["one_parent_exact","bool","canonical_bool",5],
["changed_path_set_exact","bool","canonical_bool",5],
["tree_blob_equal_or_absent","bool","canonical_bool",5],
["git_mode_equal_or_absent","bool","canonical_bool",5],
["index_clean","bool","exact_true",5],
["worktree_equal_or_absent","bool","exact_true",5],
["locks_exact","bool","exact_true",5],
["git_child_terminally_reaped","bool","exact_true",5],
["lost_status_reused","bool","canonical_bool",5]
]
```

For exact absent, observed HEAD equals expected parent, observed parent is None,
and all three `*_or_absent` booleans are exact True because absence is proven.
For exact exists, observed parent equals expected parent and equality is proven.
Ambiguous states create no projection.

An exit75 reaped before any normal G11BM Git child exists cannot use that
post-child projection. `normal_g11bm_early_absence_selection_v2` is the exact
branch-total early-quarantine root:

```text
normal_g11bm_early_absence_selection_v2=[
["candidate_state","ascii_exact_enum","not_started|child_reaped_absent",32],
["selection_result","ascii_exact","exact_absent",32],
["expected_parent_commit","lower_hex40","g11bl_base_commit",40],
["normal_g11bm_path_token","ascii_bounded","fixed_normal_g11bm_basename",256],
["git_child_terminally_reaped","bool","canonical_bool",5],
["git_child_exit_code_or_none","nonbool_int_or_none","retained_exit_0_to_255",4],
["expected_document_blob_or_none","lower_hex40_or_none","git_blob",40],
["expected_semantic_payload_sha256_or_none","lower_hex64_or_none","sha256",64],
["observed_normal_g11bm_commit_or_none","lower_hex40_or_none","git_commit",40],
["head_equal_expected_parent","bool","exact_true",5],
["normal_path_absent_in_head","bool","exact_true",5],
["normal_path_absent_in_index","bool","exact_true",5],
["normal_path_absent_in_worktree","bool","exact_true",5],
["index_clean","bool","exact_true",5],
["locks_exact","bool","exact_true",5],
["unrelated_paths_absent","bool","exact_true",5]
]
```

Its complete canonical root cap is4,096.

For `not_started`, no normal G11BM child was created;
`git_child_terminally_reaped` is exact False and all exit/expected/observed
optional fields are exact None. For `child_reaped_absent`, the child was created
only after exact normal document bytes/blob/semantic digest were retained,
`git_child_terminally_reaped` is exact True, both expected fields are present,
the exit field is the exact retained 0..255 code when the Git child exited
normally and otherwise None, and the observed normal commit remains exact None.
Both states require HEAD equal G11BL-B and absence from HEAD/index/worktree. Any
partial construction, un-reaped created child, unsafe optional value, or Git
ambiguity is external stop and creates no early quarantine projection.

## Correction 3: guardian check after normal selection

On the post-child path, only after exact selection publisher calls the next
targeted `os.waitpid(guardian_pid,os.WNOHANG)` checkpoint. Result handling
remains G11BJKR: `(0,0)` is live, exact returned guardian PID/status is consumed
once, and only WIFEXITED/75 is this post-close failure. A guardian exit75 already
reaped before child creation instead receives v2 `not_started` selection before
failure publication and performs no second guardian wait.

Mutually exclusive branch table is:

| normal G11BM selection | guardian result | exact outcome |
| --- | --- | --- |
| early v2 `not_started` | exit75 already reaped | G11BL-B -> G11BL-F -> early quarantine G11BM v2 |
| exact absent | exit75 | G11BL-B -> G11BL-F -> early quarantine G11BM v2 |
| exact exists | exit75 | normal G11BM -> one-path G11BM-R revocation |
| exact exists | `(0,0)` | continue inherited PRE_SIGN gates |
| exact absent | `(0,0)` | external `normal_g11bm_publication_absent_stopped`; no retry |
| ambiguous | any/not queried | external stop; no failure publication |
| exact absent/exists | non-75 terminal/unknown | inherited content-free guardian failure or external stop; never use postclose token |

Before-child `not_started`, post-child exact absent, and post-child exact exists
are disjoint. Exact exists never returns to G11BL-B/F. Neither early-absence
state creates G11BM-R. Early quarantine stores v2 `not_started` directly or
converts the exact post-child absent facts without loss to v2
`child_reaped_absent`; late exact exists remains v1 only in G11BM-R.

## Correction 4: late one-path G11BM-R revocation topology

When exact normal G11BM exists and exit75 is then reaped—including guardian exit
during normal commit child execution, POST_REAP selection, or PRE_SIGN—the only
authorized topology is:

```text
G11BK -> G11BL-B -> normal G11BM -> G11BM-R
```

G11BM-R is one direct child of the exact normal G11BM commit and adds one fixed
revocation evidence path. Every parent tree blob remains unchanged. HEAD after
success/reuse is exact G11BM-R. No G11BL-F is created, no normal G11BM sibling is
created, no history is reset, and no second G11BM document/commit is attempted.

`attempt_evidence_commit` remains G11BL-B. The revocation commit is not attempt
evidence and does not alter the historical successful-chain equality embedded
in the already committed normal G11BM. It instead permanently makes that normal
result ineligible for SIGN/G11BN.

## Correction 5: exact G11BM-R document and commit

Fixed revocation basename is:

```text
phase-17g11bm-r-v4-development-frozen-test-provenance-signing-guardian-postclose-revocation.md
```

The file is created under the verified research parent with O_EXCL/nofollow
mode0600, complete bounded write, file fsync, fchmod0400, mode fsync, parent
directory fsync, close/noalias. File bytes use exact wrapper:

````text
<!-- G11BM_REVOCATION_V1:START -->
```json
<one canonical JSON object line>
```
<!-- G11BM_REVOCATION_V1:END -->
````

Every line ends one LF. Complete cap is131,072. Exact root is:

```text
g11bm_revocation_v1=[
["schema","ascii_exact","phase-17g11-v2-normal-g11bm-revocation-v1",128],
["schema_version","nonbool_int","exact_1",1],
["status","ascii_exact","normal_result_revoked",64],
["reason","ascii_exact","signing_guardian_postclose_enumeration_failed",128],
["protocol_identifier","ascii_exact","phase-17g11-terminal-artifact-verification-v2",256],
["attempt_id","lower_hex64","sha256",64],
["g11bk_commit","lower_hex40","git_commit",40],
["g11bk_document_blob","lower_hex40","git_blob",40],
["g11bl_base_commit","lower_hex40","git_commit",40],
["attempt_evidence_commit","lower_hex40","g11bl_base_commit",40],
["normal_g11bm_parent_commit","lower_hex40","g11bl_base_commit",40],
["normal_g11bm_commit","lower_hex40","git_commit",40],
["normal_g11bm_path_token","ascii_bounded","fixed_normal_g11bm_basename",256],
["normal_g11bm_document_blob","lower_hex40","git_blob",40],
["normal_g11bm_expected_blob","lower_hex40","git_blob",40],
["normal_g11bm_expected_blob_equal","bool","exact_true",5],
["normal_g11bm_semantic_payload_sha256","lower_hex64","sha256",64],
["normal_g11bm_selection","ordered_dict","normal_g11bm_commit_selection_v1",4096],
["claim_sha256","lower_hex64","safe_claim_sha256",64],
["signing_guardian_procedure_sha256","lower_hex64","guardian_procedure_v6_sha256",64],
["guardian_reap_projection","ordered_dict","guardian_failure_projection_v2",4096],
["cleanup_observation","ascii_exact","unobserved_best_effort_only",64],
["sign_seen","bool","exact_false",5],
["result_seen","bool","exact_false",5],
["g11bn_forbidden","bool","exact_true",5],
["quarantine_permanent","bool","exact_true",5],
["limitations","ordered_array","postclose_public_limitations_v2",4096],
["limitations_sha256","lower_hex64","postclose_public_limitations_v2_sha256",64]
]
```

It contains no own future commit field. Expected revocation bytes/blob are
computed after normal G11BM and guardian reap identities exist. G11BM-R commit
requires parent exact normal G11BM, one changed path exactly the revocation
basename, Git mode100644, expected blob, all parent tree entries unchanged,
clean index/worktree, locks exact, and exact direct-child lost-status reuse.
Commit failure/ambiguity is external permanent stop; it never authorizes G11BN
or a second revocation commit.

G11BM-R contains no `bootstrap_projection`,
`bootstrap_terminal_projection_v2`, or old `bootstrap_stop_projection_v1`. Its
exact normal G11BM parent already durably owns the completed normal bootstrap
history and is bound here by commit, path, blob, and semantic digest. Revocation
must not restate, replace, or reinterpret that normal history as an early
stopped bootstrap.

## Correction 6: revocation-first postcrash selection

Before accepting any normal G11BM for SIGN continuation or any G11BN descendant,
live/restart selection first tests whether exact normal G11BM has an exact
one-path direct child with the fixed G11BM-R path.

- exact valid G11BM-R means terminal permanent quarantine; no SIGN/G11BN parser
  can continue;
- exact absence permits inherited normal G11BM/G11BN checks only if stable HEAD/
  ancestry proves no revocation descendant;
- malformed/unsafe/ambiguous revocation path or unexpected child is external
  quarantine stop, never treated as absence;
- no commit may descend from G11BM-R into G11BN.

The revocation commit preserves normal G11BM bytes and semantic digest as
historical evidence while revoking their success eligibility.

## Correction 7: common cleanup observation and limitations

Exit75 provides no channel by which publisher can observe guardian cleanup
success or failure. G11BJKT supersedes every promise of a bounded subordinate
cleanup result. The only public cleanup field in wrapper/failure/quarantine/
revocation schemas is:

```text
cleanup_observation="unobserved_best_effort_only"
```

No cleanup success/failure bool, token, count, error, fd, or status may appear.
Guardian still applies best-effort cleanup before `_exit(75)`, but public
evidence asserts policy only.

`postclose_public_limitations_v2` is this exact ordered array:

```text
[
"cleanup_outcome_unobserved_best_effort_policy_only",
"exit75_attests_postclose_enumeration_failure_only",
"sign_and_result_absent",
"later_runtime_diagnostics_subordinate_no_success",
"g11bn_permanently_forbidden",
"publication_failure_external_no_reason_rewrite"
]
```

`limitations_sha256` uses domain
`qq-hermes.phase17.g11.postclose-public-limitations.v2`, then NUL,
u64 canonical-array length, canonical array bytes, final NUL. All four public
surfaces use the exact same array bytes/digest:

```text
G11BL-B wrapper when evidence_variant=postclose_failure_base
G11BL-F failure evidence
early quarantine G11BM v2
late G11BM-R revocation
```

Normal G11BL/G11BM success retains its inherited normal limitations.

## Correction 8: guardian failure and bootstrap projections v2

```text
guardian_failure_projection_v2=[
["reason","ascii_exact","signing_guardian_postclose_enumeration_failed",128],
["reap_kind","ascii_exact","exited",32],
["exit_code","nonbool_int","exact_75",2],
["reap_checkpoint","ascii_exact_enum","guardian_liveness_checkpoint",128],
["cleanup_observation","ascii_exact","unobserved_best_effort_only",64]
]

bootstrap_terminal_projection_v2=[
["gate_state","ascii_exact_enum","never_released|closed_before_child|active_child_stopped|released",64],
["child_terminal_state","ascii_exact_enum","none|terminally_reaped_failure|terminally_reaped_retained",64]
]
```

Allowed bootstrap pairs are exact and exhaustive:

| gate state | child terminal state |
| --- | --- |
| `never_released` | `none` |
| `closed_before_child` | `none` |
| `active_child_stopped` | `terminally_reaped_failure` |
| `released` | `terminally_reaped_retained` |

The final pair says only that normal bootstrap/runtime child terminal evidence
was already retained. It does not assert semantic success, override exit75
quarantine, or replace the separately bound process projection. Any cross-pair
is invalid. These exact objects replace prior cleanup-status promises and old
`bootstrap_stop_projection_v1`, which has zero active authority.

## Correction 9: complete inherited G11BM runtime projection

`g11bm_inherited_runtime_projection_v2` is the complete owner of every inherited
runtime/evidence/selection field not promoted to the quarantine root:

```text
g11bm_inherited_runtime_projection_v2=[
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
["process_wait_status","ordered_dict_or_none","retained_content_free_wait_projection",4096],
["unsafe_transport_projection","ordered_dict_or_none","retained_unsafe_transport_projection",4096],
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
["child_reap_state","ascii_bounded","no_child_or_retained_reap_state",64]
]
```

For minimal early exit75, optional blobs/projections are None, receipt/transport/
process states are `not_created`, counts are exact zero maps, launcher/capture/
line4/semantic values are None/zero, and child reap state is `no_child`. For a
later but normal-G11BM-absent exit75, every safely durable inherited value is
copied byte-for-byte from G11BL-B/process evidence; missing values use the exact
None/zero mapping above. Unsafe required evidence cannot enter this branch.

`g11bm_document_durability`, G11BM self-write/fsync/chmod/stage/commit claims,
raw E/B/output/wait status, and every unlisted inherited root field have exact
zero occurrence. Publication gates remain external.

## Correction 10: complete early quarantine G11BM replacement root

Early quarantine schema supersedes v1 with unique
`phase-17g11-v2-signing-guardian-postclose-quarantine-v2`, version2. Exact root:

```text
g11bm_postclose_quarantine_v2=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-postclose-quarantine-v2",128],
["schema_version","nonbool_int","exact_2",1],
["status","ascii_exact","attempt_quarantined",64],
["failure","ascii_exact","signing_guardian_postclose_enumeration_failed",128],
["protocol_identifier","ascii_exact","phase-17g11-terminal-artifact-verification-v2",256],
["attempt_id","lower_hex64","sha256",64],
["g11bk_commit","lower_hex40","git_commit",40],
["g11bk_document_blob","lower_hex40","git_blob",40],
["g11bl_base_commit","lower_hex40","git_commit",40],
["attempt_evidence_commit","lower_hex40","g11bl_failure_commit",40],
["g11bl_wrapper_git_blob","lower_hex40","git_blob",40],
["g11bl_failure_evidence_git_blob","lower_hex40","git_blob",40],
["claim_sha256","lower_hex64","safe_claim_sha256",64],
["signing_guardian_procedure_sha256","lower_hex64","guardian_procedure_v6_sha256",64],
["inherited_runtime_projection","ordered_dict","g11bm_inherited_runtime_projection_v2",196608],
["normal_g11bm_selection","ordered_dict","normal_g11bm_early_absence_selection_v2",4096],
["guardian_reap_projection","ordered_dict","guardian_failure_projection_v2",4096],
["bootstrap_projection","ordered_dict","bootstrap_terminal_projection_v2",4096],
["cleanup_observation","ascii_exact","unobserved_best_effort_only",64],
["publication_precedence","ascii_exact","safe_claim_exit75_before_later_semantics",128],
["sign_seen","bool","exact_false",5],
["result_seen","bool","exact_false",5],
["g11bn_forbidden","bool","exact_true",5],
["quarantine_permanent","bool","exact_true",5],
["limitations","ordered_array","postclose_public_limitations_v2",4096],
["limitations_sha256","lower_hex64","postclose_public_limitations_v2_sha256",64]
]
```

This is a complete replacement, not an extension list. Every inherited field is
owned by the explicit nested projection or exact-zero rule. G11BM document uses
the inherited exact machine wrapper markers/canonical encoder and cap1,048,576.

`semantic_payload_sha256` is SHA-256 over the exact canonical JSON root bytes
between inherited G11BM wrapper fences. It is computed after root construction,
is not inserted into that same root, and is compared by postcrash parsers and
any later signed normal-chain consumer. `limitations_sha256` hashes only the
fixed limitations array and is safely included in root.

G11BM parent is exact G11BL-F; terminal `attempt_evidence_commit` is G11BL-F and
`g11bl_base_commit` is its parent. No second G11BM or side branch is allowed.

## Correction 11: G11BL wrapper/failure version synchronization

G11BL wrapper v3 is a complete replacement root, not an old-root insertion
recipe:

```text
g11bl_machine_wrapper_v3=[
["schema","ascii_exact","phase-17g11-v2-attempt-evidence-wrapper-v3",128],
["schema_version","nonbool_int","exact_3",1],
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
["signing_guardian_procedure_manifest","ordered_dict","signing_guardian_procedure_v6",1048576],
["signing_guardian_procedure_sha256","lower_hex64","guardian_procedure_v6_sha256",64],
["guardian_failure_projection_or_none","ordered_dict_or_none","guardian_failure_projection_v2",4096],
["cleanup_observation","ascii_bounded_or_none","none_or_exact_unobserved_best_effort_only",64],
["limitations","ordered_array","attempt_evidence_limitations_by_variant_v3",65536],
["limitations_sha256","lower_hex64","attempt_evidence_limitations_by_variant_v3_sha256",64]
]
```

The non-None cleanup value is the one exact built-in ASCII token
`unobserved_best_effort_only`; no other bounded string is valid. Exact variant
matrix is:

| evidence variant | process field triple | guardian failure | cleanup | limitations/digest |
| --- | --- | --- | --- | --- |
| normal | all None iff inherited admitted set has no process; otherwise all present and byte-match retained process evidence | exact None | exact None | exact inherited normal limitations bytes and inherited canonical digest |
| postclose_failure_base | all None for no-process early failure; otherwise all present and byte-match retained process evidence | exact `guardian_failure_projection_v2` | exact `unobserved_best_effort_only` | exact `postclose_public_limitations_v2` and its v2 digest |

Partial process triples, failure/cleanup values from the other variant, or a
limitations/digest mismatch are invalid. Complete wrapper cap remains2,097,152:
exactly one full procedure v6 object cap1,048,576 plus all remaining wrapper
bytes cap1,048,576.

G11BL-F failure evidence v2 is also one complete root:

```text
g11bl_postclose_failure_v2=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-postclose-failure-v2",128],
["schema_version","nonbool_int","exact_2",1],
["status","ascii_exact","failure_evidence_frozen",64],
["reason","ascii_exact","signing_guardian_postclose_enumeration_failed",128],
["protocol_identifier","ascii_exact","phase-17g11-terminal-artifact-verification-v2",256],
["attempt_id","lower_hex64","sha256",64],
["g11bk_commit","lower_hex40","git_commit",40],
["g11bl_base_commit","lower_hex40","git_commit",40],
["claim_sha256","lower_hex64","safe_claim_sha256",64],
["signing_guardian_procedure_sha256","lower_hex64","guardian_procedure_v6_sha256",64],
["g11bl_wrapper_path_token","ascii_exact","phase-17g11bl-v4-development-frozen-test-provenance-attempt-evidence.md",256],
["g11bl_wrapper_git_blob","lower_hex40","git_blob",40],
["guardian_reap_kind","ascii_exact","exited",32],
["guardian_exit_code","nonbool_int","exact_75",2],
["guardian_reap_checkpoint","ascii_exact_enum","guardian_liveness_checkpoint",128],
["bootstrap_projection","ordered_dict","bootstrap_terminal_projection_v2",4096],
["cleanup_observation","ascii_exact","unobserved_best_effort_only",64],
["process_evidence_git_blob_or_none","lower_hex40_or_none","git_blob",40],
["process_projection_or_none","ordered_dict_or_none","retained_process_projection",4096],
["sign_seen","bool","exact_false",5],
["result_seen","bool","exact_false",5],
["g11bn_forbidden","bool","exact_true",5],
["limitations","ordered_array","postclose_public_limitations_v2",4096],
["limitations_sha256","lower_hex64","postclose_public_limitations_v2_sha256",64]
]
```

Its two process fields are both None or both present and byte-match the wrapper
process blob/projection; partial pairs are invalid. Complete failure-document cap
remains65,536. No old wrapper/failure root or cleanup result field survives.

Live and postcrash parsing canonical-decodes these complete v3/v2 roots directly,
checks the wrapper variant matrix before following G11BL-F, and requires the
failure process pair, procedure digest, wrapper blob, guardian projection,
bootstrap pair, cleanup token, limitations bytes, and limitations digest to
byte-match their G11BL-B sources. It never reconstructs either root by applying
insertions to an old schema.

## Correction 12: durable public-root mapping

`public_root_mapping_record_v1` exact root is:

```text
public_root_mapping_record_v1=[
["root_token","ascii_bounded","unique_public_root_token",64],
["root_kind","ascii_exact_enum","python_executable|dynamic_loader|libc|stdlib_source|stdlib_extension|standard_system_dso",64],
["canonical_public_standard_root_path","ascii_bounded","fixed_absolute_standard_path",256],
["root_path_sha256","lower_hex64","public_standard_root_path_v1_sha256",64]
]
```

Allowed paths are fixed ASCII absolute canonical paths equal to their no-symlink
realpath and component-resolved identity. They are limited to `/usr/bin`,
`/usr/lib`, `/lib`, or explicitly listed canonical multiarch/version children
under those roots. `/home`, repository, task, workspace, temporary, user,
runtime-discovered private, relative, symlinked, `.`/`..`, or writable roots are
forbidden.

`root_path_sha256` domain is
`qq-hermes.phase17.g11.public-standard-root-path.v1`, then NUL, u64 ASCII path
length, exact path bytes, final NUL.

Mapping records sort by raw ASCII root token and require unique tokens. Within
one `root_kind`, a candidate path uses the longest component-boundary matching
root; equal-length/multiple same-priority matches stop. Across kinds, DSO
classification retains exact precedence:

```text
python executable > dynamic loader > libc > stdlib extension > standard system DSO
```

Stdlib source classification uses its own kind and longest-root rule. Earlier
kind match excludes later kinds. Every live root-relative projection must use
the chosen mapping record exactly.

Complete mapping digest is:

```text
domain="qq-hermes.phase17.g11.public-root-mapping.v1"
domain || NUL
u64be(record_count)
for each sorted mapping record:
  u64be(record_canonical_length) || record_canonical_bytes
final NUL
```

`g11bk_public_root_policy_sha256` must byte-equal this lowercase64 digest. Mapping
count is1..64, each record cap512, complete array cap32,768.

These are committed public standard-policy paths, not raw runtime-discovered
private paths. Postcrash can reconstruct token mapping directly from G11BL full
procedure without an opaque hash inversion.

## Correction 13: import policy v4 complete root

Import policy v4 supersedes v3. Exact root is:

```text
import_policy_manifest_v4=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-import-policy-v4",128],
["schema_version","nonbool_int","exact_4",1],
["fixed_import_order","ordered_array","retained_fixed_import_order",4096],
["public_root_mapping","ordered_array","public_root_mapping_record_v1",32768],
["g11bk_public_root_policy_sha256","lower_hex64","public_root_mapping_v1_sha256",64],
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

Complete cap is65,536. Import policy v3 token-list/opaque-digest schema has exact
zero active authority.

## Correction 14: procedure v6 complete replacement

Procedure v6 changes procedure schema/version/domain, replaces the import-policy
field with v4 at cap65,536, and reallocates the fixed 262,144-byte envelope:
posix-spawn cap becomes16,384, guardian-mode cap8,192, cleanup cap4,096, and the
scalar/key/punctuation reserve8,192. These are procedure-container caps only;
the retained nested spawn/guardian/cleanup schemas, fields, and order do not
change. All other public identity/module/DSO/startup/replacement/OpenSSL fields
and order remain.

Exact full root is:

```text
signing_guardian_procedure_v6=[
["schema","ascii_exact","phase-17g11-v2-signing-guardian-procedure-v6",128],
["schema_version","nonbool_int","exact_6",1],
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
["import_policy_manifest","ordered_dict","import_policy_manifest_v4",65536],
["posix_spawn_manifest","ordered_dict","retained_g11bjkn_posix_spawn_manifest",16384],
["openssl_identity","ordered_dict","retained_g11bjkn_openssl_identity",4096],
["guardian_mode_manifest","ordered_dict","retained_g11bjkn_guardian_mode_manifest",8192],
["cleanup_manifest","ordered_dict","retained_g11bjkn_cleanup_manifest",4096]
]
```

Procedure v6 outer cap remains1,048,576:

```text
module records <=524288
DSO records <=262144
startup <=131072
import policy <=65536
spawn <=16384
OpenSSL <=4096
guardian mode <=8192
cleanup <=4096
three DSO bindings <=24576
fixed scalars/keys/punctuation <=8192
total envelope <=262144
```

Envelope arithmetic is exact:
`131072+65536+16384+4096+8192+4096+24576+8192=262144`.

Validation applies the named nested schema first and then the tighter procedure
container cap. Any actual canonical spawn/guardian/cleanup value exceeding its
new cap fails closed before READY and creates no claim, process evidence, G11BL,
G11BM, SIGN, or G11BN authority; no truncation or alternate envelope exists.

Digest domain is `qq-hermes.phase17.g11.guardian-procedure.v6` with inherited
domain/NUL/u64 canonical procedure/finalNUL framing. Every active
`signing_guardian_procedure_sha256` domain becomes
`guardian_procedure_v6_sha256` in READY/projection/claim/process/G11BL/SIGN/
postcrash. Procedure v1-v5 and import policy v1-v3 have exact zero active
authority.

G11BL wrapper persists the full procedure v6 including mapping. Postcrash
canonical re-encodes mapping/import/procedure, recomputes mapping digest and
requires `g11bk_public_root_policy_sha256` equality, then verifies every module/
DSO root-relative projection under that mapping. Historical runtime root
discovery is never rerun.

## Correction 15: semantic payload and publication precedence

Normal G11BM and early quarantine G11BM use inherited exact machine wrapper:

````text
prefix = b"<!-- G11BM_MACHINE_RECORD_V1:START -->\n```json\n"
suffix = b"\n```\n<!-- G11BM_MACHINE_RECORD_V1:END -->\n"
````

The canonical JSON object line has no LF/CR and uses inherited canonical encoder.
`semantic_payload_sha256` is SHA-256 over that exact canonical root line only,
excluding wrapper bytes. Quarantine limitations digest is independently over
the exact limitations array as Correction 7.

Publication/commit failure precedence is total:

```text
normal G11BM selection ambiguity -> external stop
exact normal absent + exit75 -> early G11BL-F/quarantine branch
exact normal exists + exit75 -> G11BM-R branch
G11BL-F/quarantine or G11BM-R create/stage/commit ambiguity -> external permanent stop
valid revocation -> permanent quarantine before any G11BN selection
no failure publication can fabricate runtime success or alter exit75 reason
```

No second normal G11BM, second early quarantine G11BM, sibling revocation, side
branch, reset, amend, rewrite, or deletion is authorized.

## Correction 16: branch and cycle audit

Exact exit75 branches are:

| branch | base HEAD before guardian reap | terminal evidence topology | attempt evidence | G11BN |
| --- | --- | --- | --- | --- |
| early/normal absent | G11BL-B | G11BL-B -> G11BL-F -> quarantine G11BM v2 | terminal G11BL-F; base separately recorded | forbidden |
| late/normal exists | normal G11BM | normal G11BM -> G11BM-R | remains G11BL-B | forbidden |
| guardian live | exact normal G11BM | inherited SIGN/RESULT/G11BN | G11BL-B == signed g11bl commit | inherited only |

Cycles are absent: normal G11BM selection uses retained preexisting bytes/blob;
G11BM-R references only committed normal G11BM; early quarantine references
committed G11BL-F; neither failure document contains its own commit; procedure
v6 mapping precedes READY/claim/G11BL; G11BN remains unchanged.

Privacy: root mapping contains only fixed public standard policy paths under
controlled `/usr/bin`, `/usr/lib`, `/lib`; it contains no runtime-discovered
home/repo/task/private path. Failure schemas contain content-free cleanup policy,
reap/checkpoint/selection tokens and public Git/digest identities, never raw PID/
wait status/output/dev/inode/private path.

Retained fd/session/pidfd/spawn/ACK/grant/RESULT/26/21 surfaces are unchanged.

## Superseding topology

| phase | direct parent | exact changed paths |
| --- | --- | --- |
| G11BJKT standalone correction | G11BJKS | this G11BJKT research document only |
| G11BJKU independent correction check | G11BJKT | one new G11BJKU research document only |
| G11BJKV correction anchor | G11BJKU, only if pass | one new G11BJKV research document only |
| G11BJKW bootstrap implementation | G11BJKV | authorized bootstrap source/test and one new G11BJKW implementation record |
| G11BJKX implementation check | G11BJKW | one new G11BJKX research document only |
| G11BJKY implementation anchor | G11BJKX, only if pass | one new G11BJKY research document only |
| G11BJKZ source/test freeze | G11BJKY | one new G11BJKZ freeze record; source/test unchanged |
| G11BJKAA freeze check | G11BJKZ | one new G11BJKAA research document only; source/test unchanged |

G11BJKT is not an anchor. G11BJKU is not an implementation phase.

## Independent check and mutation requirements

Future G11BJKU documentation checking and later authorized invented tests must
cover at least:

- normal G11BM commit-child success/lost/absent/ambiguous states; exact selection
  order; retained bytes/blob/semantic digest; parent/path/mode/index/locks;
  terminal child reap; no second normal commit; and guardian check only after
  selection;
- branch-total early-absence v2 `not_started`/`child_reaped_absent` mappings,
  exact False/True child-reap state, exact optional exit/expected/observed
  fields, absence proof, and rejection of partial/un-reaped/ambiguous states;
- all branch-table schedules, especially guardian exit during normal commit,
  exact absent early branch, exact exists late revocation, live normal success,
  absent-live and ambiguous external stops;
- G11BM-R path/wrapper/root/cap/O_EXCL/fsync/0400/parent/one-path/tree/blob/
  expected/lost-status semantics, no own commit, terminal HEAD, attempt evidence
  unchanged, no bootstrap-stop restatement, parent-owned normal bootstrap, and
  revocation-first postcrash/G11BN rejection;
- complete early quarantine v2 root and inherited runtime projection: every
  claim/receipt/transport/process/durability/wait/capture/selection/count/
  semantic field actual or exact None/zero, removed G11BM self-durability, and
  no raw E/B/output/status;
- common cleanup observation, exact limitations strings/order/domain/digest,
  wrapper/failure/quarantine/revocation equality, and absence of claimed cleanup
  success/failure;
- complete 21-field G11BL wrapper-v3 and 24-field G11BL-F-v2 roots, exact normal/
  failure-base process/failure/cleanup/limitations branch matrix, rejection of
  partial optional tuples, caps, and direct live/postcrash parsing without old-
  root insertion logic;
- exact `bootstrap_terminal_projection_v2` four-pair mapping across early
  G11BL-F/quarantine, released/reaped-retained non-success semantics, separate
  process binding, old-v1 zero authority, and absence from late G11BM-R;
- exact normal/quarantine semantic payload hashing and external publication
  failure precedence with no second G11BM/side branch;
- public root mapping record/path restrictions, no-symlink/canonical policy,
  unique tokens, longest same-kind match, cross-kind precedence, mapping digest,
  G11BK policy equality, and rejection of home/repo/task/private paths;
- import policy v4 and procedure v6 complete roots/caps/version-zero, wrapper
  durability, live/postcrash relative projection verification, and mapping
  reconstruction without current runtime discovery;
- procedure-v6 envelope-cap reallocation at exact 16,384/8,192/4,096/8,192
  boundaries, nested-schema/order preservation, and fail-closed overflow before
  READY with no truncation or downstream authority;
- retained procedure module/DSO/argv/replacement/fd/spawn/session/ACK/grant/
  mirror/RESULT/26/21 mutants and no G11BN root/frame change;
- G11BJKT-through-G11BJKAA topology, privacy, accounting, rollback, and no
  premature implementation authority.

## Privacy, safety, observability, rollback, and accounting

Public evidence may contain fixed standard root mapping paths, root/relative
tokens, module/DSO identities, procedure objects/digests, Git parent/blob/path
identities, selection booleans, exit75/checkpoint tokens, common cleanup policy,
and fixed limitations. It must not contain runtime-discovered private paths,
home/repo/task paths, raw proc maps/dev/inode/PID/wait status/output, raw
literal/file bytes, project source/test, eligible/fixture/artifact/fixed input,
private key/fd, packet/output, prompt, URL, secret, search evidence, model output,
raw chat, or private identifier.

Failures are content-free. No fallback Git selection, revocation topology,
quarantine root, cleanup status, limitation list/digest, root mapping, import/
procedure version, or current-runtime postcrash reconstruction exists.

Observed G11BJKT documentation accounting:

```text
necessary committed research documents consulted = 6
Git documentation identity operations = 4
eligible frozen metadata/content/actual-size queries = 0 / 0 / 0
project source/test content reads = 0 / 0
fixture/artifact/fixed-input content reads = 0 / 0 / 0
standard-library/DSO/proc content reads = 0 / 0 / 0
executable/OpenSSL identity or execution = 0 / 0
owner/launcher/bootstrap/publisher/guardian execution = 0 / 0 / 0 / 0 / 0
socket/pidfd/posix_spawn/runtime/Git-publication operations = 0 / 0 / 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
network/model/QQ operations = 0 / 0 / 0
source/test modifications = 0 / 0
new research documents = 1
stage/commit operations = 0 / 0
```

While uncommitted, rollback is deletion of this one G11BJKT document. Its
commit/blob are unavailable until separately authorized documentation commit
and are not prewritten. Committed G11BJKS remains fail-closed evidence.

## Known limitations and next gate

This correction specifies documentation/Git/schema behavior only. It does not
execute Git, CPython, Linux, OpenSSL, or runtime paths. G11BJKU must fail closed
if late revocation, complete quarantine semantics, limitations/cleanup policy,
durable root mapping, or procedure envelope-cap allocation retains any choice;
it may not repair inline. A retained nested spawn/guardian/cleanup object that
fits its own schema but exceeds the tighter v6 container cap is intentionally
ineligible rather than truncated or upgraded.

Next gate is exactly:

```text
authorized after a G11BJKT documentation commit = G11BJKU independent correction check only
G11BJKT passing decision = not claimed
G11BJKV correction anchor = unauthorized pending passing G11BJKU
G11BJKW implementation = unauthorized pending G11BJKV
G11BJKX implementation check = unauthorized
G11BJKY implementation anchor = unauthorized
G11BJKZ source/test freeze = unauthorized
G11BJKAA freeze check = unauthorized
G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may advance before a committed passing G11BJKU and subsequent
G11BJKV anchor. G11BJKT itself is not an anchor.

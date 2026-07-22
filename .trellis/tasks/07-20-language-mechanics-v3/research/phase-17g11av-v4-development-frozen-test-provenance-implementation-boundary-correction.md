# Phase-17G11AV V4 development frozen-test provenance implementation-boundary correction

## Correction decision

Committed G11AT remains failed final-correction evidence and committed G11AU
remains its independent fail-closed check. G11AV corrects the seven remaining
mechanical gaps without changing the accepted pure owner or querying eligible
fixed metadata/content.

```text
G11AT status = retained failed correction
G11AU status = retained fail-closed check
new eligible fixed metadata/content access = 0 / 0
worker/launcher implementation authority = false while G11AV is draft
```

## Goal, hypothesis, and interval

Goal:

```text
freeze the exact final boundary that an implementation/check pair can execute
without inventing Git structure, bootstrap counts, JSON bytes, terminal rows,
object-store guarantees, grant types, or evidence-commit behavior
```

Hypothesis:

```text
a real minimal bare sandbox oracle, bootstrap attestation handoff, conservative
post-crash states, one canonical JSON encoder, total entry/cleanup mappings,
explicit object-store trust, exact grant literals, and idempotent evidence
commit close G11AU
```

The interval begins after:

```text
G11AU commit = 9ff6d3fe8f52c93ed598abb43af609266f6b4a58
G11AU document Git blob = 3e59bc8b046f9a2f0eed31748293b9b4397c69de
```

It uses committed protocol documents only. Earlier same-turn reads and the
historical exact-size exposure remain separately disclosed; neither is reset.

## Correction 1: structurally valid sandbox Git repository

Launcher creates the deterministic mode-0700 sandbox root from G11AT and then
exactly this tree before worker use:

```text
<sandbox>/
  HEAD                 regular 0600
  config               regular 0600
  objects/             directory 0700
  refs/                directory 0700
    heads/             directory 0700
    tags/              directory 0700
```

Exact HEAD bytes:

```text
ref: refs/heads/__phase17g11_unborn__\n
```

The unborn ref path is never created, resolved, queried, or used as authority.

Exact config bytes, including final LF:

```text
[core]
\trepositoryformatversion = 0
\tbare = true
\tfilemode = false
```

Creation order is root, objects, refs, heads, tags, HEAD, config. Every
directory uses nofollow/openat checks, every file uses O_EXCL/O_NOFOLLOW,
complete writes, file fsync, then child-to-parent directory fsync. The launcher
opens the finished sandbox root with O_PATH and retains it for worker.

Worker environment points `GIT_DIR` at the sandbox fd and
`GIT_OBJECT_DIRECTORY` at the separately opened real `.git/objects` fd. No
command queries HEAD/ref state.

Implementation acceptance requires one real positive integration test using:

- `/usr/bin/git`;
- a temporary invented source repository/object database;
- an independently created protocol sandbox;
- actual O_PATH descriptors and `/proc/self/fd` paths;
- exact `pass_fds` and fixed environment;
- every fixed command family, including commit parent/path, ancestry, type,
  size, object-format/bare state, and invented blob content.

Hostile real-Git variants close/reuse each fd, remove HEAD/refs/objects, mutate
HEAD/config bytes/modes, remove `/proc/self/fd`, change object format, or supply
missing objects. No eligible real object is named.

Cleanup removes config, HEAD, tags, heads, refs, objects, then sandbox root via
retained fds. Pre-worker create failure and post-worker cleanup failure are
distinct launcher states.

## Correction 2: conservative durability evidence

G11AT S0-S9 and T0-T6 ordering remains the required live-process sequence. A
successful fsync syscall controls whether the live process may advance, but a
later reader does not infer that syscall solely from bytes/path/mode.

Post-process receipt states are deliberately conservative:

```text
claim_absent
claim_only
receipt_absent
receipt_start_bytes_partial
receipt_start_bytes_complete_durability_unknown
receipt_terminal_bytes_partial
receipt_terminal_bytes_complete_finalization_unknown
receipt_terminal_finalized_attested
```

Only a validated launcher envelope observed after T5 can support
`receipt_terminal_finalized_attested`, because stdout is attempted only after
T5. Without that envelope, complete bytes remain durability/finalization
unknown. Every non-absent claim state is no-retry regardless of classification.

This is an evidence-strength correction, not a weakening of runtime order. The
bootstrap still refuses to load launcher source until claim fsync, claim-parent
fsync, receipt first-event fsync, and receipt-parent fsync all return success.

## Correction 3: exact bootstrap attestation handoff

Outer bootstrap passes four positional values to launcher:

```python
run_fixed_provenance_extraction(
    grant: dict,
    receipt_fd: int,
    receipt_attestation: dict,
    bootstrap_attestation: dict,
    /,
) -> dict
```

`bootstrap_attestation` exact schema is
`phase-17g11-v2-bootstrap-attestation-v1`, version 1. Key order:

```text
schema
schema_version
attempt_id
claim_create
claim_file_fsync
claim_parent_fsync
receipt_create
receipt_start_write
receipt_start_fsync
receipt_parent_fsync
launcher_source_read
launcher_source_hash
launcher_compile
launcher_exec
launcher_source_git_blob
first_event_length
first_event_sha256
receipt_attestation_sha256
```

Every count is exact built-in int 1 on launcher entry. Hashes are lowercase
64-hex except launcher Git blob lowercase 40-hex. Attempt ID and first-event
values must equal grant/receipt attestation. Bootstrap computes
`receipt_attestation_sha256` over the canonical JSON bytes defined below.

Launcher rejects entry before repository/source work unless grant, receipt fd,
receipt attestation, and bootstrap attestation all have exact built-in
type/order/value relationships. Launcher `startup_counts` copies verified
bootstrap counts and appends only launcher-owned counters; it never hardcodes an
unobserved external operation.

Bootstrap failure before valid launcher entry produces no launcher envelope and
is classified only by later G11BM external evidence.

## Correction 4: one canonical JSON byte encoding

All grant-attestation digests, receipt events, launcher envelopes, and stdout
use exact built-in recursive values. Validators reject subclasses, bytes,
non-finite float, depth over 64, aggregate nodes over 65,536, and strings over
1,048,576 UTF-8 bytes before encoding.

Canonical JSON data bytes are exactly equivalent to:

```python
json.dumps(
    value,
    ensure_ascii=True,
    allow_nan=False,
    separators=(",", ":"),
    sort_keys=False,
).encode("utf-8")
```

Dict insertion order must already equal the frozen schema order. No whitespace,
key sorting, BOM, slash rewriting, or alternate encoder is allowed.

Framing:

```text
receipt event line = canonical JSON data bytes + exactly one LF
stdout launcher envelope = canonical JSON data bytes + exactly one LF
first_event_sha256 = SHA-256 over complete first-event line including LF
wrapper_sha256 = SHA-256 over launcher-envelope data bytes excluding LF
wrapper_length = length of launcher-envelope data bytes excluding LF
```

Complete write loop retries EINTR, treats zero progress as terminal, advances
only by the exact returned byte count, and never retries a completed line.

Tests/checkers reconstruct bytes with an independent encoder implementation and
literal expected byte strings; production encoder/validator is forbidden as
the expected oracle.

G11AV normatively re-adopts G11AT's exact receipt first/terminal event key
orders, worker root/codes/count order, launcher-envelope root/startup-count
order, and G11BK/G11BM research-record field order, with phase tokens updated
by the topology below and with the terminal/entry corrections in this document.

Private fd attestation is never projected verbatim. Public receipt projection
used in worker/launcher envelopes has exact key order:

```text
schema
schema_version
attempt_id
first_event_length
first_event_sha256
parent_entry_fsynced
```

It omits fd number, device, inode, flags, modes, absolute paths, and offsets.
Bootstrap/launcher validate the full private attestation internally before
constructing this sanitized projection.

## Correction 5: total bootstrap, launcher, worker, and cleanup mapping

### Bootstrap outcomes before launcher entry

These produce no launcher envelope/terminal event:

```text
claim_open_failed
claim_only
receipt_create_failed
receipt_start_write_failed
receipt_start_fsync_failed
receipt_parent_fsync_failed
launcher_source_open_failed
launcher_source_identity_failed
launcher_source_compile_failed
launcher_source_execute_failed
launcher_entry_contract_failed
launcher_grant_validation_failed
launcher_receipt_binding_failed
launcher_bootstrap_attestation_failed
```

They are later G11BM evidence variants based on claim/receipt bytes plus trusted
operator observation. No unvalidated attempt/identity value is echoed.

### Launcher entry and terminal table

After exact launcher entry validation, each expected condition has one envelope:

| condition | status | failed_stage | code | worker result |
| --- | --- | --- | --- | --- |
| repository/object-store invalid | execution_failed | repository | `G11L_LAUNCHER_FAILED:repository_identity` | None |
| sandbox creation invalid | execution_failed | sandbox_create | `G11L_LAUNCHER_FAILED:sandbox_create` | None |
| pure source invalid | execution_failed | pure_source | `G11L_LAUNCHER_FAILED:pure_source_identity` | None |
| worker source invalid | execution_failed | worker_source | `G11L_LAUNCHER_FAILED:worker_source_identity` | None |
| source compile invalid | execution_failed | source_compile | `G11L_LAUNCHER_FAILED:source_compile` | None |
| source execute/export invalid | execution_failed | source_execute | `G11L_LAUNCHER_FAILED:source_execute` | None |
| worker return malformed/raises | execution_failed | worker | `G11L_LAUNCHER_FAILED:worker_contract` | None |
| worker valid, cleanup succeeds | execution_completed | None | `G11L_LAUNCHER_WRAPPER_READY` | retained dict |
| worker valid, cleanup fails | execution_failed | sandbox_cleanup | `G11L_LAUNCHER_FAILED:sandbox_cleanup` | retained dict |

All rows derive `startup_counts` from validated bootstrap plus launcher state.
Post-worker cleanup failure retains the valid worker result and its exact
content counts. Identity visibility is None until each complete nested map
validates; receipt/bootstrap maps appear only after entry validation.

Unexpected exception before canonical envelope completion produces no terminal
event/envelope and later `receipt_started_launcher_aborted`. Terminal append or
finalization failure likewise produces no claimed terminal code.

Entry/grant/receipt/bootstrap failures likewise produce no launcher envelope,
because the launcher has not yet proved that it owns the receipt fd or trusted
attempt identity required for a terminal append.

### Worker mapping

Worker schema/codes/root keys from G11AT are incorporated unchanged. Exact
`failed_stage` values are `runtime_code`, `authorization`, `metadata`,
`evaluator_blob_read`, `publisher_blob_read`, `pure_owner`, or `internal`.

For every internal exception, current monotonic state fixes requests/successful
reads and identity visibility:

```text
before evaluator request = 0/0 requests, 0/0 successful
during evaluator failure = 1/0, 0/0
after evaluator success before publisher = 1/0, 1/0
during publisher failure = 1/1, 1/0
after publisher success = 1/1, 1/1
```

Valid pure failure/pass both produce worker `execution_completed` with retained
pure result. Launcher completion describes worker-envelope acquisition, not
pure semantic pass.

### Terminal receipt and stdout

Every completed launcher envelope, including expected failure envelopes, is
canonicalized/digested and durably appended before stdout. Receipt terminal
code equals the envelope terminal code. Receipt/terminal failure itself has no
durable terminal code and is classified externally.

## Correction 6: explicit real object-store trust boundary

The verified launcher anchors the real `.git/objects` root with O_PATH and
rejects root symlink/non-directory plus `info/alternates` and
`info/http-alternates`. Git then performs its own internal loose/pack/info path
traversal beneath the proc-fd path.

G11AV explicitly trusts that internal object-store subtree under the fixed
trusted-operator, non-hostile-same-uid repository model. O_PATH is claimed only
to bind the root directory, not to impose nofollow on Git's internal opens.

The design does not claim resistance to same-uid mutation, internal symlinks,
pack replacement, or object-store rollback during the attempt. Git object IDs,
zlib/object parsing, and the fixed SHA-1 identities still detect mismatched
objects; missing/corrupt objects fail. If this object-store trust assumption is
not acceptable at G11BG preflight, the attempt is not authorized.

Invented tests disclose the boundary by demonstrating that root nofollow does
not police internal symlinks; they must not misreport a stronger guarantee.

## Correction 7: exact grant controls and idempotent evidence commit

G11AV normatively retains the post-commit external-operator substitution but
updates the final anchor phase to G11BK. G11BK contains exactly one occurrence
of `ACTUAL_G11BK_COMMIT`, `ACTUAL_G11BK_DOCUMENT_BLOB`, and
`ACTUAL_ATTEMPT_ID`, never its own identity. After commit, trusted operator
verifies G11BK parent G11BJ and one-path document ownership, substitutes actual
40/40/64 lowercase ASCII values under the exact G11AT occurrence/digest rules,
and runs the external command once.

Attempt ID domain is
`phase-17g11-v2-fixed-extraction-attempt-v3` with NUL-framed actual G11BK
commit/blob and worker/launcher freeze-check commits. Runtime worker verifies
the G11BK commit object, parent, and document path/blob as secondary consistency
without inspecting HEAD.

Grant root controls:

```text
root key order =
  schema
  schema_version
  protocol_identifier
  actual_preflight_anchor_commit
  actual_preflight_anchor_document_blob
  attempt_id
  pure_owner_identities
  worker_identities
  launcher_identities
  preflight_identities
  authorized_test_blobs
  within_public_cap
  initial_target_absence
  claim_path_token
  receipt_path_token
schema = exact built-in str phase-17g11-v2-post-commit-extraction-grant-v3
schema_version = exact built-in non-bool int 3
protocol_identifier = exact built-in str phase-17g11-terminal-artifact-verification-v2
actual_preflight_anchor_commit/document_blob = exact lowercase 40-hex str
attempt_id = exact lowercase 64-hex str
all identity/authorized/cap maps = exact built-in dict with frozen order
initial_target_absence = exact built-in bool True
claim/receipt tokens = exact built-in str fixed basename, no separator
```

Every nested identity value is exact lowercase 40-hex built-in str; no map,
list, scalar, int, bool, or str subclass is admitted. `within_public_cap` has
evaluator/publisher exact True and contains no sizes.

G11AV normatively re-adopts the exact pure/worker/launcher/preflight identity
key orders printed in committed G11AT; the corrections here change controls and
runtime topology, not those ordered map fields.

### Evidence-commit idempotence

After process exit, evidence preservation may retry Git operations but never the
fixed process.

If claim exists:

1. require worktree bytes/modes match the immutable observed claim and optional
   receipt; no truncate/repair/create;
2. if HEAD is exact G11BK, stage only admitted runtime files and form G11BL;
3. if HEAD is already one direct child of G11BK, verify that commit changes
   exactly the admitted G11BL path variant and its Git blobs equal current
   immutable evidence; reuse it as G11BL and do not commit again;
4. any other HEAD/path/blob/dirty state stops externally.

If claim does not exist, no G11BL is created and G11BM is the one-path direct
child of G11BK. A receipt path without a claim is never staged and is recorded
only as `attempt_evidence_mismatch`.

No eligible object or fixed metadata is reread during evidence preservation.

## Revised topology and paths

| phase | direct parent | exact changes |
| --- | --- | --- |
| G11AV boundary correction | G11AU | A G11AV doc |
| G11AW correction check | G11AV | A G11AW doc |
| G11AX correction anchor | G11AW | A G11AX doc |
| G11AY worker implementation | G11AX | A worker source, A worker test, A G11AY record |
| G11AZ worker check | G11AY | A G11AZ doc |
| G11BA worker anchor | G11AZ | A G11BA doc |
| G11BB worker freeze | G11BA | A G11BB doc, source/test unchanged |
| G11BC worker freeze check | G11BB | A G11BC doc |
| G11BD launcher implementation | G11BC | A launcher source, A launcher test, A G11BD record |
| G11BE launcher check | G11BD | A G11BE doc |
| G11BF launcher anchor | G11BE | A G11BF doc |
| G11BG launcher freeze | G11BF | A G11BG doc, source/test unchanged |
| G11BH launcher freeze check | G11BG | A G11BH doc |
| G11BI metadata preflight | G11BH | A G11BI doc |
| G11BJ preflight check | G11BI | A G11BJ doc |
| G11BK preflight anchor | G11BJ | A G11BK doc, no self identity |

Runtime branches:

```text
no claim:
  G11BM parent G11BK, A result/failure doc

claim only:
  G11BL parent G11BK, A claim
  G11BM parent G11BL, A result/failure doc

claim + receipt:
  G11BL parent G11BK, A claim + A receipt
  G11BM parent G11BL, A result/failure doc
```

Exact runtime basenames:

```text
phase-17g11bl-v4-development-frozen-test-provenance-attempt.claim
phase-17g11bl-v4-development-frozen-test-provenance-extraction-receipt.jsonl
```

Exact future research basenames:

```text
phase-17g11aw-v4-development-frozen-test-provenance-implementation-boundary-correction-independent-check.md
phase-17g11ax-v4-development-frozen-test-provenance-implementation-boundary-correction-anchor.md
phase-17g11ay-v4-development-frozen-test-provenance-git-execution-worker-implementation.md
phase-17g11az-v4-development-frozen-test-provenance-git-execution-worker-independent-check.md
phase-17g11ba-v4-development-frozen-test-provenance-git-execution-worker-implementation-anchor.md
phase-17g11bb-v4-development-frozen-test-provenance-git-execution-worker-source-test-freeze.md
phase-17g11bc-v4-development-frozen-test-provenance-git-execution-worker-freeze-independent-check.md
phase-17g11bd-v4-development-frozen-test-provenance-trusted-launcher-implementation.md
phase-17g11be-v4-development-frozen-test-provenance-trusted-launcher-independent-check.md
phase-17g11bf-v4-development-frozen-test-provenance-trusted-launcher-implementation-anchor.md
phase-17g11bg-v4-development-frozen-test-provenance-trusted-launcher-source-test-freeze.md
phase-17g11bh-v4-development-frozen-test-provenance-trusted-launcher-freeze-independent-check.md
phase-17g11bi-v4-development-frozen-test-provenance-fixed-extraction-preflight.md
phase-17g11bj-v4-development-frozen-test-provenance-fixed-extraction-preflight-independent-check.md
phase-17g11bk-v4-development-frozen-test-provenance-fixed-extraction-preflight-anchor.md
phase-17g11bm-v4-development-frozen-test-provenance-runtime-bound-result-or-failure.md
```

Exact implementation paths:

```text
qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_git_owner.py
tests/test_language_mechanics_v4_frozen_test_provenance_git_owner.py
qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_launcher.py
tests/test_language_mechanics_v4_frozen_test_provenance_launcher.py
```

## Independent tests and ablation

Required additions beyond G11AT:

- real minimal bare sandbox + object-fd positive integration for every command;
- missing HEAD/refs/objects/config, invalid modes/bytes/fsync/cleanup order;
- conservative post-crash state classification with no inferred fsync;
- bootstrap attestation key/type/count/hash mutations;
- independent exact JSON bytes for first event, terminal event, bootstrap
  attestation, launcher envelope, and stdout LF framing;
- every launcher table row, cleanup-after-worker, bootstrap pre-entry variant,
  worker internal counter state, receipt/terminal failure;
- object-store internal symlink demonstration labeled trusted/out-of-scope;
- grant root/nested subclass and literal mutations;
- G11BL first-attempt, already-committed idempotent reuse, and unexpected-HEAD
  stop.

Production constants/encoders/validators/helpers remain forbidden as expected
oracles. A-H one-group mutants remain required. No eligible fixed
metadata/content command is permitted.

G11AV normatively re-adopts the exact G11AT A-H independent-observation table,
with group E interpreted as the structurally valid sandbox Git design here.

Exact focused commands are:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_frozen_test_provenance_git_owner.py
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_frozen_test_provenance_launcher.py
```

## Access, privacy, rollback, and next gate

G11AV interval accounting:

```text
new eligible fixed metadata/content queries = 0 / 0
worktree frozen-test reads = 0
source/test reads = 0 / 0
owner/launcher execution = 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
selection/final operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test modifications = 0 / 0
```

The historical exact-size exposure remains nonzero and is not repeated/used.
No future record contains raw config, content, source, stdout/stderr, private
path/identifier, prompt, URL, secret, search evidence, or model output.

Before commit, rollback is deletion of G11AV only. Any G11AW finding requires a
new correction rather than implementation guesswork.

```text
authorized after G11AV commit = independent G11AW correction check only
G11AX anchor = unauthorized pending passing G11AW
G11AY/G11BD implementation = unauthorized
fixed metadata/content/bootstrap/claim/receipt = unauthorized
old G11 success, supplement, protocol redraft, selection/final, G12 = unauthorized
```

G11AV does not prewrite its own identity and does not authorize implementation
until a passing check and separate anchor are committed.

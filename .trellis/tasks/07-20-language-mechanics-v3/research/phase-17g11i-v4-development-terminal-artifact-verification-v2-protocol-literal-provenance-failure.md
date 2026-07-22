# Phase-17G11I V4 terminal-artifact verification V2 protocol literal-provenance failure

## Fail-closed decision

The authorized Phase-17G11I full-literal protocol cannot be drafted from committed research/protocol provenance alone.
The provenance audit found multiple required inherited literals whose field names or semantic intent are documented,
but whose exact built-in type, serialized shape, key order or validation value is not frozen by any committed research
record examined under the G11H capability boundary.

Creating the requested protocol would therefore require at least one of:

```text
guessing an existing artifact value
inferring a value from a schema name
inventing an undocumented nested shape
reading executable source or tests
reading receipt/result/failure bytes
```

All five are forbidden. No
`phase-17g11i-v4-development-terminal-artifact-verification-v2-protocol.md` candidate was created.

```text
full-literal protocol provenance = incomplete
protocol draft decision = fail closed
V2 protocol commit/check/anchor = blocked
owner implementation = unauthorized
fixed artifact access = unauthorized
```

## Goal, hypothesis, and scope

Goal:

```text
determine whether every inherited literal required by verification stages 1 through 16 can be reproduced exactly from
committed research documents without consulting source, tests or artifacts
```

Hypothesis:

```text
the protocol is authorable only if committed research fixes both semantic meaning and exact serialized contract for
every field the future verifier must compare against immutable receipt/result bytes
```

Scope was limited to committed research/protocol documents and Git document identities. No source, test, context,
receipt, result, failure target, manifest, development input, publisher/study module, spent source, selection or final
path was inspected, imported or executed.

## Committed authorization baseline

```text
G11H decision-anchor commit = 30803943446e379c1381cd5ceeb21941a63c04cc
G11H parent = 868da2ebdb6a8b22bd29721c1d4a1d2325037fb9
G11H document Git blob = 2c3cdb6375dec38257c3a9217044faca9d0be29d
G11H changed paths = exactly one added anchor research document

Phase-17G protocol commit = e3d73318a38a511ba2a842439af5ef163cdb563b
Phase-17G protocol document Git blob = fff51f876f18fe3a47244a1f26a5265151744710
```

G11H authorizes protocol drafting from committed documentation only and requires failure rather than guessing when a
required literal lacks committed provenance. It does not authorize source/test or fixed evidence access.

## Provenance method

The audit searched committed Phase-17F, Phase-17G and G11 research records for each required literal name and its exact
value/type/shape declaration. A literal was admitted only when the documents supplied enough information to build one
closed validator without source or artifact observation.

The following were not treated as proof:

- a field name without its exact nested type/value contract;
- a schema identifier ending in `v1` without an explicit `schema_version` value and built-in type;
- prose describing filesystem flags without the receipt field's exact serialized representation;
- a result root field name without the nested object's exact key set;
- a statement that aggregate sections are hashed without the exact section order and digest framing;
- a prior checker pass that records only `pass` and not the literal it used.

## Literal groups with sufficient committed provenance

The failure is bounded. Many required groups are fully documented and were not the cause of the stop.

### V2 authorization and naming

Committed G11F/G11G/G11H freeze:

```text
protocol identifier = phase-17g11-terminal-artifact-verification-v2
claim prefix = G11V2 terminal artifact verification
pure owner name = language_mechanics_v4_terminal_verification_v2
execution owner name = language_mechanics_v4_terminal_verification_v2_execution
old G11 success wording = forbidden
G12 = unauthorized
```

### Registered output roles and acquisition semantics

Committed Phase-17G and G11B-G11H records identify the three already registered output roles and require symbolic reuse
of their registered parent/basenames rather than path construction. They also freeze stable no-follow parent opening,
one failure-basename lstat, one receipt open/read, one result open/read, regular/mode-0644/single-link/positive-size
checks, entry/fd inode equality, pre/post metadata stability, exact admitted length, SHA-256 and Git-blob calculation.

### Receipt event structure

Committed Phase-17G Section 13.2 freezes:

```text
success event order = attempt_started, evaluation_completed, result_intent, result_committed
receipt root keys = schema, schema_version, sequence, event, source_commit,
                    previous_line_sha256, details, event_sha256, event_signature
```

It also freezes each event's exact detail key set, previous-line hash semantics, event hash semantics, receipt signature
domain and terminal-event rules.

### Result root, schema name, binding and domains

Committed Phase-17G Sections 4.2 and 9.1 freeze the result root key list and:

```text
result schema name = language-mechanics-v4-study-result-v1
development binding = development/fresh_typed_mechanics_probe
result signature domain = language-mechanics-v4:study:development:v1
receipt schema name = language-mechanics-v4-development-receipt-event-v1
receipt signature domain = language-mechanics-v4:development-receipt-event:v1
```

Committed correction records freeze separate evaluator-result and publisher-receipt source-label semantics.

### Expected and observed input identities

Committed G11A-G11H freeze:

```text
roles = manifest, development
expected role keys = bytes, sha256, git_blob
observed role keys = bytes, sha256, git_blob, schema, replay_signature_sha256
project(observed, bytes/sha256/git_blob) == expected
evaluation_completed.input_identities == result.input_identities as a whole observed map
replay_signature_sha256 = exact string/lowercase-64 shape and placement only
fixed-input replay-signature recomputation = forbidden
```

### Sixteen-key protocol governance map

The main Phase-17G protocol supplies the original twelve keys and identities. G1A/G1B/G2B supply the four external
source-label correction keys and values. The exact ordered map is documentable as:

```text
phase17f_protocol_commit = 4ffe4a52b48545a50b45ef1f46c9f7afe403cc1d
phase17f_protocol_git_blob = e215d893ec2bcbbceb872c997cbcf2e3a01dd569
phase17f_protocol_anchor_commit = 116eeacbf337356ea85bd632a12c90ebc1a87566
phase17f_protocol_anchor_git_blob = f2c5976b3bae70e8ca64f05a0eb8b08b2065f4ea
phase17f_correction_commit = 3fc5b119688a5091c132d3576eeca3546f7cdccb
phase17f_correction_git_blob = ae79e775ce09ae25987db0be3a36c867b362e3ad
phase17f_correction_anchor_commit = cf21ea2248e913395216329048fea317a0d0125d
phase17f_correction_anchor_git_blob = fb6b101935b4117a80bc92307e22df54a87ddd63
phase17g_protocol_commit = e3d73318a38a511ba2a842439af5ef163cdb563b
phase17g_protocol_git_blob = fff51f876f18fe3a47244a1f26a5265151744710
phase17g_protocol_anchor_commit = 940691dcf53ace3338584c4012cde829bb3f4306
phase17g_protocol_anchor_git_blob = b6dfd904c9ef0ded1d50297c79001f382e07579a
phase17g_source_label_correction_commit = 4891a2e953f95a89f084891d678ea89adf57ab2f
phase17g_source_label_correction_git_blob = 16b82b456428e06973e03da704013c43da4f5765
phase17g_source_label_correction_anchor_commit = bddba8e0b08329c458754b76b51640a74ac52d1e
phase17g_source_label_correction_anchor_git_blob = 3c31713ef68e3c2d57f322bc17703b41ec31a40d
```

### Nineteen-key fixture governance map

Committed Phase-17F4E/F5 and Phase-17G Sections 1 and 9.1 provide the ordered keys and values:

```text
fixture_evidence_commit = adbd614a90b278ce9d964eb5c8a675dd72da953f
fixture_lifecycle_audit_commit = ea739284c633dc220056892601feabc54a981edf
fixture_lifecycle_audit_git_blob = 25ee2213b8a3aa8a05d752b9722d78d7b32d87c0
fixture_implementation_commit = 82b09de1714e09f2658069889df4c052b79a8b9b
fixture_implementation_owner_git_blob = 7a71332b5a556e8c84c4659c14a88a37376d16c0
fixture_implementation_test_git_blob = ca05108b407846e258dacea583fad73c2452ef9d
fixture_implementation_anchor_commit = bf7c27a3d521172e65e5b1c39b37584040629249
fixture_owner_source_freeze_commit = 04c1ba05279816104f626438de072675e5c0d13a
fixture_owner_frozen_git_blob = 66dfbb4ecb3dec5aebd6e856ffb8593577d358a6
canonical_source_commit = 075976bdb1198147a293fe870ead6b4ee1ac2076
canonical_owner_git_blob = 2daf5935879491bddf8496c8828d6d407d91517b
index_source_commit = ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2
index_owner_git_blob = 8a0ac40aa745d628c9aa8b980a5c33f092dbd4af
index_conformance_sha256 = 250e1077d9870a2d831d685e78502da8dd1af7f742efcce3b105e5de9048117a
index_conformance_git_blob = 9f754a4b144dded086cda74367e625279500c79e
artifact_regression_implementation_commit = 7870c55e61a19807dee89c6058cb65fb71bb0a62
artifact_regression_test_git_blob = ffcc25085b1ff76cc06899d2437e36301a02b0ef
artifact_regression_check_commit = 983b00a5d26bcdb8b82cb21e534fb7aad26f7b90
artifact_regression_check_record_git_blob = a122bd42a0428a534b74c14db7522594de27967d
```

### Public orders and gate semantics

Committed Phase-17G provides exact values for:

```text
condition order = V4_00, V4_10, V4_01, V4_11, V4_X, V4_M
soft metric order = answer_first, assistant_phrase_fit, length_fit, format_fit, tone_fit,
                    bounded_style_fit, context_continuity_fit, echo_fit,
                    natural_uncertainty_fit, overall_mechanics
hard metric order = decision_fit, silence_fit, reply_act_fit, addressee_fit, fact_fit,
                    search_fit, persona_fit, privacy_fit, style_source_fit, context_reference_fit
support metric = support_retention_fit
contrast order = concise_main, style_main, interaction, safe_vs_wrong_group, safe_vs_mimic
ablation order = A0 legacy combined context, A1 typed split primary,
                 A2 non-fragment complete-case, A3 fragment-only,
                 A4 N/A-as-pass hostile sentinel, A5 wrong-group control removed,
                 A6 mimicry control removed
length-band order = fragment, one_sentence, short_explanation
```

It also supplies the A0-A6 availability envelopes/reasons, counts and scientific semantics, all 24 development gate
names in order, each gate's truth rule and the exact all-true advancement conjunction.

## Blocking gap 1: V4 `schema_version` exact value and type

Committed Phase-17G lists `schema_version` as an exact root key for:

```text
study result
receipt event
failure artifact
```

It names all three schemas with a `-v1` suffix, but no committed Phase-17F/Phase-17G research record found by the audit
states the corresponding `schema_version` field's exact built-in type and exact value.

The V2 verifier cannot safely infer:

```text
schema_version = 1
```

from the schema-name suffix. Exact int `1`, exact string `"1"`, another representation or a schema-specific value would
produce different validation behavior. Inferring the value would violate G11H's no-guess rule.

## Blocking gap 2: receipt mode/flag/initial-state serialized shapes

Committed Phase-17G freezes the detail field names:

```text
requested_mode
requested_flags
initial_target_absence
```

It also freezes semantic filesystem behavior: mode `0644`, receipt create/append/exclusive/no-follow and result/failure
exclusive/no-follow/no-replace behavior. However, the committed V4 research records do not freeze the exact serialized
receipt representation for those fields:

```text
exact built-in scalar/list/map type
exact nested key set and key order
exact string or integer values
whether mode is one value or a per-target map
whether flags are ordered strings, booleans or per-target records
the exact keys/order of initial_target_absence
```

G11A/G11E record only that a prior checker judged these values exact. They do not record the literals used. A pass label
is not sufficient provenance for a new single-owner protocol.

## Blocking gap 3: nested aggregate object schemas

Committed Phase-17G freezes the result root key list and the ten-key ablation-view envelope. It does not freeze complete
exact nested key/type/order contracts for these required aggregate sections:

```text
condition_metrics
typed_support
contrasts
bootstrap
leave_one_group_out
negative_controls
silence
schedules
```

The documents specify scientific formulas and selected fields, but not enough closed schema information to reject every
missing, extra, reordered, subclass or coherently re-signed nested mutation without consulting source or artifact
bytes. In particular, an owner cannot derive the exact aggregate estimate object's keys from the documented typed
availability envelope alone.

Stage 12 and stage 15 therefore cannot meet the G11H requirement that every aggregate key and privacy traversal branch
be owned by one exact literal tree.

## Blocking gap 4: aggregate fingerprint and section-hash contract

Committed research names result field:

```text
aggregate_symmetry_fingerprint
```

and G11A/G11B/G11D/G11H require aggregate-section SHA-256 validation. No committed research record found by the audit
freezes:

```text
the exact ordered section list included in the fingerprint/summary
the exact canonical preimage object or list shape
the exact domain/framing rule, if any
whether the root fingerprint and audit section summary are the same or distinct digests
the exact lowercase-64 comparison semantics for every section
```

Choosing a section list from the result root would be a new oracle, not provenance recovery. This is especially unsafe
because both earlier audits failed on checker-created exact-order assumptions.

## Blocking gap 5: exact `schedules` result shape

Committed Phase-17G provides exact semantic schedule values:

```text
context topology = direct_reply / reply_chain_repair / multiparty_reference = 40 / 40 / 40
length = fragment / one_sentence / short_explanation = 40 / 40 / 40
concise operation = remove_scaffold / compress_clause / reorder_answer_first = 40 / 40 / 40
style difficulty = easy / medium / hard = 40 / 40 / 40
natural uncertainty applicability = 24
families = twelve per group, each exactly once
silence = 4 cases; proactive speak = 6 cases
```

It does not freeze the exact `schedules` result object's root/nested key set, built-in container types or serialization
order. Stage 14 cannot validate the exact artifact representation from semantic counts alone.

## Non-blocking V2-only literals

G11H authorizes a future protocol to newly define V2-only control literals such as bounded V2 terminal codes and
sanitized summary keys. Those values need not pre-exist in the V1 artifact because they describe the new verifier's own
output surface.

They are not the reason for this failure. The blocking gaps above are inherited receipt/result fields that already exist
in immutable artifacts and therefore cannot be newly redefined by V2.

## Why partial protocol authoring is forbidden

A protocol containing only the proven groups would leave stages 4, 6, 12, 14, 15 and 16 dependent on later
implementation judgment. That would recreate the same ad hoc oracle topology G11F explicitly retired.

The future owner would be forced to inspect source/artifact bytes or create shadow literals after protocol commit. Either
path would violate:

```text
single normative literal owner
all-stage invented testing before fixed access
no post-observation checker changes
fail-closed provenance
```

Accordingly, no partial G11I protocol, placeholder, `TBD`, wildcard, permissive extra-key rule or artifact-derived
expected value is allowed.

## Privacy, safety, observability, and preservation

```text
receipt/result/failure-target lstat/open/read/hash = 0 / 0 / 0 / 0
manifest/development operations = 0 / 0
publisher/study/spent-source access/import/call = 0 / 0 / 0
selection/final operations = 0 / 0
source/test/code execution = 0 / 0 / 0
context/spec changes = 0 / 0
artifact mutations = 0
```

Git metadata may enumerate or stat repository paths internally, so no session-global metadata-stat-zero claim is made.
This record contains only committed document identities, protocol literals and absence findings. It contains no artifact
bytes, raw JSON, artifact-contained identities, fixture/candidate content, metric rows, chat, private identifiers,
prompts, URLs, secrets, search evidence or model output.

## Implementation changes and non-changes

Current phase change:

```text
new standalone G11I literal-provenance failure record = 1
```

Explicit non-changes:

```text
requested full-literal protocol document = not created
source/test/data/context/spec changes = 0 / 0 / 0 / 0 / 0
schema/binding/domain changes = 0 / 0 / 0
metric/statistic/bootstrap changes = 0 / 0 / 0
A0-A6 and 24-gate changes = 0 / 0
publisher/evaluator behavior changes = 0 / 0
selection/final sealing changes = 0
```

## Rollback and next gate

The exact committed rollback point remains the G11H anchor:

```text
30803943446e379c1381cd5ceeb21941a63c04cc
```

G11I protocol drafting is blocked until a new standalone provenance-gap decision is authorized and committed. That
decision must choose one of these explicit paths:

1. authorize a narrowly scoped, independently audited read of already frozen committed source documentation to extract
   only the missing serialized literals, without artifact or fixed-input access; or
2. produce older committed research evidence that already contains every missing literal; or
3. abandon the V2 verification route.

It may not infer permission to inspect source from G11H, and it may not define new values for fields already present in
the immutable V1 receipt/result.

Current status:

```text
G11I full-literal protocol = blocked
G11I failure record commit/blob = pending / pending
protocol independent check = unauthorized
protocol anchor = unauthorized
owner implementation/source/test = unauthorized
fixed artifact access = unauthorized
old G11 success = forbidden
G12 = unauthorized
```

After this failure document passes doc-only checks, stop. No staging, commit, context edit, source inspection or
artifact operation is authorized by this record.

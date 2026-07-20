# Phase-17D11 V3 context development publication-lifecycle protocol correction

## Correction decision

Phase-17D milestone audit `f4dda812e13f2f3364df7ea6d25007c3a24a1df5` found that the original context
protocol requires a durable receipt but does not freeze exact receipt/failure identities or a publication owner. No
fixed Phase-17D manifest/development read、receipt、result、failure or publication attempt has occurred。

This correction freezes the missing exact-once development publication lifecycle before any fixed read。

Current state：

```text
evaluator provenance freeze = b445b1b
evaluator freeze owner blob = 6dc6d65291ba4cdb25425ef64b0088afa7bee5a2
fixed receipt absent = true
fixed result absent = true
fixed failure absent = true
fixed development reads = 0
```

## One、new owner and fixed paths

```text
owner = qq_hermes_bridge/language_mechanics_v3_context_publication.py
test = tests/test_language_mechanics_v3_context_publication.py

receipt = tests/fixtures/language_mechanics_v3_context_development_receipt.jsonl
result = tests/fixtures/language_mechanics_v3_context_development_mechanics.json
failure = tests/fixtures/language_mechanics_v3_context_development_failure.json
artifact regression = tests/test_language_mechanics_v3_context_development_artifact.py
```

The publisher may import only standard library、canonical owner and the provenance-frozen context evaluator. It may not
import fixture authoring/publisher、runtime、search、model、QQ、network、thread、process or subprocess capability。

## Two、schemas and signature domains

```text
RECEIPT_EVENT_SCHEMA = language-mechanics-v3-context-development-receipt-event-v1
FAILURE_SCHEMA = language-mechanics-v3-context-development-failure-v1

receipt event signature domain = language-mechanics-v3:context-development-receipt-event:v1
failure signature domain = language-mechanics-v3:context-development-failure:v1
```

Result schema/domain remain owned by `language_mechanics_v3_context_study.py`。

Each receipt line is one canonical JSON object plus LF. The event object exact keys：

```text
schema
schema_version
sequence
event
source_commit
previous_line_sha256
details
event_sha256
event_signature
```

`event_sha256` is SHA-256 over the canonical unsigned event without `event_sha256` and `event_signature`。
`event_signature` is the canonical owner's domain signature over the event containing `event_sha256` but excluding
`event_signature`。`previous_line_sha256` is SHA-256 over the exact prior line bytes including LF；sequence 0 uses 64
zeroes。

## Three、fixed event state machine

Success order is exact：

```text
0 attempt_started
1 evaluation_completed
2 result_intent
3 result_committed
```

Failure order is：

```text
0 attempt_started
[optional evaluation_completed]
[optional result_intent]
N failure_committed
```

No event may appear twice. `result_committed` and `failure_committed` are mutually exclusive terminal events。After any
terminal event no append is valid。

### `attempt_started`

Must be durably appended before the publisher calls the fixed evaluator loader. Details exact fields：

```text
attempt_count = 1
execution_count = 1
target_absence = receipt/result/failure true before receipt create
requested_mode = 0644 for all targets
requested_flags = create/exclusive/no-follow/no-replace; receipt append true
evaluator identities = freeze commit/owner blob/test blob/protocol identities
input expected identities = manifest/development size/hash/blob/replay signature
zero future/external/private counts
```

Receipt creation uses `O_WRONLY|O_APPEND|O_CREAT|O_EXCL|O_NOFOLLOW`, mode `0644`, exact write loop, `fsync`, exact
read-back and parent directory `fsync`。If sequence 0 cannot become durable, no fixed input read is authorized。

### `evaluation_completed`

Appended after exactly one fixed manifest read and one fixed development read, two byte-identical in-memory evaluator
runs, result validation and result identity calculation。Details exact fields：

```text
manifest read/open/decode/evaluate counts
development read/open/decode/evaluate counts
result byte_count/SHA-256/Git blob/replay signature
development gate count/pass count/all-pass boolean
selection/final operations zero
```

No raw metric text、candidate、path or exception is included。

### `result_intent`

Appended and fsynced before result create. It repeats exact result identity, binds current receipt-prefix SHA-256,
requires failure absent and result pre-state absent。

### `result_committed`

Appended only after result target was created `O_EXCL|O_NOFOLLOW` mode `0644`, completely written、fsynced、closed、
read back、validated、single-linked and matched exact size/hash/blob/signature。It records content-safe mode/link/readback
identity and `fsync_succeeded=true`。

## Four、failure artifact

If any failure occurs after durable `attempt_started`, the publisher never deletes、truncates、renames、replaces or
retries any target。It creates one canonical signed failure target with `O_EXCL|O_NOFOLLOW` when possible, then appends
`failure_committed` if receipt append remains available。

Failure exact fields：

```text
schema / schema_version / status
source_commit
failure_stage
receipt_event_count
receipt_prefix_sha256
result_target_state = absent | partial | committed_without_receipt
failure_target_state = committed
operation_counts
zero_counts
false_claims
replay_signature_sha256
```

Fixed `failure_stage` enum：

```text
receipt_create
receipt_append
evaluation
result_intent
result_create
result_write
result_fsync
result_readback
result_validation
failure_create
failure_receipt_append
```

No exception text、path、candidate、metric content or sample identity may be emitted。

If receipt sequence 0 creation fails before authorization, no failure target is required because the fixed attempt did
not start。If sequence 0 is durable, the source/version is spent whether success or failure evidence is complete or partial。

## Five、public API and fixed CLI

Public API order：

```text
LanguageMechanicsV3ContextPublicationError
PublicationOutcome
validate_receipt_bytes
validate_failure_bytes
publish_fixed_development
main
```

Fixed CLI exact shape：

```text
python -m qq_hermes_bridge.language_mechanics_v3_context_publication \
  --execute --source-commit <40-lowercase-hex>
```

No output path、retry、force、overwrite、partition、seed、threshold、fault or callback option is allowed。Default/help/
invalid arguments perform no target or fixed input operation。Success prints one aggregate status line；failure prints
one fixed code only。

Tests may call a private temporary-directory owner with invented result bytes and a frozen fault-stage enum. The fixed
public entry cannot receive injected evaluator、path or fault behavior。

## Six、source and authorization binding

Publisher source must pin：

```text
Phase-17D context protocol/correction/anchors
evaluator corrected implementation commit/blob/test
evaluator provenance freeze commit/blob
publisher protocol correction commit/blob/anchor
publisher implementation commit/blob/test/anchor after they exist
```

Like the evaluator, publisher source embeds no self commit. The exact publisher provenance-freeze commit is supplied
externally and independently compared during preflight, then round-tripped in every receipt/result/failure object。

## Seven、hostile test matrix

Before fixed preflight, temporary/invented tests must cover：

1. exact four-event success；
2. every event schema/key/type/order/hash/signature mutation；
3. truncated、duplicate、reordered、trailing and post-terminal receipt；
4. source-label mismatch、uppercase、subclass and mutation；
5. receipt/result/failure pre-existing target；
6. parent/target symlink、hardlink、non-regular and mode mismatch；
7. short/zero write and EINTR-safe exact loops；
8. each receipt append/fsync/readback fault；
9. evaluation exception/malformed result/noncanonical result；
10. result create/write/fsync/readback/validation faults；
11. failure create and failure receipt-append faults；
12. result/failure coexistence and terminal exclusivity；
13. N/A-as-pass re-signed result rejection before publication；
14. exact once：second call observes existing receipt and performs zero evaluation；
15. fixed public CLI has no path/fault/retry surface；
16. selection/final/model/runtime/search/QQ/network/process/private counts remain zero；
17. aggregate output contains no content-bearing fields。

## Eight、commit sequence

```text
1. publication protocol correction commit
2. correction documentation anchor
3. publisher implementation + temporary tests commit
4. independent publisher check commit
5. publisher implementation documentation anchor
6. constants-only publisher provenance freeze
7. fixed preflight binding evaluator + publisher source commits and target absence
8. one fixed transaction -> success result or retained failure
9. artifact regression/evidence record
10. specs/completion audit/paper dossier
```

The current evaluator provenance freeze `b445b1b...` is not modified。Fixed development access remains unauthorized
until step 7 is committed。

## Nine、claim boundary

Publisher success proves exact-once artifact lifecycle and fixed authored development mechanics only. It does not prove
model-generated、human、runtime or production naturalness。Publisher failure proves a retained execution state, not a
mechanics gate result。Selection remains unauthorized until a committed fixed development result passes every Phase-17D
gate and completion audit。

## Authorization

This correction commit and its anchor authorize only publisher implementation and temporary/invented hostile tests。
They do not authorize fixed input access or fixed target creation。

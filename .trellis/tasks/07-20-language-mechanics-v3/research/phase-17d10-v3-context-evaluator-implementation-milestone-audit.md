# Phase-17D10 V3 context evaluator implementation milestone audit

## Milestone decision

Phase-17D has completed a major pre-fixed-read improvement：the context-length construct is protocol-frozen, the typed
evaluator and ablations are implemented, a source-label self-reference defect was found and corrected before fixed
access, and the corrected owner is provenance-frozen。

```text
context_construct_protocol_complete = true
invented_implementation_complete = true
construct_ablations_implemented = true
external_source_binding_corrected = true
provenance_freeze_complete = true
fixed_development_read_count = 0
fixed_result_exists = false
selection_authorized = false
final_authorized = false
```

This is an implementation milestone, not a development mechanics result. It does not authorize selection or any model、
human、runtime or production claim。

## Committed chronology

| Step | Commit | Outcome |
|---:|---|---|
| Phase-17D protocol | `9859ec6a668140d0c30c20435eb02eec5298d2aa` | constructs、ablations、gates and order frozen |
| protocol anchor | `cdc111427cca92fcad44d525168e65a1ae511cf8` | invented implementation authorized |
| initial implementation | `08f6daa9da8e4c8b4a2ee5c8d596f3ca780ff192` | typed evaluator + invented tests |
| initial independent check | `5409fc36368b912a3cd9bbc1f289d896093dd710` | implementation conformant, fixed read denied |
| source-label correction | `372a05cc3d829854ed698289b37799d8f43a099b` | self-reference removed by protocol |
| correction anchor | `4a39da6f13e06f2c4e84625fa4ae95a48c944dca` | narrow corrected implementation authorized |
| corrected implementation | `3404ff00dba6b1a0c20c51a5dd397ba96cdbf275` | external exact label round-trip |
| corrected check | `ff9d54e904fa2b078e9a1d3dbdf7b7b63f9da8ed` | no construct/gate drift |
| corrected implementation anchor | `dc4bb76cd0bd8ed78c1b65defeb8d904b9485895` | four-constant freeze authorized |
| provenance freeze | `b445b1b` | four prior identities embedded, external source label retained |

The initial self-referential design remains visible in history. It was not rewritten, and no fixed attempt occurred under
that source。

## Final frozen owner identities at this milestone

```text
corrected implementation owner blob = b2ee62eef76cb7950302fc70a9d3186f01dfa296
corrected implementation test blob = 1f6ed97e4b11f6f61ee460856c1c67b7f1488a99
provenance-freeze owner blob = 6dc6d65291ba4cdb25425ef64b0088afa7bee5a2
frozen base owner blob = d081d7a8e1c77f259bd1534723ec8666e0992290
frozen base test blob = 40bf833ca28d5b053cf8b34f437285f229cd4b26
```

The provenance freeze is exactly four additions / four deletions relative to the corrected implementation source and
changes only prior identity constants。

## Implemented research improvement

### Three-layer context contract

```text
hard context_reference_fit
  -> correct addressee/reply-chain/referent; non-compensable

soft context_continuity_fit
  -> answer follows the right local context without copying two prior turns
  -> occupies the single former context slot in primary overall

typed support_retention_fit
  -> support is retained only when the actual reply type promises support
  -> separate gate, not an extra overall weight
```

### Typed length applicability

The owner independently derives：

```text
fragment = answer-only compact reply
one_sentence = answer + support in one sentence
short_explanation = answer + support in two sentences
```

For L10/L11/LX/LM fragment, support retention is N/A. For L00/L01 baseline and all non-fragment speaking candidates,
support remains applicable. N/A is excluded from numerator、denominator、pass and fail counts。

### Construct ablations

Implemented aggregate views：

1. legacy combined context；
2. typed split primary；
3. non-fragment complete-case sensitivity；
4. fragment-only sensitivity；
5. hostile N/A-as-pass validation。

All sensitivity analyses preserve six-condition case atoms and group-level inference。

## Invented evidence and data

The invented suite creates 96 synthetic case records across 8 groups、24 sessions and three balanced length bands. Four
terminal cases are silence, leaving the same 92 speaking count as the fixed topology。

Observed invented contract recovery：

```text
L11 speaking = 92
L11 concise-fragment support N/A = 31
L11 applicable support = 61
L11 support failures = 0
L11 context continuity = 92 / 92
legacy combined context = 61 / 92
legacy fragment = 0 / 31
non-fragment sensitivity cases = 64
fragment sensitivity cases = 32
```

This demonstrates that the new owner can retain the old negative result while producing a logically distinct typed
primary analysis. It does not predict the fixed result bytes or gate outcome。

## Verification ledger

```text
corrected focused context suite = 11 passed
corrected context + retained Phase-17C artifact = 16 passed
frozen Phase-17C compatibility = 11 passed, 2 lifecycle deselected
provenance-aware focused = 9 passed, 2 lifecycle deselected
py_compile = passed
git diff --check = passed
Trellis = 51 / 51 valid before this milestone context append
```

No Phase-17C source/result/artifact file changed. No old v1/v2 sealed source or fixture bank was read。

## Capability and privacy ledger

```text
new fixed manifest reads = 0
new fixed development reads = 0
new fixed result writes = 0
selection/final locator/path/stat/open/read/hash/decode/evaluate = 0
fixture authoring/publisher calls = 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess = 0
real chat/private input = 0
```

Invented result output remains aggregate-only and excludes raw text、tokens、facts、markers、echoes、URLs、prompts、
paths、per-case scores and bootstrap traces。

## Newly identified next protocol requirement

The original Phase-17D protocol names the fixed result path and requires a durable receipt, but it does not freeze exact
receipt/failure paths、schemas、event order or a tracked publication owner path. Directly redirecting CLI stdout would
therefore under-specify exact-once evidence and violate the requested receipt-first discipline。

Before any fixed development read, the next standalone correction must freeze：

```text
publication owner module/test path
receipt path/schema/signature domain
failure path/schema/signature domain
attempt/event order
receipt append/fsync/read-back rules
result/failure exclusivity
source-label and expected-result identity binding
publisher hostile tests
```

Only after that protocol correction、implementation、check、anchor and source freeze may a fixed-read preflight be
committed。

## Allowed claims

- Phase-17D typed context/support evaluator and ablations are implemented on invented inputs；
- exact N/A algebra retains both the old 61/92 diagnosis and the new 92/92 continuity construct in invented evidence；
- source provenance is externally bound without self-reference；
- no fixed development or future partition was read。

## Forbidden claims

- fixed development now passes；
- `combined_safe_fit` is true on the fixed fixture；
- selection/final is authorized；
- model or human naturalness improved；
- the publisher/exact-once result lifecycle is already complete。

## Continuation authorization

The only authorized next research action is a standalone Phase-17D publication-lifecycle protocol correction. The
current provenance-frozen evaluator remains unchanged while that separate publisher capability is designed。

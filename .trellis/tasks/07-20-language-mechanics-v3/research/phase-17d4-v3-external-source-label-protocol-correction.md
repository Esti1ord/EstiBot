# Phase-17D4 V3 external source-label protocol correction

## Correction decision

Implementation-check preparation found that the original Phase-17D protocol repeated a known Git identity
self-reference pattern：it required the constants-only freeze source to embed the commit hash produced by that same
source content。

No fixed development read、receipt、result target or publication attempt has occurred. This correction is therefore
frozen before any irreversible evidence action。

The corrected rule is：

> The provenance-frozen owner embeds only prior protocol/implementation/check/anchor identities. The exact lowercase
> 40-hex source commit is supplied externally at the CLI boundary, compared to the independently selected repository
> commit before execution, and copied unchanged through the result/receipt/evidence records. The owner does not infer
> or embed its own commit hash。

## Trigger evidence

Current implementation commit：

```text
implementation commit = 08f6daa9da8e4c8b4a2ee5c8d596f3ca780ff192
owner Git blob = 07b827da6884023f5faddead0687022f002fa749
test Git blob = fe5e962cc5fa83fda181674af4e763e3f6462b7d
independent check commit = 5409fc36368b912a3cd9bbc1f289d896093dd710
```

The implemented owner still contains a zero `PHASE17D_SOURCE_COMMIT` placeholder and `_implementation_ready()` counts
five provenance values. This is harmless while locked, but cannot be completed without self-reference。

## Corrected source-binding contract

### Embedded prior identities

The later constants-only provenance freeze replaces exactly four zero constants：

```text
PHASE17D_IMPLEMENTATION_COMMIT
PHASE17D_IMPLEMENTATION_OWNER_GIT_BLOB
PHASE17D_IMPLEMENTATION_TEST_GIT_BLOB
PHASE17D_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
```

`PHASE17D_SOURCE_COMMIT` must be removed. `_implementation_ready()` checks only these four already-existing identities。

### External label

`evaluate_development_files(source_commit=...)` and CLI `--source-commit` accept an exact built-in lowercase 40-hex
label. They do not compare it to a source constant and do not read HEAD、index、environment、Git config or subprocess。

Before the one fixed transaction, the preflight driver must independently：

1. select the committed provenance-freeze source；
2. verify the owner/test/doc blobs against the committed anchor；
3. pass that exact commit as `--source-commit`；
4. verify the result round-trips the exact label；
5. publish a receipt binding the same label before result creation。

Uppercase、subclass、short/long、non-hex or implicit labels fail closed。

### Result identity

The result keeps top-level `source_commit` as externally bound provenance. `protocol_identities` contains the prior
implementation identities but no nested self-source field。Result validation requires exact lowercase 40-hex and, when
the fixed artifact regression supplies an expected source, exact equality。

## Allowed implementation correction

Only the following semantic delta is authorized：

- remove `PHASE17D_SOURCE_COMMIT`；
- change readiness from five to four prior identities；
- remove self-equality from `evaluate_development_files`；
- add external valid-label round-trip tests；
- add uppercase/subclass/malformed rejection tests；
- update static/constants tests and implementation records；
- preserve source label in result and later receipt。

The correction may not change：

- context/reference/support constructs；
- length-band applicability；
- overall weights；
- ablations、bootstrap、LOO、gates or thresholds；
- fixed input/result paths；
- filesystem/read order；
- aggregate privacy；
- selection/final denial。

## Corrected commit order

```text
1. correction protocol commit
2. correction documentation anchor
3. corrected implementation + tests commit
4. corrected independent check commit
5. corrected implementation documentation anchor
6. four-constant provenance freeze
7. external source comparison + fixed-read preflight
8. one fixed transaction
```

The original implementation commit remains historical evidence of a pre-fixed-read design defect. It must not be used
for fixed evaluation and must not be rewritten。

## Authorization

Until this correction and its documentation anchor are committed：

```text
corrected_implementation_authorized = false
provenance_freeze_authorized = false
fixed_development_read_authorized = false
selection_authorized = false
final_authorized = false
```

# Phase-17G6A V4 development publisher invented-envelope implementation failure

## Event and conclusion

The first Phase-17G6 invented-only publisher focused run failed with `13 failed, 5 passed in 0.58s`. Two root causes
accounted for all failures:

1. the test's invented `DevelopmentEvaluation` used empty mechanics bytes even though the frozen evaluator envelope
   requires the gate order, gate map, and advancement boolean to replay from `mechanics_bytes` into the signed result;
2. the publisher's receipt parser incorrectly required canonical-decoded operation-count dictionary iteration order to
   equal the source tuple, although canonical object maps are key-sorted and do not carry semantic order.

This is implementation/test-oracle failure evidence. It is not a fixed-input, evaluator mechanics, treatment, typed
support, A0-A6, statistics, 24-gate threshold, privacy, or future-access result. The run is retained separately and is not
overwritten by later corrections.

## Baseline and exact scope

```text
Phase-17G5E anchor commit = 598f62122caa4239c1caf304fe2643f68af8fab5
Phase-17G5E anchor Git blob = 27c32c6f758bf3f55e2b8797079e49df5a0fbc53
publisher source/test = uncommitted Phase-17G6 implementation
publisher implementation identities = four zero placeholders
FIXED_DEVELOPMENT_AUTHORIZED = false
fixed development access = unauthorized
```

Only the exact publisher target ran:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_development_publication.py
```

No fixture owner, spent publisher, historical regression, evaluator artifact test, broad test root, or fixed reader ran.

## Failure topology

Twelve failures shared the invented envelope defect. `study.DevelopmentEvaluation.__post_init__` correctly rejected
`mechanics_bytes={}` with `study_v4:result_schema` before any private transaction began.

The remaining hardlink-input assertion exposed the receipt parser defect. The durable `attempt_started` line was written,
but private readback validation decoded its canonical operation-count map in sorted-key order and compared iteration
order to the source tuple. This incorrectly raised `study_v4_publication:receipt` before the intended hardlink input
boundary.

The source event/root key order and explicit event sequence remain independently represented; operation-count maps are
validated by exact key set and exact values, never dictionary iteration order.

## Narrow correction

- The invented evaluator helper now places `development_gate_order`, `development_gates`, and
  `development_advancement_passed` in canonical mechanics bytes, matching the signed invented result and immutable
  envelope fields.
- `_validate_counts` now requires an exact built-in dictionary and exact operation-count key set, while all count values
  remain exact non-bool nonnegative integers. No field is added, removed, renamed, or made optional.

No API, status, event, detail, error precedence, source identity, failure stage, filesystem primitive, seed, metric, gate,
or public/private seam changed.

## Privacy, capability, and preservation

```text
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition operations = 0
spent fixture publisher imports/calls = 0 / 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
real chat/private input reads = 0
```

All filesystem effects were confined to pytest temporary directories and invented canonical bytes. The traceback
contained test symbols and invented aggregate payloads, not chat, identifiers, URLs, prompts, secrets, private paths, or
fixed fixture leaves.

## Next gate and rollback

The next gate is the same exact focused publisher target after the two narrow corrections. Any new material failure must
receive another standalone record. Rollback may remove the entire uncommitted G6 implementation and this correction, but
must retain this negative record once committed; it may not weaken evaluator envelope replay or reintroduce canonical-map
iteration as semantic order.

```text
failure record commit = pending
failure record Git blob = pending
publisher source freeze = unauthorized
fixed development execution = unauthorized
```

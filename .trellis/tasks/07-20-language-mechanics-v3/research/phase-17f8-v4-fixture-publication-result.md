# Phase-17F8 V4 fixture fixed-publication result

## Result decision

The replacement Phase-17F7B preflight executed the V4 fixture publisher exactly once and retained a successful terminal
transaction:

```text
authorized source / HEAD = 85e1896b6f7639869ee1f15eb455c1e27154b586
publisher status = fixture_publication_passed
receipt events = 11
terminal event = result_committed
failure artifact = absent
publisher retry = forbidden
```

The earlier incorrect source-label command is retained separately in Phase-17F7A. It failed before receipt and created
no target. The successful replacement command is the only transaction that reached durable receipt and rendering.

## Fixed artifact identities

| Role | Bytes | SHA-256 | Git blob | Mode | Links |
|---|---:|---|---|---:|---:|
| manifest | 10993 | `b12c407ac47d2512e2f86ee6f73a420a2ee8575e6305792b2acc1e9ad41820b0` | `1be727c00487806727c1ff198ea3e2ab4a7a033b` | 0644 | 1 |
| development | 701773 | `5eb9ed619fd5e185833c6b5630b1be14f6447997c96dac5beaae0045645791b6` | `369a36dd0f36bc66d674355e3e043aff4ad10bb4` | 0644 | 1 |
| selection | 702726 | `04031b9fef640789f8a806414f2fa06bad87f12dd65f2c89dd6c3bb9e18ec1a6` | `0c0fe7ab2129cd0511352bc7fe152d4969f0f91e` | 0644 | 1 |
| final | 703075 | `573d53354571334b157fca411371092ca99ea6836e6b2595d0149551aed1d1ac` | `f135e97ce4c22b2840d5ff4a0866ad60e4ffdfe1` | 0644 | 1 |
| receipt | 14216 | `4a58f53f8e701dfec4a0735dd474bd3c7ba5c89e62e1c62ffed962040df3b387` | `882f125b6189d313558da72cf15ee36a0db4a86b` | 0644 | 1 |
| result | 2131 | `2b5b939bba5792b457ac3bb77544fb6c7bacfe7a946e732612cd4d96c5e6c18d` | `1d8ce4c07a1e163e1abc7548e73d8ef04e843618` | 0644 | 1 |

Result signature:

```text
0f3ae170ef60f06b0115c44e88fb12aa8fcadbc0ba906da17456f29a490605a6
```

## Receipt order

```text
attempt_started
manifest_intent
manifest_published
development_intent
development_published
selection_intent
selection_published
final_intent
final_published
result_intent
result_committed
```

Every target is a regular single-link mode-0644 file. The failure path is absent. Result source equals the replacement
preflight HEAD, and the receipt/result decode canonically.

## Capability, privacy and claims

The publisher source and external authorization are now permanently spent. Never call the publisher again from tests,
diagnostics, helpers or recovery code. Any future byte mismatch is retained and requires a new version; deletion,
overwrite, regeneration and retry are forbidden.

The fixed artifacts contain invented offline V4 research fixtures. This publication proves identity, topology input and
lifecycle mechanics only. It does not prove concise/style/typed-context effects, model generation, human preference,
runtime behavior or production improvement. Development, selection and final evaluator access remain unauthorized.

No real chat, QQ identifier, prompt, URL, secret, private path or search evidence was included in this record. Only
aggregate identities and fixed protocol events are reported.

## Verification and known limitations

Performed after the transaction:

```text
canonical receipt decode = passed
canonical result decode = passed
exact 11-event order = passed
result source binding = passed
mode/link/size/SHA-256/Git-blob collection = passed
failure absence = passed
```

An artifact-only regression owner has not yet been committed. Until that separate Phase-17F8A implementation and
fixture lifecycle audit pass, development evaluator implementation remains blocked.

## Next gate

Commit these six fixed files with this result record, then implement a read-only artifact regression that uses literal
identities, cannot reach the publisher, and permanently excludes fixture authoring success paths from ordinary
allowlists. Follow with a standalone fixture lifecycle completion audit.

```text
fixed evidence commit = pending
artifact regression = pending
fixture lifecycle completion = pending
development evaluator = unauthorized
selection/final evaluator access = unauthorized
```

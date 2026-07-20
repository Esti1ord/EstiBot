# Phase-17B11 V3 Fixture Evidence Provenance Anchor

## Anchor decision

The unique fixed fixture publication evidence is committed at：

```text
82738a2c34af4f4007d0024cd5c9cf8358733436
```

This record binds the committed artifact、receipt、result、read-only regression and publication-record blobs. It does
not modify any fixed evidence bytes.

## Evidence Git blob ledger

| Object | Git blob |
|---|---|
| development fixture | `892718012dcc2ca3079842e74aeb0004f66c5769` |
| selection fixture | `d6e7f85cf54236a4ed0ec9bf40948bc71110fe9a` |
| final fixture | `f025f8b660b04382151e2c18709b09c3ba3eaa52` |
| manifest | `3200fbdc97e4ccf1ca85d43186dd2ef0f140f4b8` |
| publication receipt | `91b68d7dc342d6442eb7f1bd05a6b19e32165a36` |
| publication result | `72fb5ce7ba1747a49c8c5eeeae9fe088800f49d6` |
| artifact regression | `35bcbcb422c333b8bb7a07c44a22620064a628cd` |
| publication record pre-anchor | `984a7ee1b110434204ea18674e6237b51ea622d0` |

All identities are resolved from the prior evidence commit with：

```bash
git rev-parse \
  82738a2c34af4f4007d0024cd5c9cf8358733436:<exact-relative-path>
```

## Canonical identity cross-check

For the four fixture artifacts, Git blobs above equal the no-replace publication ledger values. Exact sizes、SHA-256
and replay signatures remain：

| Role | Bytes | SHA-256 | Signature |
|---|---:|---|---|
| development | 724479 | `6e684de1abf5c8d0a3d5d0a7dc602cf92dee54e2fb361c8b0cab0dd82fd598ab` | `594ca60f045d659a6f7a1cdaaf4b3a04d3e070647360777830d40cc06998d3ab` |
| selection | 733530 | `4125c90f094e3e99264556f5db9e99f95e1016257ba37d86e5dd6687fcaf4f23` | `c8b76591059493455ba8a6468de1ffe4e9cb4d9ab0847d9c13d5b6d05011edf4` |
| final | 720985 | `9ff849ab63269694025fb65e540defec92325c4f051fabb0bb3895f1350b57b1` | `8cf24568a15768457a69964b98df7d494fbd9b0dbb7c1c068d085060304904ae` |
| manifest | 11106 | `7add1de217763a2ad0e2837e8dea9c86d12401f1299cb686d00e1bad00f1aad4` | `b2d5e46250d46b3966d948e092144e476b9425ab7abad7cd102f61de58f00fb7` |

Receipt：

```text
bytes = 11084
SHA-256 = f7ed071bbefeb8416f9d378e9230ade69b2a2b5d650cc26335ea4cd29ee90f79
events = 11
terminal = result_committed
```

Result：

```text
bytes = 4739
SHA-256 = e979bf280288c196c4bcb8aa3f68a9b840a7ef928eb9718b2a3357b8904a4e8e
signature = c608f2042eb7351459bec0107d5cccf00d3816ca5ab85a3d36d200e7215f243d
source_commit = 8276976b8b07524b0c143e87486a65398c9c1bd2
```

Failure artifact remains absent.

## Read-only regression evidence

Committed artifact regression covers：

- regular `0644` single-link exact file states；
- sizes、SHA-256、Git blobs；
- receipt sequence/hash/signature/source/terminal event；
- result schema/domain signature/receipt prefix；
- partition/manifest signatures and topology；
- deterministic owner replay byte equality；
- manifest schedules/cross-partition isolation/privacy；
- aggregate receipt/result content suppression。

Retained results：

```text
artifact-only = 7 passed
fixture/index/artifact focused = 56 passed, 6 deselected
repository-safe = 2327 passed, 10 deselected
documentation consistency = 6 passed
```

No regression calls fixed publication.

## Evidence immutability boundary

The evidence commit makes the fixed bytes stable Git objects. The current working files must remain byte-identical to
these blobs. Future evaluator tests must not use fixture authoring/artifact regression as ordinary selection/final readers.

If any byte changes, read-only regression must fail. The remedy is not regeneration or retry; it is a new version with the
old evidence retained.

## Documentation self-anchor

The documentation-only commit containing this record and publication-record backfill is the evidence documentation
anchor. It cannot name itself in its own content. Phase-17B completion audit must resolve and record its full identity from
Git history.

## Claims boundary

This anchor proves committed authored fixture and publication evidence. It still does not prove evaluator mechanics、
selection/final effects、model naturalness、human preference or production improvement.

## Next authorization

After this documentation anchor commit：

```text
fixture_evidence_committed = true
fixture_evidence_documentation_anchored = true
backend_spec_update_authorized = true
completion_audit_authorized = false until specs pass
evaluator_authorized = false
selection_authorized = false
final_authorized = false
```

## Rollback

Committed artifacts、receipt and result must not be removed or regenerated. Documentation errors may be corrected in a
new docs commit while preserving the evidence commit and all limitations.

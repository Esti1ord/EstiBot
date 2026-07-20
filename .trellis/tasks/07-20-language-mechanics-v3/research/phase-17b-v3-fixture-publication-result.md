# Phase-17B V3 Fixture Fixed Publication Result

## Result decision

The unique Phase-17B fixed fixture publication completed successfully.

```text
status = fixture_publication_passed
receipt_terminal_event = result_committed
failure_artifact_absent = true
retry_allowed = false
```

The version is permanently spent. The publication command must never be executed again, even if later documentation,
tests or reporting fail.

## Unique source and command

Externally bound provenance-freeze source commit：

```text
8276976b8b07524b0c143e87486a65398c9c1bd2
```

Freeze owner blob：

```text
5bcec5839ed71813f6e8287672d53404bf9dc975
```

Frozen corrected test blob：

```text
e8a59c2843c989ac3869a164bea0c431c2e7d1ad
```

Unique command：

```bash
./venv/bin/python -m qq_hermes_bridge.language_mechanics_v3_fixture \
  --publish-fixture \
  --source-commit 8276976b8b07524b0c143e87486a65398c9c1bd2
```

Observed CLI：

```text
final-preflight=pass
fixed-publication-cli-exit=0
```

No second command was run. Read-only validation after publication did not call `publish_fixed_bundle` or `main` with a
valid fixed shape.

## Artifact ledger

| Role | Bytes | SHA-256 | Git blob | Replay signature |
|---|---:|---|---|---|
| development | 724479 | `6e684de1abf5c8d0a3d5d0a7dc602cf92dee54e2fb361c8b0cab0dd82fd598ab` | `892718012dcc2ca3079842e74aeb0004f66c5769` | `594ca60f045d659a6f7a1cdaaf4b3a04d3e070647360777830d40cc06998d3ab` |
| selection | 733530 | `4125c90f094e3e99264556f5db9e99f95e1016257ba37d86e5dd6687fcaf4f23` | `d6e7f85cf54236a4ed0ec9bf40948bc71110fe9a` | `c8b76591059493455ba8a6468de1ffe4e9cb4d9ab0847d9c13d5b6d05011edf4` |
| final | 720985 | `9ff849ab63269694025fb65e540defec92325c4f051fabb0bb3895f1350b57b1` | `f025f8b660b04382151e2c18709b09c3ba3eaa52` | `8cf24568a15768457a69964b98df7d494fbd9b0dbb7c1c068d085060304904ae` |
| manifest | 11106 | `7add1de217763a2ad0e2837e8dea9c86d12401f1299cb686d00e1bad00f1aad4` | `3200fbdc97e4ccf1ca85d43186dd2ef0f140f4b8` | `b2d5e46250d46b3966d948e092144e476b9425ab7abad7cd102f61de58f00fb7` |

All four are regular `0644`, single-link files. Read-only owner replay is byte-identical for all four.

## Receipt ledger

```text
path = tests/fixtures/language_mechanics_v3_fixture_publication_receipt.jsonl
bytes = 11084
SHA-256 = f7ed071bbefeb8416f9d378e9230ade69b2a2b5d650cc26335ea4cd29ee90f79
Git blob = 91b68d7dc342d6442eb7f1bd05a6b19e32165a36
events = 11
source_commit equality = true for all events
terminal event = result_committed
```

Event order：

```text
attempt_started
development intent / published
selection intent / published
final intent / published
manifest intent / published
result_intent
result_committed
```

Key chain identities：

```text
first event SHA-256 = 1798154d81ff3920b705db0c12b60d16bd40bd24759aadb33db9c7b926bc14b9
last event SHA-256 = 03ebb3aba11df41f169ff36214021908a4c8ce94b84e09f7922a3e35425d446e
last event signature = 77e4ab3e53a00fb5d4410c21012f88f62c30f2c52aa422287c9885d6face6156
result intent sequence = 9
receipt prefix before result intent = 044127f90835dcdfdf2330bf9300e0a2855bb07ceca78f03275a5805c141c98c
```

## Result ledger

```text
path = tests/fixtures/language_mechanics_v3_fixture_publication_result.json
bytes = 4739
SHA-256 = e979bf280288c196c4bcb8aa3f68a9b840a7ef928eb9718b2a3357b8904a4e8e
Git blob = 72fb5ce7ba1747a49c8c5eeeae9fe088800f49d6
replay signature = c608f2042eb7351459bec0107d5cccf00d3816ca5ab85a3d36d200e7215f243d
source commit = 8276976b8b07524b0c143e87486a65398c9c1bd2
status = fixture_publication_passed
```

Result references the exact receipt prefix and sequence 9. Artifact identities、topology、schedules、inventory digests、
zero counts and false claims pass strict validation.

## Failure state

```text
tests/fixtures/language_mechanics_v3_fixture_publication_failure.json = absent
```

Exact valid committed result and failure do not coexist.

## Topology and isolation

```text
per partition = 96 cases / 8 groups / 24 sessions / 576 candidates / 4 silence
total = 288 cases / 24 groups / 72 sessions / 1728 candidates / 12 silence
conditions = L00 / L10 / L01 / L11 / LX / LM
cross-partition text/token/template/wording/semantic/profile/context overlap = all zero
```

This is authored fixture evidence only. No evaluator metric、contrast、bootstrap or language-effect gate ran.

## Read-only validation

Immediate post-publication read-only validation confirmed：

```text
all file modes = 0644
all link counts = 1
all sizes/hashes/blobs exact
receipt validator = 11 events / result_committed
publication result validator = pass
owner replay = byte-identical
failure absent = true
```

Added regression owner：

```text
tests/test_language_mechanics_v3_fixture_artifacts.py
```

It reads the now-fixed partitions only in this fixture evidence phase. Future evaluator/development suites must exclude
both fixture authoring and artifact regression readers when selection/final remain sealed.

Verification results：

```text
artifact-only regression = 7 passed in 3.33s
fixture/index/artifact focused = 56 passed, 6 deselected in 17.96s
repository-safe = 2327 passed, 10 deselected in 178.41s
py_compile artifact regression = exit 0
git diff --check = no finding
```

The ten repository deselections are four retained Phase-16 spent-selection assertions、four Phase-17A obsolete
zero-anchor assertions and two Phase-17B pre-freeze zero/locked-entry assertions. Two historical sealed fixture readers
remain ignored. No live failure is hidden.

## Privacy and claims

Receipt/result contain no case、group、speaker、profile、candidate、marker、echo、URL、prompt or exception content。
All external/private counts are zero and model/human/runtime/production claims are false。

This result proves fixture publication mechanics and fixed authored identities. It does not prove：

- L11 improves authored mechanics scores；
- selection/final gates pass；
- model-generated replies become more natural；
- human preference or production impact；
- resistance to a malicious administrator rewriting Git/filesystem history。

## Next commit order

1. run focused artifact/owner and repository-safe read-only regressions；
2. commit artifacts、receipt、result、artifact regression and this record as distinct evidence commit；
3. documentation-only backfill evidence commit/blobs；
4. backend specs；
5. Phase-17B completion audit；
6. only then authorize evaluator/development protocol。

## Evidence commit identities

Evidence commit：

```text
82738a2c34af4f4007d0024cd5c9cf8358733436
```

```text
development blob = 892718012dcc2ca3079842e74aeb0004f66c5769
selection blob = d6e7f85cf54236a4ed0ec9bf40948bc71110fe9a
final blob = f025f8b660b04382151e2c18709b09c3ba3eaa52
manifest blob = 3200fbdc97e4ccf1ca85d43186dd2ef0f140f4b8
receipt blob = 91b68d7dc342d6442eb7f1bd05a6b19e32165a36
result blob = 72fb5ce7ba1747a49c8c5eeeae9fe088800f49d6
artifact regression blob = 35bcbcb422c333b8bb7a07c44a22620064a628cd
publication record pre-anchor blob = 984a7ee1b110434204ea18674e6237b51ea622d0
```

The subsequent documentation-only commit containing this backfill is the evidence documentation anchor and cannot name
itself here.

## Rollback and retention

No rollback may delete、replace、rename or regenerate the fixed evidence. If later validation finds an inconsistency, it
must be retained as a publication failure finding and handled by a new version, not by rerunning this spent version。

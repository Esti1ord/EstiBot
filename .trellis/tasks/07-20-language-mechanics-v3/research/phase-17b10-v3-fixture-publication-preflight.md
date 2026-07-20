# Phase-17B10 V3 Fixture Fixed Publication Preflight

## Preflight decision

Phase-17B fixture owner 已完成 corrected implementation、documentation anchor 和 four-constant provenance freeze。
双重 in-memory render、temporary publication、external source comparison 和 fixed-target absence 全部通过。

唯一 fixed publication attempt 获授权：

```text
fixed_publication_authorized = true
fixed_publication_attempted = false
```

本记录提交本身只写文档，不改 owner/test。Actual publication 必须继续使用 provenance-freeze commit：

```text
8276976b8b07524b0c143e87486a65398c9c1bd2
```

作为 exact `--source-commit`，即使当前 HEAD 因本 preflight 文档提交而前进。

## External source binding

Freeze commit：

```text
8276976b8b07524b0c143e87486a65398c9c1bd2
```

Freeze owner Git blob：

```text
5bcec5839ed71813f6e8287672d53404bf9dc975
```

Frozen corrected test Git blob：

```text
e8a59c2843c989ac3869a164bea0c431c2e7d1ad
```

Checks：

```text
git rev-parse HEAD = freeze commit at preflight start
current owner bytes == git show freeze:owner
current test bytes == git show freeze:test
test blob == corrected implementation test blob
corrected implementation -> freeze owner diff = exact four constant replacements
PHASE17B_SOURCE_FREEZE_COMMIT symbol = absent
```

工作树中存在用户其他任务的未提交文件，但它们不属于 authorized owner/test/fixed-target scope，未被读取、
暂存或修改。Source binding 使用 exact per-file comparison，不把 repo-wide cleanliness 伪报为 true。

## Double render identities

两次独立 `render_bundle(upstream=verified_phase17a_capability)` byte-identical：

```text
render_equal = true
render_count = 2
```

| Role | Bytes | SHA-256 | Git blob | Replay signature |
|---|---:|---|---|---|
| development | 724479 | `6e684de1abf5c8d0a3d5d0a7dc602cf92dee54e2fb361c8b0cab0dd82fd598ab` | `892718012dcc2ca3079842e74aeb0004f66c5769` | `594ca60f045d659a6f7a1cdaaf4b3a04d3e070647360777830d40cc06998d3ab` |
| selection | 733530 | `4125c90f094e3e99264556f5db9e99f95e1016257ba37d86e5dd6687fcaf4f23` | `d6e7f85cf54236a4ed0ec9bf40948bc71110fe9a` | `c8b76591059493455ba8a6468de1ffe4e9cb4d9ab0847d9c13d5b6d05011edf4` |
| final | 720985 | `9ff849ab63269694025fb65e540defec92325c4f051fabb0bb3895f1350b57b1` | `f025f8b660b04382151e2c18709b09c3ba3eaa52` | `8cf24568a15768457a69964b98df7d494fbd9b0dbb7c1c068d085060304904ae` |
| manifest | 11106 | `7add1de217763a2ad0e2837e8dea9c86d12401f1299cb686d00e1bad00f1aad4` | `3200fbdc97e4ccf1ca85d43186dd2ef0f140f4b8` | `b2d5e46250d46b3966d948e092144e476b9425ab7abad7cd102f61de58f00fb7` |

这些 exact identities 是即将发布的 expected bytes。Receipt sequence 0 必须重算并记录相同值；任何不一致
使 unique attempt 保留 failure/partial outcome，不能重试。

## Temporary publication rehearsal

使用 invented temporary directory、113-byte write chunks 和 actual freeze source label：

```text
status = fixture_publication_passed
result bytes = 4739
result SHA-256 = 2d3dbcf3cb2d3a55640e74371a76714bdc6d044784fc5e4b5794bbc1642b00d3
receipt bytes = 11084
receipt events = 11
terminal event = result_committed
failure absent = true
```

该 rehearsal 不创建 fixed path，不消费 fixed exact-once attempt。

## Provenance-aware verification

```text
live Phase-17B focused = 31 passed, 2 deselected
Phase-17A + Phase-17B = 49 passed, 6 deselected
repository-safe = 2320 passed, 10 deselected
documentation consistency = 6 passed
py_compile owner/test = exit 0
Trellis context = valid
historical source diff = exact four replacements
frozen test compare = byte-identical
```

两个 Phase-17B deselections 精确对应 pre-freeze zero-anchor 与 anchor-locked fixed CLI tests。它们没有被修改，
也没有运行 valid fixed entry。

## Fixed target absence

下列七个 targets 均通过 exact file + symlink absence：

```text
tests/fixtures/language_mechanics_v3_manifest.json
tests/fixtures/language_mechanics_v3_development.json
tests/fixtures/language_mechanics_v3_selection.json
tests/fixtures/language_mechanics_v3_final.json
tests/fixtures/language_mechanics_v3_fixture_publication_receipt.jsonl
tests/fixtures/language_mechanics_v3_fixture_publication_result.json
tests/fixtures/language_mechanics_v3_fixture_publication_failure.json
```

## Unique command

Preflight 文档提交和 owner/test exact comparison再次通过后，唯一允许命令：

```bash
./venv/bin/python -m qq_hermes_bridge.language_mechanics_v3_fixture \
  --publish-fixture \
  --source-commit 8276976b8b07524b0c143e87486a65398c9c1bd2
```

不得增加 output path、retry、resume、overwrite、seed、partition 或 bypass 参数。

## Success/failure interpretation

- CLI exit `0` 不是单独成功证据；必须同时验证 fixed receipt 以 `result_committed` 终止、result canonical、
  四 artifacts exact read-back、failure absent；
- CLI exit `2` 或 process error 不自动等于失败；检查 receipt 最后 durable event、result commit marker 和 fixed
  targets；
- receipt 一旦创建，该 version 永久 spent；不得删除、覆盖、rename-away 或重试；
- result bytes 存在但无 durable `result_committed` 只能是 partial result。

## Privacy and claims

Preflight 没有真实聊天、QQ、prompt、URL、搜索、model、runtime、real Git index 或 old/future fixture reads。
Selection/final authored bytes在内存中由 owner 构建，但尚未作为 future evaluator inputs 打开；本阶段只验证
fixture authoring/publication mechanics。

Publication pass 仍不证明 language effect、model naturalness、human preference 或 production improvement。

## Authorization after this record commit

```text
fixed_publication_authorized = true
fixed_publication_attempt_count = 0
evaluator_authorized = false
selection_authorized = false
final_authorized = false
```

## Rollback

Receipt 创建前可以取消 publication authorization，但必须保留 provenance freeze 和本 preflight 记录。Receipt
创建后不再允许 rollback 到未尝试状态。

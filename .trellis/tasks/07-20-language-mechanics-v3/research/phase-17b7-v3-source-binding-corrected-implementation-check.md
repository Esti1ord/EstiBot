# Phase-17B7 V3 Source Binding 修正实施检查

## Check decision

Phase-17B5 source-binding correction 已按冻结范围实现，没有改变 fixture construct、authored banks、六条件、
context、schedules、canonical partition/manifest 或 publication chronology。Corrected implementation 可以形成
distinct commit；fixed publication 仍未授权。

```text
corrected_implementation_commit_authorized = true
corrected_documentation_anchor_authorized = false
constants_only_provenance_freeze_authorized = false
fixed_publication_authorized = false
```

## Exact source diff audit

相对原 implementation commit
`119b4adbfa2f0d1b60c217c51318edebc59b55d8`，owner diff 只有：

1. 新增四个 Phase-17B5 correction prior identities；
2. 删除 `PHASE17B_SOURCE_FREEZE_COMMIT` zero self-reference；
3. readiness gate 从五项改为四项；
4. publication result nested protocol identities 删除 source-freeze key；
5. public fixed entry 删除 source label 与硬编码 self commit 的 equality check。

没有 authored string、style card、context、target、candidate、fingerprint、schedule、partition schema、manifest
contract、receipt event、filesystem write 或 failure state change。

Test diff 只有：

1. pin correction/anchor constants；
2. 断言 self-reference constant 不存在；
3. 新增 external source label round-trip 与 exact invalid admission test。

## Independent source-label checks

Valid invented label：

```text
2222222222222222222222222222222222222222
```

被 exact 写入：

- publication result 顶层 `source_commit`；
- receipt 全部 11 events 的 root `source_commit`；
- independent receipt oracle 的 source-equality check。

Result `protocol_identities` exact 八项且不包含 nested source-freeze key。

Invalid admissions：

| Input | Expected | Result |
|---|---|---|
| uppercase 40-hex | `fixture_v3:source_commit` before target probe | PASS |
| 39-char lowercase | same | PASS |
| `str` subclass | same | PASS |
| exact int | same | PASS |

每个 invalid output directory 保持 exact empty。

## Dry-run construct identity

Current corrected owner 产生：

| Role | Bytes | SHA-256 |
|---|---:|---|
| development | 724479 | `6e684de1abf5c8d0a3d5d0a7dc602cf92dee54e2fb361c8b0cab0dd82fd598ab` |
| selection | 733530 | `4125c90f094e3e99264556f5db9e99f95e1016257ba37d86e5dd6687fcaf4f23` |
| final | 720985 | `9ff849ab63269694025fb65e540defec92325c4f051fabb0bb3895f1350b57b1` |
| manifest | 11106 | `7add1de217763a2ad0e2837e8dea9c86d12401f1299cb686d00e1bad00f1aad4` |

这些 values 与 source-label 无关；result/receipt identities因 source label 被持久化而变化。它们仍是 pre-freeze
dry run，不是 fixed evidence。

## Verification ledger

### Corrected focused

```text
33 passed in 13.58s
```

### Phase-17A + corrected Phase-17B focused

```text
51 passed, 4 deselected in 15.44s
```

四个 deselections 是已冻结的 Phase-17A obsolete zero-anchor assertions。

### Repository-safe

```text
2322 passed, 8 deselected in 175.88s
```

相对 Phase-17A completion baseline 新增 33 个 focused pass；既有 live tests 全部通过。

### Other checks

```text
py_compile owner/test = exit 0
documentation consistency = 6 passed in 0.03s
Trellis context = implement 20 / check 20 valid
git diff --check = no finding
fixed publication paths = all absent
```

## Privacy and zero-capability audit

Correction 没有增加 Git/HEAD/index/process/network/model/search/runtime/QQ capability。External source comparison
仍是 publication 前的 checker procedure，不在 owner 中执行。

Receipt/result/failure 不新增 path、exception、candidate、group、speaker、marker 或 source-file content。

## Retained limitations

1. External checker 能证明项目流程中的 source binding，但不能抵抗恶意管理员伪造 Git history；
2. corrected implementation 尚未 commit/anchor；
3. constants-only provenance freeze 尚未形成；
4. fixed receipt/publication 未发生；
5. evaluator、selection/final、模型、真人和生产 evidence 均不存在。

## Next authorization

允许形成 corrected implementation commit，提交范围仅限：

```text
qq_hermes_bridge/language_mechanics_v3_fixture.py
tests/test_language_mechanics_v3_fixture.py
phase-17b6-v3-source-binding-corrected-implementation.md
phase-17b7-v3-source-binding-corrected-implementation-check.md
相关 task context / paper ledger
```

Commit 后必须 documentation-only 回填 corrected owner/test/records blobs；之后才允许四常量 provenance freeze。

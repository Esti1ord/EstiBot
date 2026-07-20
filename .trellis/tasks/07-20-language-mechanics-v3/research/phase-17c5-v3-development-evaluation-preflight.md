# Phase-17C5 V3 fixed development evaluation preflight

## Preflight decision

Phase-17C evaluator source freeze已提交：

```text
source freeze commit = bb6c47c63535bdc915f1f94cfd36d76e0dc8f0aa
freeze owner Git blob = b9100409ba67412c9a317122133112e34820f5e6
frozen test Git blob = 77017a7369903d68d83e4446d7c94f7a53781407
freeze record Git blob = da105c907808e27c2a3505b0fb17c073b9db67d4
```

Preflight 所有不读取 fixed content 的 gate 通过。本文提交后只授权一次固定 manifest/development 文件读取
事务：两个文件各读取一次，之后全部 metric、bootstrap、replay、validation 和 publication 复用同一组
in-memory bytes。

```text
fixed_development_evaluation_authorized = true after this preflight commit
fixed_development_result_publication_authorized = true in the same transaction
selection_authorized = false
final_authorized = false
```

Development 不是 exact-once holdout；若事务在读取后失败，必须记录全部尝试和保留任何已出现 target，
不得静默清理后假装首次成功。Recovery只能使用相同 source、相同 fixed inputs和相同 protocol，不得更改
metric、gate、fixture或seed。

## 一、Source/test byte comparison

External comparison against freeze commit：

```text
owner_byte_compare = pass
test_byte_compare = pass
```

从 implementation commit到 freeze source的 diff仍为：

```text
4 additions / 4 deletions
```

四个变更只写入 prior implementation identities。Test blob与 implementation commit完全一致。

## 二、Fixed input metadata-only checks

本 preflight 只调用 `stat/lstat`，未打开或hash fixed file content：

```text
manifest type = regular file
manifest mode = 0644
manifest links = 1
manifest size = 11106

development type = regular file
development mode = 0644
development links = 1
development size = 724479

development result target absent = true
tests parent = directory, non-symlink
tests/fixtures parent = directory, non-symlink
```

Expected content identities继续来自 committed Phase-17B evidence，不在 preflight 重读：

```text
manifest SHA-256 = 7add1de217763a2ad0e2837e8dea9c86d12401f1299cb686d00e1bad00f1aad4
manifest Git blob = 3200fbdc97e4ccf1ca85d43186dd2ef0f140f4b8
development SHA-256 = 6e684de1abf5c8d0a3d5d0a7dc602cf92dee54e2fb361c8b0cab0dd82fd598ab
development Git blob = 892718012dcc2ca3079842e74aeb0004f66c5769
```

## 三、Invented external source-label rehearsal

使用 test-authored 96-case payload与 actual freeze label，但不读取 fixed files：

```text
invented_render_equal = true
invented_result_bytes = 38402
invented_result_SHA-256 = cd5fc9332c576758417292f3184cd15a56d89da69020519b277503cd471bcf54
invented_result_Git_blob = 5844eaa599e0635808a04064948fd3ef1692c3b1
invented_result_signature = 7af721ab4a7fd5d3da09cc437d249707babbe9621d05fba84741dc9618b3537c
invented_source_roundtrip = true
invented_gate_true = 13 / 14
```

唯一 false gate仍是 invented `fixture_identity`，证明 public pure path不能伪造 fixed capability。

## 四、Freeze-aware verification

```text
focused evaluator = 10 passed, 2 deselected in 24.18s
repository-safe = 2299 passed, 10 deselected in 187.00s
py_compile = exit 0
documentation consistency = 6 passed
Trellis validation = implement 31 / check 31 valid
diff whitespace = no finding
fixed development result = absent
```

两个 Phase-17C deselections只对应 pre-freeze zero-anchor/locked-valid-CLI lifecycle assertions。Focused test
blob未修改，valid development entry尚未执行。

## 五、唯一授权事务

Preflight commit形成后，执行一个外部、可审计的 Python transaction：

1. exact source label = `bb6c47c63535bdc915f1f94cfd36d76e0dc8f0aa`；
2. 再次 lexical/lstat确认 result target absent；
3. 调用 `evaluate_development_files(source_commit=...)` 一次；
4. loader使用 fixed constants，对 manifest/development各 no-follow read一次；
5. fixed-byte wrapper检查 size/SHA-256/Git blob/signature和 manifest partition record；
6. evaluator内部对同一 in-memory payload运行两次 core replay；
7. `render_result_bytes` 调用两次，要求 byte-identical；
8. `validate_result_bytes` exact通过；
9. 使用 `O_CREAT|O_EXCL|O_NOFOLLOW`、mode `0644`写满 result；
10. fsync、close、lstat regular/single-link/mode、no-follow read-back和 exact byte comparison；
11. 输出 content-safe size/hash/blob/signature、gate count、contrasts/rates和attempt status；
12. 建立 standalone result或failure record并提交 artifact regression。

Fixed result path：

```text
tests/fixtures/language_mechanics_v3_development_mechanics.json
```

不得使用 shell redirect、覆盖、rename-existing或普通 open-write。Publisher不接受 caller path，不读取
selection/final，也不调用 fixture authoring/artifact regression。

## 六、Failure retention

- Pre-read/source/target-state failure：不读取 inputs、不创建 result，记录固定 stage；
- 读取或 evaluation failure：记录 source、attempt number、固定 low-cardinality stage和零 future counts，不保存
  exception text或case metrics；
- target create后 short write/fsync/read-back失败：保留 partial target，不删除、不覆盖；
- exact result成功后外围 reporting failure：result仍有效，记录 reporting-only failure，不重发；
- 若首次 attempt失败，development允许相同 source/input deterministic recovery，但每次 attempt必须单独记录；
- selection/final仍不因此获得任何读取或重试权限。

## 七、Claims boundary

Preflight通过只证明 fixed evaluation entry准备就绪，不证明 development score方向。只有 transaction完成、
result exact验证、artifact提交和completion audit后，才可描述 authored development mechanics。

即使 development gates全部通过，也不能声称模型、真人、真实群、runtime或production效果。

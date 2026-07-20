# Phase-17C4 V3 development evaluator provenance freeze

## Freeze decision

本阶段只把四个已经存在的 implementation identities 写回 evaluator owner：

```text
implementation commit = 301678e60896d8bc0711538d0e3d49682d5b0824
implementation owner Git blob = ab5d7b87a03e52f3281c4747a1e5a3f2c84cd925
frozen focused-test Git blob = 77017a7369903d68d83e4446d7c94f7a53781407
implementation documentation anchor = 39944989f78a7e26c0ae9ed504b7de6992d1f539
```

Source 不硬编码产生自身的 commit。实际 source-freeze commit 将由本提交形成后作为外部 exact lowercase
40-hex label，在 preflight 中通过 `git show <freeze>:<path>` byte comparison、CLI `source_commit` 和后续
development result绑定。

## Scope

从 implementation commit `301678e...` 中的 owner blob 到当前 source，语义变更必须精确为四个 zero
constant replacements：

```text
4 additions / 4 deletions
```

以下内容不得变化：

- protocol/correction identities；
- public API、error/gate/condition/metric/contrast order；
- candidate metrics、hard floors、context/profile/LX/LM checks；
- Fraction/Decimal、bootstrap、percentile、LOO；
- canonical result schema/signature/privacy；
- fixed manifest/development path、loader semantics 或 CLI；
- selection/final denial；
- focused test bytes。

## Freeze-time access boundary

在本提交形成前后：

```text
fixed development reads = 0
fixed development result = absent
selection/final operations = 0
```

四个 constants 非零后 `_implementation_ready()` 会返回 true，因此以下两个 implementation-phase tests 成为
obsolete lifecycle assertions：

```text
test_protocol_constants_public_api_and_locked_filesystem_entry
test_cli_invalid_and_locked_valid_shape_do_not_reach_fixed_files
```

第一个要求 anchors 为 zero；第二个会在 valid CLI shape 下断言 fixed filesystem仍不可达。Freeze 后不得
运行它们再解释失败，也不得修改 frozen test blob隐藏生命周期转换。Provenance-aware focused checks必须
精确 deselect这两项，并新增外部 source/test byte comparison与 preflight record。

在独立 preflight 提交前，虽然 source entry mechanically ready，研究授权仍为：

```text
fixed_development_read_authorized = false
fixed_development_result_publication_authorized = false
selection_authorized = false
final_authorized = false
```

不得运行：

```text
python -m qq_hermes_bridge.language_mechanics_v3_study \
  --development --source-commit <valid-40-hex>
```

## Permitted verification

Freeze commit 前后允许：

- `git diff` 证明 source only四常量；
- `git rev-parse <implementation>:<owner/test>` 证明 prior identities；
- `py_compile`；
- focused suite exact deselect上述两项；
- static AST 与 invented pure evaluator tests；
- repository-safe suite继续忽略 sealed-family readers并新增两项 exact deselect；
- documentation、Trellis 和 whitespace checks；
- fixed development result absence。

这些检查不得调用 valid CLI或 fixed loader。

## Freeze verification

Current source comparison：

```text
implementation owner blob = ab5d7b87a03e52f3281c4747a1e5a3f2c84cd925
working freeze owner blob = b9100409ba67412c9a317122133112e34820f5e6
source diff = 4 additions / 4 deletions
test diff = zero
```

Provenance-aware focused command 精确 deselect 上述两项 obsolete lifecycle assertions：

```text
10 passed, 2 deselected in 24.18s
```

```text
py_compile = exit 0
documentation consistency = 6 passed in 0.03s
Trellis validation = implement 31 / check 31 valid
git diff --check = no finding
fixed development result = absent
```

Provenance-aware repository-safe suite继续忽略四个 sealed-family readers，deselect四个 Phase-16、四个
Phase-17A 和上述两个 Phase-17C obsolete lifecycle assertions：

```text
2299 passed, 10 deselected in 187.00s
```

这些结果仍只使用 invented payload；未触发 fixed manifest/development read。

## Next gate

本 freeze commit 形成后，下一 standalone preflight 必须：

1. 记录完整 freeze commit 与 owner blob；
2. 证明 freeze source 与当前 authorized source byte equal；
3. 证明 test blob仍为 `77017a...`；
4. 复核 fixed result absent、manifest/development mode/link/size与expected identities；
5. 运行 temporary/invented source-label round-trip，不读取 fixed development；
6. 明确唯一第一次 fixed manifest/development read命令和失败保留规则；
7. 只有 preflight 独立提交后才授权 fixed development evaluation。

本记录不授权 selection/final或任何模型、真人、runtime、生产 claim。

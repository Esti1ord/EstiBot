# Phase-15E Untouched Final 唯一失败结果记录

## 文档定位

本文独立记录 Phase-15E 唯一一次 untouched authored final 尝试的失败证据、可复核根因与禁止重试
边界。它不是 final mechanics 结果报告：执行在 `final_load` 阶段停止，没有产生 aggregate result，
也没有计算 12 项 final gates、condition metrics、contrasts 或 bootstrap intervals。

本文只记录 receipt/failure 的聚合字段、固定 hash/signature、源码可达性和纯内存 canonicalization
复现。它不包含 final fixture 内容、case、candidate、聊天、prompt、URL、私有标识或密钥。

## 阶段目标、假设与实际范围

原目标是在 selection 通过后，以 receipt-first 一次性 owner 打开冻结 final，验证 Phase-15C mechanics
是否在 untouched authored partition 上保持。实际执行范围到达：

1. source 与 selection evidence preflight；
2. durable receipt 发布；
3. 唯一 final path/parent/blob/open/fstat/read/hash/decode 流程；
4. JSON decode 后的 canonical byte comparison；
5. content-free `final_load` failure retention。

执行没有到达 fixture schema validation、candidate scoring、condition aggregation、contrast、bootstrap、
gate composition 或 result publication。因此不能把本次状态写成“12 gates failed”或“final mechanics
failed”；准确状态是“final execution failed before gate evaluation”。

## 冻结提交链

| 阶段 | Commit |
|---|---|
| Phase-15A protocol | `b9181e980b9888c8bf01020e6d955c373de74ccd` |
| Phase-15B fixture freeze | `1fc6afec8593168476a8666dac2c3f9af2b93b46` |
| Phase-15C evaluator | `cec7f9677e05f295e94f69c32f98df9d4b5eb213` |
| Phase-15C reviewed anchor | `24d315334059273543442d9fb13a63487761a1da` |
| Phase-15D protocol | `44cc1b5bbfe2e85bfea1889c3a77ab93ce1b0916` |
| Phase-15D wrapper | `529a37bbd1305102f690ddba3776313ffd211036` |
| Phase-15D selection source | `fc5b281367b17dcab64066655b62abdc537840be` |
| Phase-15D retained evidence | `b364106b5cf17cdae77fc106276c7aeb3185f0c3` |
| Phase-15D evidence anchor | `518f611588278eac1c669c9c59fe214272b5fbc9` |
| Phase-15E protocol | `beb71cf8b88b8f364e220ab28a6aef9295f799eb` |
| Phase-15E locked implementation | `2ce2589ebaf5a38939851b46eb7ba7c412f448b8` |
| Phase-15E implementation anchor | `368dcae893a3a01c1bfc90e5ddeb15cf1f3e2dce` |
| Unique final source | `deeea78ce59aca47a3ff1c793bdb279b002a0d35` |

唯一 final source 已经消费。Receipt 将 attempt 固定为 1；不得再次执行、删除 receipt 后执行或用相同
final identity 建立另一个入口。

## Retained Receipt

路径：`tests/fixtures/language_realization_factorial_final_execution_receipt.json`

- SHA-256：`b8665a06add4220cceb3ca88e05521c95755ff7f7ed3f65bda0e6168a907787d`；
- size：2384 bytes；
- mode：`0600`；
- link count：1；
- schema：`language-realization-factorial-final-execution-receipt-v1`；
- status：`exact_final_owner_entry_reserved`；
- source：`deeea78ce59aca47a3ff1c793bdb279b002a0d35`；
- attempt count：1；
- final open authorized：true；
- replay signature：`53063a769c02d8123c2780d1f3e5208a424c03d296030611de022e6f5970afd6`。

Receipt 发布时全部 final operation counts 为 0，全部 external/runtime/model/search/QQ/network/thread/
process/subprocess 和 private input counts 为 0。

## Retained Failure

路径：`tests/fixtures/language_realization_factorial_final_failure.json`

- SHA-256：`5d64c25601d3573b6721a5f7eb26230073f02adacea1a73b8ca08330202e5674`；
- size：2137 bytes；
- mode：`0600`；
- link count：1；
- schema：`language-realization-factorial-final-failure-v1`；
- status：`final_execution_failed`；
- failure stage：`final_load`；
- source：`deeea78ce59aca47a3ff1c793bdb279b002a0d35`；
- attempt count：1；
- replay signature：`b6b1397b78c88b04383edf2c1d5af0130ab4854f7a664f9a2deaa357771d3c83`。

Result artifact 不存在。

### Final operation counts

以下 authorized counts 均精确为 1：

- partition access；
- target path construction；
- parent path construction；
- parent directory open；
- HEAD final blob lookup；
- target open；
- fstat；
- bounded read；
- SHA-256；
- Git blob identity；
- UTF-8 decode；
- JSON decode。

以下 target probe/bypass counts 均为 0：

- target stat、lstat、exists、resolve；
- alternate owner；
- fixture regression；
- helper access；
- test access；
- retry access；
- generic bypass。

所有 external/runtime/model/search/QQ/network/thread/process/subprocess calls 为 0；real chat、private input、
human preference 与 runtime integration 仍为 false/0。

## 根因：Canonical Serialization Encoding Mismatch

### 两个冻结 owner 的不同合同

Phase-15B fixture owner 的 canonical bytes：

```python
json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
```

其输出为 UTF-8，中文保留为原字符。

Phase-15E final owner 的 aggregate canonical helper：

```python
json.dumps(payload, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)
```

其输出为 ASCII，中文转为 `\uXXXX` escape。

Final loader 在成功完成 expected size/hash/blob、UTF-8 和 JSON decode 后，使用 final owner 的
`_canonical_bytes(payload)` 与已读 fixture bytes 做精确比较。对包含中文的 fixture，两者语义对象相同，
但 canonical bytes 必然不同，于是进入固定 `final_canonical` failure。

### 纯内存复现

只使用虚构对象即可复现：

- `{"message": "群聊自然表达"}`：fixture canonical 与 final-owner canonical 不相等；
- 两者 JSON decode 后对象完全相等；
- `{"message": "group chat"}`：两种 canonical bytes 相等。

只读 regression 同时检查 loader 源码顺序：`final_json_decode_count=1` 之后执行 canonical byte comparison，
不等时抛出 `final_canonical`。该证明不读取、hash 或 decode real final fixture。

### 为什么可以将根因定为 `final_canonical`

Failure evidence 显示 read、expected SHA-256、Git blob identity、UTF-8 decode 和 JSON decode 的授权计数
都已到 1，stage 仍是 `final_load`；result、schema evaluation 和 gates 均未出现。结合上述冻结源码唯一
后继分支与纯内存复现，根因定位为 canonical encoding mismatch，而不是 fixture hash、schema、metric
或 gate 失败。

## 研究解释

### 可以主张

- Phase-15D selection 在 authored synthetic benchmark 上通过 12/12 mechanics gates；
- Phase-15E 的 receipt-first、single-attempt、failure-retention 与 zero-bypass 过程合同正常工作；
- 唯一 final 执行在 canonical compatibility 边界失败，且负结果被完整保留；
- 研究流程阻止了修复后重跑旧 final，从而保留 untouched-final 证据纪律。

### 不可以主张

- 不能说 final 的 12 gates 失败；它们没有计算；
- 不能报告 final condition scores、contrasts、intervals 或 hard failures；它们不存在；
- 不能说 final mechanics 通过或不通过；唯一结果是 execution failure；
- 不能删除/替换 evidence 后把旧 final 当作 untouched 重新打开；
- 不能从 selection pass 推导真人偏好、模型生成、跨群泛化或 runtime 改善。

## 测试与只读回归

新增：`tests/test_language_realization_factorial_final_failure_result.py`。

它只读取 receipt/failure，并固定：

- exact bytes/hash/signature/schema/source/attempt；
- 2384/2137 byte sizes、`0600`、single-link；
- result absence；
- receipt pre-open zero counts；
- failure authorized-one、target/bypass-zero counts；
- source与全部 commit/hash anchors；
- root-cause in-memory reproduction；
- failure 不是 12-gate result；
- retained receipt 在 result/failure/final probe 前阻断第二次 attempt。

Final runner、authorized real loader 和 writer 在该 regression 中都是 failure probes。

验证结果：

- failure-result regression：6 项；
- failure-result + post-execution final tests：49 项通过；
- failure/final/selection/study/runtime/documentation 联合回归：122 项通过；
- 全仓允许范围回归：2180 项通过，显式排除
  `tests/test_language_realization_factorial_fixture.py`；
- py_compile、允许范围 JSON、Trellis validation 与 `git diff --check` 通过；
- receipt/failure SHA-256、mode、size、link identity 保持不变；
- 没有调用 final runner 或 CLI `--execute`，也没有读取 real final fixture。

## 隐私、安全、可观测与回滚

- Artifact 仅含固定 aggregates、commits、hashes、booleans、counts 和 signatures；
- Failure 不含原始异常、final content、case、path 或解析片段；
- 不读取 `.env`、日志、数据库、groups、真实聊天或用户记忆；
- 失败后不得回滚删除 receipt/failure；
- 代码可以修复，但旧 final identity 的 observed failure 必须永久保留；
- Phase-15 v1 final advancement 已失败。

## 后续门禁

若要继续 authored-final 研究，必须建立全新版本：

1. 新 protocol；
2. 新 fixture schema/version；
3. 新 final bytes/hash/blob identity；
4. 在新 fixture freeze 前统一 canonicalization contract；
5. 新 selection 与新 final 访问链；
6. 不得复制、重命名或重新打开 Phase-15 v1 final 伪装成新 untouched evidence。

本结果是可信的 retained negative execution evidence，不是可修复后重跑的临时 CI failure。

Phase-15E failure evidence commit：
`37b201a5951ba21b8c62a3e9423c3387dbae1635`。

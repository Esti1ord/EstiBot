# Phase-15E Locked Untouched-Final Owner 实现记录

## 阶段目标、假设与范围

本阶段实现 Phase-15E 唯一 untouched authored final 的锁定 owner、测试与审计边界，但不解锁、
不执行真实 final，也不创建固定 final result、receipt 或 failure artifact。

实现目标是证明：在 selection 已通过且证据已提交的前提下，可以建立一个 receipt-first、一次性、
source-bound 的 final owner；它只复用冻结的 Phase-15C 评分与聚类统计 helper，不复制或修改 scorer、
metric、contrast、bootstrap 或 threshold，并能在未来唯一 blind open 后保留 pass、gate fail 或异常。

本阶段的验证数据仅包括：

- 已提交的 aggregate selection result；
- development authored payload 的测试副本；
- 测试目录中的临时 invented canonical JSON；
- monkeypatch/stub 产生的固定 source、summary、operation-count 和失败状态。

本阶段明确没有对 repository real final fixture 执行 `Path` 构造、stat、lstat、exists、resolve、open、
fstat、read、SHA-256、Git-blob identity、UTF-8 decode 或 JSON decode。

## 冻结基线与锚点

| 证据 | 固定值 |
|---|---|
| Phase-15B fixture freeze | `1fc6afec8593168476a8666dac2c3f9af2b93b46` |
| Phase-15C evaluator implementation | `cec7f9677e05f295e94f69c32f98df9d4b5eb213` |
| Phase-15C reviewed source anchor | `24d315334059273543442d9fb13a63487761a1da` |
| Phase-15D protocol | `44cc1b5bbfe2e85bfea1889c3a77ab93ce1b0916` |
| Phase-15D wrapper implementation | `529a37bbd1305102f690ddba3776313ffd211036` |
| Selection source | `fc5b281367b17dcab64066655b62abdc537840be` |
| Selection evidence commit | `b364106b5cf17cdae77fc106276c7aeb3185f0c3` |
| Selection evidence anchor | `518f611588278eac1c669c9c59fe214272b5fbc9` |
| Selection result SHA-256 | `84aeda440a479fd577410994098a32882766a1a33938507089a1ca23017cef87` |
| Phase-15E protocol | `beb71cf8b88b8f364e220ab28a6aef9295f799eb` |
| Expected final SHA-256 | `452be7aa2e0b6ec7fe0d94c6d39124f8671dd42f11d1ea2758c38bdb4943d9e3` |
| Expected final size | `135965` bytes |

Implementation boundary 固定为：

```text
PHASE15E_FINAL_IMPLEMENTATION_COMMIT = 0000000000000000000000000000000000000000
TRACKED_FINAL_AUTHORIZED = false
```

因此 import、default CLI、help 和 exact execute 在本提交中都不能进入真实 final owner。

## 新增实现

新增：

- `qq_hermes_bridge/language_realization_factorial_final.py`；
- `tests/test_language_realization_factorial_final.py`；
- 本独立实现记录。

未修改 Phase-15B fixture/study/selection source，也未修改 manifest、development、selection、final、
selection result 或 selection receipt 的冻结字节。

## Source 与 Selection Evidence Preflight

解锁后的 preflight 顺序固定为：

1. 验证 40 位小写 source、authorization 与非零 implementation commit；
2. 读取一次 repository HEAD，并要求精确等于 source；
3. 验证 Phase-15B～15E protocol、selection source/evidence/anchor 和 implementation commit ancestry；
4. 验证精确八路径 index/HEAD/worktree mode/blob cleanliness；
5. 比较当前 fixture/study HEAD blobs 与 selection source 中对应 blobs 完全相同；
6. 比较当前 selection result blob 与 selection evidence commit 中 blob 完全相同；
7. 读取并深层验证 selection result 的 canonical bytes、outer/nested signatures、source、execution
   count、12/12 gates、pass status 与全部 zero-final fields；
8. 调用同 blob 的 `_load_selection_inputs_after_source()`，只读取 manifest/development/selection，
   获得三类 development/selection fingerprint sets；
9. 确认固定 final result/receipt/failure targets 均不存在；
10. 发布并 fsync durable receipt。

Source cleanliness 八路径为 fixture owner、study owner、selection owner、final owner、manifest、
development、selection 和 retained selection result。Real final fixture 不在该 scope 中。

### Receipt 前 final blob lookup 修正

初版实现曾在 source preflight 中调用 Git tree helper 解析 final relative path，并把 expected final
blob 放入 `SourcePreflight`。这违反“receipt 前 final path construction count 必须为 0”。修正后：

- `SourcePreflight` 只保存 source commit；
- receipt 不包含现场解析的 final blob；
- receipt 前 `_head_mode_and_blob` 永远不会收到 final relative path；
- receipt durable 后，唯一 authorized loader 才将 final relative 交给 Git tree helper一次；
- 这次 lookup 与 `final_path_construction_count=1` 属于同一授权阶段；
- 测试用 spy 固定 receipt 前 0 次、receipt 后 1 次。

独立审查进一步移除了模块级完整 final relative/basename：实现只保留不可直接使用的字符串片段，
receipt durable capability 通过后才允许 locator 组装一次完整 target identity。Locator、parent-path
construction、parent-dir open 和 loader 都要求同一 receipt capability；缺失 capability 时必须在
任何计数或文件/Git 操作前失败。

## 唯一 Authorized Loader

Loader 使用已打开的 parent dirfd 与固定 basename，不对 target 调用 `Path` API。顺序为：

1. 将 target path construction 与 partition access count 设为 1；
2. 一次 parent path construction 和一次 parent-dir `os.open`；
3. 一次 Git-tree final blob lookup，确认 source mode 为 `100644`；
4. 一次 dirfd-relative target `os.open(O_RDONLY|O_NOFOLLOW)`；
5. 一次 `os.fstat`，要求 regular、single-link、non-executable、exact size；
6. 一次 `os.read(expected_size + 1)`，拒绝 short read 与 extra byte；
7. 一次 SHA-256；
8. 一次 Git blob identity；
9. 一次 strict UTF-8 decode；
10. 一次 duplicate-key/NaN rejecting JSON decode；
11. canonical reserialize 与原 bytes 精确相等；
12. 关闭 fd，不再打开或读取。

Target `stat/lstat/exists/resolve` counts 始终为 0；alternate owner、fixture regression、helper、test、
retry 与 generic bypass counts 始终为 0。

内部 loader 允许测试传入 caller-owned temporary dirfd/basename 与 invented expected identity，但它
产生带私有 capability 的 `FinalLoadEvidence`；普通内存对象不能冒充 authorized load evidence。

## 冻结 Helper Delegation

Final owner 没有定义第二套 `_score_candidate`、metric、contrast 或 bootstrap。它直接调用：

- `fixture.validate_partition(..., expected_partition="final")`；
- `study.ScoredCase`；
- `study._score_candidate`；
- `study._condition_metrics`；
- `study._contrast_means`；
- `study._bootstrap_group`；
- `study._bootstrap_hierarchical_session`；
- `study._selection_gates`。

每个 case 按冻结 `CONDITION_ORDER` 将五个 candidates 映射成一个 `ScoredCase`。LM 仍只进入
safe-vs-mimic，不进入 concise/style main effect 或 interaction。

## Final Gates 与结果合同

Final gate 顺序保持协议 12 项：

1. exact final identity 与 partition isolation；
2～11. 从冻结 Phase-15C `_selection_gates` 对应位置映射；
12. authorized counts 全为 1 且 target/bypass counts 全为 0。

Gate 1 合取 expected size/hash/blob、canonical/schema/topology、48/4/12/240 与 final 对 development/
selection 三类 fingerprints 隔离。Interaction 被完整输出，但不属于 advancement gate。

Result 仅保留 aggregate condition metrics、applicable counts、hard failures、四个 contrasts、两类 500
draw clustered intervals、12 gates、source/hash/blob anchors、operation counts 和 false/zero evidence。
`LanguageFactorialFinalRun` 会重新调用冻结 helpers 重算 metrics、contrasts、intervals、gates、status、
signature 和 canonical bytes；同步修改聚合字段后重新签名仍会被拒绝。

## Receipt、Failure 与禁止重试

固定 artifact：

- `tests/fixtures/language_realization_factorial_final_result.json`；
- `tests/fixtures/language_realization_factorial_final_execution_receipt.json`；
- `tests/fixtures/language_realization_factorial_final_failure.json`。

三者通过现有 private `0600` same-directory fsync/hard-link no-replace owner 发布。Receipt 首先发布；
其存在使任何后续调用在 final probe 前返回 `already_attempted`。

Receipt 后的 loader、evaluation、composition 或 result publish 异常只保留固定 stage、anchors、counts
和 signature，不保存异常内容、final bytes、路径或局部解析值。Gate fail 是有效 aggregate result，
不会创建 failure artifact，也不得重试。

## 测试与结果

Focused command：

```bash
./venv/bin/python -m pytest tests/test_language_realization_factorial_final.py -q
```

当前结果：`44 passed`。

与 selection result、selection wrapper、Phase-15C study 和 runtime-independence 合并：
`111 passed`。

全仓允许范围回归：

```bash
./venv/bin/python -m pytest tests -q \
  --ignore=tests/test_language_realization_factorial_fixture.py
```

结果：`2175 passed`。被排除的 fixture suite 会读取/hash repository real final，因此本阶段禁止运行。

覆盖：

- exact constants、authorization lock、default/help/import/execute inert；
- CLI 参数顺序、重复和 path/output/partition override 拒绝；
- source HEAD/ancestor/scope/helper blob/selection-result blob pin；
- receipt 前 final Git path lookup 为 0、receipt 后为 1；
- global Path/os.open/Git-tree spies 对 repository real final 全部保持 0；
- receipt capability 缺失时 locator、parent open 和 loader 在任何操作前失败；
- parent path/open、HEAD final-blob lookup 分别纳入 exact-once count；
- selection result hash/signature/12 gates/source/execution/zero-final 深层验证；
- temporary loader 的 exact counts 与 target/bypass zero；
- size/hash/blob/canonical/UTF-8/duplicate/NaN/symlink/hardlink/executable/short-read；
- fixture schema fail before scorer；
- frozen helper spies 与 240 次 `_score_candidate`；
- 48/4/12/240、LM main-effect isolation、negative interaction retention；
- gate fail retention、fingerprint overlap、synchronized re-sign rejection；
- receipt-first ordering、post-entry content-free failure 和 permanent no-retry；
- private `0600`、existing/symlink/hardlink/symlink-parent/race/short-write；
- aggregate privacy 与 zero runtime/model/search/QQ/network/thread/process/subprocess。

`py_compile`、task JSON、Trellis context validation 和 `git diff --check` 均通过。Trellis context
当前为 `implement.jsonl` 12 项、`check.jsonl` 21 项。没有运行任何 real-final regression。

## 隐私、安全、可观测与回滚

- 不读取 `.env`、日志、数据库、groups、style profile、用户记忆或真实聊天；
- 不导入 runtime、model、search、QQ、OneBot、OCR、network、thread、process 或 subprocess owner；
- CLI、receipt、failure 与 result 不回显 hostile 参数或原始异常；
- implementation 阶段 final execution attempt 与全部 real-final operation counts 为 0；
- 固定 final result/receipt/failure 仍不存在；
- source freeze 前可删除本阶段未提交增量并回到 protocol commit
  `beb71cf8b88b8f364e220ab28a6aef9295f799eb`；
- final 一旦在未来打开，任何 pass/fail/exception evidence 都不得通过回滚删除。

## 已知限制

1. Direct loose-object Git reader 对 packed-only objects fail closed；
2. private capability 是进程内代码边界，不是抵御恶意同进程 Python 的安全沙箱；
3. implementation tests 使用 authored development 副本和临时 invented bytes，不是 final 结果；
4. 四个 synthetic groups 与规则 scorer 仍不能提供真人偏好或自然分布证据；
5. exact echo LM 不能覆盖语义改写式模仿；
6. owner 尚未独立提交、审查、source-freeze 或执行。

## 下一阶段门禁

主代理与独立 checker 必须：

1. 审查 owner/tests/spec/本文档，确认 real-final operations 为零；
2. 运行允许范围内 focused、combined、full、compile、Trellis、JSON 和 diff checks；
3. 单独提交 locked implementation，authorization 仍 false、implementation commit 仍全零；
4. 新建 source-freeze anchor，只回填准确 implementation commit 并解锁；
5. source-freeze 不得改 fixture/study/selection/result、helper、metric、gate、seed 或 threshold；
6. 确认三个 fixed final artifacts 不存在；
7. 只从 clean source-freeze HEAD 执行唯一 blind-open command 一次。

Locked implementation commit：
`2ce2589ebaf5a38939851b46eb7ba7c412f448b8`。

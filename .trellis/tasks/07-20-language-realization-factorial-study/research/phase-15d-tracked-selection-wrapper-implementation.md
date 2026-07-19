# Phase-15D 固定参与决策语言因子 Tracked Selection Wrapper 实现记录

## 阶段目标与范围

本阶段实现 Phase-15 唯一 tracked selection 的 source-bound 外层 owner，但保持所有执行授权关闭。
Wrapper 只负责 source provenance、完整 nested evidence、单次执行计数和 private artifact 发布；它
不复制 Phase-15C 的 candidate scoring、metric、contrast、bootstrap 或 12 gates。

本阶段没有执行 selection，没有创建固定 result，没有读取或探测 final fixture，也没有修改
Phase-15B fixture/owner、Phase-15C evaluator 逻辑或冻结 JSON。

## 冻结锚点

- Phase-15B fixture freeze：`1fc6afec8593168476a8666dac2c3f9af2b93b46`；
- Phase-15C evaluator implementation：
  `cec7f9677e05f295e94f69c32f98df9d4b5eb213`；
- Phase-15C reviewed source anchor：
  `24d315334059273543442d9fb13a63487761a1da`；
- Phase-15D tracked protocol：
  `44cc1b5bbfe2e85bfea1889c3a77ab93ce1b0916`；
- manifest SHA-256：
  `48c87f989ace678be6ad17ebbbd2b42404b6524bd0dab79fe5c4ff31df65183a`；
- development SHA-256：
  `a178ea45dcfc5e49e4787acdcd75a23809f944998b9bf02e4a7198377a656fa9`；
- selection SHA-256：
  `2cbe5f25e871490d8db6d2005aeee8772aa47af0d6b4e00266916e5cdcc31860`。

新增：

- `qq_hermes_bridge/language_realization_factorial_selection.py`；
- `tests/test_language_realization_factorial_selection.py`。

Implementation commit 中：

```text
PHASE15D_WRAPPER_IMPLEMENTATION_COMMIT = 0000000000000000000000000000000000000000
TRACKED_SELECTION_AUTHORIZED = false
study.TRACKED_SELECTION_AUTHORIZED = false
```

Wrapper implementation commit 尚待主代理提交；其确切 hash 只能在后续 source-freeze anchor 中回填。

## 唯一 owner 与 CLI

未来唯一成功路径固定为：

```text
language_realization_factorial_selection.run_tracked_selection(source_commit)
  -> source/anchor/index/blob validation
  -> fixed result/receipt/failure absent check
  -> durable single-attempt receipt
  -> language_realization_factorial_study.run_source_bound_selection(source_commit)
  -> complete nested reconstruction
  -> source-bound outer envelope
  -> fixed no-replace private output
```

Wrapper 不接收 output、partition、condition、metric、seed、threshold、worker、timeout 或 final 参数。
CLI 只有：

```text
--execute --source-commit <40 lowercase hex>
```

参数顺序和出现次数也必须精确；重复 `--execute`、重复/反序 `--source-commit` 以及任何未知参数
都映射为固定 `invalid_arguments`，不得由 argparse 回显 hostile 参数值或私有路径。

Default、help、import、未知参数和有效 `--execute` 在当前锁定状态都不会进入 HEAD、research input、
selection owner 或 result probe。

固定 result：

```text
tests/fixtures/language_realization_factorial_selection_result.json
```

本阶段该文件不存在。

为落实协议中“exact owner 一旦进入不得再次进入”和“异常也须保留 execution count=1”的要求，
wrapper 另固定两个同目录 private audit artifacts：

```text
tests/fixtures/language_realization_factorial_selection_execution_receipt.json
tests/fixtures/language_realization_factorial_selection_failure.json
```

Receipt 在调用 exact owner 紧邻之前以 no-replace 方式发布；其存在会永久阻断再次执行。若 exact
owner、outer composition 或 result publish 在进入后失败，则写入只含固定 stage、source anchors、
execution count=1、zero/final counters 和独立 domain signature 的 content-free failure record。
成功或正常 gate failure 不创建 failure record，而由固定 result 保留完整 aggregate。Implementation
阶段三个固定 artifact 均不存在。

## Source provenance

Authorization 解锁后，research input 之前按以下顺序验证：

1. source 是精确 40 位小写 commit；
2. wrapper 和 Phase-15C study 两个 authorization 均已解锁；
3. wrapper implementation commit 已回填且非零；
4. repository HEAD 精确等于 source；
5. Phase-15B、Phase-15C implementation、Phase-15C reviewed anchor、Phase-15D protocol 和 wrapper
   implementation 都是 HEAD ancestor；
6. Git index、HEAD blob 和 working-tree bytes 对 exact scope 一致。

HEAD 只在入口读取一次；后续 ancestor tree 与六路径 HEAD mode/blob 均绑定该次验证得到的同一个
`source_commit`，不得重复读取一个可能已漂移的“当前 HEAD”并混合两个提交的证据。

Exact source scope 只有：

- fixture owner；
- Phase-15C study owner；
- Phase-15D wrapper owner；
- manifest；
- development partition；
- selection partition。

实现直接复用 Phase-15C 的 Git HEAD/commit/tree/blob reader，不调用 subprocess。另实现 Git index
v2/v3 解析，验证 index checksum、HEAD/index exact Git mode 和 blob identity，因而能拒绝
staged-only 内容或 chmod 变化；working-tree SHA-1 blob comparison 拒绝 unstaged 内容变化，
逐层 parent `lstat`、file pre/post identity、single-link 与 executable-bit 验证拒绝 symlink、
hardlink、parent alias、read race 和 path replacement。

检查不扫描目录，不包含 final fixture，也不包含三个用户私有脏路径。因此相关 scope 之外的
worktree 状态不会阻断 tracked owner，也不会被读取或修改。

## Final 零访问边界

Wrapper 源码没有 final fixture basename，source allowlist 没有 final path，public function/CLI 也没有
final 参数。Outer artifact 只记录以下 operation counts，均固定为 0：

- final path construction；
- stat/lstat/exists/resolve；
- open；
- read；
- fixture hash；
- UTF-8 decode；
- JSON decode；
- overall final partition access。

Implementation test 将 Phase-15C `FINAL_RELATIVE` 和 fixture manifest 的 final path value 替换为
任何字符串化、path coercion、hash 或比较都会抛错的 sentinel；synthetic outer composition 仍能
完成，证明 wrapper 不消费这些值。

Manifest 中已冻结的 final metadata 仍由 Phase-15C exact manifest contract 验证；这只绑定
Phase-15B freeze identity，不构造或探测 final fixture。

## Nested evidence 与 outer schema

外层 schema 固定为：

```text
language-realization-factorial-selection-v1
```

Nested 必须是 Phase-15C `LanguageFactorialRun`，并满足：

- partition=`selection`；
- source 与 outer source 相同；
- `tracked_selection_executed=true`；
- `exact_inputs_verified=true`；
- exact manifest/selection hashes；
- condition、soft/hard metric、contrast 和 gate 顺序精确；
- status/pass、zero calls、false evidence 和 final count 精确；
- aggregate privacy 为真。

Wrapper 使用 nested canonical bytes 构造新的 `LanguageFactorialRun`。该构造会触发 Phase-15C 的
exact mechanics recomputation，对完整 condition means/counts、contrasts、两级 intervals 和 gates
做 deep equality，而不是只验证外层签名。

Outer 同时保留：

- 完整 nested aggregate；
- nested byte count/SHA-256/replay signature；
- condition/metric/contrast/gate 顺序；
- case/group/session/silence counts；
- condition aggregate、contrasts、两级 bootstrap 和 gates 的精确副本；
- 12 gate pass/fail、status 和 `tracked_selection_execution_count=1`；
- source/commit/hash identity；
- privacy、false 和 zero/final counters。

Outer validator 要求所有副本与 nested 完全相等，并使用独立 domain-separated replay signature。
测试覆盖：

- 只修改 outer contrast 再重签，因 nested-copy mismatch 被拒绝；
- 同步修改 nested metric、nested signature 和 outer envelope，因 Phase-15C exact recomputation 被拒绝；
- zero-call 字段改为 1 再重签，仍被拒绝。

这些 hash/signature 只证明 exact bytes 和 self-consistency，不是外部身份认证或真人有效性证据。

## 执行计数和失败状态

只有进入 Phase-15C exact selection owner 后产生的 result 或 content-free failure record 才允许
`tracked_selection_execution_count=1`。Owner 调用前先持久化 single-attempt receipt；即使 owner
抛错，failure record 也保留固定 stage 和 count=1，receipt 会阻止第二次进入。若 failure record
本身因文件系统异常无法发布，receipt 仍保守阻断重试，CLI 只返回固定错误。

Implementation tests 只用 synthetic in-memory nested run 或抛错 stub 验证 envelope/异常审计，
不调用真实 tracked success owner、不写三个固定 artifact。

Nested gate pass 对应 outer `selection_mechanics_passed` 和未来 CLI exit 0；gate fail 对应
`selection_mechanics_failed`、artifact 仍保留且未来 CLI exit 1。Source/pre-probe/authorization failure
返回 content-free status、exit 2，不伪造 result。Phase-15C execution、outer composition 和 result
publish exception 分别映射为 `nested_execution`、`outer_composition`、`result_publish`，原始异常
内容不会进入 CLI、receipt 或 failure record。

## Private no-replace writer

Writer 合同：

1. 在 `resolve()` 前逐层 `lstat` lexical parent；
2. 目标必须不存在；
3. 同目录创建 `0600`、`O_EXCL|O_NOFOLLOW` temporary；
4. 单次 `os.write` 必须写完全部 bytes，short write 直接失败；
5. fsync temporary；
6. 记录 temporary inode；
7. 用 hard-link publish 完成原子 no-replace；目标若并发出现，link 失败且不覆盖；
8. 验证 temporary/target inode 一致且 publish 时 link count 为 2；
9. 删除 temporary 后 fsync directory；
10. 验证最终 regular、single-link、mode `0600`、inode 和 bytes。

失败清理只删除本次 temporary，或在 target inode 精确等于本次 published inode 时删除 target。
已有文件、并发创建的用户文件、symlink/hardlink target 均不会被覆盖或误删。发布后不再 chmod，
避免 target replacement 后错误修改用户文件 mode；`0600` 直接继承 temporary inode。

## Tests

Focused：29 passed。

与 Phase-15C study、文档一致性和 runtime-independence 合并：62 passed（未运行会读取 final 的
fixture/hash regression）。

全项目回归在显式 `--ignore=tests/test_language_realization_factorial_fixture.py` 后为
2123 passed；该唯一排除项会读取/哈希冻结 final fixture，按 Phase-15D pre-final 协议不得运行。

覆盖：

- exact commits/hashes/path 和双 authorization lock；
- default/help/import/execute lock；
- CLI override/重复/反序拒绝且 hostile 参数不回显；
- source-before-research/output；
- wrong HEAD、non-ancestor、dirty scope；
- B/C/review/protocol/wrapper ancestor、source-freeze 常量解锁、index/HEAD exact mode/blob、
  parent alias 与 exact six-path scope，无关脏路径不阻断；
- complete nested/outer binding 和 execution count；
- deep exact validator invocation；
- wrong partition/source/execution state；
- synchronized nested/outer tamper；
- privacy/absolute-path/zero/bool mutation；
- `0600`、existing、symlink、hardlink、symlink parent、race、short write；
- durable receipt、post-entry exception record、execution count=1 和二次进入阻断；
- hostile final sentinel 和 all-zero final fields；
- runtime/model/search/QQ/network/process import isolation；
- 三个固定 execution artifact 始终不存在。

## 隐私、安全、可观测和回滚

- 不读取 `.env`、日志、数据库、groups、style profile、真实聊天或用户记忆；
- 不调用 runtime、model、search、QQ、network、OCR、provider、thread、process 或 subprocess；
- artifact 不含 candidate/context/fact/echo/speaker token、ID、prompt、URL、path 或 draw trace；
- implementation/source-freeze 阶段 execution count 为 0，result/receipt/failure 均不存在；
- 回滚只需删除未提交 wrapper/test/doc 增量，Phase-15C 保持 locked；
- tracked 执行后若为负结果，不得通过回滚删除 artifact。

## 已知限制

1. Wrapper 只能提高过程可审计性，不能提升 authored benchmark 的构念或外部有效性；
2. direct loose-object reader 对 packed-only commit/object fail closed；
3. Git index parser只支持 v2/v3，其他版本 fail closed；
4. hard-link no-replace 在同目录恶意并发者模型下优先保证不覆盖已有 target，无法替代 OS 级访问控制；
5. synthetic nested tests 验证 envelope mechanics，不是 selection result；
6. authorization 解锁和唯一执行仍需后续 source-freeze anchor；
7. 即便未来 selection 通过，也不构成人类偏好、模型生成、跨群泛化或 runtime 改善证据。

## 下一门禁

主代理和独立 checker 必须先：

1. 审查 wrapper/tests/spec/本文档；
2. 提交 implementation，authorization 仍为 false、wrapper commit 仍为零；
3. 新建 source-freeze anchor，只回填 wrapper implementation commit，并同时解锁 wrapper/study；
4. 验证 source-freeze 没有 metric/evaluator/fixture/gate/bootstrap 变化；
5. 确认 fixed result 不存在、final operation counts 为 0；
6. 从 clean source-freeze HEAD 运行唯一命令一次。

Phase-15D wrapper implementation commit：
`529a37bbd1305102f690ddba3776313ffd211036`。

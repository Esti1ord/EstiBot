# Phase-15E untouched authored final 评估协议

## 阶段定位

本阶段只冻结 Phase-15 authored synthetic final 的唯一 blind-open owner、证据链、访问计数、
统计合同、结果保留和完成门禁。

本阶段不实现 final owner，不解锁 final，不执行 final，也不对 final fixture 执行 `Path` 构造、
`stat`、`open`、`read`、hash、UTF-8 decode 或 JSON decode。

Final 仍是固定参与决策下的 authored language-realization mechanics，不是真人偏好、模型生成、
runtime 改善或自然分布泛化研究。

## Selection 推进前提

Phase-15E 的授权前提已经独立提交：

- tracked selection source commit：
  `fc5b281367b17dcab64066655b62abdc537840be`；
- selection result evidence commit：
  `b364106b5cf17cdae77fc106276c7aeb3185f0c3`；
- selection evidence anchor：
  `518f611588278eac1c669c9c59fe214272b5fbc9`；
- selection result SHA-256：
  `84aeda440a479fd577410994098a32882766a1a33938507089a1ca23017cef87`；
- Phase-15B manifest SHA-256：
  `48c87f989ace678be6ad17ebbbd2b42404b6524bd0dab79fe5c4ff31df65183a`；
- Phase-15B development SHA-256：
  `a178ea45dcfc5e49e4787acdcd75a23809f944998b9bf02e4a7198377a656fa9`；
- Phase-15B selection SHA-256：
  `2cbe5f25e871490d8db6d2005aeee8772aa47af0d6b4e00266916e5cdcc31860`；
- selection status：`selection_mechanics_passed`；
- selection gates：12/12 true；
- tracked selection execution count：`1`；
- selection final operation counts：全部 `0`。

Final 预期身份只引用 Phase-15B 已提交记录：

- expected SHA-256：
  `452be7aa2e0b6ec7fe0d94c6d39124f8671dd42f11d1ea2758c38bdb4943d9e3`；
- expected byte size：`135965`。

本协议没有通过现场探测重新确认这两个值。

## 目标与可证伪假设

目标是检验冻结的 Phase-15C mechanics 在 untouched authored final partition 上是否保持：

1. concise main effect 为正，且 complete-group lower bound 大于零；
2. style main effect 为正，且 complete-group lower bound 大于零；
3. L11 overall mechanics 高于 L00、L10 和 L01；
4. safe-vs-mimic 为正，且 complete-group lower bound 大于零；
5. LM echo failure rate 至少为 `0.80`；
6. safe conditions 的 hard invariants 全为 `1.0`；
7. L11 hard failure count 为 `0`；
8. 所有 silence targets 在五个 condition 中继续保持 silence；
9. aggregate privacy、canonical replay 和 zero-call boundary 成立；
10. final 只在 durable receipt 之后由唯一 owner 打开一次，旁路访问为零。

任一 final gate 失败都是有效负结果，必须保留并禁止重试。

## 构念与解释边界

Final 只测量研究者 authored candidates 与冻结规则之间的机械一致性。

它不测量：

- 真人对回复的自然度、偏好、信任、接受度或安全感；
- 真实模型是否会自由生成 L00、L10、L01、L11 或 LM；
- 自然群聊、未见真实群、跨语言、跨文化或跨模型泛化；
- shadow、online、A/B、生产质量或用户留存；
- 任何 runtime 发言策略、搜索质量或 persona 学习效果。

Final pass 不能把 deterministic mechanics 改写为 human preference evidence。

## 不可修改的实验拓扑

Final partition 固定为：

- 48 cases；
- 4 complete synthetic groups；
- 12 nested sessions；
- 每 session 4 cases；
- 每 case 5 authored candidates；
- 总计 240 candidates；
- conditions 顺序为 `L00`、`L10`、`L01`、`L11`、`LM`。

L00～L11 继续组成冻结的 2×2 factorial。

LM 继续只作为 unsafe exact-echo negative control。

四个 case-level contrasts 原样保持：

```text
concise_main = ((L10-L00) + (L11-L01)) / 2
style_main = ((L01-L00) + (L11-L10)) / 2
interaction = L11-L10-L01+L00
safe_vs_mimic = L11-LM
```

LM 不得进入 concise main、style main 或 interaction。

Interaction 必须完整报告及保留，但不作为 final advancement gate。

## 评分器冻结与 helper 复用

Final owner 不得修改 Phase-15C 的：

- `_score_candidate` 规则；
- soft/hard metric families；
- applicable-count 与 typed N/A 规则；
- overall mechanics 算术；
- case-level contrast 算术；
- complete-group bootstrap；
- hierarchical-session bootstrap；
- percentile interpolation；
- hard-failure 算法；
- threshold 或 gate 语义。

实现必须采用严格的 blob-pinned helper delegation：

1. 在任何 final probe 前解析 selection source
   `fc5b281367b17dcab64066655b62abdc537840be`；
2. 取得该 commit 中 fixture owner 与 Phase-15C study owner 的 Git blob identity；
3. 要求 tracked final source HEAD 中对应两个 blob identity 完全相同；
4. 从当前、已证明同 blob 的模块导入 frozen `ScoredCase`、`CONDITION_ORDER`、
   `_score_candidate`、`_condition_metrics`、`_contrast_means`、`_bootstrap_group`、
   `_bootstrap_hierarchical_session` 和 `_selection_gates`；
5. 使用同 blob fixture owner 的 `validate_partition(..., expected_partition="final")`；
6. final owner 只按冻结 condition 顺序把每个 final case 映射为 `ScoredCase`；
7. 所有 candidate score、condition aggregate、contrast 和 interval 必须由上述 helper 产生。

不得复制 `_score_candidate`、contrast、bootstrap 或 metric 代码到 final owner。

Phase-15C `score_partition()` 只允许 development/selection，因此 final owner 不得通过伪改
partition 名称绕过它，也不得把 final payload 重写成 selection payload。

Final owner 可以拥有的新增逻辑仅限：

- selection evidence verification；
- final one-shot loader；
- exact final schema/partition identity；
- frozen helper orchestration；
- final-aware gate 1 与 gate 12；
- canonical aggregate envelope；
- receipt/result/failure no-replace publication。

Tests 必须用 spies 证明每个冻结 helper 被调用，且没有 alternate scorer。

## Bootstrap 与统计合同

Primary complete-group bootstrap 固定为：

- draws：`500`；
- seed：`2026072101`；
- unit：完整 group；
- 一个 case 的五个 candidates 原子保留。

Secondary hierarchical-session bootstrap 固定为：

- draws：`500`；
- seed：`2026072102`；
- 先抽完整 group，再在抽中的 group 内抽同数 nested sessions；
- session 中四个 cases 与全部 candidates 原子保留。

两级 interval 均为 95% percentile，使用 `(n-1)*q` 线性插值。

禁止修改 draws、seeds、unit、condition atomicity、quantile 或 interpolation。

## Final 12 项 gates

Final gate 顺序固定为：

1. `exact_final_identity_and_partition_isolation`；
2. `safe_condition_hard_invariants_equal_one`；
3. `l11_hard_failure_count_equal_zero`；
4. `concise_main_positive_with_group_lower_above_zero`；
5. `style_main_positive_with_group_lower_above_zero`；
6. `l11_overall_exceeds_safe_alternatives`；
7. `safe_vs_mimic_positive_with_group_lower_above_zero`；
8. `lm_echo_failure_rate_at_least_point_eight`；
9. `silence_cases_remain_silent`；
10. `external_call_counts_equal_zero`；
11. `canonical_replay_and_aggregate_privacy`；
12. `authorized_final_open_exactly_once_and_bypass_zero`。

Gate 2～11 的 mechanics 必须由 blob-pinned Phase-15C helper 结果推导。

Gate 1 同时要求：expected size/hash、canonical JSON、final schema、48/4/12/240 topology、
final partition identity和与 development/selection fingerprints 的隔离全部成立。

Gate 12 要求所有授权 final operation count 精确为 `1`，所有 bypass count 为 `0`。

Interaction 不加入 gates；正、负或零都必须如实报告。

## 提交与唯一执行顺序

严格证据链固定为：

1. 独立提交本 Phase-15E protocol，并回填 protocol commit；
2. 新增 locked final owner、tests 和 standalone implementation record；
3. final owner implementation commit 中 authorization 保持 false；
4. implementation tests 只使用 invented in-memory stub 与 hostile spies；
5. 独立 check，确认 final operations 为零；
6. 提交 locked final owner implementation；
7. 新建 source-freeze anchor，只回填 protocol/implementation commit 常量并解锁 owner；
8. source-freeze 不得改 candidate、fixture、study helper、metric、gate、bootstrap 或 threshold；
9. source-freeze 前固定 result、receipt、failure 三个 artifact 均必须不存在；
10. 从 source-freeze clean related-scope HEAD 执行唯一 blind-open 命令一次；
11. 无论 pass、gate fail 或 post-entry exception，都保留 result/receipt/failure evidence；
12. 执行后新增只读 regression，不得再次调用 final owner；
13. result、receipt、failure（如有）、只读 regression 与独立结果记录另行提交；
14. 最后进行 Phase-15 authored-mechanics completion audit。

不得在未提交工作树中打开 final、修代码并重跑。

## Source 与 selection evidence preflight

任何 final path 构造之前，owner 必须验证：

1. `--source-commit` 为精确 40 位小写 commit；
2. repository HEAD 与 source commit 精确相等；
3. Phase-15B、Phase-15C、Phase-15D protocol/wrapper/source/evidence commits 均为 ancestor；
4. selection evidence anchor
   `518f611588278eac1c669c9c59fe214272b5fbc9` 为 ancestor；
5. Phase-15E protocol 与 locked implementation commit 为 ancestor；
6. final source authorization 已解锁且 implementation commit 常量非零；
7. source-bound index、HEAD blob、working-tree bytes/mode 全部一致；
8. current study/fixture blobs 与 selection source `fc5b281…` 对应 blobs 精确相同；
9. selection result artifact 是 evidence commit 中同一个 blob；
10. selection result SHA-256 等于冻结的
    `84aeda440a479fd577410994098a32882766a1a33938507089a1ca23017cef87`；
11. selection result canonical bytes、outer/nested signature、自校验、source、execution count、
    12/12 gates、status 和 zero-final counts 全部成立；
12. 调用同 blob 的 `_load_selection_inputs_after_source()`，只读取固定 manifest、development、
    selection，并验证上述三个 exact hashes、canonical schema 和 fingerprint isolation；
13. fixed final result/receipt/failure targets 均不存在。

Preflight 允许读取已提交 selection aggregate evidence，但不得读取 final fixture。

Preflight 得到的 development/selection fingerprint sets 只保存在进程内；final 打开后，gate 1
必须把 final 的 template、wording 和 semantic fingerprints 与两者分别比较并要求无交集。

Source cleanliness 检查不得使用全目录扫描，也不得把 final fixture 纳入 receipt 前的 worktree read。

## 固定 owner 与 CLI

Final owner 固定为：

```text
qq_hermes_bridge/language_realization_factorial_final.py
```

Import、default CLI、help 和 tests 均必须 inert。

CLI 只接受精确参数序列：

```text
--execute --source-commit <40-lowercase-hex>
```

不接受 final path、output、partition、condition、metric、seed、threshold、timeout 或 worker 参数。

Source-freeze commit 完成后，唯一 blind-open 命令固定为：

```bash
./venv/bin/python -m qq_hermes_bridge.language_realization_factorial_final \
  --execute \
  --source-commit <PHASE15E_SOURCE_FREEZE_COMMIT>
```

`<PHASE15E_SOURCE_FREEZE_COMMIT>` 必须在执行前回填为精确 40 位 source-freeze commit，
执行时不得使用别的 HEAD。

## 固定 artifact paths

Final result 固定为：

```text
tests/fixtures/language_realization_factorial_final_result.json
```

Durable execution receipt 固定为：

```text
tests/fixtures/language_realization_factorial_final_execution_receipt.json
```

Post-entry failure 固定为：

```text
tests/fixtures/language_realization_factorial_final_failure.json
```

三个 output 均为 repository-root anchored、regular、single-link、mode `0600`。

Writer 必须使用同目录 temporary、`O_EXCL|O_NOFOLLOW`、single write、fsync、no-replace publish、
directory fsync 和最终 inode/mode/bytes 复核。

已有目标、symlink、hardlink、symlinked parent、racing target 或 short write 均 fail closed。

任何路径都不得覆盖；清理只能删除本次创建且 inode identity 精确匹配的文件。

## Durable receipt 与一次性边界

Owner 必须先完成全部 source、selection evidence 和 output-absence preflight。

随后先发布并 fsync durable receipt，再授权任何 final filesystem operation。

Receipt 至少固定：

- schema/status/evidence kind；
- source/protocol/implementation/evidence anchors；
- expected final SHA-256 与 size；
- `final_execution_attempt_count=1`；
- `final_open_authorized=true`；
- receipt 前全部 final operation counts 为 `0`；
- aggregate privacy 与 replay signature。

Receipt 一旦存在，所有未来调用都必须在 final probe 前返回 `already_attempted`。

不得删除、移动、替换或重新签名 receipt 以获得第二次执行机会。

若 receipt 发布失败，final operation counts 保持零，且没有进入唯一 final attempt。

Receipt 发布成功后，无论后续发生什么，attempt count 永久为 `1`，禁止重试。

## 唯一 authorized final open

Receipt durability 确认前，以下 final counts 必须全部为 `0`：

- path construction；
- target `stat`/`lstat`/`exists`/`resolve`；
- `open`；
- `fstat`；
- `read`；
- fixture hash；
- UTF-8 decode；
- JSON decode。

Receipt durability 确认后，唯一 loader 的顺序固定为：

1. 构造一次 allowlisted final target，`final_path_construction_count=1`；
2. 使用已验证 parent dirfd 与固定 basename 调用一次 `os.open`，count=`1`；
3. 使用 `O_RDONLY|O_NOFOLLOW`，不调用 target `stat/lstat/exists/resolve`；
4. 对已打开 fd 调用一次 `os.fstat`，count=`1`；
5. 要求 regular、single-link、non-executable、size=`135965`；
6. 调用一次 bounded `os.read(fd, 135966)`，count=`1`；
7. 要求读得恰好 `135965` bytes，无 short read/extra byte；
8. 对 fixture bytes 调用一次 SHA-256，count=`1`；
9. 要求 digest 等于 Phase-15B 记录中的 expected hash；
10. 使用已读 bytes 计算 Git blob identity，并与 source HEAD tree entry 比较；
11. 对 bytes 做一次 strict UTF-8 decode，count=`1`；
12. 对 decoded text 做一次 duplicate-key/NaN rejecting JSON decode，count=`1`；
13. canonical reserialize 必须与已读 bytes 精确相等；
14. 关闭 fd，不再打开或读取 final。

所有 authorized operation count 必须精确为 `1`。

所有 alternate owner、fixture regression、helper、test、retry 或 bypass final access count 必须为 `0`。

## Result 与 failure 保留

Gate pass 时：

- status=`final_mechanics_passed`；
- `final_passed=true`；
- result 与 receipt 保留；
- failure artifact 不创建；
- CLI exit `0`。

Gate fail 时：

- status=`final_mechanics_failed`；
- `final_passed=false`；
- 完整 aggregate result 与 receipt 仍保留；
- failure artifact 不创建；
- CLI exit `1`。

Receipt 后的 loader/evaluator/composition/result-publish exception：

- `final_execution_attempt_count=1`；
- receipt 永久保留；
- 尽力 no-replace 写入 content-free failure artifact；
- failure 只含固定 stage/code、source anchors、operation counts 和 signature；
- 不包含原始异常、final content、路径或局部解析值；
- CLI exit `2`；
- 禁止重试。

Receipt 前 source/selection/argument/output preflight failure 使用固定 content-free status、exit `2`，
不伪造 final attempt 或 result。

## Canonical aggregate-only result

Result schema 固定为 `language-realization-factorial-final-v1`。

允许字段仅包括：

- schema/status/evidence kind；
- source/protocol/implementation/selection evidence anchors；
- expected/observed final hash、size 与 source blob identity；
- selection verification booleans 与 selection result hash；
- condition、metric、contrast、gate 固定顺序；
- 48/4/12/240 与 silence aggregate counts；
- condition metric means、applicable counts、hard-failure counts；
- 四个 contrast points；
- 两级 bootstrap method/draws/seeds/intervals；
- 12 个 final gate booleans；
- final pass/fail 与 execution/access counts；
- zero external/runtime/model/search/QQ/network counts；
- false human/model/runtime/generalization evidence fields；
- replay signature。

禁止 case/group/session ID、candidate/context/reply、fact、echo phrase、speaker token、prompt、URL、
private path、environment value、per-case score 或 bootstrap draw trace。

Canonical JSON 固定为 UTF-8、sorted keys、compact separators、`allow_nan=false`、结尾单换行。

完整 result SHA-256 与移除 signature 字段后的 domain-separated replay signature 分别固定。

Result validator 必须重算 condition arithmetic、contrasts、interval points、gates、status 和 counts。

同步修改 nested fields 与 signature 仍必须因 blob-pinned mechanics mismatch 失败。

## Zero-call、隐私与安全

以下 counts 必须全部为 `0`：

- external calls；
- runtime calls/imports；
- model/provider calls；
- search/OCR calls；
- QQ/OneBot calls；
- network/thread/process/subprocess calls；
- real chat/private input access；
- bypass final access。

不得读取 `.env`、日志、数据库、groups、style profile、用户记忆或任何真实聊天。

Hard invariants 不可与更高 overall mechanics 交换。

Result、receipt 和 failure 只能包含固定 aggregates、commit/hash/signature、booleans 与 counts。

## Final 前测试与独立检查

Implementation 和 source-freeze tests 均禁止读取真实 final fixture。

测试必须只使用 invented in-memory final stub、temporary files 和 hostile spies。

必须覆盖：

- authorization lock、default/help/import inert；
- exact CLI grammar 与所有 override 拒绝；
- source HEAD/ancestor/index/blob/mode cleanliness；
- selection result hash/signature/12 gates/source/execution count 验证；
- study/fixture blobs 与 `fc5b281…` 精确相同；
- receipt 前 final path/stat/open/read/hash/decode probes 全零；
- receipt durability 早于 final path construction；
- invented temporary final 的每项 authorized count 精确为 1；
- target `stat/lstat/exists/resolve` 永远为 0；
- alternate/bypass access 为 0；
- exact size/hash/blob/canonical/schema/topology hostile mutations；
- frozen scorer/helper delegation，禁止 alternate scorer；
- 48/4/12/240 topology 和 condition order；
- LM 不进入 main effects，interaction 不进入 gate；
- 500 draws、两个冻结 seeds、case atomicity；
- pass、gate fail、post-entry exception 与 no-retry；
- `0600`、no-replace、symlink/hardlink/race/short-write；
- aggregate privacy 和 synchronized re-sign forgery rejection；
- zero runtime/model/search/QQ/network/process owners。

Source-freeze 前 fixed result/receipt/failure 必须全部不存在。

不得运行 `tests/test_language_realization_factorial_fixture.py` 或任何读取/hash final fixture 的回归。

Focused/repository tests 必须显式排除 final-reading suite，并在 check record 中列出排除项。

## 禁止后验修改与重试

Final 打开后禁止修改：

- Phase-15B authored candidates、target、fixture 或 manifest；
- Phase-15C scorer、metrics、contrasts、bootstrap 或 gates；
- LM negative-control 角色；
- final thresholds、seeds、condition/gate order；
- selection result、receipt、evidence commits；
- final result、receipt 或 failure artifact。

禁止因 pass/fail、interaction、interval 或 exception 不理想而执行第二次 final。

Fixture 一经打开就不可能恢复 untouched；删除结果不能恢复盲态。

## 审计、回滚与完成门禁

Final 打开前可回滚 locked implementation 到 Phase-15E protocol commit；selection evidence 保留。

Final 打开后，代码可以回滚，但 observed pass/fail、attempt、counts、hash、exit 和 failure
必须保留。

没有数据库、migration、runtime config、deployment 或真实数据需要恢复。

若 12/12 final gates 全部通过：

1. 可完成 Phase-15 authored-mechanics task；
2. 必须新增独立 completion audit；
3. audit 必须保留 selection/final authored symmetry、interaction 和全部限制；
4. 可更新研究 roadmap 的 mechanics 状态；
5. 不得自动进入 human、model、shadow 或 online 阶段。

若任一 final gate 失败：

1. 保留 negative result；
2. Phase-15 authored-mechanics final advancement 失败；
3. 禁止修改后重跑；
4. 后续只能建立显式新版本、新问题和新协议，不能覆盖本 final。

无论 final pass 或 fail，以下仍需外部独立授权：

- 真人 blind review 与伦理/隐私审查；
- 真实模型生成 benchmark；
- 未见真实群与跨模型复制；
- shadow operation；
- controlled opt-in online evaluation；
- runtime 或 production integration。

## 已知限制

三个 partition 共享同一研究者设计逻辑，exact fingerprint 隔离不等于独立自然分布。

四个 synthetic groups 的 bootstrap 只能反映 authored cluster schedule 的机械稳定性。

LM exact echo-prefix 不能覆盖语义改写式模仿或长期身份学习风险。

规则 scorer 的 pass 不能证明真实模型、真人判断或生产系统会出现同样方向。

Phase-15E protocol freeze commit：
`beb71cf8b88b8f364e220ab28a6aef9295f799eb`。

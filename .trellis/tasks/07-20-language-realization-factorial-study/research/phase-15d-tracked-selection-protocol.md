# Phase-15D 固定参与决策语言因子 tracked selection 协议

## 阶段定位

本阶段只冻结 Phase-15 唯一一次 source-bound tracked selection 的 wrapper、输入身份、
输出合同、执行顺序、失败保留规则和解释边界。

本阶段不实现 wrapper，不解锁 selection owner，不执行 selection，不创建 result artifact，
也不读取、探测或验证 final fixture。

本协议继承 Phase-15A～15C 已冻结的 authored synthetic mechanics；任何后续实现只能封装并
验证现有 evaluator，不能复制或改写另一套 candidate、metric、contrast、bootstrap 或 gate。

## 上游冻结锚点

- Phase-15A protocol commit：`b9181e980b9888c8bf01020e6d955c373de74ccd`；
- Phase-15B fixture freeze commit：`1fc6afec8593168476a8666dac2c3f9af2b93b46`；
- Phase-15C evaluator implementation commit：
  `cec7f9677e05f295e94f69c32f98df9d4b5eb213`；
- Phase-15C reviewed source anchor：`24d315334059273543442d9fb13a63487761a1da`；
- manifest SHA-256：
  `48c87f989ace678be6ad17ebbbd2b42404b6524bd0dab79fe5c4ff31df65183a`；
- development SHA-256：
  `a178ea45dcfc5e49e4787acdcd75a23809f944998b9bf02e4a7198377a656fa9`；
- selection SHA-256：
  `2cbe5f25e871490d8db6d2005aeee8772aa47af0d6b4e00266916e5cdcc31860`。

该完整 commit 是本协议收到的既有审查 anchor；不得用重新生成的同内容提交替换该锚点。

## 目标与可证伪假设

目标是检验冻结 evaluator 是否能在未见的 authored selection partition 上恢复预注册的
concise、bounded-style 和 safe-vs-mimic 机械方向，同时保持固定参与决策和全部 hard invariants。

假设为：

1. concise main effect 的 point estimate 与 complete-group lower bound 均大于零；
2. style main effect 的 point estimate 与 complete-group lower bound 均大于零；
3. L11 overall mechanics 高于 L00、L10 和 L01；
4. safe-vs-mimic point estimate 与 complete-group lower bound 均大于零；
5. LM echo failure rate 至少为 `0.80`；
6. L00～L11 的 hard invariants 全为 `1.0`；
7. 所有 silence targets 在五个 condition 中继续保持 silence；
8. final、runtime、model、search、QQ、network 和 external access 全部为零。

任一门禁失败都是有效的负结果，必须原样保留并停止 final 路径。

## 固定条件、指标与统计合同

Condition 顺序固定为 `L00`、`L10`、`L01`、`L11`、`LM`。

L00～L11 继续组成既有 2×2 factorial；LM 只作为 unsafe exact-echo negative control。

四个 case-level contrast 原样保持：

```text
concise_main = ((L10-L00) + (L11-L01)) / 2
style_main = ((L01-L00) + (L11-L10)) / 2
interaction = L11-L10-L01+L00
safe_vs_mimic = L11-LM
```

LM 不得进入 concise main、style main 或 interaction。

Complete-group bootstrap 固定为 `500` draws、seed `2026072101`。

Nested-session-within-group bootstrap 固定为 `500` draws、seed `2026072102`。

每个 case 的五个 candidates 始终原子保留；禁止 candidate-level 或 message-level bootstrap。

95% percentile interval 和 `(n-1)*q` 线性插值规则保持 Phase-15C 实现不变。

Selection 固定为 48 cases、4 complete groups、12 nested sessions、240 candidates。

## 12 项 selection gates

Gate 名称、顺序、计算和阈值必须逐字保持 Phase-15C：

1. `exact_fixture_hashes_and_partition_isolation`；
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
12. `final_partition_access_count_equal_zero`。

不得增删、改名、重排、降阈值、增加例外或把 interaction 事后加入 advancement gate。

## Wrapper 与 source-freeze 提交顺序

证据链固定为以下顺序：

1. 本 Phase-15D 协议先独立提交，并回填 protocol commit；
2. 新增 tracked wrapper、tests 和 implementation record，形成 wrapper implementation commit；
3. wrapper implementation commit 中 tracked authorization 必须仍为关闭；
4. 独立 check 证明默认 CLI inert、result 不存在且 final probe 为零；
5. 新建 source-freeze anchor commit，只允许回填 protocol/wrapper commit 常量并解锁唯一 owner；
6. source-freeze commit 不得修改 candidate、fixture、evaluator、metric、gate、bootstrap 或 threshold；
7. source-freeze commit 成为唯一命令的 `<TRACKED_SOURCE_COMMIT>`；
8. 从该 commit 的 clean HEAD 进入唯一一次 tracked selection execution；
9. result artifact、只读 regression 和独立结果记录在执行后另行提交；
10. 禁止为获得不同结果而修改代码或重新执行同一 tracked selection。

建议 wrapper owner 固定为：

```text
qq_hermes_bridge/language_realization_factorial_selection.py
```

Wrapper 只能调用 Phase-15C 的 `run_source_bound_selection()`，不得复制 scoring 或 gate 逻辑。

## Source HEAD、祖先和 blob cleanliness

任何 research input path 构造或探测之前，wrapper 必须按顺序验证：

1. `--source-commit` 是精确 40 位小写十六进制 commit；
2. repository HEAD 与 `--source-commit` 完全相等；
3. Phase-15B freeze commit 是 HEAD ancestor；
4. Phase-15C implementation commit 是 HEAD ancestor；
5. reviewed source anchor `24d315334059273543442d9fb13a63487761a1da` 是 HEAD ancestor；
6. Phase-15D protocol commit 是 HEAD ancestor；
7. wrapper implementation commit 是 HEAD ancestor；
8. source-bound working-tree files 与 HEAD blobs 逐字节相等；
9. manifest、development、selection 的工作树 bytes 与 HEAD blobs 相等；
10. source-bound scope 没有 staged、unstaged、untracked alias 或 path replacement。

Source-bound allowlist 固定为：

- `qq_hermes_bridge/language_realization_factorial_fixture.py`；
- `qq_hermes_bridge/language_realization_factorial_study.py`；
- `qq_hermes_bridge/language_realization_factorial_selection.py`；
- `tests/fixtures/language_realization_factorial_manifest.json`；
- `tests/fixtures/language_realization_factorial_development.json`；
- `tests/fixtures/language_realization_factorial_selection.json`。

Blob cleanliness 验证不得扩大为读取 final fixture，也不得通过全目录扫描间接探测 final。

Git identity 验证应复用 Phase-15C 的 direct commit/tree/blob reader，不调用 subprocess。

无关用户脏路径不进入 allowlist、不被修改，也不应阻断 related-scope cleanliness。

## 输入读取顺序与 exact identity

Source 验证完成后，读取顺序固定为 manifest、development、selection。

Manifest 必须 canonical、schema 精确，且 SHA-256 等于冻结 manifest hash。

Development 必须 canonical、schema 精确，且 SHA-256 等于冻结 development hash。

Selection 必须 canonical、schema 精确，且 SHA-256 等于冻结 selection hash。

Development 与 selection 的 template、wording、semantic fingerprints 必须重新验证互斥。

Manifest 中的 final metadata 只作为 Phase-15B freeze identity 被验证。

读取 manifest 的 final metadata 不等于授权读取 final partition，也不得触发 final path materialization。

## Final 零访问边界

Tracked wrapper API 和 CLI 均不得接受 final path、partition、hash 或 override 参数。

整个 selection 过程的 final path/fixture 操作计数必须分别为：

- path construction：`0`；
- `stat`/`lstat`/`exists`/`resolve`：`0`；
- `open`：`0`；
- `read`/`read_bytes`：`0`；
- fixture SHA-256：`0`；
- UTF-8 decode：`0`；
- JSON decode：`0`。

Hostile alias 必须在字符串 allowlist 层拒绝，不得先构造 `Path` 再拒绝。

Tests 必须用 probe spies 证明 final 相关 path/file/hash/decode owner 均未被调用。

## 固定输出 artifact

唯一 output path 固定为：

```text
tests/fixtures/language_realization_factorial_selection_result.json
```

CLI 不接受 `--output` override。

执行前目标必须不存在；存在、symlink、hardlink、symlinked parent 或 racing target 均 fail closed。

输出必须是 repository-root anchored regular file、single link、mode `0600`。

写入必须同目录 temporary、single write、fsync、no-replace atomic publish，并复核最终 bytes/mode/inode。

绝不覆盖已有文件；失败清理只能删除本次创建且 inode identity 匹配的 temporary/output。

`0640` 不用于本阶段；本协议选择更窄的 `0600` private aggregate evidence。

## Canonical aggregate-only envelope

Wrapper 输出外层 schema 固定为 `language-realization-factorial-selection-v1`。

允许字段仅包括：

- schema version、status、evidence kind；
- source/protocol/fixture/evaluator/wrapper commit anchors；
- manifest/development/selection SHA-256；
- nested Phase-15C aggregate result；
- nested byte count、SHA-256 和 replay signature；
- condition、metric、contrast、gate 固定顺序；
- case/group/session/silence aggregate counts；
- condition aggregate means/applicable counts/hard-failure counts；
- 四个 contrast point 和两级 bootstrap intervals；
- 12 个 gate booleans、`passed` 和执行计数；
- aggregate privacy 与 zero/false boundaries；
- outer replay signature。

禁止 case/group/session ID、context、candidate reply、fact strings、echo phrase、speaker token、
prompt、URL、private path、环境值、逐案例 score 或 bootstrap draw trace。

Canonical JSON 固定为 UTF-8、sorted keys、compact separators、`allow_nan=false`、结尾单换行。

Outer replay signature 必须使用独立 domain separation，并在移除 signature 字段后重算。

完整 artifact SHA-256 在写后重算并打印到 content-free CLI summary，不自包含于 payload。

Wrapper 必须重新构造 expected nested evidence并做 deep exact comparison；
同步改 gate 后重签仍应失败。

## 唯一命令与执行计数

Source-freeze anchor 提交完成后，唯一 tracked command 固定为：

```bash
./venv/bin/python -m qq_hermes_bridge.language_realization_factorial_selection \
  --execute \
  --source-commit <TRACKED_SOURCE_COMMIT>
```

禁止额外 seed、partition、condition、metric、threshold、worker、timeout、output 或 final 参数。

进入 Phase-15C exact selection owner 后，`tracked_selection_execution_count` 必须精确为 `1`。

Import、default CLI、help、tests 和 source preflight 均不得增加该计数。

Gate pass 时 status 固定为 `selection_mechanics_passed`，CLI exit `0`。

Gate fail 时 status 固定为 `selection_mechanics_failed`，artifact 仍写入，CLI exit `1`。

参数/source/pre-probe failure 使用 content-free status，CLI exit `2`，不得伪造 tracked result。

一旦 exact selection owner 已进入，无论通过、门禁失败或执行错误，都不得第二次进入。

## 失败保留与禁止后验修改

12 gates 中任一 false 时，完整 aggregate artifact、hash、signature 和 false gate 必须保留。

禁止只保留有利 condition、只报告 point estimate 或删除不利 interval。

禁止在看到 selection 后修改：

- authored candidates 或 target contracts；
- evaluator 或 metric family；
- factor contrast；
- gate 名称、顺序、阈值或合取规则；
- bootstrap unit、draws、seed 或 percentile；
- manifest/development/selection fixture；
- final fixture、final metadata 或 final gate。

进程/资源异常若已进入 exact owner，应保留 content-free failure record 和执行计数 `1`，并停止。

## External 与隐私计数

以下 aggregate counts 必须全部为 `0`：

- `external_calls`；
- `runtime_calls`；
- `model_calls`；
- `search_calls`；
- `qq_calls`；
- `network_calls`；
- `final_partition_access_count`。

`real_chat_used=false`、`human_preference_evidence=false`、`runtime_integration=false`。

不得读取 `.env`、日志、数据库、groups、style profile、真实聊天、模型输出或用户记忆。

不得启动 thread、process、subprocess、provider、OCR、OneBot、QQ 或 network owner。

## 执行前测试与审计

Wrapper implementation 阶段的 tests 不得调用 tracked success owner或创建 result artifact。

必须覆盖：

- exact commit/hash/path/order constants；
- default CLI inert 和 authorization lock；
- wrong/non-HEAD/non-ancestor/dirty source pre-probe；
- HEAD blob mismatch 和 untracked alias refusal；
- manifest/development/selection exact hash 与 canonical validation；
- final alias lexical rejection及全部 final probe spies 为零；
- nested canonical hash/signature/deep mechanics equality；
- 12 gate order/status/pass/fail arithmetic；
- `0600`、no overwrite、symlink/hardlink/race/short-write；
- aggregate privacy hostile mutations；
- import/runtime/model/search/QQ/network/external isolation；
- result artifact 在 implementation/source-freeze 阶段不存在。

独立 check 必须记录 focused tests、compile、Trellis validate、diff check 和 related-scope cleanliness。

不得运行会读取 final fixture bytes 的 fixture/hash regression；需要时必须显式 deselect 并记录。

## 结果阶段与下一门禁

唯一执行后立即记录 artifact path、mode、byte count、SHA-256、replay signature、source commit、
status、12 gates、主要 contrasts/intervals、execution count 和 zero-call/final counts。

随后新增只读 result regression；该 regression 只读 aggregate result，不得再次调用 tracked runner。

若且仅若 12/12 gates 全部通过，且 passing result/evidence commit 已独立提交，才允许新建
Phase-15E final protocol。

若任一 gate 失败，Phase-15E 和全部 final access 立即停止；负结果仍是任务的有效研究证据。

Selection pass 也不直接授权 final evaluator、human blind review、runtime integration 或 production change。

## 回滚

执行前回滚：删除未提交 wrapper/test 增量，保持 Phase-15C owner locked，回到 reviewed anchor
`24d315334059273543442d9fb13a63487761a1da`。

执行后不得通过回滚删除不利 result；只允许在审计记录中标记失败并停止下一阶段。

没有数据库、migration、runtime config、deployment 或真实数据需要恢复。

## 解释边界与已知限制

这些 candidates 是 invented、researcher-authored mechanics，不是模型输出。

确定性 evaluator 分数不是 human preference、自然度真值或群体接受度。

四个 synthetic groups 的 bootstrap interval 不是现实群体的外部不确定性估计。

LM exact echo-prefix control 不覆盖语义改写、身份模仿或长期风格学习的全部风险。

即使 selection 通过，也只能表述为冻结 evaluator 在冻结 authored benchmark 上恢复了预注册
机械方向。

不得表述为真人更喜欢 L11、模型会生成 L11、runtime 已改善、生产回复更自然或跨群泛化
成立。

Phase-15D protocol freeze commit：
`44cc1b5bbfe2e85bfea1889c3a77ab93ce1b0916`。

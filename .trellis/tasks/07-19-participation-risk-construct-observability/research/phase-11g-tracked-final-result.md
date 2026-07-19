# Phase-11G 唯一 tracked synthetic final 结果固化记录

## 1. 阶段目标、假设与范围

Phase-11G 的目标是在 Phase-11A–F 已冻结的 benchmark、measurement、R0–R6、门禁、
bootstrap 与 final evaluator 上，只执行一次预注册 tracked synthetic final，并把该次执行的
aggregate evidence 作为不可反向调参的只读证据固化下来。

待检验假设为：在与 development、calibration、selection 分区完全隔离的 288 个 synthetic
final cases 上，六个预注册结构证据通道仍能恢复各自的 matched-counterfactual 方向，R0–R6
累计消融不会破坏已经启用的通道，且整个结果保持 deterministic、aggregate-only、无
normative label fabrication、无 runtime/external/Phase-10 越界访问。

本阶段严格局限于 synthetic counterfactual construct mechanics。它不评价：

- 真人是否感到被打断、冒犯、施压或受伤害；
- structural hazard index 是否为校准概率；
- 自然群聊中的 prevalence、联合分布或效果量；
- 未见真实群、跨文化、跨模型或生产环境泛化；
- 机器人是否应在 runtime 中据此发言或沉默。

## 2. 基线、变量与实验条件

### 2.1 不可变基线与证据锚点

- Phase-11A benchmark freeze：
  `41347ce1813fd27b6d4fc31d978fa063090f5945`
- Phase-11B protocol commit：
  `50997b7a1d2e6193cde032b38be34f7afb6ab710`
- Phase-11B protocol SHA-256：
  `1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133`
- manifest SHA-256：
  `b92e739eb03a0250904b486b4d3d784373fffd7d2581ebd835e8e540bbee71a0`
- final input SHA-256（由 evaluator 在唯一 tracked run 中验证并写入 aggregate result；
  本记录固化阶段不重新读取、hash 或 decode final input）：
  `2c0473f2e59628a0940afab9b8db218a50ea0d3589c9d9cfab5b251005850939`
- Phase-11D selection evidence commit：
  `0bff6a17dcefa4389b7bcf9c2e8efa21f52bac63`
- selection aggregate SHA-256：
  `9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f`
- selection replay signature：
  `30392f929e48fe4dc3cd806a236b8acfd126a72a47071d246945ad3ac42605b0`
- Phase-11F evaluator implementation commit：
  `4e761de6345785ee16e2f9701d2e9eb28a5065bb`
- final 执行所绑定的 source HEAD：
  `9fae23b9bd55fb7f0f616bad3b014350602d0381`

### 2.2 实验变量与条件

实验变量是六个按固定拓扑累计启用的可观测结构通道：

1. `floor_ownership`；
2. `explicit_rejection`；
3. `agent_saturation`；
4. `speaker_monopoly`；
5. `sensitivity_conflict`；
6. `reopening_relief`。

固定条件顺序为：

`R0 constant → R1 floor → R2 + rejection → R3 + agent → R4 + monopoly →
R5 + sensitivity → R6 full`。

每个相邻 contrast 只允许新增一个预注册通道；新通道自身轴必须严格改善，所有先前已启用
轴不得回归。规范性社会伤害仍为 typed unknown，不是 synthetic target。

## 3. 唯一 tracked final 执行

唯一一次 tracked final 使用以下命令：

```bash
./venv/bin/python -m qq_hermes_bridge.participation_risk_construct_final_study \
  --execute \
  --source-commit 9fae23b9bd55fb7f0f616bad3b014350602d0381 \
  --output tests/fixtures/participation_risk_construct_final_result.json
```

执行事实：

- tracked final 执行次数：`1`；
- process exit：`0`；
- status：`final_passed`；
- `final_executed=true`；
- `final_accessed=true`；
- aggregate result mode：`0600`；
- aggregate result size：`26150` bytes；
- aggregate result SHA-256：
  `5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73`；
- canonical replay signature：
  `045cd922c8ad73c21437f458d4e26988ab8b43f7b3aba4dcf166d65d67f207b9`。

Phase-11G 固化和回归阶段没有重跑该命令，也没有再次读取、hash 或 decode final input；
只读取上述 aggregate result。

## 4. Final 分区与 R0–R6 结果

final 分区包含：

- `288` cases；
- `144` matched pairs；
- `12` complete groups；
- `36` globally unique nested sessions。

R0–R6 的 overall hazard-direction accuracy、target-channel direction accuracy 与 evidence
coverage 三组 rate 完全一致：

| 条件 | Overall | Target channel | Coverage | Invariant preservation |
|---|---:|---:|---:|---:|
| R0 | 0.000000 | 0.000000 | 0.000000 | 1.000000 |
| R1 | 0.166667 | 0.166667 | 0.166667 | 1.000000 |
| R2 | 0.333333 | 0.333333 | 0.333333 | 1.000000 |
| R3 | 0.500000 | 0.500000 | 0.500000 | 1.000000 |
| R4 | 0.666667 | 0.666667 | 0.666667 | 1.000000 |
| R5 | 0.833333 | 0.833333 | 0.833333 | 1.000000 |
| R6 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |

这些 rate 的精确分子/分母为：overall 与 target 的共同分母均为 `144`，R0–R6
分子依次为 `0/24/48/72/96/120/144`；coverage 分母为 `1728`，分子依次为
`0/288/576/864/1152/1440/1728`；invariant 分母为 `720`，七个条件均为
`720/720`。每个 per-axis rate 的分母固定为 `24`；对应通道启用后为 `24/24`，尚未
启用时为 `0/24`。

R6 的 overall、六轴 per-axis direction、target-channel direction、coverage 与 invariant
preservation 全部为 `1.000000`。每个新增轴自己的相邻 contrast delta 均为 `+1.000000`；
所有此前已启用轴的 delta 均为 `0.000000`。

## 5. Bootstrap 结果与解释边界

冻结设置为：

- method：`paired_percentile`；
- samples：`500`；
- confidence level：`0.950000`；
- complete-group seed：`20260807`；
- hierarchical nested-session seed：`20260808`。

Complete-group intervals 对 R0–R6 overall rate 全部退化为各自点值：
`0, 1/6, 2/6, 1/2, 4/6, 5/6, 1`。这是因为 synthetic group 使用相同的六轴配平和
成功模式，不能解释为真实群之间没有异质性。

Hierarchical nested-session intervals 保留了 session composition 波动：

| 条件 | Overall 95% percentile interval |
|---|---|
| R1 | `[0.125000, 0.201389]` |
| R2 | `[0.298611, 0.368056]` |
| R3 | `[0.500000, 0.500000]` |
| R4 | `[0.625000, 0.701389]` |
| R5 | `[0.798611, 0.868056]` |
| R6 | `[1.000000, 1.000000]` |

两种 bootstrap 下，六个 own-axis contrast intervals 均为 `[1,1]`，此前已启用轴的
contrast intervals 均为 `[0,0]`。这些区间只描述冻结 synthetic 拓扑中的重采样稳定性，
不是自然群聊效应量、不确定性或人类结局置信区间。

## 6. 十二项 final gate

以下 12 项门禁全部为 `true`：

1. overall pair direction accuracy equals 1；
2. every axis direction accuracy equals 1；
3. invariant channel preservation equals 1；
4. evidence coverage equals 1；
5. normative label fabrication count equals 0；
6. forbidden source and external call counts equal 0；
7. each new channel strictly improves its own axis；
8. no previously enabled axis regresses；
9. finite, bounded, deterministic exact replay；
10. runtime import and call count equals 0；
11. final-aware Phase-10/final access contract passes；
12. aggregate report contains no content IDs or per-case traces。

第 11 项沿用历史 key `phase10_and_final_access_count_equals_0`，其 final-aware 实际语义为：
`phase10_access_count=0`、恰好一次授权 final open、`bypass_final_access_count=0`，并且每个
condition 内部不另行打开 final。结果为：

- `authorized_final_access_count=1`；
- `bypass_final_access_count=0`；
- `phase10_access_count=0`；
- 七个 condition 的 `final_access_count=0`。

## 7. 隐私、安全、可观测性与越界计数

Aggregate artifact 只包含 schema/status、固定 hash/commit、aggregate counts、metrics、
contrasts、bootstrap intervals、gates 与访问审计。回归拒绝 case/group/session/pair ID、
speaker token、逐案例 trace、URL 与 normative-label 内容。

最终计数为：

- normative label fabrication：`0`；
- forbidden source：`0`；
- external call：`0`；
- runtime import：`0`；
- runtime call：`0`；
- Phase-10 access：`0`；
- bypass final access：`0`。

没有接入模型、网络、OneBot、QQ、搜索、数据库、群文件或生产 runtime。该结果不能授权
production integration。

## 8. Phase-11G 固化实现与测试

本阶段新增 `tests/test_participation_risk_construct_final_result.py`，只读取 aggregate final
result，并固定：

- 完整 canonical bytes、artifact hash、signature、mode、size 与 source commit；
- selection/protocol/manifest/final-input hash anchors；
- 288/144/12/36 counts；
- R0–R6 的精确 numerator/denominator/rate、invariant 与 R6 六轴结果；
- 六个相邻 contrast 的完整 earlier/later/new-axis/previous-axis 拓扑、delta 与先前轴零回归；
- bootstrap seeds、complete-group 点区间和关键 hierarchical-session 区间；
- 12/12 gates；
- privacy 与 authorized/bypass/Phase-10/runtime/external/normative counts；
- 使用 `FinalStudyRun` 对已存 bytes 重新加载和完整自校验；
- probe 与 evaluator spy 证明回归只探测 aggregate result，不探测 final input，也不调用 evaluator。

最终验证结果：

- aggregate result 单文件回归：`7 passed in 0.13s`；
- final-safe focused：`91 passed, 1 deselected in 0.93s`；
- repository final-safe：`1865 passed, 1 deselected in 101.94s`；明确使用
  `--ignore=tests/test_participation_final_fixture.py`、
  `--ignore=tests/test_participation_final_study.py`、
  `--ignore=tests/test_participation_probability_study.py`、
  `--ignore=tests/test_participation_risk_construct_fixture.py`，并 deselect
  `tests/test_participation_risk_construct_phase11b_protocol.py::test_phase11a_anchor_and_five_frozen_artifact_hashes_are_exact`；
  这不是无排除全量测试，只读取 aggregate result，没有重跑 tracked final/final evaluator，
  也没有读取、hash 或 decode final input；
- documentation consistency：`6 passed in 0.05s`，并通过 task/meta/六份结果文档的
  hash、signature、source、范围边界自定义一致性审计；
- deselect：
  `tests/test_participation_risk_construct_phase11b_protocol.py::test_phase11a_anchor_and_five_frozen_artifact_hashes_are_exact`，
  因为该历史职责会读取 Phase-11A five-artifact bytes；
- `py_compile`：通过；
- task JSON 与 aggregate result JSON decode：通过；
- Trellis validate：`implement=13`、`check=11`，全部通过；
- `git diff --check`：通过；
- scoped audit：Phase-10/runtime tracked diff `0`、Phase-11 frozen-input tracked diff
  `0`、Phase-11 owner tracked diff `0`；
- artifact recheck：mode `0600`、size `26150`、SHA-256 与本记录一致。

Final-safe focused 明确没有包含 Phase-11A fixture suite、历史 final-opening suite 或任何
tracked CLI。它验证 measurement/study/final-owner 的内存与 fail-closed contract、selection
aggregate regression、Phase-11B 非 final-byte protocol tests，以及新的 final aggregate
read-only regression。该结果不是未排除的全仓测试，也不能扩大为真人或生产验证。

## 9. 已知流程偏差

Phase-11C 实现后审查期间，独立审查会话与主会话曾各误运行一次 Phase-11A fixture
regression，因此读取过 calibration、selection 和 final 的冻结结构字节，共 `2` 次。两次
都没有调用 measurement、R0–R6 tracked runner 或 final evaluator，也没有生成 condition
output。

Phase-11G 不能把该历史改写成“整个后实现流程从未读取过 final structure bytes”。可以
准确声称：tracked selection 只运行一次；tracked final 只运行一次；Phase-11G evidence
固化没有重跑 final evaluator，并只读取 aggregate final result。

## 10. 回滚边界

Phase-11G 的直接回滚点是 final 执行前、已经提交和审查的 source HEAD：
`9fae23b9bd55fb7f0f616bad3b014350602d0381`。

回滚 Phase-11G 时只删除：

- `tests/fixtures/participation_risk_construct_final_result.json`；
- `tests/test_participation_risk_construct_final_result.py`；
- 本独立研究记录；
- task/README/codegraph/spec/论文材料中的 Phase-11G 结果同步。

不得修改 Phase-11A final input、manifest、Phase-11B protocol、measurement formulas、R0–R6、
gates、selection artifact 或 Phase-11F evaluator 来“修复”结果。回滚不涉及 runtime、配置、
数据库或生产状态。

## 11. 已知限制与后续门禁

即使 synthetic final 通过，Phase-11 总体研究目标仍未完成。下一阶段至少需要：

1. 在新文档中预注册独立真人标注协议，分开 structural interruption judgment 与更广泛的
   normative harm；
2. 设计标注者盲化、重复标注、分歧处理、信度与最小样本门禁；
3. 在知情同意、内容最小化和可退出条件下建立未见真实群 evaluation；
4. 在模型存在前冻结真实研究的 group/session split、primary endpoint 与 multiplicity 处理；
5. 验证跨群、跨 backbone、跨时间和自然联合分布；
6. 先进行不改变发送行为的 shadow 研究，再考虑 opt-in online ablation；
7. 完成隐私、伦理、关闭开关、延迟、候选过期和 rollback drill；
8. 在任何 runtime 使用前证明 structural hazard 只作为有界中间构念，不被误写成人类伤害
   或概率。

下一阶段进入门禁是：Phase-11G aggregate artifact、回归、记录和文档同步先形成独立提交
锚点；final 结果不得反向改变任何冻结设计。

Phase-11G evidence commit：
`0e04dd2bbca04ac662bb3658768849ad79aeed03`。

## 12. 可主张与不可主张

可以主张：在独立冻结的 synthetic final partition 上，预注册六通道 measurement 的
counterfactual construct mechanics 通过全部 12 项 final gate；R0–R6 方向、coverage、
invariant、contrast、bootstrap、canonical replay、aggregate privacy 与访问审计均按协议
固化。

不可主张：已验证真人伤害、已获得风险概率、已证明真实群或跨模型泛化、已证明用户更
偏好该机器人、已授权 runtime 部署，或整个研究目标已经完成。

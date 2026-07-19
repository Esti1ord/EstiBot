# Phase-14B 离线完整群功效仿真实现

## 阶段定位

本阶段按已经提交的 Phase-14A 协议实现离线仿真核心和 focused tests。它只使用完全虚构的规划
参数，不读取真实 pilot、聊天、consent、日志、`.env`、群文件或运行时状态。本阶段没有执行或
保留唯一 tracked P0～P6 canonical rehearsal，也没有产生最终样本量建议。

协议锚点：
`91be4be6bc00ce021831cd45d5912a21806187b8`。

该锚点先于本阶段代码。后续 tracked rehearsal 必须另写 Phase-14C 协议并绑定一个已经提交的
source，不能把开发测试或性能探针改名为 tracked evidence。

## 实现内容

新增：

- `qq_hermes_bridge/participation_power.py`；
- `tests/test_participation_power.py`。

核心模块为 standard-library-only，不导入 runtime、bridge、model、search、provider、OneBot 或
QQ owner。它实现：

1. immutable `PlanningScenario`、`PowerProtocol`、`MethodCounts`、typed metric/interval 和 run
   contracts；
2. 精确 P0～P6、完整群 grid、400 simulation replicates、300 group-bootstrap draws 与固定 seeds；
3. SHA-256 派生的 condition/group-count/replicate/group 与 bootstrap seed；
4. group/session 两层 Beta cluster rate；
5. baseline→challenger 最小 paired flip，而不是把两个方法当独立样本；
6. group 内完整 session/window 聚合和 complete-group bootstrap；
7. precision superiority、0.08 meaningful delta、recall non-inferiority、recall floor、high-risk
   reduction 和 defined-denominator 联合门禁；
8. always-silent 和 null condition 的显式失败路径；
9. condition × group-count aggregate、Monte Carlo SE 和 typed `not_reached` recommendation；
10. canonical JSON、SHA-256、domain-separated replay signature 和 re-sign self-check；
11. aggregate privacy walker；
12. private `0600` atomic output、symlink/hardlink/非普通文件拒绝；
13. 默认 inert、必须显式 `--execute-invented-planning` 的 CLI。

## 关键设计决定

### 完整群是唯一 bootstrap unit

仿真先把窗口累积为每个 group 的 paired confusion counts。Bootstrap draw 只能抽完整 group，
不会对消息或 session 单独采样。测试通过替换 aggregate owner，证明每个 draw 的输入长度始终等于
group count。

### 保留方法配对

Challenger decision 从同一 window 的 baseline decision 做最小翻转：目标率上升时只翻 baseline
negative，下降时只翻 baseline positive。P6 目标率与 baseline 相同，因此 paired decisions 逐组
完全相同。P5 的 target recall/FPR 为端点 0，显式覆盖 cluster variation，确保 always-silent
真正不产生 speak。

### Undefined 不变成零

无 predicted speak、无 gold speak 或无 high-risk silence 时返回 typed `not_applicable`。联合推进
要求 baseline/challenger precision denominator 均定义，因此 always-silent 不能凭表面 precision
通过。

### Recommendation 只是规划状态

只有某个 group count 的 joint advancement power 达到 0.80 才输出数值 group count，否则为
`not_reached / null`。即使达到，也只能解释为 P0～P6 invented assumption 下的 planning threshold，
不能授权真人研究或替代 pilot 参数。

### Canonical 与开发 override 分离

`PowerProtocol()` 固定 Phase-14A 全参数；测试可以显式构造较小 protocol 以验证数学、重放和
安全边界，但 `is_canonical` 只接受冻结完整值。后续 tracked wrapper 必须拒绝 override。

## 测试与开发验证

Focused：

```text
24 passed
```

覆盖：

- canonical protocol/P0～P6 精确值；
- bool-as-int、越界概率、退化 ICC、非法 condition 和 interval 拒绝；
- typed missing 和已知 precision/recall/high-risk rate；
- 冻结 percentile 线性插值；
- SHA-256 seed 和 Beta draw 重放；
- paired flip 相等率和 0/1 端点；
- group/replicate exact replay；
- complete-group bootstrap；
- P5 always-silent recall/denominator guard；
- P6 paired identity 与零 advancement；
- aggregate-only summary；
- payload forgery；
- `0600` atomic output 与 symlink 拒绝；
- CLI pre-execution inert；
- runtime/external import isolation。

### 独立检查修复

独立检查确认 Beta ICC 参数化、paired flip 边际方向和 complete-group bootstrap 主路径符合冻结
协议，同时修复三项证据边界：

1. mechanical gates 现在逐值绑定完整 P0～P6 assumptions、condition order 和每个 condition 的
   完整 group grid，而不只检查 condition ID；
2. `PowerPlanningRun` 重建 protocol，并校验 group summary 的计数/比率/Monte Carlo SE、undefined
   计数、recommendation 和 mechanical gates 派生一致性；新增同步重签数值篡改拒绝测试；
3. Phase-14B CLI 即使收到 execute/output 也返回 `canonical_rehearsal_not_authorized`，确保
   Phase-14C 协议提交前不能执行 full canonical P0～P6。
4. 任一 group-bootstrap draw 的 precision 或 recall 未定义时，完整 interval 保持 typed
   `not_applicable` 并使相应门禁失败，不能丢弃 missing draw 后只对剩余样本构造区间。

开发小 protocol 在 artifact 内会明确标记 `development_override=true`、
`canonical_configuration=false` 和 `invented_development_override_only`；自定义 scenario override
被拒绝。

Compile：`participation_power.py` 与 focused test 通过 `py_compile`。

### 明确公开的开发性能探针

为了确认 full protocol 不会因明显性能问题无法执行，开发阶段在未生成 artifact 的 in-memory
路径上运行了一次缩小 probe：仅 P0、20 groups、20 replicates、30 bootstrap draws。结果打印了
joint advancement power `0.5`，wall time 约 `0.10s`，max RSS `18604 KB`。

该值不是 tracked result、不是稳定功效估计，也不能用于修改 P0、group grid、400/300、门禁或
seed。Phase-14C 必须公开这一先验查看，唯一 canonical rehearsal 无论 pass/fail 都要保留。

## 隐私、安全与零调用边界

- 无 filesystem research input；
- 无真实 participant/group/session/window token；
- 无 chat、message、reply、prompt、URL、search evidence 或私有路径；
- 无外部、网络、runtime、模型、搜索、QQ 调用；
- CLI 默认不执行，且未执行 canonical CLI；
- writer 只负责显式输出，不扫描输入；
- aggregate privacy 检查拒绝内容型字段和 URL/路径形态字符串；
- 本模块未被 runtime 导入。

## 已知限制

1. Beta 两层生成是规划模型，不是对真实自然流量的拟合；
2. paired flip 保留强配对，但不覆盖全部方法误差相关结构；
3. 固定 4 sessions × 24 windows 只是 invented design；
4. 当前没有 pilot ICC、missingness、exclusion、base-rate drift 或群异质性估计；
5. high-risk false-speak gate 当前使用 point relative reduction，不是独立校准概率；
6. canonical 400×300 P0～P6 尚未执行；
7. SHA-256/replay 证明字节一致性，不证明统计模型或伦理有效性；
8. 本阶段不提供真实 sample-size recommendation。
9. 无密钥 replay signature 不能认证恶意作者；Phase-14C/D 仍需绑定 source、固定 output 并 pin
   完整 retained bytes/hash。
10. Full canonical 预计涉及 2,800 simulated datasets、840,000 bootstrap draws、约 6,384 万次
    整群抽样累积和约 2,043 万 simulated windows，纯 Python 唯一执行可能达到分钟级。

全仓回归：`2042 passed in 112.22s`。该命令没有执行 canonical power rehearsal，也没有生成
power artifact。

## 下一阶段门禁

Phase-14C 必须先冻结：

- tracked wrapper/source/output identity；
- exact full canonical command；
- no-override 和一次执行合同；
- artifact 外层 schema、hash/signature 和 zero fields；
- 如何解释 pass、fail、`not_reached` 和数值 recommendation；
- 只读 regression 与回滚边界。

Phase-14C 提交前不得执行完整 canonical P0～P6 rehearsal。

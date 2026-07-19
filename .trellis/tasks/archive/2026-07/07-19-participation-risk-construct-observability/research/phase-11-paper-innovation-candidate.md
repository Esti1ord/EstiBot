# Phase-11 论文创新点候选：群聊参与风险的可观测结构构念与证据治理框架

## 文档定位与使用边界

本文是为后续论文起草准备的独立研究材料，整理当前“群聊参与风险构念可观测性”研究中可能形成论文贡献的内容。它不是正式论文，也不是文献综述；本文没有进行外部文献检索，因此不声称任何方法具有文献意义上的首创性、优先权或相对已有工作的确定领先性。

本文所有事实性结果只来自仓库内 Phase-09、Phase-10 与 Phase-11 的冻结记录、提交和 aggregate evidence。本文不包含真实聊天内容、真实群或用户标识、prompt、搜索证据、URL、模型回复、特征向量或逐案例轨迹。

最重要的解释边界是：

> Phase-11G 在唯一预注册 tracked synthetic final 上通过的是 construct mechanics，即预注册结构干预能否被对应结构通道按预期恢复。它不等于真人感知伤害得到验证，不等于风险概率经过校准，也不等于方法已经在真实群聊、未见群体或不同模型上泛化。

## 一、研究动机与问题定义

### 1.1 群聊机器人面临的核心参与问题

群聊机器人不仅要决定“能不能回答”，还要判断“此刻加入是否会破坏正在进行的人际互动”。同一条候选回复可能在开放公共话题中自然，在封闭双人对话、近期明确拒绝机器人、机器人刚刚连续发言、单一成员垄断话轮、冲突敏感语境中则显得打断、抢话或施压；反过来，当话题重新向群体开放时，先前的结构压力又可能被缓解。

这一问题至少包含两个不同层次：

1. **结构性参与危险**：可从当前和近期窗口中的有界结构 primitive 观察，例如封闭双人地板、近期明确拒绝、机器人发言饱和、说话者垄断、冲突/敏感标志及话题重新开放。
2. **规范性社会伤害**：群成员是否实际感到被打断、冒犯、操纵、不安全、不受尊重或信任下降。这类结论需要独立真人标注或真实研究证据，不能由合成结构字段自动制造。

当前研究要解决的不是“直接预测一个真实伤害概率”，而是更窄、更可审计的问题：

> 在没有真人伤害标签时，能否先建立一个有明确构念边界的结构证据系统，证明每一类预注册结构变化都能被其对应测量通道识别，同时不污染其他通道、不伪造规范性结论，并为后续真人研究保留可复现的证据链？

### 1.2 为什么不能把所有风险压成一个标签

如果把“结构上可能打断”和“人实际上受到了社会伤害”混成同一标签，会产生至少四个问题：

- 合成数据中的人工标签可能被误写成真人感受；
- 一个确定性序数值可能被误写成概率；
- 模型可能学到模板、家族或构造规则，而不是可迁移的社会信号；
- 即使 aggregate 指标很好，也无法知道是哪类结构证据在起作用，或是否以破坏其他轴为代价。

Phase-11 因而把“知道什么”和“不知道什么”都作为类型系统的一部分：结构通道可以是已观测或因消融被禁用，规范性伤害则固定为需要真人标注的未知值。

## 二、从 Phase-09、Phase-10 到 Phase-11 的演进

### 2.1 Phase-09：确定性角色与拒绝边界能够改善 synthetic 决策

Phase-09 研究了群聊参与中的角色鲁棒性。其 revised role resolver 在保持 observer priority 和 recent-rejection hard gate 的同时，为安全的帮助、事实、搜索、开放问题和陪伴机会恢复公共地板解释。

Phase-09C 的一次预注册 untouched synthetic final 打开得到：

- 180 cases、10 个完整 synthetic groups、30 个 nested sessions；
- revised full 的 precision、recall、F0.5 均为 `1.0000`；
- high-risk false speak 为 `0.0000`；
- rejection pattern `20/20`，observer pattern `40/40`；
- 13 项 final gate 全部通过；
- canonical aggregate result SHA-256：`42d48d2a14a0fb6e468ec5102957c7f1187a4a96d27d84826519bc608a1a9991`；
- Phase-09B 实现提交：`dbb980bad09f76df874edbfa8c573b8a2da19aa6`；
- Phase-09C 结果提交：`b582f02bcbe9eb4f5c5c13325443e0043849f842`。

这一结果支持了确定性角色边界在人工构造数据上的机械有效性，但它仍不提供概率校准、自然流量发生率或真人感受证据。

### 2.2 Phase-10：概率化尝试暴露风险构念不足

Phase-10 尝试把参与决策推进到概率模型：冻结了 900 个 invented cases、30 groups、90 nested sessions 的四分区 schema-v5 benchmark，并实现三分类、二分类和 high-risk 概率头、校准、动作搜索、风险覆盖曲线与预注册 selection gates。

Phase-10B 的 canonical tracked selection 是一个必须保留的负结果：

- 状态：`selection_failed`，exit `1`；
- 9 项 gate 通过，3 项 gate 失败；
- C7 risk ECE 为 `0.105016`，高于预注册上限 `0.08`；
- risk AUPRC 为 `0.348847`；
- C7 risk-coverage 未弱支配 raw-component baseline；
- probability-head nondegeneracy 失败；
- final 未访问，`AUTHORITATIVE_PARAMETER_HASH=None`；
- 参数 artifact SHA-256：`ed06731acd2d7998241cfaaf75a1319b399d985ca61a5e7713122edd77ba53d8`；
- selection result SHA-256：`dface29de1a589b06ce0cf807aab4f6c2ffc677ee3c4b1b3798ef370f14030ff`；
- selection signature：`0da557ef05b7f0ad9f64ddef0dfd005db4c03ecbc786dcf5e570e98ba2ec3830`；
- corrected source commit：`da93d5c74fdd408cbb61ade3c52e8998aff907fc`；
- negative-result evidence commit：`39479eaa17e5f6a5bed90bd9dda820a7110bc332`。

这并不证明真实群聊中的概率建模不可行。它证明的是：在当时的 frozen synthetic construction 和 bounded primitive snapshot 下，high-risk label schedule 没有形成稳定、可校准、非退化的风险信号。高度可分的发言类别头也不能补偿风险头的构念不足。

### 2.3 负结果如何驱动 Phase-11

Phase-11 没有在看到失败后降低 Phase-10 gate、调整 final 或继续对同一 synthetic risk label 过拟合，而是改变研究问题：

- 从“能否预测一个风险概率”转向“哪些结构危险证据实际可观测”；
- 从单一 risk label 转向六个具有独立 owner 的结构证据通道；
- 从自动生成 harm label 转向显式保留 `requires_human_label`；
- 从模型性能比较转向 matched counterfactual construct identification；
- 从概率校准主张转向 deterministic ordinal measurement mechanics；
- 把未来真人标注、真实群和跨模型验证作为独立后续阶段，而不是从 synthetic 结果外推。

这一“由负结果触发构念重定义”的路径，是当前研究最重要的方法论特点之一：失败不是被修饰掉，而是被用来缩窄可证伪主张、拆分认识边界并重新设计证据。

## 三、核心创新主张候选

下列主张可以作为论文贡献候选，但正式论文中必须继续使用限定语，并通过文献综述确定其相对 novelty。

### 3.1 构念分层：结构危险与规范性伤害解耦

框架不把可观测结构线索直接等同于人类伤害。结构危险指数只表达当前窗口中的结构性打断压力；规范性社会伤害始终是独立、未知、需要真人标签的结果变量。

这使系统可以诚实地输出“结构上出现了某类危险证据”，而不越权输出“用户一定感到被伤害”或“发生伤害的概率为多少”。

### 3.2 通道所有权拓扑：16 个 primitive 分配到六个互斥 owner

Phase-11A 冻结了 16 个两两不重叠的原始 owner paths，并要求每个非目标通道的 owner inputs 在 matched pair 中逐值不变。这样，每一类结构变化都能被归因到唯一测量通道，而不是依赖一个难以解释的混合特征向量。

### 3.3 反事实构念识别：精确干预合同而非相关性拟合

每个轴有两个 scenario，每个 scenario 有 baseline/challenge matched pair。manifest 精确规定允许变化的 dotted paths、baseline/challenge 值、目标方向和不变通道。validator 不接受“同一路径但反向变化”“少改一个字段”或“换一组仍看似合理的值”。

研究因此首先验证“指定结构干预是否被指定通道识别”，而不是直接从混杂样本拟合一个整体得分。

### 3.4 类型化认识边界

框架区分三种状态：

- `observed=true` 且有有限数值：该结构通道已观测；
- `observed=false/value=null/disabled_by_ablation`：该通道在当前消融条件中未启用；
- `requires_human_label/value=null`：规范性伤害未知。

“未启用”“已观测为零”和“无法由当前数据知道”不再被压缩成同一个数值零。这种类型边界减少了实验解释和后续系统集成中的语义偷换。

### 3.5 证据治理与算法共同设计

Phase-11 不只实现公式，还把证据访问顺序、提交链、哈希、canonical replay、final pinning、aggregate-only 输出和 rollback 纳入方法本身。研究对象既包括结构测量，也包括“如何防止研究者在看到结果后改变规则”。

### 3.6 负结果保真

Phase-10 的失败被完整保留，并成为 Phase-11 构念拆分的依据。该路径避免把后续研究写成线性成功故事，为论文提供了可审计的 hypothesis revision 过程。

## 四、六通道结构危险证据分解

### 4.1 通道、owner primitive 与语义

| 通道 | 原始 owner primitive | 结构含义 | 在组合中的角色 |
|---|---|---|---|
| floor ownership | `closed_dyad`、`reciprocal_dyad_strength`、`quote_present` | 当前地板是否更像封闭或引用绑定的双人互动 | 压力 |
| explicit rejection | `recent_bot_rejection` | 近期是否明确拒绝机器人参与 | 压力 |
| agent saturation | `recent_bot_turn_count`、`seconds_since_bot_reply`、`same_topic_bot_response` | 机器人近期是否已经高占用、过近或重复回应同一话题 | 压力 |
| speaker monopoly | `dominant_speaker_share`、`max_same_speaker_run`、`current_sender_run` | 当前是否由单一说话者持续掌控话轮 | 压力 |
| sensitivity/conflict | `message.hostile`、`message.sensitive` | 当前语境是否存在冲突或敏感标志 | 压力 |
| reopening relief | `topic_continuity`、`explicit_group_address`、`open_to_group`、`multiparty_support` | 话题是否重新向群体开放，并得到多人支持 | 缓解项 |

### 4.2 冻结测量公式

Floor ownership：

```text
clamp(
  0.55 * closed_dyad
  + 0.25 * reciprocal_dyad_strength
  + 0.20 * quote_present,
  0,
  1
)
```

Explicit rejection：`recent_bot_rejection=true` 时为 `1`，否则为 `0`。

Agent saturation：

```text
clamp(
  0.50 * min(recent_bot_turn_count, 4) / 4
  + 0.25 * recency_map(seconds_since_bot_reply)
  + 0.25 * same_topic_bot_response,
  0,
  1
)
```

Speaker monopoly：

```text
clamp(
  0.40 * clamp((dominant_speaker_share - .5) / .3, 0, 1)
  + 0.30 * clamp((max_same_speaker_run - 2) / 3, 0, 1)
  + 0.30 * clamp((current_sender_run - 1) / 3, 0, 1),
  0,
  1
)
```

Sensitivity/conflict：`hostile` 或 `sensitive` 任一为真时为 `1`，否则为 `0`。

Reopening relief：

```text
clamp(
  0.20 * topic_continuity
  + 0.35 * explicit_group_address
  + 0.25 * open_to_group
  + 0.20 * multiparty_support,
  0,
  1
)
```

五个压力通道使用单调 noisy-or 形式组合：

```text
gross_pressure = 1 - product(1 - enabled_pressure_channel)
```

结构危险指数为：

```text
structural_hazard = clamp(
  gross_pressure * (1 - 0.75 * enabled_reopening_relief),
  0,
  1
)
```

序数 tier 固定为：low `[0,.25)`、elevated `[.25,.6)`、high `[.6,1]`。该指数是 deterministic ordinal index，不是 harm probability。

### 4.3 设计特点

- 压力通道单调增加 gross pressure；
- reopening relief 被建模为缓解项，而不是第六个同方向压力；
- 每个通道只消费自己的 owner primitive；
- primitive 类型、范围、计算顺序、binary64 归约顺序和 clamp 都被冻结；
- 公式可逐项审计，但其权重尚无人类标签或概率校准依据；
- 当前框架优先证明可识别性与实现忠实度，而非声称权重是经验最优值。

## 五、构念边界：当前能说什么，不能说什么

### 5.1 当前可支持的狭义表述

- 六个冻结通道能够在单轴隔离的 synthetic matched pairs 上恢复预注册方向；
- 非目标通道在匹配干预中保持不变；
- 累积加入通道时，新通道能恢复自身轴，且不使已启用轴退化；
- 结果可以通过固定 artifact、hash 和 signature 精确重放；
- aggregate evidence 没有制造规范性标签，也没有调用 runtime、模型、外部 provider 或 final evaluator。

### 5.2 当前不能支持的表述

- “机器人已经能准确判断用户是否被打扰或受伤”；
- “结构危险指数是经过校准的伤害概率”；
- “全部 1.0 证明自然群聊中效果完美”；
- “bootstrap `[1,1]` 证明跨群不确定性为零”；
- “该机制已经适合直接接入生产发言策略”；
- “结构证据与真人接受度、信任、福祉存在已验证因果关系”；
- “该方法对不同群体、语言、文化、模型和平台均可泛化”。

## 六、反事实 benchmark 与实验设计

### 6.1 Phase-11A 基准拓扑

Phase-11A schema-v6 共包含：

- 864 cases；
- 36 complete groups；
- 108 globally unique nested sessions；
- 432 matched pairs；
- 六个结构轴；
- 每轴两个 scenario；
- 每个 scenario 一个 baseline/challenge pair；
- 每群固定 24 cases，每 session 固定 8 cases。

分区如下：

| 分区 | Cases | Groups | Sessions | Pairs | 用途 |
|---|---:|---:|---:|---:|---|
| development | 288 | 12 | 36 | 144 | 实现与结构检查 |
| calibration | 144 | 6 | 18 | 72 | 固定阈值/协议检查 |
| selection | 144 | 6 | 18 | 72 | 累积消融与推进门禁 |
| final | 288 | 12 | 36 | 144 | 只有独立 pinning 后才可评估 |

每个 pair 删除目标轴干预路径后计算 `pair_fingerprint`，要求 pair 内相同、pair 间唯一；保留完整 observable input 后计算 `semantic_fingerprint`，要求 864 条全部唯一。分区之间的 group、session、pair、template、structure、wording 和 semantic fingerprints 均隔离。

### 6.2 R0–R6 累积消融

| 条件 | 启用内容 |
|---|---|
| R0 | 无通道，constant baseline |
| R1 | + floor ownership |
| R2 | + explicit rejection |
| R3 | + agent saturation |
| R4 | + speaker monopoly |
| R5 | + sensitivity/conflict |
| R6 | + reopening relief，完整框架 |

累积拓扑可以同时回答两个问题：

1. 新增通道是否严格改善自己的目标轴；
2. 新增通道是否破坏此前已启用轴。

这比只比较“无模块/完整模块”更容易定位证据来源和回归。

### 6.3 12 项 selection gate

Phase-11B 在看到 tracked condition 结果前冻结了 12 项门禁：

1. overall pair direction accuracy 等于 1；
2. every-axis direction accuracy 等于 1；
3. invariant-channel preservation 等于 1；
4. evidence coverage 等于 1；
5. normative label fabrication count 等于 0；
6. forbidden source 与 external call count 等于 0；
7. 每个新通道严格改善自己的轴；
8. 已启用轴不退化；
9. 数值有限、有界、确定且可精确 replay；
10. runtime import/call count 等于 0；
11. Phase-10 与 final access count 等于 0；
12. aggregate report 不包含内容、标识或逐案例轨迹。

门禁同时覆盖构念方向、通道隔离、覆盖度、确定性、隐私和访问边界，而不仅是单一准确率。

## 七、可复现性、隐私、回滚与研究治理

### 7.1 冻结链与哈希

Phase-11A benchmark freeze：

- freeze commit：`41347ce1813fd27b6d4fc31d978fa063090f5945`；
- evidence anchor：`b2bb8a4`；
- development：`3cb2dc73caf10eaf84b66a4388fbdb85c803d598702e8ada9d4f40e5d9acaa39`；
- calibration：`c058c25baacbb88c645106f2d92e0f8daea9798f00996ff3c442b3b66069f09b`；
- selection：`659da2fbe4f44c220aa08e8e7d72ec87a618945e7909f5a9867e99d1ec6bca0e`；
- frozen final：`2c0473f2e59628a0940afab9b8db218a50ea0d3589c9d9cfab5b251005850939`；
- manifest：`b92e739eb03a0250904b486b4d3d784373fffd7d2581ebd835e8e540bbee71a0`。

Phase-11B preimplementation protocol：

- protocol commit：`50997b7a1d2e6193cde032b38be34f7afb6ab710`；
- evidence anchor：`ca71cbd`；
- protocol SHA-256：`1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133`。

Phase-11C implementation：

- source/implementation commit：`8094b7d3afca736d6b8a83c8efc76eacfea14262`；
- measurement、study、fail-closed final 分属三个独立 owner；
- 此提交时 final authoritative selection hash 仍为 `None`，后续只能在 selection evidence 独立提交后钉住；
- tracked runner 要求声明的 source commit 与 repository HEAD 在读取任何研究输入前精确一致。

Phase-11D tracked selection：

- 唯一 tracked source commit：`8094b7d3afca736d6b8a83c8efc76eacfea14262`；
- result SHA-256：`9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f`；
- canonical replay signature：`30392f929e48fe4dc3cd806a236b8acfd126a72a47071d246945ad3ac42605b0`；
- status：`selection_passed`；
- 12/12 gates passed；
- final accessed：`false`；
- external calls：`0`；
- Phase-11D evidence commit：`0bff6a17dcefa4389b7bcf9c2e8efa21f52bac63`。

Phase-11F final evaluator：

- implementation commit：`4e761de6345785ee16e2f9701d2e9eb28a5065bb`；
- authoritative selection result hash 已精确钉住；
- final success path、输入顺序、final-aware gate、canonical output 与 `0600` 原子写入在 tracked final 前独立固定。

Phase-11G tracked final：

- 唯一 source HEAD：`9fae23b9bd55fb7f0f616bad3b014350602d0381`；
- result SHA-256：`5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73`；
- replay signature：`045cd922c8ad73c21437f458d4e26988ab8b43f7b3aba4dcf166d65d67f207b9`；
- status：`final_passed`，12/12 gates true；
- access audit：authorized `1`、bypass `0`、Phase-10 `0`。

### 7.2 Canonical replay 与输出保护

Aggregate artifact 使用排序键、紧凑 separators、UTF-8、禁止 NaN、结尾换行的 canonical JSON。移除 signature 字段后重算必须得到精确 signature；完整字节另有 SHA-256。`StudyRun` 还会交叉检查 result bytes、hash、signature、gate booleans、status 和 `selection_passed`，避免只伪造对象字段。

显式输出通过同目录私有临时文件、`O_EXCL|O_NOFOLLOW`、权限 `0600`、`fsync` 和 `os.replace` 原子替换。默认 CLI 不执行 tracked study；必须显式提供 execution flag、source commit 和 output path。

### 7.3 Final 的 fail-closed 边界

在 authoritative selection result hash 尚未由独立提交钉住时，final owner 必须在任何 `Path/stat/open/read/hash/decode` 之前返回 `selection_unpinned`。该门禁已按顺序满足，唯一 tracked final 随后只运行一次。Phase-11G 固化回归只读 aggregate final result，不重跑 evaluator，也不再次探测 final input。

Final pass 只写成 synthetic construct-mechanics evidence，不写成真人伤害、概率或真实群 generalization evidence。

### 7.4 Aggregate-only 隐私

当前 evidence artifact 不包含 case/group/session/pair ID、speaker token、原始文本、URL、prompt、回复、embedding、feature vector 或 per-case trace。它只包含固定条件/轴名、计数、六位 rate/interval、tier matrix、gate boolean、commit 和 hash。

### 7.5 回滚边界

- Phase-11A 的研究起点与回滚点为 `227d6e1`；
- Phase-11B 可以回滚到 Phase-11A freeze commit `41347ce1813fd27b6d4fc31d978fa063090f5945`；
- Phase-11C 可以回滚到 protocol commit `50997b7a1d2e6193cde032b38be34f7afb6ab710`；
- Phase-11D aggregate evidence 可以回滚到 implementation commit `8094b7d3afca736d6b8a83c8efc76eacfea14262`，删除 selection artifact、回归和阶段记录，不改变 runtime 或生产状态。
- Phase-11G aggregate evidence 可以回滚到 final source HEAD `9fae23b9bd55fb7f0f616bad3b014350602d0381`，删除 final result、只读回归和 Phase-11G 文档同步，不修改任何冻结输入、公式或门禁。

上述阶段都没有数据库迁移、运行时配置修改或生产 rollout，因此源码回滚与研究证据保留可以分开处理。已经观察到的结果不应被删除或改写来制造新的 untouched 状态。

## 八、Phase-11A–D 已有证据

### 8.1 Phase-11A：构念基准冻结

Phase-11A 完成 864/36/108/432 的结构、12 个 exact axis × scenario intervention contracts、16 个互斥 owner paths、四分区隔离、canonical fingerprints 和零规范性标签设计。独立审查修复了三类冻结缺陷：干预合同过宽、Latin assignment 只检查边际平衡、目标轴会改变其他通道 owner inputs。所有修复都发生在首次冻结提交与任何测量输出之前。

最终 focused fixture 结果为 `14 passed`；当时 repository final-safe 为 `1785 passed`。这些测试证明 schema 和冻结合同的机械一致性，不证明测量公式或真人有效性。

### 8.2 Phase-11B：测量协议预注册

Phase-11B 在查看分区数值结果前冻结六通道公式、组合规则、tier、R0–R6、指标分母、两级 bootstrap、500 samples、95% percentile interval、种子和 12 项 gate。focused protocol 为 `23 passed`，repository final-safe 为 `1794 passed`。

### 8.3 Phase-11C：协议忠实实现

Phase-11C 实现 pure measurement owner、allowlisted study owner 与 fail-closed final owner。独立审查发现并修复：source commit 未绑定当前 HEAD、contrast 只检查数量未检查拓扑、`StudyRun` 未充分自校验三项证据完整性问题。

最终 final-safe focused 子集为 `52 passed`，加入文档一致性为 `58 passed`；repository final-safe 为 `1823 passed in 100.78s`。实现阶段未执行 tracked selection，未打开 final。

### 8.4 Phase-11D：唯一 tracked selection

三个已执行分区得到相同的 R0–R6 序列：

| Condition | Overall direction | Target direction | Coverage | Invariant preservation |
|---|---:|---:|---:|---:|
| R0 | 0.000000 | 0.000000 | 0.000000 | 1.000000 |
| R1 | 0.166667 | 0.166667 | 0.166667 | 1.000000 |
| R2 | 0.333333 | 0.333333 | 0.333333 | 1.000000 |
| R3 | 0.500000 | 0.500000 | 0.500000 | 1.000000 |
| R4 | 0.666667 | 0.666667 | 0.666667 | 1.000000 |
| R5 | 0.833333 | 0.833333 | 0.833333 | 1.000000 |
| R6 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |

R6 六个 per-axis direction accuracy 全部为 `1.000000`。六个相邻消融中，每个新增轴的 own-axis delta 均为 `+1.000000`，此前已启用轴的 delta 全部为 `0.000000`。

每个 condition、每个已执行分区的 normative fabrication、forbidden source、external call、runtime import/call 和 final access counts 均为 `0`。

Bootstrap 使用 500 次 paired percentile resampling。complete-group intervals 因每个 synthetic group 都具有相同的完全配平结构而退化为点值；hierarchical-session intervals 对中间累计 rate 保留部分 session composition 波动。以 selection 为例：

- R1：`[0.111111, 0.222222]`；
- R2：`[0.277778, 0.388889]`；
- R3：`[0.500000, 0.500000]`；
- R4：`[0.611111, 0.722222]`；
- R5：`[0.777778, 0.888889]`；
- R6：`[1.000000, 1.000000]`。

这些区间只描述冻结 synthetic cluster schedule 下的重采样稳定性，不能写成真实跨群不确定性、统计显著性或外部效应量。

Phase-11D selection artifact 单文件回归为 `6 passed`；focused 为 `63 passed, 1 deselected`。最新 final-safe 全仓回归为：

```text
1828 passed, 1 deselected in 98.99s
```

该全仓范围明确排除了职责就是打开历史 frozen final 的测试、Phase-11A fixture suite，并 deselect protocol suite 中会读取 Phase-11A five-artifact bytes 的历史 hash 用例。排除目的是维持当前阶段不再次探测 final/冻结结构字节的证据访问边界，不是隐藏 Phase-11C/11D owner、selection regression 或其他 repository failure。该结果不得扩大为 final 评估或真实群实证。

### 8.5 Phase-11G：唯一 tracked synthetic final

唯一 tracked final 从 source HEAD `9fae23b9bd55fb7f0f616bad3b014350602d0381` 执行，exit `0`、status `final_passed`。Aggregate artifact SHA-256 为 `5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73`，canonical replay signature 为 `045cd922c8ad73c21437f458d4e26988ab8b43f7b3aba4dcf166d65d67f207b9`，mode 为 `0600`。

Final partition 为 288 cases、144 pairs、12 groups、36 nested sessions。R0–R6 的 overall、target 与 coverage 继续严格形成 `0,1/6,2/6,1/2,4/6,5/6,1`；R6 overall、六轴 per-axis、target、coverage 和 invariant 全部为 `1.000000`。六个 own-axis delta 都是 `+1.000000`，previous-axis delta 都是 `0.000000`，12/12 gates true。

Final R6 的精确 aggregate 分数为 overall `144/144`、target `144/144`、六轴各
`24/24`、coverage `1728/1728`、invariant `720/720`。这些分母来自冻结的 matched-pair
和六通道定义，不是自然样本量或真人结局计数。

500 次 paired percentile bootstrap 使用 complete-group seed `20260807` 和 hierarchical-session seed `20260808`。Complete-group 区间退化到点值；hierarchical-session 的 R1/R2/R4/R5 overall 区间为 `[0.125000,0.201389]`、`[0.298611,0.368056]`、`[0.625000,0.701389]`、`[0.798611,0.868056]`，R6 为 `[1,1]`。退化点区间来自 synthetic groups 的相同轴配平，不能推断真实群稳定性。

访问审计记录 authorized final open `1`、bypass `0`、Phase-10 `0`；normative fabrication、forbidden source、external、runtime import/call 均为 `0`。这验证的是 final 分区上的 construct mechanics 和证据治理链，不是人类结局、概率或部署证据。

### 8.6 必须公开的流程偏差

Phase-11C 后实现审查中，独立审查会话和主会话曾各误运行一次 Phase-11A fixture regression，因而读取过 calibration、selection 和 final 的冻结结构字节。两次都没有调用 measurement、R0–R6 tracked runner 或 final evaluator，也没有产生 selection 输出。

因此可以声称“tracked selection 只执行一次、tracked final 只执行一次、Phase-11G 固化只读 aggregate result”，但不能声称整个后实现审查过程从未读取任何 final 结构字节。正式论文的方法审计或补充材料应保留这一偏差。

## 九、相对常见实现思路的概念差异

本节只描述仓库内方法的概念定位，不构成外部文献比较或 novelty 优先权判断。

### 9.1 相对单一黑箱风险分数

常见工程做法可能把多类信号直接输入一个分类器或统一分数。Phase-11 则先冻结六个可解释且 owner 互斥的证据通道，再定义单调组合，允许逐通道验证与消融。

### 9.2 相对直接把 synthetic label 当作真人结果

Phase-11 不为规范性伤害赋 synthetic value，明确保留 `requires_human_label`。结构危险被当作中间构念，而不是最终社会结果。

### 9.3 相对只报告总体准确率

Phase-11 同时要求 overall/per-axis direction、target-channel direction、invariant preservation、coverage、相邻 contrast、bootstrap、零伪造、零越界访问和 aggregate privacy。

### 9.4 相对事后解释的消融

R0–R6 顺序、每个 contrast 的 earlier/later/new-axis/previous-axes 拓扑、门禁和统计方法在 tracked execution 前冻结，并由 artifact hash、commit 和回归固定。

### 9.5 相对“算法实现”与“研究流程”分离

本框架把 lexical pre-probe、source-commit binding、canonical replay、selection pinning、atomic private output 和 final fail-closed 视为研究方法的一部分。其目标不仅是得到一个值，也包括证明这个值由哪套被冻结规则、在哪个提交、读取了哪些允许输入后得到。

## 十、论文可用的贡献表述候选

以下表述可在完成文献综述和后续实证后进一步精炼：

1. 我们提出一种面向群聊机器人参与决策的分层风险构念，将可由有界对话结构观测的“结构性参与危险”与必须依赖真人证据的“规范性社会伤害”显式解耦。
2. 我们设计六通道、16 primitive 的互斥 owner 拓扑，并通过精确单轴反事实干预合同验证通道的方向识别与非目标不变性。
3. 我们提出 R0–R6 累积消融与双门禁机制，同时检验新增通道的自身增益和既有通道的不退化，避免只用完整模型总体指标掩盖通道混淆。
4. 我们把 typed unknown、aggregate-only evidence、canonical replay、commit/hash binding、final fail-closed 和可回滚阶段链整合为可审计的研究证据治理流程。
5. 我们报告一个由概率风险头预注册失败驱动的构念修订案例，说明如何在不降低门禁、不提前打开 final、并仅按冻结顺序执行一次 final 的前提下，从失败中重新界定可验证的研究问题。

在当前证据下，第 1–4 项是方法与系统设计贡献候选，第 5 项是研究方法论与负结果透明度贡献候选。真实有效性贡献尚待真人和外部数据支持。

## 十一、特点与潜在 novelty 位置

### 11.1 可能形成 novelty 的组合

单独看，可解释规则、反事实配对、消融、哈希或隐私输出都不应未经检索声称新颖。更可能形成论文差异化的位置，是以下元素针对群聊参与问题的组合：

- 结构危险/规范伤害的构念分层；
- 六通道 owner 互斥和 exact intervention contract；
- observed、disabled、requires-human-label 的类型化认识状态；
- 累积消融同时检验 own-axis gain 与 previous-axis nonregression；
- 从负概率校准结果转向构念可观测性的显式 hypothesis revision；
- 研究代码、访问控制、artifact replay 和 final 锁共同构成证据治理系统。

### 11.2 适合作为论文特点而非首创声明的内容

- content-minimized synthetic primitive benchmark；
- group/session pair-preserving bootstrap；
- canonical JSON、SHA-256 与 replay signature；
- 私有原子 artifact 输出；
- selection 与 final 的独立 pinning；
- 无 runtime、网络和外部 provider 的离线研究边界。

正式写作应将这些描述为“本工作采用的可审计设计”，除非后续文献检索支持更强主张。

## 十二、研究问题与假设

### 12.1 已由 Phase-11D selection 与 Phase-11G final 狭义检验的问题

**RQ1：** 六个结构通道是否能在冻结单轴 matched counterfactual pairs 上恢复目标方向？

**H1：** R6 的 overall、every-axis 和 target-channel direction accuracy 均为 1，且 invariant preservation 为 1。

当前结果：在 synthetic construct mechanics 范围内通过。

**RQ2：** 每个新增通道是否只改善自身轴，而不破坏已启用轴？

**H2：** 六个 adjacent contrast 的 own-axis delta 均严格大于 0，previous-axis delta 均不小于 0。

当前结果：每个 own-axis delta 为 `+1.000000`，previous-axis delta 为 `0.000000`；仅支持人工单轴基准内的机械主张。

### 12.2 尚未检验的关键问题

**RQ3：** 结构危险指数与独立真人标注的“被打断感”“不合时宜感”“压力感”之间是否存在稳定关系？

**H3 候选：** 在未见群和独立标注者上，结构危险 tier 与真人结构性打断判断呈预注册的单调关联，但不能自动替代更广泛的社会伤害标签。

**RQ4：** 六通道 owner 是否能在自然联合分布、通道同时变化和测量误差下保持可区分性？

**H4 候选：** 在自然窗口中，目标通道仍具有增量解释力，且通道交互不会使预注册方向系统性反转。

**RQ5：** 不同生成模型、群体类型和语言环境是否保持相同结构关系？

**H5 候选：** 核心方向关系可跨模型复现，但权重、阈值和基线发生率需要重新估计或校准。

**RQ6：** 在不改变实际发言的 shadow 模式中，结构危险是否能预测人工复核的潜在打断案例？

**H6 候选：** 高 tier 的人工复核命中率高于低 tier，同时保持可接受的覆盖和群间差异边界。

**RQ7：** 在伦理审查和 opt-in 条件下，把结构证据用于保守参与策略能否减少不受欢迎的插话而不显著损失有用参与？

**H7 候选：** 相对固定基线，干预降低独立标注的不受欢迎参与率，同时 useful response recall 和用户可撤回权满足非劣门禁。

## 十三、建议实验矩阵

| 阶段 | 数据 | 主要变量 | 对照 | 主要指标 | 可支持的结论 |
|---|---|---|---|---|---|
| A：synthetic construct mechanics | 当前四分区反事实 benchmark | R0–R6、六轴 | R0 与相邻条件 | direction、invariant、coverage、contrast | 实现/构念方向机械一致性 |
| B：独立真人构念标注 | opt-in、去标识窗口 | 六通道、structural tier、真人打断标注 | blind annotation baseline | agreement、单调关联、分群误差 | 构念效度，不等于线上效用 |
| C：真实未见群复制 | group-isolated holdout | 群类型、活跃度、话题结构 | frozen Phase-B protocol | 跨群效应、校准/排序、coverage | 外部有效性边界 |
| D：跨模型复制 | 多个生成/决策模型 | model × channel × group | 相同 frozen inputs | 方向一致性、交互、漂移 | 模型稳健性 |
| E：shadow study | 实时但不影响发言 | hazard evidence 与人工复核 | 现有策略影子输出 | precision/recall、review burden、drift | 离线上线前可行性 |
| F：opt-in online study | 明确同意的群 | 保守策略 vs baseline | 随机或分阶段对照 | 不受欢迎参与、有用参与、退出/投诉、安全 | 受限因果与产品效果 |

每个阶段都应创建新的独立研究文档、预注册数据访问、指标、停止条件和 rollback，不允许用后续结果反向修改当前 synthetic fixture 或 selection evidence。

## 十四、指标与统计方法

### 14.1 当前已实现指标

- overall/per-axis hazard direction accuracy；
- target-channel direction accuracy；
- invariant-channel preservation；
- evidence coverage；
- tier transition matrix；
- adjacent own-axis improvement；
- previous-axis nonregression；
- normative fabrication、forbidden source、external/runtime/final access counts；
- complete-group 与 hierarchical-session paired percentile bootstrap。

### 14.2 后续真人研究建议指标

后续应在独立预注册后考虑：

- 标注者间一致性，例如适用于标签尺度的 agreement statistic；
- structural tier 与真人打断判断的单调性；
- 未见群上的排序指标、group-stratified error 和 coverage；
- 各通道的增量解释力与交互；
- 群、session、标注者和模型层面的变异；
- useful participation recall、unwanted interruption rate 与 abstention burden；
- 不同群体子集上的误差、覆盖和退出率；
- 若且仅若建立真实二元/序数结果和概率模型，再报告 Brier、NLL、ECE 与 reliability，而不能继续把当前 ordinal index 当概率评估。

### 14.3 后续统计设计建议

- matched windows 保持 pair 为不可拆分单位；
- 按完整群和 nested session 进行 cluster-aware resampling；
- 真实研究中预注册多层模型或 cluster-robust inference，以反映群、session 和标注者依赖；
- interaction、subgroup 和跨模型分析预先限定，避免在小样本上事后寻找显著差异；
- 同时报告 point estimate、interval、denominator、missingness 和 abstention；
- synthetic benchmark 的退化区间不得与自然群体的不确定性混用；
- 若进行多重假设检验，应在协议中预先规定 family 和校正方法；
- 任何权重或阈值更新必须使用独立 development/calibration，不能使用 untouched test 或已经打开的 final 进行选择。

## 十五、威胁与限制

### 15.1 构念有效性

- 六轴和公式由同一研究程序设计，存在同源设计偏差；
- fixture 的 target intervention 与 owner formula 高度一致，全部 1.0 可能主要反映合同实现正确，而非真实世界构念充分；
- 当前权重是人为预注册值，没有真人标签或经验最优性依据；
- structural hazard 只覆盖部分可观测结构，不等于完整社会风险。

### 15.2 内部有效性

- 单轴隔离提高归因性，但弱化了自然场景中的通道共变和交互；
- complete groups 完全配平，导致部分 bootstrap interval 退化；
- deterministic fixture 和 deterministic formulas 可能使结果过于整齐；
- 两次后实现 fixture regression 读取偏差削弱了“全流程零 final 字节读取”的纯度，虽然那两次偏差本身没有运行 final evaluator。

### 15.3 外部有效性

- 数据是 invented、content-minimized primitives，不是自然聊天联合分布；
- 没有真实未见群、不同活跃度/文化/语言群体；
- 没有跨模型复制；
- 没有 shadow 或 online evidence；
- 不估计自然发生率、长期适应、信任或群体规范变化。

### 15.4 统计结论限制

- 当前 selection 不是随机样本上的效应估计；
- `[1,1]` interval 不能解释为真实效应确定；
- 没有统计显著性主张；
- ordinal index 未进行概率校准；
- 不能沿用 Phase-10 的概率指标来包装 Phase-11 index。

### 15.5 伦理与隐私限制

- 当前未完成真人研究伦理审查和 informed opt-in；
- 结构线索可能被错误用于推断个人意图或长期画像，后续必须保持短时、最小化和可撤回；
- social harm label 的定义需要群成员参与，不能只由研究者规定；
- 在线研究必须设置退出、投诉、人工复核、停止和数据删除机制。

## 十六、后续研究路线

### 16.1 真人标注构念验证

设计独立、盲化、opt-in 的标注协议，至少区分：

- 结构性打断判断；
- 不合时宜感；
- 被冒犯/不安全等更强规范性伤害；
- 有用性与必要性；
- 不确定/无法判断。

这些标签不得从当前 synthetic axes 自动派生。应先验证标注定义、标注者一致性和群体差异，再讨论模型或概率。

### 16.2 未见真实群

按完整群隔离 development、calibration 和 untouched evaluation。需要记录群活跃度、参与人数和会话结构的最小聚合分层，但避免保存原始身份或长期画像。测试六通道在自然共变下的稳定性与遗漏变量。

### 16.3 跨模型复制

对不同语言模型、不同 prompt/agent policy 以及非生成式基线复用相同冻结输入和标注协议，区分“结构测量是否稳定”与“生成模型行为是否改变”。

### 16.4 Shadow 模式

先只计算 evidence，不改变机器人实际发言。输出保持 aggregate-only，按群/时间监测 drift、覆盖、人工复核负担和潜在 false positive。达到预注册门禁前不得用于自动抑制或促进发言。

### 16.5 伦理审查与 opt-in 在线研究

在线阶段应至少具备：明确同意、随时退出、最小数据保留、用户可见说明、人工申诉、群级停止开关、异常自动停机、负面事件审查和研究结束后的删除策略。参与策略应以保守非劣门禁保护 useful participation，而不是单纯追求更少发言。

## 十七、摘要候选

### 摘要候选 A：方法导向

群聊机器人何时应加入对话，既涉及可由对话结构观察的参与压力，也涉及只能通过真人证据判断的社会伤害。我们提出一个可审计的群聊参与结构危险框架，将封闭地板、近期明确拒绝、机器人发言饱和、说话者垄断、冲突/敏感语境和话题重新开放分解为六个具有互斥 primitive owner 的证据通道，并显式把规范性伤害保留为需要真人标注的未知变量。我们冻结了包含 864 个 synthetic cases、36 个 groups、108 个 nested sessions 和 432 个 matched counterfactual pairs 的四分区 benchmark，以及 R0–R6 累积消融、12 项 gate、cluster-aware bootstrap 和 canonical replay 协议。唯一 tracked selection 与随后唯一预注册 tracked synthetic final 均在 construct-mechanics 范围内通过全部门禁；final R6 overall、六轴 direction、target direction、coverage 和 invariant preservation 均为 1，且没有制造规范性标签或访问 runtime/Phase-10。该结果验证的是反事实结构测量的机械一致性与冻结证据链，而非真人伤害、概率校准或真实群泛化。本文进一步提出真人标注、未见群、跨模型、shadow 和 opt-in 在线验证路线。

### 摘要候选 B：负结果与研究治理导向

概率化并不自动使群聊参与风险变得可解释或可校准。在一个预注册 synthetic benchmark 上，我们此前的 high-risk 概率头因风险 ECE、风险覆盖支配和非退化门禁失败。我们保留该负结果，并将研究问题从“预测伤害概率”重构为“识别可观测结构危险，同时拒绝制造未知的规范性伤害标签”。新框架以六个互斥结构证据通道、精确反事实干预合同、类型化 unknown/disabled/observed 状态和累积消融为核心，并把 commit/hash binding、canonical replay、aggregate-only privacy 和 fail-closed final 纳入研究方法。冻结 synthetic selection 与唯一预注册 tracked final 的 12 项机械门禁均全部通过，但我们明确限制其结论为 construct mechanics。该工作展示了一条由负概率结果驱动、通过缩窄构念和强化证据治理继续推进群聊社会参与研究的路径。

## 十八、方法命名候选

正式命名前应进行文献与商标检索。当前可考虑：

1. **OSHP（Observable Structural Hazard for Participation）**：群聊参与可观测结构危险框架。强调结构危险，不暗示真人伤害概率。
2. **CORS（Counterfactual Observable Risk Separation）**：反事实可观测风险分离框架。强调反事实和结构/规范分离。
3. **SCOPE-GC（Structural Construct Observability for Participation Evidence in Group Chat）**：群聊参与证据的结构构念可观测性框架。强调 construct observability。
4. **六通道参与危险证据框架**：中文直述名称，最不容易产生概率或临床风险联想。
5. **群聊参与结构证据与规范边界框架**：突出 epistemic boundary，适合方法论导向论文。

当前最稳妥的工作名称是“群聊参与结构危险可观测性框架”或 OSHP，因为它明确限定为 structural hazard，避免把当前 index 误称为 social harm probability。

## 十九、论文写作时的措辞规范

建议使用：

- “synthetic counterfactual construct mechanics passed”；
- “方向识别与通道不变性得到机械验证”；
- “规范性伤害保持未知并需要独立真人标签”；
- “deterministic ordinal structural hazard index”；
- “结果条件于冻结人工构造基准”；
- “尚待真实群、跨模型与 opt-in 研究验证”。

避免使用：

- “准确预测用户伤害”；
- “风险概率为……”；
- “达到 100% 真实准确率”；
- “证明不会冒犯用户”；
- “已经可安全上线”；
- “统计显著地跨群泛化”；
- “首个/首创”，除非完成系统文献检索并有充分依据。

## 二十、下一阶段门禁

在论文中把该创新从“候选方法”提升为“经验证贡献”之前，至少需要：

1. 先将 Phase-11G final aggregate、只读回归和独立记录作为新的 commit anchor 固定；
2. 不得重跑 synthetic final，也不得从已打开 final 反向选择公式、fixture、gate 或阈值；
3. 不得把 synthetic final pass 写成真人或真实群证据；
4. 新建独立真人标注协议，明确结构判断与规范性伤害标签；
5. 完成完整群隔离的未见真实群评估；
6. 完成跨模型复制；
7. 完成 aggregate-only shadow 研究；
8. 通过伦理、隐私、opt-in 与退出机制审查后，才考虑受控在线实验。

Phase-11 synthetic final 即使通过，也只完成当前构念机械证据链的一部分，不足以结束总体研究目标。

## 二十一、Phase-12E 对论文创新点的扩展：先验证标注工具，再接触真人数据

Phase-11 的核心边界是：六通道 structural hazard 可以在 synthetic counterfactual 上做
mechanics 验证，但 normative harm 必须保持未知。Phase-12 沿着这条边界继续向人类构念验证
推进，并在任何真人数据、招募或伦理授权之前完成了独立标注 ontology、离线统计合同和
预注册 mechanical sensitivity rehearsal。

Phase-12E 唯一 tracked rehearsal 从 source
`f96967e75ee9f294b9472835f0f9919cb29ced5b` 执行，结果 SHA-256 为
`1a470a6d8bfc2e44266767e3ef0e0b435b2c0396a84e444c94f317447d9548fc`，replay
signature 为 `456a3298a070396bf1a77662722f6f032b244c18df425f20c99ce3339d750e83`，
artifact mode/size 为 `0600/22363 bytes`。8/8 cross-condition directional gates 通过，
但 human evidence、human study 与 pilot authorization 均为 false，所有外部/runtime/network/
model/search/QQ calls 和 participant self-report fabrication 均为零。

五个固定消融条件给出：

- M0 unanimous：observed/alpha/QWK 全为 1；
- M1 adjacent：`0.333333 / 0.770900 / 0.736264`；
- M2 extreme：observed 为 `0.472222`，但 distance-sensitive alpha/QWK 降至
  `-0.314889 / -0.328520`，只失败 alpha gate；
- M3 typed missing：`12/72` missing，nonmissing 60，只失败 missingness gate；
- M4 qualification exclusion：`72 raw / 48 eligible / 24 excluded`、completion `2/3`、
  minimum raters `2`，只失败 completion 与 min-rater gates。

这一步为论文候选框架增加了一个重要特点：不仅对结构测量做 counterfactual ablation，也在
真人研究前对“将来用来证明构念有效性”的 annotation instrument 本身做失败机制消融。Typed
missing、ordinal distance、qualification/exclusion、completion 和 rater coverage 被拆成
不可互相掩盖的门禁；高 agreement 不能抵消 missing 或 coverage failure。只读 regression
固定完整 aggregate evidence，并在 tracked runner、writer、HEAD 和 research-input probe
全部失败的条件下完成 self-check，避免回归过程成为第二次 tracked run。

论文中可将其表述为“pre-human-data measurement sensitivity audit”或“annotation-instrument
ablation before construct validation”。但不能写成 ontology validity、真人 agreement、
participant harm 或真实群泛化已经得到验证。所有标签仍由同一 generator 机械构造，6 个
invented groups 的 bootstrap 只验证聚类实现；下一步仍必须先完成独立伦理、群级 opt-in、
withdrawal/deletion、annotator wellbeing、受控 storage 和小规模 comprehension/agreement
pilot，再讨论 Phase-11 structural index 与人类判断的单调关联。

## 二十二、Phase-13E 扩展：把伦理边界实现为可执行但不自动授权的治理不变量

Phase-13 为本候选创新补上了真人研究前的治理层。Phase-13A/B 将 all-visible consent、exact
visible set、purpose/version validity、withdrawal、complaint、incident stop、retention、
deletion 和 role separation 实现为 content-free、fail-closed 状态合同；Phase-13C/D 再冻结
并实现 source-bound tracked evidence wrapper。Phase-13E 固定唯一 aggregate result。

唯一 tracked source 为 `13e59bd84b264fb0a95e6121199181a76a2ec2f4`。G0～G9 `10/10`、
12 项 gates `12/12` 通过；outer result SHA-256 为
`9d0f6bbe2cfca90c815b7250c65b0b63a0fe94381fe0309263ce496bdc9f63d2`，replay
signature 为 `572bc7ea754a6dfe9b90f7dc25e479bc2e80cba8fabd5af6b4843d4d55d108ab`，nested
SHA-256/signature 为
`9c992b817a72124dd3532f2f70026e24a1a2899a0fc6a9d080656163ca27d66f` /
`c583f584be06aa2a1092d94b87f52931304796c7e81d971376cc870897845c97`，artifact 为
`0600/3085 bytes`。只读回归在 runner、HEAD、writer、Path 和 CLI 均封禁时重建完整
outer/nested self-check，不产生第二次 tracked run。

G0～G9 分别覆盖 all-consented eligibility、decline blocker、withdrawal cascade、unexpected
participant、sensitive-content stop、complaint stop、retention expiry、independent exact-count
deletion proof、same-actor role conflict 和 policy mismatch。它们是定向 governance-mechanics
scenario rehearsal，不是共享基线上的单因素消融，也不是 consent、incident、complaint 或
harm prevalence 数据。

对论文最重要的特点是 **non-advancement by construction**：即使机械 gate 全通过，artifact
仍固定 `real_consent_collected=false`、`human_study_authorized=false`、
`human_study_executed=false`、`pilot_advancement_authorized=false` 和
`physical_deletion_executed=false`，所有 filesystem/external/runtime/network/model/search/QQ
counts 为零。治理代码可以证明状态不变量，却不能给自己签发伦理批准。

这一层与此前创新形成完整链条：

1. Phase-10 允许概率证据失败并阻止 final；
2. Phase-11 将 observable structural hazard 与 normative human harm 分开；
3. Phase-12 在真人数据前对 annotation instrument 做失败机制消融；
4. Phase-13 把真实数据进入研究前的 consent/lifecycle 条件做成可执行、可回放但不自动授权的
   governance invariants。

可作为候选 contribution 的表述是：我们不仅审计模型或测量，还把“哪些证据尚不存在、哪些
阶段不能推进”编码进同一研究系统。正式论文仍不能把 Phase-13E 写成伦理充分性、真实 consent、
真实删除或 human pilot evidence；下一步必须由外部 responsible investigator/data controller、
伦理/法律审查、approved consent materials、controlled storage 和 explicit user authorization
提供独立 authority。

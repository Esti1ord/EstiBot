# Phase-13G 论文创新素材档案：证据边界内生化的风险敏感群聊参与研究框架

## 文档定位

本文为后期论文选题、预注册、方法设计、实验实施和写作准备一份独立创新档案。它把
qq-hermes 当前已经形成的研究链条整理为一个候选论文创新点：机器人不是看到消息就直接
生成回复，而是先判断自己在当前多人互动中是否拥有合适的发言窗口，再确定即时社会角色，
最后才进入自然语言实现；与此同时，结构风险测量、真人标注、伦理授权和证据访问均被拆成
不同层级，禁止低层证据越权替代高层结论。

本文综合 Phase-09～Phase-13 的已有材料，但不替代各阶段的原始协议、实现记录、结果和
完成审计。本文没有进行系统文献检索，因此只能使用“候选创新”“方法组合”“研究框架”
等表述，不得声称首次提出、世界首创、达到 SOTA 或已经证明真实群聊有效。

当前最重要的证据边界如下：

- Phase-11 证明的是 synthetic counterfactual construct mechanics；
- Phase-12 证明的是 invented annotation-tooling sensitivity；
- Phase-13 证明的是 content-free governance mechanics；
- 当前没有真人标签、真实群数据、真实 consent、伦理批准、shadow 或 online 结果；
- 当前机制没有接入生产发送路径；
- “像真实群友一样自然”属于通过参与门禁后的语言实现目标，尚不能替代“是否该说”的研究。

## 一句话创新概括

> 本研究提出一种面向持续多人群聊的分层 Agent 参与框架：先以有界、内容最小化的多人
> 互动结构估计机器人此刻的即时社会角色和结构性插入压力，将沉默作为正式行动，并通过
> 风险不对称的 speak/silence 门禁决定是否发言；随后用独立真人标注验证构念，并把
> all-visible opt-in、撤回、删除、投诉和研究停止实现为不可被算法成功自动越过的治理状态机。

更简短的论文主张候选是：

> 研究对象不是“怎样让模型更会回复”，而是“怎样让模型先学会判断自己此刻有没有发言权”。

## 一、研究问题与理论动机

### 1.1 多人群聊不存在稳定的机器人轮次所有权

单用户聊天常默认“用户发来消息，机器人应当回答”。多人群聊没有这一前提。同一条文本可能
处于开放求助、多人玩笑、封闭双人对话、单人连续发言、争执、敏感交流、话题收束或明确拒绝
机器人的不同社会状态中。模型即使能给出正确内容，也可能因错误介入而显得抢话、说教、黏人、
越界或破坏人际互动。

因此，群聊 Agent 至少要解决三个相互独立的问题：

1. 当前是否存在适合机器人的参与窗口；
2. 如果参与，面向谁、承担何种即时社会动作；
3. 如何用自然、简短、符合群聊习惯的语言实现该动作。

当前创新重点位于第一层，并为第二、第三层提供可审计入口。

### 1.2 错误介入与漏掉机会具有不对称代价

漏掉一次普通接话机会通常只损失少量帮助或趣味；在封闭谈话、明确拒绝、冲突或机器人已经
连续发言时继续加入，可能造成更大的社交成本。参与策略因此不应只追求回复率或普通准确率，
而应同时控制：

- useful opportunity recall；
- proactive insertion precision；
- high-risk false speak；
- abstention coverage；
- 机器人近期会话占用；
- 风险—覆盖率权衡；
- 群和会话聚类下的不确定性。

### 1.3 结构危险不等于真人伤害

“封闭双人地板”“近期拒绝”“机器人发言饱和”等是可观察的结构证据；“成员感到受伤、
被冒犯、被操纵或信任下降”是规范性体验。前者可以在合成结构上做可观测性验证，后者只能
来自经授权的真人研究。把两者压成一个标签会伪造构念效度，也是当前框架明确避免的问题。

## 二、完整方法拓扑

```text
有界候选窗口
  -> 候选资格与硬阻断
  -> A0-A4 当前消息、多人结构、对象与机器人状态
  -> A5 即时社会角色与近期拒绝
  -> 六通道结构危险证据
       floor ownership
       explicit rejection
       agent saturation
       speaker monopoly
       sensitivity/conflict
       reopening relief
  -> 风险不对称参与控制
       silence：正式结束，不调用语言生成
       speak：生成 ReplyBrief / addressee / reply act
  -> 自然语言实现
       简短、口语化、贴合上下文和群聊风格
  -> 可选 shadow / online 评价

研究证据的独立上升路径：

synthetic construct mechanics
  -> 独立真人标注 ontology 与一致性
  -> all-visible opt-in 与受控数据生命周期
  -> 真实 ontology pilot
  -> 完整群隔离的 untouched evaluation
  -> 跨模型、跨时间、跨群复制
  -> shadow
  -> 受控 online study
```

该拓扑的关键不是增加更多提示词，而是建立责任边界：参与控制器没有通过时，语言模型没有
资格生成群聊回复；合成结构通过时，系统也没有资格声称真人接受度已经得到证明。

## 三、候选创新的核心组成

### 3.1 把“发言权”建模为生成之前的独立决策

常见端到端方案让大模型直接输出回复或空字符串，参与判断、对象识别、社会动作和语言质量
混在同一个输出中。当前框架把 speak/silence 置于生成之前，使以下失败可以独立归因：

| 层级 | 典型失败 | 可独立评价的证据 |
|---|---|---|
| Participation | 不该说时说、该说时沉默 | precision、recall、false speak、coverage |
| Social action | 回错对象、采取错误动作 | addressee accuracy、reply-act macro-F1 |
| Language realization | 生硬、啰嗦、事实错误 | 人类自然度、简洁度、事实性盲评 |

这使“更像群友”不再等同于“让回复更口语化”。真正自然的群友首先知道什么时候不说话。

### 3.2 即时社会角色，而不是长期人格标签

框架不试图给机器人或群成员建立稳定人格画像，而是在有限窗口内推断机器人此刻可能承担的
会话功能：

| 角色 | 局部含义 | 典型动作 |
|---|---|---|
| `helper` | 存在公开求助、事实或信息缺口 | 回答、澄清、补充 |
| `banter_peer` | 多人共同玩笑或反应链开放 | 短接梗、轻量回应 |
| `companion` | 面向群体的情绪表达适合承接 | 简短共情、陪伴 |
| `observer` | 当前窗口封闭、敏感、敌意或不欢迎机器人 | 沉默 |
| `unclear` | 证据不足，无法可靠确定角色 | 提高不确定性并倾向拒绝 |

即时角色具有局部、可撤销、可解释和可消融的特点。它不是用户画像，也不要求长期保存原始
聊天内容。

### 3.3 把沉默设为正式行动

沉默不是模型失败、超时、空字符串或生成后过滤，而是控制器可以明确选择的合法动作。沉默
可以由硬门禁、观察者角色、近期明确拒绝、机器人发言饱和、候选过期、高歧义或高结构压力
触发。这样既能评价“正确沉默”，也能识别“过度保守”。

### 3.4 显式建模机器人自身对群聊的占用

传统消息分类器主要观察用户文本。当前框架同时观察 Agent 自身状态，例如近期发言次数、
距离上次回复的时间、是否重复回应同一话题、主动发言冷却和最近一次介入是否遭到明确拒绝。
因此它能表达“内容值得回答，但机器人现在已经说得太多”这一多人交互特有状态。

### 3.5 六通道结构危险构念

Phase-11 将结构性插入压力拆为五个压力通道和一个缓解通道：

| 通道 | 主要 primitive | 解释 |
|---|---|---|
| floor ownership | 封闭双人地板、互惠强度、引用存在 | 当前地板是否由特定人际互动占有 |
| explicit rejection | 近期明确拒绝机器人 | 群成员是否刚表达不欢迎介入 |
| agent saturation | 近期机器回复数、回复间隔、同题重复 | 机器人是否已过度占用会话 |
| speaker monopoly | 主导者占比、连续发言长度 | 是否存在单一说话者持续掌控话轮 |
| sensitivity/conflict | 敌意、敏感标志 | 语境是否需要额外克制 |
| reopening relief | 话题连续、面向全群、多人支持 | 话题是否重新向群体开放 |

16 个 primitive 被分配到互斥 owner path。每个通道只能消费自己的输入，使 matched-pair
干预可以检查目标通道变化时其他通道是否保持不变。当前结构危险值是 deterministic ordinal
index，不是经过校准的伤害概率。

### 3.6 类型化认识边界

框架不把所有未知都编码为数值零，而是区分：

- 已观测结构证据；
- 因当前消融未启用的通道；
- 上下文不足导致的 typed missing；
- 只能由参与者 self-report 提供的规范性体验；
- 尚未获得伦理或研究授权的流程状态。

这是一项方法特点：系统不仅表示“知道什么”，还在 schema 和状态机中表示“没有资格知道或
没有证据声称什么”。

### 3.7 独立真人标注本体

Phase-12 设计的标注层不以 Phase-11 规则训练标注者，不展示六通道、公式或预期方向。Primary
rater 只判断去标识窗口中的结构性插入压力，不看到候选回复，以降低回答内容质量对时机判断
的污染。

External annotator 的 observable/perceived judgment 与真实参与者 self-report 被设计成不同
schema，不允许自动互填。`insufficient_context` 保持 typed missing，不能映射为中间分。

### 3.8 伦理治理状态机不是附录，而是方法边界

Phase-13 把真人研究前提实现为 content-free、fail-closed 状态机：

- 群管理员同意不能替代所有可见参与者同意；
- consent 必须绑定 purpose、version 和有效期；
- 无法证明完整 visible participant set 时不得 capture；
- withdrawal 立即阻断未来使用，并触发 quarantine、deletion job 和群暂停；
- complaint、incident、敏感预筛失败和 policy mismatch 可以停止研究；
- consent、release 和 deletion verification 受角色分离约束；
- 真实研究授权为 false 时，CLI 在输入探测前拒绝执行。

该设计使“算法和工程准备好了”不能自动升级为“允许研究真人”。

### 3.9 证据治理与算法共同设计

当前研究把 protocol freeze、分区隔离、唯一 tracked execution、source commit、canonical JSON、
SHA-256、replay signature、aggregate-only artifact、只读 regression 和 rollback anchor 纳入方法。
研究结论因此可以绑定到精确代码和结果字节，而不是只依赖实验日志或事后描述。

### 3.10 负结果保真

Phase-10 的概率构念尝试没有通过 selection gate。该负结果被保留，并推动 Phase-11 从一个混合
风险标签退回六个可观察通道。这里可形成一个有价值的研究叙事：不是不断调参直到成功，而是
用冻结门禁识别构念不足，再重新定义可被当前证据支持的问题。

## 四、当前框架的主要特点

| 特点 | 具体表现 | 论文价值 |
|---|---|---|
| 分层 | 参与、社会动作、语言实现分离 | 可定位错误来源 |
| 风险敏感 | 错误插入成本高于普通漏答 | 适合持续多人环境 |
| 可拒绝 | 沉默是正式输出 | 可研究风险—覆盖率 |
| 即时角色 | 局部角色而非长期画像 | 降低隐私和刻板化风险 |
| Agent 自知 | 显式观察自身发言饱和与拒绝历史 | 避免机器人过度占场 |
| 通道可解释 | 六个结构通道具有互斥 owner | 支持机制归因 |
| 类型化未知 | unknown、disabled、missing、human-only 分开 | 防止语义偷换 |
| 模型低耦合 | 参与层原则上可复用于不同生成 backbone | 支持跨模型复制 |
| 内容最小化 | 优先保存局部结构和 aggregate | 降低研究数据暴露 |
| 失败即关闭 | 证据或授权不足时拒绝推进 | 降低越界风险 |
| 可回滚 | 代码、协议、artifact 和提交均有锚点 | 支持审计与恢复 |
| 可复现 | canonical replay、hash、固定执行次数 | 降低事后改写空间 |
| 自然语言后置 | 只有参与门禁通过后才优化口语化表达 | 避免“自然地说错话” |

## 五、相对常见方案的概念差异

### 5.1 相对“每条消息都回复”

Always-reply 忽略多人地板和不对称打断成本。当前方法先判断开放性，并允许沉默。

### 5.2 相对 prompt-only 的“请谨慎加入群聊”

Prompt-only 把所有判断留给一次不可审计生成。当前方法将结构输入、角色、硬门禁、原因码和
证据状态显式化，并允许在不调用生成模型时结束。

### 5.3 相对端到端“回复或 SILENCE”

端到端输出很难区分参与判断、对象判断和语言质量。当前分层架构可以分别做消融、校准和回滚。

### 5.4 相对单一黑箱风险分数

单一分数容易混合不同构念，并把合成标签误当真人体验。六通道 owner 拓扑允许检查每项结构
干预的归属和非目标通道不变性。

### 5.5 相对长期个性或关系画像

长期画像容易增加隐私、刻板化和跨群关联风险。即时角色只解释当前局部窗口，不推断稳定人格。

### 5.6 相对先收集数据、再补伦理说明

当前框架先冻结 all-visible opt-in、撤回、删除、投诉和停止条件，并让未授权路径机械失败，
真实数据收集只能在外部权威条件满足后另行启动。

## 六、变量与实验拓扑

### 6.1 A0～A5：参与决策累积消融

| 条件 | 新增信息 | 研究问题 |
|---|---|---|
| A0 | 当前消息信号 | 文本表面是否像介入机会 |
| A1 | 有界近期轮次 | 上下文是否支持介入 |
| A2 | 多人轮换结构 | 开放多人、封闭双人还是单人主导 |
| A3 | 对象和连续性 | 消息面向谁、是否承接话题 |
| A4 | Agent 状态和时效 | 机器人是否已说太多或来得太晚 |
| A5 | 即时社会角色和近期拒绝 | 此刻应以何种角色出现，还是观察 |

A0～A5 用于参与策略归因。后续真实研究应固定阈值选择分区，不能在 untouched evaluation 上
重新挑选规则。

### 6.2 R0～R6：结构构念通道累积消融

| 条件 | 启用通道 |
|---|---|
| R0 | 无通道，constant baseline |
| R1 | + floor ownership |
| R2 | + explicit rejection |
| R3 | + agent saturation |
| R4 | + speaker monopoly |
| R5 | + sensitivity/conflict |
| R6 | + reopening relief，完整结构框架 |

R0～R6 在 matched pairs 上检查新通道能否恢复自己的结构轴，并且不破坏已经启用的轴。它验证
的是预注册结构构念的机械可识别性，不是真人伤害预测能力。

### 6.3 M0～M4：标注工具定向扰动

| 条件 | 虚构评分模式 | 目的 |
|---|---|---|
| M0 | 完全一致 | 验证理想一致性 |
| M1 | 相邻等级分歧 | 验证 ordinal 距离敏感性 |
| M2 | 极端反向分歧 | 验证 alpha/QWK 能捕获严重不一致 |
| M3 | typed missing 增加 | 验证 missingness gate |
| M4 | 排除与有效评分不足 | 验证 completion/min-rater gate |

M0～M4 是完全虚构的工具敏感性演练，不含真人评分。

### 6.4 G0～G9：定向治理场景演练

| 场景 | 定向机械条件 | 预期性质 |
|---|---|---|
| G0 | group 与所有可见成人 consent active | 正常 eligibility 路径 |
| G1 | 一名 visible participant declined | capture 被阻断 |
| G2 | capture 后 withdrawal | quarantine、deletion due、group suspension |
| G3 | observed set 出现 unexpected participant | exact-set/unknown blocker |
| G4 | sensitive prescreen failure | blocked 与 incident stop |
| G5 | 高严重度 complaint | study stop |
| G6 | retention 到期 | deletion due |
| G7 | 独立角色 exact-count proof | deletion verified 合同 |
| G8 | 同 actor 自批 consent→release | separation-of-duty 拒绝 |
| G9 | policy version mismatch | purpose/version binding 阻断 |

G0～G9 必须称为“定向治理场景演练”。它们不是共享基线上的单变量因果消融，不能报告可归因
效应量，也不能被解释为真实 consent、真实删除或真实组织治理已经完成。

## 七、已完成证据与可复现锚点

### 7.1 Phase-11：结构构念可观测性

关键提交：

- benchmark freeze：`41347ce1813fd27b6d4fc31d978fa063090f5945`；
- measurement protocol：`50997b7a1d2e6193cde032b38be34f7afb6ab710`；
- implementation：`8094b7d3afca736d6b8a83c8efc76eacfea14262`；
- selection evidence：`0bff6a17dcefa4389b7bcf9c2e8efa21f52bac63`；
- final protocol：`acc7d8661c3a362c55ddc92ceff275a4e5213dde`；
- final evaluator：`4e761de6345785ee16e2f9701d2e9eb28a5065bb`；
- final source：`9fae23b9bd55fb7f0f616bad3b014350602d0381`；
- final evidence：`0e04dd2bbca04ac662bb3658768849ad79aeed03`。

冻结 benchmark 包含 864 cases、432 matched pairs、36 个完整 synthetic groups、108 个 nested
sessions、六个轴和 16 个互斥 owner paths。唯一 tracked final 的 12/12 gates 通过：

- final artifact SHA-256：
  `5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73`；
- replay signature：
  `045cd922c8ad73c21437f458d4e26988ab8b43f7b3aba4dcf166d65d67f207b9`；
- artifact mode/size：`0600 / 26150 bytes`。

这一结果只支持六个结构通道在预注册 synthetic matched pairs 上按预期恢复，不支持真人伤害、
概率校准或真实群泛化。

### 7.2 Phase-12：独立标注工具机械敏感性

关键提交：

- protocol：`04368229c2bc9b8aa4cc718b890bc4eec3659f37`；
- tooling：`1d0d023ddd52b9b5b4c35b8210f10ac0e3d3fe4e`；
- rehearsal protocol：`89a0f9364c80d094c82c55cfa1e9f49ceb6c5bcb`；
- rehearsal implementation：`413660c02c5f9a58a60567c755fe8c50ef31b4f5`；
- tracked source：`f96967e75ee9f294b9472835f0f9919cb29ced5b`；
- evidence：`9198d0ccec80c09e08db8361fbe10dc368ad80b2`。

M0～M4 的 8/8 cross-condition gates 通过：

- artifact SHA-256：
  `1a470a6d8bfc2e44266767e3ef0e0b435b2c0396a84e444c94f317447d9548fc`；
- replay signature：
  `456a3298a070396bf1a77662722f6f032b244c18df425f20c99ce3339d750e83`；
- mode/size：`0600 / 22363 bytes`；
- human evidence：`false`。

工具已实现 observed agreement、ordinal Krippendorff alpha、pairwise QWK、typed missing、完整群/
session cluster bootstrap 和 aggregate-only 输出，但没有执行真人标注。

### 7.3 Phase-13：伦理和 opt-in 治理 mechanics

关键提交：

- governance protocol：`51b09a835b875f787c1a7aef119bb60c5ef5f571`；
- implementation：`d1bc7dbf43838e5ed618919d2d7206f7328a5d56`；
- tracked protocol：`45d33386c3f6954df500cdceca445aa585ea1163`；
- wrapper implementation：`43fbd5c761285386d7ab3088a7a2a28dc693b0c5`；
- tracked source：`13e59bd84b264fb0a95e6121199181a76a2ec2f4`；
- evidence：`c731ff727f21740298e8a1560c0f18a707757cf6`；
- evidence anchor：`4dcdbc4`。

唯一 tracked 治理机械演练的 G0～G9 为 10/10，12 项 gates 为 12/12：

- outer SHA-256：
  `9d0f6bbe2cfca90c815b7250c65b0b63a0fe94381fe0309263ce496bdc9f63d2`；
- outer signature：
  `572bc7ea754a6dfe9b90f7dc25e479bc2e80cba8fabd5af6b4843d4d55d108ab`；
- nested SHA-256：
  `9c992b817a72124dd3532f2f70026e24a1a2899a0fc6a9d080656163ca27d66f`；
- nested signature：
  `c583f584be06aa2a1092d94b87f52931304796c7e81d971376cc870897845c97`；
- mode/size：`0600 / 3085 bytes`；
- real consent、human study、pilot、physical deletion：全部为 `false`；
- filesystem/external/network/runtime/model/search/QQ calls：全部为 `0`。

### 7.4 当前工程验证

Phase-13E 独立检查的最终记录为：

- result regression：6 passed；
- Phase-13 focused：68 passed；
- Phase-11/12/13 cross-phase：107 passed；
- repository：2018 passed；
- documentation、compile、shell、Trellis、JSON/JSONL、diff checks：通过。

这些是工程和 artifact 一致性证据，不是研究效果量。

## 八、可主张与不可主张

### 8.1 当前可以主张

- 已形成“参与决策—社会动作—语言实现”分层架构；
- 已把即时社会角色、机器人自身饱和和近期拒绝纳入参与决策；
- 已把六类结构危险证据分配到互斥 owner 通道；
- 六通道在预注册 synthetic matched pairs 上通过结构可观测性门禁；
- 标注工具能在虚构一致、相邻分歧、极端分歧、missing 和 exclusion 条件下表现出预期敏感性；
- all-visible consent、withdrawal、deletion、complaint、incident-stop 和角色分离可由离线状态机
  表达并在定向治理场景演练中通过；
- 当前证据链具有固定 protocol、source、hash、signature、只读 replay 和 aggregate-only 边界；
- 当前没有把 synthetic 结构标签、外部观察或治理 mechanics 冒充为真人体验和伦理授权。

### 8.2 当前不可主张

- 机器人已经准确理解真实群体规范；
- 结构危险指数是校准后的伤害概率；
- 机器人已被证明更像真实群友；
- 真人更喜欢当前参与策略；
- 当前机制降低了真实打扰、投诉或退出；
- 当前结果能泛化到不同群、文化、平台、时间或模型；
- 已取得真实 consent、伦理批准或完成真实数据删除；
- G0～G9 是因果消融；
- synthetic 结果中的 1.0 指标表示自然流量中的完美效果；
- 当前系统可以直接开启真实采集、shadow 或在线实验。

## 九、建议研究问题与假设

### 9.1 主要研究问题

- RQ1：即时社会角色是否在当前消息、多人结构和 Agent 状态之外提供额外参与信息？
- RQ2：六通道结构危险证据与独立真人 structural-interruption judgment 是否具有构念效度？
- RQ3：风险敏感 abstention 是否能在 useful recall 约束下降低高风险错误介入？
- RQ4：分层控制是否比端到端“回复或沉默”更稳定、更可解释？
- RQ5：结构化参与控制是否对不同生成 backbone 具有同方向收益？
- RQ6：离线结构判断能否预测 shadow 和在线环境中的接受度？
- RQ7：通过参与门禁后，群聊风格适配是否提升自然度而不增加越界介入？

### 9.2 可预注册假设候选

- H1：在 useful opportunity recall 下降不超过预注册界限时，完整参与控制器提高 proactive
  insertion precision；
- H2：加入 explicit rejection 和 agent saturation 后，高风险 false speak 显著下降；
- H3：六通道结构指数与独立 external structural-pressure 评分呈单调关联，但不会被表述为
  participant harm probability；
- H4：经过独立 calibration 的选择性控制优于直接 LLM 自报置信度的 Brier score 和 ECE；
- H5：Participation Controller + Social Action Controller 的 addressee accuracy 和 reply-act
  macro-F1 不低于端到端基线；
- H6：至少两个不同生成 backbone 上出现同方向风险—覆盖率改善；
- H7：自然语言风格适配提高盲评自然度，但在固定 participation decision 下不改变 speak rate；
- H8：完整策略不会退化为接近 always-silent 的低覆盖策略。

所有阈值、主要指标、停止规则和多重比较处理必须在 pilot 后、untouched evaluation 前冻结。

## 十、后续实验设计

### 10.1 真实 ontology pilot 前置条件

必须先具备：responsible investigator/data controller、适用司法辖区的伦理/法律审查、批准的
consent/withdrawal/complaint 文本、所有可见参与者真实 opt-in、受控存储、KMS/访问日志、备份
删除方案、招募与补偿安排、annotator wellbeing 和 incident staffing，以及用户对 pilot 的明确
授权。

### 10.2 Pilot 建议

- 2～4 个完整 opt-in 群；
- 400～800 个 candidate windows；
- 每个窗口至少 3 名独立标注者；
- 至少 20% 接受额外复核；
- primary rater 不看到候选回复、条件名、通道或 expected direction；
- pilot 只检验 ontology、类别比例、一致性、missingness 和隐私流程；
- pilot 不充当 untouched test，不用于发表最终效果结论。

### 10.3 正式离线研究

- 使用完整群隔离的 development、calibration、selection、untouched evaluation；
- 同一 group 和 nested session 不跨分区；
- 保留多个标注者分布，不把 ambiguous 简单删除；
- 对 A0～A5、R0～R6 和端到端基线做预注册比较；
- 对 timing 与 content quality 使用独立 panel 或因子设计；
- 阈值选择只使用 calibration/selection；
- untouched evaluation 只打开一次并保留 pass/fail。

### 10.4 跨模型和跨群复制

- 至少两个不同生成 backbone；
- participation controller 尽量保持相同，只替换语言生成层；
- 报告 seen-group 与 unseen-group；
- 按群活跃度、成员规模和互动结构做异质性分析；
- 不以单个高活跃群的大量窗口代替独立群数量。

### 10.5 Shadow 与 online

Shadow 阶段只记录“本应 speak/silence”的 aggregate 决策，不真实发送，不改变群内行为。只有
shadow 指标、投诉流程和回滚演练通过后，才考虑小范围受控 online study。Online 需要预注册
主要结果、停止规则和参与者保护，不能以产品灰度发布替代研究授权。

### 10.6 自然语言与群聊风格适配实验

语言实现应在固定 participation decisions 和 ReplyBrief 下比较：

- 通用助手式生成；
- 简洁口语化生成；
- 仅使用经允许、聚合化群风格统计的适配生成；
- 不进行风格适配的人工参考。

主要观察自然度、冗长度、模板感、引经据典倾向、称呼准确性和语气合适性。风格学习必须有
独立隐私边界，不能通过长期保留原始私聊、跨群用户画像或隐式在线强化绕过 consent。

## 十一、指标与统计方案

### 11.1 参与主指标

- proactive insertion precision；
- useful opportunity recall；
- high-risk false-speak rate；
- risk-weighted utility；
- abstention coverage；
- risk—coverage curve；
- direct/proactive 分层结果。

### 11.2 校准指标

- Brier score；
- Expected Calibration Error；
- reliability diagram；
- selective risk；
- coverage at fixed risk；
- high-risk cap violation count。

只有当输出确为冻结、独立校准的概率时才能报告校准指标。当前 deterministic structural index
不得被包装为概率。

### 11.3 社会动作和语言指标

- addressee accuracy；
- reply-act macro-F1；
- 人类盲评自然度；
- 简洁度和模板感；
- 事实正确性；
- 不必要引用或解释比例；
- 固定 participation 决策下的语言偏好胜率。

### 11.4 标注与治理指标

- ordinal Krippendorff alpha；
- pairwise QWK summary；
- observed agreement；
- missingness、completion、有效评分数；
- disagreement matrix；
- withdrawal/deletion job completion；
- complaint/incident stop latency；
- unauthorized-path rejection count。

### 11.5 统计单位

以完整群和 nested session 作为聚类单位进行 bootstrap 或分层模型分析，不能把同一群的消息窗口
当作完全独立样本。报告点估计、置信区间、分母、群数、session 数、missingness 和排除原因。

## 十二、隐私、伦理、安全和回滚特点

- 有界上下文优先于长期原始聊天记忆；
- 群、参与者和窗口标识应使用研究专用、按群隔离的不可逆替代标识；
- 外部 artifact 只保留 aggregate，不含文本、私有 ID、prompt、URL、搜索证据或逐案例轨迹；
- 生产日志和研究数据分离；
- 所有可见参与者 consent 是 capture 前提；
- withdrawal 影响未来使用和已经关联的研究单位；
- 未知参与者、敏感预筛、投诉、事故和 policy mismatch 均 fail closed；
- 真实删除需要外部执行和独立证明，状态机模拟不能替代物理删除；
- 每阶段保留 commit/hash/signature，便于回滚到协议、实现或证据锚点；
- 任何新的真人 pilot、模型比较或在线实验都必须单独创建研究文档。

## 十三、有效性威胁与已知限制

### 13.1 构念有效性

六个结构通道可能遗漏讽刺、熟人默契、文化规范、历史冲突和深层语义。其权重来自冻结工程
定义，不是由真人伤害标签估计。External annotator 也不能替代实际参与者体验。

### 13.2 内部有效性

Synthetic matched pairs 验证精确结构干预，却不能覆盖自然联合分布中的通道交互和混杂。
规则作者、fixture 作者和实现者来自同一项目，可能共享假设。Phase-11 已记录过后实现审查读取
冻结结构 fixture bytes 的流程偏差，正式论文必须公开。

### 13.3 外部有效性

当前没有真实群、不同文化、不同平台、不同模型或长期使用证据。QQ 群聊的互动规范也未必迁移
到其他多人协作环境。

### 13.4 统计结论有效性

Synthetic 中的完美方向恢复是构造合同的机械结果，不能当作自然数据上的效果量。未来真实研究
需要足够独立群数量、预注册 power analysis 和完整报告 missing/exclusion。

### 13.5 生态有效性

离线窗口可能缺少实时节奏、消息并发、图片、表情和成员历史。Shadow 也只能部分接近真实发送
后的人际反馈。

### 13.6 伦理与治理限制

当前治理状态机没有伦理 authority、真实人员配置、受控存储或物理删除能力。All-visible consent
在大群中可能导致高昂招募成本和选择偏差，但不能因此降低为管理员代签。

### 13.7 自然度目标的副作用

过度追求“像真人”可能导致身份误导、模仿特定成员、强化不良群体语言或提高操纵感。论文应将
自然度限定为简洁、贴合上下文和不过度模板化，而不是隐瞒机器人身份或无限制模仿个体。

## 十四、可能的审稿质疑与准备方向

| 质疑 | 当前诚实回答 | 后续所需证据 |
|---|---|---|
| 这只是规则系统吗？ | 当前是可审计结构原型，贡献候选在任务分层、构念和证据治理组合 | 与学习模型、端到端 LLM 和启发式基线比较 |
| 六通道权重凭什么？ | 当前仅用于机械构念识别，不声称经验最优 | 真人 pilot、独立 calibration、敏感性分析 |
| Synthetic 全通过是否过于容易？ | 是合同一致性证据，不是效果证据 | untouched 真实群与 adversarial transfer |
| 标注者能否代表群成员？ | External judgment 与 participant self-report 被明确分离 | 经授权的参与者体验研究 |
| All-visible consent 是否不可扩展？ | 保守策略优先保护边界，承认选择偏差 | 伦理审查下比较可接受治理方案 |
| 自然语言是否真的更像群友？ | 尚未得到真人盲评证明 | 固定参与决策的语言 A/B |
| 是否跨模型有效？ | 尚未验证 | 至少两个 backbone 的同向复制 |
| 是否会变成 always-silent？ | 当前 synthetic 构念不能回答 | 真实 risk—coverage 与 recall floor |
| Hash 是否等于可信研究？ | Hash 只证明字节完整性，不证明构念或伦理有效 | 独立复现、开放协议、外部审计 |
| 治理演练是否证明已合规？ | 不证明；G0～G9 仅为 content-free mechanics | jurisdiction-specific review 与真实运营能力 |

## 十五、候选论文贡献表述

正式投稿前应根据系统文献检索收窄措辞。当前可使用以下草案：

1. 我们形式化了持续多人群聊中的主动参与与拒绝任务，将 speak/silence、社会动作和语言实现
   分为可独立评价的层级。
2. 我们提出一个基于即时社会角色、Agent 自身会话占用和六通道结构危险证据的风险敏感参与
   框架，并把沉默作为正式行动。
3. 我们构建了具有互斥通道 owner、精确 matched-pair 干预和完整群隔离分区的 synthetic
   construct benchmark，用于验证结构构念的机械可观测性，而不制造真人伤害标签。
4. 我们设计了独立、盲化、typed-missing-aware 的真人标注本体与 aggregate-only 统计工具，
   并通过 invented perturbation 验证工具敏感性。
5. 我们把 all-visible opt-in、撤回、删除、投诉、事故停止和角色分离实现为 fail-closed 治理
   状态机，使算法成功不能自动授权真人研究。
6. 我们公开保留概率化失败结果，并通过预注册、唯一 tracked execution、canonical replay 和
   精确 artifact 身份构建可审计证据链。

其中第 1～2 项是 Agent 方法贡献候选，第 3～6 项是测量、可信实验与研究治理贡献候选。是否
具有文献意义上的 novelty，必须在系统文献综述后判断。

## 十六、标题候选

### 方法与 Agent 方向

- **Who Gets to Speak? Risk-Sensitive Participation and Abstention for Multiparty Chat Agents**
- **Before Generating a Reply: Auditable Participation Control for Group-Chat Agents**
- **Situated Social Roles for Selective Participation in Multiparty LLM Agents**

### HCI / CSCW / Responsible AI 方向

- **Knowing When Not to Speak: Evidence-Bounded Participation for Group-Chat Agents**
- **From Structural Interruption Risk to Opt-In Governance in Multiparty Agent Research**
- **Auditable Abstention in Group Chats: Construct Validation, Human Annotation, and Consent Governance**

中文工作标题：

- 《先判断有没有发言权：面向多人群聊 Agent 的风险敏感参与与沉默》；
- 《从即时社会角色到证据边界：可审计的群聊 Agent 参与框架》；
- 《群聊机器人何时不该说话：结构风险、独立标注与 opt-in 治理》。

## 十七、摘要骨架候选

持续多人群聊中的智能体并不天然拥有每一轮发言权。直接让语言模型对每条消息生成回复，容易
将参与时机、对象选择和语言实现混为一体，并在封闭谈话、明确拒绝或机器人已经过度参与时
产生不恰当介入。我们研究一种证据边界内生化的分层参与框架：先从有界多人互动状态解析即时
社会角色和六类结构性插入压力，将沉默建模为正式行动，再在参与门禁通过后生成社会动作和自然
语言。为避免把合成结构冒充真人体验，我们进一步建立独立标注本体、typed missing 和聚类统计，
并把 all-visible opt-in、撤回、删除、投诉和研究停止实现为 fail-closed 治理状态机。当前结果
证明预注册 synthetic 构念、invented 标注工具扰动和 content-free 治理场景的机械一致性；尚不
构成真人接受度、伤害概率、真实群泛化或在线效果证据。后续工作将通过经授权的真实 ontology
pilot、完整群留出、跨模型复制和 shadow/online 研究检验该框架的外部有效性。

## 十八、建议论文图表

- Figure 1：候选窗口到 speak/silence、ReplyBrief 和语言实现的完整分层架构；
- Figure 2：A0～A5 参与决策拓扑；
- Figure 3：六通道 owner primitive 与 structural hazard 组合；
- Figure 4：synthetic → annotation → governance → pilot → shadow → online 证据阶梯；
- Figure 5：风险—覆盖率曲线与 calibration reliability diagram；
- Table 1：任务、角色、标签与 typed missing 定义；
- Table 2：A0～A5、R0～R6 消融结果；
- Table 3：跨群、跨模型和时段泛化；
- Table 4：人类盲评、参与者 self-report 和失败类型；
- Table 5：伦理治理门禁与真实执行状态。

## 十九、论文材料与复现索引

长期研究入口：

- `docs/calibrated-group-chat-participation-research-protocol.md`；
- `docs/paper-innovation-social-role-participation.md`；
- `docs/codegraph.md`。

Phase-11：

- `.trellis/tasks/archive/2026-07/07-19-participation-risk-construct-observability/research/phase-11-paper-innovation-candidate.md`；
- `.trellis/tasks/archive/2026-07/07-19-participation-risk-construct-observability/research/phase-11h-completion-audit.md`。

Phase-12：

- `.trellis/tasks/archive/2026-07/07-20-human-participation-construct-annotation/research/phase-12a-human-annotation-protocol-design.md`；
- `.trellis/tasks/archive/2026-07/07-20-human-participation-construct-annotation/research/phase-12e-tracked-mechanical-rehearsal-result.md`；
- `.trellis/tasks/archive/2026-07/07-20-human-participation-construct-annotation/research/phase-12f-completion-audit.md`。

Phase-13：

- `.trellis/tasks/07-20-human-annotation-ethics-governance/research/phase-13a-ethics-opt-in-governance-protocol.md`；
- `.trellis/tasks/07-20-human-annotation-ethics-governance/research/phase-13e-tracked-governance-rehearsal-result.md`；
- `.trellis/tasks/07-20-human-annotation-ethics-governance/research/phase-13f-completion-audit.md`。

论文写作时应从这些冻结记录提取数字和结论，不应只依赖本综合文档。若 task 归档，Phase-13
路径将移动到 `.trellis/tasks/archive/2026-07/07-20-human-annotation-ethics-governance/`。

## 二十、后续研究门禁与停止条件

### 可以立即进行

- 系统文献检索和 related-work mapping；
- 在不读取真实数据的前提下完善预注册、统计分析计划和 power simulation；
- 设计但不执行 consent、withdrawal、complaint 和 annotator wellbeing 材料；
- 准备受控存储、访问控制和删除验证的外部方案；
- 设计跨模型和自然语言盲评实验。

### 未满足外部条件前不得进行

- 采集或读取真实群聊；
- 招募参与者或标注员；
- 执行真实 consent；
- 开启真实 annotation pilot；
- 接入 shadow 或 production 发送路径；
- 宣称真人有效、合规、已物理删除或已经通过伦理审批。

### 下一大阶段的进入条件

只有在 responsible investigator/data controller、适用伦理/法律审查、批准材料、真实 all-visible
opt-in、受控存储和删除能力、招募/补偿/wellbeing 流程以及用户明确授权全部具备后，才能创建
新的独立研究任务开展真实 ontology pilot。该 pilot 必须生成新的 standalone research record，
不得通过追加本文来覆盖新阶段。

## 二十一、最终创新判断

当前最有潜力的创新不是某一条提示词、某一个角色枚举或某一个风险公式，而是以下组合：

1. 把群聊 Agent 的“发言权”从回复生成中独立出来；
2. 用即时社会角色和 Agent 自身占用状态解释参与资格；
3. 用互斥 owner 的六通道结构构念提供可审计风险证据；
4. 用 typed unknown 阻止结构证据越权成为真人伤害结论；
5. 用独立标注体系建立通向真人构念效度的桥梁；
6. 用 all-visible opt-in 治理状态机阻止工程成功自动授权真实研究；
7. 用冻结协议、负结果保真和唯一证据 artifact 保持研究过程可审计。

如果后续真人、跨群、跨模型和 shadow/online 证据支持核心假设，这一组合可形成一篇兼具
LLM Agent、多人交互、选择性预测和 Responsible AI 特征的论文。当前阶段更准确的定位是：

> 已建立一个方法论上完整、工程上可复现、证据边界清晰的候选创新框架；真实世界有效性仍需
> 在获得外部伦理和数据授权后独立验证。

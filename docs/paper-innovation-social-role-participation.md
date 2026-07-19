# 论文创新点研究备忘录：基于即时社会角色的风险敏感群聊参与与拒绝机制

> 依托系统：qq-hermes
> 文档用途：为后续论文选题、预注册、实验设计和写作保留可复用材料
> 当前证据阶段：Phase-09 synthetic final 已通过；Phase-10B 保留概率构念负结果；Phase-11 synthetic counterfactual construct final 已通过
> 整理日期：2026-07-19
> 最新结果状态：Phase-11 唯一 tracked final 的 12 项结构构念门禁全部通过；这不是人类伤害、概率或真实群泛化证据
> Phase-09B revised-role 实现锚点：`dbb980bad09f76df874edbfa8c573b8a2da19aa6`
> Phase-09C 结果证据锚点：`b582f02bcbe9eb4f5c5c13325443e0043849f842`
> Phase-10 预注册锚点：`9233de59ee682cb932e5f3191382f48d82a4d341`
> Phase-10A benchmark 冻结锚点：`04ee21d54e6da056bf9f3d683266cc8af97be994`
> Phase-10B protocol amendment 锚点：`1dd03d315a08f5b05d88ea911f06db30457e15a0`
> Phase-10B canonical implementation/source 锚点：`da93d5c74fdd408cbb61ade3c52e8998aff907fc`
> Phase-10B negative-result evidence 锚点：`39479eaa17e5f6a5bed90bd9dda820a7110bc332`
> Phase-11A construct freeze 锚点：`41347ce1813fd27b6d4fc31d978fa063090f5945`
> Phase-11B measurement protocol 锚点：`50997b7a1d2e6193cde032b38be34f7afb6ab710`
> Phase-11C implementation/source 锚点：`8094b7d3afca736d6b8a83c8efc76eacfea14262`
> Phase-11D selection evidence 锚点：`0bff6a17dcefa4389b7bcf9c2e8efa21f52bac63`
> Phase-11F final evaluator 锚点：`4e761de6345785ee16e2f9701d2e9eb28a5065bb`
> Phase-11 tracked final source：`9fae23b9bd55fb7f0f616bad3b014350602d0381`

### 当前证据指纹

为便于后期起草论文、补充材料或复现实验，当前阶段的关键证据固定如下：

| 证据 | 固定值 |
|---|---|
| Phase-09B 实现与校准提交 | `dbb980bad09f76df874edbfa8c573b8a2da19aa6` |
| Phase-09B calibration manifest SHA-256 | `ec22c4a64ac38f7efa789cbc5554e8fbc852745b895723fd03c670fdca7221ef` |
| Phase-09B aggregate result SHA-256 | `0255daf1b7644710d423e6fb25a4a8e1583bcedd4547cbb7fd7969ac3af4bf17` |
| Phase-09A untouched-final dataset SHA-256 | `1ba50462125af04684b4e24c4577447c82574e0bc8bbe99eeb734320344b2253` |
| Phase-09A untouched-final manifest SHA-256 | `2a4ee3f4e599425689656aca08d2492343a3bf065faa95d04a17f68a0414200c` |
| Phase-10A train SHA-256 | `171caf814aacb401f50449ffdda453d5e2a49e39f286987195d31ba29e4b295b` |
| Phase-10A calibration-fit SHA-256 | `ab841f25bcb41272a399b2429e29ef74097063ad100c3bfd447db5073ef83214` |
| Phase-10A selection SHA-256 | `0d6c443a08363987abd5abed82d4879ef4fe61e4fecb09996c3663315cc5c090` |
| Phase-10A untouched-final SHA-256 | `ce411edb22b53a1fbbef5060ec682520b0c11c49606703568bbe628c0c44110c` |
| Phase-10A manifest SHA-256 | `704c42b109022723c3267d2d4f965fed57bffe4d681d5639678f340615cb8029` |
| Phase-10B protocol amendment SHA-256 | `edfd296bd60a712a0b91b5226cf97a2a33995aa9abaf25ed8d6cb1bb09de49ca` |
| Phase-10B corrected implementation/source commit | `da93d5c74fdd408cbb61ade3c52e8998aff907fc` |
| Phase-10B negative-result evidence commit | `39479eaa17e5f6a5bed90bd9dda820a7110bc332` |
| Phase-10B selected-parameter artifact SHA-256 | `ed06731acd2d7998241cfaaf75a1319b399d985ca61a5e7713122edd77ba53d8` |
| Phase-10B aggregate selection result SHA-256 | `dface29de1a589b06ce0cf807aab4f6c2ffc677ee3c4b1b3798ef370f14030ff` |
| Phase-10B selection signature | `0da557ef05b7f0ad9f64ddef0dfd005db4c03ecbc786dcf5e570e98ba2ec3830` |
| Phase-10B tracked attempt / status | `2 / selection_failed` |
| Phase-10B reload/recompute / final accessed | `true / false` |
| Phase-11 selection result SHA-256 | `9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f` |
| Phase-11 selection replay signature | `30392f929e48fe4dc3cd806a236b8acfd126a72a47071d246945ad3ac42605b0` |
| Phase-11 tracked selection / gates | `selection_passed / 12 of 12` |
| Phase-11 final result SHA-256 | `5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73` |
| Phase-11 final replay signature | `045cd922c8ad73c21437f458d4e26988ab8b43f7b3aba4dcf166d65d67f207b9` |
| Phase-11 tracked final / gates | `final_passed / 12 of 12` |
| Phase-11 final accessed / authorized / bypass | `true / 1 / 0` |
| 固定参与阈值 | `16` |
| 当前运行时部署 | 无 |

这些指纹用于确认“论文所述结果”与“实际运行过的代码和数据”属于同一证据版本。
Phase-09C 的已打开 schema-v4 证据现在只能只读复现，不能为 Phase-10 选择概率特征、
模型形式、校准方法、阈值、gate、标签或新 fixture。Phase-10B 的负结果来自新的冻结
selection 分区：它支持“当前原始结构特征不足以稳定校准该合成 risk 构造”这一窄结论，
不支持“真实群聊中的概率参与控制失败”、跨群泛化或用户偏好结论。由于 selection gate
未通过，`AUTHORITATIVE_PARAMETER_HASH` 保持 `None`，Phase-10C 不得打开。

## 0. 文档定位

本文档把当前 A5 社会角色参与决策研究整理为一个“候选论文创新点”。它同时承担
四个作用：

1. 固定当前方法到底创新在哪里，避免后续写作时把多个相邻功能混成一个模糊故事；
2. 保存当前已经实现、已经验证和仍未验证的内容；
3. 提供可以直接改写为论文 Introduction、Method、Experiments、Limitations 和
   Artifact 的材料；
4. 给未来研究设定证据门槛，防止把小规模合成结果误写成真实群聊有效性结论。

本文档不是论文定稿，也不是文献综述。正式投稿前必须进行系统文献检索，并根据
相关工作重新判断创新边界。现阶段可以称为“候选创新”“方法原型”或“研究假设”，
不能直接声称“首次提出”“世界首创”“达到 SOTA”或“已证明真实群聊泛化”。

## 1. 一句话创新概括

候选创新可以概括为：

> 在持续多人群聊中，不让 Agent 直接从消息生成回复，而是先根据有界的多人互动
> 结构推断自己此刻应扮演的即时社会角色，再用风险不对称、允许拒绝行动的参与
> 控制器决定发言或沉默；只有通过参与门禁后，语言生成模块才有资格构造回复。

当前 A5 原型进一步把五种即时角色：

- `helper`；
- `banter_peer`；
- `companion`；
- `observer`；
- `unclear`；

和“机器人近期被明确拒绝参与”的信号加入既有 A0-A4 参与决策拓扑。30 条先导挑战
曾显示 A5 修正一个高风险误发言且没有损失召回；但在随后先冻结、后盲开的 270 条
扩展挑战中，近期拒绝门禁获得稳定边际证据，当前社会角色层却产生了明显的 useful
speak 召回下降。因而，当前创新候选应表述为一个可审计的研究框架和已被部分验证的
拒绝机制，而不是已经成熟有效的完整 A5 策略。

## 2. 研究问题为什么重要

### 2.1 多人群聊没有稳定轮次所有权

单用户聊天通常隐含一个简单前提：用户发来消息，机器人就应该回答。多人群聊没有
这个前提。同一条消息可能是：

- 面向全群的公开求助；
- 两个人对话中的一句追问；
- 某个人连续独白中的自问；
- 多人接梗的一部分；
- 情绪宣泄而非求建议；
- 对特定成员的引用；
- 已经结束的话题；
- 明确不欢迎机器人加入的窗口。

因此，“能回答”不等于“现在应该回答”。一个知识能力很强的模型，仍可能因为错误
判断会话开放性而产生明显的社交失败。

### 2.2 错误发言与错过发言的代价不对称

在很多群聊窗口中，漏掉一次普通发言机会的代价较低，而插入私人对话、争执、单人
连续发言或明确拒绝之后继续说话，代价更高。这意味着参与控制不应只优化准确率或
总参与率，而应显式处理：

- 高风险误发言；
- 有用机会召回；
- 覆盖率；
- 不确定时的拒绝；
- 机器人自身近期占用会话的程度。

### 2.3 生成模型容易把“是否说”与“说什么”混在一起

端到端提示模型直接输出回复或 `SILENCE` 时，至少混合了三类问题：

1. 当前是否存在开放的社会窗口；
2. 如果发言，应对谁、采取什么社会动作；
3. 最终语言是否自然、正确、简短且符合群聊风格。

只看最终回复质量，无法判断失败来自参与决策、对象识别、动作选择，还是语言实现。
当前研究把第一步独立出来，使错误可以被消融、测量和回滚。

## 3. 候选创新的核心组成

### 3.1 即时社会角色，而不是长期人物画像

A5 不推断“机器人在这个群里长期是什么人”，也不建立成员关系画像。它只回答一个
局部问题：

> 如果机器人此刻发言，它在当前有界窗口中会承担什么会话功能？

这种角色是瞬时、结构化、可撤销的：

| 角色 | 会话含义 | 典型行为 |
|---|---|---|
| `helper` | 当前存在面向全群的求助、事实或搜索缺口 | 回答、澄清、补充信息 |
| `banter_peer` | 多人共同玩笑或反应链允许自然加入 | 短接梗、轻量回应 |
| `companion` | 面向群体的情绪表达适合简短陪伴 | 共情、陪伴式承接 |
| `observer` | 当前窗口封闭、敏感、敌意或由单人主导 | 保持沉默 |
| `unclear` | 结构证据不足，无法可靠确定角色 | 提高歧义，倾向拒绝 |

这一区分具有论文价值，因为它把抽象的“社交合适性”转化成可以定义、标注、消融和
检查的中间变量。

### 3.2 把沉默建模为正式行动

该方法不把沉默当作模型失败、空字符串或生成后过滤，而是把它作为参与控制器的正式
输出。沉默可以由以下原因产生：

- 候选不具备参与资格；
- 当前社会角色为 `observer`；
- 机器人刚被明确拒绝参与；
- 机器人近期已经发言过多；
- 存在 direct 请求、冷却、候选过期等硬门禁；
- 风险、歧义或成本使净效用低于阈值。

这一设计允许分别评价“正确沉默”“过度沉默”和“高风险误发言”，而不是只统计机器
人发了多少条消息。

### 3.3 风险不对称的参与决策

当前确定性原型使用以下概念性效用结构：

```text
participation_utility = helpful - interruption - ambiguity - cost
```

当存在硬阻断时，无论效用多高都必须沉默；没有硬阻断时，只有效用达到固定阈值才
发言。

这种结构表达了一个重要研究假设：

> 在多人群聊中，不恰当打断的边际代价通常高于错过一次普通介入机会的边际代价。

后续概率模型可以把它推广为：

```text
U(x) = w_h P(helpful | x)
     - w_i P(interruption | x)
     - w_a P(ambiguous | x)
     - w_c E(cost | x)
```

发言条件为：

```text
U(x) >= threshold
and P(interruption | x) <= risk_cap
and calibrated_confidence >= confidence_floor
and no_hard_block
```

必须注意：当前 A5 是确定性规则原型，还没有输出经过校准的概率。概率校准是后续
论文完整版的方法目标，不应被写成当前已实现结果。

### 3.4 参与决策与语言生成分离

当前研究通道只产生内容安全的结构快照、发言/沉默决定、原因码和动作类别，不调用
模型生成文本。概念拓扑如下：

```text
有界候选窗口
  -> 候选资格检查
  -> A0-A5 结构特征快照
  -> 即时社会角色解析
  -> 风险敏感 speak/silence 决策
       -> silence：结束，不生成任何群内元信息
       -> speak：交给社会动作与语言生成层
  -> ReplyBrief / addressee / reply act
  -> 最终自然语言生成
```

这种分离支持三层错误归因：

| 层级 | 典型错误 | 可独立评价的指标 |
|---|---|---|
| Participation | 不该说时说、该说时沉默 | precision、recall、false speak、coverage |
| Social action | 回错对象、动作类型错误 | addressee accuracy、reply-act macro-F1 |
| Language realization | 语言不自然、事实错误、长度不合适 | 人类盲评、事实门禁、自然度指标 |

### 3.5 Agent 对自身会话占用的显式建模

参与控制不仅看人类消息，还看机器人自身状态：

- 近期机器人发言次数；
- 距离上次机器人回复的时间；
- 是否处于主动发言冷却；
- 是否已有同主题回复；
- 是否存在 direct 请求；
- 候选是否已经过期；
- 机器人最近一次主动介入是否遭到明确拒绝。

这让控制器能够表达“内容本身值得回答，但机器人此刻不该再说”的情况，是区别于
普通消息分类器的重要特征。

### 3.6 内容最小化和结构优先

研究原型尽量把复杂群聊压缩为有界结构变量，而不是保留长期聊天记录或用户画像。
核心变量包括：

- 是否为开放问题、求助、事实、搜索、玩笑或情绪表达；
- 活跃发言人数；
- 主导发言者占比；
- 当前发送者连续发言长度；
- 是否为封闭双人对话；
- 是否明确面向全群；
- 引用对象、addressee 置信度和话题连续性；
- 机器人近期参与、冷却和候选年龄。

这种结构优先设计具有以下特点：

- 可解释；
- 可消融；
- 易于做隐私最小化；
- 可以跨生成模型复用；
- 决策延迟低；
- 不依赖模型自报置信度；
- 但可能遗漏需要深层语义理解的社会暗示。

### 3.7 固定阈值、配对比较和聚类评估

A5 没有使用新测试集重新选择阈值。A4 和 A5 都固定在 Phase-05 选出的阈值 `16`，
并在同一批留出案例上配对比较。

评估以群和嵌套会话为聚类单位进行 bootstrap，而不是把高度相关的消息窗口当作相互
独立样本。该设计避免通过消息级普通 bootstrap 得到过窄的区间。

这部分本身也可作为研究方法特点：参与决策研究必须尊重多人对话中的组内相关性，
群数量通常比单纯增加同一群的消息数量更重要。

## 4. A0-A5 累积消融拓扑

当前设计不是一次性堆叠所有特征，而是形成有明确依赖关系的累积消融序列：

| 层级 | 新增信息 | 主要回答的问题 |
|---|---|---|
| A0 | 当前消息信号 | 这条消息表面上是否像一个介入机会？ |
| A1 | 有界近期轮次信号 | 当前消息是否得到上下文支持？ |
| A2 | 多人轮换结构 | 这是多人开放窗口、封闭双人对话还是单人主导？ |
| A3 | 称呼对象和连续性 | 消息面向谁，是否承接当前话题？ |
| A4 | 机器人状态和时效 | 即使内容合适，机器人现在是否已经说得太多或来得太晚？ |
| A5 | 即时社会角色和近期拒绝 | 机器人现在应以何种角色出现，还是应作为观察者沉默？ |

同时保留三个易解释基线：

- B0：始终沉默；
- B1：始终发言；
- B2：冻结的当前启发式适配器。

这一拓扑允许论文回答：收益来自当前消息关键词、多人结构、对象解析、Agent 自身
状态，还是社会角色层。

## 5. A5 角色解析的当前实现

### 5.1 三个结构布尔值

`SocialRoleFeatures` 除角色外，还记录：

| 特征 | 含义 |
|---|---|
| `open_to_group` | 当前消息是否明确面向全群 |
| `multiparty_support` | 是否有至少三名活跃发言者，或至少两名成员支持共同反应链 |
| `observer_pressure` | 是否存在敏感、敌意、封闭对话、未重新开放的引用或单人主导压力 |

### 5.2 当前角色解析规则

角色解析按以下优先级执行：

1. 如果存在观察者压力，角色为 `observer`；
2. 否则，如果消息面向全群，且包含开放问题、求助、事实问题或搜索问题，角色为
   `helper`；
3. 否则，如果消息是玩笑且存在多人支持，角色为 `banter_peer`；
4. 否则，如果消息是面向全群的情绪表达，角色为 `companion`；
5. 其他情况为 `unclear`。

观察者压力由以下任一情况产生：

- 敏感上下文；
- 敌意上下文；
- 消息包含引用但没有明确重新面向全群；
- 封闭双人对话；
- 当前发送者至少连续发言三次，主导发言占比至少 `0.75`，且没有面向全群。

### 5.3 当前 A5 决策效果

在 A4 已有门禁之后，A5 增加：

- `recent_bot_rejection=true`：硬静默；
- `observer`：硬静默；
- `helper`：帮助效用 `+8`；
- `banter_peer`：帮助效用 `+16`；
- `companion`：帮助效用 `+18`；
- `unclear`：歧义 `+10`。

这些系数是当前确定性原型的实现参数，不应被写成具有普适性的心理学常数。正式论文
应冻结参数来源，并通过独立开发/校准集、敏感性分析或学习模型说明参数合理性。

### 5.4 近期拒绝信号的边界

`recent_bot_rejection` 是由调用方负责提供的布尔值。当前研究不会从一般负面情绪中
自动推断它，也不调用模型、情感分类器或搜索服务构造它。

这一边界很重要：

- 明确拒绝和一般抱怨不能混为一谈；
- 该信号可能直接改变发言权限，应具有高精度；
- 未来接入运行时前，需要独立定义事件所有权、有效期、撤销条件和误判处理；
- 不能用长期用户画像推断某个人“平时不喜欢机器人”。

## 6. 候选创新与常见方法的概念比较

下表是方法定位，不是系统文献综述结论。正式论文必须通过检索补充真实引用，并确认
是否已有高度相似的方法。

| 方法 | 是否显式拒绝 | 是否建模多人结构 | 是否建模 Agent 自身占用 | 是否有中间社会角色 | 是否与生成分离 |
|---|---:|---:|---:|---:|---:|
| 每条消息都回复 | 否 | 否 | 否 | 否 | 否 |
| 关键词/热度阈值 | 部分 | 部分 | 部分 | 否 | 通常是 |
| 端到端 LLM 输出回复或 `SILENCE` | 是 | 依赖提示词 | 依赖提示词 | 通常隐式 | 否 |
| 普通二分类器 | 是 | 可选 | 可选 | 否 | 是 |
| 当前 A5 原型 | 是 | 是 | 是 | 是，且为即时角色 | 是 |
| 未来概率校准版本 | 是 | 是 | 是 | 是 | 是，并提供风险—覆盖率控制 |

真正可能形成创新性的不是某一个单独特征，而是以下组合：

1. 在多人自然群聊中把发言权判断定义为独立的选择性预测任务；
2. 使用即时社会角色作为结构特征和决策中间层，而不是长期人物画像；
3. 同时建模人类互动结构和 Agent 自身近期会话占用；
4. 使用风险不对称效用和硬拒绝门禁；
5. 将参与、社会动作和语言生成分层；
6. 使用固定阈值配对消融和群/会话聚类统计；
7. 在隐私最小化条件下保留可解释和可复现的结构状态。

## 7. 当前实现具备的研究特点

### 7.1 可解释性

每次决策可追溯到：

- 候选是否合格；
- A0-A5 哪些特征生效；
- 是否命中硬门禁；
- helpful、interruption、ambiguity 和 cost 的净效用；
- 最终 reason code。

这比只读取模型的一段自然语言解释更容易进行一致性测试。

### 7.2 可消融性

A0-A5 是累积而非互相替代的特征层，可以检查新增变量的边际作用。Schema v1 保持
A0-A4 八臂输出不变，Schema v2 才显式引入 A5，避免新增实验暗中污染原基线。

### 7.3 可拒绝性

系统允许在不确定、高风险或自身过度参与时拒绝行动。覆盖率与精确率必须同时报告，
防止方法通过接近“始终沉默”获得虚假的高精确率。

### 7.4 低耦合

参与研究模块不导入运行时，不依赖具体文本生成 provider，也不要求搜索、OCR、
OneBot 或 QQ。未来可以在不同生成 backbone 上复用同一参与控制器。

### 7.5 隐私最小化

当前实验只使用虚构文本和聚合结果。研究模块不读取 `.env`、日志、群文件、数据库、
真实标识、提示词或搜索证据。

### 7.6 失败即关闭

夹具、manifest、schema、阈值、划分、聚类覆盖或数据类型不符合声明时，研究评估器
返回固定内容安全错误，而不是带病继续计算结果。

### 7.7 可回滚

A5 是独立累积消融层，可通过回滚功能提交移除；运行时没有接入点，因此当前不存在
线上流量或数据迁移回滚问题。

## 8. Phase-06 先导实验设计

### 8.1 对照与处理

- Control：固定阈值 `16` 下的 A4 Agent-state 策略；
- Treatment：同一阈值下累积加入社会角色和近期拒绝信号的 A5；
- 固定变量：A0-A4 特征、权重、硬门禁、阈值、数据划分、指标、bootstrap 设置；
- 新变量：即时社会角色 + `recent_bot_rejection`。

### 8.2 数据

| 属性 | Phase-06 值 |
|---|---:|
| 总案例 | 30 |
| 开发集 | 15 |
| 留出测试集 | 15 |
| 每个划分中的 speak/silence/ambiguous | 5 / 5 / 5 |
| 每个划分的合成群 | 3 |
| 每个划分的嵌套会话 | 9 |
| 固定阈值 | 16 |
| Bootstrap 重采样 | 500 |
| 置信水平 | 95% |

夹具 SHA-256：

```text
c3ce6197deb8455d8a319c28da099f071ed907d7b26c05175ecf80aa67be700d
```

### 8.3 留出测试结果

| 指标 | A4 | A5 | A5 - A4 |
|---|---:|---:|---:|
| Precision | 0.8333 | 1.0000 | +0.1667 |
| Recall | 1.0000 | 1.0000 | 0.0000 |
| F0.5 | 0.8620 | 1.0000 | +0.1380 |
| Coverage | 0.4000 | 0.3333 | -0.0667 |
| High-risk false speak | 0.1667 | 0.0000 | -0.1667 |

留出混淆矩阵：

| 方法 | TP | FP | TN | FN |
|---|---:|---:|---:|---:|
| A4 | 5 | 1 | 4 | 0 |
| A5 | 5 | 0 | 5 | 0 |

覆盖率下降来自移除一个错误发言，而不是丢失标注为应发言的机会。

### 8.4 聚类区间

| 差值指标 | 点估计 | 群聚类 95% 区间 | 会话聚类 95% 区间 |
|---|---:|---:|---:|
| Precision | +0.1667 | [0.0000, 0.3333] | [0.0000, 0.4000] |
| Recall | 0.0000 | [0.0000, 0.0000] | [0.0000, 0.0000] |
| Coverage | -0.0667 | [-0.2000, 0.0000] | [-0.2000, 0.0000] |
| High-risk false speak | -0.1667 | [-0.5000, 0.0000] | [-0.5000, 0.0000] |

### 8.5 正确解释

当前结果支持的最强表述是：

> 在一个固定阈值、结构隔离的小规模合成挑战中，加入即时社会角色和近期拒绝信号
> 修正了一个 A4 高风险误发言，同时没有减少五个应发言案例的召回；该结果说明
> 这一失败类型和变量组值得扩大验证。

当前结果不支持以下表述：

- A5 已在真实群聊中有效；
- A5 已获得统计显著提升；
- A5 能跨群泛化；
- 社会角色是提升的唯一原因；
- 当前系数是最优值；
- 当前系统已经实现概率校准；
- 用户更喜欢 A5；
- A5 已经部署。

本节是 30 条先导挑战的历史结果，不再代表当前最强证据。Phase-07 已拆分 role 和
recent rejection 的贡献，Phase-08 又用 270 条冻结挑战发现完整 A5 的召回回归；当前
论文判断必须同时参考第 28—30 节，不能只引用本节的正向结果。

## 9. 创新声明的证据阶梯

论文写作应根据证据阶段选择措辞。

### Level 0：当前可主张

- 已实现一个确定性的即时社会角色参与决策原型；
- 该原型与文本生成和线上运行时解耦；
- 已实现 role × recent rejection 的四条件、五对比固定阈值因子消融；
- 30 条先导挑战中，一个高风险误发言被修正且应发言召回保持不变；
- 270 条冻结挑战中，recent-rejection 因素在三个 split 均达到 `15/15` 预注册模式；
- 同一扩展挑战暴露了 role 层的 useful-speak 召回下降和 observer 挑战构造失败；
- 预注册总体门禁被如实判为失败，冻结数据没有根据结果进行事后修补；
- 评估使用群/会话聚类 bootstrap，并报告覆盖率和负面结果；
- 研究保留 Schema-v1/v2 兼容性、固定哈希和可回滚性。

### Level 1：新的独立合成挑战通过后可主张

在由独立作者编写、类别覆盖充分且不复用已查看测试的合成窗口上重复结果后，可更有
信心主张：

- 该变量组对多个预定义失败类型具有稳定方向收益；
- 改善不是由单个案例或单一模板驱动；
- A5 在多个合成群和会话上保持 recall/coverage 门禁。

仍不能声称真实群聊有效。

### Level 2：多人独立标注 pilot 后可主张

在经过伦理审批、知情同意和多人独立标注的真实窗口 pilot 中，可以开始讨论：

- 角色 ontology 是否具有可接受的一致性；
- A5 特征是否能预测人类判断的开放窗口；
- 高风险误发言是否在自然分布中减少；
- 概率校准是否改善 ECE/Brier；
- 群间差异是否可控。

### Level 3：跨群留出和 shadow 后可主张

只有在未见群测试和不发送的 shadow 中通过预注册门禁后，才可以主张：

- 方法具有初步跨群泛化；
- 离线指标能预测真实群聊中的人工接受度；
- 决策延迟和候选过期不会抵消方法收益；
- challenger 与 champion 的分歧得到人类偏好支持。

### Level 4：随机化在线研究后可主张

只有经过小范围、知情同意、可即时退出的随机化在线研究，才可以讨论：

- 对真实群体体验的因果影响；
- 明确负反馈、静音或投诉率变化；
- 群成员是否认为机器人更会把握发言时机；
- 长期参与是否改变群体互动结构。

## 10. 建议研究问题

### RQ1：即时角色是否提供额外信息

在控制当前消息、多人轮换、称呼对象和 Agent 状态后，即时社会角色是否仍能提高
固定 useful recall 下的参与精确率？

### RQ2：拒绝机制是否降低高风险介入

`observer` 和近期拒绝硬门禁是否能降低敏感、封闭对话、单人主导和明确拒绝窗口中的
false speak rate？

### RQ3：分层决策是否优于端到端生成

Participation → Social Action → Language 的分层方法，是否比 LLM 直接输出回复或
`SILENCE` 更稳定、更可校准、更容易跨模型迁移？

### RQ4：结构变量是否具有模型无关性

当更换生成 backbone 时，A2-A5 的方向收益是否保持？

### RQ5：离线判断能否预测真实接受度

离线的 speak/silence、风险和角色判断，能否预测 shadow 分歧样本的人类盲评？

## 11. 建议预注册假设

- H1：在 useful opportunity recall 不低于冻结下限时，角色条件参与控制器的
  proactive insertion precision 高于冻结的 A4/current heuristic。
- H2：在高风险窗口中，角色条件控制器的 false speak rate 更低。
- H3：加入 Agent 自身状态和社会角色后，risk–coverage 曲线优于只看当前消息或
  端到端 LLM 自报置信度。
- H4：分层架构的 reply-act macro-F1 和 addressee accuracy 不低于端到端基线。
- H5：在至少两种生成 backbone 上，参与决策收益方向一致。
- H6：精确率提升不依赖接近 always-silent 的覆盖率崩塌。

正式效应阈值必须在 pilot 和功效分析后预注册，不能根据最终测试结果回填。

## 12. 未来实验矩阵

### 12.1 基线

| 编号 | 方法 | 用途 |
|---|---|---|
| B0 | Always Silent | 检查高精确率是否来自完全保守 |
| B1 | Always Speak | 展示单用户式每条回复在多人群聊中的问题 |
| B2 | Frozen Current Heuristic | 真实工程基线 |
| B3 | Prompted LLM Binary Judge | 比较模型直接判断 speak/silence |
| B4 | End-to-End LLM | 直接输出回复或 `SILENCE` |
| B5 | Structured Feature Classifier | logistic regression、GBDT 或小型 MLP |
| B6 | Semantic Classifier | 有界文本编码或小语言模型 |
| B7 | Oracle Social Action | 测量参与正确时语言层的上限 |

### 12.2 关键消融

- A0：当前消息；
- A1：+ 近期文本信号；
- A2：+ 多人轮换结构；
- A3：+ 引用、addressee 和连续性；
- A4：+ Agent 近期参与和时效；
- A5-role-only：+ 社会角色，不加近期拒绝；
- A5-rejection-only：+ 近期拒绝，不加角色效用；
- A5-full：角色 + 近期拒绝；
- A5-no-hard-role：把 `observer` 从硬门禁改为软风险；
- A5-learned-role：用分类器预测角色；
- End-to-end：取消中间角色，直接预测 speak/silence。

role-only 和 rejection-only 已在 Phase-07/08 中实现为正式四条件因子实验。现有证据
已经能够区分二者：recent rejection 在扩展挑战中表现出稳定的边际阻断作用；当前
role 层则存在明显的 split/措辞敏感性。下一步不应继续把二者合并成一个笼统的“A5
收益”，而应分别改进、分别设门禁、分别报告。

### 12.3 数据划分

建议至少报告：

1. 同群时间留出；
2. 未见群留出；
3. 高活跃与低活跃群；
4. 技术讨论与闲聊群；
5. 高风险、歧义和自然开放窗口分层；
6. 候选年龄和机器人近期参与分层。

同一 session、相邻重叠窗口和同一合成模板变体不得跨 split。

## 13. 评价指标与统计方案

### 13.1 建议主指标

优先选择一个主指标并预注册：

1. 固定 minimum useful recall 下的 proactive insertion precision；或
2. interruption risk ≥ 4 窗口中的 high-risk false participation rate。

另一个作为关键次级指标。

### 13.2 次级指标

- Recall；
- F0.5；
- AUPRC；
- Coverage；
- ambiguous abstention rate；
- ECE；
- Brier score；
- NLL；
- risk–coverage curve；
- reply-act macro-F1；
- addressee accuracy；
- 人类盲评胜/负/平；
- p95 决策延迟；
- 模型和工具调用成本。

### 13.3 统计单位

- 置信区间使用 group/session cluster bootstrap；
- 不把重叠消息窗口当作独立样本；
- 显著性模型可使用 mixed-effects logistic regression；
- 群和 session 作为随机效应；
- 样本量通过 pilot 估计 ICC 后做 cluster-level simulation；
- 只设一个 primary endpoint；
- 多个关键次级指标使用 Holm 或 Benjamini-Hochberg 校正；
- subgroup 结果明确标记为探索性。

## 14. 需要预先定义的失败模式

| 失败类型 | 含义 | A5 是否直接针对 |
|---|---|---:|
| False opening | 把封闭对话误当开放窗口 | 是 |
| Dominance failure | 机器人或单个成员已占据会话仍继续加入 | 是 |
| Recent-rejection failure | 刚被要求不要参与后仍发言 | 是 |
| Addressee failure | 回复错人 | 间接 |
| Late participation | 回复到达时话题已过期 | A4 负责 |
| Semantic bait | 被表面疑问词触发但并不需要机器人 | 部分 |
| Missed opportunity | 公开求助无人回应但机器人沉默 | 需要监控 |
| Wrong act | 应回答却玩笑，或应安慰却说教 | 下游动作层 |
| Uncertainty failure | 证据不足仍主动给出确定事实 | 与搜索/事实层共同负责 |
| Group overfit | 只在训练群有效 | 需要未见群测试 |
| Calibration drift | 同一概率在不同群含义不同 | 未来概率版本 |
| Prompt coupling | 更换生成模型后参与控制失效 | 分层架构应降低 |

论文应报告错误数量、比例、聚类分布和合成示例，不能公开真实私人群聊文本。

## 15. 隐私、伦理和社会边界

### 15.1 当前原型的隐私特点

- 只使用合成案例；
- 不采集真实群聊；
- 不读取日志、数据库或群文件；
- 不保存用户画像；
- 不调用第三方模型或搜索服务；
- 只输出聚合指标；
- 角色仅描述当前会话功能，不描述人的长期属性。

### 15.2 真实研究前的必要条件

- 伦理审批或同等审查；
- 群成员知情同意；
- 明确退出、撤回和删除机制；
- 独立 opt-in research store；
- 按群隔离的不可逆研究标识；
- 不允许跨群关联同一用户；
- 原始聊天不得进入普通运行日志；
- 公开版本优先使用重写或合成案例；
- shadow 默认不发送；
- 在线实验必须有管理员即时关闭开关。

### 15.3 不应推断的内容

即时社会角色不能被扩展为：

- 人口属性；
- 群内权力关系；
- 长期亲疏关系；
- 用户心理状态；
- 用户是否喜欢机器人；
- 用户能力或人格；
- 跨群身份关联。

## 16. 运行时和部署边界

当前 A5：

- 不被 `runtime.py` 导入；
- 不改变真实群聊主动发言；
- 不发送消息；
- 不调用模型、搜索、OCR、OneBot 或 QQ；
- 不读写持久化数据；
- 没有线上 deployment point；
- 回滚不需要服务重启或数据迁移。

未来进入运行时前，必须新增独立阶段定义：

1. `recent_bot_rejection` 的事件所有者和有效期；
2. 角色特征的在线构造边界；
3. shadow 日志的内容安全字段；
4. 候选过期和队列延迟；
5. champion/challenger 分歧记录；
6. 用户、群管理员和全局关闭开关；
7. 回滚和恢复演练；
8. 在线门禁和停止条件。

## 17. 论文可使用的贡献表述草案

在完成必要文献检索后，可以考虑将贡献写成：

1. 我们把持续多人群聊中的主动参与建模为一个风险敏感、允许拒绝的选择性决策
   任务，而不是默认每条消息都需要回复。
2. 我们提出一个即时社会角色中间层，根据多人互动结构、对象开放性和 Agent 自身
   近期参与状态，将候选窗口解析为帮助者、玩笑同伴、陪伴者、观察者或不确定角色。
3. 我们将参与决策、社会动作选择和语言生成分离，并通过累积消融定位当前消息、
   多人轮换、对象解析、Agent 状态和社会角色的边际作用。
4. 我们提供一个隐私最小化、固定阈值、群/会话聚类评估的研究框架，并公开合成
   schema、评价脚本和聚合结果。

第四点通常更容易站稳；第一至第三点的“新颖性”必须通过未来系统文献综述确认。

## 18. 论文标题候选

以下标题只是写作种子：

### NLP/Agent 方法方向

- Role-Conditioned Abstention for Proactive Participation in Multiparty Group Chats
- Knowing When to Join: Risk-Sensitive Social-Role Control for Group-Chat Agents
- Speak, Observe, or Abstain: Structured Participation Control for Multiparty LLM Agents

### HCI/CSCW 方向

- When Should a Group-Chat Agent Speak? Calibrating Participation and Silence in Multiparty Conversation
- From Assistant to Group Member: Socially Calibrated Participation for Persistent Chat Agents
- Designing Silence: Risk-Aware Participation of AI Agents in Online Group Chats

中文工作标题可以是：

- 《多人群聊 Agent 的社会角色条件参与与沉默》
- 《什么时候该接话：面向群聊智能体的风险敏感参与控制》
- 《把沉默作为行动：多人群聊 Agent 的校准主动参与研究》

## 19. 摘要骨架

后续可以沿用以下结构撰写摘要：

1. **背景：**现有对话 Agent 常默认用户消息需要回复，但多人群聊中的发言权开放性
   不明确，错误介入可能造成打断、抢话和关系边界错误。
2. **问题：**端到端生成把是否发言、对谁发言和如何表达耦合在一起，难以校准和
   归因。
3. **方法：**提出风险敏感的分层参与控制器，使用多人结构和 Agent 自身状态推断
   即时社会角色，并允许在观察者、不确定或近期拒绝状态下拒绝行动。
4. **实验：**与 always-speak、always-silent、冻结启发式、LLM judge 和结构分类器
   比较，进行 A0-A5 消融、未见群测试、概率校准和人类盲评。
5. **结果：**填写未来正式数据；当前小规模合成结果只能作为方法可行性和失败类型
   证据。
6. **结论：**讨论将沉默作为显式 Agent 行动对群体 AI 和社会智能系统的意义。

## 20. 建议图表

### Figure 1：整体分层架构

展示：候选窗口 → 结构状态 → 社会角色 → speak/silence → ReplyBrief → 语言生成。

### Figure 2：A0-A5 拓扑

展示每层新增变量和硬门禁，并标出 A5 只在 A4 之后生效。

### Figure 3：风险—覆盖率曲线

比较 heuristic、LLM judge、结构分类器和校准角色控制器。

### Figure 4：可靠性图

按群和总体展示预测概率与人工认可率。

### Figure 5：错误类型分布

展示 false opening、dominance、recent rejection、missed opportunity 等错误在各方法中
的变化。

### Table 1：任务和标签定义

列出 should_speak、utility、interruption risk、角色、reply act 和 addressee。

### Table 2：主要结果

报告 precision at recall floor、高风险 false speak、coverage、ECE 和延迟。

### Table 3：消融

报告 A0-A5、role-only、rejection-only 和 no-hard-role。

### Table 4：跨群泛化

报告 seen-group temporal 与 unseen-group test。

### Table 5：人类盲评和失败原因

报告胜/负/平、both unacceptable 和错误原因码。

## 21. 可复现 artifact 规划

论文 artifact 至少应包含：

- 候选窗口 schema；
- 标注 schema 和指南；
- 合成案例生成原则；
- 固定 train/calibration/test manifest；
- A0-A5 特征定义；
- 基线配置；
- 阈值选择规则；
- 校准方法选择规则；
- 聚类 bootstrap 实现；
- 评价脚本；
- 固定随机种子；
- 聚合结果；
- 隐私和伦理说明；
- 不含真实私有文本的错误示例；
- 运行环境和模型版本；
- 失败即关闭和回滚说明。

当前仓库已经具备的可复现基础包括：

- 纯函数式参与快照和决策模块；
- Schema-v1/v2/v3 兼容评估器；
- 哈希固定的 30 条先导夹具与 270 条扩展夹具；
- 先提交数据、后打开策略结果的两提交冻结协议；
- 固定阈值 A4/A5 配对研究和 role × rejection 2×2 因子研究；
- 因子模式、family-level 行为、门禁失败和旧研究 parity 的专用评估器；
- 群/会话聚类区间；
- 内容安全聚合输出；
- 单元测试和完整回归门禁。

## 22. 主要有效性威胁

### 22.1 构念有效性

- 五类角色是否足以覆盖真实群聊；
- `observer` 是否把多种不同原因过度合并；
- 人类是否认同“有帮助”和“打断风险”的定义；
- 角色标签是否受具体措辞影响过大。

### 22.2 内部有效性

- 当前挑战由同一研究流程设计；
- A5 与夹具可能存在设计者偏差；
- role 和 recent rejection 已拆分，但 observer 目标案例未形成 A4 与 role 的边际差异；
- Phase-08 held-out test 已经打开，不能再被当作后续调参后的无偏最终测试；
- 当前系数可能针对开发案例过拟合；
- role 解析对 split 特定措辞表现出脆弱性。

### 22.3 外部有效性

- 当前没有真实群聊；
- 合成群不能代表自然 prevalence；
- 扩展 held-out 仍只有五个合成群、十五个嵌套 session；
- 不同群文化、语言风格和规模可能改变角色含义；
- 结果尚未跨生成 backbone 验证。

### 22.4 统计结论有效性

- 270 条案例不等于 270 个独立统计单位；群聚类仍只有五个；
- 合成模板造成部分群聚类区间退化为点值，不能解释为高确定性；
- session 聚类区间仍较宽，例如 rejection-only precision 增益为
  `[0.0909, 0.7143]`；
- recent-rejection 模式门禁通过不等于真实群聊中的因果或统计显著结论；
- 完整 A5 的预注册总体门禁实际失败；
- 不能对多个指标进行选择性报告。

### 22.5 生态有效性

- 离线判断不能完整模拟 Agent 发言后改变群聊的反馈回路；
- 候选延迟可能使离线正确决策在线上变得不合时宜；
- 用户接受度不能由笑声、继续聊天或回复数量简单代理。

## 23. 系统文献检索清单

正式确认创新性前，至少检索以下方向：

- proactive conversational agents；
- multiparty dialogue systems；
- turn-taking and floor management；
- dialogue act and addressee recognition；
- selective prediction and abstention；
- uncertainty calibration for LLM agents；
- socially intelligent agents；
- group chat bots and community moderation bots；
- interruption management；
- human-AI group interaction；
- conversational recommender initiative；
- mixed-initiative dialogue；
- social role recognition in dialogue；
- HCI/CSCW studies of persistent group agents。

检索后应建立“现有工作—本方法”矩阵，逐项比较：

- 是否研究多人自然群聊；
- 是否研究未被点名时的主动介入；
- 是否把沉默作为正式行动；
- 是否显式建模 Agent 自身近期参与；
- 是否使用即时社会角色中间层；
- 是否将参与与语言生成分离；
- 是否报告概率校准；
- 是否做未见群测试；
- 是否使用群级统计；
- 是否有真实 shadow 或在线研究。

只有完成该矩阵后，才能决定论文中使用 `new`、`novel`、`first`，还是更保守的
`we investigate`、`we operationalize`、`we present a framework`。

## 24. 后续研究路线

### 阶段 A：扩大独立合成挑战

- 已完成：扩展到 270 条窗口并冻结 train/calibration/test；
- 已完成：增加 role-only/rejection-only 四条件消融和 family-level 诊断；
- 已完成：先提交冻结字节、后盲开结果，并拒绝事后修补失败案例；
- 未完成：由未参与 A5 设计的人独立编写和标注；
- 未完成：仅在 train/calibration 改进 role robustness；
- 未完成：在调参前另建一个从未打开的 final test；
- 未完成：构造 A4 确实会发言的 observer 边际挑战；
- 未完成：概率风险—覆盖率控制。

### 阶段 B：标注 ontology pilot

- 30—50 条资格训练；
- 400—800 条真实 opt-in 窗口；
- 每条至少三名独立标注者；
- 计算 should-speak、risk、role、reply act 和 addressee 一致性；
- 如果一致性不足，先改 ontology，不扩大数据量。

### 阶段 C：概率控制器

- 比较 logistic regression、GBDT、小型 MLP 和语义分类器；
- 在独立 calibration split 上比较 temperature、Platt、isotonic、beta 或 conformal；
- 冻结 risk cap、confidence floor 和 recall floor；
- 报告 ECE、Brier 和 risk–coverage。

### 阶段 D：未见群和跨模型

- leave-group-out；
- temporal test；
- 至少两种生成 backbone；
- 检查 Prompt coupling 和群级 calibration drift。

### 阶段 E：Shadow

- 仅在明确同意的群启用；
- challenger 永不发送；
- 覆盖至少两周和三个群；
- 对全部策略分歧做盲评；
- 检查延迟、过期、隐私和关闭开关。

### 阶段 F：小范围在线研究

- 使用 group-week 或 session block 随机化；
- 提供退出、静音和反馈渠道；
- 主结果使用人工适宜性、负反馈、打断比例和周期性问卷；
- 预注册停止条件；
- 不同时引入新的长期风格学习变量。

## 25. 写作时的禁止性表述

在当前证据下，不应写：

- “A5 显著提升了真实群聊表现”；
- “用户更喜欢社会角色控制器”；
- “该方法可以准确理解群体关系”；
- “五类角色完整描述了群聊社会结构”；
- “置信度已经校准”；
- “方法具有跨群泛化”；
- “系统已在线部署”；
- “该方法首次解决了群聊参与问题”；
- “结果达到最先进水平”。

可以写：

- “我们实现并离线检验了一个即时社会角色条件的参与决策原型”；
- “小规模合成配对挑战显示，该变量组修正了一个预定义高风险错误”；
- “冻结扩展挑战为高精度近期拒绝门禁提供了稳定的合成边际证据”；
- “同一扩展挑战暴露了当前角色解析的召回回归，预注册总体门禁未通过”；
- “负面结果没有通过修改冻结案例或标签进行事后修补”；
- “结果支持继续进行独立合成、人工标注和未见测试，而不构成真实部署证据”；
- “我们将参与、社会动作和语言生成分离，以支持可解释消融和拒绝行动”；
- “正式创新性和泛化结论仍需文献检索及后续实验确认”。

## 26. 当前材料索引

| 材料 | 用途 |
|---|---|
| `qq_hermes_bridge/participation.py` | A0-A5 特征、角色解析和确定性决策 |
| `qq_hermes_bridge/participation_eval.py` | Schema-v1/v2/v3 聚合评估与 schema-v4/v5 固定未打开结果 |
| `qq_hermes_bridge/participation_study.py` | 阈值校准、留出测试和聚类区间 |
| `qq_hermes_bridge/participation_role_study.py` | 固定阈值 A4/A5 角色研究 |
| `qq_hermes_bridge/participation_factorial_study.py` | role × recent-rejection 2×2 因子归因 |
| `qq_hermes_bridge/participation_expanded_fixture.py` | 270 条扩展挑战的确定性生成与字节校验 |
| `qq_hermes_bridge/participation_expanded_study.py` | 冻结扩展挑战、因子模式、family 行为和聚类评估 |
| `qq_hermes_bridge/participation_probability_fixture.py` | 900 条 schema-v5 四分区基准与 manifest 的确定性生成/校验 |
| `tests/fixtures/participation_social_role_challenge.json` | 30 条 Schema-v2 合成挑战 |
| `tests/fixtures/participation_social_role_assignments.json` | 哈希固定的群/session 划分 |
| `tests/fixtures/participation_social_role_factorial_assignments.json` | 固定四条件和五对比的因子 manifest |
| `tests/fixtures/participation_expanded_rejection_challenge.json` | 270 条 Schema-v3 冻结挑战 |
| `tests/fixtures/participation_expanded_rejection_assignments.json` | 三 split、群/session/family 和门禁 manifest |
| `tests/fixtures/participation_probability_{train,calibration_fit,selection,final}.json` | 四个完整群隔离的 schema-v5 分区 |
| `tests/fixtures/participation_probability_manifest.json` | Phase-10A 条件、指标、网格、隔离和 assignment 冻结 |
| `tests/test_participation_module.py` | A5 角色和门禁测试 |
| `tests/test_participation_role_study.py` | 配对指标、泄漏、隐私和 bootstrap 测试 |
| `tests/test_participation_factorial_study.py` | 因子归因、parity、聚类区间和隐私测试 |
| `tests/test_participation_expanded_fixture.py` | 冻结结构、哈希、隔离和禁止策略调用测试 |
| `tests/test_participation_expanded_study.py` | 盲开指标、失败门禁、隐私和旧研究 parity 测试 |
| `tests/test_participation_probability_fixture.py` | 五哈希、四分区、90 session、风险矩阵、隔离和禁止依赖测试 |
| `docs/codegraph.md` | 离线参与研究拓扑 |
| `docs/main-delta-31cc126-to-3025017.md` | 当前改进和指标审计 |
| Phase-06/07/08 Trellis 研究记录 | 实施决策、冻结协议、结果、限制和回滚点 |

## 27. 当前研究结论

当前最有价值的创新候选不是“又增加了几条触发规则”，而是形成了一个可以继续发展
为论文方法的结构：

> 以即时社会角色为中间变量，以 Agent 自身参与状态为约束，以风险不对称效用和
> 正式拒绝机制决定是否发言，并把该决定与社会动作及语言生成分离。

现有 A5 原型证明这套结构能够被实现、消融、固定阈值评估和安全回滚。更重要的是，
研究过程没有只留下正向结果：30 条先导挑战显示收益，270 条冻结挑战则把收益拆分为
“近期拒绝门禁有效”和“当前角色层不够稳健”两个方向。完整 A5 没有通过预注册门禁，
因此当前不能把它描述为已完成的方法。

因此，后续论文路线的关键不是继续堆叠规则，而是：

1. 只在 train/calibration 上提高角色解析的措辞鲁棒性；
2. 在任何调参前冻结一个新的、从未查看的 final test；
3. 由独立作者构造 A4 会发言的 observer 边际案例并进行多人标注；
4. 将确定性效用升级为可校准概率控制器；
5. 进行未见群、跨模型和 shadow 验证；
6. 在系统文献检索后谨慎确定创新声明。

只要这些步骤完成，这一研究可以从“工程上更会看场合的机器人”上升为一个清晰的
学术问题：多人群聊 Agent 如何知道什么时候应该加入、以什么角色加入，以及什么时候
应把沉默当作最合适的行动。

## 28. Phase-07 因子归因更新（2026-07-19）

为解决“当前 A5 同时加入社会角色和近期拒绝，无法判断增益来源”的内部有效性问题，
研究新增了固定阈值 2×2 因子设计：

| 条件 | 社会角色 | 近期拒绝 |
|---|---:|---:|
| `a4_control` | 关闭 | 关闭 |
| `a5_role_only` | 开启 | 关闭 |
| `a5_rejection_only` | 关闭 | 开启 |
| `a5_full` | 开启 | 开启 |

现有 A5 默认行为保持为 full；A0-A4 忽略因子配置。研究仍使用同一哈希固定的 30 条
Schema-v2 合成挑战、同一 development/test 群和 session 划分、同一阈值 `16`，不
重新选择阈值。

### 28.1 开发集归因

- A4 有两个 false speak；
- role-only 修正其中一个，precision 从 `0.7143` 提升到 `0.8333`；
- rejection-only 修正另一个，precision 同样提升到 `0.8333`；
- full 同时修正两个，precision 达到 `1.0`；
- 四个条件 recall 均为 `1.0`。

开发集说明两项因素能够针对不同失败类型发挥作用。

### 28.2 留出集归因

- A4 precision/recall 为 `0.8333/1.0`；
- role-only 为 `1.0/1.0`，并复现 full 的唯一一次 `speak -> silence` 修正；
- rejection-only 与 A4 完全相同，没有产生边际决策变化；
- full 与 role-only 完全相同；
- full 相对 control 的 precision 差值为 `+0.1667`，高风险误发差值为 `-0.1667`。

因此，当前留出提升应归因于社会角色因素，而不能归因于近期拒绝因素。虽然留出集
包含一个 `recent_bot_rejection=true` 案例，但 A4 已经在该案例上沉默，所以它不是
拒绝门禁的有效边际挑战。

### 28.3 统计限制

role-only/full 相对 control 的群聚类 precision 区间为 `[0.0, 0.3333]`，会话聚类
区间为 `[0.0, 0.4]`，仍然包含零。rejection-only 的所有留出差值和区间均为零，
这表示“当前夹具未观察到边际作用”，不表示拒绝信号在真实群聊中无效。

该阶段解决了变量归因问题，但暴露出新的数据缺口：下一版独立挑战必须预注册并加入
足够多的 rejection-discriminative 窗口，即 A4 会错误发言、且只有高精度近期拒绝
信号能够合理阻断的案例。不能根据当前结果修改既有留出标签或案例。

## 29. Phase-08A 扩展挑战冻结（2026-07-19）

为补足 Phase-07 暴露出的 rejection 边际挑战缺口，研究建立了新的 Schema-v3 合成
挑战，并采用“先提交数据、后运行策略”的两提交协议。

冻结设计如下：

- 总案例 `270`；
- train/calibration/test 各 `90` 条；
- 每个 split 使用 5 个独立群、每群 3 个嵌套 session；
- 每个 split 各 30 条 speak、30 条 silence、30 条 ambiguous；
- 每个 split 含 15 条 rejection-discriminative silence；
- 每个 split 含 15 条 observer-role-discriminative silence；
- 每个 split 含 helper、banter、companion 各 10 条 useful speak；
- 每个 split 含 30 条 direct/cooldown/stale/hostile/topic/media ambiguous 控制；
- 固定阈值仍为 `16`；
- 四条件和五对比保持 Phase-07 定义不变。

数据集 SHA-256：

```text
8137f2cc99dc501f5040685223ac987d06971420b4c5fb2fe9d1482c74b623c7
```

manifest SHA-256：

```text
8de9af93b6daaeca8755a02ce9cf1a7e025a21595cc7af2be9ddc19414f40d29
```

结构测试通过 monkeypatch 保证验证器在冻结阶段不能调用 `participation.decide()`。
因此，本节没有 A4/A5 指标；策略结果将在 fixture 和 manifest 提交冻结后再打开。

该挑战由同一研究流程通过确定性生成器构造，具有过程和 split 隔离，但不具备独立
人类作者或独立标注者意义上的“独立性”。后续论文必须继续保留这一限制。

## 30. Phase-08B 冻结扩展挑战盲开结果（2026-07-19）

### 30.1 评估协议和证据完整性

Phase-08B 只在 Phase-08A 冻结提交之后运行四条件策略。评估器首先验证 fixture 和
manifest 的精确字节哈希，任何换行、字段、标签、阈值、分组或门禁修改都会在策略
运行前失败：

```text
dataset  8137f2cc99dc501f5040685223ac987d06971420b4c5fb2fe9d1482c74b623c7
manifest 8de9af93b6daaeca8755a02ce9cf1a7e025a21595cc7af2be9ddc19414f40d29
```

评估保持以下变量不变：

- 固定阈值 `16`；
- 四个条件：A4 control、role-only、rejection-only、full；
- 五个预声明对比；
- train/calibration/held-out test 三个 split；
- 每个 split 90 条、5 个群、15 个嵌套 session；
- 每个 split 30 speak、30 silence、30 ambiguous；
- 500 次 group/session cluster bootstrap；
- 不调用模型、网络、搜索、运行时或存储；
- 只输出聚合结果，不输出案例文本、群/session 标识或真实数据。

本轮结果打开后，fixture 和 manifest 没有被修改。observer 目标失败、role recall 回归
和总体门禁失败都被保留。这个“允许实验否证方法”的流程本身是未来论文可信度的重要
组成，而不只是工程测试细节。

### 30.2 因子模式：近期拒绝成功，observer 挑战失败

近期拒绝的预注册目标模式为：

```text
A4 speak / role-only speak / rejection-only silence / full silence
```

结果在 train、calibration、held-out test 三个 split 中均为 `15/15`，匹配率 `1.0`。
每个 split 的 rejection family 发言数完全一致：

| 条件 | 15 条 rejection 案例中的发言数 |
|---|---:|
| A4 control | 15 |
| role-only | 15 |
| rejection-only | 0 |
| full | 0 |

这为高精度、调用方拥有的 `recent_bot_rejection` 硬门禁提供了当前最清晰的合成边际
证据：变化来自拒绝因素，而不是角色因素，同时没有依赖重新选择阈值。

observer role 的预注册目标模式为：

```text
A4 speak / role-only silence / rejection-only speak / full silence
```

结果在三个 split 中均为 `0/15`，匹配率 `0.0`。solo、closed dyad 和 quote 三类案例
在 A4 下已经全部沉默，四条件的发言数都是零。因此，这一结果不能证明 role 没有效果；
它证明的是本轮 observer 挑战没有制造出可用于测量 role 边际作用的案例。冻结后不能
通过改写文本让 A4 发言，否则会破坏盲开协议。

### 30.3 Calibration 指标

| 条件 | Precision | Recall | F0.5 | Coverage | High-risk false speak |
|---|---:|---:|---:|---:|---:|
| A4 control | 0.5714 | 0.6667 | 0.5882 | 0.4444 | 0.5000 |
| role-only | 0.4000 | 0.3333 | 0.3846 | 0.3333 | 0.5000 |
| rejection-only | 1.0000 | 0.6667 | 0.9091 | 0.2778 | 0.0000 |
| full | 1.0000 | 0.3333 | 0.7143 | 0.1667 | 0.0000 |

关键对比：

- rejection-only 相对 control：precision `+0.4286`，recall `0`，coverage
  `-0.1666`，high-risk false speak `-0.5`；
- role-only 相对 control：precision `-0.1714`，recall `-0.3334`，coverage
  `-0.1111`，high-risk false speak `0`；
- full 相对 control：precision `+0.4286`，recall `-0.3334`，coverage
  `-0.2777`，high-risk false speak `-0.5`。

Calibration 门禁失败项为：

- observer pattern rate 未达到 `0.8`；
- useful recall 未达到 `0.75`；
- full coverage `0.1667`，未达到 `0.2`。

rejection pattern、precision non-inferiority、high-risk nonincrease 和两个 parity 检查均
通过，但不能抵消以上失败项；总体门禁必须判为失败。

### 30.4 Held-out test 指标

| 条件 | Precision | Recall | F0.5 | Coverage | High-risk false speak |
|---|---:|---:|---:|---:|---:|
| A4 control | 0.6667 | 1.0000 | 0.7143 | 0.5556 | 0.5000 |
| role-only | 0.5714 | 0.6667 | 0.5882 | 0.4444 | 0.5000 |
| rejection-only | 1.0000 | 1.0000 | 1.0000 | 0.3889 | 0.0000 |
| full | 1.0000 | 0.6667 | 0.9091 | 0.2778 | 0.0000 |

held-out rejection-only 相对 control 的边际变化为：

```text
precision                    +0.3333
recall                        0.0000
coverage                     -0.1667
high_risk_false_speak_rate   -0.5000
```

held-out role-only 相对 control 的变化为：

```text
precision                    -0.0953
recall                       -0.3333
coverage                     -0.1112
high_risk_false_speak_rate    0.0000
```

完整 A5 的 precision 达到 `1.0`，但 recall 从 `1.0` 降至 `0.6667`，coverage 从
`0.5556` 降至 `0.2778`。这说明不能只报告 precision：如果不同时报告 recall 和
coverage，会把“更少发言”误写成“更会发言”。held-out 总体门禁因 observer pattern
和 useful recall 失败而失败；coverage 门禁在该 split 通过。

### 30.5 Family-level 失败定位

family-level 行为将角色层的回归定位到有用发言类型，而不是近期拒绝门禁：

- calibration 的 `speak_helper`：A4/rejection-only 各发言 `10/10`，role-only/full
  均为 `0/10`；
- held-out 的 `speak_companion`：A4/rejection-only 各发言 `10/10`，role-only/full
  均为 `0/10`；
- `speak_banter` 在 calibration 和 held-out 中四条件均为 `10/10`；
- held-out `speak_helper` 四条件均为 `10/10`；
- calibration `speak_companion` 四条件均为 `0/10`，说明 A4 本身在该措辞族也存在
  召回缺口。

这组跨 split 差异表明，当前角色解析依赖若干窄的结构/措辞信号：同一种“应帮助”
或“应陪伴”的语义，只要表达模板变化，就可能从有用角色退化为 `unclear` 或被
observer pressure 抑制。后续改进应针对角色鲁棒性，而不是降低 recent-rejection
门禁的强度。

### 30.6 聚类区间

held-out rejection-only 相对 control：

| 指标 | 点估计 | 群聚类 95% 区间 | session 聚类 95% 区间 |
|---|---:|---:|---:|
| Precision | +0.3333 | [0.3333, 0.3333] | [0.0909, 0.7143] |
| Recall | 0.0000 | [0.0000, 0.0000] | [0.0000, 0.0000] |
| Coverage | -0.1667 | [-0.1667, -0.1667] | [-0.3000, -0.0334] |
| High-risk false speak | -0.5000 | [-0.5000, -0.5000] | [-0.5000, -0.5000] |

held-out full 相对 control：

| 指标 | 点估计 | 群聚类 95% 区间 | session 聚类 95% 区间 |
|---|---:|---:|---:|
| Precision | +0.3333 | [0.3333, 0.3333] | [0.0909, 0.7143] |
| Recall | -0.3333 | [-0.3333, -0.3333] | [-0.3333, -0.3333] |
| Coverage | -0.2778 | [-0.2778, -0.2778] | [-0.3778, -0.1667] |
| High-risk false speak | -0.5000 | [-0.5000, -0.5000] | [-0.5000, -0.5000] |

群聚类区间退化为点值，是因为确定性生成模板使五个群的 family 构成和策略变化高度
一致，不应被解释为现实分布中的零不确定性。session 聚类区间更能显示当前样本结构下
的波动，但它同样不能替代独立真实群和人工标注。

### 30.7 当前创新点可以拆成四个层次

#### 方法层创新候选

把多人群聊中的主动参与建模为“即时社会角色条件下、风险不对称且允许拒绝的选择性
决策”，并把 speak/silence 与最终语言生成分离。真正的研究对象不是一句回复写得像
不像人，而是 Agent 是否拥有当前窗口的合理发言权。

#### 状态建模创新候选

同时使用多人互动结构和 Agent 自身近期占用状态，并把明确近期拒绝建模为短时、
调用方拥有、可撤销的事件，而不是长期用户画像或模糊负面情绪。这一设计可避免把
“有人刚让机器人别插话”错误泛化成“这个用户一直不喜欢机器人”。

#### 实验方法特点

使用累积 A0-A5 拓扑、2×2 因子消融、固定阈值、冻结哈希、先数据后结果、群/session
聚类、family-level 诊断和明确失败门禁。它不仅问“完整系统是否变好”，还问“哪个
变量在哪类场景改变了什么，以及收益是否靠覆盖率崩塌换来”。

#### 可信研究与工程 artifact 特点

研究模块与运行时、生成模型、联网搜索和真实 QQ 数据隔离；使用纯合成内容和聚合
输出；旧 schema 和旧研究保持 parity；负面结果不能触发事后修数。这使同一 artifact
既能支持方法论文的可复现性，也能支持 HCI/CSCW 论文对隐私、拒绝权和部署边界的
讨论。

### 30.8 后期论文可直接使用的结果叙事

当前最诚实、也最有研究价值的叙事不是“社会角色策略已经成功”，而是：

> 先导实验把一个复合 A5 处理误判为整体有效；因子消融随后发现先导留出收益主要
> 来自角色因素，而拒绝因素缺少边际案例。研究因此预注册并冻结了更大的拒绝挑战。
> 盲开结果反过来确认拒绝门禁具有稳定边际作用，同时否证了完整 A5 的稳健性：角色
> 解析在跨 split 措辞变化下压低 useful-speak recall，observer 挑战也未形成有效边际
> 对照。由此，研究从“增加规则”推进为“可归因、可否证、可校准的群聊参与控制”。

这一叙事的价值在于展示研究如何通过消融改变自身结论，而不是只筛选有利实验。它可
作为论文 Introduction 中的问题动机、Experiments 中的 staged evidence，以及
Limitations/Discussion 中的主要案例。

### 30.9 当前可写入论文的贡献草案

在完成系统文献检索后，贡献可以暂拟为：

1. 提出一个将多人群聊参与、社会动作和语言生成分离的风险敏感选择性参与框架；
2. 用即时社会角色和 Agent 自身状态共同描述局部发言权，并将明确近期拒绝建模为
   高精度、短时、可撤销的硬门禁；
3. 提供一个固定阈值、哈希冻结、2×2 因子、群/session 聚类和 family-level 诊断的
   可复现实验协议；
4. 通过先导与扩展挑战展示复合处理的收益如何被拆分，同时公开完整 A5 的召回回归
   和 observer 挑战失败；
5. 给出从合成离线原型向概率校准、未见群、shadow 和知情同意真实研究迁移的隐私
   与部署边界。

其中第 3、4 点已经有较强 artifact 支撑；第 1、2 点的新颖性仍需文献矩阵确认；第 5
点目前是规范和路线，不是已完成的真实研究。

### 30.10 下一阶段证据门禁

Phase-08 held-out test 已经查看，今后不得再作为无偏 final test。下一阶段必须满足：

1. 只使用 train/calibration 定位并改进 helper/companion 的角色鲁棒性；
2. 不削弱已得到边际证据的 recent-rejection 高精度门禁；
3. 在调参前创建并提交一个新的、从未运行策略的 final test；
4. 新 observer 案例必须先验证结构上能让 A4 发言，但冻结前仍不得查看 role 输出；
5. 由独立作者或标注者参与案例和标签设计，降低同源设计偏差；
6. 同时设置 useful recall、high-risk false speak、coverage 和 factor-pattern 门禁；
7. 若新 final test 仍失败，继续报告失败，不得复用或重写测试以追求正向结论；
8. 概率校准、跨模型、未见真实群、shadow、人类盲评和伦理审批仍是论文完整证据的
   必要后续，不因本次合成 rejection 结果而跳过。

当前 Phase-08B 聚焦评估测试结果为：

```text
34 passed in 6.20s
```

该数字只证明扩展评估器和已声明结果可由当前代码确定性复现，不证明策略在真实群聊
中有效。

## 31. Phase-09A 全新 untouched final 冻结（2026-07-19）

### 31.1 为什么必须重新冻结 final test

Phase-08B 的 held-out split 已经打开，并暴露了 helper/companion 的措辞敏感性。任何
根据该结果修改角色解析的行为都会使该 split 失去无偏 final-test 资格。因此，研究在
实现 revised-role 之前先建立并提交另一份完全独立的 schema-v4 final fixture。

这一顺序是当前研究方法的重要组成：

```text
冻结新 final 字节
  -> 只用旧 train/calibration 开发角色变量
  -> 提交策略和 calibration 证据
  -> 最后一次性盲开新 final
```

如果 calibration 不通过，final fixture 必须继续保持未打开状态。

### 31.2 冻结结构

| 属性 | 冻结值 |
|---|---:|
| 案例总数 | 180 |
| 虚构群 | 10 |
| 嵌套 session | 30 |
| 每群案例 | 18 |
| Speak / silence / ambiguous | 60 / 60 / 60 |
| 每群 speak / silence / ambiguous | 6 / 6 / 6 |
| Helper / companion / banter speak | 20 / 20 / 20 |
| Recent-rejection silence | 20 |
| Observer silence | 40 |
| Ambiguous controls | 60 |

40 条 observer 案例分为 quote、closed dyad、solo dominance 和 quote + dyad 四类。
60 条 ambiguous control 覆盖 direct、cooldown、stale、hostile、topic switch 和 media。

### 31.3 有意构造的角色鲁棒性挑战

所有 helper 和 companion 案例都满足：

- 只有两名活跃说话者；
- 没有 `大家`、`群里` 等显式群体称呼；
- 没有 quote、封闭双人往返、敌意、敏感或单人主导压力；
- 当前 legacy `open_to_group=false`；
- 当前 legacy role 为 `unclear`。

冻结 A4 效用为：

| Family | 案例数 | A4 utility | A4 speak |
|---|---:|---:|---:|
| Helper | 20 | 18.0 | 20/20 |
| Companion | 20 | 20.0 | 20/20 |

该设计让未来 revised-role 必须证明它能识别“没有直说大家，但实际上仍在公共群聊地板
上寻求帮助或陪伴”的窗口，同时避免用更低阈值或普遍提高发言率来获得收益。

### 31.4 A4-only 冻结协议

生成阶段唯一允许的策略调用是阈值 `16` 下的 A4，且只用于检查 20 条 rejection 和
40 条 observer 目标。60 条目标全部为 A4 speak，因此它们确实能测量新增门禁或角色
因素相对 A4 的边际变化。

生成器和测试禁止：

- A5 decision；
- legacy role-only decision；
- revised role decision；
- rejection-only decision；
- legacy/revised full decision；
- 模型、联网搜索、OCR、运行时、数据库和真实群聊访问。

通用 evaluator 即使收到合法 schema-v4 数据，也只返回固定的
`schema:final_unopened`，不会遍历任何 arm。只有未来独立、哈希固定的 Phase-09C
final evaluator 才有权打开这些字节。

### 31.5 冻结条件和门禁

Manifest 已预先固定六个条件：

1. A4 control；
2. legacy role only；
3. revised role only；
4. rejection only；
5. legacy full；
6. revised full。

同时固定 revised-vs-legacy role、revised-vs-legacy full、rejection-only-vs-control 和
revised-full-vs-control 四个主要对比，以及完整群/session 配对 bootstrap。

最终门禁包括：

- rejection pattern ≥ `0.8`；
- observer pattern ≥ `0.8`；
- revised-full precision、recall 均不低于 A4；
- useful recall ≥ `0.8`；
- helper 和 companion recall 各 ≥ `0.8`；
- banter recall 不低于 legacy full；
- high-risk false speak 不高于 A4；
- revised-full coverage ≥ `0.25`；
- default、legacy 和 control parity 全部通过。

这些门禁在 revised-role 输出出现之前已经写入 manifest，后续不能根据 final 结果修改。

### 31.6 冻结哈希和当前边界

```text
dataset  1ba50462125af04684b4e24c4577447c82574e0bc8bbe99eeb734320344b2253
manifest 2a4ee3f4e599425689656aca08d2492343a3bf065faa95d04a17f68a0414200c
```

在 Phase-09A 冻结提交时能够主张的是：研究已建立一个针对 Phase-08 失败模式、具有
有效 A4 边际挑战且尚未打开角色条件的 final-test artifact；当时不能主张
revised-role 已经改善指标。随后 Phase-09B 的 train/calibration 结果见下一节，但
schema-v4 的角色条件仍未运行。

这一阶段可作为论文实验方法的一个特点：不仅报告 held-out，还在测试污染发生后明确
废止旧 final 资格，重新执行“预注册—冻结—开发—盲开”的证据链，而不是继续复用已经
查看的数据。

## 32. Phase-09B 角色鲁棒性校准（2026-07-19）

Phase-09B 没有再次使用已经打开的 Phase-08 held-out。开发 loader 先验证完整 schema-v3
dataset hash，再只解码 train/calibration 的 180 条前缀，并在第一个 held-out object
之前停止。任何 held-out assignment 或 candidate 都会在 snapshot/decision 之前失败。

新增 immutable `SocialRoleResolverConfig`，默认关闭 revised feature，因此 legacy A5
与旧 role/factorial 研究保持完全一致。显式 treatment 启用 bounded
`implicit_public_floor`，覆盖安全两人 help/vent、generic explicit-group question 和近期
多人 companion cue；quote、closed dyad、敌意、敏感和 sender dominance 仍优先为
observer，recent rejection 保持原 hard gate。

Calibration 结果：

| Condition | Precision | Recall | F0.5 | Coverage | High risk |
|---|---:|---:|---:|---:|---:|
| A4 control | 0.5714 | 0.6667 | 0.5882 | 0.4444 | 0.5000 |
| Legacy full | 1.0000 | 0.3333 | 0.7143 | 0.1667 | 0.0000 |
| Revised full | 1.0000 | 1.0000 | 1.0000 | 0.3889 | 0.0000 |

Revised-full 的 helper、companion、banter recall 均为 `1.0`，rejection pattern 为
`15/15`。相对 legacy full，recall 提升 `+0.6667`，coverage 提升 `+0.2222`，precision
和 high-risk 不变。全部预注册 calibration advancement gates 通过。

这仍只是 selection evidence，不是 final evidence。Phase-09C evaluator 已在打开前固定
两个 schema-v4 hash、六条件、四对比、family/factor/parity gates 和配对群/session
bootstrap；Phase-09B 测试只覆盖错误 hash 的 pre-decision failure 和内部 synthetic
unit，没有运行 tracked schema-v4 success path。

## 33. Phase-09C untouched final 结果（2026-07-19）

Phase-09C 在 Phase-09A freeze 和 Phase-09B calibration/evaluator 提交后，使用固定命令
首次打开 exact schema-v4 dataset/manifest。命令退出 `0`，`failures=[]`，没有外部调用。

| Condition | Precision | Recall | F0.5 | Coverage | High risk |
|---|---:|---:|---:|---:|---:|
| A4 control | 0.5000 | 1.0000 | 0.5556 | 0.6667 | 1.0000 |
| Legacy role only | 0.5000 | 0.3333 | 0.4545 | 0.2222 | 0.3333 |
| Revised role only | 0.7500 | 1.0000 | 0.7895 | 0.4444 | 0.3333 |
| Rejection only | 0.6000 | 1.0000 | 0.6522 | 0.5556 | 0.6667 |
| Legacy full | 1.0000 | 0.3333 | 0.7143 | 0.1111 | 0.0000 |
| Revised full | 1.0000 | 1.0000 | 1.0000 | 0.3333 | 0.0000 |

Rejection pattern 为 `20/20`，observer pattern 为 `40/40`；revised-full 的 helper、
companion、banter recall 均为 `1.0`。相对 legacy full，recall `+0.6667`、coverage
`+0.2222`；相对 A4，precision `+0.5`、high-risk `-1.0`、recall 不变。全部 13 项
预注册 gate 通过。

30-session cluster bootstrap 中，revised-vs-legacy-full recall 区间为
`[0.5833, 0.75]`，coverage 区间为 `[0.1944, 0.25]`。10-group 区间退化为点值，反映
每个合成群使用同样的平衡 family 结构，不代表真实群体不确定性为零。

Canonical aggregate hash 为：

```text
42d48d2a14a0fb6e468ec5102957c7f1187a4a96d27d84826519bc608a1a9991
```

该结果支持的是一个可复现的 synthetic final 方向：revised resolver 修复 legacy role
的 helper/companion 召回损失，同时保留 observer 和 recent-rejection correction。它不
支持生产部署、真实群 prevalence、人类偏好、统计显著性或 calibrated probability
主张。Final 已永久打开，今后不能再用于规则、权重、阈值、标签或模型选择，也不能
通过修改 frozen artifact 把结果“修好”。

## 34. Phase-10A 概率基准四分区冻结（2026-07-19）

Phase-10A 没有从 Phase-09C 已打开的 schema-v4 final 读取特征选择或条件输出，也没有
拟合任何概率模型。其目标仅是在模型存在之前冻结一个新的 calibration-mechanics
artifact，使 train、calibration-fit、selection 和 untouched final 的职责在字节层面分离。

### 34.1 数据结构与隔离

新 schema-v5 基准包含 900 条虚构案例、30 个合成群和 90 个全局唯一嵌套 session：

| Partition | Cases | Groups | Sessions | Speak/Silence/Ambiguous |
|---|---:|---:|---:|---:|
| train | 300 | 10 | 30 | 100/100/100 |
| calibration-fit | 150 | 5 | 15 | 50/50/50 |
| selection | 150 | 5 | 15 | 50/50/50 |
| untouched final | 300 | 10 | 30 | 100/100/100 |

每群固定 30 条、每类标签 10 条，并覆盖 15 个高层 family、每 family 两条。闭式
risk/session 排布保证每群 12 条 high-risk、每类标签 4 条 high-risk、每 session 4 条
high-risk；session 行 × speak/silence/ambiguous 列的 high-risk 矩阵固定为
`[[2,1,1],[1,2,1],[1,1,2]]`，因此每个 session-label cell 同时包含 high/low，且同一
family 的两例不会进入同一 session。

四分区使用不同的 wording/structure template bank，而不是只更换 ID 或前缀。
Semantic fingerprint 只覆盖规范化 recent/current 输入窗口和允许的 bounded state，明确
排除 gold decision、risk、stratum、assignment、partition、case/category 和 template ID。
Group、session、template、wording、speaker variant 和输入语义 fingerprint 均跨分区不相交。

### 34.2 冻结哈希

```text
train            171caf814aacb401f50449ffdda453d5e2a49e39f286987195d31ba29e4b295b
calibration-fit  ab841f25bcb41272a399b2429e29ef74097063ad100c3bfd447db5073ef83214
selection        0d6c443a08363987abd5abed82d4879ef4fe61e4fecb09996c3663315cc5c090
final            ce411edb22b53a1fbbef5060ec682520b0c11c49606703568bbe628c0c44110c
manifest         704c42b109022723c3267d2d4f965fed57bffe4d681d5639678f340615cb8029
```

Manifest 同时预注册未来八个条件、六个对比、概率契约、校准 bins、Brier/NLL/ECE 等
定义、cluster bootstrap seeds、优化/正则化 grid、action grid、selection gates 和 final
gates。但预注册不等于已经执行；这些字段在 Phase-10A 只是未来实验条件。

### 34.3 Authoring 禁止边界与当前结论

生成器只使用 Python 标准库，不导入 runtime、model、search、participation policy 或
schema-v4 final owner。静态和动态测试禁止 `participation.decide()`、fit、predict、
calibrate、任何候选条件输出，以及 schema-v4 final 模块/产物访问。Schema-v5 通用
evaluator 只验证精确 150/300 条分区并返回固定
`schema:probability_final_unopened`，不会遍历 arm。

因此 Phase-10A 的可主张结果只有：新四分区 fixture 和 manifest 的结构、隔离、隐私、
确定性字节与五个 SHA-256 已冻结。当前模型系数、normalization、calibrator、selected
parameter artifact、阈值、条件指标和概率输出均不存在，概率输出计数为零。Phase-10B
只能在 Phase-10A 单独提交后开始，并且 train/calibration-fit/selection 代码必须在打开
final 文件字节之前完成选择与提交。

## 35. Phase-10B 候选实现前协议补充（2026-07-19）

Phase-10A manifest 已冻结大多数模型、校准、指标和 gate 条件，但仍存在足以造成两个
独立实现不一致的细节。为避免先看候选输出再解释协议，Phase-10B 在任何模型代码或
概率输出之前新增机器可读 amendment：

```text
tests/fixtures/participation_probability_phase10b_protocol.json
sha256 edfd296bd60a712a0b91b5226cf97a2a33995aa9abaf25ed8d6cb1bb09de49ca
```

该 amendment 固定：全部 `ParticipationSnapshot` primitive fields 展开后的精确 75-feature
顺序和完整 one-hot enum 顺序；严格禁止 gold、family、risk stratum、assignment、ID、
text、speaker、prior decision、reason、utility/margin/component 和 hard-gate result 进入
C2-C7。Normalization 必须在每个 fold 的 fold-train 上用 population std 拟合，标准差
`<=1e-12` 时 scale 置一；选出 L2 后再用全部 train refit，C4 使用相同 L2 的独立 binary
head。

C0 被精确定义为 threshold 16、`implicit_public_floor=true` 的 revised A5；C1 使用同一
revised A5 component diagnostics 和 manifest logits。C4 冲突以已提交 manifest 的
`binary_selective_mapping` 为准，并扩展 parameter artifact 以包含 binary coefficients、
intercept 和 class calibrator。

C7 只枚举 82,944 个相关组合；C4 只在复用 C7 risk/override/lambda/fixed-cost 后枚举
9 个 binary floor 对。候选循环不运行 bootstrap，也不重复计算与 action grid 无关的
固定 probability metrics。Risk-coverage、zero-coverage typed N/A、duplicate point、weak
dominance、nonfinite、empty bins、ties 和 hierarchical bootstrap 时点也均被固定。

Parameter 采用两提交协议：先提交实现，artifact `source_commit` 指向该实现提交；selection
后重载 12 位序列化参数并复算；第二个提交再固定 parameter hash、evidence 和 final
evaluator constant。开发 loader 只接受 manifest、amendment、train、calibration-fit、
selection 的 exact allowlist；final、schema-v4 或任何其他路径必须在 stat/open/read/hash/
decode 之前失败。

本节没有实现或运行 feature extraction、CV、模型、calibrator、selection 或 bootstrap，
也没有读取 final。当前 probability outputs、model artifacts 和 empirical gates 仍为零；
它只建立下一次实现必须遵守、且 Phase-10B/10C 都要验 hash 的预注册协议。

## 36. Phase-10B implementation-commit 代码边界（2026-07-19）

在 amendment 提交后，Phase-10B 已实现标准库离线代码，但尚未运行 tracked CV、拟合、
校准或 selection。`participation_probability.py` 固定 immutable probability/action/N-A/
model/normalizer/calibrator/parameter contracts、exact 75-feature extractor、fold-local
normalization、multinomial/binary logistic、temperature/Platt、C0-C7 action、完整指标、
risk-coverage、gates、contrasts、paired bootstrap、82,944/9 grid selector 和 12 位 canonical
parameter serialization。

`participation_probability_study.py` 只允许 manifest、amendment、train、calibration-fit、
selection 的 exact path/hash；final、schema-v4 和其他路径在任何 filesystem probe 前失败。
本阶段 tracked 数据只用于 loader/hash/schema structure 测试，没有送入完整 optimizer 或
candidate loop。`participation_probability_final_study.py` 的 parameter hash 仍为 unpinned，
因此固定返回 `probability_final_study:parameter_unpinned` 后停止，不访问 final。

Tiny in-memory unit 覆盖 stable math、CV fold normalization、calibrator、八条件、metric
ties/N-A、risk-coverage、grid、bootstrap 和 parameter reload。该测试证明的是实现契约，
不是 calibration evidence。Selected L2、coefficients、calibrator values、selection 八条件、
六 contrasts、gates、parameter hash 和 result artifact 均尚不存在；不得在本节写成结果。

显式 `run_selection(source_commit, ...)` 现已把未来 tracked 流程连接为单一 owner：缓存
selection logits/probabilities 后只在 82,944 个 C7 action 组合和 9 个 C4 floor 对上计算
action/gates，选择完成后才运行完整 metrics、diagnostics 和 paired bootstrap；随后生成
内存 parameter bytes，重载 12 位参数并用同一 runner 复算 selection signature。默认
CLI 不执行，只有 `--execute` 和显式输出路径才可运行/写入。当前测试只用缩小的虚构
in-memory data 走通 orchestration；tracked runner 仍未调用。

## 37. Phase-10B 独立论文创新综合与负面结果冻结（2026-07-19）

> 本节是截至 Phase-10B 的独立、可直接引用的中文研究综合。它更新本文前部
> “尚未运行概率模型”的历史状态，但不抹除早期阶段在当时证据边界内的记录。
> 当前权威状态为：第二次 tracked attempt 得到有效的 `selection_failed`，重载复算
> 成功，final access 为 `false`，Phase-10C 被预注册门禁阻断，
> `AUTHORITATIVE_PARAMETER_HASH` 仍为 `None`。

### 37.1 创新命题：研究对象是“发言权”，不是另一种回复提示词

本文研究的核心命题可以表述为：

> 对持续多人群聊中的 Agent，先把“此刻是否拥有合理发言权”建模为一个风险敏感、
> 允许拒绝、可校准且可审计的选择性决策问题；只有参与控制通过后，系统才继续决定
> 对谁说、采取何种社会动作以及怎样生成自然语言。

这一命题的创新候选不在于新增某个关键词、角色标签或阈值，而在于把以下要素组合为
同一个可证伪的研究对象：

1. 用有界多人互动结构而非单条消息判断会话地板是否开放；
2. 用 `helper`、`banter_peer`、`companion`、`observer`、`unclear` 表示即时会话功能，
   而非推断长期人格、关系或群内身份；
3. 同时建模 Agent 自身近期参与、候选时效、冷却和明确近期拒绝；
4. 把沉默和拒绝作为正式动作，并显式报告覆盖率，防止通过“几乎永不发言”获得虚假
   高精确率；
5. 将参与、社会动作和语言生成分层，使高风险误发言、对象错误、动作错误和语言错误
   可以分别归因；
6. 用冻结数据、哈希、条件消融、聚类 bootstrap、概率校准和失败门禁约束研究者自由度；
7. 允许预注册实验否证当前方法，并把负面结果作为 artifact 的一部分保留。

截至 Phase-10B，这一工作最有把握的贡献是“问题形式化、系统分层、可审计协议和诚实的
负面证据”，而不是“概率模型已经优于基线”或“真实群聊参与已经解决”。

### 37.2 与 prompt-only、单阈值和端到端方法的区别

Prompt-only 方法通常要求同一个生成模型直接输出回复或 `SILENCE`。它把开放性判断、
风险判断、对象选择、社会动作、事实内容和语言实现混入同一次生成：自然语言解释不等于
稳定决策依据，更换提示词或 backbone 会同时改变多个变量，也无法区分“决定说错”与
“说得不好”。模型自报置信度同样不自动具有概率校准含义。

单一启发式阈值更可解释，但通常把异质风险压成一个总分，难以表达“高效用但存在不可
逾越的近期拒绝”“分类正确但风险概率不可靠”或“提高精确率只是覆盖率崩塌”。

| 方法 | 发言决策与生成分离 | 多人结构 | Agent 自身占用 | 正式拒绝 | 校准审计 | 条件消融 |
|---|---:|---:|---:|---:|---:|---:|
| 每条消息都回复 | 否 | 否 | 否 | 否 | 否 | 否 |
| Prompt 输出回复或 `SILENCE` | 否 | 依赖提示 | 依赖提示 | 可隐式 | 通常无 | 困难 |
| 单阈值启发式 | 是 | 可选 | 可选 | 可选 | 无 | 有限 |
| 普通 speak 二分类器 | 是 | 可选 | 可选 | 可选 | 可做 | 有限 |
| 本研究框架 | 是 | 是 | 是 | 是 | 是 | C0-C7 + 因子对比 |

Phase-10B 的负面结果说明这种分离是必要的：只看 C7 的 precision、recall 和 F0.5，三者
都是 `1.0`，很容易误判为成功；预注册的风险 ECE、风险—覆盖率支配和非退化门禁则揭示，
该概率控制器仍不具备进入 final 的资格。

### 37.3 系统拓扑与责任边界

```text
有界候选窗口与 Agent 状态
  -> 内容最小化的结构快照
  -> 确定性 A0-A5 / 即时角色与近期拒绝诊断
  -> 概率层
       三分类头：speak / silence / ambiguous
       二分类头：speak / non-speak（C4 消融）
       风险头：high-risk / low-risk
       calibration-fit 上的 temperature / Platt 校准
  -> 选择性参与控制
       hard gates
       ambiguity floor / confidence gap
       risk cap / high-risk override
       utility、risk、ambiguity 与固定成本
  -> speak / silence / abstain
       silence/abstain：终止
       speak：才进入 addressee、reply act 和语言生成
```

概率研究模块是标准库、离线、无运行时依赖的纯研究 owner，不导入 QQ、OneBot、搜索、
OCR、provider、数据库或生产队列。特征只来自 amendment 固定的 75 个 primitive 展开，
不允许 gold、family、risk stratum、assignment、ID、原文、speaker、既有 decision/reason、
utility/margin/component 或 hard-gate 结果进入学习头。

因此，结构 owner 决定允许观测什么；概率 owner 负责拟合、校准和数值契约；action owner
在冻结参数与门禁下决定 speak/silence/abstain。Phase-10C final owner 保持参数未钉住的
fail-closed 状态，在授权常量不存在时不得接触 final。

### 37.4 Phase-07 至 Phase-10B 的分阶段方法链

#### Phase-07：把复合 A5 拆成 2×2 因子

Phase-07 将“社会角色”和“近期明确拒绝”拆成 A4 control、role-only、rejection-only、
full 四个条件，并保持阈值 `16`、数据、划分和 A0-A4 不变。小型留出中，role-only
复现了 full 的唯一纠错，rejection-only 没有边际变化。研究没有把它解释为拒绝无效，
而是定位出夹具缺少“只有 rejection 才能阻断”的可识别案例。

#### Phase-08：冻结 270 条扩展挑战后盲开

Phase-08A 冻结 train/calibration/test 各 90 条的 schema-v3 挑战，预声明 rejection 与
observer 边际模式。Phase-08B 盲开后，rejection 模式在三个 split 均为 `15/15`，observer
模式均为 `0/15`；完整 A5 又因 helper/companion 召回下降而未通过总体门禁。此阶段支持
的是“recent-rejection 得到稳定合成边际证据，legacy role 对措辞和 split 脆弱”，而非
“完整 A5 已经有效”。

#### Phase-09：重新冻结 untouched final

旧 held-out 已被查看后，Phase-09A 在 revised-role 开发之前先冻结新的 schema-v4 final。
Phase-09B 只用旧 train/calibration 改进 implicit-public role 解析，保持 observer 优先和
recent-rejection 硬门禁。Phase-09C 随后一次性盲开：revised-full 的 precision/recall/
F0.5 为 `1/1/1`，rejection pattern `20/20`、observer pattern `40/40`，13 项预注册 gate
全部通过。这证明冻结合成分布上的 revised-role 方向，不证明自然群聊概率校准；已打开
的 schema-v4 final 此后只具有只读复现资格。

#### Phase-10A：模型存在前冻结四分区概率基准

Phase-10A 冻结 900 条 schema-v5 合成案例：train 300、calibration-fit 150、selection
150、untouched final 300；30 个群和 90 个 session 在分区间隔离。每个分区保持
speak/silence/ambiguous 平衡，并对 high/low risk 做闭式均衡排布。不同分区使用不同
wording/structure template bank，group、session、template、wording、speaker variant 和
输入语义 fingerprint 均不交叉。

四个分区职责在字节层分离：train 选择正则化并 refit；calibration-fit 拟合 calibrator；
selection 选择 action 参数并执行 gates；untouched final 只允许在参数、实现和 selection
证据全部冻结后由 Phase-10C 打开。

#### Phase-10B：协议、实现、序列化修复与两次 attempt

Phase-10B amendment 在任何概率输出前固定精确 75-feature 顺序、normalization、优化器、
校准器、C0-C7、82,944 个 C7 action 组合、9 个 C4 floor 对、指标、risk-coverage、
bootstrap 时点、12 位序列化和开发 allowlist。

第一次 tracked attempt 的 source commit 为
`79402e110e8e277fd8ff0956ee8ea6b225128fee`。它在写入前因
`reload_recompute_mismatch` 以 `2` 退出；没有参数或结果输出，final 未访问。因此该次
尝试不是 selection 证据，不能保留其中任何有利指标。

根因是选择阶段使用未舍入参数，而 artifact 序列化为 12 位，导致 exact replay 不一致。
修复没有引入容差：model、normalizer、calibrator 在选择前统一 canonicalize 到 12 位并
重载，calibration evidence 从 canonical pipeline 重算；selection、conditions、gates、
diagnostics 和 bootstrap 全部使用 canonical 参数，重放核心继续 exact comparison。失败
诊断只暴露聚合路径与左右哈希，不暴露样本内容或标识。

第二次 tracked attempt 使用
`da93d5c74fdd408cbb61ade3c52e8998aff907fc`。它通过 reload/recompute，写出参数与聚合
selection evidence，但因三个预注册 gate 失败而以 `1` 正常退出，状态为
`selection_failed`。这是有效且不可事后改门禁的负面 selection 结果。

### 37.5 冻结协议与可复现实验设计

- 数据、manifest、amendment 先提交，模型后实现；
- train-group 五折 CV 只在 train 内选择 L2，normalizer 逐 fold 只用 fold-train；
- 选定 L2 后用全部 train refit；
- temperature/Platt 只在 calibration-fit 上拟合；
- selection 只负责 action grid、conditions、contrasts、diagnostics 和 gates；
- candidate loop 内不运行 bootstrap，也不重复固定概率指标；
- bootstrap 只在选择完成后按 complete-group 与 nested-session 运行；
- parameter artifact 重载后必须精确复算 selection replay core；
- 开发 loader 只有 manifest、amendment、train、calibration-fit、selection 的 lexical
  allowlist，越界路径必须在 filesystem probe 前拒绝；
- 结果只含条件名、计数、指标、区间、gate 和哈希，不含原始聊天或提示词。

五折 CV 选中 L2 `0.0`：

| L2 | Combined class+risk NLL |
|---:|---:|
| 0.0 | 0.655507 |
| 0.01 | 0.659838 |
| 0.1 | 0.703705 |
| 1.0 | 0.937602 |

C7 完整枚举 `82,944` 个 action 组合，C4 枚举 `9` 对 binary floors。参数统一到 12 位；
ECE/MCE、Brier、NLL、AUPRC、zero-coverage typed N/A、risk-coverage 去重与弱支配、并列
AUPRC 和 bootstrap 插值均由冻结协议定义。

### 37.6 未修饰的 Phase-10B 负面结果

C7 在 selection 上得到 precision/recall/F0.5 `1/1/1`、coverage `0.666667`、high-risk
false speak `0`、ambiguous abstention `1.0`。class ECE/Brier/NLL 为
`0.005245 / 0.000102 / 0.005274`；risk ECE/Brier/NLL/AUPRC 为
`0.105016 / 0.276438 / 0.822835 / 0.348847`。

九项门禁通过：class ECE 上限、class Brier/NLL 相对 C2 非劣、speak-Brier 相对 C1 的
最小增益、相对 C0 的 precision/recall drop、高风险误发言不增加、最低 useful recall、
最低 coverage、最低 ambiguous abstention，以及 Phase-09 hash/default/runtime parity。

三项门禁失败：

1. `maximum_high_risk_ece=false`：risk ECE `0.105016 > 0.08`；
2. `c7_risk_coverage_weakly_dominates_c1=false`；
3. `probability_head_nondegeneracy=false`：高度可分的 class/speak 头占用过少 reliability
   bins，而 risk head 又缺乏稳定信号。

C7 只有一个 nondominated risk-coverage 点：coverage `0.666667`、selective error `0`。
C1 有从 `0.4` 到 `1.0` 的六个 coverage 水平。C7 虽在自身点上零错误，却无法覆盖 C1
的更高 coverage，因而不能声称风险—覆盖率整体改进。

C6 去掉 social hard gates 后，precision/recall/F0.5 与 high-risk false speak 仍为
`1/1/1/0`，coverage `0.333333`；C7 coverage `0.666667`。硬门禁改变了 rejection/
observer 的动作分配，却没有严格降低 high-risk false speak，所以其独立必要性不受支持。

C2 未校准与 C3 校准的 action 指标完全相同；校准使 class ECE 从 `0.010646` 降至
`0.005245`，但 risk ECE 只从 `0.108270` 降至 `0.105016`，risk AUPRC 仍为 `0.348847`。
这表明 class/speak 在合成 selection 上几乎可分，而 risk 标签没有从当前 primitives 中
获得足够稳定的信息。

最窄、最准确的解释是：

> 在冻结、平衡、纯合成的 risk-label 构造上，当前 75 个 bounded primitive features
> 不能稳定校准 high-risk 概率；风险排序与可靠性不足，导致风险—覆盖率和非退化门禁
> 失败。这阻断 Phase-10C，但不构成真实群聊中概率参与机制失败的证据。

不能扩大成“概率模型不适合群聊”“社会角色无效”或“真实风险不可预测”，也不能只引用
`1/1/1` 而隐去三个失败 gate。

### 37.7 可观测性、构念分析与消融

本研究通过内容安全的聚合证据建立 observability：每个 class/speak/risk 头分别报告
Brier、NLL、ECE/MCE，risk 另报 AUPRC；action 层报告 precision、recall、F0.5、coverage、
high-risk false speak、ambiguous abstention 和 useful miss；条件层固定 C0-C7；contrast
层固定 full-vs-raw、calibrated-vs-uncalibrated、full-vs-no-ambiguity、full-vs-no-risk、
full-vs-no-hard-gates、full-vs-deterministic；family/subtype 层只输出计数；replay 层用
parameter hash、result hash、signature 和 exact reload 标记证据同一性。

该拆分揭示 `should_speak` 与 `high_risk` 不是同一构念。class head 几乎完美，不意味着
risk head 可校准。冻结 risk 标签在 family 与 gold class 内轮换以避免确定性泄漏，但也
可能使 primitive snapshot 缺少风险信号。Phase-10B 因而既是模型失败，也是构念审计：
风险定义、可观察特征和未来标注协议必须一起重审，而不是仅更换优化器。

Phase-07/08 的 role × rejection 因子实验支持分开报告二者；Phase-09 的 legacy/revised
对比支持 synthetic role-recall 修复；Phase-10B 的 C0-C7 又拆开 deterministic、raw、
structural、calibrated、no-ambiguity、no-risk、no-hard-gates 与 full。在本次 selection 中，
full-vs-no-risk 和 calibrated-vs-uncalibrated 的五个 action 指标均为零。这不证明 risk 或
calibration 在现实中无用，只说明在当前 grid 和高度可分 class head 下没有改变动作；
风险指标失败反而说明“动作碰巧正确”不能代替概率质量证据。

#### Phase-11B 预实现测量协议冻结

为避免在看见匹配对结果后再调整“风险”定义，Phase-11B 先把结构测量本身冻结为独立、
机器可读、无执行能力的协议。协议 hash 为
`1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133`，其上游数据冻结
锚点是 `41347ce1813fd27b6d4fc31d978fa063090f5945`，协议自身由提交
`50997b7a1d2e6193cde032b38be34f7afb6ab710` 独立固定。在当时的冻结边界，测量实现可以从这个不可变
协议锚点开始，但不允许回改协议或提前打开 final；后续 final 访问则严格遵循 selection
证据与 evaluator 分别提交后的冻结顺序。它逐项规定六个可观测通道的 owner
path、常数与运算顺序，使用 `1-product(1-x)` 聚合已启用压力通道，并以固定 `0.75`
reopening relief 系数降低结构危险；同时固定 R0–R6、tier、严格方向判定、aggregate
metrics、500 次 paired cluster bootstrap 和 12 项门禁。

独立审查又冻结了容易导致不同实现的细节：coverage 以全部六通道为分母；未启用 target
按 typed tie 判错；invariant 比较 `observed/value/reason`；bootstrap 以 pair 为原子并取
baseline session 作为 canonical pair-session，采用两级有放回重采样和 `p*(n-1)` 线性
percentile；同时固定相邻消融门禁作用域、六位报告编码与 canonical aggregate 签名。

这个设计的研究特点不是提出另一个黑箱 risk score，而是把“测量定义”“实验条件”
“规范性结论”分层：禁用通道是 `observed=false/value=null`，规范性伤害始终是
`requires_human_label/value=null`，tie 判错，expected direction 只能来自预先冻结的
manifest。协议阶段不读取分区、不产生测量或概率输出，也不授权 final、动作决策或
runtime 接入。论文中可将其表述为一种面向群聊参与研究的 pre-result measurement
preregistration；不能把协议常数描述成经真人标注验证或概率校准的权重。

#### Phase-11D tracked selection：synthetic construct mechanics 通过

Phase-11C 先在提交
`8094b7d3afca736d6b8a83c8efc76eacfea14262` 中实现三个分离 owner，随后唯一一次 tracked
development/calibration/selection 生成 aggregate artifact。完整结果 SHA-256 为
`9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f`，canonical replay
signature 为 `30392f929e48fe4dc3cd806a236b8acfd126a72a47071d246945ad3ac42605b0`。
12 项预注册门禁全部通过，final access 保持 false。

三个分区的 R0–R6 overall hazard direction、target-channel direction 与 evidence coverage
均严格形成 `0, 1/6, 2/6, 3/6, 4/6, 5/6, 1`；invariant preservation 始终为 `1`。
每次加入新通道，该通道自己的轴从 `0` 变为 `1`，先前已启用轴的 delta 全为 `0`。R6
在 selection 的 72 个 pair 上达到 overall `72/72`，六个轴各 `12/12`，coverage
`864/864`，invariant `360/360`，规范标签伪造、forbidden source、external/runtime/final
count 均为零。

bootstrap 仍需克制解释。complete-group 区间全部退化到点值，因为每个 synthetic group
具有相同的六轴配平与成功模式；hierarchical-session 对中间累计 rate 保留 composition
波动，例如 selection R1 为 `[0.111111,0.222222]`、R2 为
`[0.277778,0.388889]`、R4 为 `[0.611111,0.722222]`、R5 为
`[0.777778,0.888889]`，而 R6 为 `[1,1]`。因此结果支持的创新主张是：

> 把“机器人是否正在结构性打断群聊”拆成预注册、可解释、typed absence-aware 的六通道
> ordinal measurement，并用匹配反事实与累计消融证明各 owner channel 在 synthetic
> 构念上的方向可识别性。

它不支持“已测得真人社会伤害”“风险概率已经校准”“真实群聊可无条件部署”或“跨群
泛化完成”。公式、fixture 和 gate 由同一研究程序设计，整齐的 `+1/0` 结果具有明显同源
设计和单轴隔离优势；下一步必须依赖独立真人标注、自然联合分布、未见真实群、跨模型和
shadow/opt-in 验证。

证据链还保留两次流程偏差：实现后独立审查与主会话各误运行一次 Phase-11A fixture
regression，读取了 calibration/selection/final 的冻结结构字节，但没有调用 measurement、
tracked runner 或 final evaluator。论文附录应如实报告该偏差；它不改变 tracked selection
只运行一次，但限制了“实现后完全零结构读取”的主张。

#### Phase-11G 唯一 tracked final：预注册 synthetic mechanics 通过

Selection evidence 先由提交 `0bff6a17dcefa4389b7bcf9c2e8efa21f52bac63` 单独固定，
Phase-11F evaluator 再由提交 `4e761de6345785ee16e2f9701d2e9eb28a5065bb` 实现并审查。
唯一 tracked final 随后绑定 source HEAD
`9fae23b9bd55fb7f0f616bad3b014350602d0381` 执行一次，exit `0`、status
`final_passed`。aggregate result SHA-256 为
`5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73`，replay signature
为 `045cd922c8ad73c21437f458d4e26988ab8b43f7b3aba4dcf166d65d67f207b9`，mode 为 `0600`。

Final 分区为 288 cases、144 matched pairs、12 groups、36 nested sessions。R0–R6 的
overall、target-channel 与 coverage 仍为 `0, 1/6, 2/6, 1/2, 4/6, 5/6, 1`，invariant
始终为 `1`；R6 overall、六轴、target、coverage、invariant 全部为 `1`。六个 own-axis
delta 全为 `+1`，previous-axis delta 全为 `0`，12/12 final gates 通过。

R6 的精确 aggregate 分数为 overall `144/144`、target `144/144`、六轴各 `24/24`、
coverage `1728/1728`、invariant `720/720`；这些是冻结 synthetic matched-pair 合同的
分母，不应解释为真人结局样本量。

Final bootstrap 使用 seeds `20260807/20260808`。Complete-group 区间因 synthetic groups
同构而退化到点值；hierarchical-session 的 R1/R2/R4/R5 overall 区间分别为
`[0.125000,0.201389]`、`[0.298611,0.368056]`、`[0.625000,0.701389]`、
`[0.798611,0.868056]`，R6 为 `[1,1]`。这仍不是自然群体异质性估计。

访问审计为一次授权 final open、零 bypass、零 Phase-10、零 external/runtime、零 normative
fabrication。`final_accessed=true` 表示冻结协议允许的唯一 synthetic final open，不表示
读取生产群聊或授权部署。Phase-11G 固化回归只读 aggregate result，没有重跑 evaluator，
也没有再次读取、hash 或 decode final input。

### 37.8 隐私、伦理、安全与回滚

当前实验全部使用虚构合成窗口和聚合结果，不读取生产日志、数据库、真实群文件、用户
画像、提示词、搜索证据或外部服务。即时角色只描述当前窗口功能，不允许推断人口属性、
人格、心理状态、长期亲疏、权力关系或跨群身份。

近期拒绝必须是短时、调用方拥有、可撤销且高精度的事件，不能从一般负面情绪或长期
“用户不喜欢机器人”的画像推断。未来真实研究至少需要知情同意、退出与删除、按群隔离
研究标识、原文不进普通日志、shadow 默认不发送、管理员关闭开关和伦理审查。

所有 loader、schema、hash、finite numeric、simplex、长度、fold、parameter 和 gate 输入
均 fail closed。第一次 mismatch 在写入前失败，证明原子写入与重放门禁有效；第二次
selection failure 不触发 final 或运行时部署。回滚是保留已提交实现和只读负面 artifact，
不修改冻结数据、manifest、amendment、特征、模型、calibrator、grid 或 gate 来制造通过。

### 37.9 威胁与限制

- 五类即时角色可能不足以覆盖自然群聊，synthetic high-risk 标签也未必对应真人判断；
- fixture、标签和方法由同一研究程序设计，存在同源偏差；
- 平衡 family 结构使 class head 过度可分，并让 group bootstrap 区间退化；
- Phase-10B 只评价冻结的标准库线性模型，不能证明其他模型也失败；
- 没有真实 prevalence、未见真实群、跨文化规范、跨 backbone 或人类盲评；
- 没有验证离线 action 对 Agent 发言后反馈回路、延迟和候选过期的预测力；
- 900 条案例不是 900 个自然独立观测；ECE 又受 bin occupancy 影响，因此非退化 gate
  的失败也限制了对极低 class ECE 的积极解释；
- selection 已查看，未来不得在同一 split 上改模型或 gate 后再声称无偏。
- Phase-11 的六通道、反事实干预、公式和 gate 仍由同一研究程序设计；完全配平和单轴
  隔离会让 construct-mechanics 指标呈现整齐的 `+1/0`，不能据此推断自然联合分布中的
  效应量、因果必要性或跨群稳定性；
- Phase-11 complete-group bootstrap 的退化点区间来自每个 synthetic group 具有相同的
  六轴构成和成功模式，不表示真实群体间差异很小；synthetic final pass 也不能补足这一
  外部有效性缺口。

### 37.10 可主张与不可主张

可以主张：已形式化风险敏感、允许拒绝的群聊发言权任务；已实现即时角色、Agent 状态、
近期拒绝、概率头、校准与 C0-C7 消融；已建立 Phase-07 至 Phase-10 的冻结证据链；
Phase-09 revised-role 在 synthetic final 上通过；Phase-10B 第二次 attempt 是有效的
preregistered negative selection result；当前 primitives 对冻结 synthetic risk-label
分布不能稳定校准，Phase-10C 因此被正确阻断。还可以主张：Phase-11 将可观测的结构性
打断风险与规范性人类伤害明确分离，冻结了 typed absence-aware 六通道 ordinal
measurement，并在匹配 synthetic counterfactual 的 R0-R6 累计消融中通过全部 12 项
construct-mechanics 门禁；该结果的 artifact、replay signature、执行边界和审计偏差均已
固定记录。

不可主张：真实群聊概率已校准、跨群或跨 backbone 泛化、用户更偏好、hard gates/risk
head/calibration 已有现实因果必要性、`1/1/1` 等于总体成功、可以继续打开 Phase-10C、
Phase-11 ordinal index 等于人类伤害或伤害概率、退化 bootstrap 区间证明真实跨群稳定、
Phase-11 final pass 已经授权 runtime、当前工作是“首次”或 SOTA，或系统已经部署。

### 37.11 后续门禁

Phase-10 的任何后续概率尝试必须建立新的独立预注册阶段，不能在已查看 selection 上继续
调参。Phase-11 已按“selection evidence 独立提交 → final evaluator 独立提交 → 唯一
tracked synthetic final”的顺序完成；两条证据链不能互相替代，final 结果也不得反向
改变 frozen benchmark、formula 或 gate。之后建议：

1. 由独立标注者重新检查 high-risk 构念与一致性；
2. 在知情同意、内容最小化的 opt-in 数据上验证 bounded 风险信号；
3. 在模型存在前重新冻结 train/calibration/selection/final；
4. 预注册新的 feature hypothesis，而非从失败样本反推补丁；
5. 保留 class/risk calibration、risk-coverage、nondegeneracy、coverage、high-risk false
   speak 和 useful recall 门禁；
6. Phase-10 只有新 selection 全通过后，才可钉住新的 authoritative parameter hash；
7. Phase-11G result、回归和记录先形成独立提交锚点；后续不得重跑 synthetic final 或从
   已打开 final 选择新公式、fixture、gate 或阈值；
8. 任一 synthetic final 后仍需未见真实群、跨 backbone、shadow 与人类盲评；
9. 真实发送前完成隐私、伦理、延迟、关闭开关和回滚演练。

### 37.12 提交与哈希证据索引

| 证据节点 | 固定值 | 含义 |
|---|---|---|
| Phase-09B 实现/校准提交 | `dbb980bad09f76df874edbfa8c573b8a2da19aa6` | revised-role 开发锚点 |
| Phase-09C 结果证据提交 | `b582f02bcbe9eb4f5c5c13325443e0043849f842` | schema-v4 synthetic final 证据 |
| Phase-09 canonical aggregate | `42d48d2a14a0fb6e468ec5102957c7f1187a4a96d27d84826519bc608a1a9991` | Phase-09 聚合同一性 |
| Phase-10 预注册提交 | `9233de59ee682cb932e5f3191382f48d82a4d341` | 概率研究计划锚点 |
| Phase-10A benchmark 提交 | `04ee21d54e6da056bf9f3d683266cc8af97be994` | 四分区冻结锚点 |
| Phase-10A manifest SHA-256 | `704c42b109022723c3267d2d4f965fed57bffe4d681d5639678f340615cb8029` | 条件、grid、指标、gates |
| Phase-10B amendment 提交 | `1dd03d315a08f5b05d88ea911f06db30457e15a0` | 实现前补充协议 |
| Amendment SHA-256 | `edfd296bd60a712a0b91b5226cf97a2a33995aa9abaf25ed8d6cb1bb09de49ca` | 75-feature 与数值契约 |
| 第一次 attempt source | `79402e110e8e277fd8ff0956ee8ea6b225128fee` | pre-write mismatch，非 selection 证据 |
| 第二次 attempt source | `da93d5c74fdd408cbb61ade3c52e8998aff907fc` | canonical selection source |
| 负面结果固化提交 | `39479eaa17e5f6a5bed90bd9dda820a7110bc332` | 文档、任务元数据与回归证据冻结点 |
| Parameter SHA-256 | `ed06731acd2d7998241cfaaf75a1319b399d985ca61a5e7713122edd77ba53d8` | 第二次参数 artifact |
| Result SHA-256 | `dface29de1a589b06ce0cf807aab4f6c2ffc677ee3c4b1b3798ef370f14030ff` | 聚合负面结果 |
| Selection signature | `0da557ef05b7f0ad9f64ddef0dfd005db4c03ecbc786dcf5e570e98ba2ec3830` | reload/recompute core |
| Reload/recompute | `true` | 12 位 canonical artifact 精确重放 |
| Selection status | `selection_failed`，exit `1` | 三项门禁失败 |
| Attempt count | `2` | 一次实现失败，一次有效负面选择 |
| Final accessed | `false` | Phase-10 final 未访问 |
| Authoritative parameter | `None` | Phase-10C 保持 blocked |
| Phase-11 selection evidence commit | `0bff6a17dcefa4389b7bcf9c2e8efa21f52bac63` | selection 先于 final 独立固定 |
| Phase-11 final evaluator commit | `4e761de6345785ee16e2f9701d2e9eb28a5065bb` | final success path 在执行前独立固定 |
| Phase-11 final source | `9fae23b9bd55fb7f0f616bad3b014350602d0381` | 唯一 tracked final 绑定 HEAD |
| Phase-11 final result SHA-256 | `5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73` | 288/144/12/36 aggregate evidence |
| Phase-11 final replay signature | `045cd922c8ad73c21437f458d4e26988ab8b43f7b3aba4dcf166d65d67f207b9` | canonical final replay |
| Phase-11 final status | `final_passed`，exit `0` | 12/12 synthetic construct gates |
| Phase-11 final access audit | `authorized=1, bypass=0, phase10=0` | 冻结协议允许的一次 final open |

### 37.13 面向论文的最终叙事

最有说服力的叙事不是“我们训练了一个准确的发言模型”，而是：

> 我们将多人群聊 Agent 的发言权从语言生成中分离，逐步建立即时角色、近期拒绝、
> 风险不对称效用、概率校准和选择性拒绝的可审计框架。因子实验区分了角色与拒绝的
> 贡献；重新冻结的 synthetic final 验证了 revised-role 对既知召回失败的修复；随后
> 四分区概率实验又否证了更强的概率主张：尽管 class/action 指标近乎完美，当前 bounded
> primitives 无法稳定校准冻结的 high-risk 标签，风险—覆盖率和非退化门禁失败，因此
> Phase-10 final 没有打开。我们随后把结构性危险与规范性伤害拆开，并在预注册的
> synthetic counterfactual final 上验证六通道 construct mechanics；这仍未授权部署。
> 可信的群聊 Agent 研究不仅需要“会生成”，还需要可拒绝的决策拓扑、严格冻结、构念级
> 可观测性，以及允许负面证据阻止下一阶段的治理。

这一叙事保留方法创新候选，也不掩饰 Phase-10B 失败；下一步必须转向独立真人标注、
未见真实群、跨模型与 shadow/opt-in 验证，而不是在已查看 synthetic final 上继续调参。

## 38. Phase-12E 独立标注工具的预注册机械敏感性证据（2026-07-20）

### 38.1 这一阶段在论文证据链中的位置

Phase-11 证明的是 synthetic structural construct mechanics，仍缺少独立真人判断。Phase-12A
因此先冻结外部结构判断、perceived normative risk 与 participant self-report 的不可互填
ontology；Phase-12B 实现离线 schema、ordinal agreement、typed missing、qualification/
exclusion audit 和聚类 bootstrap；Phase-12C/12D 再预注册并实现一个完全虚构的 M0～M4
机械消融。Phase-12E 固定其唯一 tracked aggregate result。

这一步的论文价值不是提供 human evidence，而是提供“测量工具在接触真人数据前是否能被
预注册失败机制击穿”的证据。它把 agreement 高低、ordinal 距离、missingness、completion
和有效 rater coverage 拆成可独立失败的门禁，避免将一个高 agreement 数字直接等同于
annotation quality 或 construct validity。

### 38.2 唯一执行与证据身份

唯一 tracked rehearsal 绑定 source HEAD
`f96967e75ee9f294b9472835f0f9919cb29ced5b`，exit `0`，status
`mechanical_directional_rehearsal_passed`。Aggregate result：

- SHA-256：`1a470a6d8bfc2e44266767e3ef0e0b435b2c0396a84e444c94f317447d9548fc`；
- replay signature：
  `456a3298a070396bf1a77662722f6f032b244c18df425f20c99ce3339d750e83`；
- mode / size：`0600 / 22363 bytes`；
- cross-condition directional gates：`8/8`；
- `tracked_rehearsal_executed=true`；
- human evidence、human study、pilot authorization：全部 false；
- self-report fabrication、external、runtime、network、model、search、QQ calls：全部 0。

后续只读 regression 固定完整 bytes/hash/signature/source、五个 nested result、完整 counts/
metrics/gates/bootstrap，并在 runner、writer、HEAD 和 filesystem research-input probe 全部设为
失败时重建 overall self-check。论文附录可把这组约束写成 aggregate-only provenance 与
non-rerun contract，但无密钥 digest 仍不能单独认证产生者身份。

### 38.3 M0～M4 机械消融结果

| 条件 | observed | ordinal alpha | QWK mean | missing | completion | min rater | 失败门禁 |
|---|---:|---:|---:|---:|---:|---:|---|
| M0 unanimous | 1.000000 | 1.000000 | 1.000000 | 0 | 1.000000 | 3 | 无 |
| M1 adjacent | 0.333333 | 0.770900 | 0.736264 | 0 | 1.000000 | 3 | 无 |
| M2 reverse/extreme | 0.472222 | -0.314889 | -0.328520 | 0 | 1.000000 | 3 | alpha |
| M3 typed missing | 1.000000 | 1.000000 | 1.000000 | 12/72 | 1.000000 | 3 | missingness |
| M4 qualification exclusion | 1.000000 | 1.000000 | 1.000000 | 0 | 2/3 | 2 | completion + min-rater |

这组消融展示三个对论文方法重要的特点：

1. exact-match agreement 不是 ordinal disagreement severity。M2 因 `3→3` 和三人 pair
   结构，observed agreement 反而高于 M1，但 ordinal alpha/QWK 明显更低；
2. typed missing 不得映射为中点。M3 的 12 个 missing 只进入 missingness，nonmissing
   distribution 总数为 60；
3. 高 agreement 不得掩盖 coverage failure。M4 的两位保留评分者完全一致，但 24 个排除
   使 completion 和 min-rater gates 同时失败。

五个条件共用 24 evaluation units、6 qualification units、6 groups、12 nested sessions、
3 annotators、500 次 complete-group / hierarchical-session bootstrap，以及 seeds
`20260901/20260902`。这些 intervals 只证明冻结 invented topology 的 deterministic
sensitivity，不能解释为真实 annotator 或自然群体的不确定性。

### 38.4 可作为创新特点的内容

Phase-12E 可与 Phase-11 的 construct separation 合并为一个候选方法特点：

> 在把群聊参与结构危险与规范性社会伤害分开之后，先用类型隔离、盲化 ontology、
> aggregate-only schema 和预注册失败扰动审计真人标注工具，再允许其接触 opt-in 数据。

其中更可能形成论文差异化的不是某一个 agreement 公式，而是以下组合：

- external structural judgment、perceived normative risk、participant self-report 三层不可互填；
- `insufficient_context` 作为 typed missing 而不是 midpoint；
- agreement、missingness、completion 和 rater coverage 的独立门禁；
- qualification/exclusion 保留 raw submission audit，不通过删标签制造高一致性；
- complete-group 与 group-nested-session 重采样保持 unit+rater 原子性；
- 唯一 tracked execution、private aggregate、exact reload 和 zero-call probes；
- mechanical pass 明确不能自动授权 human pilot。

正式论文仍需文献检索，不能在未比较 annotation-quality、HCI measurement validation、
preregistration 和 privacy-preserving human-evaluation 工作前声称首创。

### 38.5 当前可主张与不可主张

可以主张：当前 offline measurement tooling 对预注册的 ordinal disagreement、typed missing
和 qualification-exclusion 失败机制具有方向敏感性；所有 evidence governance、privacy、
replay 和 zero-call gates 在唯一 tracked invented rehearsal 中通过。

不可主张：ontology 已经被真人理解、真实 annotator agreement 达标、Phase-11 index 具有
human construct validity、external judgment 等于 participant harm、真实群/跨文化泛化，
或系统可以进入 runtime。`8/8` 是 mechanical directional gates，不是八项真人有效性证据。

### 38.6 下一论文门禁

下一阶段必须新建独立 protocol，并在任何真实数据访问前完成群级 opt-in、所有可见参与者
consent、withdrawal/deletion/complaint、sensitive-content stop、annotator wellbeing、受控
外部 storage、complete-group partitions 和两提交 untouched-evaluation gate。首个真人 pilot
的目标应是 ontology comprehension 与 agreement 可行性；失败必须触发停止和新 pilot，不能
通过事后改标签把已打开 pilot 变成 evaluation evidence。

## 39. Phase-13E：真人研究前的可执行治理不变量与 tracked 证据链（2026-07-20）

### 39.1 在论文方法链中的位置

Phase-11 将 structural hazard 与必须由真人证据判断的 normative harm 分开；Phase-12 又在
接触真人数据前验证 annotation instrument 对 disagreement、missing 和 exclusion 扰动的机械
敏感性。Phase-13 继续补上一个常被当作文字附录、但实际上决定数据能否进入研究的层：把
consent、eligibility、withdrawal、complaint、incident stop、retention、deletion 和 role
separation 写成可执行、fail-closed、content-free 的治理状态合同，再进行预注册 tracked
mechanical rehearsal。

这个候选创新点不是“写了一份伦理声明”，而是将研究伦理边界转换为可测试的不变量：admin
approval 不替代所有可见参与者 consent；无法证明 eligibility 就 blocked；withdrawal 不会被
re-consent 改写；deletion verification 需要独立角色和 exact scope count；complaint、
sensitive prescreen、unexpected participant、policy mismatch 与 overdue deletion 都能停止
流程。代码始终把“治理 mechanics 通过”和“伦理批准/真实授权成立”保持为不同类型状态。

### 39.2 唯一 tracked 结果身份

唯一 tracked rehearsal 绑定 source
`13e59bd84b264fb0a95e6121199181a76a2ec2f4`，exit `0`，status
`mechanical_governance_rehearsal_passed`。Retained artifact：

- outer SHA-256：
  `9d0f6bbe2cfca90c815b7250c65b0b63a0fe94381fe0309263ce496bdc9f63d2`；
- outer replay signature：
  `572bc7ea754a6dfe9b90f7dc25e479bc2e80cba8fabd5af6b4843d4d55d108ab`；
- nested SHA-256：
  `9c992b817a72124dd3532f2f70026e24a1a2899a0fc6a9d080656163ca27d66f`；
- nested replay signature：
  `c583f584be06aa2a1092d94b87f52931304796c7e81d971376cc870897845c97`；
- mode / size：`0600 / 3085 bytes`；
- G0～G9：`10/10` true；governance gates：`12/12` true；
- real consent、human authorization/study、pilot advancement、physical deletion：全部 false；
- filesystem/external/runtime/network/model/search/QQ counts：全部 0。

只读 regression 固定完整 outer/nested aggregate，并在 tracked runner、HEAD probe、writer、
Path 与 CLI 全部替换为失败探针时重建 `GovernanceTrackedRun`。论文附录可把该证据写成
one-shot aggregate provenance with non-rerun regression；但 SHA-256 是无密钥完整性证据，
不能单独认证外部 actor 或伦理 authority。

### 39.3 G0～G9 是定向治理场景演练，不是单因素消融或 consent 数据

| 条件 | 目标机械条件 | 验证的不变量 |
|---|---|---|
| G0 | group + all-visible active consent | typed eligibility 正常路径 |
| G1 | 一人 declined | capture fail closed |
| G2 | capture 后 withdrawal | quarantine + deletion due + suspension |
| G3 | unexpected visible participant | exact-set blocker |
| G4 | sensitive prescreen failure | blocked + incident stop |
| G5 | high-severity complaint | study stop |
| G6 | retention expiry | deletion due |
| G7 | independent exact-count proof | deleted verified |
| G8 | same-actor consent→release | separation-of-duty rejection |
| G9 | policy-version mismatch | purpose/version blocker |

每个场景针对一个治理失败族检查对应阻断或状态传播，但场景不是共享基线上的严格单变量配对；
例如 sensitive-content、unexpected-participant 和 retention 场景会同时构造其必要状态与后续
处置。因此这些结果不提供可归因效应量。它们也不估计真实 consent rate、complaint rate、
incident prevalence 或 harm effect，不验证真实用户能理解 consent 文本。

### 39.4 可形成论文差异化的组合特点

1. **Epistemic typing**：structural mechanics、external judgment、participant self-report、
   ethics authorization 和 physical deletion evidence 不可互填；
2. **All-visible exact-set consent**：admin、沉默、成员身份和普通 bot 使用均不能推断研究
   consent；
3. **Eligibility evidence binding**：lifecycle 接收 candidate、policy、recomputed decision
   与 unit 的绑定证据，而不是裸布尔值；
4. **Historical withdrawal persistence**：re-consent 只影响未来资格，不能取消历史 deletion
   job；
5. **Role-separated deletion contract**：consent、release、deletion verification 不能由同一
   actor 完成，verified proof 必须匹配冻结 scope counts；
6. **Aggregate-only observability**：保留 scenario/gate/count/hash，不提交 identity、content、
   path 或 per-event trace；
7. **One-shot tracked evidence**：协议、实现、唯一运行、只读 regression 与 evidence commit
   分阶段固定；
8. **Non-advancement by construction**：即使 12/12 mechanics gates 通过，human/pilot/
   deletion authorization 字段仍强制 false。

候选名称可考虑 Executable Pre-Study Governance Invariants（EPGI）、Fail-Closed Consent and
Lifecycle Rehearsal（FCLR）或中文“真人研究前可执行治理不变量”。正式 novelty claim 仍需
检索 HCI/CSCW、privacy engineering、consent management 与 reproducible research 文献。

### 39.5 当前可主张、不可主张与后续实验影响

可以主张：content-free、all-visible、fail-closed 的治理状态机在预注册 invented G0～G9
场景中通过全部机械门禁；证据链固定 source、commits、outer/nested aggregate、hash、
signature、private mode、zero calls 与 false authorization fields；回归不会重跑唯一执行。

不可主张：已获得伦理批准、已取得真实 consent、用户理解 consent、真实删除已经发生、外部
auditor 已验证、组织职责分离已部署、司法辖区规则已满足或 human pilot 可以启动。G7 的 pass
尤其不能写成“删除得到证明”；它只验证 count-only proof contract。

若后续获得外部 authority，仍应先冻结 jurisdiction-specific consent/storage/incident/
deletion protocol，再由独立责任人确认 human-study authorization；只从明确 opt-in 的完整群
进入小规模 comprehension/agreement pilot；selection evidence 独立提交后才开放 untouched
complete-group evaluation；任何 complaint/withdrawal/deletion failure 都触发预注册停止。

因此 Phase-13E 最适合作为“research governance as an executable method”创新候选，而不是
empirical human-result contribution。它与 Phase-10 保留负结果、Phase-11 保留 normative
unknown、Phase-12 保留 human evidence unavailable 共同形成一致的证据治理叙事。

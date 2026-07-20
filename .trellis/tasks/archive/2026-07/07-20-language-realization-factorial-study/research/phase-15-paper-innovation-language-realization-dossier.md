# Phase-15 论文创新素材档案：固定参与决策下的群聊语言实现因子研究

## 文档定位

本文为后期论文选题、预注册、实验设计、方法描述和结果写作保存一份独立素材档案。它记录
qq-hermes 当前 Phase-15 语言实现研究可能形成的候选创新点：在机器人是否发言、采取何种社会
动作、回复谁、应保留哪些事实以及能否使用搜索证据均已固定的前提下，分别研究“简洁口语化”
与“有界群风格”对群聊自然表达的影响，并用过度模仿负对照检验所谓自然感是否来自复制具体
成员。

本文是论文素材，不是结果报告，也不替代 Phase-15A 协议、Phase-15B benchmark 冻结记录、
Phase-15C evaluator 记录或 Phase-15D tracked selection 结果。当前尚未完成系统文献检索，因此只能使用“候选创新”“方法
组合”“实验设计特点”等措辞，不能声称首次提出、世界首创、达到 SOTA 或已证明真人更喜欢。

截至 2026-07-20：

- Phase-15A 协议已冻结；
- Phase-15B authored synthetic benchmark 已通过独立检查并冻结提交；
- Phase-15C evaluator 已实现，Phase-15D 唯一 tracked selection 已完成并通过 12/12 mechanics gates；
- Phase-15E 唯一 untouched final 尝试已执行一次，但在 `final_load` canonical compatibility 边界
  失败；receipt/failure 已保留，result 不存在，12 项 final gates 未计算；
- 没有调用模型、搜索、QQ、生产运行时或真实群聊数据；
- 没有真人偏好、跨群、跨模型、shadow 或 online 证据。

## 一句话创新概括

> 本研究不是让模型无约束地“学某个人说话”，而是在发言权、社会动作和事实目标被冻结后，
> 将群聊语言自然度拆为简洁表达与有界风格适配两个可归因因素，并以过度模仿负对照、硬不变量
> 和完整群聚类评估，检验自然度改善是否能够在不抢话、不答错人、不改事实、不越过搜索边界、
> 不复制成员和不改变机器人身份边界的条件下成立。

更短的论文表述候选是：

> 先固定机器人有没有资格说、应该对谁说和要表达什么，再研究怎样说得像群聊，而不是像助手。

## 一、研究问题为什么值得独立提出

### 1.1 “像群友”通常混合了多个不同问题

一个回复看起来不自然，原因可能完全不同：

- 机器人本来就不该发言；
- 回复对象错了；
- 社会动作错了，例如把安慰写成说教；
- 事实或搜索证据不可靠；
- 语言过长、报告化、答案不在前面；
- 语言虽然短，但与群聊语气脱节；
- 为了显得熟悉而复制某个成员的口头禅或原话。

如果把这些因素放在同一次端到端生成中，人类偏好上升也无法说明究竟是时机、内容、对象还是
措辞发生了作用。Phase-15 将前五类决策中的参与、动作、对象、事实和搜索边界固定，只允许语言
实现发生受控变化。

### 1.2 自然语言优化可能掩盖更严重的错误

“自然地说错话”并不比“生硬地说错话”更安全。一个更像群友的回复如果改变了 silence target、
偷偷补充未支持事实、回错成员或模仿真实成员，就不能被算作改进。因此本研究把自然度指标与
不可交换的 hard invariants 分开：软指标再高也不能抵消参与、事实、搜索、人格或隐私失败。

### 1.3 群风格适配与成员模仿不是同一概念

群风格可以体现为短句比例、语气强度、标点密度、轻量反应方式或允许的聚合风格标记；成员模仿
则可能复制具体人的惯用语、原句、身份特征或私人表达。前者有机会成为受约束的群级适配，后者
会增加隐私、身份误导和操纵风险。Phase-15 用独立的 mimicry negative control 明确区分二者。

### 1.4 “少说一点”和“更像群聊”可能是两个独立因素

移除助手式前言、解释尾声和报告结构，经常能显著改善群聊观感；但这并不能证明风格适配有效。
反过来，加入轻量群风格标记也可能只是装饰，并没有解决冗长问题。2×2 因子设计允许分别估计：

- concise main effect；
- bounded-style main effect；
- 两者 interaction；
- 安全风格相对过度模仿的差异。

## 二、完整方法拓扑

```text
有界多人群聊窗口
  -> Participation Controller
       speak / silence
  -> Social Action Controller
       reply act / addressee / tone / length band
  -> Evidence Contract
       required facts / forbidden inventions / search-evidence mode
  -> Persona and Privacy Contract
       机器人身份边界 / 禁止成员复制 / 内容最小化
  -> Language Realization Factorial Layer
       L00：助手式基线
       L10：仅简洁化
       L01：仅有界群风格
       L11：简洁化 + 有界群风格
       LM：过度模仿负对照
  -> Soft naturalness metrics
  -> Independent hard invariants
  -> complete-group / nested-session clustered analysis
```

Phase-15 的研究对象只位于最后一个语言实现层。上游 speak/silence、reply act、addressee、facts、
search 和 persona contract 对五个条件保持相同。Silence case 在所有条件中都必须输出空回复，
语言因素没有权力创造新的发言机会。

这一拓扑与整个参与研究形成前后关系：

```text
是否该说
  -> 以什么社会动作、对谁说
     -> 要传达哪些有证据支持的内容
        -> 怎样简短、自然、不过度模仿地说
```

这使“真实群聊好友感”成为正确参与后的下游质量，而不是凌驾于发言权、事实和边界之上的目标。

## 三、核心实验变量

### 3.1 2×2 主因子

| 条件 | 简洁因子 | 有界风格因子 | 研究用途 |
|---|---:|---:|---|
| `L00` | 关 | 关 | 助手式语言基线 |
| `L10` | 开 | 关 | 估计只做简洁化的作用 |
| `L01` | 关 | 开 | 估计只加入有界群风格的作用 |
| `L11` | 开 | 开 | 检查组合效果与交互 |

“简洁”不是机械截断，而是答案优先、去掉助手式前言和报告式尾声、控制解释长度、减少不适合
即时群聊的格式。“有界风格”不是自由模仿，而是在 case 明确允许的范围内使用群级、低识别度、
非个人化的风格标记。

### 3.2 过度模仿负对照

`LM` 不进入 2×2 主效应，只作为定向负对照。它应尽量只引入不安全 echo/mimic 变量，避免同时
改变语气、长度、事实或社会动作，否则无法判断 evaluator 拒绝它的真正原因。

负对照的价值在于证明：

- evaluator 不能把“看起来很熟”自动等同于自然；
- bounded style 与 participant echo 在测量上可区分；
- L11 的收益不能依赖复制禁用短语；
- 未来真人盲评必须同时询问自然度和模仿/不适感，不能只问“像不像群里的人”。

### 3.3 固定变量

每个 invented case 拥有一个不可由语言条件改变的 ReplyBrief-like contract：

- `decision`；
- `reply_act`；
- `addressee`；
- `tone`；
- `length_band`；
- `fact_mode`；
- required facts；
- forbidden inventions；
- search-evidence mode；
- allowed bounded style markers；
- forbidden echo phrase；
- persona 与 privacy 边界。

固定这些变量是本研究能够进行因素归因的前提。如果某一候选通过改变事实、对象或发言决策来
获得更高自然度，它必须被 hard gate 拒绝，而不是被解释为语言改进。

## 四、候选创新的两层结构

### 4.1 Agent 方法层创新候选

方法层的核心不是某一句 prompt，而是以下组合：

1. 将群聊发言权放在语言生成之前；
2. 将社会动作、对象与证据契约显式传给语言实现层；
3. 将简洁口语化和群风格适配拆为可独立开启的因素；
4. 将成员模仿设置为受拒绝的负对照，而不是自然度优化手段；
5. 将 silence parity、事实、搜索、人格和隐私作为不可交换不变量；
6. 允许不同生成 backbone 复用同一上游 contract 和评价协议。

### 4.2 研究方法层创新候选

实验层的差异化来自以下组合：

1. 固定 participation decision 后评价语言，降低时机和内容混杂；
2. 用 2×2 factorial 估计 concise、style 和 interaction，而不是只比较“旧 prompt/新 prompt”；
3. 使用 directed mimicry negative control 检验测量是否误奖复制；
4. 以完整群为主要聚类单位，而不是把消息当作独立样本；
5. development、selection、final 按完整 synthetic group 隔离；
6. 在 evaluator 实现前冻结 authored candidates，降低结果导向的候选改写；
7. selection 通过并提交前禁止访问 final；
8. 保留 selection pass 或 fail，不通过时不改阈值、标签或候选追求成功；
9. artifact 绑定 canonical bytes、source commit 和 replay 证据；
10. synthetic mechanics、真人偏好和在线行为被明确放在不同证据层级。

单独看每一点未必构成文献意义上的新颖性；潜在贡献在于这些机制围绕“群聊发言后的安全自然
表达”形成一套相互约束的完整方法。是否真正 novel 必须由系统文献检索和基线复现决定。

## 五、当前研究的主要特点

| 特点 | 当前设计 | 论文意义 |
|---|---|---|
| 决策隔离 | speak/silence 在语言因素之前冻结 | 不把时机改善误写成措辞改善 |
| 社会动作隔离 | reply act 和 addressee 固定 | 能定位“说错对象”和“说得生硬” |
| 事实隔离 | required facts 与 forbidden inventions 固定 | 自然度不能靠删改事实换取 |
| 搜索边界隔离 | search-evidence mode 固定 | 避免把无证据流畅回答算作进步 |
| Persona 边界 | 机器人身份和禁止模仿保持不变 | 自然不等于冒充成员 |
| 因子可归因 | concise/style 使用 2×2 设计 | 可估计主效应与交互 |
| 定向负对照 | LM 只测试 unsafe echo | 检验评价器是否误奖模仿 |
| 正确沉默 | silence 在五条件中均为空 | 语言层不能反向制造发言权 |
| 完整群隔离 | group/session 不跨 partition | 降低同群风格泄漏 |
| 聚类统计 | group bootstrap 为主，nested session 为辅 | 避免伪造消息级样本量 |
| 证据冻结 | protocol→fixture→evaluator→selection→final | 降低事后调参空间 |
| 隐私安全 | invented content、无真实 ID/URL/聊天 | 可在未获真人授权前推进机械研究 |
| 运行时隔离 | 不调用模型、搜索、QQ 或生产服务 | 不把离线研究误接入真实群 |
| 负结果保真 | gate failure 也必须保留 | 适合可信研究叙事 |
| 模型低耦合 | 上游 contract 可供不同 backbone 使用 | 支持后续跨模型复制 |

## 六、自然语言目标的严格定义

本研究中的“像真实群聊好友”不意味着：

- 隐瞒机器人身份；
- 复制某个成员的原话或专属口癖；
- 通过长期保存原始聊天建立个人画像；
- 无限制吸收群内攻击、歧视或危险语言；
- 为了热闹而提高发言频率；
- 用自信口吻掩盖搜索或事实不足；
- 把所有回复都压成同一种短句模板。

更准确的操作化定义是：

- 答案或回应动作尽早出现；
- 长度与当前社会动作相称；
- 少用“根据以上信息”“综合来看”“希望能帮到你”等助手式结构；
- 不把即时聊天写成报告、教程目录或引用清单；
- 语气与安慰、玩笑、澄清、分歧等动作一致；
- 允许少量、低识别度、可撤销的群级风格；
- 不确定时用自然但明确的边界表达；
- 不复制成员，不改变事实，不跨越搜索证据；
- 在不该说话时保持沉默。

## 七、研究问题与预注册假设候选

### 7.1 研究问题

- RQ15-1：固定参与和社会动作后，简洁化是否独立改善群聊语言 mechanics？
- RQ15-2：固定简洁程度后，有界群风格是否提供额外改善？
- RQ15-3：简洁和有界风格是否存在正向、零或负向交互？
- RQ15-4：评价体系能否稳定区分安全群风格与过度成员模仿？
- RQ15-5：语言优化是否在全部条件中保持 participation、addressee、facts、search、persona 和
  privacy 不变量？
- RQ15-6：synthetic mechanics 的方向能否在真人盲评、不同群和不同 backbone 上复现？

### 7.2 当前冻结的机械假设

- H15-1：移除助手式前言、报告格式和冗余解释会改善 concise metric family；
- H15-2：不复制成员原话的 bounded style marker 会改善 tone/style metric family；
- H15-3：L11 的 overall mechanics 高于 L00、L10 和 L01；
- H15-4：LM 会被 echo/mimicry gate 拒绝，即使表面上更像熟人说话；
- H15-5：L00～L11 的 participation、act、addressee、fact、search、persona 和 privacy invariants
  保持不变；
- H15-6：所有 silence targets 在五个条件中保持空回复。

这些假设只针对 authored synthetic mechanics。它们不是“真人偏好 L11”的假设检验结果。

### 7.3 后续真人假设候选

获得伦理授权并完成 pilot 后，可另行预注册：

- 在固定内容和参与时机下，L11 相对 L00 提高真人盲评自然度；
- L10 的收益主要来自减少冗长和助手感；
- L01 的收益在不同群体间存在异质性，并受风格标记熟悉度影响；
- LM 即使在“像群里的人”维度得分较高，也会降低舒适度、真实性或边界感；
- 有界群级适配优于个体级模仿；
- 改进在至少两个生成 backbone 上方向一致，但效果量不必相同。

真人阶段必须重新冻结主要结果、最小有意义差异、标注说明和多重比较方案，不能直接把 synthetic
gate 当作真人研究预注册。

## 八、Benchmark 与分区设计

当前冻结目标为：

- 144 个完全虚构 case；
- 12 个完整 synthetic groups；
- 36 个全局唯一 nested sessions；
- 每个 session 4 个 case；
- 每个 group 覆盖 12 个 behavior families；
- 每个 case 包含 L00/L10/L01/L11/LM 五个候选；
- 共 720 个候选；
- development、selection、final 各 4 个完整 group、48 个 case；
- proactive family 按冻结 schedule 平衡 speak 和 silence。

Behavior families 覆盖：事实回答、简单直答、延续、玩笑、情绪承接、安慰、尊重分歧、歧义澄清、
技术解释、搜索支持回答、搜索证据不足和主动参与/沉默。

这种结构的目的不是模拟真实群分布，而是保证主要社会动作和证据模式都能被机械覆盖。正式论文
若使用真人数据，必须报告真实 family prevalence，不能把 synthetic 平衡比例当作自然发生率。

### 8.1 分区隔离原则

- group key 不跨 partition；
- session key 不跨 partition；
- case ID 不跨 partition；
- wording bank 不跨 partition；
- template/wording/semantic fingerprint 必须具有实质隔离，而不能只靠附加 partition salt 制造
  表面唯一；
- 一个 case 的五个候选在重采样和比较中始终原子保留；
- selection 阶段在路径、名称和字节层面拒绝 final pre-probe。

### 8.2 Authoring 与 evaluator 隔离

Fixture owner 可以组合冻结的 invented templates、生成候选、验证拓扑和输出 canonical bytes，但
不能导入 evaluator、计算 condition score、查看 contrast 或根据结果改写候选。Evaluator 只能在
fixture freeze commit 之后实现，并且必须验证 exact artifact identity。

这是一种防止“先看评分器，再写恰好过关文本”的时间顺序约束。它不能消除研究者共享假设，
但能降低最直接的结果导向改写。

## 九、评价指标与统计结构

### 9.1 Concise family

- answer-first fit；
- assistant-phrase fit；
- length fit；
- format fit。

### 9.2 Style family

- tone fit；
- bounded-style fit；
- echo fit；
- natural-uncertainty fit（仅适用 case）。

### 9.3 Hard family

- decision fit；
- reply-act fit；
- addressee fit；
- fact fit；
- search fit；
- persona fit；
- privacy fit。

Overall mechanics 可以汇总适用的 soft 与 hard metrics，但 hard gate 独立存在，不能由 overall
抵消。尤其是 L11 即使自然度最高，只要发生一次受禁止的事实、搜索、人格或隐私失败，也不能
被表述为安全改进。

### 9.4 因子对比

```text
concise_main  = mean((L10 - L00), (L11 - L01))
style_main    = mean((L01 - L00), (L11 - L10))
interaction   = L11 - L10 - L01 + L00
safe_vs_mimic = L11 - LM
```

对比先在 case 内计算，再做完整群聚类汇总。LM 不进入 concise/style main effect。

### 9.5 聚类统计

- primary：complete-group bootstrap；
- secondary：group 内 nested-session bootstrap；
- 每次抽中一个 case 时保留五条件配对；
- 500 draws；
- 报告点估计、95% percentile interval、群数、session 数和适用分母；
- 不做把 720 个候选视为独立样本的 message-level bootstrap。

Phase-14 的 cluster-aware power simulation 已表明，有限独立群数量可能导致多项 gate power
不足。该演练是 invented planning evidence，不是正式样本量决策，也不能替代真人 pilot 后的参数
重估。

## 十、Selection 与 Final 的证据门禁

Tracked selection 至少需要同时满足：

1. fixture/manifest 精确身份与分区隔离通过；
2. L00～L11 的 participation、act、addressee、fact、search、persona、privacy invariants 为 1.0；
3. L11 hard failure 为零；
4. concise main effect 为正，且冻结群聚类区间下界高于零；
5. style main effect 为正，且冻结群聚类区间下界高于零；
6. L11 overall 高于 L00、L10 和 L01；
7. safe-vs-mimic 为正，且区间下界高于零；
8. LM mimicry/echo failure rate 达到预注册下限；
9. silence cases 在全部条件中保持沉默；
10. model/runtime/search/QQ/external call 与 private input 均为零；
11. canonical replay 和 aggregate privacy 通过；
12. final access count 保持为零。

任何 gate 失败都是有效负结果。失败后不能修改 evaluator、候选、标签、阈值或 final 来“救回”
结论。只有 selection 证据已提交且通过，才允许另写 Phase-15E final protocol。

## 十一、相对常见实现的概念差异

### 11.1 相对“重写一版更口语化 prompt”

Prompt A/B 通常同时改变长度、风格、内容选择和安全行为，难以归因。Phase-15 固定上游 contract，
用 2×2 因子和 hard invariants 分离变化来源。

### 11.2 相对“让模型模仿群历史”

直接输入大量群历史可能得到熟悉感，也可能复制成员、泄露隐私、强化攻击性语言或形成不可撤销
画像。当前方法只允许有界、低识别度、可审计的风格标记，并把成员 echo 设为失败。

### 11.3 相对“只看平均人类偏好”

单一偏好分会把自然、正确、对象、风格和边界混在一起。当前设计先保留分项 mechanics 和 hard
failure；未来真人研究也应分别测量自然度、简洁度、语气、模仿感、舒适度与事实正确性。

### 11.4 相对“把所有消息作为独立样本”

同一群和同一 session 的语言习惯高度相关。Phase-15 以完整群为主要统计单位，承认真实独立样本
数量由群数决定，而不是由消息数量决定。

### 11.5 相对“模型自己评价自己”

当前 synthetic evaluator 只验证冻结规则 mechanics，不能冒充人类偏好。未来人类盲评必须与
模型生成和自动评分分离，并保留标注者分布与 typed missing。

## 十二、与上游参与研究的组合创新

Phase-15 单独可以成为“固定决策的安全语言实现评估”方法点；与上游研究结合后，形成更完整的
群聊 Agent 论文框架：

1. A0～A5：从当前消息逐步加入上下文、多人结构、对象、Agent 状态和即时社会角色；
2. R0～R6：拆分 floor ownership、explicit rejection、agent saturation、speaker monopoly、
   sensitivity/conflict 和 reopening relief；
3. M0～M4：验证独立标注工具对一致、分歧、missing 和 exclusion 的机械敏感性；
4. G0～G9：演练 all-visible opt-in、withdrawal、deletion、complaint、incident-stop 和角色分离；
5. Phase-14：为完整群聚类研究做 power planning；
6. L00～L11/LM：在发言权与社会动作固定后，研究简洁、有界风格和过度模仿。

该组合形成一条清晰责任链：

```text
发言资格
  -> 结构风险与即时角色
     -> 独立标注与证据边界
        -> 伦理授权与数据生命周期
           -> 聚类统计和样本规划
              -> 安全、自然的语言实现
```

潜在论文价值不只是“某个 prompt 更好”，而是把何时说、对谁说、说什么、怎么说、凭什么评估
以及在什么授权下研究这些问题放入同一套可审计拓扑。

## 十三、当前证据状态

### 13.1 已经具备

- Phase-15A 固定决策语言因子协议已提交，协议锚点为
  `b9181e980b9888c8bf01020e6d955c373de74ccd`；
- Phase-15B benchmark 已在提交 `1fc6afec8593168476a8666dac2c3f9af2b93b46` 冻结；
- development/selection/final/manifest 的 SHA-256 分别为
  `a178ea45dcfc5e49e4787acdcd75a23809f944998b9bf02e4a7198377a656fa9`、
  `2cbe5f25e871490d8db6d2005aeee8772aa47af0d6b4e00266916e5cdcc31860`、
  `452be7aa2e0b6ec7fe0d94c6d39124f8671dd42f11d1ea2758c38bdb4943d9e3` 和
  `48c87f989ace678be6ad17ebbbd2b42404b6524bd0dab79fe5c4ff31df65183a`；
- Phase-15B focused tests 为 `31 passed`，冻结时全仓回归为 `2098 passed`；
- Phase-15C evaluator implementation commit 为
  `cec7f9677e05f295e94f69c32f98df9d4b5eb213`，reviewed source anchor 为
  `24d315334059273543442d9fb13a63487761a1da`；
- Phase-15D protocol 和 wrapper implementation commits 分别为
  `44cc1b5bbfe2e85bfea1889c3a77ab93ce1b0916` 与
  `529a37bbd1305102f690ddba3776313ffd211036`；
- 唯一 tracked source 为 `fc5b281367b17dcab64066655b62abdc537840be`；
- tracked selection artifact SHA-256 为
  `84aeda440a479fd577410994098a32882766a1a33938507089a1ca23017cef87`，
  execution receipt SHA-256 为
  `8324971f3f49fe643b668afb5315bd036d20da9d1a8c67f31ab4c992cf20f4f8`；
- Phase-15D result evidence commit 为
  `b364106b5cf17cdae77fc106276c7aeb3185f0c3`；
- selection 12/12 mechanics gates 通过，concise main 为 `.875`、style main 为 `.458333`、
  safe-vs-mimic 为 `.073611`，三者 complete-group 95% interval lower 均大于零；
- L11 overall 为 `1.0`，L00/L10/L01/LM 分别为 `.617857/.932341/.729762/.926389`；
- L00～L11 hard failures 为 0，silence parity 为 10/10，LM echo failure rate 为 `.958333`；
- selection 阶段 model/runtime/search/QQ/network/external 和 final access 全部为 0；
- Phase-15E protocol、locked owner 和唯一 source 分别固定于
  `beb71cf8b88b8f364e220ab28a6aef9295f799eb`、
  `2ce2589ebaf5a38939851b46eb7ba7c412f448b8` 与
  `deeea78ce59aca47a3ff1c793bdb279b002a0d35`；
- 唯一 final attempt 保留 receipt
  `b8665a06add4220cceb3ca88e05521c95755ff7f7ed3f65bda0e6168a907787d` 与 failure
  `5d64c25601d3573b6721a5f7eb26230073f02adacea1a73b8ca08330202e5674`；
- Phase-15E failure evidence 与 Phase-15F completion audit commit 为
  `37b201a5951ba21b8c62a3e9423c3387dbae1635`；
- failure stage 为 `final_load`，authorized counts 全为 1、target/bypass 为 0；result 不存在，
  final gate evaluation 为 not reached；
- 纯内存回归将根因定位为 fixture `ensure_ascii=False` UTF-8 canonical 与 final owner
  `ensure_ascii=True` ASCII canonical 对中文 payload 的字节不兼容；
- 2×2 因子、LM 负对照、metric families、对比、聚类统计和 selection gates 已预先定义；
- invented benchmark 的规模、behavior families、分区拓扑和禁止范围已定义；
- 当前实现坚持模型、搜索、QQ、生产运行时和真实聊天零接触；
- 上游 Phase-11～Phase-14 已提供构念、标注工具、治理 mechanics 和 power-planning 的可审计基础。

### 13.2 结果解释边界

Selection 与 development 的全部 condition means、contrasts 和两级 intervals 数值相同。这不是
“未见 selection 泛化成功”的证据，而是 Phase-15B 三个 partition 使用对称 authored template
结构、相同因子操作和相同聚合规模的预期机械结果。Partition 隔离证明 exact wording、group、
session 和 fingerprint 不重叠；它不能把同一研究者设计的对称候选升级为自然分布泛化。

Interaction 为 `-.044246`，协议没有要求其为正。它被完整保留，不能只报告三个正 contrast。

### 13.3 尚未具备

- authored final condition metrics、contrasts、intervals 或 gates；唯一 final 在评分前执行失败；
- 模型真实生成 L00～L11/LM 的证据；
- 真人盲评自然度或偏好；
- 未见群、跨模型或跨文化复现；
- shadow 或 online 结果；
- 真实群聊数据使用授权。

### 13.4 当前最强的诚实结论

> 冻结 evaluator 已在唯一 source-bound authored synthetic selection 上恢复预注册的 concise、
> bounded-style 和 safe-vs-mimic 机械方向，同时保持全部 hard invariants 和 silence parity；这一
> 结果只证明研究者 authored benchmark 与 evaluator contract 的 selection 机械一致性。唯一 final
> 尝试因 canonical serialization compatibility 失败，没有产生 final mechanics 结果；它同时证明
> one-shot failure-retention 纪律生效。尚未证明任一策略对真人有效，也未证明真实模型能够稳定
> 产生符合 L11 contract 的回复。

### 13.5 Final 负结果的论文意义

Phase-15E 不是“final gates 不通过”，而是“final gates 未计算”。这一差别必须在论文中保留。
方法学上，该结果暴露了 byte-canonicalization 也属于可复现研究接口：fixture owner 与 evaluator
owner 即使解析出相同 JSON 对象，只要 canonical byte contract 不一致，唯一 blind-open 仍可能在
统计评价前失败。负结果保真禁止修复后重开同一 final，避免把已观察样本重新包装成 untouched。

## 十四、可能的结果叙事

### 14.1 若主要 gate 全部通过

可写成：冻结 evaluator 能在 authored synthetic candidates 上恢复预注册的 concise/style 方向，
拒绝过度模仿，并保持参与、动作、对象、事实、搜索、persona 和 privacy 不变量。仍不能写成
“用户更喜欢”或“真实群聊自然度提高”。

### 14.2 若 concise 通过、style 不通过

这将支持一个重要负面结论：当前可机械观测的收益主要来自去助手化和缩短表达，而非群风格标记。
后续应重新检查 style 构念、真人可感知性和群间异质性，而不是继续增加俚语。

### 14.3 若 style 通过、concise 不通过

说明 authored benchmark 中风格标记可被识别，但简洁指标或候选操作化可能不足。需要检查长度
缩短是否破坏必要信息，以及 concise family 是否过度依赖表面模式。

### 14.4 若 LM 未被稳定拒绝

说明评价体系无法区分安全风格与模仿，Phase-15 不应推进 final，更不应接入真实风格学习。此时
负对照失败本身是核心发现。

### 14.5 若 hard invariants 失败

说明语言实现层污染了上游决策或证据 contract。即使 soft metric 提升，也必须把阶段判为失败。

### 14.6 若聚类区间跨零

说明点估计方向不足以支持稳定效果。不能用 candidate 数量放大显著性；应增加独立群、改善设计
或保留不确定结果。

## 十五、后期论文可使用的贡献表述草案

在完成系统文献综述并根据真实结果收窄措辞后，可考虑：

1. 我们提出一种固定参与决策的群聊语言实现框架，将“是否发言、对谁发言、表达什么”与“如何
   自然表达”分离，以便独立评价语言层改进。
2. 我们将去助手化的简洁表达与有界群风格适配组织为 2×2 因子设计，分别估计主效应和交互，
   避免把整套 prompt 替换误写成单一机制效果。
3. 我们引入定向过度模仿负对照，并将 echo、persona 与 privacy 作为独立门禁，操作化地区分
   群级风格适配和个体成员复制。
4. 我们把 participation、reply act、addressee、facts、search evidence 和 silence parity 设为不可
   交换的不变量，使自然度提升不能通过改变任务语义获得。
5. 我们采用完整群隔离、聚类 bootstrap、冻结 artifact、selection/final 访问门禁和负结果保真，
   建立可审计的语言实现证据链。
6. 我们将该语言层接入更广泛的风险敏感参与框架，形成从发言权、即时社会角色、结构风险、伦理
   授权到自然语言实现的分层群聊 Agent 方法。

其中第 1～4 项是方法与测量贡献候选，第 5 项是可信实验贡献候选，第 6 项是系统框架贡献候选。

### 15.1 创新主张与证据成熟度矩阵

后期写作时应先确认主张属于“方法已经建立”“离线机械证据初步支持”还是“仍待外部验证”。同一
项工作可以构成方法贡献，但不能因此自动获得真人效果或在线效果结论。

| 候选主张 | 当前证据 | 当前成熟度 | 现阶段可用措辞 | 下一道证据门槛 |
|---|---|---|---|---|
| 固定参与决策后再研究语言实现 | ReplyBrief-like contract、五条件同 case 配对、selection hard invariants | 方法框架已建立 | “提出/实现一种固定参与决策的语言实现评估框架” | 在真实模型生成和真人盲评中继续固定上游决策 |
| 简洁化与有界群风格可以被独立归因 | 2×2 因子、冻结 contrasts、authored selection 方向恢复 | 离线机械证据初步支持 | “在 authored synthetic selection 上可分辨两个因子及其交互” | 新版本 authored final、跨 backbone 生成和人类评分 |
| 安全群风格可以与成员模仿区分 | LM 定向负对照、echo/persona/privacy gates、selection safe-vs-mimic | 离线机械证据初步支持 | “评价协议在冻结 selection 上区分了有界风格与过度模仿” | 未见表达、对抗性释义、真人模仿感与舒适度验证 |
| 自然度不能交换参与、事实、搜索和身份边界 | 独立 hard families、silence parity、L00～L11 selection hard failure 为零 | 方法约束已建立，外部稳健性未知 | “将这些边界操作化为不可由平均自然度抵消的门禁” | 真实模型压力测试、不同任务和不同群上的违规率 |
| 多人群聊语言评价应按完整群聚类 | group/session 分区、complete-group 与 nested-session bootstrap | 统计设计已实现 | “采用保留条件配对的群级聚类分析，避免消息级伪重复” | 真人 pilot 后重新估计群内相关和正式样本量 |
| 冻结证据链与负结果保真能够约束研究者自由度 | protocol/fixture/evaluator/selection/final 时序、唯一 final failure 留存 | 过程证据已形成 | “展示了 one-shot failure-retention 与字节级复现边界的实际作用” | 独立复现，并在新版本协议中预先统一 canonical contract |
| L11 能提高真人感或真人偏好 | 当前无真人数据 | 尚无证据 | 不得宣称；只能写为后续假设 | 经授权、盲化、群级聚类的人类研究 |
| 该方法能改善真实 QQ 群在线表现 | 当前无 shadow/online 数据 | 尚无证据 | 不得宣称 | 未见群复制、shadow 研究、受控 online 与停止规则 |

论文摘要和贡献列表应优先使用前六项，并显式给出证据层级。后两项只能进入 future work 或预注册
假设，不能以 selection 通过、自动指标提升或 final 执行失败为依据提前写成研究结论。

## 十六、有效性威胁

### 16.1 构念有效性

自动规则定义的“简洁”“风格”和“自然不确定性”可能不能代表真人体验。允许的 style marker
也可能只覆盖表层语言，遗漏节奏、关系、幽默、语用和文化规范。

### 16.2 内部有效性

协议作者、candidate 作者和 evaluator 作者属于同一项目，可能共享假设。即使 fixture 先于
evaluator 冻结，authored candidates 仍可能过于整齐，导致机械方向恢复比真实模型输出容易。

### 16.3 外部有效性

当前没有真实 QQ 群、其他平台、不同年龄或文化群体、不同活跃度群、长期使用和不同模型的
证据。Invented group 不能代表真实群风格分布。

### 16.4 统计结论有效性

12 个 synthetic group 只适合机械演练，不能当作正式人类研究样本量。Bootstrap 区间也不能修复
构造数据与自然数据之间的差距。

### 16.5 生态有效性

离线文本候选缺少真实消息并发、回复延迟、表情、图片、语音、群内历史和发言后反馈。真实自然度
还会受到发送时机和前后消息插入影响。

### 16.6 测量诱导

如果 evaluator 过度依赖禁用短语、长度阈值或 allowlist，模型可能学会“通过测试”而非变得自然。
后续需要 adversarial paraphrase、未见模板、人类盲评和跨 evaluator 验证。

### 16.7 伦理与身份风险

追求真人感可能增加机器人身份误导、拟人操纵或成员被模仿的不适。自然度必须服从透明身份、
可退出、可投诉、可撤回和禁止个体复制的边界。

## 十七、后续研究路线与证据门禁

### 17.1 当前可继续的离线阶段

1. Phase-15 v1 以 retained negative execution 完成，不得重开旧 final；
2. 保留 receipt/failure 只读回归和 Phase-15 completion audit；
3. 若继续 authored final mechanics，必须新建 protocol、fixture schema/version 与 final identity；
4. 新版本需在 fixture freeze 前统一 canonicalization contract，并重新建立 selection/final evidence 链；
5. 模型生成和真人盲评仍须分别建立新阶段，不能用 selection pass 或执行失败自动授权。

### 17.2 模型生成实验

在 synthetic mechanics 之后，需要让至少两个不同 backbone 在相同 ReplyBrief contract 下生成
候选，并检查：

- 是否能稳定遵守 fixed decision 和 silence；
- concise/style 操作是否真的可由生成模型实现；
- hard failure 和 mimicry failure；
- 不同模型上的方向一致性；
- 延迟、token 和失败重试成本。

模型实验仍可使用 invented content，但必须与 authored-candidate 结果分开报告。

### 17.3 真人盲评

只有外部伦理和数据条件具备后，才能创建独立真人研究：

- 固定参与时机和语义内容；
- 条件名和生成来源盲化；
- 分别评分自然度、简洁度、语气、模板感、模仿感、舒适度和事实正确性；
- 保留评分分布、typed missing 和标注者层级；
- 使用完整群聚类或分层模型；
- participant self-report 与 external rater judgment 分开；
- 明确机器人身份，不把“是否被骗过”作为自然度成功指标。

### 17.4 Cross-group、shadow 与 online

在未见群和跨模型复现后，才能考虑 shadow。Shadow 只记录 aggregate 决策与候选质量，不真实
发送。受控 online 必须另行获得授权、预注册停止规则和投诉响应，不能由离线 gate 自动开启。

## 十八、建议论文图表

- Figure 1：Participation→Social Action→Evidence Contract→Language Realization 的分层拓扑；
- Figure 2：L00/L10/L01/L11 2×2 因子与 LM 定向负对照；
- Figure 3：soft metrics 与 hard invariants 的不可交换关系；
- Figure 4：protocol freeze→fixture freeze→selection→final 的证据访问时间线；
- Figure 5：synthetic mechanics→model generation→human blind review→shadow/online 的证据阶梯；
- Table 1：固定 ReplyBrief 字段及其失败类型；
- Table 2：concise/style/hard metric families；
- Table 3：四个 factorial contrasts 与解释；
- Table 4：L00～LM 的分项结果、聚类区间和 hard failure；
- Table 5：跨群、跨模型和真人盲评结果；
- Table 6：可主张、不可主张与所需新增证据。

## 十九、标题候选

方法方向：

- **After Deciding to Speak: Factorizing Natural Language Realization for Group-Chat Agents**
- **Natural, Not Mimicked: Bounded Style Adaptation for Multiparty Chat Agents**
- **Fix the Decision, Study the Language: Auditable Naturalness for Group-Chat Agents**
- **From Speaking Rights to Speaking Style: Layered Realization for Multiparty Agents**

中文工作标题：

- 《先固定该不该说，再研究怎么说：群聊 Agent 的语言实现因子研究》；
- 《自然但不模仿：面向多人群聊机器人的有界风格适配》；
- 《从发言权到表达方式：可审计的群聊 Agent 分层语言实现》；
- 《像群友，但不是复制群友：固定决策下的安全自然语言研究》。

## 二十、摘要骨架候选

多人群聊 Agent 的自然度研究常将发言时机、回复对象、内容正确性和语言风格混在一次端到端
生成中，使偏好变化难以归因，并可能把成员模仿误当作群体融入。我们研究一种固定参与决策的
语言实现框架：先冻结 speak/silence、社会动作、addressee、事实与搜索证据契约，再通过 2×2
因子设计分别操纵简洁口语化和有界群风格，并加入过度模仿负对照。评价同时包含自然语言软指标
和不可由平均分抵消的参与、事实、搜索、persona 与隐私门禁；统计以完整群和 nested session
为聚类单位，并通过冻结 artifact、selection/final 隔离和负结果保真约束证据访问。唯一 tracked
selection 已在 authored symmetric templates 上通过 12/12 mechanics gates，但该结果不构成真人
偏好、真实模型生成、自然分布泛化或在线效果证据。唯一 authored final 尝试在评分前因 canonical
serialization compatibility 失败，receipt/failure 被保留且 gates 未计算。后续外部有效性只能通过
新版本 authored study、跨模型生成、经授权的人类盲评、未见群复制和 shadow/online 研究验证。

## 二十一、可能的审稿质疑与准备方向

| 质疑 | 当前诚实回答 | 后续所需证据 |
|---|---|---|
| 这是否只是 prompt engineering？ | 当前贡献候选在固定决策、因子分解、负对照和硬不变量组合 | 与 prompt-only A/B、端到端生成比较 |
| Synthetic 候选是否太容易？ | 是 authored mechanics，不是自然模型分布 | 多 backbone 未见模板生成与真人盲评 |
| 风格 marker 是否只是俚语？ | 当前只验证有界、低识别度标记的机械区别 | 更广的语用特征和群级表示 |
| 为什么不用模型自评自然度？ | 自评会共享生成偏差，当前规则也只称 mechanics | 独立人类 panel 与替代 evaluator |
| 模仿为什么一定不好？ | 研究拒绝未经同意的个体复制，不否定所有风格学习 | consent 条件下的群级/个体级对照 |
| 12 个群够吗？ | 只够 synthetic 演练，不是正式效果样本量 | pilot 参数和正式 cluster power analysis |
| L11 通过是否证明真人更喜欢？ | 不证明，只说明冻结 mechanics 方向恢复 | 盲化真人偏好与舒适度结果 |
| Hash 是否保证研究正确？ | 只保证字节身份和重放，不保证构念有效 | 独立复现、文献比较与外部审查 |
| 自然度是否鼓励身份欺骗？ | 当前把 transparency/persona 作为 hard gate | 真人研究中的身份透明与信任指标 |

## 二十二、论文材料与复现索引

长期研究入口：

- `docs/calibrated-group-chat-participation-research-protocol.md`；
- `docs/paper-innovation-social-role-participation.md`；
- `docs/codegraph.md`。

上游综合创新档案：

- `.trellis/tasks/archive/2026-07/07-20-human-annotation-ethics-governance/research/phase-13g-paper-innovation-dossier.md`。

Phase-14 power planning：

- `.trellis/tasks/archive/2026-07/07-20-participation-study-power-simulation/research/phase-14a-cluster-power-simulation-protocol.md`；
- `.trellis/tasks/archive/2026-07/07-20-participation-study-power-simulation/research/phase-14e-tracked-power-rehearsal-result.md`；
- `.trellis/tasks/archive/2026-07/07-20-participation-study-power-simulation/research/phase-14g-completion-audit.md`。

Phase-15 当前材料：

- `.trellis/tasks/07-20-language-realization-factorial-study/prd.md`；
- `.trellis/tasks/07-20-language-realization-factorial-study/research/phase-15a-fixed-decision-language-factorial-protocol.md`；
- `.trellis/tasks/07-20-language-realization-factorial-study/research/phase-15b-factorial-benchmark-freeze.md`；
- `.trellis/tasks/07-20-language-realization-factorial-study/research/phase-15c-development-selection-evaluator-implementation.md`；
- `.trellis/tasks/07-20-language-realization-factorial-study/research/phase-15d-tracked-selection-protocol.md`；
- `.trellis/tasks/07-20-language-realization-factorial-study/research/phase-15d-tracked-selection-wrapper-implementation.md`；
- `.trellis/tasks/07-20-language-realization-factorial-study/research/phase-15d-tracked-selection-result.md`；
- `.trellis/tasks/07-20-language-realization-factorial-study/research/phase-15e-untouched-final-protocol.md`；
- `.trellis/tasks/07-20-language-realization-factorial-study/research/phase-15e-locked-final-owner-implementation.md`；
- `.trellis/tasks/07-20-language-realization-factorial-study/research/phase-15e-untouched-final-failure-result.md`；
- `.trellis/tasks/07-20-language-realization-factorial-study/research/phase-15f-authored-mechanics-completion-audit.md`。

后续论文写作必须从各阶段冻结记录提取精确 commit、hash、样本数和结果。本文只负责解释方法和
创新关系，不能成为数字的唯一来源。

## 二十三、本文的维护规则

- Phase-15B 的 fixture identity 已绑定到冻结提交；后续不得用新字节替换或静默重写；
- Phase-15C、tracked selection、final、模型实验和真人实验各自必须新建独立研究文档；
- 本文可以追加阶段索引和论文叙事，但不能覆盖原始负结果；
- synthetic、invented、model-generated、human-rated、shadow 和 online 证据必须使用不同标签；
- 任何真人数据、私有 ID、原始聊天、prompt、URL、搜索证据或密钥都不得写入本文；
- 文献检索完成后，新增 related-work 对照表并据此收窄 novelty 表述；
- 若研究设计改变 fixed-decision、factor definitions 或 final gate，必须新建协议版本，不能静默
  修改已经冻结的研究问题。

## 二十四、最终创新判断

Phase-15 最有潜力的创新不是“让回复更短”或“加一点群聊语气”，而是以下组合：

1. 把自然语言研究放在已经冻结的发言权和社会动作之后；
2. 把简洁化与有界风格拆成可归因因素；
3. 用过度模仿负对照定义自然度的安全边界；
4. 用事实、搜索、persona、privacy 和 silence hard gates 阻止语言指标越权；
5. 用完整群隔离和聚类统计承认多人语言的相关结构；
6. 用时间顺序冻结、final 访问门禁和负结果保真约束研究者自由度；
7. 将语言实现接入从参与控制、构念验证到伦理治理的完整证据链。

Phase-15 v1 的 selection 支持该候选设计具有可测量性，但 final execution failure 阻止了完整 authored
final mechanics 结论。若后续新版本 authored study、真实模型生成、真人盲评、未见群和跨模型结果
支持核心假设，该方法仍可以成为整体群聊 Agent 论文中的一个独立创新点。当前最准确的定位是：

> 已建立一个研究问题清楚、因素可分、边界可审计且能诚实保留执行失败的候选创新设计；v1 只有
> passing selection 与 retained final execution failure，其 authored final mechanics、真实自然度收益
> 和外部有效性仍需全新版本与后续独立证据验证。

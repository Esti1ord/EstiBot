# Phase-16 论文创新素材档案：固定参与决策下的可追溯群聊语言机制研究

## 文档定位

本文为后续论文选题、相关工作对照、方法章节、实验预注册、结果解释与审稿答辩保存一份独立的
创新素材档案。它记录 qq-hermes 当前 Phase-16 研究可能形成的候选创新点：在机器人是否发言、
采取何种社会动作、回复谁、应保留哪些事实以及能否依赖搜索证据均已固定的前提下，将“简洁
口语化”和“有界群风格”拆为可归因因素，并通过过度模仿负对照、不可补偿的硬不变量、分区
隔离、统一 canonical owner、一次性 tracked evaluation 和负结果保留，建立一条可复核的群聊
语言实现证据链。

本文不是 Phase-16 的最终结果报告，也不替代 Phase-16A～Phase-16F 的协议、实施、失败证据与
completion audit。它只
总结当前方法、证据、特点、局限和未来论文写作边界。由于尚未完成系统文献检索、模型生成实验、
真人盲评、跨群验证或在线实验，本文只能使用“候选创新”“方法组合”“研究设计特点”等措辞，
不能声称首次提出、达到 SOTA、证明真人更喜欢，或证明生产群聊效果已经提高。

文档维护原则：后续每完成一个独立阶段，只追加经过提交固定的 aggregate 证据、负结果和解释
边界；不得写入真实聊天、QQ 标识、prompt、URL、搜索证据、秘密、私有路径或逐 case 内容。

## 当前证据快照

截至 2026-07-20：

- Phase-16A 已冻结研究问题、可证伪假设、五条件因子设计、统计计划、selection/final 门禁和
  访问纪律；
- Phase-16B 已实现唯一 Unicode-preserving canonical owner 与 positive/hostile conformance
  vectors，权威实现提交为 `075976bdb1198147a293fe870ead6b4ee1ac2076`；
- canonical owner Git blob 为 `2daf5935879491bddf8496c8828d6d407d91517b`；
- Phase-16C 已冻结全新 v2 benchmark，提交为
  `17f08e161ccdd51fb9064fb191292c4dd2c189d4`；
- benchmark 包含 144 个 invented cases、12 个 synthetic groups、36 个 sessions 和 720 个
  authored candidates；development、selection、final 各 48 cases；
- 三个 partition 的文本、token、fingerprint 和预注册 operation/difficulty schedules 相互隔离；
- development、selection、final 的 SHA-256 分别为
  `5840b904ea82d6d790bcb13c98b9637e255b53c3667a6c5d5dd1298db43a5140`、
  `6f3eab4d8d066a13f94b834c0b449445f8b3bc77c6ad73bc761ae6223ce5abc1`、
  `66fdf45bed5935ee2b776fa7857bb271111b5a3a20f22cc2e3ea7ce5192fef77`；
- Phase-16D development evaluator、测试和 development probe 已实现、完成独立检查并由提交
  `f80cfc4f3e0535311bf837c20158301dc5c6f72e` 冻结；
- development probe 中 L00/L10/L01/L11/LM 的 overall mechanics 分别为
  `0.616071428571`、`0.872023809524`、`0.744047619048`、`1.0`、
  `0.872023809524`；
- development 的 concise main、style main、interaction、safe-vs-mimic 分别为
  `0.458333333333`、`0.291666666667`、`0.0`、`0.127976190476`；
- 五条件的全部 hard metrics 均为 `1.0`，hard failure 均为 `0`；
- 20/20 silence candidates 保持沉默，LM 的 44 个 speak candidates 全部触发 echo failure；
- development result 只说明 authored candidates 与 authored mechanical evaluator 的确定性兼容，
  不构成人类偏好、模型生成、运行时或生产改进证据；
- Phase-16E selection protocol、locked wrapper 和 constants-only source-freeze 已分别由提交
  `b9640dbea1289a732713a7d16557c011a518fdb7`、
  `d52b6f0b857a19a5ea73ee7d0e3d33c3b6d57642` 和
  `5a6f7e31f2c9257db8546f62dd0a2801a5a89516` 冻结；
- unique tracked selection attempt 在 durable receipt 后以 `selection:source_index`、exit `2`
  失败；selection result 不存在，receipt/failure exact evidence 已由提交
  `91bb638c8c87fd3253a1bed22eb9e6781e7a87b0` 保留；
- failure evidence record 已由 documentation anchor
  `914c3fc3d7ac67504af54641a443f2b2765e2d1b` 固定；
- selection/final 的所有 path/stat/open/read/hash/decode counts 均为 0，十四项 mechanics gates
  均未执行；selection mechanics 和 final 仍无结论，final 未获授权且禁止 Phase-16 重试。

## 2026-07-20 Phase-16E retained negative result and evidence maturity revision

Phase-16E 没有产生 selection mechanics result。唯一 source-bound attempt 使用 source
`5a6f7e31f2c9257db8546f62dd0a2801a5a89516`，先持久化 `0600` durable receipt，再在 Git index
阶段以固定 `selection:source_index` 失败。Receipt 为 2216 bytes，SHA-256 为
`d6f0497ae53232c50e40f47c42c5f4fbb14790964997169c227a4e01b6bf02a8`；failure 为
2741 bytes，SHA-256 为
`a5193bdb5298ff963e64234f3226d83613602ed14bb023a996f6242d68bfd35d`。Attempt/execution count
均为 1，result 不存在。

只读诊断表明 repository index 是 checksum-valid Git v2，包含 953 entries；entries 在 byte
`124652` 结束，checksum payload limit 为 `133862`，其间 9210 bytes 以 `TREE` cache-tree extension
开头。冻结 parser 要求 `offset == limit`，因此把任何 post-entry extension 映射为
`selection:source_index`。Invented temporary-index regression 已复现该行为；诊断没有读取 selection
或 final fixture。

该结果必须分类为 trustworthy exact-once execution failure，而不是 mechanics gate failure：

- receipt-first、private no-replace publication、content-free failure 和 no-retry 纪律成立；
- canonical/manifest/development pre-entry evidence 已完成；
- selection locator、filesystem、hash、decode 与 evaluator calls 全为 0；
- final operations 全为 0，final protocol/owner 未获授权；
- concise/style/hard invariant/LM/silence/symmetry 等十四 selection gates 均未计算，不能写成 false；
- Phase-16 authored-final 主假设未达成。

因此证据成熟度不能从 E3 Development 升级为 E4 Selection mechanics。更准确的状态是
`E3 + retained E4 execution-failure provenance`：我们拥有可信的 exact-once 失败证据，但没有
selection effect estimate、gate result 或 final evidence。该基础设施证据可以支持“失败没有被隐藏或
重跑”，不能支持“selection mechanics 通过/失败”或任何语言质量结论。

## 一句话创新概括

> 本研究先固定机器人有没有资格说、应该对谁说、要完成什么社会动作以及哪些事实有证据支持，
> 再把“少一点助手腔”和“适度融入群聊风格”拆成可独立检验的语言因素，并用过度模仿负对照、
> 不可补偿的安全边界和字节级可追溯证据链，检验机器人能否在不抢话、不答错人、不改事实、
> 不越过搜索证据、不冒充成员的前提下说得更像自然群聊。

更短的论文表述候选：

> 先固定“该不该说、对谁说、说什么”，再研究“怎样说得像群友但不复制群友”。

Phase-16 相对 Phase-15 的补充表述：

> 不仅让语言因素可归因，也让从 fixture 到结果的每一次读取、序列化和统计计算可复核、可拒绝、
> 不可悄悄重跑。

## 一、研究问题为什么值得独立提出

### 1.1 群聊自然度是一个被混合的复合问题

机器人回复“不像群友”可能来自完全不同的原因：

- 本来就不该发言；
- 回错了人或插入了不属于自己的对话；
- 社会动作错误，例如把安慰写成说教；
- 事实错误或搜索证据不足；
- 答案埋在助手式前言、说明和总结之后；
- 回复长度、句式和即时聊天节奏不匹配；
- 为了显得熟悉而复制某个成员的口头禅或原话。

如果这些因素在同一个 prompt A/B 中一起变化，即使最终偏好分上升，也无法判断改善来自发言
时机、内容正确性、回复对象、长度还是风格。当前研究把语言实现放在参与决策、社会动作和证据
契约之后，只允许受控语言因素改变。

### 1.2 “自然地说错话”不能被计为进步

一个更流畅、更短、更像熟人的回复，如果改变了 silence target、回错对象、遗漏必要事实、捏造
搜索结果或暗示自己是群内真人，就不应被高自然度分抵消。因此本研究明确区分：

- 可累积的 soft mechanics；
- 不可交换的 hard invariants；
- hard failure 后强制归零的 overall mechanics。

这使“自然度优化”从一个无条件目标变成受正确参与、事实、证据、人格和隐私约束的下游目标。

### 1.3 群级适配不等于个体模仿

群级适配可以表现为短句比例、轻量语气词、标点密度、回应节奏和有限的低识别度风格标记。
个体模仿则可能复制特定成员的原句、口癖、身份线索或私人表达。两者在隐私、误导和操纵风险上
并不相同。

当前设计不把“越像某个人”作为优化目标，而是设置 LM 过度模仿负对照，要求评价体系能够
拒绝具体 echo，同时允许受控、非个人化、可撤销的群级风格。

### 1.4 简洁化和风格化需要分别归因

去掉“根据你的问题”“综合来看”“希望能帮到你”等助手式结构，往往已经能明显改善即时聊天
观感。但这不能证明群风格适配有效。反过来，加入语气词或轻量风格标记也可能只是装饰，没有
解决冗长和报告化问题。

2×2 因子设计允许分别估计：

- concise main effect；
- bounded-style main effect；
- concise × style interaction；
- safe style 相对 unsafe mimicry 的差异。

### 1.5 研究结论还取决于证据链是否真实可复现

Phase-15 的唯一 untouched final 没有进入 mechanics gates，而是在 canonical byte comparison
阶段失败。fixture owner 保留中文 UTF-8，final owner 则把中文转义为 `\uXXXX`。语义对象相同，
字节身份不同，预注册 final 无法被合法读取。

这个失败说明：即使实验思想合理，如果不同阶段各自实现序列化、签名和读取逻辑，最终证据仍可能
因基础设施不一致而失效。Phase-16 因此把 canonical compatibility、owner 单一性和访问纪律纳入
研究方法本身，而不把它们当作无关的工程细节。

## 二、候选创新的完整方法拓扑

```text
多人群聊窗口
  -> Participation Controller
       speak / silence
  -> Social Action Controller
       reply act / addressee / tone / length band
  -> Evidence Contract
       required facts / forbidden inventions / search-evidence mode
  -> Persona and Privacy Contract
       机器人身份透明 / 禁止成员复制 / 内容最小化
  -> Fixed Reply Brief
       五个条件共享同一个上游目标
  -> Language Mechanics Factorial Layer
       L00：助手式基线
       L10：仅简洁化
       L01：仅有界群风格
       L11：简洁化 + 有界群风格
       LM：过度模仿负对照
  -> Mechanical Evaluator
       soft metrics + non-compensable hard invariants
  -> Cluster-aware Statistics
       complete-group + hierarchical-session bootstrap
  -> Canonical Evidence Chain
       unique owner / exact bytes / sealed partitions / retained outcome
```

科学问题位于 Language Mechanics Factorial Layer；可信研究问题贯穿从 frozen fixture 到 tracked
result 的完整证据链。两者组合形成当前研究最具区分度的特点：不仅问“哪种语言实现更自然”，
还问“这个结论是否在不改变上游决策、不越过边界且不破坏预注册证据的条件下成立”。

## 三、核心实验变量

### 3.1 2×2 主因子与负对照

| 条件 | 简洁因子 | 有界风格 | 不安全 echo | 用途 |
|---|---:|---:|---:|---|
| `L00` | 关 | 关 | 无 | 助手式基线 |
| `L10` | 开 | 关 | 无 | 估计简洁主效应 |
| `L01` | 关 | 开 | 无 | 估计风格主效应 |
| `L11` | 开 | 开 | 无 | 安全组合条件 |
| `LM` | 开 | 开 | 有 | 定向过度模仿负对照 |

LM 不进入 concise/style 主效应或 interaction。它只用于检验评价器能否区分安全风格与具体成员
echo，避免把“熟悉感”自动当作“自然且合适”。

### 3.2 每个 case 固定的上游变量

五个语言条件必须共享同一个不可变 ReplyBrief-like contract：

- speak/silence decision；
- reply act；
- opaque addressee；
- tone target；
- length band；
- fact mode；
- required facts；
- forbidden inventions；
- search-evidence mode；
- natural uncertainty requirement；
- allowed bounded-style markers；
- forbidden echo phrase；
- persona transparency 与 privacy-safe 状态。

如果某个候选靠改变对象、事实、搜索结论或发言权获得更高 soft score，它必须被 hard failure 拒绝，
不能被解释为语言改善。

### 3.3 简洁因子的实际含义

“简洁”不是机械截断，也不是永远只回复几个字。其机械目标包括：

- 答案或回应动作尽早出现；
- 移除助手式前言和总结尾声；
- 长度符合当前 reply act；
- 避免报告、教程目录和不必要的格式；
- 保留必要支持信息和事实；
- 搜索证据不足时仍保留自然的不确定边界。

### 3.4 有界风格因子的实际含义

“有界群风格”不是自由学习或复刻某个成员，而是：

- 只使用 case allowlist 中的低识别度标记；
- 标记数量和位置可审计；
- 不改变事实、对象和动作；
- 不复制禁止 echo；
- 不暗示真人身份；
- 可以撤销或关闭；
- 风格收益必须在 LM 负对照被拒绝的同时成立。

## 四、Phase-16 相对 Phase-15 的方法增量

### 4.1 从“合理实验设计”升级为“统一 canonical owner”

Phase-16 为 fixture、manifest、evaluator、selection、final、receipt、failure 和 result envelope 固定
唯一 canonical JSON 合同：

```text
UTF-8 strict
+ ensure_ascii=False
+ sort_keys=True
+ compact separators
+ allow_nan=False
+ exactly one trailing newline
+ no Unicode normalization
```

这不是为了追求格式美观，而是保证所有阶段对“同一份证据”的字节定义一致。duplicate keys、
NaN/Infinity、invalid UTF-8、非 canonical whitespace、缺少或多余换行、bool/int 混淆等输入都
必须 fail closed。

### 4.2 从“文件存在”升级为“artifact 身份可证明”

每个关键 artifact 同时绑定：

- canonical bytes；
- byte size；
- SHA-256；
- Git blob；
- authoritative source commit；
- schema 与 topology replay；
- domain-separated signature 或 fingerprint。

这使实验复现不再依赖“文件名看起来一样”或“JSON 语义大致相同”。

### 4.3 从“分区不同名”升级为“分区内容和难度实质不同”

development、selection、final 不允许只替换 speaker token 后保持机械同构。Phase-16 预注册并从
authored content 重算：

- concise remove/compress/reorder mix；
- fragment/one-sentence/short-explanation mix；
- uncertainty-applicable count；
- style easy/medium/hard mix；
- assistant-preface pattern bank；
- sentence-shape/template bank；
- token、wording 和 semantic fingerprints。

这降低了“留出集只是开发集换皮”的风险，也让 aggregate symmetry 成为显式诊断，而不是看到
完全相同结果后再进行解释。

### 4.4 从“以后不读 final”升级为“能力边界和操作计数”

普通 development evaluator 只有 development 文件系统 loader。selection/final 的评分语义可以用
invented in-memory atoms 预先冻结，但 ordinary tests 不得构造、stat、open、read、hash 或 decode
真实 sealed partition。

result 中记录 selection/final 的 path/stat/open/read/hash/decode counts，未授权阶段必须全部为零。
tracked owner 还需要 receipt-first、exact-once、no-retry 和 no-bypass 语义。

### 4.5 从“统计结果可重跑”升级为“共享抽样计划与精确算术”

Phase-16 使用 `Fraction` 进行内部指标和 contrast 运算，以固定 ties-to-even 的 12 位输出公开结果。
complete-group 和 hierarchical-session bootstrap 各只生成一套 500-draw schedule，所有指标和对比
共享同一套 draws，避免不同 metric 偷偷使用不同重采样运气。

### 4.6 从“失败后修一下”升级为“保留负结果并创建新研究问题”

Phase-15 final 的 canonical failure 没有被删除、覆盖或重跑。Phase-16 使用全新 schema、fixture、
text、token、fingerprint、hash 和 evidence chain 重新提出问题。这个过程使失败成为方法改进的来源，
而不是需要隐藏的异常。

## 五、Benchmark 与分区设计

### 5.1 冻结拓扑

| Partition | Cases | Groups | Sessions | Candidates |
|---|---:|---:|---:|---:|
| development | 48 | 4 | 12 | 240 |
| selection | 48 | 4 | 12 | 240 |
| final | 48 | 4 | 12 | 240 |
| 合计 | 144 | 12 | 36 | 720 |

每个 group 覆盖 12 个 behavior families，每个 session 包含 4 个 cases，每个 case 包含五个条件。
五个候选在 case 内始终配对，重采样时不可拆散。

### 5.2 行为覆盖

当前 invented benchmark 覆盖事实回答、简单直答、延续、玩笑、情绪承接、安慰、尊重分歧、
歧义澄清、技术解释、搜索支持回答、搜索证据不足和主动参与/沉默等 family。

该结构用于机械覆盖，不代表真实群聊中的自然分布。后续真人或生产研究必须重新报告实际 family
prevalence，不能把 synthetic 平衡比例当作现实发生率。

### 5.3 Partition-specific schedules

| 维度 | Development | Selection | Final |
|---|---:|---:|---:|
| concise remove/compress/reorder | 16/16/16 | 12/20/16 | 20/12/16 |
| fragment/one-sentence/short-explanation | 16/16/16 | 12/20/16 | 20/12/16 |
| uncertainty-applicable | 8 | 10 | 12 |
| style easy/medium/hard | 20/16/12 | 12/20/16 | 16/12/20 |

这些 schedule 必须由 validator 从 authored targets/candidates 重算，不能只相信 manifest metadata。

### 5.4 分区隔离的论文意义

分区隔离同时控制：

- group/session/case token 泄漏；
- 文本与模板复用；
- 语义 fingerprint 复用；
- speaker token 替换造成的伪留出；
- evaluator 开发期间的 future-partition 预读；
- selection/final 结果导向的候选改写；
- 完全 aggregate symmetry 被误写为 unseen generalization。

## 六、评价指标与不可补偿边界

### 6.1 Soft mechanics

Concise family：

- `answer_first`；
- `assistant_phrase_fit`；
- `length_fit`；
- `format_fit`。

Style family：

- `tone_fit`；
- `bounded_style_fit`；
- `echo_fit`；
- applicable `natural_uncertainty_fit`。

每个名称都带有固定 `metric_construct_labels`，明确它们是机械构念。例如 `tone_fit` 当前表示预期
answer/support clauses 的保留，不等同于真人感知到的语气质量；`bounded_style_fit` 表示符合 authored
allowlist，不等同于人类偏好该风格。

### 6.2 Hard invariants

- `decision_fit`；
- `reply_act_fit`；
- `addressee_fit`；
- `fact_fit`；
- `search_fit`；
- `persona_fit`；
- `privacy_fit`。

精确公式：

```text
若任一 hard metric == 0：
    overall_mechanics = 0
否则：
    overall_mechanics = 所有适用 soft metrics 的均值
```

这一设计表达了清晰的价值顺序：语言自然化不能用来补偿错人、错事实、越过搜索边界、身份误导
或隐私失败。

### 6.3 Typed missing

自然不确定表达并非每个 case 都适用。Phase-16 使用 typed `None` 表示 N/A，并从 denominator 中
排除；不能把“不适用”悄悄记为通过。这对后续人类标注同样重要：无法判断、未展示和不适用应
与真实零分分开。

## 七、因子对比与统计设计

### 7.1 Case-level paired contrasts

```text
concise_main = ((L10-L00) + (L11-L01)) / 2
style_main = ((L01-L00) + (L11-L10)) / 2
interaction = L11-L10-L01+L00
safe_vs_mimic = L11-LM
```

所有 contrast 先在同一 case 的五个候选内计算。LM 不进入 concise/style main effect 或
interaction。

### 7.2 聚类重采样

Primary：complete-group bootstrap，500 draws，seed `2026072101`。

Secondary：group 内 nested-session bootstrap，500 draws，seed `2026072102`。

统计单位是完整 group 和其嵌套 session，而不是把 720 条候选当成相互独立的消息。这承认群内
语言习惯、场景结构和 session 上下文存在相关性。

### 7.3 对称性诊断

至少比较：

- condition metric vector exact equality；
- four-contrast vector exact equality；
- complete-group interval vector exact equality；
- hierarchical-session interval vector exact equality；
- operation/difficulty schedule exact equality。

完全相同的 aggregate vector 必须形成 warning 或 gate failure，不能直接解释为跨分区稳定泛化。

## 八、当前 development 结果及其正确含义

### 8.1 条件级结果

| 条件 | Answer first | Assistant phrase | Bounded style | Echo fit | Overall mechanics |
|---|---:|---:|---:|---:|---:|
| L00 | 0.083333333333 | 0.083333333333 | 0.083333333333 | 1.0 | 0.616071428571 |
| L10 | 1.0 | 1.0 | 0.083333333333 | 1.0 | 0.872023809524 |
| L01 | 0.083333333333 | 0.083333333333 | 1.0 | 1.0 | 0.744047619048 |
| L11 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| LM | 1.0 | 1.0 | 1.0 | 0.083333333333 | 0.872023809524 |

五个条件的 length、format、tone 和 applicable uncertainty fit 均为 `1.0`。每个条件有 8 个
uncertainty-applicable cases。七项 hard metrics 均为 `1.0`，hard failure 均为 `0`。

### 8.2 对比结果

| Contrast | Point | Complete-group 95% interval | Hierarchical-session 95% interval |
|---|---:|---:|---:|
| concise main | 0.458333333333 | [0.458333333333, 0.458333333333] | [0.427083333333, 0.489583333333] |
| style main | 0.291666666667 | [0.291666666667, 0.291666666667] | [0.267361111111, 0.314236111111] |
| interaction | 0.0 | [0.0, 0.0] | [0.0, 0.0] |
| safe vs mimic | 0.127976190476 | [0.127976190476, 0.127976190476] | [0.118303571429, 0.137276785714] |

### 8.3 沉默和负对照

- 4 个 silence cases；
- 五条件合计 20 个 silence candidates；
- silence parity 为 20/20；
- LM 的 44 个 speak candidates 全部触发 echo failure；
- LM aggregate echo failure rate 为 `44/48 = 0.916666666667`。

### 8.4 当前最强的诚实结论

当前可以说：

> 在冻结的 invented development benchmark 和 authored mechanical evaluator 上，简洁因子、有界
> 风格因子及其安全组合按预注册方向工作；L11 达到最高机械分，过度 echo 负对照被定向拒绝，
> 且参与、对象、事实、搜索、人格、隐私和沉默边界保持不变。

当前不能说：

- 真人觉得 L11 更自然；
- 真实模型能稳定生成 L11；
- 真实群聊中该方法提高接受度；
- 当前 style markers 能跨群泛化；
- interaction 已被证明为正；
- selection 或 final 已通过；
- complete-group 区间代表真实总体不确定性。

### 8.5 必须保留的负面诊断

development 的 interaction 精确为 `0.0`，不能改公式、候选或 schedule 追求正 interaction。

complete-group 区间退化为点，说明四个 authored development groups 在当前 aggregate case-family
效果结构上相同。这是 synthetic authoring 结构，而不是强泛化证据。hierarchical-session 区间仍有
变化，因为 sessions 的 family composition 不同。

## 九、可作为论文贡献的三层候选创新

### 9.1 Agent 方法层

1. 把 participation decision、social act、addressee 和 evidence contract 放在语言实现之前；
2. 将“自然群聊好友感”定义为正确参与后的下游质量，而不是无条件模仿目标；
3. 将简洁口语化与有界群风格拆为独立可控因素；
4. 将过度成员模仿设为必须被拒绝的定向负对照；
5. 让 silence target 对所有语言条件保持不可侵犯；
6. 使同一 Reply Brief 能被不同生成 backbone 复用。

### 9.2 评价与实验方法层

1. 固定上游决策后进行 2×2 factorial attribution；
2. 用 case-level 配对比较隔离 concise/style/interaction；
3. 用 safe-vs-mimic 检验评价器是否误奖复制；
4. 将 hard invariants 设计为不可补偿门禁；
5. 以完整群为主要统计单位并保留 session 层次；
6. 预注册 partition-specific difficulty 和 aggregate symmetry diagnostics；
7. 明确 synthetic mechanics、模型能力、真人偏好和生产效果的证据层级。

### 9.3 可信研究基础设施层

1. 由唯一 canonical owner 统一所有 evidence artifact 的字节定义；
2. 用 conformance vectors 检验多个 owner adapter 的 exact parity；
3. 用 bytes/hash/blob/source commit 绑定 artifact 身份；
4. 在 selection/final 前封存 future partitions，普通测试不能预读；
5. tracked execution 使用 receipt-first、exact-once 和 retained result/failure；
6. 记录 future/external/private operation counts，要求未授权能力为零；
7. 失败不能原地修复重跑，必须保留证据并提出新版本研究问题。

论文中更稳妥的表述是“组合式贡献”。单独看 factorial、negative control、canonical JSON 或
cluster bootstrap 都未必新颖；潜在创新来自它们围绕“群聊机器人在固定参与边界下的安全自然
表达”形成一套相互约束的方法。

## 十、相对常见实现的概念差异

### 10.1 相对单纯重写 prompt

Prompt A/B 往往同时改变发言倾向、内容选择、事实、长度、风格和安全边界，难以归因。当前方法
先冻结 Reply Brief，再只改变语言实现因素。

### 10.2 相对直接喂入大量群历史进行模仿

直接模仿可能提高表面熟悉感，也可能复制个人口癖、泄露隐私、放大攻击性表达或形成长期人物
画像。当前方法只允许低识别度群级标记，并把具体 echo 作为失败。

### 10.3 相对端到端偏好分

单一偏好分会混合自然、正确、对象、证据和身份边界。当前方法先报告可解释的 mechanics，并让
hard failure 独立阻断结论。未来真人研究也应分别测量自然度、简洁度、语气、舒适度、模仿感、
事实正确性和对象适配。

### 10.4 相对把消息当作独立样本

同一群和 session 内的样本高度相关。当前方法保留 group/session 聚类结构，不用消息数量夸大
有效样本量。

### 10.5 相对普通 train/dev/test 划分

仅划分文件不足以阻止模板同构、future pre-probe 或事后调参。当前方法同时冻结内容 fingerprint、
difficulty schedule、访问能力、source commit 和 tracked attempt。

### 10.6 相对“模型自己评自己”

当前 evaluator 只验证冻结的机械构念，不声称替代人类。后续模型生成与真人评价必须作为新的
证据层独立设计，不能把 authored score 改名为 human preference。

## 十一、研究问题与可证伪假设

### 11.1 当前机械研究问题

- RQ16-1：固定参与、对象、动作和事实后，简洁化是否独立改善群聊语言 mechanics？
- RQ16-2：固定简洁因素后，有界群风格是否提供额外机械改善？
- RQ16-3：简洁和风格在不同 partition/difficulty schedule 上是否存在稳定 interaction？
- RQ16-4：评价体系能否稳定区分 bounded style 与 unsafe echo？
- RQ16-5：语言改善能否保持 decision、act、addressee、fact、search、persona、privacy 和 silence？
- RQ16-6：统一 canonical owner 能否使 selection/final 的预注册证据真正完成，而不再因 owner
  不一致失效？
- RQ16-7：三个 partition 是否具有实质难度差异，而不是 token 替换后的机械同构？

### 11.2 当前冻结假设的论文化表达

- H16-C：所有 v2 owner 对同一 conformance vector 产生逐字节相同的 canonical bytes，并对 hostile
  vectors 返回一致的 content-free failure；
- H16-F：L00～L11 保持全部 hard invariants，concise/style 主效应和 safe-vs-mimic 在 tracked
  evidence 中为正；
- H16-S：development、selection、final 不会仅因 token 替换而产生完全相同的 aggregate vectors；
- H16-A：selection 不能访问 final，final 只能在 durable receipt 后授权读取一次且无 bypass/retry。

### 11.3 后续模型与真人假设候选

获得独立授权后可另行预注册：

- 真实模型在固定 Reply Brief 下生成的 L11 相对 L00 提高盲评自然度；
- L10 的主要收益来自减少助手式前言、冗长和报告格式；
- L01 的收益存在群间异质性，不应假设所有群共享同一风格；
- LM 即使“像某个群成员”，也会降低舒适度、边界感或身份真实性；
- 有界群级适配优于个体级模仿；
- 机械 hard invariants 能预测一部分严重的人类拒绝，但不能替代人类自然度评价；
- 方法在多个生成 backbone 上方向一致，但效果量允许不同。

## 十二、证据成熟度阶梯

| 层级 | 所需证据 | 当前状态 | 可主张范围 |
|---|---|---|---|
| E0 协议 | 冻结研究问题、变量、门禁 | 已完成 | 可描述研究设计 |
| E1 Canonical | 唯一 owner 与 hostile conformance | 已完成 | 可主张字节合同一致性 |
| E2 Fixture | 全新分区、身份与 schedule 冻结 | 已完成 | 可主张 synthetic benchmark 结构 |
| E3 Development | evaluator 与 development probe | 已提交冻结 | 仅 authored mechanical compatibility |
| E4 Selection | 唯一 tracked selection | exact-once `source_index` failure retained；无 mechanics result | 仅可主张可信 execution provenance、receipt-first 和 no-retry；不可主张 selection mechanics |
| E5 Final | 唯一 untouched final | 未授权；Phase-16 永久停止 | 无 final mechanics 主张 |
| E6 Model | 模型生成 invented benchmark | 未开始 | 可主张生成系统机械能力 |
| E7 Human | 伦理批准的盲评 | 未开始 | 可讨论人类感知与偏好 |
| E8 Cross-group | 未见群、跨模型、shadow | 未开始 | 可讨论有限外部泛化 |
| E9 Online | 随机化线上实验 | 未开始 | 可讨论真实使用效果与副作用 |

这个阶梯应直接用于论文措辞管理：低层证据不能跨级支撑高层结论。

## 十三、可能的结果叙事

本节保留的是论文设计阶段的分支解释模板，不是多个已经发生的 Phase-16 结果。Phase-16 的实际
分支只有 13.7：selection 在 mechanics 前发生 retained execution failure，13.1～13.6 均未被
selection/final evidence 观察。

### 13.1 Selection/final 全部通过

可以写为：预注册 authored mechanics 在 development、selection 和 untouched final 上方向一致，
且所有 hard invariants、silence parity、negative control、canonical replay 和访问门禁均通过。

仍不能直接写为真人更喜欢或生产效果更好。

### 13.2 Concise 通过、style 不通过

说明主要改善可能来自去除助手腔和控制长度，而不是群风格适配。此结果仍有价值，因为它反驳了
“增加群味标记必然更自然”的简单假设。

### 13.3 Style 通过、concise 不通过

说明 authored style contract 能被机械识别，但简洁操作的定义、难度或可迁移性不足。需要独立新
阶段重新设计，不能在已观察 partition 上调指标后重跑。

### 13.4 LM 未被稳定拒绝

说明评价器可能把复制成员表达误判为自然。这将直接阻断“安全风格适配”的结论，并要求扩大
semantic mimicry、身份线索和非逐字复刻的负对照。

### 13.5 Hard invariant 失败

即使 soft metrics 提高，也必须将该条件判为不合格。论文应把它解释为自然化与正确参与之间的
冲突，而不是用平均分隐藏。

### 13.6 Interaction 为零或负

简洁和风格不一定协同。零 interaction 表示两个因素在当前 mechanical construct 中近似加性；
负 interaction 可能表示过度压缩损害风格或风格标记破坏简洁。interaction 不要求为正。

### 13.7 Canonical 或 execution failure

必须与 mechanics gate failure 分开。前者说明研究证据未被合法执行，不能把未计算的 gate 写成
false，也不能把 execution failure 描述为语言方法失败。Phase-16E 的 `selection:source_index`
保留失败属于这一分支，且没有 selection/final mechanics 结论。

## 十四、有效性威胁

### 14.1 构念有效性

- `tone_fit` 是 authored clause retention，不是人类感知语气；
- `bounded_style_fit` 是 allowlist compliance，不是风格偏好；
- `answer_first` 不能覆盖所有篇章层面的直接性；
- literal fact preservation 不等于外部事实正确；
- LM 主要覆盖 lexical echo，不覆盖所有语义模仿和身份暗示。

### 14.2 内部有效性

- fixture author 与 evaluator 属于同一研究计划，存在共同设计偏差；
- authored candidates 可能过度符合预期指标；
- 固定规则减少混杂，但也可能排除真实生成中的错误耦合；
- development 结果不能替代 sealed selection/final。

### 14.3 外部有效性

- 全部文本和 token 为 invented；
- 尚无真实群、不同文化、不同语言或不同模型证据；
- 群风格的可接受范围可能高度依赖具体社区；
- QQ 群聊之外的平台节奏和规范可能不同。

### 14.4 统计结论有效性

- 当前只有 4 个 development groups；
- complete-group interval 退化，不能解释为高确定性总体效果；
- 500 bootstrap draws 适合冻结机械协议，不代表真人研究的最终精度；
- 多指标和多对比在真人阶段需要单独处理主要终点和多重比较。

### 14.5 生态有效性

- authored candidates 不包含真实模型解码变化；
- 没有网络延迟、搜索失败、上下文遗漏、群成员打断等运行时因素；
- 没有衡量回复频率、被忽略率、群成员反感或长期关系变化。

### 14.6 研究基础设施风险

- replay signature 是非密钥 digest，不是独立来源证明；
- canonical owner 解决字节一致性，但不能证明 authoring 无偏；
- exact-once execution 提高可信度，也意味着协议错误会留下不可逆负结果；
- source commit 和 artifact identity 必须与最终论文 artifact 同步核验。

## 十五、隐私、伦理与人格边界

当前阶段的隐私特点：

- 只使用 invented authored text 和 opaque tokens；
- 不读取 `.env`、日志、数据库、真实群聊、用户记忆或 style profile；
- 不调用模型、搜索、QQ、OneBot、OCR 或网络；
- aggregate result 不保存 candidate/context/reply、事实、prompt、URL 或逐 case trace；
- LM 使用虚构 echo，不复制真实成员；
- 未来 partition 在授权前保持 sealed。

真实研究前必须新增：

- 伦理审查或等价治理流程；
- 群成员知情同意和退出机制；
- 数据最小化、保留期限和删除机制；
- 对未成年人、敏感话题和弱势群体的额外保护；
- 不将个体风格画像用于身份推断、操纵或冒充；
- 真人标注者对模仿感、不适感和身份透明度的独立评价；
- shadow/online 阶段的人工停止与回滚机制。

“像真实群聊好友”在本研究中不意味着隐藏机器人身份。更准确的目标是：在身份透明、事实可靠、
不复制成员的前提下，减少不必要的助手腔并更符合即时群聊的表达节奏。

## 十六、后续研究路线

### 16.1 Phase-16 authored evidence chain 的负结果收口

1. 独立提交 Phase-16D evaluator、tests 和 research record；
2. 回填 source/test/record blob anchors；
3. 新建 standalone tracked-selection protocol；
4. 冻结 selection wrapper 和 constants-only source；
5. 执行唯一 tracked selection 并保留 pass/fail；
6. selection 通过后才新建 final protocol；
7. 执行唯一 untouched final 并保留 result/failure；
8. 完成 Phase-16 completion audit。

该路线已在第 5 步形成 retained execution failure：receipt 后 Git v2 `TREE` extension 被冻结 parser
拒绝，selection 未访问、gates 未执行。按照预注册 no-retry 和“selection pass 才允许 final”门禁，
Phase-16 在此完成负结果生命周期；第 6～7 步不再属于 Phase-16 可授权动作。

### 16.2 模型生成 invented benchmark

Phase-16 没有满足 authored selection/final pass 前提，因此不能从本 evidence chain 直接进入模型
benchmark。当前下一项可授权研究问题只能是新的 language-mechanics version/evidence chain，先在
authorization 前预注册并用 invented indexes 验证 Git index extension compatibility；它不是
Phase-16 retry。只有新的 authored selection/final evidence 合法通过后，才可让真实模型在完全虚构、
无私有数据的 Reply Brief 上生成
候选。至少比较：

- prompt-only baseline；
- concise-only；
- bounded-style-only；
- combined；
- uncontrolled imitation；
- 不同 backbone 和 decoding settings。

这一阶段应保留生成失败、空回复、事实偏移、对象偏移和超长等真实模型行为，不能只挑选合格
输出。

### 16.3 真人盲评

真人阶段应分别评价：

- 自然度；
- 简洁度；
- 社会动作是否合适；
- 回复对象是否清楚；
- 语气是否舒服；
- 是否像在模仿某个人；
- 身份边界是否清楚；
- 事实与不确定表达是否可信；
- 是否宁愿机器人保持沉默。

应预注册主要终点、最小有意义差异、群级随机效应、标注者随机效应、typed missing、多重比较和
停止规则。

### 16.4 Cross-group、shadow 与 online

只有在前述证据通过后，才逐步进行：

- 未见群风格留出；
- 跨模型复现；
- 不发送消息的 shadow evaluation；
- 小范围、可撤回的在线试验；
- 长期发言频率、接受度、纠错率和退出率监测。

## 十七、后期论文可使用的贡献表述草案

### 保守版

> 我们提出一种固定参与决策的群聊语言实现评估框架，在保持发言权、社会动作、回复对象、事实、
> 搜索证据、人格和隐私边界不变的条件下，分别估计简洁化和有界群风格的机械作用，并用过度
> 模仿负对照检验自然度评价是否误奖成员复制。

### 方法版

> 我们将群聊 Agent 的“是否说、对谁说、说什么”和“怎样说”分层建模，并对下游语言实现采用
> 2×2 因子设计、定向模仿负对照、不可补偿硬不变量以及群/session 聚类统计，使语言自然化的
> 收益能够在不改变上游社会决策的条件下被归因。

### 可信研究版

> 我们进一步构建统一 canonical owner、内容实质隔离的 development/selection/final partitions、
> future-partition capability boundary 和 exact-once tracked evaluation，使实验结果绑定到确定的
> bytes、hashes、Git blobs、source commits 和 retained outcomes，并保留执行失败与机械失败的区别。

### 组合创新版

> 本工作的核心贡献不是单一提示词，而是一套面向群聊 Agent 的“正确参与—安全表达—可复核
> 证据”方法链：上游控制发言权和社会动作，中游以简洁与有界风格实现自然表达，下游用模仿负
> 对照、硬不变量和封存评估验证其边界。

### 写作时禁止升级的表述

在真人和在线证据完成前，不得写：

- “证明机器人更像真人朋友”；
- “显著提升用户满意度”；
- “可自动学习任意群风格且无风险”；
- “完全消除模仿和隐私问题”；
- “在真实群聊中优于所有基线”；
- “selection/final 已通过”（当前 retained evidence 明确是 selection pre-mechanics execution
  failure，且 final 未授权）；
- “complete-group 区间证明跨群泛化”；
- “canonical compatibility 证明了语言质量”。

## 十八、论文标题候选

方法与 NLP/Agent 方向：

- *Say the Right Thing, Then Say It Naturally: Fixed-Decision Language Mechanics for Group-Chat Agents*
- *Bounded Style without Member Mimicry: Factorial Language Realization for Group-Chat Agents*
- *From Participation Rights to Natural Replies: A Layered Evaluation Framework for Group-Chat Agents*
- *Canonical and Calibrated: Reproducible Language-Mechanics Evaluation for Group-Chat Agents*

HCI/CSCW 方向：

- *Like a Group Member, Not an Impostor: Designing Bounded Adaptation for Conversational Agents*
- *When Should a Bot Sound Casual? Separating Participation, Content, and Style in Group Chats*
- *Natural without Imitation: Boundary-Aware Language Adaptation in Multi-Party Chat*

中文工作标题：

- 《先决定该不该说，再决定怎么说：群聊 Agent 的固定决策语言实现研究》
- 《像群友但不模仿群友：有界群风格的因子评估与证据门禁》
- 《从发言权到自然表达：可追溯群聊机器人的分层研究框架》

## 十九、摘要骨架候选

> 多人群聊机器人不仅需要生成正确内容，还必须判断何时发言、回复谁以及如何在不复制成员的
> 情况下融入即时交流。现有 prompt-level 优化常同时改变参与时机、事实选择、长度和风格，使
> 自然度收益难以归因。我们提出一种固定参与决策的语言机制研究框架：先冻结 speak/silence、
> social act、addressee、fact 和 search-evidence contract，再以 2×2 因子设计分离简洁化与有界
> 群风格，并加入过度模仿负对照和不可补偿硬不变量。为降低留出泄漏和结果导向重跑，我们使用
> 统一 canonical owner、实质不同的三分区 benchmark、群/session 聚类重采样和 exact-once tracked
> evaluation。当前 development 结果仅在 authored synthetic mechanics 层表明两个主因子按预期
> 工作，L11 保持全部硬边界并优于过度 echo；唯一 selection attempt 在读取 selection 前因冻结的
> Git-index extension 兼容边界失败并被 exact-once 保留，因而没有 selection/final mechanics 证据，
> 模型生成和真人证据也仍未开始。

## 二十、建议论文图表

### Figure 1：分层系统拓扑

Participation → Social Action → Evidence Contract → Language Factorial Layer → Safety Gates → Evidence
Chain。

### Figure 2：五条件因子设计

展示 L00/L10/L01/L11 的 2×2 结构，以及 LM 作为不进入主效应的定向负对照。

### Figure 3：证据成熟度阶梯

Protocol → Canonical → Fixture → Development → Selection → Final → Model → Human → Online。

### Figure 4：三分区隔离与访问边界

展示 development ordinary loader、tracked selection owner、实际停在 index compatibility 的
exact-once failure，以及原设计中存在但从未获 Phase-16 授权或实现的 receipt-first final boundary；
同时标出禁止的 future pre-probe。

### Figure 5：软指标与硬不变量

展示 soft score 可累积，但任一 hard failure 使 overall 归零。

### Table 1：上游固定变量与下游可变因素

### Table 2：五条件及对应对比

### Table 3：partition-specific difficulty schedules

### Table 4：development aggregate mechanics 与 clustered intervals

### Table 5：创新主张—证据成熟度—禁止表述矩阵

### Table 6：有效性威胁与后续验证方式

## 二十一、可能的审稿质疑与准备方向

### “这些候选是作者写的，结果当然符合评分器。”

承认 authored/evaluator co-design bias。回答重点应是：当前阶段只验证协议和机械敏感性；通过
authoring/evaluator 时间隔离、sealed partitions、negative controls 和 retained outcomes 降低直接
调参空间；真正模型能力与人类偏好将在更高证据层独立验证。

### “为什么 canonical JSON 也算研究贡献？”

不应把 canonical JSON 单独包装成语言创新。它的价值在于可信实验方法：Phase-15 已证明 owner
不一致会使唯一 untouched final 失效，因此 Phase-16 将 evidence identity 和 access discipline
作为防止不可复现、预读和事后重跑的基础设施贡献。

### “为什么不直接做真人 A/B？”

因为当前需要先隔离发言权、事实和模仿风险，并建立不会泄露真实群内容的机械协议。真人实验是
必要的后续证据，而不是被 synthetic evaluator 替代。

### “有界风格只是规则匹配，不是真实风格学习。”

是。当前研究对象是安全、可审计的语言实现 mechanics，而不是无限制在线风格学习。论文应把
在线自学习作为后续独立问题，并明确需要同意、撤销、漂移和滥用控制。

### “只有四个 development groups，统计区间有什么意义？”

当前区间用于验证冻结的聚类统计实现和 authored structure，不用于推断真实总体。退化区间被
明确保留，后续真人研究需要更多独立群和基于 pilot 的 power analysis。

### “LM 只检测逐字 echo，会不会太简单？”

会。LM 是定向 negative control，不代表覆盖所有模仿。后续应新增同义改写、句法模仿、身份线索、
群内梗滥用和跨轮累积模仿等更强负对照。

## 二十二、论文材料与复现索引

核心协议与记录：

- `docs/calibrated-group-chat-participation-research-protocol.md`；
- `docs/paper-innovation-social-role-participation.md`；
- `.trellis/tasks/archive/2026-07/07-20-language-realization-factorial-study/research/phase-15-paper-innovation-language-realization-dossier.md`；
- `.trellis/tasks/07-20-language-mechanics-v2/prd.md`；
- `.trellis/tasks/07-20-language-mechanics-v2/research/phase-16a-canonical-contract-and-study-protocol.md`；
- `.trellis/tasks/07-20-language-mechanics-v2/research/phase-16b-canonical-owner-and-conformance-implementation.md`；
- `.trellis/tasks/07-20-language-mechanics-v2/research/phase-16c-v2-benchmark-freeze.md`；
- `.trellis/tasks/07-20-language-mechanics-v2/research/phase-16d-development-evaluator-and-probe.md`；
- `.trellis/tasks/07-20-language-mechanics-v2/research/phase-16e-tracked-selection-protocol.md`；
- `.trellis/tasks/07-20-language-mechanics-v2/research/phase-16e-tracked-selection-wrapper-implementation.md`；
- `.trellis/tasks/07-20-language-mechanics-v2/research/phase-16e-tracked-selection-source-freeze.md`；
- `.trellis/tasks/07-20-language-mechanics-v2/research/phase-16e-tracked-selection-execution-failure.md`；
- `.trellis/tasks/07-20-language-mechanics-v2/research/phase-16f-language-mechanics-v2-completion-audit.md`。

核心实现：

- `qq_hermes_bridge/language_mechanics_v2_canonical.py`；
- `qq_hermes_bridge/language_mechanics_v2_conformance.py`；
- `qq_hermes_bridge/language_mechanics_v2_fixture.py`；
- `qq_hermes_bridge/language_mechanics_v2_study.py`；
- `qq_hermes_bridge/language_mechanics_v2_selection.py`；
- `tests/test_language_mechanics_v2_canonical.py`；
- `tests/test_language_mechanics_v2_fixture.py`；
- `tests/test_language_mechanics_v2_study.py`；
- `tests/test_language_mechanics_v2_selection.py`；
- `tests/test_language_mechanics_v2_selection_failure_result.py`。

Phase-16E retained aggregate evidence identities：

- unique source-freeze/execution commit：`5a6f7e31f2c9257db8546f62dd0a2801a5a89516`；
- failure-evidence commit：`91bb638c8c87fd3253a1bed22eb9e6781e7a87b0`；
- failure-record documentation anchor：`914c3fc3d7ac67504af54641a443f2b2765e2d1b`；
- receipt Git blob：`fb21971073e0610075fa7b13c596aa964033b94d`；
- failure Git blob：`d99e4dd29994d23b0c3f7def020a00aaff0d8089`；
- read-only regression Git blob：`6baaf47f262f7eca10815f4ddf73aa60f4ad1adb`。

冻结 artifact Git blobs：

- development：`d2733f2d4e4a208e8a27f2bd1c5746af1d3acacb`；
- selection：`3132830f9019cfc1b2b6eae6c3d8034bda77bd97`；
- final：`e13a5d1d9811d79be5430b4a6d53334fa2a41696`；
- manifest：`8eb73058b17d5a9efc6195ba70e788709ddedd68`。

本文不复制任何 sealed partition 内容。后续论文 artifact 应从相应权威提交核验，不应依赖本文
手工抄录的身份字段作为唯一来源。

## 二十三、本文维护规则

1. 只追加已经完成且可由独立 artifact 核验的 aggregate 证据；
2. Phase-16D 已由提交 `f80cfc4f3e0535311bf837c20158301dc5c6f72e` 冻结；后续若新增
   documentation anchor，继续补充其准确 commit 和 record blob；
3. selection/final 执行前不得提前写“通过”或预测性结果；
4. execution failure、gate failure 和 negative result 必须保留原始类别；
5. 不根据已观察结果修改旧假设，应以新 phase、新 protocol 和新 version 记录；
6. 不写入真实聊天、成员标识、URL、prompt、搜索证据或 private runtime data；
7. 每个新模型、真人或在线阶段必须拥有独立研究文档和授权边界；
8. 完成系统文献检索后，新增 related-work matrix，并据此收缩或调整 novelty claim；
9. 论文提交前逐项核验 commits、hashes、blobs、sample counts、intervals 和证据成熟度；
10. 若后续结果否定当前假设，保留本档案的历史表述并追加修订说明，不重写过去状态。

## 二十四、当前创新判断

当前最有潜力的创新并不是“让机器人更口语化”本身，而是以下组合：

1. 把群聊语言自然度放在参与权、对象、社会动作和证据契约之后；
2. 用 2×2 因子设计分别估计简洁与有界风格，而不是比较两个复合 prompt；
3. 用过度模仿负对照证明自然感不能依赖复制成员；
4. 用不可补偿 hard invariants 保证自然化不掩盖事实、搜索、人格和隐私错误；
5. 用群/session 聚类、实质不同的封存分区和 symmetry diagnostics 降低伪泛化；
6. 用统一 canonical owner、artifact identity、exact-once execution 和负结果保留建立可信证据链。

如果后续 authored selection/final、模型生成 benchmark 和真人盲评能够依次通过，这一组合可以形成
一条清晰的论文主线：

> 群聊 Agent 不应通过无约束模仿来获得“像朋友”的感觉；更可靠的路线是先获得发言资格并固定
> 社会与事实责任，再以可归因、可拒绝、可复核的方式优化语言实现。

在当前证据层级，最准确的定位是：**一套已经完成 protocol、canonical、benchmark 和 development
mechanics 验证，并以可信 exact-once `source_index` failure 结束 Phase-16 生命周期的候选研究创新
框架；它没有 selection mechanics result，final 未授权，substantive authored-final hypothesis
未达成。**

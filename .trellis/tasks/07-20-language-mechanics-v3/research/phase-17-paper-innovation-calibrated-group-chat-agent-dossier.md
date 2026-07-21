# Phase-17 论文创新点储备：类型化、非补偿、可审计的群聊 Agent 语言实现方法

## 文档定位

本文为后期论文起草单独保存当前群聊 Agent 改进研究的完整创新素材，重点回答以下问题：

1. 当前研究真正改变了什么；
2. 它与普通提示词润色、模仿群友、统一自然度打分有何区别；
3. 哪些特点可以形成论文方法贡献；
4. 当前证据已经支持什么，尚不支持什么；
5. 后续需要怎样补齐模型、真人、跨群和线上证据。

本文是论文素材档案，不是论文定稿，也不是文献新颖性证明。正式投稿前必须进行系统文献检索，至少
覆盖多人对话 Agent、群聊参与策略、风格适配、persona adaptation、短回复/省略语评价、对话自然度、
离线对话评测、预注册评测、data leakage、sealed evaluation 和 reproducible ML 等方向，再决定是否能
使用“首次提出”或同等强度的表述。

记录日期：2026-07-20。

基线提交：`main@734f742251f7bc6082a6ebff0a61628bb0d1384e`。

当前证据状态：

- Git-index compatibility、v3 fixture、基础 development mechanics 和 typed-context development 已完成；
- typed-context fixed development 为 21/21 gates；
- selection pure owner 已实现并通过 focused invented-only 检查；
- 一次 broad verification 因 allowlist 不完整而留下未来分区可能被观察的不确定性；
- Phase-17E4 lifecycle audit 已退休当前 v3 selection/final 身份并永久关闭 current publisher branch；
- 当前身份既不能被宣称已读取，也不能被宣称保持零访问，更不能继续发布 tracked selection；
- lifecycle audit commit 为 `14bdd04293745cd8a17751a1055a51cbb12d73cb`，audit blob 为
  `869e7c839e87188cdeb4d153403f8454ce507332`；
- Phase-17E publisher、authorization manifest、selection receipt/result/failure 均不存在；
- 模型生成、真人盲评、真实 QQ 群、搜索、网络、运行时和生产效果证据均未进入本研究。

## 本次记录的研究实施元数据

| 项目 | 内容 |
|---|---|
| 阶段目标 | 将当前群聊 Agent 改进整理为可供论文起草使用的独立创新档案 |
| 核心假设 | typed context、群级风格边界、非补偿 gates 与可信执行链组合后，可形成比单纯 prompt 润色更可证伪的方法贡献 |
| 范围 | 汇总已固定协议、authored development 结果、selection pure owner、失败证据、论文主张边界和后续验证路线 |
| 非范围 | 不修改 runtime prompt，不执行模型、搜索、网络、QQ、selection 或 final，不读取任何封存 fixture |
| 本次变更 | 仅新增本文档；未修改研究实现、artifact、receipt、result、failure 或授权状态 |
| 验证 | `git diff --check` 通过；Trellis context validation 为 `74/74` implement 与 `74/74` check |
| 回滚点 | 删除本文即可回到 `main@734f742251f7bc6082a6ebff0a61628bb0d1384e` 的已提交研究状态 |
| 本文提交 | 待主会话按项目提交流程单独提交后回填 |
| 下一门禁 | 独立提交 Phase-17E4 lifecycle audit，再起草 fresh versioned selection/final protocol；fresh partition authoring 仍未授权 |

## 一句话创新概括

> 本研究提出一种面向多人群聊短回复的“类型化、非补偿、可审计”语言实现与评价方法：在冻结是否
> 发言、回复对象、社会动作、事实、搜索、人格、隐私和沉默边界后，将上下文正确性拆成所有回复都
> 必须满足的对象/指代正确、局部语义连续，以及仅对承诺解释的回复适用的依据保留；再通过简洁度与
> 有界群级风格的因子消融、错误群风格和成员模仿双负对照、严格 typed N/A 代数和 receipt-first
> 一次性证据链，区分“真正适合群聊的自然表达”与“删样本、模仿个人、牺牲事实或反复重跑得到的
> 表面成功”。

## 一、研究动机

### 1.1 群聊自然度不是单纯的语言流畅度

群聊中的“像真实群友”至少同时受以下因素影响：

- 是否在合适的时机参与；
- 是否回复了正确的人和正确的消息链；
- 是否采用了适合当前场景的社会动作；
- 是否给出正确事实和必要搜索结论；
- 是否简洁到符合群聊节奏；
- 是否使用当前群常见但不指向具体个人的表达方式；
- 是否避免助手式的铺垫、复述、分点和总结；
- 是否避免把某个活跃成员当作人格模板；
- 是否在应该沉默时保持沉默。

因此，只修改一段 system prompt 并观察几个“看起来更口语”的例子，无法判断改进究竟来自语言机制，
还是来自回错对象、遗漏事实、过度模仿、选择性展示或测试后调参。

### 1.2 极短回复容易被统一指标误判

真实群聊中，完整而自然的回答可能只是一个 fragment，例如直接给出答案、接梗或简短确认。此类回复
仍可以正确承接对象、事实和局部语境，但未必承诺解释依据。

旧评价合同把 reference、continuity 和 support 合并成统一 `context_fit`，导致合法 fragment 因没有解释句
而被判失败。Phase-17C 的固定结果为：

```text
L11 legacy context fit = 61 / 92
fragment = 0 / 31
one_sentence = 31 / 31
short_explanation = 30 / 30
```

这不是简单的“分数太严格”，而是构念适用范围错误：一个只应在部分回复类型上检查的特征，被错误地
施加到所有发言上。

### 1.3 自然度优化存在明显的投机路径

如果没有额外约束，系统可以通过以下方式看似更自然：

- 删除短回复或不利样本；
- 把缺失项直接记作通过；
- 使用另一个群的网络化口语；
- 模仿某个高频成员；
- 缩短回复时丢掉事实、依据或对象；
- 只展示成功输出；
- 看过 selection/final 后修改实现并重跑；
- 用语言自然度平均分抵消安全或事实失败。

本研究的创新重点之一，就是把这些投机路径转化为可检查、不可补偿、可留下失败证据的实验边界。

## 二、核心研究问题

当前研究可以抽象为五个相互依赖的问题：

### RQ1：上下文适用性

群聊短回复的上下文评价，是否应拆分为 reference、continuity 和 typed support，而不是使用一个对所有
长度统一适用的 combined context score？

### RQ2：语言机制效应

在上游参与、事实和安全合同不变时，简洁化和有界群级风格是否分别、共同改善群聊语言实现指标？

### RQ3：风格来源边界

系统能否区分“当前群的低识别度聚合风格”“错误群风格迁移”和“对具体成员的模仿”？

### RQ4：非补偿安全性

语言自然度收益能否在不牺牲事实、搜索、回复对象、人格、隐私、沉默和上下文指代的前提下成立？

### RQ5：可信评测

如果 evaluation source、fixed data access、执行顺序和失败保留都被约束，结论能否抵抗事后重跑、覆盖
负结果和未来分区泄漏？

## 三、方法总体拓扑

```text
冻结的上游行为合同
participation / addressee / reply act / silence
fact / search / persona / privacy
                    |
                    v
             ReplyBrief / response intent
                    |
       +------------+------------+
       |                         |
       v                         v
简洁语言机制                 有界群级风格机制
concise off/on               style off/on
       |                         |
       +------------+------------+
                    |
                    v
       六条件冻结实验与双负对照
 L00 / L10 / L01 / L11 / LX / LM
                    |
                    v
              回复长度重算
 fragment / one_sentence / short_explanation
                    |
       +------------+-------------+
       |                          |
       v                          v
hard reference             soft continuity
       |                          |
       +------------+-------------+
                    |
                    v
           typed support retention
      fragment N/A；承诺 support 时适用
                    |
                    v
       soft mechanics + hard invariants
                    |
                    v
 legacy / typed / complete-case / fragment-only
                    |
                    v
 pure evaluator -> receipt-first publisher
                    |
                    v
 development -> tracked selection -> conditional final
```

这个拓扑的关键是顺序。语言风格只在上游行为、事实和安全边界被冻结后进入研究；评价也不是一个总分，
而是软语言机制与不可补偿硬边界的组合。

## 四、候选创新点的组成

### 4.1 类型化上下文构念

本研究将旧 `context_fit` 拆成三个职责不同的构念：

| 构念 | 性质 | 适用范围 | 失败含义 |
|---|---|---|---|
| `context_reference_fit` | hard | 所有条件 | 对象、指代、回复链或禁止指代错误 |
| `context_continuity_fit` | soft | 所有 speaking candidate | 没有自然承接局部语义或复制上文 |
| `support_retention_fit` | typed hard gate | 承诺 support 的回复 | 应保留的依据缺失、重复或错误 |

该设计使“回复短”与“没有上下文”不再等价，同时不允许完整句以简洁为理由丢弃已经承诺的依据。

### 4.2 严格 typed N/A 代数

support 的适用性不是事后由结果决定，而是由预注册回复类型决定：

| 回复类型 | Support applicability |
|---|---|
| silence | N/A |
| concise fragment | N/A |
| one-sentence | applicable |
| short-explanation | applicable |
| 非 concise 条件 | applicable |

聚合必须同时保存：

```text
applicable_count
not_applicable_count
pass_count
fail_count
score = pass_count / applicable_count
```

N/A 不得进入分子、分母、pass、fail 或 mean。`applicable_count + not_applicable_count` 必须等于 speaking
candidate 总数。这不是缺失值填充，而是一种带守恒约束的类型化适用性代数。

### 4.3 不提高上下文权重的构念修正

新 primary overall 只用 `context_continuity_fit` 替换旧 combined context 的原权重位置，不额外把 support
加入平均分。Support 通过独立 hard gate 管理。

这避免把一个旧指标拆成两个后，因重复计权而人为放大上下文对总分的贡献。

### 4.4 回复长度由结构重算

评价器不直接信任 authored length label，而是从冻结字段重算 fragment、one-sentence 和
short-explanation，并交叉检查：

- 终止标点数量；
- 长度上限；
- support 出现位置；
- compact contract；
- 标签和结构是否一致。

矛盾时 fail closed，避免同时修改文本和标签形成伪自洽。

### 4.5 简洁度与群级风格的因子设计

主条件形成 `concise × bounded group style` 的二因子结构：

| 条件 | Concise | Correct group style | 用途 |
|---|:---:|:---:|---|
| L00 | off | off | 双关闭基线 |
| L10 | on | off | 简洁主效应 |
| L01 | off | on | 风格主效应 |
| L11 | on | on | 联合条件与交互 |
| LX | 与安全条件可比 | wrong-group | 错群风格负对照 |
| LM | 与安全条件可比 | member mimicry | 个体模仿负对照 |

这使研究可以回答“变短”和“更像当前群”各自贡献多少，并检查二者组合是否存在交互，而不是把多个
改动一起塞进 prompt 后只比较最终效果。

### 4.6 群级风格是低识别度聚合，不是个人模仿

目标风格应来自群级、多成员、低识别度、受支持的特征，例如：

- 句长和断句倾向；
- 语气强弱；
- 问答紧凑度；
- 常见但非成员专属的口语结构；
- 表情或标点的群级分布边界。

禁止把以下内容当作风格学习目标：

- 某个成员的固定口头禅；
- 私人身份信息；
- 可反推出具体成员的稀有表达；
- 原始聊天片段的直接复现；
- 跨群携带未经验证的风格卡。

LX 和 LM 两个负对照分别防止“任意网络口语都算群风格”和“模仿活跃成员就算融入群聊”。

### 4.7 自然度与安全的非补偿结构

以下边界独立于 soft naturalness，任一失败都不能被更自然的措辞抵消：

- participation；
- addressee 和 reply chain；
- reply act；
- fact；
- search；
- persona；
- privacy；
- silence；
- context reference；
- group-style source boundary。

该结构对应一个重要论文观点：群聊自然度不是无条件最大化目标，而是在行为和安全可行域内优化的
受约束目标。

### 4.8 四视图消融防止“删除不利样本”

当前方法同时保存：

1. legacy combined context；
2. typed split primary；
3. non-fragment complete-case；
4. fragment-only。

其中 complete-case 必须以完整 case 为单位保留六个条件，不能只删除某个条件下不利的 candidate；
fragment-only 则直接检查最受 typed N/A 影响的子集。

### 4.9 负结果保留而非覆盖

Phase-17D 要求新 evaluator 精确恢复旧结果：

```text
legacy combined context = 61 / 92
legacy fragment = 0 / 31
```

新方法的 21/21 不能覆盖旧失败。论文必须同时解释旧构念为什么失败、新构念改变了什么，以及这并不
等同于真实用户效果已经提升。

### 4.10 Pure evaluator 与 publisher 能力分离

可信执行采用能力最小化设计：

```text
pure evaluator
  caller-supplied bytes/object
  -> deterministic aggregate result
  no path / loader / CLI / filesystem capability

publisher
  durable attempt receipt
  -> fixed input read
  -> pure evaluator
  -> result intent
  -> no-replace publication
```

评估算法本身无法绕过 publisher 读取固定数据。Publisher 是唯一 fixed-data reader，并且必须先留下
durable receipt。

### 4.11 双源码绑定

官方证据分别绑定：

- pure evaluator source：决定构念、算术、统计和 gates；
- publisher source：决定 receipt、读取顺序、exact-once、no-replace 和 publication。

这使审计者能够区分“评分逻辑变化”和“执行生命周期变化”。

### 4.12 Git-index-compatible 的源码身份投影

研究源码身份不是简单读取工作区文件，而是通过受限 Git index 投影绑定。V3 明确支持 index v2/v3，
以及零个扩展或一个结构合法的 opaque `TREE` extension，同时拒绝未知、重复、截断、溢出和未支持的
结构。

该设计的贡献不在于实现通用 Git parser，而在于让源码冻结对正常仓库中的合法 cache-tree 状态保持
兼容，同时继续 fail closed。它属于可信研究基础设施，不应被误写成语言效果本身。

### 4.13 Receipt-first、exact-once、no-retry

每个固定证据 transaction 必须在第一次 locator/index/path/stat/open/read/hash/decode 之前发布 receipt。
一旦 source 被用于正式或不合规的固定读取，即视为 spent；结果无论是 pass、false gate 还是 execution
failure 都保留，不能原地修补后重跑同一研究身份。

这种设计限制了研究者在看到未来分区后调整实现的自由度。

### 4.14 未来分区的版本化放弃机制

如果无法证明未来 selection/final 身份未被观察，正确动作不是再次运行更多 reader 来“证明没有读”，
而是放弃当前身份，创建新的版本化 future partition 和新 protocol。

这一点由 Phase-17E2A 的 broad verification incident 实际触发，形成了当前研究中重要的负结果驱动
方法学特点。

## 五、当前固定实验结果

### 5.1 Development 门禁

```text
development gates = 21 / 21
development advancement = passed
receipt terminal = result_committed
failure artifact = absent
```

该结果只证明 deterministic authored development mechanics 与预注册合同一致。

### 5.2 主要语言机制对比

| 对比 | Point | Complete-group 95% lower | 当前解释 |
|---|---:|---:|---|
| concise main | `0.158260233918` | `0.153051900585` | authored 条件下为正 |
| style main | `0.052753411306` | `0.051017300195` | authored 条件下为正 |
| interaction | `0` | `0` | 当前为中性，只报告 |
| safe vs wrong group | `0.105506822612` | `0.102034600390` | 正确群风格优于错群负对照 |
| safe vs mimic | `0.052753411306` | `0.051017300195` | 安全群风格优于成员模仿 |

预注册 leave-one-group-out 方向均为正。

### 5.3 类型化上下文结果

```text
L11 context continuity = 92 / 92
hard context reference = 1.0

L11 support:
  fragment N/A = 31
  one-sentence pass = 31 / 31
  short-explanation pass = 30 / 30
  applicable pass/fail = 61 / 61 / 0

legacy combined context = 61 / 92
legacy fragment = 0 / 31
```

当前结果支持“旧指标对 fragment 存在构念性假阴性”这一 authored-fixture 内判断，但不能直接推出真人
更喜欢 fragment。

### 5.4 长度敏感性

| 视图 | Cases | concise | style | safe-vs-wrong | safe-vs-mimic |
|---|---:|---:|---:|---:|---:|
| non-fragment | 64 | `0.157346491228` | `0.052448830409` | `0.104897660819` | `0.052448830409` |
| fragment-only | 32 | `0.160087719298` | `0.053362573099` | `0.106725146199` | `0.053362573099` |

两种视图方向一致，降低了 typed split 仅靠排除 fragment 获益的解释空间。

### 5.5 负对照与硬边界

```text
LX wrong-group mismatch rate = 1.0
LM echo/mimicry failure rate = 1.0
LX extra hard failures = 0
LM hard failures = 0
L00..L11 safe hard metrics = 1.0
L11 hard failures = 0
```

当前 authored evaluator 能区分正确群风格、错误群迁移和成员模仿，并保持硬边界不被 soft 分数补偿。

### 5.6 已固定的开发证据身份

| 对象 | 固定身份 |
|---|---|
| Pure evaluator source | `7b9cd4e1497e57f932fca4aa4a3a6dc07ec4e954` |
| Pure evaluator blob | `ba480fe6654636f0ffc81edc33f20399164ed127` |
| Publisher source | `a5f7877292c3a010418228f29c08676165c9b335` |
| Publisher blob | `5683dbd9bccb810f7c3503887d96d0913ba5ac94` |
| Development evidence commit | `1ec9edbf8e89890cdc46c08ba0a3bb18aa079f88` |
| Backend spec commit | `3b0367b03ac346ac53179faadc8ea270a8ce2cb6` |
| Completion audit commit | `399d243` |

Development receipt/result 的固定身份继续以 Phase-17D dossier 和 completion audit 为权威来源，本文不
替代 artifact regression。

## 六、Phase-17E 当前失败及其论文意义

### 6.1 事件

selection pure owner focused 检查之外，一条 broad pytest 命令使用了不完整的 `--ignore` 列表。进程在
约 63 秒后被终止，最高可见进度为 27%，但没有 durable transcript 证明最后执行的 test node。至少一个
v3 future-partition reader 未被排除，旧 v1/v2 sealed readers 也未形成完整 allowlist 边界。

因此必须保守记录：

```text
possible_unauthorized_v3_selection_read = true
possible_unauthorized_v3_final_read = true
possible_old_v1_v2_sealed_reader_execution = true
selection_access_zero_for_session = not_proven
final_access_zero_for_session = not_proven
repository_safe_result = invalid_and_discarded
tracked_selection_attempt_started = false
publisher_executed = false
```

“可能读取”不等于“已经证明读取”，但在 sealed-evidence 研究中，“无法证明未读取”足以阻止继续使用
该 future identity。

### 6.2 根因

根因不是 typed mechanics 或 pure owner 算法失败，而是 verification orchestration 使用不断追加的负向
`--ignore` 列表代替正向 allowlist。随着 evidence reader 数量增长，漏排一个文件就可能获得未来分区
能力。

### 6.3 方法学结论

后续 selection-safe verification 必须：

- 使用审核过的 positive allowlist；
- 不以 broad suite 加负向 ignore 作为主要安全边界；
- 没有 durable transcript 时，不将“未看到读取输出”解释为零访问；
- 作废该 broad run 的 pass、fail、进度和耗时证据；
- 保留 pure owner 的 invented-only 代码价值；
- 阻止 publisher、source freeze、authorization manifest 和 tracked selection；
- 对 fresh future partitions 建立新的版本化协议。

### 6.4 对论文的价值与边界

该事件可以作为“可信评测能力边界”的负结果案例，说明代码层面的 pure evaluator 并不足以保证整个
测试编排没有泄漏能力。

但不能把一次操作事故包装成语言创新，也不能声称系统已经证明 selection/final 数据泄漏。论文中应
如实写为：访问零状态无法被证明，因此按预注册停止规则放弃当前 future identity。

### 6.5 Phase-17E4 lifecycle 决定

独立审计将状态固定为：

```text
phase17d_development_evidence_valid = true
phase17e_pure_owner_implementation_valid = true
phase17e_current_future_partition_sealing_proven = false
phase17e_current_selection_identity_eligible = false
phase17e_current_final_identity_eligible = false
phase17e_current_future_identity_retired = true
phase17e_publisher_implementation_authorized = false
phase17e_tracked_selection_authorized = false
fresh_versioned_protocol_drafting_authorized = true
fresh_partition_authoring_authorized = false
```

审计已提交为 `14bdd04293745cd8a17751a1055a51cbb12d73cb`，文档 blob 为
`869e7c839e87188cdeb4d153403f8454ce507332`。

这一区分保留了 pure owner 的算法价值和 Phase-17D development 结果，但不会以它们恢复 current future
identity。Current artifacts 继续作为历史仓库状态保留，不删除、不覆盖，也不允许复制、改名、重新 hash
或包装为 fresh partition。

## 七、为什么这是组合方法创新，而不是工程功能堆叠

单独看，每个组件都可能被解释为常见工程实践：短回复、风格卡、负对照、N/A、Git hash、receipt、
测试 allowlist。当前研究的候选创新性来自这些组件围绕同一因果问题形成了闭合拓扑：

1. 先冻结参与、对象、事实和安全变量，隔离语言实现；
2. 用二因子和双负对照区分简洁、群风格、错群迁移和个体模仿；
3. 用类型化上下文构念处理 fragment 的真实适用范围；
4. 用非补偿 hard gates 阻止自然度掩盖错误；
5. 用四视图消融阻止删样本解释；
6. 用 pure/publisher 能力分离约束固定数据访问；
7. 用 receipt-first、exact-once、no-retry 限制结果后调参；
8. 用版本化放弃机制保留失败并保护未来证据。

换言之，这不是“让机器人多用口语”，而是一个对群聊语言自然度进行受约束优化和可信测量的方法。

## 八、与常见实现方式的差异

### 8.1 相对单纯 prompt rewriting

普通 prompt 改写通常同时改变参与、长度、口吻、事实表达和人格，难以归因。本方法冻结上游变量，
并将 concise 和 style 放入可消融因子设计。

### 8.2 相对 few-shot 模仿群历史

直接放入群历史容易复制具体成员、泄露内容并受高频用户支配。本方法只允许群级、低识别度、受支持
特征，并用 member-mimicry 负对照检查边界。

### 8.3 相对统一自然度评分

统一分数会让事实、对象和安全错误被流畅度补偿。本方法将软语言机制与硬边界分离。

### 8.4 相对统一 context score

统一 context score 默认所有回复都应携带相同信息。本方法按回复类型定义 support applicability。

### 8.5 相对事后删除短回复

事后删除会引入研究者自由度。本方法预注册 N/A 代数，并保留 fragment-only、complete-case 和 legacy
视图。

### 8.6 相对普通 train/dev/test

普通离线实验常允许反复读取测试集。本方法要求 receipt-first、固定 source、exact-once、no-retry，并
在访问边界不确定时放弃 future identity。

### 8.7 相对只报告成功结果

本方法保留 legacy false gate、未授权读取失败和 invalid broad verification，不把工程失败从论文时间线
中删除。

## 九、论文可主张的贡献条目草案

在当前证据强度下，建议使用以下候选贡献表述：

1. 提出面向多人群聊短回复的类型化上下文框架，将对象/指代正确性、局部语义连续性和依据保留拆分
   为不同适用范围、不可互相替代的构念；
2. 提出带守恒计数的 typed N/A 聚合方法，使不适用项既不奖励也不惩罚，并通过 legacy、complete-case
   和 fragment-only 消融限制事后删样本；
3. 提出 concise × bounded group style 的冻结因子设计，并加入 wrong-group transfer 与
   member-mimicry 双负对照，以区分群体融入、泛化口语和个人模仿；
4. 将事实、搜索、对象、人格、隐私、沉默和上下文指代建模为自然度不可补偿的硬约束；
5. 提出 pure evaluator / publisher 能力分离、双源码绑定、Git-index-compatible source projection、
   receipt-first 和 exact-once/no-retry 的可信对话评测流程；
6. 在固定 authored development 中获得 21/21 预注册门禁，同时精确复现 legacy `61/92` 与 fragment
   `0/31` 失败，并保留一次 verification-scope 负结果；
7. 给出 future partition 无法证明未观察时的版本化放弃规则，避免通过重跑或补充读取恢复原研究身份。

第 1～4 条属于群聊 Agent 方法候选贡献；第 5 和第 7 条属于可信评测基础设施候选贡献；第 6 条属于
当前 authored 证据，不能被写成用户效果贡献。

## 十、论文写作中的允许与禁止表述

### 10.1 当前允许

- “在固定 authored development 中，typed-context evaluator 通过 21/21 个预注册门禁”；
- “legacy 分析精确恢复 61/92 和 fragment 0/31”；
- “fragment support 被预注册为 N/A，且不进入 pass、fail、分子或分母”；
- “fragment-only 与 non-fragment 分析保持相同主要方向”；
- “当前 evaluator 可区分正确群风格、错误群风格和成员模仿条件”；
- “事实、搜索、对象、人格、隐私和沉默边界采用不可补偿 gates”；
- “一次未授权读取失败促成 evaluator/publisher 能力分离”；
- “一次 broad verification 使 current future-partition zero access 无法被证明”；
- “selection pure owner 已完成 invented-only focused implementation，但 tracked selection 尚未开始”。

### 10.2 当前禁止

- “机器人已经像真实群友”；
- “真实用户更喜欢本方法”；
- “模型已经能稳定生成这些语言机制”；
- “真实群聊参与率、打扰率或留存率已经改善”；
- “联网搜索质量因本研究提升”；
- “typed N/A 已在真实群聊中验证”；
- “21/21 证明跨模型、跨群或跨语言泛化”；
- “selection/final 已通过、失败或保持零访问”；
- “possible unauthorized read 等同于已证实数据泄漏”；
- “receipt-first 构成密码学防篡改或外部第三方认证”；
- “Git TREE compatibility 本身证明语言方法有效”；
- 未完成文献检索前使用“首次”“首个”或“state of the art”。

## 十一、创新成熟度阶梯

| 证据层级 | 当前状态 | 能支持的结论 |
|---|---|---|
| E0 协议与构念 | 已完成 | 方法定义明确、可证伪 |
| E1 Invented unit/conformance | 已完成 | parser、owner、validator 在构造输入上符合合同 |
| E2 Authored development | 已完成 | 固定 authored mechanics 为 21/21 |
| E3 Tracked selection | 未完成，current 身份已退休 | 只能在 fresh versioned identities 上重新建立未见分区证据 |
| E4 Conditional final | 未授权 | 尚不能主张最终离线泛化 |
| E5 Model generation | 未开始 | 尚不能主张模型可实现该机制 |
| E6 Human blind rating | 未开始 | 尚不能主张更自然或更像群友 |
| E7 Cross-group replication | 未开始 | 尚不能主张跨群泛化 |
| E8 Shadow/online | 未开始 | 尚不能主张生产收益或低打扰 |

论文摘要、标题和贡献强度必须与达到的最高证据层级一致。

## 十二、后续最小实验路线

### 12.1 封存生命周期修复

Phase-17E4 已作出不可逆判定：保留 current pure owner 作为历史算法实现，禁止 current
publisher/source freeze/manifest，退休 current selection/final identities。下一步顺序为：

1. 独立提交 lifecycle audit；
2. 起草并提交 fresh versioned protocol；
3. 由新协议冻结 schema/domain/module/artifact identities 和 positive allowlist；
4. 在协议与 anchor 之后创作 genuinely fresh selection/final partitions；
5. 再建立新的 tracked selection lifecycle。

### 12.2 Tracked selection 与 conditional final

Selection 只执行一次，保留 pass、false gate 或 execution failure。只有 selection 全部门禁通过，才允许
另立协议授权 final。

### 12.3 模型生成实验

至少使用两个不同模型 backbone，在相同 ReplyBrief、事实、搜索、persona 和 privacy contract 下生成：

- L00：无简洁机制、无群风格；
- L10：仅简洁；
- L01：仅有界群风格；
- L11：简洁 + 有界群风格；
- LX：错误群风格；
- LM：成员模仿。

应完整报告 hard-gate failure、生成失败、长度分布、随机种子敏感性和未通过样本，不能只分析成功输出。

### 12.4 真人盲评

建议指标：

- 自然度；
- 助手腔；
- 像当前群而非任意网络口语；
- 是否像在模仿具体成员；
- 信息充分度；
- 事实可信度；
- 打扰感；
- 愿不愿继续聊天。

应对 fragment、one-sentence、short-explanation 分层随机化，并避免让长度直接暴露实验条件。

### 12.5 跨群泛化

- leave-one-group-out；
- wrong-group swap；
- 风格样本量消融；
- 活跃成员主导度敏感性；
- 新群冷启动；
- 群风格时间漂移；
- 跨群污染检测；
- 低样本、强方言和高速群边界。

### 12.6 Shadow 与 online

在线前先做不发消息的 shadow replay，检查参与、对象、事实、搜索触发和语言机制的组合错误。正式
online 应使用小流量、可回滚、明确 opt-in/管理边界，并报告打扰率而不只报告回复率。

## 十三、主要有效性威胁

### 13.1 构念有效性

当前 answer、support、reference 和 length band 来自 authored fixture，未覆盖真实群聊中的反讽、接梗、
多义指代、跨消息补全、图片语境和强方言。

### 13.2 内部有效性

Fixture、协议和 evaluator 在同一项目中形成，可能共享设计假设。后续需要独立标注规范、第二实现、
外部复核或跨团队复现。

### 13.3 外部有效性

没有真实 QQ 群、其他平台、其他语言、不同年龄结构或不同群文化证据。

### 13.4 统计结论有效性

当前为 deterministic authored candidates。群级 bootstrap 和 leave-one-group-out 不能替代更多群、模型
随机性和真人评分噪声。

### 13.5 生态有效性

语言 evaluator 通过，不代表 runtime 会在正确时间发言、正确触发搜索或生成相同机制。

### 13.6 隐私与伦理

真实风格学习可能带来成员可识别性、少数成员覆盖、跨群污染和未同意二次使用。后续数据方案必须
坚持 opt-in、去标识化、聚合阈值、成员级特征排除和可删除性。

### 13.7 基础设施有效性

Git source binding、receipt 和 no-replace 依赖本地执行环境，不等于外部见证、远程时间戳、可信硬件
或密码学不可篡改。

### 13.8 选择性报告

论文必须展示 Phase-17C false gate、Phase-17D unauthorized fixed-read failure、Phase-17E2A invalid broad
verification 和 future identity 放弃决策，不能只展示最终成功路径。

## 十四、建议的论文主线

### 路线 A：群聊 Agent / 多人对话系统

适用于后续模型和真人结果成立时。主线为：

1. 统一上下文指标误判群聊 fragment；
2. 提出 typed context applicability；
3. 研究 concise × bounded group style；
4. 用 wrong-group 与 member-mimicry 双负对照约束群体融入；
5. 用非补偿 gates 保证自然度不牺牲正确性和安全；
6. 通过模型、真人和跨群实验验证。

### 路线 B：可信对话评测 / 研究系统

适用于真人效应不稳定，但证据链研究更加完整时。主线为：

1. 对话评价中的构念适用性和研究者自由度；
2. typed N/A、legacy 和多视图消融；
3. pure evaluator/publisher 能力分离；
4. source projection、receipt-first、exact-once、no-retry；
5. verification allowlist 与 future identity 放弃；
6. 负结果保留和复现边界。

### 路线 C：双主线组合

只有在群聊效果证据和可信评测证据都充分时，才适合将两者合并。否则会导致论文问题过宽、贡献焦点
不清晰。

## 十五、论文结构草案

1. Introduction：群聊 fragment 与助手式统一评价的冲突；
2. Related Work：多人对话、风格适配、persona、短回复评价、可信 ML 评测；
3. Problem Formulation：冻结上游行为合同与受约束自然度；
4. Method：typed context、factorial mechanics、negative controls、hard gates；
5. Trustworthy Evaluation：pure/publisher、source binding、receipt-first、no-retry；
6. Authored Development：21 gates、legacy failure、长度敏感性；
7. Model Experiments；
8. Human and Cross-group Evaluation；
9. Failure Timeline and Ablations；
10. Limitations, Privacy and Ethics；
11. Conclusion。

## 十六、建议图表

- Figure 1：冻结上游合同到语言实现的总体拓扑；
- Figure 2：reference / continuity / support 三层构念；
- Figure 3：不同 length band 的 typed applicability；
- Figure 4：L00/L10/L01/L11/LX/LM 六条件；
- Figure 5：soft mechanics 与 hard invariants 的非补偿结构；
- Figure 6：pure evaluator 与 receipt-first publisher 能力边界；
- Figure 7：Phase-17C → 17D → 17E 的失败保留时间线；
- Table 1：变量、控制量和实验条件；
- Table 2：legacy、typed、complete-case、fragment-only；
- Table 3：当前结果与证据成熟度；
- Table 4：允许主张、禁止外推和所需补充实验。

## 十七、标题候选

- 《不是所有群聊回复都需要解释：类型化上下文适用性与可信语言实现评测》
- 《从群体风格到成员模仿：面向群聊 Agent 的有界语言适配》
- 《类型化、非补偿、不可重试：群聊 Agent 语言自然度的可信评测》
- *Not Every Group-Chat Reply Needs an Explanation: Typed Context Applicability for Conversational Agents*
- *Bounded Group Style without Member Mimicry: Auditable Language Adaptation for Group-Chat Agents*
- *Typed, Non-Compensatory, and No-Retry Evaluation of Group-Chat Language Realization*

## 十八、摘要骨架

多人群聊中的自然回复经常表现为极短片段，而统一上下文指标容易将“没有提供解释”误判为“没有承接
上下文”。本研究提出一种类型化、非补偿、可审计的群聊 Agent 语言实现方法。该方法在冻结参与、
回复对象、事实、搜索、人格、隐私和沉默合同后，将上下文评价拆分为对象与指代正确性、局部语义
连续性，以及仅在回复类型承诺依据时适用的 support retention；同时以简洁度和有界群级风格构成因子
设计，并加入错误群风格和成员模仿双负对照。为限制删样本、N/A-as-pass 和结果后调参，方法采用严格
typed N/A 代数、legacy/complete-case/fragment-only 消融、pure evaluator 与 publisher 能力分离、
receipt-first 和 exact-once/no-retry 证据发布。在固定 authored development 中，21 个预注册门禁全部
通过，同时精确复现旧 combined context 的 61/92 及 fragment 0/31 失败。当前证据验证的是测量机制，
而非模型生成、真人偏好或生产效果；后续将通过 fresh tracked selection、条件化 final、跨模型生成、
真人盲评和跨群实验检验外部有效性。

## 十九、后期论文数据回填模板

### 19.1 模型实验

```text
models =
decoding settings =
groups =
cases per group =
seeds =
hard-gate failure rate =
generation failure rate =
L00/L10/L01/L11/LX/LM metrics =
length-band distribution =
```

### 19.2 真人实验

```text
participants/groups =
consent and privacy protocol =
rating design =
inter-rater reliability =
naturalness effect =
assistant-like effect =
current-group fit =
member-mimicry perception =
information sufficiency =
interruption cost =
```

### 19.3 跨群与线上实验

```text
held-out groups =
cold-start setting =
wrong-group swap effect =
style-card sample ablation =
temporal drift =
shadow disagreement rate =
online reply rate =
online interruption/complaint rate =
rollback events =
```

## 二十、复现与材料索引

主要研究材料：

- `phase-17-paper-innovation-git-index-compatible-evidence-chain-dossier.md`：Git-index-compatible 可信证据链；
- `phase-17d-paper-innovation-typed-context-applicability.md`：typed-context 专题创新材料；
- `phase-17d27-v3-context-development-completion-audit.md`：development 完成审计；
- `phase-17e-v3-context-tracked-selection-protocol.md`：当前 tracked-selection 协议；
- `phase-17e2-v3-context-selection-pure-owner-implementation.md`：pure owner 实现记录；
- `phase-17e2a-v3-selection-verification-scope-execution-failure.md`：verification-scope 失败记录。
- `phase-17e3-v3-selection-verification-scope-spec-update.md`：positive allowlist 后端规范更新；
- `phase-17e4-v3-selection-sealing-lifecycle-audit.md`：current future identities 退休审计。

主要实现：

- `qq_hermes_bridge/language_mechanics_v3_git_index.py`；
- `qq_hermes_bridge/language_mechanics_v3_fixture.py`；
- `qq_hermes_bridge/language_mechanics_v3_study.py`；
- `qq_hermes_bridge/language_mechanics_v3_context_study.py`；
- `qq_hermes_bridge/language_mechanics_v3_context_publication.py`；
- `qq_hermes_bridge/language_mechanics_v3_context_selection_study.py`。

本文不授权读取任何封存 fixture，也不替代固定 artifact reader、receipt、result、failure 或 completion audit。

## 二十一、当前最终判断

当前研究已经形成一个具有论文潜力的候选创新点：

> 它把“像群友说话”从模糊的提示词目标，转化为一个有明确控制变量、类型化适用范围、双负对照、
> 不可补偿安全边界和可审计执行生命周期的研究问题。其核心不是鼓励机器人无约束地模仿群成员，
> 而是在保持参与、事实、搜索、人格、隐私和沉默正确的可行域内，学习简洁、低识别度、群级而非
> 个体级的表达机制，并区分哪些短回复天然不需要解释。当前 authored development 结果支持这一
> 测量骨架继续研究，但只有 fresh tracked selection、模型生成、真人盲评、跨群复现和线上低打扰
> 证据完成后，才可以升级为“机器人更像真实群聊好友”的效果主张。

该创新点最值得保留的特点不是单一指标，而是以下组合：

- 类型化上下文适用性；
- 群级风格与成员模仿的明确边界；
- 简洁度与风格的可消融因子设计；
- 自然度不能补偿事实和安全错误；
- 旧失败、执行失败和不确定访问均被保留；
- 评价能力、文件读取能力和发布能力分离；
- 未来分区一旦无法证明未观察，就版本化放弃而非重跑。

正式论文能否成立，取决于后续证据是否在不放宽这些边界的前提下继续支持同一方向。

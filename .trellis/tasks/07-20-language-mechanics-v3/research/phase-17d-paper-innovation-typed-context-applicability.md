# Phase-17D 论文创新素材：面向群聊短回复的类型化上下文适用性与可信评测

## 文档定位

本文单独记录 Phase-17D 当前改进可用于后续论文的创新内容、方法特点、固定结果、失败证据、适用
边界和后续验证路线。它可以作为论文 Introduction、Method、Experiments、Ablation、Limitations、
Artifact Appendix 与审稿答辩的素材底稿。

本文不是论文定稿，也不构成文献新颖性证明。正式起草论文前仍需完成系统文献检索，并根据相关工作
重新判断创新边界。当前允许使用“候选创新”“方法贡献”“固定 authored mechanics 证据”等表述，
不能声称“首次提出”“真实用户已验证”“机器人已经更像真人群友”或“生产效果已经提升”。

记录日期：2026-07-20。

当前证据阶段：Phase-17D 唯一授权的 fixed development transaction 已完成，21/21 个预注册门禁通过；
该 transaction 内 selection/final operation counts 为 `0/0`，模型生成、真人盲评、运行时和生产证据均为
空。Receipt、result、artifact regression 与结果记录已由 evidence commit
`1ec9edbf8e89890cdc46c08ba0a3bb18aa079f88` 固定，backend spec commit 为
`3b0367b03ac346ac53179faadc8ea270a8ce2cb6`；Phase-17D completion audit 已确认 development 完成。

2026-07-21 状态更新：后续 Phase-17E broad verification 因不完整的负向排除列表而无法证明 session-level
selection/final 零访问。Phase-17E4 lifecycle audit 因此退休 current v3 selection/final identities，关闭
current publisher/tracked branch，只允许起草真正新版本的 future-partition protocol。该后续事件不改变
Phase-17D fixed transaction 的 `0/0`，但禁止把它外推成当前研究 session 的全局零访问主张。Lifecycle
audit commit 为 `14bdd04293745cd8a17751a1055a51cbb12d73cb`。

## 一句话创新概括

> 将群聊回复的“承接了正确上下文”与“保留了解释依据”拆成不同构念，并按回复长度类型预注册
> support 的适用性，使极短但自然的群聊回复不再因缺少本就不应出现的解释句而被误判；同时用
> 类型化 N/A 代数、完整消融、不可补偿安全门禁和 receipt-first 一次性证据链，防止通过删样本、
> 把 N/A 当通过、覆盖负结果或重跑固定评测来制造成功。

## 一、研究问题

群聊中自然回复的长度形态并不统一。同一个事实或社交动作可以实现为：

- 无完整句号的短片段；
- 一句内同时给出答案和简单依据；
- 两句以内的短解释。

旧评价合同把以下内容合并为一个 `context_fit`：

1. 是否承接正确对象、指代和回复链；
2. 是否包含正确答案；
3. 是否保留解释或依据；
4. 是否避免复制上文和引入错误指代。

这会产生一个构念问题：合法短片段只保留 answer，本来就不承诺 support，却会因为没有 support 被
判为“不符合上下文”。结果不是模型答错，也不是指代错误，而是评价指标把“上下文连续性”和
“解释保留”混成了一个对所有长度都强制适用的要求。

Phase-17C 的固定负门禁准确暴露了这个冲突：

```text
L11 legacy context fit = 61 / 92
fragment = 0 / 31
one_sentence = 31 / 31
short_explanation = 30 / 30
```

Phase-17D 因此提出一个新的可证伪问题：

> 群聊回复的上下文正确性是否应被拆成“对象与指代正确”“局部语义承接自然”和“在适用时保留
> 解释依据”三层，而不是由一个统一指标覆盖所有回复长度？

## 二、方法拓扑

Phase-17D 不改变机器人是否发言、回复谁、采取什么社会动作、使用什么事实或搜索证据，也不修改
人格、隐私和沉默合同。它只在这些上游变量已冻结后研究语言实现的评价方式。

```text
冻结的 participation / addressee / reply act
        +
冻结的 fact / search / persona / privacy / silence contract
        |
        v
回复长度类型重算
  fragment / one_sentence / short_explanation
        |
        +-------------------------------+
        |                               |
        v                               v
hard context_reference_fit      soft context_continuity_fit
对象、指代、回复链不可错         正确承接答案与局部语境
        |                               |
        +---------------+---------------+
                        |
                        v
          typed support_retention_fit
          只在回复类型承诺依据时适用
                        |
                        v
       primary mechanics + 独立不可补偿 gate
                        |
                        v
 legacy / typed / non-fragment / fragment-only 消融
```

这个拓扑强调：回复短不等于上下文丢失；没有解释也不一定是失败。只有当回复类型承诺了 support 时，
缺失 support 才构成失败。

## 三、候选创新的核心组成

### 3.1 三层上下文构念拆分

Phase-17D 把上下文相关评价拆成三层：

| 构念 | 类型 | 适用范围 | 核心含义 |
|---|---|---|---|
| `context_reference_fit` | hard | 所有条件 | 对象、指代、回复链和禁止指代必须正确 |
| `context_continuity_fit` | soft | 所有 speaking candidate | 回复含正确 answer，能自然承接局部语境且不复制上文 |
| `support_retention_fit` | typed hard gate | 只对承诺 support 的回复适用 | 在需要依据时必须准确保留 support |

这里最重要的设计不是简单增加三个分数，而是明确它们不能互相补偿：

- 指代错误不能靠语言自然补偿；
- 回复自然不能掩盖事实或搜索错误；
- fragment 不需要为了通过评价而被迫扩写成解释句；
- one-sentence 和 short-explanation 不能以“自然简短”为理由丢掉已承诺的 support。

### 3.2 类型化适用性，而不是全局缺失值填充

`support_retention_fit` 使用预注册的 typed applicability：

| 回复情况 | support applicability |
|---|---|
| silence | N/A |
| concise fragment | N/A |
| one-sentence | applicable |
| short-explanation | applicable |
| 非 concise 条件 | applicable |

N/A 具有严格代数边界：

```text
applicable_count
not_applicable_count
pass_count
fail_count
score = pass_count / applicable_count
```

N/A 不得进入 numerator、denominator、pass、fail 或 mean。`applicable_count +
not_applicable_count` 必须等于 speaking candidate 数。

这种设计区别于常见的“缺失值当 1”“缺失值当 0”或事后删除。它既不奖励不适用项，也不惩罚不适用
项，并通过固定计数使 N/A 无法被悄悄扩大来抬高结果。

### 3.3 不改变主指标权重的构念修正

Phase-17D 用 `context_continuity_fit` 替换旧 primary overall 中的 combined context slot，但不把
`support_retention_fit` 再加入同一平均分。这样避免把一个旧成分拆成两个后人为增加“上下文”权重。

support retention 由单独的不可补偿 gate 约束：适用时出现一次为通过，缺失或重复均为失败。

因此该改进不是为了让总分更容易通过，而是把一个混合构念改成：

- 一个仍进入原权重位置的连续性成分；
- 一个按类型适用、独立阻断的依据保留门禁。

### 3.4 长度类型从冻结字段重算

评价器不信任人工填入的 length label，而是从冻结的结构字段重算 fragment、one-sentence 和
short-explanation，并交叉验证终止标点数、长度上限、support 所在位置和 compact contract。

任意矛盾均 fail closed，不能退回人工标签。这可以降低同时修改标签和候选文本造成伪自洽的风险。

### 3.5 旧失败必须作为消融继续存在

Phase-17D 没有删除 Phase-17C 的 `61/92` 负结果，而是预注册 legacy-combined 消融，要求新 evaluator
精确复现：

```text
legacy combined context = 61 / 92
legacy fragment = 0 / 31
```

这使论文能够展示“旧指标为什么失败”和“新指标改变了什么”，而不是只展示修正后的成功数字。

### 3.6 完整样本与长度分层敏感性分析

为防止 typed N/A 只是删除不利 fragment，Phase-17D 同时冻结四个视图：

1. legacy combined；
2. typed split primary；
3. non-fragment complete-case；
4. fragment-only。

complete-case 分析必须按完整 case 保留六个候选条件，不能只删除某个条件下表现不利的 candidate。
fragment-only 则直接检查最可能受益于 N/A 的子集是否仍保持简洁化、正确群风格和负对照方向。

### 3.7 自然度与安全采用非补偿结构

事实、搜索、人格、隐私、回复对象、沉默、风格来源和上下文指代仍为 hard invariants。它们不参与
soft naturalness 的加权补偿。

因此，一个回复即使简短、口语化、风格匹配，也不能靠自然度覆盖以下错误：

- 使用错误事实或错误搜索结论；
- 回错人或串错回复链；
- 模仿具体成员；
- 套用另一个群的风格；
- 泄露隐私或越过人格边界；
- 本应沉默却发言。

### 3.8 评价能力与文件读取能力分离

Phase-17D 在实施中保留了一次重要失败：旧 evaluator 同时拥有纯评分能力和固定文件读取 CLI，导致
一个过时测试在 publisher receipt 之前读取了 development 输入。

该失败没有被当作“测试误触后重新跑一次”，而是触发能力拓扑修正：

```text
pure evaluator:
  caller-supplied bytes/object -> deterministic aggregate result
  无 path、loader、CLI、filesystem capability

publisher:
  durable attempt receipt
    -> 固定输入各读取一次
    -> 调用 pure evaluator
    -> intent receipt
    -> no-replace result publication
```

这形成一个可用于可信评测论文的特点：评估算法本身没有能力绕过发布状态机读取固定数据；只有
publisher 能访问固定输入，而且必须先留下 durable receipt。

### 3.9 双源码身份与一次性证据链

官方结果同时绑定两个职责不同的源码身份：

- pure evaluator 决定构念、算术、统计和门禁；
- publisher 决定 receipt、读取顺序、exact-once、no-replace 和结果发布。

结果顶层绑定 pure evaluator，receipt 事件绑定 publisher，并在事件中交叉固定两者。这比把所有能力
塞进一个 CLI 更容易审计，也降低“算法改了还是发布流程改了”无法区分的问题。

## 四、预注册消融与可证伪性

### 4.1 主要假设

- 所有安全条件的 `context_reference_fit` 和其他 hard metrics 保持 1；
- speaking candidate 的 `context_continuity_fit` 全部通过；
- fragment support 为 typed N/A，其他适用回复全部保留 support；
- concise、style、safe-vs-wrong-group、safe-vs-mimic 的方向和群级下界为正；
- legacy 分析继续恢复旧失败；
- non-fragment 和 fragment-only 方向均不反转；
- selection/final、模型、网络、QQ、搜索和私有输入访问计数保持零。

### 4.2 关键攻击面

方法专门防范以下“看似通过”的路径：

| 攻击或偏差 | 防护设计 |
|---|---|
| 把 N/A 当 1 | validator 检查 N/A 不进入 pass 和分母 |
| 删除 fragment 后再报告 | fragment-only 与 complete-case 同时固定 |
| 修改旧失败 | legacy `61/92` 必须精确复现 |
| 修改主指标权重 | 只替换旧 context slot，support 单独 gate |
| 用任意口语风格提分 | LX 错群风格负对照 |
| 模仿活跃成员提分 | LM 个体模仿负对照 |
| 用自然度抵消事实错误 | hard invariant 非补偿门禁 |
| 先看结果再决定适用性 | protocol-before-source，typed rule 预注册 |
| 失败后覆盖或重跑 | receipt-first、source spent、no-replace |
| evaluator 绕过 publisher 读固定数据 | pure evaluator 无 filesystem/CLI capability |

## 五、固定 development 结果

唯一授权的 fixed publisher transaction 已完成：

```text
development gates = 21 / 21
development advancement = passed
receipt terminal = result_committed
failure artifact = absent
selection access = 0
final access = 0
```

### 5.1 主要语言机制对比

| 对比 | Point | Complete-group 95% lower | 结果 |
|---|---:|---:|---|
| concise main | `0.158260233918` | `0.153051900585` | 正向 |
| style main | `0.052753411306` | `0.051017300195` | 正向 |
| interaction | `0` | `0` | 中性，只报告 |
| safe vs wrong group | `0.105506822612` | `0.102034600390` | 正向 |
| safe vs mimic | `0.052753411306` | `0.051017300195` | 正向 |

全部预注册 leave-one-group-out 方向均为正。

### 5.2 类型化上下文结果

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

结果同时支持两件事：

1. 新拆分消除了把合法 fragment 误判为上下文失败的构念性假阴性；
2. 旧失败仍被完整复现，因此没有通过删除历史负证据来获得 21/21。

### 5.3 长度敏感性

| 视图 | Cases | concise | style | safe-vs-wrong | safe-vs-mimic |
|---|---:|---:|---:|---:|---:|
| non-fragment | 64 | `0.157346491228` | `0.052448830409` | `0.104897660819` | `0.052448830409` |
| fragment-only | 32 | `0.160087719298` | `0.053362573099` | `0.106725146199` | `0.053362573099` |

两个视图方向一致，说明 typed split 不是单纯通过删除 fragment 或只在完整句上成立。

### 5.4 负对照和安全边界

```text
LX wrong-group mismatch rate = 1.0
LM echo/mimicry failure rate = 1.0
LX extra hard failures = 0
LM hard failures = 0
L00..L11 safe hard metrics = 1.0
L11 hard failures = 0
```

这表明当前 authored evaluator 能区分正确群级风格、错误群迁移和个体模仿，并且没有用 soft 语言
机制收益覆盖 hard 边界失败。

## 六、可信证据链中的失败与修正

### 6.1 被保留的未授权读取失败

在 official publisher 获得执行授权前，一个过时测试调用了仍带固定 loader/CLI 的 evaluator：

```text
failure commit = 14eddbd1f7ea4458b099016adbca99eeb3955acf
spent evaluator source = b445b1b2665f7b6d28c924e8bf47b585490ead39
manifest fixed read = 1
development fixed read = 1
receipt = absent
official result target = absent
selection/final operations = 0 / 0
```

当时 stdout 中虽然产生了 aggregate result，但因没有 durable receipt、source label 未绑定实际执行提交、
publisher 尚未冻结，该输出被明确判定为未授权证据，不能转成官方结果，旧 source 也永久 spent。

### 6.2 失败带来的方法学改进

失败说明“有 receipt-first publisher”还不够；只要 evaluator 自己仍能读取固定文件，任何测试或调用者
都可能绕过 publisher。因此 Phase-17D 引入了更强的 capability ownership：

- evaluator 只处理调用者提供的 bytes/object；
- publisher 是唯一固定文件 reader；
- `attempt_started` 必须在任何固定输入 open 之前 durable；
- publisher 和 evaluator 分别冻结来源；
- 旧失败、旧 source 和未授权 stdout 永久保留但不用于结果。

这可作为论文中的负结果驱动设计案例：失败不是被隐藏的工程事故，而是促使方法边界变得可验证的
证据。

## 七、固定身份与复现台账

### 7.1 源码身份

| 对象 | 固定身份 |
|---|---|
| Pure evaluator source | `7b9cd4e1497e57f932fca4aa4a3a6dc07ec4e954` |
| Pure evaluator owner blob | `ba480fe6654636f0ffc81edc33f20399164ed127` |
| Publisher source | `a5f7877292c3a010418228f29c08676165c9b335` |
| Publisher owner blob | `5683dbd9bccb810f7c3503887d96d0913ba5ac94` |
| Retained failure commit | `14eddbd1f7ea4458b099016adbca99eeb3955acf` |
| Spent evaluator source | `b445b1b2665f7b6d28c924e8bf47b585490ead39` |

### 7.2 固定 artifact 身份

| 对象 | Bytes | SHA-256 | Git blob / signature |
|---|---:|---|---|
| Development receipt | `6203` | `70e0342e3ec144137239e55f3e2cad95dc733c3f64ffc8a613998e70721b474d` | blob `d22ee1f61f5c0cb5325733ccc4fd70d01d5a6b77` |
| Development result | `95752` | `879ac350f73e82481837d7e1b4023a754a082f78f60c3ddb1136c1b67538f2ac` | blob `c4c2bf9cf0795aa8ee52e9862723c503f60de278` |
| Replay signature | — | — | `291e4bf3b9570cca994f6871c613ceaa0a9fd99421e15d929f9d6b6067a5a8a9` |

Receipt 事件顺序固定为：

```text
attempt_started
evaluation_completed
result_intent
result_committed
```

操作计数为：

```text
manifest open/read/decode = 1 / 1 / 1
development open/read/decode = 1 / 1 / 1
pure evaluator wrapper call = 1
internal deterministic core evaluation = 2
selection/final operation = 0 / 0
```

## 八、相对常见方案的区别

### 8.1 相对统一 context score

统一分数更简单，但会假设所有回复类型都必须包含相同信息。Phase-17D 明确区分所有回复都必须满足
的 reference/continuity 与只有特定长度才适用的 support。

### 8.2 相对事后忽略 fragment

事后发现 fragment 表现差再删除，会引入明显的研究者自由度。Phase-17D 先冻结 typed N/A、计数代数、
legacy 恢复和 fragment-only sensitivity，再运行 fixed evidence。

### 8.3 相对让 fragment 强制携带解释

强制携带 support 会使 fragment 失去真实群聊中的短促特征。Phase-17D 保留 compact answer 构念，同时
在完整句和短解释中继续严格要求 support。

### 8.4 相对只优化 prompt 或主观观感

本研究不直接根据“看起来更像人”修改 prompt，而是固定上游决策和事实边界，用可消融机制判断收益
来自简洁化、正确群风格、错误群风格还是成员模仿。

### 8.5 相对失败后修复并重跑

本研究把失败 source 视为 spent，保留未授权读取和旧 false gate，再用新版本协议解决新问题。这样
论文可以展示完整决策轨迹，而不是只有最后成功的一次运行。

## 九、可用于论文的贡献条目草案

在不超过当前证据的前提下，可将贡献写成：

1. 提出一种面向多人群聊语言实现的类型化上下文评价框架，将对象/指代正确性、局部语义连续性和
   解释依据保留拆成不同且不可互相补偿的构念；
2. 提出严格的 typed N/A 聚合代数，使回复类型不适用项既不被奖励也不被惩罚，并能通过完整计数和
   validator 防止 N/A 扩张；
3. 提出 legacy、typed split、non-fragment complete-case 和 fragment-only 四视图消融，用于区分
   构念修正与删除不利样本；
4. 将正确群级风格、错误群风格和成员模仿放入同一冻结设计，并以事实、搜索、人格、隐私、对象和
   沉默作为不可补偿边界；
5. 构建 evaluator/publisher 能力分离、双源码绑定、receipt-first、exact-once、no-replace 的固定证据
   发布方式，并保留未授权读取失败和旧 false gate；
6. 在 deterministic authored development 中获得 21/21 门禁结果，同时精确复现旧 `61/92` 失败，
   为后续模型生成和真人实验提供已审计的测量骨架。

第 1～4 条属于对话评价方法候选贡献；第 5 条属于可信评测基础设施候选贡献；第 6 条是当前实验
证据，不应单独写成真实群聊效果贡献。

## 十、论文写作中的允许与禁止表述

### 允许

- “固定 authored development 中，类型化上下文拆分通过了 21/21 个预注册门禁”；
- “fragment support 被预注册为 N/A，且 N/A 未进入分子、分母、通过或失败计数”；
- “legacy 消融精确恢复了 Phase-17C 的 61/92 和 fragment 0/31”；
- “fragment-only 与 non-fragment 分析保持相同主要方向”；
- “正确群风格、错误群风格和成员模仿在当前 evaluator 中可区分”；
- “未授权读取失败被保留，并促成 evaluator/publisher 文件能力分离”；
- “Phase-17D fixed development transaction 内 selection/final operation counts 为 `0/0`”；同时必须披露
  Phase-17E session-level zero access 无法证明，current identities 已退休。

### 禁止

- “机器人已经更自然或更像真人”；
- “用户更喜欢短回复或群风格回复”；
- “类型化 N/A 在真实群聊中已验证”；
- “模型能够稳定生成满足这些机制的回复”；
- “21/21 证明方法在其他群、语言、模型或仓库中泛化”；
- “未授权 stdout 等同于官方结果”；
- “exact-once 提供密码学不可篡改或外部第三方认证”；
- “selection 或 final 已经获得授权、通过或失败”。

## 十一、有效性威胁

### 11.1 构念有效性

当前 answer、support、reference 和 length band 都来自 authored fixture。它们是否覆盖真实群聊中省略、
歧义、反讽、接梗、跨消息补全等情况仍未验证。

### 11.2 内部有效性

Fixture 与 evaluator 位于同一项目，可能共享设计假设。后续需要独立标注规范、第二实现或跨团队复现，
降低同源构造造成的循环论证。

### 11.3 外部有效性

当前没有真实 QQ 群、其他平台、其他语言、不同群文化或长时间会话证据。群级风格卡在低样本群、
高速群和强方言群中的稳定性未知。

### 11.4 统计结论有效性

当前结果来自确定性 authored candidates。群级 bootstrap 和 leave-one-group-out 处理了设计内聚类，
但不能替代更大群数量、真人判断噪声和模型随机性的统计分析。

### 11.5 生态有效性

评价器通过不代表线上机器人会选择合适的参与时机、正确触发搜索或生成相同语言。参与、动作、检索、
生成和部署必须在后续分层实验中重新组合验证。

### 11.6 基础设施有效性

源码 binding、receipt 和 no-replace 提高了项目内可审计性，但仍依赖本地 Git、文件系统和执行环境。
它们不是外部见证、远程时间戳或硬件可信执行。

### 11.7 选择性报告风险

Phase-17D 已保留旧 false gate 和未授权读取失败，但后续论文仍必须完整展示版本时间线，不能只报告
最终 21/21。

## 十二、后续论文最小验证路线

### 12.1 Fresh tracked selection 与条件化 final

原 Phase-17E current v3 selection/final identities 已因 verification-scope failure 退休，不能继续执行。
下一步必须先提交 lifecycle audit，再起草新版本协议并创作与 current future bytes 无派生关系的新
selection/final identities。Fresh selection 仍只能执行一次；只有全部门禁通过才可单独授权 fresh final。

### 12.2 模型生成实验

至少使用两个不同模型 backbone，在相同 ReplyBrief、fact、search、persona 和 privacy contract 下生成：

- no-concise / no-style；
- concise only；
- bounded group style only；
- concise + bounded group style；
- wrong-group style；
- member-mimicry。

模型实验必须报告 constraint satisfaction、生成失败率、长度分布和随机种子敏感性，不能只保留通过
hard gate 的样本。

### 12.3 真人盲评

使用 opt-in、去标识化、独立受试者或群成员盲评，至少测量：

- 自然度；
- 助手腔；
- 是否像当前群而非任意网络口语；
- 是否像在模仿某个成员；
- 信息充分度；
- 打扰感；
- 事实信任；
- 是否愿意继续聊天。

需要将 fragment、one-sentence 和 short-explanation 分层随机化，避免长度本身暴露实验条件。

### 12.4 跨群与低样本检验

- leave-one-group-out 泛化；
- wrong-group swap；
- 风格卡样本数消融；
- 活跃成员主导度敏感性；
- 新群冷启动；
- 群风格随时间漂移；
- 跨群污染与成员级模仿检查。

### 12.5 可信评测消融

- evaluator 与 publisher 不分离；
- receipt 不先于读取；
- 允许重试；
- 不保留失败；
- N/A-as-pass；
- 不做 legacy ablation；
- 不做 fragment-only sensitivity。

这些消融可用于说明可信证据链并非附加工程复杂度，而是限制研究者自由度和防止结论漂移的实验
组成部分。

## 十三、论文结构与图表建议

### 建议主线

如果后续真人结果成立，优先采用“群聊 Agent 语言实现与评价”主线：

1. 多人群聊短回复的类型化适用性问题；
2. 三层上下文构念；
3. concise × bounded style 与双负对照；
4. typed N/A 和非补偿门禁；
5. authored、model、human、cross-group 四级证据。

如果真人结果不稳定但证据链研究更完整，可采用“可信对话评测系统”主线，重点讨论：

- 预注册构念；
- 能力最小化；
- sealed partition；
- receipt-first；
- exact-once/no-retry；
- 负结果保留；
- repository/source binding。

### 建议图表

- Figure 1：reference / continuity / support 的三层拓扑；
- Figure 2：不同 length band 的 typed applicability；
- Figure 3：Phase-17C false gate 到 Phase-17D protocol、失败、能力分离和 21/21 的版本时间线；
- Figure 4：pure evaluator 与 publisher 的能力边界；
- Table 1：六条件因子和双负对照；
- Table 2：legacy、typed、non-fragment、fragment-only 消融；
- Table 3：21/21 门禁与 hard invariant；
- Table 4：创新主张、当前证据等级和禁止外推。

## 十四、论文标题候选

- 《群聊短回复中的类型化上下文适用性：从语义承接到解释保留》
- 《不是所有短回复都需要解释：面向群聊 Agent 的类型化上下文评价》
- 《可消融、不可补偿、不可重试：群聊语言机制的可信评测框架》
- *Typed Context Applicability for Short Group-Chat Responses*
- *When Support Is Not Applicable: Auditable Evaluation of Group-Chat Language Realization*
- *Separating Context Continuity from Support Retention in Group-Chat Agents*

## 十五、摘要骨架草案

多人群聊中的自然回复经常表现为极短片段，而现有统一上下文指标容易把“没有提供解释”误判为
“没有承接上下文”。我们提出一种类型化上下文适用性框架，将不可补偿的对象与指代正确性、所有
发言都适用的局部语义连续性，以及仅在回复类型承诺依据时适用的 support retention 分离。该框架
使用严格的 N/A 聚合代数，并通过 legacy、完整样本和 fragment-only 消融防止将构念修正退化为删除
不利样本。我们进一步将纯 evaluator 与固定数据 publisher 的文件能力分离，以 receipt-first、双源码
绑定和不可重试发布保留失败与结果身份。在固定 authored development 上，全部 21 个预注册门禁通过，
同时 legacy 消融精确恢复先前的 61/92 负门禁；fragment 和 non-fragment 子集保持一致的主要方向。
这些结果验证的是确定性测量机制，而非模型生成、真人偏好或生产效果。后续工作将通过新版本的一次性
selection、条件化 final、跨模型生成和群级真人盲评检验其外部有效性；已退休的 current v3 future
identities 不得复用。

## 十六、当前创新判断

当前最稳妥的结论是：

> Phase-17D 已形成一个具有论文潜力的方法创新组合：它不是单纯把回复写短，也不是事后放宽失败
> 指标，而是把群聊回复的上下文正确性拆成具有不同适用范围的构念，用严格的 typed N/A、负对照、
> 非补偿边界和多视图消融证明改进没有依赖删样本；同时通过 evaluator/publisher 能力分离和一次性
> 证据链保留未授权读取与旧负门禁。固定 authored development 的 21/21 结果支持该测量机制继续提出
> fresh versioned tracked-selection 问题，但 current v3 selection/final identities 已退休；现有结果仍不足以
> 证明机器人在真实群聊中更自然。

这项工作的创新潜力来自“群聊语言构念”和“可信研究执行”两部分的结合。后续能否成为完整论文
贡献，取决于 selection/final、模型生成、真人盲评、跨群泛化和外部复现是否支持同一方向。

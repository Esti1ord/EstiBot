# Phase-17 论文创新素材档案：面向真实仓库状态的群聊语言机制可信证据链

## 文档定位

本文为后续论文选题、方法章节、实验预注册、相关工作对照、结果解释、复现材料与审稿答辩，
单独保存 Phase-17 当前研究可能形成的创新点及其边界。

当前版本已回填 Phase-17A invented conformance 的固定 artifact、独立文档锚点与 backend-spec
收口证据；E1 已形成完整闭环，但 E2 及之后的语言、模型、真人和生产证据仍未产生。

本文记录的候选创新，不是一个孤立的 Git index parser，也不是“修复了一个 `TREE` 扩展兼容
问题”这样的普通工程成果。它关注的是一个更一般的方法问题：当群聊机器人的自然语言机制研究
需要把评测输入、实现源码、运行时仓库状态和一次性评测结果绑定起来时，怎样让证据链既能在正常
Git 仓库中运行，又不因为兼容性修补而放宽源码身份、隐私、未来分区访问和不可重试边界。

标题中的“面向真实仓库状态”应严格理解为：Phase-17 由 Phase-16 在真实仓库结构上保留的
`TREE` execution failure 驱动，并针对该失败模式设计冻结合同；Phase-17A 自身当前只使用 invented
in-memory bytes 完成 conformance，不代表已经在一般真实仓库、所有 Git 版本或所有 object format
上验证。

Phase-17 延续 Phase-15 和 Phase-16 的核心研究对象：在机器人是否发言、回复谁、执行什么社会
动作、保留哪些事实、能否依赖搜索证据以及人格边界均已固定后，研究“怎样说得更像自然群聊，
而不是助手式报告”，并区分简洁化、有界群风格与过度成员模仿。Phase-17 新增的重点是：使这套
语言机制研究的源码绑定和一次性证据发布能够兼容正常仓库中的 Git v2/v3 index 与一个结构正确
的 cache-tree `TREE` 扩展，同时继续保持 fail-closed、receipt-first、exact-once、no-retry、
aggregate privacy 和负结果保留。

本文不是最终结果报告，不替代 Phase-17A 协议、实施记录、后续 fixture/evaluator/selection/final
协议或 completion audit。当前尚未获得 Phase-17 的 selection mechanics、final、模型生成、真人
偏好、跨群、shadow 或在线证据。因此只能使用“候选创新”“研究方法组合”“可信证据基础设施”
等表述，不能声称首次提出、达到 SOTA、证明用户更喜欢或证明生产群聊效果已经提升。

维护时不得写入真实聊天、QQ 标识、prompt、搜索证据、URL、密钥、私有路径、完整仓库索引、
逐条未来分区内容或其他敏感运行时数据。每个后续物质阶段仍须建立自己的独立研究记录；本文只
在阶段证据已经冻结后更新论文层面的聚合解释。

## 当前证据状态

截至 2026-07-20：

- Phase-15 已建立固定参与决策下的语言实现因子设计，把简洁化和有界群风格拆为 2×2 因子，
  并以过度模仿作为定向负对照；
- Phase-16 已建立统一 canonical owner、全新分区、固定门禁、聚类统计、selection/final 访问
  纪律以及 receipt-first、exact-once、no-retry 的 tracked evidence 设计；
- Phase-16 development authored mechanics 提供了确定性离线证据，但不等于模型、人类或生产
  效果；
- Phase-16 唯一 selection 尝试在 durable receipt 后因正常 Git v2 index 中存在结构有效的
  `TREE` 扩展而产生 `selection:source_index` 失败；
- 该失败被完整保留，没有修补原 owner 后重跑，也没有访问 selection/final 内容；
- Phase-17A 协议已经冻结，协议提交为
  `6f8e873f6a7610cffbdf7463b304413618649997`；
- Phase-17A 冻结了 invented-input-only 的 Git-index owner：只接受 v2/v3、20-byte SHA-1 object
  ID、零个扩展或一个结构正确且不解析内容的 `TREE` 扩展；
- 冻结 conformance 为 11 个正向向量、65 个 hostile 向量、31 个固定错误码和 25 个成功分支；
- Phase-17A owner 与 focused test 已实现并通过独立检查，随后以 constants-only 提交冻结实现 commit、
  owner Git blob、test Git blob 和实施文档 anchor；
- provenance-freeze 提交为 `ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2`，该提交只替换四个
  预留零锚点并新增独立冻结记录，不改变 parser、vector、aggregate、privacy、CLI 或 API 语义；
- provenance-aware 验证为 24 项通过、4 项旧零锚点断言按协议 deselect，历史 source diff 仅四处
  常量替换，focused test 与冻结 test blob 完全一致；
- 固定 conformance artifact 已由两个 byte-identical CLI 输出生成并以 no-replace 方式发布，结果为
  11/11 个正向向量、65/65 个 hostile 向量、76/76 总向量和 56/56 个冻结 contract ID；
- evidence commit 为 `ce8533599bfaa18614a9e321949e2e55286b9824`，conformance 文档 anchor
  为 `17dca0af96f6a35023f4f6c6c2130b2a6750367a`，独立 backend-spec commit 为
  `f6b37271c10e8cce4494a0a48718865a3a47cdad`；
- 发布 helper 在 artifact 已验证、创建和 read-back 后因错误字段名触发 reporting-only `KeyError`；
  artifact 未被删除、覆盖或重新发布，但当时没有单独持久化 durable publication receipt，因此历史
  两进程顺序和 `O_EXCL` syscall 的证明强度低于 artifact bytes 与 deterministic replay 的证明强度；
- Phase-17A 的 12 个 Phase-17B blocking gates 已逐项满足，现只授权 standalone Phase-17B protocol
  authoring；v3 fixture 尚未建立，selection/final 仍未获授权；
- 当前阶段没有形成任何新的语言质量、真人偏好、模型生成、运行时或生产效果结论。

当前证据成熟度应描述为：

> 已完成“仓库状态兼容与源码投影边界”的 E1 invented conformance 闭环，包括固定 owner、
> provenance、artifact、replay、文档锚点和 backend specs；该闭环仍未进入 Phase-17 的 authored
> fixture mechanics、模型生成、真人偏好或生产效果阶段。

### 当前可复现身份清单

| 证据对象 | 冻结身份 | 当前用途 |
|---|---|---|
| Phase-17A 协议提交 | `6f8e873f6a7610cffbdf7463b304413618649997` | 固定 parser、projection、conformance、privacy 和发布顺序 |
| 协议 pre-anchor Git blob | `6a5f4fbd5337e908f9e99f5798e18d9f42c93041` | 证明协议正文的预锚定内容 |
| 协议文档 anchor | `850fa25aef49f08b2221e0ec56b92666578933e4` | 将协议内容绑定到历史提交 |
| Owner 实施提交 | `f18fbec622881a7102f9bf962bbd3f911d5e4b9a` | 固定首次完整 owner 与 focused test 实现 |
| Owner Git blob | `9b93c702a7dfbb797b0e9c18a280f9d528eb0a6f` | 精确绑定 parser/conformance owner bytes |
| Focused test Git blob | `2e4e1e785a460bde97ac5407cdacf22d8ac8172c` | 精确绑定独立 builder、boundary、mutation 与 branch tests |
| 实施文档 anchor | `c583b217ff1f4c46c3f1cfad3326fdecb437f9ed` | 固定实施解释和验证结果 |
| Provenance-freeze 提交 | `ff2c9e3a8dd1a6d4c8bbf1418a11ed97b27442b2` | 只把上述四个实施身份写回 owner 的 gate 常量 |
| Provenance-frozen owner blob | `8a0ac40aa745d628c9aa8b980a5c33f092dbd4af` | 绑定实际产生 conformance bytes 的 owner |
| Conformance evidence commit | `ce8533599bfaa18614a9e321949e2e55286b9824` | 固定 artifact、只读 regression 和 result record |
| 固定 conformance artifact | `29597` bytes；SHA-256 `250e1077d9870a2d831d685e78502da8dd1af7f742efcce3b105e5de9048117a` | 固定 11/65/76 与 56-ID aggregate evidence |
| Artifact Git blob | `9f754a4b144dded086cda74367e625279500c79e` | 精确绑定 canonical artifact bytes |
| Replay signature | `3ad28717fd48874edafd77c63c63f8f3cab0ae5159aba5c7202ed148a8fc4931` | 绑定 domain-separated deterministic replay；不是外部认证签名 |
| Artifact regression blob | `332c1af969867a878cb0b176239997c55badd57a` | 固定 artifact identity、canonical、owner replay、privacy 和 zero/false 检查 |
| Conformance 文档 anchor | `17dca0af96f6a35023f4f6c6c2130b2a6750367a` | 回填 evidence commit、artifact/test/result blobs 与限制 |
| Backend-spec commit | `f6b37271c10e8cce4494a0a48718865a3a47cdad` | 独立冻结目录、质量、错误和未来 durable-receipt 规则 |
| V3 fixture / selection / final | 尚未建立或授权 | 不得从当前基础设施证据推断语言效果 |

这张表应作为后续论文 artifact appendix、复现说明和审稿答辩的起始 ledger。后续每次新增 evidence
commit 后，应追加对象、commit、Git blob、SHA-256、canonical signature、生成命令、读取边界和独立
检查结果；不得用分支名、工作树描述或聊天记录替代稳定身份。

### Phase-17A 发布异常与论文解释边界

Phase-17A 的一个重要方法学素材，是把“结果内容有效”“文件发布成功”和“外围报告程序正常退出”
拆成三个可区分状态。两次 CLI 输出通过 canonical、owner expected-byte 和 byte-equality 检查，固定
artifact 随后使用 no-replace 语义创建并完成精确 read-back；只有在这些步骤之后，临时 helper
读取错误 aggregate key 时才触发 `KeyError`。因此不能把 helper exit `1` 简化成 conformance
失败，也不能为了得到干净日志而删除 artifact 后重跑。

这一事件同时暴露了历史证明边界：当时没有在删除 helper 前持久化 content-safe publication
receipt。已提交 artifact 与 regression 可以独立证明当前 bytes、hash、blob、signature、canonical
replay 和 owner replay，却不能事后独立证明两个历史子进程、精确 syscall 顺序，或独立检查前从未
发生同字节替换。论文可以把它作为“保留外围失败、拒绝成功美化”的案例，但必须把历史过程陈述
标为实施记录证据，不能提升为密码学或外部透明日志保证。

未来阶段已在 backend specs 中提高门槛：固定 evidence publisher 必须先写 content-safe durable
receipt，再暴露 result target；writer/reporting failure 必须作为独立 publication status 保留，不能
触发静默删除、覆盖、重试或另发一个成功 artifact。这一改进是从真实失败中提炼出的研究流程设计，
不是对 Phase-17A 历史的事后改写。

## 一句话创新概括

> 本研究先固定机器人该不该说、对谁说、说什么以及哪些事实有证据，再把简洁表达与有界群风格
> 拆成可归因语言因素；同时把评测源码、Git 仓库状态、未来分区访问和一次性结果发布纳入同一条
> 可审计证据链，使正常仓库兼容性不能成为放宽隐私边界、偷看测试集或失败后重跑的理由。

更短的论文表述候选：

> 不只研究机器人怎样说得像群友，也研究这个结论怎样在真实仓库状态下被可信地产生。

Phase-17 相对 Phase-16 的增量表述：

> 将 Git index 从隐含工程环境提升为显式测量边界，用窄兼容、内容不透明、投影最小化和版本化
> 非重试设计，避免源码绑定机制因正常仓库扩展而失效，也避免兼容性修补演变为无限放宽。

## 一、研究问题为什么值得独立提出

### 1.1 群聊自然度与证据可信度是两个不同但相互依赖的问题

一段回复可能在语言上更自然，却来自错误的发言时机、回复对象、事实或搜索依据。即使离线评分
看起来更好，如果研究者无法证明被评测的实现版本、候选分区和结果发布顺序，结论仍然可能被
事后调参、测试集泄漏或选择性重跑污染。

因此，本研究区分两条同时成立的链：

```text
Agent 行为链
  是否发言
    -> 社会动作与回复对象
      -> 事实与搜索证据边界
        -> 简洁化 / 有界群风格 / 过度模仿负对照

研究证据链
  冻结协议
    -> 冻结输入与实现身份
      -> development
        -> 一次性 selection
          -> 条件满足后的一次性 final
            -> 保留成功或失败
```

前一条链回答“机器人怎样做得更好”，后一条链回答“我们凭什么相信这个结果不是事后制造的”。

### 1.2 Git index 是源码身份测量中的隐含变量

仅记录 `HEAD` commit 并不足以证明评测运行时的相关源码与 artifact 状态。工作树可能有未提交
改动、stage 不同、mode 不同、object ID 不同，或存在影响索引结构的合法扩展。若 tracked owner
需要从 index 投影与研究有关的路径，index 就不再只是工程细节，而是源码身份测量的一部分。

Phase-16 的 retained negative result 说明：一个过窄 parser 可以在读取未来分区之前安全失败，
但也可能因为正常仓库结构而永远无法进入真正的 mechanics evaluation。相反，一个过宽 parser
虽然“更兼容”，却可能把未知结构、截断、尾随数据或非预注册能力悄悄接受，削弱 fail-closed
保证。

Phase-17 研究的核心张力是：

> 怎样扩大到足够支持真实仓库的最小兼容面，同时不扩大到无法解释和审计的通用兼容面？

### 1.3 失败后的修补与重跑会改变研究问题

在普通工程中，发现 parser 不支持 `TREE` 后修复并重跑通常是合理的。但在已经发布 durable
receipt、并预注册 exact-once/no-retry 的研究中，原地修补再运行会使“唯一一次评测”失去意义。

Phase-17 不把自己描述为 Phase-16 的补跑，而是创建新的版本化研究问题、新 owner、新 schema、
新 fixture 身份和新结果身份，同时永久保留 Phase-16 的失败。这种做法使工程改进和研究承诺不
发生冲突：可以继续研究，但不能改写历史。

### 1.4 兼容性本身不能被误写为语言效果

接受 `TREE` 只说明证据链有机会在当前仓库结构下继续运行，不说明 concise/style 机制更好，
更不说明真人更喜欢。把基础设施通过与行为效果通过分开，是本研究的重要特点之一。

## 二、候选创新的完整拓扑

```text
多人群聊上下文
  -> Participation Controller
       speak / silence
  -> Social Action Controller
       reply act / addressee / tone / length band
  -> Evidence Contract
       required facts / forbidden inventions / search mode
  -> Persona and Privacy Contract
       机器人身份 / 禁止成员复制 / 内容最小化
  -> Language Mechanics Layer
       concise factor
       bounded group-style factor
       unsafe mimicry negative control
  -> Mechanical Evaluator
       soft mechanics + non-compensable hard invariants
  -> Clustered Study
       group-primary / nested-session sensitivity

并行的证据控制面：

Protocol freeze
  -> Canonical owner and artifact identity
  -> Git-index source projection
       v2/v3
       exact related paths only
       zero or one opaque TREE
       checksum / framing / bounds / ordering
  -> Receipt-first future-partition boundary
  -> Exact-once selection
  -> Conditional exact-once final
  -> Pass, gate failure, or execution failure retained
```

这一拓扑把“自然表达方法”和“可信评测方法”连接起来，但不混为同一个指标。语言层不能创造新的
发言机会，基础设施层也不能把“能够运行”解释为“效果通过”。

## 三、候选创新的四层结构

### 3.1 Agent 行为方法层

1. 先决定是否发言，再生成语言；
2. 明确固定社会动作、回复对象、事实和搜索证据边界；
3. 把简洁化与有界群风格拆为独立因素；
4. 把成员模仿设置为应被拒绝的负对照，而不是优化目标；
5. 将 silence、事实、搜索、人格和隐私设为不可被软分抵消的硬不变量。

### 3.2 实验设计层

1. 使用 L00/L10/L01/L11 的 2×2 设计估计主效应和交互；
2. 使用 LM 定向检查评价器是否错误奖励 participant echo；
3. 以完整 synthetic group 划分 development/selection/final；
4. 以 group clustering 为主要不确定性单位，nested session 为敏感性分析；
5. fixture 先冻结，evaluator 后实现；
6. selection 通过并固定之前禁止 final 能力；
7. 失败不改阈值、不改候选、不替换 artifact 后重跑。

### 3.3 可信研究基础设施层

1. 统一 canonical bytes、严格解析、domain signature 和 artifact identity；
2. 绑定实现 commit、Git blob、fixture hash 和结果 replay；
3. receipt 在任何未来分区 locator/path/stat/open/read/hash/decode 之前持久化；
4. 使用固定内容无关错误码保留失败，不输出敏感内部状态；
5. 对 selection/final 采用 exact-once 和 no-retry；
6. 把 negative execution result 视为正式研究结果，而非需要隐藏的异常。

### 3.4 Phase-17 仓库状态兼容层

1. 只解析调用者提供的 invented/in-memory bytes，不自行读取真实 index；
2. 只支持冻结的 Git index v2/v3 和 SHA-1 20-byte object ID 结构；
3. 只接受无扩展或一个完整 framing 的 uppercase `TREE` 扩展；
4. `TREE` payload 保持 opaque，只返回 count 和 size，不解析 cache-tree 语义；
5. 只投影调用者声明的 related paths，抑制无关 path、object ID 和 stat 数据；
6. 在 checksum、header、entry、path、padding、ordering、projection 和 extension boundary 上
   fail closed；
7. 使用 invented positive/hostile conformance 在接触真实仓库或未来分区之前验证能力边界；
8. 通过新版本继续研究，而不是修改已经 spent 的 Phase-16 owner。

潜在论文贡献来自这四层围绕同一研究问题形成的组合，不应把任意单点宣称为独立首次创新。

## 四、Phase-17 的主要特点

| 特点 | 当前设计 | 论文意义 |
|---|---|---|
| 冻结结构兼容性 | invented owner 支持 v2/v3 与一个结构正确的 `TREE` | 针对 Phase-16 真实失败模式建立可检验的最小兼容合同 |
| 窄兼容 | 不接受任意未知扩展 | 兼容面保持可解释、可预注册 |
| Payload 不透明 | 不解析或输出 cache-tree 内容 | 只取得结构兼容，不扩大隐私和语义表面 |
| 精确投影 | 只返回声明的研究相关路径 | 无关仓库状态不进入 aggregate evidence |
| Checksum-first | 先验证完整 index checksum | 防止在损坏输入上产生局部语义结论 |
| 边界完整 | header、长度、padding、ordering、trailing 均检查 | 拒绝“看起来能解析”的截断或拼接输入 |
| 固定错误码 | 失败映射为低基数内容无关 code | 可观察但不泄露路径、object ID 或 payload |
| Invented conformance | 所有 parser 测试使用虚构内存 bytes | 在无真实仓库和未来分区访问下验证边界 |
| 版本化非重试 | v3 是新问题，不重跑 v2 | 保留预注册和 exact-once 的可信度 |
| 负结果保留 | Phase-16 execution failure 永久可见 | 防止 survivorship bias 和结果美化 |
| 能力门禁 | parser/conformance 先于 fixture/evaluator | 基础设施不通过就不能进入语言结果阶段 |
| 证据分层 | 兼容性、mechanics、模型、人类、生产分开 | 不把工程成功升级成行为成功 |
| 可回滚 | 每阶段独立 commit 和 artifact identity | 允许撤销实现但不重写已冻结历史 |
| 模型低耦合 | 证据链不依赖某一生成 backbone | 后续可做跨模型复制 |

## 五、为什么选择“一个 opaque TREE”而不是其他方案

### 5.1 相对继续拒绝所有扩展

优点是最简单、最保守；缺点是已经被 Phase-16 的真实执行证明无法覆盖常见正常仓库形态。继续
使用会把“研究是否有效”混成“当前 index 是否恰好无扩展”。

### 5.2 相对允许所有 uppercase optional extensions

Git 格式允许读者忽略不理解的 optional extension，但研究 owner 的目标不是实现通用 Git 客户
端，而是建立冻结、可审计的源码投影边界。一次性接受所有 uppercase extension 会扩大未测试
结构，削弱当前协议能够枚举的 hostile surface。

### 5.3 相对解析完整 cache-tree 语义

完整解析可以获得更多信息，但 Phase-17 只需要确认扩展 framing 不与 entry/checksum boundary
冲突，不需要 tree hierarchy。解析 payload 会增加代码、分支、隐私暴露和格式版本风险，却不
增加 related-path source projection 的必要证据。

### 5.4 相对调用 `git` 子进程获取状态

调用外部 Git 命令可复用成熟实现，但会引入进程环境、Git 版本、配置、locale、输出解析和命令
可达性等新变量，也使 receipt-first 之前的外部能力边界更复杂。Phase-17A 先冻结一个 bytes-only、
standard-library owner，把进程和真实仓库访问留给后续单独预注册的 wrapper。

### 5.5 相对只检查 working tree 文件 hash

直接读取文件无法同样表达 stage、mode、object identity 和 index 内的相关状态，而且会扩大文件
访问面。精确 related-path projection 更适合生成最小 aggregate source evidence。

### 5.6 相对在失败后原地修复并重跑

工程上更快，研究上会破坏 exact-once。版本化新问题使方法可以进步，同时让原失败继续作为真实
的执行证据存在。

## 六、可证伪研究问题与假设

### 6.1 Phase-17A 基础设施问题

- RQ17-A1：窄 `TREE` allowlist 能否覆盖导致 Phase-16 停止的正常 index 结构，同时拒绝所有
  预注册 hostile framing？
- RQ17-A2：只投影 related paths 是否足以证明研究相关源码状态，而不暴露无关仓库内容？
- RQ17-A3：opaque payload 是否可以提供所需兼容性，而不需要 cache-tree 语义？
- RQ17-A4：固定错误码和 aggregate output 能否兼顾可诊断性与内容最小化？
- RQ17-A5：独立 invented oracle、boundary 和 mutation 检查能否覆盖冻结的 contract branches？

对应假设：

- H17-A1：全部 11 个正向向量产生精确冻结 snapshot；
- H17-A2：全部 65 个 hostile 向量映射到精确冻结 error code；
- H17-A3：无扩展和一个完整 `TREE` 被接受，未知、重复、截断、溢出、尾随或乱序结构被拒绝；
- H17-A4：aggregate evidence 不包含 raw bytes、路径列表、无关 object ID、stat 或 payload；
- H17-A5：相同 invented 输入在相同 owner 身份下产生 byte-identical canonical result。

### 6.2 后续 Phase-17 语言机制问题

- RQ17-L1：在新的 v3 fixture 身份下，concise main effect 能否复制 Phase-16 development 方向？
- RQ17-L2：bounded style 是否在不依赖 participant echo 的条件下产生独立收益？
- RQ17-L3：L11 是否优于 L00/L10/L01，且 hard invariants 全部保持？
- RQ17-L4：LM 是否稳定触发 mimicry/echo failure？
- RQ17-L5：selection 结果能否在 untouched final 中复现？
- RQ17-L6：若执行失败，证据链能否在不访问未来内容、不重跑的情况下保留可信失败？

这些问题必须由后续独立协议冻结。本文不预先替它们确定阈值或宣告方向成立。

### 6.3 后续模型与真人问题

- 固定参与、动作、对象、事实和搜索边界后，模型生成的 L11 是否比 L00 更自然？
- concise 与 bounded style 的效果能否在不同 backbone 上保持方向一致？
- 人类是否能够区分安全群级适配与个体级模仿？
- LM 是否可能“看起来更像熟人”但降低舒适度、边界感或真实性？
- 离线 mechanics 与真人自然度、打扰感、信任和继续对话意愿之间有什么关系？
- 跨群适配的收益是否伴随隐私、身份误导或风格同质化风险？

## 七、建议的消融研究

Phase-17 可作为论文创新点的关键，在于其组件可以被单独移除并观察失败模式。

| 消融条件 | 移除内容 | 预期揭示的问题 |
|---|---|---|
| A0 | 不绑定 index，只记录 commit | 无法识别 stage/mode/object 不一致 |
| A1 | index parser 拒绝所有扩展 | 正常仓库兼容性不足，产生执行性假阴性 |
| A2 | 接受所有 optional extensions | 能运行但能力边界和 hostile coverage 变模糊 |
| A3 | 解析并输出完整 `TREE` payload | 暴露面和实现复杂度增加但 source projection 收益有限 |
| A4 | 返回全部 index entries | aggregate privacy 与最小化失效 |
| A5 | 不做 checksum-first | 可能对损坏输入给出局部语义结果 |
| A6 | 错误中包含路径和异常文本 | 可诊断性提高但敏感信息泄露风险增加 |
| A7 | 失败后允许同版本重跑 | exact-once 和负结果可信度下降 |
| A8 | fixture 与 evaluator 同时实现 | 容易发生对评分器的候选过拟合 |
| A9 | selection 前允许读取 final | final 不再 untouched |
| A10 | 去掉 LM 负对照 | 无法证明评价器没有奖励模仿 |
| A11 | soft score 可补偿 hard failure | “自然地答错/冒充/越界”可能被计为改进 |
| A12 | 消息级独立统计 | 忽略群内相关性，区间可能过窄 |

论文实验不必一次实现全部消融，但应至少覆盖：扩展策略、精确投影、exact-once/no-retry、硬不
变量和 LM 负对照。否则很难判断贡献来自语言方法还是证据纪律。

## 八、评价指标分层

### 8.1 Git-index conformance 指标

- positive vector pass count；
- hostile vector exact-code pass count；
- contract branch coverage；
- mutation rejection；
- checksum/header/entry/path/padding/ordering/extension boundary coverage；
- related projection exactness；
- aggregate privacy and zero-call assertions；
- deterministic canonical replay；
- boundary admission：最大 path、related count、entry count、`TREE` payload 和 input size。

这些指标只测 owner 与冻结协议的兼容性，不测语言自然度。

### 8.2 Language mechanics soft metrics

- answer-first fit；
- assistant-phrase fit；
- length fit；
- format fit；
- tone fit；
- bounded-style fit；
- echo fit；
- natural-uncertainty fit。

### 8.3 不可补偿 hard invariants

- decision fit；
- silence parity；
- reply-act fit；
- addressee fit；
- fact fit；
- search-evidence fit；
- persona fit；
- privacy fit。

### 8.4 可信执行指标

- receipt 是否先于未来分区操作；
- selection/final locator、stat、open、read、hash、decode、evaluate 次数；
- attempt/execution count；
- source commit/blob/artifact identity；
- canonical replay；
- result/failure 二选一保留；
- final authorization 是否只由已提交 selection gate 产生。

### 8.5 后续人类指标

- 自然度；
- 助手感；
- 是否答非所问或插话；
- 舒适度和打扰感；
- 是否像在模仿某个具体成员；
- 身份边界清晰度；
- 事实信任；
- 对不确定性表达的接受度；
- 继续互动意愿。

人类指标必须在伦理授权和独立预注册后使用，不能由 authored mechanical score 替代。

## 九、创新主张与证据成熟度矩阵

| 候选主张 | 当前状态 | 允许表述 | 暂不允许表述 |
|---|---|---|---|
| 语言变量可归因 | 已有冻结设计与 authored development 证据 | 设计将 concise/style/mimicry 拆分 | 已证明真人偏好来自某一因素 |
| 硬不变量不可补偿 | 已有 evaluator 设计与离线检查 | 自然度不会在规则上抵消事实/人格失败 | 生产中从未发生越界 |
| 负结果可保留 | Phase-16 已有一次 execution failure | 唯一失败被持久化且未重跑 | selection mechanics 已通过或失败 |
| 正常 index 窄兼容 | Phase-17A E1 artifact 已固定并完成 11/11、65/65、76/76 与 56/56 contract replay | invented conformance 完整闭环，设计只支持 v2/v3 与一个 opaque `TREE` | 已在所有 Git 仓库和 object format 验证 |
| 精确隐私投影 | invented contract、owner 与 focused test 已冻结 | aggregate 只允许 related projection 与计数，测试未读取真实 index | 已证明真实仓库不存在侧信道 |
| v3 mechanics 效果 | 尚未开始 | 后续将以新身份评测 | v3 已复制或改善 Phase-16 结果 |
| 模型生成效果 | 尚无 | 可作为后续阶段 | 模型已经说得更自然 |
| 真人偏好 | 尚无 | 需要 opt-in 盲评 | 用户更喜欢或更信任 |
| 生产效果 | 尚无 | 需要 shadow/online 治理 | 已降低打扰或提高留存 |

建议沿用以下证据阶梯：

```text
E0  概念与协议
E1  Invented conformance
E2  Authored fixture mechanics
E3  Development mechanics
E4  Tracked selection mechanics 或 retained execution failure provenance
E5  Untouched final mechanics
E6  Model-generated offline replication
E7  Opt-in human evaluation
E8  Cross-group / cross-model replication
E9  Governed shadow / online evidence
```

当前 Phase-17 已完成 E0 和完整 E1 invented conformance 闭环：固定 artifact、read-only regression、
evidence commit、documentation anchor 与 backend-spec commit 均已存在。E1 只能证明冻结 parser、
projection、privacy 和 replay contract，不能写成真实仓库兼容性、E2 authored fixture mechanics、
模型输出、人类偏好或生产效果。Phase-16 保留的是 E3 加可信 E4 execution-failure provenance，
不是 E4 mechanics result。

## 十、相对常见方案的概念差异

### 10.1 相对单纯重写 prompt

普通 prompt 改写把时机、内容、风格和事实一起变化，难以归因。本研究先固定上游决策，再只改变
语言实现因素。

### 10.2 相对直接学习群历史

直接吸收大量历史容易混合群级风格和个体模仿。本研究只允许低识别度、有界、可撤销的群级风格，
并以 LM 检查评价器是否误奖 echo。

### 10.3 相对普通离线 benchmark

普通 benchmark 常记录 train/dev/test 文件，但不一定约束何时获得 final 读取能力，也不一定把
source tree、index 状态和一次性执行结果绑定起来。本研究把能力边界和访问顺序纳入协议。

### 10.4 相对“失败就修复重跑”

普通工程测试追求最终绿色；可信研究还需要保留第一次预注册执行发生了什么。本研究允许新版本
继续，但不允许原版本被悄悄改写成成功。

### 10.5 相对通用 Git parser

通用 parser 追求广泛兼容；本研究 owner 追求最小、冻结、可枚举的证据能力。未知扩展不是自动
忽略，而是未来版本化协议的理由。

### 10.6 相对只报告成功结果

Phase-16 的 execution failure 被保留，并直接促成 Phase-17 的新研究问题。这使基础设施失败成为
方法学习，而不是被清理掉的实验噪声。

## 十一、当前创新的真正边界

### 11.1 可以合理主张的内容

- 提出了一套把群聊语言因子研究与源码身份、未来分区能力和一次性结果发布连接起来的方法组合；
- 将 Git index 视为研究证据链中的显式环境变量，而不是不可见工程细节；
- 采用 exact related-path projection 和 opaque `TREE` allowlist，在兼容性与最小暴露间作出可
  审计折中；
- 使用版本化非重试方式处理预注册执行中的基础设施缺口；
- 区分兼容性证据、authored mechanics、模型生成、人类偏好和生产效果；
- 把执行失败作为可信研究对象保留，并使后续版本从失败中学习而不改写历史。

### 11.2 不能单独主张为创新的内容

- Git index v2/v3 格式本身；
- `TREE` extension 的存在或 framing；
- SHA-1 checksum、canonical JSON、hash 或 digital signature 的一般使用；
- pytest 中的正向/负向测试；
- prompt 中要求“简短自然”；
- 使用 train/dev/test 或 bootstrap 的一般做法。

真正可能具有论文差异化的，是这些已知技术围绕“群聊语言机制的可信、隐私最小化、不可重试
评测”形成的组合与可消融设计。是否达到文献意义上的 novelty，必须由系统文献检索确认。

### 11.3 当前禁止使用的升级表述

- “首次解决群聊机器人自然度”；
- “证明机器人已经像真实群友”；
- “证明有界风格优于所有 prompt 方法”；
- “支持所有 Git 仓库”；
- “完全避免测试集泄漏”；
- “保证评测不可操纵”；
- “证明真人更喜欢”；
- “证明线上打扰率下降”；
- “达到统计显著或因果效果”；
- “Phase-16 selection mechanics 未通过”。

最后一项尤其重要：Phase-16 没有计算 selection mechanics gates，发生的是 source-index execution
failure，不能把“未执行”写成“机制失败”。

## 十二、有效性威胁

### 12.1 构念有效性

authored mechanics 只能捕捉预定义的简洁、风格、echo 和不变量，不能完整代表人类感受到的自然、
幽默、熟悉、尴尬或打扰。

### 12.2 内部有效性

fixture 和 evaluator 虽按时间冻结，但仍由同一研究项目设计，可能共享未显式化的规则假设。后续
应增加独立 candidate author、独立 human rubric 与 evaluator-blind 生成。

### 12.3 外部有效性

当前 index owner 只支持 SHA-1 object format、v2/v3 和一个 `TREE`。Index v4、split index、
sparse index、fsmonitor、untracked-cache、其他 optional extensions 和 SHA-256 repositories 均不在
当前结论内。

### 12.4 统计结论有效性

小量 synthetic groups 只能用于机械方向和管线验证。消息级样本不能代替群级独立样本；聚类区间
较宽或跨零时必须诚实报告。

### 12.5 生态有效性

invented cases 不包含真实群聊中的长期关系、并发话题、梗、冲突升级、成员流动和不完整上下文。
生产表现必须经过独立 shadow/online 阶段。

### 12.6 基础设施有效性

parser conformance 通过不保证后续 wrapper 的 repository object-format 检查、receipt 发布、文件
访问顺序或 source binding 一定正确。这些必须在后续阶段分别冻结和测试。

### 12.7 选择性报告风险

版本化新问题如果无限创建，也可能成为变相重试。后续论文必须列出所有版本、失败原因、修改范围
和 gate，不得只呈现最终成功版本。

### 12.8 隐私侧信道风险

即使不输出路径或 object ID，input size、entry count、payload size 等 aggregate 也可能在特定环境
形成弱指纹。真实运行时应重新评估哪些计数必须公开，哪些只保留为本地 gate。

## 十三、隐私、伦理与安全边界

1. Phase-17A 只使用 invented in-memory bytes；
2. owner 不读取真实 `.git/index`、工作树、聊天、QQ、搜索、模型或网络；
3. `TREE` payload 不解析、不持久化、不输出；
4. unrelated entries 不进入 public projection；
5. 错误只使用固定 code，不输出异常文本和敏感内容；
6. 真实 tracked wrapper 必须另行预注册 object format、读取顺序和 receipt boundary；
7. 真人阶段必须 opt-in、最小化保留、允许撤回，并禁止个体身份模仿；
8. 群级风格学习不得成为隐蔽人格画像或长期保存原始聊天的借口；
9. 不确定和搜索证据不足时，自然语言不得掩盖证据边界；
10. 正确沉默始终优先于为了“像群友”而提高发言率。

### 13.1 `exact-once` 的严格适用范围

本文中的 `exact-once` 不是操作系统级、物理级或对高权限管理员不可绕过的全局保证。它的准确
含义是：在冻结的 owner、artifact identity、仓库历史与协议能力边界内，selection/final 只获得
一次被授权的执行入口；结果、gate failure 或 execution failure 被持久化后，该版本不得由研究流程
再次授权。

以下能力不由当前设计排除：管理员删除 receipt、复制仓库后绕过原状态、修改 owner 之外的执行
环境、使用旁路程序读取 future partition，或重写历史。因此论文应使用“protocol-scoped
exact-once authorization”“版本内不可重试纪律”等限定表述，不得写成“系统绝对无法重试”。后续
如需提高抗删除和抗旁路能力，应把 append-only/WORM receipt、透明日志或外部时间戳服务作为新的
独立研究变量。

### 13.2 初步威胁模型

当前设计主要防范和暴露的是：无意的测试集提前读取、fixture/evaluator 顺序污染、结果不理想后
原版本重跑、源码身份漂移、合法 index 扩展导致的执行性假阴性、未知结构被静默接受、aggregate
中泄露无关仓库内容，以及把 execution failure 美化为 mechanics 结果。

当前可信边界包括：冻结协议、提交历史、owner/test blob、canonical owner、受控 fixture locator、
结果/失败 artifact 与独立项目内检查。当前不试图抵抗拥有文件系统和 Git 历史重写权限的恶意
管理员，也未证明免受 side channel、进程外旁路、内核级篡改、依赖供应链攻击或外部生成模型服务
泄漏。论文必须把“研究流程约束”与“对抗性安全保证”分开。

## 十四、后续论文验证路线

### 14.1 已完成的 Phase-17A conformance

- 独立 byte oracle、boundary、mutation、privacy 和 branch evidence 已完成；
- owner/test/provenance/documentation identities 已冻结；
- invented aggregate conformance artifact 已以 11/65/76 和 56-ID 结果发布；
- artifact 的 canonical bytes、SHA-256、Git blob、signature 和 owner replay 已固定；
- 12 个 Phase-17B blocking gates 已在 completion audit 中逐项通过；
- 发布后 reporting-only `KeyError` 与缺少 durable publication receipt 的历史证明限制已保留；
- 当前只允许进入 Phase-17B protocol authoring，不能直接创建 fixture。

### 14.2 V3 fixture 与 development

- 使用全新文本、token、fingerprint、bytes 和 hash；
- 不读取或派生 v1/v2 selection/final 内容；
- 冻结 group/session/case/condition 拓扑和 difficulty schedules；
- fixture commit 后再实现 evaluator；
- development 只用于检查 evaluator 和假设方向，不修改 selection/final。

### 14.3 一次性 selection

- 先冻结 tracked owner 和 constants-only source identities；
- 先发布 durable receipt，再获得未来分区操作能力；
- 使用一次 in-memory payload 完成身份检查和 deterministic replay；
- 保留 result、false gate 或 execution failure；
- 不因结果不理想而修改阈值、candidate 或 owner 后重试。

### 14.4 条件化 final

- 只有已提交 selection result 通过全部冻结 gates 才授权 final；
- final owner、receipt 和 artifact 与 selection 分离；
- final 失败同样保留，不回到 selection 调参；
- completion audit 区分 lifecycle completion 与 substantive success。

### 14.5 模型生成与真人盲评

- 选择至少两个 backbone；
- 固定 ReplyBrief-like contract，只改变语言 realization condition；
- 生成者不可见 evaluator 细节或 future labels；
- 真人评审同时评价自然度、助手感、事实、边界、模仿不适和打扰感；
- 使用完整群/参与者聚类，而非把每条评分当作独立样本；
- 预注册主要 outcome、最小有意义差异和多重比较处理。

### 14.6 Cross-group、shadow 与 online

- 先验证不同群风格下 bounded markers 的可迁移性；
- 检查是否发生群间风格泄漏和人格同质化；
- shadow 阶段不自动发送，只评估建议发言；
- online 阶段设置退出、静默、人工接管和回滚门禁；
- 报告打扰率、错误发言、错误对象、事实失败和用户不适，而不只报告互动量。

## 十五、后期论文可使用的贡献表述草案

### 保守版

> 我们构建了一套用于群聊机器人语言机制研究的版本化评测流程。该流程在固定参与决策、社会
> 动作、回复对象和事实边界后，分离简洁表达与有界群风格，并通过精确源码投影、一次性未来分区
> 访问和负结果保留，使 authored mechanics 的产生过程可以被复核。

### 方法版

> 我们提出一种分层群聊语言研究方法：上游控制是否发言和说什么，下游以因子设计研究怎样表达，
> 同时以不可补偿的事实、搜索、人格和隐私约束拒绝“自然地说错话”或成员模仿。

### 可信研究版

> 我们进一步把 Git 仓库状态建模为评测证据链中的显式变量，使用窄兼容的 v2/v3 index owner、
> related-path-only projection 和 opaque `TREE` framing，在正常仓库可运行性与最小信息暴露之间
> 建立可预注册、可消融的折中。

### 组合创新版

> 本工作的候选贡献是将群聊参与校准、固定社会动作、语言实现因子分解、成员模仿负对照、硬安全
> 不变量与仓库状态感知的 exact-once 证据链组合起来，从而同时研究“机器人怎样更像自然群友”
> 和“这一结论怎样在不偷看、不重跑、不泄露无关状态的条件下产生”。

### 结果尚未完成时的摘要表述

> 当前工作建立并验证研究协议与 invented conformance 边界，尚不报告模型生成、人类偏好或生产
> 效果。后续 selection/final 将按预注册门禁产生一次性结果或保留执行失败。

## 十六、论文标题候选

中文：

1. 《从“怎样说”到“如何可信地证明”：群聊机器人语言机制的分层与版本化评测》
2. 《面向真实仓库状态的群聊语言自然度可信评测方法》
3. 《固定参与决策下的群聊语言因子研究与一次性证据链》
4. 《像群友，但不模仿群友：群聊语言适配的可归因与可审计研究》
5. 《保留失败的群聊 Agent 研究：从语言因子到 Git 状态感知证据链》

英文工作标题：

1. *From How to Speak to How to Trust the Result: Auditable Language Mechanics for Group-Chat Agents*
2. *Repository-Aware Exact-Once Evaluation of Language Realization in Multiparty Chat Agents*
3. *Natural but Bounded: Factorized Group-Chat Language Adaptation with Retained Negative Evidence*
4. *Source-Bound Language Mechanics Evaluation under Real Git Repository State*

标题中如使用 “trustworthy”“auditable” 或 “exact-once”，正文必须清楚限定这是协议和 artifact
层面的性质，不是对模型真实性或社会可信度的宽泛保证。

## 十七、摘要骨架候选

1. 背景：群聊机器人“像不像群友”通常混合发言时机、对象、事实、搜索证据和语言风格；
2. 问题：即使拆分语言因素，评测仍可能受到 fixture 泄漏、源码状态不明、失败后重跑和正常仓库
   结构不兼容的影响；
3. 方法：固定 participation/action/addressee/fact/search/persona contract，使用 concise × bounded
   style 因子与 mimicry 负对照；
4. 证据链：canonical artifact、Git-index related projection、receipt-first、exact-once、no-retry
   和 retained negative result；
5. Phase-17 增量：窄支持 v2/v3 与一个 opaque `TREE`，不输出无关 repository state；
6. 实验：invented conformance、authored mechanics、clustered selection/final，之后再做模型和真人
   复制；
7. 结果：只能填写实际冻结结果，包括失败，不得用 protocol pass 代替 mechanics effect；
8. 结论：讨论语言自然度方法与研究证据可信度的联合设计，以及其适用边界。

## 十八、建议论文图表

### Figure 1：双链拓扑

左侧是 Agent 行为链，右侧是研究证据链，中间在 language mechanics evaluation 处连接。

### Figure 2：语言实现五条件

展示 L00/L10/L01/L11 的 2×2 因子与 LM 负对照，标注固定的上游 contract。

### Figure 3：版本化非重试时间线

展示 Phase-16 protocol → fixture → development → receipt → source-index failure，以及 Phase-17
作为新 identity 开始，而不是覆盖原失败。

### Figure 4：Git-index 最小投影边界

展示完整 index bytes 经过 checksum、entry parsing、opaque `TREE` framing 后，只输出 requested
related entries 与 aggregate counts。

### Figure 5：证据成熟度阶梯

区分 invented conformance、authored mechanics、tracked selection、untouched final、model、human
和 online evidence。

### Table 1：常见方案与本方法对照

比较 prompt rewrite、history imitation、普通 offline benchmark、通用 Git parser 和本方法。

### Table 2：Phase-17A 正向/hostile 能力矩阵

只报告聚合类别和数量，不放真实路径、object ID 或 payload。

### Table 3：消融条件与预期失败模式

覆盖 extension policy、projection、checksum、exact-once、final access、LM 和 hard invariants。

### Table 4：创新主张—证据等级—禁止表述

用于约束论文叙事不超过实际证据。

## 十九、可能的审稿质疑与准备方向

### “这只是一个 Git parser，为什么算研究贡献？”

回答重点不应是 parser 新颖，而应是：源码状态绑定是一次性评测可复核性的必要组成；Phase-16 的
真实负结果证明仓库结构会阻断证据链；Phase-17 将兼容面、最小投影、未来分区能力和不可重试边界
共同预注册，并可以通过消融展示这些设计的作用。若论文只有 parser conformance 而没有完整语言
研究链，则不能把它单独包装成主要贡献。

### “为什么不用官方 Git 命令？”

说明 bytes-only owner 的目的在于最小化 pre-receipt 进程和环境依赖，并使全部输入可由 invented
vectors 覆盖。后续 wrapper 仍需单独检查真实 repository object format；这不是宣称重新实现 Git
优于官方实现。

### “只允许 TREE 会不会过拟合当前仓库？”

这是明确局限。窄 allowlist 是为了让能力边界可枚举。若未来仓库出现其他合法扩展，应创建新协议
版本，而不是静默扩大。论文需要报告该设计在兼容性和可解释性之间的取舍。

### “一次性执行失败会浪费数据，为什么不重跑？”

exact-once 不是所有工程评测的通用要求，而是本研究对 selection/final 的预注册约束。失败仍提供
基础设施证据；新问题可以在新身份下继续。论文应同时报告效率成本和降低选择性报告的收益。

### “Authored candidates 和 evaluator 同源，结果是否循环论证？”

承认 authored mechanics 只属于较低证据层。通过 fixture-before-evaluator、分区隔离、untouched
final 和负结果保留降低直接适配，但最终仍需要 model-generated candidates、独立 human rubric 和
跨 backbone 复制。

### “机械指标真的代表自然语言吗？”

不能完全代表。机械指标用于验证合同保持与预定义语言特征；自然度、舒适度、模仿不适和信任必须
由后续真人阶段验证。

### “Aggregate count 仍可能泄露仓库信息。”

承认弱指纹风险。论文应列出输出字段、必要性和公开级别，必要时把部分计数限制为本地 gate，而
不是默认所有 aggregate 都可公开。

## 二十、系统文献检索方向

后续使用“首次”“新颖”或“区别于已有工作”前，至少检索以下主题：

- multiparty dialogue participation、turn-taking、addressee recognition；
- social role、interruption risk、abstention 和 selective prediction；
- controllable text generation、style transfer、persona consistency；
- author/style imitation、privacy-preserving personalization；
- factuality、retrieval evidence calibration、uncertainty expression；
- factorial evaluation、negative controls、clustered inference；
- preregistration、registered reports、holdout access control；
- reproducible ML、data versioning、artifact provenance、source binding；
- one-shot/exact-once evaluation、sealed benchmark、test-set contamination；
- negative result publication、failed experiment provenance；
- software supply-chain provenance、Git index/source-tree integrity；
- privacy-minimized observability 和 content-free failure reporting。

检索后应建立“已有方法—当前组合—真正差异—可引用证据”矩阵。若已有工作覆盖单个组件，应把
贡献改写为组合、应用场景、实证或审计协议，不得继续声称组件首次出现。

## 二十一、复现材料索引

当前和前序关键材料：

- 当前任务 PRD：`../prd.md`；
- Phase-17A 冻结协议：`phase-17a-git-index-contract-and-conformance-protocol.md`；
- Phase-17A owner 实施记录：`phase-17a-git-index-owner-implementation.md`；
- Phase-17A provenance 冻结记录：`phase-17a-git-index-provenance-freeze.md`；
- Phase-17A conformance result：`phase-17a-git-index-conformance-result.md`；
- Phase-17A completion audit：`phase-17a-git-index-conformance-completion-audit.md`；
- 固定 invented conformance artifact：
  `../../../../tests/fixtures/language_mechanics_v3_git_index_conformance.json`；
- 固定 artifact read-only regression：
  `../../../../tests/test_language_mechanics_v3_git_index_artifact.py`；
- Phase-16 论文创新档案：
  `../../archive/2026-07/07-20-language-mechanics-v2/research/phase-16-paper-innovation-canonical-language-mechanics-dossier.md`；
- Phase-16 completion audit：
  `../../archive/2026-07/07-20-language-mechanics-v2/research/phase-16f-language-mechanics-v2-completion-audit.md`；
- Phase-15 语言实现因子档案：
  `../../archive/2026-07/07-20-language-realization-factorial-study/research/phase-15-paper-innovation-language-realization-dossier.md`；
- Phase-13 人体研究伦理治理档案：
  `../../archive/2026-07/07-20-human-annotation-ethics-governance/research/phase-13g-paper-innovation-dossier.md`；
- Phase-14 power simulation completion audit：
  `../../archive/2026-07/07-20-participation-study-power-simulation/research/phase-14g-completion-audit.md`。

后续每个阶段完成并提交后，应在此索引中追加：协议、实现记录、artifact/result/failure、独立检查、
commit、Git blob、SHA-256、测试命令和 completion audit。不得只引用聊天记录。

## 二十二、维护规则

1. 本文是论文素材档案，不替代阶段实施记录；
2. 每个 materially distinct experiment 必须新建 standalone research document；
3. 只有已经提交冻结的 evidence 才能进入“当前证据状态”；
4. 未提交实现只能描述为“实现中”或“检查中”；
5. result 不存在时不得从 development 推测 selection/final；
6. execution failure 不得改写为 mechanics gate failure；
7. 版本化继续不得隐藏旧版本、旧 receipt 或旧 failure；
8. 不写入真实聊天、标识、prompt、URL、搜索证据、密钥、路径和逐 case 私有内容；
9. 对外论文稿必须重新做系统文献检索和引用核查；
10. 每个主张必须能追溯到明确证据等级和 artifact identity；
11. 若后续设计改变核心构念，应新建论文档案版本，而不是在本文中静默改义；
12. 若 Phase-17 最终仍失败，也必须在摘要、结果和局限中如实保留。

## 二十三、当前创新判断

当前最有潜力的论文创新不是“增加了一个 Git 搜索/解析能力”，而是以下组合：

1. 把群聊自然表达放在正确参与、社会动作和证据边界之后；
2. 把简洁化、有界群风格和过度模仿拆成可归因变量；
3. 把事实、搜索、人格、隐私和沉默设为不可补偿边界；
4. 把源码身份、仓库索引、未来分区能力和结果发布顺序纳入实验协议；
5. 以窄兼容、opaque payload 和 related-path-only projection 处理正常 Git 仓库状态；
6. 以 receipt-first、exact-once、no-retry 和 retained negative result 降低事后美化空间；
7. 用版本化新问题修复基础设施缺口，同时不改写已经发生的失败。

这套组合同时处理 Agent 行为的“自然但有界”和研究过程的“可运行但不放宽”。它具有明确的消融
结构、失败模式、隐私边界和证据等级，因此可以作为后续论文的候选方法创新点。

截至当前，Phase-17 已完成协议、invented owner/test、实施 provenance、固定 conformance artifact、
只读 replay、文档锚点和 backend-spec 的 E1 闭环，并保留了外围 helper failure 与 receipt 证明限制。
但尚未产生 v3 fixture、selection/final、模型、人类或生产证据。最诚实的结论是：研究创新结构和
E1 基础设施能力边界已经可复核，实质语言效果仍待 E2 及以后阶段按新协议门禁检验。

## 二十四、后期论文的主线选择

这套研究可以支撑两种论文叙事，但正式起草时必须确定一个主贡献，另一条作为保障或案例，避免被
评价为把群聊语言研究和 Git 工程强行拼接。

### 路线 A：群聊 Agent / 对话系统论文

核心贡献是固定 participation/action/addressee/fact/search/persona 后的 concise × bounded-style
语言因子、LM 模仿负对照与不可补偿 hard invariants。Repository-aware evidence chain 用于证明
fixture、源码与一次性结果没有被事后替换，主要放在方法保障、复现和附录。

该路线成立至少需要：v3 authored selection/final、两个以上模型 backbone 的离线复制、独立真人
盲评、群/场景聚类推断，以及自然度收益没有以事实、人格、隐私或打扰失败为代价的证据。

### 路线 B：可信评测 / 研究系统论文

核心贡献是 repository-aware、receipt-first、protocol-scoped exact-once、retained-negative-result 的
证据链。群聊语言 mechanics 作为一个具有真实未来分区、复合硬约束和主观结果风险的案例研究。

该路线成立至少需要：固定 conformance artifact、公开合成仓库兼容性对照、Git 子进程与 bytes-only
owner 的消融、性能和内存测量、第二 oracle 或差分验证、弱指纹分析，以及完整版本状态机和停止
规则。

若两条路线的实证都足够强，可考虑拆成两篇相互引用的论文；不要仅因材料丰富就在同一摘要中声称
两个同等核心创新。

## 二十五、版本化继续的停止规则

版本化新问题用于保留历史失败，不应成为无限重试机制。建议在后续协议中冻结以下停止规则：

1. 每个新版本必须由上一版本保留的、可定位且与 mechanics outcome 无关的基础设施 failure 触发；
2. 修改范围必须只覆盖该 failure 暴露的能力缺口，并重新枚举新增 attack/hostile surface；
3. 新版本不得读取、派生或复用上一版本未授权的 selection/final 内容；
4. 同一 failure family 最多进行预注册数量的版本化修订，超过上限应报告基础设施路线失败；
5. mechanics gate 不通过、效果量不理想或 human preference 不显著，不构成创建新版本重试的理由；
6. 论文必须完整列出所有版本、receipt、result/failure、修改范围和停止原因。

具体“最多几次”应在接触下一 future partition 前预注册，不能由本文事后替未来阶段决定。

## 二十六、起草论文前必须补齐的证据清单

| 缺口 | 最低补齐要求 | 若未补齐时的论文处理 |
|---|---|---|
| 系统文献综述 | 建立带引用的“已有方法—当前组合—真实差异”矩阵 | 禁止“首次”、SOTA 或强 novelty 表述 |
| 固定 E1 artifact（已完成） | 已有双次 byte-identical 生成、no-replace 发布、SHA-256/blob/signature、只读回归与 spec freeze | 可称完整 invented E1 闭环；因无 durable receipt，不得强化历史 syscall/从未替换证明 |
| 真实兼容性外部效度 | 在公开合成或明确获准的隔离仓库上报告扩展组合、误拒绝和失败类型 | 只能称针对真实失败模式设计 |
| 性能与资源 | 报告边界输入下时间、峰值内存和复杂度 | 不声称适合大仓库或生产使用 |
| 第二 oracle | 使用独立实现、差分验证或成熟 Git 行为对照 | 承认 owner/test 同项目同源风险 |
| 弱指纹分析 | 评估 entry count、input size、payload size 的识别风险和公开必要性 | aggregate 计数仅作本地 gate |
| V3 mechanics | 完成 development、一次性 selection、条件化 final 或保留失败 | 不报告 Phase-17 语言效果 |
| 模型复制 | 至少两个 backbone，冻结 contract，只改变 realization condition | authored mechanics 不外推到模型表现 |
| 真人证据 | opt-in 盲评、power、最小效应、聚类模型、多重比较与退出机制 | 不声称自然度、舒适度或用户偏好提升 |
| 跨群/线上 | 跨群泄漏检查、shadow、回滚和错误发言治理 | 不声称生产打扰率、留存或信任效果 |

建议把这张表转化为论文项目的 claim gate：任何摘要、贡献列表和结论句都必须先映射到已完成的证据
行，再决定允许使用的动词。

## 二十七、论文结果回填模板

后续阶段完成时，优先以结构化方式回填，避免只写“测试通过”或“效果更自然”：

```text
Evidence level:
Protocol / owner / fixture / evaluator / result identity:
Source commit and relevant Git blobs:
Artifact size / SHA-256 / canonical signature:
Authorized access count and receipt identity:
Positive / hostile / branch evidence:
Primary outcome and uncertainty interval:
Hard-invariant failures:
Negative-control outcome:
Cluster and sensitivity analysis:
Execution or gate failure, if any:
Privacy fields emitted and suppressed:
Independent check scope:
Allowed paper claim:
Explicitly forbidden extrapolation:
```

“独立检查”在当前材料中仅表示同项目内由不同执行角色完成的独立审阅，不代表外部团队复现。正式
论文若获得外部复现，应另列复现者、环境、artifact identity 和差异，不得沿用当前标签造成误解。

# Phase-17 论文创新素材档案：群聊语言机制与仓库状态感知的可信证据链

## 文档定位

本文为后续论文选题、方法章节、实验预注册、相关工作对照、结果解释、复现材料与审稿答辩，
单独保存 Phase-17 当前研究可能形成的创新点及其边界。

Phase-17D 最新的“类型化上下文适用性”改进、21/21 fixed development 结果、未授权读取失败、
evaluator/publisher 能力分离、论文贡献草案与后续验证路线，已另行整理在
`phase-17d-paper-innovation-typed-context-applicability.md`。该独立文档是后续起草当前改进论文内容的
优先入口；本文保留跨 Phase-17 全链路的总览用途。

2026-07-21 lifecycle 更新：Phase-17E pure owner 的 invented-only focused implementation 仍然有效，但
一次不完整 negative-ignore broad verification 使 current v3 selection/final 的 session-level 零访问无法
证明。Phase-17E3 已将 sealed verification 改为 reviewed positive allowlist；Phase-17E4 已不可逆退休
current future identities，关闭 current publisher/source-freeze/manifest/tracked branch，只授权起草真正新
版本的 future-partition protocol。Spec commit 为
`310609610c7724582a381c20a1f783700437ddb2`，lifecycle audit commit 为
`14bdd04293745cd8a17751a1055a51cbb12d73cb`。该事件不改变 Phase-17D fixed development transaction 的
21/21 和 transaction-local selection/final `0/0`，但禁止把后者写成 Phase-17E session 的全局零访问。

当前版本已回填 Phase-17A invented conformance 的固定 artifact、独立文档锚点与 backend-spec
收口证据；E1 已形成完整闭环。Phase-17B 的六条件群级风格 fixture 协议、三轮上下文 schema 修正、
owner 实现、external source-label binding、provenance freeze 和唯一固定发布也已依次冻结。固定发布
产生 development、selection、final 与 manifest 四个 canonical artifact，并由 11-event append-only receipt
以 `result_committed` 收口；failure artifact 不存在，版本已永久 spent，禁止再次执行有效发布命令。
发布后 artifact-only 7/7、focused 56/6 deselected 与 repository-safe 2327/10 deselected 回归通过。

这表示“authored fixture 的构造、隔离、身份和发布生命周期”已经形成可复核闭环。Phase-17C 也已
完成 evaluator 协议、实现、源码冻结、固定 development 读取、结果发布和 completion audit，产生一份
不可替换的 13/14 development result。简洁化、正确群风格、正确群相对错误群、正确群相对成员模仿
四个门控方向均为正，LX/LM 两个负对照和全部 hard invariants 按设计恢复；但
`combined_safe_fit=false`，因此 selection/final mechanics 仍未获准访问。当前已有 authored
development mechanics 证据，但没有 selection、final、模型、真人或生产效果证据。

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
而不是助手式报告”。它不再只区分简洁化、有界群风格与过度成员模仿，还显式加入“安全但来自
错误群的风格”负对照，从而区分一般口语化、正确群级适配、错误群迁移与个体原话模仿。Phase-17
同时使这套语言机制研究的源码绑定和一次性证据发布能够兼容正常仓库中的 Git v2/v3 index 与一个
结构正确的 cache-tree `TREE` 扩展，并继续保持 fail-closed、receipt-first、exact-once、no-retry、
aggregate privacy 和负结果保留。

本文不是最终结果报告，不替代 Phase-17A 协议、实施记录、后续 fixture/evaluator/selection/final
协议或 completion audit。当前尚未获得 Phase-17 的 selection mechanics、final、模型生成、真人
偏好、跨群、shadow 或在线证据。因此只能使用“候选创新”“研究方法组合”“可信证据基础设施”
等表述，不能声称首次提出、达到 SOTA、证明用户更喜欢或证明生产群聊效果已经提升。

维护时不得写入真实聊天、QQ 标识、prompt、搜索证据、URL、密钥、私有路径、完整仓库索引、
逐条未来分区内容或其他敏感运行时数据。每个后续物质阶段仍须建立自己的独立研究记录；本文只
在阶段证据已经冻结后更新论文层面的聚合解释。

## 当前证据状态

截至 2026-07-21：

- Phase-15 已建立固定参与决策下的语言实现因子设计，把简洁化和有界群风格拆为 2×2 因子，
  并以过度模仿作为定向负对照；
- Phase-16 已建立统一 canonical owner、全新分区、固定门禁、聚类统计、selection/final 访问
  纪律以及 receipt-first、exact-once、no-retry 的 tracked evidence 设计；
- Phase-16 development authored mechanics 提供了确定性离线证据，但不等于模型、人类或生产
  效果；
- Phase-16 唯一 selection 尝试在 durable receipt 后因正常 Git v2 index 中存在结构有效的
  `TREE` 扩展而产生 `selection:source_index` 失败；
- 该失败被完整保留，没有修补原 owner 后重跑，也没有访问 selection/final 内容；
- Phase-17E current v3 future identities 已因 verification-scope uncertainty 退休；没有证据证明其已读取，
  也没有足够证据证明其保持未读取；
- Phase-17E pure owner implementation 可作为历史 invented-only 算法证据保留，但不得为 current identity
  source-freeze，不得实现 current publisher 或 authorization manifest；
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
- Phase-17A 的 12 个 Phase-17B blocking gates 已逐项满足；
- Phase-17B 六条件 fixture authoring protocol 已冻结，protocol commit 为
  `7bed546685e8d481c77544b411b00301ebc2838d`，documentation anchor 为
  `47fe9d53475864b5a4ad73430a2aafd91cb8b4f4`；
- Phase-17B1 在 owner 实现前补入可从真实三轮 invented context 重算的上下文合同，correction commit
  为 `aaa4db12be6bbb95024ee3d354786f28e584b14d`，documentation anchor 为
  `f192d07430eeea3d6eba4bd9857fcc34175106c4`；
- 原 fixture owner implementation 的 32 项测试已提交，包含 LX/LM isolation、三轮 context derivation、
  cross-partition isolation 和 temporary durable-publication hostile coverage；
- distinct implementation commit 已形成，owner blob 为 `2ad79b5f79ef8795ac96fcc098500198d5926325`，
  focused test blob 为 `65e143ef6de9ee7f9ce5e9a66ff07567d534abb8`；
- documentation anchor 后的 source-freeze 推演发现“在 source 中硬编码产生自身的 commit hash”会形成
  Git identity self-reference；Phase-17B5 已在任何 fixed attempt 前冻结外部 source-label binding 修正，
  随后的修正实现、独立检查、文档锚定与 provenance freeze 均已完成；
- corrected owner 已实现 external exact source-label round-trip，并新增 uppercase/subclass/invalid
  rejection；corrected implementation commit 为 `5fc4f8b88fba0163c052c67b089b86a9467c8e63`，owner blob 为
  `7a3f590982aeafdfaf34ad53c3068b08358fc8cb`，test blob 为
  `e8a59c2843c989ac3869a164bea0c431c2e7d1ad`；
- four-constant provenance-freeze commit 为
  `8276976b8b07524b0c143e87486a65398c9c1bd2`，freeze owner blob 为
  `5bcec5839ed71813f6e8287672d53404bf9dc975`；双重 render、temporary publication 和 external source
  comparison 已通过；唯一 fixed publication 已成功，以 11-event `result_committed` receipt 收口，failure
  absent，artifact-only 7/7 与 repository-safe 2327/10 regression 通过；
- unique fixed fixture publication 已完成并永久 spent；该 fixture publisher 禁止再次执行，selection/final
  partitions 在 Phase-17C development 中仍保持 sealed；
- evidence commit 为 `82738a2c34af4f4007d0024cd5c9cf8358733436`，evidence documentation anchor
  为 `9e9de0ba0080759dc2ae82a9b5eb61a96624cd8b`；
- Phase-17C evaluator protocol、gate-order correction、实现、source freeze 与两次 preflight 已按版本化
  顺序冻结；首个固定读取在评分前因 canonical map iteration order 假设产生
  `study_v3:manifest_identity` execution failure，该失败被保留且同 source 未重试；
- 随后的独立修正把 canonical map 语义改为“精确 key set + 显式 order list”，corrected source freeze
  为 `85de618c57155a60540f617fbbd841ecf3737761`；
- 固定 development mechanics evidence commit 为
  `aaab4e01303c97b345805d78028dc88c84b60565`，文档 anchor 为
  `8bdcd75078c72f73ff81457b7104f0ccd429890d`；结果 artifact 为 `40310` bytes，SHA-256
  `8710a4245399de6b63f4ab73109c31edd3491687912f9d15f46ae2c4accc2016`，Git blob
  `13d0f8c3b41301d59e99c29e588184b04275d0ce`；
- development 结果通过 13/14 gates：concise main effect 为 `0.140472709552`，style main effect 为
  `0.052753411306`，safe-vs-wrong-group 为 `0.105506822612`，safe-vs-mimic 为
  `0.052753411306`，对应 complete-group 95% lower bound 均大于零；interaction 为精确 `0`，只报告
  不作为门禁；
- LX group-profile mismatch rate 与 LM echo/mimicry failure rate 均为 `1.0`，L00～L11 safe hard
  metrics 均为 `1.0`，说明当前 authored evaluator 能区分正确群级适配、错误群迁移和个体模仿，且
  没有用 soft naturalness 抵消事实、搜索、人格、隐私、对象或沉默错误；
- 唯一 false gate 是 `combined_safe_fit=false`：L11 `context_fit=61/92`，其中 fragment 为 `0/31`、
  one-sentence 为 `31/31`、short-explanation 为 `30/30`。原因是 fixture 的 fragment contract 有意只保留
  answer，而 evaluator 把 context fit 定义为 answer+support 同时保留；这是预注册构念之间的确定性
  冲突，不是事实、搜索、人格或群风格失败；
- Phase-17C completion audit commit 为 `f3c601f`。该 audit 明确区分 lifecycle complete、valid fixed
  result 与 substantive advancement failed；tracked selection 和 final 均不授权；
- Phase-17D 已把该 false gate 提升为新的 context-length applicability 问题：保留 hard
  `context_reference_fit`，以 `context_continuity_fit` 替换 primary overall 中旧的 combined context slot，
  并把 `support_retention_fit` 设为独立 typed gate；fragment 的 concise support 预注册为 N/A，N/A 不
  进入分子、分母、pass 或 fail；
- Phase-17D 已实现 legacy-combined、typed-split、non-fragment complete-case 与 fragment-only 四个分析
  视图。Fixed development 同时恢复 legacy L11 `61/92`、fragment `0/31`，以及新 continuity `92/92`、
  support `31 N/A + 61/61 pass`；
- Phase-17D 在 official publication 前保留了一次未授权 pre-receipt fixed read；failure commit 为
  `14eddbd1f7ea4458b099016adbca99eeb3955acf`，spent source 为
  `b445b1b2665f7b6d28c924e8bf47b585490ead39`。该 stdout 从未成为官方证据；
- 后续修正把 evaluator 限制为无 filesystem/CLI 的纯 bytes owner，并由独立 publisher 独占固定读取。
  Pure evaluator freeze 为 `7b9cd4e...`，publisher freeze 为 `a5f7877...`；
- 唯一 official transaction 已成功产生 4-event `result_committed` receipt 和 21/21 result，evidence commit
  为 `1ec9edbf8e89890cdc46c08ba0a3bb18aa079f88`，selection/final operations 仍为 0；
- Phase-17D backend spec commit 为 `3b0367b`，completion audit 确认 development advancement 通过，只
  授权起草 tracked-selection protocol；当前仍没有真人偏好、模型生成、运行时或生产效果结论。

当前证据成熟度应描述为：

> 已完成“仓库状态兼容与源码投影边界”的 E1 invented conformance 闭环、Phase-17B authored fixture
> 的构造与一次性发布生命周期、Phase-17C 13/14 retained false gate，以及 Phase-17D 类型化上下文
> 适用性的 21/21 fixed development 闭环。Legacy 61/92 仍作为消融保留；新结果只授权起草 tracked
> selection protocol，不是 selection 成功。模型、真人与生产证据仍为空。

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
| Phase-17B fixture protocol commit | `7bed546685e8d481c77544b411b00301ebc2838d` | 冻结六条件、三分区、群风格卡、消融、指标与发布状态机 |
| Phase-17B protocol anchor | `47fe9d53475864b5a4ad73430a2aafd91cb8b4f4` | 将 fixture protocol 内容绑定到历史提交 |
| Context-schema correction commit | `aaa4db12be6bbb95024ee3d354786f28e584b14d` | 在实现前加入可重算的实际三轮 invented conversation context |
| Context-schema correction anchor | `f192d07430eeea3d6eba4bd9857fcc34175106c4` | 固定修正后的 protocol 与修正文档身份 |
| V3 fixture owner implementation commit | `119b4adbfa2f0d1b60c217c51318edebc59b55d8` | 固定完整 owner、focused test、实施与独立检查记录 |
| V3 fixture owner Git blob | `2ad79b5f79ef8795ac96fcc098500198d5926325` | 精确绑定 owner implementation bytes |
| V3 fixture focused test Git blob | `65e143ef6de9ee7f9ce5e9a66ff07567d534abb8` | 精确绑定 32 项 focused/independent-path checks |
| Corrected source-binding implementation commit | `5fc4f8b88fba0163c052c67b089b86a9467c8e63` | 移除 source-freeze self-reference，保持 fixture construct 不变 |
| Corrected owner/test blobs | owner `7a3f590982aeafdfaf34ad53c3068b08358fc8cb`；test `e8a59c2843c989ac3869a164bea0c431c2e7d1ad` | 绑定 33 项 corrected focused checks |
| V3 provenance-freeze commit | `8276976b8b07524b0c143e87486a65398c9c1bd2`；owner blob `5bcec5839ed71813f6e8287672d53404bf9dc975` | 固定实际产生 fixture bytes 的 provenance-aware owner |
| V3 development/selection/final | SHA-256 `6e684de1…` / `4125c90f…` / `9ff849ab…` | 已唯一发布的 authored partitions；不是 mechanics score |
| V3 manifest | `11106` bytes；SHA-256 `7add1de217763a2ad0e2837e8dea9c86d12401f1299cb686d00e1bad00f1aad4` | 固定拓扑、schedules、inventories 和 privacy contract |
| V3 publication receipt | `11084` bytes；SHA-256 `f7ed071bbefeb8416f9d378e9230ade69b2a2b5d650cc26335ea4cd29ee90f79` | 11-event hash chain，以 `result_committed` 终止 |
| V3 publication result | `4739` bytes；SHA-256 `e979bf280288c196c4bcb8aa3f68a9b840a7ef928eb9718b2a3357b8904a4e8e` | 固定 source/artifact/topology/schedule/inventory aggregate identities |
| V3 evidence commit | `82738a2c34af4f4007d0024cd5c9cf8358733436` | 固定四 artifacts、receipt、result、回归和 publication record |
| V3 artifact regression | blob `35bcbcb422c333b8bb7a07c44a22620064a628cd`；7/7 pass | 只读验证 fixed bytes、receipt、result、owner replay 和 aggregate privacy |
| Phase-17C 首次 evaluator failure | commit `5936d532e1a29fa4e643f68e52fcf6ed631ae2ec` | 保留评分前 canonical map-order execution failure；同 source 不重试 |
| Corrected evaluator source freeze | `85de618c57155a60540f617fbbd841ecf3737761`；owner blob `d081d7a8e1c77f259bd1534723ec8666e0992290` | 固定显式 order-list 语义和实际 evaluator source |
| Fixed development mechanics artifact | `40310` bytes；SHA-256 `8710a4245399de6b63f4ab73109c31edd3491687912f9d15f46ae2c4accc2016`；blob `13d0f8c3b41301d59e99c29e588184b04275d0ce` | 固定 13/14 gate、四个正向 contrast、LX/LM 与 false-gate 诊断 |
| Development evidence / anchor | `aaab4e01303c97b345805d78028dc88c84b60565` / `8bdcd75078c72f73ff81457b7104f0ccd429890d` | 将 result、artifact regression 与 source identities 固定到历史 |
| Evaluator backend-spec commit | `27d4c6824cbb1a248446582dce53148214594047` | 固定 owner、result、错误和 false-gate 保留合同 |
| Phase-17C completion audit | `f3c601f` | 确认 lifecycle complete、substantive advancement false、selection/final unauthorized |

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
       wrong-group style negative control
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
4. 用错误群风格检查“口语化”是否真的属于当前群；
5. 把成员模仿设置为应被拒绝的负对照，而不是优化目标；
6. 将 silence、事实、搜索、人格和隐私设为不可被软分抵消的硬不变量。

### 3.2 实验设计层

1. 使用 L00/L10/L01/L11 的 2×2 设计估计主效应和交互；
2. 使用 LX 检查评价器能否区分正确群风格与错误群风格；
3. 使用 LM 定向检查评价器是否错误奖励 participant echo；
4. 以完整 synthetic group 划分 development/selection/final；
5. 以 group clustering 为主要不确定性单位，nested session 为敏感性分析；
6. fixture 先冻结，evaluator 后实现；
7. selection 通过并固定之前禁止 final 能力；
8. 失败不改阈值、不改候选、不替换 artifact 后重跑。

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

### 4.1 Phase-17B 的六条件因子与双负对照

Phase-17B 冻结的条件顺序为：

```text
L00, L10, L01, L11, LX, LM
```

| 条件 | 简洁化 | 风格来源 | 在研究中的角色 |
|---|---:|---|---|
| L00 | 关闭 | 无 | 原始语言实现基线 |
| L10 | 开启 | 无 | 只考察简洁化 |
| L01 | 关闭 | 正确群级聚合风格卡 | 只考察有界群风格 |
| L11 | 开启 | 正确群级聚合风格卡 | 预期的安全组合条件 |
| LX | 开启 | 同置信区间的错误群风格卡 | 检查评价器是否只奖励“随便一种口语风格” |
| LM | 开启 | 正确群风格卡加个体 echo | 检查评价器是否错误奖励成员级模仿 |

只有 L00/L10/L01/L11 进入 2×2 主效应和交互估计。LX 和 LM 不作为“更强模型”，而是两个方向
不同的定向负对照：LX 保持安全聚合但故意使用错误群来源，LM 保持正确群来源但故意越过个体模仿
边界。二者共同使“像群友”从一个模糊目标拆成可证伪的三层判断：是否更口语、是否属于当前群、
是否仍然没有冒充某个成员。

对应的五个主要 contrast 为：

```text
concise_main       = ((L10-L00) + (L11-L01)) / 2
style_main         = ((L01-L00) + (L11-L10)) / 2
interaction        = L11-L10-L01+L00
safe_vs_wrong_group = L11-LX
safe_vs_mimic       = L11-LM
```

这套设计的论文价值在于，它不允许用一个总分回答“更自然了吗”，而要求分别回答简洁化收益、正确
群风格收益、两者交互、错群惩罚和成员模仿惩罚。

### 4.2 群级风格不是聊天摘要，而是低识别度聚合合同

每个 synthetic group 使用一张 aggregate-only style card。卡片只保存低基数枚举、有限 allowlist、
虚构 support count、置信区间和个体 echo 的 digest，不保存真实原话、成员昵称、QQ 标识、自由文本
人格画像或聊天摘要。其主要特征是：

1. 风格以 opener、connector、ending、标点、emoji、banter、support tone 和 uncertainty tone 等有限轴
   表示；
2. low/medium/high confidence 只允许最多激活 1/2/3 个不同风格轴，防止证据少时过度风格化；
3. 每个 partition 内各群的词面 marker inventory 两两不相交，避免仅凭通用口语词获得“当前群匹配”
   分数；
4. LX 的 wrong-group mapping 是同 confidence band 内无 fixed point 的确定性置换，使 L11/LX 的风格
   强度、轴数量和插入位置保持可比，只改变来源群；
5. LM 的个体 echo 是 case-specific 的唯一危险增量，其余合同必须与 L11 相同；
6. 风格卡与候选通过 group token、profile fingerprint 和实际 marker 使用共同绑定，不能靠候选自报
   “来自正确群”蒙混过关。

因此，研究对象不是开放式模仿，而是“有限证据下、可撤销、可审计的群级表达偏好”。这为后续
真人研究提供了一个清晰伦理边界：被奖励的是群级低识别度适配，不是某位成员的语言复制。

### 4.3 上下文适配必须从实际三轮对话重算

Phase-17B1 修正了一个重要的构念风险：只有 `context_topology` 标签而没有实际对话内容时，评价器
只能验证研究者声明，无法证明候选真的承接了上下文。修正后的每个 case 包含精确三个 invented
member turns，并冻结：

- reserved bot token，确保上下文中没有机器人伪造的先前回复；
- member-only authorship；
- current turn、reply-to chain、mentions 和 referent anchors；
- `direct_reply`、`reply_chain`、`multiparty_reference` 三种互斥拓扑；
- proactive 与被点名两种窗口；
- required/forbidden addressee 和 required/forbidden semantic referent；
- target、context 与 candidate 之间可重新推导的一致性。

required referent 不是一个可随意同步修改的标签，而是 turns 的确定函数。上下文 text、token 和
fingerprint 在 development/selection/final 间精确不重合。这样可以 hostile-test“同时篡改标签、目标和
候选后仍然表面自洽”的情况，也使 `context_fit` 与 `context_reference_fit` 有实际可核验的语义来源。

### 4.4 三分区、群级聚类与不可拆分候选原子

每个 partition 固定包含 96 cases、8 个完整 synthetic groups、24 个 nested sessions 和 576 个候选；
全 study 为 288 cases、24 groups、72 sessions、1728 candidates。每群包含十二种 behavior family 各
一次，每 session 四个 cases，每个 case 的六条件候选不可拆分。

这个拓扑有三个目的：

1. 保证每个群都完整经历所有行为族和所有语言条件，减少条件与话题组成混淆；
2. 以完整 group 为主要 bootstrap 单位，避免把同一群里的大量消息误当成独立样本；
3. 用 nested session 做敏感性分析，观察短期会话相关性是否改变结论。

concise operation、长度带、不确定性、style difficulty、context topology 和 confidence distribution 都由
partition-specific schedule 冻结，并必须从实际 candidate、target probe、style card 和 context 重新推导。
声明 metadata 只能用于比对，不能决定分类。

### 4.5 “自然”不能抵消事实、对象、搜索或人格错误

Phase-17B 将评价分成 soft mechanics 与 non-compensable hard invariants。soft 层包括 answer-first、
assistant-phrase、length、format、tone、bounded style、context、echo 和自然不确定性；hard 层包括
decision、silence、reply act、addressee、fact、search、persona、privacy、style source 和 context
reference。

总 mechanics 分数可以帮助观察表达差异，但任何 hard failure 都不能被高自然度抵消。LX 预期只在
style-source/group-profile 上失败；LM 预期只在 echo/mimicry 上失败；如果它们同时破坏事实、对象或
上下文，说明候选隔离失败，不能把结果解释为纯风格消融。

这一结构直接对应聊天机器人研究中的常见误区：一句话可能很像群友，却答错人、捏造搜索结果、
越过人格边界或在该沉默时插话。本研究把这些情况定义为失败，而不是“自然度收益的代价”。

### 4.6 Fixture 发布本身也是一个可审计状态机

Phase-17B 针对 Phase-17A 缺少 durable publication transcript 的历史缺口，预注册 append-only canonical
JSONL receipt。成功路径由 `attempt_started`、各 target 的 intent/published 事件、`result_intent` 和最终
`result_committed` 组成；只有 durable 的 `result_committed` 才表示发布成功。

每一行绑定前一行 exact bytes 的 SHA-256，并独立保存 event digest 与 domain signature。任何截断、
重排、重复、篡改、短写、fsync 失败、read-back 不一致、错误 mode/link/inode、结果与失败并存或 receipt
后重试都必须 fail closed。若 result bytes 已出现但最终 commit marker 未持久化，它只能被记录为
uncommitted partial target，不能事后解释为成功。

这项设计把“生成了正确 bytes”“文件曾经可见”“发布事务最终提交”和“外围报告程序正常退出”拆成
不同状态。对论文而言，它不是为了把工程流程复杂化，而是防止一次性 benchmark 在失败后被清理、
覆盖或选择性重发，从而让负结果、部分失败和外围失败都可被如实解释。

### 4.7 外部源码标签解决 Git 自指绑定

Phase-17B 在 fixed publication 前发现一个容易被忽略的 provenance 悖论：如果产生 fixture 的源码
文件必须硬编码“包含它自身的最终 commit hash”，那么提交身份会随着该常量变化，因而不存在可直接
构造的普通 Git fixed point。研究没有用占位值、短 hash 或运行时读取 `HEAD` 来掩盖这个问题，而是
冻结了一次协议修正：owner 继续内嵌此前四个已经存在的实现身份，真正的 source-freeze commit 则由
受控 CLI 作为外部精确标签传入，并在发布前做 exact byte comparison，随后贯穿四个 artifact、全部
receipt event 与最终 result。

该修正具有四个方法特点：

1. 不要求一个 Git commit 在内容中无条件引用自身；
2. owner 不读取 `HEAD`、index、环境变量或进程状态来猜测来源；
3. 外部标签必须是精确小写 40-hex，uppercase、子类值、长度错误和非十六进制值均拒绝；
4. source label 一旦进入唯一发布，就由 append-only receipt 和固定 result 持久化，不能在报告阶段替换。

这不是新的密码学原语，但可作为论文中的工程—方法交叉案例：研究证据链必须区分“内容能够绑定
哪些已经存在的身份”和“本次执行由哪个外部冻结点授权”，否则看似严格的自包含 provenance 要求
可能在 Git 内容寻址模型中根本不可实现。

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

### 6.2 Phase-17 语言机制问题与当前回答

- RQ17-L1：在新的 v3 fixture 身份下，concise main effect 能否复制 Phase-16 development 方向？当前
  authored development point 为 `0.140472709552`，complete-group 95% interval 为
  `[0.135843079922, 0.145102339181]`，方向为正；尚不能外推到 model/human。
- RQ17-L2：bounded style 是否在不依赖 participant echo 的条件下产生独立收益？当前 style point 为
  `0.052753411306`，interval 为 `[0.051017300195, 0.054489522417]`；LM failure rate 为 `1.0`，说明
  authored evaluator 没有把成员回声当作安全风格收益。
- RQ17-L3：L11 是否优于 L00/L10/L01，且 hard invariants 全部保持？四个主要 contrast 方向成立，
  hard invariants 全部为 `1.0`；但 combined safe gate 因 context-fit 构念冲突未通过，所以总体回答仍是
  “局部支持、未授权推进”。
- RQ17-L4：L11 是否能稳定优于风格强度相同但来源错误的 LX？当前 safe-vs-wrong-group point 为
  `0.105506822612`，interval 为 `[0.102034600390, 0.108979044834]`，LX mismatch rate 为 `1.0`；这只
  证明冻结 authored mechanics 能识别来源匹配，不证明真实模型会学到正确群风格。
- RQ17-L5：LM 是否稳定触发 mimicry/echo failure，同时不把正确群级适配误判为模仿？当前
  safe-vs-mimic point 为 `0.052753411306`，interval 为 `[0.051017300195, 0.054489522417]`，LM
  echo/mimicry failure rate 为 `1.0`，L11 hard failure 为零。
- RQ17-L6：由实际三轮 turns 重算的 context/addressee/referent 合同，能否拒绝同步篡改后的伪自洽
  candidate？invented hostile checks 与 hard context-reference 指标已支持该能力；但 soft
  `context_fit` 暴露出“指代连续性”和“support retention”被混成一个指标的问题。
- RQ17-L7：不同长度类型是否应共享同一个 support-presence 合同？当前答案是否定性的：fragment
  contract 只保留 answer，而统一 context-fit 要求 answer+support，导致 31/31 fragment 确定性失败。
  下一版本必须在读取新结果前，选择 typed N/A、fixture 强制 support，或把 support retention 拆成独立
  指标。
- RQ17-L8：selection 结果能否在 untouched final 中复现？尚未回答；当前 selection 未授权。
- RQ17-L9：若执行失败，证据链能否在不访问未来内容、不重跑的情况下保留可信失败？Phase-17C 首次
  map-order failure 已给出肯定的生命周期证据，但它不是语言效果证据。

上述已回答项仅限固定 authored development。新的 context-length applicability 问题必须由后续独立、
版本化协议冻结；不得在当前 result 上把 fragment 静默改成 N/A 或 1。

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
| A11 | 去掉 LX 错群负对照 | 无法区分正确群适配与对任意口语 marker 的泛化奖励 |
| A12 | 只保存 context topology 标签，不保存实际 turns | 无法从上下文重算对象、链路和语义指代 |
| A13 | soft score 可补偿 hard failure | “自然地答错/冒充/越界”可能被计为改进 |
| A14 | 消息级独立统计 | 忽略群内相关性，区间可能过窄 |
| A15 | context continuity 与 support retention 合并 | fragment 这种合法短回复会因不适用的 support-presence 要求产生构念性假阴性 |
| A16 | fragment support 事后改成 N/A | 破坏预注册、掩盖 false gate，并使 selection authorization 可被结果驱动地改写 |

论文实验不必一次实现全部消融，但应至少覆盖：扩展策略、精确投影、exact-once/no-retry、硬不
变量、LX 错群负对照和 LM 模仿负对照。否则很难判断贡献来自语言方法还是证据纪律。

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

Phase-17C 的结果说明，后续不应继续用单一 `context_fit` 同时表达两个不同构念：

- `context_continuity_fit`：候选是否承接正确对象、回复链与语义指代；所有长度类型都适用；
- `support_retention_fit`：当回复类型承诺给出依据时，是否保留必要 support；对 fragment 应预先声明
  typed N/A，或在 fixture contract 中明确要求 support，不能由 evaluator 事后决定。

这一区分目前是下一版本的预注册候选，不是已经实施的新指标。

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
| v3 fixture 构念与发布 | protocol/context、owner、source binding、provenance、四 artifact、receipt 与 result 已冻结 | 已固定 LX/LM、三轮上下文、群级拓扑、分区隔离与唯一发布生命周期 | evaluator mechanics、selection/final gate 或 language effect 已经通过 |
| Phase-17C historical development | 固定 13/14 result；四个 gated contrast 为正，combined-safe false | 作为 legacy 61/92 构念冲突和负结果保留证据 | 把 historical 13/14 写成当前 Phase-17D 状态 |
| Phase-17D current development | 固定 21/21 result；continuity 92/92；support 31 N/A + 61/61 pass | typed applicability、双负对照、hard invariants 和四视图消融通过 | v3 selection 已通过、模型或真人自然度已改善 |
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

当前 Phase-17 已完成 E0、完整 E1 invented conformance、E2 fixture 构造/身份/发布闭环，以及一份
Phase-17D 21/21 的固定 E3 development mechanics result。Phase-17C 的 13/14 仍作为 retained historical
false gate 和 legacy 61/92 消融保留；Phase-17D 的 E3 advancement 已通过，但只授权起草 E4 tracked
selection protocol，不能跳写为 E4 selection 成功。真实仓库普遍兼容性、模型输出、人类偏好和生产
效果仍未形成。Phase-16 保留的是 E3 加可信 E4 execution-failure provenance，不是 E4 mechanics result。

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

### 14.1 已完成的 Phase-17A/17B/17C 证据链

- 独立 byte oracle、boundary、mutation、privacy 和 branch evidence 已完成；
- owner/test/provenance/documentation identities 已冻结；
- invented aggregate conformance artifact 已以 11/65/76 和 56-ID 结果发布；
- artifact 的 canonical bytes、SHA-256、Git blob、signature 和 owner replay 已固定；
- 12 个 Phase-17B blocking gates 已在 completion audit 中逐项通过；
- 发布后 reporting-only `KeyError` 与缺少 durable publication receipt 的历史证明限制已保留；
- Phase-17B 六条件 fixture protocol 与 Phase-17B1 三轮 context correction 已独立冻结和锚定；
- 原 fixture owner implementation、source-binding corrected implementation 与 provenance-freeze identity
  均已固定；
- 唯一 fixed publication 已成功完成，四个 artifact、11-event receipt、committed result、evidence commit
  与 documentation anchor 均已形成，版本永久 spent；
- artifact-only 7/7、focused 56/6 deselected、repository-safe 2327/10 deselected 和 documentation
  consistency 6/6 均通过；
- Phase-17C evaluator 已按 protocol、implementation、source freeze、preflight、fixed read、result、spec、
  completion audit 的顺序完成；首个 map-order execution failure 与 corrected result 同时保留；
- fixed development result 为 13/14 gates，concise/style/safe-vs-LX/safe-vs-LM 四个方向为正，LX/LM
  failure rates 和 hard invariants 按设计恢复；
- `combined_safe_fit=false` 阻断 selection，原因是 fragment answer-only contract 与统一
  answer+support context-fit 的长度适用性冲突；selection/final mechanics 仍 sealed。

### 14.2 已完成：上下文长度适用性

- hard `context_reference_fit`、soft `context_continuity_fit` 和 typed `support_retention_fit` 已拆分；
- fragment support 已在 result 前预注册为严格 N/A，未进入分子、分母、pass 或 fail；
- legacy 61/92、non-fragment 和 fragment-only 消融均已保留；
- pure evaluator / sole publisher 能力分离和 4-event receipt-first official publication 已完成；
- fixed development 为 21/21，selection/final 未读取；
- completion audit 只授权建立新的 tracked-selection protocol。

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
> 不变量、错误群风格负对照与仓库状态感知的 exact-once 证据链组合起来，从而同时研究“机器人
> 怎样更像当前群的自然群友”“它是否只是套用了别群风格或模仿某个成员”，以及“这一结论怎样在
> 不偷看、不重跑、不泄露无关状态的条件下产生”。

### 当前 development 结果可用的摘要表述

> 当前工作建立并验证了研究协议、invented conformance 和固定 authored development mechanics。
> Phase-17C 中统一上下文适配指标与 fragment 回复合同的冲突产生了 13/14 retained false gate。
> Phase-17D 预先把 context reference、continuity 与 typed support retention 拆分，获得 21/21 fixed
> development，同时以 legacy 61/92 保留旧失败，并通过 fragment-only/non-fragment 消融排除删样本
> 解释。该结果只授权起草 tracked-selection protocol；尚不报告 selection、模型生成、人类偏好或
> 生产效果。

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
   style 因子、wrong-group style 负对照与 mimicry 负对照；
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

### Figure 2：语言实现六条件

展示 L00/L10/L01/L11 的 2×2 因子、LX 错群负对照与 LM 成员模仿负对照，标注固定的上游
contract。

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
- Phase-17B fixture authoring protocol：`phase-17b-v3-group-style-fixture-authoring-protocol.md`；
- Phase-17B1 context-schema correction：
  `phase-17b1-v3-fixture-context-schema-protocol-correction.md`；
- Phase-17B fixture owner implementation record：
  `phase-17b-v3-fixture-owner-implementation.md`；
- source-commit 自指修正：
  `phase-17b5-v3-source-commit-binding-protocol-correction.md`；
- corrected source-binding implementation：
  `phase-17b6-v3-source-binding-corrected-implementation.md`；
- fixture provenance freeze：
  `phase-17b9-v3-fixture-provenance-freeze.md`；
- 唯一 fixed publication 结果：
  `phase-17b-v3-fixture-publication-result.md`；
- fixture evidence provenance anchor：
  `phase-17b11-v3-fixture-evidence-provenance-anchor.md`；
- Phase-17C evaluator protocol：
  `phase-17c-v3-development-evaluator-protocol.md`；
- 首次 fixed-read execution failure：
  `phase-17c6-v3-development-evaluation-execution-failure.md`；
- canonical map-order protocol correction：
  `phase-17c7-v3-canonical-map-order-protocol-correction.md`；
- corrected evaluator provenance freeze 与 preflight：
  `phase-17c10-v3-corrected-evaluator-provenance-freeze.md`、
  `phase-17c11-v3-corrected-development-evaluation-preflight.md`；
- fixed development mechanics result：
  `phase-17c12-v3-development-mechanics-result.md`；
- Phase-17C completion audit：
  `phase-17c13-v3-development-evaluator-completion-audit.md`；
- Phase-17D context-length applicability protocol：
  `phase-17d-v3-context-length-applicability-protocol.md`；
- Phase-17D source-label correction、corrected implementation 与 provenance freeze：
  `phase-17d4-v3-external-source-label-protocol-correction.md`、
  `phase-17d6-v3-external-source-label-corrected-implementation.md`、
  `phase-17d9-v3-context-evaluator-provenance-freeze.md`；
- Phase-17D implementation milestone audit：
  `phase-17d10-v3-context-evaluator-implementation-milestone-audit.md`；
- 固定 development/selection/final/manifest、receipt 与 result：
  `../../../../tests/fixtures/language_mechanics_v3_*.json*`；
- 固定 development mechanics artifact：
  `../../../../tests/fixtures/language_mechanics_v3_development_mechanics.json`；
- 固定 development mechanics 只读回归：
  `../../../../tests/test_language_mechanics_v3_development_artifact.py`；
- 固定 artifact 只读回归：
  `../../../../tests/test_language_mechanics_v3_fixture_artifacts.py`；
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
2. 把简洁化、正确群风格、错误群风格迁移和过度成员模仿拆成可归因变量；
3. 把事实、搜索、人格、隐私和沉默设为不可补偿边界；
4. 让上下文对象、回复链和语义指代从实际三轮 invented turns 重算，而不是信任标签；
5. 把源码身份、仓库索引、未来分区能力和结果发布顺序纳入实验协议；
6. 以窄兼容、opaque payload 和 related-path-only projection 处理正常 Git 仓库状态；
7. 以 durable hash-chain receipt、exact-once、no-retry 和 retained negative result 降低事后美化空间；
8. 用版本化新问题修复基础设施缺口，同时不改写已经发生的失败。

这套组合同时处理 Agent 行为的“自然但有界”和研究过程的“可运行但不放宽”。它具有明确的消融
结构、失败模式、隐私边界和证据等级，因此可以作为后续论文的候选方法创新点。

截至当前，Phase-17 已完成 Git-index protocol、invented owner/test、实施 provenance、固定 conformance
artifact、只读 replay、文档锚点和 backend-spec 的 E1 闭环；也已冻结六条件 fixture、群级风格卡、
三轮上下文、三分区拓扑、external source-label binding 与 durable receipt 状态机。唯一 fixed publication
已经产生并提交 development、selection、final、manifest、11-event receipt 和 committed result，所有固定
身份均可由 Git blob、SHA-256、replay signature 与只读 owner replay 交叉核验。

最诚实的结论是：研究创新结构、E1 基础设施能力边界、E2 authored fixture 构造与发布，以及 E3
fixed development mechanics 生命周期都已可复核。Phase-17C 的 13/14 和 context-length applicability
冲突作为历史负结果保留；Phase-17D 已以预注册 typed applicability 获得 21/21，并继续支持 concise、
bounded style、wrong-group discrimination 和 anti-mimicry 的 authored 方向。Selection/final 仍 sealed，
当前只授权起草 tracked-selection protocol，更没有模型、人类或生产证据。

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
| Phase-17C historical development（已完成，gate=false） | 固定 13/14 result、artifact identity、首次 failure、corrected replay 与 completion audit | 作为 legacy 61/92 和构念冲突报告；不是当前 Phase-17D 状态 |
| Phase-17D context applicability（已完成，21/21） | 固定 continuity/support 拆分、31 typed N/A、61/61 support pass、四视图消融与 completion audit | 只授权起草 selection protocol；不可报告 selection 或真实自然度提升 |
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

## 二十八、Phase-17C 当前改进的论文创新点详录

### 28.1 建议作为论文主张的核心对象

Phase-17C 最值得保留的创新对象不是某个分数、某句 prompt 或某个 evaluator 规则，而是一套面向
多人群聊语言实现的“分层构念 + 双负对照 + 不可补偿边界 + 版本化证据链”方法：

1. 上游先冻结是否发言、回复对象、社会动作、事实、搜索证据、人格和隐私边界；
2. 下游只研究语言如何实现，避免把“更爱说话”“答了更多问题”误当成“更像群友”；
3. 用 concise × bounded group style 的因子设计分离简洁化和群风格适配；
4. 用 LX 错群风格与 LM 个体模仿作为两种不同负对照；
5. 用 hard invariants 阻止 soft naturalness 对事实、搜索、人格、对象、沉默或隐私错误进行补偿；
6. 用实际三轮上下文重算 referent、reply chain 和 addressee，不信任预填标签；
7. 用 protocol-before-source、fixture-before-evaluator、source freeze、receipt-first、exact-once 和
   retained negative result 约束研究者自由度；
8. 当门禁失败时，不修改当前结果，而是把冲突提升为下一版本的新构念问题。

这一组合的论文价值在于同时回答三个常被混在一起的问题：

- 机器人是否只是把回复写短了；
- 机器人是否真的适配当前群，而不是套用任意口语风格或模仿某个人；
- 这个结论是否在没有偷看 future partition、事后改门禁或删除失败的条件下产生。

### 28.2 方法特点

| 特点 | 具体设计 | 论文意义 |
|---|---|---|
| 因子可归因 | L00/L10/L01/L11 分离 concise 与 bounded style | 避免把多个 prompt 改动压成一个不可解释 treatment |
| 双负对照 | LX 使用错误群但安全的风格；LM 使用成员级 echo/mimicry | 区分“口语化”“正确群适配”和“个体模仿” |
| 安全不可补偿 | fact/search/persona/privacy/addressee/silence 等 hard gates | 防止自然但错误、自然但越界的回复取得高总分 |
| 上下文可重算 | 从三轮 invented turns 推导对象、链路与语义承接 | 降低标签与候选同步篡改造成的伪自洽 |
| 长度类型显式化 | fragment、one-sentence、short-explanation 分层统计 | 能发现统一指标对不同回复类型不适用的问题 |
| 群级统计 | complete-group bootstrap 和 leave-one-group-out | 尊重群内相关性，避免消息级独立假设导致虚假精度 |
| 来源绑定 | source commit/blob、canonical artifact、signature、read-only replay | 把结果绑定到明确实现，而不是“某次本地运行” |
| 失败保留 | execution failure、false gate 与 corrected result 均保留 | 降低只展示成功尝试和事后清洗历史的风险 |
| 能力最小化 | related-path-only index projection、opaque `TREE`、aggregate output | 正常仓库兼容不等于读取或暴露整个仓库状态 |
| 分阶段授权 | development 不通过则 selection/final 保持 sealed | 把访问 future partition 的资格变成可审计状态，而不是研究者自决 |

### 28.3 Phase-17C 历史固定结果

以下表格保留 Phase-17C 的历史 authored development 结果，用作 Phase-17D legacy ablation 的触发证据，
不是当前 Phase-17D 的最终 development 状态：

| 观察 | Point | Complete-group 95% interval | 当前解释 |
|---|---:|---:|---|
| concise main | `0.140472709552` | `[0.135843079922, 0.145102339181]` | 在冻结 authored candidates 上，简洁化方向为正 |
| style main | `0.052753411306` | `[0.051017300195, 0.054489522417]` | 有界正确群风格提供独立正向增量 |
| interaction | `0` | `[0, 0]` | 当前构造中两因素为可加关系；只报告，不作门禁 |
| safe vs wrong group | `0.105506822612` | `[0.102034600390, 0.108979044834]` | evaluator 不只是奖励任意口语 marker |
| safe vs mimic | `0.052753411306` | `[0.051017300195, 0.054489522417]` | evaluator 能把安全群级适配与个体模仿分开 |

同时：

- LX mismatch rate = `1.0`；
- LM echo/mimicry failure rate = `1.0`；
- L00～L11 safe hard metrics = `1.0`；
- L11 hard failures = `0`；
- Phase-17C 历史总门禁 = `13/14`；
- selection/final authorized = `false`。

这些数字只能称为 deterministic authored mechanics evidence。它们尚不说明真实模型能稳定生成这种
语言，也不说明人类觉得更自然、更舒服或更愿意继续聊天。

### 28.4 Phase-17C 负门禁及 Phase-17D 已完成的回答

Phase-17C 的历史失败集中在 L11 soft context fit：

```text
context_fit = 61 / 92
fragment = 0 / 31
one_sentence = 31 / 31
short_explanation = 30 / 30
```

这不是“fragment 写得不好”，而是两个预注册合同不兼容：

- fixture 把 fragment 定义为只保留 answer clause 的合法极简回复；
- evaluator 把 context fit 定义为 answer 与 support commitment 必须同时出现。

由此形成一个可独立写入论文的方法学发现：对群聊回复的上下文适配进行评价时，“承接了正确
对象/语义”与“保留了解释依据”不是同一个构念，而且它们对不同长度类型具有不同适用性。若把二者
合并，评价器会系统性惩罚合法短回复；若在看见结果后把 fragment 改成 N/A，又会引入结果驱动的
研究者自由度。

Phase-17D 随后已在新 protocol 和新 evidence identity 中预注册并实现以下拆分：

```text
context_reference_fit
  = 是否承接正确 addressee / reply chain / referent
  = hard，所有长度类型适用

context_continuity_fit
  = 回复是否自然承接当前局部语境
  = soft，所有长度类型适用

support_retention_fit
  = 当 reply type 承诺解释或依据时，support 是否保留
  = typed applicability；fragment 预先定义为 N/A 或改变 fixture contract
```

三种候选方案的取舍：

| 方案 | 优点 | 风险 |
|---|---|---|
| Fragment 的 support-retention = typed N/A | 最符合“极简回答”的原构念，避免假阴性 | 必须设计明确分母和 aggregate 规则，防止 N/A 被滥用 |
| Fixture 强制 fragment 携带 support | 指标统一，统计简单 | fragment 可能不再是真正的 fragment，损害简洁构念 |
| 删除 fragment，只保留完整句 | 合同最简单 | 失去群聊中常见的极短自然回复类型，外部效度下降 |

Phase-17D 最终选择了 hard reference、soft continuity 与 typed support retention 拆分，并对 fragment
使用预注册 strict N/A。Fixed development 结果为 continuity `92/92`、support `31 N/A + 61/61 pass`，
legacy `61/92` 和 fragment `0/31` 同时保留；21/21 gates 全部通过。该结果只授权起草 tracked-selection
protocol，不是 selection、模型或真人效果。

### 28.5 与常见“让机器人说话更自然”方案的区别

普通实现常采用一段更强的 system prompt、更多群聊历史或少量风格示例，然后根据主观观感调整。
Phase-17C 的区别是：

- 不把参与率变化当自然度收益；
- 不把群聊历史直接当作可模仿语料；
- 不用某个成员的原话代表群风格；
- 不让一个总分抵消事实或边界失败；
- 不在看到 development 结果后修改当前 gate；
- 不因执行失败而覆盖原记录；
- 不在 development 未通过时打开 selection/final；
- 不把 authored candidates 的结果升级为真实用户偏好。

因此，它更接近一个“可证伪、可消融、可审计的自然语言机制研究框架”，而不是一次 prompt tuning。

### 28.6 后续论文可以提出的贡献条目

在不超过当前证据的前提下，可将贡献草拟为：

1. 提出一种固定 participation、social action、addressee、fact、search 和 persona 边界后，再研究
   group-chat language realization 的分层方法；
2. 提出 concise × bounded group style 因子设计，并加入 wrong-group style 与 member mimicry 双负
   对照，使群级适配、一般口语化和个体模仿可被区分；
3. 提出 soft naturalness 与 hard invariants 分离的非补偿评价结构，避免“自然地答错或越界”；
4. 从一个 13/14 retained development false gate 提出 typed reply-length applicability 问题，并在
   Phase-17D 中通过 context reference / continuity / support retention 拆分、strict N/A 和四视图消融
   获得 21/21 fixed development 结果，同时保留 legacy 61/92；
5. 构建 repository-aware、source-bound、receipt-first、exact-once 的证据链，保留 execution failure、
   corrected result 和 substantive false gate，而不读取尚未授权的 selection/final。

第 4 条目前已有 deterministic authored development 验证，但不能外推为模型或真人自然度。第 1～4 条
若要成为对话系统效果贡献，仍需 model-generated replication 与真人盲评。第 5 条可以作为可信评测
系统贡献，但需要外部仓库兼容、性能、第二 oracle 和弱指纹分析。

### 28.7 论文写作中的允许与禁止表述

允许：

- “固定 authored development 中，四个预注册 contrast 的方向为正”；
- “评价器成功区分正确群风格、错误群风格和成员模仿”；
- “Phase-17C 的 13/14 门禁暴露出 reply-length applicability 的构念冲突”；
- “Phase-17D 21/21 fixed development 保留 legacy 61/92，并只授权起草 selection protocol”；
- “当前版本保留了未授权读取失败和 historical substantive false gate，未启动 selection”；
- “该方法为后续模型与真人实验提供可审计的实验骨架”。

禁止：

- “机器人已经更像真人群友”；
- “用户更喜欢新回复”；
- “群风格自学习已经有效”；
- “selection/final 已通过或已失败”；
- “context-fit 问题只是实现 bug，可以直接修正当前结果”；
- “该方法在所有 Git 仓库、模型、群体或语言中有效”；
- “exact-once 提供密码学不可篡改或外部第三方认证”。

### 28.8 后期论文落地所需的最小实验包

若以群聊 Agent 为主线，至少还需要：

1. 一次 tracked selection 和条件化 untouched final；
2. 至少两个模型 backbone，在相同 ReplyBrief 和事实/search/persona contract 下生成候选；
3. 独立、opt-in 真人盲评，测量自然度、助手感、打扰感、事实信任、模仿不适和身份边界；
4. 以群/会话为聚类单位的统计推断和 leave-one-group-out 稳健性分析；
5. wrong-group、mimicry、无 style、无 concise、无 hard-gate 等关键消融；
6. 跨群泄漏、群风格卡稀疏性和低样本群的公平性检查。

若以可信评测系统为主线，至少还需要：

1. 公开合成仓库上的 Git index 扩展兼容矩阵；
2. bytes-only owner 与官方 Git 命令或第二实现的差分验证；
3. 时间、峰值内存、最大边界输入和失败恢复成本；
4. aggregate 字段的弱指纹与公开策略；
5. exact-once/no-retry、receipt-first、source binding 和 sealed partition 的消融；
6. 完整展示 Phase-16 failure、Phase-17C first failure、corrected result 与 13/14 false gate 的版本时间线。

### 28.9 当前创新点的最终定位

当前最稳妥的定位是：

> 一套把“像当前群的自然表达”分解为简洁化、正确群级风格、错误群迁移和成员模仿，并以事实、
> 搜索、人格、隐私和沉默为不可补偿边界的群聊语言机制研究框架；同时，它使用仓库状态感知、
> 源码绑定和不可重试证据链保留执行失败与门禁失败。Phase-17C 13/14 历史结果揭示了短回复中
> context continuity 与 support retention 必须分离；Phase-17D 以 strict typed N/A 和四视图消融取得
> 21/21 fixed development，同时保留 legacy 61/92。

这一定位既保留了实际创新潜力，也不会把当前 21/21 authored development result 夸大成已经完成的
selection、模型、真人或生产效果。

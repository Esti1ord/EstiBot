# Phase-17B12 V3 authored fixture 生命周期完成审计

## 审计结论

Phase-17B 已完成其被预注册的 authored fixture 生命周期：协议、上下文构念修正、owner 实现、独立
检查、source-binding 自指修正、corrected implementation、provenance freeze、唯一固定发布、evidence
commit、documentation anchor 与 backend specs 均已按版本化顺序提交，并有固定身份和只读回归证据。

本审计基线为 backend-spec commit：

```text
fb5a15e7db0ff64f68cec0288849fa1b2966c75c
```

审计决定：

```text
fixture_lifecycle_complete = true
fixture_publication_status = fixture_publication_passed
fixture_publication_spent = true
failure_artifact_absent = true
evaluator_protocol_authorized = true
evaluator_implementation_authorized = false
selection_mechanics_authorized = false
final_mechanics_authorized = false
language_effect_claim_authorized = false
```

该决定只授权另起一份 standalone evaluator/development protocol。它不授权在本审计中实现 evaluator，
不授权普通测试读取 selection/final，不授权 tracked selection 或 final，也不证明 concise、bounded group
style、LX 或 LM 的效果方向。固定 fixture bytes 此后不可修改、删除、覆盖或重新生成。

## 目标、假设与范围

本审计回答以下问题：Phase-17B 是否已经把“后续 evaluator 可以依赖的输入构念”稳定下来，并且没有
在此过程中提前执行语言评分、偷看 future mechanics、隐藏失败或重试固定发布。

审计假设为：

1. 三个 partition 与 manifest 具有固定 canonical 身份；
2. 六条件、群级风格、LX 错群负对照、LM 模仿负对照和三轮上下文合同均可机械重算；
3. development/selection/final 在文本、token、template、wording、semantic、profile 与 context 上隔离；
4. source provenance 通过可实现的外部精确标签绑定，而不是不可满足的 commit 自引用；
5. 固定发布只有一次，11-event receipt 以 durable `result_committed` 终止；
6. 发布后只允许 read-only artifact replay，evaluator 尚不存在，selection/final mechanics 仍 sealed；
7. 证据只支持 fixture construct 和生命周期结论，不支持语言、模型、真人或生产结论。

审计是只读和文档性的。除运行既有只读回归、编译检查、Git identity 查询和 Trellis 校验外，不调用
publisher，不读取旧 v1/v2 sealed fixture/source bank，不打开逐条 future 内容，也不写入聊天、QQ 标识、
prompt、URL、搜索证据、密钥或私有路径。

## 一、预注册提交顺序审计

Phase-17B protocol 冻结的 mandatory order 为 protocol → anchor → owner/check → implementation → anchor →
source freeze → external comparison/preflight → unique publication → evidence → evidence anchor → backend specs →
completion audit → evaluator protocol。实际历史在 fixed attempt 前发现 source-commit 自指问题，因此增加了
版本化 correction，但没有改变六条件构念或读取 future mechanics。

| 顺序 | 阶段 | 固定提交 | 审计判断 |
|---:|---|---|---|
| 1 | fixture protocol freeze | `7bed546685e8d481c77544b411b00301ebc2838d` | PASS |
| 2 | protocol documentation anchor | `47fe9d53475864b5a4ad73430a2aafd91cb8b4f4` | PASS |
| 3 | context-schema protocol correction | `aaa4db12be6bbb95024ee3d354786f28e584b14d` | PASS |
| 4 | context correction anchor | `f192d07430eeea3d6eba4bd9857fcc34175106c4` | PASS |
| 5 | original fixture owner implementation | `119b4adbfa2f0d1b60c217c51318edebc59b55d8` | PASS |
| 6 | original implementation anchor | `29928ae4a37c63d4b6feb4569361814ec4676990` | PASS |
| 7 | source-binding protocol correction | `f0485ed9e3fd13abfe617e123c7d48cdf3522823` | PASS |
| 8 | source-binding correction anchor | `d9a6fcf8abec8f43027f3446087cdae06aaf530e` | PASS |
| 9 | corrected owner implementation | `5fc4f8b88fba0163c052c67b089b86a9467c8e63` | PASS |
| 10 | corrected implementation anchor | `c9b44728cb38146a5e3be1a6ea9a4ea58f5f534b` | PASS |
| 11 | four-constant provenance freeze | `8276976b8b07524b0c143e87486a65398c9c1bd2` | PASS |
| 12 | fixed-publication preflight authorization | `7b3f0e151dccaaa95bec6842cc03dc5121c2ad0e` | PASS |
| 13 | unique fixed fixture evidence | `82738a2c34af4f4007d0024cd5c9cf8358733436` | PASS |
| 14 | evidence documentation anchor | `9e9de0ba0080759dc2ae82a9b5eb61a96624cd8b` | PASS |
| 15 | independent backend spec freeze | `fb5a15e7db0ff64f68cec0288849fa1b2966c75c` | PASS |
| 16 | 本 completion audit | 本文后续独立提交 | READY |

`git log --reverse` 证明上述提交保持祖先顺序。论文素材更新 `2b6ca4b...` 位于 evidence anchor 与 specs
之间，但只更新聚合论文叙述，不修改 owner、test、artifact、receipt、result 或授权状态，因此不是
fixture lifecycle 的语义步骤。

## 二、协议与构念身份

### 2.1 协议和上下文修正

| 对象 | 固定身份 |
|---|---|
| protocol pre-anchor blob | `9c2af668b59b41fd1eab8d9e635aa408e92a10fd` |
| anchored protocol blob | `3fc15a0e979fae4bba63377470701bcc91a8510a` |
| context-corrected protocol blob | `1bffe4cbc65c6c92f79338f7c12318fe90897d16` |
| anchored context-corrected protocol blob | `513e674da7c30cad9cf002aa1f19636f0e4c7bca` |
| anchored context-correction record blob | `6dcd8179d48296321ce7f3a4dbb935c0b0107ac4` |

上下文修正在 owner 实现前加入 actual three-turn invented conversation。它使 `direct_reply`、
`reply_chain`、`multiparty_reference` 的 addressee、mention、reply-to 与 semantic referent 可以从 turns
重新推导，而不是只相信 metadata 标签。该修正没有接触任何 evaluator output。

### 2.2 六条件和双负对照

固定条件顺序为：

```text
L00 / L10 / L01 / L11 / LX / LM
```

- `L00/L10/L01/L11` 是 concise × bounded group-style 的 2×2 因子；
- `LX` 保持 concise 和 style strength，但使用同 confidence band、无 fixed point 的错误群 profile；
- `LM` 保持正确群 profile 和所有安全合同，只增加 case-specific participant echo；
- LX/LM 都不是更强模型，而是检查 evaluator 是否错误奖励任意口语风格或个体模仿的负对照；
- decision、silence、reply act、addressee、fact、search、persona、privacy、style source 与 context referent
  是后续不可被 soft mechanics 分数补偿的 hard invariants。

## 三、owner 实现、修正与 provenance

### 3.1 原实现身份

| 对象 | 固定身份 |
|---|---|
| original implementation commit | `119b4adbfa2f0d1b60c217c51318edebc59b55d8` |
| original owner blob | `2ad79b5f79ef8795ac96fcc098500198d5926325` |
| original focused-test blob | `65e143ef6de9ee7f9ce5e9a66ff07567d534abb8` |
| anchored implementation record blob | `ed330f14fcae78a5dbf723c9e064fb89b6ab0684` |

原实现已经覆盖 topology、profile mapping、LX/LM isolation、三轮 context derivation、schedule、privacy、
cross-partition isolation、canonical rendering 和 temporary publication hostile cases，但其最初的
source-freeze 推演暴露了 commit 自引用问题。

### 3.2 非自指 source binding 修正

如果 owner 内容必须硬编码“包含自己这段内容的最终 commit hash”，普通 Git 内容寻址没有可直接
构造的稳定 fixed point。修正后的协议因此把两类 identity 分开：

1. owner 内嵌此前已经存在的 protocol/correction/implementation identity；
2. 实际 provenance-freeze commit 由受控 CLI 以 exact built-in lowercase 40-hex 外部标签传入；
3. 发布前逐文件 byte compare external source 中的 owner/test；
4. source label 原样进入全部 receipt events 和最终 result；
5. owner 不读取 HEAD、index、environment、process state 或 repository path 猜测来源。

修正身份：

| 对象 | 固定身份 |
|---|---|
| source-binding corrected protocol blob | `ce884401d17820e8d804af1664687e514577436f` |
| anchored corrected protocol blob | `c417408c670e7edffaf9f962441d428e81755325` |
| anchored correction record blob | `9a5c1359a69c185f87e5e9085297d1dddd2ac36d` |
| corrected implementation commit | `5fc4f8b88fba0163c052c67b089b86a9467c8e63` |
| corrected owner blob | `7a3f590982aeafdfaf34ad53c3068b08358fc8cb` |
| corrected/frozen test blob | `e8a59c2843c989ac3869a164bea0c431c2e7d1ad` |
| anchored corrected implementation record | `fb052302594e49ca7823aabf163d81403f804cca` |

### 3.3 Provenance freeze 限定变更

Provenance source 为：

```text
8276976b8b07524b0c143e87486a65398c9c1bd2
```

该提交的 owner blob 为 `5bcec5839ed71813f6e8287672d53404bf9dc975`，test blob 仍为
`e8a59c2843c989ac3869a164bea0c431c2e7d1ad`。从 corrected implementation 到 freeze 的 source diff
为精确 `4 additions / 4 deletions`，且只把四个零锚点替换为 already-existing implementation commit、
owner blob、test blob 与 documentation anchor。没有 fixture construct、context、profile、candidate、
receipt、canonical、privacy、CLI 或 API 语义变化。

## 四、固定 artifact 与发布事务

### 4.1 Artifact ledger

| Role | Bytes | SHA-256 | Git blob | Replay signature |
|---|---:|---|---|---|
| development | 724479 | `6e684de1abf5c8d0a3d5d0a7dc602cf92dee54e2fb361c8b0cab0dd82fd598ab` | `892718012dcc2ca3079842e74aeb0004f66c5769` | `594ca60f045d659a6f7a1cdaaf4b3a04d3e070647360777830d40cc06998d3ab` |
| selection | 733530 | `4125c90f094e3e99264556f5db9e99f95e1016257ba37d86e5dd6687fcaf4f23` | `d6e7f85cf54236a4ed0ec9bf40948bc71110fe9a` | `c8b76591059493455ba8a6468de1ffe4e9cb4d9ab0847d9c13d5b6d05011edf4` |
| final | 720985 | `9ff849ab63269694025fb65e540defec92325c4f051fabb0bb3895f1350b57b1` | `f025f8b660b04382151e2c18709b09c3ba3eaa52` | `8cf24568a15768457a69964b98df7d494fbd9b0dbb7c1c068d085060304904ae` |
| manifest | 11106 | `7add1de217763a2ad0e2837e8dea9c86d12401f1299cb686d00e1bad00f1aad4` | `3200fbdc97e4ccf1ca85d43186dd2ef0f140f4b8` | `b2d5e46250d46b3966d948e092144e476b9425ab7abad7cd102f61de58f00fb7` |

全 study 固定为：

```text
per partition = 96 cases / 8 groups / 24 sessions / 576 candidates / 4 silence
total = 288 cases / 24 groups / 72 sessions / 1728 candidates / 12 silence
cross-partition overlap = zero on all seven frozen identity families
```

### 4.2 Receipt 与 result

```text
receipt bytes = 11084
receipt SHA-256 = f7ed071bbefeb8416f9d378e9230ade69b2a2b5d650cc26335ea4cd29ee90f79
receipt Git blob = 91b68d7dc342d6442eb7f1bd05a6b19e32165a36
receipt events = 11
terminal event = result_committed

result bytes = 4739
result SHA-256 = e979bf280288c196c4bcb8aa3f68a9b840a7ef928eb9718b2a3357b8904a4e8e
result Git blob = 72fb5ce7ba1747a49c8c5eeeae9fe088800f49d6
result signature = c608f2042eb7351459bec0107d5cccf00d3816ca5ab85a3d36d200e7215f243d
result status = fixture_publication_passed
failure artifact = absent
```

Receipt 顺序为：

```text
attempt_started
development intent / published
selection intent / published
final intent / published
manifest intent / published
result_intent
result_committed
```

每行绑定前一行 exact bytes，并有 event digest 和 domain signature。只有 terminal
`result_committed` 表示事务成功；visible result 但缺少该事件仍属于 uncommitted partial state。

### 4.3 Exact-once 与 spent 状态

唯一有效 CLI 以 external source `8276976...` 成功退出 `0`。没有第二次有效发布。固定 publisher 已
永久 spent，以下行为均被禁止：

- 再次调用合法 fixed publication；
- 通过测试或 helper 间接调用有效 publisher；
- 删除、覆盖、重命名或重新生成任一固定 artifact、receipt 或 result；
- 为得到更干净日志而替换相同 bytes；
- 因后续 evaluator、文档或报告失败而重新发布 fixture。

若未来只读验证发现差异，必须保留为 failure finding，并建立新版本；不能修复 v3 evidence 后重跑。

## 五、Evidence 与 backend-spec 身份

Evidence commit：

```text
82738a2c34af4f4007d0024cd5c9cf8358733436
```

除上表六个 artifact/receipt/result blobs 外，还固定：

```text
artifact regression blob = 35bcbcb422c333b8bb7a07c44a22620064a628cd
publication record pre-anchor blob = 984a7ee1b110434204ea18674e6237b51ea622d0
evidence documentation anchor = 9e9de0ba0080759dc2ae82a9b5eb61a96624cd8b
anchored publication-result record blob = 06dd34af053aa8426f157f798d7573fccda17b9a
anchored evidence-provenance record blob = 9494359049ae13c4bb278f5cf5b4714c89fac8ae
```

Backend-spec commit 与 blobs：

| 对象 | 身份 |
|---|---|
| backend specs | `fb5a15e7db0ff64f68cec0288849fa1b2966c75c` |
| directory structure | `afa77c7feda6e80c32814732c940dfee86db95bd` |
| quality guidelines | `e97e2ca05ed2b85b720b10a1cf5ed47796dc7f32` |
| error handling | `fb7a95d271b6940cd67861ec5e1765d6ee200d96` |

Specs 已固定 owner 职责、六条件拓扑、LX/LM 合同、external source binding、artifact/receipt/result 身份、
spent/no-replace/no-retry、sealed-reader exclusion、claim boundary 和 23 个 `fixture_v3:*` 错误码。

## 六、验证账本

### 6.1 发布后保留结果

| 检查 | 结果 | 证明范围 |
|---|---|---|
| artifact-only regression | `7 passed` | fixed mode/link/size/hash/blob、receipt/result、owner replay、privacy |
| focused fixture/index/artifact | `56 passed, 6 deselected` | 当前 live construct、source binding、temporary hostile 与 evidence checks |
| repository-safe | `2327 passed, 10 deselected` | 除明确 sealed/spent/obsolete lifecycle readers 外的全仓回归 |
| documentation consistency | `6 passed` | 文档图与必要路径一致 |
| compile | exit `0` | owner 与 focused/artifact tests 可编译 |

六个 focused deselection 包含四个 Phase-17A obsolete zero-anchor assertions 与两个 Phase-17B pre-freeze
zero/locked-entry assertions。十个 repository deselection 还包括四个 Phase-16 spent-selection assertions。
两个历史 sealed fixture readers 继续排除。没有 live failure 被 deselect 隐藏。

### 6.2 本审计重新执行的只读检查

```text
artifact regression + documentation consistency = 13 passed in 3.43s
Trellis validation = implement 25 / check 25 valid
git diff --check = no finding
source-freeze diff = 4 additions / 4 deletions in owner only
source/fixed artifact/evidence/spec Git-object lookups = exact match
```

这些命令没有调用 fixed publisher，也没有将 fixture authoring/artifact regression 变成未来 ordinary
evaluator 的读取路径。

## 七、Mandatory lifecycle gates

| Gate | 要求 | 证据 | 状态 |
|---:|---|---|---|
| 1 | protocol/schema/domain/path 先冻结 | protocol commit、pre-anchor、anchor 均存在 | PASS |
| 2 | 六条件、style cards、LX/LM 和 topology 先冻结 | protocol/context correction 与 owner tests | PASS |
| 3 | 三轮上下文可从 actual turns 重算 | context correction 在 owner 实现前提交，hostile checks retained | PASS |
| 4 | fixture owner 不含 evaluator/runtime capability | implementation/independent checks 和 spec boundary | PASS |
| 5 | initial implementation 与独立检查先于 freeze | `119b4ad...`、记录与 anchor 在 source correction/freeze 之前 | PASS |
| 6 | 自指问题在 fixed attempt 前修正 | correction protocol、corrected implementation/test 与 anchor | PASS |
| 7 | provenance freeze 只替换 prior identities | exact 4-add/4-delete owner diff，test blob 不变 | PASS |
| 8 | external source 与 freeze owner/test 精确绑定 | source commit、owner/test blobs、preflight record | PASS |
| 9 | unique receipt-first publication 成功或保留失败 | 11-event receipt、`result_committed`、result status pass | PASS |
| 10 | result 与 failure 不共存 | committed result exact；failure absent | PASS |
| 11 | artifacts、receipt、result 和 regression 独立 evidence commit | `82738a2...` 与全部 Git blobs | PASS |
| 12 | evidence identities 后续文档锚定 | `9e9de0b...` 与 anchored record blobs | PASS |
| 13 | backend directory/quality/error specs 独立提交 | `fb5a15e...` 与三个 spec blobs | PASS |
| 14 | fixed publication 永久 spent | result/receipt/spec/回归均禁止再次有效调用 | PASS |
| 15 | future evaluator reader boundary 已明确 | ordinary evaluator 只读 development；selection/final sealed | PASS |
| 16 | fixture lifecycle 与 language effect 分开 | result、paper dossier、specs 均明确无 evaluator/mechanics claim | PASS |

全部 16 个 gate 通过。该结论来自提交、Git object、固定 aggregate result 与只读测试，不依赖聊天记忆、
工作树整洁或未封存的 future mechanics 输出。

## 八、Sealed reader 与下一阶段边界

Fixture authoring test 和 artifact regression 在 fixture evidence phase 被允许读取三个分区，以证明固定
bytes、隔离和 publication result。它们现在属于 sealed-family/evidence readers，不是 ordinary evaluator
tests。

下一阶段必须遵守：

1. 新建 standalone evaluator/development protocol；
2. 普通 evaluator source/tests 只能通过唯一 development loader 读取 manifest + development；
3. evaluator suite 显式排除 fixture authoring test 与 artifact regression；
4. selection/final 不得被 locator、stat、open、read、hash、decode 或内容相关 import/name 触达；
5. selection/final hostile tests 只能使用 invented temporary/in-memory payload 与 zero-call spies；
6. fixture bytes、threshold/gate semantics 和 condition order 不能根据 development score 修改；
7. evaluator freeze 后再设计 locked tracked-selection owner；
8. selection result 通过全部预注册 gates 之前，final capability 必须为 false。

## 九、隐私、安全与解释边界

固定 evidence 只保留 synthetic aggregate identities、topology/schedule/inventory digests、receipt/result
状态与 zero/false claims。Receipt/result 不含 case、group、speaker、profile、candidate、marker、echo、URL、
prompt 或 exception content。

本审计允许的表述：

- v3 authored fixture construct、隔离、provenance 与一次性发布生命周期已经固定；
- LX/LM 与三轮 context 合同已经机械实现并通过 fixture-level tests；
- fixed publication 成功，版本永久 spent；
- 后续 evaluator 可以在新协议下开始 development-only 研究。

本审计不允许的表述：

- L11 已优于 L00/L10/L01；
- wrong-group 或 mimicry contrast 已达到阈值；
- selection/final mechanics 已通过或失败；
- 模型回复已经更自然；
- 真人更喜欢、群聊打扰更少或生产效果提升；
- protocol-scoped exact-once 能抵抗有文件系统/Git 历史重写权限的恶意管理员。

## 十、回滚与保留

不得删除、替换、重命名、重新生成或重新发布以下 fixed evidence：development、selection、final、
manifest、receipt、result、publication record、artifact regression 及其 Git identities。若后续发现错误，
应保留本版本并建立新版本或 standalone correction，不得修改历史使其看起来从未发生。

本 completion audit 是文档性判断，不修改 fixed evidence。提交后如需修正文案，应建立新的明确修正
记录或后续 audit，不得用静默 rewrite 改变当时的授权边界。

## 十一、下一授权

在基线 `fb5a15e7db0ff64f68cec0288849fa1b2966c75c`，Phase-17B fixture lifecycle gates 全部通过。

下一步只授权：

```text
standalone Phase-17C evaluator/development protocol authoring
```

该协议至少必须冻结：

1. evaluator module/schema/domain/public API 与唯一 development loader；
2. soft metrics、non-compensable hard floors、condition/contrast order；
3. group-primary bootstrap、nested-session sensitivity 与 deterministic replay；
4. LX wrong-group 和 LM mimicry 的定向失败合同；
5. development-only 文件能力和 selection/final zero-call spies；
6. canonical aggregate result、privacy allowlist 和固定 `study_v3:*` errors；
7. evaluator implementation/check/freeze 的提交顺序；
8. 只有 evaluator completion audit 通过后才允许 locked tracked-selection protocol。

在新协议提交前：

```text
evaluator_implementation_authorized = false
selection_authorized = false
final_authorized = false
```

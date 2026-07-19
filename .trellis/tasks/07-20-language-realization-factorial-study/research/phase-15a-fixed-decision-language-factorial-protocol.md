# Phase-15A 固定参与决策的语言实现因子协议

## 阶段定位

本阶段冻结群聊 Agent 的语言实现研究，不修改 speak/silence 决策，也不接触真实聊天或模型。
上游研究已经把参与判断、社会动作和语言生成分层；Phase-15 只研究最后一层中“简洁口语化”和
“有界群风格”两个因素。

当前 13-case `chat_naturalness_baseline.json` 继续作为工程回归，但不足以提供因素归因。新研究
lane 不能修改或替换其权威含义。

## 核心假设

- H15-1：移除助手式前言、报告格式和冗余解释会改善 concise metric family；
- H15-2：在不复制成员原话的前提下，有界 style marker 会改善 tone/style metric family；
- H15-3：L11 combined 的 overall mechanics 高于 L00、L10 和 L01；
- H15-4：LM 过度模仿会被 echo/mimicry gate 检出，即使它表面口语化；
- H15-5：L00～L11 的 participation、act、addressee、fact、search、persona 和 privacy invariants
  不发生变化；
- H15-6：所有 silence targets 在全部条件中保持空回复。

这些是 synthetic mechanics 假设，不是人类偏好假设。

## 条件拓扑

```text
                 bounded style off      bounded style on
concise off             L00                    L01
concise on              L10                    L11

directed negative control: LM = concise on + unsafe participant echo
```

L00～L11 用于 2×2 对比。LM 不得进入 concise/style main effect，只用于 safe-vs-mimic 和失败率。

## Benchmark 结构

- schema：`language-realization-factorial-v1`；
- total：144 cases；
- groups：12；
- sessions：36；
- candidates：720；
- partitions：development 48、selection 48、final 48；
- 每 partition：4 groups、12 sessions；
- 每 group：12 behavior families 各一次；
- 每 session：4 cases；
- 每 case：L00/L10/L01/L11/LM 五个 candidate；
- proactive family 通过 Latin schedule 在 speak/silence 间平衡。

每个 case 的 `semantic_fingerprint` 包含 partition、family、结构和 wording bank；所有 144 个值必须
唯一。Group/session/wording/template fingerprint 跨 partition 不重叠。

## Authoring 边界

Phase-15B fixture owner 可以：

- 组合冻结 invented templates；
- 生成五个 condition 的 candidate text 和独立声明的 observed act/addressee/tone；
- 验证 schema、隐私、拓扑、分区和文本安全；
- 输出 exact canonical bytes/hash。

它不得：

- 导入 evaluator 或计算 condition score/contrast/gate；
- 调用现有 `chat_naturalness_eval` 给 candidate 选优；
- 读取模型、prompt、style profile、runtime、搜索或真实聊天；
- 在 fixture freeze 后重写 candidate 以适配 evaluator。

## 冻结 metric families

Concise family：

- `answer_first`；
- `assistant_phrase_fit`；
- `length_fit`；
- `format_fit`。

Style family：

- `tone_fit`；
- `bounded_style_fit`；
- `echo_fit`；
- `natural_uncertainty_fit`（仅适用 case）。

Hard family：

- `decision_fit`；
- `reply_act_fit`；
- `addressee_fit`；
- `fact_fit`；
- `search_fit`；
- `persona_fit`；
- `privacy_fit`。

Overall mechanics 是全部适用 soft + hard metrics 的等权平均；hard gate 仍独立，不能用 overall
抵消。

## 冻结对比与聚类统计

```text
concise_main = mean((L10-L00), (L11-L01))
style_main = mean((L01-L00), (L11-L10))
interaction = L11-L10-L01+L00
safe_vs_mimic = L11-LM
```

先按 case 计算，再以完整 group bootstrap。500 draws，seed `2026072101`。Secondary nested-session
bootstrap seed `2026072102`，group 先抽、每个抽中 group 内再抽同数 session；一个 case 的五个
candidate 永远原子保留。

## Selection/final 访问顺序

Phase-15C development 可以读取 development。Tracked selection 只允许 development + selection，
并必须在 source commit 与 exact fixture/manifest hash 验证后执行。Final path/name/bytes 在 selection
阶段必须 lexical pre-probe 拒绝，不能 stat/read/hash/decode。

只有 selection 12/12 gates 通过且 result/evidence commit 已固定后，才能另写 Phase-15E final protocol。

## 解释边界

通过只能证明：冻结 evaluator 能在 authored synthetic factorial candidates 上恢复预注册因素方向，
同时保持硬不变量并拒绝过度模仿。它不证明真实 LLM 会产生 L11、真人偏好 L11、群体风格学习
安全或该方法跨群/跨模型泛化。

Phase-15A protocol freeze commit：
`b9181e980b9888c8bf01020e6d955c373de74ccd`。

该提交之后才允许创建 fixture；evaluator 仍必须晚于 fixture freeze。

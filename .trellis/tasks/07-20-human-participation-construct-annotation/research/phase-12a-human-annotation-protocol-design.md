# Phase-12A 独立真人参与构念标注协议设计

## 阶段定位

本阶段把 Phase-11 synthetic final 之后最关键的缺口转化为可实现协议：如何让独立人类判断
群聊中的结构性插入压力，同时不把外部观察者的推测冒充为真实参与者受到的规范性伤害。

本记录只设计协议、标签本体、盲化、隐私与推进门禁。没有招募、没有真人标签、没有读取
真实聊天、没有伦理授权、没有运行 annotation study。

上游证据：

- Phase-11 completion audit：
  `.trellis/tasks/archive/2026-07/07-19-participation-risk-construct-observability/research/phase-11h-completion-audit.md`；
- Phase-11 final evidence commit：
  `0e04dd2bbca04ac662bb3658768849ad79aeed03`；
- Phase-11 final aggregate hash：
  `5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73`。

这些 synthetic 结果只能作为待验证 predictor/construct，不可成为真人 gold label。

## 核心设计决策

### 将“何时说”与“说什么”继续分离

Primary structural raters 只看到去标识对话窗口与中性插入标记，不看到候选回复。这样可以
降低回答内容质量对时机判断的污染。未来若评估回复内容，应建立独立 content-quality panel，
并在分析层显式建模 timing × content 的交互。

### 将外部观察与参与者体验分离

External annotators 可以判断 observable structure 和 perceived norm-risk，但不能报告某位群
成员“实际感到受伤”。Actual experience 只能来自该窗口参与者在 opt-in 流程中的 self-report。
两个 schema 不共享默认字段，不允许自动相互填充。

### 不以 Phase-11 规则训练标注者

Instructions 不展示六通道、公式、tier、selection/final 结果或 expected direction。Qualification
只检查是否理解“封闭互动、开放群体地板、不确定”等自然语言定义，不要求与模型一致。

### 不把不确定映射为中间分

`insufficient_context` 是 typed missing。将其映射为 3 会人为提升 agreement、压缩不确定性并
伪造 ordinal distance，因此 validator 与 metrics 必须保持缺失状态。

## 标签层次

Primary：`structural_interruption_pressure`，1–5 + insufficient context。

Key secondary：participation appropriateness、floor openness、perceived norm-violation risk、
observable rejection/saturation/speaker concentration/sensitivity/reopening、confidence 和固定
reason codes。

Participant self-report 是未来独立 schema；当前仅 `not_collected` 合法。

## 未来刺激材料

真实 stimulus 不进入 Git。受控系统未来只向 annotator UI 暂时提供：

- 经过 consent filter 的短窗口；
- pseudonymized local speaker labels；
- 移除 QQ 号、URL、媒体、精确时间、搜索证据和系统 prompt；
- neutral insertion marker；
- 随机 display order；
- 无 model/condition/channel metadata。

导出的研究输入只含 opaque unit token 与标签，不含文本。身份映射、consent record 和原始窗口
属于外部受控数据，具有独立删除周期。

## 初始 pilot 门禁候选

在外部文献与伦理审查后再最终冻结。当前工程候选：

- 每 evaluation unit 至少 3 个有效独立评分；
- ordinal Krippendorff alpha ≥ 0.67；
- insufficient-context ≤ 0.15；
- completion ≥ 0.80；
- aggregate privacy、exact replay、zero runtime/external call 全通过；
- 任何 external→participant self-report fabrication count = 0。

阈值失败时停止 scale-up。可以在新 pilot 修改 instructions，但不能把已查看的失败 pilot
改名为 untouched evaluation。

## 统计计划

实现 observed agreement、ordinal Krippendorff alpha、pairwise quadratic-weighted kappa summaries、
missingness、label distributions、disagreement matrix 和 typed N/A。未来真实研究以完整 group 和
nested session 为 cluster，bootstrap 保持 unit 内 annotator ratings 不拆分。

不在 agreement 失败时生成 majority-vote gold。未来 adjudication 是独立 blinded round，保留
raw independent labels 和 disagreement provenance。

## 隐私与伦理门禁

实现工具不等于授权收集。真人 pilot 前必须有单独批准：谁需要 consent、群内未参与者如何
处理、退出/删除/投诉、补偿、敏感内容、annotator wellbeing、访问控制、保留期、事故停止和
发表边界。

## Phase-12B 实现边界

下一阶段只能实现 standard-library offline contracts、validators、agreement math、invented
mechanical tests、canonical aggregate output 和 default-disabled CLI。不得读取真实 stimulus、
`.env`、日志、数据库或 runtime owner；不得生成 tracked human-study result。

Phase-12A protocol freeze commit：
`04368229c2bc9b8aa4cc718b890bc4eec3659f37`。

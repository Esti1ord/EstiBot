# Phase-04：固定决策语言实现 Shadow

## 背景

Phase-01～03 已依次冻结参与决策、社会动作以及 role→action 调和：

- Phase-01 checkpoint：`3ba0688`；
- Phase-02 checkpoint：`417dd6e`；
- Phase-03 implementation：`2cea549`；
- Phase-03 checkpoint record：`d8f2b84`。

Phase-15 已证明 authored synthetic mechanics 能区分简洁、有界风格和过度模仿，但没有真实模型
生成、真人偏好或 runtime Shadow 证据；其唯一 untouched final 还在评分前因 canonical
serialization 不兼容失败。因此 Phase-04 不重做 authored mechanics，也不把 prompt metadata 当成
自然度证据，而是把选定的语言实现合同接入默认关闭、永不发送的真实模型 Shadow。

## 目标

在 A5 已决定 `speak`、Phase-02 已投影社会动作、Phase-03 已完成 role→action 调和之后，固定同一个
`ReplyBrief`、addressee、上下文、事实边界和模型配置，只比较最终语言实现：

- control：当前 `social_v2` 的语言实现指令；
- treatment：Phase-15 selection 选出的 `L11` 原则在 runtime 中的有界实现
  `fixed_decision_l11_v1`。

两个候选都不得进入生产发送、上下文记忆、搜索、反馈学习或普通内容日志。阶段只建立真实模型能否
更稳定遵守自然群聊表达合同的 Shadow 证据，不宣称真人更喜欢 treatment。

## 假设

在所有上游决策和事实条件固定时，`fixed_decision_l11_v1` 相对当前 control 会降低助手式开场、
报告结构、过长解释、堆叠免责声明和不合语气的输出，同时不增加沉默合同泄露、模仿、事实、搜索、
addressee、persona 或隐私硬失败。

## 唯一变量

唯一改变的是 arm-specific language-realization instruction。

以下内容在 pair 内必须完全相同：

- Phase-01 candidate、snapshot、A5 `speak` 和 social role；
- Phase-02 projected `ReplyBrief`；
- Phase-03 reconciled `ReplyBrief`；
- mode、stance、detail、addressee、topic、continuity、risk、confidence 和 reasons；
- `fact_mode=local_context` 与 zero-search evidence；
- 有界、匿名化后的当前消息和最近上下文；
- 模型、provider、请求上限和运行时路由；
- hard invariant、输出合同和 evaluator；
- 候选永不发送。

当前 provider 接口不支持冻结 seed/temperature。为避免把调用顺序和随机采样当作语言变量，pair
必须使用同一已解析 primary HTTP 模型配置、禁用 pair 内 fallback，并按固定交替规则平衡
control-first / treatment-first。随机采样只作为跨 pair 噪声报告，不能解释为处理效应。

## 首轮资格边界

首轮只接收以下 runtime 样本：

1. Phase-01、02、03 全部 active，且仍使用既有 participation allowlist；
2. A5 为 `speak`；
3. Phase-03 产生非空 reconciled treatment；
4. reconciled brief 的 `fact_mode` 精确为 `local_context`；
5. 当前窗口不是 factual question、search question、sensitive 或 hostile；
6. 有可用运行事件循环、primary HTTP 模型配置和有界后台容量。

`observer`、事实/搜索问题、敏感冲突、无模型配置和后台饱和都只增加固定 reason count，不生成
pair。这样首轮语言变量不会与搜索、新鲜事实、安全升级或参与变更混合。

## Treatment 合同

`fixed_decision_l11_v1` 只规定怎样说，不改变说什么：

- 第一处有效内容直接完成既定社会动作，不用“好的/当然/我来/根据以上/总结一下”等助手式前言；
- 严格服从 `detail`，fragment 不扩写，one-sentence 不写成说明文，short-explanation 先结论后至多
  一句必要理由；
- 语气服从 stance，安慰不讲道理或调侃，玩笑不攻击人，分歧不拱火；
- 不列标题、来源清单、步骤报告或结尾总结；
- 可使用至多一个低识别度语气成分，但不得复制任何成员连续措辞、口头禅或假装真人经历；
- 只使用共享上下文中的事实，不新增数字、链接、人物关系、搜索过程或来源；
- 只输出群聊正文，不提系统、模型、prompt、规则、Shadow、是否发送或沉默合同。

## Runtime 数据流

```text
exact Phase-01 candidate/snapshot/A5 observation
  -> exact Phase-02 control/treatment
  -> exact Phase-03 reconciliation result
  -> transient Phase-04 case (content hidden in repr)
  -> bounded background pair runner
       same primary model config + same context + same fixed brief
       control realization instruction
       treatment fixed_decision_l11_v1 instruction
  -> deterministic hard/naturalness assessment
  -> aggregate-only observation

existing production proactive result
  -> unchanged handler / queue / search / prompt / model / send path
```

## 实现要求

1. 新建聚焦的 `language_realization_shadow.py`，拥有资格、pair prompt、arm、评估和固定聚合 schema。
2. Phase-03 只增加一个可选 transient structured callback，传递 exact reconciliation result；不得重算
   Phase-01～03 状态。
3. runtime 只负责 default-off gate、有界后台调度和同一 primary 模型 adapter；语言政策不得散落在
   `runtime.py`。
4. pair 内不得使用 fallback。任一 arm 调用失败时记录 incomplete pair，不以另一模型补齐。
5. control/treatment 调用顺序必须聚合平衡并可测试；不得依据输出选择先后次序。
6. 两个模型输出只在内存中存在到评估结束；不得写入日志、runtime stats、文件、数据库、上下文、
   style learning、admin response 或 Prometheus label。
7. 只保留固定 aggregate：资格/跳过原因、pair 完成度、arm order、模型调用成功、guard reason、
   hard-failure family、pair direction、长度 bucket、延迟 bucket、队列饱和和错误计数。
8. admin/metrics 只能显示 aggregate，且不得含 group/user/message ID、speaker key、topic、text、prompt、
   output、URL、模型名、provider URL、API key env 或异常文本。
9. Phase-04 的任何异常、后台饱和或模型失败必须 fail open；不得改变 Phase-01～03 aggregate，也不得
   延迟、阻断或替换生产 proactive result。
10. 首轮默认关闭、不发送；不新增真实数据持久化、人类 review store、在线开关或生产 treatment 路由。
11. 冻结 fixture 必须覆盖 eligible/ineligible、各社会动作、addressee、长度/语气、正反/平局 pair、
    hard failure、隐私和 fail-open。
12. 所有实现、检查、运行结果和限制必须写入本任务新的独立 research 文档。

## 自动评价

自动评价不是模型自评。它复用并扩展确定性自然度/硬边界检查，报告：

- generation success / complete pair rate；
- naturalness guard accept rate 与 reason distribution；
- control-only pass、treatment-only pass、both pass、neither pass；
- report framing、assistant meta、list/paragraph/detail/stance、stacked disclaimer；
- silence-contract、internal label、URL/new-number、mimicry/repetition、persona/search narration；
- 输出长度和 pair latency 的固定 bucket；
- 所有受保护字段一致性与 zero-send invariant。

自动指标只能支持“合同遵守/机械失败率”结论，不能支持“真人自然度更高”。

## 人类评价边界

真人评价必须作为后续独立授权阶段：

- 只使用 invented 或明确 opt-in 的最小上下文；
- A/B 左右随机化，隐藏 arm/model/provider；
- 每对至少两名独立 reviewer；
- 先判 FACT、ADDRESSEE、privacy、SEARCH、INTERRUPTION hard failure；
- 再按 ACT、DIRECT、TONE、LENGTH、MIMICRY、PERSONA 选择 A/B/tie/both unacceptable；
- 只发布 aggregate；
- 不得把本轮 runtime 输出持久化后补做人工评价，也不得用模型自评替代 reviewer。

## 验收标准

- 冻结 challenge fixture 在实现后不修改并全部通过；
- disabled/upstream-inactive/ineligible 不发生模型调用；
- exact Phase-03 treatment 被复用，受保护字段变化为 0；
- pair 两臂只在 realization instruction 上不同；
- 同一 primary model config 被使用，fallback count 为 0，order balance 可复核；
- runtime callback 在提交后台任务后立即返回，生产 proactive object 与发送路径保持原样；
- candidate/output/prompt/content/identifier 不出现在 aggregate、admin、metrics 或普通日志；
- fake-adapter 消融证明 evaluator 对正向、反向、双过、双败和 incomplete pair 均敏感；
- focused、adjacent 和全仓测试结果被诚实记录；
- 形成预实现冻结、实现、独立检查、实测/回放结果和 checkpoint completion 独立文档；
- 建立可回滚提交后暂停，等待用户审查。

## 明确非目标

- 不修改 participation、阈值、social role、reply act、addressee 或 Phase-03 mapping；
- 不修改搜索、模型选择、provider、fallback、生产 prompt renderer、自然度 guard 或发送策略；
- 不启用长期风格学习、个体画像、成员模仿或 Hermes 能力；
- 不捕获真实聊天、不建立人工 review store、不进行可见 online experiment；
- 不以自动分数宣称真人偏好、跨群泛化或生产自然度提升。

## ADR-lite

**选择：**在 exact Phase-03 result 下游运行不发送的同模型 paired generation，而不是复用现有
metadata-only prompt rollout，也不是立即替换生产 prompt。

**原因：**metadata-only 不能证明模型输出改变；生产替换会越过 Shadow 和人类评价门禁；独立 paired
Shadow 能填补真实模型生成证据缺口，同时保持上游和发送路径冻结。

**代价：**首轮会产生额外模型成本，且 provider 不支持固定随机性；因此必须 default-off、allowlist、
有界容量、平衡调用顺序，并把结论限制为合同遵守的 aggregate mechanics。

## 下一门禁

只有在 challenge、runtime no-send、隐私、配对模型一致性、自动 hard gates 和回滚验证通过后，才可
考虑独立的人类盲评准备。没有至少两名独立 reviewer 的结果，不得进入可见 treatment。

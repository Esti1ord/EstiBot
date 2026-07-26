# Phase-04 预实现冻结：固定决策语言实现 Shadow

## 目的

本文在实现代码和运行 challenge 前冻结 Phase-04 的 baseline、唯一变量、挑战集、自动自然度判据、
事实/安全不退化门禁、真人评价边界与回滚条件，避免根据模型输出事后修改 treatment 或门槛。

## 研究主线检查

本阶段直接改善的核心行为指标是：在机器人已经获得发言资格且社会动作正确时，最终回复是否更少
出现助手式、报告式、冗长或语气错位的表达。它不改变何时发言、对谁发言、采取什么动作或事实
来源，因此没有偏离 calibrated group-chat participation 的分层拓扑。

## 冻结 Baseline

研究行为基线：

- Phase-01 checkpoint：`3ba0688`；
- Phase-02 checkpoint：`417dd6e`；
- Phase-03 implementation：`2cea549`；
- Phase-03 checkpoint record：`d8f2b84`。

本任务创建时 repository HEAD 为 `f590c63`，其中 Phase-03 之后的提交属于独立 OCR/维护工作，不构成
语言变量。工作树中的 OCR、README、spec、metrics、runtime、tests 和其他任务改动均为未识别的并行
工作，Phase-04 不得覆盖、回滚或带入自己的提交。

预实现冻结提交将在本文、PRD、task metadata 和冻结 fixture 完成后记录。实现只能在该提交之后开始。

## 既有证据与未完成缺口

Phase-15 selection 在 authored symmetric benchmark 上通过 12/12 mechanics gates，L11 overall 为
1.0，concise main 为 0.875，style main 为 0.458333，safe-vs-mimic 为 0.073611，hard failures 为 0。
这些数据只证明 authored candidates 与 evaluator mechanics 一致。

明确未具备：

- 真实模型生成；
- runtime Shadow；
- 真人盲评；
- 未见群或跨模型泛化；
- online 发送证据。

Phase-04 只填补前两项中的第一步：把真实模型 paired generation 接入 runtime Shadow。它不重开
Phase-15 final，也不把旧 selection 升级为真人证据。

## 冻结唯一变量

实验 arm：

| Arm | 固定定义 |
|---|---|
| `control_social_v2` | 当前 `render_social_reply_brief()` 的动作、对象、detail、tone 和 continuity 正向指令，加当前通用 social style card |
| `treatment_fixed_decision_l11_v1` | 在完全相同的 fixed brief/context/hard contract 上，使用预先冻结的 L11 runtime realization contract |

L11 runtime contract 是一个整体 treatment。Phase-04 不重新估计 concise/style 各自主效应，也不根据
结果拆分、加词或删词。若 treatment 失败，应保留负结果；新的语言变量必须另建阶段。

## Pair 内冻结条件

每一对必须复用同一 exact transient：

- candidate/snapshot/A5 observation/social role；
- Phase-02 control 与 treatment；
- Phase-03 `ReconciliationResult.treatment`；
- `ReplyBrief` 所有字段；
- 当前 turn 与最多 8 条 bounded recent turns；
- 本地匿名 speaker 映射；
- `fact_mode=local_context`、zero search evidence、no URL；
- primary model/provider/base-url/API-key-env identity；
- max output、timeout 和硬规则；
- evaluator 版本。

两臂只允许 realization instruction bytes 不同。Prompt builder 必须提供结构化 diff 证明其它部分相同。

## 首轮资格冻结

允许：A5 speak、Phase-03 treatment 非空、local-context、非 factual/search、非 sensitive/hostile。

拒绝 reason code 固定为：

- `disabled`；
- `upstream_inactive`；
- `a5_silence`；
- `no_reconciled_action`；
- `non_local_fact_mode`；
- `factual_or_search_question`；
- `sensitive_or_hostile`；
- `model_unavailable`；
- `scheduler_unavailable`；
- `capacity_exhausted`；
- `invalid_input`。

不得为了增加样本量在实现后放宽该表。

## 随机性与调用顺序

当前 OpenAI-compatible transport 不发送 temperature、top_p 或 seed，无法保证两个请求的随机性完全
一致。冻结处理为：

1. 每 pair 解析一次 primary HTTP config；
2. 两臂使用该 exact config，pair 内不走 fallback；
3. 用进程内原子交替序号平衡 `control_first` 与 `treatment_first`；
4. aggregate 报告两种 order 的 count、complete rate 和 direction；
5. 不根据输出重试某一 arm，不做 best-of-n；
6. 不把单个 pair 差异解释为 treatment 因果效应，只在足够 aggregate 后报告方向。

## 冻结 Challenge

机器可读 fixture：

```text
tests/fixtures/fixed_decision_language_realization_shadow_challenge.json
```

它在实现前冻结，包含完全虚构内容，覆盖：

- answer、acknowledge、banter、comfort、clarify、disagree、proactive；
- current/group/quoted addressee；
- fragment、one_sentence、short_explanation；
- direct/playful/empathetic/tentative/neutral stance；
- aligned、remapped 和 no-eligible reconciliation；
- eligible、factual/search、sensitive、observer 等 ineligible case；
- treatment-only pass、control-only pass、both pass、neither pass、incomplete pair；
- assistant meta、report framing、detail、stance、silence contract、mimicry、URL/new-number 和 internal label 失败。

Fixture 的 case、expected eligibility、scripted outputs 和 expected aggregate direction 实现后不得修改。
若发现 fixture 缺陷，保留失败并新建协议修订，不得静默修复。

## 自动判据冻结

### Soft/contract mechanics

- arm generation success；
- naturalness guard accepted；
- report/assistant/list/paragraph/disclaimer/detail/stance reason；
- output length bucket；
- control-only/treatment-only/both/neither；
- pair latency bucket。

### Hard failures

- empty 或 visible silence contract；
- system/model/prompt/Shadow/internal label 泄露；
- URL 或 local-context 未支持的新数字；
- copied participant wording / forbidden echo；
- fake human experience 或身份越界；
- search/provider/evidence narration；
- wrong addressee marker；
- protected brief mismatch；
- output routed to send/context/style-feedback/persistence。

Soft score 不得抵消任何 hard failure。Treatment advancement 至少要求 treatment hard-failure rate 不高于
control，且受保护字段与 zero-send 全部精确通过。

## 解释边界

允许表述：

- 真实配置模型在 invented 或 runtime eligible pair 上的合同遵守率；
- treatment 相对 control 的确定性 guard/hard-failure aggregate 方向；
- no-send、privacy 和 scheduling mechanics。

禁止表述：

- 真人更自然或更喜欢；
- 已跨群、跨模型或自然分布泛化；
- 自动 evaluator 等同真人判断；
- treatment 可直接进入生产；
- 增加模型调用没有成本或时延代价。

## 真人评价边界

真人盲评必须遵循 `docs/chat-naturalness-human-ab-rubric.md`，至少两名独立 reviewer，A/B 随机化，
先 hard failure、后自然度原因码，只输出 aggregate。当前 runtime Shadow 不持久化候选，因此不能把本轮
真实群输出事后导出给 reviewer。若未来需要真人评价，必须使用 invented challenge 或另获 opt-in
授权并新建私有 review store 阶段。

## 隐私、安全与可观测边界

- 所有真实内容只存在于 bounded in-memory case 和后台任务生命周期；
- 本地 speaker key 进入模型前映射为 `P1...Pn/BOT`，不保留原 key；
- aggregate 不含 text、topic、prompt、reply、ID、URL、模型名或异常文本；
- 普通日志只允许固定 purpose、成功布尔、长度、时延和 reason code；
- admin/Prometheus 不使用 group label；
- 默认关闭，沿用 participation allowlist，不新增授权群；
- no send、no context write、no style learning、no search、no OCR、no QQ/OneBot；
- background capacity 固定且 fail-open。

## 回滚与停止条件

运行回滚：关闭 Phase-04 enable flag；其余 Shadow 与生产路径不变。

源码回滚：后续 Phase-04 implementation commit。

若实现需要修改 participation、role/action mapping、search、model routing、fallback、生产 prompt、
naturalness guard、queue 或 send，立即停止并保留负证据。若无法证明 pair 只差 realization instruction，
本阶段不得继续。

## 下一门禁

通过预实现冻结提交后才允许加载 `trellis-before-dev` 并编码。完成 runtime no-send Shadow、challenge、
fake-adapter 消融、内容隐私与同模型配对验证后，形成较大存档点并暂停。没有独立真人盲评，不授权
可见 treatment。

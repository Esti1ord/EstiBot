# 人式发言机制——实施计划（Codex 执行版）

日期：2026-10-23。本计划供 Codex 直接执行。设计依据：
[2026-10-23-humanlike-speech-mechanism-design.md](2026-10-23-humanlike-speech-mechanism-design.md)。
基线：`109c780`。执行者不参与设计取舍；有疑问暂停并询问用户，不自行放宽或收窄。

## 0. 总原则（每阶段强制遵守）

- **单变量**：每个阶段只改一件事；不顺手重构、不混入其他行为变化。
- **默认关闭**：任何新开关默认 false；关闭时行为与基线完全一致（含日志差异要最小化）。
- **测试先行**：每个阶段先写测试再改实现；测试全过才算阶段完成。
- **内容安全**：新增日志/统计只记类型、计数、耗时、阶段，不记聊天内容、提示词、搜索证据。
- **验证命令**（每阶段结束必须全过）：
  - `./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py qq_hermes_bridge/search/*.py qq_hermes_bridge/search/providers/*.py`
  - `GROUP_IDS=975805598,1079839771 ./venv/bin/python -m pytest tests -q`（允许既有冻结研究失败，不得新增失败）
  - `git diff --check`
- **回滚**：每阶段独立提交；回滚 = 还原该提交或把该阶段开关置 false。
- **提交信息**：一个阶段一个提交；描述该阶段唯一变量。

## 1. 参考实现模式（照抄这些既有形态）

| 要新建的 | 照抄的既有实现 |
| --- | --- |
| `qq_hermes_bridge/speech_intent.py` | `qq_hermes_bridge/turn_understanding.py`（NAME/MAX_ARGUMENT_CHARS/schema()/校验/状态类/POLICY 与 OPTIONAL 文本） |
| `qq_hermes_bridge/speech_intent_replay.py` | `qq_hermes_bridge/turn_understanding_replay.py`（离线回放，工具返回夹具数据，绝不访问存档/图片/网络/OneBot） |
| `tests/test_speech_intent.py` 等 | `tests/test_turn_understanding.py`、`tests/test_turn_understanding_replay.py`（命名与结构） |
| `tests/fixtures/group_speech_intent.json` | `tests/fixtures/group_turn_understanding.json`（格式见下） |

既有夹具格式（`group_turn_understanding.json`，32 例）：顶层 `{version, provenance,
annotation, cases}`；case = `{id, critical, history[], images{}, current, actual_at,
expected{speaker, subject, reference, addressed_to, action}}`。全部虚构素材，禁止真实聊天。

## 2. 开关与配置约定

- 新开关：`SPEECH_INTENT_ENABLED`（默认 false）、`SPEECH_GATE_ENABLED`（默认 false），
  均用 `config_utils.parse_bool(os.getenv(...))`，解析位置放在 `runtime.py` 既有开关区
  （`NATURALNESS_GUARD_ENABLED` 等，runtime.py:171/195/196 一带），并按既有方式进入
  可观测开关清单（如 metrics/health 中已暴露的开关处）。
- 每群概率：`SPEECH_GATE_ENGAGE_BY_GROUP`、`SPEECH_GATE_SEND_BY_GROUP`，
  用 `config_utils.parse_group_float_map`（config_utils.py:141），空默认 = 全局默认
  `SPEECH_GATE_ENGAGE_DEFAULT`（0.2）、`SPEECH_GATE_SEND_DEFAULT`（0.5）。
- `.env.example` 同步新增上述键与说明（沿用既有注释风格）。

## 3. P0——夹具与人工 gold（用户与群友参与）

**交付物**：`tests/fixtures/group_speech_intent.json` 的 schema 与首批案例清单；gold 字段由
用户与群友人工填写。Codex 只搭 schema 和占位案例，不代填语义 gold。

**case schema（在理解夹具基础上扩展 expected）**：

```json
{
  "id": "str",
  "critical": false,
  "history": ["str..."],
  "images": {"1": "str"},
  "current": "str",
  "actual_at": false,
  "expected": {
    "speaker": "str", "subject": "str", "reference": "str",
    "addressed_to": "str", "action": "str",
    "has_point": true,
    "point_ok": ["str"],          // 人工认可的要点要点句（可多条）
    "point_bad": ["str"],         // 反例：这类要点算错
    "human_flavor": null          // 1-5 人工评分占位，评审时填
  }
}
```

**场景族（每族 2-3 例，共 ≥24 例；Codex 生成虚构对话、用户与群友填 gold）**：

1. 点名提问（真实 @，需回答） 2. 无人应答的问题（机器人能答，非义务） 3. 群里说错的信息
（机器人知对） 4. 玩笑/梗（可接可不接） 5. 倾诉/情绪（要不要安慰） 6. 多话题交错
（选哪个要点） 7. 省略指代（"还没它好用"） 8. 应当沉默（纯闲聊与他事） 9. 谈论机器人
但非邀请 10. 引用了机器人的旧话 11. 图片相关（看图与否影响要点） 12. 观点分歧
（要不要插话表态）。

## 4. P1——新增 `speech_intent.py`（默认无行为变化）

**模块形态**（照抄 turn_understanding.py）：

- `NAME = "submit_speech_intent"`；`MAX_ARGUMENT_CHARS = 8000`。
- 状态类 `SpeechIntent`：构造时绑定本轮 targets 与可校验证据集（窗口消息编号、图片编号、
  工具结果 o 编号）；提供 `available()`、`proposal`、校验错误字段、`has_point()` 及
  point/target/stance/evidence/unresolved 访问器。生命周期与
  `turn_understanding.Understanding` 相同（请求内状态，不持久化）。
- `schema()`（function 类型，additionalProperties=false）：

| 字段 | 约束 |
| --- | --- |
| `anchor` | enum：沿用理解层锚点集合（第一版允许 ["current"] 与窗口内被引用/被讨论消息编号，需与理解层一致） |
| `has_point` | bool |
| `point` | string，maxLength 160，minLength 1（仅 has_point=true 时；false 时必须缺省或空） |
| `target` | enum: `current_sender` / `quoted_sender` / `group` / `other_person` |
| `stance` | enum: `answer` / `correct` / `supplement` / `agree` / `empathize` / `banter` / `disagree` |
| `evidence` | array ≤8，item `{kind: enum[message,image,observation], ref: string≤80}` |
| `unresolved` | array ≤4，string ≤240 |

- **校验规则**（只查结构与来源，不判语义）：
  - evidence.ref 必须属于本轮对应 kind 的集合（消息编号/图片编号/o 编号），否则整单拒绝；
  - 事实性 stance（`answer`/`correct`）必须携带 ≥1 evidence 或 ≥1 unresolved；`banter`/
    `empathize`/`agree` 可无来源（立场性发言）；
  - `has_point=false` 时 point 必须为空，其余字段允许为空；
  - 拒绝信息给出具体字段级原因（沿用理解层的错误文案风格），供模型修正重提。
- `POLICY` 文本（中文，简短，覆盖设计文档 4.3 的五条要点：先定要点再决定说不说；上下文
  是素材；人设与记忆是要点来源；point 只写内容不写格式；没有要点如实提交 false）。
- 模块 docstring 注明："Validation establishes shape and source membership, never
  semantic truth. Nothing here changes delivery or persists a proposal."（与理解层一致）。

**测试**（`tests/test_speech_intent.py`）：
结构校验矩阵——每字段的好/坏例全覆盖：非法 evidence 来源、answer 无来源、has_point 与
point 一致性、anchor 越界、超长字段、additionalProperties 拒绝、可用性失效
（source_changed 语义）等。全部虚构数据。

## 5. P2——接入 `answer_agent.py`（开关 `SPEECH_INTENT_ENABLED`）

**改动点**（文件：`qq_hermes_bridge/answer_agent.py`，以现有 understanding 阶段为模板）：

1. `run()` 签名新增 `speech_intent: speech_intent.SpeechIntent | None = None`；入口做与
   understanding 相同的 `source_mismatch` 保护（targets 绑定不一致直接返回 Answer）。
2. system 拼装处（POLICY 注入段，约 171 行一带）：`speech_intent is not None` 时追加
   `speech_intent.POLICY`。
3. 阶段状态机（`understanding_pending` 一带，约 245-249 行）新增 `speech_intent_pending`：
   - 顺序约束：understanding.proposal 提交成功后，speech_intent 才可提交；
   - `speech_intent_pending` 期间工具集 = `[speech_intent.schema()]` 单独提交，不混入正文、
     发送决定或其他工具（照抄理解阶段的"单独调用"与 invalid 修订指令模式，约 298/339 行）；
   - 提交校验通过后置 pending=false。
4. `has_point=false`：下一轮程序强制 `skip_reply({})`（模型不再发挥），Answer 返回
   `reason="silence_no_point"`，正文为空；此结果在日志记 `speech_intent_silence` 计数。
5. `has_point=true`：下一轮允许参与决定与正文（现有 choose_delivery/skip_reply 路径）；
   在参与轮的用户消息末尾附一句"本轮要点：{point}（据此组织正文，不必复述要点本身）"
   ——只作状态回注，不改变正文模板。
6. 轮数/超时/预算：speech_intent 阶段占用既有 round_limit/deadline/token_budget，
   不新增额度；finish 指令文本补 speech_intent_pending 分支（照抄 understanding 分支措辞）。
7. `native_chat.py` 工具参数上限表（约 50-51 行）增加 `submit_speech_intent` 条目
   （argument_limit = speech_intent.MAX_ARGUMENT_CHARS）。
8. **runtime 接线**（`qq_hermes_bridge/runtime.py` `generate_direct_agent_reply`，
   10531 起；调用点 11104 附近）：`SPEECH_INTENT_ENABLED` 为 true 且走 agent 路径时，
   构造 `SpeechIntent` 实例传入 `answer_agent.run`；false 或非 agent 路径传 None（现行为）。
9. **重试文案一行调整**（`model_output.py` `NATURALNESS_RETRY_INSTRUCTIONS`，约 172 行）：
   `REPORT_FRAMING` 条目改为"保留原答案的结论与必要依据，把口吻改成群聊自然话；不写
   标题式开场，也不堆来源清单。"——表达层"只改口吻不抹内容"的落地。该项是字符串修改，
   不涉及逻辑；同步更新引用该文案的测试（如有）。

**测试**：mock 工具循环按阶段推进——理解→要点→参与→正文的正序、speech_intent 单独提交
约束、invalid 修订、has_point=false 强制 skip_reply、source_mismatch、开关关闭时行为与
基线一致、轮数耗尽路径。全部虚构数据。

## 6. P3——新增 `speech_gate.py`（机会门，开关 `SPEECH_GATE_ENABLED`）

**模块**：`qq_hermes_bridge/speech_gate.py`

- `opportunity_gate(group_id, event, *, engage_by_group, default_p) -> GateDecision`：
  确定性抽签——以 `hash((group_id, event message_id, 时间桶))` 归一化到 [0,1) 与 p 比较；
  返回 `{enter: bool, p: float, seed: str, kind: "opportunity"}`。确定性种子保证可审计、
  可复现；不用 `random` 全局状态。
- `send_gate(group_id, event, *, send_by_group, default_p, obligation: bool) -> GateDecision`：
  `obligation=True`（真实 @ 义务场景）恒 `enter=True` 且不抽签；kind="send"。
- 抽签结果经既有 `runtime_stat()`/`log()` 记录（只记群号哈希、门类、结果、p、seed；
  不记内容）。未抽中的机会门记 `speech_gate_opportunity_pass=0`（沉默对照样本）。

**接入点**（触发面放宽）：
- 群消息处理入口 `qq_hermes_bridge/handlers.py` 群消息分支（约 25-82 行，enqueue 路径）：
  `SPEECH_GATE_ENABLED` 时，义务信号（真实 @）直接走既有路径；无义务信号的消息
  （含原本无候选理由的普通消息）先过机会门，抽中才进入既有候选/主动流程，未抽中
  静默返回并计数。`SPEECH_GATE_ENABLED=false` 时该入口逐字节保持现行为。
- 候选判定与主动回复内部路径（runtime.py:5066 / 5723 / 9008 一带）不改动——放宽只发生
  在入口这一层。
- 义务判定复用既有真实 @ 判定（平台消息段 at 类型 + self 账号），不新写一套判定。

**测试**：确定性（同 seed 同结果）、p=0/p=1 边界、义务豁免、每群覆盖默认、开关关闭零
影响、审计字段内容安全。

## 7. P4——要点门接入发送前

- 在 `generate_direct_agent_reply` 返回"有要点、要发送"结果之后、实际 QQ 发送之前：
  `SPEECH_GATE_ENABLED` 且非义务场景 → `send_gate`；未抽中 → 不发送，记
  `speech_gate_send_pass=0`（对照样本），Answer 转为静默结果（不报错、不发失败文案）。
- 义务场景（`reply_required`/真实 @）与 P3 一致恒通过。
- 与既有每群速率限制顺序：先限速后抽签（限速是硬闸，抽签是软闸）。

**测试**：义务恒发、未抽中静默且计数、与限速交互、开关关闭零影响。

## 8. P5——群友反馈收集（只观测，不改变发送）

- **反应事件探针**：`qq_hermes_bridge/onebot.py` 当前无 reaction 处理。新增一个默认关闭的
  探针开关 `REACTION_EVENT_PROBE_ENABLED`：只解析 NapCat 上报的 reaction/表情事件类型，
  按群号哈希计数（点赞/其他表情对机器人消息的分布），记内容安全指标，不做任何发送或
  决策。若 NapCat 版本不上报该类事件，探针记录零样本并在健康信息里暴露"reaction 无事件"，
  不猜测原因。
- **反馈短词**：在既有消息文本路径识别机器人回复之后的短反馈（"答非所问""没懂""说得对"
  等极简词表），只计数（按群号哈希），不改变任何回复行为。词表进配置常量，不在提示词中。
- **采样复核**：新增只读管理接口/脚本（沿用既有 admin 只读面）列出"最近 N 条自发发言的
  群号哈希、时间、要点 stance 分布、后续群友反馈计数"，供用户与群友人工复核；任何输出
  不含正文、昵称、原话。
- 本阶段无模型调用、无新增发送；评审材料不外发。

**测试**：解析边界、计数聚合、内容安全（输出字段不含内容）、开关关闭零影响。

## 9. P6——测试群小范围可见实验（沿用用户实施/上线授权）

**2026-10-24 状态更新：试验出现已确认的主动参与退化，已关闭试验开关并回滚，
人工验收未通过。** 问题现象、证据范围、原因分析和后续修复要求见
[试验问题报告](2026-10-24-humanlike-speech-incident-report.md)。下列流程保留为原定方案，
不能据此将已停止的试验视为仍在运行。

- 仅指定测试群开启 `SPEECH_INTENT_ENABLED` + `SPEECH_GATE_ENABLED` 与每群 p 值；
  其余群与基线一致。
- 观察指标（内容安全指标面板）：要点正确率（人工）、沉默合理率（人工）、误参与率、
  漏应答率、自发发言频率、单次端到端延迟分布、对照样本数。
- 人类评审达标标准由用户在实验前给定；任何退化 → 关开关回滚。P6 前必须经用户明确
  确认群号与评审标准。

## 10. 阶段验收汇总

### 2026-10-24 用户确认补充：名字提及入口

测试群试运行初期，用户要求加入名字/别名触发理解的机制。此补充修订 P3/P4
的候选分流：提到名字先进入原有理解阶段，不受参与机会抽签阻挡。由模型结合
原话、引用关系和上下文判断是否在向 Esti 说话，以及是否需要回应；名字本身
不产生真实 @ 义务，也不自动证明邀请。

- 确认在向机器人说话且选择回应：免参与机会和发送抽签。
- 在向机器人说话但无须接话：允许无要点沉默或明确 skip_reply。
- 仅谈论/引用/比较机器人，或交流对象未知：理解后按原普通群聊概率抽签；
  未抽中单列对照，不能记作模型主动沉默。抽中后照常判断内容价值并经过发送门。
- 理解修订后以最终交流对象判断发送豁免，不复用过时的“在向我说话”结论。
- 真实 @ 规则、范围外行为及普通消息的 0.2/0.5 概率保持不变。

上线后保留此前短期试运行记录，重新记录验收起点。名字定向回复单列观察，
不抵扣自发发言或真实 @ 配额。独立记录见当前 P6 任务的
`research/p6-name-mention-revision.md`。

| 阶段 | 开关 | 验收 |
| --- | --- | --- |
| P0 | — | schema + 案例清单评审通过；gold 由用户与群友填写 |
| P1 | 无 | 新模块测试全过；全量 pytest 无新增失败 |
| P2 | SPEECH_INTENT_ENABLED=false | 阶段测试全过；开关关闭时全量行为与基线一致；全量 pytest 无新增失败 |
| P3 | SPEECH_GATE_ENABLED=false | 同上 + 抽签审计测试 |
| P4 | 同上 | 同上 + 义务豁免测试 |
| P5 | REACTION_EVENT_PROBE_ENABLED=false | 同上 + 内容安全字段审查 |
| P6 | 单群开 | 用户确认 + 人类评审达标 |

## 11. 不得改动清单与风险提示

**不得改动**：真实 @ 必须回应合同；`skip_reply`/`choose_delivery` 语义；人设文件与模型
路由；记忆存储结构；每群速率限制；私聊/主动轰炸关闭；SSRF/删除/群隔离；guard 除
P2-9 那一行文案外的任何逻辑；`turn_understanding.py` 的既有校验语义（P1 起理解层 anchor
扩展是后续独立阶段，本计划不动）。

**风险提示**（执行时注意，不自行解决）：
- p 初值 0.2/0.5 是假设，不得在 P3/P4 自调；
- 多轮理解+要点后的 deadline（20-30s）是否够用，P2 实测后向用户报告数据，不改默认值；
- "能答却不说话"的对照沉默是设计特性，文档/群里说明由用户负责，Codex 不得加提示语；
- 若某阶段与既有代码冲突（如 finish 指令分支、tool 上限表），按本计划语义适配并记录
  在阶段提交信息中，不改变冲突方原有行为。

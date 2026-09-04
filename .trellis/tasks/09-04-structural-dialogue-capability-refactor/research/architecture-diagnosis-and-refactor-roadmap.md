# 对话能力结构诊断与重构路线

## 1. 结论

QQ Hermes 当前的主要问题不是缺少某个提示词或功能，而是缺少统一、可追溯、
可回放的“对话语义内核”。项目已经实现参与判断、社会角色与动作、群风格、
用户偏好、会话节奏、自然度检查、反馈学习和分阶段发布，但这些能力没有围绕
同一份对话状态和计划合同协同；其中许多仍处于 Shadow、observe 或
metadata-only 状态，真实回复仍主要由 legacy 路径生成。

推荐采用：

> 模块化单体 + typed dialogue kernel + strangler migration。

保留当前进程、OneBot 边界、适配器和发送链，在旧路径旁建立强类型对话管线，
先回放和 Shadow，再按单变量门禁逐步移交控制权。不建议一次性重写，也不建议
默认串行增加远程 planner 或拆成多 Agent、微服务。

## 2. 范围与证据

本阶段只做架构诊断和迁移设计，不修改生产行为、不启动实现、不切换模型、
不调整群范围，不改变提示词、参与决策、发送或 OCR/搜索路由。

依据包括：

- qq_hermes_bridge/runtime.py 的真实事件、direct/proactive、工具、生成与发送编排；
- conversation_state.py、prompt_service.py、context_store.py、
  generation_service.py、model_output.py 等现有边界；
- style_learning 及群风格、用户偏好、反馈与 rollout 实现；
- codegraph、prompt evolution 方案、实现审计和 human A/B rubric；
- participation、social action、role/action reconciliation、language realization
  等既有研究记录；
- 内容安全的本地生命周期和延迟聚合。

本文只记录聚合结论，不包含群号、用户标识、原始消息、完整提示词、搜索证据、
URL、凭据或其他私有运行数据。

## 3. 当前系统画像

### 3.1 能力丰富，但没有形成生产闭环

项目已有 direct/proactive 回复、OCR、视觉、搜索、ReplyBrief、群风格、
用户偏好、session rhythm、自然度 guard、反馈信号、no-send replay 和多个
行为 Shadow。

但目标范围目前仍近似 Stage 0：

- legacy control 负责实际生成与发送；
- social_v2 主要是 metadata-only Shadow；
- group style 与 user preference 已有合格信号，但只 observe、不注入；
- feedback 有大量观测，但没有进入 apply；
- participation、social-action、role-action、language realization Shadow
  没有成为实际控制链；
- 更强 direct model 路由未成为生产基线。

所以“代码里能力很多”没有转化成“用户感知明显变好”。多个 Shadow 也不会自动
组合成一个更聪明的 Agent。

### 3.2 当前回复链近似如下

~~~text
OneBot event
  -> runtime normalization / filtering
  -> direct or proactive route
  -> flat recent context + optional summary/profile/style metadata
  -> scattered keyword/rule decisions
  -> optional OCR/search/model helpers
  -> prompt construction
  -> one model generation
  -> output parsing / naturalness guard / optional retry
  -> send
  -> partial statistics and feedback observation
~~~

各组件不共享一个不可变的回合语义对象。同一概念会在 proactive 热度、搜索策略、
conversation state、session rhythm、prompt、guard 和 feedback classifier 中被重复推断。

### 3.3 延迟证据约束了重构方式

最近一组 direct 聚合样本显示，端到端延迟约为 p50 5.7 秒、p95 15.5 秒；
其中生成约为 p50 4.8 秒、p95 14.5 秒。prompt build 和 queue 的 p95 是毫秒级，
搜索会在尾部样本中增加数秒。

因此，主要延迟不在本地编排，而在模型生成和部分搜索。结构重构不能默认采用
“理解模型 -> planner 模型 -> generator 模型”的串行链；低歧义正常路径应尽量
保留一次生成调用。

## 4. 根因排序

### P0：没有统一 ConversationFrame 与 DialogueState

置信度高，质量影响最高。

当前消息、引用、参与者、历史、OCR、搜索、风格和会话状态没有在入口处收敛成
唯一、冻结、带来源的回合快照。各模块从可变字典、全局状态或局部字符串中分别
取信息，导致：

- 指代、引用、话题连续性和被回复对象容易误判；
- 无法区分事实证据、规则猜测和模型推断；
- replay 难以复现当时真实输入；
- 搜索、规划、生成和校验可能基于不同上下文版本；
- 失败后无法定位是理解、计划、检索还是表达错误。

### P0：语义理解以分散的关键词和正则为主

置信度高，质量影响最高。

问题、吐槽、玩笑、情绪、纠正、技术求助和指代等主要由浅层规则识别。规则适合
高精度模式，却无法稳定覆盖省略、反讽、多轮承接、隐式纠错、群聊插话和多人指代。
各阶段又各自重猜一次，系统没有统一的“本轮语义解释”。

### P0：规划、生成和验证没有围绕同一合同闭环

置信度高，质量影响高。

既有 participation、role 和 action 研究证明了机械合同，但真实生成链没有被要求
消费一份统一 ReplyPlan。最终 guard 也不知道文本是否忠实执行了 addressee、
social action、事实边界和工具计划。于是可能出现：

- 事实大致正确，但社会动作不对；
- 计划正确，生成却改变对象或承诺；
- 文本读起来顺，但没有承接用户真正的话题。

### P1：上下文和记忆平铺、弱检索、弱溯源

置信度高，质量影响高。

上下文主要依赖最近约二十条消息和短摘要。archive 更接近写入记录，不是可检索的
episodic memory；人物信息主要靠昵称或关键词；缺少稳定话题线程、事实来源、
置信度与 TTL。增加上下文长度只会稀释信息，真正需要的是按当前话题和关系检索的
EvidenceBundle。

### P1：巨型编排与动态合同限制实验能力

置信度高，质量影响中高。

runtime.py 约 11,657 行、471 个函数、143 处环境读取，并大量使用 Any、可变字典
和宽泛异常捕获。intent、action、context 和结果经常通过动态字典传递。这直接造成：

- Shadow 与 control 难以保证消费相同输入；
- 字段含义和缺省行为难以审计；
- 单个判断可能跨越上下文、工具、生成和发送；
- 很难建立干净的单变量消融；
- 异常降级可能悄悄回到语义更弱的路径。

bridge.py 通过 exec 和 globals 保留测试、部署兼容，因此不能直接替换为普通 import；
必须保留兼容壳并采用 strangler migration。

### P1：反馈多，但缺少阶段归因

置信度高，质量影响中高。

现有 feedback 大多落入 unrelated，极少 observed，且没有 applied。用户不满意时，
系统无法判断原因属于不该说、回错人、社会动作错误、上下文遗漏、检索不足、
语言生硬还是延迟过长。没有 Outcome Attribution，学习就容易退化成不可验证的
全局风格调节。

### P2：现有实验多证明机制，尚未证明用户收益

置信度高，质量影响中。

Phase 01–03 证明 participation、action、reconciliation 的机械合同，但未影响生产。
Phase 04 的固定决策语言 no-send replay 没有显示 treatment 优势。当前自然度基线
主要证明 evaluator 能区分人工候选，并非生产对话质量证据。

所以不能以模块完成、测试通过或模型自评宣称提升；必须建立逐阶段归因、人类盲评
和小范围可见 rollout。

## 5. 方案比较

### A. 继续在 runtime 和 prompt 上打补丁

优点是改动小、回滚快，适合紧急修复明确模式。缺点是语义状态仍分散，规则冲突、
隐式降级和实验耦合继续增长，多轮承接与指代能力上限不变。

结论：保留作紧急手段，不作为主重构路线。

### B. 模块化单体 + typed dialogue kernel + 渐进替换

优点是统一理解、计划、生成和验证；不增加网络 hop；每个阶段均可 replay、
Shadow 和回滚；兼容当前启动方式；也为未来替换 Hermes 或模型供应商提供稳定 port。

代价是迁移期需要同时维护 legacy 与 typed 双路径，必须防止两者输入漂移。

结论：推荐。

### C. 事件驱动、多 Agent 或微服务重写

理论上边界更独立，但会增加网络延迟、状态一致性、追踪、成本和非确定性。当前
吞吐与团队规模没有证明其必要性，也难以遵守单变量实验。

结论：当前不推荐；只有模块化单体被真实负载证明成为瓶颈后再按 port 拆分。

## 6. 推荐目标架构

### 6.1 核心管线

~~~text
NormalizedEvent
  -> ConversationFrame
  -> EvidenceBundle
  -> DialogueState
  -> ParticipationDecision
  -> ReplyPlan
  -> PromptEnvelope
  -> GenerationCandidate
  -> ValidationResult
  -> OutcomeEvent
~~~

- NormalizedEvent：平台无关消息、发送者、范围、引用、附件和时间。
- ConversationFrame：冻结的本轮视图，含相关历史、参与者、话题和可用能力。
- EvidenceBundle：OCR、搜索、记忆和引用解析，带来源、时效、置信度和 deadline。
- DialogueState：话题线程、speech act、情绪/立场、未解决问题、指代和承诺。
- ParticipationDecision：speak/silence、原因码、置信度和策略版本。
- ReplyPlan：addressee、social action、目标、必答点、禁止断言、工具需求和预算。
- PromptEnvelope：由 plan 与 evidence 编译，不在这里重新做业务判断。
- GenerationCandidate：文本、模型能力、耗时、停止原因和来源。
- ValidationResult：计划一致性、grounding、自然度、安全与 repair/fallback 决定。
- OutcomeEvent：是否发送、延迟、后续反应、人工标签及阶段责任。

### 6.2 建议责任边界

~~~text
domain/       immutable events, evidence, decisions, plans, outcomes
application/  DialogueOrchestrator, budget, cancellation, stage machine
context/      frame builder, thread tracker, reference resolver, working memory
memory/       episodic facts, relationships, group culture, retrieval
planning/     participation, social action, addressee, reply/tool planning
generation/   capability router, prompt compiler, candidate generation
validation/   plan consistency, grounding, naturalness, safety
learning/     outcome attribution and human labels
adapters/     OneBot, model, search, vision, SQLite
experiments/  Shadow, replay and experiment-only metrics
~~~

这只是目标责任边界，不要求首阶段一次创建所有目录。

### 6.3 ApplicationContext

建立进程级 ApplicationContext，集中 settings、provider/store/clock/logger ports、
有界缓存、rollout registry 和 orchestrator。迁移期由 adapter 从现有 globals 构造；
新 domain 对象不得读取环境变量或隐式全局状态。

### 6.4 ConversationFrame 是第一架构接缝

Frame 不能只是把字典换成 dataclass。它必须明确：

- 当前消息引用或纠正了谁；
- 当前属于哪个 thread，哪些历史相关；
- 谁是 addressee 候选；
- OCR、视觉、搜索、记忆是完成、超时还是不可用；
- 哪些是事实，哪些是低置信推断；
- 使用了哪个 schema、builder 和策略版本；
- replay 能否重建语义等价输入。

Frame 形成后不可变。异步证据通过新 EvidenceBundle 或 revision 表达，不能原地修改
共享字典。

### 6.5 记忆要从“更多历史”转向“带来源检索”

- working memory：当前线程的未解决问题、近期承诺与活跃参与者；
- episodic memory：带来源回合、时间、置信度和 TTL 的历史事件；
- relationship/group culture：稳定偏好与群规范，需样本门槛并允许撤销。

所有记忆必须区分 observation 与 inference。现有 archive、people 和 style 可先作为
adapter 数据源，无需立即迁移存储。

### 6.6 路由按能力、风险和预算

低歧义低风险回合保持一次快速生成；视觉问题复用视觉证据；时效问题在预算内搜索；
高歧义指代或复杂纠错只有在 Shadow 证明收益后才允许受控语义解析。provider 失败
必须返回显式 degraded result，不能隐式换成能力未知的路径。

## 7. 迁移路线

### Phase 0：阶段归因 replay 与 telemetry

建立内容安全的 turn id、阶段时序、schema/version 摘要，以及 understanding、
planning、retrieval、generation、validation、send 的结果码。

门禁：control 输出与发送完全等价，开销有界，关闭后零行为影响。该阶段是支撑，
不算一次对话能力改善。

### Phase 1：最小 typed seam 与 ApplicationContext

从 direct/proactive 入口提取 NormalizedEvent、最小 ConversationFrame 和 typed
intent/result，旧实现保留为 adapter。

门禁：golden replay 等价；模型、工具、prompt、调用次数和发送不变；新合同能明确
timeout、missing 和 fallback；bridge.py 兼容壳不被破坏。

### Phase 2：歧义、指代和 continuity 语义规划 Shadow

这是第一个真正的行为研究阶段。固定同一 ConversationFrame，只比较：

- control：现有关键词/正则与上下文判断；
- treatment：结构化解析 thread、reference、speech act、addressee candidate、
  unresolved intent 和 confidence。

不得改变 participation、生成模型、prompt、搜索、最终上下文或发送。若使用远程
语义模型，只能在候选歧义样本异步 Shadow，不延迟真实回复。

挑战集至少覆盖省略主语、多轮承接、引用与表面对象不一致、多人指代、纠正、
反问/吐槽/玩笑与真实求助边界、话题切换后返回旧 thread。

通过门禁：

- 冻结、互盲的人类标签集；
- treatment 在 reference/thread/addressee/intent 关键错误率上优于 control；
- 高风险子集不退化；
- 有足够跨时段匿名真实 Shadow 样本；
- 超时、失败和低置信安全回到 control；
- 正常低歧义回合不新增串行远程调用。

若失败，保留负面证据并停止该变量，不在观察结果后改模型、样本或门禁。

### Phase 3：topic thread 与 episodic retrieval Shadow

固定 participation、planner 和 generator，只比较平铺最近历史与 thread-aware
retrieval。门禁是承接正确率、遗漏事实、错误召回、来源覆盖、token、延迟和删除能力。

### Phase 4：统一 ReplyPlan 和 plan-consistency

将 participation、role/action、addressee 和工具事实需求统一进 ReplyPlan。
必须拆成三个实验：先比较 plan，再固定 plan 比较 realization，最后固定生成比较
validator；不得同时改 planner、prompt、模型和 validator。

### Phase 5：能力感知模型路由与统一预算

把 OCR、搜索、记忆与模型纳入 deadline/cancellation。以端到端 p50/p95、
首次成功率、工具调用率、超时降级、事实质量和成本为门禁。

### Phase 6：Outcome Attribution 与人类闭环

将用户后续行为和人工标签归因到具体阶段。只有 attribution 和样本门槛满足后，
group culture 或 user preference 才能逐项从 observe 进入 apply。

### Phase 7：小范围可见 rollout

顺序为冻结离线集、no-send replay、runtime Shadow、批准的人类盲评、独立且默认
关闭的小范围可见实验、分阶段扩大。每次只改变一个变量。

## 8. 测量与成功标准

| 层 | 核心指标 | 典型失败 |
| --- | --- | --- |
| Frame | 引用、线程、参与者覆盖 | 漏掉相关历史 |
| Understanding | intent、speech act、reference、correction | 指代错人 |
| Participation | speak/silence precision/recall | 不该插话 |
| Planning | addressee/action/required-points | 回错人或动作错 |
| Retrieval | evidence recall、false retrieval、provenance | 忘事或串话题 |
| Generation | plan adherence、grounding、人类偏好 | 文本跑偏 |
| Validation | defect catch、false rejection、repair success | 漏检或过度重试 |
| Outcome | 继续率、纠正率、负反馈率、人工胜率 | 用户放弃或纠正 |
| Runtime | e2e p50/p95、generation p95、timeout | 回复过时 |

新增模块、单测通过、模型自评、Shadow 能运行、人工 bad candidate 得分更低，都不能
单独证明对话提升。必须包含 control 对照、关键子集、不成功与 fallback 样本。

## 9. 主要风险与控制

- 双路径漂移：control/treatment 必须由同一冻结 Frame 派生并记录 schema/version。
- 表面类型化：合同必须表达来源、置信、deadline、missing 和 error semantics。
- 模型调用变多：低歧义路径维持一次生成，Shadow 异步，以 e2e p95 为硬门禁。
- 记忆隐私与错误固化：最小存储、TTL、来源、置信、删除，推断不得冒充事实。
- 一次性重写：legacy 保持可运行 control，每阶段独立开关、记录、门禁和回滚点。
- 基础设施冒充改善：Phase 0–1 只算支撑，Phase 2 才是首个行为收益候选。

## 10. ADR-lite

- 决策：模块化单体 + typed dialogue kernel + strangler migration。
- 状态：Accepted；Phase 0 子任务已启动，但完整重构计划仍未完成。
- 理由：根因是语义状态与合同分散，而生成已主导延迟。
- 拒绝：持续堆叠 prompt/regex、一次性重写、立即微服务化或多 Agent 化。
- 后果：短期维护双路径，但每次控制权移交均可 replay、Shadow、门禁和回滚；
  未来替换 Hermes、模型、搜索或存储只需实现稳定 port。

## 11. 推荐首个实现任务

已授权的首轮实施顺序为：

1. Phase 0 支撑存档点：内容安全的阶段归因与确定性 replay，control 输出完全
   不变；
2. Phase 1 结构等价存档点：建立最小 ConversationFrame、NormalizedEvent 和
   ApplicationContext 接缝，模型、工具、prompt、调用次数和发送不变；
3. Phase 2 行为 Shadow 存档点：固定同一 Frame 后，只比较 legacy semantic
   rules 与“歧义/指代/被回复对象/话题连续性” planner。

首个行为实验不得同时启用 style、preference、feedback apply、更强生成模型、
搜索变化、prompt 变化或可见发送。

## 12. 限制与本阶段结果

- 聚合指标不能替代逐回合人类质量判断；
- 当前自然度挑战集较小，需新建歧义、连续性和多人指代冻结集；
- planner 采用规则、本地模型或远程模型，应由独立质量与延迟证据决定；
- 新目录与旧测试兼容成本应在 Phase 1 单独测量；
- 本阶段没有提交或部署点。

本阶段仅形成结构诊断、目标架构、迁移路线、门禁和首个行为实验建议。没有修改
运行时、prompt、模型、上下文、工具、参与决策或发送行为。

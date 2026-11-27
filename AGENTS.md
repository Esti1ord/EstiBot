<!-- TRELLIS:START -->
# Trellis Instructions

These instructions are for AI assistants working in this project.

This project is managed by Trellis. The working knowledge you need lives under `.trellis/`:

- `.trellis/workflow.md` — development phases, when to create tasks, skill routing
- `.trellis/spec/` — package- and layer-scoped coding guidelines (read before writing code in a given layer)
- `.trellis/workspace/` — per-developer journals and session traces
- `.trellis/tasks/` — active and archived tasks (PRDs, research, jsonl context)

If a Trellis command is available on your platform (e.g. `/trellis:finish-work`, `/trellis:continue`), prefer it over manual steps. Not every platform exposes every command.

If you're using Codex or another agent-capable tool, additional project-scoped helpers may live in:
- `.agents/skills/` — reusable Trellis skills
- `.codex/agents/` — optional custom subagents

Managed by Trellis. Edits outside this block are preserved; edits inside may be overwritten by a future `trellis update`.

<!-- TRELLIS:END -->

## Current User-Directed Priority (2026-09-20)

The user explicitly reprioritized improvements as memory first, web search
second, and image recognition third, and approved phased implementation inspired
by WeiJingBot. This overrides the earlier OCR-only active-priority text below;
preserve its frozen evidence but do not let it interrupt the approved memory work.
The first task is `09-20-small-group-memory-recall`. Prefer simple small-group
solutions: reuse existing storage, switches and prompt owners; avoid redundant
defensive layers and needless refusal. Retain group isolation, secret protection,
effective deletion, bounded spending and rollback. The user explicitly consented
to sending minimal relevant history from the new test group to the configured
official DeepSeek API for memory answers. This does not authorize cross-group
history transfer or restoring proactive speech. Stop at meaningful checkpoints
for review before adding the next variable.

## User-Authorized Web Search Inputs (2026-10-11)

The user explicitly permits Esti to derive search terms from each group's full
conversation context, send the selected terms (including selected group information)
to the existing external search services, and read model-selected public URLs.
Do not ask again for this class of data-flow permission in this project. This
supersedes earlier public-only query-projection/privacy restrictions for web tool
inputs. Let the answering model choose query, URL, continuation and completion;
do not add topic keyword vetoes, sufficiency scores or a mandatory query rewriter.
Keep credentials protected, public-URL/SSRF validation, group separation, deletion,
existing cost/time fuses and private/proactive switches. This permission does not
merge groups, enable private/proactive speech or authorize unrelated external actions.

## Current Small-Group Design Preferences (2026-09-21)

The user explicitly stopped using Trellis skills and requested highly autonomous,
WeiJing-inspired web tools. Do not reintroduce Trellis skill/task ceremony for
this work unless the user requests it. Models should decide search topics,
queries, page reads and completion; avoid hidden keyword vetoes or sufficiency
scores overriding their decisions in the autonomous mode.

When comparable overly conservative limits impede ordinary use without measured
justification, reasonably relax or remove them in the relevant work, with tests.
Audit every layer of a limit (configuration, normalization, parsing, rendering),
not just its visible setting. Prefer usable partial results with honest
truncation/error information to discarding successful work. Keep proportionate
timeouts/request-cost bounds, credentials protection, effective deletion,
group-data isolation and SSRF protection. This is not permission to enable private
messages or proactive speech, expand historical-memory consent, or perform
unrelated sweeping changes.

## Earlier User-Directed Research Priority: OCR and Image Recognition

自 2026-07-26 起，用户已明确把当前研究优先级调整为：持续改进 QQ Hermes
的 OCR 与图片识别延迟、可用性、可靠性和安全降级能力。在用户再次明确改变方向前，
后续 Agent 必须把该目标视为当前 active goal。

截至 2026-09-06，当前 07-26-optimize-ocr-image-recognition 任务及其
Phase 13 background semantic redundancy Shadow、Phase 14 semantic model-only
ablation、Phase 15 semantic prompt-only reliability ablation、Phase 16 paired
background confidence-expansion Shadow、Phase 17 cross-restart live-gate
auditability、Phase 18 direct visual semantic-grace Shadow gate、Phase 19
local OCR angle-classifier confirmation 和 Phase 20 direct local fast-path
inclusion Shadow gate、Phase 21 ambiguous local-miss semantic-grace
eligibility expansion、Phase 22 local detector max-side confirmation、Phase 23
local two-tile recovery confirmation，以及 Phase 24 local empty-stage
attribution Shadow，
与改进 OCR/识图的目标没有较大偏差，原因是：

- 生产证据已将主要剩余延迟定位到 semantic provider，而非 fetch、preprocess、
  queue 或 local OCR；
- Phase 13 只增加默认关闭、对发送和最终上下文无副作用的冗余观测，为后续在严格
  门禁下减少不必要 semantic 调用提供真实流量证据；
- 该阶段保持 provider 调用次数、返回结果、参与决策、语言生成和发送行为不变，
  并保留独立统计、隐私边界、回滚开关与后续实际省略门禁；
- Phase 14 只比较 semantic OCR 模型变量，并已如实冻结未通过可靠性门禁的负面
  结果，没有为追求正向结论而重跑、放宽门禁或切换生产模型；
- Phase 15 只比较 semantic OCR 提示词变量，固定模型、端点、凭据、预处理、
  payload、deadline、token 和结果上限，通过离线夹具与唯一一次受控 live 消融评估
  文本召回、视觉召回、延迟和安全边界，且本阶段不直接修改生产路由；
- Phase 16 只在同一后台 local/semantic 信号上比较冻结的 `0.80` 置信度控制与
  `0.60` treatment，单独聚合 treatment-only 一致性证据；它不省略、延迟或重复
  semantic 调用，不改变最终上下文、提示词、参与决策、语言生成或发送结果，并把
  任何实际调用抑制留给满足样本量、时间跨度和 Wilson 下界门禁后的独立阶段；
- Phase 17 只修复上述 live gate 的跨重启可审计性：持久化固定 owner-error
  证据，并用只读、内容安全的流式评估器计算样本量、时间跨度、Wilson 下界和匿名
  配对门禁；它不改变 OCR 阈值、群范围、local/semantic 调用、上下文或发送，也不能
  把评估结果直接变成 dispatch 决策；
- Phase 18 只投影明确视觉提问在当前 local/cache 快路径之后额外等待固定 6 秒时，
  已经在运行的同一 semantic 任务能否及时完成；它复用现有 direct Shadow 和内容安全
  统计，本阶段不延迟回复、不新增 provider 调用、不修改提示词、上下文、语言或发送，
  只有跨重启样本、时间、可靠性、Wilson 和延迟门禁通过后才允许规划独立可见实验；
- Phase 19 只比较 local RapidOCR 的 `use_angle_cls=false/true`，用与探索探针不重叠
  的 invented 方向夹具确认旋转文字召回和 1.2 秒预算内延迟；只有一次性确认门禁通过
  才修改现有私有布尔配置，provider、semantic 调用、提示词、上下文和发送保持不变；
- Phase 20 只在真实 direct OCR wait 上配对观察现有 1200 ms control，并投影同一已运行
  local/cache 任务若总等待 1600 ms 的捕获差异；本阶段不延迟回复、不新增任务、下载、
  OCR/provider 调用或重试，只有样本、跨度、Wilson、增益、额外等待、错误和匿名配对
  门禁通过后才允许规划独立可见实验；
- Phase 21 固定 Phase 18 的 6000 ms semantic grace、既有 provider 任务、成功判据和
  全部门禁，只把 projected eligibility 从明确 visual 扩展到 ambiguous 且 local 不可用的
  treatment-only 人群；它复用既有内容安全 completion，不新增运行时调用、不改变 1200 ms
  prompt wait、上下文或发送，并要求新旧人群分开聚合，不能用 visual 样本稀释新门禁；
- Phase 22 只比较 local RapidOCR 的 detector max-side `1024/1600`，固定已部署的
  angle classifier、置信度、模型文件、图片字节、warmup、调用顺序、结果限制和 1200 ms
  预算，用全新 invented 小字、长截图和密集布局夹具做一次性召回/延迟确认；只有冻结
  门禁通过才允许修改既有私有配置，`1024` 是立即回滚，不触及 semantic、prompt、
  context、参与、语言或发送；
- Phase 23 只比较相同 1024 detector 下的完整图单次 local OCR 与两块重叠长轴切片
  后合并，固定 angle classifier、置信度、模型文件、源图片、评分和结果限制，并把切片
  解码/编码时间计入 1200 ms；唯一运行虽提升召回并满足全部延迟门禁，但只改善两个而非
  冻结要求的三个恢复族，因此以 `selected=none` 关闭，不允许调参、重跑、真实 miss
  Shadow 或直接改变生产回复；
- Phase 24 只在默认关闭时观察同一次 RapidOCR 调用既有 score-filter 边界，把
  `no_text` 归因到固定 detector/recognizer/below-confidence/sanitizer/unavailable
  阶段；它不新增 OCR/provider 调用，不改变阈值、结果、prompt、context、参与、语言
  或发送，跨重启门禁只允许选择下一项 invented-only 实验，不能直接授权生产行为；
- 上述实现、测试、规范、受控 smoke/live、健康检查、研究记录和可回滚提交，均用于
  定位或改善 OCR/识图的延迟、召回、可靠性与安全降级，不修改群聊参与决策或语言
  实现，因此当前工作不构成对 OCR/识图 active goal 的较大偏离。

本次复核声明（2026-07-28）：Phase 20 已实现并部署无副作用 Shadow，首个真实
candidate 证明 local OCR 在预算内返回 no-text，而同一 semantic continuation 数秒后成功；
该 miss 不是 fetch、preprocess、scheduler 或 1200 ms local wait 导致。用户已要求继续推进，
因此 Phase 21 只冻结一个新的 eligibility 变量，用既有 direct semantic completion 测量
ambiguous/local-miss 人群是否值得同一 6000 ms grace。它不改 Phase 20 门禁，也不扩展到
群聊参与、社会动作、语言实现或无关基础设施。后续若工作不能直接改善或测量 OCR/识图
的延迟、捕获率、召回、可靠性或安全降级，应停止该分支并回到最近的 OCR 行为缺口；
本声明本身不算完成一次行为改进。

本次复核声明（2026-07-29）：Phase 21 的首个 ambiguous/local-miss 样本证明既有
semantic continuation 即使成功也超过冻结的 6000 ms grace，因此继续扩大 semantic wait
不是最近的有效行为缺口。Phase 22 转向本地 detector 分辨率，只测量 `1024/1600` 对小字、
长截图和密集布局召回及 1200 ms 内延迟的影响；它不改变群聊参与、社会动作、语言实现、
semantic provider 或发送链。该阶段若门禁失败将保留负面证据并停止该变量，不以调参、
重跑或放宽门禁制造正向结论，因此当前工作仍直接服务 OCR/识图 active goal，没有较大偏离。

本次复核声明（2026-09-06）：Phase 20 已积累 48 个跨 38 天真实候选，现有 1200 ms
控制捕获 45 个且 1600 ms 投影没有新增捕获；Phase 16/17 的 0.60 背景置信度扩展也在
195 个成功样本上因 Wilson agreement 远低于门禁而终止。Phase 22 的 1600 detector
没有召回增益，Phase 23 的两块切片虽提升召回并满足延迟门禁，却未满足冻结的恢复族
广度，因此两者都不部署。现有安全统计仍把 360 次 background 与 3 次 direct local
empty 折叠为 `no_text`，Phase 24 因而只补齐同一次推理内部阶段的无副作用归因，禁止
第二次 OCR、私有图片回放或阈值变化；其自然流量门禁只能规划与主导原因严格对应的
独立离线变量，不能改变生产回复，所以仍直接服务 OCR/识图可靠性目标。

本节在当前 OCR goal active 期间优先于下文关于“当前首要研究任务”“Current
Required Step”和参与研究优先级的冲突性表述。下文群聊参与/沉默研究仍是项目长期
行为方向和后续候选主线，但不得用来中断已经由用户明确授权的 OCR/识图优化任务。
OCR 阶段仍须遵守单变量实验、默认无副作用、隐私、负面证据保留、独立研究记录、
门禁、回滚和较大存档点审查要求。

## Project Core Research Goal (Long-Term)

除非用户明确改变方向，后续 Agent 必须把本节视为项目的核心任务和防偏航
约束。

项目的长期工程目标是：以 `qq-hermes` 为独立运行平台，逐步减少并最终清零
对 Hermes 的功能依赖。当前的首要研究任务则是：严格按
`docs/calibrated-group-chat-participation-research-protocol.md` 改进群聊 Agent，使它能像真实
群友一样判断何时说、何时沉默、对谁说、采取什么社会动作，最后才用简短、
自然、贴合关系和当前语境的语言表达。

去 Hermes 依赖是长期平台边界，不是当前消融实验中可以任意加入的变量。除非现有
依赖直接阻塞当前行为实验，不得以大范围解耦、通用基础设施重构或能力扩建代替
当前群聊行为主线。

### Required Research Topology

研究必须按以下拓扑关系逐层推进，不得跳层或在同一阶段混入多个变量：

1. `participation`：未被直接点名时判断 `speak/silence`，把沉默视为正式动作；
2. `social role/action`：在参与结果固定后，选择角色、社会动作和被回复对象；
3. `language realization`：在前两层冻结后，才研究如何生成像真实群友的自然口语；
4. `controlled online validation`：离线回放与 Shadow 门禁通过后，才允许独立、可回滚的小范围
   可见实验。

联网搜索、提示词风格学习和 Hermes 解耦只能在它们对当前层构成明确、独立且可识别的
实验变量时引入，不得与参与、社会动作或语言实现的首轮消融混合。

### Frozen Checkpoints and Current Required Step

以下已完成存档点必须视为冻结基线，不得为了让后续结果更好看而回头调参：

- Phase-01：A4/A5 participation social-role runtime Shadow，实现提交 `a18ef62`，
  记录提交 `3ba0688`；
- Phase-02：fixed-speak social-action `ReplyBrief` runtime Shadow，实现提交
  `98a979d`，记录提交 `417dd6e`。
- Phase-03：role→action reconciliation runtime Shadow，预实现冻结提交
  `fb16aca`，实现提交 `2cea549`。

当前已到达 Phase-03 较大存档点，必须暂停新变量并等待用户审查。审查通过后，
下一个允许规划的独立阶段是 **Phase-04：fixed-decision language realization Shadow**，
目标是在 participation、social role、reconciled action、addressee 和事实条件全部冻结后，
只比较最终语言实现是否更像真实群友。

Phase-04 在开始实现前必须先创建新 Trellis 任务和新研究文档，冻结基线、唯一语言
变量、挑战集、自然度判据、事实/安全不退化门禁和人类评价边界。首轮仍必须
默认关闭、不发送；不得同时修改参与、角色、动作、搜索、模型或生产路由，也不得仅凭
模型自评宣称“更自然”。

### Research Priority and Anti-Drift Rules

- 行为实现与真实运行闭环高于离线评估，离线评估高于文档整理，文档整理高于一般
  基础设施扩建。只要行为主线没有被实际阻塞，就不得用低优先级工作替代它。
- 每个阶段必须说明它直接改善哪个核心行为指标。无法建立直接因果关系的工作不得
  作为主研究阶段继续推进。
- 每次实验原则上只改变一个可识别变量，并保留明确基线、对照、测试、指标、隐私
  边界、回滚点和下一阶段门禁。
- 仅新增文档、证明材料、Git 溯源、签名、文件描述符或挂载证据，不算完成一次核心
  行为改进。此类工作只有在它阻塞运行时实验、复现、隐私或安全验证时才允许有界
  开展；得到足以解除阻塞的证据后必须立即返回行为主线。
- 已有失败或负面证据应保留，不得为了让结果好看而删除或改写；但也不得围绕同一
  失败无限延伸新的证明链。
- 一个“较大改进存档点”至少应包含：一个已接入运行时或 Shadow 路径的行为变量、
  对应消融或对照、自动化验证、实测或回放指标、独立研究记录以及可回滚提交。
- 每到一个较大存档点，暂停后续变量引入，向用户总结相对上一个存档点的行为变化、
  数据、限制和提交位置，等待审查。
- 当前根 goal 保持 `active`。不得因单一 Phase 完成、测试通过或文档完整而停止；
  只有用户明确要求或核心研究目标已完成时才能将其结束。
- 不得因为局部测试通过、研究文档完整或基础设施证据充分而宣告根 goal 完成。只有
  核心行为目标已经进入实际链路并经过协议要求的验证，才可以停止或完成 goal。
- 每次开始或恢复研究前，先用一句话检查当前工作是否直接服务上述核心目标；发现
  偏航时，停止继续扩展偏航链，保留现有证据，并把下一步重定向到最近的行为缺口。

## Research Implementation Records

For this research program and future research-oriented implementation work,
every implementation phase or materially distinct experiment must create a new,
standalone research document. Do not record multiple phases only by appending to
an earlier document.

Each document must describe, in enough detail to reproduce and audit the work:

- the phase goal, hypothesis, and scope;
- the baseline, variables, feature groups, and experimental conditions;
- the implementation changes and important design decisions;
- privacy, safety, observability, and rollback boundaries;
- tests, commands, datasets or fixtures, results, and known limitations;
- the exact commit or rollback point once available;
- follow-up questions and the gate for the next phase.

Store these documents with the active Trellis task under its `research/`
directory unless the task defines a stricter location. Never include secrets,
private identifiers, raw chat content, prompts, search evidence, URLs, or other
sensitive runtime data in them.

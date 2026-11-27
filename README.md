# qq-hermes：独立 QQ 聊天机器人服务

`qq-hermes` 是一个基于 FastAPI、NapCat/OneBot v11 和 OpenAI-compatible HTTP API 的 QQ 群聊机器人。仓库名与 Python 包名作为项目 namespace 保留；模型生成、联网搜索、OCR、上下文、主动发言、管理页和可观测性都由本服务直接实现。

## 架构

```text
NapCat / OneBot v11
        |
        v
bridge.py -> qq_hermes_bridge/runtime.py
        |
        +-> event/queue/proactive routing
        +-> typed SearchRuntime v2 -> bounded evidence
        +-> conversation_state -> ReplyBrief
        +-> participation_shadow -> opt-in aggregate A4/A5 comparison
        +-> social_action_shadow -> fixed-speak ReplyBrief comparison
        +-> role_action_shadow -> fixed role/action reconciliation
        +-> language_realization_shadow -> same-model paired no-send generation
        +-> group/user/session style resolution
        +-> prompt_rollout -> live renderer + optional metadata-only shadow
        +-> prompt_service -> one model generation path
        +-> naturalness/output guards -> outbound OneBot send
        +-> bounded feedback + aggregate admin/metrics
```

核心边界：

- 文本生成只走 OpenAI-compatible HTTP，不存在外部模型 CLI 或会话数据库回退。
- 联网搜索由 bridge 决策、清洗查询、调用 provider、规范化证据，再把有边界的证据交给最终生成。
- OCR 使用独立的图片模型路由，不继承文本模型的 provider、URL 或 API key。
- 每个 direct 或 proactive intent 最多发送一条最终回复；搜索失败不会先发送“稍后告诉你”。
- prompt rollout 只决定 renderer、阶段与学习层是否生效，不改变搜索、模型或发送预算。shadow 只在本地编译候选 prompt 元数据，不发起第二次搜索、模型生成或 QQ 消息。
- 参与决策 Shadow 默认关闭且要求显式群白名单；它用同一有界窗口比较阈值 16 的 A4 与 revised-role-only A5，只输出聚合计数，生产主动评分仍独占排队和发送决定。
- 社会动作与角色调和 Shadow 也默认关闭；它们只复用上游精确对象并输出聚合差异，不将 treatment 传入生产 prompt、模型、搜索、队列或发送。
- 固定决策语言实现 Shadow 仅在前三层全部启用后运行：同一 reconciled `ReplyBrief`、上下文和 primary HTTP 配置生成 control/treatment pair，禁用 fallback，后台容量默认 2；两个候选只在内存中完成确定性评估，永不发送或持久化。
- 日志、runtime stats、metrics 和 admin state 不记录 prompt、聊天内容、搜索查询/结果、OCR 文本、provider URL、API key 或响应正文。

完整模块关系、信任边界、持久化和回滚路径见
[docs/codegraph.md](docs/codegraph.md)。

### Prompt 与群聊自然度流水线

social_v2 / `reply_brief` 的 direct 与 proactive 路径共用同一套核心解析器；
当前 Stage 0 的 live legacy control 保持冻结行为，social_v2 只做 shadow 编译：

1. `conversation_state.py` 根据当前事件和有界上下文生成 typed `ReplyBrief`，先确定回答、接梗、安慰、澄清、反对或主动插话等 social act。
2. `style_learning/` 只提供满足门槛的抽象群文化与用户交互偏好；`session_rhythm.py` 提供不落盘的当前群聊节奏。当前消息、事实和管理员禁用始终优先。
3. `prompt_rollout.py` 解析当前群是否进入 rollout、使用哪个 renderer、以及 Stage 0–4 哪些层可以注入。
4. `prompt_service.py` 编译 legacy/envelope/social_v2 prompt。被选择的 live prompt 只进入一次模型请求；shadow candidate 只提取固定大小、差值、section 和 truncation 元数据后立即丢弃。
5. `model_output.py` 执行确定性的自然度与安全检查。direct 最多做一次有针对性的修复，proactive 不自然时直接沉默。
6. 只有成功发送后，`style_learning` feedback tracker 才可能记录有界、不可逆、无内容的反馈关联。

### 四种适应生命周期

| 生命周期 | Owner | 保存内容 | 生命周期 |
|---|---|---|---|
| 稳定身份 | `base_persona.md` / `persona_service.py` | 受控 persona 文本 | tracked 或管理员显式修改 |
| 群文化 | `style_learning/repository.py` | 固定枚举、计数、置信度、审核状态 | 每群持久化，可迁移/重置 |
| 用户交互偏好 | `style_learning` user profile | 六类有界偏好和不可逆 speaker key | 每群隔离、过期、可禁用 |
| 当前会话节奏 | `session_rhythm.py` | 长度、速度、活跃度、情绪等聚合状态 | 仅内存，TTL/换题后消失 |

原始聊天、模型回复、搜索证据和 OCR 文本都不是 style profile。

## 目录

```text
qq-hermes/
├── bridge.py                         # 部署兼容入口，保留 bridge:app
├── qq_hermes_bridge/
│   ├── runtime.py                    # FastAPI、路由、队列 worker、运行时编排
│   ├── model_routing.py              # 文本和图片模型的唯一配置解析入口
│   ├── model_client.py               # OpenAI-compatible 文本 HTTP 客户端
│   ├── generation_service.py         # provider-neutral 文本生成接口
│   ├── search_config.py              # 搜索配置
│   ├── search/runtime.py             # 唯一搜索 facade、subject memory 与安全 telemetry
│   ├── search/orchestrator.py        # bounded typed plan state machine
│   ├── search/cache.py                # per-route intent TTL cache and single-flight
│   ├── search/circuit.py              # per-route classed circuit/backoff/recovery
│   ├── search/providers/             # Tavily / AnySearch / loopback SearXNG adapters
│   ├── vision.py                     # OpenAI-compatible OCR/图片理解
│   ├── image_preprocess.py            # 有界图片解码、规范化与内容 identity
│   ├── ocr_scheduler.py               # fetch/preprocess/provider 分阶段容量与优先级
│   ├── conversation_state.py         # ReplyBrief 与 direct/proactive social state
│   ├── participation.py              # offline candidate/features/A0-A5 ablation contracts
│   ├── participation_shadow.py       # opt-in runtime A4/A5 aggregate-only Shadow adapter
│   ├── social_action_shadow.py        # fixed-A5-speak aggregate ReplyBrief Shadow
│   ├── role_action_shadow.py          # fixed Phase-02 role/action reconciliation Shadow
│   ├── language_realization_shadow.py # fixed-decision paired no-send language Shadow
│   ├── participation_eval.py         # schema-v1/v2/v3/v4/v5 aggregate synthetic evaluator
│   ├── participation_study.py        # calibration split / held-out / cluster-bootstrap study
│   ├── participation_role_study.py   # fixed-threshold paired A4/A5 role evaluation
│   ├── participation_factorial_study.py # role × rejection factorial attribution
│   ├── participation_expanded_fixture.py # frozen 270-case schema-v3 generator/check
│   ├── participation_expanded_study.py # frozen schema-v3 blind-open evaluation
│   ├── participation_final_fixture.py # untouched 180-case schema-v4 final freeze
│   ├── participation_role_robustness_study.py # train/calibration-only six-condition selection
│   ├── participation_final_study.py # read-only hash-gated schema-v4 final evaluator
│   ├── participation_probability_fixture.py # frozen four-partition schema-v5 generator/check
│   ├── participation_probability.py # pure probability contracts/numerics/metrics/actions
│   ├── participation_probability_study.py # Phase-10B allowlisted development orchestration
│   ├── participation_probability_final_study.py # parameter-unpinned Phase-10C gate
│   ├── participation_risk_construct_fixture.py # schema-v6 Phase-11A construct freeze
│   ├── participation_risk_construct.py # pure Phase-11 structural-hazard measurement
│   ├── participation_risk_construct_study.py # allowlisted R0-R6 construct study
│   ├── participation_risk_construct_final_study.py # hash-gated Phase-11 final evaluator
│   ├── human_participation_annotation.py # Phase-12 offline annotation contracts/metrics
│   ├── human_participation_annotation_study.py # mechanical-only aggregate rehearsal
│   ├── human_participation_annotation_rehearsal.py # Phase-12C M0-M4 directional rehearsal
│   ├── human_annotation_governance.py # Phase-13B offline opt-in/lifecycle governance
│   ├── human_annotation_governance_study.py # invented G0-G9 governance mechanics
│   ├── human_annotation_governance_rehearsal.py # source-bound tracked governance envelope
│   ├── participation_power.py # Phase-14 complete-group power planning
│   ├── participation_power_rehearsal.py # source-bound one-shot power evidence
│   ├── prompt_envelope.py            # typed provider-neutral prompt/message IR
│   ├── prompt_service.py             # legacy/envelope/social_v2 prompt compiler
│   ├── prompt_rollout.py             # immutable rollout policy/stage/sticky assignment
│   ├── prompt_rollout_runtime.py     # env 解析、shadow metadata、aggregate observer
│   ├── prompt_rollout_release.py     # aggregate-only release gate
│   ├── prompt_rollout_blind_ab.py    # offline blind A/B importer
│   ├── prompt_rollout_canary.py      # offline validate/stage/simulate/rollback drill
│   ├── style_learning/               # 群/用户风格、反馈、SQLite 与 admin contracts
│   ├── session_rhythm.py             # bounded ephemeral group rhythm
│   ├── persona_service.py            # 安全 persona 管理
│   ├── style_preview.py              # side-effect-free synthetic preview
│   ├── context_store.py              # 群上下文和摘要
│   ├── metrics.py                    # dependency-free Prometheus exporter
│   └── admin_view.py                 # 内容安全的本地管理页
├── groups/                            # 私有群配置与 persona/knowledge/learned memory
├── scripts/                           # 运维辅助脚本
├── docs/codegraph.md                  # canonical architecture/code graph
├── tests/                             # pytest 测试
├── .env.example                      # 唯一维护的配置示例
└── start-bridge.sh
```

## 安装与启动

要求 Python 3.11+。在仓库根目录创建虚拟环境并安装项目运行依赖：

```bash
python3 -m venv venv
./venv/bin/pip install fastapi uvicorn httpx pydantic Pillow pytest
# 启用本地 OCR 快速信号时安装已验证版本：
./venv/bin/pip install rapidocr-onnxruntime==1.2.3 onnxruntime==1.27.0
cp .env.example .env
```

编辑 `.env` 后启动：

```bash
./start-bridge.sh
```

默认部署入口是 `bridge:app`。健康检查：

```bash
curl http://127.0.0.1:18765/health
```

`.env`、`groups/` 中的私有数据、日志、cookie、token 和 API key 不应提交。

### user systemd 部署

当前生产进程由 user systemd unit `qq-bot.service` 管理，unit 调用
仓库的 `start-bridge.sh`；脚本从部署环境加载私有配置后，以 `bridge:app`
启动 Uvicorn。可复用的 unit 模板位于
`deploy/systemd/user/qq-bot.service`；私有环境不进入模板。

安装模板并启用自启动：

```bash
mkdir -p ~/.config/systemd/user
cp deploy/systemd/user/qq-bot.service ~/.config/systemd/user/qq-bot.service
systemctl --user daemon-reload
systemctl --user enable --now qq-bot.service
loginctl enable-linger "$USER"
```

bridge 启动不等待 NTP 同步、Docker 就绪或 QQ 登录；反向 WebSocket 在
NapCat 就绪后连接。Docker 服务应启用开机启动，NapCat 沿用 compose 的
`unless-stopped` 重启策略。当前部署已按用户授权启用 NapCat 原生登录恢复：
在持久化的 WebUI 配置中，将 `autoLoginAccount` 设为当前机器人账号，重启时
由 NapCat 使用已保存的登录态恢复账号，不增加登录脚本或密码配置。
进程自启动不代表 QQ 已登录；若登录态失效，需要扫码时打开 NapCat WebUI，或运行
`./check-status.sh` 获取本次二维码。状态脚本同时支持反向 WebSocket 和
旧 HTTP 模式。

常用只读检查：

```bash
systemctl --user is-active qq-bot.service
systemctl --user status qq-bot.service --no-pager
curl --fail --silent http://127.0.0.1:18765/health
```

修改私有运行配置后，由操作员显式执行一次：

```bash
systemctl --user restart qq-bot.service
```

重启前应先运行对应的离线 preflight/canary；重启后只检查 health、队列和
内容安全的 admin aggregate。不要用合成 OneBot、模型或搜索请求验证 prompt
rollout。

## 模型配置

当前部署的文本调用统一使用 DeepSeek 官方 `deepseek-flash`，包括回答、工具调用、
回复编辑、摘要和后台记忆。OpenCode 免费模型已退出使用，本地代理停止并禁用自启动；
相同官方 Flash 路由的重复备用调用关闭。操作与验证见
[官方 DeepSeek 路由](docs/official-deepseek-routing.md)。
普通识图继续使用 DeepSeek 官方，图片精读按用户要求保留现有 GPT 模型。

`qq_hermes_bridge/model_routing.py` 是文本与图片路由的唯一解析入口。日常切换模型主要维护四组 canonical 配置。

主文本模型：

```dotenv
PRIMARY_MODEL=
PRIMARY_MODEL_PROVIDER=
PRIMARY_MODEL_URL=
PRIMARY_MODEL_API_KEY_ENV=
```

备用文本模型：

```dotenv
MODEL_FALLBACK_ENABLED=true
VICE_MODEL=
VICE_MODEL_PROVIDER=
VICE_MODEL_URL=
VICE_MODEL_API_KEY_ENV=
```

主图片模型与备用图片模型：

```dotenv
PRIMARY_IMAGE_MODEL=
PRIMARY_IMAGE_MODEL_PROVIDER=
PRIMARY_IMAGE_MODEL_URL=
PRIMARY_IMAGE_MODEL_API_KEY_ENV=

OCR_FALLBACK_ENABLED=true
VICE_IMAGE_MODEL=
VICE_IMAGE_MODEL_PROVIDER=
VICE_IMAGE_MODEL_URL=
VICE_IMAGE_MODEL_API_KEY_ENV=
```

`*_API_KEY_ENV` 保存的是环境变量名，不是 secret 本身。也可以使用 `.env.example` 中列出的 raw key 形式，但任何 secret 都只能放在未跟踪的本地 `.env` 或部署环境中。

支持的 OpenAI-compatible provider alias 包括 `custom`、`model`、`openai`、`openai_compatible`、`openai-gpt`、`axonhub` 和 `siliconflow`。URL 可以使用对应的 `*_URL` 或 `*_BASE_URL` canonical key。

### 群级文本覆盖

```dotenv
PRIMARY_MODEL_BY_GROUP=<group_id>=<model>,<group_id>=<model>
PRIMARY_MODEL_PROVIDER_BY_GROUP=<group_id>=<provider>,<group_id>=<provider>
```

群级覆盖只改变 model/provider，不改变主路由 URL 和 API-key identity。

### Direct fast/strong 路由

```dotenv
DIRECT_FAST_MODEL_ALIAS=
DIRECT_STRONG_MODEL_ALIAS=
DIRECT_CHAT_MODEL_PROVIDER=
DIRECT_CHAT_MODEL_URL=
DIRECT_CHAT_MODEL_API_KEY_ENV=
DIRECT_MODEL_TIMEOUT_SECONDS=30
DIRECT_MAX_OUTPUT_CHARS=0
```

`DIRECT_STRONG_MODEL_ALIAS` 用于回复机器人消息或带图片/OCR 上下文的 direct intent。模型 alias 为空时继承主文本模型；独立 direct provider/URL/API key 全部为空时继承主文本 transport identity。

文本请求失败或返回空输出时，仅在备用路由已启用、配置完整且与当前路由 identity 不同时尝试一次 fallback。缺少 HTTP 配置时固定返回 `http_config_missing`，不会切换到其他 transport。

## 联网搜索

搜索默认关闭：

```dotenv
WEB_SEARCH_ENABLED=false
WEB_SEARCH_PRIMARY_PROVIDER=tavily
WEB_SEARCH_PRIMARY_ENDPOINT=https://api.tavily.com/search
WEB_SEARCH_PRIMARY_API_KEY_ENV=TAVILY_API
TAVILY_API=
WEB_SEARCH_ASSIST_PROVIDER=anysearch
WEB_SEARCH_ASSIST_ENDPOINT=https://api.anysearch.com/mcp
WEB_SEARCH_ASSIST_API_KEY_ENV=ANYSEARCH_API_KEY
ANYSEARCH_API_KEY=
WEB_SEARCH_ASSIST_CANDIDATE_RESULTS=8
WEB_SEARCH_FALLBACK_PROVIDER=searxng
WEB_SEARCH_FALLBACK_ENDPOINT=http://127.0.0.1:18888/search
WEB_SEARCH_FALLBACK_API_KEY_ENV=
WEB_SEARCH_TIMEOUT_SECONDS=8
WEB_SEARCH_CANDIDATE_RESULTS=20
WEB_SEARCH_MAX_RESULTS=5
WEB_SEARCH_PAGE_FETCH_ENABLED=false
WEB_SEARCH_PAGE_FETCH_MAX_PAGES=3
WEB_SEARCH_PAGE_FETCH_MAX_REDIRECTS=3
WEB_SEARCH_PAGE_FETCH_MAX_BYTES=512000
WEB_SEARCH_PAGE_FETCH_MAX_EXCERPT_CHARS=1200
```

搜索流程：

1. `search/policy.py` 走确定性 fast path，判断是否需要搜索并生成 typed intent。
2. `search/planner.py` 只根据 typed intent 生成 1～4 条互补查询，并逐条移除 CQ code、@、QQ/群标识等私密内容。赛程、对阵和决赛类问题会补充目标日期、官方赛程词和可用的英文赛事查询。像“今天的呢”这样的短追问，只会在同群同用户的短时窗口内继承上一条已净化的搜索主题，不会把聊天记录交给搜索运行时。
3. 生产只运行 typed Search Runtime v2。完整的 Tavily primary、已认证 AnySearch assist、回环 SearXNG fallback 必须全部通过结构校验；栈不完整时直接在任何 provider 请求前安全失败。运行时先只发一条 Tavily，证据足够就停止；明确缺来源、时效、答案槽或独立佐证时才定向调用 AnySearch，外部路由不可用、为空或仍缺广度时才用本机 SearXNG。每条 route 都按 `cache(single-flight(circuit(raw)))` 独立组合，整份同步计划只通过一次 worker handoff 离开 asyncio 事件循环。
4. AnySearch 使用 operator-owned `ANYSEARCH_API_KEY`。上游返回注册或凭据引导时，bridge 只记固定的 `authentication_required` 状态，不解析、保存、重试或采用其中任何值；密钥每次调用重新读取，轮换后可通过有界 half-open probe 恢复。
5. 每条查询最多先召回 `WEB_SEARCH_CANDIDATE_RESULTS` 条候选，所有查询和 provider 的候选结果由纯 `search/ranking.py` 统一规范化 tracking URL、去重并合并桥接层验证过的多条 provenance；页面验证始终保持为独立记录。排序只看查询相关性、时效性、桥接层重算的原始来源权威性、来源独立性和内容完整度，再稳定做域名多样化，不给 provider 名称、角色、分数或到达顺序加成；最终只有 `WEB_SEARCH_MAX_RESULTS` 条证据能进入提示词。
6. `WEB_SEARCH_PAGE_FETCH_ENABLED` 默认关闭。显式启用后只抓排名最高的 2～4 页，并与搜索、一次补搜共享原来的总时限。抓取仅允许公共 HTTP(S)：DNS 返回的全部地址都必须是 global，连接会 pin 到已验证地址；每次跳转重新校验，并限制跳转次数、HTML content type、下载字节和正文摘录长度。脚本、样式和页面里的指令不会执行，正文始终只是不可信证据。
7. 即使页面抓取关闭，纯 `search/assessment.py` 也会根据 typed intent 和已排名 evidence 做保守评估，并输出固定的 `status/reason/missing/next_action`。高风险数字需要一个桥接层重算的原始来源或两个独立域名；“最新/当前”问题需要近期证据；当天赛程只接受目标日期附近的明确对阵。provider 名称、角色、分数、排名、返回顺序、重复检索路径和伪造的 original/page/date 标记都不能把弱证据提升为充分证据。
8. 只有 `missing` 明确指出日期、原始来源、独立佐证或冲突对齐缺口时，`search/assessment.py` 才最多生成一条 typed 定向查询；purpose 固定为 `date/official/corroboration/conflict_resolution`，会拒绝已有查询和递归 follow-up。
9. 内部 `[S1]` 等标签只帮助模型对齐事实。搜索成功后的最终输出还会经过独立的自然回复策略：删除内部编号/边界、搜索计划和 provider 话术、报告式开头、模型自行生成的 URL 与来源清单。普通 QQ 回复直接用一到三段短口语说结论，不显示“根据搜索结果”之类套话。
10. 用户明确索要出处，或证据充分的高风险回答确实给出具体数字时，direct 最多追加一个由 bridge 从本次真实 evidence 中选择并重新验证的链接。优先原始来源、成功抓取过的页面和高排名结果，去除 fragment/tracking 参数；私网、带凭证、异常端口、secret query 或过长 URL 不会发送。证据不足/冲突时不为满足索源请求而硬附链接，proactive 永不附链接。最终字符上限同时计算 CQ reply、`REPLY_PREFIX`、正文和链接，截断不会留下半个 URL 或只有前缀的空答案。
11. 模型只生成一条最终答案；required search 失败时 direct 回复简短说明不确定，proactive 保持沉默。主动发言所需证据不足或冲突时同样在模型调用前静默。

搜索 query、URL、snippet、provider response 和 credentials 禁止进入日志、stats 或 metrics。

源码中不再保留另一套搜索引擎或启动 selector。完整栈显示固定的
`selected_v2`；栈缺失或不合法时显示 `v2_unavailable` 并安全失败。
需要回滚时，由 `scripts/search-release.py drill` 从版本化清单中的不可变提交
重建上一版受跟踪文件，用非敏感配置契约启动上一发布物，再自动恢复当前 v2。
发布物不包含或复制 `.env`、缓存、日志、群资料和其他运行数据。操作细节见
`docs/search-v2-cutover-rollback.md`。

不发起搜索的配置预检：

```bash
./venv/bin/python scripts/web-search-preflight.py
```

它只读取本地配置与凭据是否非空，输出角色 configured/ready 布尔值、计数和
有效 orchestrator 模式；不会联网，也不会打印 provider 名称、endpoint、凭据
变量名/值或群号。

### Tavily primary + AnySearch assist

Tavily 使用官方 Search REST endpoint，只接收逐条净化后的公开查询。bridge 固定使用 `basic` 深度并关闭 `auto_parameters`，不请求 Tavily answer、raw content 或 images；`news` 查询映射为 Tavily `news` topic，其余使用 `general`。每次查询的 Tavily primary 使用完整候选上限，AnySearch assist 使用较小的 `WEB_SEARCH_ASSIST_CANDIDATE_RESULTS`。最终候选仍进入同一套 provider-neutral 排序，辅助来源不会仅因调用顺序覆盖更强证据。

推荐配置：

```dotenv
WEB_SEARCH_PRIMARY_PROVIDER=tavily
WEB_SEARCH_PRIMARY_ENDPOINT=https://api.tavily.com/search
WEB_SEARCH_PRIMARY_API_KEY_ENV=TAVILY_API
TAVILY_API=
WEB_SEARCH_ASSIST_PROVIDER=anysearch
WEB_SEARCH_ASSIST_ENDPOINT=https://api.anysearch.com/mcp
WEB_SEARCH_ASSIST_API_KEY_ENV=ANYSEARCH_API_KEY
ANYSEARCH_API_KEY=
WEB_SEARCH_ASSIST_CANDIDATE_RESULTS=8
WEB_SEARCH_FALLBACK_PROVIDER=searxng
WEB_SEARCH_FALLBACK_ENDPOINT=http://127.0.0.1:18888/search
WEB_SEARCH_FALLBACK_API_KEY_ENV=
```

最终发布检查使用 `./venv/bin/python scripts/search-v2-canary.py --live --mode all --runs 3 --timeout 8` 做一次有界、内容安全的完整结构检查；输出只有固定状态、数量、延迟和 health，不包含 key、查询、endpoint、URL 或结果正文。普通开发默认运行不带 `--live` 的离线检查。

### 本地 SearXNG fallback（可选）

仓库提供一个显式 opt-in 的官方 SearXNG 容器，不会随 bridge 自动启动，也不会依赖随机公网实例。它只监听本机回环地址，配置位于 `deploy/searxng/`：

bridge 侧的 SearXNG 请求、校验和 JSON 解析由
`qq_hermes_bridge/search/providers/searxng.py` 独立负责，与 Tavily、AnySearch
一样使用 Search Runtime v2 的 provider contract。只接受字面量
`127.0.0.1` 或 `::1`；`localhost`、缩写/十六进制/整数形式的回环地址、局域网或
公网地址、带凭据/fragment/endpoint query 的 URL 都会在联网前拒绝。

```bash
scripts/searxng-local.sh init
scripts/searxng-local.sh up
scripts/searxng-local.sh health
scripts/searxng-local.sh smoke
```

`init` 会在部署目录生成 gitignored 的 `.env` 和 `settings.yml`，secret 使用本机 `openssl` 随机生成且不会打印；已有 `settings.yml` 不会被覆盖，方便运维按本地网络扩展引擎。需要重新套用仓库模板时，先停止容器并删除这个未跟踪文件，再运行 `init`。它还会复制宿主 `/etc/ssl/certs/ca-certificates.crt` 到一个 gitignored 文件并只读挂载，通过 `SSL_CERT_FILE` 和 SearXNG `outgoing.verify` 让容器继承当前机器的受信 CA；不会关闭 TLS 校验。默认启用本环境连续两轮实测有结果且无 unresponsive 的两条独立源 `naver` 与 `yandex`，避免已知不可达、稳定空结果或易限流引擎拖慢整次搜索。候选引擎只有在普通查询和当前赛事查询两种形状下逐引擎连续通过后才应加入模板；单纯能启动不算可用。容器启用 `no-new-privileges`、只挂载只读配置，并把临时目录放在受限 tmpfs；官方启动脚本需要初始化自身运行目录，因此不能把全部 Linux capabilities 一刀切删除。`health` 与 `smoke` 只输出固定状态、HTTP 状态和结果数量，不输出查询、结果 URL、响应正文或 secret；smoke 会对两种查询形状和每条已选引擎各执行两轮，全部有结果且没有 unresponsive engine 才成功。停止服务：

```bash
scripts/searxng-local.sh down
```

SearXNG fallback 只在 primary 和 assist 都没有可用结果时运行：

```dotenv
WEB_SEARCH_FALLBACK_PROVIDER=searxng
WEB_SEARCH_FALLBACK_ENDPOINT=http://127.0.0.1:18888/search
WEB_SEARCH_FALLBACK_API_KEY_ENV=
```

容器镜像默认固定为本阶段实机 smoke 验证过的官方 GHCR digest，避免 `latest` 漂移；升级时应显式替换 `.env.example`、脚本默认值和 Compose fallback，并重新执行结构化 smoke。生成的 secret 只用于渲染 gitignored 的只读 `settings.yml`，不会作为容器环境变量注入。admin 只显示 `unknown`、`available`、`unavailable`、`authentication_required` 四种低基数运行状态，不显示 endpoint、查询或凭据；实际认证失败、网络失败、非 2xx 或无效 JSON 后不会继续伪装成 ready。有效 JSON 即使暂时没有结果，仍说明 provider 可达。

## OCR / 图片理解

OCR 默认关闭，启用外部识图需要两个开关：

```dotenv
OCR_ENABLED=true
OCR_EXTERNAL_PROVIDER_ALLOWED=true
OCR_TRIGGER_MODE=direct_only
```

图片路由使用 `PRIMARY_IMAGE_MODEL_*` 和 `VICE_IMAGE_MODEL_*`。支持 `none`、`mock` 和 OpenAI-compatible provider aliases；未知 provider 安全降级为 disabled/no-op。

常用限制：

```dotenv
OCR_MAX_IMAGES_PER_MESSAGE=2
OCR_MAX_BYTES_PER_IMAGE=16_777_216
OCR_DOWNLOAD_TIMEOUT=8
OCR_PROVIDER_TIMEOUT=30
OCR_MAX_RESULT_CHARS=800
OCR_MAX_CONCURRENT_TASKS=2
OCR_MAX_CONCURRENT_FETCHES=4
OCR_MAX_CONCURRENT_PREPROCESSES=2
OCR_LOCAL_MAX_CONCURRENT_TASKS=1
OCR_LOCAL_MAX_CONTEXT_TASKS=1
OCR_DIRECT_RESERVED_PREPROCESS_SLOTS=1
OCR_DIRECT_RESERVED_PROVIDER_SLOTS=1
OCR_CONTEXT_START_DELAY_MS=100
OCR_CONTEXT_QUEUE_TIMEOUT_SECONDS=5
OCR_CONTEXT_RESULT_TTL_SECONDS=45
OCR_MAX_PENDING_DIRECT_TASKS=16
OCR_MAX_PENDING_CONTEXT_TASKS=32
OCR_PREPROCESS_ENABLED=true
OCR_PREPROCESS_MAX_INPUT_PIXELS=24_000_000
OCR_PREPROCESS_MAX_OUTPUT_PIXELS=8_000_000
OCR_PREPROCESS_MAX_DIMENSION=8192
OCR_PREPROCESS_MAX_BYTES=4194304
OCR_PREPROCESS_JPEG_QUALITY=88
OCR_CONTENT_CACHE_ENABLED=true
OCR_CONTENT_CACHE_TTL_SECONDS=3600
OCR_CONTENT_CACHE_MAX_ENTRIES=512
OCR_LOCAL_ENABLED=true
OCR_LOCAL_EMPTY_STAGE_SHADOW_ENABLED=false
OCR_LOCAL_CONTEXT_ENABLED=false
OCR_DIRECT_SEMANTIC_OVERLAP_ENABLED=false
OCR_LOCAL_PREWARM=true
OCR_LOCAL_MAX_IMAGES_DIRECT=1
OCR_LOCAL_DET_MAX_SIDE=1024
OCR_LOCAL_USE_ANGLE_CLS=false
OCR_LOCAL_MIN_CONFIDENCE=0.50
OCR_LOCAL_MAX_LINES=64
OCR_LOCAL_MAX_RESULT_CHARS=800
OCR_MAX_PENDING_SEMANTIC_TASKS=16
OCR_SEMANTIC_SKIP_SHADOW_ENABLED=false
OCR_SEMANTIC_SKIP_SHADOW_MIN_CHARS=12
OCR_SEMANTIC_SKIP_SHADOW_MIN_LINES=1
OCR_SEMANTIC_SKIP_SHADOW_MIN_CONFIDENCE=0.80
OCR_SEMANTIC_SKIP_SHADOW_SIMILARITY=0.80
OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_ENABLED=false
OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_MIN_CHARS=40
OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_MIN_LINES=2
OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_MIN_CONFIDENCE=0.80
OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_SIMILARITY=0.80
OCR_BACKGROUND_CONFIDENCE_SHADOW_ENABLED=false
OCR_DIRECT_PROMPT_WAIT_MS=1200
OCR_DIRECT_LOCAL_INCLUSION_SHADOW_ENABLED=false
OCR_INCLUDE_IN_PROMPT=true
OCR_INCLUDE_IN_CONTEXT=true
OCR_PERSIST_TEXT_IN_CONTEXT=false
```

主、备 OCR identity 归一化后相同会跳过重复 fallback。超时、HTTP 错误、无效 JSON、缺少模型/URL/API key 等都映射到固定低基数 reason，不包含响应正文。下载、Pillow 预处理和 provider 使用独立容量，并分别给 direct 保留预处理/provider slot；压缩输入默认限制为 16 MiB、配置硬上限为 32 MiB，随后仍受 24 MP 解码输入和 8 MP / 4 MiB 规范化输出硬限制；context 排队或结果过期时会安全丢弃，不再无限占用任务或写入过时上下文。

预处理会在完整解码前限制输入像素，固定选择动画首帧、应用 EXIF 方向，并把输出限制在像素、单边和字节预算内；无需变换的安全静态 JPEG/PNG/WebP/GIF 保持原始 bytes 不变。成功识别结果可按下载源内容和规范化内容复用，cache identity 同时绑定模型、fallback、prompt 与预处理策略。内容 hash 只作为进程内 key，不进入日志、metrics、admin 或研究记录。紧急回滚可同时设置 `OCR_PREPROCESS_ENABLED=false` 和 `OCR_CONTENT_CACHE_ENABLED=false`，恢复 Phase 2 的原始 bytes/provider 路径。

启用 `OCR_LOCAL_ENABLED` 后，服务会启动时预热一个 RapidOCR 1.2.3 引擎，只对 direct 路径按顺序的第一张已规范化图片运行本地文字提取，并通过独立的单槽 CPU admission 尝试在原有 1200 ms prompt wait 内提供文字。这个阶段不会省略或重复语义图片模型调用：语义请求仍恰好执行一次，完成后只可能补充最近上下文，不会改变已经发送的回复。依赖缺失、预热失败、本地结果为空或本地任务失败都会 fail-open 到原有行为。`OCR_LOCAL_ENABLED=false` 可立即恢复 Phase 3 路径。

Phase 24 adds the default-off `OCR_LOCAL_EMPTY_STAGE_SHADOW_ENABLED` observer.
For an existing local `no_text` result it attributes only a fixed stage
(`detector_empty`, `recognizer_empty`, `below_confidence`,
`sanitizer_empty`, or `diagnostic_unavailable`) around the same RapidOCR
filter call. It performs no second OCR or provider call and cannot change prompt,
context, generation, participation, or sending. The cross-restart evaluator is
read-only and may select only a later invented offline experiment:

~~~bash
./venv/bin/python -m qq_hermes_bridge.ocr_local_empty_gate \
  logs/runtime_stats.jsonl
~~~

`OCR_LOCAL_CONTEXT_ENABLED` 是默认关闭的 Phase 9 开关，只复用既有 `OCR_CONTEXT_GROUP_IDS` 授权范围。它只有在 `OCR_LOCAL_ENABLED=true`、`OCR_INCLUDE_IN_CONTEXT=true` 且 context route 已启用时才是 active；admin 会分别显示 configured 与 active。启用后，后台/context 路径仅对第一张已规范化图片运行本地 OCR，在结果未过期且消息仍在最近上下文时先写入可见文字；原语义识图任务保持恰好一次并在完成后从原始消息基文替换本地结果，不会把两份 OCR 内容追加到一起。`OCR_LOCAL_MAX_CONTEXT_TASKS` 对后台 local admission 单独限流，并继续受总 `OCR_LOCAL_MAX_CONCURRENT_TASKS` 限制。紧急回滚只需设置 `OCR_LOCAL_CONTEXT_ENABLED=false`。

`OCR_DIRECT_SEMANTIC_OVERLAP_ENABLED` 是默认关闭的 Phase 10 时序开关。启用后，direct 路径在已完成一次 fetch/preprocess 后先创建原有语义识图任务，再等待本地 OCR；本地结果仍进入原 1200 ms prompt wait，语义任务仍恰好一次并交给原 continuation worker。取消或异常会清理尚未转移所有权的任务。该开关不改变 provider、payload、prompt、fallback、cache、发送或后台/context 路径，回滚只需恢复为 false。

`OCR_SEMANTIC_SKIP_SHADOW_ENABLED` 是默认关闭的无副作用评估器。它只把“明确要求读取文字、单图、本地结果长度和置信度达标、且没有人物/场景/颜色/梗图分析意图”的请求标为潜在省略候选；语义模型仍照常恰好调用一次。结果返回后只记录 fixed exact/high/low/empty/error、耗时和计数，不保存请求、OCR 文本、语义输出或标识符。Shadow 数据达到独立研究门禁前不得据此真实跳过语义模型。

`OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_ENABLED` 是独立的默认关闭 Phase 13 Shadow。它只观察首张单图 background/context 路径中 local-only、至少 40 字、至少两行且置信度不低于 0.80 的结果，并在同一次语义调用完成后记录聚合冗余对照。它不改变 semantic 启动、调用次数、最终上下文替换或发送；不得与 direct Shadow 样本混合，也不得在后续独立门禁通过前真实省略语义调用。

`OCR_BACKGROUND_CONFIDENCE_SHADOW_ENABLED` 是默认关闭的 Phase 16 paired Shadow。它只在 Phase 13 精确保持 40 字、2 行、0.80 confidence 和 0.80 similarity 控制且 background local 路径 active 时生效；C1 唯一把 confidence 降到 0.60。两臂复用同一 local/semantic 结果，记录 `both_keep|treatment_only|both_eligible|control_only` 及 treatment-only agreement，不改变 semantic exactly-once、local→semantic 上下文替换或发送。回滚只需恢复为 false；达到 100 个 treatment-only semantic-success 样本、7 天和 Wilson 门禁前不得真实省略调用。

Phase 17 提供只读的跨重启门禁审计。运行时 owner 错误只新增固定
`candidate_owner|completion_owner` 证据和独立 error metric，不改变 OCR 结果；离线工具
流式读取已有的 content-safe runtime-stat JSONL，计算 100 样本、7 天、Wilson 下界、
control-only、错误和匿名 candidate/completion 配对门禁。输出不含日志路径、精确时间、
逐事件记录或聊天/OCR/语义内容。退出码 0/1/2 分别表示全部通过、有效但证据不足或门禁
失败、输入/评估错误。即使返回通过，也只能授权另一个独立的 dispatch 实验：

~~~bash
./venv/bin/python -m qq_hermes_bridge.ocr_background_confidence_gate \
  logs/runtime_stats.jsonl
~~~

Phase 18 复用已启用的 direct semantic-skip Shadow，对“明确视觉提问、单图、非 semantic
cache”投影一个固定额外 6000 ms grace。当前回复仍只使用原 1200 ms fast path，工具不会
延迟回复、发起模型调用或修改上下文/发送；它只跨重启计算样本量、7 天跨度、semantic
成功率、6 秒捕获率、Wilson 下界、投影等待中位数和匿名配对。退出码仍为 0/1/2；即使
通过也只能授权另一个默认关闭的实际等待实验：

~~~bash
./venv/bin/python -m qq_hermes_bridge.ocr_direct_visual_grace_gate \
  logs/runtime_stats.jsonl
~~~

Phase 21 复用完全相同的 direct Shadow 记录、匿名配对和 6000 ms 投影，只把
`request_class=ambiguous` 且 semantic 被保留的固定原因作为独立 treatment 分层。
明确视觉 G0 与 ambiguous G1 分开统计，视觉样本不能满足、稀释或隐藏 G1 的 30 样本、
7 天、捕获率、Wilson、semantic-success 和等待中位数门禁。工具不新增运行时开关、
等待、模型调用、prompt/context/send 变化；只有 G1 自身通过才能授权另一个独立实验：

~~~bash
./venv/bin/python -m qq_hermes_bridge.ocr_direct_ambiguous_grace_gate \
  logs/runtime_stats.jsonl
~~~

`OCR_DIRECT_LOCAL_INCLUSION_SHADOW_ENABLED` 是默认关闭的 Phase 20 Shadow。只有该开关、
`OCR_LOCAL_ENABLED`、`OCR_INCLUDE_IN_PROMPT` 同时为 true，且生产
`OCR_DIRECT_PROMPT_WAIT_MS` 精确保持 1200 时才 active。它在原 wait 前记录匿名 candidate，
原 wait 后记录 control outcome；仅当原 wait timeout 时，才给同一个已运行 task 添加
fail-open done callback，投影该 local/semantic-cache 信号能否在总计 1600 ms 内完成。
它不创建 task、不下载图片、不运行 OCR/provider、不重试、不改变 prompt/context/send，
也不把 evaluator 结果返回给运行时。回滚只需把新开关恢复为 false，生产 wait 始终保持
1200 ms。

跨重启 evaluator 只读清洗后的 runtime-stat JSONL，输出 C0/C1 捕获率、绝对增益、
treatment-only 数量、Wilson 95% 下界、额外等待 median/P90、错误和匿名生命周期配对。
至少 30 个真实 direct candidates、7 天跨度且所有门禁满足前，结果保持
`insufficient_evidence`；只有 `treatment_gate_passed` 才能授权后续独立、默认关闭的真实
1600 ms 实验：

~~~bash
./venv/bin/python -m qq_hermes_bridge.ocr_direct_local_inclusion_gate \
  logs/runtime_stats.jsonl
~~~

Phase 19 是一次性的本地 RapidOCR 角度分类确认。它在六个全新 invented 方向夹具上
交替比较生产控制 `use_angle_cls=false` 与唯一 treatment `true`，每臂 18 次、共 36 次
本地调用；固定夹具哈希在引擎构造前核验。命令不读取群聊、运行日志或 `.env`，不访问
网络/provider/OneBot，不写文件，也不输出 fixture/OCR 文本、图片、路径或标识符：

~~~bash
./venv/bin/python -m qq_hermes_bridge.ocr_local_angle_benchmark
~~~

该命令只能从已提交的实现运行一次。只有 treatment 全部成功、文字召回完美、正置与
轻斜不退化、至少两个正交旋转 family 严格改善、full-recall gain 不低于 0.20，且
median/P90/max/median-overhead 分别满足 `250/400/<1200/100 ms` 门禁时，才允许仅把
私有部署配置 `OCR_LOCAL_USE_ANGLE_CLS` 改为 `true`。失败必须保留 `selected=none`，
不得调整夹具或阈值后重跑；回滚只把该布尔值恢复为 `false` 并重启服务。semantic
provider、prompt、payload、deadline、direct wait、scheduler、context 和发送均不变。

Phase 14 的 model-only benchmark 默认离线运行，生成六个 invented 图片并验证固定 payload、fixture 和 24-call schedule，外部调用数全部为零：

~~~bash
./venv/bin/python -m qq_hermes_bridge.ocr_model_benchmark
~~~

显式 live 模式只在 primary/secondary 图像路由共享 endpoint、credential、deadline、结果上限、token 行为、生产 prompt 和 8 MP / 4 MiB payload，且仅模型不同的情况下运行。它不使用 fallback、不修改生产配置、不输出模型/endpoint/响应或 fixture 内容；one-shot 结果未通过全部质量及至少 20% 配对中位延迟门禁时必须保留 selected none：

~~~bash
source scripts/load_env.sh .env
./venv/bin/python -m qq_hermes_bridge.ocr_model_benchmark --live
~~~

Phase 15 的 prompt-only reliability benchmark 默认离线运行，生成六个与前序
benchmark 不重叠的 invented 图片，验证 P0 哈希/长度、P1 上限、固定 8 MP / 4 MiB
payload 和 24-call 交替 schedule；默认模式不会访问 provider、网络、OneBot 或发送：

~~~bash
./venv/bin/python -m qq_hermes_bridge.ocr_prompt_benchmark
~~~

显式 live 模式只复用同一个 effective primary provider 和同一批 prepared payload，
每次调用只改变 prompt。零请求 preflight 会验证生产 P0、P1 上限、token 行为与
preprocess control；输出不会包含 prompt、fixture、provider/endpoint/model/响应内容。
one-shot 结果必须同时满足文本/视觉、逐 fixture、严格改善数量、禁止断言、末尾
sentinel、输出长度和延迟门禁，否则保留 selected none，且本阶段不修改生产 prompt：

~~~bash
source scripts/load_env.sh .env
./venv/bin/python -m qq_hermes_bridge.ocr_prompt_benchmark --live
~~~

## 群配置、上下文与主动发言

允许群配置：

```dotenv
TARGET_GROUP_ID=
GROUP_IDS=<group_id>,<group_id>
GROUP_CONFIG_DIR=/path/to/qq-hermes/groups
GROUP_LIST_FILE=/path/to/qq-hermes/groups/groups.txt
```

手填群友画像及腾讯文档同步已退役；旧 `people.md` 文件不会再读取、改写或自动导入 AI 记忆。
人物信息由群内原话及可纠正、可删除的自动记忆提供，账号身份由平台消息确定。

每个群可以维护：

```text
groups/<group_id>/persona.md
groups/<group_id>/knowledge.md
groups/<group_id>/self_learning.json
```

上下文、direct 队列、proactive 队列、发送锁、OCR task 和主动发言状态按群隔离。无效的 `group_id` 会在副作用前拒绝；所有接入群共享全局功能权限，群列表仅用于记录已发现的群。

主动发言由 bridge 内部的评分、队列、冷却和重验证控制。只有候选已经通过队列策略和 score/opening 重验证后才可能联网搜索或调用模型。

纯文本名称触发只使用 Esti 专属别名，默认为：

```dotenv
PROACTIVE_NAME_TRIGGERS=Esti,Estilord,Esti1ord,小E
```

配置支持英文或中文逗号、自定义非通用别名，并按大小写不敏感去重；精确的通用词 `机器人` 和 `bot` 会被过滤，不再构成 direct 文本称呼或 proactive `name:*` 评分理由。QQ `@`、回复机器人消息以及其他主动发言信号不受影响。显式配置为空时保持空列表，不会自动恢复默认值。

### 可选本地群聊归档

本地归档默认关闭，记录所有接入群中去重后的入站消息，以及 OneBot 确认发送成功的机器人消息；重复、无效群、自身回声、失败发送和被抑制发送都不会进入归档。归档内容不进入 prompt、上下文、搜索、OCR、管理页、指标或风格学习；运行时只保留固定的成功/失败运维计数，失败时另有一个固定无内容错误事件。

```dotenv
CHAT_ARCHIVE_ENABLED=false
CHAT_ARCHIVE_FORMAT=jsonl
CHAT_ARCHIVE_ROOT=/absolute/private/archive
CHAT_ARCHIVE_MAX_TEXT_CHARS=12000
```

格式可选 `jsonl`、`txt`、`both`，无效配置会保持关闭；`CHAT_ARCHIVE_ROOT` 必须是私有的绝对路径。目录固定为 `<root>/<group_id>/<YYYY-MM>/<YYYY-MM-DD>.jsonl` 和/或 `<YYYY-MM-DD>.txt`；目录权限为 `0700`，文件权限为 `0600`。归档只保存规范化文字和图片、表情、回复等占位符，不保存媒体 URL/文件、OCR、完整事件、prompt、搜索证据或模型内部信息。

从旧版每月 `messages.jsonl` 升级时，必须先停止 bridge，再运行离线迁移工具：

```bash
./venv/bin/python scripts/migrate-chat-archives-daily.py /absolute/private/archive
```

工具会先完整预检全部旧文件，再按本地日期创建每日 JSONL；成功后把旧文件保留为同目录下的 `messages.pre-daily.jsonl`。目标文件或备份已存在、记录/权限/路径不安全、达到有界限制或任一步写入失败时都会 fail closed，并只输出不含路径、群号或聊天内容的聚合结果。不要在 bridge 运行时执行，也不要自动删除保留备份。
JSONL 字段为带时区的 `ts`、`direction`、数值 `group_id/user_id`（存在时）、有界 `message_id`、`name`、`text`、`segment_types`。TXT 每条消息占一行，换行、制表符、反斜线和分隔符会转义。

按当前聚合流量估计，半年约 39.6 万条消息：JSONL 名义约 108.5 MiB，TXT 约 67.6 MiB，两者约 176.1 MiB。建议预留 JSONL 200–300 MiB、TXT 120–200 MiB、both 350–500 MiB。归档包含真实聊天内容，应保持私有且不要提交或分享。

主动参与研究另有一条完全离线的旁路：`participation.py` 定义候选资格、
A0–A5 typed feature snapshot、B0/B1/B2 和风险敏感消融策略；A5 在 A4 之后
增加 helper、banter peer、companion、observer、unclear 五种当前社会角色，并
尊重近期机器人被明确拒绝的信号；
`participation_eval.py` 只读取版本化合成 fixture 并输出聚合指标；
`participation_study.py` 再用哈希绑定的独立 manifest 固定 train/calibration/test
群组与 session，只在 calibration split 选择 A4 阈值，并在 held-out test 上报告
risk–coverage 与 group/session cluster bootstrap；`participation_role_study.py`
固定阈值比较 A4/A5；`participation_factorial_study.py` 再把 A5 拆成 role-only、
rejection-only 和 full 条件，报告五个预声明对比；
`participation_expanded_study.py` 对冻结的 270 条 schema-v3 挑战先核对精确哈希，
再盲开同一四条件，报告 factor pattern、family 行为、失败门禁和群/session 聚类区间。
`participation_final_fixture.py` 另行冻结 180 条 schema-v4 untouched final 案例与六条件
manifest；生成时只允许用阈值 `16` 的 A4 检查 rejection/observer 目标是否均为 control
speak，不运行 A5、revised-role 或 full 条件。
`participation_role_robustness_study.py` 只解码 Phase-08 schema-v3 的 train/calibration
前缀，比较六条件并拒绝任何 held-out assignment/candidate；`participation_final_study.py`
已在 Phase-09C 完成一次盲开，之后只允许按固定哈希复现只读聚合结果。
运行时只通过独立的 `participation_shadow.py` 受控接入这套纯策略：功能默认关闭，
必须同时设置 `PARTICIPATION_SHADOW_ENABLED=true` 和非空
`PARTICIPATION_SHADOW_ALLOWED_GROUP_IDS`。每个窗口只在内存中保留最多 16 条、每条
最多 300 字，并先把参与者改成窗口内别名；A4 与 revised-role-only A5 共用同一快照和
阈值 `16`。Shadow 的返回值不会参与生产路由，admin/Prometheus 只暴露固定枚举、计数
和有界延迟。当前阶段没有启用 recent rejection，也没有收集真实群聊数据或允许 A5
控制发送。可再显式设置 `SOCIAL_ACTION_SHADOW_ENABLED=true`，在同一已获准窗口上
比较现有 generic proactive `ReplyBrief` 与 A5 社会动作映射；该层复用同一候选、快照
和 A5 决策，不再次运行参与策略，也不改变 prompt、模型生成、搜索、队列或发送。
可继续显式设置 `ROLE_ACTION_SHADOW_ENABLED=true`，仅在前两层均启用时聚合比较
Phase-02 当前动作与冻结的即时角色约束；该协调结果同样不会进入生产 prompt 或生产路径。
Phase-04 再通过 `LANGUAGE_REALIZATION_SHADOW_ENABLED=true` 独立开启固定决策语言实现
pair：只接收 local-context、非搜索、非事实问答、非敏感冲突的 A5-speak 窗口，复用 exact
Phase-03 treatment 和同一 primary HTTP 配置，交替 control-first/treatment-first，且 pair 内
不走 fallback。`LANGUAGE_REALIZATION_SHADOW_MAX_PENDING` 默认 2、硬上限 8；生成结果只在
后台内存中完成 guard/hard-failure 聚合，不写上下文、日志正文、学习存储或 QQ 发送。
`participation_probability_fixture.py` 在任何概率模型输出之前冻结 900 条 schema-v5
合成案例，按完整群拆成 train、calibration-fit、selection 和 untouched final 四个文件，
并用独立 manifest 固定 30 群、90 个全局唯一嵌套 session、family/risk Latin 排布、
条件、指标、优化和动作网格。Phase-10A authoring 不调用 `participation.decide()`，也不
拟合、预测、校准或读取 schema-v4 final 模块/产物；通用 evaluator 只做结构验证并返回
固定 `schema:probability_final_unopened`。随后 Phase-10B 在严格 allowlist 上完成两次
tracked attempt：第一次在写入前因精确 reload/recompute 不一致失败；修复后的第二次
完成 12 位 canonical replay，但得到有效 `selection_failed`。Final 未访问，Phase-10C
保持阻断。
离线 evaluator、fixture 和 study owner 仍不被 runtime 导入。runtime 只导入上述四个
默认关闭的 Shadow adapter；前三层不触发模型，Phase-04 仅在显式启用后发起有界 paired
HTTP 生成。所有层都不会持久化真实群聊、改变主动发言、触发搜索/QQ 请求或影响现有
production prompt rollout。

Phase-10B 的负面结果之后，`participation_risk_construct_fixture.py` 进一步把“可观测
结构性打断风险”和“需要真人标注的规范性伤害”分开。Phase-11A 在任何新测量实现前
冻结 864 条 schema-v6 虚构 primitive 案例、36 个完整群、108 个全局唯一 session 和
432 个匹配 pair，覆盖 floor ownership、explicit rejection、agent saturation、speaker
monopoly、sensitivity/conflict、reopening relief 六个轴及 12 组精确场景干预契约。
所有规范性标签均为空，生成/验证过程不调用 measurement、decision、model、runtime、
search、QQ、condition 或 final evaluator。这套冻结产物已由提交
`41347ce1813fd27b6d4fc31d978fa063090f5945` 单独固定；Phase-11B 可以从该锚点开始，
在该冻结边界 final 尚未打开；后续访问严格遵循下文 selection 与 evaluator 分别提交后的
冻结顺序。

Phase-11B 的测量规则现已先作为纯配置协议冻结，文件为
`tests/fixtures/participation_risk_construct_phase11b_protocol.json`，SHA-256 为
`1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133`。它固定六通道
公式、typed primitive/absence、R0–R6、指标分母、pair-preserving bootstrap、
canonical replay、12 项 selection gate 和
final 的 lexical pre-probe 拒绝顺序；协议阶段没有读取分区案例、实现测量/study owner
或产生测量、概率、条件输出。该协议已由提交
`50997b7a1d2e6193cde032b38be34f7afb6ab710` 独立固定，测量实现可以从这个不可变协议
锚点开始；在该协议冻结边界 final 尚未打开。

Phase-11C 现已按该协议实现三个职责分离的纯离线 owner：measurement owner 只接受 typed
`ParticipationSnapshot` 并产生六通道、ordinal structural hazard 与 typed normative
unknown；study owner 只允许 protocol/manifest/development/calibration/selection 五个精确
路径，负责 R0–R6、配对指标、六个相邻 contrast、pair-preserving bootstrap、12 项 gate
和 canonical replay；tracked 执行还会在读取研究输入前把 `source_commit` 精确绑定当前
repository HEAD，并拒绝非预注册 contrast 拓扑或 bytes/hash/signature/status 不一致的结果。
唯一一次 tracked development/calibration/selection 已从实现提交
`8094b7d3afca736d6b8a83c8efc76eacfea14262` 完成：12 项门禁全通过，aggregate artifact
SHA-256 为 `9eac42275bb89df1eda38155e5e99f2178e26a30042189df7c390429c4d58c2f`，replay
signature 为 `30392f929e48fe4dc3cd806a236b8acfd126a72a47071d246945ad3ac42605b0`，final access
仍为 false。该结果只证明冻结 synthetic counterfactual 的结构测量机械一致，不是人类
伤害、概率校准或真实群泛化证据。selection evidence 已由提交
`0bff6a17dcefa4389b7bcf9c2e8efa21f52bac63` 单独冻结；Phase-11F 已把 authoritative
selection hash 钉住并实现 final evaluator、精确输入顺序、final-aware access gate、
canonical result 与 `0600` 原子输出。唯一一次 tracked synthetic final 随后绑定 source
HEAD `9fae23b9bd55fb7f0f616bad3b014350602d0381` 执行并通过：288 cases、144 matched
pairs、12 groups、36 nested sessions 上 12/12 gates 为 true，R6 overall/六轴/target/
coverage/invariant 均为 `1.000000`。aggregate result SHA-256 为
`5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73`，replay signature
为 `045cd922c8ad73c21437f458d4e26988ab8b43f7b3aba4dcf166d65d67f207b9`，artifact mode
为 `0600`，授权 final open 恰好一次，bypass/Phase-10/external/runtime/normative counts
均为零。该 final pass 仍只证明冻结 synthetic counterfactual construct mechanics，
不是人类伤害、风险概率、真实群或跨模型泛化证据，也未授权 runtime 接入。

Phase-12 在此基础上建立独立真人构念验证的离线准备层，但仍未启动真人研究。
`human_participation_annotation.py` 将外部观察者的结构判断、perceived normative-risk 与
参与者 self-report 分成不可互填的 immutable schema；当前 self-report 只允许 typed
`not_collected`。它同时负责严格 opaque token、完整群/会话/分区隔离、qualification 与
预注册 exclusion audit、每个 evaluation unit 至少三名有效评分者，以及 primary ordinal
observed agreement、真正的 ordinal Krippendorff alpha、pairwise quadratic-weighted kappa
汇总、missingness、分布和 disagreement matrix。工具不生成 majority-vote gold。

`human_participation_annotation_study.py` 只提供纯内存 `mechanical_test_only` rehearsal，按
完整 group 和 group 内 nested session 重采样，每个 unit 及其全部 rater labels 始终作为
原子。输出是无 token、无文本、无 URL、无逐标签 trace 的 canonical SHA-256
checksummed aggregate，
可选写入使用 `0600` 同目录原子替换。CLI 默认禁用；即使显式传入 `--execute`，也会在
任何输入/输出探测前返回 `human_study_not_authorized`。当前没有真人 label、没有 tracked
human result、没有 study execution，也没有 runtime/search/model/QQ 接入；伦理、opt-in、
退出删除、标注者保护和独立审批完成前，不得把 mechanical gate rehearsal 称为人类证据。

`human_participation_annotation_rehearsal.py` 进一步实现 Phase-12C 冻结的五条件机械消融：
同一套 24 evaluation units、6 qualification units、6 groups、12 nested sessions 和 3 位
虚构 annotators 上，依次比较 unanimous、相邻分歧、反向极端分歧、`12/72` typed missing
以及 qualification exclusion。M4 使用独立 mechanical eligibility view 演练 `48/72`
completion 和每单元最少 2 人的失败门禁；普通 `AnnotationBundle` 仍严格拒绝少于 3 名有效
评分者。五条件共享 500 次完整群/嵌套会话 draws 与协议冻结的两组 seeds，总报告只保留
aggregate metrics 和 8 个方向门禁。tracked CLI 默认关闭、先绑定 source HEAD、且只能写入
冻结的 `0600` result path。唯一一次 tracked rehearsal 已绑定 source HEAD
`f96967e75ee9f294b9472835f0f9919cb29ced5b` 执行并通过，8/8 跨条件方向门禁为 true；aggregate
result SHA-256 为 `1a470a6d8bfc2e44266767e3ef0e0b435b2c0396a84e444c94f317447d9548fc`，
replay signature 为 `456a3298a070396bf1a77662722f6f032b244c18df425f20c99ce3339d750e83`，
mode `0600`，size `22363` bytes。M0 三项 agreement 为 1；M1 observed/alpha/QWK mean 为
`0.333333/0.770900/0.736264`；M2 的 alpha/QWK 降至 `-0.314889/-0.328520`，只失败 alpha
gate；M3 的 `12/72` typed missing 只失败 missingness gate；M4 保留 `72 raw / 48 eligible /
24 excluded`，只失败 completion 与 minimum-rater gates。结果继续固定
`human_evidence_available=false`、`human_study_executed=false`、
`pilot_advancement_authorized=false`，所有 external/runtime/network/model/search/QQ calls 为零。
公开内存 compose 不能设置 tracked 标记；只读 result regression 会重建 canonical self-check，
但不会调用 tracked runner、CLI 或真实输入。这个 pass 只验证统计工具对预注册机械扰动的
敏感性，不验证 ontology 可被真人理解、真人一致性或 Phase-11 构念的人类有效性。

Phase-13A 随后冻结 all-visible opt-in、withdrawal、complaint、incident-stop、retention 和
deletion 协议；Phase-13B 将其实现为两个新的 standard-library-only 离线 owner。
`human_annotation_governance.py` 使用严格 opaque token、policy version、logical sequence/tick
和 immutable event stream，分别投影 participant consent 与 group approval；只有 exact visible
set 中每一位成人都持有 purpose/version/validity 匹配的 active consent，且 group、context、
source、sensitive prescreen、retention、storage、complaint/incident/deletion 状态全部通过时，
窗口才得到 typed eligibility。Admin approval 只是必要条件，绝不替代 participant consent。
进入 lifecycle 的 eligibility 不是裸布尔值，而是把 exact candidate、policy、重算 decision 与
同一 unit 绑定的结构证据；伪造或移花接木的 evidence 会固定失败。
状态机拒绝 skip/reversal，并将 withdrawal 传播为 quarantine、deletion due 和 suspension；
重新 consent 新建 record，不会取消历史 deletion job。Deletion job 冻结 expected scope counts，
verified proof 必须由独立 auditor 提交 exact count-only 证明；retention record 绑定 study、policy
version 与 manifest duration，不能由调用方静默延长。Role/action matrix 还禁止同 actor 完成
consent、release 和 deletion verification 全链。

`human_annotation_governance_study.py` 只在内存中运行十个虚构 G0～G9 机械条件，验证正常
all-consented、decline、withdrawal cascade、unexpected participant、sensitive/complaint stop、
retention expiry、独立 deletion verification、role conflict 和 policy mismatch。输出只有 aggregate
condition/gate/count/zero-call 字段，使用 canonical self-check 与可选 `0600` 原子写入；本阶段
没有 tracked Phase-13 result。默认 CLI 和 `--execute` 都会在任何 input/output probe 前返回
`human_study_not_authorized`。机械通过不等于真实 consent、伦理批准、物理删除证明或 human
pilot 授权，runtime 也不导入这两个模块。

Phase-13C 随后在实现前冻结 tracked G0～G9 机械演练协议；独立的
`human_annotation_governance_rehearsal.py` 只为 Phase-13B canonical aggregate 增加 source-HEAD、
Phase-13A/B/C commit、固定场景/门禁顺序、完整 nested bytes/hash/signature 和 outer signature
绑定。`GovernanceTrackedRun` 会重新调用 canonical in-memory owner 并精确比较完整 nested
aggregate，因而不能通过同时篡改 nested/outer 并重新签名来伪造证据。该 owner 没有 input
reader；默认 CLI disabled，显式路径只能写 repository-root anchored 的固定 `0600` artifact，
且 source mismatch 必须先于任何 output probe 失败。唯一一次 tracked rehearsal 已绑定 source
HEAD `13e59bd84b264fb0a95e6121199181a76a2ec2f4` 执行并通过：G0～G9 `10/10`、冻结门禁
`12/12` 为 true。Private aggregate 的 SHA-256 为
`9d0f6bbe2cfca90c815b7250c65b0b63a0fe94381fe0309263ce496bdc9f63d2`，outer replay
signature 为 `572bc7ea754a6dfe9b90f7dc25e479bc2e80cba8fabd5af6b4843d4d55d108ab`，nested
SHA-256/signature 为
`9c992b817a72124dd3532f2f70026e24a1a2899a0fc6a9d080656163ca27d66f` /
`c583f584be06aa2a1092d94b87f52931304796c7e81d971376cc870897845c97`，mode/size 为
`0600/3085 bytes`。只读 regression 固定完整 outer/nested evidence，并在 runner、HEAD、writer、
Path 和 CLI 探针全部失败时重建 self-check。该 pass 只证明 invented governance mechanics；
`real_consent_collected`、human study authorization/execution、pilot advancement 和 physical
deletion 均为 false，所有 filesystem/external/runtime/network/model/search/QQ counts 为零。
Phase-13B 的真人 study CLI 仍始终返回 `human_study_not_authorized`。

Phase-14 在不接触真人数据的前提下，把未来研究的样本量规划实现为完整群级仿真，而不是把同一
群的消息误当独立样本。`participation_power.py` 冻结 P0～P6、4～20 个完整群、每群 4 个 session、
每 session 24 个窗口、400 replicates 和 300 次 complete-group bootstrap；联合推进同时要求
precision 实质改善、bootstrap superiority、recall non-inferiority、recall floor 和高风险误发言
下降，因此 always-silent 与 null 不能伪装成成功。唯一 source-bound run 绑定 source
`6d6585205359c4e0a64ae86e8e991fab4ef945ec`，12/12 mechanical gates 通过，但所有 condition 的
0.80 recommendation 都为 `not_reached`。P0 在 20 groups 的 joint power 为 `.5725`，P3 为
`.6850`；P4 recall erosion、P5 always-silent 和 P6 null 全部为 `0`。Private artifact 的 outer
SHA-256 为 `1c84b52aa2c2080a526f50654b2115d9f7dfcdb6f2711e7600cf5a546af7727e`，mode/size
为 `0600/73584 bytes`。这些数值只属于 invented planning assumptions，不是 pilot-derived power
或真实样本量；真人研究仍需伦理 authority、all-visible opt-in 和 pilot 参数。

### 有界反馈学习

机器人发送成功后会保存一份短期内部 trace，只记录这次实际用了哪些抽象群风格、用户偏好、会话节奏档位，以及自然度 guard 是否重试；不会保存聊天、回复、昵称、话题、URL、prompt、QQ 号或搜索内容。后续只有明确关联到这条回复的赞同、纠正、偏好拒绝、撤回、管理员操作，或同一特征反复触发自然度修复，才会形成反馈。笑声、简单追问、沉默和群里继续聊天都只算弱信号，不能单独把某种风格学进去。

```dotenv
FEEDBACK_LEARNING_MODE=observe
FEEDBACK_LEARNING_MODE_BY_GROUP=
FEEDBACK_PENDING_TTL_SECONDS=900
FEEDBACK_MAX_PENDING=512
FEEDBACK_MAX_PENDING_TASKS=32
FEEDBACK_OPERATION_TIMEOUT_SECONDS=3
FEEDBACK_BOT_ORIGIN_WINDOW_SECONDS=900
FEEDBACK_ECHO_ADOPTION_TTL_SECONDS=86400
FEEDBACK_ECHO_MIN_DISTINCT_SPEAKERS=2
FEEDBACK_REPAIR_THRESHOLD=3
FEEDBACK_AMBIGUOUS_MIN_DISTINCT_SPEAKERS=4
```

`observe` 是默认值：只写入脱敏聚合诊断，不改变 profile、style card 或 prompt。`apply` 才允许有界调整已经满足基础样本、人数和时间跨度门槛的特征；弱互动不能绕过这些门槛。`disabled` 会停止 trace、pending 和机器人用词回声跟踪，立即回到 Phase 7 行为。可以先按群灰度 `apply`，发现异常时把该群切回 `observe`，需要完全回滚时切到 `disabled`。

反馈写入使用独立的有界异步任务和超时，不阻塞发消息。每群私有 SQLite 当前 schema 为 v4，只保存固定枚举、计数、权重、修复 streak、管理员模式/审计/快照和不可逆的群内 opaque key。机器人刚说过的受控口头词不会立刻反向学成“群风格”；必须过回声窗口后由多位不同真人独立使用才会放行。这个机制只调节抽象风格置信度，不会把引用、来源说明或“根据搜索结果”之类报告腔加入回复。

## Prompt rollout：当前 Stage 0

Phase 0–10 的代码和离线验证已经完成，但生产 rollout 当前只停在 Stage 0：

- live 使用 pinned legacy control；
- 同一事件额外执行一次本地 `social_v2` metadata-only shadow composition；
- group/session/user/feedback 四个学习注入层均未由 rollout 开启；
- shadow 不增加搜索、模型、自然度重试或发送调用；
- 只允许一个同时属于正常 allowlist 与 rollout enrollment 的群进入该路径；
- release gate 仍为 `insufficient_evidence`，没有 Stage 1–4、线上改进或人类偏好通过的声明。

截至 2026-07-15，匿名聚合观测显示服务 active/healthy，rollout 配置
enabled/valid、mode 为 shadow、stage 为 0、enrollment count 为 1、rollback
ready。本次审查的最终匿名只读快照包含 23 次自然 direct shadow 成功、0 次 shadow
失败；live control 为 22 次 direct accept、1 次 retry、0 次 direct failure，
false refusal、privacy/safety/artifact/transport failure 均为 0。候选 prompt
相对 control 为 22 次 `much_smaller`、1 次 `smaller`。样本仍远不足以支持晋级。

操作与回滚见 [docs/prompt-rollout-operations.md](docs/prompt-rollout-operations.md)，
预声明门禁见 [docs/prompt-rollout-release-gates.md](docs/prompt-rollout-release-gates.md)。

## 管理页与可观测性

本地管理页：

```text
GET /admin
GET /admin/state
POST /admin/groups
GET /metrics
```

loopback 请求可直接访问 admin；非 loopback 请求必须提供 `BRIDGE_INBOUND_TOKEN`。`/admin` 是面向日常运行观察的简洁仪表板，只突出服务状态、回复成功/失败、模型路由、队列/inflight、搜索/OCR、上下文和各群主动发言状态。完整的安全诊断字段仍保留在兼容的 `/admin/state`，页面不展示 prompt 组成、原始 JSON、聊天内容、模型输出、URL、凭据或私有路径。

页面顶部的“添加群聊”会调用经过同一鉴权保护的 `POST /admin/groups`。请求仅接受一个正整数 `group_id`；成功后会在 `GROUP_CONFIG_DIR` 下补齐缺失的 `persona.md`、`knowledge.md`，原子写入 `GROUP_LIST_FILE`，并立即更新运行中的已发现群列表，无需重启。已有文件不会被覆盖；重复群、非法请求、非安全路径或存储失败会返回固定错误。Web 进程不会执行 `scripts/add_group.sh`。

现有经过认证的管理 API 还提供群风格/用户偏好模式切换、pin/weaken/disable、
精确 reset、非内容配置 export/restore、persona replace/reset，以及无副作用的
synthetic preview。preview 不更新 rollout observer，也不读取或返回原始聊天。

runtime stats 默认写入 `logs/runtime_stats.jsonl`。文本模型调用 stat 为 `model_call`，counter 为 `model_calls` / `model_errors`。

Prometheus metric 保留 `qq_hermes_` 项目 namespace，例如：

- `qq_hermes_messages_total`
- `qq_hermes_replies_total`
- `qq_hermes_errors_total`
- `qq_hermes_model_call_duration_seconds`
- `qq_hermes_web_search_duration_seconds`
- `qq_hermes_web_search_reply_quality_total`
- `qq_hermes_web_search_stage_attempts_total`
- `qq_hermes_web_search_stops_total`
- `qq_hermes_web_search_basic_credit_equivalent_attempts_total`
- `qq_hermes_ocr_duration_seconds`
- `qq_hermes_ocr_local_events_total`
- `qq_hermes_ocr_local_duration_seconds`
- `qq_hermes_ocr_local_direct_inclusions_total`
- `qq_hermes_ocr_semantic_continuations_total`
- `qq_hermes_ocr_semantic_skip_shadow_candidates_total`
- `qq_hermes_ocr_semantic_skip_shadow_completions_total`
- `qq_hermes_ocr_direct_local_inclusion_shadow_events_total`
- `qq_hermes_ocr_direct_local_inclusion_shadow_captures_total`
- `qq_hermes_ocr_direct_local_inclusion_shadow_duration_seconds`
- `qq_hermes_ocr_direct_local_inclusion_shadow_additional_wait_seconds`
- `qq_hermes_ocr_direct_local_inclusion_shadow_errors_total`
- `qq_hermes_queue_size`
- `qq_hermes_feedback_learning_events_total`
- `qq_hermes_feedback_learning_pending`
- `qq_hermes_feedback_learning_expired_total`
- `qq_hermes_feedback_learning_dropped_total`
- `qq_hermes_feedback_learning_tasks`
- `qq_hermes_feedback_learning_repair_streak_bucket`

默认不导出 `group_id` label。禁止把聊天、prompt、query、URL、token、OCR text、模型输出或原始错误正文放进 metric label。
搜索 basic credit-equivalent 是 bridge 在实际发出 Tavily `basic` 请求前后按尝试
次数本地计算的成本代理，不是供应商账单或账户用量。

## NapCat / OneBot

NapCat 使用原生手动扫码登录；启动脚本不传入自动登录账号。需要重新登录时，打开本机 `http://127.0.0.1:6099/webui/qq_login`，使用 NapCat 启动日志中的 WebUI 密钥进入登录页面。

关键配置：

```dotenv
BOT_QQ=
ONEBOT_HTTP_URL=http://127.0.0.1:3000
ONEBOT_ACCESS_TOKEN=
BRIDGE_INBOUND_TOKEN=
```

NapCat 将 OneBot v11 群事件 POST 到 bridge 的 `/onebot`。bridge 通过 OneBot HTTP API 发送群消息。建议同时设置 inbound token 和 OneBot access token，并限制管理端口的网络暴露。

## 验证

快速编译：

```bash
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
```

全量测试：

```bash
./venv/bin/python -m pytest tests -q
```

共享 pytest 启动边界会强制关闭 prompt rollout 和私有学习注入；rollout 专项
测试显式构造 synthetic settings。因此本机正在运行 Stage 0 也不会改变普通
测试的 prompt 路径或读取 live aggregate state。

脱敏离线搜索质量评测（固定合成问题和保留测试域名，不包含真实群聊、真实 URL 或 secret）：

```bash
./venv/bin/python -m qq_hermes_bridge.search_eval tests/fixtures/search_quality_eval.json
```

反馈学习回放同样完全离线，只输出固定 case、计数和分数：

```bash
./venv/bin/python -m qq_hermes_bridge.feedback_learning_eval tests/fixtures/feedback_learning_replay.json
```

主动参与 A0–A4 合成消融同样完全离线：

```bash
./venv/bin/python -m qq_hermes_bridge.participation_eval tests/fixtures/participation_ablation_baseline.json
```

校准切分、留出测试和聚类 bootstrap 研究也只使用同一份哈希绑定的合成 fixture：

```bash
./venv/bin/python -m qq_hermes_bridge.participation_study \
  tests/fixtures/participation_ablation_baseline.json \
  tests/fixtures/participation_study_assignments.json
```

固定阈值 A4/A5 社会角色对比使用另一套全新 schema-v2 合成群/session：

```bash
./venv/bin/python -m qq_hermes_bridge.participation_role_study \
  tests/fixtures/participation_social_role_challenge.json \
  tests/fixtures/participation_social_role_assignments.json
```

同一固定夹具的 role × recent-rejection 因子归因使用独立 manifest：

```bash
./venv/bin/python -m qq_hermes_bridge.participation_factorial_study \
  tests/fixtures/participation_social_role_challenge.json \
  tests/fixtures/participation_social_role_factorial_assignments.json
```

该研究不重新选择阈值，A4 与 A5 都固定使用 Phase 05 的 `16`。当前 15 个
held-out 合成窗口中，A4 precision 为 `0.8333`、recall 为 `1.0`、高风险误发
为 `0.1667`；A5 precision/recall 为 `1.0/1.0`，高风险误发为 `0.0`。这说明
完整 A5 在新诊断集上修复了一类助手式抢话。进一步的 2×2 因子消融显示，留出集
中的该次修正完全由 role-only 条件复现；rejection-only 与 A4 相同。开发集里两项
因素各自修正一个不同错误，因此现有留出集并没有为近期拒绝提供有效的边际挑战。
这些结果仍不是人类标注、统计显著性、真实群聊或运行时可部署证据。

270 条 schema-v3 扩展挑战先冻结数据、标签和 split，再运行策略。生成器字节核对：

```bash
./venv/bin/python -m qq_hermes_bridge.participation_expanded_fixture
```

它包含互不跨 split 的 train/calibration/test 群，每个 split 各 90 条，并各自平衡
30 条 speak、30 条 silence、30 条 ambiguous；其中 15 条预声明为 rejection-
discriminative，15 条预声明为 observer-role-discriminative。生成器默认只核对 tracked
字节和哈希，不调用参与策略。冻结哈希为：

```text
dataset  8137f2cc99dc501f5040685223ac987d06971420b4c5fb2fe9d1482c74b623c7
manifest 8de9af93b6daaeca8755a02ce9cf1a7e025a21595cc7af2be9ddc19414f40d29
```

冻结提交后，盲开评估使用固定阈值 `16`：

```bash
./venv/bin/python -m qq_hermes_bridge.participation_expanded_study \
  tests/fixtures/participation_expanded_rejection_challenge.json \
  tests/fixtures/participation_expanded_rejection_assignments.json
```

该命令当前预期退出 `1`，因为它成功完成评估但总体预注册门禁失败。rejection 目标模式
在 train/calibration/held-out test 均为 `15/15`；observer 目标模式均为 `0/15`，原因
是 A4 已在这些案例上全部沉默。Calibration 的 A4、role-only、rejection-only、full
分别为 precision/recall/coverage/high-risk `0.5714/0.6667/0.4444/0.5`、
`0.4/0.3333/0.3333/0.5`、`1/0.6667/0.2778/0`、
`1/0.3333/0.1667/0`，失败项是 observer、recall 和 coverage。Held-out 对应结果为
`0.6667/1/0.5556/0.5`、`0.5714/0.6667/0.4444/0.5`、
`1/1/0.3889/0`、`1/0.6667/0.2778/0`；rejection-only 相对 A4 的差值为
`+0.3333/0/-0.1667/-0.5`，role-only 为 `-0.0953/-0.3333/-0.1112/0`。
Held-out 因 observer 和 recall 失败，总体仍不通过。结果打开后没有修改 fixture、
manifest、阈值或标签；该 test 已被查看，后续不得再作为调参后的无偏 final test。
这些结果证明的是可复现的合成边际归因与完整 A5 的 recall 回归，不是人类标注、统计
显著性、真实群聊或运行时可部署证据。

Phase-09A 已在任何 revised-role 实现或评估之前冻结新的 180 条 schema-v4 untouched
final test。它包含 10 个虚构群、每群 3 个嵌套 session、每群 18 条，并在每群保持
6 speak / 6 silence / 6 ambiguous；全局含 helper、companion、banter speak 各 20 条，
20 条近期明确拒绝 silence、四类 observer silence 共 40 条，以及六类 ambiguous
control 共 60 条。Helper/companion 只含两名活跃说话者且没有显式群体称呼，用于后续
检验 bounded implicit-public-floor，而不提前运行该策略。生成器只对 60 个 rejection/
observer 目标运行阈值 `16` 的 A4，且这些目标全部为 A4 speak：

```bash
./venv/bin/python -m qq_hermes_bridge.participation_final_fixture
```

冻结哈希为：

```text
dataset  1ba50462125af04684b4e24c4577447c82574e0bc8bbe99eeb734320344b2253
manifest 2a4ee3f4e599425689656aca08d2492343a3bf065faa95d04a17f68a0414200c
```

Manifest 已固定六条件、四个主要对比、群/session assignment、family counts、配对
cluster bootstrap 参数、Phase-09B calibration gates 和 Phase-09C final gates。该 final
test 仍未运行任何 A5、legacy-role、revised-role、rejection-only 或 full 条件；后续只有
在 Phase-09B 仅使用旧 train/calibration 完成开发并提交后才允许盲开。

Phase-09B 的开发 loader 对完整 schema-v3 bytes 先核对旧 dataset hash，但只解析最前面的
180 条 train/calibration 案例；在第一个 held-out object 前停止。独立 calibration manifest
哈希为：

```text
ec22c4a64ac38f7efa789cbc5554e8fbc852745b895723fd03c670fdca7221ef
```

```bash
./venv/bin/python -m qq_hermes_bridge.participation_role_robustness_study
```

默认 `SocialRoleResolverConfig()` 保持 legacy A5；显式开启 bounded
`implicit_public_floor` 后，安全的两人 help/vent、本地 generic group-question 和近期多人
companion cue 可以解析为 helper/companion，同时 quote、closed dyad、hostile、sensitive
和 sender dominance 仍优先进入 observer。Calibration 的 revised-full
precision/recall/F0.5/coverage/high-risk 为 `1.0/1.0/1.0/0.3889/0.0`，helper、companion、
banter recall 均为 `1.0`，rejection pattern 为 `15/15`；全部预注册 advancement gates
通过。Phase-08 held-out 与 schema-v4 final 均未处理。Final evaluator 代码已冻结，但成功
路径仍须等待 Phase-09B 提交后由 Phase-09C 单次盲开。

Phase-09C 已在提交链完成后首次盲开 exact schema-v4 bytes，命令退出 `0`。180 条
untouched-final 合成案例上，revised full 的 precision/recall/F0.5/coverage/high-risk 为
`1.0/1.0/1.0/0.3333/0.0`；rejection 和 observer pattern 分别为 `20/20` 与 `40/40`，
helper、companion、banter recall 均为 `1.0`。相对 legacy full，revised full 的 recall
提升 `+0.6667`、coverage 提升 `+0.2222`，precision 和 high-risk 不变。相对 A4，
precision 提升 `+0.5`、high-risk 降低 `-1.0`，recall 持平 `1.0`。13 项 final gate
全部通过，canonical aggregate hash 为：

```text
42d48d2a14a0fb6e468ec5102957c7f1187a4a96d27d84826519bc608a1a9991
```

30-session bootstrap 中，revised-vs-legacy-full recall 区间为 `[0.5833, 0.75]`，
coverage 区间为 `[0.1944, 0.25]`；10-group 区间因每个合成群的平衡效应相同而退化为
点值。该结果只证明 frozen synthetic artifact 上的可复现方向，不是生产运行时、真实
群聊 prevalence、概率校准、统计显著性或人类偏好证据。Final test 已永久打开，之后
只能做只读复现，不能修改 fixture、manifest、policy、resolver、threshold、gate、
assignment 或 evaluator decision logic。

Phase-10A 已在任何概率拟合、预测、校准或条件评估之前冻结新的 schema-v5 概率基准。
它包含 900 条虚构案例、30 个互不跨分区的群和 90 个全局唯一嵌套 session；四个完整群
分区分别为 train `300/10/30`、calibration-fit `150/5/15`、selection `150/5/15`
和 untouched final `300/10/30`。每群固定 30 条、三类标签各 10 条、15 个高层 family
各两条，并用闭式 Latin 排布保证每个 session 10 条、高风险 4 条、同一 family 两例位于
不同 session。四分区使用不同 wording/structure bank，输入窗口语义指纹、template、
wording、speaker variant、group 和 session 均跨分区不相交。

```bash
./venv/bin/python -m qq_hermes_bridge.participation_probability_fixture
```

冻结哈希为：

```text
train            171caf814aacb401f50449ffdda453d5e2a49e39f286987195d31ba29e4b295b
calibration-fit  ab841f25bcb41272a399b2429e29ef74097063ad100c3bfd447db5073ef83214
selection        0d6c443a08363987abd5abed82d4879ef4fe61e4fecb09996c3663315cc5c090
final            ce411edb22b53a1fbbef5060ec682520b0c11c49606703568bbe628c0c44110c
manifest         704c42b109022723c3267d2d4f965fed57bffe4d681d5639678f340615cb8029
```

Phase-10A authoring 只允许 schema、平衡、隐私、隔离、确定性字节和哈希检查。生成器
不导入 participation policy、schema-v4 final、runtime 或模型模块；动态测试也让任何
decide/fit/predict/calibrate 调用立即失败。该冻结已单独提交，后续 Phase-10B selection
始终未打开 final。

在模型实现之前，Phase-10B 已先单独提交机器可读 protocol amendment：
`tests/fixtures/participation_probability_phase10b_protocol.json`，SHA-256 为
`edfd296bd60a712a0b91b5226cf97a2a33995aa9abaf25ed8d6cb1bb09de49ca`。
它固定 75 个 `ParticipationSnapshot` primitive feature 的精确顺序、fold-train-only
population-std normalization、C0/C1/C4 解释、82,944 个 C7 grid 组合、9 个 C4 binary
floor 对、risk-coverage/空值/tie/bootstrap 细节、parameter 两提交协议，以及只允许
manifest/amendment/train/calibration-fit/selection 的 no-final-access 路径策略。本 amendment
自身不实现或运行模型。

Phase-10B implementation-commit 代码现已分成三个纯离线 owner：
`participation_probability.py` 负责 exact 75 features、immutable contracts、stable
multinomial/binary optimizer、normalization/calibration、C0-C7 action、metrics、grid、
bootstrap 和 canonical parameter serialization；`participation_probability_study.py`
负责 manifest/amendment hash 和只含 train/calibration-fit/selection 的 exact allowlist；
`participation_probability_final_study.py` 在 authoritative parameter hash 未 pin 时只返回
`probability_final_study:parameter_unpinned`，并在 final filesystem access 前停止。

`participation_probability_study.run_selection(source_commit, ...)` 显式串联完整
CV/refit/calibration/selection/report/reload-recompute 流程；它只在调用时执行，默认 CLI
不带 `--execute` 会返回 disabled，且只有显式 output paths 才写 bytes。Gate 失败仍保留
aggregate result 并返回非零。第一次 tracked attempt 使用 source
`79402e110e8e277fd8ff0956ee8ea6b225128fee`，在写入前因
`reload_recompute_mismatch` 退出 `2`，没有 canonical output。修复将 model、normalizer
和 calibrator 在 selection 前统一到 12 位 artifact 表示，并从该 canonical pipeline
重算 calibration evidence。第二次 source
`da93d5c74fdd408cbb61ade3c52e8998aff907fc` 精确 replay 成功，但因三项预注册 gate 失败
以 `selection_failed`、exit `1` 结束。

Canonical parameter、result、signature SHA-256 分别为：

```text
ed06731acd2d7998241cfaaf75a1319b399d985ca61a5e7713122edd77ba53d8
dface29de1a589b06ce0cf807aab4f6c2ffc677ee3c4b1b3798ef370f14030ff
0da557ef05b7f0ad9f64ddef0dfd005db4c03ecbc786dcf5e570e98ba2ec3830
```

九项 gate 通过；失败项为 high-risk ECE `0.105016 > 0.08`、C7 risk-coverage
weak dominance 和 probability-head nondegeneracy。C7 precision/recall/F0.5 为
`1/1/1`，但 risk AUPRC 仅 `0.348847`。这只说明当前冻结 synthetic risk-label 分布
不能由现有 primitive features 稳定校准，不表示真实群聊概率参与失败。
`AUTHORITATIVE_PARAMETER_HASH` 保持 `None`，final access 为 false，Phase-10C 被阻断。
结果回归由 `tests/test_participation_probability_selection_result.py` 固定。

Phase-11A 随后冻结 schema-v6 可观测风险构念基准：development、calibration、
selection、final 分区 SHA-256 依次为：

```text
3cb2dc73caf10eaf84b66a4388fbdb85c803d598702e8ada9d4f40e5d9acaa39
c058c25baacbb88c645106f2d92e0f8daea9798f00996ff3c442b3b66069f09b
659da2fbe4f44c220aa08e8e7d72ec87a618945e7909f5a9867e99d1ec6bca0e
2c0473f2e59628a0940afab9b8db218a50ea0d3589c9d9cfab5b251005850939
```

manifest SHA-256 为
`b92e739eb03a0250904b486b4d3d784373fffd7d2581ebd835e8e540bbee71a0`。
该 manifest 固定 864/36/108/432 拓扑、六轴、12 组精确 intervention contract、
不相交 channel owner、零 synthetic normative label 和 unopened-final 边界。
这些哈希已由独立 freeze commit
`41347ce1813fd27b6d4fc31d978fa063090f5945` 固定。Phase-11B 现在可以开始，但必须
保持 fixture、manifest、12 组契约、五个哈希和 unopened-final 边界不变。

Phase-11B 预实现协议 SHA-256 为
`1d980392aef41c9273899f3fd1e46ecdb2572b819df0e381570d165515609133`。该独立配置在
任何 measurement/study owner 出现前固定精确公式、比较容差、typed disabled/unknown、
R0–R6、指标分母、500 次 pair-preserving complete-group/层级 session bootstrap、
percentile/canonical replay、12 项门禁和
development/calibration/selection allowlist；final 仍需在任何 filesystem probe 前拒绝。
协议冻结提交为 `50997b7a1d2e6193cde032b38be34f7afb6ab710`；后续实现可从该锚点
开始，但不得改变已经固定的公式、门禁或 final 边界。

Phase-11 tracked selection 已执行一次并通过。development/calibration/selection 的 R0–R6
overall direction 与 coverage 都按 `0, 1/6, 2/6, …, 1` 递增；六个新轴各自带来
`+1.000000` 的 own-axis accuracy，既有轴回归为零，R6 的六轴 direction、invariant 和
coverage 均为 `1.000000`。这套整齐结果来自完全配平、单轴隔离的 synthetic benchmark，
只能称为 construct mechanics pass。selection artifact 已单独提交并被 Phase-11F final
owner 固定。唯一一次 tracked final 已从 source HEAD
`9fae23b9bd55fb7f0f616bad3b014350602d0381` 执行，exit `0`、status `final_passed`；
288/144/12/36 topology 上 R0–R6 的 overall、target 和 coverage 仍按
`0, 1/6, 2/6, …, 1` 递增，12/12 final gates 通过。结果 artifact hash 为
`5ee7b08e7a7cd0033e8e408d38e19892852295ceca93c925dea9f3bc2747eb73`，signature 为
`045cd922c8ad73c21437f458d4e26988ab8b43f7b3aba4dcf166d65d67f207b9`；
`final_accessed=true` 仅表示协议授权的一次 final open，不表示生产数据访问或 runtime
部署。接下来仍需独立真人标注、未见真实群、跨模型、shadow 与 opt-in 在线研究。

Phase-12B 已实现上述真人标注的离线合同与机械统计演练，但没有执行真人 pilot。门禁阈值
（ordinal alpha `>= 0.67`、insufficient-context `<= 0.15`、completion `>= 0.80`、每 unit
至少 3 名有效评分者，以及 fabrication/privacy/replay/external/runtime 为零）只被冻结在
mechanical manifest 中；即使全部通过，输出仍固定
`human_evidence_available=false`、`pilot_advancement_authorized=false`。
这里的 replay signature 是无密钥 SHA-256 完整性校验，不是来源认证；未来任何 tracked
真人结果仍必须在独立提交或受控登记中外部锚定完整 result hash，不能只信任 artifact 内部
可重新计算的 digest。

Phase-12C 的 M0～M4 deterministic rehearsal owner 已实现，唯一 tracked run 也已从
`f96967e75ee9f294b9472835f0f9919cb29ced5b` 执行并保留。结果 8/8 directional gates 通过，
完整 artifact hash 为 `1a470a6d8bfc2e44266767e3ef0e0b435b2c0396a84e444c94f317447d9548fc`，
signature 为 `456a3298a070396bf1a77662722f6f032b244c18df425f20c99ce3339d750e83`。
它证明工具能按预注册方向区分相邻/极端 ordinal disagreement、typed missing 与资格排除，
同时保持 privacy、exact replay、zero-call 和 human-evidence false。该结果只验证机械敏感性；
不能说明真人能够理解 ontology、真实评分者会达成一致或 structural index 具有人类构念效度。

当前 fixture 包含 43 个虚构多人窗口，比较 Always Silent、Always Speak、
冻结的 current heuristic 和 A0–A4。输出只有 aggregate precision/recall/F0.5、
高风险误发、ambiguous abstention、coverage、动作/对象准确率、失败类型和延迟
桶；study 输出另外包含 split 数量、校准阈值、留出指标和确定性 95% 聚类区间。
两者都不含消息、case/group/session 标签或私有配置。阈值选择不是概率校准，
这些结果仍只是诊断证据，不是人类标注、真实群聊效果、自然 prevalence、统计
显著性或跨群泛化证明。当前 split 也是从已检查过的 43 个案例中冻结出来的，
所以 held-out 只证明实现上没有用 test 选阈值；下一阶段仍需用全新、预先冻结的
独立合成群重新挑战所选阈值。

评测使用严格的版本化合成数据格式，固定要求至少 64 个不重复的有效类别；当前权威数据集覆盖 64 类。它直接调用 canonical v2 intent、planner、ranking、assessment、orchestrator、运行时可用性、evidence rendering 和自然回复清理，使用纯内存脚本 provider，不触网、不读取 live key。必需维度包括计划/隐私/时效/来源/冲突、精确调用与停止成本、边界渲染、自然中文、链接策略和 false-refusal；每个维度都必须由多个独立案例覆盖并得到 `1.0`，总分也必须为 `1.0`。`--min-score` 只供本地探索降低普通断言阈值，格式、覆盖深度和执行错误始终失败；提交门禁使用默认满分标准。

提交前检查：

```bash
git diff --check
git status --short
```

Prompt rollout 聚焦验证：

```bash
./venv/bin/python -m pytest \
  tests/test_prompt_rollout_module.py \
  tests/test_prompt_rollout_runtime.py \
  tests/test_bridge_prompt_rollout.py \
  tests/test_prompt_rollout_release.py \
  tests/test_prompt_rollout_canary.py -q
./venv/bin/python -m qq_hermes_bridge.prompt_rollout_canary validate
./venv/bin/python -m qq_hermes_bridge.prompt_rollout_canary shadow-readiness
./venv/bin/python -m qq_hermes_bridge.prompt_rollout_canary rollback-drill
```

`tests/test_runtime_independence.py` 会在临时 `BASE_DIR`、无仓库 `.env`、清空历史前缀变量的子进程中导入 runtime，并验证文本与 OCR 路由只使用本服务的 HTTP 配置。

## 群聊背景事实自动学习

背景事实模块把符合条件的普通群消息异步抽取为可审计 observation，并按群分别写入
`groups/<group_id>/background_facts.sqlite3`。完整聊天记录仍由 archive 所有；事实库只保存
有来源关系的结构化主张、支持/矛盾状态和本地重算置信度。记录默认长期保留，过期或被
supersede 的历史仍可审计，但只有 lifecycle 可用、未过期且置信度 `>= 0.60` 的事实才能
进入检索结果。

三个开关相互独立：

- `BACKGROUND_FACT_LEARNING_ENABLED`：开启异步学习写入；
- `BACKGROUND_FACT_RETRIEVAL_SHADOW_ENABLED`：执行本地检索并只记录内容安全指标；
- `BACKGROUND_FACT_PROMPT_ENABLED`：把同一个检索 bundle 作为不可信、低权重且有字符预算的
  背景 section 交给提示词。关闭后不会留下空 section，原提示词路径保持不变。

`BACKGROUND_FACT_ALLOWED_GROUP_IDS` 必须非空，且只对同时存在于当前可用群注册表的群生效。
建议依次开启 learning、retrieval Shadow、prompt consumer；任何一步都可独立关闭，无需迁移
persona、people、knowledge、style 或 archive 数据。运行时统计和 `/metrics` 只含固定状态、
计数和延迟，不含群号、聊天文本、事实正文、模型输出、路径或异常内容。

本地或带 Bearer token 的管理接口提供 `/admin/background-facts` 查询，以及 enable/disable、
删除事实、删除主体、重建索引、私有导出、备份和 reset。导出与 list 是显式管理操作，可能
返回私有事实正文；不要把结果复制到日志或提交到 Git。

### Topic-aware episodic memory Stage C

Stage C adds an independent, write-only structural learner beside background
facts. Accepted non-command group turns are queued only after event deduplication,
message precheck, self-echo filtering, secret rejection, and the raw archive
attempt. The worker records opaque turn/speaker keys, episode membership,
temporal links, and source-linked lexical sketches in each group's private
`episodic_memory.sqlite3`; it does not copy raw turn text into the turn table.

`EPISODIC_MEMORY_LEARNING_ENABLED` and `EPISODIC_MEMORY_ALLOWED_GROUP_IDS` are
both required. The configured allowlist is intersected with the active group
registry. Queue pressure, malformed candidates, storage failures, and shutdown
cancellation affect only derived learning and cannot delay or change routing,
model calls, prompt construction, generation, validation, or sending.

Projection, retrieval Shadow, and prompt consumption remain separate default-off
switches. Stage D adds the separately default-off
`EPISODIC_MEMORY_OUTCOME_PROJECTOR_ENABLED` selector. When both it and
`EPISODIC_MEMORY_PROJECTION_ENABLED` are true, projection uses the deterministic
source-extractive D11 projector and makes no model or network call; when false,
the prior semantic projector remains the control. Neither arm enters prompts or
sending. Retention is long-term; deletion remains explicit and tombstone-aware.

## 安全清单

- 不提交 `.env`、QQ cookie/token、API key、QR code、群聊日志或私有群资料。
- 不记录 prompt、聊天文本、模型回复、搜索 query/result、OCR text、图片 URL 或 provider response。
- 搜索只发送经过清洗的当前用户查询，不发送完整 event 或群上下文。
- 外部 OCR 必须显式开启，OCR 文本默认不持久化。
- 对外网暴露 bridge 时配置 inbound token，并为 `/admin` 与 `/metrics` 设置网络访问控制。

## 文档索引

- [docs/README.md](docs/README.md)：架构、prompt、搜索与运维文档入口
- [docs/codegraph.md](docs/codegraph.md)：canonical module/data-flow graph
- [docs/group-chat-prompt-evolution-plan.md](docs/group-chat-prompt-evolution-plan.md)：Phase 0–10 实施手册
- [docs/group-chat-prompt-evolution-implementation-audit.md](docs/group-chat-prompt-evolution-implementation-audit.md)：实现与当前运营验收状态
- [docs/search-v2-final-audit-report.md](docs/search-v2-final-audit-report.md)：联网搜索 v2 最终审计

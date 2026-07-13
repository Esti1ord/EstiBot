# qq-hermes：独立 QQ 聊天机器人服务

`qq-hermes` 是一个基于 FastAPI、NapCat/OneBot v11 和 OpenAI-compatible HTTP API 的 QQ 群聊机器人。仓库名与 Python 包名作为项目 namespace 保留；模型生成、联网搜索、OCR、上下文、主动发言、管理页和可观测性都由本服务直接实现。

## 架构

```text
NapCat / OneBot v11
        |
        v
bridge.py -> qq_hermes_bridge/runtime.py
        |          |            |
        |          |            +-> vision.py -> OpenAI-compatible OCR API
        |          +-> typed SearchRuntime v2
        |                 Tavily -> conditional AnySearch -> SearXNG fallback
        +-> generation_service.py -> model_client.py -> OpenAI-compatible text API
        |
        +-> context / queues / proactive policy / output safety / admin / metrics
```

核心边界：

- 文本生成只走 OpenAI-compatible HTTP，不存在外部模型 CLI 或会话数据库回退。
- 联网搜索由 bridge 决策、清洗查询、调用 provider、规范化证据，再把有边界的证据交给最终生成。
- OCR 使用独立的图片模型路由，不继承文本模型的 provider、URL 或 API key。
- 每个 direct 或 proactive intent 最多发送一条最终回复；搜索失败不会先发送“稍后告诉你”。
- 日志、runtime stats、metrics 和 admin state 不记录 prompt、聊天内容、搜索查询/结果、OCR 文本、provider URL、API key 或响应正文。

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
│   ├── prompt_service.py             # direct/proactive prompt 构建
│   ├── context_store.py              # 群上下文和摘要
│   ├── metrics.py                    # dependency-free Prometheus exporter
│   └── admin_view.py                 # 内容安全的本地管理页
├── groups/                            # 私有群配置与 persona/people/knowledge
├── scripts/                           # 运维辅助脚本
├── tests/                             # pytest 测试
├── .env.example                      # 唯一维护的配置示例
└── start-bridge.sh
```

## 安装与启动

要求 Python 3.11+。在仓库根目录创建虚拟环境并安装项目运行依赖：

```bash
python3 -m venv venv
./venv/bin/pip install fastapi uvicorn httpx pydantic pytest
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

## 模型配置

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
DIRECT_MODEL_TIMEOUT_SECONDS=0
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
OCR_MAX_BYTES_PER_IMAGE=6291456
OCR_DOWNLOAD_TIMEOUT=8
OCR_PROVIDER_TIMEOUT=30
OCR_MAX_RESULT_CHARS=800
OCR_DIRECT_PROMPT_WAIT_MS=1200
OCR_INCLUDE_IN_PROMPT=true
OCR_INCLUDE_IN_CONTEXT=true
OCR_PERSIST_TEXT_IN_CONTEXT=false
```

主、备 OCR identity 归一化后相同会跳过重复 fallback。超时、HTTP 错误、无效 JSON、缺少模型/URL/API key 等都映射到固定低基数 reason，不包含响应正文。

## 群配置、上下文与主动发言

允许群配置：

```dotenv
TARGET_GROUP_ID=
GROUP_IDS=<group_id>,<group_id>
GROUP_CONFIG_DIR=/path/to/qq-hermes/groups
```

每个群可以维护：

```text
groups/<group_id>/persona.md
groups/<group_id>/people.md
groups/<group_id>/knowledge/
groups/<group_id>/self_learning.json
```

上下文、direct 队列、proactive 队列、发送锁、OCR task 和主动发言状态按群隔离。无效或未 allowlist 的 `group_id` 会在副作用前拒绝。

主动发言由 bridge 内部的评分、队列、冷却和重验证控制。只有候选已经通过队列策略和 score/opening 重验证后才可能联网搜索或调用模型。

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

反馈写入使用独立的有界异步任务和超时，不阻塞发消息。每群私有 SQLite 当前 schema 为 v3，只保存固定枚举、计数、权重、修复 streak 和不可逆的群内 opaque key。机器人刚说过的受控口头词不会立刻反向学成“群风格”；必须过回声窗口后由多位不同真人独立使用才会放行。这个机制只调节抽象风格置信度，不会把引用、来源说明或“根据搜索结果”之类报告腔加入回复。

## 管理页与可观测性

本地管理页：

```text
GET /admin
GET /admin/state
GET /metrics
```

loopback 请求可直接访问 admin；非 loopback 请求必须提供 `BRIDGE_INBOUND_TOKEN`。管理页只展示模型/provider 的安全标签、HTTP route configured/ready 状态、队列/上下文/OCR 计数和低基数错误汇总。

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
GROUP_IDS=975805598,1079839771 ./venv/bin/python -m pytest tests -q
```

脱敏离线搜索质量评测（固定合成问题和保留测试域名，不包含真实群聊、真实 URL 或 secret）：

```bash
./venv/bin/python -m qq_hermes_bridge.search_eval tests/fixtures/search_quality_eval.json
```

反馈学习回放同样完全离线，只输出固定 case、计数和分数：

```bash
./venv/bin/python -m qq_hermes_bridge.feedback_learning_eval tests/fixtures/feedback_learning_replay.json
```

评测使用严格的版本化合成数据格式，固定要求至少 64 个不重复的有效类别；当前权威数据集覆盖 64 类。它直接调用 canonical v2 intent、planner、ranking、assessment、orchestrator、运行时可用性、evidence rendering 和自然回复清理，使用纯内存脚本 provider，不触网、不读取 live key。必需维度包括计划/隐私/时效/来源/冲突、精确调用与停止成本、边界渲染、自然中文、链接策略和 false-refusal；每个维度都必须由多个独立案例覆盖并得到 `1.0`，总分也必须为 `1.0`。`--min-score` 只供本地探索降低普通断言阈值，格式、覆盖深度和执行错误始终失败；提交门禁使用默认满分标准。

提交前检查：

```bash
git diff --check
git status --short
```

`tests/test_runtime_independence.py` 会在临时 `BASE_DIR`、无仓库 `.env`、清空历史前缀变量的子进程中导入 runtime，并验证文本与 OCR 路由只使用本服务的 HTTP 配置。

## 安全清单

- 不提交 `.env`、QQ cookie/token、API key、QR code、群聊日志或私有群资料。
- 不记录 prompt、聊天文本、模型回复、搜索 query/result、OCR text、图片 URL 或 provider response。
- 搜索只发送经过清洗的当前用户查询，不发送完整 event 或群上下文。
- 外部 OCR 必须显式开启，OCR 文本默认不持久化。
- 对外网暴露 bridge 时配置 inbound token，并为 `/admin` 与 `/metrics` 设置网络访问控制。

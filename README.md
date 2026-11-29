# qq-hermes：QQ / Telegram 群聊机器人服务

`qq-hermes` 是一个基于 FastAPI、NapCat / OneBot v11 和 OpenAI-compatible HTTP API 的独立 QQ 群聊机器人服务。回答生成、原生工具循环、联网搜索与网页读取、图片识别与绘图、群聊历史归档检索、语音合成、本地管理面板和内容安全指标均由本仓库直接实现。

## 架构概览

Telegram 为可选入口，默认关闭。设置 `TELEGRAM_ENABLED=true` 和 `TELEGRAM_BOT_TOKEN` 后，服务会移除该 bot 已有的 webhook（保留待处理更新），开始长轮询。一个 token 只供一个轮询实例使用。`TELEGRAM_ALLOWED_GROUPS` 接受逗号分隔的负数 chat ID；留空表示允许所有 Telegram 群。默认同时支持 Telegram 私聊（`TELEGRAM_PRIVATE_ENABLED=true`，会话与群聊严格隔离；QQ 私聊仍保持关闭），频道不参与。Telegram 管理员单独配置在 `TELEGRAM_ADMIN_IDS`，不会继承 QQ 管理员权限。需要代理时设置 `TELEGRAM_PROXY`。使用入站或 OneBot 访问令牌查询 `/telegram/status`；不要用 Telegram bot token 访问此接口。

```text
NapCat / OneBot v11 (HTTP Webhook & Reverse WS)
        |    Telegram Bot API (getUpdates via telegram_adapter.py)
        |      /
        |
        v
bridge.py -> qq_hermes_bridge/runtime.py
        |
        +-- 上下文与归档记忆 ---> context_runtime.py / context_store.py / chat_archive.py / history_query.py / admin_memory.py
        +-- 氛围观察与参与准入 -> atmosphere_observer.py / speech_exit_state.py
        +-- 识图与多级缓存 -----> ocr_runtime.py / vision.py / image_preprocess.py / ocr_scheduler.py / image_memory.py
        +-- 联网搜索与抓页 -----> search/runtime.py / search/stack.py / page_fetch.py / answer_tools.py
        +-- 提示词编译 ---------> prompt_service.py / transcript_prompt.py / conversation_state.py / persona_service.py
        +-- 原生工具循环 -------> direct_agent_runtime.py / answer_agent.py / conversation_controller.py / glm_group_reply.py
        +-- 文本路由与重试 -----> model_execution.py / model_routing.py / model_client.py / model_congestion.py / model_output.py
        +-- 媒体与群动作工具 ---> media_commands_runtime.py / image_generation.py / voice_output.py / song_cover.py / meme_stickers.py / fun_commands.py
        +-- 管理页与可观测性 ---> admin_routes.py / admin_view.py / reply_trace.py / runtime_stats.py / metrics.py
```

详细模块职责与数据流见 [docs/codegraph.md](docs/codegraph.md)。

核心边界：

- **纯 HTTP 模型路由**：文本、识图、氛围观察与生图均通过 OpenAI-compatible HTTP 调用，配置统一由 `config_utils.py`、`model_routing.py` 与 `search_config.py` 解析。
- **自主工具决策**：启用 `DIRECT_ANSWER_AGENT_ENABLED=true` 时，回答模型在有界轮次与预算内自主决定调用 `web_search`、`read_url`、`open_images`、`search_history`、`query_history`、`search_images`、`save_memory_note`、`draw`、`speak` 等工具。
- **群级隔离与撤回一致**：上下文、队列、发送锁、归档、备忘录、屏蔽列表按群严格隔离；收到撤回事件立即更新上下文快照并撤销未发送引用。
- **内容安全可观测性**：`/metrics`、`/admin/state` 和 `runtime_stats.jsonl` 只输出低基数状态、计数与耗时，不记录聊天原文、提示词、查询词、URL、OCR 文本或密钥。需要排障时可按需开启本机 `REPLY_TRACE_ENABLED=true`（自动脱敏密钥）。

## 目录结构

```text
qq-hermes/
├── bridge.py                              # 部署兼容入口，保留 bridge:app 与全局可插桩命名空间
├── qq_hermes_bridge/
│   ├── runtime.py                         # FastAPI 生命周期、OneBot 入口、队列调度与兼容包装层
│   ├── telegram_adapter.py                # Telegram Bot API 长轮询、群与隔离私聊适配及语音/贴纸收发
│   ├── context_runtime.py                 # 上下文缓存异步落盘、后台摘要压缩、氛围观察与记忆工具装配
│   ├── ocr_runtime.py                     # 图片模型路由、源/规范化多级缓存、Pillow 预处理与任务调度
│   ├── model_execution.py                 # 文本 HTTP 路由、主备切换、拥塞门禁与自然度单次修复
│   ├── direct_agent_runtime.py            # 直接回复管线、原生工具循环接入与去重限速发送
│   ├── admin_routes.py                    # /admin*、/health、/metrics 路由与内容安全状态汇总
│   ├── media_commands_runtime.py          # 绘图、TTS/唱歌语音、表情包、群日报/词云/贴纸及群管理动作执行
│   ├── voice_service.py / song_cover.py   # 本机回环 GPT-SoVITS 日常语音与实时联网搜源 RVC 翻唱服务
│   ├── meme_stickers.py                   # 群级表情包自主学习、共识准入、频次淘汰与撤回回退
│   ├── answer_agent.py                    # 原生多轮工具调用与发言控制循环
│   ├── prompt_service.py / transcript_prompt.py  # 提示词与时间线转写编译器
│   ├── chat_archive.py / history_query.py # 每日 JSONL 归档与 SQLite 历史检索
│   ├── admin_memory.py                    # 群显式备忘录（manual_memory.json）
│   ├── search/                            # Tavily / AnySearch / SearXNG / DeepSeek 搜索栈
│   ├── page_fetch.py                      # SSRF 防护与公共网页正文提取
│   └── metrics.py / runtime_stats.py      # 零外部依赖的 Prometheus 指标与运行统计
├── groups/                                # 私有群配置（persona.md / knowledge.md / manual_memory.json）
├── scripts/                               # 运维辅助脚本（日志轮转、SearXNG 容器、归档迁移等）
├── docs/codegraph.md                      # 架构模块与数据流图
├── tests/                                 # pytest 测试集
├── .env.example                           # 精简分组配置模板
└── start-bridge.sh
```

## 安装与启动

要求 Python 3.11+：

```bash
python3 -m venv venv
./venv/bin/pip install fastapi uvicorn httpx pydantic Pillow pypdf numpy soundfile pytest
cp .env.example .env
```

编辑 `.env` 填入 `BOT_QQ`、群号、OneBot 地址/令牌及模型 API 密钥环境变量后启动：

```bash
./start-bridge.sh
curl --fail --silent http://127.0.0.1:18765/health
```

### user systemd 部署

```bash
mkdir -p ~/.config/systemd/user
cp deploy/systemd/user/qq-bot.service ~/.config/systemd/user/qq-bot.service
systemctl --user daemon-reload
systemctl --user enable --now qq-bot.service
```

注意：`EVENT_LOOP_WATCHDOG_SECONDS` 默认设为 `0`（关闭强制退出看门狗），上下文持久化在异步路径中已卸载到后台线程，应用关闭时会自动有界等待并取消未完成的队列/识图任务。

## 关键功能配置

所有可配置项及默认值均按模块分组整理在 [`.env.example`](.env.example) 中：

1. **身份与群组**：`BOT_QQ`、`TARGET_GROUP_ID`、`GROUP_IDS`、`NAME_TRIGGERS`、`BOT_ADMIN_IDS`。所有已注册群共享一致的功能开关；QQ 私聊事件保持忽略，Telegram 私聊可按 `TELEGRAM_PRIVATE_ENABLED` 独立控制并与群聊严格隔离。
2. **模型路由**：
   - 主文本与备用模型：`PRIMARY_MODEL*`、`MODEL_FALLBACK_ENABLED`、`VICE_MODEL*`、`SECOND_FALLBACK_MODEL*`、后台摘要模型 `AUXILIARY_MODEL*`。
   - 主备识图模型：`PRIMARY_IMAGE_MODEL*`、`OCR_FALLBACK_ENABLED`、`VICE_IMAGE_MODEL*`（显式开启 `OCR_ENABLED=true` 与 `OCR_EXTERNAL_PROVIDER_ALLOWED=true` 后生效）。
   - 生图模型：`DRAW_ENABLED`、`DRAW_MODEL*`、`DRAW_PROMPT_MODEL*`。
   - 氛围观察模型：`ATMOSPHERE_OBSERVER_ENABLED`、`ATMOSPHERE_SEND_ENABLED`、`ATMOSPHERE_MODEL`、`ATMOSPHERE_THRESHOLD`。
3. **联网搜索与网页抓取**：`WEB_SEARCH_ENABLED`、Tavily 主路由、AnySearch 辅助路由、本机回环 SearXNG 兜底，以及带公网 IP / SSRF 校验的 `WEB_SEARCH_PAGE_FETCH_ENABLED`。
4. **长期记忆与上下文**：
   - 最近上下文窗口（`CONTEXT_MAX_MESSAGES=80`）与异步摘要压缩（`CONTEXT_SUMMARY_MAX_CHARS=240`）。
   - 本地每日 JSONL 聊天归档（`CHAT_ARCHIVE_ENABLED=true`）与 SQLite 原话检索（`search_history` / `query_history`）。
   - 图片观察记忆（`IMAGE_MEMORY_ENABLED=true`）与群显式备忘录（`manual_memory.json`）。
5. **语音与定时提醒**：`VOICE_OUTPUT_ENABLED`（对接本机 TTS 服务，支持中日文）与操作员配置的 `SCHEDULED_SPEECH_ENABLED`。
6. **管理页与监控**：本机访问 `GET /admin` 查看运行概览、API 可用性、模型用量、在线率、群备忘录、人设管理及 `REPLY_TRACE` 链路诊断；`GET /metrics` 导出 Prometheus 文本指标。

## 验证

```bash
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
./venv/bin/python -m pytest -q
git diff --check
```

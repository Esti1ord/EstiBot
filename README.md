<div align="center">

# qq-hermes

**面向小群场景的独立 QQ / Telegram 智能群聊机器人服务**

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![OneBot v11](https://img.shields.io/badge/OneBot-v11%20%2F%20NapCat-12B7F5)](https://github.com/botuniverse/onebot-11)
[![Telegram](https://img.shields.io/badge/Telegram-Bot%20API-26A5E4?logo=telegram&logoColor=white)](https://core.telegram.org/bots/api)
[![SQLite](https://img.shields.io/badge/Memory-SQLite%20%2B%20FTS5-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)

基于 **FastAPI**、**NapCat / OneBot v11** 与 **OpenAI-compatible HTTP API** 构建。<br/>
集原生多轮工具循环、三层长期记忆图谱、双层自动蒸馏、联网深读、多模态识图绘图、本地 GPU 语音翻唱与 **Esti Observatory** 后台控制台于一体。

[核心特性](#-核心特性) · [系统架构](#-系统架构) · [快速开始](#-快速开始) · [配置说明](#-配置说明) · [后台控制台](#-esti-observatory-后台) · [目录结构](#-目录结构) · [开发与测试](#-开发与测试)

</div>

---

## ✨ 核心特性

- **🤖 自主多轮工具循环（Native Tool Calling）**
  - 回答模型在有界轮次与预算内自主决策调用 `recall_memory`、`search_history`、`query_history`、`web_search`、`read_url`、`open_images`、`search_images`、`save_memory_note`、`draw`、`speak`、`sing_song` 等工具，无隐藏关键词拦截。
  - 支持主/备多模型路由、拥塞门禁、自动重试与回复穿插自动引用（防群聊串台）。

- **🧠 三层长期记忆图谱 & 双层自动蒸馏**
  - 每群独立 `memory_graph.sqlite3`：维护 **人物实体（外号 / 多 QQ 大小号归并）**、**常驻黑话与群梗**、**带时效演化的长期事实声明（`superseded_by`）** 以及 **FTS5 + 向量余弦混合检索情景记忆**。
  - **实时增量蒸馏**：活跃群每累计 ~50 条群友消息自动增量提炼新梗、外号、大小号与情景卡片（带游标防重复、同日语义去重），高置信度自动生效。
  - **每日凌晨 04:00 深度复盘**：自动调用强模型跨天复盘全群图谱，合并重复实体与大小号、精炼释义、淘汰一次性玩笑，同时严格尊重管理员 `locked` 锁定项。
  - 配合每日 JSONL 原话归档（`chat_archive.py`）与 SQLite 原话索引，兼顾「秒级记忆注入」与「精准翻旧账」。

- **🎛️ Esti Observatory 本地可视化控制台（`/admin`）**
  - 零外部前端依赖的单页控制台，支持亮/暗双主题、`Ctrl+K` 全局命令面板、24h 可用率仪表、实时 Canvas 心跳示波器与 48 分片热力图。
  - **即时生效的群级操控**：按群下拉切换主力模型、开关语音/绘图/联网/识图/趣味指令、滑动调节氛围主动插话阈值、一键清上下文与刷新群名。
  - **记忆与人设工坊**：直接查看/锁定/删除/手动录入图谱实体、一键合并大小号、手动触发增量蒸馏与深度复盘、编辑群聊备忘与人设、管理定时提醒。
  - **语音与唱歌试听台**：直连本地 GPU 声线服务，在浏览器内带频谱动画即时试听 TTS 与实时翻唱（不发群）。

- **🎨 多模态、语音与群聊互动**
  - **视觉识图**：OpenAI-compatible 识图主备路由、Pillow 有界预处理、多级去重缓存、图片观察记忆及 `open_images` 深度看图。
  - **联网与深读**：Tavily / AnySearch / 本机 SearXNG 多级搜索栈 + 带 SSRF / 公网 IP 校验的网页正文抓取。
  - **本地声线与翻唱**：对接本机 GPT-SoVITS（中日文日常语音）与实时联网搜源 RVC 翻唱（`sing_song`）。
  - **群趣味能力**：AI 绘图、群级表情包自主学习与共识淘汰、群日报、词云、PJSK 贴纸与定时发言提醒。

- **🌐 双平台入口 & 内容安全边界**
  - 原生支持 **QQ 群（NapCat / OneBot v11 HTTP Webhook & Reverse WebSocket）** 与可选 **Telegram 群 / 隔离私聊**。
  - 上下文、队列、记忆图谱、归档与备忘按群严格隔离；消息撤回即时同步清理在途快照。
  - `/metrics`、`/admin/state` 与运行统计仅输出低基数状态与耗时，不记录聊天原文、提示词、查询词、OCR 文本或任何密钥。

---

## 🏗️ 系统架构

```mermaid
flowchart TB
    QQ["NapCat / OneBot v11\n(HTTP Webhook & Reverse WS)"] --> RT["bridge.py → runtime.py\n(FastAPI 入口 & 每群串行队列)"]
    TG["Telegram Bot API\n(telegram_adapter.py)"] --> RT

    RT --> CTX["上下文 & 氛围观察\ncontext_runtime / atmosphere_observer"]
    RT --> MEM["长期记忆系统\nmemory_graph (SQLite+FTS5)\nmemory_distiller (增量+04:00复盘)\nchat_archive / history_query / admin_memory"]
    RT --> AGENT["原生工具回答循环\ndirect_agent_runtime / answer_agent\nmodel_execution / model_routing"]
    RT --> ADMIN["Esti Observatory & 监控\nadmin_routes / admin_dashboard.html\nreply_trace / runtime_stats / metrics"]

    AGENT --> WEB["联网与网页深读\nsearch/* / page_fetch"]
    AGENT --> OCR["视觉识图与缓存\nocr_runtime / vision / image_memory"]
    AGENT --> MEDIA["媒体与群动作\nimage_generation / voice_service\nsong_cover / meme_stickers / fun_commands"]
```

更细粒度的模块职责与调用关系见 [docs/codegraph.md](docs/codegraph.md)。

---

## 🚀 快速开始

### 环境要求

- Python **3.11+**
- [NapCat](https://github.com/NapNeko/NapCatQQ)（OneBot v11）或 Telegram Bot Token
- 至少一个 OpenAI-compatible 文本模型 API

### 1. 安装依赖

```bash
git clone https://github.com/Esti1ord/qq-hermes.git
cd qq-hermes

python3 -m venv venv
./venv/bin/pip install -e .
# 如需运行测试与唱歌相关测试：
./venv/bin/pip install pytest
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，至少填入以下核心配置：

- `BOT_QQ`：机器人 QQ 号
- `TARGET_GROUP_ID` / `GROUP_IDS`：允许服务的 QQ 群号（逗号分隔）
- `ONEBOT_HTTP_URL` / `ONEBOT_ACCESS_TOKEN` / `BRIDGE_INBOUND_TOKEN`：NapCat OneBot 通信配置
- `PRIMARY_MODEL*` 及对应 API Key 环境变量

### 3. 启动与健康检查

```bash
./start-bridge.sh
./check-status.sh
```

服务默认监听 `http://127.0.0.1:18765`，启动后可通过以下接口确认状态：

```bash
curl --fail --silent http://127.0.0.1:18765/health
```

### 4. 使用 systemd（用户态常驻部署）

```bash
mkdir -p ~/.config/systemd/user
cp deploy/systemd/user/qq-bot.service ~/.config/systemd/user/qq-bot.service
systemctl --user daemon-reload
systemctl --user enable --now qq-bot.service
systemctl --user status qq-bot.service
```

---

## ⚙️ 配置说明

完整配置项与默认值按模块整理在 [`.env.example`](.env.example) 中，常用分组如下：

| 配置分组 | 关键环境变量 | 说明 |
| --- | --- | --- |
| **身份与群组** | `BOT_QQ`, `TARGET_GROUP_ID`, `GROUP_IDS`, `NAME_TRIGGERS`, `BOT_ADMIN_IDS` | QQ 群白名单与触发称呼；QQ 私聊默认关闭 |
| **Telegram（可选）** | `TELEGRAM_ENABLED`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_GROUPS`, `TELEGRAM_PRIVATE_ENABLED`, `TELEGRAM_ADMIN_IDS`, `TELEGRAM_PROXY` | 启用后自动移除旧 webhook 并开启长轮询，群聊与私聊严格隔离 |
| **文本模型路由** | `PRIMARY_MODEL*`, `MODEL_FALLBACK_ENABLED`, `VICE_MODEL*`, `SECOND_FALLBACK_MODEL*`, `AUXILIARY_MODEL*` | 主/备/二备文本模型与后台摘要模型，均为 OpenAI-compatible HTTP |
| **视觉与绘图** | `OCR_ENABLED`, `OCR_EXTERNAL_PROVIDER_ALLOWED`, `PRIMARY_IMAGE_MODEL*`, `VICE_IMAGE_MODEL*`, `DRAW_ENABLED`, `DRAW_MODEL*` | 多级缓存识图主备路由与 AI 生图 |
| **联网搜索** | `WEB_SEARCH_ENABLED`, `WEB_SEARCH_PAGE_FETCH_ENABLED`, Tavily / AnySearch / SearXNG | 多级检索与带 SSRF 校验的公网网页正文读取 |
| **长期记忆与归档** | `CHAT_ARCHIVE_ENABLED`, `IMAGE_MEMORY_ENABLED`, `CONTEXT_MAX_MESSAGES`, `MEMORY_DISTILL_BATCH_MESSAGES` | JSONL 每日归档、SQLite 图谱增量蒸馏与每日 04:00 深度复盘 |
| **氛围插话** | `ATMOSPHERE_OBSERVER_ENABLED`, `ATMOSPHERE_SEND_ENABLED`, `ATMOSPHERE_MODEL`, `ATMOSPHERE_THRESHOLD` | 群聊气氛观察与可调主动插话阈值 |
| **语音与提醒** | `VOICE_OUTPUT_ENABLED`, `SCHEDULED_SPEECH_ENABLED` | 本机 GPT-SoVITS 语音 / RVC 翻唱与定时发言提醒 |
| **可观测与排障** | `PROMETHEUS_ENABLED`, `REPLY_TRACE_ENABLED` | Prometheus 指标导出与本机脱敏回复链路追踪 |

---

## 🖥️ Esti Observatory 后台

服务启动后，在**本机**打开 [`http://127.0.0.1:18765/admin`](http://127.0.0.1:18765/admin) 即可进入 **Esti Observatory**（所有 `/admin/*` 接口强制仅允许 `127.0.0.1` / `::1` 访问）：

| 视图 / 接口 | 用途 |
| --- | --- |
| `GET /admin` | 多视图控制台：总览仪表、API 可用性、模型用量、回复追踪、记忆与人设工坊、群聊实时操控 |
| `GET /admin/state` | 内容安全的实时运行状态、群名缓存、队列与功能开关快照 |
| `GET/POST /admin/controls/graph*` | 查看长期记忆图谱、手动录入/锁定/删除实体、合并大小号、立即触发增量蒸馏或深度复盘 |
| `POST /admin/controls/group-*` | 按群切换模型、调整功能开关与主动插话阈值、清上下文、刷新群名 |
| `GET /health` | 轻量健康检查（携带入站令牌返回扩展状态） |
| `GET /metrics` | 零外部依赖的 Prometheus 文本指标 |
| `GET /telegram/status` | Telegram 适配器运行状态（需入站或 OneBot 访问令牌） |

---

## 📂 目录结构

```text
qq-hermes/
├── bridge.py                              # 部署兼容入口（保留 bridge:app 命名空间）
├── start-bridge.sh                        # 启动脚本
├── check-status.sh                        # 一键全链路健康检查（Bridge / TG / NapCat / WS）
├── .env.example                           # 分组配置模板
├── qq_hermes_bridge/
│   ├── runtime.py                         # FastAPI 生命周期、OneBot 入口、队列与定时调度
│   ├── memory_graph.py                    # 每群独立 SQLite 三层长期记忆图谱 + FTS5/向量检索
│   ├── memory_distiller.py                # 实时增量蒸馏（~50条）与 04:00 强模型深度复盘
│   ├── context_runtime.py                 # 上下文缓存、后台摘要、氛围观察与记忆注入
│   ├── chat_archive.py / history_query.py # 每日 JSONL 聊天归档与 SQLite 原话检索
│   ├── admin_memory.py                    # 群显式备忘录（manual_memory.json）
│   ├── direct_agent_runtime.py            # 直接回复管线、工具循环接入与防串台自动引用
│   ├── answer_agent.py / answer_tools.py  # 原生多轮工具定义与发言控制循环
│   ├── model_execution.py / model_routing.py # 文本 HTTP 路由、主备降级与拥塞门禁
│   ├── ocr_runtime.py / vision.py         # 识图主备路由、Pillow 预处理与多级缓存
│   ├── search/ & page_fetch.py            # Tavily / AnySearch / SearXNG 搜索栈与 SSRF 抓页
│   ├── media_commands_runtime.py          # 绘图、语音/唱歌、表情包、群日报/词云与群动作
│   ├── voice_service.py / song_cover.py   # 本机 GPT-SoVITS 语音与实时 RVC 翻唱服务
│   ├── telegram_adapter.py                # Telegram Bot API 长轮询与隔离会话适配
│   ├── admin_routes.py / admin_dashboard.html # Esti Observatory 后端 API 与单页控制台
│   └── metrics.py / runtime_stats.py / reply_trace.py # 内容安全可观测性
├── groups/                                # 私有群配置（人设 / 备忘 / memory_graph.sqlite3）
├── deploy/                                # systemd user unit 等部署模板
├── scripts/                               # 运维辅助脚本（日志轮转、SearXNG、归档迁移等）
├── docs/                                  # 架构图与专题文档
└── tests/                                 # pytest 自动化测试集
```

---

## 🧪 开发与测试

```bash
# 语法编译检查
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py

# 运行全部单元测试
./venv/bin/python -m pytest -q

# 检查空白与格式问题
git diff --check
```

### 专题文档

- 架构模块与数据流：[docs/codegraph.md](docs/codegraph.md)
- 管理后台说明：[docs/admin-dashboard.md](docs/admin-dashboard.md)
- 回复规则与人设配置：[docs/esti-reply-rules.md](docs/esti-reply-rules.md) · [docs/esti-persona-settings.md](docs/esti-persona-settings.md)
- 历史查询工具：[docs/history-query-tools.md](docs/history-query-tools.md)
- 绘图与趣味指令：[docs/draw-command.md](docs/draw-command.md) · [docs/group-fun-commands.md](docs/group-fun-commands.md)

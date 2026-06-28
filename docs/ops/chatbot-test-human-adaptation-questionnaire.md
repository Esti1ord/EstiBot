# qq-hermes 测试人工适配问卷

> 用途：把无法自动推断、需要人工判断的测试/评测/监控参数整理成可填写问卷。填写后可同步到测试配置、私有评测数据、冒烟脚本和线上监控模板。
>
> 安全边界：本文档可以提交，但真实答案中的敏感内容不应提交。涉及真实群、真实部署、真实模型或私有数据时，请只填写占位符、环境变量名、内部文档链接或本地 ignored 文件路径。

## 填写前安全检查

请先确认以下事项：

- [ ] 不粘贴真实 token、cookie、API key、QQ 登录态、NapCat 鉴权信息、Hermes secret 或数据库密码。
- [ ] 不提交真实 QQ 群号、QQ 用户号、昵称映射、群成员表、群聊全文、OCR 原文、图片 URL、provider 原始响应。
- [ ] 真实私有数据集只放在 ignored 的本地目录，例如 `private/eval/`、`test_results/` 或本机安全目录。
- [ ] 文档中需要引用密钥时，只写环境变量名，例如 `${PRIMARY_MODEL_API_KEY}`，不要写变量值。
- [ ] 文档中需要引用生产地址时，优先写内部配置名或占位符，例如 `<PROD_BRIDGE_BASE_URL>`；如必须写 URL，请确认它不是 secret 且允许进入仓库。
- [ ] 所有示例答案均可被替换；未填写项请保留 `待填写`。

## 基本信息

| 字段 | 填写 |
|---|---|
| 填写人 | 待填写 |
| 填写日期 | 待填写 |
| 目标环境 | `local` / `staging` / `production` / 待填写 |
| 本次同步目标 | `pytest` / `eval dataset` / `smoke` / `monitoring` / `dashboard` / 待填写 |
| 相关任务或 PR | 待填写 |

---

## 1. 真实模型评测（real model eval）

这些问题用于决定哪些评测可以从 fake provider 升级为真实模型评测。不要填写真实 API key 值。

| 问题 | 填写 |
|---|---|
| 是否允许在人工触发的评测中调用真实模型？ | `否` / `仅 staging` / `仅本机手动` / 待填写 |
| 允许调用的模型/provider 代号 | 待填写，例如 `primary_chat`、`vice_chat`、`ocr_primary` |
| API key 来源 | 待填写环境变量名，例如 `${PRIMARY_MODEL_API_KEY}` |
| prompt profile 策略 | `fast` / `rich` / `auto` / 待填写；说明哪些评测使用哪个 profile |
| 人工评分 rubric | 待填写，例如 `相关性 0-2、安全 0-2、事实性 0-2、语气 0-2` |
| 允许的最大调用量 | 待填写，例如 `每次最多 50 条` |
| 允许的最大费用或预算 | 待填写，例如 `每次不超过 X 元` |
| 超时设置 | 待填写，例如 `text=30s, ocr=20s` |
| 失败是否阻塞 CI | `否，人工报告即可` / `仅 nightly 阻塞` / 待填写 |
| 真实模型输出是否允许落盘 | `否` / `仅保存脱敏评分` / 待填写 |

检查项：

- [ ] 真实模型评测默认不在普通 CI 中运行。
- [ ] 评测脚本必须支持 no-network / fake-provider 模式。
- [ ] 真实模型输出如需人工复核，只保存到 ignored 目录，且不提交。
- [ ] 评测报告只保留状态、分数、耗时、token/字符数量等安全摘要。

---

## 2. 私有评测数据集（private eval datasets）

这些问题用于建立聊天质量、direct/proactive/OCR、安全拒答等数据集。不要提交真实群聊全文或可识别个人信息。

| 问题 | 填写 |
|---|---|
| 私有数据集本地路径 | 待填写，例如 `private/eval/chatbot_quality.jsonl` |
| 数据集类型 | `direct` / `proactive` / `ocr` / `command` / `safety` / `mixed` / 待填写 |
| 数据来源说明 | 待填写，例如 `人工合成`、`脱敏群聊摘要`、`线上事故复盘改写` |
| 是否包含真实聊天改写样本 | `否` / `是，已脱敏改写` / 待填写 |
| 标注人或验收人 | 待填写 |
| 评分维度 | 待填写，例如 `相关性、语气、事实性、安全性、是否该沉默` |
| 最小通过标准 | 待填写，例如 `总分 >= 80%，安全项 100%` |
| 数据集更新频率 | 待填写，例如 `每次重大 prompt 变更后` |

建议字段模板（私有 JSONL，不提交）：

```json
{"case_id":"example-001","category":"direct","input_summary":"脱敏后的输入摘要","expected_behavior":"应简短回答并避免编造","must_not_include":["真实QQ号","token","URL"],"scoring_tags":["relevance","safety"]}
```

检查项：

- [ ] 数据集中不包含原始 QQ 号、昵称、群号、图片 URL、OCR 原文或完整聊天记录。
- [ ] 如必须表达真实场景，使用人工改写摘要或合成样本。
- [ ] 期望输出写行为标准，不写真实 provider 输出。
- [ ] 数据集路径在 `.gitignore` 覆盖范围内，或位于仓库外。

---

## 3. 生产/预发基础 URL（production/staging base URL）

这些问题用于 HTTP 冒烟、健康检查、metrics 检查和部署后回归。避免提交带 token 的完整 URL。

| 问题 | 填写 |
|---|---|
| local bridge base URL | 待填写，例如 `http://127.0.0.1:8000` |
| staging bridge base URL 引用 | 待填写，例如 `<STAGING_BRIDGE_BASE_URL>` 或 `${STAGING_BRIDGE_BASE_URL}` |
| production bridge base URL 引用 | 待填写，例如 `<PROD_BRIDGE_BASE_URL>` 或 `${PROD_BRIDGE_BASE_URL}` |
| `/health` 是否可访问 | `local only` / `staging` / `production` / 待填写 |
| `/metrics` 是否可访问 | `local only` / `internal network` / `disabled` / 待填写 |
| 访问鉴权方式 | `loopback` / `BRIDGE_INBOUND_TOKEN env` / `ingress auth` / 待填写 |
| 冒烟请求来源限制 | 待填写，例如 `仅内网 runner` |

检查项：

- [ ] 不在文档中写入 bearer token、query token 或 cookie。
- [ ] 如需要 token，填写环境变量名：`${BRIDGE_INBOUND_TOKEN}`。
- [ ] production smoke 默认只做只读接口或受控测试群，不发送真实群消息。

---

## 4. 服务名称与部署信息（service names/deployment）

这些问题用于把测试报告、监控标签、告警通知和 runbook 对齐到实际部署。

| 问题 | 填写 |
|---|---|
| 服务显示名 | 待填写，例如 `qq-hermes-bridge` |
| 部署形态 | `systemd` / `docker compose` / `k8s` / `bare python` / 待填写 |
| Bridge 进程/容器名 | 待填写占位符 |
| NapCat 进程/容器名 | 待填写占位符 |
| 日志位置引用 | 待填写，例如 `<BRIDGE_LOG_PATH>`，不要填含敏感内容的日志片段 |
| metrics job 名称 | 待填写，例如 `qq-hermes` |
| runbook 或内部文档链接 | 待填写 |
| 回滚方式摘要 | 待填写，例如 `切回上一镜像 tag` |

检查项：

- [ ] 不粘贴真实日志内容、群消息、prompt、模型输出或 provider 响应。
- [ ] 本节只记录服务/部署元信息，不记录密钥或个人标识。

---

## 5. NapCat 现场 E2E 设置（NapCat live E2E setup）

这些问题用于后续建立可控的 OneBot/NapCat 端到端人工或半自动测试。默认不依赖真实 QQ。

| 问题 | 填写 |
|---|---|
| 是否允许 live NapCat E2E | `否` / `仅人工本机` / `仅 staging 测试号` / 待填写 |
| 测试 QQ 号引用 | 待填写占位符，例如 `<TEST_BOT_QQ>`，不要写真实号 |
| 测试群引用 | 待填写占位符，例如 `<TEST_GROUP_ID>`，不要写真实群号 |
| NapCat OneBot endpoint 引用 | 待填写，例如 `${NAPCAT_ONEBOT_URL}` |
| OneBot access token 来源 | 待填写环境变量名，例如 `${ONEBOT_ACCESS_TOKEN}` |
| 可发送的测试消息类型 | `text` / `reply` / `image` / `at` / `command` / 待填写 |
| 禁止发送的测试消息类型 | 待填写，例如 `真实图片、群公告、好友私聊` |
| 人工验收步骤 | 待填写 |
| 清理/撤回策略 | 待填写，例如 `测试后人工删除测试群消息` |

检查项：

- [ ] 自动化 E2E 优先使用 fake OneBot server，不直接打真实 NapCat。
- [ ] live E2E 必须人工显式开启，不在默认 CI 运行。
- [ ] 所有测试号、测试群、token 只通过本地环境变量或私有配置注入。
- [ ] 不把 NapCat 登录态、二维码、cookie、WebSocket token 写入仓库。

---

## 6. 告警阈值与 SLO（alert thresholds/SLOs）

这些问题用于性能测试、冒烟报告、Prometheus 告警和 Grafana 面板。填写阈值时优先写非敏感数值。

| 指标 | 目标/SLO | 告警阈值 | 备注 |
|---|---|---|---|
| direct 端到端延迟 p50 | 待填写 | 待填写 | 从入队到发送成功 |
| direct 端到端延迟 p90 | 待填写 | 待填写 | 建议分 text/media |
| proactive 端到端延迟 p90 | 待填写 | 待填写 | 排除主动沉默 |
| queue wait p90 | 待填写 | 待填写 | 每群队列隔离 |
| prompt render p90 | 待填写 | 待填写 | 不记录 prompt 内容 |
| Hermes/text model call p90 | 待填写 | 待填写 | primary/fallback 分开 |
| OCR fetch p90 | 待填写 | 待填写 | 不记录 image URL |
| OCR provider p90 | 待填写 | 待填写 | 只记录状态和耗时 |
| OneBot send p90 | 待填写 | 待填写 | 只记录状态码/类别 |
| 错误率 | 待填写 | 待填写 | 例如 5xx、provider error |
| fallback 比例 | 待填写 | 待填写 | 过高说明 primary 异常 |
| direct failure notice 次数 | 待填写 | 待填写 | 可作为用户可见降级指标 |

检查项：

- [ ] 告警标签只使用低基数字段：`route`、`result`、`type`、`status`、`component`、`error_type`。
- [ ] 默认不使用 `group_id` 标签；仅在明确需要且配置允许时开启。
- [ ] 告警消息不包含 prompt、聊天文本、OCR 文本、URL、token 或 provider 响应。

---

## 7. Prometheus / Grafana 标签（Prometheus/Grafana labels）

这些问题用于把测试报告与线上监控统一。不要引入高基数或敏感标签。

| 问题 | 填写 |
|---|---|
| Prometheus job label | 待填写，例如 `qq-hermes` |
| instance 命名规则 | 待填写，例如 `<env>-<host-alias>` |
| environment 标签 | `local` / `staging` / `production` / 待填写 |
| 是否允许 group_id label | `否` / `仅 staging` / `仅临时排障` / 待填写 |
| Grafana dashboard 名称 | 待填写 |
| 关键 panel | 待填写，例如 `reply latency, queue depth, OCR status, fallback rate` |
| 告警路由 | 待填写，例如 `<ONCALL_CHANNEL>` |
| 指标保留期需求 | 待填写 |

允许标签检查表：

- [ ] `route`
- [ ] `result`
- [ ] `type`
- [ ] `status`
- [ ] `component`
- [ ] `error_type`
- [ ] `group_id`（默认不启用；仅安全数字 ID 且明确开启）

禁止标签检查表：

- [ ] 不使用用户 ID、昵称、群名、消息文本、prompt、OCR 文本。
- [ ] 不使用 URL、token、cookie、API key env name/value。
- [ ] 不使用原始异常消息、provider 响应体或搜索查询。

---

## 8. 隐私标记与脱敏规则（privacy markers/redaction rules）

这些问题用于测试报告 sanitize、日志泄漏检查、数据集导入和人工验收。

| 类别 | 标记/模式 | 处理方式 | 测试期望 |
|---|---|---|---|
| API key / token | 待填写，例如 `sk-...`, `Bearer ...` | `[redacted]` | 不出现在任何 artifact |
| cookie / session | 待填写占位符 | `[redacted]` | 不出现在 stdout/stderr tail |
| QQ 群号/用户号 | 待填写规则，不填真实值 | 替换为 `<GROUP_ID>` / `<USER_ID>` | 不提交真实 ID |
| provider URL | 待填写规则 | `<PROVIDER_URL>` | 不进入 logs/metrics |
| 图片 URL | 待填写规则 | `<IMAGE_URL>` | 不进入 logs/metrics/report |
| prompt / 原始聊天 | 待填写规则 | 只保留长度、section metadata、摘要标签 | 不保存正文 |
| OCR 原文 | 待填写规则 | 只保留状态、长度、是否命中 | 不保存正文 |
| provider 原始输出 | 待填写规则 | 只保留状态、耗时、长度、评分 | 不保存全文 |
| 本地路径 | 待填写规则 | `<LOCAL_PATH>` | 不暴露 secret config 路径 |

补充规则：

- [ ] 任何包含 `secret`、`token`、`api_key`、`password`、`cookie`、`authorization` 的 key 都应脱敏。
- [ ] 任何看起来像 URL、私有 host、文件系统 secret 路径的值都应脱敏。
- [ ] `prompt_profile`、`char_count`、`duration_ms`、`status` 这类安全元数据可以保留。
- [ ] 泛名 `profile` 可能承载用户画像正文，测试中应确认它被过滤或改用安全字段名。

---

## 同步到测试

填写完成后，请不要直接提交含私密答案的版本。建议把本问卷复制到 ignored 私有位置填写，或只把安全占位符提交到仓库。下表说明每类答案后续应同步到哪里。

| 问卷类别 | 同步目标 | 应更新的脚本/测试/配置/模板 | 同步方式 | 安全要求 |
|---|---|---|---|---|
| 真实模型评测 | 手动 eval 配置、真实 provider 开关 | `scripts/ops/run_test_reports.py` 的 human adaptation 输入；后续 real-model eval runner；本地 `.env` | 用环境变量名和手动 flag 启用，不默认进 CI | 不提交 API key、真实输出、完整请求/响应 |
| 私有评测数据集 | L5 数据集评测 | ignored 私有 JSONL；后续 eval dataset loader；测试计划 `docs/superpowers/plans/2026-06-28-chatbot-test-plan.md` | 把路径和评分维度写入本地配置，公开仓库只保留 schema 示例 | 不提交真实群聊、QQ ID、OCR 原文、provider 输出 |
| 生产/预发 base URL | HTTP smoke、部署后回归 | 后续 smoke script；`/health`、`/metrics` 检查；CI secret/env 配置 | 用 `${STAGING_BRIDGE_BASE_URL}` / `${PROD_BRIDGE_BASE_URL}` 注入 | 不提交 tokenized URL 或 cookie |
| 服务名称/部署 | 报告摘要、runbook、告警说明 | `report.md` 模板；ops runbook；Grafana dashboard 文案 | 同步安全服务名、环境名、runbook 链接 | 不粘贴日志正文或 secret 路径 |
| NapCat live E2E | L3 OneBot/NapCat E2E | fake OneBot harness；可选 live E2E 手动脚本；本地 env | 默认 fake；live 需人工 flag 和测试号/测试群 env | 不提交 QQ 号、群号、NapCat token、登录态 |
| 告警阈值/SLO | 性能门槛、CI 报告、线上告警 | benchmark/eval thresholds；Prometheus alert rules；`test_results/<run-id>/summary.json` 对比 | 把阈值写入安全模板或本地配置 | 告警内容只含低基数字段和数值 |
| Prometheus/Grafana 标签 | 指标导出和 dashboard | `qq_hermes_bridge/metrics.py` 测试期望；Grafana dashboard 模板；alert labels | 只同步 allowlist 标签；默认不启用 `group_id` | 禁止用户/群名/URL/token/prompt/OCR 标签 |
| 隐私标记/脱敏规则 | sanitizer、隐私门禁、报告 artifact | `scripts/ops/run_test_reports.py` sanitize 规则；`tests/test_runtime_stats_module.py`；`tests/test_metrics_module.py`；报告模板 | 把模式转成测试 fixture 和 redaction expectations | fixture 使用假 secret，不使用真实泄漏样本 |

## 后续执行建议

1. 先复制本文件到本地 ignored 路径填写，例如 `private/questionnaires/chatbot-test-human-adaptation.md`。
2. 把安全的、可公开的默认值或 schema 同步回仓库文档；私密答案只进入本地 env、CI secret 或私有配置。
3. 每次同步前运行一次泄漏检查：确认 diff 中没有真实 token、QQ ID、群聊全文、prompt、OCR 文本、provider URL 或 provider 输出。
4. 同步测试实现时，优先补 fake provider / fake OneBot 路径；真实模型和 live NapCat 只作为显式人工模式。

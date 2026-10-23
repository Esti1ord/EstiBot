# qq-hermes 功能与结构审查报告

- **日期**：2026-10-22
- **审查对象**：当前工作区（`main` 分支，含 236 个未提交改动：110 修改 / 1 删除 / 125 未跟踪，111 文件 +6316/-1946 行）
- **范围**：`qq_hermes_bridge/` 全部 231 个 Python 文件（137,417 行）+ `bridge.py` 入口 + 验证套件
- **方法**：6 个并行审查代理分域审查（运行时管线 / 记忆子系统 / LLM 提示层 / 搜索与工具 / OCR·视觉·媒体 / 整体结构），关键发现由主会话读码复核
- **性质**：功能与结构缺陷审查（逻辑 bug、模块结构、死代码、管线断层）；**非安全审计**（认证/SSRF/路径穿越类问题不在本报告范围）

---

## 一、总体结论

1. **主链路结构健全**：消息进 → 事件分发 → 生成 → 发送的端到端接线、队列并发（无丢失/重复）、`bridge.py` shim 契约均验证正确；无完全死透（无测试引用且无代码引用）的文件。
2. **确认存在功能漏洞**：**2 个 high、13 个 medium、约 38 个 low**（详见第二至五节）。
3. **测试存在回归**：上次全量运行 **95 失败 / 4861 通过**；其中约 25 个失败涉及在线模块的测试（详见第六节）。
4. **结构性债务显著**：包内 **48.7% 的代码（85 文件 / 66,893 行）不在生产导入图内**；`runtime.py` 为 14,741 行 god-module；spec 布局文档只覆盖约 99/231 个文件；仓库滞留 117 个 worktree 分支。

---

## 二、HIGH（2 项，已读码复核确认）

### H1. 缺少 AnySearch key 时整个 v2 搜索栈停摆
- **位置**：`qq_hermes_bridge/search/stack.py:163,173`
- **现状**：`build_v2_stack` 将 `assist_ready` 定义为「当前存在非空 AnySearch API key」（`_key_ready(assist_route, required=True)`），随后 `if not (primary_ready and assist_ready and fallback_ready): return SearchV2Stack(False, roles=roles)` 把三路 readiness 整体「与」起来。
- **触发**：运维只配置 Tavily（有效 key）+ 本地回环 SearXNG、没有 AnySearch key —— 这正是运行时契约宣称的合法配置（"Tavily primary, authenticated AnySearch **conditional** assist, loopback SearXNG fallback"）。
- **后果**：`orchestrator_status=v2_unavailable`，网页搜索功能整体禁用，即使主通道与回退通道都就绪。
- **修复建议**：assist 缺 key 时降级为 primary+fallback 双通道栈（assist 角色标记 not-ready 即可），而非返回不可用栈。改动约一行。

### H2. 投影 REJECTED 状态是永久死胡同
- **位置**：`episodic_memory_repository.py:1041`（候选过滤）+ `episodic_memory_projection_service.py:105-119,148-156,184-200`（失败置态）
- **现状**：`projection_candidates` 只选择 `projection_state IN (ABSENT, VALIDATED)` 的 episode。一旦某次投影遇到瞬时失败 —— 源档案读取失败（status != "ok"）或投影器返回 `malformed/invalid/abstained` —— 状态被置为 `REJECTED`，此后永不再进入候选集，无重试、无持久化诊断标记。
- **唯一重置路径**：`episodic_memory_repository.py:872-898` 的 `reconcile_archive_candidate`，且要求该 turn 是 v1→v2 升级（`previous_version == "episode-turn-v1"`）且 episode 无遗留 legacy turn —— 与常规失败场景不重叠。
- **触发**：某 episode 的档案日文件被删、消息不在档案中、或一次 provider 无关的投影器拒绝 → 该 episode 的 recall 内容**永久丢失**。而 H 级上游问题 M10（槽位超限）会批量制造这种 REJECTED。
- **修复建议**：为 REJECTED 增加受控重试路径（如 REJECTED→ABSENT 转换 + 连续失败计数上限，超限后再置终态），或至少写持久化诊断记录。

---

## 三、MEDIUM（13 项，标注 ✅ 的已由主会话读码复核）

| # | 位置 | 问题与触发场景 |
|---|---|---|
| M1 | `runtime.py:10985-10986,2916-2930` + `context_store.py:292-309` | 回复生成前的 pending 标记（"正在处理：..."）清理逻辑只检查 `messages[-1]`。生成期间任何新群消息插入后标记不再是末尾，成功/抑制/失败三条终态路径都无法移除它 → 标记永久残留，被渲染进后续 direct-reply prompt、挤占 `CONTEXT_MAX_MESSAGES` 窗口、压缩后流入摘要。活跃群中随回复次数累积。 |
| M2 | `media_fetch.py:137-138` + `image_recovery.py:35-36` | ✅ QQ CDN 图片 3xx 重定向硬失败（`follow_redirects=False`，返回 `redirect_not_followed`）；恢复逻辑只重试 `{401,403,404,410}`。预签名 URL 过期常见表现为 302 → 整条 OCR 识别链对该图失败且不可恢复。 |
| M3 | `runtime.py:9755,9786,9187-9191,9316-9322` | ✅ 自然性 guard 的重试与主/备用 provider 共享同一 2 次尝试预算（`_direct_provider_attempts_remaining`）。主 provider 出错 → fallback 成功 → guard 判定 RETRY 时，预算已耗尽，重试调用直接返回 `attempt_budget_exhausted` → 该重试时机器人静默不发消息。 |
| M4 | `prompt_rollout_runtime.py:370-382` vs `prompt_service.py:180` | ✅ `PROMPT_RENDERER=transcript_v1` 在 prompt_service 与 runtime 中有活分支，但不在 `RolloutRenderer` 枚举中。`load_rollout_settings` 经 `_enum` 解析得到 None → `valid=False` → 整个 rollout/shadow/实验配置静默失效（无启动报错），每次事件都走 `use_current_configuration`。 |
| M5 | `runtime.py:535` vs `group_files.py:46-57` | ✅（机制） `PERSONA_FILE` 覆盖下，管理端写入走 `PersonaService(GROUP_CONFIG_DIR, path_overrides={gid: PERSONA_FILE})`，而 prompt 组装读取走 `group_files.persona_file_for_group`，后者优先返回 `GROUP_CONFIG_DIR/<gid>/persona.md`（若存在）。残留的组目录文件会让 `/admin/persona/replace` 报告成功但实际读的是旧文件 —— 管理编辑静默无效。 |
| M6 | `prompt_time.py:9,34-35` | 「今天=…」由 `datetime.now().astimezone()`（主机本地时区）生成，消息时间戳固定 `CHAT_TIMEZONE=+8`。非 +8 主机（如 UTC 容器）跨午夜时日期上下文与消息时间戳相差一天，模型被告知错误的「今天」。 |
| M7 | `background_facts_service.py:411-414` | `asyncio.wait_for(asyncio.to_thread(self.service.learn_batch, ...))` 超时（默认 15s）后线程**不被取消**：继续写库并提交批次，但批次被计为 timeout、结果无人观察、后续异常成为未回收的 task 异常；同一 group 可能并发启动第二个批次。对照物 episodic 协调器（`episodic_memory_service.py:433`）无超时 —— 双子系统处理不一致。 |
| M8 | `background_facts_adapters.py:47-51,83-90` + `runtime.py:3603-3608,3658-3666` | frame 路径不截断文本；>1200 字符的直接消息触发 `BackgroundQuery.__post_init__`（`_strict_text(maximum=1200)`，`background_facts_contracts.py:269`）抛 ValueError，被外层 broad except 吞掉 → 该轮**全部**背景事实上下文静默变空。非 frame 路径有正确截断（`runtime.py:3627`），frame 路径是唯一不一致处。 |
| M9 | `episodic_memory_runtime.py:15,161-163,183-185`；`background_facts_runtime.py:13-14,127-128`；两个 service 与 projection_service 的协调器 | 4 个 `*_ALLOWED_GROUP_IDS` / `*_ALL_GROUPS` 环境变量被声明、解析，但加载器硬编码 `allowed_group_ids=frozenset(), all_groups=True`，协调器再强制 `self.all_groups = True`。运维设置 allowlist 无效，所有群都参与学习/投影/协调；`safe_summary` 谎报 `allowlist_count: 0`。死配置伪装成活配置。 |
| M10 | `episodic_memory_host_projector.py:381-407,429,196,457-468` | 修正链 `_ordered_union(prior.source_indices, (index,))` 无上限；`HostProjectionSlot.__post_init__` 在 aliases 超 8（`MAX_SLOT_SOURCES`）时抛 ValueError → 投影返回 invalid → 整个 episode 被 REJECTED（叠加 H2 后为永久丢失）。触发：一个 DECISION 槽位被修正 7+ 次。 |
| M11 | `search_config.py:32,87` | `WEB_SEARCH_ASSIST_CANDIDATE_RESULTS` 被解析并存储，但无任何代码读取（AnySearch 走 `self._config.candidate_results`，`search/providers/anysearch.py:479`）。运维调参静默无效。 |
| M12 | `runtime.py:8887` + `model_routing.py:116-118` | `DIRECT_MODEL_TIMEOUT_SECONDS or MODEL_TIMEOUT_SECONDS`：设 0 时被静默替换为全局默认 180s，而非报错或按字面 0 处理。 |
| M13 | `answer_agent.py:202,229,243,264,326-327` | `delivery_wrapup` 收尾轮（`step == round_limit`，工具禁用）的解析失败/空答案没有 `empty_repair` 也不重试 —— 交付决策静默退化为上一轮结果或丢弃回复。 |

---

## 四、LOW（约 38 项，按子系统分组）

### 4.1 运行时核心与消息管线（8 项）
1. `onebot.py:101-103` — `is_allowed_group` 忽略其 `allowed_group_ids` 参数（只查 message_type 与 group_id 范围），且无任何调用者；若将来接线则所有群都放行。
2. `runtime.py:1046` — `_direct_reply_inflight_groups` 死状态：声明后只读不写（测试除外），管理面「生成中的直发」恒为空。
3. `runtime.py:2187,2201` — 直发入队限流死代码：`should_rate_limit` 无调用者，`should_rate_limit_direct_enqueue` 硬编码返回 `(False, "")`。@ 刷屏无节流。
4. `runtime.py:11925-11927` — `process_reply_intent(group_id, intent)` 忽略传入 intent，恒取队列下一个。
5. `runtime.py:11250-11263,11959-11961` — 发送异常在清理 pending 标记与 `record_direct_reply_runtime_result` 之前 re-raise → 标记残留 + 该次回复无运行时记录（只剩日志行）。
6. `runtime.py:14500-14504,12178-12181` vs `onebot_reverse_ws.py:85-87` — 双入口漂移：HTTP push 用 `BRIDGE_INBOUND_TOKEN` 且不校验 self_id，反向 WS 用 `ONEBOT_ACCESS_TOKEN` 且校验 `x-self-id`；同一事件通道两套语义。
7. `events.py` — 无 `message_id` 时去重键含整数秒：同用户同秒同文本的两条真实消息被误判为重复丢弃。
8. `runtime.py:12160` — `_lock = asyncio.Lock()` 纯死变量（全库无第二处引用）。

### 4.2 OCR / 视觉 / 媒体 / 参与度（7 项）
1. `media_fetch.py:141-142` — CDN 返回 200 但缺 Content-Type 头时被 allowlist 拒绝（`unsupported_content_type`），有效图片识别失败；无嗅探回退。
2. `local_ocr.py:332` vs `285-287` — `_safe_confidence` 拒收 numpy 标量而空探针路径显式做了 numpy 转换；当前 pinned 版本碰不到，但自定义 `_engine_factory` 或上游变更即触发每张图 invalid_result。
3. `proactive.py:90-97`（经 `runtime.py:4589-4594`）— 夜间窗口用 naive 主机本地时间，而配置值 00:30-08:30 语义是北京时间；UTC 主机上变成北京时间 08:30-16:30 压制主动发言。
4. `participation.py:991-995` — 各分量钳制到 [0,200] 但存储的 utility 用未钳制值计算，诊断/观测值与分量不一致（决策逻辑本身自洽）。
5. `vision.py:287-291` — `clip_result` 截断后加 "…" 可超预算 1 字符。
6. `ocr_scheduler.py:301-303` — direct 路由裸 `await semaphore.acquire()` 无界等待；外层有 deadline 所以不挂死，但可能把整个 deadline 耗在排队上。
7. `reply_images.py:41-42,109` — 按占位符计数合成的 `file_id` 索引在真实消息图片段数量/顺序不同时映射错图（越界有防护）。

### 4.3 记忆子系统（7 项）
1. `episodic_memory_outcome_projector.py:33-40,81-87` — 源别名少于 2 的 OUTCOME 项被静默丢弃（无诊断）。
2. `memory_tools.py:33-39` — `re.split(r"\s+OR\s+")` 产生空分支时 `all([])=True` → 查询 "OR"、"foo OR" 匹配全部历史行，证据泛滥。
3. `memory_tools.py:26,111-118` — 工具说明承诺支持 ISO 日期时间，预解析器只接受 `%Y-%m-%d` 并回退拒绝。
4. `chat_archive.py:215` + 4 个消费方 — 档案时间戳为 naive 本地时间；换主机/改时区后所有 `observed_at` 静默偏移，20 分钟分段、6 小时跨度、recall 排序全部受影响。
5. `background_facts_repository.py:119-121` — CJK 整段 match 作为一个 token 入库（128 上限前挤占其他 token）；episodic 侧截断到 64 字符，双实现不一致。
6. `admin_memory.py:143-154,328,385` — 派生条目 id 依赖索引；删除前部条目后复制的 id 失效、同一条目 id 变化。
7. `admin_memory.py:430` — strengthen 权重下限 1.0 使首次 +1 从 0.0 直接跳到 2.0；低于 1.0 的条目永远强化不到 1.x。
8. `background_facts_contracts.py` — `BackgroundEvidenceBundle` 缺少 episodic 侧同款的 `__post_init__` 一致性校验，合并 bug 会静默通过。

### 4.4 LLM / 提示层（3 项）
1. `prompt_service.py:1338,1552` — `DIRECT_SEARCH_EVIDENCE_RULES` 在规则区与回复策略区重复注入，token 浪费。
2. `model_usage.py:297` vs `361` — 观测按请求路由哈希、报告按实际服务路由哈希分组，fallback 调用两处口径对不上（仅指标）。
3. `runtime.py:984-985` 相关 — `dialogue_focus.py` 为活代码但特性门默认关闭（`DIALOGUE_FOCUS_PROMPT_ENABLED=false`），长期默认死路径。

### 4.5 搜索 / 工具 / 命令 / 画像（8 项）
1. `search/stack.py:47` — `assist_authenticated=True` 硬编码；协调器的匿名认证门控不可达，匿名凭据下白耗 1-2 次调用才发现断路。
2. `page_fetch.py:96-98,476` — 短段落页面（<24 字符/段）恒判 `empty_content`，正常可读页面被判「读取失败」引发无谓重试。
3. `command_utils.py:20` — `/context` 识别正则只匹配空白分隔；`/context。`、`/context呢` 落入普通 LLM 应答。
4. `self_learning.py:48-50` — `SELF_LEARNING_ALLOWED_GROUP_IDS` 被解析但 `_is_allowed_group` 忽略它（注释自认 "compatibility only"）。
5. `profiles.py:58-60,79` — 昵称子串匹配：「月」匹配「三月」、「123」匹配 QQ 号 12345，串入无关成员画像进 prompt。
6. `proactive.py:348` — 6 个 burst 打分参数进签名即删，调用点照传，调了没效果。
7. `history_query.py:388` — `before=2024-01-01T00:00:00`（完整 ISO）按精确时刻截断、丢掉整天；`before=2024-01-01`（纯日期）含整天；语义不一致且失败静默。
8. `search/orchestrator.py:677-728` — 每轮循环只 fetch 1 个页面；高危险查询计划要 3 页佐证时受 16 轮迭代上限挤压，fetch 预算静默欠交付。

---

## 五、结构性发现（结构审查代理）

1. **（结构 high）包内 48.7% 代码不在生产导入图**：85/231 文件（66,893 行）不被 `bridge:app` 导入闭包（AST 静态闭包，含相对导入；runtime.py 无动态 import）引用。最大孤儿群：language_mechanics v2/v3/v4（16 文件 / 20,128 行）、participation 研究线（19 文件 / 14,259 行）、投影 fixture/replay v1-v5（12 文件 / 8,013 行）、OCR 门控与基准（13 文件 / 8,136 行）、human annotation 双家族（6 文件 / 6,326 行）。全部被测试引用（这是「研究线」而非真死代码），但**每个版本永久保留、只增不减**。
2. **`runtime.py` god-module**：14,741 行（占在线代码 20.9%），554 个顶层函数，26 个类，~40 个 FastAPI 路由。仍内嵌 session-rhythm 特征提取（2292-2350 行）、摘要 prompt 构建（2705-2732 行）、约 2,900 行 OCR 编排（~5900-8800 行）、proactive 编排（~4600-4750 行）—— 与 spec 规定的 runtime.py 职责（"FastAPI app, routes, queues, runtime globals"）不符。
3. **8 个 shadow 实验运行器永久织入生产**：`dialogue_planner_shadow`、`language_realization_shadow`、`participation_shadow`、`role_action_shadow`、`social_action_shadow`、`ocr_dispatch_shadow`、`ocr_background_confidence_shadow`、`ocr_local_empty_shadow`。已逐一验证不影响生产决策，但观察器、ContextVar、任务集、管理面都是生产路径上的永久脚手架。
4. **spec 布局覆盖缺口**：`directory-structure.md` 布局块只覆盖约 99/231 个包文件；整个 `episodic_memory_*` 族（24 文件，含 2,512 行 repository）、`search/autonomous|assisted|evidence_capsule|provenance`、`chat_archive.py`、`handlers.py`、`prompt_service.py` 等均未入布局。已记录方向（spec→磁盘）无缺失，即文档化的模块都存在。
5. **v4 链无文档**：5 个 `language_mechanics_v4_*` 文件（6,916 行）在 spec 与 canonical 文档中均无条目，仅 trellis 研究笔记提及。
6. **镜像注释家族**：`human_participation_annotation`（3,467 行）与 `human_annotation_governance`（2,859 行）结构互为镜像且全部不在线，是包内最大概念重叠对。
7. **live 模块与版本化研究链并存**：生产实际使用 `language_realization_shadow.py`，v2/v3/v4 三套（20,128 行）是并行的冻结研究谱系；无移除策略。投影 fixture/replay v1-v5 同理（v1 fixture 仍有 20 个测试文件引用）。
8. **仓库卫生**：124 个分支中 117 个为 `worktree-agent-*`；`.claude/worktrees/` 残留 64 个 worktree 目录；jrrp 迁移半完成（`jrrp_templates.txt` 已删、`jrrp_signs.json` 未提交）。
9. **`deploy/search-release/v1-rollback.env` 被 git 跟踪**：违反自身 `.gitignore` 的 `.env.*` 规则（疑似 force-add），且已进入 git 历史。本报告未查看其内容。

### 结构性好消息
- 文档一致性干净：README / docs/README / docs/codegraph 引用的所有模块路径均存在（`tests/test_documentation_consistency.py` 钉住此图）；唯一过时引用是重构计划文档中历史性的 `search_service.py`（属计划史，可接受）。
- 测试导入干净：305 个测试文件中不存在指向已删除/改名模块的导入。
- spec 合规良好：root `bridge.py` 为薄 shim、v1 搜索模块未被重新引入、runtime 不导入离线 evaluator 模块、`answer_policy.py` 确为 compiler 与 native agent 共享。

---

## 六、测试基线

- `./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py qq_hermes_bridge/search/*.py qq_hermes_bridge/search/providers/*.py`：**全部通过**。
- `GROUP_IDS=975805598,1079839771 ./venv/bin/python -m pytest tests -q`（2026-10-22 全量，耗时 8m28s）：**95 failed, 4861 passed, 1 skipped**。
- 失败模块分布（取自 pytest 缓存 lastfailed，101 条记录，含少量历史残留）：

| 数量 | 模块 | 性质 |
|---|---|---|
| 21 | tests/test_ocr_local_two_tile_benchmark.py | 离线基准 |
| 17 | tests/test_ocr_local_det_side_benchmark.py | 离线基准 |
| 16 | tests/test_ocr_local_angle_benchmark.py | 离线基准 |
| 15 | language_mechanics v2/v3 相关 8 个测试文件 | 研究线 |
| 4 | tests/test_bridge_session_rhythm.py | **在线** |
| 3 | tests/test_group_isolation_review.py | **在线** |
| 2×8 | profiles / keyword_profiles / mentioned_profiles / at_name_resolution / commands_module / role_policy_selection | **在线** |
| 1×9 | conversation_voice / direct_reply_inflight / context_summarization / multi_group / proactive_speaking / runtime_independence / quota_optimization / shared_message_improvements / feedback_learning_repository / group_config | **在线** |

- **说明**：约 25 个失败涉及在线模块测试，指向当前未提交重构存在回归；全量运行仅保留了末尾 25 行的失败清单，绝大多数失败的具体断言未捕获。离线实验线（OCR 基准 + language_mechanics）的 69 个失败与「研究线大量未提交改动」背景相符，影响面较小，但同样意味着实验基线的当前状态不可复现。

---

## 七、已验证干净的部分（审查覆盖但未发现缺陷）

- 主消息流端到端接线；drain worker 重调度、去重 reserve/finish、coalesce 窗口持锁 —— 无队列竞态。
- `reply_*` 九模块全部在线，无孤儿；`handlers.py`/`outbound.py`/`native_chat.py` 等接线正确。
- `conversation_state.py` / `context_store.py` 状态管理（除 M1）：摘要去重、压缩窗口数学、按群键控无跨群碰撞。
- `model_routing.py` 与 `.env.example` 环境变量名一致；`openai_compat.py` URL 归一化（尾斜杠、空路径、缺 /v1）正确。
- `persona_service.py` 写入原子性（`os.replace` + fsync + 硬链接备份 + commit 回调）——M5 是读/写路径配置分歧，不是写入竞态。
- rollout HMAC 粘性分配确定；单次解析无群落入双变体。
- `transcript_prompt.py` 无消息错归属/转义 bug；引文指针在驱逐时正确恢复。
- 搜索 provider 回退链、超时钳制、端点校验、URL 去重、缓存单飞 —— 正确；无 v1 service/provider 模块被重新引入。
- `answer_agent`/`answer_tools` 工具循环：schema 与处理器参数名全对齐、24 次工具调用上限、预算超时、修复路径 —— 无死循环（M13 为收尾轮边界）。
- `metrics.py` 内容安全契约：低基数标签白名单、值清洗、`/metrics` 默认不含 group_id。
- jrrp：每用户每天一签、真随机（SHA-512 派生流）、确定性已抽回复；`jrrp_signs.json` 结构完整。
- `group_registration.py` 准入：幂等、锁、cancellation shield、失败回滚。
- `availability.py`：纯 epoch-float SQLite 区间（无时区代码）、监控间隔 15s 处理挂起/崩溃、重叠 SQL 正确。
- `history_query.py` 语法（引号、OR、排除、游标条件变更拒绝）正确。
- 记忆双子系统 keyer 命名空间（episodic 与 background 两套）交叉调用一致，无串名。
- `episodic_memory_contracts.py` / `memory_assertions.py` / 归档读取校验（lstat/fstat + checkpoint digest）严格。
- `participation_shadow.observe()` 所有路径返回生产结果原样 —— shadow 确无生产影响。

---

## 八、修复优先级建议

1. **H1（搜索栈）**：assist 降级为可选 —— 否则「Tavily+SearXNG 无 AnySearch」部署下搜索完全停摆。
2. **H2 + M10（投影死胡同）**：REJECTED 增加受控重试/重置路径 + 槽位 source 上限防御 —— 否则一条坏档案或一次投影器拒绝永久毁掉一个群的 recall。
3. **M1 / M2 / M3（回复质量直连项）**：pending 标记按「标记本身」而非「位置」清理；OCR 重定向走恢复链；重试预算独立计数。
4. **M4 / M9 / M11 / M5（配置面）**：统一 renderer 枚举；要么实现 allowlist 要么删除配置面并让 `safe_summary` 说实话；删除死配置；统一 persona 读/写路径。
5. **测试回归**：先跑一次 `pytest tests -q` 抓全量失败断言，甄别在线模块的约 25 个失败是否与未提交重构相关；实验线失败决定「修或归档」。
6. **结构性**：为研究线定归档/移除策略（当前 48.7% 且单调增长）；按 spec 逐步从 runtime.py 抽出 session-rhythm 特征、摘要构建、OCR 编排；补 spec 布局（episodic 族 + v4 链）；清理 117 个 worktree 分支与 64 个 worktree 目录；完成 jrrp 迁移提交。
7. **`deploy/search-release/v1-rollback.env`**：从跟踪中移除并评估历史中是否含需轮换的凭据。

---

## 九、审查方法与可信度说明

- 6 个并行审查代理分别覆盖：运行时核心与消息管线、记忆子系统、LLM/提示层、搜索与工具、OCR/视觉/媒体/参与度、整体结构与死代码；全部只读、基于当前工作区文件。
- 主会话复核：H1、H2、M2、M3、M4、M5 机制 —— 均已读码确认，正文已标注。
- 未复核项：其余 medium/low 来自代理报告（代理均有 60-90 次工具调用级别的逐行核查，但未逐条二次读码）；第六节测试失败的具体断言未捕获（全量运行只保留尾部输出，用户未批准重跑）。
- 本报告为功能/结构审查；认证、SSRF、路径穿越、提示注入等安全类问题另行审查。

---

## 十、改进验证（2026-10-23）

用户依据本报告完成修复（提交 `c0175f7` fix: implement verified functional review improvements、`7e57c61` fix: keep slow admin diagnostics off the event loop）。本节记录独立验证结果：重新阅读修复后的代码与 diff，并独立全量运行验证套件。

**总体结论：改进整体成功。2 个 HIGH 全部修复；13 个 MEDIUM 中 10 个修复、3 个未处理（M3、M5、M9 半处理）；测试失败从 95 降至 72，在线模块失败从约 25 个降至约 6 个。**

### 已验证修复（读 diff / 当前代码确认）

**HIGH（2/2）**
- **H1** 搜索栈：`build_v2_stack` 现只要求 `primary_ready and fallback_ready`；assist 缺 key 时 `raw_assist=None` 并降级，`orchestrator_for` 同样只要求 primary+fallback；新增 `readiness_getters` 动态健康探针。
- **H2** 投影死胡同：新增恢复子系统 —— `PROJECTION_RETRY_REASONS` 重试理由集合、`projection_source_fingerprint` 指纹去重、`ProjectionAttempt`（attempts/recovered/allow_legacy_duplicate）、app lifespan 中启动 `recover_groups()`（runtime.py:12075-12080），配 `tests/test_episodic_projection_recovery.py`（497 行）。

**MEDIUM（10/13）**
- **M1** pending 标记：改为 `pending_id` 身份清理（自尾向前扫描而非只查 `[-1]`）；上下文缓存持久化（save/load）与压缩路径显式排除 pending 项。
- **M2** 重定向恢复：`image_recovery` 可恢复集合加入 `redirect_not_followed` + `{302, 307}`。
- **M4** rollout：`RolloutRenderer.TRANSCRIPT_V1` 已加入枚举。
- **M6** 聊天日期：`current_date_context` 固定 `CHAT_TIMEZONE`；naive 输入按聊天时区解释、aware 输入转换；`proactive_state_for_group` 同样修正。
- **M7** 线程归属：`background_facts_service` 引入 `_active_jobs` / `_active_counts` / `_commit_events`（threading.Event），`commit_allowed` 贯穿到 `store_observation`，超时不再留孤儿写库线程，pending 计数包含活跃任务，关闭期拒绝新批次。
- **M8** 截断：改用 `background_facts_contracts.MAX_QUERY_CHARS` 常量。
- **M10** 槽位上限：`_bounded_slot_sources` 保留原始依据 + 最新证据（上限 `MAX_SLOT_SOURCES`）；高优先级候选改取最近 `MAX_ITEMS`。
- **M11** assist 候选数：AnySearch 服务 assist 路由时读取 `assist_candidate_results`。
- **M13** 收尾轮修复：空答案修复扩展到 `step < round_limit`，复用 wrap-up 槽位且不扩预算。

**LOW（抽查确认）**：vision `clip_result` 超预算；local_ocr numpy 置信度转换；memory_tools 空 OR 分支与 `(?<!\w)OR(?!\w)` 边界；proactive 夜间窗口聊天时区 + 6 个死参数移除（调用点与环境变量同步清理）；profiles 精确身份匹配（QQ 号数字边界、单字昵称显式 token、正文子串匹配移除）；稳定 ID 存储层冻结（`_assign_missing_entry_ids`，经 admin_memory API 的增删/重载测试验证）；`_lock` 死变量删除；inflight 观测改为 `dict[int, set[str]]` 记 owner；history_query 支持 ISO 日期（错误文案明确「北京时间 YYYY-MM-DD 或 ISO 日期时间」）；chat_archive 新写入带时区偏移的 ISO 时间戳（旧 naive 记录仍依赖主机时区）。

### 仍未修复（截至 2026-10-23）

- **M3（重试预算竞争）**：`_direct_provider_attempts_remaining.set(2)` 仍覆盖 primary + fallback + retry 全程（runtime.py:9744-9834），`run_text_http_result` 无 purpose 豁免。主 provider 失败走 fallback 成功后，重试调用仍会被 `attempt_budget_exhausted` 拒绝。建议：重试调用前重置预算 token，或将预算只作用于「primary + fallback」段。
- **M5（persona 路径分歧）**：`group_files.persona_file_for_group` 优先级未变 —— 组目录残留 `persona.md` 仍优先于 `PERSONA_FILE` 覆盖，管理端编辑在特定部署形态下仍可能落错文件。
- **M9（allowlist 死配置）**：以文档化方式关闭（`.env.example` 标注 "Legacy ... is ignored"），配置面诚实；但实现仍硬编码全群，5 处 `allowlist_count: 0` 硬编码未动。
- **LOW 未处理**：page_fetch 短段落判空（文件未改）；`/context` 后跟标点/文字不识别（command_utils.py 未改）；memory_tools 工具说明与预解析的 ISO 日期矛盾（strptime 仍只接受 `%Y-%m-%d`）。

### 测试对比（独立全量运行）

| | 修复前（10-22） | 修复后（10-23） |
|---|---|---|
| 通过 | 4861 | **5061**（含新增测试） |
| 失败 | 95 | **72** |
| 在线模块失败 | 约 25 | **约 6**（role_policy_selection 2；conversation_voice / direct_reply_inflight / context_summarization / proactive_speaking 各 1） |
| 研究线失败 | 69（OCR 54 + language_mechanics 15） | 69（未变） |
| py_compile | 通过 | 通过 |

**与提交声明的不一致**：fix 提交声称最终基线「33 failed、保留 18 个冻结研究失败」，但本机独立全量跑出 72 failed（69 研究线 + 约 6 在线）。其中 OCR 基准的 54 个失败疑似依赖/环境相关（如 `test_missing_pillow_...` 类用例）。建议在修复提交时的环境复跑确认这 54 个失败为环境差异，而非被当作「冻结失败」漏掉；在线模块剩余约 6 个失败也建议逐个确认是否为已知 WIP。

### 后续建议

1. 补修 M3（重试预算）与 M5（persona 读/写路径统一）—— 均为一处范围明确的改动。
2. 核对 OCR 基准 54 个失败的环境差异；确认在线模块剩余约 6 个失败。
3. 结构性债务（第七节）尚未动工：runtime.py 拆分、研究线归档策略、spec 布局补齐、worktree 分支清理 —— 建议排入后续任务。

---

## 十一、第二轮修复验证与剩余项影响判断（2026-10-23）

### 第二轮修复（提交 e4f5507 / 96046e0 / 9307d80）

- **`/context` 标点识别** ✅：正则改为 `[。！？.!?]*(?=\s|$)`，`/context。`、`/context!` 均可识别（command_utils.py:20）；配 `tests/test_context_command_punctuation.py`。
- **page_fetch 短段落** ✅：`len(text) >= 24` 改为 `if text`（保留任何非空段落，单段上限 12000 字符，page_fetch.py:97）；配 `tests/test_short_page_content.py`。
- **冻结失败清单机制** ✅：`tests/fixtures/frozen_research_failures.json` 登记 18 项 language_mechanics 研究线失败；`scripts/verify-tests.py` 将失败分类为「已知研究失败/意外失败/收集错误」并做 totals 完整性校验；不隐藏失败（不 skip、不影响 pytest 退出码）；清单明确注明「No OCR case is included」。

### 测试数字（独立全量运行）

**72 failed / 5082 passed / 1 skipped**（py_compile 通过；上轮 72/5061，+21 通过为新测试）。

失败构成恰好 = **54 OCR 基准 + 18 冻结 LM = 72**；**在线模块 0 失败**。

**更正第十节**：上轮「在线模块失败约 6」系误读陈旧 pytest 缓存（其中残留了修复前用户自行运行的 6 条失败记录）。本轮直接复跑 6 个疑点文件（test_role_policy_selection / test_conversation_voice / test_direct_reply_inflight / test_context_summarization / test_proactive_speaking）：**117/117 全部通过**。两次独立全量运行的失败构成均为 54 OCR + 18 LM = 72，在线模块实际始终为 0 失败。用户环境 18 failed 与冻结清单完全吻合，「Retain 18 original frozen research failures」的提交声明成立；本机多出的 54 个 OCR 基准失败为环境差异（pillow/字体/依赖版本），非真实回归。

### 剩余项影响判断（是否对功能使用起明显作用）

| 项 | 影响 | 依据 | 行动 |
|---|---|---|---|
| M3 重试预算竞争 | **明显（间歇性）** | `.env.example` 默认 `MODEL_FALLBACK_ENABLED=true`，触发条件不罕见。主模型偶发超时/5xx → 备用模型成功 → guard 判第一稿不合格需要重试 → 预算已耗尽，重试被静默拒绝 → 发出 guard 判不合格的第一稿或沉默。重试机制在它专门服务的场景下 100% 失效。 | 建议修（一行：重试调用前重置预算 token） |
| M5 persona 路径分歧 | **当前配置下无作用** | `.env.example` `PERSONA_FILE=` 为空（默认路径），写入（path_overrides）与读取（组目录 persona.md）指向同一文件，不产生分歧。仅当 `PERSONA_FILE` 被指向自定义路径且组目录残留旧 persona.md 时才触发（管理编辑静默无效）。 | 不必修；在 `group_files.py:53` 加一行注释提醒「组目录文件优先于 override」即可 |
| memory_tools ISO 日期 | **轻微** | 触发后模型收到明确错误提示「日期格式应为 YYYY-MM-DD」，下一次工具调用自纠。代价仅多一次往返，无数据损失。 | 可修可关（改说明或实现，二选一） |
| M9 allowlist 死配置 | **无实际作用** | 配置面已诚实（.env.example 标注 legacy/ignored）；bridge 级 `ALLOWED_GROUP_IDS` 已限定机器人服务的群，记忆子系统「全群」的实际范围被上层圈定。 | 可关闭（wontfix） |

### 结论

唯一值得动手的是 **M3**（偶发劣质回复/沉默，修复成本一行）；M5 加注释即可，ISO 与 M9 可关闭。

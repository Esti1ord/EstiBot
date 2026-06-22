# Enable proactive any-search-skill in bot conversations

## Goal

让 QQ/Hermes 机器人在群聊对话中遇到需要外部/实时信息的问题时，可以主动使用 `any-search-skill` 获取信息，而不是继续沿用当前“普通聊天不联网、不声称搜索”的保守策略。

## What I already know

* 用户要求：“修改使得any-search-skill在机器人对话时主动调用”。
* 代码中没有直接出现 `any-search-skill` 或 `search-skill` 字符串；现有实现更像是通过 Hermes CLI / prompt 指令影响工具/skill 使用。
* `qq_hermes_bridge/prompt_service.py` 的 `DIRECT_RULES` 当前明确要求普通聊天不要声称联网搜索、实时查询或查官方结果；缺少可靠来源时直接说明不能实时核查。
* `qq_hermes_bridge/prompt_service.py` 的 proactive 规则也明确要求主动发言通常只接闲聊，涉及实时/外部事实核查时优先沉默或说明不确定，不要声称已联网查询。
* `qq_hermes_bridge/group_files.py` 会过滤普通聊天 persona / knowledge 中的旧搜索指令，过滤 marker 包括“联网搜索”“实时信息”“先查实时”等。
* `qq_hermes_bridge/hermes_runtime.py` 的 `build_hermes_cmd()` 只构造 `hermes chat -q ... --quiet`，目前没有看到显式传入 toolset/skill 参数。
* `/metrics` 与 prompt diagnostics 有内容安全要求：日志只记录 section metadata，不应记录完整 prompt。

## Assumptions (temporary)

* `any-search-skill` 是 Hermes/Claude 运行环境可识别的 skill 名称；本仓库主要需要在 prompt/路由层允许并引导模型调用它。
* 用户已确认 direct/@ 对话和未 @ 的 proactive 主动发言都允许主动调用 `any-search-skill`；proactive 只在已决定生成主动回复后使用搜索辅助回答。
* 这个任务不应恢复旧的普通聊天知识库注入；只改变实时/外部事实场景的搜索调用引导。

## Open Questions

（已解决）

## Requirements (evolving)

* Proactive no-force rule：机器人主动发言不要没话硬说；即使已进入主动发言准备，也必须允许 `<SILENT>`。
* Proactive insertion check：触发热度阈值后仍要主动判断话题插入性/自然接话点；热度只代表候选，不代表必须发言。
* Proactive hard search requirement：主动发言准备中，只要要接的话题需要实时、外部或不确定事实，必须调用 `any-search-skill` 辅助核查；不能直接凭印象回答或假装查过。
* MVP scope：direct/@ 对话和未 @ 的 proactive 主动发言都允许主动调用 `any-search-skill`。
* Trigger policy：由模型判断即可主动搜索。只要问题/最近高权重上下文需要实时、外部或不确定事实，哪怕用户没有明确说“查一下/搜一下”，也应引导调用 `any-search-skill`。普通常识、主观聊天、无需外部事实的问题不要滥用搜索。
* Proactive search timing：未 @ 的 proactive 主动发言先按现有/正在调整的 proactive 触发规则判断是否值得插话；只有在已经决定要插话/生成主动回复时，才允许用 `any-search-skill` 辅助回答。搜索能力不应额外提高主动插话频率。
* 用户提示：当前正在另行修改主动发言模块的触发规则；本任务应避免与该触发规则改动抢范围，只修改搜索能力/提示词行为。
* 在 direct/@ 对话里，遇到需要实时、外部或不确定事实的问题时，引导机器人主动使用 `any-search-skill`。
* 避免无根据地声称“已搜索/已查官方”，只有实际工具结果可用时才引用；工具不可用或失败时要简短说明无法核查。
* 保持 QQ 群聊自然简短风格，不把内部 prompt、工具调用细节、系统配置泄露给群友。

## Acceptance Criteria (evolving)

* [x] Direct chat prompt 不再包含“普通聊天不要声称自己正在联网搜索、实时查询或查官方结果”这类完全禁止搜索的规则。
* [x] Direct chat prompt 包含明确的 `any-search-skill` 主动调用指令和失败降级要求。
* [x] Proactive prompt 在不改变触发/打分逻辑的前提下，包含“已决定发言时可用 `any-search-skill` 辅助实时/外部事实回答”的指令。
* [x] 相关 unit tests 更新，覆盖 direct/proactive 新 prompt 文案与旧禁搜/优先沉默指令移除或替换。
* [x] Proactive prompt 明确：热度/触发原因只是候选信号，过阈值后仍要重新判断话题插入性和自然接话点。
* [x] Proactive prompt 明确：没有自然插入点、没有值得补的一句、只能硬接时输出 `<SILENT>`，不要没话硬说。
* [x] Proactive prompt 明确：准备接实时/外部/不确定事实时必须先调用 `any-search-skill`；失败/结果不足不能假装查过，不能凭印象编造。
* [x] `./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py` 通过。
* [x] `./venv/bin/python -m pytest tests/test_prompt_service_module.py tests/test_persona_and_commands.py tests/test_commands_module.py tests/test_proactive_speaking.py -q` 通过（65 passed）。
* [x] `./venv/bin/python -m pytest tests/test_jrrp_module.py -q` 通过（24 passed，确认未破坏并行 JRRP 改动）。
* [ ] `./venv/bin/python -m pytest tests -q` 最近一次全量为 392 passed / 1 failed；失败为 `tests/test_bridge_ocr.py::test_non_direct_reply_to_image_does_not_ocr_quoted_image`，原因是并行 proactive 触发规则改动让非 @ 图片回复进入 proactive 队列，不属于本任务 prompt/search 文案改动。

## Technical Approach

* 主要修改 `qq_hermes_bridge/prompt_service.py` 的 direct/proactive prompt policy 文案：从“禁止声称搜索/实时查询”改为“需要实时/外部/不确定事实时主动调用 `any-search-skill`，成功后基于结果简短回答，失败时安全降级”。
* Proactive 仅修改生成主动回复时的能力提示，不修改 `runtime.py` / `proactive.py` 的触发分数、冷却、夜间、burst 等路由规则。
* 保持现有 prompt diagnostics：只记录 section metadata，不新增完整 prompt/搜索内容日志。
* 更新 `tests/test_prompt_service_module.py` 和必要的 persona/commands prompt tests，确保旧禁搜断言被新 search-skill 断言替代。

## Decision (ADR-lite)

**Context**: 现有 direct/proactive prompt 为避免编造实时信息，完全禁止普通聊天声称联网/实时查询；现在运行环境有 `any-search-skill`，用户希望机器人在对话中主动查询。
**Decision**: direct 和 proactive prompt 都允许 `any-search-skill`；由模型判断是否需要搜索；proactive 只在已经触发主动回复后使用搜索辅助回答，不改变主动发言触发规则。
**Consequences**: 实时/外部事实回答更有用，但依赖 Hermes/skill 环境可用；prompt 必须明确失败降级，避免假装查过或泄露内部工具细节。

## Definition of Done (team quality bar)

* Tests added/updated (unit/integration where appropriate)
* Lint / typecheck / CI green
* Docs/notes updated if behavior changes
* Rollout/rollback considered if risky

## Out of Scope (explicit)

* 不新增真正的搜索后端实现，除非发现 Hermes CLI 必须显式配置才能识别 `any-search-skill`。
* 不把完整 prompt 或搜索内容写入日志。
* 不修改本地 secret config `/home/roxy/.hermes/config.yaml`。

## Technical Notes

* Inspected with codegraph / rg:
  * `qq_hermes_bridge/prompt_service.py` — direct/proactive prompt rules and output contracts.
  * `qq_hermes_bridge/group_files.py` — normal-chat persona search-guidance stripping.
  * `qq_hermes_bridge/runtime.py` — `build_prompt()`, `build_proactive_prompt()`, `run_hermes_raw()` call flow.
  * `qq_hermes_bridge/hermes_runtime.py` — Hermes CLI command construction and CLI warning stripping.
  * `tests/test_prompt_service_module.py`, `tests/test_persona_and_commands.py`, `tests/test_hermes_runtime_module.py` — existing prompt/search-warning tests.
* Existing docs/specs mention old “联网搜索类命令 prompt” removal; this change should be scoped as skill-enabled search guidance, not command resurrection.

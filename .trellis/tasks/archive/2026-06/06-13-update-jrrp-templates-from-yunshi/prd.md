# Update JRRP templates from yunshi

## Goal

根据仓库内 `yunshi.txt` 文件中的模板和对应评语，更新 `qq_hermes_bridge/jrrp.py` 的内置 JRRP 默认等级文案/签文，让机器人首抽回复使用这套运势模板，同时保持现有命令行为稳定。

## What I already know

* 用户要求：根据 `yunshi.txt` 文件中的模板和对应评语，修改 `jrrp.py`。
* `yunshi.txt` 已检查，包含输出结构模板：
  * `【今日签运】{score}/100｜{level} {face}`
  * `评语：{comment}`
  * `签文：{fortune}`
  * `宜：{yi}｜忌：{ji}`
* `yunshi.txt` 的数据按等级分组，每个等级有 3 条成组模板，每条包含 `face/comment/fortune/yi/ji`。
* 现有 `jrrp` 是纯确定性命令，不调用 LLM。
* 现有行为需要保留：严格触发、同日一次、外部 `JRRP_RESULTS_FILE` 兼容、坏配置 fallback。
* 上一轮已为 `jrrp.py` 增加 `fortunes` 字段；当前文件中签文输出逻辑需要按 `yunshi.txt` 模板统一调整。

## Assumptions (temporary)

* `yunshi.txt` 位于仓库中，包含可直接映射到 JRRP 默认等级的模板/评语。
* 本任务只更新内置默认文案/签文和相关测试/文档，不改变命令触发、分数算法或 state 格式。

## Open Questions

* 无。

## Requirements

* `qq_hermes_bridge/jrrp.py` 的内置默认 JRRP 文案应来自 `yunshi.txt` 的模板和对应评语。
* 保留现有首行/判定风格：`@昵称 今日人品：...` 与 `判定：...`。
* 新增输出 `评语：...`、`签文：...`、`宜：...｜忌：...`，内容来自同一条 `yunshi.txt` 模板 entry，避免颜文字、评语、签文、宜忌错配。
* 保持外部 JSON 覆盖能力和旧字段兼容；外部 JSON 未提供新 `entries` 字段时，继续支持 `faces/comments/fortunes`。
* 保持测试通过。

## Acceptance Criteria

* [x] 默认 JRRP 回复包含从 `yunshi.txt` 映射而来的评语、签文、宜/忌。
* [x] 默认 JRRP 回复保留现有 `今日人品：` 和 `判定：` 首部结构。
* [x] `jrrp` / `jrro` 触发规则不变。
* [x] 同日二抽仍返回 `你今日已经抽过了`。
* [x] 外部 custom levels 缺少新 `entries` 时仍可使用旧 `faces/comments/fortunes`。
* [x] JRRP 定向测试与完整 pytest 回归通过。

## Definition of Done (team quality bar)

* Tests added/updated (unit/integration where appropriate)
* Lint / typecheck / CI green
* Docs/notes updated if behavior changes
* Rollout/rollback considered if risky

## Out of Scope (explicit)

* 不新增独立 `yunshi` 命令。
* 不引入 LLM 生成签文。
* 不新增环境变量或运行时数据文件依赖。
* 不提交本地 `jrrp_results.json`。

## Technical Notes

* Primary implementation target: `qq_hermes_bridge/jrrp.py`.
* Relevant tests: `tests/test_jrrp_module.py`, `tests/test_persona_and_commands.py`, `tests/test_handlers_module.py`.
* Relevant backend contract: `.trellis/spec/backend/quality-guidelines.md` requires built-in defaults cover all JRRP score ranges and runtime JSON remains optional.

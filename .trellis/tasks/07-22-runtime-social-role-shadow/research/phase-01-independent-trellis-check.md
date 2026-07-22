# Phase 01 独立 Trellis 审查：A4/A5 运行时 Shadow

## 审查目标与范围

本记录由独立 check agent 在未采用实现摘要作为结论的前提下完成。审查对象是
`d2209f7` 之后当前工作区中的 A4/A5 运行时 Shadow 变更，重点验证：

- 生产主动路由是否仍完全由原 `update_proactive_score()` 结果控制；
- Shadow 是否只有显式启用且群 ID 位于非空 allowlist 时才读取上下文；
- 候选窗口是否有界、按窗口匿名化且不把原始标识带入研究类型；
- A4 与 revised-role-only A5 是否在阈值 `16` 下共享同一 snapshot；
- admin、内存聚合和 Prometheus 是否只暴露内容安全的固定聚合字段；
- adapter、observer 和 metrics 失败是否 fail open；
- `participation.py` 的变化是否只是本阶段所需的最小只读接口，而非政策调参。

本审查没有触碰以下用户自有工作区路径：

```text
.trellis/tasks/07-13-implement-group-chat-prompt-evolution/task.json
.trellis/tasks/07-19-humanlike-group-chat-prompt-adaptation/
report.txt
tests/fixtures/language_mechanics_v4_development_mechanics.json
tests/fixtures/language_mechanics_v4_development_receipt.jsonl
```

## 独立读取的依据

审查完整读取了：

- 根 `AGENTS.md` 与 `.trellis/workflow.md`；
- 本任务 `check.jsonl` 的全部 8 条上下文；
- 本任务 PRD、task metadata 和实现研究记录；
- backend directory、logging、quality、error-handling 规范；
- cross-layer thinking guide；
- calibrated participation protocol 与论文创新备忘录；
- 当前完整 tracked diff、两个新源码/测试文件和运行时相关调用链。

## 数据流与单变量核验

当前实际数据流为：

```text
已通过 allowlist/dedup/command/direct 分类的非 direct 群消息
  -> 原 update_proactive_score()，得到唯一 production_result
  -> Shadow 显式 enable + allowlist 双门
  -> 最多 15 条 recent + 1 条 current，每条最多 300 字符
  -> 每窗口 p1..pN / bot speaker alias
  -> 单一 ParticipationSnapshot
  -> A4(threshold=16)
  -> A5(threshold=16, role=true, rejection=false,
        implicit_public_floor=true)
  -> 进程内固定聚合 + 无群标签 Prometheus

同一个 production_result 对象
  -> 原 handlers.proactive_action_for_non_direct_reply()
  -> 原 queue/generation/search/send 路径
```

本阶段改变的唯一研究变量是 revised immediate social-role resolution。近期拒绝固定
为 false，发送策略、阈值、语言生成、提示词、搜索和模型路由均未改变。

## 逐项核验结果

### 1. 生产主动路由保持不变：通过

`select_proactive_route_action()` 只调用一次 `update_proactive_score()`，保存为
`production_result`。Shadow 返回值被忽略，handler 收到的是该原始对象。成功、Shadow
抛错、metrics 回调抛错和禁用/非 allowlist 路径均不允许替换它。

回归测试还向 model、search 和 OneBot/send 入口安装失败探针；调用路由选择边界时这些
入口均未执行。

### 2. 显式 opt-in 与上下文读取门禁：通过（审查中修复一处）

默认 `PARTICIPATION_SHADOW_ENABLED=false`，默认 allowlist 为空；两者缺一时
`active=false`。运行时先调用 `allows()`，只有通过后才复制 recent context。

独立手工探针确认：

```text
PARTICIPATION_SHADOW_ENABLED=true
PARTICIPATION_SHADOW_ALLOWED_GROUP_IDS=246810
=> enabled=True, active=True, allowlisted_group_count=1
```

初审发现 allowlist 中出现 `0` 或负数时，通用 parser 会保留该整数，而严格 config
会在 import 时抛 `ValueError`，从而让整个 bridge 无法启动。该行为违反新增观察器不得
阻断既有服务的 fail-open 边界。修复仅在 runtime 环境适配层过滤非正整数；严格 typed
config 仍拒绝调用方直接构造的非法值。新增 fresh-import 回归证明
`0,-2,invalid,246810` 只留下一个有效 opt-in 群且不会阻断启动。

### 3. 匿名化、窗口和文本边界：通过

- adapter 最终构造最多 `15 recent + 1 current = 16` 个 turn；
- 每个文本先过滤控制字符，再截断为最多 300 字符；
- 当前消息已先写入 recent store，adapter 按 message identity 去重，缺少 identity 时只对
  最新同发送者同文本项使用回退去重；
- 原始 user ID 仅瞬时用于窗口内 alias map，在构造 `ParticipationTurn` 前转换为
  `p1..pN` 或 `bot`；group ID 不进入 CandidateInput、snapshot、observation 或聚合；
- observation、admin summary 和 metrics 均不包含消息、speaker alias、URL、ID 或异常文本。

当前 recent store 没有可信逐 turn 时间戳，因此 adapter 使用单调合成顺序时间。该限制
已在实现记录中披露，不能把该数据用于真实 inter-message gap 推断。

### 4. A4/A5 同 snapshot、阈值与 treatment：通过

动态 spy 证明：

- `build_snapshot()` 每个观察只调用一次；
- A4、A5 的 `snapshot` 参数是同一对象；
- 两臂都使用 `RiskPolicyConfig(threshold=16)`；
- A5 使用 `apply_role=true`、`apply_recent_rejection=false`；
- A5 resolver 使用 `implicit_public_floor=true`。

`participation.py` 只新增 `resolved_social_role()`：它对既有私有 resolver 做严格 typed、
只读转发，使 Shadow 能统计 treatment 实际解析出的 role。没有改变 phrase、权重、阈值、
优先级、reason 或任何 decision 规则。直接复制 resolver 或把 role 塞进 decision 都会扩大
重复政策/合同面，因此该最小公共读取接口有必要保留。既有 participation 模块测试全部通过。

### 5. 聚合、admin 与 metrics 隐私：通过

进程内聚合固定包含：observation/error、A4/A5 speak、四 agreement cells、与 production
的 alignment、五类 role、固定 reason、A5 silence/addition、reply-act/addressee
disagreement，以及 count/mean/max/cumulative latency buckets。

`/admin/state` 只加入 `participation_shadow` 聚合 section；路由本身继续使用已有 admin
认证。Prometheus 只使用固定低基数 labels，Shadow metrics 从不传 group ID，即使全局
metrics 配置允许其他指标显示 group label，也不会给 Shadow 增加 per-group series。

隐私测试把聊天 sentinel、URL、两个 user ID 和 group ID 注入 transient input，序列化后的
admin-style summary 与 Prometheus 文本均不含这些值。

### 6. Fail-open：通过（审查中修复一处）

候选构造、snapshot、decision、聚合和 observation callback 异常均只增加固定 error
counter，并返回同一 production object。runtime 外层另有第二层 catch，连
`allows()`/`record_error()` 本身异常也不能改变 handler 输入。

初审发现 adapter 第一次调用注入 monotonic clock 时位于 `try` 外，clock 抛错会直接离开
`observe()`；runtime 虽能兜底，但 adapter 自己声明的 every-path 返回合同不成立。修复把
首次 clock 调用移入异常边界，并新增回归：clock 抛含敏感文本的异常时仍返回原对象，只
增加一次固定 error count。

### 7. 外部能力与持久化：通过

`participation_shadow.py` 只导入标准库和纯 participation owner，不导入或调用模型、搜索、
OCR、OneBot、QQ、网络、文件系统持久化或 subprocess。状态仅存在于有锁的进程内固定
counter；`reset()` 可确定性清零。

### 8. 确定性回放：通过

两条完全虚构窗口得到：

| 字段 | 结果 |
|---|---:|
| observations | 2 |
| A4-silence/A5-speak | 1 |
| A4-speak/A5-silence | 1 |
| A5 additions | 1 |
| A5 silence interventions | 1 |
| helper roles | 1 |
| observer roles | 1 |

它只证明两种分歧方向能穿过真实 runtime adapter 并形成聚合，不证明 A5 在自然群聊中
更合适。

## 执行命令与结果

初始聚焦实现与相邻回归：

```bash
./venv/bin/python -m pytest \
  tests/test_participation_shadow.py \
  tests/test_metrics_module.py \
  tests/test_participation_module.py \
  tests/test_group_isolation_review.py \
  tests/test_admin_routes.py -q
```

修复前：`130 passed in 6.56s`。修复并增加两项回归后：

```text
131 passed in 6.90s
```

额外运行时相邻回归：

```bash
./venv/bin/python -m pytest \
  tests/test_proactive_speaking.py \
  tests/test_direct_reply_inflight.py \
  tests/test_runtime_independence.py \
  tests/test_runtime_stats_module.py -q
```

结果：`113 passed, 1 failed in 20.77s`；唯一失败为既有 package-wide
`subprocess` import 断言，见下节。

编译、Trellis 和 diff：

```bash
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
python3 ./.trellis/scripts/task.py validate 07-22-runtime-social-role-shadow
git diff --check
```

三项均通过；Trellis context 为 implement 10 条、check 8 条。

仓库全套：

```bash
GROUP_IDS=101,202 ./venv/bin/python -m pytest tests -q
```

精确结果：

```text
2766 passed, 1 skipped, 18 failed in 396.39s
```

## 全套 18 个失败的独立归因

没有一个失败命名、导入或执行 `participation_shadow.py`。17 个失败属于已存在的
language-mechanics 生命周期/来源证明通道：

- `language_mechanics_v2_selection` 3 项：测试仍要求 authorization locked，但当前源码已
  解锁；
- `language_mechanics_v2_selection_failure_result` 1 项：历史 Phase-16E 研究记录路径缺失；
- `language_mechanics_v3_context_publication` 1 项：测试仍要求 implementation not ready；
- `language_mechanics_v3_context_pure_study` 1 项：测试仍要求 implementation commit 为全零；
- `language_mechanics_v3_context_study` 3 项：测试期待已移除的 `_implementation_ready` 和
  `main` 旧 API；
- `language_mechanics_v3_fixture` 2 项：测试仍要求 implementation commit 全零/旧 locked
  failure precedence；
- `language_mechanics_v3_git_index` 4 项：测试仍要求全零/locked，而源码已固定并可运行；
- `language_mechanics_v3_study` 2 项：测试仍要求 locked，当前 fixed development reader
  已可运行。

第 18 项是 `tests/test_runtime_independence.py` 的全包静态断言：仓库现有其他研究模块仍
导入 `subprocess`。本次新 adapter、metrics/runtime diff 和测试均未新增 `subprocess`。

因此这 18 项与当前 Shadow diff 没有因果关联，但它们仍是仓库真实负面状态，不能把
本次结果写成“全套通过”。

## 已修复缺陷

1. runtime 环境适配过滤 Shadow allowlist 中的非正整数，防止新增配置使 bridge import
   失败；
2. observer 首次 monotonic 调用纳入 fail-open 边界，保证 adapter 自身在计时器失败时也
   返回原 production object；
3. 对以上两项新增确定性回归。

没有调整 participation phrase、resolver 规则、权重、阈值、fixture 或任何已打开研究
证据。

## 最终判定、限制与回滚

**独立判定：任务范围通过。** 当前实现满足 PRD 对默认关闭、显式 opt-in、同 snapshot
A4/A5、阈值 16、revised-role-only、聚合隐私、生产路由不变和 fail-open 的要求。

**仓库整体判定：非全绿。** 上述 18 个既有失败必须继续保留并在所属任务中处理，不能
由本任务改写或删除。

当前证据仍只有 authored replay，没有真实 opt-in observation、人工偏好或概率校准结果。
下一阶段不得直接让 A5 控制发送；应先收集足够显式 opt-in Shadow coverage，验证延迟和
零泄漏，并对两类分歧取得独立人工/政策判断。

回滚方式：设置 `PARTICIPATION_SHADOW_ENABLED=false` 或清空 allowlist 即停止任何 Shadow
上下文读取；`PARTICIPATION_SHADOW.reset()` 清除进程内聚合；回滚本任务提交即可完全移除
adapter 调用，无数据库、文件或 schema 迁移。

独立审查通过后的实现、测试、配置、架构文档与规范由主会话提交于：

```text
a18ef623ebf68f2e91674d7e3760bfdc32ec7a63
```

这是本阶段运行时变更的精确回滚点。随后写入该哈希的记录提交不改变运行时行为。

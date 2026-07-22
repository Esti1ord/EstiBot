# Phase 02 独立 Trellis 审查：固定 A5-speak 社会动作 Shadow

## 审查目标、范围与结论

本审查不采用实现摘要作为结论，而是从任务 PRD、`check.jsonl` 的 10 条上下文、
当前完整差异和实际调用链重新核验。本阶段唯一允许改变的研究变量是：在上游
revised-role-only A5 已经决定 `speak` 的窗口中，将现有 generic proactive
`ReplyBrief` 与 A5 已有 `reply_act/addressee` 投影后的结构化 brief 做 Shadow
比较。生产发送、prompt、模型、搜索、队列和语言实现不得改变。

**独立判定：任务范围通过，但仓库整体仍非全绿。** 实现满足默认关闭、串联
Phase-01 opt-in、复用同一 candidate/snapshot/A5、固定 A5-speak eligibility、
纯 `conversation_state` control、冻结投影、聚合隐私和生产 fail-open 要求。审查中
收紧了一处“技术问题”的字面语义，并增加四类缺失回归。全仓仍保留 18 个与本阶段
无关的既有失败，不能据此声称全仓通过。

本审查未修改或暂存既有用户工作区路径、`.agents/`、`.codex/`，也没有修改私有
`.env`、重启服务、启用真实群、采集真实聊天数据或生成第二条回复。

## 权威基线与实际数据流

Phase-01 运行时实现基线：

```text
a18ef623ebf68f2e91674d7e3760bfdc32ec7a63
```

Phase-01 记录锚点及本阶段当前 HEAD：

```text
3ba0688c7e8286bc3903c693c771a1c0f204b1dc
```

独立审查通过后的实现、测试、配置、文档、code-spec 和阶段记录由主会话提交于：

```text
98a979d135c26e54370a1a50a35e634835c0e62c
```

这是本阶段运行时变更的精确回滚点；随后写入该哈希的记录提交不改变运行时行为。

实际调用链为：

```text
现有 production proactive heuristic
  -> 原 production_result（唯一发送控制对象）
  -> Phase-01 群级 enabled + 非空 allowlist 门禁
  -> 单一 CandidateInput
  -> 单一 ParticipationSnapshot
  -> A4(threshold=16)
  -> revised-role-only A5(threshold=16, recent rejection=false)
  -> 同一个 candidate/snapshot/ParticipationShadowObservation 瞬时 callback
  -> Phase-02 独立 enabled + upstream_active 门禁
  -> 仅 A5-speak 构造 pure conversation_state control
  -> mode/addressee/stance/detail 冻结投影
  -> 固定进程内聚合 + 无群标签 Prometheus

原 production_result
  -> 原 handler / queue / prompt / model / search / send 路径
```

Phase-02 没有调用 `build_snapshot()` 或 `decide()`。动态 identity spy 证明 callback
收到的 candidate 是 Phase-01 构造的同一对象，snapshot 是 A4/A5 共用的同一对象，
`upstream.a5` 是第二次且唯一一次 A5 decision 的同一对象；每窗总计仍只有一次 snapshot
构造和 A4/A5 各一次 decision。

## 逐项要求核验

### 1. 聚焦 owner 与单变量边界：通过

投影表、brief 对照、role/action 诊断、聚合和计时全部位于
`qq_hermes_bridge/social_action_shadow.py`。`runtime.py` 只解析 gate、构造 observer、
连接 callback 并在 admin state 暴露 summary；没有在 runtime 或离线 study 中复制政策。

代码搜索显示新 owner 只由 runtime、metrics、测试和本任务文档引用，没有进入 prompt、
model、search、queue 或 send owner。

### 2. 固定 A5-speak eligibility 与上游对象精确复用：通过

- Phase-02 只接收 Phase-01 在聚合完成后发出的结构化 callback；
- callback 传递 exact candidate、shared snapshot 和完整 upstream observation；
- observer 验证 `upstream.a5.arm is A5_SOCIAL_ROLE`；
- `a5.speak=false` 时不构造 ConversationInput、control 或 treatment，只记录固定
  `a5_silence` eligibility 和有界延迟；
- `a5.speak=true` 才进入 control/treatment 比较；
- Phase-02 不存在第二个 participation snapshot、role resolver 或 A4/A5 decision。

`SocialActionShadowConfig.active` 必须同时满足自己的 `enabled` 与启动时冻结的
`upstream_active`。而 callback 本身只可能在 Phase-01 对当前群 `allows()` 通过后触发，
因此 Phase-02 不能扩大 Phase-01 群级 opt-in 范围。

### 3. 现有 pure conversation_state control：通过

control 从同一有界 candidate 和 shared snapshot 构造
`ConversationInput(route=PROACTIVE, proactive_candidate=true, insertion_point=true)`，然后
只调用 pure `conversation_state.resolve_reply()`。它保留当前 generic proactive mode，
不调用 runtime 的带日志 wrapper，因此不会新增逐窗 `conversation_state` 日志。

control 采用当前候选的分类 turn、quote/group addressing、callback continuity、活动人数和
近期 bot 次数。A5 已 speak 的硬门禁同时排除了 sensitive/hostile、重复 bot 参与、direct
pending、cooldown 等 control 会 silence 的主要窗口；若 control 仍异常或 silence，Phase-02
只增加固定 error counter，生产对象继续原路返回。

### 4. 冻结 mode/stance/detail 与 A5 addressee：通过（审查中收紧一处）

七个 mode 的 stance/detail 与 PRD 表完全一致；answer 仅在“技术且是问题”时使用
`short_explanation`，否则是 `one_sentence`。初始实现从 control classifier 只传
`is_technical`。正常上游中 A5 answer 本身已意味着 question，因此 authored replay 不会
暴露差异，但公共投影边界的字面合同仍不够严格。审查将它收紧为：

```text
is_question && is_technical
```

并增加“技术陈述不是技术问题”的回归。该修复没有改变 participation decision，也没有
触及 prompt 或生成。

treatment 的 addressee 直接使用 exact `a5.addressee`；新增回归覆盖
`current_sender/quoted_sender/group/unknown` 四个 typed 值，未引入第二套推断。

### 5. 非社会动作字段相等：通过

treatment 通过 `dataclasses.replace()` 只替换：

```text
mode, addressee, stance, detail
```

owner 在返回 treatment 前逐字段验证其余字段相等。测试同时核对所有 preserved fields，
因此 PRD 特别要求的以下六项以及完整 reasons 均保持相等：

```text
topic, fact_mode, continuity, social_risk, confidence, reasons
```

changed-field aggregate 只存 ReplyBrief 的固定字段名与计数，不存字段值或 topic 文本。

### 6. Role/action consistency 语义：通过，但仅是机械诊断

冻结诊断关系为：

| immediate role | 允许的 projected action |
|---|---|
| helper | answer |
| banter_peer | banter |
| companion | comfort |
| observer | 无 eligible action |
| unclear | acknowledge 或 proactive |

这不是 correctness 标签、偏好标签或质量 reward。已保留的 helper/proactive 负例来自现有
A5 结构：群体 help request 可以把 revised role 提升为 helper，但当前 `_reply_act_for()`
在没有 question/joke/vent/opinion 信号时仍给 proactive。把该例计为 inconsistent 是有用的
机械负证据，不能在本阶段通过调表或改 A5 隐藏。observer 若意外进入 eligible 窗口也应计
inconsistent，用于发现 speak 与角色门禁冲突，而不是把 observer 映射到一种发言动作。

因此本审查没有修改 role、reply-act、threshold 或 consistency 表。后续若要改变该语义，
必须作为新变量预注册，不能回写本阶段结果。

### 7. 聚合、admin、metrics 与隐私：通过

进程内 summary 只包含：enabled/active 固定状态、observation/error、eligibility、production
stratum、control/treatment mode 分布、固定字段变化计数、exact-match、role/action consistency
和有界 latency。对象、文本、topic 值、speaker alias、source/group/user/message ID、URL、
prompt、reply、exception detail 均不存储。

`/admin/state` 继续先走既有 admin authentication，再返回 aggregate summary。Prometheus
只接受固定 allowlist label；本阶段调用没有传 group label。内容与标识 sentinel 注入测试
证明 admin-style JSON 和 metrics 文本均不包含 transient 输入。恶意 enum/field 值只能降级
为固定 `unknown` 或被忽略，不能形成自由 label。

### 8. Fail-open：通过（审查中补充 aggregate failure 回归）

- projection/control/classification failure：只记录 Phase-02 error；
- first/second clock failure：只记录 error，latency 降为有界零值；
- aggregate `record()` failure：审查新增回归，observation 不落入部分 summary，固定 error
  增加一次；
- metrics/on_observation failure：aggregate observation 已保留，另增固定 error；
- structured callback 抛错或返回任意值：Phase-01 隔离 callback，仍返回 exact
  production_result；
- `record_error()` telemetry 自身失败：内部吞掉，不传播到生产路径；
- runtime 外层仍有第二层 try/catch，handler 始终获得原 production_result object。

测试在运行路由边界为 model、search 和 send 安装失败探针；它们均未被调用。恶意 callback
异常也没有改变对象 identity 或 `should_trigger`。

### 9. 外部能力、可见行为与持久化：通过

AST 检查得到新 owner 的导入只有标准库、`conversation_state`、`participation` 和
`participation_shadow`；`subprocess/requests/httpx/asyncio/socket/pathlib/os` 导入交集为空。
owner 不拥有 filesystem、network、model、prompt renderer、search、OCR、OneBot/QQ、queue
或 send capability，也不创建第二条语言生成路径。

所有状态是固定大小、进程本地、带锁 counter。新增 reset 回归在一次 eligible observation
和一次 error 后，验证所有 counter、mode、field、match、consistency 和 latency bucket
确定性归零。

## 回放结果与可主张边界

五窗 authored replay 仍得到：4 个 A5 speak、1 个 A5 silence；treatment 覆盖 answer、
banter、comfort 和 proactive；control 全为 generic proactive；protected field changes 为零。
其中 helper/proactive 产生 1 个 role/action inconsistency，按上述理由作为负面 mechanics
证据保留。

该结果只能证明结构化阶段能进入真实 runtime Shadow callback 并形成内容安全聚合。它不
估计真实窗口比例、自然语言质量、用户偏好或线上收益，也不授权 A5 控制发送。

## 命令与结果

审查前聚焦与相邻链路：

```bash
./venv/bin/python -m pytest \
  tests/test_social_action_shadow.py \
  tests/test_participation_shadow.py \
  tests/test_conversation_state_module.py \
  tests/test_metrics_module.py \
  tests/test_admin_routes.py \
  tests/test_proactive_speaking.py \
  tests/test_runtime_observability_privacy.py -q
```

结果：

```text
174 passed in 20.83s
```

运行时独立性与相邻组：

```bash
./venv/bin/python -m pytest \
  tests/test_runtime_independence.py \
  tests/test_runtime_stats_module.py \
  tests/test_direct_reply_inflight.py -q
```

结果：

```text
70 passed, 1 failed in 8.74s
```

唯一失败是全包静态扫描发现既有其他模块导入 `subprocess`；本阶段新 owner 没有该导入。

独立全仓运行：

```bash
./venv/bin/python -m pytest tests -q
```

结果：

```text
2782 passed, 1 skipped, 18 failed in 394.17s
```

18 个失败中，17 个属于既有 language-mechanics locked/anchor/API/缺失历史记录状态，1 个
是上述 package-wide subprocess 断言。精确失败项为：

```text
tests/test_language_mechanics_v2_selection.py::test_locked_constants_exact_gates_and_artifacts_absent
tests/test_language_mechanics_v2_selection.py::test_locked_preflight_fails_before_head_output_or_research
tests/test_language_mechanics_v2_selection.py::test_exact_execute_is_locked_before_head_or_artifact_probe
tests/test_language_mechanics_v2_selection_failure_result.py::test_recorded_real_index_diagnosis_arithmetic_only
tests/test_language_mechanics_v3_context_publication.py::test_protocol_constants_public_api_and_fixed_entry_locked
tests/test_language_mechanics_v3_context_pure_study.py::test_capability_correction_and_spent_source_are_pinned
tests/test_language_mechanics_v3_context_study.py::test_protocol_constants_and_fixed_loader_are_locked
tests/test_language_mechanics_v3_context_study.py::test_external_source_label_is_exact_and_round_tripped
tests/test_language_mechanics_v3_context_study.py::test_static_owner_has_no_future_fixture_or_runtime_capability
tests/test_language_mechanics_v3_fixture.py::test_protocol_constants_public_api_static_ownership_and_fixed_absence
tests/test_language_mechanics_v3_fixture.py::test_cli_shape_is_exact_content_free_and_inert_while_unpinned
tests/test_language_mechanics_v3_git_index.py::test_protocol_constants_locked_identity_and_exact_orders
tests/test_language_mechanics_v3_git_index.py::test_locked_conformance_checks_source_then_anchor
tests/test_language_mechanics_v3_git_index.py::test_cli_import_default_help_invalid_and_locked_are_inert
tests/test_language_mechanics_v3_git_index.py::test_independent_contract_branch_evidence_is_complete
tests/test_language_mechanics_v3_study.py::test_protocol_constants_public_api_and_locked_filesystem_entry
tests/test_language_mechanics_v3_study.py::test_cli_invalid_and_locked_valid_shape_do_not_reach_fixed_files
tests/test_runtime_independence.py::test_runtime_has_no_hermes_process_or_session_access
```

全仓运行后，独立审查只做了上文的 technical-question 收紧和测试增强；按主会话要求没有
再次运行耗时全仓，而是运行最终聚焦与相邻验证：

```bash
./venv/bin/python -m pytest \
  tests/test_social_action_shadow.py \
  tests/test_participation_shadow.py \
  tests/test_conversation_state_module.py \
  tests/test_metrics_module.py -q
```

结果：

```text
97 passed in 0.98s
```

最终相邻验证：

```bash
./venv/bin/python -m pytest \
  tests/test_social_action_shadow.py \
  tests/test_participation_shadow.py \
  tests/test_conversation_state_module.py \
  tests/test_metrics_module.py \
  tests/test_admin_routes.py \
  tests/test_proactive_speaking.py \
  tests/test_runtime_observability_privacy.py -q
```

结果：

```text
180 passed in 19.10s
```

最终测试文件共收集 `21` 个本阶段 authored tests。额外质量检查：

```bash
./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py
git diff --check
python3 ./.trellis/scripts/task.py validate 07-23-runtime-social-action-shadow
```

三项均通过；Trellis context 为 implement 12 条、check 10 条。

## 限制、回滚与下一门禁

- 本阶段仍只有 authored replay，没有真实 opt-in coverage、真实延迟分布或人工判断；
- role/action consistency 是机械诊断，不能解释成用户偏好或自然度；
- treatment 没有渲染 prompt，也没有生成语言，因此不能主张回复更自然；
- 全仓 18 个既有失败必须原样保留并由所属任务处理；
- 环境 gate 在启动时读取，运营启停仍需既有受控重启流程，但本任务未执行该流程。

立即运营回滚是设置 `SOCIAL_ACTION_SHADOW_ENABLED=false`；这只停用 Phase-02，不改变
Phase-01 participation Shadow。源码回滚应只回退未来的本任务实现提交，不得触碰用户
自有 dirty paths 或既有负面证据。

下一阶段只有在本实现形成审查后的可回滚提交后，才可把 participation 与 social action
全部冻结，单独比较语言 realization。后续仍必须保持 treatment 不发送，并在任何可见上线
前取得独立治理的人类证据；本阶段不授权 A5 routing 或 treatment generation。

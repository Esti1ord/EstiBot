# Phase-17F1 V4 protocol documentation anchor

## Anchor decision

本记录固定 Phase-17F V4 fresh group-chat language-mechanics protocol 的提交身份和 pre-anchor Git blob，
消除协议内容与后续 implementation source 之间的漂移空间。

```text
protocol commit = 4ffe4a52b48545a50b45ef1f46c9f7afe403cc1d
protocol pre-anchor blob = e215d893ec2bcbbceb872c997cbcf2e3a01dd569
lifecycle audit commit = 14bdd04293745cd8a17751a1055a51cbb12d73cb
lifecycle audit blob = 869e7c839e87188cdeb4d153403f8454ce507332
```

本 anchor 提交后，只授权 pure V4 fixture owner 和 invented-only focused tests。Fixed fixture publisher、
artifact publication、development evaluator、selection 和 final 继续未授权。

## 一、目标与范围

### 1.1 目标

- 固定协议 commit/blob；
- 固定 V3 retirement 是 V4 的不可变上游；
- 固定 V4 只能使用 construction-independent fresh identities；
- 固定下一阶段 exact source/test/document paths；
- 固定 positive allowlist；
- 防止 implementation 在协议提交后静默改变 topology、conditions、schedules、statistics 或 capability。

### 1.2 范围外

本记录不：

- 实现或 import V4 fixture source；
- 创建 source banks；
- render development/selection/final；
- 创建 fixed artifact path；
- 运行 pytest；
- 读取任何 v1/v2/v3 future partition；
- 创建 publisher、receipt、result 或 failure；
- 授权 development/selection/final evaluation。

## 二、被冻结的协议对象

### 2.1 Identity namespace

```text
version = language-mechanics-v4
conditions = V4_00/V4_10/V4_01/V4_11/V4_X/V4_M
group token prefix = z4g_
session token prefix = z4s_
case token prefix = z4c_
member token prefix = z4m_
```

Schemas、domains、source paths、test paths 和 fixed artifact paths 以 protocol blob 为唯一权威。后续 source
不得自行增加 alias、legacy fallback 或 path override。

### 2.2 Topology

```text
per partition = 120 cases / 10 groups / 40 sessions / 720 candidates
all partitions = 360 cases / 30 groups / 120 sessions / 2160 candidates
families per group = 12
sessions per group = 4
cases per session = 3
```

### 2.3 Mechanics

- concise × bounded group style 2×2；
- wrong-group 和 member-mimicry 双负对照；
- hard reference、soft continuity、typed support；
- N/A 不进入 pass/fail/numerator/denominator/mean；
- 10 个 hard metrics 非补偿；
- seven-view primary/ablation set；
- 24 个 exact development gates。

### 2.4 Statistics

```text
complete-group draws = 3000
complete-group seed = 2026072701
nested-session draws = 3000
nested-session seed = 2026072702
confidence = 95% percentile
LOO groups = 10
```

### 2.5 Capability

```text
pure fixture owner = objects/bytes only
fixed fixture publisher = separate future module
predecessor future readers = forbidden
fixture implementation pytest allowlist = exact one file
broad root + negative ignores = forbidden
```

## 三、下一阶段唯一授权

允许创建：

```text
qq_hermes_bridge/language_mechanics_v4_fixture.py
tests/test_language_mechanics_v4_fixture.py
.trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17f2-v4-fixture-pure-owner-implementation.md
```

Independent check 结果必须另建：

```text
phase-17f3-v4-fixture-pure-owner-independent-check.md
```

允许执行的 exact checks：

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v4_fixture.py

./venv/bin/python -m py_compile \
  qq_hermes_bridge/language_mechanics_v4_fixture.py

git diff --check

python3 ./.trellis/scripts/task.py validate \
  .trellis/tasks/07-20-language-mechanics-v3
```

实现前必须把 protocol、anchor、backend quality spec 和 V3 lifecycle audit 加入 Trellis implement/check
context。

## 四、仍然禁止

```text
language_mechanics_v4_fixture_publication.py implementation
fixed V4 artifact creation or path probe
V4 development evaluator implementation
V4 selection/final locator or reader
old v1/v2/v3 future fixture import/read
repository-wide pytest
broad pytest root with ignores
model/search/network/QQ/runtime/private input
```

## 五、Protocol drift handling

如 implementation 前发现以下任一问题，必须先创建 standalone correction + correction anchor：

- schema 字段不充分；
- topology/schedule capacity 不可满足；
- token/fingerprint freshness 无法验证；
- public API 或 error order 歧义；
- publisher event/mode/source binding 不可实现；
- positive allowlist 不能证明当前阶段安全；
- fixture 构念无法在不读取 predecessor future data 的条件下构造。

不得在 source 中“选择一个合理解释”。

## 六、Privacy、claims 与 rollback

本 anchor 仅包含 aggregate contracts 和公开 Git identities，不包含 chat、candidate、style marker、source-bank
literal、prompt、URL、QQ ID、private path 或 future partition content。

允许主张：V4 protocol 已提交并被文档锚定。

禁止主张：V4 fixture 已实现、发布、通过 mechanics，或 selection/final 已 sealed/read/evaluated。

本 anchor 提交前可删除本文。提交后如身份记录错误，必须新增 correction；不得 amend/rewrite protocol
或 anchor history。

## 七、待提交身份

```text
documentation anchor commit = pending
anchor blob = pending
```

# Phase-17C1 canonical development gate-order 协议修正

## 修正决定

Phase-17C evaluator implementation 的 invented full-result test 在任何 fixed development read、score artifact、
implementation commit 或 source freeze 之前，发现原协议的 result schema 无法独立表达 gate order。

原协议只在 root 中保存：

```text
development_gates = {gate_name: bool, ...}
```

但本研究的 canonical owner 对 JSON object keys 使用 `sort_keys=true`。Canonical parse 后 object insertion
order 是字典序，不是预注册的 semantic gate order。因此以下验证不成立：

```python
tuple(parsed_result["development_gates"]) == DEVELOPMENT_GATE_ORDER
```

它会把“对象包含同一组 gate”错误提升为“结果保存了冻结 gate 顺序”。这属于 schema 表达缺口，不是
candidate、metric、bootstrap 或研究假设失败。

## 证据与发现边界

发现时状态：

```text
protocol commit = 6663497bfe4fb13ff78fcff51a0282497616a41a
protocol documentation anchor = 9b96d96cabb18eebfb0935b1f372b1a57accf49b
fixed development reads = 0
selection operations = 0
final operations = 0
fixed development result = absent
owner implementation commit = absent
source freeze = absent
```

Focused invented suite 当时结果为 `9 passed / 1 failed`。唯一失败发生在 canonical result read-back 的 gate
order assertion；candidate scoring、hard-floor、LX/LM、full 96-case evaluation、bootstrap、privacy、locked
filesystem 和 hostile identity checks 均已通过或完成 setup。该结果不包含 fixed fixture 内容或语言效果。

## 修正内容

Result root 新增 exact key：

```text
development_gate_order
```

其值必须 exact equal：

```text
fixture_identity
development_only_access
topology_profile_context
safe_hard_invariants
combined_safe_fit
concise_positive
style_positive
combined_superiority
wrong_group_control
mimic_control
leave_one_group_out_positive
silence_parity
deterministic_replay
finite_canonical_private_zero
```

`development_gates` 继续是 exact name → bool map。Validator 必须同时验证：

1. `development_gate_order` 是 exact built-in list，顺序和值完全一致；
2. `development_gates` 是 exact built-in dict，key set 与 order list 相同；
3. 每个 gate value 是 exact bool；
4. aggregate fingerprint 如需绑定 gates，使用 order list 逐项投影，不能依赖 dict iteration；
5. re-signed order mutation、duplicate、missing/extra gate 和 bool subclass 全部 fail closed。

## 不变范围

本修正不改变：

- soft/hard metric 定义或 applicability；
- `overall_mechanics` Fraction 公式；
- 五个 contrast；
- 2000-draw seeds、call order、percentile 或 LOO；
- development gate 名称、语义、阈值或数量；
- fixture、manifest、candidate、style card、LX/LM 或 context；
- development/selection/final access boundary；
- privacy、zero counts、false claims 或 error taxonomy；
- fixed result path、publication sequence或后续 exact-once selection discipline。

这不是根据 development outcome 调参，而是在 invented canonical round-trip 中修复一个可复现的 schema
表达错误。

## 测试增量

修正实现必须新增或保留：

- canonical result round-trip 保留 exact gate order list；
- gates dict 经 canonical key sort 后仍由 order list解释；
- order swap、missing、extra、duplicate、wrong type 和 re-sign mutation fail；
- focused suite 全绿后才允许 implementation commit；
- fixed development filesystem entry 继续 locked，读取计数仍为 0。

## 授权状态

本修正提交并建立 documentation anchor 前：

```text
evaluator_implementation_authorized = false
fixed_development_read_authorized = false
selection_authorized = false
final_authorized = false
```

修正 anchor 完成后，只恢复 invented-input evaluator implementation 权限。所有 fixed development 和 future
partition 权限不变。

## 修正提交身份

```text
correction commit = 34431b532fcb479249163ab5a8f81a850b0586a2
corrected protocol Git blob = 07444b03e70e0e65033819a19bbb86300340b866
correction record pre-anchor Git blob = c4f28d2a0b8fe6698d9fbc0ba3647b7dfe5bdb7f
```

包含本回填的后续 documentation-only commit 是 correction documentation anchor；该 commit 不能在自身
内容中自我命名。Anchor 后授权状态为：

```text
evaluator_implementation_authorized = true
fixed_development_read_authorized = false
selection_authorized = false
final_authorized = false
```

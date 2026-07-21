# Phase-17F1B V4 authoring-schedule correction anchor

## Anchor decision

本记录固定 V4 authoring schedule correction：

```text
correction commit = 3fc5b119688a5091c132d3576eeca3546f7cdccb
correction pre-anchor blob = ae79e775ce09ae25987db0be3a36c867b362e3ad
protocol commit = 4ffe4a52b48545a50b45ef1f46c9f7afe403cc1d
protocol blob = e215d893ec2bcbbceb872c997cbcf2e3a01dd569
protocol anchor commit = 116eeacbf337356ea85bd632a12c90ebc1a87566
protocol anchor blob = f2c5976b3bae70e8ca64f05a0eb8b08b2065f4ea
```

本 anchor 提交后，V4 pure fixture owner implementation 获得授权。Publisher、fixed artifacts、development
evaluator、selection 和 final 仍未授权。

## 一、被冻结的 implementation constants

```text
AUTHORING_SEED = 2026072801
RANK_DOMAIN = language-mechanics-v4|authoring-v1
partition codes = d/s/f
canonical ordinals = group*12 + family
```

Silence groups：

```text
development = 0,3,6,9
selection = 1,4,7,9
final = 2,5,6,8
```

Confidence groups：

```text
development high/medium/low = 0,3,6,9 / 1,4,7 / 2,5,8
selection high/medium/low = 1,4,7 / 0,3,6,9 / 2,5,8
final high/medium/low = 0,2,5,8 / 1,4,7,9 / 3,6
```

Style allocation：hard 从 high capacity、medium 从剩余 capacity>=2、easy 取剩余；每层按 SHA-256 rank。

## 二、Freshness witness binding

Fixture owner 必须把以下 correction identities 写入 manifest freshness witness constants：

```text
correction_commit = 3fc5b119688a5091c132d3576eeca3546f7cdccb
correction_blob = ae79e775ce09ae25987db0be3a36c867b362e3ad
correction_anchor_commit = <this anchor commit after submission>
```

因为 anchor commit 不能在自身内容中自引用，fixture implementation 在本 anchor 提交后固定实际 anchor
commit。不得修改 correction 文档来回填。

## 三、下一阶段 exact paths

```text
qq_hermes_bridge/language_mechanics_v4_fixture.py
tests/test_language_mechanics_v4_fixture.py
.trellis/tasks/07-20-language-mechanics-v3/research/
  phase-17f2-v4-fixture-pure-owner-implementation.md
```

Implementation public API、schemas、domains、topology、conditions、source-bank rules、error order 和 tests 由
protocol + correction 共同约束。

## 四、Positive allowlist

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v4_fixture.py

./venv/bin/python -m py_compile \
  qq_hermes_bridge/language_mechanics_v4_fixture.py

git diff --check

python3 ./.trellis/scripts/task.py validate \
  .trellis/tasks/07-20-language-mechanics-v3
```

严禁 broad pytest root、fixture artifact reader、old future reader、publisher 或 tracked CLI。

## 五、Stopping rules

Implementation 前如发现 correction 仍无法确定 schedule 或 capacity，创建新的 correction；不得在 source
中自行选择。

Implementation tests 若暴露 protocol 构念冲突，停止 source work并先修协议。普通代码缺陷可在 source
freeze 前修复，但每个 materially distinct failure 需要独立记录。

## 六、Privacy and claims

本 anchor 不包含 source-bank literals、candidate、turn、style marker、prompt、URL、QQ ID、private path 或
future artifact content。

允许主张：protocol/correction 已冻结并授权 pure implementation。

禁止主张：V4 fixture 已构造/发布、mechanics 已通过、selection/final 已 sealed/read/evaluated。

## 七、待提交身份

```text
correction anchor commit = pending
anchor blob = pending
```

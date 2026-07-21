# Phase-17F4 V4 fixture implementation documentation anchor

## Anchor decision

本记录固定已提交 V4 pure fixture owner、focused test、实现记录、两份失败记录和 independent check 的
Git identities：

```text
implementation commit = b2603727dd976a543af5a23e3c5b6492d2968b4d
owner blob = d10f9f5d1ae003803ae9641a6a5917b55ac957f8
test blob = 7e3d822c72b81519caac9abaf0e8e20bbe981105
implementation record blob = 281f293b0b16f0645e98025af27d05738a910327
Phase-17F2A failure blob = 9ed8c3b49ee8e608913feeedef7c7d8f37b339a8
Phase-17F2B failure blob = ff6cc4813b994d76612fedc420d7aca7cc32e0c5
independent-check commit = 411ce057a3ffd40ebe5717c18c9d6e7dc8c78fc6
independent-check blob = c18333c98d60c8eae751c2e050412fa9ae20411f
```

Pure implementation validity 保留：

```text
focused tests = 20 / 20
topology = 360 cases / 30 groups / 120 sessions / 2160 candidates
predecessor future capability = 0
fixed artifact capability = 0
publisher capability = 0
```

## 一、授权范围

本 anchor 只授权审查 constants-only source-freeze 是否可实现。它不直接授权修改 source、实现 publisher、
创建 fixed artifact、运行 publication 或启动 development evaluator。

## 二、Implementation identity binding

后续任何实现版本若声称复用本 owner，必须同时固定：

- exact implementation commit；
- exact owner blob；
- exact test blob；
- exact implementation record blob；
- exact independent-check commit/blob；
- protocol/correction/anchor identities；
- V3 retirement audit identity。

只固定 commit 而不固定 blob/test/check 不足以进入 source freeze。

## 三、Source-freeze feasibility finding

Protocol 要求：

```text
constants-only freeze fixes implementation commit/blob/test/anchor
FIXED_PUBLICATION_AUTHORIZED remains false
```

但 committed owner `d10f9f5...` 当前没有以下预留常量：

```text
FIXTURE_IMPLEMENTATION_COMMIT
FIXTURE_IMPLEMENTATION_OWNER_GIT_BLOB
FIXTURE_IMPLEMENTATION_TEST_GIT_BLOB
FIXTURE_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
FIXED_PUBLICATION_AUTHORIZED
```

因此无法从当前 commit 直接产生“只替换常量值”的 source-freeze。若直接新增这些字段并称为
constants-only，会错误描述 Git diff 和证据顺序。

## 四、Required correction

下一步必须先创建 standalone protocol correction，决定：

1. placeholder constants 的 exact names/order/defaults；
2. 它们是否进入 `VerifiedUpstreamContract`、manifest upstream identities 和 public tests；
3. pre-freeze bytes rendering 是否允许 zero placeholders；
4. freeze 后哪些 bytes 必然变化；
5. publisher 如何验证 pure owner freeze identity；
6. source-freeze exact diff 和 positive allowlist。

Correction + anchor 提交前不得修改 source。

## 五、禁止的捷径

- 在 publisher 中只硬编码 `b260372` 而不修改/冻结 owner；
- 把新常量字段加入 source 后仍称为 constants-only freeze；
- 使用 environment、Git HEAD 或 runtime lookup 替代 frozen constants；
- 让 pure owner读取自己的源码、Git index 或 repository；
- 以 independent check 20/20 直接授权 fixed publication；
- 删除或覆盖 Phase-17F2A/2B failures。

## 六、Privacy and worktree boundary

本 anchor 不读取 fixed fixtures 或 predecessor future data。当前工作区存在用户新增的 chat archive、README、
runtime 和环境示例改动；这些路径与本研究无关，不纳入任何研究提交。

## 七、下一门禁

只授权创建：

```text
phase-17f4a-v4-source-freeze-placeholder-protocol-correction.md
phase-17f4b-v4-source-freeze-placeholder-correction-anchor.md
```

```text
implementation anchor commit = pending
anchor blob = pending
source freeze authorized = false
publisher authorized = false
fixed publication authorized = false
```

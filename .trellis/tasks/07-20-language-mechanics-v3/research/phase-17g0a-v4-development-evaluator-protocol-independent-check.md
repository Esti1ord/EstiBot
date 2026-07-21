# Phase-17G0A V4 development evaluator protocol independent check

## Check goal、scope 与 baseline

本 check 在任何 V4 development evaluator source/test、fixed-input read或 publication之前，独立审查
Phase-17G protocol是否唯一冻结 Phase-17F/Phase-17F9要求的 pure evaluator、typed mechanics、消融、统计、
24 gates、future sealing与 commit sequence。

Baseline：

```text
Phase-17F protocol commit = 4ffe4a52b48545a50b45ef1f46c9f7afe403cc1d
Phase-17F fixture evidence commit = adbd614a90b278ce9d964eb5c8a675dd72da953f
Phase-17F9 lifecycle audit commit = ea739284c633dc220056892601feabc54a981edf
Phase-17G protocol commit = pending
evaluator implementation authorized = false
fixed development read/execution authorized = false
future partition access authorized = false
```

Scope只含三个 named Phase-17G documents、Phase-17F protocol、Phase-17F9 audit和必要的 frozen pure-owner schema
source excerpts。没有打开、stat、读取、hash或 decode fixed future artifacts；没有运行 publisher、historical
artifact regression、pytest、fixture renderer或任何 future reader。

## Material findings and corrections

### 1. General Git metadata 与 executable capability混淆

原协议以 session-wide措辞声称 future path/stat zero，但 authoring session已有 broad `git status` metadata
event。修正为 Phase-17G0 disclosure，并明确 shell metadata不等于 evaluator code capability，也不能被未来
result counter覆盖。

### 2. Pure payload API 与 official bytes admission未分层

原协议没有冻结两个 APIs的 exact signatures，也会让 invented payload tests与 literal fixed identity admission
互相冲突。修正后 payload API只产 mechanics-only evaluation；bytes API才验证 literal identities、binding、
source、canonical replay并形成可发布 result。Result validator必须重新接收 actual input bytes。

### 3. Manifest future metadata可能进入 result

原 `protocol_identities/fixture_identities/input_identities/inventory_digests` 没有 exact shapes，manifest
三分区 digests也可能被整体 echo。修正后只投影 `partitions["development"]`，held-out slots保持 opaque，result
source-bank/inventory全部从 actual development重算。

### 4. Style-off 与 V4_X overall语义不唯一

修正后 style-off speaking candidate的 `bounded_style_fit=0` 是 applicable treatment baseline并进入 overall，
空 style source的 hard value为 1；V4_X soft仍计算，但唯一 expected style-source hard failure把 overall强制为
0。Typed support继续完全不进入 overall。

### 5. A0～A6 availability algebra不完整

新增 exact available/unavailable envelope、四个 fixed unavailable reasons、A4 sentinel-only semantics及 A5/A6
removed-control rules。A2/A3复用 A1同一 group/session draw fingerprints，只能 occurrence展开后过滤完整 cases。

### 6. Gate thresholds可能被 silent strengthening

修正后第十节列出的 conjuncts是完整 24-gate thresholds：nested sensitivity、interaction、A2 interval/LOO和
A3 negative controls只报告，不得暗中成为 gate。

### 7. Ordinary source/test vocabulary泄露 future roles

原 zero-count/false-claim/test matrix会迫使 source/tests保存真实 future role literals。修正为 generic
`future_partition_*` counters、一个 aggregate future false claim和 invented `heldout_probe`；真实 forbidden
literals只由 source/test之外的 checker持有。

### 8. Receipt/failure validation与 event details未唯一冻结

新增 success和三种 terminal failure exact order、各 event exact details、cumulative operation counts、actual
result/failure bytes binding，以及 partial receipt不能伪装 terminal evidence的规则。Failure artifact不再声称
记录创建/提交自身失败的 stage。

### 9. Phase-17F test-path omission

确认 `tests/test_language_mechanics_v4_development_publication.py` 是显式 protocol supplement，只补齐 focused
publisher test capability，不改变 treatment、metrics、gates、seeds、fixture或 future sealing。

## Privacy、安全、observability 与 rollback

- 全部审查只处理 schema、aggregate contract、commit/blob identity和能力拓扑；
- 不记录 fixture text/tokens、raw chat、QQ identifiers、URLs、prompts、secrets或 private paths；
- protocol尚未提交，因此上述 corrections可直接进入同一 protocol commit；提交后任何新 material ambiguity
  必须使用 standalone correction + anchor；
- evaluator/publisher/fixed execution仍未授权，因而本 check不产生 mechanics result或 effect claim。

## Named checks and result

最终执行：

```text
git diff --check -- <exact three Phase-17G document paths>
git diff --no-index --check /dev/null <each exact untracked Phase-17G document>
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
named rg consistency assertions over Phase-17F, Phase-17F9 and exact Phase-17G docs
```

Result：

```text
named whitespace checks = pass (3 / 3 documents)
Trellis implement/check context validation = pass (90 / 90, 90 / 90)
Phase-17F/Phase-17F9/Phase-17G identity, schema, A0-A6, 24-gate and test-path assertions = pass
pytest/import/publisher/historical artifact regression/fixed future read = not run, as required
```

## Gate decision and next phase

在 named checks通过且三份文档同一 commit后，Phase-17G protocol可进入 separate documentation-anchor phase。
本 check不授权 evaluator implementation；只有后续 anchor commit才授权 invented-input pure evaluator work。

```text
independent check = passed
check commit = pending
check Git blob = pending
```

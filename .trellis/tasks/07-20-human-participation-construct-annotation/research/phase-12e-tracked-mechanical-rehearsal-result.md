# Phase-12E 唯一 tracked 虚构机械消融演练结果

## 阶段定位

本阶段固化 Phase-12C 协议和 Phase-12D 实现所允许的唯一一次 tracked mechanical
rehearsal。结果回答的唯一问题是：Phase-12B 离线标注统计工具，能否在同一套完全虚构、
机械生成的拓扑上，按预注册方向区分一致评分、相邻分歧、极端分歧、typed missing 和
资格排除五类人为扰动。

本阶段不是 human annotation pilot，不是 ontology validity 研究，不是 participant
experience、social harm、preference、trust 或真实群聊证据，也不授权真人招募、真实数据
收集、runtime、shadow 或 online deployment。所有结果继续标记为
`invented_mechanical_test_only`；`human_evidence_available`、`human_study_executed` 和
`pilot_advancement_authorized` 均固定为 `false`。

上游冻结与实现锚点：

- Phase-12A protocol freeze：`04368229c2bc9b8aa4cc718b890bc4eec3659f37`；
- Phase-12B implementation：`1d0d023ddd52b9b5b4c35b8210f10ac0e3d3fe4e`；
- Phase-12C rehearsal protocol：`89a0f9364c80d094c82c55cfa1e9f49ceb6c5bcb`；
- Phase-12D implementation：`413660c02c5f9a58a60567c755fe8c50ef31b4f5`；
- Phase-12D documentation anchor / tracked source HEAD：
  `f96967e75ee9f294b9472835f0f9919cb29ced5b`。

本记录只读取并固定已经生成的 aggregate artifact。结果固化、回归和本记录尚待后续
evidence commit；在该提交可用前，rollback anchor 仍是 source HEAD `f96967e...`，结果
artifact 可按本记录中的完整 hash 独立核对。

## 阶段目标、假设与范围

### 目标

1. 保留唯一 tracked command 的完整执行身份、exit、status、source 和 output path；
2. 固定 aggregate artifact 的完整 bytes、SHA-256、signature、mode 和 size；
3. 固定 M0～M4 的完整 counts、primary ordinal metrics、gate pattern 和 bootstrap settings；
4. 固定 8 个跨条件 directional gates；
5. 增加只读 regression，只读取 aggregate result，不调用 tracked runner、CLI 或真实输入；
6. 明确该结果只验证 measurement tooling sensitivity，不验证真人 ontology 或构念效度。

### 预注册假设

- H12E-1：M0 的 observed agreement、ordinal alpha 与 pairwise QWK 都为 1；
- H12E-2：M1 三项 agreement 指标均低于 M0；
- H12E-3：M2 的 ordinal alpha 和 QWK 不高于 M1；
- H12E-4：M3 恰有 `12/72` typed missing，只使 missingness gate 失败；
- H12E-5：M4 保留 72 个 raw submissions，排除 24 个，eligible 48 个，只使 completion
  和 minimum-rater gates 失败；
- H12E-6：五个条件 replay、aggregate privacy 和 zero-call 均通过；
- H12E-7：8/8 cross-condition gates 均通过，同时不产生 human evidence 或 self-report。

### 不在范围

- 不重新运行 rehearsal CLI、runner 或第二次 tracked attempt；
- 不读取真实 annotation export、stimulus、`.env`、日志、数据库、`report.txt` 或运行数据；
- 不访问网络、模型、搜索、QQ、OCR、OneBot 或 runtime；
- 不修改 Phase-12C condition、label map、threshold、seed、gate 或统计公式；
- 不据此推进真人 pilot、selection、untouched evaluation 或生产部署。

## 唯一 tracked 执行

唯一执行命令为：

```bash
./venv/bin/python -m qq_hermes_bridge.human_participation_annotation_rehearsal \
  --execute \
  --source-commit f96967e75ee9f294b9472835f0f9919cb29ced5b \
  --output tests/fixtures/human_participation_annotation_mechanical_rehearsal_result.json
```

执行结果：

- exit：`0`；
- status：`mechanical_directional_rehearsal_passed`；
- `tracked_rehearsal_executed=true`；
- source HEAD：`f96967e75ee9f294b9472835f0f9919cb29ced5b`；
- output：
  `tests/fixtures/human_participation_annotation_mechanical_rehearsal_result.json`；
- output mode：`0600`；
- output size：`22363` bytes；
- complete result SHA-256：
  `1a470a6d8bfc2e44266767e3ef0e0b435b2c0396a84e444c94f317447d9548fc`；
- replay signature：
  `456a3298a070396bf1a77662722f6f032b244c18df425f20c99ce3339d750e83`；
- directional gates：`8/8` passed；
- human evidence / human study / pilot authorization：全部 `false`；
- participant self-report fabrication、external、runtime import/call、network、model、search、
  QQ calls：全部 `0`。

该命令已经执行一次，禁止为了获得不同结果而修改条件后重跑，也禁止在回归中重新调用。

## 固定拓扑与共同 manifest

每个 condition 仍使用同一个冻结 invented topology：

- 24 evaluation units；
- 6 qualification units；
- 6 complete groups；
- 12 group-nested sessions；
- 3 annotators；
- 72 raw submitted evaluation ratings；
- qualification units 不进入 agreement metrics；
- participant self-report 全部为 `not_collected`；
- 无 text、URL、QQ、prompt、reply、token assignment 或 identity mapping 输出。

所有 condition 共享：

- bootstrap samples：`500`；
- confidence：`0.95`；
- complete-group seed：`20260901`；
- hierarchical nested-session seed：`20260902`；
- fixed draws reused across metrics：`true`；
- unit atomic with all eligible rater labels：`true`；
- alpha threshold：`0.67`；
- missingness threshold：`0.15`；
- completion threshold：`0.80`；
- planned/minimum valid raters：`3/3`。

## 条件结果与消融数据

### 总览

| 条件 | observed agreement | ordinal alpha | QWK mean | missing | nonmissing | eligible/raw | completion | min raters | 失败 gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| M0 unanimous | 1.000000 | 1.000000 | 1.000000 | 0 | 72 | 72/72 | 1.000000 | 3 | 无 |
| M1 adjacent | 0.333333 | 0.7708999289 | 0.7362637363 | 0 | 72 | 72/72 | 1.000000 | 3 | 无 |
| M2 extreme | 0.472222 | -0.3148891485 | -0.3285198556 | 0 | 72 | 72/72 | 1.000000 | 3 | alpha |
| M3 typed missing | 1.000000 | 1.000000 | 1.000000 | 12 | 60 | 72/72 | 1.000000 | 3 | missingness |
| M4 qualification exclusion | 1.000000 | 1.000000 | 1.000000 | 0 | 48 | 48/72 | 0.666667 | 2 | completion + min-rater |

### M0 clean unanimous

- condition result SHA-256：
  `325b2fb1451fc8a4cbf809815fcd90771344dc1e6a216374e7cfb855fe24300f`；
- nested signature：
  `620981b47aa8e5afc4c4302fb984661463d61e824f42d967cc81feae4a9afd02`；
- distribution：`[15,15,15,15,12]`；
- comparable pairs：`72`；
- 9/9 individual mechanical gates pass；
- complete-group 与 nested-session 四项 bootstrap intervals 均为对应点值：agreement、alpha、
  QWK 为 `[1,1]`，missingness 为 `[0,0]`。

### M1 adjacent disagreement

- condition result SHA-256：
  `805af950affdcb7c47bf4202f47094f3982927f93305812a8a01c21cf141a047`；
- nested signature：
  `77f2e670a16c086975cbab85bc8f8bdf8ec2bbcf35e91c35b71034bedcc673fe`；
- observed agreement：`1/3`；
- alpha：`0.7708999289018639`；
- QWK mean/median/min/max：
  `0.7362637362637363 / 0.6043956043956045 / 0.6043956043956045 / 1.0`；
- distribution：`[10,15,20,19,8]`；
- 9/9 individual gates pass；
- complete-group alpha interval：`[0.6981037127,0.8088438054]`；
- nested-session alpha interval：`[0.4996416767,0.8252912684]`；
- complete-group QWK interval：`[0.6815920398,0.7714285714]`；
- nested-session QWK interval：`[0.5666666667,0.8028941510]`。

### M2 extreme disagreement

- condition result SHA-256：
  `45f2f415827aa1542b8281d7b01dfe04d516e569b6d8134ec4bb894516578eae`；
- nested signature：
  `f112cba1a556c8f33dd61ca3982079c9629771ae04dc2510a078347716efcaf0`；
- observed agreement：`0.4722222222222222`；
- alpha：`-0.3148891485334271`；
- QWK mean/median/min/max：
  `-0.3285198555956678 / -0.9927797833935017 / -0.9927797833935017 / 1.0`；
- distribution：`[14,15,15,15,13]`；
- 只有 `primary_ordinal_alpha_at_least_threshold=false`；
- complete-group alpha：`[-0.3161564626,-0.3148148148]`；
- nested-session alpha：`[-0.3215560545,-0.3148572797]`；
- complete-group QWK：`[-0.3333333333,-0.2413793103]`；
- nested-session QWK：`[-0.3333333333,-0.0455461046]`。

M2 的 exact-match observed agreement 高于 M1，是 reverse map 中 `3→3` 与三人 pair
构成共同造成的冻结机械现象。Ordinal alpha 和 distance-sensitive QWK 的数值均严格低于 M1，
所以预注册方向门禁通过。该结果再次说明不能只用 exact-match agreement 判断 ordinal
分歧强度。

### M3 typed missing

- condition result SHA-256：
  `39f147f58b22fe466550d4229333d0944accaecfc5982587cdf513a3a777a169`；
- nested signature：
  `6f837ef0d3b8ea1246d76489f7b8e10fa7d802a76b0f80313370c3647f3417ae`；
- exact missing：`12/72 = 1/6`；
- nonmissing：`60`；
- comparable pairs：`48`；
- distribution：`[12,12,13,13,10]`，总和为 `60`；
- 只有 `primary_missingness_at_most_threshold=false`；
- complete-group missingness interval：`[0.0555555556,0.3069444444]`；
- nested-session missingness interval：`[0.0555555556,0.2777777778]`。

Agreement、alpha 和 QWK 保持 1，并不表示 missing 无问题；missingness gate 独立失败证明
`insufficient_context` 没有被静默映射为 ordinal midpoint。

### M4 qualification exclusion

- condition result SHA-256：
  `0b6c427ade833da2badb77b91ae0074080c16c36cd9317c2f1162312cd652583`；
- nested signature：
  `935515b78648b2228020771c4d7f94a60c4b98a80c5581643090b445804d3740`；
- raw / eligible / excluded：`72 / 48 / 24`；
- eligible / excluded annotators：`2 / 1`；
- minimum eligible raters per unit：`2`；
- completion：`2/3`；
- distribution：`[10,10,10,10,8]`；
- 只有 `completion_at_least_threshold=false` 与
  `minimum_valid_raters_met=false`；
- agreement、alpha、QWK 均为 1；对应 bootstrap intervals 均为 `[1,1]`。

M4 证明高 agreement 不能补偿 annotation coverage 不足。原始 72 个 submissions 被审计
保留，排除只发生在 mechanical eligibility view；普通 `AnnotationBundle` 的至少三名有效
rater 合同没有被放宽。

## 八个跨条件方向门禁

以下 8 项全部为 `true`：

1. `m0_agreement_perfect`；
2. `m1_agreement_below_m0`；
3. `m2_extreme_no_greater_than_m1`；
4. `m3_typed_missing_isolated`；
5. `m4_coverage_gates_fail_together`；
6. `all_conditions_replay_privacy_zero_calls`；
7. `no_human_evidence_or_pilot_authorization`；
8. `no_participant_self_report_fabrication`。

因此 overall `directional_gates_passed=true`。这里的 pass 是“预注册机械扰动被统计工具
按预期识别”，不是“未来真人 pilot 会通过”。

## 只读回归与自校验

新增：

`tests/test_human_participation_annotation_rehearsal_result.py`

该 regression：

- 只读取 committed aggregate artifact；
- 固定 canonical bytes、完整 hash、signature、source、schema、mode 和 size；
- 固定五个 condition 的 nested hashes/signatures、完整 counts、metrics、distribution、
  disagreement matrix、gate pattern、bootstrap settings 和 intervals；
- 固定 8/8 cross gates、privacy、human-evidence false 和 zero-call fields；
- 重新构造 `MechanicalRehearsalRun` 执行 exact self-check；
- 在 reload 前清除机械 evidence cache，并把 CLI owner、tracked runner、HEAD probe、两层
  writer 和所有
  `Path` 读取/探测方法替换为失败探针，证明 reload 不调用 runner 或 filesystem research
  input；
- 不调用 tracked CLI，不重新写 artifact，不读取真实数据。

原 Phase-12D implementation test 从“artifact 必须不存在”更新为“import 和 in-memory
composition 不得修改已经固定的 result artifact”。

独立 Trellis check 没有运行 tracked CLI/runner，并补强了三个结果回归边界：

1. 除 mode/size 外，显式拒绝 symlink 或非普通文件形态，避免只经跟随链接的 `stat()` 接受
   artifact；
2. 显式固定每个 nested aggregate 的 evidence/replay/privacy/human/zero-call 状态，以及
   bootstrap 对象和 interval cluster 的完整 key set，避免“完整固定”只依赖外层 hash 的间接
   证明；
3. reload failure probes 同时封禁 CLI owner、tracked runner、HEAD owner、rehearsal writer、
   Phase-12B writer 和全部 `Path` 读取/探测方法，进一步证明 self-check 只消费已经载入的
   aggregate bytes 和内存重派生 evidence。

审查还把 M2 的“显著低于”收窄为“数值严格低于”，因为本机械演练没有执行统计显著性检验。
这些修订没有改变 artifact、owner、协议、指标、门禁或任何 tracked 执行状态。

## 测试与验证

所有验证都只读取 aggregate result 或运行普通机械单元测试；没有重新调用 tracked
rehearsal CLI/runner。

单独 result regression：

```bash
./venv/bin/python -m pytest \
  tests/test_human_participation_annotation_rehearsal_result.py -q
```

最终结果：`5 passed in 1.96s`。

Phase-12 focused：

```bash
./venv/bin/python -m pytest \
  tests/test_human_participation_annotation.py \
  tests/test_human_participation_annotation_study.py \
  tests/test_human_participation_annotation_rehearsal.py \
  tests/test_human_participation_annotation_rehearsal_result.py -q
```

独立审查后的最终结果：`32 passed in 4.72s`。

Repository：

```bash
./venv/bin/python -m pytest tests -q
```

在补强 nested canonical hash/schema/status/manifest 固定后，对最终工作树重新完整执行。
独立审查后的最终结果：`1950 passed in 101.00s`。

Compile：

```bash
./venv/bin/python -m py_compile \
  bridge.py qq_hermes_bridge/*.py \
  qq_hermes_bridge/search/*.py \
  qq_hermes_bridge/search/providers/*.py
```

结果：通过。

Trellis 与 diff：

```bash
python3 ./.trellis/scripts/task.py validate \
  07-20-human-participation-construct-annotation
git diff --check
```

结果：implement context `13/13`、check context `11/11`，JSON 与 whitespace 验证通过。
Scoped audit 只包含 Phase-12E artifact、回归、记录和明确要求同步的 task/project/paper/spec
文档；既有无关 dirty paths 未读取、修改、删除或纳入本阶段。

## Privacy、安全、observability 与零调用边界

Artifact 只包含 aggregate metrics、counts、gates、hashes 和 bootstrap intervals。只读回归
检查：

- 不含 study/bundle/unit/group/session/annotator opaque token；
- 不含 raw/free text、message、prompt、reply、URL、stimulus fingerprint 或 identity mapping；
- 不含逐 annotation trace 或 majority-vote gold；
- aggregate privacy verifier 为 true；
- participant self-report fabrication count 为 0；
- external、runtime import/call、network、model、search 和 QQ call count 均为 0；
- human evidence、human study execution 和 pilot authorization 均为 false。

本阶段没有读取 `.env`、日志、数据库、真实 export、运行时存储或私有标识，也没有触发
网络、模型、搜索、QQ、OCR、OneBot 或 runtime。

## 结果解释

### 当前可以主张

- Phase-12B agreement 工具对预注册的 ordinal distance 扰动具有方向敏感性；
- typed missing 与 midpoint 的统计路径被正确分开；
- qualification exclusion、completion 和 minimum-rater gates 可以独立暴露 coverage 失败；
- cluster bootstrap、canonical replay、aggregate privacy 和 zero-call 合同可确定性重放；
- 一个条件可以拥有高 agreement，同时仍因 missingness 或 coverage 不足而被阻断；
- 唯一 tracked artifact 已有完整可审计的 source/hash/signature/mode/size 证据。

### 当前不能主张

- 真人可以理解当前 ontology；
- 真人 annotators 会达到 alpha `>=0.67`；
- Phase-11 structural index 与真人 judgment 单调相关；
- external perceived-risk 等于 participant-reported harm；
- bootstrap intervals 是真实 annotator 或自然群体的不确定性；
- 当前标签 schedule 代表真实 error distribution 或 prevalence；
- 该结果授权 human pilot、untouched evaluation、runtime、shadow 或 online deployment。

## 已知限制与有效性威胁

1. 五个条件由同一 generator 和统计 owner 构造，存在同源设计偏差；
2. 标签变化只有单一、规则化扰动，不能覆盖真实误解、注意力下降或文化规范差异；
3. 只有 6 个 invented groups，bootstrap 仅检查聚类实现与确定性；
4. M0/M4 多个 point intervals 来自机械同构，不能说明真实群间异质性很小；
5. QWK pair summary 中保留一致 annotator pair，会使 max 为 1；它是冻结三人结构的一部分；
6. 无密钥 SHA-256 只证明完整性与可重放，不单独认证产生者身份；来源认证依赖独立 commit
   anchor；
7. 没有真人 stimulus comprehension、annotation duration、fatigue、training、wellbeing 或
   disagreement reason evidence；
8. 没有 ontology validity、convergent/discriminant validity、test-retest 或 criterion validity；
9. 结果只覆盖 measurement sensitivity，不覆盖 Phase-11 construct 到人类判断的关联。

## Rollback

安全 rollback 点为 tracked source HEAD：

`f96967e75ee9f294b9472835f0f9919cb29ced5b`

Phase-12E 未提交范围仅包括：

- aggregate result artifact；
- 新只读 result regression；
- 原 implementation test 的 result-lifecycle 更新；
- 本独立 Phase-12E 记录；
- task/context、README、codegraph、两份论文材料和 backend specs 的结果同步。

回滚不得重跑 tracked rehearsal、删除负面条件、修改已冻结 metrics/gates 来制造更整齐结果，
也不得触碰无关 dirty paths。

## 下一阶段伦理门禁

Phase-12E 通过后，下一步仍不是直接读取真实聊天或运行真人 pilot。必须在新的独立研究文档
中，先冻结并获得明确授权：

1. 群级 opt-in 与所有可见参与者的 consent 模型；
2. withdrawal、deletion、complaint 和 incident-stop 流程；
3. raw/de-identified stimulus 的受控外部存储、访问、保留期和不可提交边界；
4. sensitive-content exclusion/escalation 与 annotator wellbeing；
5. recruitment、qualification、compensation 和独立性；
6. ontology comprehension 与小规模 pilot 的停止/修订规则；
7. complete-group partitions、未见 evaluation、blinding 和 leakage audit；
8. 人类证据结果的两提交 gate：selection evidence 先独立固定，再开放 untouched evaluation。

在这些伦理和 opt-in 条件获得单独明确授权前，`human_study_executed=false` 与
`pilot_advancement_authorized=false` 必须保持不变。Phase-12E 仍不足以满足总体研究停止条件。

Phase-12E evidence commit：
`9198d0ccec80c09e08db8361fbe10dc368ad80b2`。

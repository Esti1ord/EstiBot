# Phase-12D 虚构机械消融演练实现记录

## 阶段定位

本阶段实现 Phase-12C 已冻结的 invented agreement 扰动与消融协议，但不执行唯一一次
tracked rehearsal，也不创建结果 artifact。实现目标是证明 Phase-12B 的 agreement、typed
missing、qualification/exclusion、completion、minimum-rater、bootstrap 和 canonical result
合同可以在同一个确定性拓扑上区分五种预注册机械条件。

本阶段没有真人标注、没有真实群聊、没有 annotation export、没有 stimulus text、没有招募、
consent 或伦理授权，也没有读取 `.env`、日志、数据库、`report.txt` 或任何私有运行数据。
没有网络、模型、搜索、QQ、OCR、OneBot 或 runtime 调用。所有输入均由代码内固定的虚构
token、unit topology 和 ordinal labels 机械生成。

上游冻结边界：

- Phase-12A protocol freeze：`04368229c2bc9b8aa4cc718b890bc4eec3659f37`；
- Phase-12B implementation：`1d0d023ddd52b9b5b4c35b8210f10ac0e3d3fe4e`；
- Phase-12B anchor：`1c1ff03e4b87404b4f9937b27fe9f97052baa3d8`；
- Phase-12C rehearsal protocol freeze：`89a0f9364c80d094c82c55cfa1e9f49ceb6c5bcb`；
- Phase-12C protocol anchor：`2e2598a`。

实现提交：`413660c02c5f9a58a60567c755fe8c50ef31b4f5`。本记录不是 tracked result record。

## 阶段目标、假设与范围

### 目标

1. 固定构造 24 个 evaluation units、6 个 invented qualification units、6 个完整群、12 个
   nested sessions 和 3 个 annotators；
2. 精确实现 M0～M4 五种条件，不引入第六个变量；
3. 复用 Phase-12B ontology、bundle validation、agreement metrics、cluster bootstrap、gate
   manifest、canonical serialization、自校验和 `0600` writer，不复制另一套统计公式；
4. 为每个条件输出 aggregate-only Phase-12B result，并在总报告中计算 8 个冻结跨条件方向门禁；
5. 保持 human evidence、human study、pilot authorization 和 participant self-report fabrication
   全部为 false/zero；
6. 实现 default-disabled tracked CLI、source-HEAD pre-probe binding、固定输出路径与 exit
   `0/1/2`，但本阶段不得走成功 tracked 路径。

### 可证伪假设

- H12D-1：M0 的 observed agreement、ordinal alpha 和 pairwise QWK 均为 1；
- H12D-2：M1 的三项 agreement 指标均低于 M0；
- H12D-3：M2 的 alpha 和 QWK 不高于 M1；
- H12D-4：M3 只有 missingness gate 相对 M0 改变，12 个 missing 不进入 ordinal
  distribution 或 midpoint；
- H12D-5：M4 只通过冻结 qualification/exclusion audit 移除第三位 annotator 的 24 个评分，
  completion 与 minimum-rater gates 同时失败，而 agreement 可以保持 1；
- H12D-6：所有条件共用固定 bootstrap settings，canonical replay、privacy 和 zero-call
  gates 继续通过；
- H12D-7：总报告重签后若修改统计、条件、门禁、人类证据或 schema，self-check 会拒绝。

### 不在范围

- 不执行 tracked rehearsal；
- 不创建
  `tests/fixtures/human_participation_annotation_mechanical_rehearsal_result.json`；
- 不产生真人、participant harm、norm violation、trust、safety、preference 或真实群证据；
- 不修改 Phase-12A ontology 或 Phase-12C 条件；
- 不授权真人 pilot、selection、untouched evaluation、shadow、online 或 runtime integration。

## 冻结 baseline、变量与条件

### 共同 topology

每个条件由同一个完全虚构拓扑构造：

- 24 evaluation units；
- 6 invented qualification units，永不进入 agreement metrics；
- 6 complete evaluation groups；
- 每群 2 nested sessions；
- 每 session 2 evaluation units；
- 3 annotators；
- 每 evaluation unit 3 个 raw submissions，共 72；
- evaluation primary labels 按 `1,2,3,4,5` 循环，计数近似平衡；
- 所有单位都为 `mechanical_test_only=true`；
- participant self-report 只构造 `not_collected` placeholder；
- 所有 token 都是固定 opaque test token，且不会进入 aggregate output。

Evaluation units 使用 typed evaluation purpose；qualification units 位于独立 qualification
partition、group 和 session。完整 group、session、fingerprint 与 display order 仍由 Phase-12B
bundle validator 检查。

### 唯一变量

| 条件 | 相对 M0 的唯一变化 | 预期门禁行为 |
|---|---|---|
| M0 clean unanimous | 无 | 九个 Phase-12B mechanical gates 全通过 |
| M1 adjacent disagreement | 第三人 `1→2,2→3,3→4,4→3,5→4` | agreement 下降，coverage/missing 不变 |
| M2 extreme disagreement | 第三人 `1↔5,2↔4,3→3` | alpha/QWK 不高于 M1 |
| M3 typed missing | 固定前 12 个 unit 的第三人 primary 变为 insufficient context | missingness `12/72`，只失败 missingness gate |
| M4 qualification exclusion | 第三人 qualification fail，并以唯一冻结 reason 排除其全部 24 个 raw labels | eligible `48/72`、completion `2/3`、min raters `2`，两个 coverage gates 失败 |

M1～M3 只改 `structural_interruption_pressure`。Participation appropriateness、perceived
norm-risk、floor openness、observable cues、confidence 和 reason codes 与 M0 字节级语义一致。
M4 不改任何 label，只改 qualification/exclusion audit。

## 关键实现与设计决策

### 新 owner

新增 `qq_hermes_bridge/human_participation_annotation_rehearsal.py`，职责为：

- 构造并重新验证 exact topology；
- 构造 M0～M4 condition views；
- 调用 Phase-12B study owner 产生每条件 aggregate；
- 计算 8 个跨条件 directional gates；
- 生成 aggregate-only canonical signed overall report；
- 自校验 nested condition result hash/signature/schema/gates；
- source commit 与 repository HEAD 绑定；
- 固定 tracked output path；
- default-disabled CLI 和 fixed exit codes。

它没有 filesystem input loader，也没有任何真实 annotation 或 stimulus 参数。

### 不放宽普通 bundle 的 minimum-rater 合同

Phase-12B `AnnotationBundle` 仍然拒绝每个 evaluation unit 少于 3 名有效评分者。该行为和原测试
保持不变。

M4 的目标恰好是机械演练“排除后只剩 2 名有效评分者”的 gate failure，因此不能把 M4 冒充为
一个有效的未来真人 bundle。为解决这一合同层次问题，Phase-12B study owner 新增独立
`MechanicalEligibilityView`：

1. 先要求底层 invented `AnnotationBundle` 完整通过原 validator；
2. 只允许使用 typed qualification/exclusion audit 覆盖 eligibility；
3. 重新验证 annotator population、reason allowlist、qualification fail 与
   `qualification_not_passed` exclusion 的精确一致性；
4. 原始 72 个 labels 全部保留；
5. 只在 mechanical study 统计层过滤 eligible rows；
6. 不改变 `AnnotationBundle.__post_init__`，不为真人 export 增加 bypass flag。

这一分层使 gate failure 可被审计，同时不弱化未来真人输入边界。

### 复用 Phase-12B 数学 owner

Phase-12B study owner新增：

- `mechanical_eligibility_view()`；
- `mechanical_ordinal_rows()`；
- `audit_mechanical_eligibility_view()`；
- `bootstrap_intervals_for_view()`；
- `run_in_memory_rehearsal_view()`。

原 `run_in_memory_rehearsal()` 现在只是把普通 bundle 转成默认 eligibility view 后调用同一个
compose owner。Observed agreement、ordinal alpha、QWK、missingness、distribution、matrix、
draw construction、percentile、interval、gate、canonical、privacy 和 atomic write 公式没有复制。

为允许机械 gate failure 被 canonical `StudyRun` 如实表示，self-check 从“minimum raters 必须
已经通过”改为“minimum-rater gate 必须由计数重新计算”。普通 bundle 仍在更早的 validator
层拒绝不合格输入；只有 typed mechanical view 可以到达失败 gate 报告。

### Overall canonical result

总报告只包含：

- source commit；
- tracked/in-memory execution boolean；
- 五个条件的 Phase-12B aggregate 与各自 result SHA-256；
- 固定 condition/cross-gate order；
- 8 个 directional gate booleans；
- replay/privacy/human-evidence/authorization/zero-call fields；
- overall unkeyed SHA-256 replay signature。

每个 nested condition aggregate 都重新构造 Phase-12B `StudyRun`，验证 canonical bytes、完整
result hash、nested signature、exact schema、派生 counts、metrics、bootstrap、gates 和 status。
Overall `MechanicalRehearsalRun` 再重算跨条件门禁并拒绝额外字段、source/status/human-evidence/
zero-call drift。独立审查后，它还会用同一 generator 与 Phase-12B canonical owners 重新派生五个
条件的完整 immutable result evidence，并与 artifact 中每个 nested aggregate 和 result hash
精确比较；因此攻击者即使同时修改一个仍满足方向门禁的数值、重签 nested result 并重签 overall
result，也会被拒绝。重新派生证据只缓存 immutable bytes/hash，不缓存可变 payload。

无密钥 digest 仍只提供完整性与内部一致性，不提供来源认证；未来 tracked result 必须在独立
result commit/record 中锚定完整 artifact hash。

## 实现期机械结果

以下数值来自测试中的纯内存 compose，source commit 使用非权威测试值，不能当作 tracked
result 或真人证据：

| 条件 | observed agreement | ordinal alpha | pairwise QWK mean | missingness | completion | min raters | individual gates |
|---|---:|---:|---:|---:|---:|---:|---|
| M0 | 1.000000 | 1.000000 | 1.000000 | 0 | 1 | 3 | pass |
| M1 | 0.333333 | 0.770900 | 0.736264 | 0 | 1 | 3 | pass |
| M2 | 0.472222 | -0.314889 | -0.328520 | 0 | 1 | 3 | alpha gate fail |
| M3 | 1.000000 | 1.000000 | 1.000000 | 0.166667 | 1 | 3 | missingness gate fail |
| M4 | 1.000000 | 1.000000 | 1.000000 | 0 | 0.666667 | 2 | completion + min-rater fail |

M2 的 observed agreement 高于 M1 是冻结 label schedule 中 `3→3` 以及三人 pair 结构的机械
结果；预注册的 extreme direction gate 比较的是 ordinal alpha 和 QWK，它们均严格低于 M1。
这也说明不能用单一 exact-match agreement 替代 ordinal distance-sensitive metrics。

M3 精确包含 12 个 insufficient-context、72 个 eligible ratings 和 60 个 nonmissing ratings；
ordinal distribution 总和为 60，而不是 72，证明 missing 没有被映射为 midpoint。

M4 保留 72 个 raw submissions，排除 24 个，eligible 为 48；agreement 只在两名保留评分者上
计算并保持 1，但 coverage gates 仍失败，证明高 agreement 不能抵消评分覆盖不足。

8/8 cross-condition directional gates 在实现期 in-memory 测试中为 true。该结论只说明冻结
扰动被当前机械统计合同按预期区分。

## Bootstrap、确定性与消融

所有条件使用同一个冻结 manifest：

- samples：`500`；
- confidence：`0.95`；
- complete-group seed：`20260901`；
- hierarchical nested-session seed：`20260902`；
- alpha threshold：`0.67`；
- missingness threshold：`0.15`；
- completion threshold：`0.80`；
- minimum/planned raters：`3/3`。

每个 draw 含 24 个 unit occurrences。Complete-group draw 抽取 6 个完整 group occurrences；
hierarchical draw 先抽 group，再在组内抽取 2 个 session occurrences。每个 unit 的全部 eligible
rater rows 一起展开。五个条件因 topology 与 seeds 相同而生成完全相同的 draw indices；条件
差异只来自冻结 label 或 eligibility 变量。

## CLI、输出和访问顺序

默认：

```bash
./venv/bin/python -m qq_hermes_bridge.human_participation_annotation_rehearsal
```

只返回 aggregate `disabled`，exit `2`，不构造条件、不读取 HEAD、不探测输出。

未来唯一 tracked command 形状冻结为：

```bash
./venv/bin/python -m qq_hermes_bridge.human_participation_annotation_rehearsal \
  --execute \
  --source-commit <40-hex-HEAD> \
  --output tests/fixtures/human_participation_annotation_mechanical_rehearsal_result.json
```

执行顺序：

1. exact source type/shape；
2. 从 `.git` 只读解析 repository HEAD；
3. source 必须精确匹配 HEAD；
4. output 必须是固定 lexical relative path；
5. 才可构造 invented conditions；
6. 才可调用 Phase-12B `0600` same-directory atomic writer。

source mismatch 在任何 output path conversion/stat/open/write 或 compose 前失败。CLI exit：
directional pass=`0`、valid directional fail=`1`、disabled/arguments/source/output/internal input
error=`2`。本阶段只测试 disabled、input/pre-probe 和 monkeypatched exit mapping，没有调用成功
tracked path。

独立审查进一步把 public `compose_mechanical_rehearsal()` 固定为只能生成
`tracked_rehearsal_executed=false` 的内存结果；tracked=true 只由通过 HEAD 与固定 output 检查后的
private compose path 设置。固定 relative output 在写入时锚定到 repository root，避免调用者从
其他工作目录把同一 lexical string 写到仓库外的同名路径。

## 独立 Trellis check 与修复

独立 check 没有执行 tracked rehearsal，也没有创建 result artifact。审查使用 in-memory 结果
构造了两类敌对案例，并确认初始实现存在可修复的 evidence-boundary 缺口：

1. public compose API 暴露 `tracked_rehearsal_executed` 参数，调用者无需 source-HEAD/output
   binding 即可生成自称 tracked 的 aggregate；
2. overall self-check 会重新验证 nested Phase-12B schema/signature 与 cross gates，但若攻击者把
   M1 alpha 改成另一个仍通过门禁的内部自洽值，同时重签 nested 和 overall result，初始实现
   仍会接受。

本次 check 直接修复：

- public compose 永远 untracked，tracked flag 只在受控 runner 内部设置；
- overall self-check 精确比较 canonical owners 重新派生的五条件完整 evidence；
- mechanical eligibility view 只能在 base audits 上叠加 exclusion，不能撤销原资格失败或排除；
- view 从保留的 raw evaluation annotations 构造 ordinal rows，不会被 base bundle 的既有
  exclusion 预先静默过滤；
- mechanical view 最少保留协议唯一需要的两名 rater，拒绝扩展到单 rater 条件；
- Phase-12B aggregate self-check 同步验证 `minimum_raters <= eligible_annotators`，以及总评分数
  至少覆盖 `evaluation units × minimum raters`；
- 增加同步重签数值伪造、public tracked bypass 与 one-rater view 回归。

修复后的敌对复核结果为 `forgery=rejected`、`public_tracked_bypass=rejected`。这些检查仍是
in-memory contract audit，不是 tracked execution。

## 测试与验证

新增 `tests/test_human_participation_annotation_rehearsal.py`，覆盖：

- exact `24/6/12/3` topology；
- 每群 4 units、每 session 2 units、72 raw submissions；
- M0～M4 exact primary/audit differences；
- secondary fields 不变；
- M0/M1/M2 metric direction；
- M3 `12/72` typed missing、不进入 midpoint；
- M4 `72 raw / 48 eligible / 24 excluded / min 2`；
- exact individual gate-difference pattern；
- fixed 500 draws、seeds、draw reuse、unit+rater atomicity 和 byte determinism；
- nested canonical result reconstruction、overall self-check 和 re-sign forgery rejection；
- source mismatch、fixed output、default CLI 与 exit mapping；
- delegated `0600` output、symlink rejection 和 zero short-write rollback；
- inert import、forbidden dependency scan、in-memory zero filesystem probe；
- tracked result artifact absent。

Focused command：

```bash
./venv/bin/python -m pytest \
  tests/test_human_participation_annotation.py \
  tests/test_human_participation_annotation_study.py \
  tests/test_human_participation_annotation_rehearsal.py -q
```

最终结果：`27 passed in 2.68s`。

Repository command：

```bash
./venv/bin/python -m pytest tests -q
```

最终结果：`1945 passed in 95.38s`。

首次 repository run 暴露一个 public-doc consistency failure：README 直接写出了两组 8 位
bootstrap seeds，被通用长数字隐私规则视为潜在标识。修复只把 README 改为“协议冻结的两组
seeds”；精确数值继续保留在 task-local protocol、implementation record、代码和测试中。对应
documentation regression 随后 `6 passed`，完整 repository rerun 全通过。

Compile command：

```bash
./venv/bin/python -m py_compile \
  bridge.py qq_hermes_bridge/*.py \
  qq_hermes_bridge/search/*.py \
  qq_hermes_bridge/search/providers/*.py
```

结果：通过。

Trellis/diff/result-absence checks：

```bash
python3 ./.trellis/scripts/task.py validate \
  07-20-human-participation-construct-annotation
git diff --check
test ! -e \
  tests/fixtures/human_participation_annotation_mechanical_rehearsal_result.json
```

结果：implement context `11/11`、check context `9/9`，diff whitespace 通过，tracked result
artifact 不存在。所有实现期验证均未调用未来 tracked command。

## Privacy、安全与 observability

- generator 只包含固定 invented labels 和 opaque test tokens；
- aggregate payload 不含 token、assignment、逐标签 trace、文本、URL、prompt、reply 或 free text；
- qualification units 不进入 agreement metrics；
- external annotations 无 participant-experience 字段；
- self-report 全部 `not_collected`，fabrication count 固定且重算为 0；
- output 固定 human evidence/study/pilot authorization 为 false；
- external/runtime/network/model/search/QQ call counts 固定为 0 并由 overall self-check 验证；
- 没有 runtime import、发送行为、环境变量读取或私有数据 owner；
- 没有读取或修改 Phase-11 final input/result；
- 没有读取 `.env`、日志、数据库、annotation export 或 `report.txt`；
- tracked output 在实现期不存在。

## Rollback

本阶段未提交时，相关 rollback 范围仅包括：

- `qq_hermes_bridge/human_participation_annotation_rehearsal.py`；
- `qq_hermes_bridge/human_participation_annotation_study.py` 中 mechanical eligibility view 与
  共享 compose refactor；
- `tests/test_human_participation_annotation_rehearsal.py`；
- 本 Phase-12D 实现记录；
- README、codegraph、backend specs、task metadata/context 的 Phase-12D 更新。

不得删除或修改任何无关 dirty path。安全回档点是 Phase-12C protocol anchor `2e2598a`；
Phase-12B implementation 与 protocol commits 保持可独立恢复。

## 已知限制

1. 标签完全由代码机械构造，不能证明 ontology 可被真人理解；
2. M0～M4 只覆盖单一预注册扰动，不估计真实 annotator error distribution；
3. 6 个 invented groups 和 bootstrap interval 只测试聚类实现，不提供 ICC、power 或真实 CI；
4. qualification audit 只有 typed count/pass/reason，没有真实培训、attention-check UI 或招募；
5. unkeyed SHA-256 不能单独认证 artifact 来源；
6. tracked rehearsal 尚未执行，因此没有权威 result hash、signature、exit 或 commit；
7. 即使未来 tracked rehearsal 通过，也不构成人类构念效度、真实群泛化或 harm evidence；
8. 真人 pilot 所需 ethics、opt-in、withdrawal/deletion、complaint、compensation、wellbeing、
   sensitive-content stop 和受控 storage 仍全部缺失。

## 下一阶段门禁

1. 独立 check 必须在不执行 tracked rehearsal 的前提下通过 focused/full/compile/Trellis/diff/
   scoped audits；
2. implementation 与本记录必须先单独提交；
3. 从 clean related scope、source commit 等于该 implementation commit 时，才能执行一次
   tracked rehearsal；
4. 无论 pass/fail，都必须保留 aggregate artifact、只读 regression 和新的独立 result record；
5. 禁止根据 tracked 输出修改条件、labels、thresholds、seeds、gates 或统计公式后重跑；
6. 真人 pilot 仍需另立阶段并取得明确伦理/opt-in authority，不能由机械演练自动推进。

完成 Phase-12D implementation 仍不满足总体研究停止条件。

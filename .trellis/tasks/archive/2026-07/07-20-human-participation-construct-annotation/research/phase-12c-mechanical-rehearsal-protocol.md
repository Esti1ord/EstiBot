# Phase-12C invented agreement 扰动与消融演练协议

## 阶段定位

本阶段在任何真人 annotation pilot 之前，用完全虚构、机械生成的标签验证 Phase-12B
agreement metrics 和 advancement gates 是否对不同失败机制具有方向敏感性。

它不是人类标注、不是群聊行为证据、不是模型评估，也不授权招募或数据收集。所有结果必须
标记为 `invented_mechanical_test_only`。

上游冻结：

- Phase-12A protocol freeze：`04368229c2bc9b8aa4cc718b890bc4eec3659f37`；
- Phase-12B implementation：`1d0d023ddd52b9b5b4c35b8210f10ac0e3d3fe4e`；
- Phase-12B anchor：`1c1ff03e4b87404b4f9937b27fe9f97052baa3d8`。

本协议提交前不得执行 tracked rehearsal 或生成 aggregate result。

## 目标与假设

目标不是获得高 agreement，而是检验工具能否区分：

1. 真实 ordinal disagreement；
2. 仅相邻类别的轻微分歧；
3. typed missing，而不是中点；
4. 资格/排除导致的有效评分不足；
5. completion 与 min-rater gate 的独立失败；
6. gate failure 不会制造 majority-vote gold 或 human evidence。

可证伪假设：

- clean condition 的 observed agreement、ordinal alpha 和 pairwise QWK 为 1；
- adjacent disagreement 使三项 agreement 指标下降，但降幅小于 extreme disagreement；
- extreme disagreement 的 alpha 不高于 adjacent condition；
- typed missing 只增加 missingness、减少 nonmissing comparisons，不会被当作 ordinal 3；
- exclusion condition 只通过冻结 audit 排除评分，并使 completion/min-rater gate 按合同失败；
- 每个结果 canonical、exact replay、aggregate privacy 和 zero-call gates 保持通过；
- 所有 condition 的 `human_evidence_available=false`、`pilot_advancement_authorized=false`。

## 固定 invented topology

每个 condition 由同一个冻结 base topology 机械构造：

- 24 evaluation units；
- 6 invented complete groups；
- 每群 2 nested sessions；
- 每 session 2 units；
- 3 planned annotators per unit；
- 6 qualification units，永不进入 agreement metrics；
- 3 annotator tokens；
- primary label 1～5 在 evaluation units 上近似平衡；
- 所有 unit/group/session/annotator tokens 为固定 opaque test tokens；
- `mechanical_test_only=true`；
- participant self-report 全部 `not_collected`；
- 无 text、URL、QQ、prompt、reply 或 identity mapping。

每个 evaluation unit 有且只有 3 个 submitted ratings，除非 condition 明确通过 preregistered
exclusion audit 使某个 rating 无资格。Raw invented labels 只在 generator/code 和 tiny tests
中存在；tracked output 只保留 aggregate metrics。

## 固定条件

### M0 clean unanimous

三个 annotator 对每个 unit 给出相同 primary ordinal label。Secondary fields 使用冻结、无内容
机械值。没有 missing、没有 exclusion。

预期：agreement 全 1，completion 1，min-rater 3，全部 mechanical gates 通过。

### M1 adjacent disagreement

在每个 unit 上，第三个 annotator 的 primary label 相对 base label 向内移动 1 级：1→2、
2→3、3→4、4→3、5→4。前两个 annotator 保持 base label。

预期：observed agreement、alpha、QWK 低于 M0；missingness/completion/min-rater 不变。

### M2 extreme disagreement

第三个 annotator 使用反向 label：1↔5、2↔4、3→3。前两个保持 base label。

预期：alpha 和 QWK 不高于 M1；missingness/completion/min-rater 不变；primary alpha gate 应
比 M1 更难通过。

### M3 typed missing

从 M0 开始，把第三个 annotator 在固定 12 个 evaluation units 上的 primary label改为
`insufficient_context`。其他 primary labels 不变。

固定 missingness：12 / 72 = 1/6，严格高于 manifest threshold 0.15。Typed missing 不进入
ordinal distribution、alpha coincidence或QWK pairs。

预期：missingness gate 失败；completion 仍按 submitted eligible annotations 为 1；每 unit
仍有 3 eligible ratings，因此 min-rater gate 通过。

### M4 qualification exclusion

从 M0 开始，将第三个 annotator 通过 preregistered qualification audit 标记为未通过，并对
其全部 24 evaluation ratings应用 `qualification_not_passed` exclusion。Raw submissions 保留，
eligible ratings 降为每 unit 2。

预期：completion = 48 / 72 = 2/3，低于 0.8；minimum valid raters = 2，低于 3；这两项 gate
失败。Agreement metrics只基于剩余两个一致评分，可保持 1，但不能抵消 coverage gates。

## Manifest 与 gates

所有 condition 复用一个冻结 manifest：

- `primary_alpha_threshold=0.67`；
- `primary_missingness_threshold=0.15`；
- `completion_threshold=0.80`；
- `minimum_valid_raters_per_unit=3`；
- `planned_raters_per_unit=3`；
- bootstrap samples `500`；
- confidence `0.95`；
- complete-group seed `20260901`；
- hierarchical-session seed `20260902`。

每个 condition 输出 Phase-12B 的九个 gate，不得增加、删除或改名。Rehearsal 总报告另有
cross-condition directional gates：

1. M0 agreement perfect；
2. M1 agreement below M0；
3. M2 alpha/QWK no greater than M1；
4. M3 missingness gate alone reflects typed-missing perturbation；
5. M4 completion and min-rater gates fail together；
6. all conditions exact replay/privacy/zero-call；
7. no human evidence or pilot authorization；
8. no participant self-report fabrication。

## Bootstrap 与解释

每个 condition 使用相同 draws topology 与固定 seeds。Unit 连同全部 eligible rater labels 保持
原子。Complete-group 和 group 内 nested-session bootstrap 各 500 次。

Bootstrap 只验证 invented topology 下的 deterministic sensitivity；不能解释为真实 annotator、
真实群或未来样本的不确定性。M0/M4 的若干区间可能退化为点值，这是机械设计结果。

## 实现与访问边界

新增 owner 应：

- deterministic 构造 base bundle 与五个 conditions；
- 不接受 filesystem input；
- 不读取任何真实 annotation export、stimulus 或 Phase-11 final input；
- 复用 Phase-12B public contracts/metrics，不复制不同公式；
- 对每个 condition 重复计算并 exact equality；
- 输出一个 aggregate-only canonical signed report；
- default CLI disabled；tracked execution要求 `--execute --source-commit --output`；
- source commit 在任何 output path probe 前匹配 HEAD；
- output 固定为
  `tests/fixtures/human_participation_annotation_mechanical_rehearsal_result.json`；
- 0600 atomic output；
- pass/failed/input error exit 0/1/2；
- 禁止 human/pilot/real-data 字样被解释为已执行研究。

## 提交与执行顺序

1. 本协议先独立提交并回填 commit；
2. generator/rehearsal owner/tests 在另一个 implementation commit 固定；
3. 独立 check，不执行 tracked rehearsal；
4. implementation commit 后从 clean related scope 只执行一次 tracked rehearsal；
5. aggregate result、只读回归和独立结果记录另行提交；
6. 无论 directional gates pass/fail，都保留结果，禁止改条件或标签后重跑同一 rehearsal。

## 测试要求

- exact 24/6/12/3 topology；
- M0～M4 只发生冻结变更；
- M3 missing不进入ordinal midpoint；
- M4 raw/excluded/eligible counts精确；
- metric/gate directional pattern；
- bootstrap draw reuse与determinism；
- canonical self-check与re-sign forgery rejection；
- aggregate privacy；
- source mismatch/CLI default/output pre-probe；
- 0600 atomic/symlink/short-write；
- no runtime/external/real-data dependency；
- Phase-11和Phase-12A/B tracked artifacts不变。

## 解释边界与下一门禁

Rehearsal 即使通过，也只说明 Phase-12B 工具对人为注入的分歧、missing和exclusion按预期响应。
它不能证明 annotation ontology易于理解、真实 annotator能达成一致、structural index具有人类
构念效度或任何人受到伤害。

下一门禁仍是独立伦理/opt-in 审查与真人 pilot protocol，不是 runtime 接入。

Phase-12C protocol freeze commit：
`89a0f9364c80d094c82c55cfa1e9f49ceb6c5bcb`。

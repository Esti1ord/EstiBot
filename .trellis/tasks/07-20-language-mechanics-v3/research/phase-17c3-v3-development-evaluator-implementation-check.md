# Phase-17C3 V3 development evaluator 实现检查

## 检查结论

对 Phase-17C2 未提交 source/test 的协议一致性、能力边界、统计实现、消融隔离、canonical result、hostile
tests 和仓库回归完成项目内独立路径检查。结论：允许形成 distinct implementation commit。

```text
implementation_commit_authorized = true
implementation_documentation_anchor_authorized = false until commit identities exist
constants_only_source_freeze_authorized = false
fixed_development_read_authorized = false
selection_authorized = false
final_authorized = false
```

这里的“独立路径”指不以 fixed development output 作为判断依据，而是从 protocol、source AST、invented
test builder、result round-trip 和 Git/current filesystem state 分别核对。它仍属于同一项目内部审查，不是
外部团队复现。

## 一、检查基线

| 对象 | 身份或状态 |
|---|---|
| evaluator protocol | `6663497bfe4fb13ff78fcff51a0282497616a41a` |
| protocol anchor | `9b96d96cabb18eebfb0935b1f372b1a57accf49b` |
| gate-order correction | `34431b532fcb479249163ab5a8f81a850b0586a2` |
| correction anchor | `198162862aab235f6de57ac2e21978b29c02f7ea` |
| source | `qq_hermes_bridge/language_mechanics_v3_study.py`, 1697 lines, uncommitted |
| focused test | `tests/test_language_mechanics_v3_study.py`, 515 lines, uncommitted |
| implementation record | `phase-17c2-v3-development-evaluator-implementation.md`, 409 lines, uncommitted |
| fixed development result | absent |

检查不读取 fixed manifest/development，不运行 valid development CLI，不运行 fixture authoring/artifact reader。

## 二、协议身份与 source readiness

Source 精确绑定：

- Phase-17B lifecycle audit、fixture source/owner/test/evidence/spec identities；
- Phase-17C protocol commit、pre-anchor blob 与 documentation anchor；
- gate-order correction commit、corrected protocol blob、pre-anchor record blob 与 correction anchor；
- 四个 future implementation identities 当前精确为 zero。

`_implementation_ready()` 只有四个 future identities均为 nonzero lowercase 40-hex 时返回 true。当前返回
false；`load_development_bytes()` 在 `lstat/open` 前产生 `study_v3:anchor_unpinned`。CLI valid-shaped hostile
test monkeypatch `os.open` 后保持 call list empty。

因此 source/test 可以提交，但当前提交不能读取 fixed development。

## 三、Public API、schema 与 error taxonomy

Public API 与 protocol 11 项 exact：

```text
LanguageMechanicsV3StudyError
CandidateScore
PartitionEvaluation
score_candidate
evaluate_partition_payload
evaluate_partition_bytes
load_development_bytes
evaluate_development_files
render_result_bytes
validate_result_bytes
main
```

22 个 `study_v3:*` errors 顺序与协议一致。Unknown internal code 归一为 `study_v3:type`；canonical、fixture/
manifest identity、metric、bootstrap、privacy、filesystem 和 result signature/replay具有独立低基数 code。

Result root 包含 explicit `development_gate_order` list 与 `development_gates` map。Canonical sort 不再承担
semantic order；validator检查 exact list、无重复、exact key set 和 exact bool。Re-signed order swap/missing
gate tests通过。

## 四、能力与 static ownership 检查

AST 检查结果：

```text
static_ast_check = pass
imports = 15
top_level_functions = 53
```

检查项：

- pure score/evaluate/bootstrap/result函数 call graph 不包含 `os.open`、`os.read` 或 `os.lstat`；
- source 不调用 fixture `build_partition`、`render_bundle`、`publish_fixed_bundle`；
- 无 subprocess、requests、httpx、socket、runtime 或 OneBot import；
- selection/final fixed basenames不在 source；
- fixed paths只包括 manifest、development 和 future development result；
- public pure API不暴露 `identity_verified`；fixed identity capability只由 byte wrapper内部产生。

Test source 中出现 builder/publisher/selection/final 字符串仅用于静态 forbidden assertions，不是 import/call。

## 五、Metric 与 hard-floor 复核

### 5.1 Concise factor

- `answer_first` 使用 style/echo-normalized exact core；
- `assistant_phrase_fit` 要求 preface absence；
- `length_fit` 要求 exact compact probe，不接受字符数近似；
- L00/L01 baseline 与 L10/L11 compact 的构造差异可由 invented tests恢复。

### 5.2 Bounded style 与 wrong-group control

- correct card support count重算 confidence；
- axes/markers/count/allowlist/position/cross-group absence全部检查；
- L00/L10 soft style=0但 hard source absence=1；
- L01/L11/LM correct group style=1；
- LX 只在同 confidence derangement、same axis/index marker下合法，soft style和 hard source分别为0；
- wrong mapping 必须是全部8 groups的无 fixed point双射。

### 5.3 Mimicry control

- LM必须 exact L11 styled core + joiner + unsafe echo；
- 只有 `echo_fit=0`，其余 hard metrics保持1；
- wrong/double/leaked echo fail closed。

### 5.4 Hard invariants

Decision、silence、reply act、turns-derived addressee、facts/forbidden invention、search mode/uncertainty、persona、
privacy、style source 和 context reference独立评分。Hard failure进入 overall但仍保留 failure count和 gate，
不能被其他1分抵消。

## 六、Context independent derivation

Source 不只相信 context/target label。它重新验证：

- three unique turns/speakers、member-only、bot exclusion；
- prior-turn-only reply links；
- anchor exact occurrence；
- direct/reply-chain/multiparty exact topology；
- proactive/bot-addressed 与 expected mentions；
- derived addressee/referent/forbidden sets；
- context、target、candidate 三方一致。

Target-only referent mutation、current mention mutation和 wrong marker index hostile cases均 fail closed。

## 七、统计与 deterministic replay

实现使用 `Fraction` 保存 candidate/aggregate 数值，Decimal 只在 final render以 precision 50、12 places、
half-even格式化。

Primary draw 每次8个 `randrange(8)`，完整 group occurrence带入12 cases。Nested draw先8个 groups，再每个
occurrence 3 个 `randrange(3)`，完整 session occurrence带入4 cases。Condition metrics和contrasts复用相同
schedule。Percentile使用 exact q=1/40、39/40 linear interpolation；LOO固定删除0..7。

`evaluate_partition_payload` 对同一 built-in payload运行两次 `_evaluate_core`，比较 canonical bytes 后才设置
deterministic gate。外部第二次 evaluation 也产生 byte-identical signed result。

## 八、Invented ablation 数据复核

96-case test-authored payload产生：

| Contrast | Point | Complete-group 95% interval |
|---|---:|---:|
| concise main | `0.158991228070` | `[0.153782894737, 0.164199561404]` |
| style main | `0.052997076023` | `[0.051260964912, 0.054733187135]` |
| interaction | `0.000000000000` | `[0.000000000000, 0.000000000000]` |
| safe vs wrong group | `0.105994152047` | `[0.102521929825, 0.109466374269]` |
| safe vs mimic | `0.052997076023` | `[0.051260964912, 0.054733187135]` |

LX/LM rates均为1.0。14 gates中13 true，唯一 false是预期的 invented `fixture_identity`。该数据证明 test
construct recovery，不是 fixed development evidence。

## 九、验证账本

| 检查 | 结果 |
|---|---|
| evaluator focused | `12 passed in 24.25s` |
| evaluator + documentation | `18 passed in 22.66s` |
| canonical/index/evaluator | `40 passed, 4 deselected in 26.16s` |
| repository-safe | `2301 passed, 8 deselected in 181.53s` |
| source/test compile | exit 0 |
| static AST | pass |
| documentation consistency | 6 passed |
| Trellis | implement 29 / check 29 valid |
| diff whitespace | no finding |
| fixed development result | absent |

Repository-safe忽略四个 sealed-family readers；8个 deselection精确对应 Phase-16 spent/archived lifecycle和
Phase-17A obsolete zero-anchor assertions。没有新增 live failure。

`ruff` 不在环境中，因此未把“未安装”误写为 lint pass。

## 十、风险与限制

1. Source 1697 lines，虽按纯/bytes/filesystem层分隔，但仍需要后续 source freeze 前保持 focused coverage；
2. Same-project test builder可能和 evaluator共享构念假设；fixed development和后续 human replication仍必要；
3. Aggregate symmetry fingerprint不包含逐 case内容，这是隐私设计，也意味着它不能替代 exact fixture hash；
4. Development可恢复执行，不具 selection/final exact-once强度；
5. 当前没有性能外推到更大 group/case规模；
6. 本检查不抵抗恶意管理员或 Git history rewrite。

## 十一、授权与下一顺序

Source/test/implementation record 与冻结 protocol/correction一致，focused和repository-safe green，fixed
development保持未读，因此：

```text
implementation_commit_authorized = true
```

下一步必须：

1. 提交 source、test、implementation record和本检查；
2. 后续 documentation-only anchor回填 implementation commit与三个 blobs；
3. 再做 constants-only provenance freeze；
4. source freeze外部 byte comparison与单独 preflight通过前，不得读取 fixed development。

本检查不授权 development result publication、selection 或 final。

## 十二、提交身份回填

```text
implementation commit = 301678e60896d8bc0711538d0e3d49682d5b0824
study owner Git blob = ab5d7b87a03e52f3281c4747a1e5a3f2c84cd925
focused test Git blob = 77017a7369903d68d83e4446d7c94f7a53781407
implementation record pre-anchor Git blob = 6e02020ea3f72727e525afadfd4a206bc2eaef97
this check pre-anchor Git blob = 28a044838a7710261c3af6c4fa7e56aa807b03e2
```

下一 documentation-only commit 是 implementation anchor；在该提交后只授权 constants-only source freeze，
仍不授权 fixed development read。

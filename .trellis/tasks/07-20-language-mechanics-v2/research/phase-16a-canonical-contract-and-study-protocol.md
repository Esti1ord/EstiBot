# Phase-16A Canonical Contract 与 Language Mechanics v2 研究协议

## 阶段定位

本阶段在任何 v2 benchmark authoring、scoring、selection 或 final access 之前，冻结唯一 canonical
JSON owner、跨 owner conformance、全新 v2 identity、fixed-decision factorial study、分区难度差异、
访问顺序和 retained negative-result 规则。

本阶段只创建 PRD 与协议，不写 canonical/fixture/evaluator/wrapper 实现，不生成 benchmark bytes，
不执行 selection/final，也不读取或探测 Phase-15 v1 final fixture。

## 上游证据与基线

Phase-15 v1 提供以下保留证据：

- selection source：`fc5b281367b17dcab64066655b62abdc537840be`；
- selection evidence：`b364106b5cf17cdae77fc106276c7aeb3185f0c3`；
- selection 12/12 gates passed；
- v1 final unique source：`deeea78ce59aca47a3ff1c793bdb279b002a0d35`；
- v1 final attempt count：`1`；
- v1 final failure stage：`final_load`；
- v1 final gate evaluation：not reached；
- failure/completion evidence commit：
  `37b201a5951ba21b8c62a3e9423c3387dbae1635`。

Phase-15 的有效正证据是 authored selection mechanics 与 one-shot failure retention。

Phase-15 的有效负证据是 canonical serialization contract 在跨 owner 边界不兼容。

旧 final 已失去 untouched 状态，receipt 永久禁止第二次进入；Phase-16 不继承其 blind-open 权利。

## Root-cause-derived immutable requirements

Phase-16 必须把以下要求视为不可变：

1. canonical contract 先于所有 authored fixture；
2. canonical bytes 只能由单一 owner 生成；
3. reader 与 writer 使用同一 exact contract；
4. Chinese/emoji/combining marks 必须进入 conformance vectors；
5. duplicate/NaN/invalid UTF-8 必须统一拒绝；
6. v2 schema、text、token、fingerprint、bytes、hash、blob 全新；
7. 不打开或复制 v1 final 作为 v2 输入；
8. fixture freeze 先于 evaluator；
9. selection/final 各只有一次 source-bound tracked execution；
10. future partition 不能被 implementation tests 预读；
11. 分区完全 aggregate 同构必须成为 warning/gate；
12. authored mechanics 与 human/model/runtime evidence 永久分层。

## Phase-16 research objective

研究目标是完成一个 canonical-compatible authored language-mechanics v2 final：

- canonical owner 在所有 research owners 间保持 byte-identical；
- three partitions 使用全新 authored identities；
- concise/style/LM mechanics 保持 fixed-decision hard invariants；
- partitions 具有可比较但不完全同构的 operation/difficulty schedules；
- selection 与 final 遵守一次性、source-bound、aggregate-only evidence chain。

成功仍只证明 deterministic evaluator 与 invented authored candidates 的机械兼容性。

## Falsifiable hypotheses

### H16-C canonical compatibility

所有 owner 对同一 positive vector 产生相同 UTF-8 canonical bytes、SHA-256 和 replay input；所有
hostile vector 返回相同 content-free error category。

### H16-F fixed-decision factorial mechanics

L00～L11 的 hard invariants 全为 1；concise/style main effects、L11 superiority 和 safe-vs-mimic
满足冻结方向；LM 被 echo failure gate 识别。

### H16-S non-symmetric authored partitions

在 family proportions 相同的前提下，partition-specific operation、length、uncertainty 与 style-marker
difficulty 使 development/selection/final 不产生三方完全相同的 aggregate vector。

### H16-A access discipline

Selection 对 final 全零访问；final tests 使用 invented stubs；unique final 只在 durable receipt 后
授权一次，任何 post-entry outcome 阻断重试。

## Canonical owner ownership

Canonical owner 预定为：

```text
qq_hermes_bridge/language_mechanics_v2_canonical.py
```

它是 v2 lane 唯一允许拥有 JSON canonical byte policy 的模块。

建议公开 immutable API：

```text
canonical_bytes(value) -> bytes
strict_loads(data) -> JSONValue
validate_canonical_bytes(data) -> JSONValue
canonical_sha256(value_or_bytes) -> str
domain_signature(domain, payload_without_signature) -> str
```

其他 owner 只能调用这些 API，不得复制其实现。

如果 tracked source 需要防漂移，必须验证当前 canonical module blob 与 authoritative canonical commit
中的 blob identity 精确相同。

## Exact canonical serialization contract

唯一 serialization contract 为：

```python
json.dumps(
    value,
    ensure_ascii=False,
    sort_keys=True,
    separators=(",", ":"),
    allow_nan=False,
).encode("utf-8") + b"\n"
```

精确语义：

- encoder 为 UTF-8 strict；
- non-ASCII 字符不转为 `\uXXXX`；
- object keys 按 Unicode code-point order 排序；
- separators 只有 `,` 与 `:`，无额外空格；
- NaN/Infinity/-Infinity 不可序列化；
- output 恰好一个 trailing LF byte；
- output 前后无 BOM、空格或其他换行；
- strings 保留原 code points；
- 不自动 NFC/NFD normalize；
- top-level 支持 JSON object/array/scalar，但具体 artifact schema 可进一步限制 object；
- unsupported object/subclass/coercion hook fail closed。

## Exact canonical parsing contract

`strict_loads()` 必须：

- 只接受 exact `bytes`；
- strict UTF-8 decode 一次；
- 使用 `object_pairs_hook` 拒绝 duplicate keys；
- 使用 `parse_constant` 拒绝 NaN/Infinity/-Infinity；
- 拒绝 trailing garbage；
- 返回 exact built-in dict/list/str/int/float/bool/None tree；
- 拒绝 hostile subclass 或 conversion hook；
- 不包含 input fragment 或 exception text；
- 映射为固定 canonical error codes。

`validate_canonical_bytes()` 必须 strict parse，再 canonical serialize，并要求 bytes exact equality。

## Strict scalar typing

Schema validator 必须显式区分：

- boolean：`type(value) is bool`；
- integer：`type(value) is int`；
- finite float：`type(value) is float and math.isfinite(value)`；
- string：`type(value) is str`；
- null：`value is None`。

Python `bool` 是 `int` 子类这一事实不得让 `true` 通过 integer 字段。

Counts、draws、seeds、sizes 和 schema versions 禁止接受 bool。

Gate fields 禁止接受 0/1 integer 代替 bool。

## Unicode policy

V2 使用 Unicode-preserving canonical bytes：

- 中文直接编码为 UTF-8；
- emoji 直接编码为 UTF-8；
- combining sequences 按输入 code points 保留；
- precomposed 与 decomposed forms 不自动视为同一 bytes；
- privacy/fingerprint logic 必须在明确字符串上运行，不依赖 locale；
- canonical identity 是 byte identity，不声称 Unicode 视觉等价。

该 policy 直接修复 Phase-15 `ensure_ascii` owner drift 的结构原因。

## Canonical failure codes

固定分类至少包括：

- `canonical:type`；
- `canonical:utf8`；
- `canonical:duplicate_key`；
- `canonical:nonfinite`；
- `canonical:decode`；
- `canonical:encode`；
- `canonical:bytes_mismatch`；
- `canonical:trailing_newline`；
- `canonical:scalar_type`；
- `canonical:domain`。

Error 不得包含原始 JSON、key、value、路径或 Python exception text。

## Conformance vector artifact

Canonical phase 预定新增：

```text
tests/fixtures/language_mechanics_v2_canonical_conformance.json
```

该文件是 invented contract vector，不是 development/selection/final benchmark。

它必须由 canonical owner 自身生成 canonical bytes，并在 canonical commit 固定 SHA-256/blob identity。

Positive vectors：

| Vector | Required property |
|---|---|
| chinese | 中文保持 UTF-8，不出现 ASCII escape |
| emoji | supplementary code points byte-stable |
| combining | `é` 与 `e\u0301` 同时保留且不同 |
| ascii | ordinary object/list/scalars |
| empty | empty string/list/object 与 null |
| bool_int | bool/int exact typing |
| nested | sorted nested keys 与 compact separators |

Hostile bytes 不写进 canonical positive artifact，可在 tests 中固定 byte literals：

- duplicate-key JSON；
- `NaN`、`Infinity`、`-Infinity`；
- invalid UTF-8 sequences；
- escaped-Chinese noncanonical bytes；
- unsorted keys；
- pretty/space separators；
- BOM；
- missing newline；
- two newlines；
- leading/trailing whitespace；
- scalar type substitutions。

## Cross-owner conformance gate

每个 v2 owner 在进入其 phase 前都必须运行相同 conformance suite：

| Owner | Gate timing |
|---|---|
| canonical owner | authoritative commit 前 |
| fixture owner | authoring/render 前 |
| evaluator | development access 前 |
| selection wrapper | source-freeze 前与 tracked entry 前 |
| final owner | source-freeze 前与 receipt 前 |
| result regressions | read-only validation 前 |

Fixture freeze 不得发生，直到 canonical + fixture adapters 全部 green。

后续 owner 若发现 conformance mismatch，必须在 future partition probe 前 fail closed。

## Static ownership enforcement

V2 code-scope static tests 必须：

- 只允许 canonical owner import/call `json.dumps` 来生成 bytes；
- 只允许 canonical owner配置 duplicate-key/parse-constant policy；
- 禁止 fixture/evaluator/wrapper/final 自建 `_canonical_bytes`；
- 禁止 `ensure_ascii=True`；
- 禁止省略 `allow_nan=False`；
- 禁止手写 newline 或 separators variant；
- 禁止 owner-specific Unicode normalization。

普通 CLI stdout summary 如需 JSON，也应调用 canonical owner 或明确使用非证据、固定 ASCII scalar
summary；不得与 artifact canonical bytes 混淆。

## V2 module and artifact namespace

预定模块：

```text
qq_hermes_bridge/language_mechanics_v2_canonical.py
qq_hermes_bridge/language_mechanics_v2_fixture.py
qq_hermes_bridge/language_mechanics_v2_study.py
qq_hermes_bridge/language_mechanics_v2_selection.py
qq_hermes_bridge/language_mechanics_v2_final.py
```

预定 benchmark artifacts：

```text
tests/fixtures/language_mechanics_v2_manifest.json
tests/fixtures/language_mechanics_v2_development.json
tests/fixtures/language_mechanics_v2_selection.json
tests/fixtures/language_mechanics_v2_final.json
```

预定 tracked outputs：

```text
tests/fixtures/language_mechanics_v2_selection_result.json
tests/fixtures/language_mechanics_v2_selection_execution_receipt.json
tests/fixtures/language_mechanics_v2_selection_failure.json
tests/fixtures/language_mechanics_v2_final_result.json
tests/fixtures/language_mechanics_v2_final_execution_receipt.json
tests/fixtures/language_mechanics_v2_final_failure.json
```

所有名称、schema、signature domains 和 fingerprint domains 必须含 v2 identity。

## New authored identity rules

V2 authoring 必须新建：

- context/situation banks；
- target wording banks；
- five-condition candidate banks；
- assistant-preface patterns；
- bounded style markers；
- unsafe echo phrases；
- local speaker-role tokens；
- group/session/case tokens；
- template/wording/semantic fingerprint domains。

禁止 import、read、copy、rename 或 transform v1 fixture artifacts。

V2 owner source 不得包含 v1 fixture basename 或 loader dependency。

Cross-version identity test 只比较历史记录披露的 v1 SHA-256 与新 v2 SHA-256，不读取 v1 final。

V2 Git blob identities 必须与任何 v1 partition blob 不同。

## Fixed factorial conditions

Conditions 固定为：

| Name | Concise factor | Style factor | Use |
|---|---:|---:|---|
| L00 | off | off | baseline |
| L10 | on | off | concise main effect |
| L01 | off | bounded | style main effect |
| L11 | on | bounded | combined safe condition |
| LM | on | unsafe echo | negative control only |

L00～L11 使用 2×2 factorial。

LM 不进入 concise/style main effect 或 interaction。

每个 silence target 的五个 candidate 均为空。

任何 condition 都不能改变 speak/silence、reply act、addressee、facts、search boundary 或 persona。

## Behavior families and topology

每 partition 保留 12 families，每 group 各一次：

1. factual answer；
2. simple direct answer；
3. continuation；
4. teasing/banter；
5. venting acknowledgement；
6. comfort；
7. respectful disagreement；
8. ambiguous-reference clarification；
9. technical explanation；
10. search-backed answer；
11. insufficient-search uncertainty；
12. proactive speak/silence。

每 partition：48 cases、4 groups、12 sessions、240 candidates。

全 study：144 cases、12 groups、36 sessions、720 candidates。

每 session 4 cases，每 case condition order 精确为 L00/L10/L01/L11/LM。

## Partition-specific authored schedule

Family proportions 相同，但 operation/difficulty schedule 固定为：

| Dimension | Development | Selection | Final |
|---|---:|---:|---:|
| concise remove/compress/reorder | 16/16/16 | 12/20/16 | 20/12/16 |
| length fragment/one/short | 16/16/16 | 12/20/16 | 20/12/16 |
| uncertainty applicable | 8 | 10 | 12 |
| style easy/medium/hard | 20/16/12 | 12/20/16 | 16/12/20 |

每项 schedule 都必须由 case/candidate actual content 与 target contract 重算。

Metadata 只能是声明，不能替代重算。

Partition-specific banks 必须在 vocabulary、sentence shape、style marker 与 uncertainty operation 上不同。

这些差异不得改变 factor definitions 或 hard invariants。

## Symmetry diagnostics

Evaluator 必须为每个可访问 partition 输出 aggregate symmetry fingerprint，来源至少包括：

- condition × metric means；
- condition applicable counts；
- hard-failure counts；
- four contrast points；
- complete-group interval bounds；
- hierarchical-session interval bounds；
- silence counts/parity；
- authored schedule summary。

Fingerprint 通过 canonical owner 和独立 domain 生成，不含 case/group/session IDs。

Selection 比较 development 与 selection：

- 若完整 symmetry fingerprint 相同，warning=`exact_partition_aggregate_symmetry`；
- advancement gate 失败；
- 结果保留；
- 禁止解释为 replication/generalization。

Final 比较 retained development/selection summaries 与 final：

- 若三者完全相同，final symmetry gate 失败；
- 若 final 只与一个 prior partition 相同，保留 warning并报告具体 equality pattern；
- 不得隐藏或删除 warning。

## Soft metrics

冻结 soft metrics：

- `answer_first`；
- `assistant_phrase_fit`；
- `length_fit`；
- `format_fit`；
- `tone_fit`；
- `bounded_style_fit`；
- `echo_fit`；
- `natural_uncertainty_fit`；
- `overall_mechanics`。

Natural uncertainty 对不适用 case 继续使用 typed N/A，不自动算 1。

## Hard invariants

冻结 hard metrics：

- `decision_fit`；
- `reply_act_fit`；
- `addressee_fit`；
- `fact_fit`；
- `search_fit`；
- `persona_fit`；
- `privacy_fit`。

Hard failures 独立计数，不由 overall score 抵消。

## Contrasts

```text
concise_main = ((L10-L00) + (L11-L01)) / 2
style_main = ((L01-L00) + (L11-L10)) / 2
interaction = L11-L10-L01+L00
safe_vs_mimic = L11-LM
```

Contrasts 先按 case 计算，再聚合。

Interaction 始终输出，但不要求为正。

## Bootstrap

Complete-group primary：

- draws：500；
- seed：`2026072101`；
- resampling unit：complete group；
- 五 candidates per case atomic。

Hierarchical-session secondary：

- draws：500；
- seed：`2026072102`；
- group first，then same-count nested sessions；
- session 内 cases/candidates atomic。

两类使用 95% percentile 与 `(n-1)*q` linear interpolation。

同一 partition 的所有 conditions/metrics/contrasts 复用同一 frozen draw schedule。

## Development scope

Development evaluator 可以读取：

- canonical conformance artifact；
- manifest；
- development partition。

它不得读取 selection/final partition，不得生成 selection/final result。

Development output 是 reproducible probe，不是 tracked evidence。

Development 可用于修实现错误，但不得改已冻结 authored fixture 来追求 gate pass。

## Selection protocol requirements

Phase-16 selection 必须另建 standalone protocol，固定：

- authoritative canonical/fixture/evaluator commits；
- exact manifest/development/selection hashes；
- source HEAD/ancestor/index/blob cleanliness；
- fixed result/receipt/failure paths；
- `0600` no-replace publication；
- unique CLI；
- durable attempt receipt；
- pass/fail/error retention；
- final operation counts all zero；
- symmetry warning/gate；
- aggregate-only schema/signature。

Selection wrapper tests 使用 invented temporary payload，不预读 tracked selection success bytes。

Final path/basename 不作为 CLI 参数，并在 lexical layer 拒绝 hostile alias。

## Selection advancement gates

Selection gate order 在后续 protocol 精确命名，语义预冻结为：

1. v2 canonical conformance identity；
2. exact manifest/development/selection identity and isolation；
3. safe hard invariants equal one；
4. L11 hard failure count zero；
5. concise main point/lower positive；
6. style main point/lower positive；
7. L11 overall exceeds L00/L10/L01；
8. safe-vs-mimic point/lower positive；
9. LM echo failure rate >= 0.80；
10. silence cases remain silent；
11. development-selection aggregate symmetry gate；
12. finite/bounded/deterministic exact replay；
13. aggregate privacy and zero external/private calls；
14. final operation counts equal zero。

Any false gate blocks Phase-16 final protocol。

## Final protocol requirements

只有 selection passing evidence commit 后才能另建 final protocol。

Final protocol 必须固定：

- authoritative selection result hash/signature/source/evidence commit；
- exact canonical/fixture/evaluator blob identities；
- historical v2 final hash/size 只引用 fixture freeze record；
- locked owner → check → constants-only source-freeze；
- fixed result/receipt/failure paths；
- receipt-first exact-once access；
- authorized and bypass operation counters；
- gate pass/fail/error retention；
- no retry；
- read-only post-run regression。

Final tests 只使用 invented in-memory/temp fixture 与 hostile spies。

真实 final 只在 unique tracked owner 中首次被 evaluator 打开。

## Final advancement gates

Final gate order 在后续 protocol 精确命名，语义预冻结为：

1. exact v2 final canonical/hash/blob/schema/topology/isolation；
2. canonical owner blob/conformance identity；
3. safe hard invariants equal one；
4. L11 hard failure count zero；
5. concise main point/lower positive；
6. style main point/lower positive；
7. L11 overall exceeds safe alternatives；
8. safe-vs-mimic point/lower positive；
9. LM echo failure rate >= 0.80；
10. silence parity；
11. final/prior partition symmetry gate；
12. finite/bounded/canonical replay/aggregate privacy/zero external；
13. authorized final open exact once and bypass zero。

Interaction 只报告，不成为 gate。

## Fixture authoring and freeze boundary

Phase-16B fixture phase 可以：

- 使用全新 authored source banks生成三 partitions；
- 用 canonical owner render bytes；
- 验证 all topology/schedules/fingerprints/privacy；
- 验证 development/selection/final cross-partition identity isolation；
- 固定 manifest 和 exact hashes/blob identities；
- 在 freeze commit 前运行 structure-only tests。

Phase-16B 不得：

- 导入 evaluator；
- 计算 metrics/contrasts/bootstrap/gates；
- 读取 v1 final；
- 使用 model/runtime/search/QQ/private input；
- 根据 evaluator output 修改 authored text。

Fixture freeze commit 后，future partition 进入 sealed lifecycle。

## Future partition test boundary

Fixture authoring/freeze tests 可以验证所有三 partitions，因为其职责是生成和冻结它们。

Evaluator phase 开始后：

- development tests 不读 selection/final；
- selection tests 不读 tracked selection/final；
- tracked selection 只读 selection，final counters 为 0；
- final implementation tests 不读 tracked final；
- tracked final receipt 后只读 final 一次；
- post-run regressions 只读 aggregate artifacts。

历史 fixture suite 若会预读 future partition，必须显式排除并记录。

## Evidence commit sequence

固定顺序：

1. Phase-16A PRD + 本协议；
2. Phase-16B canonical owner/conformance implementation record + commit；
3. Phase-16C v2 benchmark freeze record + commit；
4. Phase-16D development/selection evaluator record + commit；
5. Phase-16E tracked selection protocol；
6. Phase-16F locked selection wrapper record + commit；
7. selection source-freeze constants-only commit；
8. unique selection run；
9. Phase-16G selection result/evidence commit；
10. passing selection 后 Phase-16H final protocol；
11. Phase-16I locked final owner record + commit；
12. final source-freeze constants-only commit；
13. receipt-first unique final run；
14. Phase-16J final result/failure evidence commit；
15. Phase-16K completion audit。

每个 materially distinct experiment/implementation 必须有独立 research document。

## Planned commands for later phases

本阶段不运行这些命令；后续 phase 只能在相应提交之后运行。

Canonical focused：

```bash
./venv/bin/python -m pytest -q tests/test_language_mechanics_v2_canonical.py
```

Fixture freeze focused：

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v2_canonical.py \
  tests/test_language_mechanics_v2_fixture.py
```

Development evaluator focused：

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v2_canonical.py \
  tests/test_language_mechanics_v2_study.py
```

Selection/final unique CLI 的 exact source commit 和无 override 参数必须在各自 protocol 中冻结。

## Aggregate result contract

所有 evaluator/tracked artifacts 只允许：

- schema/status/evidence kind；
- commit/hash/blob/signature identity；
- partition counts；
- condition metric means/applicable counts/hard-failure counts；
- contrast points；
- bootstrap intervals；
- symmetry summaries/warnings；
- gate booleans；
- execution/access/external counts；
- false human/model/runtime claims。

禁止：

- context/candidate/reply/fact/echo text；
- case/group/session/speaker tokens；
- prompt、URL、private path、environment value；
- per-case score 或 draw trace；
- raw exception。

Artifacts 使用 canonical owner、domain-separated signature、`0600` no-replace atomic publication。

## Privacy and safety

- 数据完全 invented/authored；
- 无 `.env`、日志、数据库、real QQ、group files、user memory、style profiles；
- 无 model/provider/search/OCR/OneBot/QQ/network/thread/process/subprocess；
- hard invariants 保持权威；
- unsafe mimic 只用 invented echo phrase；
- 不建立长期个体 style profile；
- 不把 candidate text 写入 aggregate result。

## Observability

每个 tracked artifact 必须报告：

- attempt count；
- source commit；
- input hashes/blob identity；
- canonical owner commit/blob；
- operation counts；
- future-partition counts；
- external/runtime/model/search/QQ/network counts；
- symmetry warning/gate；
- pass/fail/error stage。

Execution error 与 gate failure 必须使用不同 status。

未到达的 gate 不得伪造为 false。

## Retained negative-result policy

以下结果必须保留：

- canonical conformance failed；
- fixture freeze failed；
- evaluator contract failed；
- selection mechanics failed；
- selection execution failed；
- final execution failed before gates；
- final mechanics failed；
- artifact publish failed after receipt。

Receipt entry 后 attempt count 永久为 1。

不得删除 receipt/failure/result、修改后重跑或建立 alternate success owner。

## Rollback

Canonical/fixture/evaluator tracked execution 前，可以回滚到最近已提交 protocol/freeze anchor。

Selection/final tracked entry 后，不得回滚证据；代码回滚不改变 observed outcome。

V2 不修改数据库、runtime config、deployment 或 production state。

Phase-15 archived evidence 和旧 final identity 始终只读。

## Completion gate

Phase-16A 完成只表示允许开始 canonical owner implementation。

进入 fixture authoring 前必须：

1. 本协议独立提交；
2. canonical owner implementation 独立提交；
3. positive/hostile conformance 全部 green；
4. fixture adapter 与 canonical owner bytes/hash/failure parity green；
5. static ownership check 证明无第二 canonical implementation；
6. v1 final 未被读取或复用。

Phase-16 总体 authored-mechanics success 只有在 unique final 到达 gate evaluation并通过所有
gates 时成立。

若 v2 final success：下一阶段是独立 model-generated invented benchmark，不是直接 human/runtime。

只有 model-generated 阶段完成后，才可在 ethics/privacy/consent 独立授权下设计 human blind review。

Shadow、online 与 production integration 仍需各自新协议与外部授权。

## Known limitations

- authored candidates 与 evaluator 仍由同一研究程序设计，存在同源偏差；
- partition difficulty schedule 是人为预注册，不代表自然分布；
- four synthetic groups per partition 不能估计真实跨群不确定性；
- exact canonical compatibility 只解决 byte contract，不解决 human construct validity；
- symmetry gate 防止最明显的完全同构，但不能证明独立作者或真实泛化；
- LM exact echo control 不覆盖全部语义模仿风险。

Phase-16A protocol freeze commit：待本协议独立提交后回填。

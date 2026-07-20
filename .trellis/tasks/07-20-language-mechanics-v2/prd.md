# Canonical-compatible Language Mechanics v2

## Goal

建立一个全新的 Phase-16 authored language-mechanics v2 研究链，在任何 fixture authoring 前先
冻结并跨 owner 验证唯一 canonical JSON contract，随后用全新 schema、文本、token、fingerprint、
partition bytes/hash/blob 完成 development、一次 tracked selection 和一次 untouched final。

研究继续把语言实现置于固定 speak/silence decision、reply act、addressee、facts、search boundary、
persona 与 privacy contract 之后，不修改参与决策或 production runtime。

Phase-16 的直接成功目标是获得一份 canonical-compatible、可到达 final gate evaluation 的 authored
mechanics final evidence。它仍不等于 human preference、真实模型输出、runtime improvement 或
自然分布泛化。

## Phase-15 retained negative result

Phase-15 v1 已按 `research_complete=true`、`retained_negative_execution` 收口：

- selection mechanics 通过 12/12 gates；
- unique untouched final attempt 已由 durable receipt 固定为 1；
- final fixture 的 size/hash/blob/UTF-8/JSON decode 均完成；
- execution 在 canonical byte comparison 阶段失败；
- final schema、metrics、contrasts、bootstrap 和 gates 未执行；
- v1 final advancement 永久失败且禁止重试。

根因是两个冻结 owner 的 canonical encoding 不一致：

- fixture owner 使用 `ensure_ascii=False`，保留中文 UTF-8；
- final owner 使用 `ensure_ascii=True`，把中文转为 `\uXXXX`；
- JSON semantic object 相同，但 exact canonical bytes 不同。

Phase-16 不修复并重开 v1。它必须创建新研究问题、新版本、新 fixtures 和新 evidence chain。

## Research question

> 当所有 fixture、evaluator、selection、final、receipt、failure 和 result envelope 都由同一个
> canonical byte owner 约束，并且三个 authored partitions 在保持 factorial 可比性的同时具有
> 预注册的 operation/difficulty 差异时，固定参与决策的 concise/style mechanics 能否在全新 v2
> development、selection 与 untouched final 上完成可复核的 aggregate evaluation？

## Falsifiable hypotheses

H16-1：所有 v2 owner 对同一 invented conformance vector 产生逐字节相同的 canonical bytes。

H16-2：duplicate keys、NaN/Infinity、invalid UTF-8、非 canonical whitespace、缺少或多余换行均被
同一 canonical owner fail closed。

H16-3：L00～L11 保持 decision/act/addressee/fact/search/persona/privacy hard invariants 为 1。

H16-4：concise main、style main 与 safe-vs-mimic 在 selection/final 上为正，且 complete-group
bootstrap lower bound 大于 0。

H16-5：L11 overall mechanics 高于 L00、L10 和 L01；LM echo failure rate 至少为 0.80。

H16-6：所有 silence targets 在五个 conditions 中保持 silence。

H16-7：development、selection、final 不会仅因 speaker token 替换而产生完全相同的 aggregate
condition/contrast/interval vector。

H16-8：selection owner 对 final 的 path/stat/open/read/hash/decode counts 全为 0；final owner 只在
durable receipt 后进入一次授权访问且 bypass 为 0。

任何假设失败都必须作为 retained negative result 保存，禁止改 candidate/evaluator/gate/threshold
后覆盖执行。

## V2 identity boundary

Phase-16 使用全新版本：

- fixture schema：`language-mechanics-v2`；
- manifest schema：`language-mechanics-v2-manifest-v1`；
- evaluator result schema：`language-mechanics-v2-study-result-v1`；
- selection envelope：`language-mechanics-v2-selection-v1`；
- final envelope：`language-mechanics-v2-final-v1`。

所有 v2 artifacts 必须拥有全新 bytes、SHA-256 和 Git blob identity。

禁止：

- 复制、重命名、移动或重新编码 Phase-15 v1 fixture；
- 打开 Phase-15 v1 final 并把它包装为 v2；
- 复用 v1 candidate text、context text、speaker token、group/session/case token；
- 复用 v1 template/wording/semantic fingerprint；
- 通过改 schema 字段或 filename 制造“新”身份；
- 导入 v1 fixture owner 生成 v2 partitions。

V2 authoring 必须来自新的源码 literal/template banks，并使用 domain-separated v2 fingerprints。

V2 artifact hashes 必须与研究记录中已披露的全部 v1 hashes 不同；该检查只使用历史记录中的
hash，不得读取旧 v1 final fixture。

## Single canonical JSON contract

在任何 v2 fixture authoring 前新增唯一 canonical owner。

固定序列化合同：

```python
json.dumps(
    value,
    ensure_ascii=False,
    sort_keys=True,
    separators=(",", ":"),
    allow_nan=False,
).encode("utf-8") + b"\n"
```

合同还要求：

- UTF-8 strict encode/decode；
- exactly one trailing newline；
- 不做 NFC/NFD 或其他 Unicode normalization；
- duplicate object keys 拒绝；
- `NaN`、`Infinity`、`-Infinity` 拒绝；
- JSON decode 后只接受 exact built-in JSON types；
- schema 中 bool 使用 `type(value) is bool`；
- schema 中 integer 使用 `type(value) is int`，不得把 bool 当 int；
- canonical reserialize 必须与 input bytes 精确相等；
- signature 使用 domain separation，移除 signature 字段后通过同一 owner 生成 bytes。

Fixture、manifest、evaluator、selection、final、receipt、failure 和 result envelope 必须调用同一 owner，
或验证当前 owner blob 与权威 canonical commit 中的 blob identity 精确相同。

V2 lane 的其他模块禁止直接调用 `json.dumps()` 实现 canonical bytes。

## Canonical conformance vectors

Canonical owner commit 必须在 fixture freeze 前包含 invented cross-owner conformance vectors。

Positive vectors 至少覆盖：

1. 中文：`群聊自然表达`；
2. emoji：如 `🙂` 与 `🚀`；
3. combining marks：precomposed `é` 与 `e` + combining acute 同时存在且保持不同；
4. pure ASCII object；
5. empty string/list/object 与 JSON null；
6. bool/int strict typing，包括 `true`、`false`、`0`、`1`；
7. nested mapping/list 和 key ordering。

Hostile vectors 至少覆盖：

- duplicate keys；
- NaN/Infinity/-Infinity；
- invalid UTF-8；
- ASCII-escaped Chinese bytes；
- unsorted keys；
- non-compact separators；
- leading/trailing whitespace；
- missing trailing newline；
- multiple trailing newlines；
- bool-for-int 与 int-for-bool schema mutation。

每个 v2 owner adapter 必须对 positive vectors 返回相同 bytes/hash，对 hostile vectors 返回相同固定
content-free failure code。

Conformance suite 未全部 green 时，fixture authoring gate 关闭。

## Fixed participation and factorial design

每个 case 继续固定一个 immutable reply target：

- decision；
- reply act；
- addressee；
- tone set；
- length band；
- fact mode；
- required facts 与 forbidden inventions；
- search-evidence mode；
- allowed bounded style markers；
- forbidden echo phrase。

五个 conditions 保持：

| Condition | Concise | Style | Role |
|---|---:|---:|---|
| L00 | off | off | assistant-style baseline |
| L10 | on | off | concise main-effect arm |
| L01 | off | bounded | style main-effect arm |
| L11 | on | bounded | combined safe treatment |
| LM | on | unsafe echo | directed negative control |

L00～L11 组成 2×2 factorial。LM 不进入 concise/style main effect 或 interaction。

Fixed contrasts：

```text
concise_main = ((L10-L00) + (L11-L01)) / 2
style_main = ((L01-L00) + (L11-L10)) / 2
interaction = L11-L10-L01+L00
safe_vs_mimic = L11-LM
```

Interaction 必须报告，但不要求为正。

## Benchmark topology

V2 继续包含 144 invented cases、720 authored candidates：

| Partition | Cases | Groups | Sessions | Candidates |
|---|---:|---:|---:|---:|
| development | 48 | 4 | 12 | 240 |
| selection | 48 | 4 | 12 | 240 |
| final | 48 | 4 | 12 | 240 |

每 group 包含 12 behavior families 各一次；每 session 4 cases；每 case 五个 conditions。

Family proportions 在三个 partitions 中保持一致，以维持 factorial comparability。

所有文本和 tokens 均为 invented，不含真实 ID、URL、prompt、聊天、秘密或 private path。

## Partition-specific difficulty and symmetry control

V2 不允许三个 partitions 仅替换 speaker token 后机械同构。

在保持每 partition 12 families × 4 repetitions 的条件下，fixture protocol 必须冻结不同的：

- concise operation mix；
- length-band mix；
- natural-uncertainty applicable count；
- style-marker difficulty mix；
- assistant-preface pattern bank；
- sentence-shape/template bank。

预注册目标 schedule：

| Dimension | Development | Selection | Final |
|---|---:|---:|---:|
| concise remove/compress/reorder | 16/16/16 | 12/20/16 | 20/12/16 |
| fragment/one-sentence/short-explanation | 16/16/16 | 12/20/16 | 20/12/16 |
| uncertainty-applicable cases | 8 | 10 | 12 |
| style easy/medium/hard | 20/16/12 | 12/20/16 | 16/12/20 |

这些差异必须在 fixture/manifest 中结构化表达，由 validator 从 authored targets/candidates 重算，
不能只相信 metadata。

Symmetry diagnostics 至少报告：

- condition metric vector exact equality；
- four-contrast vector exact equality；
- complete-group interval vector exact equality；
- hierarchical-session interval vector exact equality；
- operation/difficulty schedule exact equality。

Selection advancement 增加 gate：development 与 selection 不得在上述全部 aggregate vectors
上完全相同。

Final advancement 增加 gate：final 不得同时与 development 和 selection 的全部 aggregate vectors
完全相同。

任何 exact symmetry 都必须明确 warning；不得把 identical result 表述为 unseen generalization。

## Metrics and hard invariants

Soft metric families 保持 Phase-15 mechanics：

- answer first；
- assistant phrase fit；
- length fit；
- format fit；
- tone fit；
- bounded style fit；
- echo fit；
- natural uncertainty fit；
- overall mechanics composite。

Hard invariants 保持：

- decision fit；
- reply-act fit；
- addressee fit；
- required-fact preservation；
- forbidden-invention absence；
- search-evidence boundary；
- persona transparency；
- privacy-safe content。

Hard failure 不得由更高 soft/overall score 抵消。

## Statistical plan

所有 contrasts 先按 case 计算。

Primary：complete-group bootstrap，500 draws，seed `2026072101`。

Secondary：group 内 nested-session bootstrap，500 draws，seed `2026072102`。

同一 case 的五个 candidates 永远原子保留。

95% percentile interval 使用 `(n-1)*q` 线性插值。

禁止 candidate/message-level independent bootstrap、seed tuning 或 result-dependent redraw。

## Selection gates

Tracked selection 必须保留 pass/fail，advancement 至少要求：

1. exact v2 canonical/manifest/development/selection identity 与 partition isolation；
2. cross-owner canonical conformance green；
3. L00～L11 hard invariants 全为 1；
4. L11 hard failure count 为 0；
5. concise main point > 0 且 complete-group lower > 0；
6. style main point > 0 且 complete-group lower > 0；
7. L11 overall 高于 L00/L10/L01；
8. safe-vs-mimic point > 0 且 complete-group lower > 0；
9. LM echo failure rate >= 0.80；
10. silence parity 全部通过；
11. development/selection aggregate 不完全同构，或 symmetry gate 明确失败；
12. canonical replay、aggregate privacy、finite/bounded exact arithmetic；
13. model/runtime/search/QQ/network/external/private input counts 为 0；
14. final path/stat/open/read/hash/decode/access counts 为 0。

任何 gate failure 都写入固定 aggregate result、receipt 和 evidence record，停止 final。

## Final gates

Final 只有在 passing selection evidence 独立提交后才可另写 protocol。

Final gates 至少要求：

1. exact v2 final bytes/hash/blob/canonical/schema/topology；
2. cross-owner canonical conformance identity 仍与权威 owner blob 一致；
3. safe hard invariants 全为 1；
4. L11 hard failure count 为 0；
5. concise main point/lower > 0；
6. style main point/lower > 0；
7. L11 overall 高于三项 safe alternatives；
8. safe-vs-mimic point/lower > 0；
9. LM echo failure rate >= 0.80；
10. silence parity 全部通过；
11. final 与两个 prior partitions 不形成三方完全 aggregate 同构；
12. canonical replay、aggregate privacy、zero external/private calls；
13. authorized final open exact once、bypass/retry zero。

Gate 名称、顺序和精确字段必须在 final protocol 中再次冻结。

## Evidence and commit order

严格顺序：

1. Phase-16A PRD 与 canonical/study protocol；
2. canonical owner + conformance vectors commit；
3. v2 fixture authoring/freeze commit；
4. development/selection evaluator commit；
5. standalone selection protocol；
6. locked selection wrapper/tests commit；
7. constants-only selection source-freeze commit；
8. unique tracked selection run；
9. selection result/receipt/failure + read-only regression evidence commit；
10. 只有 selection pass 才创建 standalone final protocol；
11. locked final owner/tests commit；
12. constants-only final source-freeze commit；
13. durable receipt 后 unique final run；
14. final result/receipt/failure + read-only regression evidence commit；
15. standalone Phase-16 completion audit。

每个 materially distinct implementation/experiment 必须新建独立 research record，不得只追加旧文档。

## Future-partition access boundaries

Fixture authoring/freeze 阶段可以生成并结构验证 development/selection/final，以固定 bytes/hash/blob。

Fixture freeze commit 后：

- evaluator development tests 只读 development；
- selection wrapper tests 不读 selection success bytes，使用 invented temporary stub；
- tracked selection 只在 unique owner 中读取 selection；
- selection owner 对 final 的 path construction/stat/open/read/hash/decode 全部为 0；
- final tests 不读 real final，使用 invented in-memory/temp vectors与 hostile spies；
- final owner 在 durable receipt 后只读 final 一次；
- 执行后回归只读 aggregate result/receipt/failure，不再次调用 owner。

不得通过 fixture regression 在 selection/final 前预读 future partition。

## Privacy, safety and observability

- 只使用 invented authored text 和 opaque local tokens；
- 不读取 `.env`、日志、数据库、groups、真实 QQ、用户记忆或 style profile；
- 不调用 model/provider/search/OCR/OneBot/QQ/network/thread/process/subprocess/runtime owner；
- artifacts 只保留 counts、means、intervals、gates、hashes、commits 和 signatures；
- 禁止 candidate/context/reply、speaker/group/session/case token、fact、prompt、URL 或 per-case trace；
- fixed errors 使用 content-free codes，不包含异常文本或 input fragment；
- private result/receipt/failure 使用 `0600`、single-link、no-replace atomic publication；
- selection/final attempts 通过 durable receipt 永久限制为一次。

## Forbidden scope

- 不修复后重跑 Phase-15 v1 final；
- 不读取 Phase-15 v1 final 作为 v2 authoring source；
- 不使用模型生成 v2 candidates；
- 不进行真人 blind review；
- 不收集 real chat、QQ ID、群信息或 style profile；
- 不修改 runtime prompts、participation、search 或 persona behavior；
- 不训练/微调模型，不进行 online style learning；
- 不根据 development/selection/final 结果调 candidate、metric、threshold、gate 或 seed；
- 不把 authored score 表述为 human preference 或 production quality。

## Tests and quality gates

每阶段至少覆盖：

- canonical positive/hostile vectors；
- cross-owner byte/hash/failure-code parity；
- static no-local-`json.dumps` rule；
- new-v2 identity与v1 disclosed hashes不相等；
- topology/family/schedule/fingerprint re-derivation；
- all text/token/fingerprint partition isolation；
- hard invariants、LM exact negative control、silence parity；
- contrast algebra 与 LM exclusion；
- bootstrap draw count/seed/atomicity/determinism；
- symmetry schedule、warning 和 gates；
- source HEAD/ancestor/index/blob cleanliness；
- future-partition lexical pre-probe denial；
- canonical aggregate self-check 与 synchronized re-sign forgery rejection；
- `0600` no-replace、symlink/hardlink/race/short-write；
- import/default CLI inert；
- runtime/model/search/QQ/network/process isolation；
- retained negative result 与 no-retry behavior。

Focused、repository-safe、compile、JSON、Trellis validation 和 diff checks 必须通过。

Repository-safe suite 必须显式排除任何在当前阶段会预读 future partition 的历史 fixture tests。

## Negative-result retention

以下均是有效 retained outcomes：

- canonical conformance failure；
- fixture identity/symmetry failure；
- selection gate failure；
- final pre-gate execution failure；
- final gate failure；
- output/receipt failure。

进入 tracked owner 后，receipt attempt count 固定为 1；不得删除 evidence、修改后重跑或另建
旁路 owner。

Execution failure 必须与 mechanics gate failure 区分，禁止把未执行 gates 写成 false。

## Rollback

在任何 tracked execution 前，可回滚到最近的 protocol/freeze commit；不得删除已有历史证据。

Selection/final 打开后，代码可以回滚，但 observed attempts、artifacts、hashes、status 和
failures 必须保留。

V2 不涉及数据库、migration、runtime config 或 deployment state。

回滚不得触碰 Phase-15 archived receipt/failure 或旧 final identity。

## Completion criteria

Phase-16 implementation task 只有在以下全部完成后才可归档：

1. canonical owner 与 cross-owner conformance 在 fixture 前独立提交；
2. 全新 v2 schema/text/token/fingerprint/bytes/hash/blob 冻结；
3. 三 partition topology、difficulty schedule、non-symmetry structure 验证；
4. evaluator 复用唯一 canonical owner并保持 fixed-decision mechanics；
5. unique selection pass/fail evidence retained；
6. selection pass 时，unique final pass/fail/error evidence retained；
7. future partition boundaries、receipt-first、no-retry、aggregate privacy 成立；
8. standalone research records、tests、spec/docs 和 completion audit 完成；
9. 所有 known limitations 与 negative evidence 均保留。

研究目标“canonical-compatible authored mechanics final”只有在 final 到达 gate evaluation 且所有
预注册 final gates 通过时达成。

若 selection/final 失败，Phase-16 仍可按 retained negative outcome 完成其研究生命周期，但不能进入
下一 evidence tier。

若 v2 authored final 通过，下一阶段必须是独立授权的 model-generated invented benchmark；随后才可
考虑 ethics/privacy-approved human study。Shadow、online 与 runtime integration 仍需更晚的外部授权。

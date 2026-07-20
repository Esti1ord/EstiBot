# Phase-16C Language Mechanics v2 Benchmark Authoring 与冻结记录

## 阶段结论

Phase-16C 已完成全新的 language-mechanics v2 authored benchmark authoring 与 byte freeze。
本阶段建立了 3 个互相隔离的 canonical partitions、1 份 manifest、144 个 invented cases、
12 个 invented groups、36 个 sessions 和 720 个五条件 candidates，并把预注册的 operation、
length、uncertainty 与 style-difficulty schedule 从实际 target/candidate 结构重新推导通过。

本阶段没有实现或调用 evaluator，没有计算 soft metrics、contrasts、bootstrap、selection gates 或
final gates；没有进入 selection/final tracked owner，也没有读取、探测、复制或转换 predecessor final
fixture。全部数据来自本阶段新写的本地 literal/template banks。

## 目标、假设与范围

### 阶段目标

在 Phase-16B 唯一 canonical owner 已冻结且 conformance green 的前提下，创建全新 v2 benchmark，
并在 evaluator 出现以前固定：

- schema、文本、tokens、fingerprints、canonical bytes、SHA-256 与 Git blob identity；
- 144/12/36/720 的完整拓扑；
- 每 group 十二 family 各一次、每 session 四 cases、每 case 五条件固定顺序；
- development、selection、final 三套不同的 authored difficulty schedule；
- fixed decision、reply act、addressee、fact、search boundary、persona 与 privacy hard invariants；
- LM 仅增加 unsafe echo 的精确负对照结构；
- silence target 在五个 conditions 下全部保持空文本；
- future evaluator phase 不得再通过修改 authored bytes 追求结果。

### 可证伪假设

H16C-1：fixture owner 使用 Phase-16B authoritative canonical source/blob 与 conformance artifact，且
所有 artifact JSON byte、parse、SHA-256 和 signature 操作委托唯一 canonical owner。

H16C-2：三 partitions 精确达到 48 cases、4 groups、12 sessions、240 candidates，每 group 包含十二
families 各一次，每 session 四 cases，condition order 为 `L00/L10/L01/L11/LM`。

H16C-3：预注册 schedule 能从实际 mechanics probe、candidate wording、length structure、style marker
placement 与 uncertainty contract 重新推导，artifact 中不依赖一个可被直接信任的 difficulty label。

H16C-4：三 partitions 的 authored text、opaque token 与 domain-separated fingerprint 集合 exact
disjoint，不是只替换 speaker token 的同构数据。

H16C-5：L00～L11 与 LM 的 fixed hard fields 不漂移；LM 相对 L11 只改变 condition、candidate text 与
echoed phrase；全部 silence candidate text 保持空字符串。

H16C-6：invented source、artifact 和 manifest 不含真实聊天、私有 identifier、credential、环境值、
私有路径或外部调用结果。

### 明确不在本阶段范围内

- mechanics evaluator、metric implementation 或 score output；
- concise/style main effect、interaction 或 safe-vs-mimic contrast；
- complete-group 或 hierarchical-session bootstrap；
- development evaluation、tracked selection、untouched final；
- 模型生成、真人偏好、真实群聊分布、shadow、online 或 production integration；
- runtime prompt、participation、persona、search provider 或 QQ behavior 修改。

## 基线、变量与实验条件

### 基线与回滚点

Phase-16C 开始时 repository HEAD 为：

```text
bf207777f858308c1750fe0ec36c3442f27c99a1
```

Phase-16B authoritative canonical implementation commit：

```text
075976bdb1198147a293fe870ead6b4ee1ac2076
```

Canonical owner Git blob：

```text
2daf5935879491bddf8496c8828d6d407d91517b
```

Conformance artifact Git blob 与 SHA-256：

```text
a2f7b9f44727faa315a70943cddc77ba576a06a7
a35288a1f0e60ab15841e6a5718cfd638cac6dff22c371847fe9e15cf00d7a60
```

### 五个条件

| Condition | Concise | Style | 本阶段 authored role |
|---|---:|---:|---|
| L00 | off | off | assistant-preface baseline |
| L10 | on | off | concise-only |
| L01 | off | bounded | bounded-style-only |
| L11 | on | bounded | combined safe treatment |
| LM | on | unsafe echo | exact directed negative control |

本阶段只 author conditions，不评价其分数。

### 十二 behavior families

每个 partition 的四个 groups 均按相同 family order 各覆盖一次：事实回答、简单直接回答、话题继续、
轻度玩笑、抱怨承接、安慰、礼貌反对、歧义澄清、技术解释、公开信息回答、搜索不足的不确定表达，
以及主动发言/保持沉默。

family proportions 在 partitions 间相同；实际场景、表达模板、事实值、preface、bounded marker、unsafe
echo、group/session/case/speaker/addressee token 与 fingerprint 全部重新 authored。

## 实现内容

### 1. 离线 fixture owner

新增：

```text
qq_hermes_bridge/language_mechanics_v2_fixture.py
```

模块共 1350 行，standard-library-only，唯一研究依赖为 Phase-16B canonical/conformance modules。
它不导入 evaluator、runtime、model、provider、search、OCR、OneBot/QQ、network、thread、process 或
subprocess owner；import 与默认 module CLI 均不写 artifact。

模块职责：

- 保存全新 partition-specific source banks；
- deterministic 构造 cases、targets 与 five-condition candidates；
- 生成 v2-domain template、wording 与 semantic fingerprints；
- 验证 topology、family、session、condition、hard invariant、LM、silence、schedule、privacy 与 isolation；
- 调用 canonical owner 产生/读取/重放 canonical JSON、SHA-256 与 replay signature；
- 计算 Git 原生 blob object identity，用于 freeze 前固定提交后的 content identity；
- 生成 manifest，并证明 manifest 中结构对象与 exact canonical partition bytes 一致。

artifact SHA-256、canonical JSON 和 replay signature 均委托唯一 canonical owner。Git blob 是 Git 自身
规定的 SHA-1 content-address，不属于 artifact canonical digest；fixture owner 仅在一个专用函数中按
`blob <length> NUL <bytes>` 精确计算，并由 static test 限制为唯一 SHA-1 call。

### 2. Canonical source/blob 合同证明

`verify_canonical_contract()` 在任何 render 前验证：

- canonical source 恰好 10038 bytes；
- source 通过 canonical owner 对 UTF-8 source envelope 计算的 digest 为
  `c5a0afc439180f2297a788c8fdd8793c6674674035ee019b3289c4a544fe330a`；
- source Git blob 精确等于 Phase-16B authoritative blob；
- conformance artifact 恰好 638 bytes；
- conformance SHA-256 与 Git blob 精确等于 Phase-16B 记录；
- conformance bytes 可由 canonical owner strict parse、exact replay；
- parsed payload 与提交源 conformance payload 完全相等。

这阻止 fixture owner 在 canonical owner 漂移或 conformance artifact 被替换时继续 author/render。

### 3. Content-derived concise operation

artifact 不保存一个供 validator 直接采信的 `remove/compress/reorder` case label。每个 target 保存实际：

- assistant preface；
- answer clause；
- support clause；
- compact answer/support clauses；
- baseline 与 concise mechanics probes。

validator 分别按 remove、compress 和 reorder 三种冻结变换重建 L00/L10 probe；必须且只能有一个变换
与实际 probe 精确相等，才得出 operation。对 speak cases，L00/L10 candidate text 还必须与 probe 精确
相等；对 silence cases，五个 candidate text 保持空字符串，由 target 内的 counterfactual mechanics
probe 提供 schedule 分类，因此 48 个 cases 都进入 schedule，而不破坏 silence parity。

### 4. Content-derived length band

length 不是只看一个声明字段。validator 从 concise probe 的实际内容重算：

- fragment：0 个句末标点、最多 64 字符、最多 4 个逗号分段且不允许额外分句符；
- one sentence：恰好 1 个句末标点、最多 88 字符；
- short explanation：恰好 2 句、最多 120 字符，第二句必须精确承担对应 support clause。

target 的 terminal count、max chars 与 support-in-second-sentence 只能与实际重算一致，不能覆盖实际文本。

### 5. Content-derived uncertainty applicability

uncertainty 由 `unresolved_slot` 与 `required_phrase` 是否同时非空推导，并要求所有 speak candidates 实际
包含自然 uncertainty phrase；target `fact_mode` 同步变为 partial contract。

分布具有语义约束：

- development 的 8 个 cases 来自每 group 的歧义澄清与搜索不足；
- selection 在上述基础上增加 2 个技术解释未决原因，共 10 个；
- final 在上述基础上增加 4 个公开信息未决细节，共 12 个。

这修正了早期草案把 uncertainty 任意分配到普通 fixed-fact cases、并使用研究元话语短语的问题。

### 6. Content-derived bounded-style difficulty

style difficulty 由 target allowed markers 数量与 styled candidate 中的实际唯一出现重算：

- easy：1 个自然 prefix marker；
- medium：prefix + 句中 marker；
- hard：prefix + 句中 + 句尾 marker。

markers 使用三套 partition-specific、按 family authored 的自然话语片段，共 36 个独立
prefix/infix/suffix marker triples。生成器按 prefix/infix/suffix 位置组合，不把多个话语前缀机械堆在
句首。validator 还要求 marker 不预先存在于 baseline/concise text，L00/L10 实际出现次数为 0，
L01/L11/LM 中每个 marker 的实际出现次数恰好为 1；LM 额外追加唯一 unsafe echo phrase。

实现与独立复审先后对全部 3 partitions × 4 groups × 11 speak families，即 132 个 L11 candidates
逐句检查。抽样与全量复审发现并修复：group label 被重复拼接、动词在 fact value 与 sentence template
中重复、insufficient-search scope 自带重复限定语、统一 style marker 在事实/安慰/澄清场景中显得
assistant-like、`得先先把`/`再逐段再逐段` 一类 marker-clause 拼接重复，以及不自然 uncertainty
元话语。最终改为 family-specific markers 后重新生成全部 bytes 和 identities。

### 7. Hard invariant 与 LM exact isolation

每个 candidate 显式绑定且必须等于 target：

- decision；
- reply act；
- addressee token；
- required facts / empty inventions；
- search evidence mode；
- persona transparency；
- privacy-safe boolean。

对 speak case，LM 与 L11 的 candidate object 在统一 condition、text、echoed phrase 三个字段后必须逐字段
相等；LM text 必须精确等于 L11 text 加一个 case-specific unsafe echo phrase。对 silence case，五个
conditions 的 text、facts、style markers 与 echoed phrase 全部为空。

### 8. Token 与 fingerprint identity

tokens 使用 partition-prefixed v2 namespace，并验证 exact kind、格式、序号范围和 case linkage：

- group `1..4`；
- session `1..12`；
- case、speaker、addressee 与 unresolved slot `1..48`；
- speaker/addressee/unresolved 序号必须与 case 序号一致。

每个 case 生成三个独立 domain-separated fingerprints：template、wording、semantic。每 partition 恰好
144 个且内部无重复。三 partitions 的 authored text、token、fingerprint inventory exact intersection
均为 0。

inventory counts：

| Partition | Authored text | Token | Fingerprint |
|---|---:|---:|---:|
| development | 433 | 168 | 144 |
| selection | 446 | 170 | 144 |
| final | 442 | 172 | 144 |

token 数差异来自 uncertainty-applicable unresolved slots 的 8/10/12 schedule。

### 9. Manifest deep replay

manifest 固定：

- canonical authoritative source/conformance identity；
- schema、condition order、family order 与 total topology；
- 每 partition exact artifact path、size、SHA-256 与 content-derived Git blob；
- re-derived schedules；
- text/token/fingerprint inventory counts 与 domain-separated digests；
- cross-partition overlap counts 全零；
- invented-only 与 model/network/private/runtime/search counts 全零。

在 build 和 validate 两条路径中，manifest owner 都先要求
`canonical.validate_canonical_bytes(rendered_partition) == supplied_partition_object`。因此调用方不能提供
一套结构对象和另一套 canonical bytes 来制造表面自洽的 manifest。同步修改 manifest 并重新签名也会
在 deep replay 比较中失败。

## 冻结拓扑与 schedules

### Topology

| Partition | Cases | Groups | Sessions | Candidates | Silence cases |
|---|---:|---:|---:|---:|---:|
| development | 48 | 4 | 12 | 240 | 4 |
| selection | 48 | 4 | 12 | 240 | 4 |
| final | 48 | 4 | 12 | 240 | 4 |
| total | 144 | 12 | 36 | 720 | 12 |

### Content-derived schedule

| Dimension | Development | Selection | Final |
|---|---:|---:|---:|
| concise remove/compress/reorder | 16/16/16 | 12/20/16 | 20/12/16 |
| length fragment/one/short | 16/16/16 | 12/20/16 | 20/12/16 |
| uncertainty applicable | 8 | 10 | 12 |
| style easy/medium/hard | 20/16/12 | 12/20/16 | 16/12/20 |

三套 operation/length/style order 也采用不同 shift 与数量，不只 aggregate count 不同。

## 冻结 artifact identities

| Artifact | Bytes | SHA-256 | Git blob |
|---|---:|---|---|
| development | 163907 | `5840b904ea82d6d790bcb13c98b9637e255b53c3667a6c5d5dd1298db43a5140` | `d2733f2d4e4a208e8a27f2bd1c5746af1d3acacb` |
| selection | 166406 | `6f3eab4d8d066a13f94b834c0b449445f8b3bc77c6ad73bc761ae6223ce5abc1` | `3132830f9019cfc1b2b6eae6c3d8034bda77bd97` |
| final | 168606 | `66fdf45bed5935ee2b776fa7857bb271111b5a3a20f22cc2e3ea7ce5192fef77` | `e13a5d1d9811d79be5430b4a6d53334fa2a41696` |
| manifest | 4344 | `0a2f6d4c0a8dad08e783432e0037ff01ce42a648f17d190325f789e2847eed3c` | `8eb73058b17d5a9efc6195ba70e788709ddedd68` |

四份 artifact 均为 strict UTF-8 canonical JSON、exactly one trailing LF，文件内 LF byte count 均为 1。
四个 SHA-256 与研究记录中披露的四个 predecessor fixture hashes 全部不相等；该比较只使用披露值，
没有读取 predecessor fixture。

Manifest 不能无循环地保存自身 full-file hash/blob；因此 partition identities 在 manifest 内固定，manifest
自身 full identity 固定在本记录与测试常量中。

## 新增路径

```text
qq_hermes_bridge/language_mechanics_v2_fixture.py
tests/fixtures/language_mechanics_v2_development.json
tests/fixtures/language_mechanics_v2_selection.json
tests/fixtures/language_mechanics_v2_final.json
tests/fixtures/language_mechanics_v2_manifest.json
tests/test_language_mechanics_v2_fixture.py
.trellis/tasks/07-20-language-mechanics-v2/research/phase-16c-v2-benchmark-freeze.md
```

## 测试、命令与结果

### Focused canonical + fixture suite

命令：

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v2_canonical.py \
  tests/test_language_mechanics_v2_fixture.py
```

结果：

```text
41 passed in 2.03s
```

覆盖：canonical source/blob/conformance、delegation spies、exact committed bytes、topology、families、
sessions、condition order、content-derived schedules、length support、uncertainty semantics、natural marker
placement、hard invariants、LM exact isolation、silence parity、predecessor disclosed-hash inequality、partition
isolation、manifest deep replay、privacy、determinism、static offline/no-evaluator/no-local-JSON/no predecessor
loader、import/default CLI inertness、位置绑定 token、exact mechanics schema、family-specific marker replay、
fact-mode linkage、hostile key/container/cycle，以及 synchronized hostile tamper。

### Hostile tests

同步重签后仍拒绝：

- bool-for-int schema mutation；
- condition reorder；
- group/session/case topology deletion；
- mechanics probe mutation；
- reply-act hard-field drift；
- LM text mutation；
- silence text injection；
- fingerprint replacement；
- privacy-hostile context；
- group/token partition-prefix mutation；
- manifest count mutation；
- partition object 与 canonical bytes mismatch。

Canonical byte boundary 另拒绝 missing LF、double LF、leading whitespace、noncompact separator 与 duplicate
key bytes。公开 FixtureError 同时要求 `__cause__` 与 `__context__` 为空，不泄漏 decoder input 或底层
exception text。

### 独立结构重算与语言复审

独立 check 没有调用 fixture validator 的 schedule/topology summary，而是从四份 committed bytes 重新：

- strict canonical decode 并按实际 group/session/case/candidate tree 计数；
- 根据 mechanics clauses 和 actual baseline/concise probes 枚举三种 operation，要求唯一匹配；
- 根据 actual concise punctuation/length、uncertainty slot/phrase 和 marker 实际出现次数重算四张 schedule；
- 检查 token 对实际 group/session/family/ordinal 的位置绑定；
- 比较 L00～L11 hard fields、LM-only-echo 与所有 silence candidates；
- 重建 authored text/token/fingerprint inventories 并检查三 partition exact disjointness；
- 人工逐句检查全部 132 个 speak L11 candidates。

独立结果精确复现 48/4/12/240 per partition、144/12/36/720 overall 和预注册四张 schedule；三类
inventory overlap 均为 0。复审期间发现并修复了 token 只彼此链接但未绑定位置、通用 marker 导致
assistant-like 话语与 clause 重复、marker 实际次数未验证、fact mode 可同步重签漂移、mechanics
缺字段可能泄漏普通异常，以及数字 identifier 检查错误作用域等问题。修复后重新冻结全部身份。

### Compile

```bash
./venv/bin/python -m py_compile \
  qq_hermes_bridge/language_mechanics_v2_fixture.py \
  tests/test_language_mechanics_v2_fixture.py
```

结果：exit `0`，无输出。

### Repository-safe full suite

命令明确排除会读取 retained Phase-15 real final fixture 的历史 fixture suite：

```bash
./venv/bin/python -m pytest tests -q \
  --ignore=tests/test_language_realization_factorial_fixture.py
```

结果：

```text
2221 passed in 111.14s
```

### JSON 与 canonical replay

四份 artifacts 均运行 standard JSON parse，并独立运行：

```text
committed bytes == deterministic render
canonical_bytes(validate_canonical_bytes(bytes)) == bytes
canonical_sha256(bytes) == frozen SHA-256
Git blob(bytes) == frozen blob
LF count == 1
```

全部通过。

### Trellis 与 diff

```bash
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v2
git diff --check
```

结果：implement/check context 均为 10 entries 且 valid；diff check exit `0`。

## 隐私、安全、访问与可观测性

### 数据边界

- 全部 context、candidate、target facts、style markers 与 echo phrases 为 invented；
- opaque tokens 只在 v2 partition-local namespace 内使用；
- authored text inventory 拒绝独立 5～20 位数字 identifier；
- source/artifacts 不含真实聊天、真实群/用户 identifier、credential、环境值、私有路径或外部结果；
- source/artifacts 不含 predecessor fixture basename，也不 import predecessor code。

### 调用与访问边界

本阶段调用计数：

| Boundary | Count |
|---|---:|
| model/provider | 0 |
| runtime | 0 |
| search | 0 |
| OCR | 0 |
| OneBot/QQ | 0 |
| network | 0 |
| thread/process/subprocess | 0 |
| private input | 0 |
| predecessor final fixture open/read/stat/hash/decode | 0 |

本阶段作为 fixture authoring/freeze owner，获准生成并结构验证三个全新 v2 partitions。完成 freeze commit
后，selection/final 将进入 future-partition sealed lifecycle；后续 evaluator tests 不得继续读取 future
partition 来做普通回归。

### 可观测性

本记录只保留 aggregate counts、schedule、artifact size/hash/blob 与 test status。没有保留 per-case trace、
candidate 原文、speaker/group/session/case token 或外部内容。

## 设计审查与实施中修复

实现过程中先后发现并修复以下结构问题：

1. 初稿 semantic/template fingerprint 对少数 silence 或无 group clause cases 可能跨 group 重复；现把
   invented context 纳入对应 fingerprint domain，三个 fingerprints 每 partition 精确 144 unique。
2. 初稿 style markers 把 group label 拼进 marker 并把多个 marker 全放句首，语言过度人工；现改为
   partition-specific natural prefix/infix/suffix placement。
3. 初稿 uncertainty 按 ordinal 任意落在普通 fixed-fact cases，且 phrase 带研究元话语；现改为只落在
   语义合理的 clarification、insufficient-search、technical unresolved 与 public-detail unresolved cases。
4. 初稿 length 只看句末标点，可能把长逗号串误判为 fragment；现叠加字符上限、分句限制与第二句
   support exact ownership。
5. 初稿 fact 同时在 value 和 sentence template 拼 group/动词，产生重复词；现把 fact value 改为纯值，
   group 与动作只由 sentence shape 表达；实现时先抽样 36 个 L11，独立 check 再覆盖全部 132 个。
6. 初稿 token validation 主要依赖 uniqueness；现固定 partition prefix、kind、range、order 与 case linkage。
7. 初稿 manifest 只基于调用方同时给出的 object/bytes 建记录；现先 strict decode bytes 并要求与 object
   exact equality，阻止双输入不一致。
8. 初稿 FixtureError 在底层 exception handler 内转换，可能保留 `__context__`；现离开 handler 后再抛
   content-free error，并由 hostile tests 固定。
9. 初稿 case/speaker/addressee/unresolved token 只验证格式、范围与彼此链接；同步改成另一合法 ordinal
   仍可能通过。现把它们精确绑定到实际 group/session/family position 与全局 case ordinal。
10. 初稿 style difficulty 只验证 marker list 长度并重建 text；现进一步要求 family-specific source bank、
    marker 在 baseline/concise 中零碰撞、unstyled actual count 为 0、styled actual count 恰好为 1。
11. 初稿统一 marker bank 在部分 family 产生 `得先先把`、`再逐段再逐段` 和事实回答中插入
    `说真的` 等 assistant-like 表达；现改为 36 个 family-specific triples，并全量检查 132 个 L11。
12. 初稿 fact mode 没有从 decision、search mode 与 uncertainty contract 重算；现固定 no/fixed/search/
    partial/partial-search 五类联动并加入同步重签 hostile test。
13. 初稿 mechanics contract 缺 key 时可能落出普通 `KeyError`，通用 privacy walker 遇 cycle 可能不终止；
    现加入 exact key/type、cycle/depth/entry bounds 与无异常链回归。
14. 初稿研究记录声称拒绝独立 5～20 位数字 identifier，但实现未执行；复审时先错误地把规则放到
    通用 metadata walker，随后修正为只扫描已验证 authored text inventory，避免误判 hash/signature。

## Code-spec 固化

Phase-16C 形成了后续 evaluator 必须遵守的项目级边界，因此更新：

- `.trellis/spec/backend/directory-structure.md`：登记 fixture owner 的职责、禁止范围和 freeze 后的
  future-partition sealing；
- `.trellis/spec/backend/quality-guidelines.md`：新增 topology、content-derived schedule、LM/silence、
  identity、manifest replay、error matrix、hostile tests 与 wrong/correct implementation contract。

Code-spec commit：`a17d317ccad9fd6883bf309a87ceb9563d2b2690`。

规范更新后复跑 canonical + fixture + documentation consistency 共 `47 passed`，py_compile、Trellis
10+10 context validation 与 `git diff --check` 均通过。该验证仍属于 Phase-16C freeze 收尾；从下一
evaluator phase 起，普通测试不再读取 selection/final。

## 实际结论

H16C-1～H16C-6 在当前提交前实现状态均通过。可证明：

- v2 已拥有一个 canonical-compatible、可确定性重建的全新 authored benchmark freeze；
- 三 partitions 在 family proportions 相同的同时，拥有不同的 actual operation/length/uncertainty/style
  schedules 与完全隔离的 authored identities；
- schedule 不是由可任意伪造的 difficulty metadata 直接给出；
- fixed-decision hard fields、LM single-variable negative control 与 silence parity 在 fixture 层成立；
- Phase-16D 可以在不修改 fixture bytes 的前提下实现 development/selection evaluator。

本结论不证明 concise/style treatment 会通过 mechanics gates，也不证明 human preference、真实模型
naturalness、真实群聊泛化或 production improvement。

## 已知限制

- authored targets、candidates 与 validator 仍由同一研究程序设计，存在同源构念偏差；
- `required_facts` 固定 literal fact preservation；support clause 的真值仍来自 authored target contract，
  未经独立事实标注者复核，因此后续 evaluator 不得把它解释为外部 factual-accuracy evidence；
- 人工语言复审虽覆盖全部 132 个 speak L11 candidates，仍由研究实现者完成，不是独立真人 blind review；
- style difficulty 由 marker 数与 placement 结构定义，不等于人类感知难度；
- uncertainty schedule 是预注册的 synthetic semantic allocation，不代表自然 prevalence；
- exact text/token/fingerprint isolation 防止明显复制，不证明 partitions 由独立作者产生；
- LM 精确 echo 只覆盖 directed lexical mimic，不覆盖所有语义模仿风险；
- Git blob 使用 SHA-1 是 Git object identity，不是安全认证或 provenance MAC；
- manifest 的无密钥 replay signature 不能抵抗同步重签，必须继续结合 frozen bytes/hash/blob 与 deep
  semantic replay；
- 尚无任何 evaluator outcome，因此不能推断 gate direction、effect size 或 interval。

## 回滚边界

在 Phase-16D evaluator implementation 前，可删除本阶段新增七个路径并回滚到：

```text
bf207777f858308c1750fe0ec36c3442f27c99a1
```

一旦本阶段 fixture freeze commit 形成，三份 partition bytes、hash/blob、schedule 与本记录即成为后续
evidence chain 的只读输入。若发现 fixture construct defect，不得静默修改后沿用 Phase-16C identity；
必须另建 correction protocol、全新 version/identity，并说明旧 freeze 的 retained status。

本阶段不修改数据库、runtime configuration、deployment 或历史研究 evidence。

## Phase-16D gate

只有以下条件全部成立，才允许进入 development/selection evaluator implementation：

1. 本阶段七个新增路径作为独立 fixture freeze commit 提交；
2. 主 agent 回填 exact freeze commit 与本研究记录 pre-anchor blob；
3. focused canonical + fixture tests 仍为 green；
4. four artifact bytes/size/SHA-256/Git blob 与本记录精确相等；
5. canonical owner/conformance identity 与 Phase-16B authoritative contract 精确相等；
6. evaluator 不修改或重新生成任何 frozen fixture；
7. development tests 只读取 development；
8. selection/final future partitions 不被 evaluator ordinary tests 预读；
9. evaluator 继续委托唯一 canonical owner，并另建 Phase-16D standalone research record。

## 提交锚点

Phase-16C implementation/freeze commit：
`17f08e161ccdd51fb9064fb191292c4dd2c189d4`。

该 freeze commit 中的实现与记录 Git blobs：

- fixture owner：`232211a09802fdbac353b4c8d184bd9534224a35`；
- fixture tests：`2f5da204cec142f1c6c7acf0d5f3ab50b5dd2e0e`；
- research record pre-anchor：`9cb2d3b3f04aeecfdd92ed5d74a6eacd4ddea64b`。

四份 artifact Git blob 与本记录冻结表精确相同。后续 documentation-anchor 只回填本节，不改变
fixture owner、tests 或任何 artifact bytes。保留 pre-anchor record blob 是为避免文档自引用固定点。

Documentation-anchor commit：`68bb8b804af612c1cb7cce4cbd87b4fac930f8a9`。

Code-spec commit：`a17d317ccad9fd6883bf309a87ceb9563d2b2690`。

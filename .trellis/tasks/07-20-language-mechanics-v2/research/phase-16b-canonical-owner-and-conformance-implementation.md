# Phase-16B 唯一 Canonical Owner 与一致性合同实现记录

## 阶段结论

Phase-16B 已实现夹具之前的 canonical 基础层：v2 研究链现在只有一个 JSON byte-policy
owner，中文、emoji、组合字符、布尔/整数和嵌套结构均通过提交源一致性向量验证；重复键、非有限数、
非法 UTF-8、ASCII 转义中文、非规范空白/键序/换行和 schema 标量类型混淆均以固定无内容错误码
fail closed。

本阶段没有创建或读取任何 v2 development、selection 或 final benchmark fixture，没有读取或探测
Phase-15 v1 final，也没有执行 evaluator、selection、final、模型、搜索或 runtime 路径。

## 目标、假设与范围

### 目标

在任何 v2 benchmark authoring 前建立并验证唯一 canonical JSON contract，消除 Phase-15 中 writer 与
reader 分别持有 `ensure_ascii` 策略所造成的结构性漂移。

### 可证伪假设

H16B-1：所有预定 v2 owner 角色对同一正向向量产生逐字节一致的 canonical bytes 与 SHA-256。

H16B-2：所有预定 v2 owner 角色对同一 hostile bytes 返回完全相同、无输入内容的固定失败码。

H16B-3：中文和 emoji 保留为 UTF-8，precomposed `é` 与 decomposed `e` + combining acute 保持不同
code-point sequence，不发生 NFC/NFD normalization。

H16B-4：Python 的 `bool`/`int` 继承关系不会使 `true` 通过 integer schema，也不会使 `0/1` 通过
boolean schema。

H16B-5：除 canonical owner 外，v2 namespace 中不存在第二份 `json.dumps()` artifact policy。

### 明确不在范围内

- v2 benchmark 文本、tokens、fingerprints、partition bytes 或 manifest；
- language mechanics scoring、contrasts、bootstrap、symmetry diagnostics 或 gates；
- tracked selection/final wrapper、receipt 或 result publication；
- Phase-15 v1 final 的打开、读取、hash、decode、复制或转换；
- production prompt、participation、persona、search、model 或 QQ runtime 改动。

## 基线与变量

实现基线为 Phase-16A protocol freeze commit：
`2398435e79ea7b84af51e88a5c4846ddc7be59a5`。

本阶段研究变量不是回复质量变量，而是 canonical boundary 的合同变量：

| 特征组 | 合同条件 | 对照/hostile 条件 |
|---|---|---|
| Unicode | 中文、emoji 保留 UTF-8 | 中文以 `\uXXXX` 表示 |
| normalization | 原 code points 原样保留 | precomposed/decomposed 被错误合并 |
| object | 排序键、紧凑 separators | 重复键、未排序键、空格 separators |
| numeric | exact int、finite float | NaN、±Infinity、overflow-to-infinity |
| schema scalar | exact bool/int/float/string | bool-for-int、int-for-bool、bool-for-float |
| bytes | strict UTF-8、恰好一个 LF | invalid UTF-8、BOM、缺失/多个 LF、外围空白 |
| ownership | 所有 role adapter 调用同一 owner | v2 模块本地 `json.dumps` policy |
| signature | v2 prefix + length-framed domain + unsigned canonical bytes | 非法/空/过长 domain、跨 domain replay |

这里的 `canonical`、`fixture`、`evaluator`、`selection`、`final`、`receipt`、`failure`、`result`
只是本阶段的一致性角色适配面，不代表后续 owner 已实现或已获准访问相应 partition。

## 实现内容

### 1. 唯一 canonical owner

新增：

```text
qq_hermes_bridge/language_mechanics_v2_canonical.py
```

该模块为 standard-library-only，并且不导入 runtime 或其他研究 owner。它独占以下策略：

```python
json.dumps(
    value,
    ensure_ascii=False,
    sort_keys=True,
    separators=(",", ":"),
    allow_nan=False,
).encode("utf-8", errors="strict") + b"\n"
```

公开合同包括：

- `canonical_bytes()`：先验证 exact built-in JSON tree，再产生唯一 bytes；
- `strict_loads()`：只接受 exact `bytes`，strict UTF-8 decode，拒绝 duplicate keys 和
  NaN/Infinity；
- `validate_canonical_bytes()`：检查恰好一个末尾 LF，strict parse 后重新序列化并做 exact byte
  equality；
- `canonical_sha256()`：对 JSON value 或已验证 canonical bytes 计算 SHA-256；
- `require_bool()`、`require_int()`、`require_finite_float()`、`require_string()`：提供 schema
  exact-scalar gate；
- `unsigned_payload()`、`domain_signature()`、`signed_payload()`、
  `verify_domain_signature()`：统一移除签名字段并通过相同 canonical owner 签名/验证。

输入树验证只接受 exact `dict/list/str/int/float/bool/None`：container/scalar subclass、tuple、bytes、
conversion-hook object、非字符串 object key、cycle 和非有限 float 都在进入 `json.dumps()` 前被拒绝。
共享但非递归的容器引用仍可正常序列化；只拒绝 active ancestor cycle。

### 2. 固定、无内容失败分类

`CanonicalError` 只公开一个固定 code，异常消息不包含 JSON、key、value、path、Unicode fragment 或
底层 Python exception text。

冻结分类为：

```text
canonical:type
canonical:utf8
canonical:duplicate_key
canonical:nonfinite
canonical:decode
canonical:encode
canonical:bytes_mismatch
canonical:trailing_newline
canonical:scalar_type
canonical:domain
```

解析器内部 duplicate/nonfinite sentinel 不跨模块边界；所有 decode/encode 底层异常均使用
固定错误码归一化，并在离开底层异常处理区后再抛出 `CanonicalError`。因此公开异常的
`__cause__` 与 `__context__` 均为 `None`，不会通过异常链泄漏底层 decoder/encoder 信息。

### 3. Domain-separated signature

签名不直接做可歧义的 `domain + payload` 拼接，而使用以下冻结 frame：

```text
b"qq-hermes\0language-mechanics-v2\0signature-v1\0"
+ uint16_be(len(ascii_domain))
+ ascii_domain
+ canonical_bytes(unsigned_payload)
```

domain 必须是 1～128 字符的 lowercase ASCII identifier，字符集为
`[a-z0-9._:/-]`，首字符必须为字母或数字。默认移除/写入字段为
`replay_signature_sha256`。长度帧阻断 `ab + c` 与 `a + bc` 一类边界歧义；v2 固定前缀阻断其他
研究版本跨域 replay。

该字段是无密钥的 domain-separated replay digest，不是来源认证 MAC。它能拒绝未同步更新摘要的
payload tamper、复制其他 payload 的摘要与跨 domain replay，但任何能够修改 payload 的主体也能调用
公开算法重新计算摘要。因此后续 tracked artifact 必须继续绑定独立的 source commit、Git blob、完整
artifact hash 或受控记录，并通过重算语义/aggregate self-check 拒绝同步重签；不得仅凭本字段声称
provenance 或抗主动伪造。

### 4. 提交源 conformance module 与 artifact

新增：

```text
qq_hermes_bridge/language_mechanics_v2_conformance.py
tests/fixtures/language_mechanics_v2_canonical_conformance.json
```

JSON artifact 只保存七组合法、invented positive vectors，不是 benchmark fixture。非法 byte sequences
保存在 Python source 的固定 byte literals 中，避免把非 canonical 数据伪装成 canonical artifact。

Positive coverage：

1. 中文 `群聊自然表达`；
2. emoji `🙂`、`🚀` 及中英文混合；
3. precomposed/decomposed combining sequences；
4. ASCII object/list/scalars；
5. empty string/list/object 与 null；
6. `true/false/0/1` exact typing；
7. 多层 mapping/list 与 key sorting。

Hostile byte coverage：

- duplicate keys；
- NaN、Infinity、-Infinity、finite syntax that overflows to infinity；
- invalid UTF-8；
- ASCII-escaped Chinese；
- unsorted keys；
- spaced separators；
- leading/trailing whitespace；
- UTF-8 BOM；
- missing/multiple trailing newline。

Hostile schema coverage：bool-for-int、0/1-for-bool、bool-for-float。

artifact 当前 identity：

| 字段 | 值 |
|---|---|
| byte size | `638` |
| SHA-256 | `a35288a1f0e60ab15841e6a5718cfd638cac6dff22c371847fe9e15cf00d7a60` |
| LF byte count | `1` |
| schema | `language-mechanics-v2-canonical-conformance-v1` |

Git blob identity 必须在本阶段提交后由主 agent 回填；在提交前不能伪造。

### 5. Static ownership guard

新增 `tests/test_language_mechanics_v2_canonical.py`，它解析所有
`qq_hermes_bridge/language_mechanics_v2_*.py` AST：

- canonical owner 必须恰好有一个 `json.dumps()` call；
- canonical owner 必须恰好有一个 `json.loads()` call，并固定 duplicate-key 与 nonfinite hooks；
- 该 call 的 `ensure_ascii=False`、`sort_keys=True`、`allow_nan=False` 必须为 literal；
- 其他 v2 模块禁止直接/别名/可静态识别动态方式 import `json`，禁止调用 `dump(s)`、`load(s)`、
  `raw_decode` 或通过 `getattr` 取得这些入口，禁止出现 `ensure_ascii`、`allow_nan`、
  `object_pairs_hook`、`parse_constant`、`unicodedata.normalize` 或本地 canonical/strict-load owner。

adapter delegation test 还通过 monkeypatch canonical API 证明八个 role adapter 不是独立实现。

## 数据、隐私、安全与可观测性

本阶段数据全部为短小 invented contract vectors，不包含真实聊天、QQ/group/speaker/case token、URL、
prompt、search evidence、私有路径、credential 或环境变量值。

实现和测试：

- 未读取 `.env`、日志、数据库、`groups/`、memory 或 style profile；
- 未调用 network、model、search、OCR、OneBot、QQ、thread、process 或 subprocess；
- 未导入 `qq_hermes_bridge.runtime`；
- 未写 result/receipt/failure，未建立 tracked attempt；
- 测试异常只检查低基数固定 code，不打印 hostile input；
- artifact 是公开 invented contract vector，因此不使用后续 tracked artifact 的 `0600` writer。

本阶段可观测证据只包括 vector 数、byte size、SHA-256、test count 和 pass/fail，不包括候选文本或
per-case trace。

## 测试与结果

### 聚焦测试

命令：

```bash
./venv/bin/python -m pytest -q tests/test_language_mechanics_v2_canonical.py
```

结果：

```text
...........                                                              [100%]
11 passed in 0.08s
```

覆盖：exact UTF-8 bytes、严格 tree types、共享引用与直接/间接 cycle、
duplicate/nonfinite/UTF-8 decode、无底层异常链、positive artifact replay、
八角色 byte/hash/parse parity、实际 delegation、14 组 hostile byte failure parity、四组 scalar type
confusion、domain framing、tamper/copied-signature/cross-domain rejection、noncanonical hash rejection 和
AST static serialization/parsing owner guard。

### 编译

命令：

```bash
./venv/bin/python -m py_compile \
  qq_hermes_bridge/language_mechanics_v2_canonical.py \
  qq_hermes_bridge/language_mechanics_v2_conformance.py \
  tests/test_language_mechanics_v2_canonical.py
```

结果：exit `0`，无输出。

### 差异检查

命令：

```bash
git diff --check
```

结果：exit `0`，无输出。

### Canonical artifact 与 JSON 检查

命令：

```bash
./venv/bin/python -m json.tool \
  tests/fixtures/language_mechanics_v2_canonical_conformance.json \
  >/dev/null
```

并以独立短脚本检查 byte size、LF 数和 SHA-256。结果：JSON parse exit `0`；artifact 精确为
`638` bytes、仅一个 LF，SHA-256 为
`a35288a1f0e60ab15841e6a5718cfd638cac6dff22c371847fe9e15cf00d7a60`。

### Trellis context validation

命令：

```bash
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v2
```

结果：`implement.jsonl` 10 entries、`check.jsonl` 10 entries，全部通过。

### Repository-safe 全仓回归

安全预审先检索所有测试中对 Phase-15 final fixture basename 的引用，并复核 Phase-15 retained-failure
审计。已知 `tests/test_language_realization_factorial_fixture.py` 会实际读取/哈希旧 final fixture，因此
显式排除；其余 Phase-15 final tests 使用 development/selection、invented temporary bytes，或安装拒绝
真实 final path/open/read/hash/decode 的 probes。这与 Phase-15 已审计的 allowed-scope 回归边界一致。

命令：

```bash
./venv/bin/python -m pytest -q \
  --ignore=tests/test_language_realization_factorial_fixture.py
```

结果：

```text
2191 passed in 111.02s
```

该计数等于上一阶段 `2180` 项 allowed regression 加本阶段 11 项 canonical tests。命令未运行被排除的
历史 fixture suite，当前仓库也不存在可供该回归读取的 v2 development/selection/final fixture。

## 独立审查发现与修复

Phase-16B 的独立 `trellis-check` 审查发现并直接修复三项：

1. 原 static guard 只禁止第二个 `dump(s)` policy，没有同等禁止 `load(s)`/`raw_decode` 与 parser
   hooks。修复后 canonical owner 的唯一 `dumps`/`loads` call 和全部冻结 keywords 都被 AST 固定；
   其他 v2 path 同时拒绝 direct、alias、常见动态 import 与 `getattr` 绕过。
2. 原错误映射使用 `raise ... from None`，虽然 traceback 不显示 cause，Python `__context__` 仍可保留
   底层 decoder/encoder exception。修复后先离开 `except` 区域，再抛固定 `CanonicalError`，测试要求
   `__cause__ is None` 且 `__context__ is None`。
3. 原测试只覆盖 cross-domain replay，没有显式覆盖 payload tamper 与 copied-signature。现已加入两类
   rejection；同时准确限定该无密钥 digest 不能抵抗同步重签，避免把 replay integrity 写成 provenance
   authentication。

独立审查直接修改的路径：

```text
qq_hermes_bridge/language_mechanics_v2_canonical.py
tests/test_language_mechanics_v2_canonical.py
.trellis/tasks/07-20-language-mechanics-v2/research/phase-16b-canonical-owner-and-conformance-implementation.md
```

未修改 conformance source vectors 或已生成 artifact bytes；artifact size/hash/LF identity 保持不变。
未解决审查 finding：`0`。

## Code-spec 固化

Phase-16B 形成了可复用的项目级约束，因此按 Trellis update-spec 流程更新：

- `.trellis/spec/backend/directory-structure.md`：登记 sole canonical owner 与 pre-fixture
  conformance owner 的模块职责；
- `.trellis/spec/backend/quality-guidelines.md`：新增包含 signatures、serialization/parsing contract、
  error matrix、good/base/bad cases、required tests 与 wrong/correct example 的完整实现规范。

Code-spec commit：`a40549cdfdbd565a2339ebb2700a938e8f2d96d1`。

规范更新后验证：focused canonical `11 passed`，documentation consistency `6 passed`，py_compile、
Trellis 10+10 context validation 与 `git diff --check` 全部通过。

## 实际结论

H16B-1～H16B-5 在本阶段的提交前实现状态均通过。由此可以证明：

- v2 已具备一个可执行、Unicode-preserving 的唯一 byte owner；
- Phase-15 的 `ensure_ascii=False`/`True` 分裂不能在按当前 adapter/AST 合同实现的 v2 模块中静默
  重现；
- hostile JSON 与 Python type confusion 在 benchmark authoring 前有统一 failure semantics；
- 后续 owner 可以绑定同一 canonical/signature API，而无需复制策略。

这不证明 authored mechanics 会通过 selection/final，也不证明真人偏好、模型自然度、跨群泛化或
production improvement。

## 回滚边界

本阶段不修改数据库、runtime config、deployment 或历史研究证据。提交前可删除本阶段新增的五个路径
回到 protocol freeze commit `2398435e79ea7b84af51e88a5c4846ddc7be59a5`。

提交后，canonical commit 将成为 Phase-16C fixture authoring 的前置证据；若后续发现 contract defect，
不得静默修改并继续使用原 identity，必须新建独立 correction record、更新 owner identity，并在任何
future partition authoring 前重新通过 conformance gate。

Phase-15 archived receipt/failure 和旧 final identity 不在回滚或测试范围内。

## 已知限制

- 角色 adapters 当前只证明统一 API delegation；后续每个真实 fixture/evaluator/selection/final owner
  仍须在进入其阶段前重新运行相同 conformance suite。
- 本阶段 source、test 与 artifact Git blob identity 已在提交锚点中固定；后续 owner 仍须验证其所
  使用的 canonical module blob 与该权威 commit 一致。
- Python standard-library JSON float rendering 是当前 owner contract 的一部分；跨语言实现若需加入，
  必须用本 artifact 和 hostile suite 做 byte-level conformance，不能只比较 decoded objects。
- Static guard 针对 v2 namespace 的本地 JSON policy，并覆盖常见 alias、`__import__`、
  `importlib.import_module` 与 `getattr` 绕过；它仍不是恶意代码审计，后续 code review 必须继续检查
  手写 serializer、运行时构造字符串或其他 namespace 逃逸。
- `replay_signature_sha256` 无密钥，不能单独认证作者或抵抗同步重签；tracked owners 必须叠加已冻结的
  source/blob/hash identity 与深层 aggregate self-check。
- Generic canonical layer只保证 JSON 类型，不知道未来 schema 字段含义；后续 schema validator 必须
  对 bool/int/count/gate 字段显式调用 exact-type helpers。
- 当前 vectors 是合同测试，不代表自然语言分布，也不能用于 mechanics metric selection。

## 下一阶段 gate

只有以下条件同时成立，才允许 Phase-16C authoring 全新的 v2 benchmark fixtures：

1. 本阶段五个新增路径独立提交；
2. 主 agent 回填 exact canonical commit 与三个 Git blob identities；
3. focused canonical suite 仍为 green；
4. `py_compile` 与 `git diff --check` green；
5. fixture adapter 继续只调用 canonical owner，static ownership guard green；
6. fixture owner 不 import evaluator，不计算 metric/contrast/bootstrap/gate；
7. v2 fixture 使用全新 source banks，且不读取/转换 Phase-15 v1 final；
8. 任何 benchmark authoring 前 canonical artifact SHA-256 精确等于本记录值。

若任一条件失败，fixture authoring gate 保持关闭，并以新的 standalone research record 保存修复或
negative outcome。

## 提交锚点

Phase-16B implementation commit：
`075976bdb1198147a293fe870ead6b4ee1ac2076`。

该 implementation commit 中的精确 Git blob identity：

- canonical owner：`2daf5935879491bddf8496c8828d6d407d91517b`；
- conformance module：`1f19640e78d6e78acde81e2b38513c1feb66676a`；
- conformance artifact：`a2f7b9f44727faa315a70943cddc77ba576a06a7`；
- focused test：`6d3d8eaf2def6df5c67c2f2bb7f4e5b95aa713b1`；
- 回填前研究记录：`a699a61bfbeb372a85553b63541fb363eb6dd318`。

本节回填由后续 documentation-anchor commit 保存；它不改变上述 canonical source、test 或 artifact
blob。回填前研究记录 blob 被保留，是为了避免文档自引用造成不可满足的固定点。

Documentation-anchor commit：`24cae7849679d353d85565b468ddfc4cbe2f7671`。

Code-spec commit：`a40549cdfdbd565a2339ebb2700a938e8f2d96d1`。

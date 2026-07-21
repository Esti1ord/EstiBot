# Phase-17F4A V4 source-freeze placeholder protocol correction

## Correction decision

Committed V4 pure owner 缺少 protocol 所要求的 implementation identity placeholders，因此不能直接形成
constants-only source freeze。本修正冻结一个两阶段 identity state：

    pending = four exact zero-40 placeholders + authorization false
    frozen = four exact nonzero lowercase-40 identities + authorization false
    mixed/authorization true = invalid

先提交带 zero placeholders 的新 pure-owner implementation version并独立检查/锚定；随后 source-freeze
commit 只替换四个 placeholder values，不改变 schema、banks、schedules、topology、API、tests 或
authorization boolean。

## 一、Upstream identities

    implementation anchor commit = 49cd1010650937d7c24b6f5787add956cbbcaf8f
    implementation anchor blob = 654ecf226d9f4c0836c967cc79fe7f5045d76653
    current implementation commit = b2603727dd976a543af5a23e3c5b6492d2968b4d
    current owner blob = d10f9f5d1ae003803ae9641a6a5917b55ac957f8
    current test blob = 7e3d822c72b81519caac9abaf0e8e20bbe981105
    current independent-check commit = 411ce057a3ffd40ebe5717c18c9d6e7dc8c78fc6

Current implementation remains valid historical evidence but is superseded for source-freeze purposes by the new
placeholder-capable implementation version.

## 二、Exact placeholder constants

Owner source 增加且只增加以下 public module constants，顺序固定：

    FIXTURE_IMPLEMENTATION_COMMIT = "0" * 40
    FIXTURE_IMPLEMENTATION_OWNER_GIT_BLOB = "0" * 40
    FIXTURE_IMPLEMENTATION_TEST_GIT_BLOB = "0" * 40
    FIXTURE_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "0" * 40
    FIXED_PUBLICATION_AUTHORIZED = False

## 三、Identity-state owner

Private owner：

    _implementation_identity_state() -> str

返回值只允许：

    implementation_pending
    implementation_frozen

规则：

- 四值全为 exact built-in string zero-40 且 authorization exact False -> pending；
- 四值全为 exact built-in lowercase 40-hex、均非零且 authorization exact False -> frozen；
- mixed zero/nonzero、uppercase、subclass、wrong length/type 或 authorization True ->
  fixture_v4:upstream；
- 不读取 Git、HEAD、source file、environment 或 repository。

## 四、VerifiedUpstreamContract extension

Dataclass 末尾增加：

    fixture_implementation_commit: str
    fixture_implementation_owner_blob: str
    fixture_implementation_test_blob: str
    fixture_implementation_anchor_commit: str
    fixed_publication_authorized: bool
    implementation_identity_state: str

verify_upstream_contract() 重算 state 后填充，_require_upstream() 继续要求 exact dataclass equality。

Manifest upstream_identities 因此绑定 pending/frozen state。任何同步伪造 payload 仍被 deterministic rebuild
和 expected canonical bytes 拒绝。

## 五、Render and artifact semantics

### 5.1 Pending implementation

Pure focused tests 可在 pending state 构造 in-memory objects/bytes，用于 topology、isolation、canonical 和
hostile验证。这些 bytes：

- 不是 fixed artifact identity；
- 不得写入 tests/fixtures；
- 不得被 publisher 接受；
- 不得进入 publication preflight。

### 5.2 Frozen implementation

四 placeholders 由 source-freeze commit替换为新 placeholder-capable implementation commit 的 commit、owner
blob、test blob 和 documentation anchor commit。Authorization 仍为 False。

只有 frozen state 的 pure render output 才可进入 later publisher implementation/preflight。Publisher 必须
验证 state=implementation_frozen 和四 identities exact match。

### 5.3 Byte change

Pending→frozen 会改变 manifest/partition upstream_identities，因此 canonical bytes/hash 会变化。这是
预注册 source binding，不是 fixture content/schema/schedule change。Fixed artifact hashes只能在 source
freeze 后计算。

## 六、Lifecycle-aware tests

Test file 不得在 source-freeze commit 中修改。实现版本预先加入 lifecycle-aware assertions：

1. 四 values 全零时 state 为 pending；
2. monkeypatch 四个 nonzero lowercase-40 values时 state 为 frozen；
3. mixed/uppercase/subclass/wrong type/authorization true fail upstream；
4. manifest upstream identity mirrors current state；
5. pending/frozen render 的 non-identity content projection byte-identical；
6. pending/frozen full bytes不同；
7. source-freeze historical diff 只允许四 constant value changes；
8. FIXED_PUBLICATION_AUTHORIZED 必须持续 exact false。

Source-freeze 后同一 focused test file 必须继续通过，不允许 deselect 或修改零断言。

## 七、New implementation sequence

    1. correction commit
    2. correction anchor commit
    3. placeholder-capable implementation + lifecycle-aware tests + record
    4. post-commit independent check
    5. new implementation documentation anchor
    6. constants-only four-value source freeze
    7. source-freeze check and record

原 Phase-17F4 implementation anchor 不被删除；它记录了缺口发现和历史 owner identity。

## 八、Source-freeze exact diff

Allowed source diff：

    FIXTURE_IMPLEMENTATION_COMMIT: zero -> exact implementation commit
    FIXTURE_IMPLEMENTATION_OWNER_GIT_BLOB: zero -> exact implementation owner blob
    FIXTURE_IMPLEMENTATION_TEST_GIT_BLOB: zero -> exact implementation test blob
    FIXTURE_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT: zero -> exact new anchor commit

Forbidden：

- 修改 authorization；
- 修改 tests；
- 修改 any other source line；
- 添加 publisher/CLI/path capability；
- 修改 protocol/correction identities；
- 生成 fixed artifact。

## 九、Privacy and authorization

本 correction 不读取/生成 fixed artifacts 或 predecessor future data。用户 chat_archive 等 dirty paths 不在
研究 scope，继续排除。

    placeholder implementation authorized = false until correction anchor
    source freeze authorized = false
    publisher authorized = false
    fixed publication authorized = false

## 十、待提交 identities

    correction commit = pending
    correction blob = pending
    correction anchor commit = pending

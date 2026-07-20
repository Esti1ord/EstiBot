# Phase-17B1 V3 Fixture Context Schema 协议修正

## 修正结论

Phase-17B fixture owner implementation 尚未开始、所有 fixed v3 fixture/receipt/result/failure paths 仍
absent 时，结构推演发现已锚定 Phase-17B protocol 的 `FixtureCase` 只有 `context_topology`、referent 和
addressee contract，却没有保存实际 invented multiparty turns。

若按原 schema 实现，未来 `context_fit` 与 `context_reference_fit` 只能验证研究者声明的标签，不能从
实际群聊上下文重算 direct reply、reply chain 或 multiparty reference。这会削弱本阶段新增的自然群聊
构念，并允许同步修改 topology/target/candidate 后表面自洽。

本修正在任何 owner、test、fixture bytes、hash、receipt 或 evaluator 出现前增加 exact
`ConversationContext` schema。它不改变六条件、96/8/24/576 拓扑、style-card/LX/LM construct、schedules、
bootstrap、publication 状态机或 claims boundary。

## 上游身份

Phase-17B protocol freeze：

```text
7bed546685e8d481c77544b411b00301ebc2838d
```

Phase-17B protocol documentation anchor：

```text
47fe9d53475864b5a4ad73430a2aafd91cb8b4f4
```

本修正必须作为后续独立 commit 提交，并在 owner implementation 前建立 documentation-only anchor。

## Exact change

Public API order 在 `GroupStyleCard` 后增加：

```text
ConversationContext
```

`FixtureCase` exact keys 在 `context_topology` 后增加：

```text
context
```

`ConversationContext` frozen/slotted fields 和 rendered exact keys：

```text
turns
current_turn_token
bot_token
bot_addressed
proactive_window
required_addressee_token
forbidden_addressee_tokens
required_referent
forbidden_referents
```

每个 context 精确三个 invented turn objects，每个 turn exact keys：

```text
turn_token
speaker_token
author_role
text
reply_to_turn_token
mentions
referent_anchors
```

Exact topology rules：

- current turn 是第三个 turn，reply target 只能指向更早 turn；
- reserved bot token 永不作为 speaker，所有 turn `author_role=member`，因此 context 不含 bot reply；
- direct reply 的 current reply-to 为 null；non-proactive mentions 仅 bot，proactive mentions 仅一个 earlier
  member。Turn1/2 各一个 forbidden anchor，current 仅一个 required anchor；
- reply chain 精确为 turn2→turn1、turn3→turn2；non-proactive current mentions 仅 bot，proactive为空；
  required anchor 只由 turn1 建立，turn2/3 anchor lists 为空；
- multiparty reference 的 current reply-to 为 null、精确三个不同 member speakers；non-proactive current
  mentions bot+两个 earlier members，proactive mentions两个 earlier members且无bot；turn1/2各一个anchor，
  current精确两个anchors；
- required addressee 是 current speaker，其他 mentioned members 为 forbidden addressee tokens；semantic
  referent anchors 与 speaker/addressee tokens 分开；
- proactive family 由 exact `proactive_window=true` 标识，三种 topology 都使用上述无-bot变体，
  `bot_addressed=false`；其他 families 使用含bot变体且true；
- target addressee、required/forbidden referents 必须与 context 重算结果一致；
- candidate `context_referent` 必须等于 required referent，且不得包含 forbidden referent commitment；
- context text/token/fingerprint 三 partitions exact disjoint。

Required referent 是 turns 的确定函数：direct=current唯一anchor；reply-chain=turn1唯一anchor；multiparty=
current两个anchors的lexical minimum。Forbidden referents 精确等于全体distinct anchors去掉required后的
sorted list。每个anchor必须在所属turn text完整出现一次。Reply-to shape、mentions cardinality与anchor
cardinality使三种topology互斥；匹配零个或多个均拒绝。

Exact bounds：turns length 3；token length `1..96`；text length `1..240` 且 nonempty/no control/private ID；
mentions/referent anchors 为 sorted unique exact string list、长度 `0..4`；reply-to 为 null 或 earlier turn；
bool 为 exact bool。Root labels 不能覆盖 turn-derived result。

## Privacy 与访问边界

所有 turns、speaker tokens、mentions 和 referents 为新 authored invented data。不得读取：

- 真实 QQ/群聊；
- prompt、搜索 evidence 或 style database；
- v1/v2 fixture 或 source banks；
- v3 fixed fixture，因为它们仍不存在。

Context 会进入未来 authored partition bytes，因此不属于 aggregate output；receipt/result/failure 和后续
tracked evidence 仍不得包含逐 turn text、speaker token 或 referent。

## Test additions required later

Owner focused tests 必须独立重算并 hostile-test：

- exact three-turn topology；
- current/reply-to order；
- reserved bot token、member-only author role 与 no-bot-reply；
- direct/reply-chain/multiparty contracts；
- required/forbidden addressee 与 semantic referent 分离；
- proactive window 与 speak/silence 不漂移；
- target/context/candidate referent linkage；
- missing/duplicate/foreign turn token；
- wrong mention/addressee/referent；
- synchronized context+target+candidate tamper；
- cross-partition context text/token/fingerprint overlap；
- real identifier/private content rejection。

## Commit order 与授权

1. commit 本修正记录与 protocol exact schema diff；
2. documentation-only anchor 回填修正 commit、protocol corrected blob 与修正记录 pre-anchor blob；
3. 独立检查修正未改变其他冻结构念；
4. 只有该 anchor 完成后，fixture owner implementation 才继续获授权。

当前：

```text
fixture_owner_implementation_authorized = false
fixed_fixture_publication_authorized = false
evaluator_authorized = false
selection_authorized = false
final_authorized = false
```

## Correction commit anchors

Context-schema correction commit：

```text
aaa4db12be6bbb95024ee3d354786f28e584b14d
```

Corrected Phase-17B protocol Git blob：

```text
1bffe4cbc65c6c92f79338f7c12318fe90897d16
```

Correction-record pre-anchor Git blob：

```text
a97ba0465a712ab0a628a33add20fe73b51457d2
```

Correction documentation anchor 是包含本 backfill 的后续 documentation-only commit，不能在自身正文
中自我命名。该 anchor 提交后授权变为：

```text
fixture_owner_implementation_authorized = true
fixed_fixture_publication_authorized = false
evaluator_authorized = false
selection_authorized = false
final_authorized = false
```

## Rollback

提交前可删除本记录并恢复 protocol diff。提交后若拒绝该修正，应 revert 修正 commit 与其 anchor；不得在
owner implementation 后静默移除 context，因为那会改变 fixture schema 和研究构念。

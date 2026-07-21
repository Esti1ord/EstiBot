# Phase-17G8 V4 development publisher implementation anchor

## Anchor decision

The corrected V4 development publisher implementation and its post-commit independent check are committed。The exact
corrected source/test tree passes focused invented-only、compile、capability and evidence-conservation checks。The original
Phase-17G6 implementation commit remains retained historical evidence but was explicitly superseded by the corrected
implementation and cannot serve as the publisher source-freeze implementation identity or an acceptable rollback target。

This anchor accepts only corrected implementation commit
`fea0535c9a4c0e54cc9c1586ff449df4e5f3831b` and only authorizes the next constants-only publisher source freeze。
Authorization must remain false；fixed public entry、fixed manifest/development reads、receipt/result/failure publication、
artifact regression and future partition access remain unauthorized。

This document does not prewrite or guess its own commit/blob。After G8 is committed, the main session must obtain the
actual full G8 commit and use it as the fourth source-freeze value。G8's blob is not a publisher placeholder value and is
not written back into this document。

## Exact accepted implementation identities

```text
corrected publisher implementation commit = fea0535c9a4c0e54cc9c1586ff449df4e5f3831b
corrected publisher source Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
corrected focused-test Git blob = 69bd3ed489862751685523592eaeffcfb5c9aa42

post-commit independent-check commit = 4ef96e37e9ecc8da8b57d02d50459068ccb59997
Phase-17G7 independent-check Git blob = e4da8aff0204a339f91535df8a07c6bd16fa6f98
```

Named Git projection confirms the publisher source/test at independent-check commit are exact
`e6e28b... / 69bd3e...` and unchanged from the corrected implementation commit。The corrected implementation commit is an
ancestor of the independent-check commit。

Correction authorization baseline：

```text
Phase-17G5E publisher API correction anchor commit = 598f62122caa4239c1caf304fe2643f68af8fab5
Phase-17G5E publisher API correction anchor Git blob = 27c32c6f758bf3f55e2b8797079e49df5a0fbc53
```

## Exact implementation and negative-history records

All record identities were independently resolved using
`git rev-parse <owning-commit>:<exact-path>`：

| Record | Final owning commit | Exact Git blob | Evidence role |
|---|---|---|---|
| Phase-17G6 implementation | `a7090e23c9ade871d740823e0b641a41084c2b65` | `eb7847c81c33cc75cabac7544829c87178989bdb` | Original publisher implementation baseline, later superseded |
| Phase-17G6A envelope failure | `a7090e23c9ade871d740823e0b641a41084c2b65` | `319d66bddd9da644ccfe51945225d96d4c3197a1` | Retained invented envelope and canonical-map test failure |
| Phase-17G6B count/failure test | `a7090e23c9ade871d740823e0b641a41084c2b65` | `5c4580e8bb18ee49e2b4a18d6fa934224c251124` | Retained operation-count and durable-failure correction evidence |
| Phase-17G6C CLI scope failure | `a7090e23c9ade871d740823e0b641a41084c2b65` | `e84063c9334ba77a990359d73768e4362b5402aa` | Retained focused-test scope failure |
| Phase-17G6D result visibility failure | `a7090e23c9ade871d740823e0b641a41084c2b65` | `1d706ebfe7c8129676319afba51cc7de3ad222d3` | Retained result availability/prefix correction evidence |
| Phase-17G7A hostile check failure | `4ef96e37e9ecc8da8b57d02d50459068ccb59997` | `c75047b9295da83940bc927c40456cc5fa8523ea` | Final retained seven-defect hostile independent-check failure record |
| Phase-17G7B corrected implementation | `4ef96e37e9ecc8da8b57d02d50459068ccb59997` | `7fb69f22c61cef2828f641c8307b58b502ed1cc9` | Final corrected evidence-conservation/filesystem implementation record |
| Phase-17G7 independent check | `4ef96e37e9ecc8da8b57d02d50459068ccb59997` | `e4da8aff0204a339f91535df8a07c6bd16fa6f98` | Exact corrected publisher acceptance and freeze-only next gate |

G7A/G7B were first created in corrected implementation commit `fea0535...` with blobs
`c0a9f0bbaf313e0032199249d5f8c1ace68941cb` and `4cd0ac5370f59a0bbb00ebde1aa3a1803a120cde`；
their final records in `4ef96e3...` bind the completed post-commit identities。Both first and final identities remain
historical evidence；the final owning blobs above are authoritative for this anchor。

## Superseded G6 boundary

Original G6 commit：

```text
superseded implementation commit = a7090e23c9ade871d740823e0b641a41084c2b65
superseded publisher source blob = 4cc923b48b03a2c810d007bf8aa61ec9c1451e1b
superseded focused-test blob = 804991f16333c0fa7c5bbaec97eee0aaf8a0a1d9
```

G7A proved seven substantive evidence/filesystem weaknesses：future operation-count claims、missing full evaluator replay、
wrong input stage、unbound directory inode、unbound receipt writer/readback inode、missing result-terminal fault seam and
post-terminal close reversal。Therefore：

- `a7090e2...` is not an accepted implementation commit；
- source blob `4cc923...` and test blob `804991...` cannot enter publisher freeze constants；
- rollback to G6 may reproduce history only and cannot restore an accepted state；
- the exact accepted rollback/source-freeze base is corrected commit `fea0535...` with `e6e28b... / 69bd3e...`；
- all G6A-D and G7A negative records remain retained and cannot be deleted or rewritten as passing evidence。

## Accepted publisher implementation surface

Accepted executable paths are exactly：

```text
qq_hermes_bridge/language_mechanics_v4_development_publication.py
tests/test_language_mechanics_v4_development_publication.py
```

G7 independent check confirms：

- exact six-name public API、signatures、frozen/slotted outcome and 14/7 governance maps；
- pending publisher lifecycle with four zero placeholders and exact false authorization；
- actual result/failure bytes binding、nonrecursive prefix validation and exact receipt/event key sets；
- full evaluator result replay using actual caller-owned manifest/development bytes and frozen evaluator source；
- per-operation success/failure conservation without future count claims；
- stable directory and receipt device/inode capability binding；
- retained result visibility only after write/fsync/readback/inode/private validation；
- result terminal append boundary and post-terminal close isolation；
- CLI inertness、private temporary fault seams、content-safe repr/errors/output and future-zero capability。

Accepted focused/static evidence：

```text
post-commit focused pytest = 34 passed in 0.38s
named py_compile = pass, publisher source + focused test
named AST/import/capability scan = pass, 2 / 2 files
Trellis implement/check validation at acceptance = 123 / 123 and 123 / 123
fixed readers/publisher public entry = not run
```

These results use invented canonical bytes、temporary directories and private seams only。They do not prove official
development mechanics、Git/index preflight、real-group behavior、model generation、human preference or production effect。

## Current publisher state before source freeze

Accepted publisher source contains exactly：

```text
PUBLISHER_IMPLEMENTATION_COMMIT = "0" * 40
PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB = "0" * 40
PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB = "0" * 40
PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "0" * 40
FIXED_DEVELOPMENT_AUTHORIZED = False
```

The all-zero pending state keeps public fixed entry at source boundary before repository/fixed target construction、receipt、
input read or evaluator call。Source freeze must not set authorization true and does not itself authorize execution。

## Exact next publisher source-freeze authorization

After G8 is committed, one constants-only source freeze may replace exactly four values in
`qq_hermes_bridge/language_mechanics_v4_development_publication.py`：

```text
PUBLISHER_IMPLEMENTATION_COMMIT
  zero placeholder -> fea0535c9a4c0e54cc9c1586ff449df4e5f3831b

PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB
  zero placeholder -> e6e28b4971611b0e4d131c8423a4ef82fac2d9c6

PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB
  zero placeholder -> 69bd3ed489862751685523592eaeffcfb5c9aa42

PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
  zero placeholder -> actual committed Phase-17G8 anchor commit
```

The fourth identity is obtained only after this anchor commit exists。It must be exact lowercase full commit and contain
this reviewed anchor；it is not inferred from branch、abbreviation、environment、mutable runtime HEAD or publisher
self-reference。

`FIXED_DEVELOPMENT_AUTHORIZED` remains exact built-in `False`。No other source assignment、governance map、API、event、
receipt/failure schema、error order、operation counter、CLI、private seam、import、comment or formatting may change。

## Exact source-only commit boundary

The source-freeze commit must contain：

```text
changed tracked file count = 1
changed file = qq_hermes_bridge/language_mechanics_v4_development_publication.py
changed semantic values = exact four placeholders only
test changes = 0
test blob = 69bd3ed489862751685523592eaeffcfb5c9aa42
documentation changes = 0
context changes = 0
spec changes = 0
FIXED_DEVELOPMENT_AUTHORIZED before/after = False / False
fixed artifact operations = 0
```

The verifier must reconstruct frozen source from blob `e6e28b4971611b0e4d131c8423a4ef82fac2d9c6` by exact four
unambiguous replacements and bind corrected implementation/test/G8 ancestry。Partial、mixed、duplicate、extra、wrong、
uppercase or malformed replacement fails closed。The superseded `4cc923...` source cannot be a reconstruction base。

The source-freeze commit contains only publisher source。After it commits, create a separate Phase-17G9 source-freeze
record and a separate independent source-freeze check。Those later documentation commits bind the actual freeze commit/
blob、unchanged test、False authorization、historical reconstruction and zero fixed operations；they cannot be folded into
or amend the source-only commit。

## Permitted source-freeze checks

Only exact named checks are allowed：

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_development_publication.py
./venv/bin/python -m py_compile qq_hermes_bridge/language_mechanics_v4_development_publication.py
named AST/import/capability scan over exact publisher source + focused test
named exact four-replacement reconstruction from e6e28b...
git diff --check -- exact publisher source and current G9 records
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
```

Do not run broad/root pytest、fixed public publisher、fixture publisher、artifact regression、development artifact test or
any fixed/future reader。

## Privacy, observability and rollback

```text
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition operations = 0
fixture publisher/artifact regression imports or calls = 0 / 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
```

This anchor records aggregate identities、fixed test counts and authorization topology only。It contains no fixture
leaves、chat、QQ identifier、nickname、prompt、URL、secret、private path、search evidence or model output。

Rollback：before source-freeze commit, reverse only the uncommitted four values and return to source blob `e6e28b...`。
After freeze commit, retain the exact frozen identity。Any focused/static/reconstruction failure requires a standalone
G8x/G9x record and stop；do not edit test、add a fifth source change、set authorization true or fall back to superseded G6。

## Still unauthorized

This anchor does not authorize：

- any publisher source edit except exact four-value freeze；
- source-freeze commit containing test、docs、context or spec；
- fixed public publisher invocation；
- fixed manifest/development read；
- fixed receipt/result/failure creation；
- publisher preflight or publication；
- artifact regression；
- selection/final access；
- evaluator modification；
- API、receipt/failure schema、event order、counts、privacy or future-zero changes。

Publisher implementation becomes frozen only after source-only commit plus separate G9 record/check。Fixed execution
still requires a later committed dual-source preflight and exact one-shot authorization。

## Trellis context routing

This G8 document must occur exactly once in `implement.jsonl` and exactly once in `check.jsonl`：

```text
implement reason = exact corrected publisher implementation identity and four-value source-freeze authorization
check reason = reject superseded G6 and verify one-file/four-value/False/test-unchanged freeze boundary
```

Do not duplicate any existing G6/G7 context row。

## Named checks and next gate

This anchor phase permits only：

```text
git diff --no-index --check /dev/null \
  .trellis/tasks/07-20-language-mechanics-v3/research/phase-17g8-v4-development-publisher-implementation-anchor.md
git diff --check -- exact G8 + implement/check context files
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
named implementation/source/test/record/ancestry/context/placeholder assertions
```

No pytest、py_compile、import、code/test modification、publisher execution、artifact regression or fixed artifact command
runs in this anchor phase。

Named check results：

```text
anchor untracked whitespace check = pass
anchor Markdown fence parity = pass
named anchor/implement/check diff check = pass
corrected implementation/source/test identities = pass
G6/G6A/G6B/G6C/G6D/G7A/G7B/G7 record Git blobs = 8 / 8
superseded G6 -> corrected implementation -> independent check ancestry = pass
publisher source/test worktree modifications = 0 / 0
publisher source/test blobs = e6e28b... / 69bd3e..., pass
publisher placeholder/authorization state = four zeros + exact false, pass
G8 implement/check context uniqueness = 1 / 1
Trellis implement context validation = 125 / 125
Trellis check context validation = 125 / 125
pytest/py_compile/import/publisher/artifact regression/fixed artifact access = not run, as required
```

After this anchor commits, the only next implementation is the exact source-only four-value publisher freeze。

```text
corrected publisher implementation accepted = true
superseded G6 accepted for freeze = false
publisher source-only four-value freeze = authorized only after this anchor commit
FIXED_DEVELOPMENT_AUTHORIZED = false
fixed development execution = unauthorized
future access = unauthorized
```

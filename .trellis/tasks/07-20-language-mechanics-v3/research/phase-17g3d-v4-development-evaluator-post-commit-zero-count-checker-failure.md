# Phase-17G3D V4 post-commit zero-count checker expectation failure

## Event and conclusion

Phase-17G3 post-commit external governance/mechanics AST check错误地假设 `ZERO_COUNT_KEYS`应有28项，因此在已提交
source实际返回27项时停止。Committed Phase-17G protocol §9.2和 implementation source都精确列出同一27项；
失败来自 checker手工 count expectation，不是 evaluator zero surface缺项、extra key、future capability或 result
schema regression。

该 verification-scope negative run独立保留，后续 corrected pass不得覆盖它。

## Baseline and exact scope

```text
implementation commit = f307500a53457e196e96cff5695069de7eaece0b
implementation source blob = ffc35f07039ed4552775a4526c3ea62d8f4b9ce0
implementation test blob = 266bfe45c20665dc245863c73ec644bb5059ac32
fixed development authorization = false
```

Checker只 AST-parse committed `qq_hermes_bridge/language_mechanics_v4_study.py`，没有 import evaluator、运行
publisher或读取任何 fixed/future artifact。

## Failed assertion and actual contract

Erroneous external assertion：

```text
len(ZERO_COUNT_KEYS) == 28
```

Authoritative actual shape：

```text
old/fixture/artifact counters = 7
future_partition_* counters = 9
real/private/model/runtime/search/OCR/OneBot/network/thread/process/subprocess counters = 11
total = 27
false-claim keys = 7
```

Protocol §9.2与 committed source的27项 names/order exact equal；没有缺失 protocol key，也没有 extra executable
counter。First checker output只有 `zero count shape mismatch`，未产生 implementation capability finding。

## Correction and rerun gate

Corrected external checker必须比较完整 authoritative 27-name tuple，而不是只把错误 numeric expectation从28改为
另一个未绑定数字。它还必须继续验证：

- 16-key governance map及四项 actual correction identities；
- A0～A6 exact order和24 gates；
- two label-free core calls、two same-label result constructions、two signatures；
- exact type -> binding -> source -> anchor precedence；
- 27 zero counters与7 false claims exact order。

Corrected run若出现任何新 finding，必须再建 standalone record，不得修改 committed source/test。

Corrected rerun result：

```text
corrected named governance/mechanics AST assertions = pass
protocol identities/ablations/gates/zero/false = 16 / 7 / 24 / 27 / 7
label-free core/same-label result/sign calls = 2 / 2 / 2
implementation finding = false
```

Corrected checker使用完整 authoritative 27-name tuple与7-name false-claim tuple，不再依赖裸 numeric guess。

## Privacy, capability and rollback

```text
fixed manifest/development reads = 0 / 0
future partition locator/path/stat/open/read/hash/decode/evaluate/import = 0
publisher/artifact regression imports or calls = 0
source/test modifications = 0
```

记录只含 aggregate key counts、commit/blob identities和 fixed checker class；不含 fixture leaves、chat、QQ
identifier、URL、prompt、secret、search evidence或 private path。

```text
failure record commit/blob = pending
implementation finding = false
```

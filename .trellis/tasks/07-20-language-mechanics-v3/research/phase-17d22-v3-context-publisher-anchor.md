# Phase-17D22 V3 context publisher anchor

## Anchored identities

```text
publisher implementation commit = 2d9bc4899428cbac0f7f02d37954f5efce86baa5
publisher owner blob = 8d0af7aec34b21edddf4fd196eecd7539794eb64
publisher test blob = ef183da8d3514272f528f52f3f211218384d4f6c
implementation record blob = 573135360a79491ddc6fcda35fd0923d359a0850
publisher check commit = 1bdb403c2e333713126aa1e5da29eadf46f862b3
publisher check blob = 4efc0bd31d7efdc3f9241b8e319f966f08d8e4a1
pure evaluator freeze = 7b9cd4e1497e57f932fca4aa4a3a6dc07ec4e954
```

## Freeze authorization

The next publisher source commit may replace exactly four zero implementation identities. It must not embed its own
source commit。No other source/test change is authorized。

The resulting publisher freeze commit and pure evaluator freeze commit must both be independently checked by the fixed
preflight before the one official transaction。

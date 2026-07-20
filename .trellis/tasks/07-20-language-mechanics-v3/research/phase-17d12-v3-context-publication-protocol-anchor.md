# Phase-17D12 V3 context publication protocol anchor

## Anchored protocol

```text
publication correction commit = 8159d2269dc6625384a19b1d8af90219e1609ab9
publication correction Git blob = 358a38f84aa2c5486889221c138a5444c7582f93
evaluator provenance freeze = b445b1b
fixed receipt/result/failure absent = true
fixed input reads = 0
```

The correction was committed before publication source/test creation and before any fixed development transaction。

## Implementation authorization

This anchor authorizes only：

```text
qq_hermes_bridge/language_mechanics_v3_context_publication.py
tests/test_language_mechanics_v3_context_publication.py
temporary-directory invented publication tests
```

The implementation must retain the exact receipt/failure paths、schemas、domains、event order、failure stages、public
API and fixed CLI frozen by the correction。It must pin the evaluator freeze commit/blob and cannot alter evaluator
source or result constructs。

Fixed manifest/development read、fixed receipt creation and result/failure publication remain unauthorized until
publisher implementation/check/anchor/freeze and a separate preflight are committed。

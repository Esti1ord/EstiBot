# Phase-17G5B2 V4 source-freeze context-count checker seed-row failure

## Event and conclusion

Phase-17G5B首次 G5/G5B/G5A context uniqueness checker假设每个 JSONL row都有 `file` key。Trellis context包含
合法 seed/example metadata row，checker直接索引 `row['file']`时抛出 `KeyError`。同一 invocation随后运行的
authoritative Trellis validator仍通过 `117 / 117`。

这是 external checker未过滤 non-context seed row的 verification-scope failure，不是 duplicate/missing context、
JSONL schema、source freeze或 publisher authorization failure。

## Failed checker and correction

```text
failed operation = Path(row['file']).name
failure = KeyError: file
Trellis validation in same invocation = pass, 117 / 117 and 117 / 117
```

Corrected checker使用 `row.get('file')`，只统计 exact string context paths，并继续要求：

- G5、G5B在 implement/check各 exact once；
- 两项 reasons在同一 JSONL内 distinct；
- G5A保持 exact once，不被 G5/G5B additions重复；
- authoritative Trellis validation保持117/117。

Authoritative corrected rerun：

```text
implement.jsonl G5/G5B/G5A counts = 1 / 1 / 1; reasons distinct
check.jsonl G5/G5B/G5A counts = 1 / 1 / 1; reasons distinct
Trellis implement/check validation = 117 / 117 and 117 / 117
implementation/context finding = false
```

## Privacy and capability boundaries

```text
source/test modifications = 0
fixed reads = 0
publisher/future operations = 0
context content mutation caused by failure = 0
```

记录不含 fixture leaves、chat、QQ identifier、URL、prompt、secret、search evidence或 private path。

```text
failure record commit/blob = pending
implementation/context finding = false
```

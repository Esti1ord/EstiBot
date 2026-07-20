# Phase-17C10 corrected evaluator provenance freeze

## Decision

Corrected evaluator source只把四个 corrected zero anchors替换为 prior identities：

```text
corrected implementation commit = f0c89f3fa633f9cf8fceaab845d53860f1697254
corrected owner blob = 714dd168e1872b31f7f552d04477a794d68b5535
corrected test blob = 40bf833ca28d5b053cf8b34f437285f229cd4b26
corrected documentation anchor = 55e54d05b8df73404bc33a027aecca521bf8aa28
```

本 source freeze不硬编码自身commit。形成提交后，actual freeze commit作为新外部source label用于preflight
和第二次fixed development transaction。

## Exact source scope

相对 corrected implementation source：

```text
source diff = 4 additions / 4 deletions
test diff = zero
```

Manifest map-order fix、metrics、statistics、gates、paths和privacy均不再变化。

Freeze verification：

```text
working freeze owner blob = d081d7a8e1c77f259bd1534723ec8666e0992290
focused = 11 passed, 2 deselected in 22.39s
py_compile = exit 0
documentation consistency = 6 passed in 0.03s
Trellis = implement 37 / check 37 valid
diff whitespace = no finding
fixed result = absent
```

Freeze-aware repository-safe：

```text
2300 passed, 10 deselected in 183.69s
```

十个 deselection 是四个 Phase-16、四个 Phase-17A 和两个 corrected source-freeze lifecycle assertions。

## Retained prior failure

```text
first spent source = bb6c47c63535bdc915f1f94cfd36d76e0dc8f0aa
failure commit = 5936d532e1a29fa4e643f68e52fcf6ed631ae2ec
first result = absent
same-source retry = forbidden
```

Second attempt必须使用本 freeze形成的新source commit，并在result record同时引用old failure。

## Lifecycle tests

Corrected anchors非零后，以下两项再次成为source-freeze lifecycle deselections：

```text
test_protocol_constants_public_api_and_locked_filesystem_entry
test_cli_invalid_and_locked_valid_shape_do_not_reach_fixed_files
```

Frozen corrected test blob不得修改。Provenance-aware focused/repository-safe commands精确 deselect它们，且在
新preflight前不得运行valid fixed development entry。

## Authorization

```text
new_preflight_authorized = true after freeze commit
fixed_development_read_authorized = false until preflight commit
selection_authorized = false
final_authorized = false
```

Preflight必须证明：new freeze owner/test byte comparison、old failure retained、result absent、manifest explicit
partition order consumer通过aggregate-only diagnosis，以及唯一second transaction命令。

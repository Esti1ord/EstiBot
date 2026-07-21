# Phase-17G5B1 V4 source-freeze ancestry checker path/fail-fast failure

## Event and conclusion

Phase-17G5B首次 lineage/ancestry shell check使用了不存在的 G4E anchor filename，并且 command没有启用
fail-fast。`git rev-parse`正确输出 fatal error，但后续独立 assertions继续执行，最终 shell又打印了 misleading
`pass` line。

这是 verification command composition failure，不是 anchor identity、ancestry、source freeze、test blob、False
authorization或 evaluator implementation failure。本负运行独立保留；misleading pass不得作为证据。

## Baseline and failed command state

```text
source-freeze commit = 8ca8b6ac6aba0ae2f2f2ad59203a48637fc933fd
frozen source blob = c07c885bf35108e8ac3df1bd734a511f3d049cc3
corrected implementation anchor = b112bd2aec97a0516a0e8c70fb08127f32b95d89
actual G4E filename = phase-17g4e-v4-evaluator-corrected-implementation-anchor.md
incorrect checker filename = phase-17g4e-v4-evaluator-lifecycle-aware-corrected-implementation-anchor.md
```

Observed failed output包含 exact missing-path fatal，随后因 shell未 `set -e`继续并打印 pass。该 pass已撤销。

## Correction and authoritative rerun

Corrected command：

- 使用 actual committed G4E path；
- 要求 anchor blob exact `60c60bf128e6ede93560070f19cc2b9208984db9`；
- 在 command首行启用 `set -e`；
- 重新检查 implementation -> anchor -> freeze ancestry、test unchanged、worktree source/test blobs、authorization
  false以及 source不含 self freeze commit/blob。

Authoritative corrected result：

```text
lineage/ancestry/False/test-unchanged/no-self-identity assertions = pass
implementation finding = false
```

## Privacy and capability boundaries

```text
source/test modifications = 0
fixed reads = 0
publisher/future operations = 0
pytest/import caused by checker failure = 0
```

记录不含 fixture leaves、chat、QQ identifier、URL、prompt、secret、search evidence或 private path。

```text
failure record commit/blob = pending
```

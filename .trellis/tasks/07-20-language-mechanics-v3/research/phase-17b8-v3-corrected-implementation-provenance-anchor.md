# Phase-17B8 V3 Corrected Implementation Provenance Anchor

## Anchor decision

Phase-17B5 source-binding correction 的 owner/test 实现已形成 distinct corrected implementation commit：

```text
5fc4f8b88fba0163c052c67b089b86a9467c8e63
```

本文冻结该 prior commit 的 exact owner、test 和 corrected implementation/check record blobs。包含本文
backfill 的 documentation-only commit 将成为四常量 provenance freeze 的
`PHASE17B_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT`。

## Frozen corrected identities

| Identity | Exact value |
|---|---|
| corrected implementation commit | `5fc4f8b88fba0163c052c67b089b86a9467c8e63` |
| corrected owner Git blob | `7a3f590982aeafdfaf34ad53c3068b08358fc8cb` |
| corrected focused-test Git blob | `e8a59c2843c989ac3869a164bea0c431c2e7d1ad` |
| corrected implementation record pre-anchor blob | `8c096573c5da9336a4aa75b6d007be9f5fbd3a79` |
| corrected check record Git blob | `a19973351f0e5b2781bb80c2eb5a6e69bf5da1d9` |

Verification command：

```bash
git rev-parse \
  5fc4f8b88fba0163c052c67b089b86a9467c8e63:<exact-relative-path>
```

## Relationship to original implementation

Original implementation remains：

```text
commit = 119b4adbfa2f0d1b60c217c51318edebc59b55d8
owner blob = 2ad79b5f79ef8795ac96fcc098500198d5926325
test blob = 65e143ef6de9ee7f9ce5e9a66ff07567d534abb8
documentation anchor = 29928ae4a37c63d4b6feb4569361814ec4676990
```

Corrected commit does not erase those identities. Its owner diff is constrained to source-binding correction constants、
removal of the self-reference、four-anchor readiness、result nested-key removal and external source-label admission。

Protocol correction identities：

```text
correction commit = f0485ed9e3fd13abfe617e123c7d48cdf3522823
correction documentation anchor = d9a6fcf8abec8f43027f3446087cdae06aaf530e
```

## Retained verification

```text
corrected focused = 33 passed
Phase-17A + corrected Phase-17B = 51 passed, 4 deselected
repository-safe = 2322 passed, 8 deselected
documentation consistency = 6 passed
py_compile owner/test = exit 0
Trellis context = valid
git diff --check = no finding
fixed publication paths = all absent
```

Independent payload/receipt oracle remains active, and the added source-label test proves exact lowercase label round-trip
plus uppercase、short、subclass and non-string rejection before output probing。

## Documentation self-identity boundary

一个 documentation commit 不能在自身正文中写入自己的 final hash。包含本文的 documentation-only commit
即 corrected implementation anchor；它的 full commit identity 必须由后续 provenance-freeze record 从 Git
history 读取。

Provenance freeze source change must be exactly：

```text
PHASE17B_OWNER_IMPLEMENTATION_COMMIT
  0*40 -> 5fc4f8b88fba0163c052c67b089b86a9467c8e63
PHASE17B_OWNER_IMPLEMENTATION_GIT_BLOB
  0*40 -> 7a3f590982aeafdfaf34ad53c3068b08358fc8cb
PHASE17B_OWNER_TEST_GIT_BLOB
  0*40 -> e8a59c2843c989ac3869a164bea0c431c2e7d1ad
PHASE17B_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
  0*40 -> <this documentation-only commit>
```

不得增加 source-freeze self commit 常量，不得改变其他 source/test line。

## Authorization after anchor commit

```text
corrected_implementation_frozen = true
corrected_documentation_anchor_complete = true
four_constant_provenance_freeze_authorized = true
fixed_publication_authorized = false
evaluator_authorized = false
selection_authorized = false
final_authorized = false
```

## Claims boundary

该 anchor 证明 corrected owner/test bytes 的 Git provenance。它不证明 actual source-freeze commit、fixed
publication、fixture evidence、evaluator mechanics 或 language effect。

## Rollback

Provenance freeze 前可 revert corrected anchor 和 implementation commit，但不能重新授权 self-referential
source gate。Freeze 后必须整体 revert freeze commit，不能只替换部分 identity constants。

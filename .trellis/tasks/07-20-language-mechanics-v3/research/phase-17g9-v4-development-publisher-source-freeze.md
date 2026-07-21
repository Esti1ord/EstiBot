# Phase-17G9 V4 development publisher source freeze

## Freeze decision, goal, and scope

Phase-17G9 freezes the corrected lifecycle-aware V4 development publisher lineage。The source-only freeze commit is：

```text
publisher source-freeze commit = 328a29ed55ed53d7f61b8234a4c6955b5a1520f7
frozen publisher source Git blob = 99bc5312cfd22708f5ee57fe76eac182ea5114dd
unchanged lifecycle-aware focused-test Git blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
```

The goal is to replace only the four pending publisher implementation identity expressions with already committed,
non-circular lineage values。This phase does not authorize fixed publication, change publisher behavior or alter test、
context、spec、research protocol、evaluator、receipt/failure or future capability。

Exact changed executable scope：

```text
qq_hermes_bridge/language_mechanics_v4_development_publication.py
```

## Frozen baseline and corrected identity tuple

The freeze commit parent is corrected checker-scope evidence commit
`52a0a2613612834e598fd93217450e77648bbdf2`。Its executable tree contains：

```text
publisher source Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
focused-test Git blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
publisher identity state = four exact "0" * 40 expressions
FIXED_DEVELOPMENT_AUTHORIZED = False
```

The final corrected tuple is：

```text
PUBLISHER_IMPLEMENTATION_COMMIT
  = c722786a224f6557f52f015e05fc16d43ec6b5e1
PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB
  = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB
  = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
  = 0bef976eadf0599dd2c99e56a85255fb53f2a479
FIXED_DEVELOPMENT_AUTHORIZED
  = False
```

The implementation commit `c722786...` descends from test-only authorization anchor `258cf279...` and owns the
unchanged publisher source plus lifecycle-aware focused test。The documentation anchor `0bef976...` formed only after
the corrected implementation and independent check, so none of the four values refers to this source-freeze commit or
guesses a future identity。

## Exact source-only diff and reconstruction

Git records exactly one changed path and one four-line replacement block：

```text
changed paths = 1
publisher source insertions/deletions = 4 / 4
test changes = 0
current research/context/spec changes in freeze commit = 0
format/comment/behavior changes outside four values = 0
FIXED_DEVELOPMENT_AUTHORIZED diff = 0
```

Forward reconstruction began with exact accepted source blob `e6e28b...`, replaced only the four zero expressions with
the corrected tuple and compared the resulting bytes with the working/staged source。All identities converged：

```text
reconstructed source Git blob = 99bc5312cfd22708f5ee57fe76eac182ea5114dd
working source Git blob = 99bc5312cfd22708f5ee57fe76eac182ea5114dd
staged source Git blob = 99bc5312cfd22708f5ee57fe76eac182ea5114dd
committed source Git blob = 99bc5312cfd22708f5ee57fe76eac182ea5114dd
byte comparison = exact
```

The staged candidate path set was exactly the publisher source。The user's unrelated tracked modification and untracked
paths remained unstaged and were not included in the freeze commit。No global-clean assumption or `git add -A` was used。

## Pre-commit executable and static evidence

The corrected lifecycle-aware focused suite ran before staging/commit：

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_development_publication.py
34 passed in 0.40s
```

Named results：

```text
publisher source + focused-test py_compile = pass
AST/import/capability scan = pass, 2 / 2 files
lifecycle/private-call ownership and bounded-dataflow scan = pass
private invented publication calls = 14 / 14 bounded
public publisher binding/readiness calls = 2 / 2 guarded
forward four-replacement cmp/blob checks = pass
source tracked whitespace check = pass
scoped test/current-research/context/spec zero-change checks = pass
Trellis implement context validation = 133 / 133
Trellis check context validation = 133 / 133
```

The named `py_compile` command explicitly compiled both
`qq_hermes_bridge/language_mechanics_v4_development_publication.py` and
`tests/test_language_mechanics_v4_development_publication.py`。It was not a source-only compile claim。

The ownership checker discovered all private publication calls before validating all of them。It propagated pytest
`tmp_path` ownership through derived local paths including intended、alternate、link and target, and through the helper
`directory` parameter only after proving every caller supplied owned temporary provenance。It did not use a bare-name
allowlist or hard-code the observed call count。

Lifecycle-aware tests explicitly installed pending/mixed/malformed/frozen identity states。Valid pending CLI made real
`Path` construction and evaluator calls immediate failures；frozen CLI used a monkeypatched public call；all publication
transactions used temporary private seams。The real fixed public publisher was not invoked。

## Retained failed attempts and non-reuse boundary

Three standalone failure records remain part of the audit trail：

### Phase-17G9A lifecycle-coupled focused-test failure

```text
record commit = e2339b9bac689349b042d2d73b48f7812f5d3e4b
record Git blob = f018a0129aa58e7e3a7e3cc2d8e0e0d92a45b26f
failed uncommitted source attempt Git blob = 144a9387ea18c3a2a7be05a4cf9957f114baec1b
```

G9A found that the old focused valid-source CLI case depended on module-base zero placeholders。The attempted old tuple
could have crossed into the real fixed path, so pytest was not run and the source attempt was rolled back。Blob
`144a938...` is absent from committed history and is not a freeze base、owner blob or rollback target。

### Phase-17G9B derived-path checker failure

```text
record commit = f9869fc42ba9101972379972ddcd66b6734ab300
record Git blob = f5bfb00d7d43f3efa786246db380c7506af12e55
```

G9B installed the same corrected four-value source attempt later frozen as blob
`99bc5312cfd22708f5ee57fe76eac182ea5114dd`, but did not create a source-freeze commit。Focused pytest、two-file
`py_compile` and the AST/import/capability scan passed；the private-call checker then stopped at
`unbounded private publication call at line 441` because its bare name allowlist did not track the `tmp_path`-derived
`intended` path。Reconstruction、old-tuple rejection、diff and Trellis gates were not completed in that attempt。The
uncommitted source attempt was rolled back before the G9B documentation commit。G9B required complete ownership/
bounded-dataflow validation in the successful rerun。

### Phase-17G9C expected-blob and scope checker failure

```text
record commit = 52a0a2613612834e598fd93217450e77648bbdf2
record Git blob = c4ce4d19868826521da22d616bffd95406258c4d
```

G9C again installed the corrected uncommitted source attempt with actual blob
`99bc5312cfd22708f5ee57fe76eac182ea5114dd`, but created no source-freeze commit。Focused pytest、two-file
`py_compile`、AST/import/capability and corrected ownership/dataflow checks passed；the forward byte comparison also
passed。The attempt stopped when the checker manually invented an incorrect full expected blob from the known
`99bc531...` prefix。Old-tuple rejection、diff and Trellis gates were not completed。A scoped diagnostic then also found
that the planned global dirty-worktree assertion would include an unrelated user modification。The uncommitted source
attempt was rolled back before the G9C documentation commit。The final successful run instead computed reconstructed and
working blobs from bytes and used path-scoped checks that preserved unrelated user changes。

The superseded old G8 tuple reconstructs exactly to `144a938...` and was explicitly rejected。None of G9A/G9B/G9C is
reused as source lineage；their commits/blobs remain immutable negative evidence only。

## Privacy, safety, observability, and capability boundaries

```text
real fixed publisher calls = 0
fixed Path construction = 0
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
fixture publisher/artifact regression imports or calls = 0 / 0
future partition locator/path/stat/open/read/hash/decode/evaluate/import = 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
```

The freeze stores aggregate Git identities、fixed schemas/status topology and verification counts only。It contains no
chat、private identifier、nickname、prompt、URL、secret、search evidence、fixed artifact content or model output。

## Rollback, limitations, and next gate

The exact rollback point for the source freeze is its parent commit
`52a0a2613612834e598fd93217450e77648bbdf2`, where source/test blobs are `e6e28b... / cae6de...` and the four publisher
identities are pending zeros。Rollback must never restore attempted blob `144a938...` or the superseded old G8 tuple。

This source freeze proves lineage and lifecycle-aware invented coverage only。`FIXED_DEVELOPMENT_AUTHORIZED` remains
exact built-in `False`。No official fixed receipt、result or failure exists, and fixed execution remains unauthorized。

The only next gate is a separate independent Phase-17G9 publisher source-freeze check。That check must bind commit/tree/
blob/ancestry、exact four replacements、unchanged test、retained failures、focused/static evidence and fixed-zero
boundaries before any later preflight or fixed publication phase。

```text
publisher source freeze = committed
publisher source-freeze independent check = pending
fixed development preflight = unauthorized
fixed development execution = unauthorized
future access = unauthorized
```

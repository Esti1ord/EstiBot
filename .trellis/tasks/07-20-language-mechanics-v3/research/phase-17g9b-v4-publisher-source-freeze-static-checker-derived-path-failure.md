# Phase-17G9B V4 publisher source-freeze static-checker derived-path failure

## Event and conclusion

The corrected Phase-17G9 publisher source-freeze attempt installed the exact four values authorized by committed
Phase-17G8E and produced uncommitted source Git blob
`99bc5312cfd22708f5ee57fe76eac182ea5114dd`. The exact focused publisher test passed, named py_compile passed and the
two-file AST/import/capability scan passed. A later lifecycle/private-transaction static checker then rejected focused
test line 441:

```text
publication._publish_in_directory(intended, source_commit="a" * 40)
```

The checker classified bare name `intended` as an unbounded path argument. In the same test function, however, the name
is defined exactly as `intended = tmp_path / "intended"`. Its sibling `alternate` is derived from the same pytest
temporary root. Phase-17G8D already independently verified all 14 private `_publish_in_directory` call sites as
temporary-rooted by ownership and argument origin.

This is a static-checker ownership/dataflow allowlist failure, not a publisher source, focused-test, lifecycle,
filesystem-conservation, API, event, receipt/failure, operation-count, privacy or future-capability finding. The freeze
remained uncommitted and was rolled back exactly. No source/test semantic change is authorized or required.

## Baseline and exact identities

```text
corrected test-only implementation commit = c722786a224f6557f52f015e05fc16d43ec6b5e1
accepted publisher source Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
accepted lifecycle-aware focused-test Git blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
post-commit independent-check commit = c0b5cb4d1c01b216d237d0ff63d04c65994a1fd4

Phase-17G8E corrected implementation anchor commit = 0bef976eadf0599dd2c99e56a85255fb53f2a479
uncommitted attempted corrected frozen source blob = 99bc5312cfd22708f5ee57fe76eac182ea5114dd
worktree test blob during attempt = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
source-freeze commit = absent
FIXED_DEVELOPMENT_AUTHORIZED = false
```

The accepted rollback pair remains `e6e28b... / cae6de...`. The older pre-correction test blob `69bd3e...`, old G8
tuple and first attempted frozen source blob `144a938...` remain historical negative/superseded evidence and are not
valid reconstruction or rollback inputs.

## Exact attempted source diff

The uncommitted publisher source changed one file and exactly four value expressions:

```text
PUBLISHER_IMPLEMENTATION_COMMIT
  "0" * 40 -> "c722786a224f6557f52f015e05fc16d43ec6b5e1"

PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB
  "0" * 40 -> "e6e28b4971611b0e4d131c8423a4ef82fac2d9c6"

PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB
  "0" * 40 -> "cae6de0a9ff6c910e2443cf00f9dc178b53493a8"

PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
  "0" * 40 -> "0bef976eadf0599dd2c99e56a85255fb53f2a479"
```

`FIXED_DEVELOPMENT_AUTHORIZED` remained exact built-in `False`. No API, governance map, evaluator identity, event,
receipt/failure schema, operation counter, filesystem seam, CLI branch, import, comment or formatting changed. The
attempted source blob was not committed.

## Positive checks completed before the checker failure

Exact focused target:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_development_publication.py
34 passed in 0.41s
```

Named positive checks completed before the failing ownership assertion:

```text
named py_compile = pass, publisher source
named AST/import/capability scan = pass, publisher source + focused test, 2 / 2 files
focused lifecycle behavior = pass
FIXED_DEVELOPMENT_AUTHORIZED = exact built-in False
real fixed public publisher calls = 0
fixed Path/manifest/development reads = 0 / 0 / 0
```

The freeze command sequence used `set -e` and stopped at the failing ownership checker. Therefore the remaining
freeze-stage commands did not execute:

```text
corrected-source exact four-replacement reconstruction = not run before checker stop
old G8 tuple and attempted 144a938... rejection assertions = not run before checker stop
source-freeze named diff check = not run before checker stop
Trellis context validation = not run before checker stop
```

No broad/root pytest, real fixed public publisher, fixture publisher, artifact regression, development artifact test or
fixed/future reader ran.

## Failure mechanism

The rejected call belongs to `test_parent_directory_open_is_bound_to_lstat_inode`. Its local path topology is:

```text
tmp_path
  -> intended = tmp_path / "intended"
  -> alternate = tmp_path / "alternate"

_publish_in_directory(intended, ...)
```

Both directories are created beneath the pytest temporary root and populated only with invented inputs. The test then
monkeypatches `os.open` to redirect the first open of `intended` to `alternate` and verifies the publisher rejects the
directory inode mismatch. This is intentional invented filesystem-race coverage, not fixed-path capability.

The failing checker examined the call argument as a bare AST `Name` and compared its identifier against a shallow
allowlist. It did not resolve the same-function assignment that established `intended` as a bounded derivation of
`tmp_path`. Consequently it reported an actual safe call as unbounded.

This repeats the general lesson retained in Phase-17G8D1: a fixed call-count or unproven bare-name allowlist is not the
safety property. The relevant property is complete call ownership plus traceable argument origin.

## Corrected checker contract

The retry checker must validate ownership and bounded dataflow for every private publication call. It must not edit the
focused test or publisher source to satisfy its oracle.

Required local derivation analysis:

1. identify pytest `tmp_path` parameters as temporary-root anchors only within their owning test function;
2. track simple function-local assignments derived from that root, including exact bounded path joins such as
   `intended = tmp_path / "intended"`, `alternate = tmp_path / "alternate"`, `link = tmp_path / "link"` and
   `target = tmp_path / "target"`;
3. allow only exact-string, relative, non-empty path components and a bounded derivation depth needed by the committed
   focused test;
4. retain provenance when an allowed derived name is passed to a narrowly owned helper whose directory parameter is
   used by `_publish_in_directory`;
5. invalidate provenance on reassignment, unknown calls, absolute components, parent traversal, module/global aliases,
   `Path(__file__)`, environment/repository roots or any unresolved expression;
6. require each `_publish_in_directory` call site to have an allowed owner and a proven temporary-root argument origin;
7. enumerate every discovered call and fail if any call is unclassified; report `14 / 14` only as observed coverage,
   not as a hard-coded expected count.

The corrected checker may use a small intra-function assignment graph plus a bounded helper-call ownership map. A name
such as `intended` is accepted because its defining expression is proven temporary-rooted in the same function, not
because the spelling appears in a bare-name allowlist. New names receive no implicit trust.

Required complete assertion:

```text
private _publish_in_directory calls discovered = all
calls with allowed test/helper ownership = all
calls with tmp_path-rooted argument provenance = all
unresolved/fixed/repository-derived calls = 0
observed accepted calls in current focused test = 14 / 14
hard-coded call-count equality = forbidden
```

The existing separate checks for real public `publish_fixed_development` calls, pending Path/evaluator guards, frozen
CLI fake-public-call ordering, forbidden fixed fixture tokens and capability imports remain unchanged.

## Privacy, capability and zero-operation evidence

```text
real fixed public publisher calls = 0
fixed Path construction = 0
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition locator/path/stat/open/read/hash/decode/evaluate/import = 0
fixture publisher/artifact regression imports or calls = 0 / 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
source/test changes caused by checker failure = 0 / 0
source-freeze commit created = false
```

The focused run used invented aggregate bytes and pytest temporary directories only. Output and this record contain no
fixture leaves, chat, QQ identifiers, nicknames, prompts, URLs, secrets, private paths, search evidence or model output.

## Rollback and no-source/test-correction boundary

The exact four uncommitted values were reversed without a commit. Required and observed rollback state:

```text
publisher source Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
focused-test Git blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
publisher four implementation identities = four exact zero expressions
FIXED_DEVELOPMENT_AUTHORIZED = False
publisher source/test worktree diff from HEAD = empty
```

Do not change test semantics, add a checker-specific production seam, rename temporary variables to satisfy a shallow
allowlist or weaken the complete-call assertion. The failure requires only a corrected external checker.

## Retry authorization and next gate

After this standalone failure record is committed, the same exact four-value corrected source freeze may be retried:

```text
PUBLISHER_IMPLEMENTATION_COMMIT
  -> c722786a224f6557f52f015e05fc16d43ec6b5e1

PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB
  -> e6e28b4971611b0e4d131c8423a4ef82fac2d9c6

PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB
  -> cae6de0a9ff6c910e2443cf00f9dc178b53493a8

PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
  -> 0bef976eadf0599dd2c99e56a85255fb53f2a479
```

The retry must reconstruct the same attempted corrected frozen source blob
`99bc5312cfd22708f5ee57fe76eac182ea5114dd`. It may rerun the exact G8E freeze allowlist with the corrected checker.
Source/test semantics, test blob, anchor values and false authorization must remain unchanged.

At minimum, the retry must execute and retain results for every step skipped by the prior `set -e` stop:

```text
corrected ownership/dataflow checker over all private publication calls
exact four-replacement reconstruction from e6e28b... to 99bc531...
explicit rejection of the old G8 tuple and attempted 144a938... blob
named source-only diff/whitespace boundary check
Trellis implement/check context validation
```

If the corrected ownership/dataflow checker finds a real unbounded call, that is a new material finding and requires a
new standalone record before any implementation decision. If all named checks pass, create the source-only freeze commit
and later separate freeze record/check exactly as authorized by G8E.

```text
corrected freeze implementation finding = false
checker ownership/dataflow correction required = true
same exact four-value freeze retry after this record commit = authorized
publisher source/test semantic changes = unauthorized
fixed development execution = unauthorized
```

## Named documentation and rollback checks

This failure-record phase permits only:

```text
git diff --no-index --check /dev/null \
  .trellis/tasks/07-20-language-mechanics-v3/research/phase-17g9b-v4-publisher-source-freeze-static-checker-derived-path-failure.md
git diff --check -- exact G9B document and rollback source
named rollback source/test blob assertions
named four-placeholder + exact-False assertions
named Markdown fence-parity check
```

No pytest, pycompile, import, source/test/context/spec edit, publisher, artifact regression or fixed artifact command
runs in this record phase.

Named results:

```text
G9B untracked whitespace diagnostics = empty, pass
G9B Markdown fence parity = 30 fences, even, pass
named document/rollback diff whitespace check = pass
publisher source/test rollback blobs = e6e28b... / cae6de..., pass
publisher source/test worktree modifications = 0 / 0
publisher placeholder/authorization state = four zeros + exact false, pass
test/context/spec changes in this record phase = 0 / 0 / 0
pytest/pycompile/import/publisher/fixed artifact access in this record phase = not run, as required
```

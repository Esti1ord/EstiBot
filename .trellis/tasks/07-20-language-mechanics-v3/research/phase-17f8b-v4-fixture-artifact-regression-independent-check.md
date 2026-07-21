# Phase-17F8B V4 fixture artifact-regression independent check

## Check decision

The V4 historical artifact reader passes its corrected exact positive allowlist and independently binds the current
checkout to the committed Phase-17F8 evidence:

```text
evidence commit = adbd614a90b278ce9d964eb5c8a675dd72da953f
focused tests = 9 passed in 5.95s
publisher source-path reads = 0
publisher imports/calls = 0/0
fixed artifact writes/changes = 0/0
```

Independent review found two checker-only defects: relative-import normalization and an over-strict local source-mode
expectation. They are retained separately in Phase-17F8B1 and Phase-17F8B2. Corrected runs changed no fixed evidence or
production source.

## Goal, hypothesis and scope

### Goal

Independently verify that `tests/test_language_mechanics_v4_fixture_artifacts.py` is a permanent, read-only and
content-safe historical reader for the exact committed fixture transaction, while being unreachable from ordinary,
development, selection and final positive allowlists.

### Hypothesis

If committed tree identities, literal current-file identities, canonical receipt/result binding, deep authored topology,
byte-identical pure-owner replay and exact capability boundaries agree, then later drift can be detected without
rerunning or even opening the spent publisher.

### Scope

Reviewed and corrected only:

```text
tests/test_language_mechanics_v4_fixture_artifacts.py
phase-17f8a-v4-fixture-artifact-regression-implementation.md
phase-17f8b1-v4-artifact-regression-relative-import-check-failure.md
phase-17f8b2-v4-artifact-regression-source-mode-check-failure.md
this independent-check record
```

No owner, publisher, fixed artifact, runtime, model, search, OneBot/QQ, network, process or production source changed.
This phase introduces no language-mechanics treatment, score, contrast, gate or future-data authorization.

## Baseline, variables and verification conditions

The immutable baseline is the committed evidence tree at `adbd614a90b278ce9d964eb5c8a675dd72da953f`. Independent
Git inspection confirmed that its manifest, development, selection, final, receipt and result tree entries have the six
literal Git blob identities pinned by the regression. Current files have the corresponding literal mode, link count,
byte length, SHA-256 and Git blob identities.

The authorized publication source, frozen fixture owner and frozen publisher implementation/anchor identities in the
receipt and result match their literal expectations. These values are not imported from mutable owner or publisher
constants.

Verification conditions were:

1. sole exact pytest target before historical owner import;
2. six fixed regular single-link mode-0644 identities and failure absence;
3. eleven literal line digests, signatures, roles, sequences, sources and previous-line links;
4. intent/published identity pairing and terminal result-committed identity;
5. result signature, exact receipt prefix and actual four-artifact binding;
6. literal manifest/partition schemas, signatures, partition/family/condition orders, topology and schedules;
7. exact owner/publication zero-count and false-claim maps;
8. source-bank and reconstructed inventory isolation across all three partitions;
9. byte-identical pure-owner historical replay;
10. exact static import and forbidden-call contracts plus dynamic external-capability import denial;
11. aggregate structural privacy and absence of every collected sensitive partition leaf;
12. content-free failure behavior for raw replay and privacy disagreement.

The check also binds the actual loaded canonical decoder and pure owner to their literal committed Git blobs, so mutable
current code cannot silently become the oracle for fixed evidence.

## Independent findings and corrections

### Publisher path removal

The implementation originally opened the spent publisher source solely to rediscover four function names. That still
created a publisher filesystem path edge and was unnecessary. The check removed the read entirely. Those names are now
a literal forbidden-call set checked only against the pure owner and historical test ASTs.

### Ordinary-suite exclusion

The implementation record stated that the historical reader must stay outside ordinary allowlists, but pytest broad-root
collection could still import the owner. A fail-closed gate now evaluates before both research imports. Only this exact
test file as the sole positional target unlocks the reader; broad roots, repository roots and mixed test lists skip with
a fixed code. Positive relative/absolute and negative broad/mixed predicate cases pass inside the exact target.

This guard is defense in depth. It does not make broad roots an authorized research command; future phases must still
publish and review their own exact positive allowlists.

### Literal expectations and aggregate coverage

Partition order, twelve-family order, six conditions, per-partition topology, total `360/30/120/2160` topology and all
schedule summaries are literal expectations. Expected artifact, receipt, result and source identities do not depend on
mutable owner constants. The pure owner is used only by this historical reader for deep validation, inventory
reconstruction and deterministic replay.

### Content-safe failures

Direct raw-byte equality and sensitive-leaf absence assertions could have allowed pytest assertion rewriting to display
invented fixture content on a future mismatch. They now use explicit helpers that raise fixed codes without including
bytes, leaves, paths or payload fragments.

### Documentation identity correction

The implementation record expanded the evidence prefix to an incorrect full hash. Git independently resolved `adbd614`
to `adbd614a90b278ce9d964eb5c8a675dd72da953f`; the record now carries that exact identity.

### Historical dependency source binding

The regression now checks that the actual canonical decoder and pure owner are regular, non-symlink, single-link,
non-executable files with their exact committed Git blobs. The first source-binding run incorrectly required local mode
`0644`; this checkout legitimately uses non-executable `0664`, while Git records the same source as `100644`. Phase-17F8B2
retains that negative run. The corrected source rule preserves exact blob identity while leaving the six published files'
strict local `0644` contract unchanged.

## Capability, privacy, observability and rollback

The historical reader has no publisher path, publisher import, publisher call, runtime, model, search, OCR, OneBot/QQ,
network, subprocess or private-input capability. The pure owner import contract is exactly future annotations,
dataclasses, hashing, regex and the package-relative canonical owner. Dynamic replay saw no attempted forbidden import
and left the publisher absent from `sys.modules`.

Manifest, receipt and result remain aggregate-only. The check records only counts, hashes, identities, event labels and
fixed error codes. It includes no case, candidate, context, style, speaker, prompt, URL, search evidence, secret, private
path, real chat or QQ identifier.

The publisher is permanently spent. Any future artifact mismatch must be retained and cannot authorize overwrite,
deletion, regeneration or republication. Rollback removes only the uncommitted historical reader and records; it does
not touch fixed evidence.

## Commands and results

Independent committed-evidence inspection:

```text
git rev-parse adbd614 and pinned provenance commits = passed
git ls-tree -r adbd614 -- six fixed evidence paths = exact six literal blobs
canonical result/receipt aggregate projection = matched literal source, chain, roles and identities
```

Named compile before the first run:

```text
./venv/bin/python -m py_compile tests/test_language_mechanics_v4_fixture_artifacts.py
passed
```

First independent exact run:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_fixture_artifacts.py
8 passed / 1 failed
```

Corrected exact run:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_fixture_artifacts.py
9 passed in 5.68s
```

Final exact run after rejecting node-selector targets:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_fixture_artifacts.py
9 passed in 6.03s
fixed evidence diff against adbd614 = empty
```

First direct source-binding run:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_fixture_artifacts.py
8 passed / 1 failed
```

Corrected direct source-binding run:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_fixture_artifacts.py
9 passed in 5.66s
```

Final combined validation run:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_fixture_artifacts.py
9 passed in 5.95s
```

No broad pytest root, publisher test, publisher command, old sealed reader or predecessor future reader was run.

Final static and task validation:

```text
named py_compile = passed
git diff against adbd614 for all six fixed files = empty
git diff --check plus untracked-file whitespace checks = passed
Trellis implement/check context validation = 86 / 86
publisher filesystem-path scan = 0
fixture-content token-prefix scan across Phase-17F8A/F8B records = 0
```

## Known limitations and claim boundary

- This phase proves fixed artifact and publication-lifecycle integrity, not concise/style/typed-context effects.
- Pure-owner replay proves deterministic authored construction, not semantic independence from every possible text.
- Selection and final are read only by this permanently isolated historical reader.
- Collection defense does not authorize broad-root testing during sealed phases.
- No model generation, human preference, real-group behavior, runtime effect or production improvement is established.
- The implementation is committed; this independent-check record remains pending its own documentation commit.

## Exact committed implementation identities

```text
artifact regression implementation commit = 7870c55e61a19807dee89c6058cb65fb71bb0a62
artifact regression test blob = ffcc25085b1ff76cc06899d2437e36301a02b0ef
Phase-17F8A implementation record blob = 78ade620a9ed1b2bdb2d98d000ea470656ce699b
Phase-17F8A1 failure record blob = 656ae391b9633356a7acd528e9bc975d29e7885a
Phase-17F8A2 failure record blob = e209d1537ff3631ef5af1fb8fc58132e45a00482
Phase-17F8B1 failure record blob = be26d420c782aadd0736b141ddbac6031d678c6c
Phase-17F8B2 failure record blob = 3257b1400ffd4c969aef0e72545dce1ea2e7e6ef
post-commit focused result = 9 passed in 5.70s
```

## Next gate

Named compile, diff and Trellis validation are complete. The parent may commit this coherent regression/check unit. The
next authorized material phase is a standalone Phase-17F9 fixture backend-spec update and lifecycle completion audit.
V4 development evaluator work remains unauthorized until that audit is independently committed.

```text
artifact regression = committed and independently passed
fixture lifecycle completion audit = pending
development evaluator = unauthorized
selection/final evaluator access = unauthorized
```

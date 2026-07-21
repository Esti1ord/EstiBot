# Phase-17G8E V4 publisher corrected implementation anchor

## Anchor decision

Phase-17G8C lifecycle-aware focused-test implementation and Phase-17G8D post-commit independent check are committed.
The implementation changed only the focused test and its standalone research record; publisher source remained
byte-identical. The corrected suite explicitly controls pending/mixed/malformed/frozen five-field lifecycle states,
keeps authorization exact false, prevents valid-source pending CLI from reaching Path/evaluator, routes frozen CLI
through a fake public call, and keeps transactions on invented temporary/private seams.

The focused pytest, named compile, capability scan, lifecycle hostile check and corrected private-call ownership checker
passed. Phase-17G8D1 separately retains the first static-checker call-count failure and proves it was a checker oracle
defect rather than an implementation/test or publisher-source defect.

This anchor accepts the test-only implementation commit and only authorizes the next exact source-only four-value
publisher freeze. It does not authorize the real fixed publisher, fixed manifest/development reads,
receipt/result/failure creation, fixture publisher, artifact regression, dual-source preflight or future access.

This document does not prewrite or guess its own commit/blob. The actual G8E commit exists only after this anchor is
committed. That exact full future commit becomes the fourth source-freeze value. G8E's own Git blob is not a freeze
constant and must not be written back into this file.

## Exact corrected implementation identities

```text
test-only implementation commit = c722786a224f6557f52f015e05fc16d43ec6b5e1
unchanged publisher source Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6
new lifecycle-aware focused-test Git blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
Phase-17G8C implementation-record Git blob = 9688ef185a6a64a7c10153c54f82b4bafac3062a

post-commit independent-check commit = c0b5cb4d1c01b216d237d0ff63d04c65994a1fd4
Phase-17G8D independent-check Git blob = 4dfef2a3b19d02abd67f4bcd841e2ab0ce20a1d1
Phase-17G8D1 checker-failure Git blob = 8e28dfd4285a7e9c20a101b5aade87839f494c58
```

Correction authorization ancestry:

```text
Phase-17G8B correction anchor commit = 258cf2798a994a635c96466a955c6130803309e1
Phase-17G8B correction anchor Git blob = 151be0280c0f95bf9a20dc6e3e396485cad77c0a
```

Named Git projections confirm source/test blobs are identical at the implementation and independent-check commits.
The G8B anchor is an ancestor of the implementation commit; the implementation commit is an ancestor of the
independent-check commit. G8D/G8D1 changed only their two standalone documents and did not change source or test.

## Accepted test-only diff and lifecycle evidence

The implementation commit changed exactly:

```text
tests/test_language_mechanics_v4_development_publication.py
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g8c-v4-publisher-lifecycle-aware-focused-test-implementation.md
```

Publisher source content changes were zero. The focused test now uses a narrow lifecycle helper that explicitly installs
all five state values for every lifecycle-dependent case:

```text
PUBLISHER_IMPLEMENTATION_COMMIT
PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB
PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB
PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
FIXED_DEVELOPMENT_AUTHORIZED = False
```

Accepted exact lifecycle evidence:

```text
pending / mixed / malformed / frozen states = 4
explicit setup fields per lifecycle state = 5
authorization true mutations retained = 0

valid-source pending CLI = four zeros + False before Path/evaluator
pending/mixed/malformed direct public source gate = before Path/evaluator
frozen readiness = true with four invented nonzero identities + False
frozen CLI = monkeypatched publish_fixed_development before main
private transactions = tmp/private seam only
real fixed public publisher calls = 0
```

CLI shape/help/source precedence, status-only output, invented transaction topology, receipt/failure assertions,
operation counts, filesystem/inode conservation, evaluator replay and governance maps remain unchanged. No publisher
production behavior changed.

## Focused and independent-check results

```text
implementation focused pytest = 34 passed in 0.42s
independent-check focused pytest = 34 passed in 0.36s
named py_compile = pass, publisher source + focused test
named AST/import/capability scan = pass, 2 / 2 files
explicit lifecycle-state/static assertions = pass
imported-module hostile lifecycle validation = pass
private transaction call ownership = pass, 14 / 14 tmp-rooted
real fixed Path/publisher/private transaction calls in hostile validation = 0 / 0 / 0
named commit/diff/source-state assertions = pass
fixed readers/real publisher = not run
```

Phase-17G8D1 retains the first independent static-check failure. The checker hard-coded 12 private transaction calls
while the committed focused test has 14 legitimate calls. The corrected checker verifies ownership and argument origin
instead of a brittle count constant; all 14 calls are temporary-rooted. `implementation finding = false`. The negative
record remains required history and must not be deleted or normalized away.

## Current source state before corrected freeze

The accepted/current publisher source remains:

```text
source Git blob = e6e28b4971611b0e4d131c8423a4ef82fac2d9c6

PUBLISHER_IMPLEMENTATION_COMMIT = "0" * 40
PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB = "0" * 40
PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB = "0" * 40
PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT = "0" * 40
FIXED_DEVELOPMENT_AUTHORIZED = False
```

The focused-test blob is exact `cae6de0a9ff6c910e2443cf00f9dc178b53493a8` and must not change in the source-freeze
commit.

The old focused-test blob `69bd3ed489862751685523592eaeffcfb5c9aa42` remains historical pre-correction evidence
only. It cannot be substituted into the corrected freeze.

## Exact next publisher source-freeze authorization

After this anchor commits, one source-only constants freeze may replace exactly:

```text
PUBLISHER_IMPLEMENTATION_COMMIT
  zero placeholder -> c722786a224f6557f52f015e05fc16d43ec6b5e1

PUBLISHER_IMPLEMENTATION_OWNER_GIT_BLOB
  zero placeholder -> e6e28b4971611b0e4d131c8423a4ef82fac2d9c6

PUBLISHER_IMPLEMENTATION_TEST_GIT_BLOB
  zero placeholder -> cae6de0a9ff6c910e2443cf00f9dc178b53493a8

PUBLISHER_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
  zero placeholder -> actual committed Phase-17G8E anchor commit
```

The fourth value must be the exact lowercase full commit containing this reviewed anchor. It is obtained only after the
G8E commit exists; it is not a branch, abbreviation, environment value, mutable runtime HEAD, guessed identity or self
constant inside this document.

`FIXED_DEVELOPMENT_AUTHORIZED` remains exact built-in `False`. No other source assignment, governance map, evaluator
identity, API, event, receipt/failure schema, operation count, filesystem seam, CLI branch, import, comment or formatting
may change.

## Exact source-only commit boundary

The corrected source-freeze commit must contain:

```text
changed tracked file count = 1
changed file = qq_hermes_bridge/language_mechanics_v4_development_publication.py
changed source values = exact four replacements
test changes = 0
test blob = cae6de0a9ff6c910e2443cf00f9dc178b53493a8
documentation changes = 0
context changes = 0
spec changes = 0
FIXED_DEVELOPMENT_AUTHORIZED before/after = False / False
fixed artifact operations = 0
```

The freeze verifier reconstructs the new source from blob `e6e28b4971611b0e4d131c8423a4ef82fac2d9c6` by four
unambiguous replacements and binds implementation commit `c722786...`, the same source-owner blob, new test blob and
actual G8E commit. It must reject partial, mixed, extra, duplicate, wrong, uppercase or malformed replacements.

The old Phase-17G8 tuple is forbidden:

```text
old implementation commit = fea0535c9a4c0e54cc9c1586ff449df4e5f3831b
old test blob = 69bd3ed489862751685523592eaeffcfb5c9aa42
old documentation anchor commit = e7413244627bbf95660d136d27917f0817570cf6
old tuple freeze authorization = superseded
```

The first uncommitted attempted frozen source blob `144a9387ea18c3a2a7be05a4cf9957f114baec1b` remains G9A
negative evidence. It was never committed and must not be used as a reconstruction base, expected final blob, owner
identity or rollback target.

## Required final source-freeze records and checks

The corrected source-freeze commit contains only publisher source. After it commits, create:

1. a separate final publisher source-freeze record binding the actual freeze commit/blob, exact four replacements,
   unchanged test blob and named focused/static results;
2. a separate independent final source-freeze check binding historical reconstruction, one-file diff, ancestry, test
   identity, false authorization, forbidden old tuple/attempted blob and zero fixed operations.

These later documentation commits must not be folded into, amend or share the source-only freeze commit. Any focused,
static, reconstruction or identity failure requires its own standalone failure record and immediate stop.

## Permitted freeze checks

Only the exact positive allowlist may run during the later source-freeze phase:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_development_publication.py
./venv/bin/python -m py_compile qq_hermes_bridge/language_mechanics_v4_development_publication.py
named AST/import/capability scan over exact publisher source + focused test
named lifecycle-state/static and private-call ownership assertions
named four-replacement historical reconstruction from e6e28b...
git diff --check -- exact source and current standalone source-freeze records
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
```

Do not run broad/root pytest, real fixed public publisher, fixture publisher, artifact regression, development artifact
test or any fixed/future input command.

## Privacy, safety, observability and rollback

```text
fixed Path construction = 0
fixed manifest/development reads = 0 / 0
fixed receipt/result/failure creations = 0 / 0 / 0
future partition operations = 0
fixture publisher/artifact regression imports or calls = 0 / 0
model/runtime/search/OCR/OneBot/QQ/network/thread/process/subprocess calls = 0
```

This anchor records aggregate identities, focused lifecycle state and authorization topology only. It contains no
fixture leaves, chat, QQ identifiers, nicknames, prompts, URLs, secrets, private paths, search evidence or model output.

Rollback before the source-freeze commit reverses only the four uncommitted replacements and returns source to
`e6e28b...`. Test remains `cae6de0...`. After the freeze commit, retain the exact corrected frozen identity. A failed
focused/static/reconstruction check requires a standalone failure record and stop; do not edit the test, add a fifth
source change, set authorization true, use the old G8 tuple or restore attempted blob `144a938...`.

## Still unauthorized

This anchor does not authorize:

- any publisher source edit except the exact four-value freeze;
- a source-freeze commit containing test, docs, context or spec;
- changing focused-test blob `cae6de0...`;
- changing `FIXED_DEVELOPMENT_AUTHORIZED`;
- invoking the real fixed publisher;
- fixed manifest/development reads;
- fixed receipt/result/failure creation;
- fixture publisher or artifact regression;
- dual-source preflight, selection/final or future access;
- evaluator modification;
- API, governance, event, receipt/failure, count, filesystem, privacy or production CLI changes.

Publisher fixed execution remains blocked until the source-only freeze, separate final source-freeze record, independent
source-freeze check and a later committed dual-source preflight are all completed and audited.

## Trellis context routing

Each document must occur exactly once in `implement.jsonl` and exactly once in `check.jsonl`, with distinct accurate
reasons:

```text
Phase-17G8C = accepted lifecycle-aware publisher test-only implementation
Phase-17G8D = post-commit independent implementation acceptance
Phase-17G8D1 = retained private-call-count checker oracle failure
Phase-17G8E = exact corrected-lineage publisher source-freeze authorization
```

Do not duplicate or replace any existing context row.

## Named checks and next gate

This anchor phase permits only:

```text
git diff --no-index --check /dev/null \
  .trellis/tasks/07-20-language-mechanics-v3/research/phase-17g8e-v4-publisher-corrected-implementation-anchor.md
git diff --check -- exact G8E + implement/check context files
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3
named Git identity, ancestry, context uniqueness and source/test placeholder-state assertions
```

No pytest, py_compile, import, source/test/spec edit, publisher, artifact regression or fixed artifact command runs in
this anchor phase.

Named check results:

```text
anchor untracked whitespace diagnostics = empty, pass
anchor Markdown fence parity = 32 fences, even, pass
named anchor/implement/check diff check = pass
G8B/G8C/G8D/G8D1 Git blobs = 151be0... / 9688ef... / 4dfef2... / 8e28df..., pass
G8B -> implementation -> independent-check ancestry = pass
publisher source/test worktree modifications = 0 / 0
publisher source/test blobs = e6e28b... / cae6de..., pass
publisher placeholder/authorization state = four zeros + exact false, pass
attempted blob 144a938... present in commit history = false, pass
G8C/G8D/G8D1/G8E implement-context uniqueness = 4 / 4
G8C/G8D/G8D1/G8E check-context uniqueness = 4 / 4
Trellis implement context validation = 133 / 133
Trellis check context validation = 133 / 133
pytest/py_compile/import/publisher/artifact regression/fixed artifact access = not run, as required
```

After this anchor commits, the only next implementation is the exact source-only four-value publisher freeze.

```text
corrected test-only implementation accepted = true
post-commit independent check passed = true
source-only four-value freeze = authorized only after this anchor commit
fixed development execution = unauthorized
future access = unauthorized
```

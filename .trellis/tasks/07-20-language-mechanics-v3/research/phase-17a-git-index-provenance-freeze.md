# Phase-17A Git-index provenance freeze

## Phase decision

This constants-only phase freezes the already committed Phase-17A Git-index
owner, focused test, and implementation documentation identities into the owner.
It changes no parser, vector, aggregate, privacy, CLI, API, test, fixture, or
runtime semantics.

The phase does not create a conformance artifact, execute the evidence CLI, read
a real Git index, inspect a future fixture, or authorize tracked selection/final
access. The fixed artifact remains absent at
`tests/fixtures/language_mechanics_v3_git_index_conformance.json`.

## Goal, hypothesis, and scope

The goal is to replace exactly four pending zero anchors with identities already
present in Git history, making the frozen owner provenance-aware without changing
its binary-format behavior.

The falsifiable hypothesis is that the four replacements alone make the anchor
gate complete while every invented parser/conformance test continues to pass
apart from assertions whose sole purpose was to require those anchors to be
zero.

In scope:

- four constant-value replacements in
  `qq_hermes_bridge/language_mechanics_v3_git_index.py`;
- this standalone provenance-freeze record;
- provenance-aware focused/canonical, compile, documentation, Trellis, exact
  diff, static ownership, and artifact-absence checks.

Out of scope:

- any source or test semantic change;
- conformance artifact generation or publication;
- evidence CLI execution;
- repository HEAD or real `.git/index` inspection;
- development, selection, or final fixture access;
- tracked owner, receipt, attempt, result, failure, selection, or final work;
- paper dossier or unrelated task changes.

## Authoritative identities

| Identity | Exact value | Verification source |
|---|---|---|
| protocol commit | `6f8e873f6a7610cffbdf7463b304413618649997` | previously frozen protocol |
| protocol pre-anchor Git blob | `6a5f4fbd5337e908f9e99f5798e18d9f42c93041` | previously frozen protocol |
| protocol documentation anchor | `850fa25aef49f08b2221e0ec56b92666578933e4` | previously frozen protocol |
| owner implementation commit | `f18fbec622881a7102f9bf962bbd3f911d5e4b9a` | `git cat-file` / `git show` |
| owner implementation Git blob | `9b93c702a7dfbb797b0e9c18a280f9d528eb0a6f` | `git ls-tree` at implementation commit |
| owner focused-test Git blob | `2e4e1e785a460bde97ac5407cdacf22d8ac8172c` | `git ls-tree` at implementation commit |
| implementation documentation anchor | `c583b217ff1f4c46c3f1cfad3326fdecb437f9ed` | resolved from abbreviated `c583b21` with `git rev-parse` |

The implementation commit subject is
`research: add language mechanics v3 git index owner`. The documentation anchor
subject is `docs: anchor language mechanics v3 git index owner`.

## Exact semantic diff

The source change is exactly:

```text
PHASE17A_OWNER_IMPLEMENTATION_COMMIT
  "0" * 40
  -> "f18fbec622881a7102f9bf962bbd3f911d5e4b9a"

PHASE17A_OWNER_IMPLEMENTATION_GIT_BLOB
  "0" * 40
  -> "9b93c702a7dfbb797b0e9c18a280f9d528eb0a6f"

PHASE17A_OWNER_TEST_GIT_BLOB
  "0" * 40
  -> "2e4e1e785a460bde97ac5407cdacf22d8ac8172c"

PHASE17A_IMPLEMENTATION_DOCUMENTATION_ANCHOR_COMMIT
  "0" * 40
  -> "c583b217ff1f4c46c3f1cfad3326fdecb437f9ed"
```

No other source line and no test line changes in this phase. Parser admissions,
error taxonomy, 11 positive and 65 hostile vectors, aggregate privacy, canonical
replay, CLI shape, and public API order remain byte-for-byte unchanged from the
implementation/documentation anchor.

## Privacy, safety, observability, and artifact boundary

This phase performs only Git object-identity lookups against named historical
commits and invented-only test execution. It does not read the working Git index,
repository runtime state, chat content, prompts, URLs, identifiers, credentials,
or private fixtures.

All owner aggregate counters for model, runtime, search, OCR, OneBot/QQ,
network, thread, process, subprocess, selection, final, and private-input
operations remain zero. Historical Git object-identity verification commands
belong to the checker environment and are not owner/evidence operations. No
human-preference, model-generated, language-mechanics, runtime, or
production-improvement evidence is claimed.

The conformance artifact is intentionally absent. Artifact absence is a required
success condition for this constants-only freeze, not a missing deliverable.

## Tests and commands

The required checks are:

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v2_canonical.py \
  tests/test_language_mechanics_v3_git_index.py \
  --deselect=tests/test_language_mechanics_v3_git_index.py::test_protocol_constants_locked_identity_and_exact_orders \
  --deselect=tests/test_language_mechanics_v3_git_index.py::test_locked_conformance_checks_source_then_anchor \
  --deselect=tests/test_language_mechanics_v3_git_index.py::test_cli_import_default_help_invalid_and_locked_are_inert \
  --deselect=tests/test_language_mechanics_v3_git_index.py::test_independent_contract_branch_evidence_is_complete

./venv/bin/python -m py_compile \
  qq_hermes_bridge/language_mechanics_v3_git_index.py \
  tests/test_language_mechanics_v3_git_index.py

./venv/bin/python -m pytest -q tests/test_documentation_consistency.py
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v3

diff -u \
  <(git show f18fbec622881a7102f9bf962bbd3f911d5e4b9a:qq_hermes_bridge/language_mechanics_v3_git_index.py) \
  qq_hermes_bridge/language_mechanics_v3_git_index.py

cmp \
  <(git show f18fbec622881a7102f9bf962bbd3f911d5e4b9a:tests/test_language_mechanics_v3_git_index.py) \
  tests/test_language_mechanics_v3_git_index.py
```

The four deselections contain obsolete zero-anchor assertions: exact-zero
constant identity, anchor-blocked `run_conformance`, anchor-blocked exact CLI,
and anchor-error branch evidence. All parser, 76-vector, projection, aggregate,
privacy, signature, replay, valid CLI-shape, and static ownership behavior remains
covered by the selected suite.

Results:

```text
24 passed, 4 deselected in 1.58s
6 documentation-consistency tests passed in 0.04s
implement.jsonl: 11 entries, valid
check.jsonl: 11 entries, valid
py_compile: exit 0
owner historical diff: exactly four additions and four deletions
focused test historical compare: byte-identical
no-index whitespace checks: no findings
```

Static verification also requires:

- the source diff contains only the four constant replacements;
- the test file is unchanged from blob
  `2e4e1e785a460bde97ac5407cdacf22d8ac8172c`;
- imports remain standard-library-only plus the canonical owner;
- no filesystem, subprocess, spent owner, or future fixture owner appears;
- `tests/fixtures/language_mechanics_v3_git_index_conformance.json` remains
  absent.

Exact content comparison against both implementation commit
`f18fbec622881a7102f9bf962bbd3f911d5e4b9a` and documentation anchor
`c583b217ff1f4c46c3f1cfad3326fdecb437f9ed` reported exactly four additions and
four deletions in the owner, all at the four frozen constants. Within the
authorized Phase-17A freeze path set, the only current changes are that owner and
this new standalone record; the focused test and owner implementation record are
byte-identical to the documentation anchor. This scoped statement does not make
a repo-wide cleanliness claim or inspect unrelated paths. The current test file
hashes to the exact frozen Git blob
`2e4e1e785a460bde97ac5407cdacf22d8ac8172c`. Static ownership passed through the
selected focused test, repository-index-independent whitespace checks reported
no finding, and the fixed artifact-absence check succeeded.

## Rollback

Before this freeze is committed, rollback is deletion of this record and
restoration of the four constants to their exact zero expressions. No other file
needs rollback. After a distinct constants-only commit, rollback must revert that
commit as a unit and must not rewrite the historical implementation or
documentation anchor commits.

Rollback never authorizes an evidence CLI run, artifact creation, or tracked
attempt.

## Future deterministic command placeholder

Only a later separately authorized evidence-publication phase may bind a clean
source commit and run the deterministic command twice:

```bash
./venv/bin/python -m qq_hermes_bridge.language_mechanics_v3_git_index \
  --conformance --source-commit <future-clean-source-commit>
```

This placeholder is documentation only. It was not executed in this phase and
does not name or infer the future clean source identity.

## Commit anchors

Constants-only provenance-freeze commit: pending main-agent commit.

Provenance-freeze record pre-anchor Git blob: pending constants-only commit.

Future conformance artifact commit/blob/hash/signature: absent and unauthorized.

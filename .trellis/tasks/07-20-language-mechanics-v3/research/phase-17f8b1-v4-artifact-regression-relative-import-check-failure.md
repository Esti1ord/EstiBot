# Phase-17F8B1 V4 artifact-regression relative-import check failure

## Failure decision

The first independent Phase-17F8B exact-target run produced a checker-definition failure:

```text
target = tests/test_language_mechanics_v4_fixture_artifacts.py
passed = 8
failed = 1
fixed evidence disagreement = false
publisher source path opened = false
publisher imported or called = false
```

The fixed identities, receipt chain, result binding, topology, schedules, construction isolation, pure-owner replay and
aggregate privacy checks all passed. The only failure occurred in the new static import-contract assertion.

## Goal, hypothesis and scope

The independent check must prove that the historical artifact reader and pure owner have exact capability-bounded
imports. The initial checker normalized `Import` and `ImportFrom` nodes to module names, but incorrectly required every
`ImportFrom` node to have a non-null `module` field.

Python represents the owner's legitimate package-relative form as an `ImportFrom` node with `level = 1`, `module =
None`, and an explicit imported canonical-owner symbol. Rejecting that AST shape did not identify an external
capability; it identified an incomplete checker.

Only the uncommitted artifact regression and this standalone failure record are in scope. No owner, publisher, fixed
artifact, runtime, model, search, OneBot/QQ, network or production source changed.

## Correction rule

Normalize every import to an exact tuple containing:

```text
import kind
relative level plus module
explicit imported names
```

The pure owner must then match one literal allowlist containing only future annotations, dataclasses, hashing, regex and
the single package-relative canonical owner. The historical test must match its own exact standard-library, pytest,
canonical-owner and pure-owner imports. Any additional package-relative or external symbol remains a failure.

## Privacy, safety, observability and rollback

The failure output contained only a test name, source location and null AST-module fact. It contained no case,
candidate, context, style, speaker, prompt, URL, secret, private path, chat or QQ identifier. The historical reader never
opened a publisher source path, the publisher was absent from `sys.modules`, and no publication, runtime, process or
network function ran.

The fixed evidence is append-only and must not be regenerated, deleted, overwritten or republished. Rollback removes
only the uncommitted checker correction and this record.

## Next gate

Apply the exact import-contract normalization and rerun only:

```text
./venv/bin/python -m pytest -q tests/test_language_mechanics_v4_fixture_artifacts.py
```

If another fixed-evidence or capability disagreement appears, retain it as a separate failure. A passing rerun still
requires named compile, diff, Trellis validation and the standalone Phase-17F8B independent-check record.

```text
artifact regression independent check = correction pending
fixture lifecycle audit = unauthorized
development evaluator = unauthorized
```

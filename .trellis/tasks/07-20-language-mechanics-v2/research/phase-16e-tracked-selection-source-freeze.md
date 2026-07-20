# Phase-16E tracked-selection source freeze

## Status and scope

This standalone source-freeze phase authorizes the already reviewed Phase-16E
tracked-selection wrapper without changing its mechanics, source checks,
selection access discipline, gates, schemas, publication behavior, or tests.
It does not execute tracked selection and does not read, stat, open, hash,
decode, or otherwise access the real selection or final fixtures.

The executable semantic diff from the implementation anchor is exactly:

```text
PHASE16E_WRAPPER_IMPLEMENTATION_COMMIT:
  0000000000000000000000000000000000000000
  -> d52b6f0b857a19a5ea73ee7d0e3d33c3b6d57642

TRACKED_SELECTION_AUTHORIZED:
  false -> true
```

No other executable constant, function, condition, metric, contrast, bootstrap
schedule, threshold, gate, source scope, output path, operation count, failure
stage, CLI rule, signature domain, or schema changes in this phase.

## Frozen anchors

- Protocol freeze commit:
  `b9640dbea1289a732713a7d16557c011a518fdb7`.
- Protocol pre-anchor Git blob:
  `a94c784074e8477fb131ef2956eade172ad347a9`.
- Protocol documentation anchor:
  `1c450e7f30e103dab333ff79e00f7dc1279c7ebb`.
- Wrapper implementation commit:
  `d52b6f0b857a19a5ea73ee7d0e3d33c3b6d57642`.
- Wrapper implementation record documentation anchor:
  `4f0aa47c24a1371eaf8771c4bc6c36a9a6ca140d`.

The canonical, conformance, fixture, Phase-16C, evaluator, and Phase-16D
anchors remain exactly those already frozen in the wrapper and protocol.

## Preconditions and authorization meaning

Authorization means only that the unique source-bound owner may proceed when a
future operator supplies the exact clean source-freeze HEAD through the fixed
CLI. It is not permission to retry, override paths, alter gates, inspect final,
run from a dirty related scope, or treat a mechanics pass as human, model,
runtime, or production evidence.

Even with authorization true, execution remains fail-closed unless all of the
following hold before research input access:

1. the source argument is one exact lowercase 40-hex commit;
2. repository HEAD equals that source;
3. all canonical, fixture, evaluator, protocol, documentation, implementation,
   and source-freeze ancestors are present;
4. the protocol commit contains the pinned protocol pre-anchor blob;
5. exact pre-receipt source paths match HEAD blobs and frozen identities;
6. output parents are safe and result, receipt, and failure are all absent;
7. the durable receipt is published before Git-index selection lookup or
   selection locator construction.

This phase creates no receipt. Therefore no tracked attempt or execution has
yet begun.

## Artifact, privacy, and final-zero status

The following fixed artifacts remain absent:

```text
tests/fixtures/language_mechanics_v2_selection_result.json
tests/fixtures/language_mechanics_v2_selection_execution_receipt.json
tests/fixtures/language_mechanics_v2_selection_failure.json
```

Selection operations remain zero because the tracked owner was not executed.
Final `accesses`, `path_constructs`, `stats`, `opens`, `reads`, `hashes`, and
`decodes` remain zero. No model, runtime, search, OCR, OneBot/QQ, network,
thread, process, subprocess, or private-input owner was called. No fixture was
regenerated and no real chat, prompt, URL, identifier, or private path was
consumed or recorded.

## Verification

The source-freeze verification must cover:

- exact two-line executable semantic diff from implementation commit
  `d52b6f0b857a19a5ea73ee7d0e3d33c3b6d57642`;
- authorization and pinned implementation constant;
- inert default/help/import behavior and fail-closed preflight;
- canonical, study, and wrapper focused regression;
- compile, documentation consistency, Trellis validation, and diff checks;
- absence of all three fixed artifacts;
- static final-basename denial and all-zero final operation fields.

The exact semantic diff was verified with:

```bash
git diff d52b6f0b857a19a5ea73ee7d0e3d33c3b6d57642 -- \
  qq_hermes_bridge/language_mechanics_v2_selection.py
```

Result: only the wrapper implementation constant and authorization boolean
changed.

Direct source-freeze assertions passed:

```bash
./venv/bin/python -c \
  'from qq_hermes_bridge import language_mechanics_v2_selection as w; \
   assert w.PHASE16E_WRAPPER_IMPLEMENTATION_COMMIT == \
   "d52b6f0b857a19a5ea73ee7d0e3d33c3b6d57642"; \
   assert w.TRACKED_SELECTION_AUTHORIZED is True'
```

The unchanged implementation-phase wrapper suite was also run in full. It
reported `20 passed, 3 failed in 11.25s`. The three failures are exactly the
obsolete lock-state assertions that require authorization false, a zero wrapper
anchor, and valid execute to stop before HEAD. This phase was explicitly
restricted from changing tests, so those implementation-boundary assertions
remain unchanged and are deselected only for the source-freeze-aware runs.

Source-freeze-aware wrapper command:

```bash
./venv/bin/python -m pytest -q \
  tests/test_language_mechanics_v2_selection.py \
  -k 'not test_locked_constants_exact_gates_and_artifacts_absent and \
      not test_locked_preflight_fails_before_head_output_or_research and \
      not test_exact_execute_is_locked_before_head_or_artifact_probe'
```

Result: `20 passed, 3 deselected in 11.26s`.

Canonical, study, and source-freeze-aware wrapper command used the same exact
three deselections and reported `87 passed, 3 deselected in 60.23s`.

Additional final commands:

```bash
./venv/bin/python -m py_compile \
  qq_hermes_bridge/language_mechanics_v2_selection.py
./venv/bin/python -m pytest -q tests/test_documentation_consistency.py
python3 ./.trellis/scripts/task.py validate 07-20-language-mechanics-v2
git diff --check
```

Results: compile passed without output; documentation consistency reported
`6 passed in 0.03s`; Trellis reported 14 valid implementation entries and 14
valid check entries; diff check passed without output.

Explicit `test ! -e` and `test ! -L` checks passed for the result, receipt, and
failure paths. Scoped worktree status contains exactly the modified wrapper and
this new source-freeze record; the implementation test and implementation
record remain unchanged. The fixture regressions that read future partitions
remain excluded.

## Future unique command

After this source-freeze is independently reviewed and committed, the only
future tracked command placeholder is:

```bash
./venv/bin/python -m qq_hermes_bridge.language_mechanics_v2_selection \
  --execute \
  --source-commit <TRACKED_SOURCE_COMMIT>
```

`<TRACKED_SOURCE_COMMIT>` must be replaced by the exact clean source-freeze
commit. This record does not supply that future commit and does not run the
command.

## Rollback

While this phase remains uncommitted, rollback is the exact inverse two-line
source change: restore the wrapper implementation constant to forty zeroes and
authorization to false, then remove this source-freeze record. After the
source-freeze is committed but before any receipt exists, rollback must revert
that source-freeze commit as one unit instead of editing the committed evidence
in place. No canonical, fixture, evaluator, protocol, test, or artifact change
is involved.

After a future receipt exists, rollback may change code but must preserve every
visible receipt, result, or failure artifact and must not authorize a retry.

## Gate for tracked execution

Tracked execution remains blocked until this exact source-freeze diff and record
are independently checked, committed as a distinct source anchor, and confirmed
to be the repository HEAD with the exact related source scope clean and all
three fixed artifacts absent. Unrelated user-owned worktree paths remain outside
the wrapper's frozen related scope and do not authorize changes to it. The future
command may then run once. No final protocol is allowed unless a retained result
passes all fourteen gates and its evidence commit is independently recorded.

## Commit anchors

Source-freeze commit:
`5a6f7e31f2c9257db8546f62dd0a2801a5a89516`.

Source-freeze wrapper Git blob:
`9ec93f94643bda8051ea5c1f02cb7651ece0f0b9`.

Research-record pre-anchor Git blob:
`8a97961ef677f187e5160aedae7ff2dc79e7dd40`.

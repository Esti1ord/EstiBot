# Stage 1A: long correction-chain projection

## Goal, baseline and scope

This stage directly improves memory projection reliability, the user's current
first priority. It implements confirmed finding M10 from the root functional
review validation and plan. Stage 1B automatic recovery is a separate variable.

Baseline commit: `df8b33e5e2967270d0ec915986db136e4b9c672a`.
The workspace already contained unrelated uncommitted changes. The host
projector and the three projector test files were clean before this stage.

Hypothesis: bound source unions before slot validation and favor recent change
slots on item overflow; this prevents whole-projection rejection while retaining
the latest matched correction and supported final outcome within existing caps.

## Implementation and controlled conditions

Only `episodic_memory_host_projector.py` changes product behavior:

1. `_bounded_slot_sources` reuses the existing ordered union. Up to eight sources
   remain identical. Larger unions retain the first source and latest seven.
   The same operation updates corrected decisions and creates correction/outcome
   slots, preserving chronological alias order.
2. Above twelve items, select the newest corrections/outcomes before ordinary
   items, then restore chronological ordering and consecutive references.

The original source is the retained basis. Intermediate references may be
omitted; selected references do not promise a complete correction history.
The input snapshot still contains at most 24 original turns. No new schema,
provider, storage, switch, queue or recovery framework is introduced. Matching
semantics, model, prompt instruction/hash, output schema, version constants,
text limits and frozen evaluation fixtures/gates remain unchanged.

## Privacy, safety and rollback boundaries

- The host still sees only the current group's validated snapshot; repository
  ownership and source verification remain authoritative.
- Secret checking examines every input turn, including unselected intermediate
  turns. The regression explicitly checks such a turn is omitted and both host
  and deterministic projection reject it before a provider can run.
- Existing deletion, tombstones and source-linked lifecycle checks are unchanged.
- Semantic projection uses one mocked provider call; deterministic projection
  uses zero. No live model, search, OneBot or QQ request was made.
- No deployment, restart, production data change or retry of old rejected items
  was performed.

`implementation.patch` contains only the clean-at-entry product and test changes.
Its SHA-256 is recorded in `verification.json`. To undo this stage's code/tests,
first run `git apply --reverse --check` on that patch, then apply it in reverse.
The reverse-check passed on the final working files; no rollback was applied.
If later edits conflict, revert only the recorded hunks manually. Do not reset
the workspace to the baseline commit: that would discard unrelated user work.
The appended specification and plan status are documentation-only additions.

No implementation commit was created in the mixed workspace. This patch and
the baseline commit identify the independent local rollback point.

## Tests, commands and results

All fixtures are invented; persistence tests use temporary stores.

- Initial red run of the three projector test files: 9 failed, 25 passed. Long
  source unions raised `invalid source aliases` or returned `invalid`.
- To isolate item truncation, a question plus thirteen corrections and an outcome
  keeps every slot below eight sources. Loading the original host module from
  the baseline commit in memory and running that one regression produced the
  expected failure: the newest correction was absent. The working file was never
  rolled back for this control.
- First fixed projector run: 34 passed. A further fixture covers twelve distinct
  correction pairs using the complete 24-source budget.
- Final memory regression: 267 passed. This includes all three projector test
  files (35 tests), projection/store/reconciliation/runtime suites, frozen
  v3/v4/v5 projection replays, direct recall and original-reading tests.
- Python compilation and scoped whitespace checks passed. There is no separately
  configured project lint/type-check command for these modules.

Final reproducible regression command, with synthetic public scope inputs:

```bash
GROUP_IDS=101,202 TARGET_GROUP_ID=101 ./venv/bin/python -m pytest tests/test_episodic_memory_*.py tests/test_episodic_recall*.py tests/test_episode_originals.py -q --tb=short --junitxml=/tmp/qq-hermes-stage-1a-memory.xml
```

```bash
./venv/bin/python -m py_compile qq_hermes_bridge/episodic_memory_host_projector.py tests/test_episodic_memory_host_projector.py tests/test_episodic_memory_extractive_projector.py tests/test_episodic_memory_outcome_projector.py
git diff --check -- qq_hermes_bridge/episodic_memory_host_projector.py tests/test_episodic_memory_host_projector.py tests/test_episodic_memory_extractive_projector.py tests/test_episodic_memory_outcome_projector.py
```

## Limitations and next-stage gate

This is a deterministic correctness repair, not evidence of complete semantic
recall for every possible chain. Existing 24-turn, text and item budgets still
apply. Intermediate sources/older items can be absent; original-reading tools
remain the owner for inspecting available full history. Existing total-text
budget rejection behavior is unchanged. Version constants are kept stable; a
future automatic-recovery design must explicitly identify repaired inputs/code
without assuming this change bumped the stored projector version.

Historical REJECTED/ERROR/PENDING items are not automatically recovered by this
stage. Do not report their contents as rebuilt. The next checkpoint is user
review of Stage 1A, followed by independent Stage 1B design for bounded recovery,
reason classification and restart handling while retaining deletion and cost
limits. Do not introduce that variable silently in this patch.

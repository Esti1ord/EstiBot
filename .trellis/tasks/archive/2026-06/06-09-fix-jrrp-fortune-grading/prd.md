# Fix JRRP Fortune Grading

## Goal

Fix the `jrrp` command so it can produce all fortune levels (天选之人/大吉/中吉/小吉/平/小凶/凶/大凶) instead of always falling back to `平` when `jrrp_results.json` is missing.

## What I Already Know

- `qq_hermes_bridge/jrrp.py` currently defines only `DEFAULT_LEVEL = 平`.
- `level_for_score(results, score)` looks for `results["levels"]` and falls back to `DEFAULT_LEVEL` when absent.
- Runtime loads `JRRP_RESULTS_FILE` from `jrrp_results.json`, but that file is gitignored runtime data.
- The repository has `jrrp_templates.txt` with the intended score ranges, faces, and comments, but code does not parse it.
- Therefore a normal install without a private JSON results file only has the fallback `平` level.

## Requirements

- Add built-in default JRRP results in code, including all score ranges:
  - 天选之人: 100
  - 大吉: 90-99
  - 中吉: 75-89
  - 小吉: 60-74
  - 平: 40-59
  - 小凶: 20-39
  - 凶: 5-19
  - 大凶: 0-4
- Preserve local override behavior: if `jrrp_results.json` provides valid `levels`, use it.
- Avoid adding committed runtime data files like `jrrp_results.json` because it is gitignored.
- Add focused tests for all grade boundaries and fallback behavior.

## Acceptance Criteria

- [ ] `level_for_score({}, 100)["name"] == "天选之人"`
- [ ] Boundary scores map to expected grades, including 0, 4, 5, 19, 20, 39, 40, 59, 60, 74, 75, 89, 90, 99, 100.
- [ ] Invalid custom results still fall back to built-in defaults, not only `平`.
- [ ] Valid custom `results["levels"]` still override defaults.
- [ ] JRRP command tests pass.

## Definition of Done

- Tests added/updated.
- `./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py` passes.
- Focused pytest for JRRP-related tests passes.
- Commit the fix.

## Technical Approach

Implement `DEFAULT_RESULTS` in `qq_hermes_bridge/jrrp.py` using the existing `jrrp_templates.txt` content. Change `level_for_score()` to choose custom levels only when present and valid enough, otherwise use `DEFAULT_RESULTS["levels"]`.

## Out of Scope

- Parsing `jrrp_templates.txt` at runtime.
- Changing the `jrrp` command trigger behavior.
- Changing the once-per-day state file logic.
- Adding new runtime data files.

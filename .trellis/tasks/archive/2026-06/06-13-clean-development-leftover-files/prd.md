# Clean Development Leftover Files

## Goal

Clean up development-generated leftover files in this repository so the working tree is easier to inspect without removing source, project scaffolding, secrets, runtime state that may still be needed, or active Trellis task records.

## What I already know

* User requested cleaning extra files created during development to keep the project tidy.
* The repository has many untracked Trellis/Claude/Cursor scaffolding files; these look like project workflow/config files, not obvious disposable build artifacts.
* The repository also has ignored/generated runtime artifacts and caches that are typical cleanup candidates.
* `.gitignore` already excludes runtime secrets/config (`.env`, `.env.*` except `.env.example`), local group data, Python caches, logs, NapCat runtime state, `.codegraph/`, `.hermes/`, and `.claude/worktrees/`.
* `.projectignore` excludes similar runtime/cache directories for human/agent audits.
* `git clean -ndX` shows ignored cleanup candidates including `.pytest_cache/`, `__pycache__/`, package/test `__pycache__/`, `.codegraph/`, logs, `.env*`, `.hermes/`, groups, NapCat state, venv, Trellis runtime/cache, and Claude worktrees.
* Size snapshot: `.codegraph/` ~25M, `.claude/worktrees/` ~73M, `logs/` ~54M, Python/pytest caches ~2.6M total.
* Most Claude worktrees have uncommitted changes; a few are clean. Removing worktrees without review could discard useful agent work.

## Assumptions (temporary)

* The intent is to remove safe generated leftovers first, not to reset the repository or delete workflow scaffolding.
* Secrets and runtime state should not be printed or committed.
* Deleting `.env`, group data, NapCat login/data, or logs may break local runtime/debugging and should require explicit confirmation.
* Untracked Trellis task/spec/config files may be intentional local project management data and should not be removed unless explicitly requested.

## Open Questions

* None.

## Requirements (evolving)

* Cleanup scope: safe cache cleanup only.
* Remove generated Python/pytest caches from the main checkout: `.pytest_cache/` and `__pycache__/` directories outside virtualenvs, `.git`, `.codegraph`, `.claude/worktrees`, and runtime data directories.
* Preserve tracked source files and intentional project workflow/scaffolding unless explicitly included.
* Preview destructive cleanup before applying it.
* Do not print secret file contents.
* Avoid deleting active or dirty agent worktrees without explicit review/confirmation.

## Acceptance Criteria (evolving)

* [x] Cleanup scope is explicitly chosen: safe cache cleanup only.
* [x] Cleanup candidates are previewed before deletion.
* [x] Safe generated caches are removed if included in chosen scope.
* [x] Sensitive runtime data is preserved unless user explicitly chooses to remove it.
* [x] Final `git status --short --ignored` is summarized with remaining intentional items.

## Definition of Done (team quality bar)

* Tests are not required for file cleanup, unless source/config behavior changes.
* No source code behavior changes.
* No secrets printed.
* Destructive deletions are limited to confirmed scope.
* Final cleanup summary reports what was removed, what was preserved, and any skipped risky items.

## Out of Scope (explicit)

* Refactoring application code.
* Committing or pushing changes.
* Deleting local secrets/runtime state without explicit confirmation.
* Deleting Trellis task/spec files created for project workflow unless explicitly requested.

## Technical Notes

* Inspected `.gitignore` and `.projectignore` cleanup policies.
* Ran dry-run cleanup previews only: `git clean -ndX` and `git clean -nd`.
* Safe-looking generated artifacts: Python `__pycache__/`, `.pytest_cache/`, `.trellis/scripts/common/__pycache__/`.
* Larger but potentially reusable local/generated artifacts: `.codegraph/`, `logs/`, `.claude/worktrees/`.
* Risky runtime/local state: `.env*`, `.hermes/`, `groups/`, `napcat-data/`, `napcat-login/`, `venv/`.
* Untracked but likely intentional workflow/project files: `.claude/agents`, `.claude/commands`, `.claude/hooks`, `.claude/settings.json`, `.claude/skills`, `.cursor/`, `.trellis/spec/`, `.trellis/tasks/`, `.trellis/workflow.md`, `AGENTS.md`.

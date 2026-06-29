# Quality Guidelines

> Frontend quality standards for this project.

---

## Overview

Not applicable at this time. The repository has no frontend package, frontend
build tool, frontend lint command, or frontend test suite.

Current quality gates are backend-oriented and documented in
`.trellis/spec/backend/quality-guidelines.md` and `CLAUDE.md`.

---

## Forbidden Patterns

- Do not add speculative frontend lint/test commands to Trellis context or CI
  guidance before a frontend package exists.
- Do not treat placeholder Trellis frontend scaffolding as evidence that the
  project has a UI layer.

---

## Required Patterns

If a future task adds frontend code, that same task should document:

1. The package manager and install command.
2. The lint, test, type-check, and build commands.
3. The minimum accessibility checks for UI changes.
4. Real examples from committed frontend modules.

---

## Testing Requirements

No frontend tests are currently required because there is no frontend code.
Backend changes should continue using the pytest and syntax-check commands from
`CLAUDE.md` and backend quality specs.

---

## Code Review Checklist

For current tasks:

- [ ] Confirm the change is not accidentally adding frontend assumptions.
- [ ] Route Python runtime/config/prompt/test work through backend specs.
- [ ] If frontend files are introduced, update all frontend spec files from
      "Not applicable" to active, example-backed guidance in the same task.

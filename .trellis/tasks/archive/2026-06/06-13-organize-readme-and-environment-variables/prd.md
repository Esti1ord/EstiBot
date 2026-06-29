# Organize README and Environment Variables

## Goal

Make local configuration easier to maintain by organizing `.env` variables into clear functional sections and refreshing README configuration documentation so it matches the actual environment variable layout, without changing runtime behavior or exposing secrets.

## What I already know

* User requested one cleanup pass for README documentation and `.env` variables.
* `.env` is intentionally gitignored and may contain secrets/local provider URLs; do not print values or commit it.
* `.env.example` is committed and already has a broad section structure, but it is long and can be aligned with README and local `.env`.
* README already documents setup, first configuration, Hermes/direct HTTP routing, OCR, logging, tuning, tests, and troubleshooting.
* Local `.env` exists and currently contains 42 unique variable keys with no duplicates. Only key names were inspected; values were not printed.
* Local `.env` already has some comments/sections but can be made clearer by grouping variables by function.
* `qq_hermes_bridge/config_utils.py` loads `.env` line-by-line, ignores blank lines/comments, splits on the first `=`, strips surrounding quotes, and uses `os.environ.setdefault`, so adding section comments and reordering variables does not change values unless duplicate keys exist.
* Runtime/system environment variables still take precedence over `.env` values.

## Assumptions (temporary)

* Reordering variables is acceptable as long as every existing key/value is preserved exactly.
* README should document variable groups and canonical/recommended keys, not local secret values.
* `.env.example` synchronization is a preference decision because it is a committed template and may produce a larger diff.
* No application behavior change is intended.

## Open Questions

* None.

## Requirements (evolving)

* Scope includes README, committed `.env.example`, and local gitignored `.env`.
* Use the same functional section taxonomy across README, `.env.example`, and `.env` where applicable.
* Preserve all existing local `.env` key/value pairs exactly, including secrets, while reorganizing them into readable sections.
* Do not print `.env` values in tool output, final summaries, README, or commits.
* README should explain the grouped environment variable layout and point users to `.env.example`/`.env` safely.
* Keep dotenv syntax compatible with the current loader: comments, blank lines, and `KEY=value` lines only.
* Avoid changing runtime code or variable semantics.

## Acceptance Criteria (evolving)

* [x] Scope decision for `.env.example` is resolved: include it.
* [x] `.env` variables are grouped into clear sections with existing values preserved.
* [x] README configuration documentation matches the chosen grouping and avoids secrets.
* [x] `.env.example` uses the same section taxonomy as README/local `.env`.
* [x] Validation confirms `.env` still has the same key set and no duplicate keys after reorganization.
* [x] Validation confirms docs/templates do not contain local secret values.

## Definition of Done (team quality bar)

* No source-code behavior changes.
* No secrets printed or committed.
* `git diff --check` passes for committed documentation/template changes.
* If shell scripts are touched, `bash -n` passes for touched scripts. No shell scripts are expected to change.
* Final summary lists changed files and confirms `.env` remains untracked/gitignored.

## Out of Scope (explicit)

* Renaming environment variables or dropping compatibility aliases.
* Changing provider/model defaults or local secret values.
* Editing `qq_hermes_bridge/*.py` runtime/config code.
* Committing `.env`, logs, group data, or other runtime secrets.
* Rotating API keys or validating provider credentials.

## Technical Notes

* Inspected `README.md`, `.env.example`, and `.env` key names only.
* Used codegraph to inspect env loading in `qq_hermes_bridge/config_utils.py` and `qq_hermes_bridge/runtime.py`.
* Current loader behavior makes section comments and reordering safe when keys remain unique.
* Proposed section taxonomy:
  * Identity / OneBot auth
  * Bridge / project paths
  * Chat model routing
  * Image/OCR model routing
  * Context management
  * OCR behavior
  * Proactive speaking
  * Logging / analytics
  * JRRP and optional tools
  * NapCat Docker
  * QQ Docs sync
  * Reply style / misc

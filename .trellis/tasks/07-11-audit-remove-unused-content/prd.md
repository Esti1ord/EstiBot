# Audit and remove unused project content

## Goal

Reduce repository and local-workspace clutter by removing content that can be proven unused, duplicated, completed, or generated, while preserving production behavior, operational scripts, private runtime data, and meaningful regression coverage.

## Evidence-based deletion policy

A tracked code item may be removed when all of the following hold:

- no production entry point imports or calls it;
- repository-wide search finds no dynamic/documented compatibility contract;
- static analysis identifies it as unused or it is a pure forwarding duplicate;
- focused and full regression tests pass after removal.

Local ignored artifacts may be deleted when they are reproducible test outputs, stale backups, or one-off fixtures and are not referenced by tracked code or operations.

## Requirements

- Remove the unused `qq_hermes_bridge/config.py` typed mirror. Production uses `model_routing.py` and `runtime.py`; the mirror is imported only by tests.
- Retain `config_utils.py` and `model_routing.py` as the canonical configuration helpers.
- Remove tests whose only purpose is validating the deleted mirror, while preserving tests for `config_utils`, `model_routing`, runtime resolution, `.env.example`, and strict HTTP behavior.
- Remove high-confidence dead imports, variables, globals, wrappers, and helper functions identified by Pyflakes/Vulture plus repository-wide reference checks.
- Remove configuration fields and documented env vars that are parsed but have no runtime effect:
  - `OCR_LOG_TEXT`, `OCR_LOG_IMAGE_URLS`;
  - `PERF_OBS_DETAIL_LEVEL`;
  - unused slow-threshold env vars.
- Preserve the content-safety regression that verifies OCR text and image URLs are not logged.
- Remove completed, unreferenced `docs/superpowers/` PromptService plans/specs after syncing durable contracts to Trellis specs.
- Remove ignored local artifacts at repository root:
  - obsolete `.env` backup copies;
  - `ocr_input.jpg`;
  - `jrrp_gmm_density.svg`.
- Archive the stale `06-29-clean-test-artifacts-and-merge-main` Trellis task instead of deleting its history.
- Update README, CLAUDE notes, `.env.example`, and Trellis specs for the simplified project shape.

## Preserve explicitly

- Core pytest regression tests and safety tests.
- `bridge.py` compatibility entry point and monkeypatchable runtime globals that are still referenced by tests/specs.
- `.claude/`, `.cursor/`, and `.trellis/` managed workflow infrastructure.
- Runtime/private directories: `.env`, `groups/`, `logs/`, `napcat-data/`, `napcat-login/`, `.hermes/`.
- Operational scripts, including the group-specific QQ Docs sync wrapper, because external cron/systemd references cannot be disproved from repository search alone.

## Acceptance Criteria

- [x] Production import graph has no dependency on deleted modules/functions.
- [x] Pyflakes reports no findings in production Python code.
- [x] Vulture at 80% confidence reports no unused production code.
- [x] `.env.example` contains only effective environment keys and no duplicates.
- [x] README/module/spec references match the remaining files and configuration.
- [x] Targeted tests and full pytest suite pass.
- [x] Python compilation, shell syntax, and `git diff --check` pass.
- [x] Service restarts and `/health`, `/admin/state`, and direct model generation remain functional.

## Out of Scope

- Deleting private group history, logs, self-learning data, or NapCat login state.
- Large runtime architecture rewrites unrelated to dead-code removal.
- Removing legacy names that are still part of tested external behavior.
- Removing scripts solely because repository search cannot see external cron/systemd consumers.

## Rollback

Use the cleanup commit to restore tracked files. Local ignored artifacts are
intentionally disposable. The three removed `.env` keys can be re-added
manually, but no production code reads them.

## Verification Results

- Full regression: 452 tests passed after removing 21 mirror/wrapper-only tests.
- Pyflakes: no production findings.
- Vulture at 80% confidence: no production findings.
- Python compilation and all tracked shell-script syntax checks passed.
- `.env` and `.env.example` contain no keys without a production reader.
- Service restarted successfully on port `18765`.
- `/admin/state` retained primary text model `gpt-5.6-sol`, OCR model `gpt-5.5`,
  and ready primary/fallback HTTP status.
- Minimal direct model request returned HTTP 200 with response model
  `gpt-5.6-sol`.

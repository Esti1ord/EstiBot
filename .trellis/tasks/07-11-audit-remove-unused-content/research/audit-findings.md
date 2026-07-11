# Whole-project cleanup findings

## Baseline

- Full suite: 473 tests passed before cleanup.
- Production entry point is `bridge.py`, which executes `qq_hermes_bridge/runtime.py` in its namespace.
- `runtime.py` imports every production module except `qq_hermes_bridge/config.py`.

## Static analysis

Temporary Pyflakes and Vulture installations were run outside the repository.

High-confidence findings include unused imports in `runtime.py`, unused global declarations, an unused local flag, `commands.clean_query`, `text_utils.whole_clause_fit`, and several runtime compatibility wrappers with no repository reference beyond their definitions.

## Duplicate configuration layer

`qq_hermes_bridge/config.py` is not imported by production code or operational scripts. It duplicates the environment parsing performed by `runtime.py` and exists only to support tests of the mirror itself. The actual shared model-routing parser is `model_routing.load_model_routing_config()`.

Removing the mirror reduces three-way configuration drift between `config.py`, `runtime.py`, and `.env.example`. Tests should target the canonical parser and the real runtime globals instead.

## Ineffective environment settings

The following values are parsed but never affect runtime behavior:

- OCR raw logging flags; the runtime intentionally never logs raw OCR text or image URLs.
- Performance detail level and slow-threshold values; runtime stats currently emit safe timing data without consulting these settings.

Their docs/spec entries overstate behavior that does not exist and should be removed rather than preserved as misleading knobs.

## Files

- `docs/superpowers/` contains completed PromptService implementation plans/specs with no external references. Durable behavior is already covered by code, tests, and Trellis specs.
- Two ignored `.env` backups, one OCR input image, and one generated JRRP density SVG are unreferenced local artifacts.
- The active `06-29-clean-test-artifacts-and-merge-main` task describes work already integrated into `main`; archive it for history.

## Conservative preserves

- Do not delete the group-specific QQ Docs sync wrapper: it has no tracked callers, but may be used by cron.
- Do not delete Trellis platform copies under `.claude/` and `.cursor/`; they are managed multi-platform workflow assets.
- Do not delete private runtime data or logs as part of source cleanup.

## Implemented cleanup

- Removed the unused 626-line typed configuration mirror and replaced its large
  self-referential test surface with focused canonical routing/config-helper tests.
- Removed dead forwarding wrappers, unused imports/globals/locals, ineffective
  env settings, and test-only compatibility functions.
- Removed five completed PromptService plan/spec files whose durable contracts
  already live in code, tests, and Trellis specs.
- Removed ignored root backups, generated SVG/image fixtures, Python/pytest
  caches, and the local codegraph cache.
- Removed three unused local/template env keys, including their unused secret
  value from `.env`.
- Net tracked change before task metadata: roughly 4,300 lines removed while all
  production checks and live smoke tests remained green.

# Runtime Coupling Inventory

## Active Coupling

- Text transport is strict HTTP, so direct/proactive/summary calls currently use
  the repository's OpenAI-compatible HTTP helper even though functions and
  metrics retain Hermes names.
- Primary and fallback OCR providers are configured as `hermes`, which invokes
  the Hermes CLI with temporary image files.

## Dormant or Compatibility Coupling

- Hermes command construction and subprocess execution.
- Group session naming, SQLite inspection, bootstrap, rename, deletion, and
  auto-compaction.
- Hermes-specific output/session cleanup.
- `HERMES_*` environment aliases and per-group mapping names.
- Admin state, runtime counters, Prometheus metric names, tests, and module
  docstrings using Hermes terminology.

## Existing Reusable Independent Components

- `qq_hermes_bridge/hermes_runtime.py` contains a reusable HTTP call shape that
  should move to a provider-neutral model client.
- `qq_hermes_bridge/openai_compat.py` already contains neutral URL and response
  parsing helpers.
- `qq_hermes_bridge/vision.py` already contains `ModelVisionProvider` for direct
  HTTP OCR/vision calls.
- Context, prompt construction, reply queues, OneBot delivery, metrics exporter,
  and output filtering are repository-owned and do not inherently require
  Hermes.

## Migration Boundary

Introduce neutral services first and keep compatibility wrappers only until all
active callers and tests move. Remove CLI/session code only after text, search,
and OCR have independent verified paths.


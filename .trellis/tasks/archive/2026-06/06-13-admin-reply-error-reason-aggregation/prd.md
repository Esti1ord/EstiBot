# PRD: Admin Reply Error Reason Aggregation

## Background

The `/admin` page currently renders reply error reason rows in client-side JavaScript from raw `runtime.counters`. This works visually, but the reason list and total calculation live only in the frontend. Future admin JSON consumers, tests, and potential metrics integrations should share one content-safe server-side aggregation contract.

## Goal

Move reply error reason aggregation into `/admin/state` on the Python side. The admin frontend should render the server-provided structure instead of owning the reason definitions.

## Requirements

- Add a content-safe `reply_errors` payload to `/admin/state`.
- The payload should include:
  - `total`: integer sum of configured reply error reasons.
  - `reasons`: list of reason rows with `key`, `label`, and `count`.
  - Reason rows should be stable, low-cardinality, and derived from runtime counters only.
- Preserve the existing `/admin` section titled `回复错误原因`.
- Update the existing `回复错误计数` metric card to use `state.reply_errors.total` when available.
- Render the error reason section from `state.reply_errors.reasons`; show only non-zero reasons in the table and `暂无回复错误` when all counts are zero.
- Keep raw chat, prompt text, model output, OCR text, provider URLs, API key/env names, tokens, image URLs, and raw identifiers out of `/admin/state` and HTML.
- Preserve compatibility with existing `runtime.counters` in `/admin/state`.

## Non-goals

- Do not add Prometheus labels or new metrics in this task.
- Do not introduce detailed raw exception messages.
- Do not change reply generation or send behavior.
- Do not change unrelated admin sections.

## Validation

- `./venv/bin/python -m pytest tests/test_admin_routes.py -q`
- `./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py`
- `git diff --check -- qq_hermes_bridge/admin_view.py qq_hermes_bridge/runtime.py tests/test_admin_routes.py`

# qq-hermes Development Notes

## Validation

- `./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py qq_hermes_bridge/search/*.py qq_hermes_bridge/search/providers/*.py`
- `GROUP_IDS=975805598,1079839771 ./venv/bin/python -m pytest tests -q`
- `./venv/bin/python -m qq_hermes_bridge.search_eval tests/fixtures/search_quality_eval.json --min-score 1.0`
- `git diff --check`

## Runtime contracts

- Root `bridge.py` is a thin compatibility shim that executes `qq_hermes_bridge/runtime.py`; keep runtime changes in the package while preserving `bridge:app` and monkeypatchable globals.
- Text generation and OCR are OpenAI-compatible HTTP-only routes. Canonical environment parsing lives in `model_routing.py`.
- Web search is owned by the typed `qq_hermes_bridge/search/` runtime: Tavily
  primary, authenticated AnySearch conditional assist, and loopback SearXNG
  fallback. The removed v1 service/provider modules must not be reintroduced.
- Metrics remain dependency-free and content-safe. `/metrics` omits `group_id` labels unless explicitly enabled.
- Never print or commit local `.env`, provider credentials, prompt/chat/search/OCR content, private group files, or logs.

# qq-hermes Development Notes

## Validation

- `./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py qq_hermes_bridge/search/*.py qq_hermes_bridge/search/providers/*.py`
- `GROUP_IDS=101,202 TARGET_GROUP_ID=101 ./venv/bin/python -m pytest tests -q`
- `git diff --check`

## Runtime contracts

- Root `bridge.py` is a thin compatibility shim that executes `qq_hermes_bridge/runtime.py`; extracted runtime submodules (`context_runtime.py`, `ocr_runtime.py`, `model_execution.py`, `direct_agent_runtime.py`, `admin_routes.py`, `media_commands_runtime.py`) receive the live runtime namespace `rt` so `bridge:app` and monkeypatchable globals keep working seamlessly.
- Text generation, vision/OCR, atmosphere observation, and image generation use OpenAI-compatible HTTP routes. Canonical environment parsing lives in `config_utils.py`, `model_routing.py`, and `search_config.py`.
- Web search is model-owned via native tools (`web_search`, `read_url`, `read_evidence`) backed by `qq_hermes_bridge/search/` (Tavily primary, AnySearch assist, loopback SearXNG fallback, optional DeepSeek search) and SSRF-validated `page_fetch.py`.
- Long-term memory uses raw daily JSONL chat archives + SQLite FTS/trigram history search (`chat_archive.py`, `history_query.py`), optional image observation SQLite (`image_memory.py`), and explicit per-group notes (`admin_memory.py`).
- Metrics and runtime stats remain dependency-free and content-safe. `/metrics` omits `group_id` labels unless explicitly enabled.
- Never print or commit local `.env`, provider credentials, prompt/chat/search/OCR content, private group files, or logs.

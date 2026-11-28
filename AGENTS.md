<!-- TRELLIS:START -->
# Trellis Instructions

These instructions are for AI assistants working in this project.

This project is managed by Trellis. The working knowledge you need lives under `.trellis/`:

- `.trellis/workflow.md` — development phases, when to create tasks, skill routing
- `.trellis/spec/` — package- and layer-scoped coding guidelines (read before writing code in a given layer)
- `.trellis/workspace/` — per-developer journals and session traces
- `.trellis/tasks/` — active and archived tasks (PRDs, research, jsonl context)

Managed by Trellis. Edits outside this block are preserved; edits inside may be overwritten by a future `trellis update`.

<!-- TRELLIS:END -->

## Current Architecture & Design Principles

`qq-hermes` is an independent FastAPI QQ group-chat bot service speaking OneBot v11 (HTTP webhook and reverse WebSocket) and OpenAI-compatible HTTP APIs.

### Core Design Preferences

- **Simple, small-group-first architecture**: Reuse existing storage, configuration switches, and prompt owners; avoid redundant defensive ceremony, shadow pipelines, or offline benchmark harnesses inside `qq_hermes_bridge/`.
- **Autonomous model-owned tools**:
  - **Memory**: Raw per-group daily JSONL chat archives (`chat_archive.py`) indexed into SQLite (`history_query.py`), optional image observation storage (`image_memory.py`), and explicit group notes (`admin_memory.py`) accessed via `search_history`, `query_history`, `search_images`, `save_memory_note`, and `delete_memory_note`.
  - **Web search & page reading**: Answering models decide search topics, queries, URLs (`read_url` / `page_fetch.py`), continuation, and completion without hidden keyword vetoes or sufficiency gates. Keep SSRF/public-URL validation, credentials redaction, and request-cost/timeout bounds.
  - **Vision / OCR & media**: OpenAI-compatible HTTP vision providers (`vision.py`) with bounded Pillow preprocessing (`image_preprocess.py`), scheduler concurrency (`ocr_scheduler.py`), and `open_images` deep inspection (`ocr_runtime.py`). No local RapidOCR runtime dependency.
  - **Participation**: Direct `@`, quote-to-bot, and configured name triggers route into the per-group reply queue; optional ambient group observation (`atmosphere_observer.py`) shares the same reply worker when enabled. Private messages remain disabled.

### Compatibility & Safety Boundaries

- **Entrypoint compatibility**: `bridge.py` executes `qq_hermes_bridge/runtime.py` in its module namespace. Cohesive runtime submodules (`context_runtime.py`, `ocr_runtime.py`, `model_execution.py`, `direct_agent_runtime.py`, `admin_routes.py`, `media_commands_runtime.py`) accept the runtime module reference (`rt`) so `bridge:app` and `monkeypatch.setattr(bridge, ...)` in tests remain 100% compatible.
- **Group isolation & deletion**: Queues, context buffers, archives, moderation lists, and manual notes are strictly isolated per group. Message recalls immediately invalidate in-flight snapshots and purge transient context.
- **Content-safe observability**: Passive logs, `runtime_stats.jsonl`, `/metrics`, and `/admin/state` never expose raw chat text, prompts, search queries/URLs, OCR text, credentials, or provider endpoints. Opt-in local diagnostics live exclusively in `reply_trace.py` with secret redaction (`text_utils.py`).

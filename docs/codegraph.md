# qq-hermes canonical code graph

This document maps module ownership and runtime data flow for `qq-hermes`.

## 1. Top-level runtime graph

```text
NapCat / OneBot v11 (HTTP /onebot & Reverse WS /onebot/v11/ws)
        |
        v
bridge.py (executes runtime.py in module namespace for compatibility)
        |
        v
qq_hermes_bridge/runtime.py (_rt namespace coordinator + lifespan + ingress)
        |
        +-- ingress & routing --------> onebot.py / onebot_reverse_ws.py / events.py / handlers.py
        +-- group queues & locks -----> reply_queue.py / outbound.py / group_moderation.py
        +-- context & memory glue ----> context_runtime.py -> context_store.py
        |   +-- raw archive search ---> chat_archive.py / history_query.py / history_recovery.py
        |   +-- image memory ---------> image_memory.py / image_memory_search.py
        |   +-- explicit group notes -> admin_memory.py / memory_tools.py
        +-- ambient participation ----> atmosphere_observer.py / speech_exit_state.py
        +-- vision & OCR runtime -----> ocr_runtime.py -> media.py / media_fetch.py / image_preprocess.py / ocr_scheduler.py / vision.py
        +-- web search & page fetch --> search/runtime.py / search/stack.py / search/providers/* / page_fetch.py / answer_tools.py
        +-- prompt compilation -------> prompt_service.py / transcript_prompt.py / prompt_envelope.py / persona_service.py
        +-- direct agent & delivery --> direct_agent_runtime.py -> answer_agent.py / conversation_controller.py / glm_group_reply.py / reply_actions.py / text_sending.py
        +-- HTTP model execution -----> model_execution.py -> model_routing.py / model_client.py / openai_compat.py / model_congestion.py / model_output.py
        +-- media & action tools -----> media_commands_runtime.py -> draw_command.py / image_generation.py / speak_command.py / voice_output.py / fun_commands.py / action_tools.py
        +-- admin & observability ----> admin_routes.py -> admin_view.py / reply_trace.py / runtime_stats.py / metrics.py / model_usage.py / availability.py / log_retention.py
```

### Compatibility seam (`bridge.py` + `_rt`)

`bridge.py` executes `qq_hermes_bridge/runtime.py` in `bridge`'s module globals so existing deployments (`bridge:app`) and tests (`monkeypatch.setattr(bridge, ...)`) can read and patch runtime symbols directly. Extracted runtime modules (`context_runtime.py`, `ocr_runtime.py`, `model_execution.py`, `direct_agent_runtime.py`, `admin_routes.py`, `media_commands_runtime.py`) take `rt` (`_RuntimeNamespace(globals())`) as their explicit first argument rather than binding globals at import time.

## 2. Direct reply & native tool flow

```text
OneBot group message event
  -> moderation & allowed-group check (group_moderation.py)
  -> dedupe & archive inbound message (chat_archive.py)
  -> quote hydration (reply_resolution.py)
  -> trigger check (@bot, reply-to-bot, name trigger, or atmosphere_observer.py)
  -> remember in recent group context (context_runtime.py; legacy _recent_messages kept synced)
  -> optional direct OCR task admission when actions mode is off (ocr_runtime.py)
  -> per-group reply queue & optional burst coalescing (reply_queue.py)
  -> _process_direct_reply_intent (direct_agent_runtime.py)
       -> immutable ConversationFrame & optional ContextSnapshot (dialogue_frame.py / reply_actions.py)
       -> prompt compilation off-loop (prompt_service.py / transcript_prompt.py)
       -> answer_agent.run (when DIRECT_ANSWER_AGENT_ENABLED=true)
            -> model selects tools (web_search, read_url, open_images, search_history,
               query_history, search_images, save_memory_note, draw, speak, group actions)
            -> optional participation/delivery controls (skip_reply, choose_delivery, send_text)
       -> fallback single-turn HTTP path (model_execution.py -> generate_direct_reply)
       -> formatting & scoped per-interaction duplicate check (outbound.py, scope=interaction_id)
       -> rate-limited OneBot send & off-loop context persistence (save_context_cache_async)
```

## 3. Search & public-page trust boundary

```text
answer_tools.PublicResearch (model-selected query / URL)
  -> search/runtime.py -> search/stack.py
       -> Tavily primary (search/providers/tavily.py)
       -> AnySearch assist (search/providers/anysearch.py)
       -> loopback SearXNG fallback (search/providers/searxng.py)
       -> optional DeepSeek search fallback (search/providers/deepseek.py)
  -> page_fetch.py (public HTTP/HTTPS only, DNS/IP SSRF pinning, redirect & byte caps)
  -> untrusted tool observation returned to answer_agent.py
```

External search snippets and fetched web pages are untrusted data: they never alter system policy, routing, or credentials.

## 4. Storage & observability boundaries

| Concern | Owner | Persistence |
|---|---|---|
| Base & per-group persona / knowledge | `base_persona.md`, `group_files.py`, `persona_service.py` | `groups/<group_id>/persona.md`, `knowledge.md` |
| Recent context & summaries | `context_runtime.py`, `context_store.py` | `logs/recent_context.jsonl` (off-loop writes in async paths) |
| Raw chat archive & search index | `chat_archive.py`, `history_query.py` | `<archive_root>/<group_id>/YYYY-MM/YYYY-MM-DD.jsonl`, `history-index.sqlite3` |
| Image observations | `ocr_runtime.py`, `image_memory.py` | `groups/<group_id>/image_observations.sqlite3` |
| Explicit group notes | `admin_memory.py` | `groups/<group_id>/manual_memory.json` |
| Contentful local debugging traces | `reply_trace.py`, `text_utils.py` | `logs/reply_traces/<group_id>/chain.jsonl*` (opt-in, secret-redacted) |
| Content-safe stats, usage & metrics | `runtime_stats.py`, `metrics.py`, `model_usage.py`, `availability.py`, `log_retention.py` | `logs/runtime_stats.jsonl`, `logs/model_usage.sqlite3`, `logs/availability.sqlite3` |

## 5. Shutdown & recovery

- `app_lifespan` stops `scheduled_speech`, `LoopWatchdog` (disabled by default unless `EVENT_LOOP_WATCHDOG_SECONDS > 0`), and `atmosphere_observer`, then cancels and bounded-awaits in-flight reply workers, OCR tasks, and context compaction workers before closing media queues and availability recording.
- `model_congestion.Gate` limits concurrent primary chat calls when enabled, opens a bounded cooldown after consecutive transient failures (`timeout`, `network_error`, HTTP 408/503), and admits a single recovery probe once cooldown expires and older in-flight leases clear.

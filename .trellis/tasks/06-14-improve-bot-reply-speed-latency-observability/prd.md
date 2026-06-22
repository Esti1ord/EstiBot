# PRD: Improve bot reply speed and latency observability

## Problem

The bot's direct replies can take tens of seconds. Local Prometheus/runtime stats show generation and OCR dominate latency, while OneBot send latency is usually sub-second. The current metrics do not clearly separate CLI vs direct HTTP, primary vs fallback, queue wait, prompt size, or OCR route details.

## Goals

1. Make reply latency bottlenecks visible from `/metrics` without exposing chat content, prompts, URLs, tokens, API env names, OCR text, or model output.
2. Preserve existing behavior while adding low-cardinality labels and histograms for transport/status/queue/prompt/OCR details.
3. Prepare safe observability for follow-up speed optimizations.

## Non-goals for the first implementation slice

- Do not change model provider configuration or secrets.
- Do not change direct/proactive reply semantics yet.
- Do not expose per-user, prompt, text, URL, API key, or provider response data.

## Requirements

- `hermes_call` metrics distinguish CLI/HTTP and primary/fallback using safe low-cardinality labels.
- reply duration metrics include reply status as well as reply type.
- queue wait is exposed as a histogram by intent type.
- prompt render diagnostics expose prompt size/truncation metrics without prompt bodies.
- OCR duration metrics distinguish route/phase-like types where available and keep status low-cardinality.
- Existing `PROMETHEUS_INCLUDE_GROUP_ID_LABEL` behavior remains unchanged.
- Existing tests pass; metrics tests cover new labels and unsafe-label protection.

## Verification

- `./venv/bin/python -m pytest tests/test_metrics_module.py tests/test_runtime_stats_module.py tests/test_prompt_service_module.py -q`
- `./venv/bin/python -m py_compile bridge.py qq_hermes_bridge/*.py`

# Text Generation Call-Path Findings

## Current Behavior

- Primary, fallback, and direct OpenAI-compatible HTTP configurations are all
  complete in the local deployment.
- `run_hermes_raw_result()` and `run_direct_hermes_raw_result()` prefer HTTP when
  configuration is complete.
- Both functions still execute Hermes CLI when HTTP configuration is missing.
- `run_hermes_fallback_result()` also falls back to Hermes CLI when fallback
  HTTP configuration is incomplete.
- Proactive replies, summaries, content analysis, and direct replies converge on
  these shared functions, so enforcing transport there covers the text flows.

## Chosen Boundary

Introduce strict HTTP text transport at the shared primary/fallback execution
boundary. Keep OCR routing independent. No URL, API key name/value, prompt, or
model output is recorded here.

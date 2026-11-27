# Review additional reusable WeiJingBot designs

## Goal
Inspect current public WeiJingBot source and compare against already-adopted QQ Hermes behavior. Identify concrete remaining gaps with source locations, priority, latency tradeoffs and bounded implementation proposals.

## Requirements
- Verify repository revision and distinguish newly changed code from previously unexamined designs.
- Prioritize evidence-aware follow-ups, conversational continuity and memory accuracy.
- Preserve administrator-owned persona and model-decided response length.
- No production edits, provider experiments, private history exports or real QQ test messages in this review.
- Reuse current storage/tool owners; avoid duplicating existing mechanisms.

## Acceptance criteria
- [x] Recommendations cite inspected reference and local implementations.
- [x] Each candidate states practical benefit, cost, limitations and whether already adopted.
- [x] Persist a standalone content-safe research report.

## Baseline
Public fork HEAD matches the previously reviewed revision. The latest local work also preserves native per-answer retrieval status; full source evidence and follow-up query resolution still need inspection.

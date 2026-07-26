# Phase 09: Progressive Local OCR for Background Context

## Phase Goal

Reduce time-to-first-useful image context for non-direct/background group images
by adding one bounded local visible-text update before the unchanged semantic
image result arrives. This phase changes only the background context timing and
source sequence; direct replies, semantic dispatch, payloads, prompts, models,
participation, reply language, and sending remain unchanged.

## Goal Alignment

The active thread goal is OCR/image-recognition latency and reliability. Phase 8
closed semantic payload compression after a frozen negative gate. Production
evidence still shows local OCR at approximately sub-second latency while semantic
recognition takes several seconds and may time out. Extending the already
validated local signal to background context is therefore the nearest disjoint
runtime variable.

Baseline commit:

`dc9005a9c4b7c3e1d5f23afb9f276f94fdeda2a0`.

## Hypothesis

For an eligible background image with visible text, an early local update will
make useful image-derived context available substantially before semantic
completion, while the later semantic result still replaces the local-only view
without duplicate context content or extra provider calls.

## Single Changed Variable

- E0 control: current background path performs semantic recognition and mutates
  recent context once after semantic completion.
- E1 treatment: the first ordered background image additionally runs bounded
  local OCR; a usable non-stale local result mutates recent context early, then
  the unchanged semantic result replaces it.
- Semantic provider count, payload, provider/model/fallback, prompt, cache policy,
  queue/result deadlines, direct route, and final send behavior are fixed.
- No semantic-skip policy is activated.

## Runtime Design

```text
background image event
  -> existing fetch + bounded preprocess
  -> first prepared image only
       -> bounded background-local admission
       -> early local context replacement from base text
       -> unchanged semantic provider task continues
  -> remaining images use unchanged semantic path
  -> semantic aggregate replaces local-only context
```

The feature is controlled by `OCR_LOCAL_CONTEXT_ENABLED` and remains false by
default in source. It reuses the existing OCR context-group allowlist and cannot
broaden group authorization.

## Resource and Ordering Contracts

- Local OCR runs on at most the first ordered background image.
- `OCR_LOCAL_MAX_CONTEXT_TASKS` adds a background-only admission cap layered on
  the existing total local cap. It does not create another engine or enlarge the
  direct cap.
- Semantic recognition for the first image is scheduled before awaiting local
  completion and is awaited exactly once. Local failure never cancels semantic.
- Other image semantic operations retain their existing one-call behavior.
- Background queue age applies to fetch, preprocess, local, and provider stages.
- The local callback checks the existing context result TTL before mutation.
- The final semantic update keeps the existing TTL check.

## Context Replacement and Deduplication

- Every update is rebuilt from the immutable `text_without_ocr` base; local and
  semantic blocks are never appended to one another.
- If the target message is absent, expired, or already has the exact enriched
  text, no context write or persistence call occurs.
- A later successful semantic result may replace local-only context. Empty/error
  semantic results preserve the earlier local signal rather than deleting it.
- No already-sent reply is changed.

## Privacy, Safety, Observability, and Rollback

- Image bytes and OCR/provider text remain transient and are not added to logs,
  metrics, admin, research, or persistent OCR artifacts.
- New observability exposes only fixed update states, first-image boolean,
  semantic-scheduled boolean, bounded result/latency buckets, and background
  admission counts.
- No group/user/message IDs are exported by the new aggregate.
- Immediate rollback: `OCR_LOCAL_CONTEXT_ENABLED=false`.
- Source rollback reverts only the Phase-9 implementation checkpoint.
- Existing `OCR_LOCAL_ENABLED=false` remains the broader local-engine rollback.

## Frozen Acceptance Gate

1. Disabled E0 is behaviorally identical and makes zero background local calls.
2. E1 updates context from a usable local result before a blocked semantic task
   completes.
3. Semantic provider dispatch remains exactly once per eligible image.
4. Multiple images run local OCR only for the first ordered image.
5. Local empty/error/stale/callback failure is fail-open to semantic completion.
6. Final semantic content replaces local-only content and never appends duplicate
   OCR blocks.
7. Exact duplicate enrichment performs no second mutation/persistence write.
8. Background local admission is independently bounded and stale-aware.
9. Runtime stats, metrics, admin, logs, and research expose no content or IDs.
10. Direct OCR tests and Phase-5 semantic-skip Shadow remain unchanged.
11. A controlled invented no-OneBot smoke proves early local update ordering,
    one semantic call, final replacement, zero send, and zero persistence.
12. Service health and rollback checks pass after deployment.

## Tests and Commands

Planned focused tests:

- `tests/test_ocr_scheduler_module.py`;
- `tests/test_bridge_ocr.py`;
- `tests/test_runtime_stats_module.py`;
- `tests/test_metrics_module.py`;
- `tests/test_admin_routes.py`.

Verification will include compilation, focused and adjacent suites, proportional
full-suite verification, `git diff --check`, a no-OneBot smoke, service restart,
health, and fixed aggregate inspection.

## Known Limitations

- RapidOCR visible text is not a substitute for scene/meme understanding.
- With one shared engine and total local cap, a currently running background
  inference can still occupy the engine briefly; the phase bounds admission but
  does not introduce preemption or a second engine.
- The early signal helps only messages still present in the bounded recent
  context and only configured OCR context groups.
- This phase does not reduce semantic provider cost.

## Stop Rule and Next Gate

If the implementation duplicates provider calls, appends local and semantic text,
leaks content, changes direct/send behavior, or cannot keep background admission
bounded, do not deploy E1. After a passing checkpoint, the next phase must use a
different single variable and may not reopen semantic payload compression.

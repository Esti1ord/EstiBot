# Official DeepSeek low-priority search

Date: 2026-11-18. Baseline/rollback source: `06b3fc9`.

## Goal and scope

The user requested deploying official DeepSeek web search at lower priority.
The existing native `web_search` tool only called Tavily even though AnySearch
and local SearXNG were configured. Add transport recovery to that same tool:
Tavily -> AnySearch -> SearXNG -> official DeepSeek. Stop as soon as one source
returns usable nonempty evidence. The answering model retains ownership of the
query, whether to search again, page selection and final answer. No extra model,
query rewrite, keyword veto, relevance threshold or automatic answer generation.
Legacy typed-plan orchestration and proactive/private switches remain unchanged.

## Official interface verification

Read the official Search API reference and Search & Fetch guide on this date.
The standalone Search API is independent of chat completions and accepts the
existing official bearer credential. Request fields used: `query`, `count`,
`need_content=false`. Results contain title, URL, snippet, summary, publication
date and optional ranking metadata. Use the longer summary as evidence and
preserve the existing safe URL/date/deduplication normalization. No additional
original question or conversation transcript is supplied.

The documented query maximum is 128 Unicode characters. A longer model-selected
query remains unchanged for earlier sources; DeepSeek rejects it locally with
`query_too_long` rather than silently losing search operators or terms.

Official documented Search API price: USD 0.75 per 1,000 successful nonempty
requests. Failures, empty results and timeouts are not charged according to the
guide. Result count does not change the request price. This is the standalone
API price; server-side model web tools use different billing. No actual billed
amount was observed, and route-attempt metrics are not billable-call counts.

## Implementation and boundaries

- Optional `SearchConfig.deepseek`, with three `WEB_SEARCH_DEEPSEEK_*` settings
  for provider, endpoint and key environment-variable name. No new secret copy.
- New provider validates the fixed official credential destination, rereads the
  key per call, disables redirects and environment proxies, and maps errors to
  existing authentication/quota/rate/timeout/transport classes. HTTP 402 means
  insufficient balance. Existing per-route cache and circuit wrappers are reused.
- Native search tries each configured source once, only after failure/empty
  results. The caller deadline (normally up to 22 seconds) is shared; primary
  keeps its configured per-source cap (currently 8 seconds), then backups share
  the remaining allowance with that same cap. No budget or retry-count increase
  outside this tool. Cancellation starts no further source. An already running
  synchronous HTTP call can finish after its async wait expires, bounded by the
  existing HTTP timeouts; its late result cannot start another search or send.
- AnySearch and SearXNG now preserve model-authorized native query terms, like
  Tavily; legacy query normalization remains unchanged.
- New DeepSeek stage counts/outcomes are carried through immutable contracts,
  cache/circuit validation, safe events and metrics. They do not count toward
  Tavily basic-credit attempts. Admin/preflight distinguish configuration,
  readiness, observed health and circuit state. No passive content logging.
- No new history storage, cross-group transfer, QQ test message, proactive
  speech, private speech, chat-model or image-model change.

## Validation

Run with the repository SQLite runtime library preloaded:

```sh
LD_PRELOAD="$PWD/deploy/sqlite/.runtime/libsqlite3.so.0" venv/bin/python -m pytest -q \
  tests/test_search*.py tests/test_tavily*.py tests/test_anysearch*.py \
  tests/test_searxng*.py tests/test_deepseek_search.py \
  tests/test_runtime_stats_module.py tests/test_metrics_module.py
```

Result: **695 passed**. One earlier run had 612 passes and one preflight failure
because its fixed three-role assertion predated the new optional fourth role;
the assertion now covers the disabled optional role explicitly.

Tests cover source order, early success, empty responses, auth/quota/rate/status
errors, timeout allocation, cancellation, disabled/exhausted calls, malformed
payloads, destination/redirect protection, public result URLs, native versus
legacy query handling, credential rotation/revocation, readiness and metrics.

Two controlled public-topic live checks, no group data or QQ output:

1. Raw official API: HTTP 200, three results, 1.239 seconds.
2. Real adapter/cache/circuit/native runtime; earlier sources mocked unavailable:
   DeepSeek succeeded with five results in 1.174 seconds and health `available`.

These are availability smokes, not a latency distribution or search-quality
benchmark. Typical successful Tavily calls add zero DeepSeek requests.

## Rollback and follow-up

Clear the three `WEB_SEARCH_DEEPSEEK_*` values and restart `qq-bot` to remove the
new last route. Revert the scoped implementation commit to restore primary-only
native routing. Deployment backs up the prior private environment; do not commit
it. NapCat requires no restart. Monitor ordinary stage outcomes and timeout rates
before considering any priority or budget change.

## Activation

Implementation commit: `8eb89bd`.

Enabled the optional official route using the already configured official
DeepSeek credential reference after all relevant runtime, drawing, voice and
OCR queues were idle. Backed up the private environment with mode 0600 and
restarted only `qq-bot`; NapCat was left running.

Post-restart verification: health HTTP 200, connection online confirmed,
heartbeat not stale, search enabled/available, four configured/ready routes,
DeepSeek circuit closed, and zero startup error records. Observed provider
health is initially `unknown` after restart until natural traffic uses a source;
readiness is not represented as proof of a live request. The separate real
adapter smoke above establishes connectivity without sending a QQ message.

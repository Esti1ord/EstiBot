# Tavily Search API integration research

## Official contract

Sources:

- <https://docs.tavily.com/documentation/api-reference/endpoint/search.md>
- <https://docs.tavily.com/documentation/best-practices/best-practices-search.md>

Tavily Search uses `POST https://api.tavily.com/search` with Bearer
authentication and a JSON body. Relevant request fields are:

- `query`: required search query.
- `search_depth`: `basic`, `advanced`, `fast`, or `ultra-fast`.
- `max_results`: 0–20.
- `topic`: `general`, `news`, or `finance`.
- `include_answer`: optional Tavily-generated answer.
- `include_raw_content`: optional cleaned page content.
- `include_images`: optional image results.
- `auto_parameters`: may promote depth and cost automatically.

The response contains `results`, whose entries include `title`, `url`,
`content`, and `score`. News results may include publication-date metadata.
Top-level `answer`, `query`, `request_id`, usage, and response-time data are not
needed by the bridge.

## Cost and latency

Official documentation states that `basic`, `fast`, and `ultra-fast` cost one
credit per request, while `advanced` costs two. The bridge can issue up to four
complementary SearchPlan queries, so enabling `advanced` by default could consume
eight credits for one user question. `auto_parameters` may also choose advanced
depth, so it should remain disabled for predictable cost.

## Repository constraints

- Search is owned by qq-hermes and must remain independent of Hermes.
- Queries are sanitized before transport and must never enter logs or metrics.
- API keys are read at call time from an environment variable name; values are
  never represented in configuration objects or diagnostics.
- Provider partial failure must preserve usable evidence from other routes.
- Provider answer synthesis and raw content would duplicate bridge-owned evidence
  assessment/page fetching and widen the untrusted prompt boundary.
- Current-event SearchPlans should map to Tavily's `news` topic; general plans map
  to `general`.

## Approaches considered

### A. Secondary evidence provider with basic depth (selected)

Fan each sanitized SearchPlan query out to local SearXNG and Tavily. Request only
ranked results with `search_depth=basic`, `include_answer=false`,
`include_raw_content=false`, and `include_images=false`.

Pros: broader AI-oriented recall, existing dedupe/ranking/evidence gates remain
authoritative, and SearXNG survives Tavily failure.

Cons: up to four Tavily credits for a four-query plan.

### B. Replace SearXNG with Tavily

Simpler topology but creates a paid external single point of failure and removes
the locally controlled fallback.

### C. Use Tavily advanced answers/raw content

Potentially richer evidence, but doubles search credits, increases latency, and
duplicates bridge-owned answer generation and bounded page fetching.

## Error mapping

- Missing local key: `missing_api_key` without a network request.
- HTTP 401: `authentication_required`.
- HTTP 429: `rate_limited`.
- Tavily quota statuses 432/433: `quota_exceeded`.
- Other non-2xx: `http_status`.
- Timeout/transport/JSON/shape failures use existing fixed safe categories.


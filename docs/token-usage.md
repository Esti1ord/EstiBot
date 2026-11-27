# Token, cache and cost accounting

Accounting runs at the shared HTTP request boundary, without additional provider
requests. Every actual text/vision attempt is recorded once, including fallbacks,
timeouts, cancellation, bad HTTP statuses and malformed JSON. Local configuration
failures before a POST are not counted as requests. A valid HTTP response can
still fail generation validation; the request ledger measures HTTP outcomes,
while existing reply diagnostics measure generation outcomes.

## Viewing usage

Open the existing `/admin` page and use **用量与费用**. Usage loads on entry;
**刷新用量** refreshes it manually. Automatic refresh updates usage at most once
per minute while the page is visible; reply records are read only on request.
The selector provides 1 hour, 24 hours, 7 days and 30 days. This is a project-wide
accounting view, independent of the selected group.

The same existing admin access control protects:

```text
GET /admin/model-usage?hours=24
```

Valid windows are 1 through 8784 hours. Results include:

- Actual attempts, failed HTTP/transport attempts and missing-usage counts.
- Provider-reported input/output tokens, and cached input where available.
- Cache-stat coverage and a token-weighted hit ratio for known-cache requests.
- Token/cost breakdowns by purpose and hashed endpoint/model route.
- Separate reported and estimated cost totals for each currency.
- Estimated uncached-input, cached-input and output cost components.
- Price configuration/status coverage, ledger errors and the first recorded time.

Reasoning tokens are an output subset, not an additional output charge. Unknown
cache fields do not mean a miss: those requests are excluded from the hit-ratio
denominator. Known zero hits are included. Missing usage is never reconstructed
from character counts. A timeout can be billed, so an unknown timeout is not
represented as a free request. No historical cache statistics can be recovered
from older logs that omitted them; recording starts when this feature is deployed.

## Prices and their limits

Provider-reported `usage.cost` is retained separately, with an explicit currency
when reported. Missing currencies remain `unknown`; currencies are never summed.
Reported and estimated totals must not be added together.

For the exact official DeepSeek `/v1` endpoint, default estimates use verified
**2026-10-14 peak-price upper bounds** in USD per million tokens:

| Model | Uncached input | Cached input | Output |
| --- | ---: | ---: | ---: |
| deepseek-flash and documented legacy flash aliases | 0.30 | 0.006 | 1.20 |
| deepseek-v4-pro | 1.32 | 0.044 | 3.96 |

Source: <https://api-docs.deepseek.com/quick_start/pricing>.
The official page lists half-price off-peak periods, including weekends and
Chinese public holidays. This implementation deliberately labels its fixed peak
snapshot as `official_peak_upper_bound`; it does not implement a holiday calendar
or claim to reconstruct actual account deductions, discounts or grants. Prices
can change. Recheck the snapshot before relying on long-term estimates.

Other routes remain unpriced unless explicitly configured. An official model
name on a relay does not inherit official prices. When the response reports a
served model, accounting uses it rather than a requested routing alias. Both
route hashes are retained in individual ledger events.

Example local `.env` configuration, using **example values only**:

```dotenv
MODEL_USAGE_ENABLED=true
MODEL_USAGE_PRICING_JSON=[{"base_url":"https://provider.example/v1","model":"served-model","currency":"USD","input_per_million":1,"cached_input_per_million":0.1,"output_per_million":2}]
```

Rates must match the actual endpoint and served model. Restart the service after
editing `.env`. An empty array retains the default official snapshot. Configured
rates override defaults. Missing counts/cache splits produce an explicit missing
estimate when needed; invalid cache splits never produce a fictitious discount.

For known input `P`, cached input `H`, output `O` and per-million rates `I/C/T`:

```text
uncached input cost = (P - H) * I / 1,000,000
cached input cost   = H * C / 1,000,000
output cost         = O * T / 1,000,000
estimate            = sum of these three components
```

`billing_complete` describes estimate coverage of the observed requests, not a
verified invoice. The view displays cost-observation counts beside amounts.

## Storage and integration

- `qq_hermes_bridge/model_usage.py` owns normalization, prices and accounting.
- `logs/model_usage.sqlite3` stores content-free per-attempt facts across restarts.
  It never stores prompt bodies, responses, credentials, chat or image content.
- `model_usage` runtime-stat events contain only whitelisted counts, costs,
  currencies, fixed labels and module-minted route hashes.
- Prometheus exports `qq_hermes_model_usage_requests_total`,
  `qq_hermes_model_usage_tokens_total`,
  `qq_hermes_model_usage_cache_observations_total`, and separate estimated/reported
  cost counters. Metrics restart with the process; use the ledger for history.
- Native reply diagnostics retain the normalized usage fields as well.
- `MODEL_USAGE_ENABLED=false` disables persistent accounting and its runtime-stat
  observer. Accounting never changes prompts, limits, tool choices or retries.
- Ledger/observer errors fail open and increment observation errors. A request
  must not be repeated merely because accounting failed.

The SQLite rows retain the rates used at observation time; editing prices does
not rewrite prior estimates. Text editing, background extraction, summaries,
ordinary OCR and selected deep-image reading are individually attributable.

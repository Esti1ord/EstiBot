# Operational dashboard

Open `/admin` on the running bridge. Existing loopback/token access control
applies. The page uses local HTML, CSS and JavaScript without external assets.

The system facts show whether direct replies are finalized by the answering
model or by the explicitly enabled optional editor. This uses the existing
effective editor status, not an extra provider probe. If editing is configured
but unavailable, the label states that the main model is used. The state API
reports character-cap activity from the effective cap, independently of editing.

The main view contains:

- QQ connection, sent replies, active/queued responses and estimated cost.
- API sources and models for the selected group's primary/direct/backup text
  routes and image routes, with observed availability, success rates, average
  and P95 latency, recent HTTP results and consecutive failures.
- Durable online/offline intervals, current-state duration, observed online rate,
  total offline time and unknown time. Select 1 hour, 24 hours, 7 days or 30 days;
  the table defaults to outages/unknown intervals and can show online intervals.
- Project-wide usage by purpose, input/output tokens, cache hit rate and coverage,
  request failures and missing usage. Currency totals remain separate. Detailed
  billing components, reported amounts and coverage are collapsed by default.
- Group-selected reply records, loaded with **读取记录**. The default filter
  shows replies, failures and in-progress records from the latest 50 retained
  records; **全部记录** also includes ignored messages and silence decisions.
  Selecting a record shows question, prepared response, duration and stage groups.
  Original diagnostics remain available inside nested expandable sections.
- A collapsed group/system section with capability switches, current/backup
  models, one consolidated group table and the existing add-group action.

Disabled proactive scoring, implementation worker/provider details, duplicate
group summaries and the default raw-JSON usage dump no longer occupy the main
view. Backend admin endpoints remain available.

## Refresh and periods

State loads on entry and every five seconds when automatic refresh is enabled
and the tab is visible. Usage loads on entry and no more frequently than every
minute during automatic refresh. Window changes refresh usage immediately.
Reply records and their content never auto-poll. Manual refresh remains available.
Stale requests are aborted when switching groups/windows; failed requests retain
the last successful data and show an error. A failed window switch explicitly
labels the retained window.

Sent-reply counters include commands and reset at process restart. Error totals
are cumulative since startup, not evidence that an error is currently active.
Usage is stored across restarts, starting when accounting was enabled; selecting
30 days does not reconstruct earlier unrecorded calls. Cache hit rate uses only
requests with cache information. Unknown amounts are not displayed as zero.
Estimates and provider-reported amounts remain separate; neither constitutes
an account invoice. See [token-usage.md](token-usage.md).

QQ status reads the existing reverse-WebSocket connection and heartbeat snapshot.
It is an observed transport state, not a fresh login probe. Loading or refreshing
the dashboard makes no provider requests, sends no chat messages and changes no
model inputs or answering decisions.

## Online and offline history

`AVAILABILITY_ENABLED=true` (default) enables a lifespan-owned monitor writing
`logs/availability.sqlite3`. It runs even when no dashboard is open. Authenticated
`GET /admin/availability?hours=24` reads the ledger only; accepted windows are
1–8784 hours. State and availability reports refresh every five seconds while
the page is visible. No active QQ login checks or model requests are added.

- A connected socket awaiting its first boolean QQ status is **unknown**, rather
  than a reported QQ logout. A confirmed online heartbeat means online; an
  explicit offline heartbeat or a disconnected socket means offline. If no
  first heartbeat arrives before the timeout, that also becomes offline.
- An online heartbeat becomes stale after 90 seconds or three announced
  heartbeat intervals, whichever is longer. The five-second sampler detects
  stale status; transport connect/status/disconnect events record transitions
  immediately. These are observed connection times, not proof of the exact
  instant QQ's servers became unreachable. Model timeouts do not count as QQ
  outages.
- A graceful bridge stop begins an offline interval. After an abrupt process
  exit/power loss, startup closes the previous interval at the last durable
  observation and records the gap as **unknown**. A gap over 15 seconds between
  observations is treated the same way, including laptop suspend. Checkpoints
  normally occur every five seconds. Unknown time is excluded from the online
  rate; monitoring coverage shows its share of the selected period.
- Only periods since the feature was first enabled are included. No earlier
  outage history is fabricated. Summary durations are clipped to the selected
  range; table rows retain the actual interval start/end and full duration.
  At most 50 recent intervals are returned; a truncation note makes clear that
  the totals still include the entire selected period.

The database contains timestamps and fixed state/reason labels only. Read/write
failures cannot interrupt message handling; the dashboard reports unavailable
storage or cumulative recording errors. Setting `AVAILABILITY_ENABLED=false`
and restarting only the bridge stops monitoring without deleting the ledger.
Shared pytest configuration disables it; focused tests use temporary storage.

## API sources and availability

`GET /admin/api-status?group_id=...` uses the existing admin access control and
reads the existing usage ledger. It runs after each state refresh, every five
seconds while automatic refresh and page visibility are enabled. Changing groups
aborts pending requests and clears the previous group's API view. A failed refresh
keeps the last successfully loaded table, marks refresh failure explicitly and
does not claim that the API is currently available. Failure of the preceding
runtime-state refresh also invalidates the API card and aborts pending API reads.

The current text source is the effective direct-answer route when overridden,
otherwise the selected group's primary route. The table also lists configured
backup and image routes. Recognized official endpoints receive friendly source
names; local and other endpoints use generic labels. Optional short names in
`PRIMARY_MODEL_SOURCE_LABEL`, `DIRECT_MODEL_SOURCE_LABEL`,
`VICE_MODEL_SOURCE_LABEL`, `PRIMARY_IMAGE_MODEL_SOURCE_LABEL` and
`VICE_IMAGE_MODEL_SOURCE_LABEL` identify custom services. Labels are sanitized;
URLs, credential variable names and secret values are never returned.
The backup row also exposes `native_fallback_supported`: native tool answering
permits only official DeepSeek fallback destinations. A different backup is
explicitly marked as ordinary-text-only; this field does not change routing.

Availability is based on the most recent actual call within five minutes:

- **Available** requires HTTP success and a result usable by the calling
  transport. Plain text and image clients require readable text; tool-only
  output is insufficient. Native sessions use their actual turn parser, including
  tool-call shape, count, uniqueness and size checks. Valid native function calls
  can therefore count as successes without answer text. This does not certify
  later tool execution or final answer correctness.
- **Recent call failed** covers connection failures, timeout, HTTP errors,
  malformed JSON/response structure and unusable output for that client.
  An HTTP 200 containing only reasoning is a failure for this monitor.
- **Awaiting verification** covers no recent evidence, older ledger entries
  without answer-presence evidence and caller cancellation. After five minutes
  the last observation is explicitly stale. Data older than the fifteen-minute
  reporting window is not included.
- **Not configured**, **disabled** and unavailable monitoring storage are
  distinguished from provider failures. Having credentials is not availability.

Success rates cover classified attempts in the last fifteen minutes; unclassified
older entries and cancelled calls are excluded from the ratio and remain part of
the request count. Latency covers attempts for which elapsed time was recorded,
including failed attempts. P95 uses the nearest-rank percentile. The totals count
each endpoint/model route once even if several roles use it. Route matching uses
the requested model, so upstream model aliases do not make observations disappear.
Switching a route does not carry over observations from its previous endpoint or
model. Calls from all groups sharing that route contribute to operational metrics.

The ledger persists timestamps, fixed status labels, HTTP codes, durations and
opaque route identifiers, never prompts, replies, errors or tool arguments.
Transport failure/cancellation is recorded once without introducing retries.
Refreshing this view makes no provider requests and does not generate billable
probe traffic. It reports recent observations, not an active reachability check.

Regression coverage is in `tests/test_api_status.py`, `tests/test_model_usage.py`
and `tests/test_admin_routes.py`. The browser check covers sources, failure and
stale states, refresh failure, switching-group races, hostile HTML and a narrow
viewport using synthetic responses only.

## Assets and verification

`admin_view.py` reads the sibling `admin_dashboard.html` asset at import; deploying
UI changes requires both files and a bridge restart. The page supports narrow
screens through responsive cards and horizontally scrollable tables. Chat text
and diagnostics use DOM text nodes so HTML-looking messages remain literal text.

Server and integration regression coverage lives in `tests/test_admin_routes.py`
and `tests/test_reply_trace.py`. The 2026-10-14 browser check used synthetic state,
usage and trace responses, including hostile HTML, request races, empty/unknown
costs, refresh failures and a 390-pixel viewport; it made no production chat or
model requests.

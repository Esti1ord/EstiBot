# Routine maintenance inspection — 2026-11-19

Inspection window: approximately 09:12–09:16 Asia/Shanghai.
Scope: existing runtime health, recent failures, provider balance, retention and
local resource/database checks. No code, model route or timeout changes; no
service restart, QR refresh, unsolicited QQ message or paid synthetic probe.

## Healthy components

- Bridge health HTTP 200; user service active, running since the previous day,
  with zero automatic restarts reported by systemd.
- NapCat connected, account online confirmed, fresh heartbeat and zero pending
  RPCs/event errors at initial inspection. Login had recovered before this task.
- SearXNG container healthy. Search primary has observed successful calls; all
  four routes are configured/ready. Unused backup health remains unknown, not
  independently verified by this inspection.
- No initial chat, drawing, voice or OCR task backlog. A final snapshot contained
  one active direct worker and zero queued messages: new ordinary work, not
  evidence of a stuck queue. Proactive/private speech remain disabled.
- Root filesystem 50% used with approximately 88 GiB available. Approximately
  21 GiB RAM available. Swap occupancy is 5.3 GiB; occupancy alone is not evidence
  of current memory pressure. Operational log directory approximately 137 MiB.
- Availability and model-usage SQLite databases both passed read-only
  `PRAGMA quick_check`. The configured SQLite runtime loads version 3.51.3.
- Official DeepSeek balance API reports available, CNY 49.27 at inspection.
  The previous insufficient-balance condition has recovered; recent actual
  fallback requests succeeded.

## Issues observed

### Primary chat latency

The first three real direct model calls after this morning's login all reached
the existing 15-second primary deadline. Seven following fallback model rounds
succeeded in approximately 2.9–4.0 seconds. This still adds primary wait time and
routes paid work to official DeepSeek. Readiness must not be interpreted as
normal latency for full-context tool sessions.

The 24-hour window initially inspected contained 89 primary chat timeouts,
109 successful primary rounds and four primary HTTP 500 responses. It also
contained 239 successful fallback rounds, three fallback timeouts and five
HTTP 402 responses from the previous balance incident. Counts describe model
rounds, not distinct user requests.

The existing 503/network/timeout-only fallback predicate still excludes 402.
This is unchanged and remains a known risk if official balance runs out again.

### Isolated message delivery failure

At 09:10:05 one send failed with OneBot retcode 1200 after approximately
10.002 seconds. The aggregate record does not retain enough provider detail to
establish a more specific cause. The `send_group_msg_rate_limited` event name
belongs to the send wrapper and does not prove upstream rate limiting or an
account ban. Subsequent direct replies completed successfully at 09:11:30 and
09:13:20; there is no evidence of a continuing send outage in this inspection.

### Background memory and auxiliary work

Today's memory organization recorded 50 provider attempts: 33 succeeded and
17 timed out. Aggregate coordinator counters include 27 stored results, three
complete and three partial outcomes, plus four validation/commit errors
(two invalid-predicate and two invalid-schema-or-commit counts). The coordinator
is running but has no active job; this is partial processing, not a current hang.
No claim is made that timed-out/invalid items were stored.

The inspected 24 hours also include auxiliary extraction/summary transport,
HTTP and malformed-response failures. These require separate scoped diagnosis
if tuning is requested; this inspection did not change the extraction model,
validation behavior or budget.

## Maintenance executed

- Checked `qq-hermes-log-retention.service`: successful 00:05 execution,
  exit status 0; next scheduled run at 00:05 the following day.
- Ran `venv/bin/python scripts/maintain-logs.py` with the existing 15-day policy:
  3,033 entries scanned, zero expired, zero newly archived, zero archives deleted.
- Preserved credentials, private data, login session, runtime settings and
  unrelated workspace edits. No need to restart a healthy transport or clear
  caches/databases during this inspection.

## Recommended next work

1. Address persistent full-context primary latency and paid-fallback frequency.
2. Add an explicitly agreed policy for moving past unavailable/quota-exhausted
   fallback routes, including the already diagnosed HTTP 402 gap.
3. Diagnose memory-organization timeouts and the four rejected/failed commits
   independently; preserve successful stored results and validation boundaries.

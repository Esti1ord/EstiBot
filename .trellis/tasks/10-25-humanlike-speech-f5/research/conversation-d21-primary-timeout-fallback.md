# D21 — History-based direct-primary timeout failover

## Goal and baseline

The user requested rapid timeout-based fallback in addition to HTTP 503.
Baseline: `bfa5763`, deployed and recorded in `50de2b9`. A natural answer waited
39.86 seconds for a successful primary round, then 0.28 seconds for a 503 and
4.20 seconds for a successful backup response. Another primary call reached its
60-second timeout without failover under the earlier 503-only policy.

## Evidence and selection

Read only the existing model-usage ledger, filtering successful direct-answer
primary calls on the current primary route within a rolling seven-day window.
The retained final aggregate contains 1,911 calls: median 1.937 seconds, p95 2.991,
p99 5.166; 18 exceeded six seconds. The pre-incident subset contains 1,886 calls:
median 1.934, p95 2.909, p99 3.984; six exceeded six seconds. Quantiles use the
nearest-rank method. The first exploratory snapshot had 1,932 calls; older rows
aged out of the rolling window before the retained snapshot. No samples were
excluded on latency grounds. No raw group/chat/prompt data is retained here.

Select six seconds: roughly two seconds beyond the pre-incident p99, and less
than one second beyond the p99 including the incident. This limits degradation
without treating the incident's long tail as normal. About 0.94% of historical
successful calls would cross this cap; that is a retrospective projection, not
a measured new failure rate. Six natural backup calls took 4.20–7.74 seconds,
which supports retaining a separate, longer backup allowance.

## Implementation and boundaries

Add `DIRECT_PRIMARY_TIMEOUT_SECONDS` (default zero, deployed six) to the canonical
routing config. It both caps direct primary HTTP calls when a distinct backup is
ready and permits direct `timeout` failover alongside 503. Ordinary synchronous
and native tool-answer paths use the same cap owner. Native parent/worker calls
share existing budgets and pin the current answer to the backup after failover;
new answers start from primary. The existing total HTTP deadline cancels the
primary before the backup starts. Keep the backup's 60-second call allowance,
limited by the remaining overall budget; no extra rounds or attempts are added.

Background memory/summaries, OCR and standalone compression deadlines remain
unchanged. Credentials, model/provider choices, group separation, deletion checks,
private/proactive switches and controller enrollment remain unchanged. Cancellation
stops local waiting; it does not guarantee cancellation of supplier-side work or
charges. Healthy but unusually slow primary calls may now use the backup.

## Verification and rollback

309 targeted tests passed with zero failures/errors/skips (pytest exit zero).
The retained invocation covers timeout/503 policy, actual HTTP cancellation with
a scaled deadline, session/tool continuity, per-request reset, unavailable and
identical backups, separate primary/backup budgets, subagent ledger, configuration,
admin state, failure notices and context isolation. Compilation and diff checks
passed. No external provider or QQ messages were sent by the tests. This is not
a full-suite or long-term production reliability claim.

Rollback: set `DIRECT_PRIMARY_TIMEOUT_SECONDS=0` and restart to restore the
previous 503-only policy. Disable the existing fallback switch to stop all backup
use. Private configuration is backed up locally with restrictive permissions.
Implementation commit: `1fa8f4e`.

## Follow-up

Observe natural primary timeout duration, successful backup completion and costs.
No automatic threshold adjustment or global provider cooldown is introduced.

## Deployment checkpoint

Restarted the existing service at 18:07:24 CST on 2026-11-03 after confirming no
queued or inflight replies. Three samples at 18:07:43, 18:07:53 and 18:08:04
confirmed healthy endpoints, online QQ with fresh heartbeat, zero automatic
restarts, backup enabled, `http_503_or_timeout` and a six-second primary cap.
The backup remains the selected custom-provider model; the single enrolled
context-stage group and disabled private/proactive switches are unchanged.
Only the primary-cap setting changed in private configuration. No startup
traceback/watchdog/restart markers or natural direct calls occurred in this
short verification window; live timeout failover still awaits natural traffic.

A concurrent, unrelated voice-delivery branch edit changed the working runtime
fingerprint after the 309-test run. It was preserved and excluded from this
commit. A new verification invocation on the current workspace passed all 50
focused timeout/503/subagent-runtime tests with zero failures/errors/skips.
This does not claim validation or ownership of the separate voice changes.

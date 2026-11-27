# Operational API source and availability monitor

## Goal, baseline and scope

After confirming that the new DeepSeek proxy worked, the user requested API
monitoring in the existing dashboard, including the current source and whether
it is usable. The previous dashboard showed configured model names and key
readiness, plus cumulative usage. Configuration readiness was not evidence of
successful inference.

This change adds a passive operational view. It does not change provider routing,
prompts, model parameters, retries, group capabilities, memory or QQ delivery.
There is no active probe, new background worker, additional model request or new
database. The existing usage ledger remains the observation owner.

## Implementation and boundaries

1. Actual text/vision requests record duration, HTTP status and a fixed
   `valid|empty|invalid` response-presence category. Only the category is retained;
   response bodies and tool arguments are transient and not persisted.
2. The usage owner reads the most recent fifteen minutes by requested route
   identity. It reports successes/failures, latency coverage, mean and nearest-rank
   P95 duration, last results, recent success/failure times and consecutive failures.
3. Runtime configuration resolves primary/direct/backup and image routes for the
   selected group. Display source names are safe configurable labels or known
   official-provider names; the endpoint and credential identity remain hidden.
4. The authenticated, read-only admin endpoint combines configuration and
   observations. Configuration readiness never creates a green availability state.
   A successful recent usable response is available; the newest failure is failed;
   observations older than five minutes, cancellation, missing evidence or failed
   monitoring storage are awaiting verification. Older records lacking presence
   evidence are not retroactively promoted to successes.
5. The existing page displays a source/status summary and route table. Refreshes
   follow state loading. Changing groups aborts old requests; request failure keeps
   retained data with an explicit warning. DOM text nodes handle all labels.

The summary deduplicates shared routes. Ratios exclude unclassified/cancelled
attempts; durations include failed attempts if measured. Shared endpoint/model
operational metrics aggregate all groups using that same route, without recording
or exporting conversation content or group identities in the ledger.

## Verification and limits

Focused regressions cover success/failure/recovery, state expiry, configuration,
HTTP 200 empty answers, valid function calls, alias matching, persistent restart,
old/corrupt/disabled ledgers, single-call transport recording, status/latency
coverage, access control and the absence of provider requests on admin reads.
Browser validation uses synthetic endpoints and covers source labels, ratios,
latency, rate limiting, stale/failed refreshes, group-change races, hostile HTML,
desktop layout and a 390-pixel viewport. It sends no QQ or model requests.

Final focused run: 243 passed in 12.57 seconds, including API/usage/admin, both
text transports, thinking overrides, runtime-stat/metrics and vision tests.
JavaScript syntax, Python compilation, shell syntax and whitespace checks passed.
The required offline search and feedback evaluators passed, and both participation
evaluators completed with no failures or external calls.

The full suite was interrupted after repeated failures to inspect their origins:
1906 passed, 35 failed and one skipped at interruption. Failures involved existing
history attribution, prompt/profile/session/group expectations and locked research
fixtures. Six representative failing cases were rerun against in-memory copies
of the affected modules with only this API-monitor patch removed; all six failed
again in 1.17 seconds. Live sources were not replaced during that comparison.
This is evidence of pre-existing failures in those sampled cases, not a claim
that the entire suite passed or that every remaining failure was individually
audited. Those unrelated functions and frozen research artifacts were not changed.

Availability is recent evidence, not a continuous reachability guarantee. A
provider can fail after its last success; idle routes become unverified. Metrics
start receiving duration/presence fields only after deployment. The newest result
is not a claim that all requests in the reporting window succeeded.

## Deployment and rollback

The HTML asset and Python modules require a bridge restart. The existing proxy
service and model configuration remain in place. Deployment names the current
primary source through a nonsecret label. Reverting this change and restarting
removes the panel; added scalar fields in existing ledger records are compatible
with the previous reader. No private configuration, conversation data or keys
belong in this document. No unrelated working-tree changes are committed.

Live verification after deployment: the bridge and proxy services were active,
the bot health, dashboard and API monitor returned HTTP 200, and the actual
primary source/model matched the intended OpenCode relay. Recent real primary
and image requests were classified as available; unused fallback/deep-image
routes were unverified. Recorded mean primary latency was approximately 1.69
seconds at that snapshot. The response contained no endpoint URLs or credential
variable names. These reads did not send chat messages or inference probes.

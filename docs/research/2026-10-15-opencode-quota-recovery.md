# OpenCode anonymous quota incident and temporary recovery

## Evidence and scope

The user reported persistent OpenCode failures in the API dashboard. This was
an actual upstream failure, not a dashboard classification error. In the
initial fifteen-minute observation window, the free route recorded 64 failed
requests and its configured official fallback recorded 64 usable successes.
Gateway attempts periodically returned HTTP 429; requests during its anonymous
pool cooldown returned local HTTP 502 with no usable anonymous node.

A bounded invented request using the release's upstream request format returned
HTTP 429, `FreeUsageLimitError`, and `Retry-After: 40516` (about eleven hours).
That header is a retry instruction, not a guarantee of future availability.
The deployment has no authenticated Zen or Go keys. Restarting the gateway does
not replenish its anonymous allowance. Release v1.4.0 is already the latest
release checked during this incident.

The gateway's health endpoint remained ready while degraded: its model catalog
was stale and the general proxy transport was healthy. Neither readiness nor a
healthy transport proves that anonymous generation has available quota.

## Temporary operational change

Swap the existing primary and fallback text route configuration, including their
credential references and dashboard source labels. The already working official
`deepseek-v4-pro` route is now primary. The anonymous free route is retained as
the ordinary-text fallback; its historical failed observations remain visible.
This avoids a known failed request before every successful official call.
It uses the same paid route that was already handling failures. Native answering
still restricts fallback destinations to official DeepSeek, so the anonymous
fallback does not recover native answering if the official primary also fails.

No application source, prompts, group scope, memory features, image routing,
private/proactive switches, quota accounting, or gateway retry policy changed.
Only the bridge was restarted. The gateway was not restarted to reset cooldown.
The pre-mitigation private environment snapshot is kept in the local deployment
backup directory; credentials and exact private route addresses are excluded.

## Verification and rollback

- The running bridge process loaded official Pro as primary and the free model
  as fallback; credentials were checked for presence without printing them.
- A synthetic completion through the actual text client and the running
  process's resolved primary configuration returned the expected answer in
  approximately 0.68 seconds. It is identified as `test_endpoint` in usage data.
- The live dashboard endpoint reported primary available with HTTP 200 and a
  valid result, and free fallback unavailable with its historical HTTP 502.
- API status, native answering and text-thinking regressions: 49 passed.
- No QQ test messages were sent. No private conversation was replayed.

The earlier API-monitor full suite already had unrelated failures; this
configuration-only mitigation does not claim a clean full-suite result.

To restore free primary operation, first verify generation after the upstream
retry interval or configure and verify an appropriately funded authenticated
route. Then swap only the text routes and source labels back and restart the
bridge. A browser login alone does not populate gateway key configuration.
Do not restore the whole private snapshot over subsequent unrelated settings.
An authenticated route may require different model selection and billing; it
must be checked before declaring the original free model restored.

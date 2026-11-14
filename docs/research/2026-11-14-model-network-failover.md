# Model network failure diagnosis and direct failover

## Goal and baseline

Repair user-reported repeated direct-answer failures without changing model,
prompts, tool autonomy, timeouts, or participation. Baseline: `65c6e0f`; preceding
tool migration: `196022e`. This is incident repair, not a language experiment.

## Evidence (local time, 2026-11-14)

- Initial incident: five direct-answer failures at 20:35–20:37. Native rounds
  failed before tool execution. QQ online/heartbeat and sending were healthy.
- The usage ledger confirms absent HTTP status on the transport failures. They
  were not provider HTTP 503 responses or successful responses with invalid JSON.
- A later roughly 67-minute window contains six primary and three fallback
  direct transport failures, mostly 5.03–5.05 seconds. Eight primary timeouts
  reached the existing 15-second cap; one fallback timeout reached 60 seconds.
  Other requests succeeded. Background extraction/summary also had transport
  failures. These counts are attempts, not distinct user requests.
- Both configured destinations resolve through the local FlClash fake-IP/TUN
  route. `httpx(trust_env=False)` does not bypass transparent routing. Both
  channels therefore share a possible failure point. DHCP reconfiguration was
  present but is insufficient to identify the cause of any particular failure.
- Current DNS and authenticated model-list probes succeeded for both routes.
  One synthetic text request per route succeeded: primary 2.84 s, backup 1.56 s.
  No real conversation was sent and no QQ test message was delivered.

Historical exceptions were discarded, so the exact DNS/TLS/socket/proxy-node
failure cannot be recovered retrospectively. There is no evidence that the new
action tools caused these failures or that either provider is permanently down.
No system proxy, DNS, network, or NapCat setting was modified.

## Changes and contracts

1. `openai_compat.failure_type()` maps exception types and bounded causal chains
   to fixed labels (DNS, TLS, connect/read/write, remote protocol and timeout
   stages). Never retain exception text, URLs, credentials or response bodies.
2. The shared HTTP usage record saves an optional allowlisted `error_type` in
   its existing JSON fields. Old records remain valid; no schema migration.
   Async transport and the injectable synchronous client both record it.
3. Native and ordinary text clients return `network_error` for typed
   `httpx.NetworkError` or `RemoteProtocolError`. Invalid JSON remains a distinct
   format error; untyped exceptions remain ineligible for restricted failover.
4. Direct primary network failures may use the configured backup immediately,
   in addition to existing 503 and opted-in timeout triggers. Native sessions
   stay on the backup for subsequent tools/rounds in that answer, retain existing
   observations, and try primary again for a new answer. No retry loop or new
   budget. Background/OCR fallback policies remain unchanged.
5. Group-visible failures retain short fixed network/format notices. Admin state
   describes the expanded direct fallback trigger. Existing quotas, isolation,
   credentials, source checks and sending owners remain authoritative.

## Verification and rollout

`tests/test_model_network_failure.py` covers typed failure/ledger classification,
DNS/TLS causal chains and cycles, secret exclusion, invalid JSON, ordinary text,
real mocked transport failover, backup failure, tool-result retention, session
pinning, next-request reset, and direct-only eligibility without a latency cap.
Related fallback, transport, usage, native tools and subagent tests are required.

Initial regression: 180 passed before final notice and tool-retention additions.
Final regression: **359 passed in 42.19 s**, using the deployed patched SQLite:
`LD_PRELOAD="$PWD/deploy/sqlite/.runtime/libsqlite3.so.0" venv/bin/python -m pytest -q`
with `test_model_network_failure`, `test_fallback_503_policy`,
`test_fallback_timeout_policy`, `test_model_client_module`, `test_model_usage`,
`test_answer_agent`, `test_api_status`, `test_subagent_runtime`,
`test_text_transport_http`, `test_runtime_stats_module`, `test_reply_processing_module`,
`test_generation_failure_notices`, `test_action_tools`, and `test_text_sending`
(all under `tests/`, with `.py` suffix). Changed modules compile and
`git diff --check` passes. The entire historical repository suite was not run.

Deploy only after reply/media jobs are idle. Restart only `qq-bot`; verify local
health, heartbeat, queue state and fallback policy. Roll back this scoped repair
commit and restart the bridge if necessary; keep unrelated working-tree edits.

## Limits and follow-up

Failover helps when the primary route alone fails. It cannot guarantee an answer
when both routes lose their common TUN/network path. On recurrence, use the new
persisted `error_type` alongside proxy/network evidence before changing host
networking. Current successful probes do not prove the intermittent cause fixed.

## Deployment checkpoint

- Implementation commit: `b0262eb`; rollback baseline: `65c6e0f`.
- Deployed at 21:48:09 CST after confirming zero queued/inflight replies, active
  or retained draws, voice jobs, fun jobs and pending OneBot calls.
- Only `qq-bot` was restarted. Health and confirmed QQ online/fresh heartbeat
  passed; no event errors or new runtime errors at the startup check.
- Live admin reports `http_503_or_network_error_or_timeout`; the primary cap
  remains 15 seconds. No credentials, models or host networking were changed.
- Unrelated preexisting working-tree changes were preserved and excluded from
  the repair commit. Revert `b0262eb` rather than resetting the whole checkout.

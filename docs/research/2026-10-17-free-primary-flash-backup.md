# Free primary and official 4.1 Flash backup

## Goal and scope

Apply the user's explicit request to prefer the free answering model and keep
official DeepSeek 4.1 Flash as the backup. This is an operational routing change,
not a participation, persona or memory-content experiment.

## Baseline and change

The former primary was official DeepSeek V4 Pro; the former backup was the
OpenCode anonymous `deepseek-v4.1-flash-free` route. The background model-only
override selected official `deepseek-flash` on the primary transport.

Swap the complete primary and backup destinations, including credential references
and source labels, and select canonical `deepseek-flash` for the official backup.
That official alias identifies DeepSeek-V4.1-Flash. Clear the auxiliary override
so background work inherits the free primary rather than sending an official
model name to the free gateway. There are no group or direct transport overrides.
The answering editor also inherits the primary route.

No runtime code changed. Standard text and native answering retain their existing
fallback behavior and budgets. Nightly organization continues using its existing
deferred retry behavior on provider failure; this change does not add immediate
fallback to that worker. Image routes remain separately configured.

## Verification

- Free gateway health and selected model catalog: successful.
- Free plain completion: expected synthetic answer, 1.52 seconds.
- Free native tool call: expected invented arguments, 1.29 seconds.
- Free tool-result continuation: expected synthetic answer, 1.79 seconds.
- Official Flash synthetic native completion: successful, 0.64 seconds.
- Focused regression suite: 74 passed in 6.54 seconds. Files:
  `test_text_transport_http`, `test_text_thinking_override`, `test_answer_agent`,
  `test_deepseek_text_policy`, `test_config_utils_module`,
  `test_quota_optimization`, `test_memory_organization_runtime`.
- The suite covers plain failover and native failover to the official destination.
  No live outage was induced and no QQ test message was sent.
- Restarted only the bot after confirming no queued or in-flight reply work and
  no active nightly organization. Live API routes and process environment confirm
  the free primary, official Flash backup, no auxiliary override, and native
  fallback support. Application health returns success. A fresh QQ heartbeat
  confirms the account is online, with no event errors.

## Boundaries and rollback

Credentials remain in private configuration; a mode-0600 environment snapshot
was taken in an ignored, mode-0700 backup directory before editing. No source
commit was created over the user's existing work. Roll back only these routing
fields from that snapshot and restart the bot when no reply work is in flight.
Do not restore an entire old environment over later unrelated changes.

Group separation, local archives, persona, output budgets, image configuration,
and private/proactive settings are unchanged. Synthetic provider probes are
recorded as endpoint tests in the usage ledger. Free availability was verified
at deployment time and does not establish sustained free capacity; measure
subsequent real usage and paid fallback incidence before further quota changes.

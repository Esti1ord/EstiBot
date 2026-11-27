# Operational dashboard refresh — 2026-10-14

## Goal, baseline and scope

The user requested a simpler, more useful admin page while natural token/cache
and cost observations accumulate. The baseline repeated group state, foregrounded
disabled proactive controls and presented usage as raw JSON. The treatment changes
the presentation and read-only connection visibility, not conversation behavior.
This is operational UI work, not a participation/language experiment.

Model inputs, persona, compression, speech rules, memory/search/vision behavior,
accounting instrumentation, provider prices and learning cadence remain fixed.
Input optimization is deferred until meaningful natural cost observations exist.

## Implementation

- Moved the inline HTML into a sibling `admin_dashboard.html` asset, loaded once
  by `admin_view.py`. No framework, remote font/image or new runtime dependency.
- Prioritized connection/replies/workload, readable usage by purpose and manually
  loaded reply records. Collapsed billing details, group/system information and
  original stage diagnostics; removed duplicated group state and disabled
  proactive internals from the primary screen.
- Added `connection` to admin state using the already maintained reverse-WS
  snapshot. No new OneBot RPC, network login check, chat send or model call.
- State polls every five seconds, usage every minute, only while visible and
  auto-refresh is selected. Trace content never polls. Abort controllers prevent
  stale group/window/detail responses from replacing the current selection.
- Failed refreshes preserve data with an explicit warning and retained usage
  period. Cache coverage, unknown costs, currencies, estimates/reported amounts,
  startup counters and cross-restart accounting remain distinct.
- Responsive cards and scrollable tables support narrow screens. All chat and
  diagnostic values are rendered as text nodes.

## Validation

Regression command:

```bash
venv/bin/python -m pytest -q tests/test_admin_routes.py tests/test_model_usage.py tests/test_reply_trace.py tests/test_onebot_reverse_ws.py tests/test_runtime_stats_module.py tests/test_required_at_reply.py
```

Result: **150 passed**. Three stale trace assertions were corrected: normalized
usage now includes total tokens and unknown cache status; discretionary silence
uses a name-only fixture rather than an actual required @; UI assertions match
the new manual read/text-node rendering. No answering runtime changes were needed.

A headless Chromium CDP check served the actual HTML from an isolated loopback
fixture server. Invented fixtures included two groups, numeric usage/costs,
sent/ignored records, a received question, send segments, total duration and an
HTML-looking injection payload. Assertions covered initial state/usage, no
automatic trace read, collapsed sections, literal text, trace preview, overlapping
group and window requests, unknown and empty accounting, failed scope refresh,
preserving state on failure and no horizontal page overflow at 390 pixels.
All 12 checks passed with zero JavaScript runtime exceptions. Desktop/mobile
screenshots were visually reviewed; only synthetic content was used.

Package Python compilation, extracted JavaScript `node --check` and
`git diff --check` passed. With all queue/in-flight counts zero, restarted
`qq-bot.service` once. Readiness verified the new HTML, health endpoint and
connected/online reverse WebSocket. `./check-status.sh finalcheck` returned
**OK=4, WARN=0, FAIL=0**. The usage ledger retained **218 requests** before and
after restart, with zero accounting observation errors. No synthetic message
was sent to production and no model probe was made.

## Boundaries and rollback

Existing admin authorization, group-selected trace reads, accounting persistence,
credential exclusions and recall deletion remain unchanged. The connection value
is a heartbeat snapshot, not proof from a new login probe. The filtered reply
list is a subset of the latest 50 retained records, not an exhaustive historical
query. Official-price totals remain estimates, not actual account deduction.

Work is in the shared dirty workspace; no broad staging/commit was performed.
Rollback consists of restoring the prior inline dashboard loader/page, removing
only the additive admin `connection` field and restarting the bridge. Retain the
usage ledger and all earlier/user edits. No runtime switch or provider change is
required. The next cost/input step still waits for sufficient natural traffic.

# D23 — Public group /stat command

## Goal and approved presentation

The user requested a deterministic status command in every group, triggered like
jrrp. After reviewing an example, the user removed failover policy, uptime, queue
counts and the explanatory footer, and explicitly authorized deployment.
The card shows model names, recent availability/last-call duration and the
current group's search, image and voice switches. Unknown/stale status remains
explicit in each model row; no on-demand provider health probe is performed.

## Implementation and boundaries

Baseline before deployment: `5ed5ff6`. Add exact `/stat` and `stat` aliases,
case-insensitive with outer whitespace ignored and no required @. Reuse ordinary
all-group admission and the immediate command sender. Private messages remain
excluded. Reuse the admin route resolver and existing ledger/status classifiers,
projecting only the approved public fields. Never expose API addresses, secrets,
source labels, private chat or information about other groups.

One existing bounded-work owner reads the ledger off-loop, with capacity one and
a two-second wait. Failure/busy/timeout preserves model configuration and displays
unknown availability. There are no extra provider calls. The command bypasses
conversation insertion, OCR/summary scheduling and learning; normal local message
archiving still applies. Output is always one text message, not synthesized voice.

## Validation and release

Final regression: 148 passed, zero failures/errors/skips, pytest exit zero.
Compilation and diff checks passed. The retained invocation covers the final
compact renderer, event routing, existing commands, admission, API status, usage
ledger and bounded worker. This is targeted evidence, not a full-suite pass.
Rollout verification follows below.
Previous draft checks passed 148 tests; the revised compact card passed 24 focused
tests. They are not substitutes for the final invocation. Tests use invented
messages and mocked sends and do not post diagnostic messages to real groups.
No model routing, private/proactive switches or voice enrollment changes are part
of this release. Unrelated dirty workspace files are preserved and unstaged.

Rollback is the inverse of this scoped implementation commit followed by service
restart; do not revert unrelated voice/watchdog changes or private configuration.
No new feature flag or runtime configuration is needed. Natural user requests are
the final QQ display verification; mocked integration establishes dispatch only.

## Deployment verification — 2026-11-03

Implementation commit: `a559dfb`. Restarted the existing bridge service after
confirming pending work was drained; active since 18:35:31 CST. Three read-only
health samples at 18:36:11, 18:36:21 and 18:36:31 CST passed: bridge health and
API status succeeded, transport connected/online, heartbeat fresh, no automatic
service restarts. The private environment digest was unchanged. Primary remains
`gpt-6.1-sol`, backup remains `deepseek-flash`; private and proactive speech remain
disabled. Tested source hashes matched the deployed workspace.

Bounded post-restart journal inspection found no error/failure/watchdog event
types or service failure/traceback markers. It also recorded one natural
`stat_reply_sent` event. This confirms the live command send path; visual rendering
in the QQ client was not independently inspected. No synthetic QQ messages were
sent. Runtime evidence contains only aggregate metadata, not message bodies.

Local validation artifacts: `/tmp/esti-stat-release-tests/`; rollout health
evidence: `/tmp/esti-stat-rollout/`. These temporary artifacts are not durable
repository fixtures. Rollback remains the inverse of `a559dfb` plus a bridge
restart, preserving unrelated workspace work and private configuration.

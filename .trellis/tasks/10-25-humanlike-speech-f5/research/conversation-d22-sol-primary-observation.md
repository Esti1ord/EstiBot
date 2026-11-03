# D22 — Sol primary / DeepSeek backup observation

## Goal and baseline

The user explicitly requested swapping the current primary and fallback so they
can observe the custom provider's `gpt-6.1-sol` as the primary conversational
model. Baseline routing: DeepSeek primary, Sol backup, 503-or-direct-timeout
failover, six-second primary cap (`1fa8f4e`, rollout `2075863`).

## Configuration decision

Swap the existing text model, provider, endpoint and credential references:
Sol is primary and DeepSeek is backup. No credentials are duplicated or changed.
There are no per-group model overrides or separate direct transport/model aliases,
so the actual direct-answer route follows the new primary. Ordinary text tasks
that inherit the primary, including background text processing, also follow it.
Image models and their credential references are unchanged.

Set the primary cap to ten seconds. The old six-second cap was derived from
DeepSeek latency; Sol's six measured natural backup calls took 4.20–7.74 seconds.
A ten-second cap allows a little over two seconds beyond that observed maximum
so ordinary Sol calls are not routinely aborted during the requested observation.
This is a small empirical allowance, not a long-term latency or quality guarantee.
Keep immediate HTTP 503 failover, timeout failover, request-local backup pinning,
new-request primary retry and the existing 60-second backup call allowance within
shared budgets. DeepSeek's health is not presumed restored by becoming backup.

## Privacy and scope

This is a private routing configuration change using the previously authorized
supplier and existing credentials. No new external destination, group enrollment,
private/proactive speech, prompt, tool or runtime code change. Preserve concurrent
workspace work. Private config is backed up locally with mode 0600. Reverse the
route/reference swap and restore the prior primary cap to roll back.

## Validation

Canonical configuration assertions confirmed both routes were swapped completely,
actual secret values and image routes remained unchanged, and there were no hidden
direct/per-group overrides. No new provider probes or synthetic QQ messages were
sent. Existing timeout/failover regressions apply; a configuration-only change
does not require rerunning unrelated tests. The user's natural conversation is
the intended quality evaluation; no quality improvement is claimed yet.

Deployment: restarted the existing service at 18:14:19 CST on 2026-11-03 after
confirming no queued/inflight replies. The first sample at 18:14:32 had healthy
HTTP and the correct routes but QQ had not yet reported online. Samples at
18:14:43 and 18:14:53 both passed: QQ online with fresh heartbeat, healthy HTTP,
primary and selected direct group model Sol, backup DeepSeek, all routes ready,
503-or-timeout trigger and ten-second primary cap, zero automatic restarts.
The single enrolled controller group and disabled private/proactive switches
remain unchanged. This verifies configuration activation and short health only;
response quality and sustained supplier reliability await user observation.

# Shared primary model congestion adaptation

## Goal, baseline and evidence

The user identified the ShanghaiTech DS endpoint as a university-hosted shared
inference service subject to concurrent demand. Baseline `3db4a87` already routes
chat and drawing refinement to this model and supports official DeepSeek then GPT
chat fallback. This work reduces repeated foreground waits during an outage while
preserving model choice, group isolation and all review rules.

A content-free 24-hour ledger query filtered by the requested route found 21
primary native answer calls: 10 successful, 11 timed out. Successful durations
were 3.84–12.64 seconds (sample median 8.71). Background fact extraction had 35
successes and one transport error among 36 calls, with a maximum successful time
of 86.08 seconds. Four summaries succeeded, maximum 32.96 seconds. One recorded
drawing preparation was cancelled. These are observations, not causal proof of
queueing or a representative long-term failure rate. This evidence does not
justify reducing the existing 15-second foreground primary deadline.

The user separately chose **30 seconds for drawing preparation, ShanghaiTech
only**, rather than a GPT fallback or retaining the prior 10-second budget.

## Implementation

- Add a default-off `PRIMARY_CHAT_CONGESTION_ENABLED` switch in the typed route
  configuration. Deployment enables it for the current primary.
- Admit at most two simultaneous foreground primary calls. If occupied, immediately
  use the existing backup chain rather than create another local waiting slot.
- Two consecutive timeout/network/HTTP 408 or 503 failures open a 30-second cooldown.
  New chat uses backups during this period. Expiry permits one demand-driven
  recovery attempt; it is an actual incoming request, not a scheduled probe.
- A successful recovery restores normal admission; a congested recovery restarts
  cooldown. Epoch-bound leases reject stale completions. Cancellation releases
  admission without manufacturing an upstream failure.
- Apply admission to native answering and its child worker, direct HTTP answers
  and optional editing. Skip before reserving native tokens/attempts; optional
  editing keeps the accepted draft. Track skipped routes separately from actual
  model calls. No extra speculative or automatic retry is introduced.
- Keep the 15-second chat primary cap, backup order, fallback deadlines and
  eligibility for unrelated failures unchanged. No usable backup means no gate.
- Drawing now has one shared 30-second preparation budget, including context,
  optional lookup and up to two model turns. The same primary-only refinement,
  application review, failure notices, quota release and per-group ownership remain.
- Admin state exposes aggregate gate status and drawing preparation duration/model.
  `/stat` content is unchanged.

## Boundaries and tradeoffs

The gate stores no prompts, chat, user/group IDs, credentials or raw errors. It
shares only primary provider availability across groups. Background memory,
vision and drawing are outside this foreground concurrency gate, with their own
existing deadlines; this is not a cap on every request to the university server.
It cannot control other users or guarantee that closing an HTTP connection cancels
upstream compute. Cooldown can send some requests to a backup even if the primary
has already recovered; the 30-second expiry bounds that tradeoff.

No group consent, participation behavior, unsolicited speech, model prompts,
image model, automatic billing rates or image-review policy is changed.

## Validation

303 related tests passed across gate units/runtime, fallback chains, cancellation,
network handling, compression, drawing, subagent budgets, naturalness and API
status. After the accounting/configuration finalization, 145 targeted tests passed.
After the final metadata and unused-reservation check, 105 status/drawing/runtime
tests passed, and the seven runtime congestion tests also passed independently. Tests include no phantom ledger charge,
no phantom optional-editor call, independent thread admission, stale completion,
recovery serialization, cancel cleanup, scope exclusions and shared draw deadline.

Two synthetic live primary-only refinement calls used the actual new 30-second
budget: specified scene timed out at 30.032 seconds, empty-description preparation
at 30.022 seconds. Neither generated an image or sent QQ messages. These failures
are retained; increasing the budget did not establish a successful latency
improvement. Existing review-unavailable behavior remained intact. The requested
30-second cap is not extended again and no hidden drawing fallback is added.

## Activation and rollback

Commit the scoped implementation and save a private mode-0600 configuration
snapshot before enabling the congestion switch. Wait for chat, draw (including
retained work), voice, fun jobs and OneBot calls to become idle, then restart only
qq-bot. Check health, confirmed online heartbeat, gate settings and actual drawing
preparation settings. Preserve all unrelated workspace edits.

Rollback chat admission by setting `PRIMARY_CHAT_CONGESTION_ENABLED=false` and
restarting. The independently approved 30-second drawing budget can remain.
Source rollback restores the former drawing constant only if that change is also
to be reverted. Native request budgets and image generation are not expanded.

## Activation result

Implementation commit: `5e900fb`. Activated on 2026-11-17 after all foreground
queues, retained drawing jobs, voice, fun jobs and OneBot calls were idle. A
private 0600 configuration snapshot was saved before enabling the switch; only
qq-bot was restarted. Health and confirmed online heartbeat passed, event errors
were zero, and recent startup journal inspection found no traceback, syntax,
name, import or server ERROR markers.

The live admin response confirms enabled admission with two slots, failure
threshold two and 30-second cooldown. One ordinary primary call was active at
verification; cooldown behavior was verified deterministically offline rather
than by inducing a live failure. Drawing reports 30 seconds and the ShanghaiTech
primary prompt model. These checks establish deployment, not provider recovery.

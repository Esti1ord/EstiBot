# Official cache 02 — avoid duplicate visible targets, 2026-10-22

## Goal, baseline and variable

Reduce variable uncached directory input while preserving all selectable people
and messages. Baseline catalogs repeat each visible source ID and account label
even though the numbered original already contains both.

## Implementation

`history_messages` encodes inclusive ranges of complete, allowed history ordinals.
The agent reads original message IDs directly from those source events. Additional
unshown/clipped candidates retain their mappings, previews and archive lookup IDs.
Local immutable snapshot resolution, legacy selectors and self-target rejection
are unchanged. People/additional mappings use stable key order. Image directories
and saved observations precede their clock without renumbering any image.

## Replay and tests

A local-only replay of 36 retained first requests since October 21 reduces the
serialized catalog total from **210,055 to 40,949 characters (80.5%)**. This
excludes the slightly changed reading guide and does not predict billed tokens.
The source script and aggregate results are in the entry backup as
`window-replay.py` and `window-replay-results.json`; no chat text is persisted
there. Directory tests cover ranges with gaps, hidden previews, old/new selectors,
unchanged resolution and unknown/self rejection. Related checks passed 108 tests.

## Validation, boundaries and rollback

The integrated focused suite passed **411 tests in 19.59 seconds** using
`./venv/bin/python -m pytest -q` over official-cache, background-facts, context,
input/catalog, quote, role, mention, required-reply, continuity, model-client/usage,
agent/budget/recovery, name-participation, shared-message and vision-review tests.
Synthetic/mocked cases establish transport and local behavior, not model quality
or a guaranteed provider cache increase. No paid probe or synthetic QQ post.

Entry snapshot: `backups/official-cache-20261022-155229/manifest.json`. The worktree
was already dirty; no commit or storage migration was created. Restore only this
phase's described hunks and settings from that snapshot, preserving other work.
Keep routing, actual-mention mandatory replies, optional-name participation,
single-message delivery, full archives, source lookup and administrator files.
The next gate is comparable official-route usage: coverage, uncached input and
estimated cost per successful request/delivered answer, rounds and latency, with
manual checks for quote/follow-up attribution and raw-window recall regressions.

## Deployment verification

Only `qq-bot.service` restarted at **16:08:04 Asia/Shanghai** on October 22.
The immediately preceding gate had zero queued/active/inflight replies, zero RPC
and no active daily organization. At **16:09:28**, health was ok, QQ connected and
confirmed online, heartbeat fresh (28.7 seconds), with zero pending work/RPC and
zero event errors. Process environment confirms context settings **80/20**.
Model routing, direct-agent budget, delivery actions, formatting, disabled editor,
web configuration and proactive switch compare equal before/after. NapCat and
proxy were not restarted. Aggregate 24-hour official-route baseline and safe
configuration snapshots are retained in the private entry backup. Actual savings
and language/recall quality remain subject to natural post-rollout observations.

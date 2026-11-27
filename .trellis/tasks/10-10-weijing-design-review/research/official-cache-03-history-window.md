# Official cache 03 — bounded twenty-event rollover, 2026-10-22

## Goal, baseline and conditions

Reduce prefix-breaking raw-window rollovers without increasing the raw maximum.
Compare 90/10 control, 80/20 and 70/30 candidates under the same 99-event maximum.
This necessarily trades a lower minimum raw window for less frequent rollover.
The selected 80/20 arm moves up to ten additional older originals into existing
recaps; it does not preserve the old 90-original minimum.

## Retained-trace replay

Replay since October 21 includes three groups and 35 comparable first requests,
31 adjacent comparable pairs. One unavailable window is excluded from all arms;
nonoverlapping trace gaps reset comparisons. Aggregate structural results:

| Window/batch | Original events summed | History characters | Start changes | Reusable complete history characters |
| --- | ---: | ---: | ---: | ---: |
| 90/10 | 3,290 | 610,317 | 11 | 333,693 |
| 80/20 | 3,110 | 587,060 | 8 | 362,683 |
| 70/30 | 2,960 | 567,542 | 6 | 366,456 |

Select **80/20**: reusable history characters rise 8.7% while input history
characters fall 3.8%. The 30-event arm loses more raw detail for little additional
reusable text. This is source-window/character projection, without provider
tokenization, guaranteed cache units, model evaluation or invoice measurement.

## Implementation and known limitation

Update runtime defaults, deployment context settings and example to 80/20.
Existing raw retention/save-load capacity stays 99; asynchronous compaction and
source-bound recaps retain removed ranges. Full raw chat archives, daily facts
and history tools are untouched. Tests verify the 99-to-80 transition, all twenty
removed IDs reaching the worker, recap provenance and cache restart. Preserve
quote/follow-up guards. Watch whether earlier raw-to-summary conversion degrades
recall; roll back the two settings to 90/10 if so.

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

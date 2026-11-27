# Official cache 04 — fixed background instruction roles, 2026-10-22

## Goal and baseline

Expose stable background instruction prefixes through existing generation roles.
The official route's pre-change same-day fact-extraction cache hit ratio was
39.5%; context recaps reported 0%. Both previously sent one flat user message
containing fixed instructions and changing source material.

## Variable and implementation

Fact extraction now returns the existing string-compatible `StructuredPromptText`
DTO with fixed system instructions and user-role JSON candidate data. Context
recaps use fixed system instructions and user-role group/source lines. Preserve
the exact legacy flat text for compatibility. Existing generation adapters already
carry typed messages through primary and fallback HTTP calls. The extractor loads
the DTO locally to avoid a cycle through its reused credential detector.

No extraction batch delay, request count, output schema, parser, source content,
credential filter, raw archive or daily organization changes in this phase.
Existing recap workers process each removed batch once; no redundant scheduling
layer or cache-warming request is introduced.

## Evidence and limitations

Invented tests vary group/source text, retain one identical system message, keep
JSON source text exact, and exercise `generate_text_raw` through the real existing
DTO adapter. Requests retain group, purpose and both message roles. Splitting
roles is not a guarantee that the provider persists a boundary there: current
DeepSeek caching remains best-effort, based on matching persisted prefix units.
Actual post-rollout changes require official-route measurements.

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

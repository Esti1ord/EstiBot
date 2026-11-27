# Bare mention means wake to speak (2026-10-22)

The user corrected phase 06: a bare self mention wakes the bot to speak in the
chat. It is not a question missing its subject or merely a presence check.
Phase 06's acknowledgement fallback misunderstood this intent; preserve that
record as superseded evidence rather than rewriting its deployment history.

The only variable is this meaning declaration and removal of the conflicting
fallback. `reply_actions.CONTEXT_POLICY` now directs the model to choose a
contribution from explicit quotations, ongoing group conversation and its role,
without waiting for a question. `REQUIRED_REPLY` carries the same meaning near
the current task. Do not infer additional feelings or hidden demands from the
notification itself. Preserve evidence/author attribution and avoid inventing
an unrelated old task. Current spec and reply documentation match the correction.

Mandatory self-mention speech, optional name/reply participation, native delivery,
single-message output, models, budgets, administrator persona files and stored
history remain unchanged. No proactive/background speech is enabled: this still
handles only the received invitation. No classifier, fixed body template or
extra model request is added.

Existing regression command:

```bash
./venv/bin/python -m pytest -q tests/test_required_at_reply.py \
  tests/test_mention_meaning.py tests/test_short_followup.py \
  tests/test_reply_actions.py
```

Result: **86 passed in 6.60 seconds**; scoped whitespace checks passed. These
invented/mocked tests establish retained runtime contracts, not actual model
adherence to the new meaning. Observe naturally received bare mentions next.

Phase-entry backup: `backups/wake-to-speak-20261022-153759/manifest.json`.
No commit in the dirty worktree. Roll back only this phase's shared declarations
and documentation if required, preserving other edits. No storage migration.

The fresh pre-reload gate found no pending/active/inflight reply or RPC and no
active daily organization. Only `qq-bot.service` restarted at **15:38:52
Asia/Shanghai**. At **15:39:00**, health was `ok`, QQ was connected and confirmed
online with a **0.87-second-old heartbeat**, pending counts were zero and
event/trace errors were zero. Answering/delivery/model/editor/format/limit
configuration compared equal before/after. NapCat and proxy were not restarted;
no paid probe or synthetic QQ message was used.

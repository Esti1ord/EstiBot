# Bare self-mention clarification (2026-10-22)

The user explicitly clarified that a message containing only a self mention
triggers a reply and has no other intent. This is a small declaration update
on the deployed phase-05 mention representation, not a new classifier or
participation experiment.

`reply_actions.CONTEXT_POLICY`, shared by transcript construction and native
answering, now states this directly: do not infer additional emotion, stance or
a hidden request from the bare notification, or ask why the bot was mentioned.
Explicit quotation and relevant conversation still determine content. Without
a clear referent, acknowledge simply instead of inventing a topic. The mandatory
self-mention response, normal reply to meaningful body/media, discretionary
name-only participation, delivery, persona files and model routes are unchanged.
No new model call, test-only heuristic or output rewrite is added.

Validation:

```bash
./venv/bin/python -m pytest -q tests/test_required_at_reply.py \
  tests/test_mention_meaning.py tests/test_short_followup.py \
  tests/test_reply_actions.py
```

Result: **86 passed in 6.08 seconds**. Scoped whitespace checks passed. These
checks cover existing participation/input/delivery contracts with invented
data and mocked external operations, not guaranteed semantic model behavior.

Phase-entry backup and hash manifest: `backups/bare-mention-20261022-153455/`.
No commit was created in the dirty worktree. Roll back only this clarification's
shared rule/spec/doc blocks, preserving the earlier mention representation.
Original archives and daily facts remain separate; no data migration is needed.

Before reload the service had no queued/active/inflight reply or pending RPC,
and daily organization was inactive. Only `qq-bot.service` restarted at
**15:35:49 Asia/Shanghai**. At **15:36:00**, health was `ok`, QQ was
connected/online/confirmed with a **0.42-second-old heartbeat**, and event/trace
errors were zero. Model routes, answering/delivery, formatting, editor and limit
configurations compared equal before/after. No NapCat/proxy restart, synthetic
QQ message, paid probe or administrator persona change was performed. Observe
natural bare mentions for adherence before adding another behavior variable.

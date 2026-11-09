# Drawing account allowance

Baseline: `e60c03c`. The user requested ten images per account per day, refreshed
at eight in the morning, with a requester mention and used/limit count on each
completed image. The implementation uses Asia/Shanghai and one cross-group account
allowance shared by /draw and the main answering model's draw tool.

## Implementation

A small private JSON ledger stores only day buckets, account hashes and successful
counts. It is read/written off the event loop under one owner lock and replaced
atomically with mode 0600. Existing group single-flight admission remains intact.
The quota wrapper reserves before acknowledging or calling either model, checks
completed plus reserved credits, charges validated PNG output, and releases failed
reservations. This prevents a last allowance being spent concurrently in two groups.

The output contains `@requester`, the image, and ` (4/10)`. If ten successful images
are already counted, the system replies that today's quota is exhausted and will
refresh at 08:00. If the last credits are still in flight, it describes that state
instead of claiming ten completed images. Generation failure costs no allowance;
send failure keeps the successful generation charge. /draw 重发 reuses retained
bytes and their count without charging again, even at the daily limit.

A task belongs to the period when admitted; a completion after the reset labels
its count as belonging to the preceding period. Fresh post-08:00 tasks immediately
use their new allowance. No timer, midnight job or timezone-dependent server date
is involved. Tool accepted is background admission pending quota verification;
the actual system acceptance message is emitted after quota reservation.

## Boundaries and rollback

Counts start on deployment without backfilling historical conversations. Successful
counts persist across restart; in-flight reservations are process-local. There is
a narrow unrecoverable crash window between remote generation and local commit;
this does not authorize paid retry or chat replay. The deployed single bridge
process is the accounting owner; this is not a multi-process quota service.

No prompts, pixels, group IDs, message IDs or credentials enter the ledger.
Account hashes are private pseudonyms, not irreversible anonymization. Older day
buckets are pruned after two days except active task periods. A broken ledger
blocks new generation rather than resetting counts; a write failure after a
successful image preserves its in-memory charge and delivery, then blocks further
admissions. Resend ownership, recall, source epoch, group isolation and existing
no-automatic-retry rules remain in effect.

Revert this implementation commit and restart the idle bridge to remove the limit.
Preserve the ledger for a later re-enable; changing/deleting it would reset usage.
`DRAW_QUOTA_FILE` can select its local location; the production default is
`logs/draw_quota.json`. Tests always use temporary or in-memory stores.

## Verification

Invented fixtures cover reset boundaries, restart, concurrency, success/failure,
resend, count rendering, corrupt storage and cancellation during persistence.
No paid image generation or QQ test messages are needed for this change.

Final related regression result: **215 passed in 29.25 seconds**, covering
`test_draw_quota`, `test_draw_command`, `test_draw_group_tools`, `test_draw_context`,
`test_draw_transport_timeouts`, `test_answer_agent`, `test_admin_routes` and
`test_stat_command`. Changed Python compilation and `git diff --check` passed.

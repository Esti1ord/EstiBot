# Operator-configured scheduled speech

The operator requested a daily group reminder, hourly at :30 from 09:30 through
23:30 Asia/Shanghai inclusive (15 slots), with model-authored wording reminding
members to do 15 squats. This is explicit recurring-send authorization, separate
from the existing ambient observation/admission policy. No fake inbound message,
user mention, new chat trigger, or user-defined task creation API is introduced.

`scheduled_speech.py` loads an operator-owned JSON file on each ten-second tick.
Each enabled job has `id`, `group_id`, `times` (HH:MM), `instruction` and optional
`timezone` (Asia/Shanghai). Only the current scheduled minute is eligible; missed
minutes are not backfilled. Configuration removal/disable/edit is rechecked
before model dispatch and under the existing group send lock. A five-minute slot
expiry prevents stale sends, and the dispatch has a 120-second outer timeout
without increasing any existing provider timeout. Main model and fallback routes
come from the existing direct-text generation service. Each occurrence reads the
current group/default persona; generation receives task/time as an operator task,
not a fabricated group utterance. No history or unrelated group data is fetched.

SQLite atomically claims `(job id, timezone-aware slot)` before generation.
Claims survive crashes, cancellation and uncertain delivery; failed occurrences
are not blindly retried. This provides at-most-once attempts, not guaranteed
exactly-once delivery. Definite sends require platform success and a message ID,
then reuse outgoing archive and recent-context owners. Body formatting, native
faces, long-message wrapping, per-group rate limiting and revocation checks use
existing helpers. Model failures produce no extra error notice in the group.
The process lifecycle starts/closes the scheduler; tests disable it globally
unless they explicitly select temporary paths. Private deployment config and
ledger live under ignored groups/data storage, with no credential in either.

Configuration:

```json
{"jobs": [{"id": "exercise", "enabled": true, "group_id": 101,
  "timezone": "Asia/Shanghai", "times": ["09:30", "10:30", "11:30"],
  "instruction": "提醒大家做15个深蹲，具体措辞按当前人设决定。"}]}
```

The example uses an invented group and abbreviated times. Production explicitly
contains all 15 requested slots. `SCHEDULED_SPEECH_ENABLED` defaults false;
`SCHEDULED_SPEECH_FILE` defaults to `groups/scheduled_speech.json`, and
`SCHEDULED_SPEECH_STATE` to `data/scheduled_speech.sqlite3`. Config edits hot-load;
toggling the global environment switch requires restarting qq-bot.service.
Remove or disable a job to stop future dispatches without a restart. Keep its id
and ledger stable when restarting; deleting ledger rows can defeat deduplication.

Validation: 115 passed, 3 failed across scheduled-speech, context-watchdog,
availability-recorder, outbound-faces, long-forward, generation-service and admin
route tests. All 3 admin failures reproduce with the pre-change runtime loaded
in memory (older routing-key and deployment-env assumptions); they were not
rewritten or masked. New tests cover all 15 slots, UTC conversion, next day,
restart and concurrent claims, failures, cancellation, live disable, malformed
configuration, current persona, the ledger-to-model-to-single-send chain,
revocation, missing receipt, blank/internal-only output and lifecycle shutdown.
A single real primary-model preview generated the requested squat reminder;
no manual test message was sent to QQ. Whitespace validation passed.

Pre-change files: `/home/roxy/.local/state/qq-hermes-code-backups/20261122-204201-scheduled-speech/`.
Immediate rollback: disable the job in the private JSON configuration, or set
SCHEDULED_SPEECH_ENABLED=false and restart. Restore only this change's scoped
runtime/config/test edits if reverting code; preserve unrelated local changes.

Deployment: service restarted after reply queues became idle. The running admin
state reports scheduled_speech_enabled=true and the new inflight counter;
health returns ok=true. At deployment the next slot is 2026-11-22 21:30 +08:00.
No past slots were backfilled and no manual QQ test send was performed.

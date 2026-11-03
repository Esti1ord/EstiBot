# D24 — Persistent local-context stall recovery

Date: 2026-11-04. Baseline: `c7cba2a` plus the pre-existing, uncommitted event-loop
watchdog. User requested investigation and elimination of visible group failures.
This is an availability repair, not a conversation/model experiment.

## Evidence and diagnosis boundaries

At 23:33:59 and 23:34:57 on November 3, prompt construction raised `TimedOut`
in the planning stage. Reply queue delay was 3–4 ms; model generation never began.
At 01:39 and 01:42 on November 4, subsequent requests failed with `context_busy`:
the original native workers still owned their slots. The event loop, inbound
transport and health endpoint remained responsive. Admin state reads timed out.
The process did not restart automatically because the existing watchdog monitored
only event-loop progress, which D19's off-loop isolation successfully preserved.

Independent processes read the same existing fact/episode stores successfully
(up to 48 ms), built both selected contexts in 45/94 ms and built admin state in
37 ms. These are local-only operations, without model requests or QQ sends. They
support a persistent process-local stall, not a corrupt database or a slow GPT
response. Historical D19 stacks identify SQLite read-open in the same path, but
this recurrence's exact native mutex owner remains unconfirmed: OS ptrace policy
prevented live thread attachment. No policy was weakened. Python is 3.13.9 with
SQLite 3.51.0, serialized/threadsafe build. Do not claim an exact native root fix.

An earlier 21:55 completion-format rejection is a distinct model output failure;
it must not be conflated with this storage incident. No unvalidated format bypass
or model-budget change is included here.

## Implementation and rationale

Retain the 10-second reply wait and actual worker ownership. Track monotonic age
of unfinished bounded callbacks. A lifespan-owned watchdog monitors only prompt
workers: after 120 seconds, checked at five-second intervals, record code-only
thread stacks and exit 70. Existing systemd recovery restarts the service after
five seconds. Late completion before that deadline clears age tracking and does
not restart. Normal shutdown stops the monitor first. Model calls, queue depth,
stat reads and provider deadlines are outside this recovery condition.

This closes the operational gap where isolated native work could remain stuck
forever while basic health looked healthy. A restart can interrupt unrelated
in-memory work; the long recovery threshold limits this to persistent local
stalls. It does not retry/send old group messages. Committed storage, deletion,
group separation, model routing and private/proactive settings are preserved.

## Validation and rollout

Initial focused gate: 30 tests passed, including a real subprocess terminated by
the recovery callback and no invented chat/group sentinels in its diagnostic.
Final expanded results and deployment verification follow below. No synthetic QQ
message or provider call is used for verification. Unrelated workspace changes
remain outside the commit.

Rollback: inverse only this phase's scoped commit and restart the existing bridge;
never reset the dirty workspace or delete memory. Disabling this recovery restores
the D19 limitation: transport can stay online while local workers remain stuck.
On recurrence, inspect the captured code stacks before changing SQLite/runtime
versions or storage code. Long-term absence of recurrence is not yet established.

Final expanded gate: **149 passed**, exit zero (21.19 seconds), covering context
recovery, bounded work, reply isolation/inflight, existing loop watchdog, episodic
and organization lifecycle, availability, stat and connection closure. Compilation
and diff checks passed. Test log: `/tmp/esti-context-recovery-final-tests.log`.

## Deployment result

Implementation commit: `98fbb18`. The old process also stalled during graceful
shutdown; systemd completed the existing 90-second stop deadline and replaced it.
New service active since 2026-11-04 01:55:01 CST. Three subsequent admin samples
completed in 0.305, 0.211 and 0.278 seconds, all connected/online with fresh
heartbeat and zero queued/active replies. No automatic restarts after startup.
Private environment digest unchanged. Post-start journal inspection found no new
error/recovery events, and a background text call completed again. No natural
direct reply was observed in this short verification window; no synthetic QQ
messages were sent. Local artifacts: `/tmp/esti-context-recovery-rollout/`.

The current incident is operationally cleared and persistent context stalls now
have bounded recovery. The underlying SQLite/native stall remains an explicit
open diagnosis; a future occurrence will produce code-stack evidence before
automatic restart. Do not present this as proof of permanent root-cause removal.

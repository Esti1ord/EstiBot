# Phase 6B: lifecycle observations and obsolete controls

The existing direct request wrapper is the sole activity owner. Reuse the private
inflight name as group-to-request-owner sets, register on entry and release on all
exits. It remains accurate for queue processing and compatibility callers, even
when two requests overlap. Admin and participation shadow consume this same owner;
no second scheduler truth or admission rule is introduced. Send exceptions go
through the existing unified result/counter/trace function, then re-raise the
original exception; finally still removes only the current marker.

Remove the unused global lock. Retire four ignored proactive score/burst env
values and stop passing them from runtime. Old helper keywords remain accepted
with defaults for compatibility, explicitly documented as unused. Stop parsing
the ignored self-learning allowlist; retain its compatibility DTO field empty.
.env.example labels all-group memory scope flags as ignored and removes misleading
active knobs. Do not restore allowlists, @ cooldowns or old participation scoring.
The queued process_reply_intent wrapper's contract remains process-next, as its
docstring states; its ignored argument is retained for existing callers.

Measured legacy/envelope direct search evidence policy occurred in both rules
and response strategy. Keep one common rules owner and remove its response-strategy
copy, including custom-role composition. Social compiler already selects its own
compact policy, so tests preserve its zero copies of legacy text and factual
invariants. Transcript/native policy owners are unchanged.

202 regressions pass, including overlapping request ownership/cancel, send-error
single traces/counters, admin privacy, compatibility kwargs, ignored malformed env
values, duplicate-policy absence and retained rules, direct context and uniform
group permissions. All local/synthetic. No new paid call, deployment or commit.
Use reverse-checked implementation.patch after undoing later runtime patches.

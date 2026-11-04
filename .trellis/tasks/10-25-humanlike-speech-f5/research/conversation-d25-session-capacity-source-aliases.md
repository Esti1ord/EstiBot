# D25 — Session capacity and source-reference repair

Date: 2026-11-04. Baseline `f8e3d11` plus the existing unrelated workspace edits.
The user requested fixes for recent visible reply failures and removal of
unnecessary restrictions. This phase changes input/protocol handling only.

## Evidence and scope

Two controller failures reached 130/131 messages after tool use; serialized input
was 149305/156250 characters, still below the existing 160000-character budget.
The initial-snapshot 128-message bound was incorrectly reused as a growing
session bound. The native HTTP path has no corresponding message-count limit.

The other failed reply underwent three rejected understanding submissions. Each
cited valid visible history ordinals where the validator expected raw IDs. Once
that mismatch was repaired, the same payload also identified an unresolved
person with `ref="unknown"`; rejecting that instead of retaining an unknown
would still fail the request. The original three attempts were rechecked locally
against their captured catalog: no ordinal mapping rejected all three; mapped
references plus unknown normalization accepted all three. No provider request,
QQ send or raw chat copy was used. This establishes protocol compatibility, not
human-rated semantic accuracy. The initial failing local probe is retained as
negative evidence: alias-only repair still failed person validation.

## Changes and boundaries

Remove the native-session count veto, including its arrival and final-recheck
branches. Preserve existing initial-history selection, serialized character
budget, calls/rounds/tokens/deadlines and all source/tool pairs. No context or
message deletion is used to bypass the count. Diagnostic events keep actual
message count but no longer claim a session message-count limit.

One target-owned evidence alias resolver is shared by understanding and speech
intent. Only exact fully-visible ordinals already tied to authorized current
request messages normalize to IDs. Ambiguous aliases are rejected. This does not
extend sending targets or permit cross-group/hidden/recalled evidence. Explicit
unknown person markers normalize to the existing unknown entity; labels remain
unchanged and no speaker identity is inferred. Other invalid account references
still fail. Shared protocols are updated without adding behavioral style rules.

The 10-second primary timeout/fallback policy remains as explicitly selected by
the user. Successful fallback HTTP calls can still encounter protocol failures;
no model availability, timeout or output-limit change is needed for these fixes.

## Validation and rollout

Initial focused gate: 82 passed. Expanded source/controller/reply-action gate:
207 passed. Final affected-path validation and production results follow below.
Invented fixtures cover a controller tool session growing past 128, exact native
HTTP transmission, retained history/tool results, character budget rejection,
unknown identity, source membership and alias collisions.

Rollback: inverse only this phase's implementation commit and restart the bridge.
Keep unrelated voice/watchdog changes, private configuration and memory stores.
No new service, auxiliary model, enrollment or proactive/private permission.

Final affected-path regression: **360 passed**, exit zero, 16.40 seconds. Covers
controller/session budget, understanding, speech intent, send controls, answer
agent, controller/intent runtime wiring, transcript/cache/focus and view projection.
Compilation and diff checks passed. Log: `/tmp/esti-source-capacity-release-tests.log`.
The first expanded invocation named a nonexistent test file and collected no
tests; the corrected invocation above is the authoritative final gate.

## Deployment verification

Implementation commit: `d6ebcc5`. Waited for active replies to drain, then restarted
the existing bridge; active since 2026-11-04 17:19:13 CST. Three health/admin
samples passed in 0.242, 0.106 and 0.107 seconds with QQ connected/online and fresh
heartbeat. Environment digest unchanged; private/proactive speech remains off.
No automatic restart after deployment. By 17:20:52, journal metadata recorded two
successful natural direct replies and 17 successful model calls, with no new
reply failure or service error marker in the inspected interval. This is a short
operational check, not proof of long-term semantic quality. No diagnostic QQ
messages were sent. Temporary rollout artifacts: `/tmp/esti-source-capacity-rollout/`.

# Drawing preparation follows the primary text route

## Scope and decision

The user requested replacing official DeepSeek for drawing prompt preparation
with the current ShanghaiTech DS primary model. Change only the rewrite Route
in runtime DRAW_CLIENT initialization from FALLBACK_MODEL fields to PRIMARY_MODEL
fields. It now uses `ShanghaiTech/DeepSeek-V4.1-Flash` and its dedicated credential.
The drawing route retains its separately configured credentials and
`gpt-image-2.5`; official DeepSeek remains the first chat backup.

The preparation prompt, review contract, single same-group lookup, empty-input
free composition, source validity, 10-second deadline, failure notice, per-group
single flight and quota behavior are unchanged. No automatic review bypass or
additional provider retry is introduced. Future primary changes also change the
rewrite route at service restart; this is deliberate primary-route ownership.

## Verification

94 tests passed in `test_draw_command.py`, `test_draw_context.py` and
`test_draw_review.py` with the project SQLite preload. No real image or QQ
message was produced by the probes.

Four actual synthetic `Client.refine` calls used the configured primary route:

| Case | Result | Seconds |
| --- | --- | --- |
| Specified invented animal scene | Preparation unavailable at deadline | 10.006 |
| Empty description/free choice | Preparation unavailable at deadline | 10.014 |
| Application-disallowed portrait category | Correct `content_blocked` verdict | 1.778 |
| One repeat of the specified scene | Approved prompt, required subject/color/style attributes retained | 1.301 |

Negative evidence is retained: the new route can exceed the requested preparation
budget, as seen in the preceding general API assessment. The successful repeat
confirms protocol/prompt compatibility but does not establish reliability. Empty
input success was not demonstrated by this live sample; its existing offline
contract passed. No timeout or policy adjustment was made to improve these results.

## Activation / rollback

Deploy the scoped commit only after reply, draw (including retained jobs), voice,
fun and OneBot calls are idle; restart qq-bot only. Verify health and online
heartbeat. The existing private configuration is unchanged. Reverting the one
rewrite-route line to FALLBACK_MODEL fields and restarting restores the old
preparation provider while leaving the drawing channel untouched.

# Three-route chat model and restored commands

## Request and baseline

The user selected this order: `ShanghaiTech/DeepSeek-V4.1-Flash`, existing
`deepseek-flash`, then `gpt-6.1-sol`. The first and third models share a compatible
API endpoint but have different credential references. Baseline code: `eb0c2cf`.
The user also requested restoring `/stat` and `/屏蔽` alongside existing tools.

## Implementation

- An optional SECOND_FALLBACK route follows the existing VICE route in both
  ordinary HTTP generation and native tools/subagent completion.
- Restricted failover eligibility is unchanged: 503, direct network errors and
  configured direct timeout/408. Native requests retain their advanced route
  during tool continuations and reset for the next incoming request.
- The final editor follows the actual selected model. Both backups retain the
  accounting phase `fallback`; their route identities remain separate.
- Standard guarded generation permits one attempt per configured route per pass,
  with the existing single repair pass. Native token/attempt/time budgets remain.
- `/stat` and admin API routes display the second backup separately.
- Exact status commands and operator-only group-local block/unblock commands
  bypass model admission. Model tools and daily-luck commands remain available;
  draw/voice/context/fun command entrypoints remain retired.
- Drawing now accepts explicit endpoint/key references, preserving its existing
  credentials when the primary text model moves to a chat-only key. Image
  recognition and drawing models are unchanged.

## Validation

The old GPT credential returned HTTP 503 for the requested model. After the user
added the dedicated credential, a synthetic request successfully called a probe
tool in 6.88 seconds. This used invented input only and produced no QQ output.
This is a connectivity/tool-schema check, not a claim of sustained latency.

363 focused tests passed across three-route fallback, restored ingress, existing
fallback/timeout/network behavior, answer agent, subagent, API status, status
formatting, action tools, moderation, daily luck, compression, naturalness guard
and drawing. The native three-route test covers unknown-usage charges for both
failed providers with the real shared budget and preserves tool results.

## Activation and rollback

Before activation, save the ignored deployment configuration privately (0600).
Change primary model/key and populate second fallback from the old primary;
retain VICE unchanged and pin drawing to its old transport/key. Wait for reply,
image, voice, fun and OneBot tasks to be idle, then restart only qq-bot. Verify
health, confirmed online heartbeat, ordered routes and image-route invariance.

Rollback uses the private configuration snapshot to restore the old primary and
disable the optional third route. Source rollback can revert the scoped
implementation commit; unrelated existing workspace edits are excluded.
No credentials, channel URLs, group identifiers or chat data belong in this file.

## Activation result

Implementation commit: `26c78de`. Activated on 2026-11-17 after all reply, media,
fun and OneBot work was idle. A 0600 private rollback snapshot was saved before
the configuration update. Only qq-bot was restarted; NapCat was left running.
Health is OK, online state is confirmed, heartbeat is current and event errors
are zero. Admin API reports all three text routes configured and ready in the
requested order, and the status renderer includes all three model names.
Drawing keeps `gpt-image-2.5`; vision routes retain their prior model/key settings.
The initial live status correctly shows the new primary as unknown until a
recorded runtime call occurs; the separate synthetic probe is not fabricated
into a production availability observation. Recent service journal inspection
found no traceback, syntax, import, name or server ERROR markers.
After the final admin metadata change, 63 targeted checks passed again.

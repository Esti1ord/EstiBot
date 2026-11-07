# Image waiting and requirement-preserving refinement — 2026-11-07

## Problem and evidence

The user asked whether 90-second drawing failures meant generation was still
working, and requested removal of that limit for normally progressing work.
The user then explicitly increased preparation to ten seconds and asked for
wording refinement without changes to the requested picture content.

Two recent image requests hit the old total deadline at approximately
90,000 ms. One had received HTTP 200 headers; the other had not recorded a
response status. Their logs cannot determine whether the provider was still
computing, stalled, or slow to transfer. Headers alone are not a finished image.
Successful calls included an 89.374-second generation, close to the old cutoff.

One invented-image transport probe used the existing channel, model and request
parameters, with an explicit diagnostic-only 240-second ceiling. It recorded
only response timing, byte counts and decode status. HTTP 200 headers and the
first bytes arrived at **51.292 seconds**; the result completed at **53.335
seconds**, with 316 chunks and 5,216,331 response bytes. No whitespace heartbeat
chunks were observed. Pixel validation succeeded.

This proves that a working request can be silent while waiting for the image.
It does not prove that the two old cancelled requests would eventually have
succeeded, or that every slow request is still computing. The synchronous
endpoint provides no rendering progress or job-status handle in this observed
response. No real group images/history were replayed and no QQ messages were
sent by the probe.

## Implementation

### Generation and task lifetime

- `image_generation.Client.image_timeout` now defaults to `None`, removing the
  fixed 90-second image total deadline.
- `draw_command.SingleFlight.timeout` now defaults to `None`, removing the
  separate 145-second outer deadline that would otherwise still cancel a
  working request. Explicit finite constructor overrides remain supported.
- Image HTTP timeouts are connect=10, pool=10, write=30, read inactivity=300
  seconds. Data arriving on the connection resets the read timer. Total image
  time can exceed five minutes while data continues arriving.
- A five-minute silent interval is treated as no network response, not proof
  that the model stopped computing. The longer bound avoids indefinite silent
  ownership when no task-status protocol is available. It can still stop an
  upstream calculation that remains completely silent longer than five minutes.
- Fixed diagnostic stages distinguish connection, upload, pool, waiting for
  headers, receiving the body, and explicit total-deadline expiry. These reuse
  `GenerationError.stage` and the existing content-safe runtime `error_stage`.

Per-group single flight, no waiting slots, one paid attempt, no automatic
retry, byte/pixel caps, same-group source checks, recall suppression and
shutdown cancellation remain intact. No new queue or status polling is added.
Preparation and platform sends keep their separate bounds. Cancelling the
local request does not guarantee cancellation at the supplier.

### Preparation and wording

`draw_context.PREPARATION_SECONDS=10.0` owns the shared allowance for quote
hydration, local context, optional lookup and both possible rewrite calls.
`Client.rewrite_timeout` uses that same default; runtime passes the remaining
time, so the model does not silently keep a five-second cap or start another
ten seconds after lookup. Quote hydration stays at most one second and the
separate admission acknowledgment stays at most five seconds.

Both `REFINE_POLICY` and `draw_context.POLICY` now preserve the user's content,
subjects, counts, relationships, style, lettering and exclusions. They remove
permission to add composition, environment, lighting, invented appearance or
story. Relevant context may resolve the user's references; unrelated history
must not add scene content. An absent description retains the user's earlier
explicit permission for free composition.

This is a model instruction change, not a claimed formal guarantee of semantic
equivalence. No extra rewriting judge, filtering pass or automatic paid retry
was added.

## Verification

```bash
venv/bin/python -m pytest -q tests/test_draw_transport_timeouts.py tests/test_draw_command.py tests/test_draw_context.py tests/test_draw_group_tools.py
```

Result: **89 passed**. New tests use actual loopback HTTP to prove that chunks
keep a transfer alive beyond its inactivity interval, and that silent headers,
stalled bodies and disconnects fail once with the correct stage. They also
verify connection/write/pool classification and shutdown cleanup. Existing
tests cover group concurrency, recall, pixel validation, optional lookup and
the shared preparation deadline. The initial loopback fixture teardown hung
because Python 3.13 server shutdown waits for open client connections; closing
handler tasks before awaiting server closure fixed the fixture. An old
five-second test expectation was updated to the authorized ten-second contract.

Two invented live refinement checks completed in **722 ms** and **944 ms**.
The first preserved two black cats, watercolor, white background and no text
despite unrelated chat topics. The second resolved a referenced orange cat and
white tail ring while preserving side view, pencil line art and no background.
No pictures were generated for these two wording checks. These small checks
establish observed behavior only, not universal content-preservation accuracy.

## Deployment, privacy and rollback

Deploy after checking active reply/image owners, restart `qq-bot.service`, then
verify health, OneBot heartbeat and unchanged model routes. This change uses the
existing `gpt-image-2.5` channel and credentials; private/proactive speech stays
disabled. Private aggregate probe results remain in ignored `logs/`; this
document contains no group identifiers, user requests, supplier URLs or keys.

Rollback reverts this scoped implementation commit and restarts after active
work drains. It restores the old image/outer deadlines, five-second preparation
and previous rewrite instructions. It must not revert the separately deployed
model upgrades or unrelated workspace changes. Review natural traffic for
failures by stage; do not infer provider compute state from a timeout alone.

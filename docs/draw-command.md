# Image generation with /draw

Use `/draw <description>` in a group; mentioning the bot is optional. For example:
`/draw a small blue paper boat, watercolor, no text`. The result mentions the
requester and attaches one image in the original group. Once accepted, the bot
replies to the command message with `任务收到，生成中。` before model work. An empty
`/draw` lets the refinement model freely invent a concrete image prompt. For edits, ask the bot to modify an image in the current turn's image directory.

Each group has one independent active request and **two FIFO waiting slots**. Different
groups can generate concurrently, including their preparation and resend state.
Queued requests start in arrival order, with quota checked when each starts.
Once both waiting slots are full, further requests receive a busy notice and are not run. Normal conversation and `/speak` use their own
processing owners; only the existing per-group outbound rate limit is shared.

DeepSeek Flash prepares the image prompt within **one shared ten-second budget**.
It receives the command, requester/mention identities, a verified explicit quote
and up to 20 recent messages from this group. Source labels distinguish authors,
quoted people, and same-name accounts. No full chat prompt or entire archive is
loaded. An empty command can take inspiration from recent conversation or freely
invent a scene.

The model can finish immediately or make **one** read-only local lookup using
`search_history` or `query_history`, then finish the prompt. It
chooses whether/what to query; there is no topic-keyword routing or planning
model. Quotes, context assembly, lookup and the maximum two model calls share
the ten seconds after acknowledgment. Existing memory switches remain effective.
Only the completed visual prompt goes to the image provider, not the context
bundle, raw conversation or internal account labels. If preparation cannot finish,
the bot sends a failure notice and does not generate from unresolved shorthand.

With a description, refinement only improves wording and resolves relevant
references. It preserves content, number, relationships, style and explicit
constraints; it must not invent composition, lighting, scenery, appearance or
story. Empty `/draw` remains the explicit free-composition exception.

The deployed image call uses `gpt-image-2.5`, one image and no automatic
retry/fallback. It has **no fixed generation or overall job deadline**. Network
timeouts are 10 seconds for connection/pool, 30 for writing, and 300 seconds of
read inactivity. Received data resets the read timer; continued transfer may
exceed 300 seconds overall. Silence does not reveal whether the provider is
still rendering; the inactivity limit bounds an unresponsive connection, not
model computation. The supplier previously returned 1536×1024 despite
a 1024×1024 request; actual dimensions are validated for safety, not equality.
The tested client completed refinement in 0.743 seconds and generation in 18.752
seconds on 2026-11-05. This is one measurement, not a latency guarantee.
That measurement used the earlier `gpt-image-2` deployment. The 2026-11-07
`gpt-image-2.5` compatibility call completed in 21.218 seconds; see the
[upgrade record](draw-model-upgrade-2026-11-07.md).

If delivery fails or cannot be confirmed, the bot keeps the latest such result
in memory for up to ten minutes. The same requester can use `/draw 重发` in the
same group to resend it without another model call. Confirm actual non-delivery
before resending after an uncertain receipt. Only one retained result exists
per group; a later completed image in that group can replace it. Restart, expiration or a
recall in its group clears it. Successful delivery clears the retained image.
No generated image cache is written to disk by the bot.

`/stat` includes the image model, its recent observed availability/error and
latency, plus the image-generation switch. It reads existing call records and
does not spend an image request on a health probe. With no recent observation,
availability is shown as pending confirmation.

After confirmed delivery, the final refined prompt becomes the image's content
description in this group's recent context and searchable local history, under
the actual sent message ID. It is labelled as a drawing prompt, rather than an
independent inspection of the resulting pixels. No extra recognition/model call
or text message is needed. Mention metadata remains searchable. Ordinary context
and archive text bounds still apply. Failed or unconfirmed sends, and results
whose source was invalidated during sending, do not add the description. Manual
resend carries the original prompt together with the retained image. Existing
group separation, source deletion and recall exclusions continue to apply.

The main answering model also has a `draw(description, reference_images?)` tool. During an ordinary
addressed conversation it can recognize requests for illustrations, posters or
free creation without requiring `/draw`. The model selects whether to use it;
the tool description explains suitable cases and distinguishes generation from
image recognition. For editing, the model selects one or two numbered reference images;
the runtime sends their PNGs with the refined prompt to `/v1/images/edits`.
Omitting references keeps the text-only `/v1/images/generations` request. The runtime binds
the group and requester to the current message. The same preparation, acceptance
notice, generation, delivery and image-description path is used. Tool admission
returns immediately with `accepted`, `queued`, `busy`, `duplicate`, `invalid_arguments` or `unavailable`;
acceptance does not mean that pixels are already generated. The main reply does
not wait for image generation. Command and tool submissions share the group
slot and source-message dedup. Optional participation must be decided before
dispatch; proactive opportunities and read-only subagents do not get this tool.

## Configuration and operations

- `DRAW_ENABLED=false` by default; set `true` in the private `.env` and restart
  `qq-bot.service` to enable in all accessible groups. Private messages stay off.
- `DRAW_MODEL=gpt-image-2` by default; the current private deployment explicitly
  selects `gpt-image-2.5`.
- Images reuse the canonical **primary text** route's URL/API key, not the OCR
  route. Refinement reuses the canonical fallback text route (currently
  `deepseek-flash`) without changing ordinary reply fallback behavior.
- Existing Pillow and httpx dependencies are used; no image SDK is required.
- The protected `/admin/state` and authorized detailed `/health` add `draw.enabled`, `draw.busy`, `draw.waiting`
  (total queued across groups), `draw.retained_result`, `draw.active_groups`, and
  `draw.retained_groups`; no content or identifiers are exposed.
- Usage purposes are `draw_prompt` and `image_generation`. Unknown relay pricing
  remains unknown. `draw_command` runtime events report success/fixed error
  categories and duration; no prompt, response body or base64 is logged.
- Invalid-image failures now include a fixed `error_stage` for response shape,
  image field, encoded size, Base64, decoded size, pixel decoding/bounds or PNG
  output size. An HTTP 200 JSON body with invalid pixels is recorded as an
  invalid response rather than invalid JSON. No failed image body is retained.
- Rollback: set `DRAW_ENABLED=false` and restart after current work finishes.
  Restart cancels local work; it cannot guarantee cancelling a provider request
  already accepted upstream. Do not automatically reissue such a request.

Generation responses are capped at 16 MiB, decoded input/output at 10 MiB and
16 million pixels. Only actual PNG/JPEG/WebP bytes are decoded, then re-encoded
as a metadata-free PNG. Provider-returned URLs are not fetched. Preparation,
connection and platform send retain their separate bounds. Source validity is checked after awaits
and immediately before dispatch; recalls invalidate the group epoch and suppress
late results. A send already handed to QQ cannot be retroactively prevented.

See [the waiting and refinement update](draw-wait-and-refinement-2026-11-07.md)
for transport evidence, failure-stage diagnostics and rollback.

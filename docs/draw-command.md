# Image generation with /draw

Use `/draw <description>` in a group; mentioning the bot is optional. For example:
`/draw a small blue paper boat, watercolor, no text`. The result mentions the
requester and attaches one image in the original group. Once accepted, the bot
replies to the command message with `任务收到，生成中。` before model work. An empty
`/draw` lets the refinement model freely invent a concrete image prompt. This is text-to-image, not image editing or recognition of attachments.

There is one global active request across all groups and **no waiting slot**.
While occupied, later requests receive `上一张还在画，等画完再叫我吧。` and end.
They are never generated later. Normal conversation and `/speak` use their own
processing owners; only the existing per-group outbound rate limit is shared.

A short DeepSeek Flash call refines the description (five-second budget). Failure
uses the original description when provided. For an empty command, the model
chooses the subject, setting, style and composition; if this call fails, the bot
reports failure without calling the image API with an empty prompt. The original
requirements, when provided, remain in the final
image prompt. Only the command and an explicitly quoted, resolved same-group text
are used; normal chat prompts, history retrieval and tools are not run.

The image call uses `gpt-image-2` with a separate 90-second budget, one image and
no automatic retry/fallback. The supplier previously returned 1536×1024 despite
a 1024×1024 request; actual dimensions are validated for safety, not equality.
The tested client completed refinement in 0.743 seconds and generation in 18.752
seconds on 2026-11-05. This is one measurement, not a latency guarantee.

If delivery fails or cannot be confirmed, the bot keeps the latest such result
in memory for up to ten minutes. The same requester can use `/draw 重发` in the
same group to resend it without another model call. Confirm actual non-delivery
before resending after an uncertain receipt. Only one retained result exists
process-wide; a later completed image can replace it. Restart, expiration or a
recall in its group clears it. Successful delivery clears the retained image.
No generated image cache is written to disk by the bot.

## Configuration and operations

- `DRAW_ENABLED=false` by default; set `true` in the private `.env` and restart
  `qq-bot.service` to enable in all accessible groups. Private messages stay off.
- `DRAW_MODEL=gpt-image-2` by default.
- Images reuse the canonical **primary text** route's URL/API key, not the OCR
  route. Refinement reuses the canonical fallback text route (currently
  `deepseek-flash`) without changing ordinary reply fallback behavior.
- Existing Pillow and httpx dependencies are used; no image SDK is required.
- The protected `/admin/state` and authorized detailed `/health` add `draw.enabled`, `draw.busy`, `draw.waiting`
  (always zero), and `draw.retained_result`; no content or identifiers are exposed.
- Usage purposes are `draw_prompt` and `image_generation`. Unknown relay pricing
  remains unknown. `draw_command` runtime events report success/fixed error
  categories and duration; no prompt, response body or base64 is logged.
- Rollback: set `DRAW_ENABLED=false` and restart after current work finishes.
  Restart cancels local work; it cannot guarantee cancelling a provider request
  already accepted upstream. Do not automatically reissue such a request.

Generation responses are capped at 16 MiB, decoded input/output at 10 MiB and
16 million pixels. Only actual PNG/JPEG/WebP bytes are decoded, then re-encoded
as a metadata-free PNG. Provider-returned URLs are not fetched. The overall task
has a 145-second cleanup/dispatch fuse. Source validity is checked after awaits
and immediately before dispatch; recalls invalidate the group epoch and suppress
late results. A send already handed to QQ cannot be retroactively prevented.

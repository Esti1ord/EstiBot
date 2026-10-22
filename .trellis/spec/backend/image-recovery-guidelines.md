# Image acquisition recovery

## 1. Scope / Trigger

Apply when changing image downloads or NapCat image resolution. This recovers
acquisition only; semantic model readiness and OCR research gates are independent.

## 2. Signatures

`image_recovery.fetch_image_with_recovery(ref, *, resolve, timeout, **fetch_options)`
returns `MediaFetchResult`. `runtime.resolve_onebot_image(file_id)` invokes the
read-only `get_image` action through the configured HTTP or reverse-WS adapter.

## 3. Contracts

- Request: `get_image` with `{"file": opaque_file_id}`; no local paths/schemes.
- Reply: `status=ok`, `retcode=0`, `data.url` nonempty string. Ignore `data.file`
  and `data.base64`; never read arbitrary NapCat paths.
- One initial GET, at most one resolution and one refreshed GET, under one total
  `OCR_DOWNLOAD_TIMEOUT` and existing scheduler fetch slot. Protocol timeout is
  additionally capped at three seconds. Cancellation must propagate.
- Reuse `fetch_onebot_image` byte/content-type/redirect/auth rules. No key may be
  forwarded to a new origin. Result retains the original reference object.
- No new config switch, persistence, raw logs, provider dispatch or prompt change.

## 4. Validation & Error Matrix

- Good URL: no protocol call.
- Missing URL, HTTP 401/403/404/410, or `redirect_not_followed` with HTTP
  302/307 plus opaque file ID: one refresh attempt. Never read or follow Location.
- Size/type/scheme rejection, other redirect status or other status: preserve
  existing failure.
- Bad protocol reply, protocol exception or unchanged URL: original failure.
- Total timeout: fixed `timeout`, cancellation: propagate, no detached retry.

## 5. Good / Base / Bad Cases

Good: expired CDN link becomes a new image URL. Base: inaccessible picture keeps
the existing unavailable placeholder. Bad: treating a local path as an image URL
or resetting the full deadline for each retry.

## 6. Tests Required

`tests/test_image_recovery.py` checks call counts, original reference identity,
auth isolation, protocol validation, path exclusion, deadline, cancellation,
HTTP/WS transport and direct/context runtime wiring. Run the existing media,
vision, scheduler, preprocessing and bridge OCR regressions as well.

## 7. Wrong vs Correct

Wrong: `Path(response['data']['file']).read_bytes()` or repeated resolver retries.
Correct: `replace(ref, url=validated_url)` followed by the existing constrained
downloader, returning `replace(result, ref=original_ref)`.

## Missing response Content-Type

Only when Content-Type is absent, use PNG/JPEG/GIF/WebP signatures on the bounded
download to select a candidate MIME type, then apply the existing allowlist.
Never override an explicit header. Signature recognition is not successful
decoding: existing preprocessing still enforces decoding and pixel limits.
`test_media_missing_content_type.py` covers absent/explicit headers, allowlists,
bounded bytes and unknown signatures. `vision.clip_result` counts its ellipsis
inside the requested character limit (`test_vision_clip_budget.py`).

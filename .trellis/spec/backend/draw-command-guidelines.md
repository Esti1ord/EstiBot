# Explicit image generation

## 1. Scope / Trigger

`/draw` is an explicit group command with one global active image request and no
waiting slots, independent of chat and speech processing. Default off; the user
approved all-group deployment and busy-drop behavior on 2026-11-05.

## 2. Signatures

- `draw_command.command_content(text) -> str | None`: exact command boundary.
- `draw_command.event_content(event) -> str | None`: removes reply headers and
  leading mentions only; never walks forwarded/nested commands.
- `SingleFlight.submit(event, epoch, run, failed) -> accepted|busy|duplicate|unavailable`.
- `image_generation.Client.refine(description, quote='') -> str`.
- `Client.generate(prompt) -> bytes`: verified, metadata-free PNG.
- Runtime owner: `submit_draw_command`, `process_draw_request`, `draw_notice`.

## 3. Contracts

`DRAW_ENABLED=false`, `DRAW_MODEL=gpt-image-2`. Image URL/credential come from the
canonical primary text route; rewrite URL/model/credential from the fallback
text route. Do not use OCR routing. Normalize the images endpoint through the
existing chat URL normalizer before replacing `/chat/completions`.

Reserve `active` synchronously before creating the task. Reject later requests
without rewrite, generation or delayed processing. Replayed IDs, including busy
ones, are suppressed for ten minutes (bounded 1024 entries). Rewrite gets five
seconds; images get 90; overall job 145. One actual image HTTP attempt, n=1.

After admission, acknowledge the original command with `任务收到，生成中。` before
model work. Bound this notice to five seconds; failed or uncertain notice delivery
does not cancel generation or cause a notice retry. Recheck source validity after
it. Busy/duplicate requests and `/draw 重发` do not emit a generation acknowledgment.

Empty `/draw` requests use the same admission path. The refinement model invents
a specific subject/setting/style/composition and its returned prompt feeds the
image model directly. Refinement failure raises `prompt_unavailable`: no empty
prompt or arbitrary hardcoded image is generated.

Keep original requirements alongside refinement when a description exists. Quote hydration verifies group
and message identity. Do not attach normal chat history, tools or role prompts.
Command routing must run before ordinary learning/context OCR.

Send `[at(original user), image(base64://verified PNG)]` in the original group
through `send_group_msg_rate_limited` with once/scope/source guard. Require an
actual message receipt for confirmed success. Outbound dedup hashes image bytes;
archives retain placeholders, never base64. Content-free usage uses `draw_prompt`
and `image_generation`, with unknown provider prices left unknown.

Only one failed-delivery image is retained in process memory, at most ten minutes.
`/draw 重发` checks original user, group and source epoch; it never invokes models.
Recall and shutdown clear retention. Recall suppresses late completion but keeps
an ongoing provider call owned until completion, preventing overlapping calls.

## 4. Validation & Error Matrix

| Input/state | Result |
| --- | --- |
| Empty command | Acknowledge, model invents prompt, generate one image |
| Active job | Busy notice, discard |
| Rewrite failure/empty/timeout | Original description if supplied; otherwise failure notice, no image call |
| Image HTTP error/timeout/invalid bytes | Brief failure notice, no retry |
| Provider URL instead of bytes | Reject, do not fetch |
| More than 16 MiB JSON / 10 MiB image / 16 MP | Reject bounded result |
| Requested/actual dimensions differ | Accept valid pixels within safety bound |
| Recall, shutdown, feature disabled before send | Suppress late result |
| Explicit rejection or uncertain receipt | Retain briefly; explicit resend only |
| Private message | Existing rejection before command processing |

## 5. Good / Base / Bad Cases

Good: group A generates while group B chats; B's draw request gets a busy notice.
Base: plain `/draw cat` produces one image plus requester mention.
Bad: a waiting queue, automatic paid retries, cross-group quotes, or using the
ordinary 15-second chat failover budget for images.

## 6. Tests Required

`tests/test_draw_command.py`: atomic admission before task start, no waiting,
replay dedup, cancellation before first coroutine step, release on timeout,
retention TTL/scope, exact parsing, actual webhook ordering, quoted commands,
cross-group quote rejection, rewrite fallback, native mock HTTP response bounds,
valid decoded pixels with mismatched size, no retries, at+image ownership,
uncertain delivery/manual resend, recall while waiting for outbound lock,
archive/dedup byte privacy, acknowledgment before model calls, acknowledgment
failure/timeout, empty-command model creativity and its failure path. Retain speak/stat/outbound/usage/archive regressions.

## 7. Wrong vs Correct

Wrong: set `active` inside the worker, allowing two submissions before it runs;
apply chat retries to the image endpoint; save raw responses for diagnosis.
Correct: reserve before `create_task`, bound one request, log only fixed outcomes
and numeric usage, keep temporary resend pixels in one expiring memory slot.

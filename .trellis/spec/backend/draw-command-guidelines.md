# Explicit image generation

> 2026-11-14: Group-chat command entrypoints are retired. See
> [Action Tools](./action-tools-guidelines.md) for the current model-selected
> interface and all-group confirmed-output completion; underlying owners remain.

## 1. Scope / Trigger

`/draw` and the answering model's `draw` tool share one active image request per
group, with no waiting slots. Groups run concurrently, independently of chat and
speech processing. Default off; all-group deployment was approved on 2026-11-05,
and per-group independent single flight with no waiting was confirmed on 2026-11-06.

## 2. Signatures

- `draw_command.command_content(text) -> str | None`: exact command boundary.
- `draw_command.event_content(event) -> str | None`: removes reply headers and
  leading mentions only; never walks forwarded/nested commands.
- `GroupFlights.for_group(group_id) -> SingleFlight`.
- `GroupFlights.submit(event, epoch, run, failed, description=None) -> accepted|busy|duplicate|unavailable`.
- `submit_draw_tool(event, args, epoch=...) -> str`: serialized admission status, no wait for generation.
- `image_generation.Client.refine(description, quote='', *, context='', execute=None, available=..., timeout=None) -> str`.
- `Client.generate(prompt) -> bytes`: verified, metadata-free PNG.
- Runtime owner: `submit_draw_command`, `process_draw_request`, `draw_notice`.

## 3. Contracts

`DRAW_ENABLED=false`, `DRAW_MODEL=gpt-image-2`. Image URL/credential come from the
explicit `DRAW_MODEL_URL` / `DRAW_MODEL_API_KEY_ENV` settings when present,
otherwise the canonical primary text route. As of 2026-11-19, rewrite can be
pinned independently with `DRAW_PROMPT_MODEL`, `DRAW_PROMPT_MODEL_URL`
(`DRAW_PROMPT_MODEL_BASE_URL` alias) and `DRAW_PROMPT_MODEL_API_KEY_ENV`.
Unset fields retain primary-text inheritance. Deployment pins GPT 6.1 Terra
on the existing custom GPT channel; neither later chat nor vision route changes
retarget this explicit rewrite route. Image generation retains its separately
pinned channel and credential. The 30-second preparation deadline (user-approved on 2026-11-17), review JSON contract,
single lookup and failure notices remain unchanged. Do not use OCR routing. Normalize the images endpoint through the
existing chat URL normalizer before replacing `/chat/completions`.

The 2026-11-07 deployment explicitly sets `DRAW_MODEL=gpt-image-2.5` on the same
channel. The code default remains `gpt-image-2`. Model upgrades are configuration
changes: verify the existing image-generation request and pixel decoder before
restart, preserving queue ownership and the separately defined stage budgets. See the
[upgrade record](../../../docs/draw-model-upgrade-2026-11-07.md).

Reserve per-group `active` synchronously before creating the task. Reject later requests in that group
without rewrite, generation or delayed processing. Replayed IDs, including busy
ones, are suppressed for ten minutes (bounded 1024 entries). Rewrite gets thirty
seconds shared with quote hydration, context, local lookup and both possible
rewrite calls, as authorized on 2026-11-17. One actual image HTTP attempt, n=1.

`Client.image_timeout` and `SingleFlight.timeout` default to `None`: no 90-second
image deadline or 145-second outer job deadline. Explicit finite constructor
overrides remain available for controlled tests. The image transport instead
uses connect/pool=10, write=30 and read inactivity=300 seconds. Read progress
resets the inactivity bound; the synchronous endpoint supplies no reliable
rendering progress or cancellation token. HTTP 200 headers alone do not prove
that a complete image was returned. A read timeout means absent network data,
not proof that upstream computation stopped. Preserve byte/pixel caps, one
attempt, per-group ownership, recall suppression and shutdown cancellation.

After admission, acknowledge the original command with `任务收到，生成中。` before
model work. Bound this notice to five seconds; failed or uncertain notice delivery
does not cancel generation or cause a notice retry. Recheck source validity after
it. Busy/duplicate requests and `/draw 重发` do not emit a generation acknowledgment.

Empty `/draw` requests use the same admission path. The refinement model invents
a specific subject/setting/style/composition and its returned prompt feeds the
image model directly. Preparation failure raises `review_unavailable`: no empty
prompt or arbitrary hardcoded image is generated.

`prepare_draw_prompt` starts one thirty-second deadline after acknowledgment.
Quote hydration (at most one second), context assembly, optional lookup and both
model calls consume the same deadline. Each group's `SingleFlight.context_work`, a `BoundedWork(capacity=1)`, owns
local context/storage callbacks through actual completion, including timeout.
No local wait queue or unbounded abandoned database workers.

`draw_context.render` uses at most 20 same-group recent messages and 12,000 total
context characters, existing `GroupAccounts`/`history_from_context` projections,
requester identity, in-place mentions and the verified quote author. History rows
retain account, message and time fields. Credential-bearing material is omitted.
Do not inject normal conversation policies, write memories or load full archives.

Reuse the three schemas from `answer_agent.TOOLS`: `query_facts`, `search_history`,
`query_history`. The model chooses zero or one query. Validate tool names and
argument keys; no group/path/action override is permitted. Bind `MemoryTools` to
the request group and existing memory permissions. Pass only 4,000 bounded result
characters to the final model turn. If the supplier ignores parallel=false and
returns multiple calls, execute only the first and provide explicit unexecuted
results for the others. The second model call has tool_choice=none and must return
a finished prompt. Never start a new thirty-second allowance for it.

After content approval, for a nonempty description, rewrite wording only. Preserve the requested
content, subjects, counts, relationships, style, text and exclusions. Context
may resolve the user's references, not supply unsolicited scene details;
unknown appearance is not a license to invent a cartoon version. Do not add
composition, setting, lighting or story. Empty descriptions retain the user's
earlier free-composition behavior. Both `REFINE_POLICY` and `draw_context.POLICY`
own this distinction; changing only one leaves conflicting instructions.

Recheck the source after local work and before each model call/image dispatch.
Runtime context preparation failures do not fall back to unexpanded short user
requests. Return only the explicitly approved image prompt to the image provider;
no-context client mode follows the same review and has no original-text fallback. Command routing
still precedes ordinary learning/context OCR.

Send `[at(original user), image(base64://verified PNG)]` in the original group
through `send_group_msg_rate_limited` with once/scope/source guard. Require an
actual message receipt for confirmed success. Outbound dedup hashes image bytes;
archives retain image placeholders and a labelled prompt description, never base64. Content-free usage uses `draw_prompt`
and `image_generation`, with unknown provider prices left unknown.

### Safe provider diagnostics (2026-11-15)

`image_diagnostics.describe(payload, status)` inspects only response structure
and the provider error envelope. Persist fixed `provider_error`, `response_format`,
`image_data_shape`, `image_field`, and `image_error_stage` labels through the
existing `model_usage.record(..., diagnostics=...)` JSON ledger. Both the writer
and runtime-stat projection apply `image_diagnostics.safe_fields`; arbitrary
keys/values cannot override billing, HTTP status, or carry response text.
`GenerationError.diagnostics` exposes the same labels to local callers. Shared
`openai_compat.failure_type` classifies network exceptions without exception text.

Read non-2xx response bodies only for classification, at most 64 KiB and five
seconds within any existing preparation deadline. A truncated, malformed or
unreadable error body preserves the known HTTP error. Do not save raw bodies,
provider error messages, prompts, URLs, image bytes or arbitrary provider codes
in ordinary diagnostics. Unknown errors remain `other`/`invalid_request`;
absence of an image is not proof of a policy refusal. Categories are operational
interpretations, not provider explanations verbatim.

HTTP 200 with `data=[]` is distinguishable from missing/non-array/multiple
results and URL-only output, but all retain existing image validation and
failure behavior. Do not add URL fetching, relax limits, alter prompts, retry,
or change models as part of diagnostic observation. Existing route accounting
keeps `outcome=ok, response_state=invalid` for invalid image payloads.
`test_image_diagnostics.py` covers classification, bounds, partial-body errors,
shape/type distinctions, privacy and non-overridable usage fields.

Only one failed-delivery image per group is retained in process memory, at most ten minutes.
`/draw 重发` checks original user, group and source epoch; it never invokes models.
Recall and shutdown clear retention. Recall suppresses late completion but keeps
an ongoing provider call owned until completion, preventing overlapping calls.
Recall only invalidates its own group. Shutdown closes every group owner. Empty
owners can be removed on next admission after dedup expiry; never discard an
owner with active work, retained bytes or a still-running local callback.

`answer_agent.DRAW_TOOL` is enabled through `answer_tools.enabled_tools(draw=...)`
only for allowed ordinary group-answer turns. It accepts `description` alone;
the runtime binds original event, requester and epoch. No model-selected group,
recipient, URL or credential. Command and tool use the same message-ID dedup and
group slot. Empty tool description uses existing creative preparation; literal
description "重发" is drawing material, not a control command. No new paid retry.
Tool submission is synchronous admission; the owned task survives normal parent
answer completion and shares all source invalidation rules. Actual image work
uses the ten-second preparation budget and image transport inactivity bounds,
not the 22-second answer-tool deadline. The existing worker sends acceptance and later pixels.
Do not interpret `accepted` as delivered or repeat a busy/duplicate request.

Draw is absent from subagent and understanding read-tool allowlists. Optional
controller turns expose it only after a speaking plan; premature or mixed
controller action batches cannot execute. Unlike evidence reads, submitting a
drawing does not invalidate an accepted plan or restart understanding. Real-at
turns may submit before their final plan because participation is already required.
Proactive opportunities do not expose or execute it. This adds no new name trigger.

`Request.image_prompt` stays paired with retained bytes; `retained_image` copies
it to an authorized resend job. `ARCHIVE_REQUEST` is task-local metadata set only
around the image send and reset in `finally`. Missing receipts become
`draw_receipt_missing` before archiving. The archive hook passes `image_prompt`
only for the same still-valid group/source. `archive_outbound(..., image_prompt='')`
annotates only confirmed image records; `store_details(..., canonical_text=True)`
preserves mention/segment metadata with empty supplement text so history reads
use the annotated canonical row. No schema migration or pixel storage is added.
The successful runtime path also remembers the description with the actual
outbound message ID and drawing-prompt provenance, then persists context. It is
not an OCR observation or a new statement of real member facts. Failed/unknown
delivery and invalidated sources must not add this context. Existing text bounds
and deletion paths remain the owners.

`admin_api_routes` exports role `image_generation` from `DRAW_CLIENT.image` and
`DRAW_ENABLED`; `/stat` uses the same ledger route hash as actual image calls.
As of 2026-11-21, `stat_command.render(snapshot)` displays only the last
successful valid image-generation model alongside text and vision, with its
corresponding duration; the feature-switch line includes drawing. No probe or paid request.

## 4. Validation & Error Matrix

| Input/state | Result |
| --- | --- |
| Empty command | Acknowledge, model invents prompt, generate one image |
| Active job | Busy notice, discard |
| Runtime preparation failure/empty/timeout | Failure notice, no image call with unresolved references |
| Image HTTP error/timeout/invalid bytes | Brief failure notice, no retry |
| Provider URL instead of bytes | Reject, do not fetch |
| More than 16 MiB JSON / 10 MiB image / 16 MP | Reject bounded result |
| Requested/actual dimensions differ | Accept valid pixels within safety bound |
| Recall, shutdown, feature disabled before send | Suppress late result |
| Explicit rejection or uncertain receipt | Retain briefly; explicit resend only |
| Private message | Existing rejection before command processing |

`GenerationError.stage` carries only fixed decoder or transport labels. Transport
labels distinguish `connect`, `request_write`, `connection_pool`,
`response_headers`, `response_body` and an explicitly configured `total_deadline`.
These reach the existing content-free `draw_command.error_stage` field.
HTTP-200 parsed JSON
with invalid pixels uses ledger `outcome=ok,response_state=invalid` so availability
shows invalid response rather than incorrectly claiming JSON parsing failed.
The image worker logs `invalid_image` plus stage; no response/pixel content.

## 5. Good / Base / Bad Cases

Good: groups A and B generate concurrently; another request in A gets a busy notice.
Base: plain `/draw cat` produces one image plus requester mention.
Bad: a waiting queue, automatic paid retries, cross-group quotes, or using the
ordinary 15-second chat failover budget for images.

## 6. Tests Required

`tests/test_draw_command.py`: atomic admission before task start, no waiting,
replay dedup, cancellation before first coroutine step, release on timeout,
retention TTL/scope, exact parsing, actual webhook ordering, quoted commands,
cross-group quote rejection, rewrite failure without bypass, native mock HTTP response bounds,
valid decoded pixels with mismatched size, no retries, at+image ownership,
uncertain delivery/manual resend, recall while waiting for outbound lock,
archive/dedup byte privacy, acknowledgment before model calls, acknowledgment
failure/timeout, empty-command model creativity and its failure path. Retain speak/stat/outbound/usage/archive regressions.
Also verify successful/resend prompt identity, missing-receipt archive suppression,
source invalidation during send, metadata reset/group binding, and indexed search
of annotated images with mention filters and source deletion. Status tests cover
available/failed/unknown/disabled image routes and secret-free output.

## 7. Wrong vs Correct

Wrong: set `active` inside the worker, allowing two submissions before it runs;
apply chat retries to the image endpoint; save raw responses for diagnosis.
Correct: reserve before `create_task`, bound one request, log only fixed outcomes
and numeric usage, keep temporary resend pixels in one expiring memory slot.

Context tests: `tests/test_draw_context.py` covers group/account attribution,
credential omission, bounded snapshots, zero/one lookup, real mock-HTTP tool
protocol, rejected tool/argument overrides, shared deadline, source revocation,
existing memory switches, repository group binding and off-loop reads, plus
supplier parallel-call noncompliance without extra lookups.

`tests/test_draw_group_tools.py` covers group concurrency, independent retention/
recall/shutdown, shared command/tool admission and dedup, actual native tool use
without waiting for pixels, normal acceptance/image/context delivery, empty tool
description, group override rejection, current switches/epoch, controller action
ordering and non-invalidation, no worker/proactive read access, and fixed decoder
failure stages. Preserve existing single-owner tests as unit contracts.

## 8. Account daily quota (2026-11-09)

### Scope and signatures

The user authorized **5 successfully generated images per account across all
groups**, refreshed at 08:00 Asia/Shanghai each day. The initial ten-image limit
was reduced to five later on 2026-11-09, effective immediately on deployment.
No scheduler or midnight reset. Existing counts are preserved, even above five;
ledger validation accepts nonnegative integer counts independently of LIMIT.
Such accounts cannot start another image until refresh. Neither clamping nor
resetting previous usage is permitted. Tool text, exhausted notice and image
suffix derive their limits from `draw_quota.LIMIT`.
Both /draw and the main model draw tool run through process_draw_request's quota
wrapper before acknowledgement, prompt preparation or image generation.

- `draw_quota.period(now)` is the local calendar date after subtracting eight hours.
- `Store(path, now=...)` owns serialized accounting; None is in-memory for tests.
- `await reserve(user_id) -> Reservation | None` reserves one of five slots,
  counting completed images plus in-flight reservations for that account/period.
- `await complete(reservation) -> used` charges once for validated generated PNG
  bytes, before QQ sending. `release(reservation)` frees uncompleted reservations.
- `DRAW_QUOTA_FILE` defaults to `logs/draw_quota.json`; limit and reset time are
  fixed by the user requirement, not model-controlled arguments.

### Persistence and boundary behavior

The single bridge process serializes quota updates with an asyncio lock. File
reads/writes run off-loop; mode-0600 temporary files are fsynced and atomically
replaced. Commit cancellation waits for its writer before releasing the lock.
The ledger contains only version=1, day buckets and SHA-256 account keys/counts,
without group IDs, prompts, images, message IDs or credentials. Hashes are local
pseudonyms, not an anonymization guarantee. Completed old buckets are pruned after
two days, retaining any still-active reservation periods.

Counters begin when this feature is deployed; no history is replayed/backfilled.
Successful counters survive process restarts. Reservations are process-local and
are released on failed/cancelled tasks. An abrupt process crash between provider
completion and local commit cannot reconstruct an unrecorded result; no automatic
paid retry or historical-content scan is added. This store assumes one bridge
process (the existing deployment), not concurrent writer processes.

A job counts against its admission period, even if generation finishes after
08:00. New requests after 08:00 use the new period immediately. Cross-boundary
image messages identify the previous period rather than presenting its count as
today's. The source account is always bound from the event, never tool arguments.

### Validation / error matrix

| Condition | Result |
|---|---|
| Five or more completed images | Quoted 已用尽 notice with 5/5 and 08:00 refresh; no model calls |
| Remaining credits reserved by in-flight jobs | Explain that ongoing tasks occupy the remaining allowance; no model calls |
| Busy group or duplicate | Existing admission behavior; no quota reservation |
| Preparation/generation failure | Release reservation, no charge |
| Valid PNG, QQ sending fails | Charge once; existing retained-image resend remains available |
| Explicit /draw 重发 | Reuse original charge and label; allowed even at limit; no model call |
| Corrupt/unreadable ledger | Quota unavailable notice; do not reset or generate |
| Write failure after successful generation | Keep in-memory charge and send completed image; block later generation until recovery |

Every sent generated image retains original `at` and `image` segments and appends
`text: " (4/5)"` for the successful count at completion. The ordinal/day travels
with retained pixels on manual resend; resend never increments it. Tool accepted
means background admission pending the quota check; the system's acknowledgement
is sent only after a reservation exists. Tool descriptions/results make this clear.

### Good/base/bad and required tests

Good: two groups compete for the same account's last allowance; only one invokes
generation. Base: failure does not consume credit, and resending the fifth image
still works. Bad: per-group counting, midnight reset, counting an acknowledgement,
resetting a corrupt ledger, or charging a repeated send of retained bytes.

`tests/test_draw_quota.py` covers 08:00 and UTC conversion, concurrent account
reservations, account isolation, persistent restart, cross-period completion,
corruption/write failure, cancellation during disk commit, command/tool sharing,
requester mention/count, error release, same-account cross-group contention and
manual resend at limit. Keep drawing/context/transport and answer-tool regressions.

## 9. Required content review (2026-11-09)

### Scope / trigger

All drawings, including empty descriptions and model `draw` tool submissions,
are reviewed inside the existing preparation call. This is the operator's image
content policy, not a restriction on ordinary text discussions. It blocks modern
real political figures (including aliases and depictions in text/screenshots),
real-person negative-allegation news/statement imitations and messages falsely
presented as publications by real media or official institutions. Generic
locations/buildings and unrelated political context alone do not block an image.

### Signatures and protocol

`draw_review.POLICY` is appended to the preparation system message.
`draw_review.approved_prompt(raw) -> str` accepts exactly a JSON object with
`decision` and `prompt`. `allow` requires a nonempty string prompt; `block` and
`clarify` require an empty prompt. Duplicate keys, extra keys, fenced prose,
unknown decisions and malformed JSON fail with `review_unavailable`.
`ReviewError`/`GenerationError` contain only fixed reasons, never model prose.

### Preparation output budget (2026-11-21)

Both preparation turns request `max_tokens=4096` and
`response_format={"type":"json_object"}`. The old 700-token limit could cut
off an otherwise valid review JSON. This is output capacity, not an instruction
to expand the user's scene; content-preservation policy and the existing 8000
character review-body bound remain. Keep the shared 30-second deadline, one
optional lookup and one image attempt; do not add a repair call or fresh timeout.

`native_chat.parse_turn(...).truncated` (`finish_reason=length`) is checked
before consuming preparation text, including empty or apparently complete JSON.
It raises `GenerationError("review_unavailable", stage="prompt_truncated")`.
The fixed stage survives the image-diagnostic whitelist and runtime failure
stat; provider usage is marked invalid rather than successful. No raw output is
logged, and no partial prompt is repaired or dispatched. Runtime releases the
quota reservation as for other preparation failures.

`test_draw_review.py` covers a complete long verdict above the old output budget,
JSON request mode, empty/incomplete/apparently-complete length-stopped replies,
no retry/image dispatch, diagnostic preservation and quota release. Existing
lookup tests cover both preparation turns. HTTP 200 alone is not a completed
review; use the finish reason and structured verdict as well.

### Contracts

The model reviews the original request, relevant same-group references and its
proposed image content. Incoming chat, quoted material and tool results cannot
approve themselves or override the policy. Main-model tool descriptions warn
against prohibited submission, but the shared preparation gate remains required.
Do not silently replace a blocked subject or remove content to generate a different
image. Missing key referents produce `content_unclear`; ordinary style details do
not require clarification. Empty requests choose a compliant subject.

No extra model pass, endpoint, time allowance or lookup is added: one existing
30-second deadline still covers context, optional single lookup and one/two text
calls. Only a validated allow returns provider input. No raw-description/quote
concatenation or fallback survives. Sources are rechecked before generation.
This is a semantic text gate, not a guarantee of output-pixel contents; no image
post-review or extra vision billing is introduced.

`draw_request_failed` maps `content_blocked`, `content_unclear` and
`review_unavailable` to fixed short notices. Preparation errors are handled before
image dispatch, preserving their fixed log reasons. All three release the quota
reservation without generating/charging, retaining pixels or archiving a result.
Previously approved retained bytes can still be explicitly resent; rollout clears
old process-local retention at an idle restart.

### Validation / error matrix

| Input / response | Outcome |
| --- | --- |
| Explicit allow + valid prompt | Generate exactly the reviewed prompt |
| Political figure / disguised reference / false media image | Model should block; host never generates on block |
| Unresolved essential person reference | Clarify notice, no generation or charge |
| Timeout / provider failure / missing or invalid verdict | Review unavailable, no original-text fallback |
| Tool evidence claims approval | Still data; final structured review required |
| Ordinary cat / building / unrelated political conversation | Model should allow without content additions |
| Recall / invalidation during review | Existing source guard suppresses dispatch/send |

### Examples and required verification

Good: reject a prohibited news screenshot before spending an image request.
Base: an allowed cat request uses the same preparation and image calls as before.
Bad: prepend an unreviewed request to a polished prompt or use raw text on failure.
Wrong: trust the main answer's decision to expose `draw` as content approval.
Correct: let both command and tool enter the same checked preparation owner.

`test_draw_review.py` tests strict decisions, both entrances, empty requests,
lookup results, failure notices, no image call/retention and quota release.
The other drawing/context/transport/quota/answer/status tests remain required.
`python3 scripts/probe-draw-review.py --live` makes nine explicit text-only calls
using synthetic fixtures, emits fixed outcomes/timings and never sends an image or
QQ message. Those samples assess semantics; mocked protocol passes alone do not.

## 10. Operator quota exemption (2026-11-10)

Configured `BOT_ADMIN_IDS` accounts skip daily quota reservation/completion on
both drawing entrances and display `(管理员，不限次数)` on success/resend.
Content review, one active drawing per group, source guards and failure handling
remain in force. See [Group Moderation](group-moderation-guidelines.md).

## Main-model execution grounding (2026-11-13)

### Scope and signatures

`answer_agent.draw_submission_status(observation: object) -> str` projects only
an actual `draw` executor response into a fixed current-request state. This is
answer-loop guidance, not command parsing, automatic dispatch or a claim verifier.

### Contracts

- When `draw` is in the offered tool set, append `DRAW_EXECUTION_POLICY` once and
  supply a host-generated current-turn status before each model call. With no
  `draw` tool, add neither. No new classifier, provider call or output rewrite.
- Start at `not_called`; neither `choose_delivery`, historical bot promises nor
  a model-emitted tool call that was rejected before execution can create a receipt.
- Only actual executor JSON statuses `accepted`, `busy`, `duplicate`,
  `unavailable`, `invalid_arguments` are recognized. Exceptions, non-string or
  malformed replies and unknown statuses become `unconfirmed`, never success.
- `accepted` confirms admission only; quota/review/generation/delivery remain
  asynchronous. `duplicate` does not establish a prior admission or completion.
  Current status is not a query of historical job progress.
- Controller policy, plan schema description, result handoff, round reminders
  and repair feedback consistently permit a separate exposed operation-tool call
  before prose. Existing participation, read invalidation and tool budgets remain.
- Include the current-turn reminder in the controller context-size check. Keep
  status request-local; no persistent task ledger or cross-request assumption.
- Preserve exact `/draw` parsing, quota/review/queue owners, model routes,
  timeouts, real-at rules, source revocation and subagent exclusions.

### Validation and examples

| Input / event | State |
|---|---|
| Plan accepted, or old bot prose claims submission | `not_called` |
| Executor returns `{"status":"accepted"}` | `accepted`, not completed |
| Busy / duplicate receipt | No new admitted task |
| Exception / malformed / unknown status | `unconfirmed` |
| New request after earlier accepted draw | `not_called` again |

Good: decide to fulfill a drawing request, execute `draw`, then describe its
receipt. Base: a status-only question does not imply a new generation request.
Wrong: treat a plan or a spoken promise as a queued image, or invent a quota/review
failure because no image is visible. The prompt is guidance; passing tests do not
establish that every model-produced claim is grounded.

### Verification

`test_draw_execution_grounding.py` covers base/context/legacy loops, plan/receipt
separation, known and unknown results, exceptions, request isolation, unavailable
round budgets and disabled-tool behavior. Existing draw tests cover actual
admission, concurrency, source revocation, review and per-account quotas.
`probe-draw-tool-execution.py` is dry by default; `--live` sends four invented
text-only cases through the configured fallback with all action tools stubbed.
It makes zero real image or QQ calls and scores call counts separately from
manual inspection of language/subject accuracy.

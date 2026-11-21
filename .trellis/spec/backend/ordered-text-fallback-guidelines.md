# Ordered text model fallback

## Markup-only native response recovery (2026-11-21)

1. Scope: a completion has no native tool calls and its entire content is
   discarded by the existing reply-format reviewer as a tool-call tail.
2. Signature: `native_chat.parse_turn(payload) -> Turn` returns
   `ok=False, reason="invalid_tool_calls"`, retaining usage and diagnostics.
3. Contract: the existing broad failure policy may advance to the configured
   backup within the same deadline/ledger, including on the last answer round.
   Never turn prose markup into executable tool calls or create extra rounds.
4. Errors: valid native calls remain calls; usable prose plus a markup tail keeps
   the existing cleanup behavior; all-markup output is invalid. No backup or
   exhausted budget remains a classified failure, not a synthetic success.
5. Cases: fenced, inline-code and quoted markup examples remain ordinary content.
6. Tests: `test_native_output_recovery.py` covers format classification, token
   accounting, unchanged examples and same-session fallback. Related ordered
   routing tests retain disabled/restricted policy, failures and continuation.
7. Wrong: declare markup text successful, then discard it only after all rounds
   are spent. Correct: classify this transport defect before route selection ends.

## 1. Scope / Trigger

A deployment may use a primary, existing VICE route, and optional second backup.
This applies to standard HTTP text, direct HTTP text, the native answer/tool loop
and its child worker. No unsolicited participation is enabled.

## 2. Signatures

- `ModelRoutingConfig.second_fallback_{model,provider,base_url,api_key_env}`
- `text_fallback_routes(active) -> list[tuple[dict[str, str], str]]`
- `SECOND_FALLBACK_MODEL`, `SECOND_FALLBACK_MODEL_PROVIDER`,
  `SECOND_FALLBACK_MODEL_URL` (or `_BASE_URL`), `SECOND_FALLBACK_MODEL_API_KEY_ENV`
- `DRAW_MODEL_URL` (or `_BASE_URL`) and `DRAW_MODEL_API_KEY_ENV` independently
  pin drawing transport/credentials; absent overrides retain prior inheritance.

## 3. Contracts

The route order is primary → VICE → SECOND_FALLBACK. Missing optional model
means no third route. Global fallback disable still disables both backups.
Deduplicate complete route identities, including the active route. Preserve
existing failure eligibility: with the restricted policy, HTTP 503, direct
network errors and enabled direct timeout/408 fail over; 401/429 do not.
Native failover under either policy stays at the advanced route during the current
request (including tool continuations); the next request starts at primary unless
the opt-in [congestion gate](./primary-chat-congestion-guidelines.md) temporarily
skips it before sending or reserving provider budget.
The final editor uses the selected route, including `fallback2`.
Usage phase stays `primary`/`fallback`; route identity and model distinguish
backup providers. `/stat` and admin API routes show both backup models separately.
The first-pass and one repair attempt limits each allow one call per distinct
configured route. Native shared token, attempt and wall-time budgets remain
unchanged; unknown-usage failures consume their reservations.

## 4. Validation / Error Matrix

| Input | Result |
| --- | --- |
| Primary 503, VICE 503 | Attempt second backup with identical messages/tools |
| VICE 401 | Stop; do not bypass eligibility |
| VICE tool success | Continue on VICE, no third backup call |
| Second backup tool success | Continue there with tool result; reset next request |
| Global fallback disabled or duplicate route | No extra attempt |
| New primary key cannot draw | Explicit drawing key retains existing image channel |

## 5. Good / Base / Bad Cases

Good: third provider replies and the editor stays on that provider. Base: no
second-backup configuration preserves the two-route behavior. Bad: declaring a
third route while leaving a fixed two-attempt limiter, or moving drawing to a
new chat-only key.

## 6. Required Tests

`test_three_model_fallback.py` verifies text and native chains, noneligible
failures, request pinning/reset, tool context, real unknown-usage ledger charges,
route deduplication/disable, status visibility, final editor and draw-key isolation.
Existing fallback, network, compression, subagent and moderation tests remain gates.
`test_restored_command_ingress.py` verifies no-model status and operator-only,
group-local moderation with deduplication and unblock support.

## 7. Wrong vs Correct

Wrong: always choose `fallback_text_http_config()` for a nonprimary editor.
Correct: carry `fallback2` as an internal route selector while recording the
public accounting phase as `fallback`.

## Verified channel behavior (2026-11-17)

The dedicated ShanghaiTech route passed synthetic Chat Completions tool/result,
JSON and explicit-thinking probes, plus separate Responses and Anthropic probes.
Its response `model` is `deepseek-pro`; retain the requested route model for
accounting and configuration. A response alias does not attest backend identity
or justify applying official-provider pricing. The generic explicit thinking
switch already works on this custom endpoint. Do not infer unset thinking
defaults, large-context capacity or vision support from catalog metadata alone.
Observed timeout variability is not a demonstrated schema incompatibility;
retain the 15-second primary failover cap. See
`docs/research/2026-11-17-shanghaitech-api-compatibility.md` and its aggregate
results, including failed probes. No production adaptation was required.

## Measured routing deployment (2026-11-19)

The user selected ShanghaiTech Kimi -> custom GPT-6.1-Sol -> official DeepSeek
Flash. The deployed `DIRECT_PRIMARY_TIMEOUT_SECONDS=17` uses the ceiling of the
largest observed successful ShanghaiTech direct-chat p95 plus two seconds
(GLM 14.687s; Flash 13.169s). This is a bounded operating choice, not a claim that
17s covers Kimi: its full direct sessions had no observed success, and the
previous 15s deadline censors the historic distribution. Background extraction,
memory organization and drawing retain their independent existing budgets.

Deploy `MODEL_FALLBACK_503_ONLY=false` to use the existing broad failure/empty
policy; quota/auth/status failures therefore cannot silently block the next
configured route. The restricted mode remains available and keeps its old
eligibility tests. Once a route fails and the chain advances, preserve that
index for tool continuation under both policies. Keep the first empty-answer
prompt-repair opportunity before advancing. New user requests start at the
primary, subject to the existing congestion gate. Never increase or reset the
shared request deadline/token ledger to guarantee a final fallback.

`test_three_model_fallback.py` covers primary timeout/402/429/500/502/503 ->
first or second backup, identical tool context, continuation pinning and reset
on the next request. Live verification uses synthetic inputs only. Drawing
credentials, the independent official search credential reference, and vision
credential references must not accidentally follow the swapped VICE slot.


## GLM primary selection (2026-11-19 follow-up)

The user selected ShanghaiTech/GLM-5.3-Flash after relay evidence distinguished
fast GLM calls from slow Kimi calls. Keep custom GPT-6.1-Sol then official
DeepSeek Flash as fallback, with the existing 17-second primary budget and broad
fallback policy. No per-group overrides are deployed. Independent drawing
refinement, vision and image generation retain their explicit routes. A separate
synthetic day probe must not update production routing or pollute its usage ledger.

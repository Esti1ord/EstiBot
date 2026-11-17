# Ordered text model fallback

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
Native restricted-policy failover stays at the advanced route during the current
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

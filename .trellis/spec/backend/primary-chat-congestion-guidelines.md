# Primary chat congestion avoidance

## 1. Scope / Trigger

The shared primary can be overloaded by external users. The bridge avoids
repeated foreground waits, rather than blindly extending every chat timeout.
Enable only through `PRIMARY_CHAT_CONGESTION_ENABLED=true` (default false),
resolved by ModelRoutingConfig. It applies to the exact canonical primary route
identity and only when a distinct backup has ready credentials.

## 2. Signatures

- `model_congestion.Gate.acquire() -> (Lease | None, reason)`
- `Gate.finish(lease, failed: bool | None)`; None means local cancellation/unused.
- `primary_chat_gate(config, purpose) -> Gate | None`
- `/admin/state.model_routing.primary_chat_congestion`: aggregate readiness,
  active count, consecutive failures, remaining cooldown, probe state and skips.

## 3. Contracts

Two active primary chat calls maximum, no waiting slots. Two consecutive timeout,
network-error or typed HTTP 408/503 results start a 30-second cooldown. A normal
noncongestion response resets the sequence. Local cancellation does not count as
provider failure. Cooldown expiry allows one normal user-request attempt as a
recovery probe; concurrent chat uses the existing backups. No background probe
or automatic extra request is sent. A successful probe restores normal admission;
a congested probe restarts cooldown. Epochs prevent late old successes from
clearing a newer cooldown. State is ephemeral, locked across sync/async callers,
and contains no messages, user/group identifiers, credentials or prompts.

Admission covers native answering/subagents, direct HTTP answers and optional
final editing. Background memory, drawing preparation, image recognition and
actual image generation retain their separate budgets and are not capped by this
chat gate. Per-group information isolation and model-selected tools remain.

Native skips happen before ledger reservation: no phantom tokens or provider
attempts. Direct HTTP skips do not consume the scoped call count. The request
pins to the selected fallback for tool continuation. An optional editor skip
retains the accepted draft and does not increment actual model-call counters.
Model usage is recorded only for real transport attempts. Content-free
`model_route_skip` reports distinguish local admission from upstream errors.

No usable backup or disabled global fallback means the primary is not gated.
The existing 15-second primary deadline and fallback order are unchanged. Existing
401/429 and other noneligible-error behavior is unchanged.

Separately, user-approved drawing preparation is now 30 seconds total, including
quote/context retrieval, optional one lookup and one/two refinement turns. It
continues using the ShanghaiTech primary only, with the existing review and failure
notices; no fallback or per-stage deadline renewal is added.

## 4. Validation / Error Matrix

| Condition | Outcome |
| --- | --- |
| Two active primary chat calls | Third immediately uses existing fallback chain |
| Two eligible consecutive failures | 30-second cooldown; chat skips primary |
| Cooldown expires | One demand-driven probe; others use backups |
| Probe fails with congestion | Cooldown restarts |
| Old request succeeds after newer cooldown opens | Cooldown remains |
| Cancellation or exhausted ledger | Slot released; no failure manufactured |
| Missing backup / switch off | Original behavior |
| Drawing exceeds 30 seconds | Existing review-unavailable notice, quota released |

## 5. Good / Base / Bad Cases

Good: primary cooldown skips HTTP and preserves the original tool conversation on
the backup. Base: the feature is disabled and prior routing is unchanged. Bad:
starting a speculative primary request alongside a backup, charging a full token
reservation for a skipped call, or treating local cancellation as a timeout.

## 6. Tests Required

`test_model_congestion.py` verifies concurrency, cooldown, probe success/failure,
late completion, cancellation and explicit configuration. Runtime tests cover
skipped native ledger charges, same-request tool state, reset/recovery, sync
attempt limits, cancellation cleanup, scope/bypass and optional editor accounting.
Drawing tests assert 30-second remaining budgets and retain scaled real shared-
deadline/source-invalidity tests.

## 7. Wrong vs Correct

Wrong: reserve 8192 output tokens, discover the primary is in cooldown, then settle
an unknown-usage failure. Correct: acquire admission first; a skipped route spends
neither an HTTP call nor a provider reservation.

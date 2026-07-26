# Phase 11: Semantic OCR Output-Token Budget Ablation

## Phase Goal

Determine whether the semantic image provider's generation-token ceiling can be
reduced without losing required text or visual information. This phase changes
only the request `max_tokens` budget in an invented-image benchmark and does not
change production configuration or output clipping.

## Goal Alignment and Production Evidence

The active goal is OCR latency and reliability. The current production
`OCR_MAX_RESULT_CHARS=800` derives a 664-token request ceiling. On 25 successful
production semantic image events observed during the day:

- result length minimum/P50/P90/max was 45/85/540/795 characters;
- 15 results were at most 120 characters;
- six results exceeded 400 characters.

The median suggests excess headroom, but the long tail makes an immediate cap
reduction unsafe. A controlled quality/latency ablation is required.

Baseline commit:

`20cffffe7b0b0a4c97174aabd904155c6499002d`.

## Single Changed Variable

| Condition | Request token ceiling | Role |
|---|---:|---|
| U0 | 664 | Current control derived from 800 characters |
| U1 | 448 | Moderate treatment |
| U2 | 320 | Aggressive treatment |

All conditions keep the same 800-character post-response clip, provider, model,
endpoint, credential route, prompt, 30-second total deadline, 8 MP / 4 MiB
prepared payload, fixture source, call schedule, fallback-disabled benchmark
path, scoring, and output privacy.

## Disjoint Invented Fixture Bank

Four deterministic fixtures use seeds and expected content not present in
Phases 7 or 8:

1. a dense multilingual operations board with ordered top-to-bottom text;
2. a multi-node colored flow diagram with arrows and terminal code;
3. a product/status card grid with numbers, colors, positions and footer code;
4. a long receipt/timeline hybrid with Chinese rows and a final sentinel.

Every fixture includes late/bottom/right required tokens so a prematurely
truncated answer cannot pass merely by describing the first region.

## Execution Design

- Two repeats per fixture/condition: 24 explicit live provider calls.
- Condition order rotates per fixture/repeat to balance provider drift.
- Default CLI is offline and makes zero network/model/OneBot/QQ calls.
- Provider text is transient, bounded before scoring, and never printed or
  persisted.
- Output exposes only U0/U1/U2 aggregate latency, returned-length buckets,
  required/found counts, fixed errors, gate booleans, and F0...F3 count-only
  diagnostics.

## Provider Capability

The benchmark adds an optional bounded `max_output_tokens` field to the
OpenAI-compatible vision provider. Zero retains the existing derived behavior;
production builders continue passing zero. The request builder clamps explicit
values to `64..4096`. Provider identity and request bodies remain hidden.

## Frozen Advancement Gate

A treatment passes only if all are true:

1. all eight control and all eight treatment calls succeed;
2. aggregate exact-text recall is at least control and at least 0.98;
3. aggregate visual recall is at least control and at least 0.95;
4. every F0...F3 treatment text and visual found count is at least control;
5. both arms have zero forbidden claims;
6. treatment paired median latency is at least 10% lower than control;
7. treatment returned-length P90 does not exceed its effective character safety
   boundary or show a missing final sentinel;
8. privacy and service health remain valid.

If both treatments pass, select U2. Otherwise select U1 if it passes. A failed
ablation selects none and closes this output-token branch; do not rewrite gates,
drop fixtures, or rerun until stochastic success.

## Privacy, Safety, and Rollback

- All images and expected content are invented.
- No production provider configuration, runtime prompt, context, cache, direct
  wait, participation, language, send, OneBot or QQ path is mutated.
- No provider response, expected text, prompt, image bytes/hash, model/provider/
  endpoint/credential identity, timestamp, PID, URL or private ID is emitted.
- Source rollback reverts only the benchmark/provider-capability checkpoint.
- Production rollback is unnecessary because the explicit token override remains
  zero outside the benchmark.

## Tests

- request-builder tests pin derived versus explicit token behavior and clamps;
- fixture tests prove Phase-7/8 seed/token disjointness, determinism and bounds;
- schedule tests pin exact 24-call rotation;
- aggregate tests cover pass, per-fixture regression, call failure, no latency
  benefit, forbidden claim and privacy redaction;
- default CLI proves zero external calls;
- focused/adjacent/full verification and service health are required.

## Known Limitations

- Invented fixtures are not the production distribution.
- Token ceilings interact with provider tokenization and natural stopping.
- A low ceiling may have no latency effect when the model stops naturally.
- A passing benchmark would authorize only a separate production rollout phase,
  not an automatic configuration change.

## Stop Rule and Next Gate

Run the frozen live ablation once. Preserve either positive or negative evidence.
Only a passing treatment may authorize a separate Phase-12 rollout with its own
flag, rollback, deployment and aggregate monitoring.

## Pre-Live Abort Result

Phase 11 was not opened against the provider. The zero-request readiness preflight
after implementation commit `55de4e4` found that both the deployment file and
the running service used a 1,600-character result clip. The canonical provider
therefore derived a 1,264-token ceiling, not the preregistered 664-token control.
Service health was valid, the provider was ready, the total deadline remained 30
seconds, and the explicit override remained zero. Provider/model/OneBot/QQ calls
for this phase remained exactly zero.

Running U0=664 would have changed both control and treatment relative to the live
route, invalidating the single-variable comparison. Phase 11 is therefore
terminally classified as `aborted_pre_live_control_mismatch`; it selects no
treatment and makes no production change. This is not a failed stochastic live
ablation and does not authorize a rerun of the Phase-11 conditions.

The prevention requirement is an executable preflight that compares the live
provider's current result clip and derived request ceiling with the frozen
control before any request. A separately frozen Phase 12 may use the actual
1,264-token control and provider-unopened invented fixtures.

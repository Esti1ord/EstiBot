# Phase 06: Bounded Compressed-Input Acceptance Expansion

## Phase Goal

Recover valid image requests currently rejected only because their compressed
download exceeds the historical 6 MiB cap, while preserving every existing
decoded-pixel, normalized-output, concurrency, provider, prompt, participation,
and send boundary.

## Goal Alignment

Production-only systemd journal evidence contains 13 `max_bytes_exceeded` fetch
failures in the last 30 days, across nine dates, including four on 2026-07-25.
These requests never reach the already bounded preprocessing and local OCR path,
so they cannot contribute a fast direct image signal. This phase directly targets
OCR reliability and does not change group-chat participation or reply language.

## Baseline and Disproved Alternative

- 2,183 production image detections all contained both a file ID and a URL, so
  file-ID-only resolution is not the observed failure source.
- 2,274 production fetches contained 2,255 successes and 19 failures.
- Failure classes were 13 `max_bytes_exceeded`, three unsupported content types,
  two timeouts, and one HTTP error.
- Successful fetch latency was P50 353 ms, P90 686 ms, P95 785 ms, P99 1,088 ms;
  fetch latency is not the dominant Phase-6 failure mechanism.
- The deployed/default compressed-input limit is 6,291,456 bytes and is parsed
  with raw `int()`, so one invalid environment value can prevent runtime import.
- Existing downstream hard limits remain 24 MP decoded input, 8 MP normalized
  output, 4 MiB normalized bytes, fetch concurrency four, and preprocess
  concurrency two.

File-ID resolution is therefore deferred. Production baselines use only
`journalctl --user -u qq-hermes-bridge.service`; file logs are excluded because
test imports contaminate them.

## Hypothesis

Increasing only the compressed-input admission limit from 6 MiB to 16 MiB will
recover a meaningful subset of otherwise valid high-entropy or high-quality
images. Existing decoded-pixel and normalized-output limits will continue to
bound decode and provider cost, while a 32 MiB hard configuration clamp prevents
unbounded operator overrides.

## Scope and Single Variable

Changed:

- `OCR_MAX_BYTES_PER_IMAGE` default and deployed value: 6 MiB to 16 MiB;
- fail-safe integer parsing through the existing `_ocr_env_int` owner;
- hard clamp of this compressed-input value to 32 MiB;
- source-byte observability buckets refined above 4 MiB without exact sizes.

Held constant:

- URL/file-ID resolution, allowed content types, redirect policy, download
  timeout, fetch/preprocess/provider/local concurrency and scheduling;
- 24 MP decoded-input, 8 MP output-pixel, 8,192 dimension, and 4 MiB normalized
  output limits;
- local OCR, semantic provider/fallback/deadline, caches, prompt wait, prompt,
  context, final generation, participation, and send behavior.

## Controlled Boundary Probe

An invented deterministic random-RGB JPEG probe used Pillow quality 96 and
4:2:2 subsampling. No chat, QQ, OneBot, network, or private content was used.

- 3,000 x 3,000 source: 15,252,717 bytes; accepted by the proposed 16 MiB cap;
  current preprocessing returned 2,176 x 2,176 and 4,035,726 output bytes.
- 3,200 x 3,200 source: 17,334,365 bytes; above the proposed 16 MiB fetch cap.

The accepted case remains below 24 MP and is normalized below both 8 MP and
4 MiB. The rejected case demonstrates a nearby finite boundary.

## Privacy, Safety, and Rollback

- Fetch failure retains no partial bytes and returns the fixed
  `max_bytes_exceeded` error.
- Raw bytes, image hashes, references, URLs, file IDs, dimensions tied to an
  event, OCR text, provider output, endpoints, credentials, and private IDs do
  not enter logs, metrics, admin, tests, or this research record.
- Observability may expose only fixed coarse source-byte buckets.
- Rollback sets `OCR_MAX_BYTES_PER_IMAGE=6291456` and restarts the service; no
  storage or schema migration is involved.

## Tests and Gates

1. Missing or invalid values use 16 MiB; negative values clamp to the safe
   minimum; values above 32 MiB clamp to 32 MiB.
2. Fetch accepts a body above 6 MiB and at or below 16 MiB.
3. Declared and streamed bodies above 16 MiB return `max_bytes_exceeded` with no
   retained content.
4. An invented source above 6 MiB normalizes within the unchanged 8 MP / 4 MiB
   output bounds.
5. Runtime stats, Prometheus, and admin remain content-free and expose no exact
   source byte value.
6. Targeted OCR/media/config tests, affected regression, compilation, and
   `git diff --check` pass.
7. Deployment remains active with zero restart loop, health succeeds, local OCR
   is ready, and a no-send main-model probe succeeds.

## Known Limitations

- Historical journal events do not retain rejected image dimensions or content,
  so the number of the 13 failures recoverable after decode cannot be known in
  advance.
- Increasing compressed input can increase transient per-fetch memory and
  download time up to the new finite cap; concurrency remains four and the host
  currently has substantial memory headroom.
- This phase does not improve unsupported types, network timeouts, provider
  latency, or semantic-dispatch cost.

## Root-Cause Review

### 1. Root Cause Category

- **Primary: E, implicit assumption.** The historical 6 MiB compressed limit was
  treated as a safe proxy for image cost, even though compressed bytes, decoded
  pixels, and normalized provider bytes are separate resource dimensions.
- **Secondary: D, test coverage gap.** Fetch tests proved only tiny declared and
  streamed limits; they did not lock a realistic accepted-above-old-limit case,
  a nearby finite rejection, or invalid startup configuration.
- **Secondary: B, cross-layer contract.** Runtime, private deployment config,
  public examples, stats sanitization, Prometheus enums, and research gates must
  agree on the same bounded value and privacy shape.

### 2. Why Earlier Investigation Could Have Failed

1. The initial file-ID hypothesis followed an architectural TODO rather than the
   production event distribution. Production journal evidence disproved it:
   every sampled image detection already had a URL.
2. Looking only at successful-fetch latency would miss availability expressed as
   a pre-decode size rejection. Failure-class counts identified the actual target.
3. Raising only the environment value without repairing raw `int()` parsing,
   downstream-output tests, and observability enums would leave a startup and
   cross-layer drift hazard.

### 3. Prevention Mechanisms

| Priority | Mechanism | Specific Action | Status |
|---|---|---|---|
| P0 | Runtime | Parse compressed input with bounded `_ocr_env_int` | Done |
| P0 | Test | Lock 6–16 MiB acceptance, >16 MiB empty rejection, and 15 MiB normalization | Done |
| P0 | Evidence | Use production systemd journal, not pytest-contaminated file logs, for live baselines | Done |
| P1 | Observability | Split only coarse >4 MiB source buckets; retain no exact sizes/content | Done |
| P1 | Specification | Document compressed/decode/output limits as independent contracts | Done |

### 4. Systematic Expansion

- Other raw environment integer declarations may have the same import-time
  failure shape, but auditing them is a separate configuration-hardening task and
  is not mixed into this OCR experiment.
- Production efficacy still requires future real traffic: startup readiness and
  synthetic normalization prove mechanics and safety, not recovery rate among the
  13 historical failures.
- Phase selection should begin with observed production failure distributions;
  architectural backlog items are hypotheses, not evidence.

### 5. Knowledge Capture

- Backend error-handling code-spec updated with the compressed-input signature,
  bounds, error matrix, good/base/bad cases, tests, and wrong/correct parser.
- No generated `src/templates/markdown/spec` copy exists in this repository, so
  template synchronization is not applicable.

## Results

Implementation and deployment completed without changing provider, prompt,
participation, or send behavior.

Verification:

- deterministic boundary probe: 3,000 x 3,000 source 15,252,717 bytes normalized
  to 2,176 x 2,176 and 4,035,726 bytes; nearby 3,200 x 3,200 source exceeded
  16 MiB;
- initial Phase-6 fetch/preprocess/config/stats/metrics target: 132 passed;
- expanded OCR/media/model/config/observability/admin regression: 258 passed;
- documentation plus Phase-6 core recheck after long-number repair: 138 passed;
- all bridge/package modules compiled and `git diff --check` passed;
- final full suite: 2,917 passed, one skipped, and 19 unrelated failures. Seventeen
  are language-mechanics locked-state/missing-record mismatches, one requires a
  loose Git object after auto-gc packed it, and one is the existing package-wide
  runtime-independence `subprocess` assertion. No failure imports or names a
  Phase-6 changed module/test.

Deployment verification:

- service active, health successful, `NRestarts=0` and `ExecMainStatus=0`;
- deployed process environment contains exactly one 16 MiB compressed-input
  setting, checked without publishing the value or other environment content;
- local OCR initialized and prewarmed;
- no-send `/test` main-model probe returned HTTP 200, one model call, zero model
  errors, and a non-empty short reply; reply content was discarded;
- OneBot read-only `get_status` and `get_login_info` returned success with
  `online=true` and `good=true`; account identifiers were not emitted;
- no new production image fetch was observed immediately after restart, so the
  live recovery rate for historical over-limit requests remains unclaimed.

## Commit / Rollback Point

Implementation commit: `d7a33885394fc0af1997fa7b8d1f33e40d6db265`.

Operational rollback is the single `OCR_MAX_BYTES_PER_IMAGE=6291456`
configuration change plus service restart. Code rollback may revert the
implementation commit while retaining Phase 1 through Phase 5 checkpoints.

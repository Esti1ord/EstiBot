# Optimize OCR and Image Recognition Pipeline

## Goal

Turn image recognition from a slow best-effort background operation into a
bounded, useful input to group-chat replies. Direct replies should receive a
fast image-derived signal when one is available, while slow semantic vision
work must not occupy runtime capacity for minutes or write stale results into
unrelated later context.

This task supports the core group-chat behavior goal by improving whether a
reply can understand the image that triggered it. It does not change the
participation controller or final reply style in the same experiment.

## What We Know

- The current path is image reference -> constrained download -> one
  OpenAI-compatible vision request -> formatted text context.
- Recent anonymous runtime statistics show that download latency is normally
  below one second, while provider latency dominates the route.
- Since 2026-07-24, provider P50 is about 8.7 seconds and P90 about 280 seconds;
  observed maximum latency exceeds 400 seconds.
- On 2026-07-26, all 17 sampled provider calls eventually succeeded, but P50
  was about 278 seconds. This is an availability failure expressed as latency,
  not a normal recognition-quality failure.
- Direct replies currently wait 1.2 seconds for OCR. All four sampled direct
  waits on 2026-07-26 timed out, so none included image context in the prompt.
- `httpx.Client(timeout=<scalar>)` applies phase timeouts rather than one total
  request deadline. The deployed OCR timeout is 180 seconds, yet calls have
  lasted 278-417 seconds.
- Primary and fallback image models currently share the same HTTP transport
  identity. Retrying the fallback after a transport timeout does not isolate
  the failure domain.
- One semaphore currently covers both download and provider work, so slow
  provider calls can starve new direct requests.
- Images are uploaded as full base64 data without normalization, resizing,
  animated-image frame selection, long-image tiling, or content-hash caching.
- Local `rapidocr_onnxruntime`, Pillow, and OpenCV are already available in the
  current runtime environment, so a local text-extraction path is feasible.

## Requirements

### Current continuation: Phase 24C native diagnostic cohort

- Independently measure the repaired same-call diagnostic through the fixed
  default-off native cohort, without reusing or clearing old failed evidence.
- Reuse all Phase-24 formulas and gates; no recognition or reply variable is
  authorized by measurement activation alone.
- Follow `research/phase-24c-native-diagnostic-cohort.md` for the frozen protocol,
  exact verification allowlist and independent rollback.

### Current continuation: Phase 24B diagnostic compatibility repair

- Repair the enabled same-call probe's NumPy scalar compatibility and exception
  isolation without changing accepted OCR results, confidence, provider calls,
  prompt timing, context or replies.
- Preserve Phase-24 negative evidence and all frozen gates. This repair does not
  authorize a Phase-25 recognition experiment or a silent evidence reset.
- Follow `research/phase-24b-local-empty-probe-compatibility-repair.md` for the
  exact verification allowlist, deployment boundaries and rollback.

### Overall architecture

- Separate fast visible-text extraction from slower semantic image
  understanding.
- Use a progressive result: direct replies may use a local OCR result within a
  small budget; semantic VLM output is included only if it finishes within its
  route deadline.
- Treat silence/no image context as safer than waiting indefinitely or adding a
  stale result.
- Preserve the existing plain-text `[图片]` fallback when recognition is
  disabled, unavailable, unsafe, or over budget.
- Keep direct and context-only work distinguishable in scheduling and metrics.

### Phase 1: bounded provider transport

- Enforce one real end-to-end deadline around each OpenAI-compatible vision
  request, including connection, upload, server wait, and response body.
- Reject invalid, non-finite, zero, or negative timeout values safely.
- Do not invoke a fallback model after a primary timeout when both models use
  the same normalized HTTP endpoint and credential identity.
- Keep error values fixed and content-safe; never return response bodies,
  prompts, image bytes, URLs, or credentials in errors or logs.
- Align the deployed provider timeout with the documented bounded default.

### Phase 2: route-aware bounded scheduling

- Move reusable OCR stage admission into a focused scheduler module.
- Separate fetch capacity from provider capacity so a slow provider cannot stop
  new image downloads.
- Reserve provider capacity for direct work; context-only work may use only the
  non-reserved background capacity.
- Give background work a queue-age deadline and drop it before provider dispatch
  when it is no longer timely.
- Bound the number of scheduled direct and context event tasks.
- Use route-aware single-flight: background may join direct work, while direct
  must never inherit a background owner's lower priority/deadline.
- Drop context results that finish after their configured relevance TTL.
- Emit content-safe aggregate scheduler observations for stage, route, status,
  pending count, and queue wait only.

### Phase 3: bounded image normalization and content cache

- Add a focused, optional Pillow preprocessing owner with bounded decoded pixels,
  output pixels, dimensions, and normalized bytes.
- Preserve byte-identical pass-through for safe static images so normalization
  does not inflate ordinary screenshots or add needless CPU latency.
- Apply EXIF orientation and select the first frame of animated images
  deliberately.
- Reserve independent preprocessing capacity for direct work.
- Add source-content and normalized-content recognition caches plus route-aware
  content-level single-flight.
- Bind reference/content cache reuse to the complete recognition policy so model,
  prompt, fallback, or preprocessing changes invalidate old results.
- Expose only coarse preprocessing/cache aggregates; never emit image hashes.

### Phase 4: local RapidOCR direct fast signal

- Run optional local RapidOCR only on the bounded Phase-3 prepared image.
- Prewarm one version-compatible engine and bound local CPU admission separately.
- Let the first ordered direct image provide visible text inside the unchanged
  prompt wait when local OCR finishes in time.
- Continue the configured semantic provider exactly once and allow its later
  result to enrich recent context.
- Keep semantic dispatch suppression, prompt changes, and reply-language changes
  out of this phase.
- Emit only fixed aggregate local availability, latency, usable-result, line/
  length/confidence bucket, inclusion-source, and continuation observations.

### Phase 5: semantic dispatch avoidance policy Shadow

- Evaluate a conservative `text_only` local-sufficiency policy in the live direct
  chain without changing semantic provider dispatch or any reply/context result.
- Compare eligible local text with the unchanged later semantic result using only
  fixed aggregate agreement/failure/latency proxies.
- Keep the observer default-off, content-free, identifier-free, process-local, and
  independently rollbackable.
- Require a later explicit gate before actual semantic suppression.

### Phase 6: bounded compressed-input acceptance expansion

- Increase only the compressed image download admission limit from 6 MiB to
  16 MiB after production evidence identified `max_bytes_exceeded` as the
  dominant fetch failure.
- Parse the limit fail-safely through the shared OCR integer parser and clamp
  operator configuration to a 32 MiB hard maximum.
- Preserve the existing 24 MP decoded-input, 8 MP output-pixel, 4 MiB normalized
  output, content-type, redirect, timeout, concurrency, provider, prompt,
  participation, and send contracts.
- Retain no bytes on declared or streamed over-limit failures and expose only
  coarse source-byte buckets.

### Phase 7: semantic payload size controlled ablation

- Compare the unchanged 8 MP / 4 MiB semantic payload with invented-only
  4 MP / 2 MiB and 2 MP / 1 MiB derivatives under one fixed provider route,
  prompt, deadline, output cap, fixture set, call schedule, and scoring policy.
- Keep production provider bytes, local OCR input, dispatch count, context,
  prompt wait, participation, language, and send unchanged.
- Advance a treatment only if every call succeeds, fixed text/visual proxies
  remain perfect, forbidden claims stay zero, payload median drops at least 50%,
  and paired provider latency median drops at least 10%.

### Phase 8: disjoint semantic payload non-inferiority confirmation

- Run exactly one confirmatory D0 8 MP / 4 MiB versus D1 4 MP / 2 MiB experiment
  on six new fixtures, including Chinese small text and screenshot/table/layout
  families that do not reuse Phase-7 seeds or expected content.
- Require aggregate absolute floors, control-relative quality, per-fixture
  non-inferiority, zero forbidden claims, at least 50% payload reduction, and at
  least 10% paired median latency reduction.
- A failure terminates this payload-size branch. A pass authorizes only a
  separate semantic-only runtime phase; production remains unchanged here.

### Phase 9: progressive local OCR for background context

- Add a default-off `OCR_LOCAL_CONTEXT_ENABLED` treatment that runs local OCR
  only on the first ordered background image.
- Publish a usable, non-stale local result to recent context before the unchanged
  semantic task completes, then replace local-only context with the later
  semantic result without appending duplicate OCR blocks.
- Layer a background-only local admission cap over the existing total local cap.
- Preserve semantic dispatch count, payload, provider/model/fallback, direct
  prompt behavior, participation, reply language, and sends.

### Phase 10: direct local/semantic overlap

- Add a default-off `OCR_DIRECT_SEMANTIC_OVERLAP_ENABLED` treatment.
- For local-eligible prepared direct images, create the unchanged semantic task
  before awaiting local OCR, then transfer that exact task to the existing
  continuation worker.
- Preserve local prompt inclusion, direct wait, provider count, payload,
  model/fallback/cache/single-flight, context replacement, and sends.
- Cancel and await newly owned semantic tasks if the direct operation exits
  before ownership transfer.

### Phase 11: semantic output-token budget ablation

- Compare current 664 tokens with 448 and 320 token treatments using four new
  deterministic invented dense-text/layout fixtures and 24 rotated provider calls.
- Keep the 800-character result clip, prepared payload, provider/model/prompt/
  deadline, fallback behavior, context, cache, direct wait, participation,
  language and sends fixed.
- Require aggregate and per-fixture text/visual non-inferiority, zero forbidden
  claims, all calls successful and at least 10% paired median latency reduction.
- A failed frozen ablation selects none and closes this token-budget branch.

### Phase 12: live-control-aligned output-token ablation

- Phase 11 is aborted before live execution because the effective 1,600-character
  provider clip derives 1,264 tokens rather than its frozen 664-token control.
- Compare W0=1264 with W1=832 and W2=640 using the still-provider-unopened four
  fixtures and fixed 24-call rotated schedule.
- Require an executable zero-request control preflight before any live call; a
  clip/derived-budget mismatch fails with no dispatch.
- Keep production configuration and all non-token variables unchanged.

### Phase 13: background semantic redundancy Shadow

- Extend no-effect local-versus-semantic redundancy observation to the first
  single background/context image, where real traffic exists.
- Require local-only, at least 40 characters, at least two lines, confidence at
  least 0.80, and no cache/multiple-image ambiguity for eligibility.
- Keep semantic start, provider call count, final context replacement and all
  visible behavior unchanged.
- Use a separate aggregate/stat/admin/metric surface from the direct Phase-5 Shadow.

### Phase 14: semantic OCR model-only ablation

- Compare the effective primary image model M0 with the configured secondary
  image model M1 while endpoint, credential route, provider adapter, deadline,
  result cap, token derivation, prompt, 8 MP / 4 MiB payload, fixtures, schedule,
  scoring, fallback absence, context, participation, language and sends stay fixed.
- Require a zero-request control preflight proving the route differs only by model.
- Use six new deterministic invented fixtures, two alternating repeats, exact and
  visual non-inferiority, zero forbidden claims, complete late sentinels, and at
  least 20% paired median provider latency reduction.
- Keep production unchanged; a pass may authorize only a separate rollout phase.

### Phase 15: semantic OCR prompt reliability ablation

- Compare the exact effective production image prompt P0 with one frozen
  structured compact prompt P1 while provider/model/endpoint/credential/deadline/
  result-cap/token/payload/fixtures/schedule/scoring and production stay fixed.
- Use six new deterministic invented fixtures and 24 alternating calls.
- Require text non-inferiority, at least 0.20 absolute visual-recall improvement
  to at least 0.80, per-fixture non-inferiority, strict visual improvement on at
  least four fixtures, zero forbidden claims, all sentinels, bounded output, and
  no material latency regression.
- Keep production unchanged; a pass authorizes only a separate rollout phase.

### Phase 16: paired background confidence-expansion Shadow

- Compare the exact Phase-13 0.80 confidence control C0 with one 0.60 treatment
  C1 while length, lines, local source, image count, similarity, local/semantic
  inputs and all runtime behavior stay fixed.
- Attribute `treatment_only` comparisons separately so relaxed-only evidence
  cannot be diluted by already-eligible high-confidence samples.
- Keep the new observer default-off, content-free, process-local and effective
  only when the exact Phase-13 control is active.
- Preserve semantic start/call count/result, Phase-9 local-then-semantic context,
  prompt, participation, language, OneBot and sends.
- Require a later 100-sample/seven-day/Wilson gate before any real suppression.

### Phase 17: cross-restart background-confidence live-gate auditability

- Preserve the exact deployed Phase-16 control/treatment and every OCR/runtime
  behavior; change only whether its frozen live gate can be audited across
  process restarts.
- Persist fixed candidate-owner/completion-owner error-stage evidence through the
  existing content-safe Phase-16 runtime stat and expose a separate Prometheus
  error counter that cannot be mistaken for a completion.
- Add a standard-library streaming evaluator over sanitized runtime-stat JSONL
  with exact 100-success, 604800-second, Wilson-0.95, control-only-zero,
  observer-error-zero and anonymous candidate/completion-balance gates.
- Emit aggregate counts, elapsed duration, Wilson values and booleans only; never
  emit paths, exact timestamps, per-event records, content, identifiers or route
  identity.
- Treat the expected initial insufficient-evidence result as a retained negative;
  it cannot lower the gate or authorize suppression.

### Phase 18: direct visual semantic grace Shadow gate

- Keep the current 1.2-second direct prompt wait and every production result
  unchanged while projecting one fixed additional 6000-millisecond semantic
  grace for explicit single-image visual questions.
- Reuse the deployed direct semantic-skip Shadow completion duration measured
  after the local/cache fast path; do not add provider calls, retries, models,
  prompt changes or runtime decision returns.
- Evaluate sanitized runtime-stat JSONL across restarts with fixed sample, span,
  raw capture, Wilson, semantic-success, projected-median, malformed/error and
  anonymous pairing gates.
- Exclude text, ambiguous, background, semantic-cache and multiple-image cases
  from treatment outcomes, and retain the expected initial insufficient-evidence
  result without weakening gates or synthesizing traffic.
- A pass may authorize only a separately frozen default-off actual grace phase;
  this phase cannot change reply timing or sends.

### Phase 19: local OCR angle-classifier confirmation

- Compare the exact production local OCR control with only
  `use_angle_cls=true` on a disjoint invented six-family, 36-call confirmation.
- Keep RapidOCR/ONNX versions, detector side, confidence/line/result limits,
  fixture bytes, warmup, schedule and scoring fixed.
- Require perfect treatment recall, no upright/mild-tilt regression, strict
  orthogonal-rotation improvement, at least 0.20 full-recall gain, median/P90/max
  latency within 250/400/1200 ms and median overhead at most 100 ms.
- Run the committed confirmation once. Failure selects none; success authorizes
  only the existing private `OCR_LOCAL_USE_ANGLE_CLS=true` configuration change.
- Rollout must preserve semantic/provider/prompt/payload/deadline, direct wait,
  scheduler, context, participation, language and sends, with false as immediate
  rollback.

### Phase 20: direct local fast-path inclusion Shadow gate

- Keep the exact 1200 ms direct prompt wait and every production result unchanged
  while projecting the same already-running local/cache task through one fixed
  1600 ms total treatment window.
- Add a default-off, content-free candidate/prompt-outcome/late-completion
  lifecycle only for real direct intents that reach the existing OCR wait.
- Pair lifecycle counts anonymously across process restarts and evaluate only
  sanitized runtime-stat JSONL through the shared safe snapshot owner.
- Distinguish an adequate 1200 ms control from a treatment worth testing: require
  30 samples, seven days, projected capture at least 0.80, at least 0.15 absolute
  gain, five treatment-only captures, Wilson lower bound 0.65, bounded additional
  wait and zero privacy/error/pairing failure.
- A pass may authorize only a separately frozen default-off actual 1600 ms wait
  phase; this Shadow cannot change prompt timing, OCR/provider dispatch, context,
  participation, language or sends.

### Phase 21: ambiguous local-miss semantic-grace eligibility expansion

- Keep the exact Phase-18 6000 ms projected semantic grace, existing direct
  semantic Shadow records, provider task, prompt wait and every production result
  unchanged.
- Change only projected eligibility: G0 remains explicit `visual`; G1 adds the
  treatment-only `ambiguous` stratum when semantic is kept because local evidence
  is unavailable, unusable, too short or low-confidence.
- Reuse one canonical content-safe target-record validator and cross-restart
  anonymous pairing owner; Phase-18 public API, CLI and aggregate bytes must not
  change.
- Gate the ambiguous stratum independently with the frozen Phase-18 sample,
  seven-day, capture, Wilson, semantic-success, median-wait, privacy, error and
  pairing thresholds. Visual samples cannot dilute or satisfy the new gate.
- A pass may authorize only a separate default-off actual grace experiment for
  the ambiguous/local-miss stratum. This phase cannot delay replies or modify
  local OCR, semantic dispatch, prompt, context, participation, language or sends.

### Phase 22: local detector max-side confirmation

- Compare the deployed local RapidOCR control `det_limit_side_len=1024` with
  exactly one treatment `1600` on a new deterministic invented small-text,
  dense-layout and long-screenshot fixture bank.
- Keep installed model files, `use_angle_cls=true`, confidence, line/result
  limits, image bytes, warmup, engine lifetime, schedule, scoring and the 1200 ms
  direct budget fixed.
- Hash-pin all fixtures before engine construction and alternate the two arms for
  exactly 36 calls after one warmup per arm; emit aggregate recall/latency only.
- Require treatment reliability and recall floors, no easy-family regression,
  strict improvement on at least two resolution-sensitive families, at least
  0.15 absolute full-recall gain, median/P90/max latency within
  450/900/<1200 ms and median overhead at most 300 ms.
- Run the committed confirmation exactly once. Failure selects none and closes
  this variable; success authorizes only the existing private
  `OCR_LOCAL_DET_MAX_SIDE=1600` change, with `1024` as immediate rollback.
- Preserve semantic/provider/prompt/payload/deadline, direct wait, scheduler,
  cache, context, participation, language and sends; tracked example defaults
  remain unchanged.

### Later phases

- After the Phase-5 live gate, decide whether eligible requests may actually skip
  semantic VLM dispatch in a separate single-variable experiment.
- Resolve file-ID-only OneBot images through an explicit adapter API under the
  same download safety policy.
- Drop late context updates when the originating message is no longer relevant.

## Acceptance Criteria

### Phase 1 gate

- [x] A simulated provider that stalls for several seconds is cancelled within
      a sub-second test deadline.
- [x] Invalid timeout values fail safely with `error=timeout` and do not expose
      image or secret content.
- [x] A primary timeout does not trigger a same-transport fallback request.
- [x] A fallback on an independent transport remains available.
- [x] Existing vision request/response compatibility tests pass.
- [x] OCR-focused and affected text-transport tests pass (119 tests).
- [ ] The full project suite retains 18 unrelated language-mechanics/repository
      state failures; 2820 tests pass and one is skipped.
- [x] Deployed configuration no longer permits multi-minute provider calls.

### Phase 2 gate

- [x] Direct provider work starts while background provider capacity is
      saturated, without waiting for background release.
- [x] A second fetch can finish while another image is blocked in provider work.
- [x] Background work that exceeds its queue-age deadline performs zero provider
      calls and reports a fixed stale status.
- [x] Background work joins an existing direct single-flight, while direct work
      does not join a background owner.
- [x] Direct/context task sets reject work at their configured pending caps.
- [x] A context result older than its TTL does not mutate recent context.
- [x] Scheduler observations contain no media/chat/provider content or private
      identifiers.

### Phase 3 gate

- [x] Safe static images pass through byte-identically.
- [x] Oversized, oriented, animated, corrupt, and decompression-bomb inputs follow
      the fixed bounded normalization/error policy.
- [x] Source-content cache reuse skips preprocessing/provider work across
      different media references.
- [x] Normalized-content reuse and inflight joining work across different source
      encodings without making direct inherit a background owner.
- [x] Cache policy changes invalidate reference and content results.
- [x] Preprocessing is independently bounded and reserves capacity for direct.
- [x] Preprocess/cache observations contain no bytes, hash, reference, chat,
      provider, prompt, or identifier content.

### Phase 4 gate

- [x] A prewarmed installed RapidOCR engine recovers expected invented screenshot
      tokens within the bounded local stage.
- [x] Local text from the first direct image can enter the existing 1200-ms
      prompt wait while a slow semantic provider continues later.
- [x] Local success does not suppress or duplicate the semantic provider call.
- [x] Local unavailable, empty, malformed, or failed output preserves fallback.
- [x] One local engine and independent admission bound CPU/thread pressure.
- [x] Local/continuation observability exposes no text, image identity, endpoint,
      credential, or private identifier.

### Phase 5 gate

- [x] Default-off Shadow runs in the direct progressive chain without changing
      semantic dispatch, prompt, context, generation, or send.
- [x] Conservative text-only/visual/ambiguous classification and local sufficiency
      gates pass invented positive and negative fixtures.
- [x] Post-semantic exact/high/low/empty/error proxies retain no content.
- [x] Stats, metrics, and admin expose only fixed aggregate fields.
- [x] Controlled smoke proves an eligible case still dispatches semantic exactly once.
- [x] Deployment is healthy with the Shadow enabled and production behavior unchanged.

### Phase 6 gate

- [x] Invalid compressed-input configuration fails safely; the default is
      16 MiB and the hard maximum is 32 MiB.
- [x] A body above 6 MiB and at or below 16 MiB reaches preprocessing.
- [x] Declared and streamed bodies above 16 MiB fail without retaining bytes.
- [x] An invented approximately 15 MiB JPEG normalizes inside the unchanged
      8 MP / 4 MiB output bounds.
- [x] Stats, metrics, and admin expose no exact byte value or image content.
- [x] Deployment and no-send model/local-OCR readiness checks remain healthy.

### Phase 7 gate

- [x] Three deterministic invented fixtures and C0/C1/C2 payloads are reproducible.
- [x] Default benchmark mode performs zero network/model/OneBot/QQ calls.
- [x] Live output contains only fixed aggregate latency, size, quality, and gate fields.
- [x] Advancement gate evaluated: no treatment passed the absolute visual-quality
      gate, so production implementation remains unauthorized.
- [x] Production semantic payload and dispatch remain unchanged in this phase.

### Phase 8 gate

- [x] Six Phase-7-disjoint invented fixtures and D0/D1 payloads are reproducible.
- [x] Default confirmation mode performs zero network/model/OneBot/QQ calls.
- [x] Live output exposes only fixed aggregate/per-fixture count fields.
- [x] The one frozen live confirmation evaluated every conjunctive gate and failed
      on D0 call success plus D1 per-fixture visual non-inferiority.
- [x] Production D0 remains unchanged; the payload-size branch is terminated.

### Phase 9 gate

- [x] Disabled/inactive/no-consumer mode makes zero background local calls and
      preserves E0 behavior.
- [x] Enabled mode updates eligible recent context before semantic completion.
- [x] Semantic dispatch remains exactly once per image; only the first background
      image enters local OCR.
- [x] Local empty/error/stale/callback failures preserve semantic completion.
- [x] Semantic replacement is base-derived, duplicate-free, TTL-bound, and does
      not rewrite exact-equal context.
- [x] Background local admission, privacy-safe stats/metrics/admin, no-OneBot
      smoke, deployment health, and rollback checks pass.

### Phase 10 gate

- [x] Disabled mode retains local-then-semantic ordering.
- [x] Enabled mode starts semantic work while local OCR is still blocked.
- [x] Local prompt inclusion and semantic exactly-once behavior remain unchanged.
- [x] Cancellation cleans all pre-local semantic tasks without inflight leaks.
- [x] Content-safe overlap metrics/admin, fake and real-provider invented
      no-OneBot smokes, regression, deployment, health, and rollback checks pass.

### Phase 11 gate

- [ ] New Phase-7/8-disjoint fixtures, U0/U1/U2 conditions and rotated schedule
      are deterministic.
- [ ] Default mode performs zero network/model/OneBot/QQ calls and emits no content.
- [ ] Explicit token ceilings are bounded while zero preserves production-derived
      behavior.
- [ ] The one frozen live ablation evaluates every quality, latency, call-success
      and privacy conjunct without production mutation.
- [ ] Only a passing treatment may authorize a later production rollout phase.

### Phase 12 gate

- [x] Live provider zero override, 1,600-character clip, and 1,264-token derived
      control were asserted before the first request.
- [x] W0/W1/W2 conditions were the only changed variable and the 24-call fixture
      bank remained provider-unopened before execution.
- [x] Focused/adjacent/full proportional checks and aggregate privacy passed.
- [x] The live ablation ran once from committed source and service health remained
      valid.
- [x] Neither treatment passed; no rollout is authorized and the branch is closed.

### Phase 13 gate

- [x] Separate background candidate/completion aggregates cannot mix with direct
      Phase-5 evidence.
- [x] Semantic dispatch remains exactly once and the returned/final context result
      is byte-for-byte the existing control.
- [x] Eligibility is single-image, local-only, text-dense, multi-line and
      high-confidence; visual/no-text/multi-image negatives remain ineligible.
- [x] Default-off, observer fail-open, aggregate privacy, tests, controlled smoke,
      restart/health and rollback checks pass.
- [x] Actual semantic suppression remains blocked behind 100 eligible observations,
      seven days, Wilson lower bound and a separate phase.

### Phase 14 gate

- [x] M0/M1 live preflight proves both routes ready and every transport, credential,
      deadline, result-cap, token, prompt and payload control equal except model.
- [x] Six Phase-7/8/11/12-disjoint fixtures and the 24-call alternating schedule
      are deterministic and default execution makes zero external calls.
- [x] Aggregate/per-fixture text and visual non-inferiority, zero forbidden claims,
      late sentinels, call success and latency gates are conjunctive and content-safe.
- [x] The one live run executes from committed source, preserves service health,
      and records either selected M1 or selected none without production mutation.
- [x] A pass authorizes only a separate rollout; a failure closes this candidate.

### Phase 15 gate

- [x] P0 hash/length, P1 bounds, primary provider, token behavior, prompt-only
      isolation and production payload control pass with zero requests.
- [x] Six prior-phase-disjoint fixtures and the 24-call alternating schedule are
      deterministic; default execution makes zero external calls.
- [x] Text, visual-improvement, per-fixture, forbidden, sentinel, output-length,
      latency, privacy and service-health gates are conjunctive.
- [x] The one live run executes from committed source and records selected P1 or
      selected none without production prompt mutation.
- [x] A pass authorizes only a separate rollout; a failure closes P1.

### Phase 16 gate

- [x] C0/C1 differ only by confidence 0.80 versus 0.60 and control drift disables
      the treatment before observation.
- [x] Treatment-only, both-eligible, both-keep and defensive control-only pairing,
      comparison attribution and all negative fixtures are deterministic.
- [x] Runtime, stats, metrics and admin tests prove semantic exactly once, exact
      semantic return/context behavior, failure isolation and content privacy.
- [x] Focused/adjacent/full proportional verification, controlled no-send smoke,
      restart/health and rollback pass.
- [x] Only the no-effect flag is deployed; actual suppression remains blocked by
      the 100-sample, seven-day and Wilson lower-bound gate.

### Phase 17 gate

- [x] Phase-16 candidate-owner and completion-owner failures produce persistent
      fixed error-stage evidence without changing semantic control.
- [x] Error metrics are separate from candidate/completion metrics and every new
      stat/label value is allowlisted and content-safe.
- [x] The streaming evaluator deterministically enforces sample, elapsed-span,
      Wilson, control-only, error and anonymous pairing gates across restarts.
- [x] Hostile/malformed files and records fail closed without path, timestamp,
      content, identifier or exception leakage.
- [x] Focused/adjacent verification, compile/diff, committed-source live JSONL
      evaluation and service health pass; actual suppression remains blocked.

The mature cross-restart evaluation later reached 195 successful
treatment-only completions over 40.86 days, but only 20 had exact/high textual
agreement. Its 0.0674 Wilson lower bound failed the frozen 0.95 gate, so the
0.60-confidence suppression treatment is terminally rejected.

### Phase 19 gate

- [x] Six disjoint invented direction fixtures are hash-pinned before engine
      construction and the exact alternating schedule performs 36 local calls.
- [x] A0/A1 differ only by `use_angle_cls=false/true`; detector, confidence,
      result bounds, fixture bytes, scoring, warmup and installed dependency stay
      fixed.
- [x] The unique committed-source confirmation passed every recall,
      non-regression, orthogonal-improvement and 250/400/<1200/100 ms latency gate.
- [x] Benchmark output/imports are content-safe and perform zero network,
      provider, OneBot, archive, persistence, context or send action.
- [x] The existing private boolean alone rolled out; service health, safe admin,
      invented local-only smoke and false-to-true rollback drill passed while
      tracked defaults and semantic/runtime behavior remained unchanged.

### Phase 20 gate

- [x] Shadow is inert unless its own flag, local OCR, direct prompt inclusion and
      exact 1200 ms control are all active.
- [x] Candidate, prompt outcome and late completion observe the unchanged task
      without adding waits, tasks, fetches, OCR/provider calls or result mutation.
- [x] Cross-restart evaluation enforces sample, span, C0 adequacy, C1 capture/gain,
      treatment-only, Wilson, latency, malformed/error and anonymous pairing gates.
- [x] Runtime stat, evaluator output, admin and metrics remain content- and
      identifier-free under hostile values and observer failures.
- [x] Focused/adjacent checks, controlled no-send smoke, deployment health,
      rollback and initial live evaluation pass while the actual wait stays 1200 ms.

### Phase 21 gate

- [x] G0/G1 differ only by explicit-visual versus ambiguous/local-miss projected
      eligibility; grace, target records, model work and all production behavior
      remain exact.
- [x] Phase-18 public API, CLI, result schema and regression vectors remain
      unchanged after shared record-validation reuse.
- [x] The evaluator attributes visual reference and treatment-only ambiguous
      completions separately and enforces the frozen 30-sample/seven-day,
      capture/Wilson, semantic-success, median-wait and hard-failure gates.
- [x] Hostile input, malformed target records, restart interruption, owner errors
      and privacy sentinels fail closed without content, identity, path or exact
      timestamp output.
- [x] Focused/adjacent tests, committed-source live evaluation and service health
      pass while no runtime flag, wait, provider call, prompt, context or send
      behavior changes.

### Phase 22 gate

- [x] Six new invented resolution-sensitive fixtures are hash-pinned before any
  engine construction and the exact alternating schedule performs 36 calls.
- [x] L0/L1 differ only by detector max-side `1024/1600`; angle classification,
  confidence, result bounds, fixture bytes, scoring, warmup and installed
  dependency remain fixed.
- [ ] The unique committed-source confirmation satisfies every frozen recall,
  non-regression, improvement and 450/900/<1200/300 ms latency gate.
- [x] Benchmark output/imports are content-safe and perform zero network,
  provider, OneBot, archive, persistence, context or send action.
- [ ] A pass changes only the existing private max-side value; service health,
  safe admin, invented local-only smoke and 1024-to-1600 rollback drill pass
  while tracked defaults and semantic/runtime behavior remain unchanged.

The unique confirmation was a valid negative result: both arms had perfect
fixture recall, so the frozen gain and resolution-improvement gates failed.
The 1600 treatment is closed, no private or tracked configuration changed, and
the conditional rollout/rollback item did not activate.

### Phase 23 gate

- [x] Six Phase-19/22-disjoint invented small-text and long-layout fixtures are
      hash-pinned before engine construction.
- [x] T0/T1 use identical local OCR configuration and source bytes; only one
      full-image call versus two overlapping long-axis tile calls differs.
- [x] The exact alternating schedule performs 18 control strategies, 18 treatment
      strategies and 54 measured engine calls after one warmup per arm.
- [x] Tile decode, crop and encoding are included in treatment latency, and every
      frozen recall/non-regression/800/1100/<1200/650 ms gate is conjunctive.
- [x] Default/CLI execution is invented-only, aggregate-safe, and performs zero
      runtime, provider, network, OneBot, archive, persistence, context or send
      action.
- [x] A passing committed-source confirmation authorizes only a separately frozen,
      default-off real local-miss Shadow; a failure closes two-tile recovery.

The unique committed-source confirmation was a valid negative result. T1
improved token recall from 0.875 to 0.958333 and full-recall rate from 0.50 to
0.833333 while remaining inside every latency gate, but it improved only two
recovery families against the frozen requirement of three. The treatment is
therefore closed with `selected=none`; production remains unchanged and the
benchmark will not be rerun.

### Phase 24 gate

- [ ] A default-off local empty-stage observer distinguishes only fixed
      `detector_empty`, `recognizer_empty`, `below_confidence`,
      `sanitizer_empty` and `diagnostic_unavailable` outcomes from the existing
      RapidOCR call.
- [ ] The observer invokes the original vendor filter exactly once, preserves
      its return and the complete visible `LocalOCRResult`, and adds no OCR,
      provider, network, prompt, context, participation or send action.
- [ ] A separate content-safe aggregate/stat/admin/metric surface exposes only
      route, fixed stage, availability, counts and unchanged-result booleans.
- [ ] A bounded read-only evaluator reports direct/background strata separately
      and enforces the frozen 30-sample, seven-day, 0.99 availability, 0.70
      dominance and 0.50 Wilson-lower-bound gate.
- [ ] Tests cover every stage, disabled/incompatible/throwing probes, lock-local
      state, unchanged result parity, privacy, strict evaluator validation and
      fixed CLI failures.
- [ ] After committed implementation, the private flag is enabled, service
      health and invented no-side-effect smoke pass, and only natural traffic is
      used for the later gate.

### Architecture gates for later phases

- [x] Anonymous metrics expose fetch, preprocess, queue, local OCR, provider,
      and total-route latency separately.
- [x] Direct OCR inclusion rate is measured and improves over the current zero
      of four sampled waits without increasing reply latency beyond its budget.
- [x] Context-only work cannot consume all capacity reserved for direct work.
- [x] Raw images, image URLs, OCR text, model output, and private identifiers
      are absent from scheduler observability artifacts.

The mature Phase-20 read-only evaluation observed 45 captures in 48 real direct
candidates inside the unchanged 1200 ms control over 38.38 days, with a 0.9375
capture rate and 0.8316 Wilson lower bound. The projected 1600 ms arm added zero
captures, so the control is adequate and no reply-latency increase is authorized.

## Success Metrics

- Direct image-context inclusion rate.
- Fetch, preprocess, queue, local OCR, provider, and total-route P50/P90.
- Total-deadline hit and timeout rates.
- Local OCR usable-result rate.
- Semantic VLM dispatch avoidance rate.
- Reference-cache, content-cache, and inflight-join rates.
- Stale context update/drop counts.
- Fallback attempts grouped by error class and transport identity.
- Coarse image byte, dimension, and media-type buckets only.

## Technical Approach

Adopt a hybrid progressive pipeline:

1. Resolve a URL or file ID through a constrained OneBot adapter.
2. Download under byte, type, redirect, and total-time limits.
3. Decode and normalize under pixel/dimension limits; derive a content hash.
4. Run local OCR within the direct-route budget.
5. Decide whether semantic VLM understanding is necessary.
6. Submit eligible VLM work through a bounded, priority-aware scheduler with a
   real total deadline and a failure-domain-aware fallback.
7. Include only on-time results in the direct prompt; write late results to
   context only while the originating message remains relevant.

Phase 1 intentionally changes only provider deadline/fallback behavior. It does
not change image prompts, recognition output wording, reply style, or
participation decisions.

## Decision (ADR-lite)

**Context:** A cloud-only VLM path provides broad image understanding but is far
slower than the direct-reply budget. A purely local stack would improve latency
and privacy but would not reliably understand scenes, memes, or conversational
screenshots without adding a substantially larger model.

**Decision:** Use local OCR for the fast visible-text signal and a bounded cloud
VLM for semantic interpretation. Roll this out in isolated phases, beginning
with correct total-deadline semantics.

**Consequences:** Direct replies can eventually use image text without waiting
for the cloud VLM, while semantic understanding remains available when useful.
The system gains preprocessing and scheduling complexity, so every phase needs
independent metrics, tests, rollback, and an explicit gate.

## Privacy, Safety, and Rollback

- Do not persist raw image bytes to disk as part of this pipeline.
- Do not log raw media references, URLs, file IDs, OCR text, prompts, provider
  output, response bodies, or credentials.
- Use only hashes or coarse aggregate buckets for observability.
- Preserve the global OCR enable switch and route switches as immediate
  rollback controls.
- Each phase must be independently revertible and must not combine
  participation-decision changes with image-language changes.

## Out of Scope for Phase 17

- Changing Phase-13/16 thresholds, context-group scope, OCR/local/semantic/provider
  behavior, actual suppression, prompt/model/route/payload/token/deadline/cache,
  participation, language, sends, raw/private log review, synthetic live-sample
  injection, per-event identity, exact timestamp output, or weakening any gate.

## Out of Scope for Phase 16

- Changing Phase-13 thresholds or counters, actual semantic suppression, provider
  dispatch/order/count, local OCR settings, prompt/model/route/payload/token/
  deadline/fallback/cache, context replacement, participation, language, sends,
  private-image replay, treatment tuning after deployment, or weakening the live
  sample/time/Wilson gate.

## Out of Scope for Phase 15

- Production prompt/config/cache changes, model/route/payload/token/deadline
  changes, parser/schema changes, fallback/retry, local OCR, context behavior,
  participation, language, sends, private images, post-open gate edits, or reruns.

## Out of Scope for Phase 14

- Production model/config/cache changes, actual semantic suppression, retries,
  fallback sequencing, endpoint/credential/deadline/result-cap/token/payload/prompt
  changes, local OCR, context behavior, participation, language, sends, private
  images, gate edits after live execution, or rerunning a failed candidate.

## Out of Scope for Phase 5

- Actually suppressing, delaying, changing, or duplicating semantic VLM dispatch.
- Expanding local OCR beyond the first ordered direct image.
- Changing prompt, context wording, provider/fallback, direct wait, reply language,
  participation, or send behavior.
- Persisting or rendering per-event request/local/semantic content.

## Out of Scope for Phase 6

- File-ID-only resolution, content-type expansion, redirect following, timeout
  changes, concurrency changes, decoded/output limit changes, provider or cache
  policy changes, semantic suppression, prompts, participation, and reply language.

## Out of Scope for Phase 7

- Changing production payloads, shared local-OCR preprocessing, provider route,
  model, prompt, deadline, dispatch count, cache behavior, context, participation,
  reply language, or send behavior.

## Out of Scope for Phase 8

- Reusing or rescoring Phase-7 fixture outputs, retesting C2, changing production
  payloads, shared local-OCR input, provider/prompt/deadline/dispatch/cache,
  context, participation, language, or send behavior.

## Out of Scope for Phase 9

- Semantic suppression, payload compression, provider/model/prompt/fallback/cache
  changes, direct prompt timing, local OCR beyond the first background image,
  participation, reply language, visible send changes, persistence of OCR text,
  file-ID expansion, tiling, or a local vision-language model.

## Out of Scope for Phase 10

- Provider concurrency changes, semantic suppression, payload/preprocess changes,
  prompt/direct-wait/local-engine tuning, background OCR changes, fallback/cache/
  single-flight changes, participation, reply language, sends, persistence,
  file-ID expansion, tiling, or a local vision-language model.

## Out of Scope for Phase 11

- Production token/config changes, result character-cap changes, prompt/payload/
  provider/model/deadline/fallback/cache changes, semantic suppression, direct/
  background timing, local OCR, context, participation, language, sends, retries,
  fixture/gate edits after live execution, or a local vision-language model.

## Out of Scope for Phase 4

- Suppressing semantic VLM calls based on local OCR output.
- Changing prompt, provider/fallback, result wording, direct wait, text model,
  reply language, or participation behavior.
- Running local OCR on more than the first ordered direct image.
- File-ID resolution, tiling, multi-crop, or a local VLM.

## Out of Scope for Phase 3

- Enabling RapidOCR or any other local text extractor.
- Changing semantic-VLM dispatch policy, prompt, provider, or result wording.
- Resolving file-ID-only OneBot media.
- Long-image tiling or multi-crop provider requests.
- Changing speak/silence, social action, or final reply language.

## Out of Scope for Phase 2

- Changing provider deadline semantics established in Phase 1.
- Changing the OCR/image prompt, result format, or final reply wording.
- Adding image preprocessing, content-hash caching, local OCR, or file-ID
  resolution.
- Changing speak/silence or social-action decisions.

## Out of Scope for Phase 1

- Changing the OCR/image prompt or final reply wording.
- Changing speak/silence or social-action decisions.
- Installing or activating local OCR in the live route.
- Image resizing, re-encoding, tiling, or animated-image frame extraction.
- File-ID-only OneBot resolution.
- Replacing the semantic VLM with a fully local vision-language model.

## Definition of Done

- The current phase has an independent research record with hypothesis,
  baseline, variables, privacy boundary, tests, results, limitations, rollback,
  and exact commit once available.
- Relevant unit and integration tests pass, followed by proportional regression
  verification.
- Runtime configuration and documentation agree on bounded timeout behavior.
- The implementation is committed without unrelated dirty files.

## Research References

- [`research/phase-00-baseline-and-architecture.md`](research/phase-00-baseline-and-architecture.md)
  records the measured baseline, alternatives, chosen architecture, and phased
  experimental gates.
- [`research/phase-01-bounded-provider-deadline.md`](research/phase-01-bounded-provider-deadline.md)
  records the total-deadline repair and failure-domain-aware fallback.
- [`research/phase-02-route-aware-bounded-scheduling.md`](research/phase-02-route-aware-bounded-scheduling.md)
  records direct/background admission, expiry, single-flight, observability, and
  the controlled online smoke.
- [`research/phase-03-bounded-image-normalization-content-cache.md`](research/phase-03-bounded-image-normalization-content-cache.md)
  records bounded decode/normalization, two-level content reuse, privacy, and
  the Phase-3 gates.
- [`research/phase-04-local-rapidocr-direct-fast-signal.md`](research/phase-04-local-rapidocr-direct-fast-signal.md)
  records the dependency probe, progressive direct design, resource bounds,
  privacy, rollback, and Phase-4 gates.
- [`research/phase-05-semantic-skip-policy-shadow.md`](research/phase-05-semantic-skip-policy-shadow.md)
  records the no-effect semantic-skip policy Shadow, conservative eligibility,
  privacy boundary, later actual-skip gate, and rollback.
- [`research/phase-06-bounded-compressed-input-acceptance.md`](research/phase-06-bounded-compressed-input-acceptance.md)
  records the production fetch-failure baseline, disproved file-ID hypothesis,
  bounded 16 MiB input experiment, unchanged downstream limits, and rollback.
- [`research/phase-07-semantic-payload-size-ablation.md`](research/phase-07-semantic-payload-size-ablation.md)
  records the retained C0/C1/C2 negative gate, payload/latency effects, absolute
  visual-quality failure, and prohibition on production rollout.
- [`research/phase-08-disjoint-semantic-payload-confirmation.md`](research/phase-08-disjoint-semantic-payload-confirmation.md)
  preregisters the one disjoint D0/D1 Chinese/text/layout confirmation,
  control-relative non-inferiority gate, stop rule, privacy, and rollback.
- [`research/phase-09-progressive-context-local-ocr.md`](research/phase-09-progressive-context-local-ocr.md)
  freezes the first-image background local signal, early/final replacement order,
  independent admission, privacy boundary, rollback, and deployment gate.
- [`research/phase-10-direct-local-semantic-overlap.md`](research/phase-10-direct-local-semantic-overlap.md)
  freezes direct semantic task creation before the local await, cancellation
  ownership, content-safe overlap evidence, rollback, and deployment gate.
- [`research/phase-11-semantic-output-token-budget-ablation.md`](research/phase-11-semantic-output-token-budget-ablation.md)
  freezes the U0/U1/U2 token-only ablation, disjoint dense fixtures, rotated
  schedule, quality/latency gate, privacy boundary and branch stop rule.

- [`research/phase-12-live-control-aligned-output-budget-ablation.md`](research/phase-12-live-control-aligned-output-budget-ablation.md)
  freezes the effective 1,264-token control, W1/W2 treatments, executable
  no-request control mismatch gate, retained provider-unopened fixtures, privacy
  boundary, and one-shot stop rule.

- [`research/phase-13-background-semantic-redundancy-shadow.md`](research/phase-13-background-semantic-redundancy-shadow.md)
  freezes the separate first-background-image no-effect redundancy Shadow, strict
  local sufficiency policy, unchanged semantic control, privacy boundary, later
  actual-skip gate and rollback.
- [`research/phase-14-semantic-model-route-ablation.md`](research/phase-14-semantic-model-route-ablation.md)
  freezes the same-transport M0/M1 model-only benchmark, disjoint invented fixture
  bank, zero-request preflight, quality/latency gate, privacy and one-shot stop rule.
- [`research/phase-15-semantic-prompt-reliability-ablation.md`](research/phase-15-semantic-prompt-reliability-ablation.md)
  freezes the P0/P1 prompt-only reliability benchmark, new invented fixture bank,
  visual-improvement/text/latency gates, privacy and one-shot stop rule.
- [`research/phase-16-background-confidence-expansion-shadow.md`](research/phase-16-background-confidence-expansion-shadow.md)
  records the paired 0.80/0.60 background confidence Shadow, treatment-only
  attribution, unchanged semantic control, deployment health, rollback and the
  still-blocking sample/time/Wilson gate.
- [`research/phase-17-background-confidence-live-gate-auditability.md`](research/phase-17-background-confidence-live-gate-auditability.md)
  freezes persistent fixed error evidence and a content-safe cross-restart
  evaluator for the unchanged Phase-16 sample/time/Wilson gate.
- [`research/phase-18-direct-visual-semantic-grace-shadow-gate.md`](research/phase-18-direct-visual-semantic-grace-shadow-gate.md)
  freezes a no-effect six-second direct visual semantic-grace projection over
  the existing direct Shadow, with cross-restart evidence and a later actual-wait
  gate.
- [`research/phase-19-local-angle-classifier-confirmation.md`](research/phase-19-local-angle-classifier-confirmation.md)
  freezes a disjoint local RapidOCR angle-classifier confirmation, latency/recall
  gates, single-config rollout and false rollback.
- [`research/phase-20-direct-local-inclusion-shadow-gate.md`](research/phase-20-direct-local-inclusion-shadow-gate.md)
  freezes an unchanged-wait direct local/cache inclusion lifecycle, fixed 400 ms
  projection, cross-restart evaluator, privacy boundary and later visible gate.
- [`research/phase-21-ambiguous-local-miss-semantic-grace-eligibility.md`](research/phase-21-ambiguous-local-miss-semantic-grace-eligibility.md)
  freezes a no-effect eligibility expansion over the existing six-second semantic
  grace projection, with independent ambiguous/local-miss attribution and gate.
- [`research/phase-22-local-detector-max-side-confirmation.md`](research/phase-22-local-detector-max-side-confirmation.md)
  freezes a one-shot local RapidOCR detector max-side confirmation on disjoint
  invented small-text, dense-layout and long-screenshot fixtures.
- [`research/phase-23-local-two-tile-recovery-confirmation.md`](research/phase-23-local-two-tile-recovery-confirmation.md)
  freezes a one-shot full-frame versus two-overlapping-long-axis-tile local OCR
  confirmation before any real-miss Shadow or prompt behavior is allowed.
- [`research/phase-23-local-two-tile-recovery-confirmation-result.md`](research/phase-23-local-two-tile-recovery-confirmation-result.md)
  retains the valid negative result: recall and latency floors passed, but only
  two recovery families improved, so `selected=none` closes the tiling branch.
- [`research/phase-24-local-empty-stage-attribution-shadow.md`](research/phase-24-local-empty-stage-attribution-shadow.md)
  freezes a default-off, same-call empty-stage observer and cross-restart gate
  that can select only the next invented-only OCR variable.

## Technical Notes

- Main modules: `qq_hermes_bridge/vision.py`,
  `qq_hermes_bridge/media_fetch.py`, `qq_hermes_bridge/media.py`, and OCR
  scheduling in `qq_hermes_bridge/runtime.py`.
- Primary tests: `tests/test_vision_module.py`, `tests/test_bridge_ocr.py`, and
  `tests/test_media_fetch_module.py`.
- The total-deadline implementation in `qq_hermes_bridge/model_client.py` is the
  nearest validated project pattern.

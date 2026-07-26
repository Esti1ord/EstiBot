# Phase 13: Background Semantic Redundancy Shadow

## Phase Goal

Measure whether the first background/context image can be conservatively identified
as locally text-sufficient after bounded local OCR, while preserving the existing
semantic provider call as the control. This phase changes only no-effect Shadow
observation and never suppresses provider dispatch, context replacement, or sends.

## Goal Alignment and Evidence

Post-Phase-3 production evidence shows the remaining OCR latency is provider-owned:
fetch is about 0.26–0.52 seconds, preprocessing is 2–21 ms, local OCR is about
0.25–0.80 seconds, and semantic provider work is about 2.71–5.72 seconds. Provider
queue wait is zero in the current windows. Phase 12 further showed that lowering
output-token ceilings does not reliably reduce latency because generation naturally
stops well below the ceiling.

The existing direct semantic-skip Shadow has zero real observations since deployment.
Its actual-skip gate therefore remains closed. Background/context images have real
traffic and Phase 9 already runs local OCR before the unchanged semantic result, but
that route does not yet measure local-versus-semantic redundancy.

Baseline commit: `3576767a946b131b6fe766a930ca0842dfed177c`.

## Hypothesis

For a narrow subset of single-image background events with sufficiently long,
multi-line, high-confidence local OCR, semantic output will often be textually
redundant. A separate no-effect Shadow can estimate candidate frequency, agreement,
semantic latency, and failure without reducing visual understanding.

## Single Changed Variable

The only changed variable is whether the existing first-background-image progressive
path emits a separate semantic-redundancy Shadow candidate and completion.

Held fixed:

- fetch, byte limits, preprocessing, payload, provider/model/prompt/deadline/fallback;
- local engine/config, Phase-9 early context update, semantic task start order;
- provider dispatch count, cache, single-flight, queue capacity and result TTL;
- semantic final replacement, context persistence policy, participation, language,
  OneBot, QQ and send behavior.

## Conservative Candidate Policy

A candidate is eligible only when all conditions hold:

1. the Phase-13 flag and local/context progressive route are active;
2. the event contains exactly one ordered image;
3. the first background image has no semantic reference/content cache hit;
4. local OCR status is `ok` and inclusion source is local;
5. normalized local text contains at least 40 characters and at least two lines;
6. mean local confidence is at least 0.80.

All other cases are fixed `keep_semantic` controls with reasons such as
`multiple_images`, `local_unusable`, `local_too_short`, or `local_low_confidence`.
This route has no user request classifier; its fixed request class is `background`.

## Post-Semantic Counterfactual

The unchanged semantic task always starts before the local await and completes once.
After completion, the Shadow compares transient normalized local and semantic text
using the existing bounded exact/containment/similarity owner and records only:

- `exact|high|low|semantic_empty|semantic_error|not_eligible`;
- semantic status and whether a separate description field was present;
- fixed local character/line/confidence buckets;
- bounded semantic duration and aggregate counts.

No candidate or observation can return a dispatch decision to runtime.

## Architecture and Isolation

- Reuse `ocr_dispatch_shadow.py` normalization, comparison, typed candidate/result,
  and fixed-size aggregate mechanisms; do not duplicate text similarity logic.
- Instantiate a separate background observer and emit a separate
  `ocr_background_semantic_skip_shadow` stat/metric/admin panel so direct Phase-5
  evidence remains unmixed.
- Capture the raw local result through the existing repr-safe local observer and
  complete the Shadow inside the same background coroutine after the semantic task.
- Observer exceptions are fail-open and must return the exact semantic result.

## Privacy, Safety, Observability, and Rollback

- Default `OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_ENABLED=false`.
- Local/semantic text is transient, bounded, repr-hidden and discarded after compare.
- Logs, stats, metrics, admin and research may expose only fixed enums, buckets,
  counts, booleans and bounded latency. They exclude request/chat/OCR text, prompt,
  response, image/reference/hash/URL, provider/model/endpoint/credential identity,
  group/user/message IDs, PID, timestamp and per-event records.
- The production result is always the unchanged semantic control.
- Operational rollback disables the single Phase-13 flag.

## Tests and Controlled Verification

- Pure policy tests cover eligible text-dense input, short/single-line/low-confidence,
  multiple-image and invalid/hostile values.
- Candidate/observation repr and aggregate output contain no transient sentinels.
- Runtime tests prove semantic starts before local, exactly one provider call, exact
  returned semantic object, candidate/completion ordering, cache bypass behavior and
  observer failure isolation.
- Stats/metrics/admin tests pin separate allowlists and injected-content redaction.
- A disjoint invented controlled smoke covers text-dense eligible, visual-layout
  disagreement, no-text local result, and multiple-image rejection with zero
  OneBot/QQ/send/persistence effects.
- Focused, adjacent, full proportional regression, restart/health and rollback checks
  are required.

## Gate for a Later Actual-Skip Phase

Actual background semantic suppression remains forbidden until a separate phase and
all of the following hold:

- at least 100 completed eligible live observations over at least seven days;
- Wilson 95% lower bound for `exact|high` among semantic-success eligible cases is
  at least 0.95;
- zero eligible decisions for the frozen visual/mixed/no-text/multi-image negatives;
- zero privacy, provider-count, context replacement, queue, service-health or
  direct-route regression;
- the later phase defines an independent rollback and changes only dispatch.

## Known Limitations

- Textual agreement is a proxy and cannot prove absence of useful visual meaning.
- Background events lack an explicit user request, so actual suppression requires a
  stricter evidence gate than local OCR success alone.
- Current post-Phase-9 production volume is small; Shadow readiness is not rollout
  evidence until the sample/time gate is met.
- This phase saves zero calls by design.

## Stop Rule and Next Gate

Deploy only the no-effect Shadow. Preserve all observations, including low agreement
and errors. Do not lower thresholds or enable actual skip to manufacture readiness.
After the live sample/time gate, a standalone phase may evaluate real dispatch
suppression; otherwise retain semantic control.

## Goal Alignment Recheck

The user explicitly confirmed OCR and image-recognition optimization as the
current active project priority. AGENTS.md commit
347790be06acbc6202f9a3d5d6d8fae8292e3661 records that this phase is not a
material drift: it targets the measured semantic-provider bottleneck and changes
only default-no-effect evidence collection needed for a later safe dispatch
reduction.

## Implementation and Important Review Corrections

Implementation commit:
412d164db501f262ead54664fc1d811917c90d48.

The runtime now creates a separate background observer, candidate/completion stat,
Prometheus family, admin summary, effective-active helper, and first-image
progressive integration. The semantic task still starts before the local await,
runs exactly once per image, and its exact result object remains the returned
production control.

Pre-commit review found and corrected two isolation defects:

1. The first draft reused the direct request classifier by passing a magic ocr
   string. That implicit dependency contradicted the background no-classifier
   contract. The final implementation has one explicit shared local-sufficiency
   owner with separate direct-classified and fixed-background entry points.
2. The first draft allowed direct and background request-class labels through the
   same stat/metric allowlist. The final implementation uses disjoint allowlists;
   cross-surface labels normalize to unknown.

The root cause category was a cross-layer contract and reuse-boundary ambiguity:
shared comparison/local gates were appropriate, but request classification and
evidence identity were not shared concepts. The prevention is now executable in
backend error-handling, logging, directory-structure, codegraph, and regression
tests.

## Verification Results

- Python compile: passed for bridge.py and all qq_hermes_bridge modules.
- Focused Phase 13/runtime/stats/metrics/admin gate: 197 passed.
- Adjacent OCR/provider/preprocess/scheduler/config gate: 128 passed.
- Full suite: 2973 passed, 1 skipped, and 19 retained unrelated failures.
  The failure set is confined to pre-existing language-mechanics lock/artifact,
  Git-object/repository-state, and runtime-independence tests; no Phase 13 or
  adjacent OCR test failed.
- Post-deployment controlled smoke: 4 passed. It covered eligible exact control,
  visual/layout disagreement, local no-text, and multiple-image rejection using
  invented inputs and substituted local/semantic providers. The eligible runtime
  smoke installed explicit forbidden send, archive, and context-cache persistence
  callbacks and observed zero calls.
- Whitespace/diff validation: passed.

## Deployment and Runtime Validation

The private production configuration enables only
OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_ENABLED with the frozen 40-character,
2-line, 0.80-confidence, and 0.80-similarity thresholds. The service restarted
cleanly and reported active, ExecMainStatus 0, NRestarts 0, and health ok.

The content-safe admin state reported enabled true, effective active true,
production_dispatch_unchanged true, prompt_context_send_unchanged true,
persistent false, and zero errors. Immediately after restart it had zero live
candidates/completions, which is expected and does not authorize suppression.

A local authenticated no-send main-model probe completed successfully in about
1.64 seconds with a nonempty bounded reply. No QQ send was invoked.

## Rollback Point and Remaining Gate

Operational rollback sets
OCR_BACKGROUND_SEMANTIC_SKIP_SHADOW_ENABLED=false and restarts the same user
service. Code rollback point is the parent of
412d164db501f262ead54664fc1d811917c90d48; the implementation commit itself is
the exact forward checkpoint.

Actual semantic suppression remains forbidden. The next OCR phase is blocked
until at least 100 eligible completed live observations span at least seven days,
the Wilson 95% lower bound for exact or high agreement is at least 0.95, frozen
visual/mixed/no-text/multi-image negatives have zero eligible decisions, and
provider-count, context, privacy, direct-route, queue, and service-health
regressions remain zero.

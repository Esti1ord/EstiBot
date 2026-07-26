# Phase 18: Direct Visual Semantic Grace Shadow Gate

## Phase Goal

Evaluate, across service restarts and without changing reply timing, whether one
fixed six-second semantic grace period would materially improve immediate image
understanding for explicit direct visual questions whose current fast path has no
semantic cache. This phase reuses the deployed direct semantic-skip Shadow and
adds only a read-only aggregate evaluator. It does not delay replies, change
provider dispatch, alter OCR results, modify prompts, context, participation,
language or sends.

## Goal Alignment and Current Evidence

The active goal is faster and more reliable OCR/image understanding. Recent
content-safe production aggregates separate the old and current provider timeout
configurations. Under the current 30-second configuration, 13 recent primary
semantic calls all succeeded in 2.709 to 8.390 seconds; the 25th, 50th, 75th and
90th percentile durations were 3.700, 4.896, 5.724 and 6.683 seconds. Five,
eight and eleven of those calls completed within four, five and six seconds.

Fetch, preprocessing and scheduler evidence remains much smaller than semantic
latency, while the direct prompt waits only 1.2 seconds. Local OCR can provide
fast text, but it cannot answer explicit scene, person, object, action, colour or
meme questions. The existing direct Shadow already classifies each transient
request as text, visual or ambiguous and later emits a content-free completion
duration measured after the local fast path transfers the same in-flight semantic
task to its continuation worker. It currently has no post-restart direct samples,
so an actual visible wait change is not authorized.

## Hypothesis and Single Changed Variable

- C0 is current production: the direct prompt waits at most 1.2 seconds for the
  local/cache fast path and never waits an additional semantic grace interval.
- C1 is a projected treatment only: for an eligible explicit visual question,
  wait at most 6000 additional milliseconds for the already-running semantic
  continuation after the current local/cache fast path completes.
- C1 would create no provider request, retry, fallback, cache entry or new model
  call. It changes only the projected prompt wait boundary.

The hypothesis is that C1 captures useful existing semantic results for at least
80 percent of eligible visual questions with acceptable bounded delay and no
semantic reliability regression. This phase observes that hypothesis only and
cannot return a wait decision to runtime.

## Frozen Eligibility and Projection

The evaluator reads only sanitized `ocr_semantic_skip_shadow` runtime-stat JSONL
records plus `bridge_start` process boundaries. An eligible projected treatment
completion must have all of these fixed fields:

- `status=completed`;
- `request_class=visual`;
- `decision=keep_semantic`;
- `reason=visual_request|not_local|local_unusable|local_too_short|local_low_confidence`;
- a valid bounded continuation `duration_ms`.

`semantic_cache` is excluded because current production already has immediate
semantic context. `multiple_images` is excluded so the first experiment keeps
one image and one wait variable. Text, ambiguous and background classes are
controls and never enter treatment outcomes.

For each eligible completion:

- projected added wait is `min(duration_ms, 6000)`;
- capture success is `semantic_status=ok` and `duration_ms <= 6000`;
- semantic success is `semantic_status=ok` at any valid duration;
- projected timeout is any eligible completion above 6000 milliseconds;
- semantic failure is `empty|error|cancelled|unavailable`.

The duration owner is the existing continuation worker start, which occurs only
after the direct local/cache fast path has returned and transferred the exact
semantic task. It therefore measures the additional grace C1 would consume,
without estimating fetch or local time twice.

## Frozen Gate

A later actual-wait phase is forbidden unless one cross-restart evaluation has:

- at least 30 eligible visual completions;
- evidence span of at least 604800 seconds;
- raw capture rate at least 0.80;
- Wilson two-sided 95 percent lower bound for capture at least 0.65, using
  `z=1.959963984540054`;
- semantic success rate at least 0.95;
- projected added-wait median at most 5000 milliseconds;
- zero malformed target records, Shadow error records and anonymous candidate/
  completion loss;
- zero text, ambiguous, background, semantic-cache or multiple-image records
  counted as eligible treatment outcomes.

A pass authorizes only a separately frozen, default-off actual grace experiment.
It does not automatically change `OCR_DIRECT_PROMPT_WAIT_MS` or any send path.

## Evaluator and Privacy Design

Add one standard-library streaming evaluator with pure line evaluation, bounded
regular-file input and aggregate-only CLI output. Reuse the Phase-17 safe snapshot
reader through a neutral shared owner rather than copy its complex file safety
logic. The refactor must preserve the Phase-17 evaluator byte-for-byte behavior
at its public API and CLI boundaries.

Output may contain only fixed schema/status values, thresholds, counts, elapsed
duration, projected wait aggregates, Wilson values and gate booleans. It must
never emit input paths, exact timestamps, chat/OCR/semantic content, request
text, IDs, hashes, provider/model/endpoint/credential identity, exception text
or individual records.

## Tests, Safety and Rollback

Tests must cover exact eligibility, six-second boundary, raw/Wilson capture,
semantic success, projected median, sample/time gates, restarts, errors,
malformed evidence, pairing loss, hostile unrelated content, file/link/size/UTF-8
safety, fixed CLI exits and Phase-17 public/CLI regression. Runtime/model/network/
OneBot/send/archive/persistence imports or calls are forbidden.

No runtime flag or deployment configuration changes in this phase. Code rollback
reverts the Phase-18 implementation commit. The expected first live result is
`insufficient_evidence`; that retained negative result must not weaken gates or
be replaced with invented traffic.

## Known Limitations and Next Gate

- The current 13-call latency aggregate is a route-level proxy, not direct visual
  traffic and is used only to choose the preregistered six-second treatment.
- Semantic success does not by itself prove visual correctness; an actual wait
  phase still needs a bounded visible validation and safety review.
- Low direct visual-question volume may require substantially longer than seven
  days to reach 30 eligible completions.
- This phase improves zero visible replies by design; it establishes whether the
  next user-visible latency/reliability tradeoff is justified.

Protocol commit: unavailable before protocol freeze.
Implementation commit: unavailable before implementation.

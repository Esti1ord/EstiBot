# Phase 15: Semantic OCR Prompt Reliability Ablation

## Phase Goal

Test whether a structured, compact semantic image prompt can improve exact text
coverage and visual-relation reliability without materially increasing provider
latency or output size. This phase changes only the prompt passed to the effective
primary image model inside an invented-image benchmark. Production remains
unchanged.

## Goal Alignment and Baseline

The active goal is faster and more reliable OCR/image understanding. Phase 14
showed that the configured secondary model reduced paired median latency by
22.33 percent but lost exact text and visual relations, so model replacement is
closed. Both Phase-14 arms also had low absolute visual-proxy recall under the
effective production prompt.

A zero-request check on 2026-07-27 found that the effective production image
prompt is nonempty, 41 characters long, and has SHA-256
26a981c33e58a369d10882db96cde4cc019e477a9d7217b1ebf640e98b1c02a3.
The prompt body is not recorded here.

Baseline commits are 057191a3e4dd439a2e96ef4d2f7a9e74d8d77c0d for the
model benchmark owner and 6f8637f for the terminal Phase-14 record.

## Hypothesis and Single Changed Variable

- P0 uses the exact effective production image prompt control.
- P1 uses one frozen structured compact prompt that prioritizes complete visible
  text in reading order, followed by concise image type, key objects, colors,
  quantities, relative positions, arrows/trends, tone, and explicit uncertainty.
- The provider object, model, endpoint, credential route, deadline, result cap,
  token derivation, payload, fixture bytes, call schedule, scoring, and all
  runtime behavior remain identical.

The hypothesis is that P1 materially improves visual-relation coverage while
preserving exact text, output boundedness, and near-control latency.

## Executable Zero-Request Control Preflight

Before the first live request, the benchmark must require:

1. a ready OpenAI-compatible effective primary image provider;
2. zero explicit token override;
3. the effective P0 prompt exact length and SHA-256 above;
4. P1 nonempty, different from P0, bounded to at most 240 characters, and frozen
   in source;
5. the effective preprocess control exactly equals 24 MP input, 8 MP output,
   dimension 8192, 4 MiB output, and JPEG quality 88;
6. all fixture, schedule, scoring, alias, and gate definitions are complete.

Any mismatch returns fixed control_mismatch, exits two, and performs zero
provider, network, OneBot, QQ, send, or persistence calls.

## Disjoint Invented Fixture Bank

Six deterministic 3,200 by 2,400 fixtures are disjoint from all prior OCR
benchmark seeds, expected text, layouts, and visual relations:

1. a transit route map with colored lines, arrows, stations, and a corner code;
2. a line chart with labels, values, an increasing/decreasing relation, and a
   late legend marker;
3. a two-panel message/meme card with visible captions and contrasting tone;
4. a device dashboard with status colors, gauges, quantities, and alert position;
5. a poster/menu grid with Chinese text, prices, hierarchy, and a footer code;
6. an object shelf scene with colors, shapes, counts, and left/right/above/below
   relations.

All bytes are generated in memory and normalized once through the unchanged
production payload control.

## Schedule and Scoring

Two repeats per fixture and two prompt conditions produce exactly 24 calls.
Within each fixture, repeat zero runs P0 then P1 and repeat one runs P1 then P0.
There is no fallback, retry, cache, runtime single-flight, or production mutation.

Provider output is transient and bounded before scoring. The benchmark records
fixed exact-text found counts, coarse visual-relation group counts, forbidden
invented claims, late sentinel presence, returned length, fixed error class, and
provider duration. Raw output and prompt text are discarded and never emitted.

## Frozen Advancement Gate

P1 passes only when every condition is true:

1. all 12 P0 and all 12 P1 calls succeed;
2. P1 exact-text recall is at least P0 and at least 0.97;
3. every F0 through F5 P1 exact-text found count is at least P0;
4. P1 visual recall is at least P0 plus 0.20 and at least 0.80;
5. every F0 through F5 P1 visual found count is at least P0;
6. at least four of six fixtures have strictly higher P1 visual found counts;
7. P0 and P1 have zero forbidden claims;
8. all 12 late sentinels are found in both conditions;
9. P1 returned-character P90 is at most 600;
10. P1 paired median latency is no more than 5 percent slower than P0;
11. P1 latency P90 is no more than 10 percent slower than P0;
12. aggregate privacy and post-live service health remain valid.

A pass authorizes only a separate default-off runtime prompt rollout phase. A
false gate selects none and closes this prompt candidate. Do not rewrite gates,
drop fixtures, or rerun after opening.

## Privacy, Safety, and Rollback

- Default execution is deterministic, offline, and zero-network.
- Live execution is explicit, one-shot, and allowed only from committed source.
- Output contains P0/P1, F0 through F5 counts, fixed errors, latency/length
  summaries, booleans, and zero-side-effect claims only.
- Output excludes P0/P1 prompt text, fixture/expected content, provider response,
  model/provider/endpoint/credential identity, image bytes/hash, URL, path, PID,
  timestamp, and private identifiers.
- Production prompt/config/cache/context/participation/language/send behavior is
  unchanged. Source rollback removes only the benchmark owner, tests, specs, and
  research record.
- Service active/health/restart state is checked before and after live execution.

## Tests and Reproducibility

Tests must cover deterministic disjoint fixtures, exact payload bounds/schedule,
control prompt hash/length and treatment bounds, same-provider prompt-only
isolation, offline zero calls, scoring/privacy, aggregate/per-fixture text and
visual gates, strict-improvement count, forbidden/sentinel gates, length and
latency bounds, fixed errors, and CLI behavior.

Focused/adjacent OCR tests, compile, full proportional regression, diff checks,
committed-source preflight, one-shot live execution, and service health are
required.

## Known Limitations

- Invented fixtures do not represent the complete production image distribution.
- Prompt-following and provider load remain stochastic.
- Proxy groups cannot prove human usefulness for every real image.
- A passing prompt still requires a separate runtime Shadow/rollout and real
  behavior validation.

## Stop Rule and Next Gate

Commit this protocol before implementation and before any live request. Run the
frozen schedule exactly once from committed source after all tests and preflight
pass. Preserve either outcome. A failure closes P1. A pass permits only a later
independent rollout phase.

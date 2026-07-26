# Phase 12: Live-Control-Aligned Semantic Output-Budget Ablation

## Phase Goal

Evaluate whether a lower semantic image generation ceiling improves provider
latency without losing required text or visual information, using the effective
running deployment as the control. This phase changes only request
`max_tokens` inside an invented-image benchmark and does not change production.

## Baseline and Corrected Hypothesis

The Phase-11 zero-request preflight established that the current deployment and
running service use a 1,600-character OCR result clip. The canonical derivation
therefore produces 1,264 request tokens. The earlier 664-token control represented
the documented 800-character default rather than the effective service and was
aborted before any provider call.

The hypothesis is that the observed production response distribution leaves
enough generation headroom for a 34% or 49% lower ceiling to reduce latency while
retaining exact text, visual relations, late-region sentinels, and zero invented
claims.

Baseline commits are `b384961` for the original preregistration and `55de4e4` for
the provider override/benchmark implementation.

## Single Changed Variable

| Condition | Request token ceiling | Approximate character safety boundary | Role |
|---|---:|---:|---|
| W0 | 1264 | 1600 | Effective current control |
| W1 | 832 | 1024 | Moderate treatment |
| W2 | 640 | 768 | Aggressive treatment |

Every condition keeps the same 1,600-character post-response clip, 8 MP / 4 MiB
prepared payload, provider/model/endpoint/credential route, prompt, 30-second
total deadline, fixture bytes, call order policy, no-fallback benchmark route,
scoring, and privacy behavior.

## Executable Control Preflight

Before any live request, the benchmark must require all of the following:

- an OpenAI-compatible canonical primary image provider is ready;
- the provider explicit override is zero;
- the provider result clip is exactly 1,600 characters;
- deriving from that clip yields exactly W0=1,264 tokens.

Any mismatch returns fixed `benchmark_error:control_mismatch`, exits two, and
performs zero provider calls. The gate prevents documentation defaults, stale
research assumptions, or later deployment edits from silently redefining the
control.

## Fixture Bank and Schedule

The four deterministic Phase-7/8-disjoint invented fixtures created for Phase 11
remain provider-unopened because Phase 11 made zero provider calls. They retain
dense multilingual rows, a colored flow diagram, a positioned card grid, and a
receipt/timeline with late bottom/right sentinels. No fixture, prompt, expected
item, forbidden item, scoring rule, or gate is changed after this freeze.

Two repeats per fixture and three conditions produce exactly 24 calls. A fixed
rotation balances condition position across fixture/repeat blocks.

## Frozen Advancement Gate

A treatment passes only when all are true:

1. all eight W0 and all eight treatment calls succeed;
2. aggregate exact-text recall is at least W0 and at least 0.98;
3. aggregate visual recall is at least W0 and at least 0.95;
4. every F0...F3 treatment text and visual found count is at least W0;
5. W0 and treatment have zero forbidden claims;
6. treatment paired median latency is at least 10% lower than W0;
7. returned-length P90 is within the treatment character safety boundary;
8. all eight late-region final sentinels are found;
9. aggregate output privacy and service health remain valid.

If both treatments pass, select W2. Otherwise select W1 if it passes. If neither
passes, select none and close the output-token branch. Do not change fixtures,
gates, levels, or repeat the live run after opening.

## Privacy, Safety, and Rollback

- Images and expected content are invented; no private chat or media is read.
- Provider text is transient, bounded before scoring, and never printed or stored.
- Output contains only W0/W1/W2 aggregate latency/length/quality, F0...F3 counts,
  fixed errors, and booleans. It excludes prompt, fixture text, provider response,
  route identity, endpoint, credential identity/value, image bytes/hash, URL, PID,
  timestamp, and private identifiers.
- Production provider configuration, result clip, runtime cache, prompt/context,
  local OCR, participation, language, sends, OneBot, and QQ remain unchanged.
- Source rollback reverts only the benchmark/provider-capability commits. No
  production rollback is needed because the override remains zero outside live
  benchmark clones.

## Tests and Verification Plan

- Provider tests pin zero-derived behavior, explicit clamps, and request bodies.
- Benchmark tests pin W0/W1/W2, exact control mismatch before invoker dispatch,
  disjoint deterministic fixtures, 24-call rotation, provider clone isolation,
  all gate families, default zero calls, fixed errors, and privacy.
- Run focused and adjacent OCR suites, compile, `git diff --check`, proportional
  full regression, service health, and one live command from a committed source.

## Known Limitations

- Invented fixtures are not the production image distribution.
- A ceiling may not improve latency when the model stops naturally.
- Tokenization can differ from the approximate character boundary.
- A passing result authorizes only a separate production rollout phase.

## Stop Rule and Next Gate

Run the live ablation exactly once after the corrected implementation is committed.
Preserve positive or negative evidence. Only a passing treatment plus healthy
service state may authorize a separately frozen rollout phase.

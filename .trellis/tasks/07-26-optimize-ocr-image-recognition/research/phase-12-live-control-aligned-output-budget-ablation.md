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

## Implementation and Verification

The shared provider override and invented-only benchmark were introduced at
`55de4e4`. The effective-control correction, schema v2 W0/W1/W2 levels, and
zero-request `control_mismatch` gate were committed at
`399faf1372f0dfca5a5c37f04975802867d922c4`. This is the exact live source and
rollback point.

Verification before live execution:

- focused provider/benchmark: 43 passed;
- adjacent OCR/provider/preprocess/routing: 158 passed;
- full repository: 2,955 passed, one skipped, and the same 19 unrelated existing
  language-mechanics/runtime-independence failures as the prior baseline;
- compile and `git diff --check`: passed;
- committed-source control preflight: passed with zero provider calls;
- service health: active, healthy, zero restarts.

No test, preflight, or benchmark invocation used OneBot or QQ sends.

## One-Shot Live Result

The frozen 24-call live ablation was executed exactly once from `399faf1`. Every
condition completed all eight calls successfully. Provider text remained
transient and only the following aggregate result was retained.

| Metric | W0 | W1 | W2 |
|---|---:|---:|---:|
| Token ceiling | 1264 | 832 | 640 |
| Text recall | 1.0000 | 1.0000 | 1.0000 |
| Visual recall | 0.9773 | 0.9318 | 0.9773 |
| Final sentinels | 8/8 | 8/8 | 8/8 |
| Forbidden claims | 0 | 0 | 0 |
| Returned chars P50/P90/max | 235/432/432 | 239/343/343 | 222/314/314 |
| Latency ms P50/P90/max | 10172/14433/14433 | 9590/11901/11901 | 10383/14171/14171 |
| Paired median latency change vs W0 | control | 6.66% faster | 1.68% slower |
| Per-fixture non-inferior | control | false | false |
| Gate passed | false | false | false |

W1 lost one visual group in F0 and one in F1, fell below the 0.95 visual floor,
and improved paired median latency by only 6.66%. W2 lost one visual group in F1
and was 1.68% slower than W0. All returned-length and final-sentinel gates passed.

The terminal result is `benchmark_gate_failed`, `selected_condition=none`, and
`branch_terminated=true`. Production remained unchanged. Post-live service health
and the zero explicit override were valid. The live command must not be rerun.

## Interpretation

The strongest causal finding is that the request ceiling was not the active
latency bottleneck on these fixtures. Even W0 naturally stopped at at most 432
characters, far below both its 1,600-character post-clip and its 1,264-token
request ceiling. Lower ceilings therefore did not reliably bind generation:
W1's modest latency difference missed the frozen gate and W2 regressed. Visual
wording also varied enough to fail per-fixture non-inferiority.

This closes the semantic output-token branch. No production token ceiling or
result clip should change based on this phase. A future latency phase must target
a different identified stage rather than reparameterize or rerun this ablation.

## Bug Analysis: Control Derived From Documentation Instead of Runtime

### 1. Root Cause Category

- **Category**: E - Implicit Assumption, with B/D cross-layer and test gaps.
- **Specific cause**: Phase 11 used the documented/default 800-character value
  without validating the deployment `.env`, running service, constructed provider,
  and final request derivation as one control chain. The effective service used
  1,600 characters and 1,264 tokens.

### 2. Why the Initial Fix Was Insufficient

1. The Phase-11 freeze correctly isolated token budget but froze the wrong baseline
   because evidence collection stopped at documentation/default configuration.
2. Unit tests proved override mechanics but did not assert that the live control
   matched the preregistered control before network dispatch.
3. The zero-request readiness preflight caught the mismatch before the live open;
   changing production back to 800 would only have hidden the research error.

### 3. Prevention Mechanisms

| Priority | Mechanism | Specific action | Status |
|---|---|---|---|
| P0 | Runtime gate | Assert provider zero override, exact clip, and derived control before live dispatch | Done |
| P0 | Test coverage | Prove mismatch exits two before `run_benchmark` and exact control proceeds | Done |
| P1 | Documentation | Record effective-control verification in backend and cross-layer specs | Done |
| P1 | Research process | Preserve Phase-11 zero-call abort and freeze a new standalone phase | Done |

### 4. Systematic Expansion

- Similar experiments must validate effective composed state, not a single `.env`
  parser, README value, or code default.
- Any benchmark whose control is derived across configuration and request-builder
  layers needs an executable pre-dispatch equality assertion.
- Readiness, health, and correct credentials do not prove that the experimental
  control matches production behavior.

### 5. Knowledge Capture

- Backend provider/benchmark contract updated with the exact mismatch behavior.
- Cross-layer guide updated with the effective-control preflight requirement.
- Phase-11 abort and Phase-12 terminal negative evidence retained independently.
